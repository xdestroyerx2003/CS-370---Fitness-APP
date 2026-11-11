"""The team's home page with one connection to the calorie tracker."""

from datetime import date
import tkinter as tk
from tkinter import messagebox

from calorie_repository import CalorieStorageError, SQLiteCalorieRepository, default_database_path
from calorie_service import CalorieTrackerService
from calorie_tracker_page import create_calorie_tracker_page


def create_home_page(window, *, tracker_service=None, profile_id=None):
    # The current authorization page can still call create_home_page(window).
    # Later, pass the shared service and the signed-in user's fitness profile ID.
    demo_mode = profile_id is None
    current_profile_id = 1 if demo_mode else profile_id
    home_page = tk.Frame(window, bg="white")
    tracker_page = None
    service = tracker_service

    tk.Label(home_page, text="Welcome to Thrive!", font=("Arial", 28, "bold"),
             bg="white", fg="#10261d").pack(pady=(80, 20))
    tk.Label(home_page, text="Build healthy habits, one day at a time.", font=("Arial", 14),
             bg="white", fg="#333333").pack()
    summary_var = tk.StringVar(home_page, "Open your calorie tracker to see today's balance.")
    tk.Label(home_page, textvariable=summary_var, font=("Arial", 12),
             bg="white", fg="#333333", wraplength=650).pack(pady=(22, 8))

    def update_summary():
        if service is None:
            return
        try:
            summary = service.get_summary(current_profile_id, date.today())
            summary_var.set(
                f"Today: {summary['caloriesConsumed']:g} kcal consumed  •  "
                f"{summary['caloriesBurned']:g} burned  •  {summary['netCalories']:g} net"
            )
        except (CalorieStorageError, ValueError):
            summary_var.set("Today's calorie summary is unavailable. Open the tracker to retry.")

    def show_home():
        tracker_page.pack_forget()
        home_page.pack(fill="both", expand=True)
        update_summary()

    def show_tracker():
        nonlocal tracker_page, service
        try:
            if service is None:
                service = CalorieTrackerService(SQLiteCalorieRepository(default_database_path()))
            if tracker_page is None:
                tracker_page = create_calorie_tracker_page(
                    window, service, current_profile_id, on_back=show_home,
                    on_change=lambda summary: update_summary(),
                )
            else:
                tracker_page.refresh()
        except (CalorieStorageError, ValueError) as error:
            messagebox.showerror("Calorie Tracker", str(error), parent=window)
            return
        window.minsize(760, 600)
        home_page.pack_forget()
        tracker_page.pack(fill="both", expand=True)

    tk.Button(home_page, text="Open Calorie Tracker", font=("Arial", 12, "bold"),
              bg="#10261d", fg="white", width=23, pady=10, cursor="hand2",
              command=show_tracker).pack(pady=12)
    if demo_mode:
        tk.Label(home_page, text="Demo profile • Sign-in is not connected to saved profiles yet.",
                 font=("Arial", 10), bg="white", fg="#59665f").pack(pady=6)
    update_summary()
    return home_page
