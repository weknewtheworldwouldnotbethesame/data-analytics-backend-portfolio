"""Validated, parameterized storage shared by the terminal and web interfaces."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import secrets
import sqlite3
import time
import unicodedata

from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "instance" / "tickets.sqlite3"
ROLES = ("client", "worker", "manager")
STATUSES = ("New", "In Progress", "Escalated to Manager", "Closed")


def username_value(value):
    """Allow a bounded ASCII identifier, normalized to lowercase."""
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,31}", value):
        raise ValueError("Username must be 3–32 letters, numbers or underscores; start with a letter.")
    return value


def text_value(value, label, maximum):
    """Normalize text and reject terminal control/bidi characters; HTML is encoded on output."""
    value = unicodedata.normalize("NFC", value).strip()
    if not 1 <= len(value) <= maximum:
        raise ValueError(f"{label} must contain 1–{maximum} characters.")
    if any(unicodedata.category(char).startswith("C") for char in value):
        raise ValueError(f"{label} cannot contain control characters or newlines.")
    return value


def password_value(value):
    # Long passphrases allowed; no trimming or silent truncation of passwords.
    if not 15 <= len(value) <= 128 or value.isspace():
        raise ValueError("Password must contain 15–128 characters and not be only spaces.")
    if value.casefold() in {"passwordpassword", "123456789012345", "qwertyuiopasdfgh"}:
        raise ValueError("Choose a less common password.")
    return value


def ticket_id_value(value):
    value = str(value)
    if not re.fullmatch(r"[1-9][0-9]{0,8}", value):
        raise ValueError("Ticket ID must be a positive number of at most 9 digits.")
    return int(value)


def terminal_text(value):
    """Escape untrusted controls even if a database was manually edited."""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c).startswith("C") else c
                   for c in str(value))


class TicketStore:
    def __init__(self, path=DATABASE):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.dummy_hash = generate_password_hash(secrets.token_urlsafe(32), method="scrypt")
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY, password_hash TEXT NOT NULL,
                    user_type TEXT NOT NULL CHECK(user_type IN ('client','worker','manager')));
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_name TEXT NOT NULL REFERENCES users(username),
                    title TEXT NOT NULL, description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'New',
                    assigned_to TEXT NOT NULL DEFAULT 'Unassigned',
                    created_date TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '');
                CREATE TABLE IF NOT EXISTS attempts (
                    bucket TEXT PRIMARY KEY, failures INTEGER NOT NULL, started REAL NOT NULL);
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_user(self, username, password, role="client"):
        username = username_value(username)
        password_value(password)
        if role not in ROLES:
            raise ValueError("Unknown role.")
        password_hash = generate_password_hash(password, method="scrypt")
        try:
            with self.connection() as db:
                db.execute("INSERT INTO users VALUES (?, ?, ?)", (username, password_hash, role))
        except sqlite3.IntegrityError:
            raise ValueError("Username is unavailable.") from None

    def user(self, username):
        with self.connection() as db:
            row = db.execute("SELECT username, user_type FROM users WHERE username = ?",
                             (username,)).fetchone()
        return dict(row) if row else None

    def authenticate(self, username, password, source="terminal"):
        """Persist a 5-failure/15-minute limit per username AND source across restarts."""
        if len(username) > 128 or len(password) > 128:
            return None
        username = username.strip().lower()
        buckets = [hashlib.sha256(v.encode()).hexdigest()
                   for v in ("user:" + username, "source:" + source)]
        now = time.time()
        with self.connection() as db:
            # Serialize read/check/write so concurrent attempts cannot bypass the limit.
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM attempts WHERE started <= ?", (now - 900,))
            for bucket in buckets:
                row = db.execute("SELECT failures FROM attempts WHERE bucket = ?", (bucket,)).fetchone()
                if row and row["failures"] >= 5:
                    return None
            user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            valid = check_password_hash(user["password_hash"] if user else self.dummy_hash, password)
            if user and valid:
                for bucket in buckets:
                    db.execute("DELETE FROM attempts WHERE bucket = ?", (bucket,))
                return {"username": user["username"], "user_type": user["user_type"]}
            for bucket in buckets:
                db.execute("""INSERT INTO attempts VALUES (?, 1, ?)
                    ON CONFLICT(bucket) DO UPDATE SET failures = failures + 1""", (bucket, now))
        return None

    def _actor(self, username):
        user = self.user(username)
        if not user:
            raise PermissionError("Sign in required.")
        return user

    def list_tickets(self, username):
        actor = self._actor(username)
        with self.connection() as db:
            if actor["user_type"] == "client":
                rows = db.execute("SELECT * FROM tickets WHERE client_name = ? ORDER BY ticket_id",
                                  (username,)).fetchall()
            else:
                rows = db.execute("SELECT * FROM tickets ORDER BY ticket_id").fetchall()
        return [dict(row) for row in rows]

    def get_ticket(self, username, ticket_id):
        actor = self._actor(username)
        with self.connection() as db:
            row = db.execute("SELECT * FROM tickets WHERE ticket_id = ?",
                             (ticket_id_value(ticket_id),)).fetchone()
        if not row or (actor["user_type"] == "client" and row["client_name"] != username):
            # Same response for missing and forbidden objects avoids revealing their existence.
            raise LookupError("Ticket not found.")
        return dict(row)

    def create_ticket(self, username, title, description):
        actor = self._actor(username)
        if actor["user_type"] != "client":
            raise PermissionError("Only clients can create tickets.")
        title = text_value(title, "Title", 120)
        description = text_value(description, "Description", 2000)
        with self.connection() as db:
            cursor = db.execute("""INSERT INTO tickets(client_name, title, description, created_date)
                VALUES (?, ?, ?, ?)""", (username, title, description,
                                        datetime.now(timezone.utc).isoformat(timespec="seconds")))
            return cursor.lastrowid

    def update_ticket(self, username, ticket_id, status, note):
        actor = self._actor(username)
        if actor["user_type"] not in ("worker", "manager"):
            raise PermissionError("Staff access required.")
        if status not in STATUSES:
            raise ValueError("Choose a valid status.")
        note = text_value(note, "Note", 1000)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tickets WHERE ticket_id = ?",
                             (ticket_id_value(ticket_id),)).fetchone()
            if not row:
                raise LookupError("Ticket not found.")
            if row["status"] == "Escalated to Manager" and actor["user_type"] != "manager":
                raise PermissionError("A manager must handle escalated tickets.")
            notes = (row["notes"] + " | " if row["notes"] else "") + username + ": " + note
            if len(notes) > 10000:
                raise ValueError("Ticket note limit reached.")
            db.execute("UPDATE tickets SET status = ?, notes = ?, assigned_to = ? WHERE ticket_id = ?",
                       (status, notes, username, int(ticket_id)))
