# Connecting the calorie tracker

## How the parts fit

The Tkinter page calls `CalorieTrackerService`. The service validates data with
`CalorieTracker` and delegates saving/loading to a repository. The supplied
repository uses SQLite; a teammate can replace it with your shared backend.
The page does not run SQL or know where records are stored.

## Match to your UML

| UML element | Implementation |
| --- | --- |
| Calorie Tracker | `CalorieTracker` in `calorie_tracker.py` |
| `trackerID: int` | Stable ID for a profile's daily saved record |
| `date: date` | Python `datetime.date`; dates cross storage boundaries as `YYYY-MM-DD` |
| `caloriesConsumed: double` | Calculated from that day's food entries |
| `caloriesBurned: double` | Calculated from that day's exercise entries |
| `logFood(calories)` | Model method with optional food name and meal category |
| `logBurned(calories)` | Model method with optional exercise name and exercise ID |
| `calculateNetCalories()` | Consumed minus burned |
| Fitness Profile relationship | `profileID` / `profile_id` connects every operation to its owner |
| Exercises / workout Plan | `service.log_workout(...)` accepts the exercise ID, minutes, and caloriesPerMinute |
| Goals / home dashboard | `service.get_summary(...)` returns daily totals for those modules |

The logical tracker has one selected day's view. Storage keeps multiple daily
records per profile so users can revisit older dates. `CalorieEntry` is a helper
class that records individual food/exercise items so they can be listed and
deleted. Totals are calculated from entries rather than maintained as a second,
possibly inconsistent copy.

Calling `logFood` or `logBurned` directly on a model changes only that in-memory
object. **Use the service to persist changes** from other project modules.

## 1. Pass the real fitness profile after login

The included home page accepts optional connection arguments while preserving
your existing `create_home_page(window)` call.

Once login is implemented, create the home page *after successful login*, with
the actual **fitness profile ID** for the authenticated user:

```python
from calorie_repository import SQLiteCalorieRepository, default_database_path
from calorie_service import CalorieTrackerService
from home_page import create_home_page

# Create this service once in your application controller.
calorie_service = CalorieTrackerService(
    SQLiteCalorieRepository(default_database_path())
)

# Run this after successful authentication / profile lookup.
# signed_in_profile is the Fitness Profile object your team will provide.
home_page = create_home_page(
    window,
    tracker_service=calorie_service,
    profile_id=signed_in_profile.profileID,
)
home_page.pack(fill="both", expand=True)
```

Replace the current startup-time home-page creation in `authorization_page.py`
with this login-time creation when your account code is ready. Do not construct
a second home page on top of the original one. Hide the login/signup frames
using the same `pack_forget()` approach your existing code uses.

Use the fitness profile's ID, which may differ from `userID`. IDs must be
positive Python integers. On logout or account switching, destroy the previous
home and tracker frames and create new frames with the next signed-in profile.
A page retains the profile ID it was created with.

## 2. Open the page from another navigation controller

```python
from calorie_tracker_page import create_calorie_tracker_page

tracker_page = create_calorie_tracker_page(
    window,
    service=calorie_service,
    profile_id=signed_in_profile.profileID,
    on_back=show_home_page,
    on_change=refresh_dashboard,  # Optional: accepts a summary dict.
)
tracker_page.pack(fill="both", expand=True)
```

`on_back` takes no arguments. `on_change(summary)` is called after a successful
add/delete and reload. It receives totals for the **selected date**, which may
not be today. A dashboard showing today should check the date or request its
own summary. `on_change` is a local UI callback, not a cross-process event bus.

Use a window of at least 760 × 600 for this page (the included launchers set
this). Keep Tkinter widget operations on Tkinter's main thread.

## 3. Connect completed workouts

```python
from datetime import date

# These example values would come from your workout / exercise objects.
entry_id = calorie_service.log_workout(
    profile_id=signed_in_profile.profileID,
    day=date.today(),
    exercise_id=42,
    name="Cycling",
    minutes=30,
    calories_per_minute=8.5,
)

# If the tracker is already on screen, reload it after the workout is saved.
tracker_page.refresh()
```

This example logs 255 kcal and stores the exercise ID. It uses the rate supplied
by your exercise module; it does not look up a rate or read other modules by
itself. Call it once per completed workout and retain the returned entry ID.
There is no automatic subscription to workout changes and no retry deduplication.
If a workout is deleted or corrected, your workout controller can delete the
linked calorie entry with `delete_entry(profile_id, day, entry_id)` and log its
replacement. Avoid logging the same workout again manually in the tracker.

## 4. Read totals from goals or the dashboard

```python
summary = calorie_service.get_summary(signed_in_profile.profileID, "2026-11-10")
consumed = summary["caloriesConsumed"]
burned = summary["caloriesBurned"]
net = summary["netCalories"]
```

The dictionary also includes `trackerID`, `profileID`, and `date` (an ISO string).
The goals module can compare these totals with its own stored goal. Goals,
friends, admin permissions, and profile measurements remain owned by their
existing/future modules; this feature does not reimplement them.

## 5. Replace local SQLite with your team's backend

Implement the `CalorieRepository` protocol in `calorie_repository.py`:

| Method | Required result |
| --- | --- |
| `get_tracker(profile_id, day)` | A `CalorieTracker` with that profile, date, stable tracker ID, and all saved `CalorieEntry` objects |
| `add_entry(profile_id, day, entry)` | Save one entry atomically; return its positive integer entry ID |
| `delete_entry(profile_id, day, entry_id)` | Delete only if profile and day both match; return `True` if removed, otherwise `False` |

Every loaded entry needs a unique, positive `entry_id` because the table uses
that ID when deleting an item. Preserve `exercise_id` for linked workouts.
Return an empty tracker for days without entries. Keep entries in a consistent
order and recompute totals from their calories. Raise `CalorieStorageError`
for connection / storage errors; the UI displays that error and preserves input.

Then create the service with your new adapter:

```python
# team_repository is your team's object implementing the three methods above.
calorie_service = CalorieTrackerService(team_repository)
```

Your team has not supplied a backend API or account schema yet, so there are
no invented endpoints or server credentials in this package. Your backend must
authorize profile access using the authenticated session; a profile ID passed
by a frontend alone is not authentication. The local implementation scopes its
queries by profile and day but does not implement account security.

The included service calls are synchronous, which is suitable for local SQLite.
If your adapter uses a network API, run slow requests in a worker and apply
widget updates with `window.after(...)` on the main thread so the interface
stays responsive. Update the page's loading flow when adding that adapter.
