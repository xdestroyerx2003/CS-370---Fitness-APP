"""Calorie data and calculations. This file does not depend on Tkinter or a database."""

from dataclasses import dataclass
from datetime import date as Date
import math


def validate_profile_id(profile_id: int) -> int:
    # A real profile ID will come from the login / fitness profile code later.
    if isinstance(profile_id, bool) or not isinstance(profile_id, int) or profile_id < 1:
        raise ValueError("The fitness profile ID must be a positive integer.")
    return profile_id


def normalize_date(value: Date | str) -> Date:
    if type(value) is Date:
        return value
    if isinstance(value, str):
        try:
            parsed = Date.fromisoformat(value)
            if parsed.isoformat() == value:
                return parsed
        except ValueError:
            pass
    raise ValueError("Enter a valid date as YYYY-MM-DD, such as 2026-11-10.")


def positive_number(value: float | str, label: str = "Calories") -> float:
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"{label} must be a positive number.") from None
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be a positive, finite number.")
    return number


@dataclass(frozen=True)
class CalorieEntry:
    """One food item or exercise log. Its ID is assigned by the repository."""

    entry_type: str
    description: str
    calories: float
    category: str = "Other"
    entry_id: int | None = None
    exercise_id: int | None = None

    def __post_init__(self):
        if self.entry_type not in ("food", "exercise"):
            raise ValueError("Entry type must be food or exercise.")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("Enter a food or exercise name.")
        if len(self.description.strip()) > 80:
            raise ValueError("Keep the name to 80 characters or fewer.")
        if not isinstance(self.category, str) or not 1 <= len(self.category.strip()) <= 30:
            raise ValueError("Choose a category of 1 to 30 characters.")
        calories = round(positive_number(self.calories), 2)
        if calories < 0.01:
            raise ValueError("Enter at least 0.01 calories.")
        if calories > 1_000_000_000:
            raise ValueError("Keep each entry at or below 1,000,000,000 calories.")
        if self.entry_id is not None:
            validate_profile_id(self.entry_id)
        if self.exercise_id is not None:
            validate_profile_id(self.exercise_id)
            if self.entry_type != "exercise":
                raise ValueError("Only exercise entries can link to an exercise.")
        object.__setattr__(self, "description", self.description.strip())
        object.__setattr__(self, "category", self.category.strip())
        object.__setattr__(self, "calories", calories)


class CalorieTracker:
    """One day's tracker for one Fitness Profile, using the UML method names."""

    def __init__(self, trackerID: int, profileID: int, date: Date | str, entries=()):
        self.trackerID = trackerID
        self.profileID = validate_profile_id(profileID)
        self.date = normalize_date(date)
        self._entries = list(entries)

    @property
    def entries(self) -> tuple[CalorieEntry, ...]:
        # Return a read-only view so callers cannot accidentally change the log.
        return tuple(self._entries)

    @property
    def caloriesConsumed(self) -> float:
        return round(math.fsum(e.calories for e in self._entries if e.entry_type == "food"), 2)

    @property
    def caloriesBurned(self) -> float:
        return round(math.fsum(e.calories for e in self._entries if e.entry_type == "exercise"), 2)

    def logFood(self, calories: float, description: str = "Food", category: str = "Other") -> CalorieEntry:
        entry = CalorieEntry("food", description, calories, category)
        self._entries.append(entry)
        return entry

    def logBurned(self, calories: float, description: str = "Exercise",
                  exercise_id: int | None = None) -> CalorieEntry:
        entry = CalorieEntry("exercise", description, calories, "Exercise", exercise_id=exercise_id)
        self._entries.append(entry)
        return entry

    def calculateNetCalories(self) -> float:
        # A negative result is allowed when logged exercise exceeds logged food.
        return round(self.caloriesConsumed - self.caloriesBurned, 2)

    def to_dict(self) -> dict:
        """A small summary that the home dashboard or goals module can use."""
        return {
            "trackerID": self.trackerID,
            "profileID": self.profileID,
            "date": self.date.isoformat(),
            "caloriesConsumed": self.caloriesConsumed,
            "caloriesBurned": self.caloriesBurned,
            "netCalories": self.calculateNetCalories(),
        }
