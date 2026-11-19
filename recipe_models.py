"""Ingredient amounts and custom foods, independent of the UI and database."""

from dataclasses import dataclass
import math
from calorie_tracker import positive_number, validate_profile_id
from preset_catalog import FOOD_BY_ID, FoodPreset

# Typical gram weights for each listed catalog portion. Fruit matches its FDA
# portion. Other conversions are approximate demo values, not precise densities.
PORTION_GRAMS = {
    "banana":126,"apple":242,"orange":154,"berries":147,"grapes":126,
    "watermelon":280,"pear":166,"pineapple":112,"oats":234,"eggs":100,
    "toast":60,"pancakes":80,"bagel":100,"cereal":40,"chicken":100,
    "salmon":100,"tofu":100,"tuna":100,"beans":86,"yogurt":170,
    "rice":158,"brown_rice":195,"pasta":140,"quinoa":185,"potato":173,
    "broccoli":156,"carrots":128,"salad":100,"almonds":28,"cheese":28,
    "pb":32,"bar":35,"popcorn":24,"pizza":107,"sandwich":180,"bowl":400,
    "milk":244,"juice":248,"shake":30,"coffee":240,
}

# Cooking extras supplement the illustrated foods in the ingredient selector.
# These are approximate demonstration values per 100 g, not branded nutrition.
COOKING_INGREDIENTS = tuple(FoodPreset(key,name,"Cooking","100 g",kcal,"bowl") for key,name,kcal in (
    ("olive_oil","Olive oil",884),("butter","Butter",717),("flour","Wheat flour",364),
    ("sugar","Sugar",387),("honey","Honey",304),("onion","Onion",40),
    ("tomato","Tomato",18),("spinach","Spinach",23),("avocado","Avocado",160),
    ("garlic","Garlic",149),("water","Water",0),("salt","Salt",0),
    ("lemon","Lemon",29),("cucumber","Cucumber",15)))
INGREDIENT_BY_ID = {**FOOD_BY_ID,**{f.id:f for f in COOKING_INGREDIENTS}}
PORTION_GRAMS.update({f.id:100 for f in COOKING_INGREDIENTS})


@dataclass(frozen=True)
class Ingredient:
    food_id: str
    name: str
    amount: float
    unit: str
    grams: float
    calories: float


def make_ingredient(food_id, amount, unit="g"):
    if food_id not in INGREDIENT_BY_ID: raise ValueError("Choose an ingredient from the catalog.")
    if unit not in ("g", "servings"): raise ValueError("Choose grams or servings.")
    amount = positive_number(amount, "Ingredient amount")
    if amount > (10000 if unit == "g" else 100): raise ValueError("That ingredient amount is too large.")
    food = INGREDIENT_BY_ID[food_id]
    servings = amount / PORTION_GRAMS[food_id] if unit == "g" else amount
    return Ingredient(food.id, food.name, amount, unit, round(servings * PORTION_GRAMS[food_id], 4), round(servings * food.calories, 4))


@dataclass(frozen=True)
class Recipe:
    recipe_id: int | None
    profile_id: int
    name: str
    yield_servings: float
    image_id: str
    ingredients: tuple[Ingredient, ...]

    def __post_init__(self):
        validate_profile_id(self.profile_id)
        if self.recipe_id is not None: validate_profile_id(self.recipe_id)
        if not isinstance(self.name, str) or not 1 <= len(self.name.strip()) <= 50:
            raise ValueError("Give your food a name from 1 to 50 characters.")
        portions = positive_number(self.yield_servings, "Recipe servings")
        if portions > 100: raise ValueError("A recipe can make at most 100 servings.")
        if self.image_id not in FOOD_BY_ID: raise ValueError("Choose a food picture.")
        if not 1 <= len(self.ingredients) <= 50: raise ValueError("Add between 1 and 50 ingredients.")
        if not all(isinstance(i, Ingredient) and math.isfinite(i.calories) and i.calories >= 0 for i in self.ingredients):
            raise ValueError("Check the recipe ingredients.")
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "yield_servings", portions)
        if self.calories < .01: raise ValueError("Each serving must contain at least 0.01 kcal.")

    @property
    def id(self): return f"recipe:{self.recipe_id}"
    @property
    def category(self): return "My foods"
    @property
    def portion(self): return f"1 of {self.yield_servings:g} recipe servings"
    @property
    def total_calories(self): return round(math.fsum(i.calories for i in self.ingredients), 2)
    @property
    def calories(self): return round(math.fsum(i.calories for i in self.ingredients) / self.yield_servings, 2)
    @property
    def icon(self): return self.image_id


def build_recipe(profile_id, name, yield_servings, image_id, ingredient_rows, recipe_id=None):
    if not isinstance(ingredient_rows, (list, tuple)): raise ValueError("Add recipe ingredients.")
    if not all(isinstance(row,dict) and "food_id" in row and "amount" in row for row in ingredient_rows):
        raise ValueError("Each ingredient needs a food, amount and unit.")
    ingredients = tuple(make_ingredient(row["food_id"], row["amount"], row.get("unit", "g")) for row in ingredient_rows)
    return Recipe(recipe_id, profile_id, name, yield_servings, image_id, ingredients)
