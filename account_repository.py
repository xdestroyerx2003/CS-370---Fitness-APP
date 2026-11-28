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
    email: str
    username: str

    # save password by savings its protected hash and using salt instead
    password_hash: bytes
    password_salt: bytes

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

                    password_salt BLOB NOT NULL
                )
            """)


        
