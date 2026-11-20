# Profiles and friends - November 19, 2026

- New My profile page (also reachable from the dashboard's Edit profile button): change the
  username, bio and profile picture (8 built-in colors or an uploaded picture).
- New Friends page: My friends / Find people tabs with search, view any profile, add or remove friends.
  Seven sample profiles are included (John Doe, LeBron James, Batman, Nathan Agustin, Rigil Cabuhay,
  David Fajardo, Conner Martin). Everything is stored locally in the existing SQLite file.
- The dashboard now shows your picture, username, bio and friend count; the sidebar has My profile and Friends.
- New files: `social_models.py`, `social_repository.py`, `social_service.py`, `avatars.py`,
  `profile_page.py`, `friends_page.py`, `tests/test_social.py`. Updated: `app_shell.py`, `home_page.py`.
- Uploaded pictures are saved in an `avatars` folder next to the database. JPG uploads need
  Pillow (`pip install pillow`); without it only PNG and GIF files can be chosen.

# Individual sets, custom foods and artwork - November 18, 2026

- Each completed workout set now has its own reps and lifted-weight row.
  Add/remove sets, convert kg/lb for all visible rows, and inspect saved rows
  using View sets. Each exercise retains its own unsaved draft while navigating.
- Routines have an exercise selector: configure each movement independently
  before logging the group atomically. The old uniform-set service API remains.
- Added an ingredient builder with 54 choices, editable amounts in grams or
  servings, recipe yield, live calorie totals, and a searchable 40-picture gallery.
  Custom foods can be saved, edited, deleted and logged under My foods.
- Replaced reused icons with 64 distinct original illustrations: 40 foods and
  24 exercise/equipment poses. Larger catalog art, editable SVG sources and
  three bundled PNG sizes provide clean offline rendering without app dependencies.
- Added set-detail JSON and owner-scoped custom-food storage through additive
  SQLite migrations. Previous calorie/workout records and estimates are kept.
- Added recipe service/model/UI modules, new regression tests and previews.
  Updated backend contracts, run instructions and estimator documentation.
- The new calorie model sums each set's own work contribution; its unvalidated
  classroom load factor applies to work time only. The default remains a labeled
  75 kg reference until the profile callback is connected.

The sections below describe the preceding UI refresh.

# UI and preset refresh - November 18, 2026

## Existing files updated

- `authorization_page.py`: redesigned sign-in and sign-up layouts; password
  masking/show toggle; explicit demo account behavior; import-safe startup.
- `home_page.py`: replaced the sparse welcome page with today's totals, a real
  seven-day chart, recent activity and navigation shortcuts.
- `calorie_tracker_page.py`: food picture library, serving/meal dropdowns,
  searchable presets, daily history, a custom-entry dialog and responsive panels.
- `workout_planner.py`: the previously empty file now contains the workout
  library, routine picker, weight/unit controls, live estimates and history.
- `calorie_service.py`: added preset-food logging; earlier public APIs retained.
- `calorie_repository.py`: added transactional workout details and linked
  calorie deletion; existing data path and calorie tables retained.
- `README.md`, `BACKEND_CONNECTION.md`, `TEST_RESULTS.txt`, `PREVIEW.png`:
  updated to describe and demonstrate this version.

## New files

`main.py`, `app_shell.py`, `ui_theme.py`, `illustrations.py`, `preset_catalog.py`,
`workout_models.py`, `workout_service.py`, `ESTIMATES.md`, this changelog,
`tests/test_trackers.py`, `tests/test_ui.py`, and three extra preview images.

`calorie_tracker.py` and `TEAM_README.md` retain their original contents.
No saved database, credentials, external account connection or test data is
included in the ZIP. Authentication, fitness profiles, goals, friends and admin
features still need your team's integration.
