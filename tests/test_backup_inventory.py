"""Ausschließlich synthetische Prüfdaten im Arbeitsspeicher."""

import hashlib
import json

import pytest

from tools.backup_inventory import (
    InventoryError,
    Report,
    validate_contents,
    validate_inventory,
)


def encode(data):
    return json.dumps(data).encode()


def series():
    run = "a" * 32
    plan = {"version": 1, "run": run, "sources": {}}
    actual = {"version": 1, "run": run, "sources": {}}
    for source, profile, schema, names in [
        ("pc", "desktop", "sqlite-2", ["settings.json.age", "local.sqlite3.age"]),
        ("ui", "settings", "settings-1", ["settings.json.age"]),
        ("db", "server", "alembic-0002", ["server.dump.age"]),
    ]:
        plan["sources"][source] = profile
        actual["sources"][source] = {
            "names": ["manifest.json.age", *names],
            "manifest": {
                "version": 1,
                "run": run,
                "source": source,
                "profile": profile,
                "schema": schema,
                "files": {name: {"bytes": 1, "sha256": "f" * 64} for name in names},
            },
        }
    return plan, actual


def test_profiles_and_order():
    plan, actual = series()
    actual["sources"]["pc"]["names"].reverse()
    assert validate_inventory(encode(plan), encode(actual)) == Report(3, 4, 4)


@pytest.mark.parametrize("source", ["pc", "ui", "db"])
@pytest.mark.parametrize("part", ["plan", "actual", "names", "files"])
def test_missing_or_extra(source, part):
    plan, actual = series()
    package = actual["sources"][source]
    if part == "plan":
        del plan["sources"][source]
    elif part == "actual":
        del actual["sources"][source]
    elif part == "names":
        package["names"].remove("manifest.json.age")
    else:
        package["manifest"]["files"].popitem()
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "name",
    [
        "../server.dump.age",
        r"..\server.dump.age",
        r"C:\server.dump.age",
        r"\\host\server.dump.age",
        "/server.dump.age",
        "server.dump.age:extra",
        "SERVER.DUMP.AGE",
        "server.dump.age ",
        "server.dump.age\x00",
        "manifest.json.age",
        "local.sqlite3.age",
        "sessions",
        "backend_approvals",
        [],
        None,
    ],
)
def test_exact_names(name):
    plan, actual = series()
    package = actual["sources"]["db"]
    package["names"][1] = name
    if isinstance(name, str):
        files = package["manifest"]["files"]
        files[name] = files.pop("server.dump.age")
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "key,value",
    [
        ("version", True),
        ("version", 1.0),
        ("version", 2),
        ("schema", "sqlite-3"),
        ("source", "ui"),
        ("run", "b" * 32),
        ("profile", "settings"),
        ("extra", 1),
        ("files", []),
    ],
)
def test_manifest_contract(key, value):
    plan, actual = series()
    actual["sources"]["pc"]["manifest"][key] = value
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "key,value",
    [
        ("bytes", -1),
        ("bytes", 0),
        ("bytes", True),
        ("bytes", 1.0),
        ("bytes", 65537),
        ("bytes", "1"),
        ("sha256", "f" * 63),
        ("sha256", "a" * 65),
        ("sha256", "g" * 64),
        ("sha256", "A" * 64),
        ("sha256", "a" * 64 + "\n"),
        ("sha256", None),
        ("path", "test"),
    ],
)
def test_file_contract(key, value):
    plan, actual = series()
    actual["sources"]["ui"]["manifest"]["files"]["settings.json.age"][key] = value
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "count,size,valid",
    [
        (0, 1, False),
        (100, 1, True),
        (101, 1, False),
        (4, 8 * 1024**3, True),
        (5, 8 * 1024**3, False),
        (1, 8 * 1024**3 + 1, False),
    ],
)
def test_limits(count, size, valid):
    plan, actual = series()
    package = actual["sources"]["db"]
    package["manifest"]["files"]["server.dump.age"]["bytes"] = size
    plan["sources"] = {f"s{i}": "server" for i in range(count)}
    actual["sources"] = {
        name: {**package, "manifest": {**package["manifest"], "source": name}}
        for name in plan["sources"]
    }
    if valid:
        assert validate_inventory(encode(plan), encode(actual)) == Report(
            count, count, count * size
        )
    else:
        with pytest.raises(InventoryError):
            validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "field", [b'"version": 1', b'"bytes": 1', b'"sha256": "' + b"f" * 64 + b'"']
)
def test_duplicate_key(field):
    plan, actual = series()
    data = encode(actual).replace(field, field + b", " + field, 1)
    with pytest.raises(InventoryError, match="Doppelter"):
        validate_inventory(encode(plan), data)


