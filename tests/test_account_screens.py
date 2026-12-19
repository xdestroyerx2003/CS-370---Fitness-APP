"""Sign-in and sign-up screens, and each account's own saved data.
Run with: python -m unittest discover -s tests -v"""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from account_repository import AccountRepository
from account_service import AccountService
from calorie_repository import SQLiteCalorieRepository
from calorie_service import CalorieTrackerService
from social_repository import SocialRepository
from social_service import SocialService
from workout_service import WorkoutService

GOOD = dict(full_name="Matt Example", date_of_birth="2000-01-01", email="matt@example.com",
            username="matt", password="correct horse")
WRONG = "Incorrect username or password."


@unittest.skipUnless(os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"), "Needs a desktop display")
class AccountScreenTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app_shell import ThriveApp, prepare_window
        from authorization_page import AuthorizationPage
        self.ThriveApp = ThriveApp
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "thrive.sqlite3"
        self.accounts = AccountService(AccountRepository(self.db))
        self.root = tk.Tk()
        prepare_window(self.root)
        self.root.geometry("1240x810+0+0")
        self.errors, self.entered, self.demo = [], [], []
        self.root.report_callback_exception = lambda *args: self.errors.append(
            args)
        self.auth = AuthorizationPage(
            self.root, self.entered.append, self.demo.append, self.accounts)
        self.auth.pack(fill="both", expand=True)
        self.settle()

    def settle(self):
        self.root.update_idletasks()
        self.root.update()

    def tearDown(self):
        self.root.destroy()
        self.temp.cleanup()

    def open_app(self, account):
        # the same file that holds the accounts
        repo = SQLiteCalorieRepository(self.db)
        app = self.ThriveApp.for_account(
            self.root, account, tracker_service=CalorieTrackerService(repo), workout_service=WorkoutService(repo),
            social_service=SocialService(SocialRepository(self.db)), account_service=self.accounts)
        app.pack(fill="both", expand=True)
        self.settle()
        return app

    def fill_sign_up(self, **changes):
        values = {"Full name": "Matt Example", "Date of birth": "2000-01-01", "Email": "matt@example.com",
                  "Username": "matt", "Password": "correct horse", "Confirm password": "correct horse"}
        values.update(changes)
        self.auth.show_mode("signup")
        for name, value in values.items():
            self.auth.fields[name].set(value)

    def test_sign_up_creates_the_account_and_opens_it(self):
        self.fill_sign_up()
        self.auth.create_account()
        self.assertEqual([a.username for a in self.entered], ["matt"])
        # kept clear of the demo and sample profiles
        self.assertGreaterEqual(self.entered[0].profile_id, 10000)
        self.assertEqual(self.accounts.login(
            "matt", "correct horse").profile_id, self.entered[0].profile_id)
        self.assertEqual(self.auth.fields["Password"].get(), "")
        self.assertEqual(self.auth.fields["Confirm password"].get(), "")

    def test_sign_up_problems_are_shown_on_the_page(self):
        self.fill_sign_up(**{"Confirm password": "different"})
        self.auth.create_account()
        self.assertIn("do not match", self.auth.signup_message.cget("text"))
        self.fill_sign_up(Email="nope")
        self.auth.create_account()
        self.assertIn("valid email", self.auth.signup_message.cget("text"))
        self.fill_sign_up(Username="ab")
        self.auth.create_account()
        self.assertIn("Usernames need at least 3", self.auth.signup_message.cget(
            "text"))  # not "profile names"
        self.assertEqual(self.entered, [])
        self.accounts.register(**GOOD)
        self.fill_sign_up()
        self.auth.create_account()
        self.assertIn("already taken", self.auth.signup_message.cget("text"))
        self.fill_sign_up(Username="other")
        self.auth.create_account()
        self.assertIn("already registered",
                      self.auth.signup_message.cget("text"))
        self.assertEqual(self.entered, [])

    def test_sign_in_wrong_then_right(self):
        self.accounts.register(**GOOD)
        self.auth.username.set("matt")
        self.auth.password.set("nope nope nope")
        self.auth.sign_in()
        self.assertEqual(self.auth.login_message.cget("text"), WRONG)
        self.assertEqual((self.entered, self.auth.password.get()), ([], ""))
        self.auth.username.set("nobody")
        self.auth.password.set("correct horse")
        self.auth.sign_in()
        # same message for an unknown username
        self.assertEqual(self.auth.login_message.cget("text"), WRONG)
        self.auth.username.set("MATT")
        self.auth.password.set("correct horse")
        self.auth.sign_in()
        self.assertEqual(self.auth.login_message.cget("text"), "")
        self.assertEqual([a.username for a in self.entered], ["matt"])
        self.assertEqual(self.auth.password.get(), "")

    def test_each_account_keeps_its_own_data_and_it_is_back_after_signing_in_again(self):
        matt = self.accounts.register(**GOOD)
        sam = self.accounts.register(
            **{**GOOD, "username": "sam", "full_name": "Sam Example", "email": "sam@example.com"})
        self.assertNotEqual(matt.profile_id, sam.profile_id)
        app = self.open_app(self.accounts.login("matt", "correct horse"))
        self.assertEqual((app.display_name, app.signed_in_as,
                         app.profile_id), ("Matt Example", "matt", matt.profile_id))
        # profile name on top...
        self.assertEqual(app.name_label.cget("text"), "Matt Example")
        # ...sign-in username underneath
        self.assertEqual(app.account_note.cget("text"), "@matt")
        app.service.log_food(app.profile_id, "2026-11-29", "Apple", 95)
        page = app.navigate("profile")
        # renaming the profile never changes the @username
        page.username.set("Matthew")
        page.bio_box.insert("1.0", "Lifting and running")
        page.save()
        self.assertEqual((app.name_label.cget("text"),
                         app.account_note.cget("text")), ("Matthew", "@matt"))
        self.settle()
        app.destroy()
        # Sign in again as the same athlete: everything is back.
        again = self.open_app(self.accounts.login("matt", "correct horse"))
        self.assertEqual(again.service.get_summary(
            again.profile_id, "2026-11-29")["caloriesConsumed"], 95)
        profile = again.social.get_profile(again.profile_id)
        self.assertEqual((profile.username, profile.bio),
                         ("Matthew", "Lifting and running"))
        self.assertEqual(again.account_note.cget("text"), "@matt")
        again.destroy()
        # Another account sees none of it.
        other = self.open_app(self.accounts.login("sam", "correct horse"))
        self.assertEqual(other.service.get_summary(
            other.profile_id, "2026-11-29")["caloriesConsumed"], 0)
        self.assertEqual(other.social.get_profile(other.profile_id).bio, "")
        self.assertEqual(other.display_name, "Sam Example")
        self.assertEqual(self.errors, [])

    def test_unusual_full_name_falls_back_to_the_username(self):
        account = self.accounts.register(
            **{**GOOD, "username": "jose.g", "full_name": "José García"})
        app = self.open_app(account)
        self.assertEqual(app.display_name, "jose.g")
        app.destroy()

    def test_admin_page_searches_accounts_and_changes_sign_in_access(self):
        admin = self.accounts.register(**GOOD)
        member = self.accounts.register(**{
            **GOOD, "username": "sam", "full_name": "Sam Example", "email": "sam@example.com"
        })
        self.accounts.repository.set_admin_role("matt", True)
        self.auth.username.set("matt")
        self.auth.password.set(GOOD["password"])
        self.auth.sign_in()
        self.auth.pack_forget()
        app = self.open_app(self.entered[0])
        app.nav["admin"].invoke()
        self.assertEqual(app.active_page, "admin")
        page = app.pages["admin"]
        self.assertEqual([stat.value.get() for stat in page.stats], ["2", "2", "0"])
        page.tree.selection_set(str(admin.profile_id))
        self.settle()
        self.assertEqual(page.action.cget("state"), "disabled")

        page.query.set("SAM@EXAMPLE.COM")
        row = str(member.profile_id)
        self.assertEqual(page.tree.get_children(), (row,))
        page.tree.selection_set(row)
        self.settle()
        with patch("admin_page.messagebox.askyesno", return_value=False):
            page.action.invoke()
        self.assertEqual(page.tree.set(row, "status"), "Active")
        with patch("admin_page.messagebox.askyesno", return_value=True):
            page.action.invoke()
        self.assertEqual(page.tree.set(row, "status"), "Suspended")
        self.assertEqual(page.stats[2].value.get(), "1")
        self.assertEqual(page.action.cget("text"), "Restore sign-in")
        page.action.invoke()
        self.assertEqual(page.tree.set(row, "status"), "Active")
        self.assertEqual(page.stats[2].value.get(), "0")
        app.destroy()

        app = self.open_app(self.accounts.login("sam", GOOD["password"]))
        self.assertNotIn("admin", app.nav)
        with self.assertRaisesRegex(ValueError, "Unknown Thrive page"):
            app.navigate("admin")
        self.assertEqual(self.errors, [])
