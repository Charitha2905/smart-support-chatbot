import sqlite3
from contextlib import contextmanager
from app.core.config import DATABASE_PATH


@contextmanager
def connect():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
          full_name TEXT NOT NULL, password_hash TEXT NOT NULL,
          role TEXT NOT NULL DEFAULT 'customer' CHECK(role IN ('customer','admin')),
          created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS conversations (
          id TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id), customer_name TEXT, customer_email TEXT,
          created_at TEXT NOT NULL DEFAULT (datetime('now')), updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS messages (
          id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
          role TEXT NOT NULL CHECK(role IN ('user','assistant','system')), content TEXT NOT NULL,
          confidence REAL, sources TEXT NOT NULL DEFAULT '', reference_text TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS tickets (
          id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_key TEXT UNIQUE, user_id INTEGER REFERENCES users(id),
          conversation_id TEXT REFERENCES conversations(id), customer_name TEXT, customer_email TEXT,
          subject TEXT NOT NULL, description TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','resolved','closed')),
          priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('low','normal','high','urgent')),
          created_at TEXT NOT NULL DEFAULT (datetime('now')), updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id,id);
        CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status,created_at);
        CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id,updated_at);
        """)
        # Migrate the original single-user demo database in place.
        for table, name, definition in [
          ("conversations", "user_id", "INTEGER REFERENCES users(id)"),
          ("messages", "confidence", "REAL"), ("messages", "sources", "TEXT NOT NULL DEFAULT ''"),
          ("messages", "reference_text", "TEXT NOT NULL DEFAULT '[]'"),
          ("tickets", "ticket_key", "TEXT"), ("tickets", "user_id", "INTEGER REFERENCES users(id)"),
          ("tickets", "priority", "TEXT NOT NULL DEFAULT 'normal'"),
          ("tickets", "updated_at", "TEXT")]:
            columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
            if name not in columns:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
        rows = db.execute("SELECT id FROM tickets WHERE ticket_key IS NULL").fetchall()
        for row in rows:
            db.execute("UPDATE tickets SET ticket_key=? WHERE id=?", (f"ACM-{row['id']:06d}", row["id"]))
        db.execute("UPDATE tickets SET updated_at=COALESCE(updated_at,created_at,datetime('now'))")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_ticket_key ON tickets(ticket_key)")


def as_dict(row):
    return dict(row) if row else None
