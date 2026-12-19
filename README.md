# Thrive Fitness

Thrive is an offline desktop app built with Python, Tkinter and SQLite. Track meals and workouts, create recipes, and see a seven-day summary of your activity.

## Run locally

Use Python 3.10 or newer with Tkinter installed. Open a terminal in the folder containing `main.py` and run

```sh
python main.py
```

On macOS or Linux, use `python3 main.py` if needed. Run `python -m tkinter` to check that Python can open a Tk window. The app uses the standard library and the included `assets/` folder.

Choose **Try the demo profile** to explore without creating an account. To try the linked trackers, log an exercise in **Workout tracker** and check the same date in **Calorie tracker**.

## Features

- Browse 40 foods, enter portions, or build a recipe from 54 ingredients.
- Log 24 exercises individually or use preset routines. Record reps and weight for each set, switch between kg and lb, or enter minutes for timed exercises.
- Review daily totals and workout history. See [how estimates work](ESTIMATES.md) for the calculation and the 75 kg reference weight.
- Edit a local profile and explore the friends list with fictional sample profiles.

## Local data

This demo uses a separate data folder. The app creates `calorie_tracker.sqlite3` and stores uploaded profile pictures in an adjacent `avatars/` folder.

- Windows uses `%LOCALAPPDATA%\ThriveDemo`.
- Other systems use `~/.thrive/ThriveDemo` when `LOCALAPPDATA` is unset.

The demo profile persists between sessions. People using the same local database can see each other’s profile names, bios and pictures. Use sample data for walkthroughs. Anyone with access to the local operating-system account can manage the database and grant admin roles.

To try account management, register a local test user, then run `python main.py --grant-admin your_username` with that username. Sign back in to search accounts and suspend or restore sign-in. Use `python main.py --revoke-admin your_username` to remove the role.

## Tests

The image tests use Pillow, which also enables JPEG uploads in the app.

```sh
python -m pip install Pillow
python -m unittest discover -s tests -v
```

The tests use temporary databases. Run them with a graphical display to include the Tkinter checks.

## Images

All images load offline. The catalog includes 26 Creative Commons food photos, 14 generated food images and 24 generated exercise illustrations. Keep [image credits](IMAGE_CREDITS.md) with the app when sharing it.
