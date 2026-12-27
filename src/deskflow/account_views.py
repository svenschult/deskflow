from datetime import datetime

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from .components import card, content_layout, label
from .connection import button
from .permissions import ADMIN, ROLES, STAFF
from .theme import Size, apply_theme


def timestamp(value: int | None) -> str:
    return (
        datetime.fromtimestamp(value).strftime("%d.%m.%Y %H:%M")
        if value
        else "Noch nie"
    )


def confirm(parent: QWidget, text: str) -> bool:
    dialog = QMessageBox(parent)
    dialog.setWindowTitle("Änderung bestätigen")
    dialog.setText(text)
    yes = dialog.addButton("Bestätigen", QMessageBox.ButtonRole.AcceptRole)
    cancel = dialog.addButton("Abbrechen", QMessageBox.ButtonRole.RejectRole)
    dialog.setDefaultButton(cancel)
    dialog.exec()
    accepted = dialog.clickedButton() == yes
    dialog.deleteLater()
    return accepted


def field(title: str, value: str = "", secret: bool = False) -> QLineEdit:
    edit = QLineEdit(value)
    edit.setAccessibleName(title)
    if secret:
        edit.setEchoMode(QLineEdit.EchoMode.Password)
    return edit


class AccountDialog(QDialog):
    def __init__(self, parent: QWidget, kind: str, user: dict | None = None) -> None:
        super().__init__(parent)
        user = user or {}
        self.kind = kind
        self.colors, self.motion = parent.colors, parent.motion
        self.setMinimumWidth(Size.search_width)
        self.setWindowTitle("DeskFlow | " + kind)
        layout = content_layout(self)
        layout.addWidget(label(kind, "section"))
        form = QFormLayout()
        layout.addLayout(form)
        self.fields = {}

        def add(key: str, title: str, secret: bool = False) -> None:
            edit = field(title, user.get(key) or "", secret)
            self.fields[key] = edit
            form.addRow(title, edit)

        if kind in ("Konto erstellen", "Konto bearbeiten"):
            add("username", "Benutzername")
        if kind in ("Konto erstellen", "Konto bearbeiten", "Mein Profil"):
            add("display", "Anzeigename")
            add("email", "E-Mail-Adresse")
        if kind == "Passwort ändern":
            add("current", "Bisheriges Passwort", True)
        if kind in ("Passwort ändern", "Konto erstellen", "Passwort zurücksetzen"):
            add("password", "Neues Passwort", True)
            add("repeat", "Wiederholen", True)
            layout.addWidget(
                label(
                    "Mindestens 15 Zeichen. Bei Einrichtung oder Zurücksetzung ist beim nächsten Anmelden ein Wechsel erforderlich.",
                    "muted",
                    wrap=True,
                )
            )
        if "username" in self.fields:
            self.active = QCheckBox("Konto aktiv")
            self.active.setChecked(user.get("active", True))
            layout.addWidget(self.active)
            layout.addWidget(label("Rollen", "section"))
            self.roles = {}
            for name in ROLES:
                box = QCheckBox(name)
                box.setChecked(name in user.get("roles", [STAFF]))
                self.roles[name] = box
                layout.addWidget(box)
        self.error = label("", "muted", wrap=True)
        layout.addWidget(self.error)
        actions = QHBoxLayout()
        actions.addWidget(button(self, "Abbrechen", self.reject))
        actions.addWidget(button(self, "Speichern", self.accept, None, True))
        layout.addLayout(actions)
        apply_theme(self, self.colors)

    def accept(self) -> None:
        data = {k: e.text() for k, e in self.fields.items()}
        if "email" in data:
            data["email"] = data["email"].strip() or None
        if "repeat" in data and (
            data.pop("repeat") != data["password"] or len(data["password"]) < 15
        ):
            self.error.setText(
                "Passwörter müssen übereinstimmen und mindestens 15 Zeichen lang sein."
            )
            return
        if "username" in data:
            data.update(
                active=self.active.isChecked(),
                roles=[n for n, b in self.roles.items() if b.isChecked()],
            )
            if not data["roles"]:
                self.error.setText("Mindestens eine Rolle wählen.")
                return
        if self.kind in (
            "Konto bearbeiten",
            "Passwort zurücksetzen",
            "Passwort ändern",
        ) and not confirm(
            self, "Änderung übernehmen und bestehende Sitzungen des Kontos beenden?"
        ):
            return
        self.payload = data
        super().accept()


