"""Local accounts: every account gets its own folder, login file and database.

    <Thrive data folder>/accounts/<username>-<hash>/
        account.json      sign-in details (the password is stored only as a salted hash)
        thrive.sqlite3    that account's calorie, workout, profile and friend data
        avatars/          that account's uploaded profile pictures

Signing in with the right username and password opens that folder's database, so
each athlete's data is saved separately and is there again the next time they sign in.
This file does not depend on Tkinter or on the tracker databases.
"""

from dataclasses import dataclass
from datetime import date
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil

from calorie_repository import default_database_path

USERNAME_MIN, USERNAME_MAX = 3, 24
PASSWORD_MIN, PASSWORD_MAX = 8, 128
FULL_NAME_MIN, FULL_NAME_MAX = 2, 60
EMAIL_MAX = 120
HASH_ITERATIONS = 200_000
ACCOUNT_FILE = "account.json"
DATABASE_FILE = "thrive.sqlite3"
# each account has its own database, so its fitness profile is always 1
ACCOUNT_PROFILE_ID = 1

SIGN_IN_FAILED = "Incorrect username or password."

_LOGIN_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class AccountError(Exception):
    """Something the sign-in or sign-up page can show to the user."""


@dataclass(frozen=True)
class Account:
    username: str
    full_name: str
    email: str
    date_of_birth: str
    folder: Path

    @property
    def database_path(self) -> Path:
        return self.folder / DATABASE_FILE


