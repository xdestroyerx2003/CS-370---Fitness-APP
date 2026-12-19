"""One shared app shell and shared services for every page."""

import tkinter as tk
from tkinter import messagebox
from admin_page import AdminPage
from calorie_repository import SQLiteCalorieRepository, default_database_path, CalorieStorageError
from calorie_service import CalorieTrackerService
from calorie_tracker import validate_profile_id
from workout_service import WorkoutService
from home_page import HomeDashboard
from calorie_tracker_page import CalorieTrackerPage
from workout_planner import WorkoutTrackerPage
from social_repository import SocialRepository
from social_service import SocialService
from social_models import clean_username
from profile_page import ProfilePage
from friends_page import FriendsPage
from ui_theme import BG, GREEN, GREEN_HOVER, WHITE, MINT, MUTED, label, button, configure_styles, ThriveButton


def prepare_window(root):
    root.title("Thrive | Food & Movement")
    # Fit ordinary laptop displays while leaving room for window decorations.
    width = min(1320, root.winfo_screenwidth() - 60)
    height = min(860, root.winfo_screenheight() - 90)
    root.geometry(f"{max(1000, width)}x{max(680, height)}")
    root.minsize(1000, 680)
    configure_styles(root)


class ThriveApp(tk.Frame):
    def __init__(self, parent, *, tracker_service=None, workout_service=None,
                 profile_id=None, display_name="there", on_logout=None, start_page="home",
                 social_service=None, signed_in_as=None, account_service=None):
        super().__init__(parent, bg=BG)
        self.signed_in_as = signed_in_as
        self.demo_mode = profile_id is None
        self.profile_id = 1 if self.demo_mode else validate_profile_id(
            profile_id)
        self.accounts = account_service
        self.is_admin = (
            not self.demo_mode and account_service is not None
            and account_service.can_manage_accounts(self.profile_id)
        )
        self.service = tracker_service or CalorieTrackerService(
            SQLiteCalorieRepository(default_database_path()))
        self.workout_service = workout_service or WorkoutService(
            self.service.repository)
        self.social = social_service or SocialService(
            SocialRepository(self.service.repository.database_path))
        # The saved username wins over the name typed at sign-in once a profile exists.
        self.display_name = self.social.ensure_profile(
            self.profile_id, display_name).username
        display_name = self.display_name
        self.on_logout = on_logout
        self.pages = {}
        self.active_page = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        side = tk.Frame(self, bg=GREEN, width=184, padx=18, pady=26)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1)
        brand = tk.Frame(side, bg=GREEN)
        brand.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        label(brand, "thrive.", size=30, bold=True,
              color=WHITE).pack(anchor="w")
        label(side, "FOOD & MOVEMENT", size=8, bold=True, color="#a8c8b2").grid(
            row=1, column=0, sticky="w", pady=(0, 36))
        self.nav = {}
        navigation = [
            ("home", "Overview"), ("calories", "Calorie tracker"), ("workouts", "Workout tracker"),
            ("profile", "My profile"), ("friends", "Friends"),
        ]
        if self.is_admin:
            navigation.append(("admin", "Admin"))
        for row, (key, name) in enumerate(navigation, 2):
            b = ThriveButton(side, name, lambda k=key: self.navigate(k), bg=GREEN, fg="#c4d6c9",
                             hover_bg=GREEN_HOVER, hover_fg=WHITE, anchor="w", padx=13, pady=11)
            b.grid(row=row, column=0, sticky="ew", pady=(0, 7))
            self.nav[key] = b
        side.rowconfigure(2 + len(navigation), weight=1)
        footer = tk.Frame(side, bg=GREEN)
        footer.grid(row=3 + len(navigation), column=0, sticky="sew")
        label(footer, "DEMO PROFILE" if self.demo_mode else "FITNESS PROFILE",
              size=8, bold=True, color="#a8c8b2").pack(anchor="w")
        self.name_label = label(
            footer, display_name[:20], size=12, bold=True, color=WHITE)
        self.name_label.pack(anchor="w", pady=(7, 5))
        note = f"@{signed_in_as}" if signed_in_as else "Saved on this device" if self.demo_mode else f"Profile ID: {self.profile_id}"
        self.account_note = label(
            footer, note, size=9, color="#c4d6c9", wraplength=145, justify="left")
        self.account_note.pack(anchor="w")
        if on_logout:
            button(footer, "Back to sign in", on_logout,
                   small=True).pack(fill="x", pady=(15, 0))
        self.page_host = tk.Frame(self, bg=BG, padx=22, pady=22)
        self.page_host.grid(row=0, column=1, sticky="nsew")
        self.page_host.columnconfigure(0, weight=1)
        self.page_host.rowconfigure(0, weight=1)
        self.navigate(start_page)

    @classmethod
    def for_account(cls, parent, account, on_logout=None, start_page="home", **services):
        """Open the app for a signed-in account (anything with profile_id, full_name and username).
        The athlete's data is filed under their own profile ID, so each account sees only its own."""
        try:
            shown_name = clean_username(account.full_name)
        except ValueError:
            # the full name is too long or has characters a profile name cannot
            shown_name = account.username
        return cls(parent, profile_id=account.profile_id, display_name=shown_name, on_logout=on_logout,
                   start_page=start_page, signed_in_as=account.username, **services)

    def navigate(self, name):
        if name not in self.nav:
            raise ValueError("Unknown Thrive page.")
        try:
            if name not in self.pages:
                if name == "home":
                    page = HomeDashboard(self.page_host, self.service, self.workout_service,
                                         self.profile_id, self.navigate, self.display_name, social_service=self.social)
                elif name == "calories":
                    page = CalorieTrackerPage(
                        self.page_host, self.service, self.profile_id, on_change=self.data_changed)
                elif name == "profile":
                    page = ProfilePage(self.page_host, self.social, self.profile_id,
                                       on_change=self.profile_changed, on_open_friends=lambda: self.navigate("friends"))
                elif name == "friends":
                    page = FriendsPage(
                        self.page_host, self.social, self.profile_id)
                elif name == "admin":
                    page = AdminPage(self.page_host, self.accounts)
                else:
                    page = WorkoutTrackerPage(
                        self.page_host, self.workout_service, self.profile_id, on_change=self.data_changed)
                self.pages[name] = page
            else:
                self.pages[name].refresh()
        except (ValueError, CalorieStorageError) as error:
            messagebox.showerror("Thrive", str(error), parent=self)
            return None
        for page in self.pages.values():
            page.grid_remove()
        self.pages[name].grid(row=0, column=0, sticky="nsew")
        self.active_page = name
        for key, b in self.nav.items():
            # no dark hover on the selected page
            b.hover_bg = None if key == name else GREEN_HOVER
            b.configure(bg=MINT if key == name else GREEN,
                        fg=GREEN if key == name else "#c4d6c9")
        return self.pages[name]

    def profile_changed(self, profile):
        self.display_name = profile.username
        self.name_label.configure(text=profile.username[:20])
        if "home" in self.pages:
            self.pages["home"].refresh()

    def data_changed(self, *args):
        # Pages refresh from their services when opened, so totals never drift.
        if self.active_page == "home":
            self.pages["home"].refresh()


def launch_app(start_page="home"):
    root = tk.Tk()
    prepare_window(root)
    try:
        ThriveApp(root, start_page=start_page).pack(fill="both", expand=True)
    except (ValueError, CalorieStorageError) as error:
        messagebox.showerror("Thrive could not start", str(error), parent=root)
        root.destroy()
        return
    root.mainloop()
