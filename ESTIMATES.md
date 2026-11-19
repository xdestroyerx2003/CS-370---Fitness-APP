# Preset values, artwork and workout estimates

## Food portions

Each food's calories correspond to its displayed portion, multiplied by the
selected servings. The eight fruit entries use the FDA Raw Fruits poster:

https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/raw-fruits-poster-text-version-accessible-version

| Fruit | Listed portion | kcal |
| --- | --- | --- |
| Banana | 1 medium / 126 g | 110 |
| Apple | 1 large / 242 g | 130 |
| Orange | 1 medium / 154 g | 80 |
| Strawberries | 8 medium / 147 g | 50 |
| Grapes | 3/4 cup / 126 g | 90 |
| Watermelon | 2 cups / 280 g | 80 |
| Pear | 1 medium / 166 g | 100 |
| Pineapple | 2 slices / 112 g | 50 |

Other presets use illustrative, approximate school-project portions and are
labeled that way in `FoodPreset.source`. They have not been individually
validated against a nutrition database. Brands, recipes and portion sizes vary.
Replace them with approved catalog records or package labels before using the
software beyond a classroom demo. Editing a preset affects future entries;
saved food entries keep the calories and serving description logged earlier.

## Pictures

All 40 food and 24 exercise illustrations are original vector artwork, with
distinct equipment/poses, food shapes, shading and texture. Editable SVGs are
in `artwork/svg`. Three anti-aliased PNG sizes per picture are bundled in
`assets`; `illustrations.py` loads them using Tkinter. Running the app requires
no network requests or Pillow installation. The optional development builder
uses Pillow and native librsvg/Cairo libraries on Linux. Exercise pictures
identify movements and phases; they are not instructional form demonstrations.

## Custom food ingredients

The 54 ingredient choices include the 40 foods plus 14 cooking extras with
illustrative values per 100 g. `recipe_models.PORTION_GRAMS` stores typical gram
weights for each catalog serving. Except for the eight FDA fruit portions,
these are approximate demonstration conversions, not validated brand-specific
nutrition records or exact liquid densities. Oils, vegetables and other extras
are illustrative too. Water and salt contribute zero calories in this model.

```text
ingredient kcal = (chosen grams / grams per listed portion) * portion kcal
              or chosen servings * portion kcal
custom food kcal per serving = sum(ingredient kcal) / recipe servings
```

The builder shows grams/portion assumptions and supports a custom amount as
well as dropdown choices. Recipe ingredients, quantities, units, calculated
values and selected illustration are saved per profile. Changing the picture
does not affect calories. Editing/deleting a recipe leaves past calorie logs
unchanged. A recipe edit recalculates its ingredient values from the current
catalog; saved ingredient snapshots are otherwise retained.

## Workout model

Model ID: `classroom-met-sets-v2`. See `workout_models.estimate_workout`.

The Adult Compendium provides broad activity MET references, including general
resistance training, squats/deadlifts, calisthenics and timed conditioning:

https://pacompendium.com/conditioning-exercise/

These category-level values do not validate calorie estimates for an individual
lift or lifter. Weight affects activity energy expenditure; the CDC likewise
notes that calorie use varies with bodyweight:

https://www.cdc.gov/healthy-weight-growth/physical-activity/index.html

This app uses the following transparent classroom calculation:

```text
rate = MET * 3.5 * bodyweight_kg / 200
rest_minutes = max(number_of_sets - 1, 0) * rest_seconds / 60
For each set:
    load_kg = entered_weight if kg, else entered_weight / 2.2046226218
    work_minutes = reps * 3 / 60
    load_multiplier = 1 + 0.15 * min(load_kg / bodyweight_kg, 2)
minutes = sum(each set's work_minutes) + rest_minutes
kcal = rate * (sum(each set's work_minutes * load_multiplier) + rest_minutes)
```

Default strength choices are 3 sets, 10 reps, 0 external load and 60-second
rests. They are editable log defaults, not prescribed exercise targets.
For timed exercises, minutes are selected directly, load_multiplier is 1 and
sets/reps/external load are not used. Plank defaults to 1 minute; other timed
durations are in the catalog.

The 3-second rep assumption, rest treatment and load multiplier are **unvalidated
demo heuristics**, not part of a scientifically validated per-lift equation from
the Compendium. The model applies the same broad MET over assumed work/rest
time, which is another simplification and can overestimate expenditure. The
load multiplier applies only to estimated work time, not to rests.
Intensity, tempo, technique, conditioning and actual rest/work duration vary.
Sets, reps and external load alone cannot accurately predict calories burned.

The load multiplier intentionally makes the school demonstration respond to
the requested weight selection. It must not be described as a measurement,
an exact prediction or a validated MET adjustment. A future implementation
should use a validated method and measured/recorded duration/intensity instead.

Until the optional bodyweight provider supplies a real profile weight, the
calculation uses **75 kg as a reference assumption**. The tracker labels this
beside the estimate and in its help dialog. This is not a stored claim about the
user's weight. A supplied profile weight is stored in the workout snapshot, so
past estimates do not change if the profile is edited.

Each workout saves the inputs, model ID, MET, duration and rounded estimate.
The card/detail preview rounds calories to a whole number with a ~ marker;
storage retains two decimals only for consistent summation. More decimal places
in totals do not imply measurement precision.

Every set saves its own reps, entered load, unit and converted kg. Routines save
each exercise's independent set rows or timed duration. Old v1 workouts keep
their original model ID and calories and expand their former uniform values
into rows for display. No old estimates are silently recalculated.

Preset routines are multi-exercise logging shortcuts, not personalized exercise
or nutrition recommendations.
