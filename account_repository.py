""""Database access for registered accounts"""

### Imports
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3


from calorie_repository import CalorieStorageError

# Account Record

# represents one account after it is retrieved from SQLite databse
@dataclass(frozen=True)
class AccountRecord:
    profile_id: int
    full_name: str
    date_of_birth: str
    email: str
    username: str

    # save password by savings its protected hash and using salt instead
    password_hash: bytes
    password_salt: bytes
    is_suspended: bool = False


@dataclass(frozen=True)
class ManagedAccount:
    profile_id: int
    full_name: str
    email: str
    username: str
    is_admin: bool
    is_suspended: bool

# Account repository / dao

class AccountRepository:
    """"
    handles account related communication with SQLite


    """
    def __init__(self,database_path):
        #convert provided database location into a Path
        self.database_path = Path(database_path)

        # check to see if folder containing database exists
        try:
            self.database_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )
        except OSError as error:
            raise CalorieStorageError(
                "Could not create local data folder."
            ) from error

        # Create the accounts table when the repository starts.
        # IF NOT EXISTS prevents it from being recreated every time.
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    full_name TEXT NOT NULL,

                    date_of_birth TEXT NOT NULL,

                    email TEXT NOT NULL
                        COLLATE NOCASE
                        UNIQUE,

                    username TEXT NOT NULL
                        COLLATE NOCASE
                        UNIQUE,

                    password_hash BLOB NOT NULL,

                    password_salt BLOB NOT NULL,
                    is_admin INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1)),
                    is_suspended INTEGER NOT NULL DEFAULT 0 CHECK (is_suspended IN (0, 1))
                )
            """) #starts registered account IDS at 10000 to prevent collisiosn with existing demo profile and sample profiles
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(accounts)")}
            if "is_admin" not in columns:
                connection.execute(
                    "ALTER TABLE accounts ADD COLUMN is_admin INTEGER NOT NULL "
                    "DEFAULT 0 CHECK (is_admin IN (0, 1))"
                )
            if "is_suspended" not in columns:
                connection.execute(
                    "ALTER TABLE accounts ADD COLUMN is_suspended INTEGER NOT NULL "
                    "DEFAULT 0 CHECK (is_suspended IN (0, 1))"
                )
            connection.execute("""
                INSERT INTO sqlite_sequence (name, seq)
                SELECT 'accounts', 9999
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM sqlite_sequence
                    WHERE name = 'accounts'
                )
            """)


    # Database Connection
    @contextmanager
    def _connect(self):
        """
        Opens SQLite database

        successful operations are committed
        failed operations are rolledback
        connection is always closed afterwards
        """

        connection = None

        try:
            connection = sqlite3.connect(
                str(self.database_path),
                timeout=5
            )
            #lets us retrieve columns by their names
            connection.row_factory = sqlite3.Row


            #turns on foreign key support for this connection
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection

        except sqlite3.Error as error:
            raise CalorieStorageError(
                "Could not read or save account information"
            ) from error

        finally: #always closes the connection when finished
            if connection is not None:
                connection.close()


    # COnvert database row into an account

    @staticmethod
    def _make_account(row):
        # converts SQLite row into an Account Record

        # return None when no matching account

        if row is None:
            return None

        return AccountRecord(
            profile_id=row["profile_id"],
            full_name=row["full_name"],
            date_of_birth=row["date_of_birth"],
            email=row["email"],
            username=row["username"],
            password_hash=row["password_hash"],
            password_salt=row["password_salt"],
            is_suspended=bool(row["is_suspended"]),
        )


    # Find account by profile ID

    def get_by_id(self, profile_id):
        """Retrieve one account using its profile ID."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM accounts
                WHERE profile_id = ?
                """,
                (profile_id,)
            ).fetchone()

        return self._make_account(row)

    # Find account by Username

    def get_by_username(self, username):
        """Retrieve one account using its username."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM accounts
                WHERE username = ?
                """,
                (username,)
            ).fetchone()

        return self._make_account(row)

    # Check whether username is already used

    def username_taken(self, username):
        """
        Return True when the username already exists.

        Return False when the username is available.
        """

        return self.get_by_username(username) is not None

    # check whether an email is already used

    def email_taken(self, email):
        """
        Return True when the email is already registered.

        Return False when the email is available.
        """

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT profile_id
                FROM accounts
                WHERE email = ?
                """,
                (email,)
            ).fetchone()

        return row is not None
    # save new account
    def create(
        self,
        full_name,
        date_of_birth,
        email,
        username,
        password_hash,
        password_salt
    ):
        """
        Insert a newly registered account into SQLite.

        SQLite automatically generates a unique profile ID.
        The method returns that new profile ID.
        """

        with self._connect() as connection:
            cursor = connection.execute(
            """
            INSERT INTO accounts (
                full_name,
                date_of_birth,
                email,
                username,
                password_hash,
                password_salt
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                full_name,
                date_of_birth,
                email,
                username,
                password_hash,
                password_salt
            )
        )

        # Return the unique profile ID generated by SQLite.
        return cursor.lastrowid

    @staticmethod
    def _is_active_admin(connection, profile_id):
        return connection.execute(
            "SELECT 1 FROM accounts WHERE profile_id = ? AND is_admin = 1 AND is_suspended = 0",
            (profile_id,),
        ).fetchone() is not None

    def is_active_admin(self, profile_id):
        with self._connect() as connection:
            return self._is_active_admin(connection, profile_id)

    def list_managed_accounts(self, admin_id):
        with self._connect() as connection:
            connection.execute("BEGIN")
            if not self._is_active_admin(connection, admin_id):
                raise ValueError("Sign in as an administrator to manage accounts.")
            rows = connection.execute("""
                SELECT profile_id, full_name, email, username, is_admin, is_suspended
                FROM accounts
                ORDER BY username COLLATE NOCASE
            """).fetchall()
        return [
            ManagedAccount(
                row["profile_id"], row["full_name"], row["email"], row["username"],
                bool(row["is_admin"]), bool(row["is_suspended"]),
            )
            for row in rows
        ]

    def set_account_suspended(self, admin_id, profile_id, suspended):
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if not self._is_active_admin(connection, admin_id):
                raise ValueError("Sign in as an administrator to manage accounts.")
            target = connection.execute(
                "SELECT is_admin FROM accounts WHERE profile_id = ?", (profile_id,)
            ).fetchone()
            if target is None:
                raise ValueError("That account could not be found.")
            if target["is_admin"]:
                raise ValueError("Administrator accounts cannot be suspended from the panel.")
            connection.execute(
                "UPDATE accounts SET is_suspended = ? WHERE profile_id = ?",
                (int(suspended), profile_id),
            )

    def set_admin_role(self, username, enabled):
        """Set the role from the local operator command under the current OS account."""
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            target = connection.execute(
                "SELECT profile_id, username, is_suspended FROM accounts WHERE username = ?",
                (username.strip(),),
            ).fetchone()
            if target is None:
                raise ValueError("No account with that username was found on this device.")
            if enabled and target["is_suspended"]:
                raise ValueError("Restore sign-in for this account before granting admin access.")
            connection.execute(
                "UPDATE accounts SET is_admin = ? WHERE profile_id = ?",
                (int(enabled), target["profile_id"]),
            )
            return target["username"]
