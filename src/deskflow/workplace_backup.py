"""Manueller Teststand für ein synthetisches Arbeitsplatzprofil im Speicher."""

import hashlib
import json
import sqlite3
import subprocess
from typing import Protocol

from deskflow.backup_inventory import InventoryError, validate_contents
from deskflow.database import Database, DatabaseError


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
    if source.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise InventoryError("Unbekanntes Schema.")
    if (
        source.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
        or source.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise InventoryError("Fehler im Testbestand.")
    snapshot = Database._snapshot(source)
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
    plan = json.dumps({"version": 1, "run": run, "sources": {"pc": "desktop"}}).encode()
    observed = json.dumps(
        {
            "version": 1,
            "run": run,
            "sources": {"pc": {"names": list(items), "manifest": manifest}},
        }
    ).encode()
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
