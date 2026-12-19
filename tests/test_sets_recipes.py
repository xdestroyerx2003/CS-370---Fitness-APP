"""Regression tests for variable sets, ingredient recipes and bundled artwork."""

from datetime import date
from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile
import unittest

from PIL import Image

from calorie_repository import SQLiteCalorieRepository
from calorie_service import CalorieTrackerService
from workout_service import WorkoutService
from recipe_service import RecipeService
from recipe_models import make_ingredient, PORTION_GRAMS, INGREDIENT_BY_ID
from preset_catalog import FOODS, EXERCISES


class SetAndRecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name)/"records.sqlite3"
        self.repo = SQLiteCalorieRepository(self.db)
        self.workouts = WorkoutService(self.repo)
        self.recipes = RecipeService(self.repo)
        self.calories = CalorieTrackerService(self.repo)
        self.day = date(2026,11,18)
        self.rows = [dict(food_id="chicken",amount=200,unit="g"),dict(food_id="rice",amount=158,unit="g"),dict(food_id="olive_oil",amount=10,unit="g")]

    def tearDown(self): self.temp.cleanup()

    def test_variable_sets_roundtrip_and_known_estimate(self):
        self.workouts.log_exercise(1,self.day,101,set_entries=[dict(reps=12,load=20),dict(reps=8,load=30)],rest_seconds=60)
        e = WorkoutService(SQLiteCalorieRepository(self.db)).get_workouts(1,self.day)[0].estimate
        self.assertEqual([(s.reps,s.entered_load,s.unit) for s in e.set_details],[(12,20,"kg"),(8,30,"kg")])
        self.assertEqual(e.total_reps,20)
        self.assertEqual(e.minutes,2)
        self.assertEqual(e.calories,9.41)
        self.assertTrue(e.varied_reps and e.varied_load)
        self.assertEqual(self.calories.get_tracker(1,self.day).caloriesBurned,9.41)

    def test_invalid_later_set_prevents_all_writes(self):
        for bad in (dict(reps=0,load=30),dict(reps=8,load="nan"),dict(reps=True,load=0)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.workouts.log_exercise(1,self.day,101,set_entries=[dict(reps=12,load=20),bad])
        self.assertFalse(self.workouts.get_workouts(1,self.day))
        self.assertFalse(self.calories.get_tracker(1,self.day).entries)

    def test_each_routine_exercise_has_independent_set_details(self):
        choices={101:dict(set_entries=[dict(reps=12,load=20),dict(reps=8,load=25)]),109:dict(set_entries=[dict(reps=6,load=60)]),105:dict(set_entries=[dict(reps=10,load=15)]*4)}
        self.workouts.log_routine(1,self.day,"full",exercise_choices=choices)
        logs=self.workouts.get_workouts(1,self.day)
        self.assertEqual([w.estimate.sets for w in logs],[2,1,4])
        self.assertEqual([w.estimate.total_reps for w in logs],[20,6,40])

    def test_old_uniform_workout_migrates_without_recalculation(self):
        self.workouts.log_exercise(1,self.day,101,sets=3,reps=9,load=25)
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("ALTER TABLE workout_logs DROP COLUMN set_details_json")
            con.execute("UPDATE calorie_entries SET calories=23.45")
            con.execute("UPDATE workout_logs SET model_version='classroom-met-load-v1'")
        reopened=WorkoutService(SQLiteCalorieRepository(self.db)).get_workouts(1,self.day)[0].estimate
        self.assertEqual(len(reopened.set_details),3)
        self.assertTrue(all(s.reps==9 and s.entered_load==25 for s in reopened.set_details))
        self.assertEqual(reopened.calories,23.45)
        self.assertEqual(reopened.model_version,"classroom-met-load-v1")

    def test_recipe_amounts_yield_and_image_persist(self):
        recipe_id=self.recipes.save(1,"Chicken rice bowl",2,"bowl",self.rows)
        saved=RecipeService(SQLiteCalorieRepository(self.db)).get_recipe(1,recipe_id)
        self.assertEqual(saved.total_calories,623.4)
        self.assertEqual(saved.calories,311.7)
        self.assertEqual(saved.image_id,"bowl")
        self.assertEqual(saved.ingredients[-1].amount,10)
        self.assertEqual(saved.ingredients[-1].unit,"g")

    def test_servings_and_zero_calorie_ingredients(self):
        self.assertEqual(make_ingredient("eggs",.5,"servings").calories,72)
        recipe=self.recipes.preview(1,"Rice with water",1,"rice",[dict(food_id="rice",amount=1,unit="servings"),dict(food_id="water",amount=200,unit="g")])
        self.assertEqual(recipe.calories,205)
        self.assertEqual(set(PORTION_GRAMS),set(INGREDIENT_BY_ID))

    def test_recipe_validation_rejects_invalid_amounts_and_empty_food(self):
        for change in (dict(name=""),dict(yield_servings="nan"),dict(yield_servings=0),dict(image_id="missing"),dict(ingredients=[]),dict(ingredients=[{}]),dict(ingredients=[dict(food_id="chicken",amount=-1)]),dict(ingredients=[dict(food_id="water",amount=100)])):
            fields=dict(profile_id=1,name="Food",yield_servings=1,image_id="bowl",ingredients=self.rows)
            fields.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):self.recipes.save(**fields)
        self.assertFalse(self.recipes.get_recipes(1))

    def test_recipe_owner_scope_and_foreign_edit_rejected(self):
        rid=self.recipes.save(1,"My bowl",2,"bowl",self.rows)
        self.assertIsNone(self.recipes.get_recipe(2,rid))
        self.assertFalse(self.recipes.get_recipes(2))
        self.assertFalse(self.recipes.delete(2,rid))
        with self.assertRaises(ValueError):self.recipes.save(2,"Other",1,"apple",self.rows,rid)
        self.assertEqual(self.recipes.get_recipe(1,rid).name,"My bowl")

    def test_edit_and_delete_recipe_preserve_past_calorie_logs(self):
        rid=self.recipes.save(1,"My bowl",2,"bowl",self.rows)
        self.calories.log_recipe(1,self.day,rid,1.5,"Lunch")
        before=self.calories.get_tracker(1,self.day).caloriesConsumed
        self.assertEqual(before,467.55)
        self.assertEqual(self.recipes.save(1,"Renamed bowl",4,"salad",self.rows,rid),rid)
        self.assertEqual(self.recipes.get_recipe(1,rid).image_id,"salad")
        self.recipes.delete(1,rid)
        self.assertEqual(self.calories.get_tracker(1,self.day).caloriesConsumed,before)
        with self.assertRaises(ValueError):self.calories.log_recipe(1,self.day,rid)


class ArtworkTests(unittest.TestCase):
    def test_bundled_png_sizes_and_credits(self):
        root = Path(__file__).resolve().parents[1]
        credits = (root / "IMAGE_CREDITS.md").read_text(encoding="utf-8")
        expected = {f"food_{food.id}.png" for food in FOODS}
        expected.update(f"exercise_{exercise.id}.png" for exercise in EXERCISES)
        sizes = {"large": (160, 112), "medium": (96, 67), "small": (64, 45)}
        for size, dimensions in sizes.items():
            folder = root / "assets" / size
            self.assertEqual({p.name for p in folder.glob("*.png")}, expected)
            for name in sorted(expected):
                with self.subTest(size=size, name=name), Image.open(folder / name) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertEqual(image.size, dimensions)
                    if "Source" in image.info:
                        self.assertIn(name, credits)
                        self.assertIn(image.info["Source"], credits)
                        self.assertIn(image.info["Author"], credits)
                        self.assertIn(image.info["License"].split(" (")[0], credits)
                    image.verify()


if __name__=="__main__":unittest.main()
