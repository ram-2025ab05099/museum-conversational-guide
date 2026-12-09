"""SQLite storage for visitor interests."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv


APPLICATION_DIR = Path(__file__).resolve().parents[1]
load_dotenv(APPLICATION_DIR / ".env")


class VisitorInterestStore:
    def __init__(self, db_path: str | Path | None = None):
        configured = Path(db_path or os.getenv("SQLITE_DB_PATH", "datasets/visitor_interests.sqlite3"))
        self.db_path = configured if configured.is_absolute() else APPLICATION_DIR / configured
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS visitor_interests (
                    visitor_id TEXT NOT NULL,
                    interest TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (visitor_id, interest)
                )
            """)

    def save_interest(self, visitor_id: str, interest: str) -> None:
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO visitor_interests (visitor_id, interest) VALUES (?, ?)",
                (visitor_id, interest),
            )
            connection.commit()

    def get_interests(self, visitor_id: str) -> list[str]:
        with closing(sqlite3.connect(self.db_path)) as connection:
            rows = connection.execute(
                "SELECT interest FROM visitor_interests WHERE visitor_id = ? ORDER BY created_at, rowid",
                (visitor_id,),
            ).fetchall()
        return [row[0] for row in rows]

    def clear_interests(self, visitor_id: str) -> None:
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.execute("DELETE FROM visitor_interests WHERE visitor_id = ?", (visitor_id,))
            connection.commit()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "memory_test.sqlite3"
        store = VisitorInterestStore(path)
        store.save_interest("demo-visitor", "bronze sculpture")
        store.save_interest("demo-visitor", "textiles")
        store.save_interest("demo-visitor", "bronze sculpture")
        print("Saved interests:", store.get_interests("demo-visitor"))
        reopened = VisitorInterestStore(path)
        print("After reopening:", reopened.get_interests("demo-visitor"))
        assert reopened.get_interests("demo-visitor") == ["bronze sculpture", "textiles"]
        reopened.clear_interests("demo-visitor")
        print("After clearing:", reopened.get_interests("demo-visitor"))