def test_invalid_input():
    plan, actual = map(encode, series())
    for data in (
        b"\xff",
        b"[" * 2000,
        b"testmarker",
        actual + b" " * 262144,
        actual.replace(b'"pc":', b'"pc":null,"p\\u0063":', 1),
    ):
        with pytest.raises(InventoryError) as caught:
            validate_inventory(plan, data)
        assert "testmarker" not in str(caught.value)
        assert caught.value.__context__ is None


@pytest.mark.parametrize(
    "key,value",
    [
        ("version", True),
        ("version", 2),
        ("run", "0" * 32),
        ("run", "x"),
        ("extra", "test"),
        ("sources", []),
    ],
)
def test_document_contract(key, value):
    plan, actual = series()
    plan[key] = value
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.mark.parametrize(
    "source,profile",
    [("../pc", "desktop"), ("PC", "desktop"), ("pc", "unknown"), ("pc", [])],
)
def test_synthetic_plan(source, profile):
    plan, actual = series()
    del plan["sources"]["pc"]
    plan["sources"][source] = profile
    package = actual["sources"].pop("pc")
    actual["sources"][source] = package
    package["manifest"].update(source=source, profile=profile)
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


def test_repeated_file_and_unexpected_manifest_item():
    plan, actual = series()
    package = actual["sources"]["pc"]
    package["names"].append("settings.json.age")
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))
    package["names"].pop()
    package["manifest"]["files"]["extra"] = {"bytes": 2, "sha256": "0" * 64}
    with pytest.raises(InventoryError):
        validate_inventory(encode(plan), encode(actual))


@pytest.fixture
def sample():
    plan, actual = series()
    contents = {}
    for source, package in actual["sources"].items():
        contents[source] = {}
        for name, info in package["manifest"]["files"].items():
            data = b"\x00\xff" + source.encode() + name.encode()
            contents[source][name] = data
            info.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return plan, actual, contents


def test_contents(sample):
    plan, actual, contents = sample
    args = encode(plan), encode(actual)
    assert validate_contents(*args, contents) == validate_inventory(*args)
    actual["sources"]["db"]["manifest"]["schema"] = "fremd"
    with pytest.raises(InventoryError):
        validate_contents(encode(plan), encode(actual), contents)


@pytest.mark.parametrize("source", [True, False])
@pytest.mark.parametrize("extra", [True, False])
def test_contents_exact_keys(sample, source, extra):
    plan, actual, contents = sample
    target = contents if source else contents["pc"]
    if extra:
        target["Marker"] = {} if source else b"Marker"
    else:
        target.popitem()
    with pytest.raises(InventoryError) as error:
        validate_contents(encode(plan), encode(actual), contents)
    assert "Marker" not in str(error.value)


@pytest.mark.parametrize("change", ["length", "digest", "same_size", "type"])
def test_contents_mismatch(sample, change):
    plan, actual, contents = sample
    name = "settings.json.age"
    info = actual["sources"]["pc"]["manifest"]["files"][name]
    if change == "length":
        info["bytes"] += 1
    elif change == "digest":
        info["sha256"] = "0" * 64
    elif change == "same_size":
        contents["pc"][name] = contents["ui"][name]
    else:
        contents["pc"][name] = bytearray(contents["pc"][name])
    args = encode(plan), encode(actual)
    validate_inventory(*args)
    with pytest.raises(InventoryError) as error:
        validate_contents(*args, contents)
    assert str(error.value) == "Nutzdaten stimmen nicht mit dem Manifest überein."


def test_tools_use_installed_service():
    from deskflow import backup_inventory, workplace_backup
    from tools import workplace_backup as legacy

    assert validate_contents is backup_inventory.validate_contents
    assert validate_inventory is backup_inventory.validate_inventory
    assert legacy.backup_fixture is workplace_backup.backup_fixture
    assert legacy.AgeAdapter is workplace_backup.AgeAdapter
