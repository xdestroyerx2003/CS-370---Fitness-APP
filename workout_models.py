"""Workout records and an explicitly approximate classroom calorie model."""

from dataclasses import dataclass
import math
from calorie_tracker import positive_number
from preset_catalog import ExercisePreset

POUNDS_PER_KG = 2.2046226218487757
REFERENCE_BODY_KG = 75.0
ESTIMATOR_VERSION = "classroom-met-sets-v2"


def to_kg(value, unit):
    if unit not in ("kg", "lb"):
        raise ValueError("Choose kg or lb.")
    if isinstance(value, bool):
        raise ValueError("Choose a valid lifted weight.")
    try:
        amount = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Choose a valid lifted weight.") from None
    kg = amount if unit == "kg" else amount / POUNDS_PER_KG
    if not math.isfinite(kg) or not 0 <= kg <= 500:
        raise ValueError("Lifted weight must be between 0 and 500 kg (or its lb equivalent).")
    return kg


def weight_options(unit):
    if unit not in ("kg", "lb"):
        raise ValueError("Choose kg or lb.")
    return tuple(range(0, 301 if unit == "kg" else 661, 5))


def whole_number(value, label, minimum, maximum):
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"Choose a valid {label.lower()}.") from None
    if isinstance(value, bool) or not math.isfinite(number) or not number.is_integer() or not minimum <= number <= maximum:
        raise ValueError(f"{label} must be a whole number from {minimum} to {maximum}.")
    return int(number)


@dataclass(frozen=True)
class WorkoutSet:
    """One completed set, including exactly the units the user recorded."""
    reps: int
    load_kg: float
    entered_load: float
    unit: str


@dataclass(frozen=True)
class WorkoutEstimate:
    exercise_id: int
    name: str
    sets: int
    reps: int
    load_kg: float
    entered_load: float
    unit: str
    minutes: float
    rest_seconds: int
    body_weight_kg: float
    reference_weight: bool
    calories: float
    met: float
    model_version: str = ESTIMATOR_VERSION
    set_details: tuple[WorkoutSet, ...] = ()

    @property
    def total_reps(self):
        return sum(s.reps for s in self.set_details) if self.set_details else self.sets * self.reps

    @property
    def varied_reps(self):
        return len({s.reps for s in self.set_details}) > 1

    @property
    def varied_load(self):
        return len({(s.entered_load, s.unit) for s in self.set_details}) > 1


@dataclass(frozen=True)
class WorkoutLog:
    workout_id: int
    entry_id: int
    estimate: WorkoutEstimate


def estimate_workout(exercise: ExercisePreset, *, sets=3, reps=10, load=0,
                     unit="kg", minutes=None, rest_seconds=60, body_weight_kg=None,
                     set_entries=None):
    """Return a demo estimate, not a measurement or a validated per-lift equation.

    Sets/reps assume 3 seconds per repetition. Total time includes rests between
    sets. The small load multiplier is a declared school-project heuristic; the
    Compendium supplies broad MET references, not this load-sensitive equation.
    """
    reference = body_weight_kg is None
    body = REFERENCE_BODY_KG if reference else positive_number(body_weight_kg, "Bodyweight")
    if not 20 <= body <= 350:
        raise ValueError("Bodyweight must be between 20 and 350 kg.")
    details = ()
    if exercise.kind == "timed":
        duration = positive_number(exercise.minutes if minutes is None else minutes, "Minutes")
        if duration > 300:
            raise ValueError("Duration must be at most 300 minutes.")
        sets, reps, load_kg, entered_load, rest = 0, 0, 0.0, 0.0, 0
        to_kg(0, unit)
        energy_minutes = duration
    else:
        rest = whole_number(rest_seconds, "Rest seconds", 0, 300)
        if set_entries is None:
            # Preserve the original service API for teammates using uniform sets.
            count = whole_number(sets, "Sets", 1, 20)
            set_entries = [dict(reps=reps, load=load, unit=unit) for _ in range(count)]
        if not isinstance(set_entries, (list, tuple)) or not 1 <= len(set_entries) <= 20:
            raise ValueError("Add between 1 and 20 sets.")
        parsed = []
        for index, row in enumerate(set_entries, 1):
            if not isinstance(row, dict): raise ValueError(f"Set {index} must have reps and weight.")
            set_unit = row.get("unit", unit)
            set_load = row.get("load", 0)
            kg = to_kg(set_load, set_unit)
            parsed.append(WorkoutSet(whole_number(row.get("reps"), f"Set {index} reps", 1, 100), kg, float(set_load), set_unit))
        details = tuple(parsed)
        sets = len(details)
        # These summary fields are zero when values vary; set_details is authoritative.
        reps = details[0].reps if len({s.reps for s in details}) == 1 else 0
        same_load = len({(s.entered_load, s.unit) for s in details}) == 1
        load_kg = details[0].load_kg if same_load else 0.0
        entered_load = details[0].entered_load if same_load else 0.0
        unit = details[0].unit
        rest_minutes = max(sets - 1, 0) * rest / 60
        duration = sum(s.reps for s in details) * 3 / 60 + rest_minutes
        # Each set contributes separately. The demo load factor applies only to
        # estimated work time, not the rests between sets. It is not validated.
        energy_minutes = rest_minutes + sum(s.reps * 3 / 60 * (1 + .15 * min(s.load_kg / body, 2)) for s in details)
    calories = round(exercise.met * 3.5 * body / 200 * energy_minutes, 2)
    return WorkoutEstimate(exercise.id, exercise.name, sets, reps, load_kg,
                           entered_load, unit, round(duration, 4), rest, body,
                           reference, calories, exercise.met, ESTIMATOR_VERSION, details)
