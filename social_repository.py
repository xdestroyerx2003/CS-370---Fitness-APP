"""Local SQLite storage for profiles and friend lists (same database file as the trackers)."""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sqlite3

from calorie_repository import CalorieStorageError
from social_models import MemberProfile

# Demo people everyone can add. Their IDs start high so real profile IDs never collide.
SAMPLE_PROFILES = (
    (9001, "John Doe", "Just getting started. Short walks, light lifting and a lot of meal prep.", 1, "Walking and meal prep", 4),
    (9002, "LeBron James", "Basketball fan. Conditioning, strength days and pickup games.", 5, "Conditioning", 21),
    (9003, "Batman", "Night workouts only. Cardio, grappling and a strict no-sugar rule.", 7, "Night cardio", 60),
    (9004, "Nathan Agustin", "Thrive team member. Gym on weekdays, debugging on weekends.", 3, "Strength training", 12),
    (9005, "Rigil Cabuhay", "Thrive team member. Logs every meal and every workout.", 1, "Meal tracking", 9),
    (9006, "David Fajardo", "Running to clear my head, lifting to stay balanced.", 4, "Running", 15),
    (9007, "Conner Martin", "Trying a new workout routine every week.", 6, "Mixed routines", 7),
)


class SocialRepository:
    def __init__(self, database_path):
        self.database_path = Path(database_path)
        self.avatar_dir = self.database_path.parent / "avatars"
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise CalorieStorageError("Could not create the local data folder.") from error
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS member_profiles (
                    profile_id INTEGER PRIMARY KEY CHECK (profile_id > 0),
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    bio TEXT NOT NULL DEFAULT '',
                    avatar_color INTEGER NOT NULL DEFAULT 0,
                    avatar_file TEXT,
                    focus TEXT NOT NULL DEFAULT '',
                    streak INTEGER,
                    is_sample INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS friendships (
                    profile_id INTEGER NOT NULL,
                    friend_id INTEGER NOT NULL,
                    added_at TEXT NOT NULL,
                    PRIMARY KEY (profile_id, friend_id),
                    CHECK (profile_id <> friend_id)
                );
            """)
            for pid, name, bio, color, focus, streak in SAMPLE_PROFILES:
                connection.execute(
                    "INSERT OR IGNORE INTO member_profiles "
                    "(profile_id, username, bio, avatar_color, focus, streak, is_sample) VALUES (?,?,?,?,?,?,1)",
                    (pid, name, bio, color, focus, streak))

    @contextmanager
    def _connect(self):
        connection = None
        try:
            connection = sqlite3.connect(str(self.database_path), timeout=5)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection
        except sqlite3.Error as error:
            raise CalorieStorageError("Could not read or save profile data. Please try again.") from error
        finally:
            if connection is not None:
                connection.close()

    @staticmethod
    def _profile(row) -> MemberProfile:
        return MemberProfile(row["profile_id"], row["username"], row["bio"], row["avatar_color"],
                             row["avatar_file"], row["focus"], row["streak"], bool(row["is_sample"]))

    def get(self, profile_id):
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM member_profiles WHERE profile_id = ?", (profile_id,)).fetchone()
        return self._profile(row) if row else None

    def username_taken(self, username, except_id=None):
        with self._connect() as connection:
            row = connection.execute("SELECT profile_id FROM member_profiles WHERE username = ?", (username,)).fetchone()
        return row is not None and row["profile_id"] != except_id

    def create(self, profile_id, username):
        with self._connect() as connection:
            connection.execute("INSERT OR IGNORE INTO member_profiles (profile_id, username) VALUES (?, ?)",
                               (profile_id, username))

    def update(self, profile_id, username, bio, avatar_color, avatar_file):
        try:
            with self._connect() as connection:
                connection.execute(
                    "UPDATE member_profiles SET username=?, bio=?, avatar_color=?, avatar_file=? WHERE profile_id=?",
                    (username, bio, avatar_color, avatar_file, profile_id))
        except CalorieStorageError as error:
            # A second window could claim the name between our check and this save.
            if isinstance(error.__cause__, sqlite3.IntegrityError):
                raise ValueError("That username is already taken.") from error
            raise

    def others(self, profile_id):
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM member_profiles WHERE profile_id <> ? ORDER BY username",
                                      (profile_id,)).fetchall()
        return [self._profile(r) for r in rows]

    def friends(self, profile_id):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT m.* FROM friendships f JOIN member_profiles m ON m.profile_id = f.friend_id "
                "WHERE f.profile_id = ? ORDER BY m.username", (profile_id,)).fetchall()
        return [self._profile(r) for r in rows]

    def add_friend(self, profile_id, friend_id):
        with self._connect() as connection:
            connection.execute("INSERT OR IGNORE INTO friendships (profile_id, friend_id, added_at) VALUES (?,?,?)",
                               (profile_id, friend_id, datetime.now().isoformat(timespec="seconds")))

    def remove_friend(self, profile_id, friend_id):
        with self._connect() as connection:
            return connection.execute("DELETE FROM friendships WHERE profile_id=? AND friend_id=?",
                                      (profile_id, friend_id)).rowcount > 0