# --- validation ------------------------------------------------------------------
def clean_login_name(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AccountError("Enter a username.")
    name = value.strip()
    if len(name) < USERNAME_MIN:
        raise AccountError(
            f"Usernames need at least {USERNAME_MIN} characters.")
    if len(name) > USERNAME_MAX:
        raise AccountError(
            f"Keep the username to {USERNAME_MAX} characters or fewer.")
    if not _LOGIN_PATTERN.match(name):
        raise AccountError(
            "Usernames can use letters, numbers and . _ - only, with no spaces.")
    return name


def clean_full_name(value) -> str:
    name = " ".join(value.split()) if isinstance(value, str) else ""
    if len(name) < FULL_NAME_MIN or not any(c.isalpha() for c in name):
        raise AccountError("Enter your full name.")
    if len(name) > FULL_NAME_MAX:
        raise AccountError(
            f"Keep your name to {FULL_NAME_MAX} characters or fewer.")
    if any(ord(c) < 32 for c in name):
        raise AccountError(
            "Your name contains characters that cannot be saved.")
    return name


def clean_email(value) -> str:
    email = value.strip() if isinstance(value, str) else ""
    if not _EMAIL_PATTERN.match(email) or len(email) > EMAIL_MAX:
        raise AccountError(
            "Enter a valid email address, like name@example.com.")
    return email


def clean_birth_date(value) -> str:
    text = value.strip() if isinstance(value, str) else ""
    if not _DATE_PATTERN.match(text):
        raise AccountError(
            "Enter your date of birth as YYYY-MM-DD, like 2004-03-27.")
    try:
        born = date.fromisoformat(text)
    except ValueError:
        raise AccountError("That date of birth is not a real date.") from None
    if born > date.today() or born.year < 1900:
        raise AccountError("Enter a real date of birth.")
    return text


def check_password(value) -> str:
    if not isinstance(value, str) or not value:
        raise AccountError("Enter a password.")
    if len(value) < PASSWORD_MIN:
        raise AccountError(
            f"Passwords need at least {PASSWORD_MIN} characters.")
    if len(value) > PASSWORD_MAX:
        raise AccountError(
            f"Keep the password to {PASSWORD_MAX} characters or fewer.")
    return value


# --- password hashing --------------------------------------------------------------
def _hash_password(password: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def _new_password_record(password: str) -> dict:
    salt = secrets.token_bytes(16)
    return {"algorithm": "pbkdf2_sha256", "iterations": HASH_ITERATIONS,
            "salt": salt.hex(), "hash": _hash_password(password, salt, HASH_ITERATIONS).hex()}


def default_accounts_root() -> Path:
    return default_database_path().parent / "accounts"


# --- the store -----------------------------------------------------------------------
class AccountStore:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else default_accounts_root()
        try:
            self.root.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise AccountError(
                "Could not create Thrive's local accounts folder.") from error

    def folder_for(self, username: str) -> Path:
        """The account's folder. It is derived from the username, so sign-in needs no index file."""
        key = username.lower()
        slug = re.sub(r"[^a-z0-9]+", "_", key).strip("_")[:16] or "account"
        return self.root / f"{slug}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:10]}"

    def exists(self, username: str) -> bool:
        return (self.folder_for(username) / ACCOUNT_FILE).is_file()

    def create_account(self, *, full_name, date_of_birth, email, username, password) -> Account:
        full_name, email = clean_full_name(full_name), clean_email(email)
        date_of_birth, username = clean_birth_date(
            date_of_birth), clean_login_name(username)
        password = check_password(password)
        folder = self.folder_for(username)
        try:
            folder.mkdir()  # fails if the username is already taken, even if two sign-ups race
        except FileExistsError:
            raise AccountError(
                "That username is already taken. Try another.") from None
        except OSError as error:
            raise AccountError(
                "Could not create this account's folder on your device.") from error
        record = {"version": 1, "username": username, "full_name": full_name, "email": email,
                  "date_of_birth": date_of_birth, "password": _new_password_record(password)}
        try:
            self._write_record(folder, record)
        except OSError as error:
            # never leave a half-made account behind
            shutil.rmtree(folder, ignore_errors=True)
            raise AccountError(
                "Could not save the account on your device.") from error
        return self._account_from(record, folder)

    def authenticate(self, username, password) -> Account:
        """Return the account when the credentials are right; otherwise raise AccountError."""
        if not isinstance(username, str) or not username.strip() or not isinstance(password, str) or not password:
            raise AccountError("Enter your username and password.")
        try:
            name = clean_login_name(username)
        except AccountError:
            raise AccountError(SIGN_IN_FAILED) from None
        folder = self.folder_for(name)
        record = self._read_record(folder)
        stored = record["password"] if record else None
        try:
            salt = bytes.fromhex(stored["salt"]) if stored else b"\0" * 16
            expected = bytes.fromhex(stored["hash"]) if stored else b"\0" * 32
            iterations = int(stored["iterations"]
                             ) if stored else HASH_ITERATIONS
        except (KeyError, TypeError, ValueError):
            raise AccountError(
                "This account's saved sign-in details are damaged.") from None
        # Hash even for unknown usernames so the two failures look and feel the same.
        actual = _hash_password(password, salt, iterations)
        if not record or not hmac.compare_digest(actual, expected) or record.get("username", "").lower() != name.lower():
            raise AccountError(SIGN_IN_FAILED)
        return self._account_from(record, folder)

    # --- file helpers ---------------------------------------------------------------
    @staticmethod
    def _account_from(record, folder) -> Account:
        return Account(username=record["username"], full_name=record["full_name"], email=record["email"],
                       date_of_birth=record["date_of_birth"], folder=folder)

    @staticmethod
    def _write_record(folder: Path, record: dict):
        temp = folder / (ACCOUNT_FILE + ".tmp")
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(record, handle, indent=2)
        try:
            # best effort: only the owner needs to read it
            os.chmod(temp, 0o600)
        except OSError:
            pass
        # the file is either the old one or the complete new one
        os.replace(temp, folder / ACCOUNT_FILE)

    @staticmethod
    def _read_record(folder: Path):
        path = folder / ACCOUNT_FILE
        if not path.is_file():
            return None
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            for key in ("username", "full_name", "email", "date_of_birth", "password"):
                record[key]
        except (OSError, ValueError, KeyError, TypeError):
            raise AccountError(
                "This account's saved sign-in details could not be read.") from None
        return record
