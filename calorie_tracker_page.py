"""Click-to-log foods and daily calorie history. Saving stays in the service."""

from datetime import date
import tkinter as tk
from tkinter import messagebox
from calorie_repository import CalorieStorageError
from calorie_tracker import validate_profile_id
from preset_catalog import FOODS, FOOD_CATEGORIES, MEALS
from illustrations import food_picture
from recipe_models import Recipe
from recipe_service import RecipeService
from recipe_builder import RecipeBuilder
from ui_theme import (BG,WHITE,GREEN,MUTED,ERROR,MINT,label,button,card,combo,
                      entry,StatCard,DateControl,Catalog,ScrollFrame,data_table,number)


class CalorieTrackerPage(tk.Frame):
    def __init__(self,parent,service,profile_id,on_back=None,on_change=None):
        super().__init__(parent,bg=BG)
        self.service=service;self.profile_id=validate_profile_id(profile_id);self.on_change=on_change
        self.active_day=date.today();self.loaded=False;self.current_summary=None;self.selected_food=FOODS[0]
        self.recipe_service=RecipeService(service.repository);self.recipes=[]
        self.servings=tk.StringVar(self,"1");self.meal=tk.StringVar(self,"Snack")
        self.search=tk.StringVar(self);self.category=tk.StringVar(self,"All foods");self.status_var=tk.StringVar(self)
        self.columnconfigure(0,weight=1);self.rowconfigure(2,weight=1)
        header=tk.Frame(self,bg=BG);header.grid(row=0,column=0,sticky="ew",pady=(0,15))
        title=tk.Frame(header,bg=BG);title.pack(side="left")
        label(title,"Calorie tracker",size=25,bold=True).pack(anchor="w")
        label(title,"A few clicks to log your next meal.",color=MUTED).pack(anchor="w",pady=(3,0))
        if on_back:button(title,"< Home",on_back,small=True).pack(anchor="w")
        self.dates=DateControl(header,self._change_date);self.dates.pack(side="right",anchor="n",pady=5)
        self.day_var=self.dates.variable
        summary=tk.Frame(self,bg=BG);summary.grid(row=1,column=0,sticky="ew",pady=(0,17))
        self.stats=[]
        for i,(name,sub) in enumerate((("Food consumed","kcal logged for this day"),("Exercise burned","estimated / manually logged kcal"),("Net calories","food minus exercise; excludes resting needs"))):
            summary.columnconfigure(i,weight=1,uniform="stat")
            stat=StatCard(summary,name,sub,dark=i==2);stat.grid(row=0,column=i,sticky="nsew",padx=(0,12 if i<2 else 0));self.stats.append(stat)
        self.summary_vars=[s.value for s in self.stats]
        body=tk.Frame(self,bg=BG);body.grid(row=2,column=0,sticky="nsew")
        body.columnconfigure(0,weight=1);body.columnconfigure(1,minsize=270);body.rowconfigure(1,weight=1)
        tabs=tk.Frame(body,bg=BG);tabs.grid(row=0,column=0,sticky="ew",padx=(0,16),pady=(0,10))
        self.food_tab=button(tabs,"Food library",lambda:self.show_tab("foods"),small=True);self.food_tab.pack(side="left")
        self.log_tab=button(tabs,"Daily log",lambda:self.show_tab("log"),small=True);self.log_tab.pack(side="left",padx=4)
        button(tabs,"Manual",self.open_custom,small=True).pack(side="right")
        button(tabs,"+ Create food",self.open_recipe_builder,small=True,primary=True).pack(side="right",padx=(4,5))
        self.library=tk.Frame(body,bg=BG);self.library.columnconfigure(0,weight=1);self.library.rowconfigure(1,weight=1)
        filters=tk.Frame(self.library,bg=BG);filters.grid(row=0,column=0,sticky="ew",pady=(0,10))
        label(filters,"Find food",size=10,color=MUTED).pack(side="left",padx=(0,8))
        entry(filters,self.search,width=14).pack(side="left",fill="x",expand=True,padx=(0,8))
        combo(filters,self.category,(*FOOD_CATEGORIES,"My foods"),width=13).pack(side="right")
        self.catalog=Catalog(self.library,food_picture,self.select_food,self.quick_add,
            caption=lambda f:f"{f.portion}\n{f.calories:g} kcal / serving")
        self.catalog.grid(row=1,column=0,sticky="nsew")
        self.count_label=label(self.library,"",size=9,color=MUTED);self.count_label.grid(row=2,column=0,sticky="w",pady=(6,0))
        self.log_frame=tk.Frame(body,bg=BG);self.log_frame.columnconfigure(0,weight=1);self.log_frame.rowconfigure(1,weight=1)
        self.log_title=label(self.log_frame,"Your daily log",size=15,bold=True);self.log_title.grid(row=0,column=0,sticky="w",pady=(5,12))
        frame,self.tree=data_table(self.log_frame,(("type","Type",75),("name","Food or exercise",210),("category","Meal / category",110),("kcal","kcal",75)))
        frame.grid(row=1,column=0,sticky="nsew")
        self.empty_label=label(self.log_frame,"",color=MUTED,wraplength=450,justify="left");self.empty_label.grid(row=2,column=0,sticky="w",pady=9)
        controls=tk.Frame(self.log_frame,bg=BG);controls.grid(row=3,column=0,sticky="ew")
        self.delete_button=button(controls,"Delete selected",self._delete_selected,small=True);self.delete_button.pack(side="left")
        self.delete_button.configure(state="disabled");button(controls,"Refresh",self.refresh,small=True).pack(side="right")
        self.tree.bind("<<TreeviewSelect>>",self._selection_changed)
        panel_shell=card(body,padding=10);panel_shell.grid(row=0,column=1,rowspan=2,sticky="nsew")
        panel_shell.configure(width=270);panel_shell.grid_propagate(False)
        panel_shell.columnconfigure(0,weight=1);panel_shell.rowconfigure(0,weight=1)
        self.panel_scroll=ScrollFrame(panel_shell,bg=WHITE);self.panel_scroll.grid(row=0,column=0,sticky="nsew")
        panel=self.panel_scroll.content;panel.configure(padx=6,pady=5);panel.columnconfigure(0,weight=1)
        label(panel,"QUICK ADD",size=9,bold=True,color=MUTED).grid(row=0,column=0,sticky="w")
        selected=tk.Frame(panel,bg=WHITE);selected.grid(row=1,column=0,sticky="ew",pady=(6,8))
        self.picture_host=tk.Frame(selected,bg=WHITE);self.picture_host.pack(side="left",padx=(0,9))
        words=tk.Frame(selected,bg=WHITE);words.pack(side="left",fill="x",expand=True)
        self.food_title=label(words,"",size=15,bold=True,wraplength=125,justify="left");self.food_title.pack(anchor="w")
        self.portion_label=label(words,"",size=9,color=MUTED,wraplength=125,justify="left");self.portion_label.pack(anchor="w",pady=(5,0))
        label(panel,"Servings",size=10,bold=True).grid(row=2,column=0,sticky="w")
        combo(panel,self.servings,("0.5","1","1.5","2","2.5","3","4"),width=8).grid(row=3,column=0,sticky="ew",pady=(5,8))
        label(panel,"Add to meal",size=10,bold=True).grid(row=4,column=0,sticky="w")
        combo(panel,self.meal,MEALS,width=13).grid(row=5,column=0,sticky="ew",pady=(5,10))
        label(panel,"Card + Add logs one serving. Change portions here.",size=9,color=MUTED,wraplength=215,justify="left").grid(row=6,column=0,sticky="nw",pady=(5,8))
        self.recipe_tools=tk.Frame(panel,bg=WHITE)
        button(self.recipe_tools,"Edit food",lambda:self.open_recipe_builder(self.selected_food),small=True).pack(side="left")
        button(self.recipe_tools,"Delete food",self.delete_recipe,small=True).pack(side="left",padx=3)
        self.panel_scroll.bind_wheel(panel)
        actions=tk.Frame(panel_shell,bg=WHITE,padx=6,pady=5);actions.grid(row=1,column=0,sticky="ew");actions.columnconfigure(0,weight=1)
        self.total_label=label(actions,"",size=24,bold=True);self.total_label.grid(row=0,column=0,sticky="w",pady=(4,7))
        self.add_food_button=button(actions,"+ Add food",self.add_selected,primary=True);self.add_food_button.grid(row=1,column=0,sticky="ew")
        label(actions,"Approximate kcal. Brands and preparation vary.",size=9,color=MUTED,wraplength=225,justify="left").grid(row=2,column=0,sticky="w",pady=(9,0))
        self.status_label=label(self,"",size=10,textvariable=self.status_var,wraplength=850,justify="left");self.status_label.grid(row=3,column=0,sticky="ew",pady=(10,0))
        self.search.trace_add("write",lambda *a:self.filter_foods());self.category.trace_add("write",lambda *a:self.filter_foods())
        self.servings.trace_add("write",lambda *a:self.update_total())
        self.filter_foods();self.select_food(self.selected_food);self.show_tab("foods");self.refresh()

    def status(self,text,error=False):
        self.status_var.set(text);self.status_label.configure(fg=ERROR if error else GREEN)

    def _change_date(self,selected):
        if isinstance(selected,Exception):self.status(str(selected),True);return
        self.active_day=selected;self.refresh()

    def show_tab(self,name):
        self.library.grid_remove();self.log_frame.grid_remove()
        (self.library if name=="foods" else self.log_frame).grid(row=1,column=0,sticky="nsew",padx=(0,16))
        self.food_tab.configure(bg=MINT if name=="foods" else WHITE);self.log_tab.configure(bg=MINT if name=="log" else WHITE)

    def filter_foods(self):
        query=self.search.get().strip().casefold();category=self.category.get()
        foods=[f for f in (*FOODS,*self.recipes) if (category=="All foods" or f.category==category) and (query in f.name.casefold() or query in f.portion.casefold())]
        self.catalog.set_items(foods);self.catalog.highlight(self.selected_food.id)
        self.count_label.configure(text=f"{len(foods)} {'food' if len(foods)==1 else 'foods'} | + Add logs one serving")

    def select_food(self,food):
        self.selected_food=food;self.food_title.configure(text=food.name);self.portion_label.configure(text=food.portion)
        if isinstance(food,Recipe):self.recipe_tools.grid(row=7,column=0,sticky="ew",pady=5)
        else:self.recipe_tools.grid_remove()
        for child in self.picture_host.winfo_children():child.destroy()
        food_picture(self.picture_host,food,width=64,height=50).pack();self.catalog.highlight(food.id);self.update_total()

    def update_total(self):
        try:total=self.selected_food.calories*float(self.servings.get())
        except ValueError:return
        self.total_label.configure(text=f"{number(total)} kcal")

    def _check_day(self):
        if not self.loaded:raise ValueError("Refresh the day before logging entries.")
        self.dates.check(self.active_day)

    def quick_add(self,food):return self._log_food(food,1)
    def add_selected(self):return self._log_food(self.selected_food,self.servings.get())

    def _log_food(self,food,servings):
        try:
            self._check_day()
            if isinstance(food,Recipe):self.service.log_recipe(self.profile_id,self.active_day,food.recipe_id,servings,self.meal.get())
            else:self.service.log_preset_food(self.profile_id,self.active_day,food.id,servings,self.meal.get())
        except (ValueError,CalorieStorageError) as error:self.status(str(error),True);return False
        self._after_change(f"Added {food.name} to {self.meal.get().lower()} for {self.active_day.isoformat()}.");return True

    def _after_change(self,message):
        if self.refresh():
            self.status(message)
            if self.on_change:self.on_change(dict(self.current_summary))
        else:self.status("Saved, but reload failed. Refresh before logging another entry.",True)

    def refresh(self):
        try:
            tracker=self.service.get_tracker(self.profile_id,self.active_day)
            self.recipes=self.recipe_service.get_recipes(self.profile_id)
        except (ValueError,CalorieStorageError) as error:
            self.loaded=False;self.current_summary=None
            for stat in self.stats:stat.value.set("--")
            self.tree.delete(*self.tree.get_children());self.empty_label.configure(text="Daily data is unavailable. Use Refresh to retry.")
            self.add_food_button.configure(state="disabled");self.catalog.set_enabled(False);self.delete_button.configure(state="disabled")
            self.status(str(error),True);return False
        self.loaded=True;self.current_summary=tracker.to_dict();self.add_food_button.configure(state="normal");self.catalog.set_enabled(True)
        if isinstance(self.selected_food,Recipe):
            selected=next((r for r in self.recipes if r.recipe_id==self.selected_food.recipe_id),FOODS[0])
            self.select_food(selected)
        self.filter_foods()
        for stat,value in zip(self.stats,(tracker.caloriesConsumed,tracker.caloriesBurned,tracker.calculateNetCalories())):stat.value.set(number(value))
        self.tree.delete(*self.tree.get_children())
        for item in reversed(tracker.entries):
            self.tree.insert("","end",iid=str(item.entry_id),values=("Food" if item.entry_type=="food" else "Exercise",item.description,item.category,number(item.calories)))
        self.log_title.configure(text=f"Your log | {self.active_day.isoformat()}")
        self.empty_label.configure(text=f"{len(tracker.entries)} entries. Workout logs are included automatically." if tracker.entries else "Nothing logged for this day yet. Choose a food in the library to get started.")
        self.delete_button.configure(state="disabled");self.status("Food library ready. Choose a preset to log without typing.");return True

    def _selection_changed(self,event=None):
        self.delete_button.configure(state="normal" if self.loaded and self.tree.selection() else "disabled")

    def _delete_selected(self):
        selected=self.tree.selection()
        if not selected:return
        try:self._check_day()
        except ValueError as error:self.status(str(error),True);return
        row=self.tree.item(selected[0],"values");text=f'Delete "{row[1]}"?'
        if row[2]=="Workout":text+=" Its linked workout record will also be removed."
        if not messagebox.askyesno("Delete entry",text,parent=self):return
        try:
            if not self.service.delete_entry(self.profile_id,self.active_day,int(selected[0])):raise ValueError("This entry was already removed. Refresh the log.")
        except (ValueError,CalorieStorageError) as error:self.status(str(error),True);return
        self._after_change("Entry deleted. Your totals are up to date.")

    def open_recipe_builder(self,recipe=None):
        return RecipeBuilder(self,self.recipe_service,self.profile_id,self.recipe_saved,recipe)

    def recipe_saved(self,recipe_id):
        if not self.refresh():return
        self.servings.set("1")
        self.search.set("");self.category.set("My foods");self.show_tab("foods")
        saved=next((r for r in self.recipes if r.recipe_id==recipe_id),None)
        if saved:self.select_food(saved)
        self.status("Food saved to My foods. Choose servings and a meal, then Add food.")

    def delete_recipe(self):
        if not isinstance(self.selected_food,Recipe):return
        if not messagebox.askyesno("Delete custom food","Remove this food from your library? Past calorie logs will stay unchanged.",parent=self):return
        try:self.recipe_service.delete(self.profile_id,self.selected_food.recipe_id)
        except (ValueError,CalorieStorageError) as error:self.status(str(error),True);return
        self.select_food(FOODS[0]);self.refresh();self.status("Custom food removed. Past logs are unchanged.")

    def open_custom(self):
        dialog=tk.Toplevel(self);dialog.title("Thrive | Custom calorie entry");dialog.configure(bg=BG)
        dialog.geometry("460x440");dialog.transient(self.winfo_toplevel());dialog.grab_set()
        panel=card(dialog,padding=22);panel.pack(fill="both",expand=True,padx=18,pady=18)
        kind=tk.StringVar(panel,"Food");name=tk.StringVar(panel);kcal=tk.StringVar(panel)
        label(panel,"Log something custom",size=18,bold=True).pack(anchor="w",pady=(0,14))
        combo(panel,kind,("Food","Exercise"),width=20).pack(fill="x",pady=4)
        label(panel,"Name",size=10,bold=True).pack(anchor="w",pady=(12,4));entry(panel,name).pack(fill="x")
        label(panel,"Calories (kcal)",size=10,bold=True).pack(anchor="w",pady=(12,4));entry(panel,kcal).pack(fill="x")
        result=label(panel,"",size=10,color=ERROR,wraplength=350,justify="left");result.pack(anchor="w",pady=10)
        def save():
            try:
                self._check_day()
                if kind.get()=="Food":self.service.log_food(self.profile_id,self.active_day,name.get(),kcal.get(),self.meal.get())
                else:self.service.log_burned(self.profile_id,self.active_day,name.get(),kcal.get())
            except (ValueError,CalorieStorageError) as error:result.configure(text=str(error));return
            dialog.destroy();self._after_change("Custom entry saved.")
        button(panel,"Save entry",save,primary=True).pack(fill="x")


def create_calorie_tracker_page(window,service,profile_id,on_back=None,on_change=None):
    return CalorieTrackerPage(window,service,profile_id,on_back,on_change)


if __name__=="__main__":
    from app_shell import launch_app
    launch_app("calories")
