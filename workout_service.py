"""Backend-friendly workout operations, shared by the dashboard and tracker."""

from datetime import date
from typing import Protocol
from calorie_tracker import normalize_date, validate_profile_id
from preset_catalog import EXERCISE_BY_ID, ROUTINE_BY_ID
from workout_models import WorkoutEstimate, WorkoutLog, estimate_workout


class WorkoutRepository(Protocol):
    def add_workouts(self, profile_id: int, day: date, workouts: list[WorkoutEstimate]) -> list[int]: ...
    def get_workouts(self, profile_id: int, day: date) -> list[WorkoutLog]: ...
    def delete_workout(self, profile_id: int, day: date, workout_id: int) -> bool: ...


class WorkoutService:
    def __init__(self, repository: WorkoutRepository, body_weight_provider=None):
        self.repository = repository
        # Later supply a callable returning the real profile's weight in kg.
        # None means the UI must identify the 75 kg reference assumption.
        self.body_weight_provider = body_weight_provider

    def preview(self, profile_id, exercise_id, **choices):
        validate_profile_id(profile_id)
        if exercise_id not in EXERCISE_BY_ID:
            raise ValueError("Choose an exercise from the library.")
        body = self.body_weight_provider(profile_id) if self.body_weight_provider else None
        return estimate_workout(EXERCISE_BY_ID[exercise_id], body_weight_kg=body, **choices)

    def log_exercise(self, profile_id, day, exercise_id, **choices):
        estimate = self.preview(profile_id, exercise_id, **choices)
        return self.repository.add_workouts(profile_id, normalize_date(day), [estimate])[0]

    def preview_routine(self, profile_id, routine_id, exercise_choices=None, **choices):
        if routine_id not in ROUTINE_BY_ID:
            raise ValueError("Choose a preset routine.")
        exercise_choices = exercise_choices or {}
        result = []
        for exercise_id in ROUTINE_BY_ID[routine_id].exercises:
            selected = {k: v for k, v in choices.items() if k != "minutes"}
            selected.update(exercise_choices.get(exercise_id, {}))
            result.append(self.preview(profile_id, exercise_id, **selected))
        return result

    def log_routine(self, profile_id, day, routine_id, exercise_choices=None, **choices):
        # Validate every exercise first; storage saves the entire routine atomically.
        estimates = self.preview_routine(profile_id, routine_id, exercise_choices=exercise_choices, **choices)
        return self.repository.add_workouts(profile_id, normalize_date(day), estimates)

    def get_workouts(self, profile_id, day):
        return self.repository.get_workouts(validate_profile_id(profile_id), normalize_date(day))

    def delete_workout(self, profile_id, day, workout_id):
        return self.repository.delete_workout(validate_profile_id(profile_id), normalize_date(day),
                                               validate_profile_id(workout_id))
