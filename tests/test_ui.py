"""Desktop smoke tests; skipped automatically on a headless Linux machine."""

import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from calorie_repository import SQLiteCalorieRepository
from calorie_service import CalorieTrackerService
from workout_service import WorkoutService
from app_shell import ThriveApp, prepare_window
from authorization_page import AuthorizationPage
from preset_catalog import FOODS, EXERCISE_BY_ID, ROUTINES


@unittest.skipUnless(os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"), "Needs a desktop display")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = tk.Tk()
        prepare_window(self.root)
        self.root.geometry("1240x810+0+0")
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(
            args)
        repo = SQLiteCalorieRepository(Path(self.temp.name) / "ui.sqlite3")
        self.calories = CalorieTrackerService(repo)
        self.workouts = WorkoutService(repo)
        self.app = ThriveApp(
            self.root, tracker_service=self.calories, workout_service=self.workouts)
        self.app.pack(fill="both", expand=True)
        self.settle()

    def settle(self):
        self.root.update_idletasks()
        self.root.update()

    def tearDown(self):
        self.root.destroy()
        self.temp.cleanup()
        self.assertEqual(self.errors, [])

    def test_food_filters_and_click_to_save(self):
        page = self.app.navigate("calories")
        page.category.set("Fruit")
        self.assertEqual(len(page.catalog.items), 8)
        page.search.set("no such food")
        self.assertFalse(page.catalog.items)
        page.search.set("")
        page.select_food(FOODS[1])
        page.servings.set("2")
        page.meal.set("Lunch")
        self.assertTrue(page.add_selected())
        self.assertEqual(self.calories.get_tracker(
            1, page.active_day).caloriesConsumed, FOODS[1].calories * 2)

    def test_workout_units_timed_controls_and_linked_totals(self):
        page = self.app.navigate("workouts")
        page.load.set("50")
        page.unit.set("lb")
        self.assertEqual(page.load.get(), "110")
        self.assertEqual(str(page.load_combo.cget("state")), "readonly")
        self.assertTrue(page.log_selected())
        expected = self.workouts.get_workouts(1, page.active_day)[
            0].estimate.calories
        self.assertEqual(self.calories.get_tracker(
            1, page.active_day).caloriesBurned, expected)
        page.select_exercise(EXERCISE_BY_ID[117])
        self.settle()
        self.assertEqual(page.minutes.get(), "1")
        self.assertFalse(page.strength_controls.winfo_ismapped())
        self.assertTrue(page.timed_controls.winfo_ismapped())

    def test_routine_and_deletion_from_either_page(self):
        page = self.app.navigate("workouts")
        page.select_routine(ROUTINES[0])
        self.assertTrue(page.log_selected())
        self.assertEqual(
            len(self.workouts.get_workouts(1, page.active_day)), 3)
        page.tree.selection_set(page.tree.get_children()[0])
        with patch("tkinter.messagebox.askyesno", return_value=True):
            page.delete_selected()
        self.assertEqual(
            len(self.workouts.get_workouts(1, page.active_day)), 2)
        food = self.app.navigate("calories")
        food.tree.selection_set(food.tree.get_children()[0])
        with patch("tkinter.messagebox.askyesno", return_value=True):
            food._delete_selected()
        self.assertEqual(
            len(self.workouts.get_workouts(1, page.active_day)), 1)

    def test_pending_date_prevents_silent_logging(self):
        for name in ("calories", "workouts"):
            page = self.app.navigate(name)
            page.day_var.set("2001-01-01")
            self.assertFalse(page.add_selected() if name ==
                             "calories" else page.log_selected())
            self.assertFalse(self.calories.get_tracker(
                1, page.active_day).entries)

    def test_resize_preserves_card_columns_and_main_actions(self):
        for width, height in ((1240, 810), (1000, 680), (1600, 900)):
            self.root.geometry(f"{width}x{height}+0+0")
            for name in ("calories", "workouts"):
                page = self.app.navigate(name)
                self.settle()
                add = page.add_food_button if name == "calories" else page.log_button
                self.assertTrue(add.winfo_viewable())
                self.assertLessEqual(
                    add.winfo_rooty() + add.winfo_height(), self.root.winfo_rooty() + height)
                last_column = page.catalog.columns
                self.assertIn(last_column, range(1, 7))
                # No unused uniform columns may steal space after resizing.
                for column in range(last_column, 6):
                    self.assertFalse(
                        page.catalog.content.grid_columnconfigure(column)["uniform"])

    def test_demo_entry_never_keeps_the_password(self):
        from account_repository import AccountRepository
        from account_service import AccountService
        self.app.pack_forget()
        names, accounts = [], []
        service = AccountService(AccountRepository(
            Path(self.temp.name) / "accounts.sqlite3"))
        auth = AuthorizationPage(
            self.root, accounts.append, names.append, service)
        auth.pack(fill="both", expand=True)
        auth.username.set("Student")
        auth.password.set("do-not-save")
        auth.enter_demo()
        self.assertEqual(names, ["Student"])
        self.assertEqual(accounts, [])
        self.assertEqual(auth.password.get(), "")
        self.assertEqual(auth.password_entry.cget("show"), "*")

    def test_individual_set_rows_keep_values_across_exercise_switches(self):
        page = self.app.navigate("workouts")
        page.set_rows[0]["reps"].set("12")
        page.set_rows[0]["load"].set("20")
        page.set_rows[1]["reps"].set("10")
        page.set_rows[1]["load"].set("25")
        page.set_rows[2]["reps"].set("8")
        page.set_rows[2]["load"].set("30")
        page.select_exercise(EXERCISE_BY_ID[109])
        page.select_exercise(EXERCISE_BY_ID[101])
        self.assertEqual([r["reps"].get()
                         for r in page.set_rows], ["12", "10", "8"])
        page.unit.set("lb")
        self.assertEqual([r["load"].get()
                         for r in page.set_rows], ["45", "55", "65"])
        page.add_set()
        page.remove_set(1)
        self.assertEqual([r["reps"].get()
                         for r in page.set_rows], ["12", "8", "8"])
        self.assertTrue(page.log_selected())
        self.assertEqual([s.reps for s in self.workouts.get_workouts(
            1, page.active_day)[0].estimate.set_details], [12, 8, 8])
        page.tree.selection_set(page.tree.get_children()[0])
        dialog = page.view_sets()
        self.assertTrue(dialog.winfo_exists())
        dialog.destroy()

    def test_routine_exercise_editor_keeps_separate_drafts(self):
        page = self.app.navigate("workouts")
        page.select_routine(ROUTINES[0])
        page.set_rows[0]["reps"].set("15")
        page.routine_move.set("Squat")
        page.switch_routine_move()
        page.sets.set("2")
        page.set_rows[0]["reps"].set("6")
        page.routine_move.set("Bench press")
        page.switch_routine_move()
        self.assertEqual(page.set_rows[0]["reps"].get(), "15")
        self.assertTrue(page.log_selected())
        logs = self.workouts.get_workouts(1, page.active_day)
        self.assertEqual(logs[0].estimate.set_details[0].reps, 15)
        self.assertEqual(logs[1].estimate.sets, 2)
        self.assertEqual(logs[1].estimate.set_details[0].reps, 6)

    def test_food_builder_amounts_picture_and_saved_library(self):
        page = self.app.navigate("calories")
        builder = page.open_recipe_builder()
        builder.name.set("Homemade bowl")
        builder.yield_servings.set("2")
        builder.ingredient_name.set("Chicken breast")
        builder.amount.set("200")
        builder.unit.set("servings")
        self.assertEqual(float(builder.amount.get()), 2)
        builder.unit.set("servings")
        self.assertEqual(float(builder.amount.get()), 2)
        self.assertTrue(builder.add_ingredient())
        builder.ingredient_name.set("White rice")
        builder.unit.set("g")
        builder.amount.set("158")
        self.assertTrue(builder.add_ingredient())
        picker = builder.choose_picture()
        picker.choose(FOODS[1])
        self.assertEqual(builder.image_id, "apple")
        self.assertTrue(builder.save())
        self.assertEqual(page.category.get(), "My foods")
        self.assertEqual(page.selected_food.name, "Homemade bowl")
        self.assertEqual(page.selected_food.calories, 267.5)
        self.assertTrue(page.add_selected())
        self.assertEqual(self.calories.get_tracker(
            1, page.active_day).caloriesConsumed, 267.5)
        edit = page.open_recipe_builder(page.selected_food)
        edit.tree.selection_set("0")
        edit.edit_ingredient()
        edit.amount.set("1")
        # An ingredient edit needs its Update click.
        self.assertFalse(edit.save())
        edit.add_ingredient()
        self.assertTrue(edit.save())
        self.assertEqual(page.selected_food.calories, 185)
        self.assertEqual(self.calories.get_tracker(
            1, page.active_day).caloriesConsumed, 267.5)

    def test_invalid_food_builder_keeps_form_open(self):
        page = self.app.navigate("calories")
        builder = page.open_recipe_builder()
        self.assertFalse(builder.save())
        builder.amount.set("nan")
        self.assertFalse(builder.add_ingredient())
        self.assertTrue(builder.winfo_exists())
        self.assertFalse(page.recipe_service.get_recipes(1))
        builder.destroy()


if __name__ == "__main__":
    unittest.main()
