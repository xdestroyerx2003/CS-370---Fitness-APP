"""Run with: python -m unittest discover -s tests -v"""

from datetime import date, timedelta
import math
from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile
import unittest
from calorie_repository import SQLiteCalorieRepository, CalorieStorageError
from calorie_service import CalorieTrackerService
from preset_catalog import FOODS, FOOD_BY_ID, EXERCISE_BY_ID, ROUTINES
from workout_models import estimate_workout, weight_options, POUNDS_PER_KG
from workout_service import WorkoutService


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "test.sqlite3"
        self.repository = SQLiteCalorieRepository(self.db)
        self.calories = CalorieTrackerService(self.repository)
        self.workouts = WorkoutService(self.repository)
        self.day = date(2026, 11, 18)

    def tearDown(self):
        self.temp.cleanup()

    def test_food_servings_and_meal_saved(self):
        food = FOODS[0]
        self.calories.log_preset_food(1, self.day, food.id, 1.5, "Lunch")
        tracker = self.calories.get_tracker(1, self.day)
        self.assertEqual(tracker.caloriesConsumed, food.calories * 1.5)
        self.assertEqual(tracker.entries[0].category, "Lunch")
        self.assertIn("1.5 servings", tracker.entries[0].description)

    def test_catalog_has_unique_ids_positive_values_and_valid_routines(self):
        self.assertEqual(len(FOODS), len(FOOD_BY_ID))
        self.assertGreaterEqual(len(FOODS), 40)
        self.assertTrue(all(math.isfinite(f.calories) and f.calories > 0 for f in FOODS))
        for routine in ROUTINES:
            self.assertTrue(all(i in EXERCISE_BY_ID for i in routine.exercises))

    def test_bad_food_input_leaves_no_entries(self):
        for amount in (-1, 0, True, "nan", "inf", "", 21):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.calories.log_preset_food(1, self.day, FOODS[0].id, amount)
        with self.assertRaises(ValueError): self.calories.log_preset_food(1, self.day, "missing")
        with self.assertRaises(ValueError): self.calories.log_preset_food(1, self.day, FOODS[0].id, meal="missing")
        self.assertEqual(self.calories.get_tracker(1, self.day).entries, ())

    def test_workout_and_calorie_record_are_linked(self):
        self.workouts.log_exercise(1, self.day, 101, sets=4, reps=12, load=50)
        log = self.workouts.get_workouts(1, self.day)[0]
        tracker = self.calories.get_tracker(1, self.day)
        self.assertEqual(tracker.caloriesBurned, log.estimate.calories)
        self.assertEqual(tracker.entries[0].entry_id, log.entry_id)
        self.assertEqual(log.estimate.sets, 4)
        self.assertEqual(log.estimate.load_kg, 50)
        self.assertTrue(log.estimate.reference_weight)

    def test_deletion_from_either_tracker_keeps_data_in_sync(self):
        workout_id = self.workouts.log_exercise(1, self.day, 101)
        self.assertTrue(self.workouts.delete_workout(1, self.day, workout_id))
        self.assertFalse(self.calories.get_tracker(1, self.day).entries)
        self.workouts.log_exercise(1, self.day, 109)
        log = self.workouts.get_workouts(1, self.day)[0]
        self.calories.delete_entry(1, self.day, log.entry_id)
        self.assertFalse(self.workouts.get_workouts(1, self.day))

    def test_owner_and_day_scope(self):
        wid = self.workouts.log_exercise(1, self.day, 109)
        self.assertFalse(self.workouts.get_workouts(2, self.day))
        self.assertFalse(self.workouts.get_workouts(1, self.day + timedelta(days=1)))
        self.assertFalse(self.workouts.delete_workout(2, self.day, wid))
        self.assertFalse(self.workouts.delete_workout(1, self.day + timedelta(days=1), wid))
        self.assertEqual(len(self.workouts.get_workouts(1, self.day)), 1)

    def test_restart_preserves_estimate_snapshot(self):
        service = WorkoutService(self.repository, lambda profile_id: 90)
        service.log_exercise(1, self.day, 101, load=110, unit="lb")
        restarted = WorkoutService(SQLiteCalorieRepository(self.db))
        e = restarted.get_workouts(1, self.day)[0].estimate
        self.assertEqual(e.body_weight_kg, 90)
        self.assertFalse(e.reference_weight)
        self.assertEqual(e.entered_load, 110)
        self.assertEqual(e.unit, "lb")
        self.assertAlmostEqual(e.load_kg, 110 / POUNDS_PER_KG)

    def test_routine_timed_move_uses_its_own_duration(self):
        self.workouts.log_routine(1, self.day, "core", sets=4, reps=12, load=0, minutes=60)
        logs = self.workouts.get_workouts(1, self.day)
        self.assertEqual(len(logs), 3)
        self.assertEqual(logs[-1].estimate.minutes, 1)
        self.assertEqual(logs[0].estimate.sets, 4)

    def test_failed_routine_rolls_back_calorie_and_workout_rows(self):
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("""CREATE TRIGGER reject_squat BEFORE INSERT ON workout_logs
                WHEN NEW.exercise_id = 109 BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        with self.assertRaises(CalorieStorageError): self.workouts.log_routine(1, self.day, "full")
        self.assertFalse(self.workouts.get_workouts(1, self.day))
        self.assertFalse(self.calories.get_tracker(1, self.day).entries)

    def test_existing_calories_survive_workout_schema_creation(self):
        self.calories.log_food(1, self.day, "Old saved food", 320, "Lunch")
        self.calories.log_burned(1, self.day, "Old manual exercise", 80)
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("DROP TABLE workout_logs")
        service = CalorieTrackerService(SQLiteCalorieRepository(self.db))
        self.assertEqual(service.get_tracker(1, self.day).calculateNetCalories(), 240)
        self.assertEqual(len(service.get_tracker(1, self.day).entries), 2)

    def test_old_workout_logging_api_still_works(self):
        self.calories.log_workout(1, self.day, 99, "Walk", 10, 4)
        self.assertEqual(self.calories.get_tracker(1, self.day).caloriesBurned, 40)


class EstimateTests(unittest.TestCase):
    def test_sets_reps_and_load_change_strength_preview(self):
        e = EXERCISE_BY_ID[101]
        base = estimate_workout(e)
        self.assertGreater(estimate_workout(e, sets=4).calories, base.calories)
        self.assertGreater(estimate_workout(e, reps=15).calories, base.calories)
        self.assertGreater(estimate_workout(e, load=50).calories, base.calories)
        self.assertEqual(base.minutes, 3.5)
        self.assertEqual(base.body_weight_kg, 75)

    def test_equivalent_units_produce_equal_estimates(self):
        e = EXERCISE_BY_ID[109]
        self.assertEqual(estimate_workout(e, load=50).calories,
                         estimate_workout(e, load=50 * POUNDS_PER_KG, unit="lb").calories)

    def test_timed_exercise_does_not_use_external_load(self):
        e = EXERCISE_BY_ID[120]
        a = estimate_workout(e, minutes=10)
        b = estimate_workout(e, minutes=10, load=100, sets=8, reps=20)
        self.assertEqual(a, b)
        self.assertEqual(b.sets, 0)
        self.assertEqual(b.load_kg, 0)

    def test_profile_weight_provider_changes_preview(self):
        service = WorkoutService(None, lambda profile_id: 90)
        self.assertEqual(service.preview(1, 101).body_weight_kg, 90)
        self.assertFalse(service.preview(1, 101).reference_weight)
        self.assertGreater(service.preview(1, 101).calories, estimate_workout(EXERCISE_BY_ID[101]).calories)

    def test_bad_strength_inputs_rejected(self):
        for kwargs in ({"sets": True}, {"sets": 0}, {"reps": 1.5}, {"rest_seconds": -1},
                       {"load": "nan"}, {"load": "inf"}, {"unit": "stone"},
                       {"body_weight_kg": 0}, {"body_weight_kg": 400}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError): estimate_workout(EXERCISE_BY_ID[101], **kwargs)

    def test_weight_dropdown_values_are_in_steps_of_five(self):
        for unit in ("kg", "lb"):
            options = weight_options(unit)
            self.assertEqual(options[0], 0)
            self.assertTrue(all(b - a == 5 for a, b in zip(options, options[1:])))


if __name__ == "__main__":
    unittest.main()
