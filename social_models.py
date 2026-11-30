"""Profile data and validation. This file does not depend on Tkinter or a database."""

from dataclasses import dataclass
import re

USERNAME_MIN = 3
USERNAME_MAX = 24
BIO_MAX = 160
AVATAR_COLOR_COUNT = 8

# (background, text) pairs for the built-in picture choices.
AVATAR_COLORS = (
    ("#10261d", "#e5f0e8"), ("#5b8d70", "#ffffff"), ("#e5f0e8", "#10261d"),
    ("#2f6f8f", "#ffffff"), ("#c9772b", "#ffffff"), ("#7a4f9e", "#ffffff"),
    ("#a63e39", "#ffffff"), ("#3b4a54", "#ffffff"),
)

_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._'-]*$")


@dataclass(frozen=True)
class MemberProfile:
    profile_id: int
    username: str
    bio: str = ""
    avatar_color: int = 0
    avatar_file: str | None = None
    focus: str = ""
    streak: int | None = None
    is_sample: bool = False

    @property
    def initials(self) -> str:
        words = [w for w in re.split(r"[ ._-]+", self.username) if w]
        return "".join(w[0] for w in words[:2]).upper() or "?"


def clean_username(value, what="profile name") -> str:
    """`what` is the word used in error messages: a profile name here, a sign-in username at sign-up."""
    if not isinstance(value, str):
        raise ValueError(f"Enter a {what}.")
    name = " ".join(value.split())
    if len(name) < USERNAME_MIN:
        raise ValueError(
            f"{what.capitalize()}s need at least {USERNAME_MIN} characters.")
    if len(name) > USERNAME_MAX:
        raise ValueError(
            f"Keep the {what} to {USERNAME_MAX} characters or fewer.")
    if not _USERNAME_PATTERN.match(name):
        raise ValueError(
            "Use letters, numbers, spaces and . _ ' - only, starting with a letter or number.")
    return name


def clean_bio(value) -> str:
    if not isinstance(value, str):
        raise ValueError("The bio must be text.")
    lines = [" ".join(line.split()) for line in value.replace(
        "\r\n", "\n").replace("\r", "\n").strip().split("\n")]
    bio = "\n".join(lines)
    if len(bio) > BIO_MAX:
        raise ValueError(
            f"Keep the bio to {BIO_MAX} characters or fewer (it is {len(bio)}).")
    if bio.count("\n") > 3:
        raise ValueError("Keep the bio to 4 lines or fewer.")
    return bio


def clean_avatar_color(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < AVATAR_COLOR_COUNT:
        raise ValueError("Choose one of the built-in profile pictures.")
    return value


def default_username(display_name: str | None) -> str:
    """A valid starting username from whatever name the user typed at sign-in."""
    try:
        return clean_username((display_name or "")[:USERNAME_MAX])
    except ValueError:
        return "Thrive member"
