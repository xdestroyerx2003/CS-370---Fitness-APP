"""Small offline catalogs. Add or change presets here without changing the screens."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FoodPreset:
    id: str
    name: str
    category: str
    portion: str
    calories: float
    icon: str
    source: str = "Illustrative school-project portion; approximate"


FDA_FRUIT = "FDA Raw Fruits Poster; listed edible portion"
FOODS = (
    FoodPreset("banana", "Banana", "Fruit", "1 medium (126 g)", 110, "banana", FDA_FRUIT),
    FoodPreset("apple", "Apple", "Fruit", "1 large (242 g)", 130, "apple", FDA_FRUIT),
    FoodPreset("orange", "Orange", "Fruit", "1 medium (154 g)", 80, "orange", FDA_FRUIT),
    FoodPreset("berries", "Strawberries", "Fruit", "8 medium (147 g)", 50, "berries", FDA_FRUIT),
    FoodPreset("grapes", "Grapes", "Fruit", "3/4 cup (126 g)", 90, "grapes", FDA_FRUIT),
    FoodPreset("watermelon", "Watermelon", "Fruit", "2 cups diced (280 g)", 80, "watermelon", FDA_FRUIT),
    FoodPreset("pear", "Pear", "Fruit", "1 medium (166 g)", 100, "pear", FDA_FRUIT),
    FoodPreset("pineapple", "Pineapple", "Fruit", "2 slices (112 g)", 50, "pineapple", FDA_FRUIT),
    FoodPreset("oats", "Oatmeal", "Breakfast", "1 cup cooked, plain", 154, "oats"),
    FoodPreset("eggs", "Eggs", "Breakfast", "2 large, no added oil", 144, "eggs"),
    FoodPreset("toast", "Whole wheat toast", "Breakfast", "2 slices, plain", 160, "toast"),
    FoodPreset("pancakes", "Pancakes", "Breakfast", "2 small, no toppings", 180, "pancakes"),
    FoodPreset("bagel", "Plain bagel", "Breakfast", "1 medium", 270, "bagel"),
    FoodPreset("cereal", "Breakfast cereal", "Breakfast", "1 cup, without milk", 150, "cereal"),
    FoodPreset("chicken", "Chicken breast", "Protein", "100 g cooked, skinless", 165, "chicken"),
    FoodPreset("salmon", "Salmon", "Protein", "100 g cooked", 206, "fish"),
    FoodPreset("tofu", "Firm tofu", "Protein", "100 g, plain", 144, "tofu"),
    FoodPreset("tuna", "Tuna", "Protein", "100 g, canned in water, drained", 116, "fish"),
    FoodPreset("beans", "Black beans", "Protein", "1/2 cup cooked", 114, "beans"),
    FoodPreset("yogurt", "Greek yogurt", "Protein", "170 g, plain nonfat", 100, "yogurt"),
    FoodPreset("rice", "White rice", "Grains", "1 cup cooked", 205, "rice"),
    FoodPreset("brown_rice", "Brown rice", "Grains", "1 cup cooked", 216, "brown_rice"),
    FoodPreset("pasta", "Pasta", "Grains", "1 cup cooked, plain", 200, "pasta"),
    FoodPreset("quinoa", "Quinoa", "Grains", "1 cup cooked", 222, "oats"),
    FoodPreset("potato", "Baked potato", "Vegetables", "1 medium, plain", 160, "potato"),
    FoodPreset("broccoli", "Broccoli", "Vegetables", "1 cup cooked, no oil", 55, "broccoli"),
    FoodPreset("carrots", "Carrots", "Vegetables", "1 cup raw, chopped", 50, "carrot"),
    FoodPreset("salad", "Garden salad", "Vegetables", "2 cups, no dressing", 35, "salad"),
    FoodPreset("almonds", "Almonds", "Snacks", "28 g / small handful", 164, "nuts"),
    FoodPreset("cheese", "Cheddar cheese", "Snacks", "28 g / 1 oz", 114, "cheese"),
    FoodPreset("pb", "Peanut butter", "Snacks", "2 level tablespoons", 190, "jar"),
    FoodPreset("bar", "Granola bar", "Snacks", "1 example bar (35 g)", 150, "bar"),
    FoodPreset("popcorn", "Air-popped popcorn", "Snacks", "3 cups, plain", 93, "popcorn"),
    FoodPreset("pizza", "Cheese pizza", "Meals", "1 example medium slice", 285, "pizza"),
    FoodPreset("sandwich", "Turkey sandwich", "Meals", "1 example sandwich", 320, "sandwich"),
    FoodPreset("bowl", "Chicken rice bowl", "Meals", "1 example bowl", 520, "bowl"),
    FoodPreset("milk", "Milk", "Drinks", "1 cup / 240 ml, 2%", 122, "milk"),
    FoodPreset("juice", "Orange juice", "Drinks", "1 cup / 240 ml", 110, "juice"),
    FoodPreset("shake", "Protein shake", "Drinks", "1 example scoop with water", 120, "shake"),
    FoodPreset("coffee", "Black coffee", "Drinks", "1 cup, no milk or sugar", 2, "coffee"),
)
FOOD_BY_ID = {item.id: item for item in FOODS}
FOOD_CATEGORIES = ("All foods", "Breakfast", "Fruit", "Protein", "Grains", "Vegetables", "Snacks", "Meals", "Drinks")
MEALS = ("Breakfast", "Lunch", "Dinner", "Snack", "Other")


@dataclass(frozen=True)
class ExercisePreset:
    id: int
    name: str
    category: str
    icon: str
    met: float
    kind: str = "strength"
    minutes: int = 10
    note: str = "Select the sets, reps and total external load you actually completed."


# MET references are broad activity categories, not precise measurements per lift.
EXERCISES = (
    ExercisePreset(101, "Bench press", "Upper body", "bench", 3.5),
    ExercisePreset(102, "Shoulder press", "Upper body", "press", 3.5),
    ExercisePreset(103, "Biceps curl", "Upper body", "curl", 3.5),
    ExercisePreset(104, "Triceps extension", "Upper body", "press", 3.5),
    ExercisePreset(105, "Bent-over row", "Upper body", "row", 3.5),
    ExercisePreset(106, "Lat pulldown", "Upper body", "pulldown", 3.5),
    ExercisePreset(107, "Seated cable row", "Upper body", "row", 3.5),
    ExercisePreset(108, "Lateral raise", "Upper body", "raise", 3.5),
    ExercisePreset(109, "Squat", "Lower body", "squat", 5.0),
    ExercisePreset(110, "Leg press", "Lower body", "legpress", 3.5),
    ExercisePreset(111, "Deadlift", "Lower body", "deadlift", 5.0),
    ExercisePreset(112, "Lunge", "Lower body", "lunge", 3.0),
    ExercisePreset(113, "Calf raise", "Lower body", "raise", 3.0),
    ExercisePreset(114, "Glute bridge", "Lower body", "bridge", 3.0),
    ExercisePreset(115, "Push-up", "Bodyweight", "pushup", 3.0),
    ExercisePreset(116, "Sit-up", "Core", "situp", 2.8),
    ExercisePreset(117, "Plank", "Core", "plank", 2.8, "timed", 1,
                   "Log the minutes actually held. Lifted load is not used for this preset."),
    ExercisePreset(118, "Jumping jacks", "Bodyweight", "jacks", 3.8),
    ExercisePreset(119, "Burpee", "Bodyweight", "pushup", 7.5),
    ExercisePreset(120, "Elliptical", "Cardio", "run", 5.0, "timed", 10),
    ExercisePreset(121, "Stationary rowing", "Cardio", "row", 5.0, "timed", 10),
    ExercisePreset(122, "Jump rope", "Cardio", "jacks", 11.0, "timed", 5),
    ExercisePreset(123, "Stretching", "Mobility", "stretch", 2.3, "timed", 5),
    ExercisePreset(124, "Yoga", "Mobility", "yoga", 2.3, "timed", 10),
)
EXERCISE_BY_ID = {item.id: item for item in EXERCISES}
EXERCISE_CATEGORIES = ("All exercises", "Upper body", "Lower body", "Core", "Bodyweight", "Cardio", "Mobility")


@dataclass(frozen=True)
class RoutinePreset:
    id: str
    name: str
    description: str
    exercises: tuple[int, ...]
    icon: str


# These are logging shortcuts, not personalized training prescriptions.
ROUTINES = (
    RoutinePreset("full", "Full body", "Bench press, squat and bent-over row", (101, 109, 105), "squat"),
    RoutinePreset("upper", "Upper body", "Shoulder press, biceps curl and cable row", (102, 103, 107), "curl"),
    RoutinePreset("lower", "Lower body", "Squat, lunge and calf raise", (109, 112, 113), "lunge"),
    RoutinePreset("core", "Bodyweight & core", "Push-up, sit-up and a timed plank", (115, 116, 117), "plank"),
    RoutinePreset("cardio", "Cardio mix", "Elliptical, rowing and stretching", (120, 121, 123), "run"),
)
ROUTINE_BY_ID = {item.id: item for item in ROUTINES}
