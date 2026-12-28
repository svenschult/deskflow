"""Manueller Teststand für ein synthetisches Arbeitsplatzprofil im Speicher."""

import hashlib
import json
import sqlite3
import subprocess
from contextlib import ExitStack
from typing import Protocol

from deskflow.backup_inventory import (
    InventoryError,
    _unique,
    validate_contents,
    validate_inventory,
)
from deskflow.database import Database, DatabaseError
from deskflow.migrations import MIGRATIONS


class AgeAdapter(Protocol):
    """Vom Test bereitgestelltes, vorab geprüftes age mit temporärer Identität."""

    def encrypt(self, data: bytes) -> bytes: ...
    def decrypt(self, data: bytes) -> bytes: ...


def backup_fixture(
    source: sqlite3.Connection, *, run: str, expected_sha256: str, age: AgeAdapter
) -> dict[str, bytes]:
    """Nur bei vollständigem Abgleich einen neuen Satz verschlüsselter Bytes liefern."""
    try:
        return _checked_package(source, run, expected_sha256, age)
    except (
        DatabaseError,
        sqlite3.Error,
        OSError,
        subprocess.SubprocessError,
        ValueError,
        TypeError,
        RuntimeError,
    ):
        # Keine Eingaben oder Prozessdetails aus der Adapterkette weitergeben.
        failure = InventoryError("Testpaket konnte nicht vollständig geprüft werden.")
    raise failure


def _checked_package(source, run, expected_sha256, age):
    databases = [tuple(row) for row in source.execute("PRAGMA database_list")]
    if databases != [(0, "main", "")] or source.in_transaction:
        raise InventoryError("Unzulässige Testquelle.")
    snapshot = _checked_snapshot(source)
    data = {
        "local.sqlite3.age": source.serialize(),
        "settings.json.age": json.dumps({"demonstration": snapshot.demo}).encode(),
    }
    manifest = {
        "version": 1,
        "run": run,
        "source": "pc",
        "profile": "desktop",
        "schema": "sqlite-2",
        "files": {
            name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
            for name, value in data.items()
        },
    }
    raw = json.dumps(manifest, sort_keys=True).encode()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise InventoryError("Sollstand weicht ab.")
    items = {"manifest.json.age": raw, **data}
    plan, observed = _inventory(run, items, manifest)
    validate_contents(plan, observed, {"pc": data})
    package = {}
    for name, value in items.items():
        cipher = age.encrypt(value)
        if (
            type(cipher) is not bytes
            or not cipher.startswith(b"age-encryption.org/v1\n")
            or age.decrypt(cipher) != value
        ):
            raise InventoryError("Abgleich fehlgeschlagen.")
        package[name] = cipher
    return package


def _inventory(run, items, manifest):
    plan = json.dumps({"version": 1, "run": run, "sources": {"pc": "desktop"}}).encode()
    observed = json.dumps(
        {
            "version": 1,
            "run": run,
            "sources": {"pc": {"names": list(items), "manifest": manifest}},
        }
    ).encode()
    return plan, observed


def _checked_snapshot(source):
    if source.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise InventoryError("Unbekanntes Schema.")
    if (
        source.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
        or source.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise InventoryError("Fehler im Testbestand.")
    return Database._snapshot(source)


def restore_fixture(
    entries: list[tuple[str, bytes]], *, run: str, expected_sha256: str, age: AgeAdapter
) -> sqlite3.Connection:
    """Nur für Testdaten. Das neue, lesbare Speicherziel muss der Aufrufer schließen."""
    try:
        data = _decrypt_fixture(entries, run, expected_sha256, age)
        with ExitStack() as cleanup:
            target = sqlite3.connect(":memory:")
            cleanup.callback(target.close)
            target.row_factory = sqlite3.Row
            target.execute("PRAGMA temp_store = MEMORY")
            target.execute("PRAGMA trusted_schema = OFF")
            target.execute("PRAGMA foreign_keys = ON")
            target.deserialize(data["local.sqlite3.age"])
            target.execute("PRAGMA query_only = ON")
            # Nur das exakte, unveränderte Testschema der Fassung 2 zulassen.
            actual = [
                r[0]
                for r in target.execute(
                    "SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL ORDER BY rowid"
                )
            ]
            if actual != [sql for version in MIGRATIONS[:2] for sql in version]:
                raise InventoryError("Unerwartete Struktur.")
            snapshot = _checked_snapshot(target)
            if target.execute(
                "SELECT 1 FROM settings WHERE key != 'demonstration' OR value NOT IN ('0','1')"
            ).fetchone():
                raise InventoryError("Unzulässige Testeinstellung.")
            if (
                data["settings.json.age"]
                != json.dumps({"demonstration": snapshot.demo}).encode()
            ):
                raise InventoryError("Abweichende Testeinstellung.")
            cleanup.pop_all()
            return target
    except (
        DatabaseError,
        sqlite3.Error,
        OSError,
        subprocess.SubprocessError,
        ValueError,
        TypeError,
        RuntimeError,
        OverflowError,
        IndexError,
    ):
        failure = InventoryError("Testziel konnte nicht vollständig geprüft werden.")
    raise failure


def _decrypt_fixture(entries, run, expected_sha256, age):
    if type(entries) is not list or len(entries) != 3:
        raise InventoryError("Unvollständiges Testpaket.")
    encrypted = {}
    for name, cipher in entries:
        if (
            type(name) is not str
            or name in encrypted
            or type(cipher) is not bytes
            or len(cipher) > 2_000_000
            or not cipher.startswith(b"age-encryption.org/v1\n")
        ):
            raise InventoryError("Unzulässiger Eintrag.")
        encrypted[name] = cipher
    if set(encrypted) != {
        "manifest.json.age",
        "settings.json.age",
        "local.sqlite3.age",
    }:
        raise InventoryError("Unbekannte Zuordnung.")
    raw = age.decrypt(encrypted["manifest.json.age"])
    if (
        type(expected_sha256) is not str
        or hashlib.sha256(raw).hexdigest() != expected_sha256
    ):
        raise InventoryError("Falscher Sollstand.")
    manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    plan, observed = _inventory(run, encrypted, manifest)
    validate_inventory(plan, observed)
    data = {
        name: age.decrypt(encrypted[name])
        for name in ("local.sqlite3.age", "settings.json.age")
    }
    validate_contents(plan, observed, {"pc": data})
    return data
