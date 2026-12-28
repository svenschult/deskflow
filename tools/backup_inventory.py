"""Kompatibler Import für die bisherigen Inventartests."""

from deskflow.backup_inventory import (
    LIMITS,
    MAX_DOCUMENT,
    MAX_SOURCES,
    MAX_TOTAL,
    PROFILES,
    InventoryError,
    Report,
    _unique,
    validate_contents,
    validate_inventory,
)

__all__ = [
    "LIMITS",
    "MAX_DOCUMENT",
    "MAX_SOURCES",
    "MAX_TOTAL",
    "PROFILES",
    "InventoryError",
    "Report",
    "_unique",
    "validate_contents",
    "validate_inventory",
]
