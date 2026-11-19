# Backend connection guide

## Separation of responsibilities

The Tkinter pages call services. Services validate choices, look up presets and
delegate persistence to repositories. The UI contains no SQL. Both trackers and
the dashboard share the same service/repository objects through `ThriveApp`.

`CalorieTracker` retains the original UML names `trackerID`, `profileID`, `date`,
`caloriesConsumed`, `caloriesBurned`, `logFood`, `logBurned` and
`calculateNetCalories`. Totals are derived from saved entries. A `WorkoutEstimate`
stores the exercise, each `WorkoutSet` (reps, entered load, unit and converted
kg), assumed bodyweight, estimated minutes, calories, MET and estimator version.

## Connect the real profile and bodyweight later

After your team's real authentication succeeds, construct the shell using the
**fitness profile ID**, which can differ from the user ID. Replace the sign-in
preview's `enter` callback with your authenticated flow.

```python
from app_shell import ThriveApp
from calorie_repository import SQLiteCalorieRepository, default_database_path
from calorie_service import CalorieTrackerService
from workout_service import WorkoutService

repository = SQLiteCalorieRepository(default_database_path())
calories = CalorieTrackerService(repository)

def read_weight_kg(profile_id):
    # Your team supplies profile_service. Return kg, or None if not set.
    profile = profile_service.get_profile(profile_id)
    return profile.weight_kg if profile.weight_kg is not None else None

workouts = WorkoutService(repository, body_weight_provider=read_weight_kg)
app = ThriveApp(
    window,
    tracker_service=calories,
    workout_service=workouts,
    profile_id=signed_in_profile.profileID,
    display_name=signed_in_user.name,
    on_logout=your_logout_handler,
)
app.pack(fill="both", expand=True)
```

`profile_service`, `signed_in_profile`, `signed_in_user`, `window` and the logout
handler above are integration points supplied by your team, not bundled objects.
For now, omit the weight provider. `None` uses a visibly labeled 75 kg reference.
An actual weight must be finite and 20-350 kg; convert pounds to kg before
returning it. The provider is called during previews, so use a locally cached
profile value rather than blocking Tkinter with a network request.

Destroy the old shell on logout/account switch and create one for the next
authenticated profile. The shipped demo does this on returning to sign in.
In the demo, all display names still use local profile 1.

## Call the services from another module

```python
from datetime import date

# Food quantity is a multiplier of the catalog's listed portion.
food_entry_id = calories.log_preset_food(profile_id, date.today(), "banana", 2, "Breakfast")

# Preview is pure calculation; logging persists the estimate and calorie link.
sets = [dict(reps=12, load=20, unit="kg"),
        dict(reps=10, load=25, unit="kg"),
        dict(reps=8, load=30, unit="kg")]
estimate = workouts.preview(profile_id, 101, set_entries=sets, rest_seconds=60)
workout_id = workouts.log_exercise(profile_id, date.today(), 101,
                                  set_entries=sets, rest_seconds=60)
routine_workout_ids = workouts.log_routine(profile_id, date.today(), "full",
    exercise_choices={101: dict(set_entries=sets),
                      109: dict(set_entries=[dict(reps=6, load=60)] * 4),
                      105: dict(set_entries=[dict(reps=10, load=20)] * 3)})
workouts.delete_workout(profile_id, date.today(), workout_id)

summary = calories.get_summary(profile_id, date.today())
# summary: trackerID, profileID, date, caloriesConsumed, caloriesBurned, netCalories
```

Look up IDs in `preset_catalog.py`; do not invent IDs based on list positions.
Timed exercise calls accept `minutes`. Routine calls accept an `exercise_choices`
dict keyed by exercise ID. Each dict may contain `set_entries`, `rest_seconds`,
`unit` or `minutes`; omitted moves use defaults. The older uniform API
`sets=3, reps=10, load=20, unit="kg"` still works for existing callers.
Weight fields
mean the total external load, not per-side/per-dumbbell weight. The GUI offers
5-unit choices; the domain accepts precise converted loads for integrations.

`calories.log_food(...)`, `log_burned(...)` and the old
`log_workout(profile_id, day, exercise_id, name, minutes, calories_per_minute)`
remain supported. The old `log_workout` writes only a calorie entry, not the
new workout detail record. **Use `WorkoutService.log_exercise/log_routine` for
the new tracker. Do not also call the old logger for the same workout** or the
burned calories will be counted twice.

`calories.delete_entry(...)` also deletes linked workout metadata. Direct model
`logFood`/`logBurned` calls change only an in-memory object; use services to save.

## Replace SQLite with your backend

Implement `CalorieRepository`, `WorkoutRepository` and `RecipeRepository`, then inject the adapters
into their respective services. They can be implemented by one shared adapter.

| Contract method | Required behavior |
| --- | --- |
| `get_tracker(profile_id, day)` | Return a `CalorieTracker` with stable positive IDs and all `CalorieEntry` records, oldest first; empty if no entries |
| `add_entry(profile_id, day, entry)` | Save one validated entry atomically; return its positive entry ID |
| `delete_entry(profile_id, day, entry_id)` | Check owner and date; remove the entry and linked workout metadata together; return bool |
| `add_workouts(profile_id, day, workouts)` | Save every `WorkoutEstimate` and exactly one linked exercise calorie entry each in one transaction; return workout IDs in input order |
| `get_workouts(profile_id, day)` | Return `WorkoutLog` objects in stable oldest-first order with `workout_id`, `entry_id`, and the saved estimate |
| `delete_workout(profile_id, day, workout_id)` | Check owner and date; delete both the workout and calorie entry atomically; return bool |

