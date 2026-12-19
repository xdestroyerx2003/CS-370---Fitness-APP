
# imports

from datetime import date
import hashlib
import hmac
import os
import re
from social_models import clean_username

#email format
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# ---------------------------------------------------------
# 3. ACCOUNT SERVICE
# ---------------------------------------------------------

class AccountService:
    """
    Handles account registration and login rules.

    The service validates information before sending it
    to AccountRepository for database storage.
    """

    def __init__(self, repository):
        # Save the AccountRepository so the service can use it.
        self.repository = repository
        self._signed_in_profile_id = None

    def logout(self):
        self._signed_in_profile_id = None

    def can_manage_accounts(self, profile_id):
        return (
            self._signed_in_profile_id == profile_id
            and self.repository.is_active_admin(profile_id)
        )

    def list_managed_accounts(self):
        return self.repository.list_managed_accounts(self._signed_in_profile_id)

    def set_account_suspended(self, profile_id, suspended):
        self.repository.set_account_suspended(self._signed_in_profile_id, profile_id, suspended)


    # -----------------------------------------------------
    # 4. REGISTER A NEW ACCOUNT
    # -----------------------------------------------------

    def register(
        self,
        full_name,
        date_of_birth,
        email,
        username,
        password
    ):
        """Validate and save a newly registered account."""
        self.logout()

        # Remove extra spaces from the full name.
        full_name = " ".join(full_name.split())

        # Remove outside spaces and make the email lowercase.
        email = email.strip().lower()

        # Use the username validation already in social_models.py.
        username = clean_username(username, what="username")

        # Validate the full name.
        if len(full_name) < 2:
            raise ValueError(
                "Please enter your full name."
            )

        if len(full_name) > 60:
            raise ValueError(
                "Keep your full name to 60 characters or fewer."
            )

        # Convert the entered birthday into a Python date.
        try:
            birth_date = date.fromisoformat(
                date_of_birth.strip()
            )

        except ValueError as error:
            raise ValueError(
                "Enter your date of birth as YYYY-MM-DD."
            ) from error

        # A birthday cannot occur in the future.
        if birth_date > date.today():
            raise ValueError(
                "Date of birth cannot be in the future."
            )

        # Check the email format.
        if not EMAIL_PATTERN.match(email):
            raise ValueError(
                "Please enter a valid email address."
            )

        # Require passwords to contain at least eight characters.
        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        # Make sure the username has not already been registered.
        if self.repository.username_taken(username):
            raise ValueError(
                "That username is already taken."
            )

        # Make sure the email has not already been registered.
        if self.repository.email_taken(email):
            raise ValueError(
                "That email is already registered."
            )

        # Generate random data that makes each password hash unique.
        password_salt = os.urandom(16)

        # Turn the password into a protected hash.
        password_hash = self._hash_password(
            password,
            password_salt
        )

        # Save the account through AccountRepository.
        profile_id = self.repository.create(
            full_name=full_name,
            date_of_birth=birth_date.isoformat(),
            email=email,
            username=username,
            password_hash=password_hash,
            password_salt=password_salt
        )

        # Retrieve and return the account that was just created.
        return self.repository.get_by_id(profile_id)


    # -----------------------------------------------------
    # 5. PASSWORD HASHING
    # -----------------------------------------------------

    @staticmethod
    def _hash_password(password, salt):
        """
        Convert a password into a secure hash.

        The original password is never stored in the database.
        """

        return hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            200_000
        )

        # -----------------------------------------------------
    # 5. LOG IN TO AN EXISTING ACCOUNT
    # -----------------------------------------------------

    def login(self, username, password):
        """
        Check the entered username and password.

        Return the saved account when the information is correct.
        """
        self.logout()

        # Remove spaces accidentally entered around the username.
        username = username.strip()

        # Make sure both login fields contain something.
        if not username or not password:
            raise ValueError(
                "Please enter your username and password."
            )

        # Ask the repository to find this username.
        account = self.repository.get_by_username(username)

        # Do not reveal whether the username or password was wrong.
        if account is None:
            raise ValueError(
                "Incorrect username or password."
            )

        # Hash the entered password using the account's saved salt.
        entered_password_hash = self._hash_password(
            password,
            account.password_salt
        )

        # Compare the entered password hash with the saved hash.
        if not hmac.compare_digest(
            entered_password_hash,
            account.password_hash
        ):
            raise ValueError(
                "Incorrect username or password."
            )

        if account.is_suspended:
            raise ValueError("This account is suspended. Contact your Thrive administrator.")

        self._signed_in_profile_id = account.profile_id
        return account
