"""Regression tests for local administrator access and account migration."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from account_repository import AccountRepository
from account_service import AccountService


PASSWORD = "test password"


class AdminTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "thrive.sqlite3"

    def register(self, service, username):
        return service.register(
            f"{username} User", "2000-01-01", f"{username}@example.test", username, PASSWORD
        )

    def test_admin_permission_requires_current_sign_in_and_role(self):
        repository = AccountRepository(self.db)
        service = AccountService(repository)
        admin = self.register(service, "operator")
        member = self.register(service, "member")
        repository.set_admin_role("OPERATOR", True)
        self.assertFalse(service.can_manage_accounts(admin.profile_id))
        with self.assertRaisesRegex(ValueError, "administrator"):
            service.list_managed_accounts()

        service.login("member", PASSWORD)
        self.assertFalse(service.can_manage_accounts(member.profile_id))
        with self.assertRaisesRegex(ValueError, "administrator"):
            service.set_account_suspended(admin.profile_id, True)

        service.login("operator", PASSWORD)
        self.assertTrue(service.can_manage_accounts(admin.profile_id))
        records = service.list_managed_accounts()
        self.assertEqual([(a.username, a.is_admin) for a in records], [
            ("member", False), ("operator", True)
        ])
        self.assertFalse(hasattr(records[0], "password_hash"))
        with self.assertRaisesRegex(ValueError, "Administrator accounts"):
            service.set_account_suspended(admin.profile_id, True)

        service.logout()
        with self.assertRaisesRegex(ValueError, "administrator"):
            service.set_account_suspended(member.profile_id, True)

        service.login("operator", PASSWORD)
        repository.set_admin_role("operator", False)
        with self.assertRaisesRegex(ValueError, "administrator"):
            service.list_managed_accounts()

    def test_suspension_blocks_new_sign_ins_until_restored(self):
        repository = AccountRepository(self.db)
        service = AccountService(repository)
        self.register(service, "operator")
        member = self.register(service, "member")
        repository.set_admin_role("operator", True)
        service.login("operator", PASSWORD)
        service.set_account_suspended(member.profile_id, True)

        reopened = AccountService(AccountRepository(self.db))
        with self.assertRaisesRegex(ValueError, "Incorrect username or password"):
            reopened.login("member", "wrong password")
        with self.assertRaisesRegex(ValueError, "account is suspended"):
            reopened.login("member", PASSWORD)
        with self.assertRaisesRegex(ValueError, "Restore sign-in"):
            repository.set_admin_role("member", True)
        service.set_account_suspended(member.profile_id, False)
        self.assertEqual(reopened.login("member", PASSWORD).profile_id, member.profile_id)

    def test_legacy_accounts_keep_their_credentials_and_profile_ids(self):
        salt = bytes(range(16))
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("""
                CREATE TABLE accounts (
                    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL, date_of_birth TEXT NOT NULL,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash BLOB NOT NULL, password_salt BLOB NOT NULL
                )
            """)
            connection.execute("INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?, ?)", (
                10005, "Existing User", "2000-01-01", "existing@example.test",
                "existing", AccountService._hash_password(PASSWORD, salt), salt,
            ))

        repository = AccountRepository(self.db)
        service = AccountService(repository)
        original = service.login("existing", PASSWORD)
        self.assertEqual(original.profile_id, 10005)
        self.assertFalse(service.can_manage_accounts(original.profile_id))
        self.assertEqual(self.register(service, "member").profile_id, 10006)
        repository.set_admin_role("existing", True)
        reopened = AccountService(AccountRepository(self.db))
        self.assertEqual(reopened.login("existing", PASSWORD), original)
        self.assertTrue(reopened.can_manage_accounts(original.profile_id))
