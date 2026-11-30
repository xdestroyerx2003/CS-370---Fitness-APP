"""Account tests: separate files per account, safe passwords and data that persists across sign-ins.
Run with: python -m unittest discover -s tests -v"""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from accounts import (AccountStore, AccountError, ACCOUNT_FILE, DATABASE_FILE, ACCOUNT_PROFILE_ID,
                      SIGN_IN_FAILED)
from calorie_repository import SQLiteCalorieRepository
from calorie_service import CalorieTrackerService
from social_repository import SocialRepository
from social_service import SocialService
from workout_service import WorkoutService

GOOD = dict(full_name="Matt Ganan", date_of_birth="2004-03-27", email="matt@example.com",
            username="matt", password="correct horse")


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "accounts"
        self.store = AccountStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def make(self, **changes):
        return self.store.create_account(**{**GOOD, **changes})

    def test_new_account_gets_its_own_folder_and_file(self):
        account = self.make()
        self.assertTrue(account.folder.is_dir())
        self.assertEqual(account.folder.parent, self.root)
        self.assertTrue((account.folder / ACCOUNT_FILE).is_file())
        self.assertEqual(account.database_path, account.folder / DATABASE_FILE)
        saved = json.loads((account.folder / ACCOUNT_FILE).read_text())
        self.assertEqual((saved["username"], saved["full_name"], saved["email"]),
                         ("matt", "Matt Ganan", "matt@example.com"))

    def test_password_is_never_stored_in_plain_text(self):
        account = self.make()
        text = (account.folder / ACCOUNT_FILE).read_text()
        self.assertNotIn("correct horse", text)
        saved = json.loads(text)["password"]
        self.assertEqual(saved["algorithm"], "pbkdf2_sha256")
        self.assertEqual(len(bytes.fromhex(saved["salt"])), 16)
        other = self.make(username="sam", full_name="Sam Lee",
                          email="sam@example.com")  # same password
        self.assertNotEqual(saved["hash"], json.loads(
            (other.folder / ACCOUNT_FILE).read_text())["password"]["hash"])

    def test_sign_in_needs_the_right_credentials(self):
        self.make()
        self.assertEqual(self.store.authenticate(
            "matt", "correct horse").full_name, "Matt Ganan")
        self.assertEqual(self.store.authenticate(
            "MATT", "correct horse").username, "matt")  # name is not case sensitive
        for username, password in (("matt", "wrong password"), ("matt", "Correct horse"), ("nobody", "correct horse"),
                                   ("../matt", "correct horse"), ("mat t", "x" * 10)):
            with self.assertRaises(AccountError, msg=(username, password)) as caught:
                self.store.authenticate(username, password)
            # same message: no clue which part was wrong
            self.assertEqual(str(caught.exception), SIGN_IN_FAILED)
        for username, password in (("", "correct horse"), ("matt", ""), (None, "x")):
            with self.assertRaises(AccountError):
                self.store.authenticate(username, password)

    def test_usernames_are_unique_ignoring_case(self):
        first = self.make()
        with self.assertRaises(AccountError):
            self.make(username="MATT", full_name="Someone Else",
                      email="else@example.com")
        self.assertEqual(self.store.authenticate(
            "matt", "correct horse").folder, first.folder)  # first account untouched
        self.assertTrue(self.store.exists("Matt"))
        self.assertFalse(self.store.exists("sam"))

    def test_sign_up_validation(self):
        bad = [dict(full_name=""), dict(full_name="x"), dict(full_name="1234"), dict(full_name="A" * 61),
               dict(
                   email="not-an-email"), dict(email="a@b"), dict(date_of_birth="27/03/2004"),
               dict(date_of_birth="2004-02-30"), dict(
                   date_of_birth="2999-01-01"), dict(date_of_birth="1800-01-01"),
               dict(date_of_birth="20040327"), dict(username="ab"), dict(
                   username="x" * 25), dict(username="has space"),
               dict(username="-start"), dict(username="../escape"), dict(
                   password="short"), dict(password=""),
               dict(password="x" * 129)]
        for changes in bad:
            with self.assertRaises(AccountError, msg=changes):
                self.make(**changes)
        # failed sign-ups leave nothing behind
        self.assertEqual([p for p in self.root.iterdir()], [])

    def test_accounts_cannot_escape_the_accounts_folder(self):
        for name in ("matt", "a.b-c_d", "UPPER"):
            self.assertEqual(self.store.folder_for(name).parent, self.root)

    def test_each_account_keeps_its_own_data(self):
        a, b = self.make(), self.make(
            username="sam", full_name="Sam Lee", email="sam@example.com")
        self.assertNotEqual(a.folder, b.folder)
        repo_a, repo_b = SQLiteCalorieRepository(
            a.database_path), SQLiteCalorieRepository(b.database_path)
        CalorieTrackerService(repo_a).log_food(
            ACCOUNT_PROFILE_ID, "2026-11-29", "Apple", 95)
        self.assertEqual(CalorieTrackerService(repo_a).get_summary(
            ACCOUNT_PROFILE_ID, "2026-11-29")["caloriesConsumed"], 95)
        self.assertEqual(CalorieTrackerService(repo_b).get_summary(
            ACCOUNT_PROFILE_ID, "2026-11-29")["caloriesConsumed"], 0)
        social_a, social_b = SocialService(SocialRepository(
            a.database_path)), SocialService(SocialRepository(b.database_path))
        social_a.ensure_profile(ACCOUNT_PROFILE_ID, "Matt Ganan")
        social_a.add_friend(ACCOUNT_PROFILE_ID, 9003)
        social_b.ensure_profile(ACCOUNT_PROFILE_ID, "Sam Lee")
        self.assertEqual(len(social_a.friends(ACCOUNT_PROFILE_ID)), 1)
        self.assertEqual(social_b.friends(ACCOUNT_PROFILE_ID), [])
        self.assertNotEqual(social_a.avatar_dir, social_b.avatar_dir)

    def test_data_is_there_again_after_signing_back_in(self):
        account = self.make()
        repo = SQLiteCalorieRepository(account.database_path)
        CalorieTrackerService(repo).log_food(
            ACCOUNT_PROFILE_ID, "2026-11-29", "Banana", 105)
        SocialService(SocialRepository(account.database_path)
                      ).ensure_profile(ACCOUNT_PROFILE_ID, "Matt Ganan")
        # A brand-new store and repository, like closing and reopening the app.
        again = AccountStore(self.root).authenticate("matt", "correct horse")
        summary = CalorieTrackerService(SQLiteCalorieRepository(
            again.database_path)).get_summary(ACCOUNT_PROFILE_ID, "2026-11-29")
        self.assertEqual(summary["caloriesConsumed"], 105)
        self.assertEqual(SocialService(SocialRepository(again.database_path)).get_profile(
            ACCOUNT_PROFILE_ID).username, "Matt Ganan")
        # the same file also holds the workout tables
        WorkoutService(SQLiteCalorieRepository(again.database_path))

    def test_damaged_account_file_is_reported_not_crashed(self):
        account = self.make()
        (account.folder / ACCOUNT_FILE).write_text("{ not json")
        with self.assertRaises(AccountError):
            self.store.authenticate("matt", "correct horse")
        (account.folder /
         ACCOUNT_FILE).write_text(json.dumps({"username": "matt"}))
        with self.assertRaises(AccountError):
            self.store.authenticate("matt", "correct horse")


