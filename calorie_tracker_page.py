"""Thrive's Tkinter calorie page. All data changes go through the service."""

from datetime import date, timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from calorie_repository import CalorieStorageError, SQLiteCalorieRepository, default_database_path
from calorie_service import CalorieTrackerService
from calorie_tracker import normalize_date, validate_profile_id


# Match the team's existing home and authorization pages.
GREEN = "#10261d"
WHITE = "white"
TEXT = "#333333"
MUTED = "#59665f"
LIGHT = "#f1f6f3"
ERROR = "#a52a2a"


def make_button(parent, text, command, primary=False):
    return tk.Button(
        parent, text=text, command=command, font=("Arial", 11, "bold"),
        bg=GREEN if primary else WHITE, fg=WHITE if primary else GREEN,
        activebackground="#244b39" if primary else LIGHT,
        activeforeground=WHITE if primary else GREEN, cursor="hand2",
        relief="flat", borderwidth=0, padx=12, pady=7,
    )


class CalorieTrackerPage(tk.Frame):
    def __init__(self, window, service: CalorieTrackerService, profile_id: int,
                 on_back=None, on_change=None):
        super().__init__(window, bg=WHITE)
        self.service = service
        self.profile_id = validate_profile_id(profile_id)
        self.on_change = on_change
        self.active_day = date.today()
        self.day_var = tk.StringVar(self, self.active_day.isoformat())
        self.status_var = tk.StringVar(self)
        self.summary_vars = [tk.StringVar(self, "—") for _ in range(3)]
        self.food_name = tk.StringVar(self)
        self.food_calories = tk.StringVar(self)
        self.meal = tk.StringVar(self, "Breakfast")
        self.exercise_name = tk.StringVar(self)
        self.exercise_calories = tk.StringVar(self)
        self.loaded = False
        self.current_summary = None

        # Use grid for the page so the entry list grows with the window.
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)
        header = tk.Frame(self, bg=WHITE)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 10))
        if on_back is not None:
            make_button(header, "< Home", on_back).pack(side="right")
        tk.Label(header, text="Calorie Tracker", font=("Arial", 26, "bold"),
                 bg=WHITE, fg=GREEN).pack(anchor="w")
        tk.Label(header, text="Track your food, movement, and daily balance.",
                 font=("Arial", 11), bg=WHITE, fg=MUTED).pack(anchor="w", pady=(4, 0))

        dates = tk.Frame(self, bg=WHITE)
        dates.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 10))
        tk.Label(dates, text="Date", font=("Arial", 11, "bold"), bg=WHITE, fg=GREEN).pack(side="left")
        make_button(dates, "<", lambda: self._move_day(-1)).pack(side="left", padx=(8, 2))
        date_entry = tk.Entry(dates, textvariable=self.day_var, width=12, font=("Arial", 12))
        date_entry.pack(side="left")
        date_entry.bind("<Return>", lambda event: self._view_day())
        make_button(dates, ">", lambda: self._move_day(1)).pack(side="left", padx=(2, 6))
        make_button(dates, "View day", self._view_day, True).pack(side="left", padx=(0, 6))
        make_button(dates, "Today", self._today).pack(side="left")
        make_button(dates, "Refresh", self.refresh).pack(side="right")

        summaries = tk.Frame(self, bg=WHITE)
        summaries.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 10))
        for column, (label, variable) in enumerate(zip(
            ("Food consumed", "Exercise burned", "Net calories"), self.summary_vars
        )):
            summaries.columnconfigure(column, weight=1, uniform="summary")
            card = tk.Frame(summaries, bg=LIGHT, padx=14, pady=10)
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 5, 0))
            tk.Label(card, text=label, font=("Arial", 11), bg=LIGHT, fg=GREEN).pack(anchor="w")
            tk.Label(card, textvariable=variable, font=("Arial", 20, "bold"),
                     bg=LIGHT, fg=GREEN).pack(anchor="w", pady=(3, 0))

        forms = tk.Frame(self, bg=WHITE)
        forms.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 12))
        forms.columnconfigure(0, weight=1, uniform="forms")
        forms.columnconfigure(1, weight=1, uniform="forms")
        food = self._form(forms, "Log food", 0)
        exercise = self._form(forms, "Log exercise", 1)
        self.food_name_entry = self._entry(food, "Food name", self.food_name, 0)
        self._entry(food, "Calories (kcal)", self.food_calories, 1)
        tk.Label(food, text="Meal", font=("Arial", 10), bg=WHITE, fg=TEXT).grid(row=2, column=0, sticky="w", pady=3)
        ttk.Combobox(food, textvariable=self.meal, values=("Breakfast", "Lunch", "Dinner", "Snack", "Other"),
                     state="readonly", width=15).grid(row=2, column=1, sticky="ew", pady=3)
        self.add_food_button = make_button(food, "Add food", self._add_food, True)
        self.add_food_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(7, 0))
        self._entry(exercise, "Exercise name", self.exercise_name, 0)
        self._entry(exercise, "Calories burned", self.exercise_calories, 1)
        tk.Label(exercise, text="Enter your logged or estimated kcal.", font=("Arial", 10),
                 bg=WHITE, fg=MUTED).grid(row=2, column=0, columnspan=2, sticky="w", pady=3)
        self.add_exercise_button = make_button(exercise, "Add exercise", self._add_exercise, True)
        self.add_exercise_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(7, 0))

        history = tk.Frame(self, bg=WHITE)
        history.grid(row=4, column=0, sticky="nsew", padx=24)
        history.columnconfigure(0, weight=1)
        history.rowconfigure(1, weight=1)
        self.history_title = tk.Label(history, font=("Arial", 12, "bold"), bg=WHITE, fg=GREEN)
        self.history_title.grid(row=0, column=0, sticky="w", pady=(0, 7))
        # A named style affects this table without changing the rest of the app.
        style = ttk.Style(self)
        style.configure("Thrive.Treeview", font=("Arial", 10), rowheight=27)
        style.configure("Thrive.Treeview.Heading", font=("Arial", 10, "bold"))
        self.tree = ttk.Treeview(history, columns=("type", "name", "category", "calories"),
                                 show="headings", selectmode="browse", height=4, style="Thrive.Treeview")
        for key, title, width, anchor in (
            ("type", "Type", 90, "w"), ("name", "Name", 230, "w"),
            ("category", "Category", 110, "w"), ("calories", "kcal", 100, "e")
        ):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=65, anchor=anchor)
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(history, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<<TreeviewSelect>>", self._selection_changed)

        footer = tk.Frame(self, bg=WHITE)
        footer.grid(row=5, column=0, sticky="ew", padx=24, pady=(8, 15))
        self.delete_button = make_button(footer, "Delete selected", self._delete_selected)
        self.delete_button.pack(side="right")
        self.delete_button.configure(state="disabled")
        self.status_label = tk.Label(footer, textvariable=self.status_var, font=("Arial", 10),
                                     bg=WHITE, fg=MUTED, anchor="w", justify="left", wraplength=510)
        self.status_label.pack(side="left", fill="x", expand=True)
        self.refresh()

    def _form(self, parent, title, column):
        frame = tk.LabelFrame(parent, text=title, font=("Arial", 12, "bold"),
                              bg=WHITE, fg=GREEN, padx=12, pady=8,
                              relief="solid", borderwidth=1)
        frame.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (0, 0))
        frame.columnconfigure(1, weight=1)
        return frame

    @staticmethod
    def _entry(parent, text, variable, row):
        tk.Label(parent, text=text, font=("Arial", 10), bg=WHITE, fg=TEXT).grid(
            row=row, column=0, sticky="w", padx=(0, 8), pady=3)
        entry = tk.Entry(parent, textvariable=variable, font=("Arial", 11), width=16)
        entry.grid(row=row, column=1, sticky="ew", pady=3)
        return entry

    def _status(self, text, error=False):
        self.status_var.set(text)
        self.status_label.configure(fg=ERROR if error else GREEN)

    def _view_day(self):
        try:
            selected = normalize_date(self.day_var.get().strip())
        except ValueError as error:
            self._status(str(error), True)
            return
        self.active_day = selected
        self.day_var.set(selected.isoformat())
        self.refresh()

    def _move_day(self, offset):
        try:
            selected = self.active_day + timedelta(days=offset)
        except OverflowError:
            self._status("That date is outside the supported date range.", True)
            return
        self.day_var.set(selected.isoformat())
        self._view_day()

    def _today(self):
        self.day_var.set(date.today().isoformat())
        self._view_day()

    def refresh(self):
        """Reload saved data when this page is shown or a workout changes."""
        try:
            tracker = self.service.get_tracker(self.profile_id, self.active_day)
        except (CalorieStorageError, ValueError) as error:
            self.loaded = False
            self.current_summary = None
            for variable in self.summary_vars:
                variable.set("—")
            self.tree.delete(*self.tree.get_children())
            self.history_title.configure(text=f"Entries for {self.active_day.isoformat()}")
            self.add_food_button.configure(state="disabled")
            self.add_exercise_button.configure(state="disabled")
            self.delete_button.configure(state="disabled")
            self._status(str(error), True)
            return False
        self.loaded = True
        self.current_summary = tracker.to_dict()
        self.add_food_button.configure(state="normal")
        self.add_exercise_button.configure(state="normal")
        values = (tracker.caloriesConsumed, tracker.caloriesBurned, tracker.calculateNetCalories())
        for variable, value in zip(self.summary_vars, values):
            variable.set(f"{value:,.2f}".rstrip("0").rstrip("."))
        self.tree.delete(*self.tree.get_children())
        for entry in tracker.entries:
            self.tree.insert("", "end", iid=str(entry.entry_id), values=(
                "Food" if entry.entry_type == "food" else "Exercise",
                entry.description, entry.category, f"{entry.calories:,.2f}".rstrip("0").rstrip("."),
            ))
        self.history_title.configure(text=f"Entries for {self.active_day.isoformat()}")
        self.delete_button.configure(state="disabled")
        self._status("Net = food consumed - exercise burned (kcal)." if tracker.entries
                     else "No entries for this day. Add food or exercise to get started.")
        return True

    def _check_day(self):
        if not self.loaded:
            raise ValueError("Refresh the day before making changes.")
        if normalize_date(self.day_var.get().strip()) != self.active_day:
            raise ValueError("Click View day before making changes for a different date.")

    def _save(self, action, fields, success_message):
        try:
            self._check_day()
            action()
        except (ValueError, CalorieStorageError) as error:
            self._status(str(error), True)
            return
        # Clear inputs only after storage confirms the write succeeded.
        for field in fields:
            field.set("")
        if self.refresh():
            self._status(success_message)
            if self.on_change is not None:
                self.on_change(dict(self.current_summary))
        else:
            self._status("Saved successfully, but refresh failed. Click Refresh to reload.", True)

    def _add_food(self):
        self._save(lambda: self.service.log_food(
            self.profile_id, self.active_day, self.food_name.get(), self.food_calories.get(), self.meal.get()),
            (self.food_name, self.food_calories), "Food saved.")

    def _add_exercise(self):
        self._save(lambda: self.service.log_burned(
            self.profile_id, self.active_day, self.exercise_name.get(), self.exercise_calories.get()),
            (self.exercise_name, self.exercise_calories), "Exercise saved.")

    def _selection_changed(self, event=None):
        self.delete_button.configure(state="normal" if self.loaded and self.tree.selection() else "disabled")

    def _delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            self._status("Select an entry to delete.", True)
            return
        try:
            self._check_day()
        except ValueError as error:
            self._status(str(error), True)
            return
        name = self.tree.item(selected[0], "values")[1]
        if not messagebox.askyesno("Delete entry", f'Delete "{name}" from this day?', parent=self):
            return

        def remove():
            if not self.service.delete_entry(self.profile_id, self.active_day, int(selected[0])):
                raise ValueError("That entry was already removed. Click Refresh.")

        self._save(remove, (), "Entry deleted.")


def create_calorie_tracker_page(window, service, profile_id, on_back=None, on_change=None):
    # Match create_home_page(window): return a frame for the caller to display.
    return CalorieTrackerPage(window, service, profile_id, on_back, on_change)


def main():
    window = tk.Tk()
    window.title("Thrive • Calorie Tracker (Demo)")
    window.geometry("920x680")
    window.minsize(760, 600)
    try:
        service = CalorieTrackerService(SQLiteCalorieRepository(default_database_path()))
    except CalorieStorageError as error:
        messagebox.showerror("Thrive", str(error), parent=window)
        window.destroy()
        return
    page = create_calorie_tracker_page(window, service, profile_id=1)
    page.pack(fill="both", expand=True)
    window.mainloop()


if __name__ == "__main__":
    main()
