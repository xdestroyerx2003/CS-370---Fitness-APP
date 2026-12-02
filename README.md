# Thrive Fitness

A Python/Tkinter desktop school project with the original white and dark green
theme, a shared sidebar, a fuller home dashboard, and food photos and illustrated
workout movements. No extra Python packages, image downloads or Internet
connection are needed to use the app. Keep the bundled `assets` folder beside
the Python files; extract the whole ZIP, not only `main.py`.

## Run in VS Code

1. Extract the ZIP completely. Open the extracted `CS-370---Fitness-APP-main`
   folder in VS Code using **File > Open Folder**.
2. Install/select Python **3.10 or newer**. In VS Code press **Ctrl+Shift+P**,
   choose **Python: Select Interpreter**, and select your Python installation.
   Install Microsoft's Python extension if that command is missing.
3. Open `main.py` and choose **Run Python File in Terminal** from the play-button
   menu. Sign in, create an account, or click **Try the demo profile**.

Alternatively, in a terminal opened in this folder:

```text
python main.py
```

`python authorization_page.py` also opens the complete app. For direct access:
`python calorie_tracker_page.py` or `python workout_planner.py`.

If Windows says Python was not found, restart VS Code after installing Python
and select the actual installed interpreter. Run using the Python extension's
play button. This app does not require PowerShell profile scripts or a virtual
environment. If `tkinter` is missing, enable Tcl/Tk in your Python installation;
Linux distributions commonly provide it as `python3-tk`.

## Use the app

**Overview:** Today's food, exercise and net totals, a chart of the last seven
days, recent activity and shortcuts. Empty states use your actual empty data;
sample logs are not inserted into your account.

**Calorie tracker:** Browse 40 foods, filter by category or search by name.
Click a card's **+ Add** to log one serving to the meal selected on the right.
For another portion, click the card, select servings and meal, then **+ Add
food**. Each picture and portion description identifies the preset. **Daily
log** lists food, manual exercise and linked workout calories. **Manual**
keeps the option to enter a food or calorie amount not in the library.

**Create a food:** Click **+ Create food**. Name it and choose ingredients from
54 options, including foods and cooking extras such as oil, flour and vegetables.
Choose amounts from the dropdown or type a precise amount in grams or servings,
then click **+ Add**. Use **Edit selected / Update** or **Remove** to adjust an
ingredient. Set how many servings the complete recipe makes. Calories per
serving are the total ingredient calories divided by that number. **Choose
picture** opens all 40 food photos. **Save food** adds it to **My foods**;
it is saved across restarts and can be logged like any preset. Selecting a saved
custom food exposes **Edit food** and **Delete food**. Past calorie logs retain
their original calories when a recipe is edited or removed.

**Workout tracker:** Browse 24 illustrated exercises. Each set has its own
**reps and weight row**. Adjust rows independently, use **+ Add set**, the set
count dropdown, or an **x** to remove a row, then **+ Log workout**. Weight dropdowns
increase by **5 kg** (0-300) or **5 lb** (0-660). Zero means no external weight.
Switching units converts every visible set's weight and rounds to the nearest five;
it does not reinterpret 50 kg as 50 lb. Timed exercises show minutes instead of
sets/reps/load. Rest seconds are available farther down the details panel.
In **My log**, select a saved workout and choose **View sets** (or double-click)
to see the original reps and weight for every set. Different sets show **Varies**
in the summary table. Unsaved choices stay with each exercise while switching
between exercises; completed logs must be saved before closing the app.

**Preset routines:** Five shortcuts group three exercises each. Choose **Use
routine**. Use **Edit exercise in this routine** to choose a movement and edit
its own sets, weights, rest or minutes. Each exercise retains its separate
choices. Click **Log 3 exercises** to save the group in one transaction.
These shortcuts record completed activity; they are not personalized plans.

**Dates and history:** Use the date arrows or enter YYYY-MM-DD and click
**View**. **Today** returns to the current date. Additions and deletions apply
only to the viewed day and profile. A pending date must be applied first.

