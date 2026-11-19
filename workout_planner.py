"""Preset workout picker. All calculation and storage live outside this UI."""

from datetime import date
import tkinter as tk
from tkinter import messagebox
from calorie_repository import CalorieStorageError
from calorie_tracker import validate_profile_id
from preset_catalog import EXERCISES, EXERCISE_CATEGORIES, ROUTINES, EXERCISE_BY_ID
from workout_models import weight_options, to_kg, POUNDS_PER_KG
from illustrations import exercise_picture, picture
from ui_theme import (BG, WHITE, GREEN, MINT, MUTED, ERROR, label, button, card,
                      combo, entry, StatCard, DateControl, Catalog, ScrollFrame,
                      data_table, number)


class WorkoutTrackerPage(tk.Frame):
    def __init__(self, parent, service, profile_id, on_change=None):
        super().__init__(parent, bg=BG)
        self.service = service
        self.profile_id = validate_profile_id(profile_id)
        self.on_change = on_change
        self.active_day = date.today()
        self.loaded = False
        self.selected_exercise = EXERCISES[0]
        self.selected_routine = None
        self.drafts = {}
        self.set_rows = []
        self._loading_editor = True
        self.routine_move = tk.StringVar(self)
        self._changing_unit = False
        self._last_unit = "kg"
        self.search = tk.StringVar(self)
        self.category = tk.StringVar(self, "All exercises")
        self.sets = tk.StringVar(self, "3")
        self.reps = tk.StringVar(self, "10")
        self.load = tk.StringVar(self, "0")
        self.unit = tk.StringVar(self, "kg")
        self.minutes = tk.StringVar(self, "10")
        self.rest = tk.StringVar(self, "60")
        self.status_var = tk.StringVar(self)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = tk.Frame(self, bg=BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        title = tk.Frame(header, bg=BG)
        title.pack(side="left")
        label(title, "Workout tracker", size=25, bold=True).pack(anchor="w")
        label(title, "Pick a movement. Set your numbers. Log it.", color=MUTED).pack(anchor="w", pady=(3, 0))
        self.dates = DateControl(header, self._change_date)
        self.dates.pack(side="right", anchor="n", pady=5)
        self.day_var = self.dates.variable
        summary = tk.Frame(self, bg=BG)
        summary.grid(row=1, column=0, sticky="ew", pady=(0, 17))
        self.stats = []
        for i, (name, sub) in enumerate((("Exercises logged", "movements recorded for this day"),
                                         ("Estimated time", "minutes, including assumed rests"),
                                         ("Estimated burn", "kcal / rough classroom estimate"))):
            summary.columnconfigure(i, weight=1, uniform="stat")
            stat = StatCard(summary, name, sub, dark=i == 2)
            stat.grid(row=0, column=i, sticky="nsew", padx=(0, 12 if i < 2 else 0))
            self.stats.append(stat)

        body = tk.Frame(self, bg=BG)
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=280)
        body.rowconfigure(1, weight=1)
        tabs = tk.Frame(body, bg=BG)
        tabs.grid(row=0, column=0, sticky="ew", padx=(0, 16), pady=(0, 10))
        self.tab_buttons = {}
        for key, text in (("library", "Exercises"), ("routines", "Preset routines"), ("log", "My log")):
            b = button(tabs, text, lambda k=key: self.show_tab(k), small=True)
            b.pack(side="left", padx=(0, 4))
            self.tab_buttons[key] = b

        self.library = tk.Frame(body, bg=BG)
        self.library.columnconfigure(0, weight=1)
        self.library.rowconfigure(1, weight=1)
        filters = tk.Frame(self.library, bg=BG)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        label(filters, "Find exercise", size=10, color=MUTED).pack(side="left", padx=(0, 8))
        entry(filters, self.search, width=12).pack(side="left", fill="x", expand=True, padx=(0, 8))
        combo(filters, self.category, EXERCISE_CATEGORIES, width=14).pack(side="right")
        self.catalog = Catalog(self.library, exercise_picture, self.select_exercise, caption=self._caption)
        self.catalog.grid(row=1, column=0, sticky="nsew")
        self.count_label = label(self.library, "", size=9, color=MUTED)
        self.count_label.grid(row=2, column=0, sticky="w", pady=(6, 0))

        self.routine_frame = ScrollFrame(body)
        for routine in ROUTINES:
            tile = card(self.routine_frame.content, padding=14)
            tile.pack(fill="x", pady=(0, 10))
            picture(tile, routine.icon, width=70, height=65, exercise=True).pack(side="left", padx=(0, 14))
            words = tk.Frame(tile, bg=WHITE)
            words.pack(side="left", fill="x", expand=True)
            label(words, routine.name, size=14, bold=True).pack(anchor="w")
            label(words, routine.description, size=10, color=MUTED, wraplength=280,
                  justify="left").pack(anchor="w", pady=(4, 7))
            button(words, "Use routine", lambda r=routine: self.select_routine(r), small=True).pack(anchor="w")
        self.routine_frame.bind_wheel(self.routine_frame.content)

        self.log_frame = tk.Frame(body, bg=BG)
        self.log_frame.columnconfigure(0, weight=1)
        self.log_frame.rowconfigure(1, weight=1)
        self.log_title = label(self.log_frame, "Your workout log", size=15, bold=True)
        self.log_title.grid(row=0, column=0, sticky="w", pady=(5, 12))
        frame, self.tree = data_table(self.log_frame, (("name", "Exercise", 165), ("sets", "Sets", 48),
            ("reps", "Reps", 48), ("load", "Load", 75), ("minutes", "Est. min", 70), ("kcal", "~ kcal", 65)))
        frame.grid(row=1, column=0, sticky="nsew")
        self.empty_label = label(self.log_frame, "", color=MUTED, wraplength=430, justify="left")
        self.empty_label.grid(row=2, column=0, sticky="w", pady=9)
        controls = tk.Frame(self.log_frame, bg=BG)
        controls.grid(row=3, column=0, sticky="ew")
        self.delete_button = button(controls, "Delete selected", self.delete_selected, small=True)
        self.delete_button.pack(side="left")
        button(controls, "View sets", self.view_sets, small=True).pack(side="left", padx=5)
        button(controls, "Refresh", self.refresh, small=True).pack(side="right")
        self.tree.bind("<Double-1>", lambda e: self.view_sets())
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.delete_button.configure(
            state="normal" if self.loaded and self.tree.selection() else "disabled"))

        # A scrollable detail panel keeps all controls reachable on small screens.
        panel_shell = card(body, padding=8)
        panel_shell.grid(row=0, column=1, rowspan=2, sticky="nsew")
        panel_shell.configure(width=280)
        panel_shell.grid_propagate(False)
        panel_shell.rowconfigure(0, weight=1)
        panel_shell.columnconfigure(0, weight=1)
        self.panel_scroll = ScrollFrame(panel_shell, bg=WHITE)
        self.panel_scroll.grid(row=0, column=0, sticky="nsew")
        panel = self.panel_scroll.content
        panel.configure(padx=8, pady=6)
        panel.columnconfigure(0, weight=1)
        label(panel, "WORKOUT DETAILS", size=9, bold=True, color=MUTED).grid(row=0, column=0, sticky="w")
        selected = tk.Frame(panel, bg=WHITE)
        selected.grid(row=1, column=0, sticky="ew", pady=(6, 4))
        self.picture_host = tk.Frame(selected, bg=WHITE)
        self.picture_host.pack(side="left", padx=(0, 8))
        self.exercise_title = label(selected, "", size=15, bold=True, wraplength=145, justify="left")
        self.exercise_title.pack(side="left", fill="x", expand=True)
        self.exercise_detail = label(panel, "", size=9, color=MUTED, wraplength=225, justify="left")
        self.exercise_detail.grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.routine_editor = tk.Frame(panel, bg=WHITE)
        self.routine_editor.columnconfigure(0, weight=1)
        label(self.routine_editor, "Edit exercise in this routine", size=9, bold=True).grid(row=0, column=0, sticky="w")
        self.routine_combo = combo(self.routine_editor, self.routine_move, (), width=19)
        self.routine_combo.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.routine_combo.bind("<<ComboboxSelected>>", self.switch_routine_move)
        self.strength_controls = tk.Frame(panel, bg=WHITE)
        self.strength_controls.grid(row=4, column=0, sticky="ew")
        self.strength_controls.columnconfigure(0, weight=1)
        toolbar = tk.Frame(self.strength_controls, bg=WHITE)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        label(toolbar, "Sets", size=10, bold=True).pack(side="left")
        combo(toolbar, self.sets, tuple(range(1, 21)), width=3).pack(side="left", padx=(7, 8))
        combo(toolbar, self.unit, ("kg", "lb"), width=4).pack(side="right")
        self.rows_host = tk.Frame(self.strength_controls, bg=WHITE)
        self.rows_host.grid(row=1, column=0, sticky="ew")
        self.add_set_button = button(self.strength_controls, "+ Add set", self.add_set, small=True)
        self.add_set_button.grid(row=2, column=0, sticky="ew", pady=(5, 5))
        label(self.strength_controls, "Weight is total external load. 0 = bodyweight.\nEach set can have different reps and weight.", size=8, color=MUTED, wraplength=225, justify="left").grid(row=3, column=0, sticky="w", pady=(2, 5))
        rest_row = tk.Frame(self.strength_controls, bg=WHITE)
        rest_row.grid(row=4, column=0, sticky="ew")
        label(rest_row, "Rest (sec)", size=10, bold=True).pack(side="left")
        combo(rest_row, self.rest, (0, 30, 45, 60, 90, 120, 180), width=5).pack(side="right")
        self.timed_controls = tk.Frame(panel, bg=WHITE)
        self.timed_controls.columnconfigure(0, weight=1)
        label(self.timed_controls, "Minutes", size=10, bold=True).grid(row=0, column=0, sticky="w")
        combo(self.timed_controls, self.minutes, (1, 2, 3, 4, 5, 10, 15, 20, 25, 30, 40, 45, 60, 90, 120)).grid(row=1, column=0, sticky="ew", pady=(4, 10))
        actions = tk.Frame(panel_shell, bg=WHITE, padx=8, pady=4)
        actions.grid(row=1, column=0, sticky="ew")
        actions.columnconfigure(0, weight=1)
        self.estimate_label = label(actions, "", size=23, bold=True)
        self.estimate_label.grid(row=0, column=0, sticky="w", pady=(6, 0))
        self.time_label = label(actions, "", size=9, color=MUTED, wraplength=235, justify="left")
        self.time_label.grid(row=1, column=0, sticky="w", pady=(2, 8))
        self.log_button = button(actions, "+ Log workout", self.log_selected, primary=True)
        self.log_button.grid(row=2, column=0, sticky="ew")
        self.reference_label = label(actions, "", size=9, color=MUTED, wraplength=235, justify="left")
        self.reference_label.grid(row=3, column=0, sticky="w", pady=(8, 2))
        button(actions, "How estimates work", self.explain_estimates, small=True).grid(row=4, column=0, sticky="ew")
        self.panel_scroll.bind_wheel(panel)
        self.status_label = label(self, textvariable=self.status_var, size=10, wraplength=850, justify="left")
        self.status_label.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.search.trace_add("write", lambda *a: self.filter_exercises())
        self.category.trace_add("write", lambda *a: self.filter_exercises())
        for variable in (self.minutes, self.rest):
            variable.trace_add("write", lambda *a: self.update_estimate())
        self.sets.trace_add("write", self.change_set_count)
        self.unit.trace_add("write", self.change_unit)
        self._loading_editor = False
        self.filter_exercises()
        self.select_exercise(self.selected_exercise)
        self.show_tab("library")
        self.refresh()

    def choices(self):
        return dict(set_entries=[dict(reps=r["reps"].get(), load=r["load"].get(), unit=self.unit.get()) for r in self.set_rows],
                    unit=self.unit.get(), minutes=self.minutes.get(), rest_seconds=self.rest.get())

    def save_draft(self):
        if self.set_rows: self.drafts[self.selected_exercise.id] = self.choices()

    def routine_choices(self):
        self.save_draft()
        return {i: self.drafts.get(i, {}) for i in self.selected_routine.exercises}

    def _new_row(self, reps="10", load="0"):
        row = {"reps": tk.StringVar(self, str(reps)), "load": tk.StringVar(self, str(load))}
        for var in row.values(): var.trace_add("write", lambda *a: self.update_estimate())
        return row

    def render_set_rows(self):
        for child in self.rows_host.winfo_children(): child.destroy()
        for c, title in enumerate(("Set", "Reps", "Weight", "")):
            label(self.rows_host, title, size=9, color=MUTED).grid(row=0, column=c, sticky="w", padx=(0, 4), pady=(0, 3))
        self.rows_host.columnconfigure(1, weight=1)
        self.rows_host.columnconfigure(2, weight=1)
        for index, row in enumerate(self.set_rows):
            label(self.rows_host, str(index + 1), size=10, bold=True).grid(row=index+1, column=0, sticky="w", padx=(0, 7))
            combo(self.rows_host, row["reps"], tuple(range(1, 101)), width=3).grid(row=index+1, column=1, sticky="ew", padx=(0, 5), pady=3)
            weight = combo(self.rows_host, row["load"], weight_options(self.unit.get()), width=5)
            weight.grid(row=index+1, column=2, sticky="ew", padx=(0, 4), pady=3)
            row["widget"] = weight
            remove = button(self.rows_host, "x", lambda n=index: self.remove_set(n), small=True)
            remove.configure(padx=5, state="normal" if len(self.set_rows)>1 else "disabled")
            remove.grid(row=index+1, column=3)
        if self.set_rows:
            # These first-row aliases also keep earlier UI integration code working.
            self.reps, self.load = self.set_rows[0]["reps"], self.set_rows[0]["load"]
            self.load_combo = self.set_rows[0]["widget"]
        self.add_set_button.configure(state="normal" if len(self.set_rows)<20 else "disabled")
        self.panel_scroll.bind_wheel(self.rows_host)

    def change_set_count(self, *args):
        if self._loading_editor: return
        try: count = int(self.sets.get())
        except ValueError: return
        if not 1 <= count <= 20: return
        while len(self.set_rows) < count:
            last = self.set_rows[-1] if self.set_rows else None
            self.set_rows.append(self._new_row(last["reps"].get() if last else "10", last["load"].get() if last else "0"))
        self.set_rows = self.set_rows[:count]
        self.render_set_rows()
        self.update_estimate()

    def add_set(self):
        if len(self.set_rows)<20: self.sets.set(str(len(self.set_rows)+1))

    def remove_set(self, index):
        if len(self.set_rows)<=1: return
        self.set_rows.pop(index)
        self.sets.set(str(len(self.set_rows)))

    def load_editor(self, exercise):
        self._loading_editor = True
        self._changing_unit = True
        try:
            self.selected_exercise = exercise
            draft = self.drafts.get(exercise.id, {})
            self.minutes.set(str(draft.get("minutes", exercise.minutes)))
            self.rest.set(str(draft.get("rest_seconds", 60)))
            selected_unit = draft.get("unit", self.unit.get())
            self.unit.set(selected_unit)
            self._last_unit = selected_unit
            rows = draft.get("set_entries", [dict(reps=10, load=0)]*3)
            self.set_rows = [self._new_row(row["reps"], row["load"]) for row in rows]
            self.sets.set(str(len(self.set_rows)))
            self.render_set_rows()
        finally:
            self._loading_editor = False
            self._changing_unit = False
        self.exercise_title.configure(text=exercise.name)
        self.exercise_detail.configure(text=exercise.category + (" | log actual minutes" if exercise.kind=="timed" else " | edit each set below"))
        self.strength_controls.grid_remove()
        self.timed_controls.grid_remove()
        (self.timed_controls if exercise.kind=="timed" else self.strength_controls).grid(row=4, column=0, sticky="ew")
        for child in self.picture_host.winfo_children(): child.destroy()
        exercise_picture(self.picture_host, exercise, width=64, height=48).pack()
        self.panel_scroll.canvas.yview_moveto(0)
        self.update_estimate()

    def switch_routine_move(self, event=None):
        if not self.selected_routine: return
        self.save_draft()
        chosen = next(e for e in (EXERCISE_BY_ID[i] for i in self.selected_routine.exercises) if e.name==self.routine_move.get())
        self.load_editor(chosen)

    def _caption(self, exercise):
        try:
            choices = self.choices() if exercise.id==self.selected_exercise.id and self.set_rows else self.drafts.get(exercise.id, {})
            e = self.service.preview(self.profile_id, exercise.id, **choices)
            detail = f"{number(e.minutes)} min" if exercise.kind == "timed" else f"{e.sets} sets / {e.total_reps} total reps"
            return f"{exercise.category} | {detail}\n~{e.calories:.0f} kcal estimate"
        except ValueError:
            return exercise.category

    def filter_exercises(self):
        query = self.search.get().strip().casefold()
        items = [e for e in EXERCISES if (self.category.get() == "All exercises" or e.category == self.category.get()) and query in e.name.casefold()]
        self.catalog.set_items(items)
        self.catalog.highlight(self.selected_exercise.id if not self.selected_routine else None)
        self.count_label.configure(text=f"{len(items)} exercises | Choose one to adjust sets, reps and weight")

    def show_tab(self, name):
        for frame in (self.library, self.routine_frame, self.log_frame): frame.grid_remove()
        {"library": self.library, "routines": self.routine_frame, "log": self.log_frame}[name].grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        for key, b in self.tab_buttons.items(): b.configure(bg=MINT if key == name else WHITE)

    def select_exercise(self, exercise):
        self.save_draft()
        self.selected_routine = None
        self.routine_editor.grid_remove()
        self.log_button.configure(text="+ Log workout")
        self.catalog.highlight(exercise.id)
        self.load_editor(exercise)

    def select_routine(self, routine):
        self.save_draft()
        self.selected_routine = routine
        names = [EXERCISE_BY_ID[i].name for i in routine.exercises]
        self.routine_combo.configure(values=names)
        self.routine_move.set(names[0])
        self.routine_editor.grid(row=3, column=0, sticky="ew")
        self.log_button.configure(text=f"+ Log {len(routine.exercises)} exercises")
        self.catalog.highlight(None)
        self.load_editor(EXERCISE_BY_ID[routine.exercises[0]])

    def update_estimate(self):
        if self._changing_unit or self._loading_editor: return
        try:
            estimates = self.service.preview_routine(self.profile_id, self.selected_routine.id, exercise_choices=self.routine_choices()) if self.selected_routine else [self.service.preview(self.profile_id, self.selected_exercise.id, **self.choices())]
        except ValueError as error:
            self.estimate_label.configure(text="-- kcal")
            self.time_label.configure(text=str(error))
            return
        self.estimate_label.configure(text=f"~{sum(e.calories for e in estimates):.0f} kcal")
        prefix = "Routine total" if self.selected_routine else "Classroom estimate"
        self.time_label.configure(text=f"{prefix} | {number(sum(e.minutes for e in estimates))} min incl. rests")
        e = estimates[0]
        self.reference_label.configure(text=f"Uses a {e.body_weight_kg:g} kg reference bodyweight. Profile weight will connect later." if e.reference_weight else f"Uses profile bodyweight: {e.body_weight_kg:g} kg.")
        self.catalog.update_captions()

    def change_unit(self, *args):
        if self._changing_unit or self._loading_editor: return
        self._changing_unit = True
        try:
            new_unit = self.unit.get()
            values = weight_options(new_unit)
            for row in self.set_rows:
                kg = to_kg(row["load"].get(), self._last_unit)
                converted = kg if new_unit == "kg" else kg * POUNDS_PER_KG
                rounded = max(values[0], min(values[-1], int(converted / 5 + .5) * 5))
                row["widget"].configure(values=values)
                row["load"].set(str(rounded))
            self._last_unit = new_unit
        finally:
            self._changing_unit = False
        self.update_estimate()

    def status(self, text, error=False):
        self.status_var.set(text)
        self.status_label.configure(fg=ERROR if error else GREEN)

    def _change_date(self, selected):
        if isinstance(selected, Exception): self.status(str(selected), True); return
        self.active_day = selected
        self.refresh()

    def _check_day(self):
        if not self.loaded: raise ValueError("Refresh the day before logging entries.")
        self.dates.check(self.active_day)

    def log_selected(self):
        try:
            self._check_day()
            if self.selected_routine:
                self.service.log_routine(self.profile_id, self.active_day, self.selected_routine.id, exercise_choices=self.routine_choices())
            else:
                self.service.log_exercise(self.profile_id, self.active_day, self.selected_exercise.id, **self.choices())
        except (ValueError, CalorieStorageError) as error:
            self.status(str(error), True)
            return False
        self._after_change("Workout saved. Burned calories were added to your calorie log automatically.")
        return True

    def _after_change(self, text):
        if self.refresh():
            self.status(text)
            if self.on_change: self.on_change()
        else:
            self.status("Saved, but reload failed. Refresh before logging again.", True)

    def refresh(self):
        try:
            workouts = self.service.get_workouts(self.profile_id, self.active_day)
        except (ValueError, CalorieStorageError) as error:
            self.loaded = False
            for stat in self.stats: stat.value.set("--")
            self.tree.delete(*self.tree.get_children())
            self.log_button.configure(state="disabled")
            self.delete_button.configure(state="disabled")
            self.empty_label.configure(text="Workout data is unavailable. Use Refresh to retry.")
            self.status(str(error), True)
            return False
        self.loaded = True
        self.log_button.configure(state="normal")
        self.delete_button.configure(state="disabled")
        for stat, value in zip(self.stats, (len(workouts), sum(w.estimate.minutes for w in workouts), sum(w.estimate.calories for w in workouts))): stat.value.set(number(value))
        self.tree.delete(*self.tree.get_children())
        self.saved_workouts = {str(w.workout_id): w for w in workouts}
        for log in reversed(workouts):
            e = log.estimate
            reps = "Varies" if e.varied_reps else e.reps or "--"
            load = "Varies" if e.varied_load else (f"{number(e.entered_load)} {e.unit}" if e.sets else "--")
            self.tree.insert("", "end", iid=str(log.workout_id), values=(e.name, e.sets or "--", reps, load, number(e.minutes), f"~{e.calories:.0f}"))
        self.log_title.configure(text=f"Your workouts | {self.active_day.isoformat()}")
        self.empty_label.configure(text=f"{len(workouts)} exercises. Estimates are also included in your calorie log." if workouts else "Your first workout starts here. Select an exercise, then click Log workout.")
        self.status("Choose an exercise or a preset routine. Log only the activity you completed.")
        self.update_estimate()
        return True

    def view_sets(self):
        selected = self.tree.selection()
        if not selected:
            self.status("Select a saved workout first, then choose View sets.")
            return
        log = self.saved_workouts.get(selected[0])
        if log is None: return
        e = log.estimate
        dialog = tk.Toplevel(self)
        dialog.title(f"Thrive | {e.name}")
        dialog.geometry("460x500")
        dialog.configure(bg=BG)
        dialog.transient(self.winfo_toplevel())
        label(dialog, e.name, size=20, bold=True).pack(anchor="w", padx=20, pady=(20, 6))
        label(dialog, f"{self.active_day.isoformat()} | ~{e.calories:.0f} kcal estimate", color=MUTED).pack(anchor="w", padx=20, pady=(0, 12))
        if e.set_details:
            frame, tree = data_table(dialog, (("set", "Set", 55), ("reps", "Reps", 70), ("load", "Recorded weight", 160)))
            frame.pack(fill="both", expand=True, padx=20, pady=10)
            for n, row in enumerate(e.set_details, 1): tree.insert("", "end", values=(n, row.reps, f"{number(row.entered_load)} {row.unit}"))
        else:
            label(dialog, f"Duration: {number(e.minutes)} minutes", size=16).pack(anchor="w", padx=20, pady=20)
        label(dialog, f"Bodyweight used: {e.body_weight_kg:g} kg" + (" (reference)" if e.reference_weight else " (profile)"), size=10, color=MUTED).pack(anchor="w", padx=20, pady=10)
        button(dialog, "Close", dialog.destroy, primary=True).pack(fill="x", padx=20, pady=(0, 20))
        return dialog

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected: return
        try: self._check_day()
        except ValueError as error: self.status(str(error), True); return
        if not messagebox.askyesno("Delete workout", "Remove this exercise and its linked burned-calorie entry?", parent=self): return
        try:
            if not self.service.delete_workout(self.profile_id, self.active_day, int(selected[0])): raise ValueError("This workout was already removed. Refresh the log.")
        except (ValueError, CalorieStorageError) as error: self.status(str(error), True); return
        self._after_change("Workout removed. Your calorie log was updated too.")

    def explain_estimates(self):
        messagebox.showinfo("About workout estimates",
            "These are rough classroom estimates, not measured calories.\n\n"
            "Strength duration assumes 3 seconds per rep plus your selected rests between sets. "
            "A broad activity MET and bodyweight are used to estimate energy. A small, unvalidated "
            "load multiplier makes the school demo respond to lifted weight. Sets, reps and load alone "
            "cannot accurately predict calories burned.\n\n"
            "Until a profile is connected, the app uses a clearly labeled 75 kg reference bodyweight. "
            "Each set has its own reps and weight, and contributes separately to the estimate. "
            "Timed exercises use minutes. In a routine, use the exercise selector to edit each movement's own sets.\n\n"
            "Changing kg/lb converts and rounds to the nearest 5. Presets are logging shortcuts, "
            "not personalized training instructions. See ESTIMATES.md for the formula and sources.", parent=self)


def create_workout_tracker_page(parent, service, profile_id, on_change=None):
    return WorkoutTrackerPage(parent, service, profile_id, on_change)


if __name__ == "__main__":
    from app_shell import launch_app
    launch_app("workouts")
