"""Tests for account registration and login."""

import tempfile
import unittest
from pathlib import Path

from account_repository import AccountRepository
from account_service import AccountService


class AccountTests(unittest.TestCase):

    def setUp(self):
        """
        Create a temporary database before every test.

        This prevents the tests from changing the real Thrive database.
        """

        self.temp_folder = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temp_folder.name) /
            "test_accounts.sqlite3"
        )

        repository = AccountRepository(database_path)
        self.service = AccountService(repository)

    def tearDown(self):
        """Delete the temporary database after each test."""

        self.temp_folder.cleanup()

    def test_register_and_login(self):
        """A registered user should be able to log in."""

        account = self.service.register(
            full_name="Test User",
            date_of_birth="2000-01-01",
            email="test@example.com",
            username="testuser",
            password="password123"
        )

        # Confirm the account was saved.
        self.assertIsNotNone(account.profile_id)
        self.assertEqual(account.username, "testuser")
        self.assertEqual(account.email, "test@example.com")

        # Confirm the saved credentials can be used to log in.
        logged_in_account = self.service.login(
            username="testuser",
            password="password123"
        )

        self.assertEqual(
            logged_in_account.profile_id,
            account.profile_id
        )

    def test_incorrect_password_is_rejected(self):
        """An incorrect password should not allow login."""

        self.service.register(
            full_name="Test User",
            date_of_birth="2000-01-01",
            email="test@example.com",
            username="testuser",
            password="password123"
        )

        with self.assertRaises(ValueError):
            self.service.login(
                username="testuser",
                password="wrong-password"
            )


if __name__ == "__main__":
    unittest.main()