**Deleting:** Select a log row and choose **Delete selected**. A linked workout
and its burned-calorie entry are removed together from either tracker.
The **Add** and **Log** buttons stay visible on smaller windows; scroll the
library or details panel to reach additional choices.

## Important project assumptions

- Sign-in and sign-up use accounts stored on this device. Passwords are stored as
  salted hashes. The demo uses profile ID 1 and needs no account.
- Workout calories are **rough classroom estimates**. Until your team connects
  profile weight, the model uses a labeled **75 kg reference bodyweight**.
  Strength duration assumes 3 seconds per rep plus selected rests. Lifted load
  affects a small, unvalidated demonstration multiplier. Reps, sets and load
  alone do not accurately determine energy expenditure. Open **How estimates
  work** or read `ESTIMATES.md` for the full assumptions and sources.
- Food values are approximate per listed serving. Eight fruit portions use the
  FDA poster; the other presets are illustrative school-project portions.
  Brands, preparation and actual portions can differ.
- Net calories mean logged food minus logged exercise; they exclude resting
  energy expenditure and are not a recommended daily target.

## Data and backend integration

The app saves sign-ins, food and workout logs, recipes, profiles, and friend
lists to a local SQLite file outside the project folder:

- Windows: `%LOCALAPPDATA%\Thrive\calorie_tracker.sqlite3`
- Fallback: `~/.thrive/Thrive/calorie_tracker.sqlite3`

Uploaded profile pictures are stored in the database's sibling `avatars`
folder. Close Thrive and back up the entire Thrive data folder before moving to
another computer. Keep any `accounts` folder from an older build in that backup.
On the same computer and Windows user account, the updated app reads the same
data folder after you replace the project files.

See `BACKEND_CONNECTION.md` for the service interfaces, profile-weight callback,
transaction requirements and examples. `TEAM_README.md` preserves your team's
original project description. `CHANGELOG.md` lists which existing files changed.

## Main files

| File | Responsibility |
| --- | --- |
| `main.py`, `authorization_page.py` | Startup and account sign-in/sign-up |
| `app_shell.py`, `home_page.py` | Shared navigation and dashboard |
| `calorie_tracker_page.py`, `workout_planner.py` | Click-to-log user interfaces |
| `ui_theme.py`, `illustrations.py` | Shared theme, responsive widgets, bundled images |
| `preset_catalog.py` | Food, exercise and routine presets |
| `calorie_tracker.py`, `workout_models.py` | Records, validation and calculations |
| `calorie_service.py`, `workout_service.py` | Backend-independent operations |
| `calorie_repository.py` | SQLite storage and repository contracts |
| `recipe_models.py`, `recipe_service.py`, `recipe_builder.py` | Ingredient calculations, saved foods and picture picker |
| `assets` | Food and workout PNGs in three sizes |

## Optional project files

The app runs with the top-level Python files and the full `assets` directory.
`accounts.py` is a legacy account implementation. This build signs in through
`account_service.py` and `account_repository.py`.

The `PREVIEW*.png` screenshots, `.vscode` settings, `.gitignore`,
`__pycache__` directories, `.pyc` files, `.DS_Store`, and documentation are
optional for running the app. Keep `tests` and `artwork` when working on the
project: the artwork test checks that the historical SVGs are present. The
legacy artwork builder recreates the older pictures, so running it replaces
the current PNGs.

## Tests

```text
python -m unittest discover -s tests -v
```

There are 27 model/storage/artwork tests and 10 desktop tests. Desktop tests open temporary
windows and skip on Linux without a display. Tests use temporary databases,
never the app's saved data. `TEST_RESULTS.txt` records validation of this version.
Development GUI checks ran on Linux/Tk; Windows-specific visual rendering still
needs a quick check on your team's computers.

`PREVIEW.png`, `PREVIEW_FOODS.png`, `PREVIEW_WORKOUTS.png`, `PREVIEW_SIGNIN.png`,
`PREVIEW_RECIPES.png`, `PREVIEW_SET_DETAILS.png` and `PREVIEW_ARTWORK.png`
show earlier versions of the interface. Logs in those previews are test data.
