"""Open Thrive or manage administrator roles in its local database."""

import argparse

from account_repository import AccountRepository
from calorie_repository import CalorieStorageError, default_database_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    roles = parser.add_mutually_exclusive_group()
    roles.add_argument("--grant-admin", metavar="USERNAME", help="grant admin access to an existing account")
    roles.add_argument("--revoke-admin", metavar="USERNAME", help="remove admin access from an account")
    args = parser.parse_args()
    if args.grant_admin is None and args.revoke_admin is None:
        from authorization_page import main as launch

        launch()
        return

    enabled = args.grant_admin is not None
    username = args.grant_admin if enabled else args.revoke_admin
    try:
        repository = AccountRepository(default_database_path())
        username = repository.set_admin_role(username, enabled)
    except (ValueError, CalorieStorageError) as error:
        parser.exit(1, f"Thrive: {error}\n")
    if enabled:
        print(f"Administrator access granted to {username}. Sign in to see Admin in the sidebar.")
    else:
        print(f"Administrator access removed from {username}.")

if __name__ == "__main__":
    main()
