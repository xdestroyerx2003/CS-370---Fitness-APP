"""Storage contract and a working local SQLite implementation."""

from contextlib import contextmanager
from datetime import date
import os
from pathlib import Path
import sqlite3
import json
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
    # Keep demo data separate from previous installations.
    return base / "ThriveDemo" / "calorie_tracker.sqlite3"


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
                CREATE TABLE IF NOT EXISTS workout_logs (
                    workout_id INTEGER PRIMARY KEY,
                    entry_id INTEGER NOT NULL UNIQUE REFERENCES calorie_entries(entry_id) ON DELETE CASCADE,
                    exercise_id INTEGER NOT NULL,
                    sets INTEGER NOT NULL, reps INTEGER NOT NULL,
                    load_kg REAL NOT NULL, entered_load REAL NOT NULL,
                    unit TEXT NOT NULL, minutes REAL NOT NULL,
                    rest_seconds INTEGER NOT NULL, body_weight_kg REAL NOT NULL,
                    reference_weight INTEGER NOT NULL, met REAL NOT NULL,
                    model_version TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS custom_foods (
                    recipe_id INTEGER PRIMARY KEY,
                    profile_id INTEGER NOT NULL CHECK(profile_id > 0),
                    name TEXT NOT NULL, yield_servings REAL NOT NULL,
                    image_id TEXT NOT NULL, ingredients_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS custom_foods_profile ON custom_foods(profile_id);
            """)
            # Additive migration: saved v1 workouts and their calories stay intact.
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(workout_logs)")}
            if "set_details_json" not in columns:
                connection.execute("ALTER TABLE workout_logs ADD COLUMN set_details_json TEXT NOT NULL DEFAULT '[]'")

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

    def add_workouts(self, profile_id, day, workouts):
        """Save workout details and burned calories together, or roll back both."""
        from dataclasses import asdict
        from workout_models import WorkoutEstimate
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        if not workouts or not all(isinstance(w, WorkoutEstimate) for w in workouts):
            raise ValueError("Choose at least one valid workout.")
        # CalorieEntry performs the same validation used by manual logs.
        entries = [CalorieEntry("exercise", w.name, w.calories, "Workout", exercise_id=w.exercise_id)
                   for w in workouts]
        saved = []
        with self._connect() as connection:
            tracker_id = self._tracker_id(connection, profile_id, day)
            for workout, entry in zip(workouts, entries):
                cursor = connection.execute("""INSERT INTO calorie_entries
                    (tracker_id, entry_type, description, calories, category, exercise_id)
                    VALUES (?, ?, ?, ?, ?, ?)""", (tracker_id, "exercise", entry.description,
                    entry.calories, "Workout", workout.exercise_id))
                values = asdict(workout)
                values.pop("calories")
                values.pop("name")
                values["set_details_json"] = json.dumps(values.pop("set_details"))
                values["entry_id"] = cursor.lastrowid
                columns = ", ".join(values)
                placeholders = ", ".join("?" for _ in values)
                # Column names come only from our dataclass, never from user input.
                result = connection.execute(f"INSERT INTO workout_logs ({columns}) VALUES ({placeholders})",
                                            tuple(values.values()))
                saved.append(result.lastrowid)
        return saved

    def get_workouts(self, profile_id, day):
        from workout_models import WorkoutEstimate, WorkoutLog, WorkoutSet
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        with self._connect() as connection:
            rows = connection.execute("""SELECT w.*, e.description, e.calories FROM workout_logs w
                JOIN calorie_entries e ON e.entry_id = w.entry_id
                JOIN calorie_trackers t ON t.tracker_id = e.tracker_id
                WHERE t.profile_id = ? AND t.day = ? ORDER BY w.workout_id""",
                (profile_id, day.isoformat())).fetchall()
        result = []
        for row in rows:
            details = tuple(WorkoutSet(**s) for s in json.loads(row["set_details_json"]))
            if not details and row["sets"]:
                # Old uniform-set records can be displayed as individual rows
                # without changing the estimate originally saved for that day.
                details = tuple(WorkoutSet(row["reps"], row["load_kg"], row["entered_load"], row["unit"]) for _ in range(row["sets"]))
            result.append(WorkoutLog(row["workout_id"], row["entry_id"], WorkoutEstimate(
            row["exercise_id"], row["description"], row["sets"], row["reps"], row["load_kg"],
            row["entered_load"], row["unit"], row["minutes"], row["rest_seconds"], row["body_weight_kg"],
            bool(row["reference_weight"]), row["calories"], row["met"], row["model_version"], details)))
        return result

    def delete_workout(self, profile_id, day, workout_id):
        profile_id, day = validate_profile_id(profile_id), normalize_date(day)
        validate_profile_id(workout_id)
        with self._connect() as connection:
            # Deleting the calorie entry cascades to the linked workout metadata.
            cursor = connection.execute("""DELETE FROM calorie_entries WHERE entry_id IN (
                SELECT w.entry_id FROM workout_logs w
                JOIN calorie_entries e ON e.entry_id = w.entry_id
                JOIN calorie_trackers t ON t.tracker_id = e.tracker_id
                WHERE w.workout_id = ? AND t.profile_id = ? AND t.day = ?
            )""", (workout_id, profile_id, day.isoformat()))
            return cursor.rowcount == 1

    def save_recipe(self, recipe):
        from dataclasses import asdict
        from recipe_models import Recipe
        if not isinstance(recipe, Recipe): raise ValueError("Choose a valid custom food.")
        payload = json.dumps([asdict(i) for i in recipe.ingredients])
        values = (recipe.name, recipe.yield_servings, recipe.image_id, payload)
        with self._connect() as connection:
            if recipe.recipe_id is not None:
                updated = connection.execute("""UPDATE custom_foods SET name=?, yield_servings=?,
                    image_id=?, ingredients_json=? WHERE recipe_id=? AND profile_id=?""",
                    (*values, recipe.recipe_id, recipe.profile_id))
                if not updated.rowcount: raise ValueError("This food is no longer available for this profile.")
                return recipe.recipe_id
            cursor = connection.execute("""INSERT INTO custom_foods
                (name, yield_servings, image_id, ingredients_json, profile_id) VALUES (?,?,?,?,?)""", (*values, recipe.profile_id))
            return cursor.lastrowid

    @staticmethod
    def _read_recipe(row):
        from recipe_models import Recipe, Ingredient
        return Recipe(row["recipe_id"], row["profile_id"], row["name"], row["yield_servings"], row["image_id"],
                      tuple(Ingredient(**item) for item in json.loads(row["ingredients_json"])))

    def get_recipes(self, profile_id):
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM custom_foods WHERE profile_id=? ORDER BY recipe_id", (validate_profile_id(profile_id),)).fetchall()
        return [self._read_recipe(row) for row in rows]

    def get_recipe(self, profile_id, recipe_id):
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM custom_foods WHERE profile_id=? AND recipe_id=?",
                                     (validate_profile_id(profile_id), validate_profile_id(recipe_id))).fetchone()
        return self._read_recipe(row) if row else None

    def delete_recipe(self, profile_id, recipe_id):
        # Historical logs retain their name and calorie snapshot after deletion.
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM custom_foods WHERE profile_id=? AND recipe_id=?",
                                        (validate_profile_id(profile_id), validate_profile_id(recipe_id)))
            return cursor.rowcount == 1
