"""Fortlaufende SQLite-Migrationen, jede Version als atomarer Schritt."""

_EXTERNAL = """
    provider TEXT, account_id TEXT, collection_id TEXT, external_id TEXT,
    CHECK (
        (provider IS NULL AND account_id IS NULL AND collection_id IS NULL
         AND external_id IS NULL)
        OR (provider IS NOT NULL AND account_id IS NOT NULL
            AND collection_id IS NOT NULL AND external_id IS NOT NULL)
    ),
    UNIQUE (provider, account_id, collection_id, external_id)
"""

MIGRATIONS: tuple[tuple[str, ...], ...] = (
    (
        f"""CREATE TABLE profiles (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT, {_EXTERNAL}
        )""",
        """CREATE TABLE settings (
            key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL
        )""",
        f"""CREATE TABLE emails (
            id INTEGER PRIMARY KEY, subject TEXT NOT NULL, sender TEXT NOT NULL,
            received_at TEXT NOT NULL, unread INTEGER NOT NULL DEFAULT 1
            CHECK (unread IN (0, 1)), body TEXT NOT NULL DEFAULT '', {_EXTERNAL}
        )""",
        f"""CREATE TABLE appointments (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL CHECK (ends_at > starts_at), {_EXTERNAL}
        )""",
        f"""CREATE TABLE tasks (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, due_on TEXT,
            completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
            {_EXTERNAL}
        )""",
        """CREATE TABLE customers (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL
        )""",
        """CREATE TABLE contacts (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL
        )""",
        """CREATE TABLE tickets (
            id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'offen'
            CHECK (status IN ('offen', 'in_bearbeitung', 'geschlossen')),
            customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
            contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
            email_id INTEGER REFERENCES emails(id) ON DELETE SET NULL
        )""",
        """CREATE TABLE internal_notes (
            id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL
                REFERENCES tickets(id) ON DELETE CASCADE,
            author_id INTEGER REFERENCES profiles(id) ON DELETE SET NULL,
            body TEXT NOT NULL, created_at TEXT NOT NULL
        )""",
        """CREATE TABLE notifications (
            id INTEGER PRIMARY KEY, message TEXT NOT NULL, created_at TEXT NOT NULL,
            read INTEGER NOT NULL DEFAULT 0 CHECK (read IN (0, 1))
        )""",
    ),
    (
        """CREATE TABLE sync_status (
            provider TEXT NOT NULL, account_id TEXT NOT NULL, resource TEXT NOT NULL,
            collection_id TEXT NOT NULL DEFAULT '', cursor TEXT, synced_at TEXT,
            status TEXT NOT NULL DEFAULT 'ausstehend',
            PRIMARY KEY (provider, account_id, resource, collection_id)
        )""",
    ),
)
