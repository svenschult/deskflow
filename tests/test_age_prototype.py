"""Isolierter age-Versuch mit festen Testbytes und extern vorgegebenem Sollstand."""

import hashlib
import json
import os
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from deskflow.backup_inventory import (
    InventoryError,
    Report,
    _unique,
    validate_contents,
    validate_inventory,
)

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


def check(key, encrypted, manifest, target=None):
    package = {"names": ["manifest.json.age", *encrypted], "manifest": manifest}
    observed = json.dumps(
        {"version": 1, "run": RUN, "sources": {"pc": package}}
    ).encode()
    if set(encrypted) != set(DATA) or any(len(v) > 100_000 for v in encrypted.values()):
        raise InventoryError("Unerwarteter Testbestand.")
    validate_inventory(PLAN, observed)
    # Erst nach erfolgreichem Prozessende sind auch die letzten Blöcke geprüft.
    plain = {
        name: run("age", "-d", "-i", key, data=value)
        for name, value in encrypted.items()
    }
    report = validate_contents(PLAN, observed, {"pc": plain})
    if target is not None:
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(plain[DB])
            rows = db.execute("SELECT title FROM tasks").fetchall()
        target["pc"] = (rows, json.loads(plain[SETTINGS]))
    return report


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


MANIFEST, SETTINGS, DB = "manifest.json.age", "settings.json.age", "local.sqlite3.age"


def workplace(sample, title="Probe"):
    key, _, _, template = sample
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE tasks(title TEXT)")
        db.execute("INSERT INTO tasks VALUES (?)", (title,))
        db.commit()
        data = {DB: db.serialize(), SETTINGS: b'{"filter":"Alle"}'}
    files = {
        name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
        for name, value in data.items()
    }
    raw = json.dumps({**template, "files": files}).encode()
    # Separater Sollwert aus der Testquelle vor dem Verpacken.
    trusted = hashlib.sha256(raw).hexdigest()
    recipient = run("age-keygen", "-y", key).decode().strip()
    entries = [
        (name, run("age", "-r", recipient, data=value))
        for name, value in {MANIFEST: raw, **data}.items()
    ]
    return trusted, entries


def restore_fixture(key, entries, trusted, target):
    if (
        target
        or len(entries) != 3
        or {n for n, _ in entries} != {MANIFEST, DB, SETTINGS}
    ):
        raise InventoryError("Unerwartetes Testziel oder Paket.")
    encrypted = dict(entries)
    cipher = encrypted.pop(MANIFEST)
    if len(cipher) > 100_000:
        raise InventoryError("Manifest zu groß.")
    raw = run("age", "-d", "-i", key, data=cipher)
    if hashlib.sha256(raw).hexdigest() != trusted:
        raise InventoryError("Sollwert fehlt oder weicht ab.")
    try:
        manifest = json.loads(raw.decode(), object_pairs_hook=_unique)
    except ValueError:
        manifest = None
    check(key, encrypted, manifest, target)


def test_manifest_independent_reference(sample):
    key = sample[0]
    trusted, entries = workplace(sample)
    foreign, replacement = workplace(sample, "Fremd")
    target = {}
    with pytest.raises(InventoryError, match="Sollwert"):
        restore_fixture(key, replacement, trusted, target)
    assert target == {}
    for digest, package, title in [
        (trusted, entries, "Probe"),
        (foreign, replacement, "Fremd"),
    ]:
        restored = {}
        restore_fixture(key, package, digest, restored)
        assert restored == {"pc": ([(title,)], {"filter": "Alle"})}


