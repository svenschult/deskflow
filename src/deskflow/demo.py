"""Fiktive Beispieldaten für die lokale Übersicht."""

from dataclasses import dataclass
from datetime import date, timedelta

from PySide6.QtCore import QDate, QLocale


@dataclass(frozen=True)
class Entry:
    title: str
    detail: str
    badge: str
    active: bool = True


def format_date(day: date, pattern: str) -> str:
    return QLocale("de_DE").toString(QDate(day.year, day.month, day.day), pattern)


def demo_entries(today: date) -> dict[str, tuple[Entry, ...]]:
    tomorrow = format_date(today + timedelta(days=1), "dddd")
    next_day = format_date(today + timedelta(days=2), "dddd")
    return {
        "Kalender": (
            Entry("Wochenplanung", "Heute · 10:00–10:30 Uhr", "Intern"),
            Entry(
                "Rücksprache mit Studio Nordlicht", f"{tomorrow} · 14:00 Uhr", "Kunde"
            ),
            Entry("Ticket-Rückblick", f"{next_day} · 11:30 Uhr", "Intern"),
        ),
        "Aufgaben": (
            Entry("Antwortvorlage überarbeiten", "Fällig heute", "Hoch"),
            Entry("Wissensartikel prüfen", f"Fällig {tomorrow}", "Normal"),
            Entry("Ticketstatus abgleichen", f"Fällig {next_day}", "Normal"),
        ),
        "E-Mails": (
            Entry(
                "Rückfrage zum Projektstart",
                "Studio Nordlicht · Heute, 09:15",
                "Ungelesen",
            ),
            Entry(
                "Freigabe für den Entwurf",
                "Werkstatt Morgenrot · Heute, 08:42",
                "Ungelesen",
            ),
            Entry(
                "Notizen zur Übergabe", "Atelier Wolkenhain · Gestern", "Gelesen", False
            ),
        ),
        "Tickets": (
            Entry(
                "Export bleibt beim Laden stehen",
                "#DF-1042 · Studio Nordlicht",
                "Offen",
            ),
            Entry(
                "Zugriffsrolle anpassen", "#DF-1041 · Werkstatt Morgenrot", "In Arbeit"
            ),
            Entry(
                "Frage zum Benachrichtigungsversand",
                "#DF-1038 · Atelier Wolkenhain",
                "Offen",
            ),
        ),
    }
