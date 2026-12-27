"""Prüfung synthetischer Metadaten und Nutzdaten ohne Dateizugriff."""

import hashlib
import json
import re
from dataclasses import dataclass

MAX_DOCUMENT = 256 * 1024
MAX_SOURCES = 100
MAX_TOTAL = 32 * 1024**3
LIMITS = {
    "settings.json.age": 64 * 1024,
    "local.sqlite3.age": 2 * 1024**3,
    "server.dump.age": 8 * 1024**3,
}
# Schema und erwartete Nutzdaten je Profil. Das Manifest beschreibt sich nicht selbst.
PROFILES = {
    "desktop": ("sqlite-2", {"settings.json.age", "local.sqlite3.age"}),
    "settings": ("settings-1", {"settings.json.age"}),
    "server": ("alembic-0002", {"server.dump.age"}),
}


class InventoryError(ValueError):
    """Fehler ohne Inhalte aus den Prüfdaten."""


@dataclass(frozen=True)
class Report:
    sources: int
    files: int
    declared_bytes: int


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InventoryError("Doppelter JSON-Schlüssel.")
    return result


def _fields(value: object, names: set[str]) -> dict:
    if not isinstance(value, dict) or value.keys() != names:
        raise InventoryError("Fehlende oder unerwartete Felder.")
    return value


def _document(raw: bytes) -> dict:
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_DOCUMENT:
        raise InventoryError("Unzulässige Dokumentgröße.")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except InventoryError:
        raise
    except (ValueError, RecursionError):
        # Keine Parserfehler mit Ausschnitten des Dokuments weiterreichen.
        data = None
    doc = _fields(data, {"version", "run", "sources"})
    if type(doc["version"]) is not int or doc["version"] != 1:
        raise InventoryError("Unbekannte Dokumentversion.")
    if not isinstance(doc["run"], str) or not re.fullmatch("[a-f0-9]{32}", doc["run"]):
        raise InventoryError("Ungültige Laufkennung.")
    if (
        not isinstance(doc["sources"], dict)
        or not 1 <= len(doc["sources"]) <= MAX_SOURCES
    ):
        raise InventoryError("Unzulässige Quellenanzahl.")
    return doc


def _package(value: object, profile: str, source: str, run: str) -> tuple[int, int]:
    schema, required = PROFILES[profile]
    package = _fields(value, {"names", "manifest"})
    names = package["names"]
    expected = required | {"manifest.json.age"}
    if (
        not isinstance(names, list)
        or len(names) != len(expected)
        or not all(isinstance(name, str) for name in names)
        or set(names) != expected
    ):
        raise InventoryError("Paketbestand unvollständig, doppelt oder unzulässig.")
    manifest = _fields(
        package["manifest"], {"version", "profile", "schema", "files", "source", "run"}
    )
    if (
        type(manifest["version"]) is not int
        or manifest["version"] != 1
        or manifest["source"] != source
        or manifest["run"] != run
        or manifest["profile"] != profile
        or manifest["schema"] != schema
    ):
        raise InventoryError(
            "Manifest passt nicht zu Version, Quelle, Lauf oder Schema."
        )
    files = _fields(manifest["files"], required)
    total = 0
    for name, entry in files.items():
        info = _fields(entry, {"bytes", "sha256"})
        size, digest = info["bytes"], info["sha256"]
        if type(size) is not int or not 1 <= size <= LIMITS[name]:
            raise InventoryError("Unzulässige Nutzdatengröße.")
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise InventoryError("Ungültiges SHA-256-Format.")
        total += size
    return len(files), total


def validate_inventory(expected: bytes, observed: bytes) -> Report:
    """Vergleicht getrennt vorgegebene Soll-Liste und synthetische Paketübersicht."""
    report, _ = _validated_inventory(expected, observed)
    return report


def _validated_inventory(expected: bytes, observed: bytes) -> tuple[Report, dict]:
    plan, actual = _document(expected), _document(observed)
    sources = plan["sources"]
    if plan["run"] != actual["run"] or sources.keys() != actual["sources"].keys():
        raise InventoryError(
            "Lauf oder Quellen stimmen nicht mit der Soll-Liste überein."
        )
    files = total = 0
    for source, profile in sources.items():
        if not re.fullmatch("[a-z][a-z0-9-]{0,31}", source):
            raise InventoryError("Ungültige Quellenkennung.")
        if not isinstance(profile, str) or profile not in PROFILES:
            raise InventoryError("Unbekanntes Quellenprofil.")
        count, size = _package(actual["sources"][source], profile, source, plan["run"])
        files += count
        total += size
        if total > MAX_TOTAL:
            raise InventoryError("Gesamtgröße überschritten.")
    return Report(len(sources), files, total), actual["sources"]


def validate_contents(
    expected: bytes, observed: bytes, contents: dict[str, dict[str, bytes]]
) -> Report:
    """Vergleicht künstliche Nutzdaten je Quelle mit dem Manifest ohne Herkunftsprüfung."""
    report, sources = _validated_inventory(expected, observed)
    _fields(contents, set(sources))
    for source, package in sources.items():
        files = package["manifest"]["files"]
        payloads = _fields(contents[source], set(files))
        for name, info in files.items():
            data = payloads[name]
            if (
                type(data) is not bytes
                or len(data) != info["bytes"]
                or hashlib.sha256(data).hexdigest() != info["sha256"]
            ):
                raise InventoryError(
                    "Nutzdaten stimmen nicht mit dem Manifest überein."
                )
    return report
