"""Saved custom-food operations. A backend can implement this repository API."""

from typing import Protocol
from calorie_tracker import validate_profile_id
from recipe_models import Recipe, build_recipe


class RecipeRepository(Protocol):
    def save_recipe(self, recipe: Recipe) -> int: ...
    def get_recipes(self, profile_id: int) -> list[Recipe]: ...
    def get_recipe(self, profile_id: int, recipe_id: int) -> Recipe | None: ...
    def delete_recipe(self, profile_id: int, recipe_id: int) -> bool: ...


class RecipeService:
    def __init__(self, repository: RecipeRepository): self.repository = repository

    def preview(self, profile_id, name, yield_servings, image_id, ingredients, recipe_id=None):
        return build_recipe(validate_profile_id(profile_id), name, yield_servings, image_id, ingredients, recipe_id)

    def save(self, profile_id, name, yield_servings, image_id, ingredients, recipe_id=None):
        recipe = self.preview(profile_id, name, yield_servings, image_id, ingredients, recipe_id)
        return self.repository.save_recipe(recipe)

    def get_recipes(self, profile_id): return self.repository.get_recipes(validate_profile_id(profile_id))
    def get_recipe(self, profile_id, recipe_id): return self.repository.get_recipe(validate_profile_id(profile_id), validate_profile_id(recipe_id))
    def delete(self, profile_id, recipe_id): return self.repository.delete_recipe(validate_profile_id(profile_id), validate_profile_id(recipe_id))
