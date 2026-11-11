# Thrive Calorie Tracker

A working Tkinter calorie tracker for your team's Thrive project. It uses the
same white background, dark green (`#10261d`), and Arial fonts as the home and
authorization pages you supplied. The code has short comments explaining each
part.

## Run it

Use **Python 3.10 or newer with Tkinter**. There are no pip dependencies.
Tkinter and SQLite are included with the usual Windows Python installation.
On systems without Tkinter, install your operating system's Python Tk package.

1. Extract the ZIP. Keep the Python files together in the extracted folder.
2. Open a terminal in that folder.
3. Run the team's login page:

```bash
python authorization_page.py
```

4. Click **Log In**, then **Open Calorie Tracker**.

To open only the tracker:

```bash
python calorie_tracker_page.py
```

The existing login remains a prototype: it does not verify credentials or save
accounts. Both launch paths use **demo fitness profile 1** until your team
passes an authenticated fitness profile ID. Different usernames typed into the
current login therefore share that demo data.

## What works

- Add named food entries with a meal category and calorie amount.
- Add named exercise entries with calories burned.
- See food consumed, exercise burned, and net calories update immediately.
- Choose a date, use the previous/next day buttons, or return to Today.
- View and delete saved entries for the selected day.
- Keep separate daily logs for different fitness profile IDs.
- Close and reopen the program without losing saved entries.
- Return Home and see today's totals in the dashboard summary.

Net calories means **logged food calories minus logged exercise calories**.
It does not include resting metabolism or calculate total daily energy needs.
There is no food lookup API or automatic calorie estimation in the manual form.

Calorie amounts are positive numbers rounded to two decimal places. The input
range per entry is 0.01 through 1,000,000,000 kcal. This is a software input limit.
The net total can be negative. Invalid names, numbers, or dates are explained
on the page without saving the entry.

## Files

| File | Purpose |
| --- | --- |
| `authorization_page.py` | Your original authorization page, unchanged |
| `home_page.py` | Your home page extended with tracker navigation and today's summary |
| `calorie_tracker_page.py` | Tkinter page and standalone launcher |
| `calorie_tracker.py` | Calorie entries, UML methods, validation, and calculations |
| `calorie_service.py` | Shared operations for the page, workouts, and dashboard |
| `calorie_repository.py` | Storage interface and working local SQLite storage |
| `BACKEND_CONNECTION.md` | Connection instructions and examples for your teammates |
| `tests/` | Calculation, storage, integration, and GUI checks |
| `originals/home_page.py` | A copy of the home page you originally supplied |
| `TEAM_README.md` | Your original project description |

## Saved data

On Windows the default file is
`%LOCALAPPDATA%\Thrive\calorie_tracker.sqlite3`.
Without that environment variable it is
`~/.thrive/Thrive/calorie_tracker.sqlite3`.
Data is created only when the tracker is first opened or its launcher runs.
No example meals or test data are inserted into your normal database.

This database is the working local storage for this feature. Your team's
shared backend and account system still need to be connected; follow
`BACKEND_CONNECTION.md`. The service and storage interface let you replace
local storage without rewriting the page.

## Check it

Run from this folder:

```bash
python -m unittest discover -s tests -v
```

The tests use temporary databases and do not touch your normal saved data.
GUI checks skip automatically when no desktop display is available.
