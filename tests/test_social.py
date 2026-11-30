"""Profile and friend tests. Run with: python -m unittest discover -s tests -v"""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from calorie_repository import SQLiteCalorieRepository
from calorie_service import CalorieTrackerService
from social_models import clean_username, clean_bio, default_username, MemberProfile
from social_repository import SocialRepository, SAMPLE_PROFILES
from social_service import SocialService
from workout_service import WorkoutService


class SocialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "social.sqlite3"
        self.social = SocialService(SocialRepository(self.db))

    def tearDown(self):
        self.temp.cleanup()

    def test_sample_profiles_are_seeded_once(self):
        names = {p.username for p in self.social.people_to_add(1)}
        for expected in ("John Doe", "LeBron James", "Batman", "Nathan Agustin",
                         "Rigil Cabuhay", "David Fajardo", "Conner Martin"):
            self.assertIn(expected, names)
        # reopening must not duplicate or reset anything
        SocialRepository(self.db)
        self.assertEqual(len(self.social.people_to_add(1)),
                         len(SAMPLE_PROFILES))

    def test_profile_created_from_sign_in_name_and_made_unique(self):
        self.assertEqual(self.social.ensure_profile(
            1, "Matt").username, "Matt")
        self.assertEqual(self.social.ensure_profile(
            1, "Someone else").username, "Matt")  # saved name wins
        self.assertEqual(self.social.ensure_profile(
            2, "batman").username, "batman 2")   # sample name taken
        self.assertEqual(self.social.ensure_profile(
            3, "there").username, "there")
        self.assertEqual(default_username("!"), "Thrive member")

    def test_update_username_bio_and_validation(self):
        self.social.ensure_profile(1, "Matt")
        saved = self.social.update_profile(
            1, "  Matt   G ", "Lifting\r\nand running", 3)
        self.assertEqual((saved.username, saved.bio, saved.avatar_color),
                         ("Matt G", "Lifting\nand running", 3))
        for bad_name in ("ab", "x" * 25, "bad@name", "-start", ""):
            with self.assertRaises(ValueError, msg=bad_name):
                self.social.update_profile(1, bad_name, "", 0)
        with self.assertRaises(ValueError):
            self.social.update_profile(1, "Matt G", "x" * 161, 0)
        with self.assertRaises(ValueError):
            self.social.update_profile(1, "Matt G", "", 8)
        self.assertEqual(self.social.get_profile(1).username,
                         "Matt G")  # failures changed nothing

    def test_username_must_be_unique_ignoring_case_but_own_name_can_be_resaved(self):
        self.social.ensure_profile(1, "Matt")
        with self.assertRaises(ValueError):
            self.social.update_profile(1, "BATMAN", "", 0)
        self.assertEqual(self.social.update_profile(
            1, "MATT", "", 0).username, "MATT")

    def test_sample_profiles_cannot_be_edited(self):
        with self.assertRaises(ValueError):
            self.social.update_profile(9001, "Johnny", "", 0)

    def test_friends_add_remove_and_search(self):
        self.social.ensure_profile(1, "Matt")
        self.social.add_friend(1, 9003)
        self.social.add_friend(1, 9003)  # adding twice is harmless
        self.assertEqual(
            [p.username for p in self.social.friends(1)], ["Batman"])
        self.assertNotIn(
            "Batman", [p.username for p in self.social.people_to_add(1)])
        self.assertEqual(
            [p.username for p in self.social.people_to_add(1, "jo")], ["John Doe"])
        self.assertTrue(self.social.is_friend(1, 9003))
        self.assertTrue(self.social.remove_friend(1, 9003))
        self.assertFalse(self.social.remove_friend(1, 9003))
        self.assertEqual(self.social.friends(1), [])

    def test_friend_rules(self):
        self.social.ensure_profile(1, "Matt")
        with self.assertRaises(ValueError):
            self.social.add_friend(1, 1)
        with self.assertRaises(ValueError):
            self.social.add_friend(1, 424242)
        with self.assertRaises(ValueError):
            self.social.add_friend(0, 9001)

    def test_friend_lists_are_per_profile_and_persist(self):
        self.social.ensure_profile(1, "Matt")
        self.social.ensure_profile(2, "Nate B")
        self.social.add_friend(1, 9001)
        self.assertEqual(self.social.friends(2), [])
        # real accounts can be added too
        self.assertIn(
            "Nate B", [p.username for p in self.social.people_to_add(1)])
        reopened = SocialService(SocialRepository(self.db))
        self.assertEqual(
            [p.username for p in reopened.friends(1)], ["John Doe"])

    def test_shares_database_file_with_trackers(self):
        repo = SQLiteCalorieRepository(self.db)
        CalorieTrackerService(repo).log_food(1, "2026-11-18", "Apple", 95)
        WorkoutService(repo)
        self.social.ensure_profile(1, "Matt")
        self.assertEqual(CalorieTrackerService(repo).get_summary(
            1, "2026-11-18")["caloriesConsumed"], 95)

    def test_picture_import_and_path(self):
        from avatars import import_picture, delete_picture
        from PIL import Image
        source = Path(self.temp.name) / "me.jpg"
        Image.new("RGB", (400, 300), "red").save(source)
        name = import_picture(source, self.social.avatar_dir, 1)
        self.assertTrue((self.social.avatar_dir / name).is_file())
        self.social.ensure_profile(1, "Matt")
        profile = self.social.update_profile(1, "Matt", "", 0, name)
        self.assertEqual(self.social.avatar_path(
            profile), self.social.avatar_dir / name)
        delete_picture(self.social.avatar_dir, name)
        # missing file falls back to the colored picture
        self.assertIsNone(self.social.avatar_path(profile))
        bad = Path(self.temp.name) / "notes.txt"
        bad.write_text("not a picture")
        with self.assertRaises(ValueError):
            import_picture(bad, self.social.avatar_dir, 1)
        # never leaves the avatar folder
        delete_picture(self.social.avatar_dir, "../../escape.txt")

    def test_initials(self):
        self.assertEqual(MemberProfile(1, "LeBron James").initials, "LJ")
        self.assertEqual(MemberProfile(1, "Batman").initials, "B")


