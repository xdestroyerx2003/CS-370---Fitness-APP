"""The page, workouts, and dashboard all use this shared service."""

from datetime import date

from calorie_repository import CalorieRepository
from calorie_tracker import CalorieTracker, normalize_date, positive_number, validate_profile_id


class CalorieTrackerService:
    def __init__(self, repository: CalorieRepository):
        self.repository = repository

    def get_tracker(self, profile_id: int, day: date | str) -> CalorieTracker:
        return self.repository.get_tracker(validate_profile_id(profile_id), normalize_date(day))

    def log_food(self, profile_id: int, day: date | str, description: str,
                 calories: float | str, category: str = "Other") -> int:
        # The model checks the data before anything is written to storage.
        tracker = CalorieTracker(0, profile_id, day)
        entry = tracker.logFood(calories, description, category)
        return self.repository.add_entry(profile_id, tracker.date, entry)

    def log_burned(self, profile_id: int, day: date | str, description: str,
                   calories: float | str, exercise_id: int | None = None) -> int:
        tracker = CalorieTracker(0, profile_id, day)
        entry = tracker.logBurned(calories, description, exercise_id)
        return self.repository.add_entry(profile_id, tracker.date, entry)

    def log_workout(self, profile_id: int, day: date | str, exercise_id: int,
                    name: str, minutes: float, calories_per_minute: float) -> int:
        # The workout module supplies its exercise's own caloriesPerMinute value.
        validate_profile_id(exercise_id)
        duration = positive_number(minutes, "Minutes")
        rate = positive_number(calories_per_minute, "Calories per minute")
        return self.log_burned(profile_id, day, name, duration * rate, exercise_id)

    def delete_entry(self, profile_id: int, day: date | str, entry_id: int) -> bool:
        return self.repository.delete_entry(
            validate_profile_id(profile_id), normalize_date(day), validate_profile_id(entry_id)
        )

    def get_summary(self, profile_id: int, day: date | str) -> dict:
        return self.get_tracker(profile_id, day).to_dict()

    def log_preset_food(self, profile_id, day, food_id, servings=1, meal="Snack"):
        from preset_catalog import FOOD_BY_ID, MEALS
        if food_id not in FOOD_BY_ID:
            raise ValueError("Choose a food from the library.")
        if meal not in MEALS:
            raise ValueError("Choose a meal.")
        amount = positive_number(servings, "Servings")
        if amount > 20:
            raise ValueError("Log at most 20 servings at a time.")
        food = FOOD_BY_ID[food_id]
        name = f"{food.name} ({amount:g} serving{'s' if amount != 1 else ''})"
        return self.log_food(profile_id, day, name, food.calories * amount, meal)

    def log_recipe(self, profile_id, day, recipe_id, servings=1, meal="Snack"):
        from preset_catalog import MEALS
        profile_id = validate_profile_id(profile_id)
        recipe = self.repository.get_recipe(profile_id, validate_profile_id(recipe_id))
        if recipe is None: raise ValueError("That custom food no longer exists. Refresh the library.")
        if meal not in MEALS: raise ValueError("Choose a meal.")
        amount = positive_number(servings, "Servings")
        if amount > 20: raise ValueError("Log at most 20 servings at a time.")
        return self.log_food(profile_id, day, f"{recipe.name} ({amount:g} serving{'s' if amount != 1 else ''})", recipe.calories * amount, meal)
