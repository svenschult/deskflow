"""Stabile Schlüssel und deutsche Bezeichnungen für Server und Oberfläche."""

ADMIN = "Systemadministrator"
STAFF = "Mitarbeiter"
BASE = {
    "Übersicht.öffnen",
    "Einstellungen.eigenes Profil",
    "Einstellungen.Passwort ändern",
}
SYSTEM = {
    "Einstellungen.Konten verwalten",
    "Einstellungen.Rollen verwalten",
    "Einstellungen.Sicherheitsprotokoll",
    "Einstellungen.System konfigurieren",
    "Einstellungen.Server verwalten",
}
ROLES = {
    ADMIN: SYSTEM,
    "Zeiterfassungsadministrator": {
        "Zeiterfassung.Zeiten im Bereich lesen",
        "Zeiterfassung.Anwesenheit verwalten",
        "Zeiterfassung.Korrekturen prüfen",
        "Auswertungen.Arbeitszeit",
    },
    "Teamleiter": {
        "Teams.zugeordnete verwalten",
        "Mitarbeiter.Team lesen",
        "Kalender.Teamtermine",
        "Aufgaben.Team",
        "Projekte.Team",
    },
    "Projektleiter": {
        "Projekte.zugeordnete verwalten",
        "Projekte.Mitglieder verwalten",
        "Aufgaben.Projekt",
        "Kalender.Projekttermine",
        "Dokumente.Projekt verwalten",
    },
    STAFF: {
        "Aufgaben.eigene",
        "Kalender.eigene",
        "Zeiterfassung.eigene Zeiten",
        "Projekte.zugewiesene lesen",
        "Dokumente.freigegebene lesen",
        "Einstellungen.Datenschutz",
        "Messenger.teilnehmen",
    },
}
OPTIONAL = {
    "E-Mails.eigene",
    "Tickets.zugewiesene bearbeiten",
    "Kontakte.freigegebene lesen",
    "Kundenverwaltung.freigegebene verwalten",
    "Wissensdatenbank.lesen",
    "Dokumente.Projektrechte vergeben",
}
CATALOG = BASE | OPTIONAL | set.union(*ROLES.values())


def allowed_scope(
    permission: str, grants: set[str], object_id: int, assignments: dict[str, set[int]]
) -> bool:
    """Nur serverseitig geladene, aktionsbezogene Zuordnungen verwenden."""
    return (
        permission in CATALOG
        and permission in grants
        and object_id in assignments.get(permission, set())
    )
