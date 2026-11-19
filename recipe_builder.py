"""Ingredient-based custom food editor with a gallery of all bundled food art."""

import tkinter as tk
from tkinter import ttk
from calorie_repository import CalorieStorageError
from preset_catalog import FOODS, FOOD_BY_ID
from recipe_models import make_ingredient, PORTION_GRAMS, INGREDIENT_BY_ID
from illustrations import food_picture
from ui_theme import (BG, WHITE, GREEN, MUTED, ERROR, label, button, card, entry,
                      combo, Catalog, ScrollFrame, data_table, number)


class FoodPicturePicker(tk.Toplevel):
    def __init__(self, parent, selected_id, on_select):
        super().__init__(parent)
        self.title("Thrive | Choose a food picture")
        self.configure(bg=BG)
        self.geometry("850x620")
        self.minsize(650, 450)
        self.transient(parent.winfo_toplevel())
        self.on_select = on_select
        self.search = tk.StringVar(self)
        heading = tk.Frame(self, bg=BG, padx=18, pady=16)
        heading.pack(fill="x")
        label(heading, "Pick your food's picture", size=21, bold=True).pack(anchor="w")
        label(heading, "Choose any of the 40 illustrations. The picture does not change calories.", color=MUTED, size=10).pack(anchor="w", pady=(4, 10))
        entry(heading, self.search).pack(fill="x")
        self.catalog = Catalog(self, food_picture, self.choose, caption=lambda f: f.category)
        self.catalog.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        self.catalog.highlight(selected_id)
        self.search.trace_add("write", lambda *a: self.filter())
        self.filter()
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.close)

    def filter(self):
        self.catalog.set_items([f for f in FOODS if self.search.get().casefold() in f.name.casefold()])

    def close(self):
        self.destroy()
        if self.master.winfo_exists(): self.master.grab_set()

    def choose(self, food):
        self.on_select(food.id)
        self.close()