class Directory(QWidget):
    def __init__(self, parent: QWidget, data: dict, params: dict) -> None:
        super().__init__()
        self.motion, self.colors = parent.motion, parent.colors
        self.host = parent
        layout = content_layout(self)
        layout.addWidget(label("Benutzerverwaltung", "heading"))
        frame, body = card()
        layout.addWidget(frame, 1)
        filters = QHBoxLayout()
        self.query = field("Benutzer suchen", params.get("q", ""))
        self.query.setPlaceholderText("Name oder Benutzername")
        self.query.returnPressed.connect(self.search)
        filters.addWidget(self.query, 1)
        self.active = QComboBox()
        self.active.setAccessibleName("Kontostatus")
        self.active.addItems(["Alle Konten", "Aktiv", "Inaktiv"])
        self.active.setCurrentIndex([None, True, False].index(params.get("active")))
        filters.addWidget(self.active)
        self.role = QComboBox()
        self.role.setAccessibleName("Rollenfilter")
        self.role.addItems(["Alle Rollen", *ROLES])
        if params.get("role"):
            self.role.setCurrentText(params["role"])
        filters.addWidget(self.role)
        filters.addWidget(button(self, "Suchen", self.search, "search"))
        body.addLayout(filters)
        self.rows = data["users"]
        self.table = QTableWidget(len(self.rows), 6)
        self.table.setHorizontalHeaderLabels(
            [
                "Benutzername",
                "Anzeigename",
                "Status",
                "Rollen",
                "Erstellt",
                "Letzte Anmeldung",
            ]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        for i, r in enumerate(self.rows):
            for j, text in enumerate(
                (
                    r["username"],
                    r["display"],
                    "Aktiv" if r["active"] else "Inaktiv",
                    ", ".join(r["roles"]),
                    timestamp(r["created"]),
                    timestamp(r["last_login"]),
                )
            ):
                self.table.setItem(i, j, QTableWidgetItem(text))
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        body.addWidget(self.table, 1)
        actions = QHBoxLayout()
        for kind in ("Konto erstellen", "Konto bearbeiten", "Passwort zurücksetzen"):
            actions.addWidget(
                button(
                    self,
                    kind,
                    lambda k=kind: self.edit(k),
                    primary=kind == "Konto erstellen",
                )
            )
        actions.addWidget(button(self, "Sitzungen widerrufen", self.revoke, "lock"))
        body.addLayout(actions)
        self.table.cellDoubleClicked.connect(lambda: self.edit("Konto bearbeiten"))

    def revoke(self) -> None:
        index = self.table.currentRow()
        if index < 0:
            self.host.message.setText("Zuerst ein Konto auswählen.")
            return
        if confirm(self, "Alle Sitzungen des ausgewählten Kontos beenden?"):
            self.host.call(
                "POST",
                f"users/{self.rows[index]['id']}/revoke",
                lambda _: self.host.message.setText("Sitzungen widerrufen."),
            )

    def search(self) -> None:
        params = {"q": self.query.text()}
        if self.active.currentIndex():
            params["active"] = self.active.currentIndex() == 1
        if self.role.currentIndex():
            params["role"] = self.role.currentText()
        self.host.directory(params)

    def edit(self, kind: str) -> None:
        index = self.table.currentRow()
        if kind == "Konto erstellen":
            self.host.edit(kind, {}, "users")
            return
        if index < 0:
            self.host.message.setText("Zuerst ein Konto auswählen.")
            return
        row = self.rows[index]
        path = "users/" + str(row["id"])
        self.host.edit(
            kind, row, path + ("/reset" if kind == "Passwort zurücksetzen" else "")
        )


class RolePage(QWidget):
    def __init__(self, parent: QWidget, data: dict) -> None:
        super().__init__()
        self.motion, self.colors = parent.motion, parent.colors
        self.host = parent
        self.data = data
        layout = content_layout(self)
        layout.addWidget(label("Rollen und Berechtigungen", "heading", wrap=True))
        frame, body = card()
        layout.addWidget(frame, 1)
        self.role = QComboBox()
        self.role.setAccessibleName("Rolle")
        self.role.addItems(data["roles"])
        body.addWidget(self.role)
        body.addWidget(
            label(
                "Grundrechte und Systemrechte sind geschützt. Vorbereitete Rechte aktivieren noch keine Fachmodule.",
                "muted",
                wrap=True,
            )
        )
        self.list = QListWidget()
        self.list.setAccessibleName("Berechtigungen")
        body.addWidget(self.list, 1)
        self.save = button(self, "Berechtigungen speichern", self.submit, primary=True)
        body.addWidget(self.save)
        self.role.currentTextChanged.connect(self.change_role)
        self.render()
        self.list.itemChanged.connect(self.update_unsaved)

    def change_role(self, target: str) -> None:
        if not self.property("unsaved"):
            self.render()
            return
        # Die Auswahl muss bis zur Entscheidung zum angezeigten Entwurf passen.
        with QSignalBlocker(self.role):
            self.role.setCurrentText(self.current_role)
        self.host.confirm_discard(lambda: self.role.setCurrentText(target))

    def update_unsaved(self) -> None:
        saved = set(self.data["roles"][self.current_role] + self.data["base"])
        items = (self.list.item(i) for i in range(self.list.count()))
        self.setProperty(
            "unsaved",
            any(
                (item.checkState() == Qt.CheckState.Checked)
                != (item.data(Qt.ItemDataRole.UserRole) in saved)
                for item in items
            ),
        )

    def render(self) -> None:
        with QSignalBlocker(self.list):
            self.fill_permissions()
        self.setProperty("unsaved", False)

    def fill_permissions(self) -> None:
        self.list.clear()
        self.current_role = name = self.role.currentText()
        self.save.setEnabled(name != ADMIN)
        for right in self.data["catalog"]:
            text = right.replace(".", "  /  ")
            if right not in self.data["base"] + self.data["system"]:
                text += "  (vorbereitet)"
            item = QListWidgetItem(text, self.list)
            item.setData(Qt.ItemDataRole.UserRole, right)
            item.setCheckState(
                Qt.CheckState.Checked
                if right in self.data["roles"][name] + self.data["base"]
                else Qt.CheckState.Unchecked
            )
            if name == ADMIN or right in self.data["base"] + self.data["system"]:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)

    def submit(self) -> None:
        if not confirm(
            self, "Berechtigungen ändern und Sitzungen der betroffenen Konten beenden?"
        ):
            return
        items = (self.list.item(i) for i in range(self.list.count()))
        rights = [
            it.data(Qt.ItemDataRole.UserRole)
            for it in items
            if it.checkState() == Qt.CheckState.Checked
            and it.flags() & Qt.ItemFlag.ItemIsUserCheckable
        ]
        self.host.call(
            "PUT",
            "roles/" + self.current_role,
            lambda _: self.host.roles(),
            {"permissions": rights},
        )
