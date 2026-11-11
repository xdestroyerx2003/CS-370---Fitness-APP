"""Storage contract and a working local SQLite implementation."""

from contextlib import contextmanager
from datetime import date
import os
from pathlib import Path
import sqlite3
from typing import Protocol

from calorie_tracker import CalorieEntry, CalorieTracker, normalize_date, validate_profile_id


class CalorieStorageError(Exception):
    """A database or future API error that the page can show to the user."""


class CalorieRepository(Protocol):
    # A future database/API adapter only needs to implement these three methods.
    def get_tracker(self, profile_id: int, day: date) -> CalorieTracker: ...
    def add_entry(self, profile_id: int, day: date, entry: CalorieEntry) -> int: ...
    def delete_entry(self, profile_id: int, day: date, entry_id: int) -> bool: ...


def default_database_path() -> Path:
    # Keep saved data outside the code folder, which may be moved or read-only.
    base = Path(os.environ["LOCALAPPDATA"]) if os.environ.get("LOCALAPPDATA") else Path.home() / ".thrive"
    return base / "Thrive" / "calorie_tracker.sqlite3"


class SQLiteCalorieRepository:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        if str(database_path) == ":memory:":
            raise ValueError("Use a file path; this repository opens a connection per operation.")
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise CalorieStorageError("Could not create the local data folder.") from error
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS calorie_trackers (
                    tracker_id INTEGER PRIMARY KEY,
                    profile_id INTEGER NOT NULL CHECK (profile_id > 0),
                    day TEXT NOT NULL,
                    UNIQUE (profile_id, day)
                );
                CREATE TABLE IF NOT EXISTS calorie_entries (
                    entry_id INTEGER PRIMARY KEY,
                    tracker_id INTEGER NOT NULL REFERENCES calorie_trackers(tracker_id),
                    entry_type TEXT NOT NULL CHECK (entry_type IN ('food', 'exercise')),
                    description TEXT NOT NULL,
                    calories REAL NOT NULL CHECK (calories > 0),
                    category TEXT NOT NULL,
                    exercise_id INTEGER
                );
                CREATE INDEX IF NOT EXISTS calorie_entries_tracker
                    ON calorie_entries(tracker_id);
            """)

    @contextmanager
    def _connect(self):
        # Each operation commits completely or rolls back if it fails.
        connection = None
        try:
            connection = sqlite3.connect(str(self.database_path), timeout=5)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection
        except sqlite3.Error as error:
            raise CalorieStorageError("Could not read or save calorie data. Please try again.") from error
        finally:
            if connection is not None:
                connection.close()

    @staticmethod
    def _tracker_id(connection, profile_id: int, day: date) -> int:
        connection.execute(
            "INSERT OR IGNORE INTO calorie_trackers (profile_id, day) VALUES (?, ?)",
            (profile_id, day.isoformat()),
        )
        row = connection.execute(
            "SELECT tracker_id FROM calorie_trackers WHERE profile_id = ? AND day = ?",
            (profile_id, day.isoformat()),
        ).fetchone()
        return row["tracker_id"]

    def get_tracker(self, profile_id: int, day: date) -> CalorieTracker:
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        with self._connect() as connection:
            tracker_id = self._tracker_id(connection, profile_id, day)
            rows = connection.execute(
                "SELECT * FROM calorie_entries WHERE tracker_id = ? ORDER BY entry_id",
                (tracker_id,),
            ).fetchall()
        entries = [CalorieEntry(
            entry_type=row["entry_type"], description=row["description"],
            calories=row["calories"], category=row["category"],
            entry_id=row["entry_id"], exercise_id=row["exercise_id"],
        ) for row in rows]
        return CalorieTracker(tracker_id, profile_id, day, entries)

    def add_entry(self, profile_id: int, day: date, entry: CalorieEntry) -> int:
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        with self._connect() as connection:
            tracker_id = self._tracker_id(connection, profile_id, day)
            cursor = connection.execute("""
                INSERT INTO calorie_entries
                    (tracker_id, entry_type, description, calories, category, exercise_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (tracker_id, entry.entry_type, entry.description, entry.calories,
                  entry.category, entry.exercise_id))
            return cursor.lastrowid

    def delete_entry(self, profile_id: int, day: date, entry_id: int) -> bool:
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        validate_profile_id(entry_id)
        with self._connect() as connection:
            # Check both profile and date so another user's entry cannot be removed.
            cursor = connection.execute("""
                DELETE FROM calorie_entries WHERE entry_id = ? AND tracker_id IN (
                    SELECT tracker_id FROM calorie_trackers WHERE profile_id = ? AND day = ?
                )
            """, (entry_id, profile_id, day.isoformat()))
            return cursor.rowcount == 1