@unittest.skipUnless(os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"), "Needs a desktop display")
class AccountDesktopTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app_shell import ThriveApp, prepare_window
        from authorization_page import AuthorizationPage
        self.ThriveApp = ThriveApp
        self.temp = tempfile.TemporaryDirectory()
        self.store = AccountStore(Path(self.temp.name) / "accounts")
        self.root = tk.Tk()
        prepare_window(self.root)
        self.root.geometry("1240x810+0+0")
        self.errors, self.entered, self.demo = [], [], []
        self.root.report_callback_exception = lambda *args: self.errors.append(
            args)
        self.auth = AuthorizationPage(
            self.root, self.entered.append, self.demo.append, self.store)
        self.auth.pack(fill="both", expand=True)
        self.settle()

    def settle(self):
        self.root.update_idletasks()
        self.root.update()

    def tearDown(self):
        self.root.destroy()
        self.temp.cleanup()

    def fill_sign_up(self, **changes):
        values = {"Full name": "Matt Ganan", "Date of birth": "2004-03-27", "Email": "matt@example.com",
                  "Username": "matt", "Password": "correct horse", "Confirm password": "correct horse"}
        values.update(changes)
        self.auth.show_mode("signup")
        for name, value in values.items():
            self.auth.fields[name].set(value)

    def test_sign_up_creates_the_account_and_opens_it(self):
        self.fill_sign_up()
        self.auth.create_account()
        self.assertEqual([a.username for a in self.entered], ["matt"])
        self.assertTrue(self.store.exists("matt"))
        self.assertEqual(self.auth.fields["Password"].get(), "")
        self.assertEqual(self.auth.fields["Confirm password"].get(), "")

    def test_sign_up_problems_are_shown_on_the_page(self):
        self.fill_sign_up(**{"Confirm password": "different"})
        self.auth.create_account()
        self.assertIn("do not match", self.auth.signup_message.cget("text"))
        self.fill_sign_up(Email="nope")
        self.auth.create_account()
        self.assertIn("valid email", self.auth.signup_message.cget("text"))
        self.assertEqual(
            (self.entered, list(self.store.root.iterdir())), ([], []))

    def test_sign_in_wrong_then_right(self):
        self.store.create_account(**GOOD)
        self.auth.username.set("matt")
        self.auth.password.set("nope nope nope")
        self.auth.sign_in()
        self.assertEqual(self.auth.login_message.cget("text"), SIGN_IN_FAILED)
        self.assertEqual((self.entered, self.auth.password.get()), ([], ""))
        self.auth.password.set("correct horse")
        self.auth.sign_in()
        self.assertEqual(self.auth.login_message.cget("text"), "")
        self.assertEqual([a.username for a in self.entered], ["matt"])
        self.assertEqual(self.auth.password.get(), "")

    def test_logging_data_then_signing_out_and_back_in_shows_the_same_data(self):
        self.store.create_account(**GOOD)
        other = self.store.create_account(
            **{**GOOD, "username": "sam", "full_name": "Sam Lee", "email": "sam@example.com"})
        account = self.store.authenticate("matt", "correct horse")
        app = self.ThriveApp.for_account(self.root, account)
        app.pack(fill="both", expand=True)
        self.settle()
        self.assertEqual((app.display_name, app.signed_in_as),
                         ("Matt Ganan", "matt"))
        # profile name on top...
        self.assertEqual(app.name_label.cget("text"), "Matt Ganan")
        # ...login username underneath
        self.assertEqual(app.account_note.cget("text"), "@matt")
        page = app.navigate("profile")
        # renaming the profile never changes the @username
        page.username.set("Matthew")
        page.save()
        self.assertEqual((app.name_label.cget("text"),
                         app.account_note.cget("text")), ("Matthew", "@matt"))
        page.username.set("Matt Ganan")
        page.save()
        app.service.log_food(ACCOUNT_PROFILE_ID, "2026-11-29", "Apple", 95)
        page = app.navigate("profile")
        page.bio_box.insert("1.0", "Lifting and running")
        page.save()
        self.settle()
        app.destroy()
        # Sign in again as the same athlete: everything is back. Another account sees none of it.
        app2 = self.ThriveApp.for_account(
            self.root, self.store.authenticate("matt", "correct horse"))
        app2.pack(fill="both", expand=True)
        self.settle()
        self.assertEqual(app2.service.get_summary(
            ACCOUNT_PROFILE_ID, "2026-11-29")["caloriesConsumed"], 95)
        self.assertEqual(app2.social.get_profile(
            ACCOUNT_PROFILE_ID).bio, "Lifting and running")
        app2.destroy()
        app3 = self.ThriveApp.for_account(
            self.root, self.store.authenticate("sam", "correct horse"))
        app3.pack(fill="both", expand=True)
        self.settle()
        self.assertEqual(app3.service.get_summary(
            ACCOUNT_PROFILE_ID, "2026-11-29")["caloriesConsumed"], 0)
        self.assertEqual(app3.social.get_profile(ACCOUNT_PROFILE_ID).bio, "")
        self.assertEqual(app3.display_name, "Sam Lee")
        self.assertEqual(self.errors, [])

    def test_long_or_unusual_full_name_falls_back_to_the_username(self):
        account = self.store.create_account(
            **{**GOOD, "username": "jose.g", "full_name": "José García"})
        app = self.ThriveApp.for_account(self.root, account)
        self.assertEqual(app.display_name, "jose.g")
        app.destroy()
