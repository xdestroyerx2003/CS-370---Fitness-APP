"""Load the original bundled artwork. Tkinter PNG support is all the app needs."""

from pathlib import Path
import tkinter as tk

ASSETS = Path(__file__).resolve().parent / "assets"
SIZES = (("large",160,112),("medium",96,67),("small",64,45))
EXERCISE_ALIASES = dict(bench=101, press=102, curl=103, row=105, pulldown=106,
    raise_=108, squat=109, legpress=110, deadlift=111, lunge=112, bridge=114,
    pushup=115, situp=116, plank=117, jacks=118, run=120, stretch=123, yoga=124)
FOOD_ALIASES = dict(fish="salmon",brown_rice="brown_rice",nuts="almonds",
    carrot="carrots",jar="pb")


def picture(parent, kind, width=100, height=80, exercise=False, bg=None):
    if exercise:
        item_id = EXERCISE_ALIASES.get(kind,108 if kind=="raise" else kind)
        name = f"exercise_{item_id}"
    else:
        name = "food_" + FOOD_ALIASES.get(kind, kind)
    size, _, _ = next((s for s in SIZES if s[1]<=width and s[2]<=height),SIZES[-1])
    root = parent.winfo_toplevel()._root()
    if not hasattr(root,"_thrive_art_cache"):
        root._thrive_art_cache={}
        def release(event):
            if event.widget is root:root._thrive_art_cache.clear()
        root.bind("<Destroy>",release,add="+")
    cache = root._thrive_art_cache
    key=(size,name)
    if key not in cache:
        # Keeping the PhotoImage reference prevents Tkinter discarding the image.
        cache[key] = tk.PhotoImage(master=root,file=str(ASSETS/size/(name+".png")))
    canvas=tk.Canvas(parent,width=width,height=height,bg=bg or parent.cget("bg"),highlightthickness=0,bd=0)
    canvas.create_image(width/2,height/2,image=cache[key],anchor="center")
    return canvas


def food_picture(parent,item,**kwargs):
    return picture(parent,getattr(item,"image_id",item.id),**kwargs)


def exercise_picture(parent,item,**kwargs):
    return picture(parent,item.id,exercise=True,**kwargs)