@unittest.skipUnless(os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"), "Needs a desktop display")
class SocialDesktopTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app_shell import ThriveApp, prepare_window
        self.temp = tempfile.TemporaryDirectory()
        self.root = tk.Tk()
        prepare_window(self.root)
        self.root.geometry("1240x810+0+0")
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(
            args)
        repo = SQLiteCalorieRepository(Path(self.temp.name) / "ui.sqlite3")
        self.app = ThriveApp(self.root, tracker_service=CalorieTrackerService(repo),
                             workout_service=WorkoutService(repo), display_name="Matt")
        self.app.pack(fill="both", expand=True)
        self.settle()

    def settle(self):
        self.root.update_idletasks()
        self.root.update()

    def tearDown(self):
        self.root.destroy()
        self.temp.cleanup()

    def test_dashboard_shows_profile_and_opens_pages(self):
        home = self.app.pages["home"]
        self.assertEqual(home.greeting.cget("text"), "Hello, Matt.")
        self.assertEqual(home.friends_button.cget("text"), "Friends (0)")
        home.friends_button.invoke()
        self.assertEqual(self.app.active_page, "friends")
        self.app.navigate("home")
        self.app.navigate("profile")
        self.assertEqual(self.app.active_page, "profile")
        self.assertEqual(self.errors, [])

    def test_editing_profile_updates_dashboard_and_sidebar(self):
        page = self.app.navigate("profile")
        page.username.set("Matt G")
        page.bio_box.insert("1.0", "Runner and lifter")
        page.pick_color(4)
        page.save()
        self.settle()
        # saved: nothing left to save
        self.assertEqual(page.save_button.cget("state"), "disabled")
        self.assertEqual(page.status.cget("text"), "")
        self.assertEqual(self.app.name_label.cget("text"), "Matt G")
        home = self.app.navigate("home")
        self.assertEqual(home.greeting.cget("text"), "Hello, Matt G.")
        self.assertEqual(home.bio_line.cget("text"), "Runner and lifter")
        self.assertEqual(self.errors, [])

    def test_invalid_profile_shows_error_and_keeps_old_data(self):
        page = self.app.navigate("profile")
        page.username.set("x")
        page.save()
        self.assertIn("at least 3", page.status.cget("text"))
        self.assertEqual(page.save_button.cget("state"), "disabled")
        self.assertEqual(self.app.social.get_profile(1).username, "Matt")

    def test_save_button_is_on_only_for_a_valid_unsaved_change(self):
        page = self.app.navigate("profile")
        self.settle()
        self.assertEqual(page.save_button.cget("state"),
                         "disabled")   # nothing changed yet
        page.username.set("Matt G")
        self.assertEqual(page.save_button.cget("state"), "normal")
        # changed back: nothing to save again
        page.username.set("Matt")
        self.assertEqual(page.save_button.cget("state"), "disabled")
        # too short: cannot be saved
        page.username.set("ab")
        self.assertEqual(page.save_button.cget("state"), "disabled")
        self.assertIn("at least 3", page.status.cget("text"))
        page.username.set("Matt")
        page.bio_box.insert("1.0", "x" * 161)
        # bio too long: cannot be saved
        page.update_counter()
        self.assertEqual(page.save_button.cget("state"), "disabled")
        self.assertIn("160", page.status.cget("text"))
        page.bio_box.delete("1.0", "end")
        page.update_counter()
        self.assertEqual(page.save_button.cget("state"), "disabled")
        self.assertEqual(page.status.cget("text"), "")
        # a new picture color counts as a change
        page.pick_color(5)
        self.assertEqual(page.save_button.cget("state"), "normal")
        page.save_button.invoke()
        self.assertEqual(self.app.social.get_profile(1).avatar_color, 5)
        self.assertEqual(page.save_button.cget("state"), "disabled")
        # a disabled button does nothing
        page.save_button.invoke()
        self.assertFalse(hasattr(page, "reset"))

    def test_unsaved_edits_survive_navigation_and_can_be_discarded(self):
        page = self.app.navigate("profile")
        page.username.set("Draft name")
        self.app.navigate("home")
        self.app.navigate("profile")
        self.assertEqual(page.username.get(), "Draft name")
        page.refresh(force=True)
        self.assertEqual(page.username.get(), "Matt")
        self.assertEqual(page.save_button.cget("state"), "disabled")

    def test_friend_flow_add_view_remove(self):
        friends = self.app.navigate("friends")
        friends.show_tab("find")
        self.settle()
        self.assertEqual(friends.tab_buttons["find"].cget(
            "text"), "Find people (7)")
        batman = next(p for p in self.app.social.people_to_add(1)
                      if p.username == "Batman")
        friends.toggle_friend(batman, False)
        self.settle()
        self.assertEqual(friends.tab_buttons["friends"].cget(
            "text"), "My friends (1)")
        friends.show_tab("friends")
        friends.show_profile(batman.profile_id)
        self.settle()
        self.assertEqual(friends.open_profile_id, batman.profile_id)
        friends.toggle_friend(batman, True)
        self.settle()
        self.assertEqual(self.app.social.friends(1), [])
        friends.show_tab("friends")
        self.assertIsNone(friends.open_profile_id)
        self.assertEqual(self.app.navigate(
            "home").friends_button.cget("text"), "Friends (0)")
        self.assertEqual(self.errors, [])

    def test_uploaded_picture_saved_and_unsaved_upload_cleaned_up(self):
        from PIL import Image
        page = self.app.navigate("profile")
        source = Path(self.temp.name) / "pic.png"
        Image.new("RGB", (300, 200), "blue").save(source)
        from avatars import import_picture
        page.picture_file = import_picture(
            source, self.app.social.avatar_dir, 1)
        page.redraw()
        discarded = page.picture_file
        self.assertEqual(page.save_button.cget("state"),
                         "normal")  # a new picture can be saved
        page.refresh(force=True)  # not saved: the file must be removed again
        self.assertFalse((self.app.social.avatar_dir / discarded).exists())
        page.picture_file = import_picture(
            source, self.app.social.avatar_dir, 1)
        kept = page.picture_file
        page.save()
        self.assertTrue((self.app.social.avatar_dir / kept).exists())
        page.remove_picture()
        page.save()
        self.assertFalse((self.app.social.avatar_dir / kept).exists())
        self.assertEqual(self.errors, [])
