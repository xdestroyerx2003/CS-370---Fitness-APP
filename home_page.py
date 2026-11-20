"""Home dashboard: real saved totals, recent entries and navigation shortcuts."""

from datetime import date, timedelta
import tkinter as tk
from calorie_repository import CalorieStorageError
from illustrations import food_picture, exercise_picture
from preset_catalog import FOODS, EXERCISES
from avatars import AvatarView
from ui_theme import (BG, WHITE, GREEN, MINT, MINT_DARK, MUTED, BORDER,
                      label, button, card, StatCard, ScrollFrame, number)


class HomeDashboard(ScrollFrame):
    def __init__(self, parent, service, workout_service, profile_id, navigate, display_name="there", social_service=None):
        super().__init__(parent)
        self.service = service
        self.workout_service = workout_service
        self.profile_id = profile_id
        self.navigate = navigate
        self.social = social_service
        self.display_name = display_name
        self.week = []
        body = self.content
        body.columnconfigure(0, weight=1)
        heading = tk.Frame(body, bg=BG)
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 17))
        self.avatar = None
        if self.social is not None:
            self.avatar = AvatarView(heading, self.social, size=60)
            self.avatar.pack(side="left", padx=(0, 14))
        names = tk.Frame(heading, bg=BG)
        names.pack(side="left")
        self.greeting = label(names, f"Hello, {display_name[:24]}.", size=26, bold=True)
        self.greeting.pack(anchor="w")
        self.bio_line = label(names, "", size=10, color=MUTED, wraplength=430, justify="left")
        if self.social is not None: self.bio_line.pack(anchor="w")
        side = tk.Frame(heading, bg=BG)
        side.pack(side="right", anchor="s")
        label(side, date.today().strftime("%A, %B %d"), size=10, color=MUTED).pack(anchor="e", pady=(0, 6))
        if self.social is not None:
            links = tk.Frame(side, bg=BG)
            links.pack(anchor="e")
            button(links, "Edit profile", lambda: navigate("profile"), small=True).pack(side="left", padx=(0, 6))
            self.friends_button = button(links, "Friends", lambda: navigate("friends"), small=True)
            self.friends_button.pack(side="left")

        hero = card(body, padding=18, bg=GREEN)
        hero.grid(row=1, column=0, sticky="ew", pady=(0, 17))
        hero.columnconfigure(0, weight=1)
        label(hero, "SMALL STEPS. STRONGER YOU.", size=9, bold=True, color="#b8d4c1").grid(row=0, column=0, sticky="w")
        label(hero, "Make room for a healthier day.", size=20, bold=True, color=WHITE).grid(row=1, column=0, sticky="w", pady=(7, 4))
        label(hero, "Keep your food and movement together, one simple log at a time.", color="#cadccf", size=10).grid(row=2, column=0, sticky="w")
        actions = tk.Frame(hero, bg=GREEN)
        actions.grid(row=3, column=0, sticky="w", pady=(12, 0))
        button(actions, "+ Log food", lambda: navigate("calories"), small=True).pack(side="left", padx=(0, 9))
        button(actions, "+ Log workout", lambda: navigate("workouts"), small=True).pack(side="left")
        badge = tk.Canvas(hero, width=120, height=125, bg=GREEN, highlightthickness=0)
        badge.grid(row=0, column=1, rowspan=4, padx=(10, 0))
        badge.create_oval(8, 10, 113, 115, outline="#446451", width=1)
        badge.create_arc(27, 29, 94, 96, start=15, extent=290, style="arc", outline="#94bba2", width=8)
        badge.create_line(44, 64, 56, 76, 80, 48, fill=WHITE, width=5, capstyle="round", joinstyle="round")

        stats = tk.Frame(body, bg=BG)
        stats.grid(row=2, column=0, sticky="ew", pady=(0, 17))
        self.stats = []
        for i, (name, sub) in enumerate((("Food today", "kcal consumed"), ("Movement today", "estimated / logged kcal burned"), ("Net today", "food minus exercise; not a daily target"))):
            stats.columnconfigure(i, weight=1, uniform="home-stat")
            stat = StatCard(stats, name, sub)
            stat.grid(row=0, column=i, sticky="nsew", padx=(0, 12 if i < 2 else 0))
            self.stats.append(stat)

        middle = tk.Frame(body, bg=BG)
        middle.grid(row=3, column=0, sticky="nsew", pady=(0, 17))
        middle.columnconfigure(0, weight=3, uniform="middle")
        middle.columnconfigure(1, weight=2, uniform="middle")
        chart_card = card(middle, padding=17)
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        label(chart_card, "Your last 7 days", size=15, bold=True).pack(anchor="w")
        label(chart_card, "Food and movement calories", size=9, color=MUTED).pack(anchor="w", pady=(4, 0))
        self.chart = tk.Canvas(chart_card, height=145, bg=WHITE, highlightthickness=0)
        self.chart.pack(fill="both", expand=True, pady=(8, 0))
        self.chart.bind("<Configure>", lambda e: self.draw_chart())
        legend = tk.Frame(chart_card, bg=WHITE)
        legend.pack(anchor="w", pady=(5, 0))
        label(legend, "Food", size=9, color=GREEN).pack(side="left", padx=(0, 20))
        label(legend, "Exercise (estimate)", size=9, color=MINT_DARK).pack(side="left")
        recent = card(middle, padding=17)
        recent.grid(row=0, column=1, sticky="nsew")
        label(recent, "Today's activity", size=15, bold=True).pack(anchor="w")
        self.activity_host = tk.Frame(recent, bg=WHITE)
        self.activity_host.pack(fill="both", expand=True, pady=(8, 0))
        button(recent, "View daily log", self.open_daily_log, small=True).pack(anchor="w", pady=(8, 0))

        shortcuts = tk.Frame(body, bg=BG)
        shortcuts.grid(row=4, column=0, sticky="ew")
        for i in (0, 1): shortcuts.columnconfigure(i, weight=1, uniform="shortcut")
        for i, (title, subtitle, item, draw, page, text) in enumerate((
                ("Food made simple", "40 illustrated foods, ready to log.", FOODS[1], food_picture, "calories", "Browse foods"),
                ("Movement, your way", "24 exercises and 5 preset routines.", EXERCISES[2], exercise_picture, "workouts", "Browse workouts"))):
            tile = card(shortcuts, padding=10)
            tile.grid(row=0, column=i, sticky="nsew", padx=(0, 14 if i == 0 else 0))
            draw(tile, item, width=70, height=64).pack(side="left", padx=(0, 12))
            words = tk.Frame(tile, bg=WHITE)
            words.pack(side="left", fill="x", expand=True)
            label(words, title, size=13, bold=True).pack(anchor="w")
            label(words, subtitle, size=9, color=MUTED).pack(anchor="w", pady=(3, 6))
            button(words, text, lambda p=page: navigate(p), small=True).pack(anchor="w")
        self.notice = label(body, "", size=9, color=MUTED, wraplength=850, justify="left")
        self.notice.grid(row=5, column=0, sticky="w", pady=(13, 4))
        self.bind_wheel(body)
        self.refresh()

    def open_daily_log(self):
        page = self.navigate("calories")
        if page is not None:
            page.dates.today()
            page.show_tab("log")

    def refresh_profile(self):
        if self.social is None: return
        try:
            profile = self.social.get_profile(self.profile_id)
            count = len(self.social.friends(self.profile_id))
        except (ValueError, CalorieStorageError):
            return  # keep showing the previous name; the trackers have their own error text
        self.display_name = profile.username
        self.greeting.configure(text=f"Hello, {profile.username[:24]}.")
        first = profile.bio.split("\n")[0] if profile.bio else "Add a short bio in Edit profile."
        self.bio_line.configure(text=first if len(first) <= 90 else first[:87] + "...")
        self.friends_button.configure(text=f"Friends ({count})")
        self.avatar.show(profile)

    def refresh(self):
        self.refresh_profile()
        try:
            today = self.service.get_tracker(self.profile_id, date.today())
            self.week = [(date.today() - timedelta(days=i), self.service.get_tracker(self.profile_id, date.today() - timedelta(days=i))) for i in range(6, -1, -1)]
        except (ValueError, CalorieStorageError):
            for stat in self.stats: stat.value.set("--")
            self.week = []
            for child in self.activity_host.winfo_children(): child.destroy()
            label(self.activity_host, "Data is unavailable. Open a tracker and use Refresh to retry.", size=10, color=MUTED, wraplength=250, justify="left").pack(anchor="w", pady=16)
            self.notice.configure(text="Your saved data could not be loaded.")
            self.draw_chart()
            return
        for stat, value in zip(self.stats, (today.caloriesConsumed, today.caloriesBurned, today.calculateNetCalories())): stat.value.set(number(value))
        for child in self.activity_host.winfo_children(): child.destroy()
        if not today.entries:
            label(self.activity_host, "A fresh start.", size=18, bold=True).pack(anchor="w", pady=(18, 7))
            label(self.activity_host, "Log a meal or workout to see your activity here.", size=11, color=MUTED, wraplength=235, justify="left").pack(anchor="w")
        for item in list(reversed(today.entries))[:4]:
            row = tk.Frame(self.activity_host, bg=WHITE, pady=6)
            row.pack(fill="x")
            label(row, "FOOD" if item.entry_type == "food" else "MOVE", size=8, bold=True, color=MINT_DARK, width=6).pack(side="left", anchor="n", pady=2)
            label(row, item.description, size=10, wraplength=140, justify="left").pack(side="left", fill="x", expand=True, anchor="n")
            label(row, f"{number(item.calories)}", size=10, bold=True).pack(side="right", anchor="n")
        self.notice.configure(text="Local demo profile. Net calories exclude resting energy needs. Workout estimates use reference bodyweight until a profile is connected.")
        self.draw_chart()

    def draw_chart(self):
        c = self.chart
        c.delete("all")
        width, height = max(c.winfo_width(), 280), max(c.winfo_height(), 145)
        left, right, top, bottom = 42, width - 10, 18, height - 29
        maximum = max([max(t.caloriesConsumed, t.caloriesBurned) for _, t in self.week] + [100])
        for fraction in (0, .5, 1):
            y = bottom - fraction * (bottom - top)
            c.create_line(left, y, right, y, fill=BORDER)
            c.create_text(left - 6, y, text=f"{maximum*fraction:.0f}", anchor="e", fill=MUTED, font=("Arial", 8))
        if not self.week:
            c.create_text((left + right) / 2, height / 2, text="No data available", fill=MUTED, font=("Arial", 10))
            return
        step = (right - left) / 7
        bar = min(15, step * .26)
        for index, (day, tracker) in enumerate(self.week):
            x = left + step * (index + .5)
            for offset, value, color in ((-bar - 1, tracker.caloriesConsumed, GREEN), (1, tracker.caloriesBurned, MINT_DARK)):
                if value: c.create_rectangle(x + offset, bottom - value / maximum * (bottom - top), x + offset + bar, bottom, fill=color, outline="")
            c.create_text(x, bottom + 17, text=day.strftime("%a"), fill=MUTED, font=("Arial", 9))
        if not any(t.entries for _, t in self.week):
            c.create_text((left + right) / 2, (top + bottom) / 2, text="Your logs will build this chart.", fill=MUTED, font=("Arial", 10))


def create_home_page(window, *, tracker_service=None, profile_id=None, workout_service=None, on_logout=None, display_name="there"):
    # The old authorization page can still call create_home_page(window).
    from app_shell import ThriveApp
    return ThriveApp(window, tracker_service=tracker_service, workout_service=workout_service,
                     profile_id=profile_id, on_logout=on_logout, display_name=display_name)