class RecipeBuilder(tk.Toplevel):
    def __init__(self, parent, service, profile_id, on_saved, recipe=None):
        super().__init__(parent)
        self.title("Thrive | " + ("Edit food" if recipe else "Create a food"))
        self.configure(bg=BG)
        self.geometry(f"960x{min(740, self.winfo_screenheight()-70)}")
        self.minsize(800, 600)
        self.transient(parent.winfo_toplevel())
        self.service, self.profile_id, self.on_saved = service, profile_id, on_saved
        self.recipe_id = recipe.recipe_id if recipe else None
        self.rows = [dict(food_id=i.food_id, amount=i.amount, unit=i.unit) for i in recipe.ingredients] if recipe else []
        self.editing_index = None
        self.name = tk.StringVar(self, recipe.name if recipe else "")
        self.yield_servings = tk.StringVar(self, str(recipe.yield_servings) if recipe else "1")
        self.image_id = recipe.image_id if recipe else "bowl"
        self.ingredient_name = tk.StringVar(self, FOODS[0].name)
        self.amount = tk.StringVar(self, "100")
        self.unit = tk.StringVar(self, "g")
        self.last_unit = "g"
        self._converting = False
        self.foods_by_name = {f.name: f for f in INGREDIENT_BY_ID.values()}
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        header = tk.Frame(self, bg=BG, padx=20, pady=18)
        header.grid(row=0, column=0, sticky="ew")
        label(header, "Your ingredients. Your food.", size=23, bold=True).pack(anchor="w")
        label(header, "Build a recipe once, then log it from My foods in a click.", color=MUTED).pack(anchor="w", pady=(4, 0))
        body = tk.Frame(self, bg=BG)
        body.grid(row=1, column=0, sticky="nsew", padx=20)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=252)
        body.rowconfigure(0, weight=1)
        left = card(body, padding=16)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(7, weight=1)
        label(left, "Food name", size=10, bold=True).grid(row=0, column=0, sticky="w")
        entry(left, self.name).grid(row=1, column=0, sticky="ew", pady=(5, 12))
        label(left, "Add an ingredient", size=14, bold=True).grid(row=2, column=0, sticky="w", pady=(0, 6))
        self.ingredient_combo = combo(left, self.ingredient_name, sorted(self.foods_by_name), width=24)
        self.ingredient_combo.grid(row=3, column=0, sticky="ew")
        self.portion_note = label(left, "", size=9, color=MUTED, wraplength=480, justify="left")
        self.portion_note.grid(row=4, column=0, sticky="w", pady=(6, 9))
        controls = tk.Frame(left, bg=WHITE)
        controls.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        controls.columnconfigure(0, weight=1)
        self.amount_box = ttk.Combobox(controls, textvariable=self.amount,
                                      values=self.amount_options(), width=9, font=("Arial", 11))
        self.amount_box.grid(row=0, column=0, sticky="ew", ipady=6, padx=(0, 6))
        combo(controls, self.unit, ("g", "servings"), width=8).grid(row=0, column=1, padx=(0, 6))
        self.add_button = button(controls, "+ Add", self.add_ingredient, primary=True, small=True)
        self.add_button.grid(row=0, column=2)
        self.ingredient_preview = label(left, "", size=9, color=GREEN)
        self.ingredient_preview.grid(row=6, column=0, sticky="w", pady=(0, 8))
        frame, self.tree = data_table(left, (("name", "Ingredient", 170), ("amount", "Amount", 100), ("kcal", "kcal", 75)))
        frame.grid(row=7, column=0, sticky="nsew")
        row_buttons = tk.Frame(left, bg=WHITE)
        row_buttons.grid(row=8, column=0, sticky="ew", pady=(8, 0))
        button(row_buttons, "Edit selected", self.edit_ingredient, small=True).pack(side="left")
        button(row_buttons, "Remove", self.remove_ingredient, small=True).pack(side="left", padx=5)
        self.tree.bind("<Double-1>", lambda e: self.edit_ingredient())
        right = card(body, padding=8)
        right.grid(row=0, column=1, sticky="nsew")
        right.configure(width=252)
        right.grid_propagate(False)
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        scroll = ScrollFrame(right, bg=WHITE)
        scroll.grid(row=0, column=0, sticky="nsew")
        panel = scroll.content
        panel.configure(padx=8, pady=7)
        panel.columnconfigure(0, weight=1)
        label(panel, "FOOD PICTURE", size=9, bold=True, color=MUTED).grid(row=0, column=0, sticky="w")
        self.picture_host = tk.Frame(panel, bg=WHITE)
        self.picture_host.grid(row=1, column=0, sticky="w", pady=(10, 3))
        button(panel, "Choose picture", self.choose_picture, small=True).grid(row=2, column=0, sticky="ew", pady=(0, 15))
        label(panel, "Recipe makes", size=10, bold=True).grid(row=3, column=0, sticky="w")
        ttk.Combobox(panel, textvariable=self.yield_servings, values=(1,2,3,4,5,6,8,10,12,16,20),
                    width=8, font=("Arial", 11)).grid(row=4, column=0, sticky="ew", pady=(5, 3))
        label(panel, "servings", size=9, color=MUTED).grid(row=5, column=0, sticky="w")
        self.total_label = label(panel, "0 kcal total", size=12, bold=True)
        self.total_label.grid(row=6, column=0, sticky="w", pady=(20, 7))
        self.per_serving = label(panel, "0 kcal", size=25, bold=True)
        self.per_serving.grid(row=7, column=0, sticky="w")
        label(panel, "per serving", size=10, color=MUTED).grid(row=8, column=0, sticky="w", pady=(3, 15))
        label(panel, "Amounts use the catalog's approximate portions. Gram conversions are estimates. Include extras such as oils or toppings when available.", size=9, color=MUTED, wraplength=200, justify="left").grid(row=9, column=0, sticky="w")
        scroll.bind_wheel(panel)
        footer = tk.Frame(self, bg=BG, padx=20, pady=14)
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)
        self.status_label = label(footer, "Add at least one ingredient, then save your food.", size=10, color=MUTED, wraplength=570, justify="left")
        self.status_label.grid(row=0, column=0, sticky="w", padx=(0, 12))
        button(footer, "Cancel", self.destroy, small=True).grid(row=0, column=1, padx=6)
        self.save_button = button(footer, "Save food", self.save, primary=True)
        self.save_button.grid(row=0, column=2)
        self.ingredient_name.trace_add("write", lambda *a: self.update_ingredient_preview())
        self.amount.trace_add("write", lambda *a: self.update_ingredient_preview())
        self.unit.trace_add("write", self.convert_unit)
        self.yield_servings.trace_add("write", lambda *a: self.update_totals())
        self.update_picture()
        self.refresh_rows()
        self.update_ingredient_preview()
        self.grab_set()

    def current_food(self): return self.foods_by_name[self.ingredient_name.get()]

    def amount_options(self):
        return (.25,.5,.75,1,1.5,2,3,4,5,6,8,10,20) if self.unit.get()=="servings" else (5,10,15,20,25,30,50,75,100,125,150,175,200,250,300,400,500,750,1000)

    def update_ingredient_preview(self):
        food = self.current_food()
        self.portion_note.configure(text=f"{food.portion} = about {PORTION_GRAMS[food.id]:g} g / {food.calories:g} kcal")
        try:
            ingredient = make_ingredient(food.id, self.amount.get(), self.unit.get())
            self.ingredient_preview.configure(text=f"Selected amount: {number(ingredient.calories)} kcal", fg=GREEN)
        except ValueError as error: self.ingredient_preview.configure(text=str(error), fg=ERROR)

    def convert_unit(self, *args):
        if self._converting: return
        self._converting = True
        try:
            grams = PORTION_GRAMS[self.current_food().id]
            try:
                value = float(self.amount.get())
                if self.unit.get()!=self.last_unit:
                    self.amount.set(f"{(value/grams if self.unit.get()=='servings' else value*grams):.8g}")
            except ValueError: pass
            self.last_unit = self.unit.get()
            self.amount_box.configure(values=self.amount_options())
        finally: self._converting = False
        self.update_ingredient_preview()

    def add_ingredient(self):
        try: make_ingredient(self.current_food().id, self.amount.get(), self.unit.get())
        except ValueError as error: self.status_label.configure(text=str(error), fg=ERROR); return False
        row = dict(food_id=self.current_food().id, amount=self.amount.get(), unit=self.unit.get())
        if self.editing_index is None:
            if len(self.rows)>=50: self.status_label.configure(text="Use at most 50 ingredients.", fg=ERROR); return False
            self.rows.append(row)
        else: self.rows[self.editing_index] = row
        self.editing_index = None
        self.add_button.configure(text="+ Add")
        self.refresh_rows()
        self.status_label.configure(text="Ingredient added. Adjust the recipe's servings or add another ingredient.", fg=GREEN)
        return True

    def edit_ingredient(self):
        selected = self.tree.selection()
        if not selected: return
        index = int(selected[0])
        row = self.rows[index]
        self._converting = True
        try:
            self.ingredient_name.set(INGREDIENT_BY_ID[row["food_id"]].name)
            self.unit.set(row["unit"])
            self.last_unit = row["unit"]
            self.amount.set(str(row["amount"]))
        finally: self._converting = False
        self.editing_index = index
        self.amount_box.configure(values=self.amount_options())
        self.add_button.configure(text="Update")
        self.update_ingredient_preview()

    def remove_ingredient(self):
        selected = self.tree.selection()
        if not selected: return
        self.rows.pop(int(selected[0]))
        self.editing_index = None
        self.add_button.configure(text="+ Add")
        self.refresh_rows()

    def refresh_rows(self):
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self.rows):
            item = make_ingredient(row["food_id"], row["amount"], row["unit"])
            self.tree.insert("", "end", iid=str(index), values=(item.name, f"{item.amount:g} {item.unit}", number(item.calories)))
        self.update_totals()

    def update_totals(self):
        from calorie_tracker import positive_number
        total = sum(make_ingredient(r["food_id"], r["amount"], r["unit"]).calories for r in self.rows)
        self.total_label.configure(text=f"{number(total)} kcal total")
        try: value = total / positive_number(self.yield_servings.get(), "Recipe servings")
        except ValueError: self.per_serving.configure(text="-- kcal"); return
        self.per_serving.configure(text=f"{number(value)} kcal")

    def choose_picture(self): return FoodPicturePicker(self, self.image_id, self.set_picture)
    def set_picture(self, food_id): self.image_id = food_id; self.update_picture()
    def update_picture(self):
        for child in self.picture_host.winfo_children(): child.destroy()
        food_picture(self.picture_host, FOOD_BY_ID[self.image_id], width=175, height=112).pack()

    def save(self):
        if self.editing_index is not None:
            self.status_label.configure(text="Click Update to apply your ingredient edit before saving.", fg=ERROR)
            return False
        try:
            recipe_id = self.service.save(self.profile_id, self.name.get(), self.yield_servings.get(), self.image_id, self.rows, self.recipe_id)
        except (ValueError, CalorieStorageError) as error:
            self.status_label.configure(text=str(error), fg=ERROR)
            return False
        self.destroy()
        self.on_saved(recipe_id)
        return True