Loaded IDs must be positive Python integers, because the UI uses them as row
identities. Dates are `datetime.date` at the contract boundary and ISO strings
inside SQLite. Keep the saved estimate snapshot unchanged if the profile weight,
catalog or model changes later. Raise `CalorieStorageError` for read/write errors;
the pages display it and disable saving until a successful refresh.

Local tables are `calorie_trackers` (one profile/day), `calorie_entries` and
`workout_logs` (one-to-one link to an exercise calorie entry). Each connection
enables foreign keys. Deleting a calorie entry cascades its workout metadata.
The updated repository adds `workout_logs.set_details_json` only when absent.
Legacy uniform workouts expand into matching `WorkoutSet` rows on read, keeping
their saved calories and original model version. `custom_foods` stores profile,
recipe name, yield, selected food image ID and ingredient JSON snapshots. Schema
creation is additive and retains old data; constructing the updated SQLite
repository applies these migrations automatically.

Operations are synchronous for local SQLite. A network adapter must use a
worker for slow calls, return UI updates to the main thread with `after`, and
add loading states, server authorization and request deduplication for retries.
The current local logger records every click as a separate completed entry.
There are no invented API endpoints or credentials in this package.

## UI callbacks and existing factory functions

`create_home_page(window, tracker_service=..., profile_id=...,
workout_service=...)` still returns a Tkinter frame; it now contains the shared
shell. `create_calorie_tracker_page(...)` retains its earlier signature and
optional `on_back` callback. `create_workout_tracker_page(...)` is also available.

The calorie page's `on_change(summary)` receives the **selected date's** summary
after saving/deleting and successful reload. The workout callback takes no
arguments. Pages refresh from storage when reopened in the shell, so historical
entries do not accidentally become today's dashboard totals. These are local
callbacks, not a cross-process event bus.

Keep widget operations on Tkinter's main thread. Use the shared styles and a
window of at least 1000 x 680; the launchers configure this automatically.

The backend must authorize profile access from the authenticated session.
Passing a profile ID from a frontend is not authentication. The demo's scoped
SQLite queries are a data-separation mechanism, not account security.


## Read individual sets correctly

`WorkoutEstimate.set_details` is the authoritative tuple of `WorkoutSet` objects.
Every set has `reps`, `load_kg`, `entered_load` and `unit`. `sets` is the set count;
`total_reps` sums all repetitions. `varied_reps` and `varied_load` tell the UI
whether to display "Varies". The old scalar `reps`/load summary fields are **0
when values differ between sets**, and are not a replacement for `set_details`.
Historical v1 records expose expanded set rows but retain their v1 estimates.

Each set contributes independently to the v2 preview. A routine validates all
of its moves before `add_workouts` saves every set snapshot and linked calorie
entry in one transaction. Preserve this atomic behavior in the remote adapter.

## Custom foods / ingredient recipes

```python
from recipe_service import RecipeService

recipes = RecipeService(repository)
recipe_id = recipes.save(profile_id, "Chicken rice bowl", 2, "bowl", [
    dict(food_id="chicken", amount=200, unit="g"),
    dict(food_id="rice", amount=158, unit="g"),
    dict(food_id="olive_oil", amount=10, unit="g"),
])
# Preview/save a recipe; it does not log a meal until this call:
entry_id = calories.log_recipe(profile_id, date.today(), recipe_id, 1, "Lunch")
recipe = recipes.get_recipe(profile_id, recipe_id)
```

`RecipeService.preview` accepts the same inputs and returns an unsaved `Recipe`.
`save(..., recipe_id=existing_id)` updates that profile's existing recipe;
`get_recipes(profile_id)` lists its foods and `delete(profile_id, recipe_id)`
removes one. The `image_id` is one of the 40 stable food IDs in
`preset_catalog.FOOD_BY_ID`. Recipes appear as cards with ID `recipe:<id>`;
backend recipe IDs remain positive integers. The image does not affect calories.
Ingredients use the 54 choices in `recipe_models.INGREDIENT_BY_ID`, with either
`g` or `servings` as the unit. Their gram conversions are in `PORTION_GRAMS`.

The `RecipeRepository` contract has `save_recipe(recipe) -> int`,
`get_recipes(profile_id) -> list[Recipe]`,
`get_recipe(profile_id, recipe_id) -> Recipe | None` and
`delete_recipe(profile_id, recipe_id) -> bool`. Every read/update/delete is
owner-scoped. Save the ingredient snapshots (food ID/name, amount, unit, grams,
calories), yield and selected image, rather than only a computed total.
Recipe calories per serving are calculated from that snapshot. Editing a recipe
recalculates ingredients from the current catalog. Logging a recipe writes a
normal food entry snapshot, so editing/deleting it leaves historical totals
unchanged. There is no cascading deletion of food logs from a recipe deletion.

For remote storage, implement all three repository protocols for the complete
app and inject the calorie and workout services into the shell. The food page
creates a `RecipeService` from the calorie service's repository, so that adapter
must also implement `RecipeRepository` and `get_recipe` for `log_recipe`.
Raise `CalorieStorageError` for I/O errors; validation errors are `ValueError`.
The bundled `assets` folder is a local presentation concern, independent of
where ingredients, recipes or workouts are stored.
