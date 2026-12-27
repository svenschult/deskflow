"""Isolierter age-Versuch mit festen Testbytes und extern vorgegebenem Sollstand."""

import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from tools.backup_inventory import InventoryError, Report, validate_contents

BIN = os.environ.get("DESKFLOW_TEST_AGE_BIN")
pytestmark = pytest.mark.skipif(not BIN, reason="Geprüftes age-Testverzeichnis fehlt")
RUN = "a" * 32
PLAN = json.dumps({"version": 1, "run": RUN, "sources": {"pc": "desktop"}}).encode()
DATA = {"settings.json.age": b"Test", "local.sqlite3.age": b"Probe" * 15000}


def run(tool, *args, data=b""):
    result = subprocess.run(
        [Path(BIN) / tool, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )
    if result.returncode:
        raise InventoryError("age-Vorgang abgebrochen.")
    return result.stdout


@pytest.fixture(scope="module")
def sample():
    assert Path(BIN).is_absolute()
    for tool in ("age", "age-keygen"):
        assert run(tool, "--version").strip() == b"v1.4.0"
    with TemporaryDirectory() as directory:
        key, other = (Path(directory) / name for name in ("eins", "zwei"))
        for path in (key, other):
            run("age-keygen", "-o", path)
        recipient = run("age-keygen", "-y", key).decode().strip()
        assert recipient.startswith("age1pq1")
        encrypted = {
            name: run("age", "-r", recipient, data=value)
            for name, value in DATA.items()
        }
        manifest = {
            "version": 1,
            "run": RUN,
            "source": "pc",
            "profile": "desktop",
            "schema": "sqlite-2",
            "files": {
                name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
                for name, value in DATA.items()
            },
        }
        yield key, other, encrypted, manifest


def check(key, encrypted, manifest):
    package = {"names": ["manifest.json.age", *encrypted], "manifest": manifest}
    observed = json.dumps(
        {"version": 1, "run": RUN, "sources": {"pc": package}}
    ).encode()
    if set(encrypted) != set(DATA) or any(len(v) > 100_000 for v in encrypted.values()):
        raise InventoryError("Unerwarteter Testbestand.")
    # Erst nach erfolgreichem Prozessende sind auch die letzten Blöcke geprüft.
    plain = {
        name: run("age", "-d", "-i", key, data=value)
        for name, value in encrypted.items()
    }
    return validate_contents(PLAN, observed, {"pc": plain})


def test_age_roundtrip(sample):
    key, _, encrypted, manifest = sample
    assert check(key, encrypted, manifest) == Report(1, 2, 75004)


@pytest.mark.parametrize(
    "case", ["wrong_key", "damaged", "truncated", "name", "size", "digest"]
)
def test_age_rejects(sample, case):
    key, other, original, manifest = sample
    encrypted = original.copy()
    name = "local.sqlite3.age"
    value = encrypted[name]
    if case == "wrong_key":
        key = other
    elif case == "damaged":
        encrypted[name] = value[:-1] + bytes([value[-1] ^ 1])
    elif case == "truncated":
        encrypted[name] = value[:-1]
    elif case == "name":
        encrypted["fremd.age"] = encrypted.pop(name)
    else:
        info = manifest["files"][name].copy()
        if case == "size":
            info["bytes"] += 1
        else:
            info["sha256"] = "0" * 64
        manifest = {**manifest, "files": {**manifest["files"], name: info}}
    expected = {
        "wrong_key": "age-Vorgang abgebrochen.",
        "damaged": "age-Vorgang abgebrochen.",
        "truncated": "age-Vorgang abgebrochen.",
        "name": "Unerwarteter Testbestand.",
    }.get(case, "Nutzdaten stimmen nicht mit dem Manifest überein.")
    with pytest.raises(InventoryError) as error:
        check(key, encrypted, manifest)
    assert str(error.value) == expected