@pytest.mark.parametrize(
    "case",
    [
        "absent_hash",
        "wrong_hash",
        "damaged",
        "truncated",
        "schema",
        "duplicate_field",
        "missing",
        "extra",
        "duplicate",
        "renamed",
        "swapped",
        "wrong_bytes",
        "short_payload",
        "duplicate_manifest",
    ],
)
def test_manifest_no_partial_result(sample, case):
    key = sample[0]
    trusted, entries = workplace(sample)
    cipher = entries[0][1]
    payload = entries[-1][1]
    if case in ("absent_hash", "wrong_hash"):
        trusted = None if case == "absent_hash" else "0" * 64
    elif case in ("damaged", "truncated"):
        entries[0] = (
            MANIFEST,
            cipher[:-1] + (bytes([cipher[-1] ^ 1]) if case == "damaged" else b""),
        )
    elif case in ("schema", "duplicate_field"):
        raw = run("age", "-d", "-i", key, data=cipher)
        raw = (
            raw.replace(b"sqlite-2", b"sqlite-9")
            if case == "schema"
            else b'{"version":1,' + raw[1:]
        )
        trusted = hashlib.sha256(raw).hexdigest()
        entries[0] = (
            MANIFEST,
            run("age", "-r", run("age-keygen", "-y", key).strip(), data=raw),
        )
    elif case == "missing":
        entries.pop()
    elif case == "extra":
        entries.append(("extra.age", payload))
    elif case == "duplicate":
        entries.append(entries[-1])
    elif case == "duplicate_manifest":
        entries.append(entries[0])
    elif case == "renamed":
        entries[-1] = "other.age", payload
    elif case == "swapped":
        entries[1:] = [(DB, payload), (SETTINGS, entries[1][1])]
    elif case == "wrong_bytes":
        entries[-1] = (
            SETTINGS,
            run(
                "age",
                "-r",
                run("age-keygen", "-y", key).strip(),
                data=b'{"filter":"Test"}',
            ),
        )
    else:
        entries[-1] = SETTINGS, payload[:-1]
    target = {}
    with pytest.raises(InventoryError):
        restore_fixture(key, entries, trusted, target)
    assert target == {}


@pytest.fixture
def profile():
    from deskflow.database import Database
    from deskflow.migrations import MIGRATIONS

    with Database(Path(":memory:")).transaction(write=True) as db:
        for statements in MIGRATIONS:
            for sql in statements:
                db.execute(sql)
        db.execute("PRAGMA user_version = 2")
        db.execute("INSERT INTO tasks(title,completed) VALUES ('Probe',0)")
        db.commit()
        yield db


class FixtureAge:
    def __init__(self, key, fault=None):
        self.key = key
        self.recipient = run("age-keygen", "-y", key).strip()
        self.fault = fault
        self.count = 0

    def encrypt(self, data):
        self.count += 1
        if self.count == 3 and self.fault == "abort":
            raise RuntimeError("Testmarker")
        if self.count == 1 and self.fault == "manifest":
            data = b"{}"
        if self.count == 3 and self.fault == "payload":
            data = b"{}"
        return run("age", "-r", self.recipient, data=data)

    def decrypt(self, data):
        return run("age", "-d", "-i", self.key, data=data)


def reference(profile, template, demo=False):
    # Separater Sollstand vor dem Dienstaufruf, ohne Daten aus seinem Ergebnis.
    files = {
        DB: profile.serialize(),
        SETTINGS: json.dumps({"demonstration": demo}).encode(),
    }
    info = {
        name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
        for name, value in files.items()
    }
    return hashlib.sha256(
        json.dumps({**template, "files": info}, sort_keys=True).encode()
    ).hexdigest()


@pytest.mark.parametrize("demo", [False, True])
def test_workplace_backup(sample, profile, demo):
    from deskflow.workplace_backup import backup_fixture

    key, _, _, template = sample
    if demo:
        profile.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)",
            ("demonstration", "1"),
        )
        profile.commit()
    trusted = reference(profile, template, demo)
    package = backup_fixture(
        profile, run=RUN, expected_sha256=trusted, age=FixtureAge(key)
    )
    target = {}
    restore_fixture(key, list(package.items()), trusted, target)
    assert target == {"pc": ([("Probe",)], {"demonstration": demo})}


