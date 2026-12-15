"""Fachliche Datensätze für die lokale Datenhaltung."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, kw_only=True)
class ExternalRecord:
    id: int | None = None
    provider: str | None = None
    account_id: str | None = None
    collection_id: str | None = None
    external_id: str | None = None


@dataclass(frozen=True, kw_only=True)
class UserProfile(ExternalRecord):
    name: str
    email: str | None = None


@dataclass(frozen=True)
class ApplicationSetting:
    key: str
    value: str


@dataclass(frozen=True, kw_only=True)
class Email(ExternalRecord):
    subject: str
    sender: str
    received_at: datetime
    unread: bool = True
    body: str = ""


@dataclass(frozen=True, kw_only=True)
class Appointment(ExternalRecord):
    title: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True, kw_only=True)
class Task(ExternalRecord):
    title: str
    due_on: date | None = None
    completed: bool = False


@dataclass(frozen=True, kw_only=True)
class Customer:
    name: str
    id: int | None = None


@dataclass(frozen=True, kw_only=True)
class Contact:
    name: str
    email: str
    customer_id: int | None = None
    id: int | None = None


@dataclass(frozen=True, kw_only=True)
class SupportTicket:
    number: str
    title: str
    status: str = "offen"
    customer_id: int | None = None
    contact_id: int | None = None
    email_id: int | None = None
    id: int | None = None


@dataclass(frozen=True, kw_only=True)
class InternalNote:
    ticket_id: int
    body: str
    created_at: datetime
    author_id: int | None = None
    id: int | None = None


@dataclass(frozen=True, kw_only=True)
class Notification:
    message: str
    created_at: datetime
    read: bool = False
    id: int | None = None


@dataclass(frozen=True, kw_only=True)
class SyncStatus:
    provider: str
    account_id: str
    resource: str
    collection_id: str = ""
    cursor: str | None = None
    synced_at: datetime | None = None
    status: str = "ausstehend"
