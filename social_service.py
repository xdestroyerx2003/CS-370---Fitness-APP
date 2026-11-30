"""Profile and friend operations shared by the dashboard, profile page and friends page."""

from calorie_tracker import validate_profile_id
from social_models import (MemberProfile, clean_username, clean_bio, clean_avatar_color,
                           default_username, USERNAME_MAX)


class SocialService:
    def __init__(self, repository):
        self.repository = repository

    @property
    def avatar_dir(self):
        return self.repository.avatar_dir

    def avatar_path(self, profile: MemberProfile):
        """Full path of an uploaded picture, or None to use the built-in colored one."""
        if not profile.avatar_file:
            return None
        path = self.repository.avatar_dir / profile.avatar_file
        return path if path.is_file() else None

    def ensure_profile(self, profile_id, display_name=None) -> MemberProfile:
        """Load the profile, creating it from the sign-in name the first time."""
        profile_id = validate_profile_id(profile_id)
        existing = self.repository.get(profile_id)
        if existing:
            return existing
        base = default_username(display_name)
        name, n = base, 1
        while self.repository.username_taken(name):
            n += 1
            suffix = f" {n}"
            name = base[:USERNAME_MAX - len(suffix)] + suffix
        self.repository.create(profile_id, name)
        return self.repository.get(profile_id)

    def get_profile(self, profile_id) -> MemberProfile:
        profile = self.repository.get(validate_profile_id(profile_id))
        if profile is None:
            raise ValueError("That profile no longer exists.")
        return profile

    def update_profile(self, profile_id, username, bio, avatar_color, avatar_file=None) -> MemberProfile:
        current = self.get_profile(profile_id)
        username, bio = clean_username(username), clean_bio(bio)
        avatar_color = clean_avatar_color(avatar_color)
        if current.is_sample:
            raise ValueError("Sample profiles cannot be edited.")
        if self.repository.username_taken(username, except_id=current.profile_id):
            raise ValueError(
                "That profile name is already taken. Try another.")
        self.repository.update(current.profile_id, username,
                               bio, avatar_color, avatar_file)
        return self.get_profile(profile_id)

    def people_to_add(self, profile_id, search=""):
        mine = {p.profile_id for p in self.repository.friends(
            validate_profile_id(profile_id))}
        return self._filter([p for p in self.repository.others(profile_id) if p.profile_id not in mine], search)

    def friends(self, profile_id, search=""):
        return self._filter(self.repository.friends(validate_profile_id(profile_id)), search)

    def is_friend(self, profile_id, friend_id) -> bool:
        return any(p.profile_id == friend_id for p in self.repository.friends(validate_profile_id(profile_id)))

    def add_friend(self, profile_id, friend_id):
        profile_id, friend_id = validate_profile_id(
            profile_id), validate_profile_id(friend_id)
        if profile_id == friend_id:
            raise ValueError("You cannot add yourself as a friend.")
        if self.repository.get(friend_id) is None:
            raise ValueError("That profile no longer exists.")
        self.repository.add_friend(profile_id, friend_id)

    def remove_friend(self, profile_id, friend_id) -> bool:
        return self.repository.remove_friend(validate_profile_id(profile_id), validate_profile_id(friend_id))

    @staticmethod
    def _filter(profiles, search):
        needle = (search or "").strip().lower()
        return [p for p in profiles if needle in p.username.lower()] if needle else list(profiles)