@pytest.mark.parametrize(
    "fault", ["hash", "manifest", "abort", "payload", "pending", "schema"]
)
def test_workplace_rejects(sample, profile, fault):
    from deskflow.workplace_backup import backup_fixture

    key, _, _, template = sample
    trusted = reference(profile, template)
    age = FixtureAge(key, fault)
    if fault == "hash":
        trusted = "0" * 64
    elif fault == "pending":
        profile.execute("BEGIN")
    elif fault == "schema":
        profile.execute("PRAGMA user_version = 3")
    result = {}
    with pytest.raises(InventoryError, match="Testpaket") as error:
        result.update(
            backup_fixture(profile, run=RUN, expected_sha256=trusted, age=age)
        )
    assert not result and error.value.__context__ is None
    assert age.count == {"manifest": 1, "abort": 3, "payload": 3}.get(fault, 0)


def test_workplace_roundtrip(sample, profile):
    from deskflow.workplace_backup import backup_fixture
    from deskflow.workplace_backup import restore_fixture as restore

    age = FixtureAge(sample[0])
    profile.execute("INSERT INTO tasks(title) VALUES ('Rundlauf')")
    profile.execute("INSERT INTO settings VALUES ('demonstration','1')")
    profile.commit()
    trusted = reference(profile, sample[3], True)
    package = backup_fixture(profile, run=RUN, expected_sha256=trusted, age=age)
    with closing(
        restore(list(package.items()), run=RUN, expected_sha256=trusted, age=age)
    ) as target:
        profile.execute("DELETE FROM tasks")
        assert [
            row[0] for row in target.execute("SELECT title FROM tasks ORDER BY id")
        ] == ["Probe", "Rundlauf"]
        assert (
            target.execute(
                "SELECT value FROM settings WHERE key='demonstration'"
            ).fetchone()[0]
            == "1"
        )
        assert target.execute("PRAGMA database_list").fetchone()[2] == ""
        assert target.execute("PRAGMA foreign_keys").fetchone()[0] == 1


@pytest.mark.parametrize(
    "case",
    [
        "foreign",
        "missing",
        "duplicate",
        "version",
        "structure",
        "integrity",
        "foreign_key",
        "settings",
        "partial",
        "hash",
        "manifest",
        "payload",
    ],
)
def test_workplace_restore_rejects(sample, profile, case):
    from deskflow.workplace_backup import restore_fixture as restore

    age = FixtureAge(sample[0])
    trusted = reference(profile, sample[3])
    if case == "foreign":
        profile.execute("UPDATE tasks SET title='Fremd'")
    elif case == "version":
        profile.execute("PRAGMA user_version=3")
    elif case == "structure":
        profile.execute("DROP TABLE contacts")
    elif case == "integrity":
        profile.execute("PRAGMA ignore_check_constraints=ON")
        profile.execute("UPDATE tasks SET completed=7")
    elif case == "foreign_key":
        profile.execute("PRAGMA foreign_keys=OFF")
        profile.execute(
            "INSERT INTO contacts(name,email,customer_id) VALUES ('Test','test@example.invalid',999)"
        )
    profile.commit()
    files = {
        DB: profile.serialize(),
        SETTINGS: json.dumps({"demonstration": case == "settings"}).encode(),
    }
    info = {
        name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
        for name, value in files.items()
    }
    raw = json.dumps({**sample[3], "files": info}, sort_keys=True).encode()
    # Auch inkonsistente Testdaten erhalten einen passenden Sollwert, um die
    # fachlichen Prüfungen hinter dem Inhaltsabgleich zu erreichen.
    if case != "foreign":
        trusted = hashlib.sha256(raw).hexdigest()
    entries = [
        (name, age.encrypt(value)) for name, value in {MANIFEST: raw, **files}.items()
    ]
    if case == "missing":
        entries.pop()
    elif case == "duplicate":
        entries[-1] = entries[1]
    elif case == "partial":
        entries[-1] = SETTINGS, entries[-1][1][:-1]
    elif case == "hash":
        trusted = None
    elif case == "manifest":
        entries[0] = MANIFEST, entries[0][1][:-1]
    elif case == "payload":
        entries[-1] = SETTINGS, age.encrypt(b"{}")
    result = None
    with pytest.raises(InventoryError, match="Testziel") as error:
        result = restore(entries, run=RUN, expected_sha256=trusted, age=age)
    assert result is None and error.value.__context__ is None
