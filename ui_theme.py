"""Shared Thrive colors and small reusable Tkinter widgets."""

from datetime import date, timedelta
import tkinter as tk
from tkinter import ttk
from calorie_tracker import normalize_date

GREEN = "#10261d"
GREEN_HOVER = "#214c38"
PRIMARY = "#1d7a4a"          # main action buttons (Save, Add, Log)
PRIMARY_HOVER = "#145c36"
BUTTON_BORDER = "#b4c7ba"
MINT = "#e5f0e8"
MINT_DARK = "#5b8d70"
BG = "#f5f7f5"
WHITE = "#ffffff"
TEXT = "#223b2e"
MUTED = "#687a6f"
BORDER = "#dce5de"
ERROR = "#a63e39"
FONT = "Arial"


def configure_styles(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure("TCombobox", padding=6, fieldbackground=WHITE,
                    background=WHITE, foreground=TEXT, arrowcolor=GREEN,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
    style.map("TCombobox", fieldbackground=[("readonly", WHITE)],
              foreground=[("readonly", TEXT)], selectbackground=[("readonly", MINT)],
              selectforeground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.font", (FONT, 11))
    style.configure("Thrive.Treeview", font=(FONT, 10), rowheight=34,
                    background=WHITE, fieldbackground=WHITE, foreground=TEXT,
                    bordercolor=BORDER, borderwidth=0)
    style.configure("Thrive.Treeview.Heading", font=(FONT, 10, "bold"),
                    background=MINT, foreground=GREEN, padding=8, relief="flat")
    style.map("Thrive.Treeview", background=[("selected", GREEN)], foreground=[("selected", WHITE)])
    style.configure("Vertical.TScrollbar", background=BORDER, troughcolor=BG,
                    borderwidth=0, arrowcolor=MUTED)


def label(parent, text="", size=11, bold=False, color=TEXT, bg=None, **kwargs):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    fg=color, bg=bg or parent.cget("bg"), anchor="w", **kwargs)


class ThriveButton(tk.Label):
    """A button drawn as a Label so its colors show on macOS, where tk.Button ignores them."""

    def __init__(self, parent, text, command, bg, fg, hover_bg=None, hover_fg=None,
                 font=None, padx=12, pady=8, border=None, **kwargs):
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font or (FONT, 11, "bold"),
                         padx=padx, pady=pady, cursor="hand2", takefocus=True,
                         highlightthickness=1 if border else 0, highlightbackground=border or bg,
                         highlightcolor=PRIMARY, **kwargs)
        self.command, self.hover_bg, self.hover_fg = command, hover_bg, hover_fg
        self._bg, self._fg, self._disabled = bg, fg, False
        self._off_bg, self._off_fg = "#e4e9e5", "#8a968e"
        self.bind("<Enter>", lambda e: self._paint(hover=True))
        self.bind("<Leave>", lambda e: self._paint())
        self.bind("<Button-1>", lambda e: self.invoke())
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())

    def _paint(self, hover=False):
        if self._disabled:
            super().configure(bg=self._off_bg, fg=self._off_fg, cursor="arrow")
        elif hover and self.hover_bg:
            super().configure(bg=self.hover_bg, fg=self.hover_fg or self._fg, cursor="hand2")
        else:
            super().configure(bg=self._bg, fg=self._fg, cursor="hand2")

    def configure(self, cnf=None, **kwargs):
        if cnf: kwargs.update(cnf)
        if "state" in kwargs: self._disabled = kwargs.pop("state") == "disabled"
        if "bg" in kwargs: self._bg = kwargs.pop("bg")
        if "background" in kwargs: self._bg = kwargs.pop("background")
        if "fg" in kwargs: self._fg = kwargs.pop("fg")
        if "foreground" in kwargs: self._fg = kwargs.pop("foreground")
        kwargs.pop("activebackground", None); kwargs.pop("activeforeground", None)
        if kwargs: super().configure(**kwargs)
        self._paint()

    config = configure

    def cget(self, key):
        return ("disabled" if self._disabled else "normal") if key == "state" else super().cget(key)

    def invoke(self):
        if not self._disabled and self.command:
            self.command()
        return "break"


def button(parent, text, command, primary=False, small=False, **kwargs):
    if primary:
        colors = dict(bg=PRIMARY, fg=WHITE, hover_bg=PRIMARY_HOVER)
    else:
        colors = dict(bg=WHITE, fg=GREEN, hover_bg=MINT, border=BUTTON_BORDER)
    return ThriveButton(parent, text, command, font=(FONT, 10 if small else 11, "bold"),
                        padx=12, pady=7 if small else 10, **colors, **kwargs)


def card(parent, padding=16, bg=WHITE):
    return tk.Frame(parent, bg=bg, highlightbackground=BORDER,
                    highlightthickness=1, padx=padding, pady=padding)


def entry(parent, variable, **kwargs):
    return tk.Entry(parent, textvariable=variable, font=(FONT, 11),
        bg=WHITE, fg=TEXT, insertbackground=GREEN, relief="flat",
        highlightbackground=BORDER, highlightcolor=MINT_DARK,
        highlightthickness=1, bd=6, **kwargs)


def combo(parent, variable, values, width=10, **kwargs):
    return ttk.Combobox(parent, textvariable=variable, values=values,
                         state="readonly", font=(FONT, 11), width=width, **kwargs)


class StatCard(tk.Frame):
    def __init__(self, parent, title, subtitle="", dark=False):
        super().__init__(parent, bg=GREEN if dark else WHITE, padx=17, pady=13,
                         highlightthickness=0 if dark else 1, highlightbackground=BORDER)
        bg=self.cget("bg")
        label(self, title, size=10, color="#cadccf" if dark else MUTED, bg=bg).pack(anchor="w")
        self.value=tk.StringVar(self,"0")
        label(self, size=26, bold=True, color=WHITE if dark else GREEN,
              textvariable=self.value, bg=bg).pack(anchor="w", pady=(4,0))
        note=label(self, subtitle, size=9, color="#cadccf" if dark else MUTED, bg=bg, justify="left")
        note.pack(anchor="w")
        self.bind("<Configure>", lambda e: note.configure(wraplength=max(110,e.width-36)))


class DateControl(tk.Frame):
    def __init__(self, parent, on_change):
        super().__init__(parent, bg=parent.cget("bg"))
        self.day=date.today()
        self.variable=tk.StringVar(self,self.day.isoformat())
        self.on_change=on_change
        button(self,"<",lambda:self.move(-1),small=True).pack(side="left",padx=(0,3))
        box=entry(self,self.variable,width=11)
        box.pack(side="left")
        box.bind("<Return>",lambda e:self.apply())
        button(self,">",lambda:self.move(1),small=True).pack(side="left",padx=3)
        button(self,"View",self.apply,small=True).pack(side="left",padx=3)
        button(self,"Today",self.today,small=True).pack(side="left")

    def apply(self):
        try:
            selected=normalize_date(self.variable.get().strip())
            self.on_change(selected)
        except ValueError as error:
            self.on_change(error)
            return
        self.day=selected
        self.variable.set(selected.isoformat())

    def move(self,offset):
        try:self.variable.set((self.day+timedelta(days=offset)).isoformat())
        except OverflowError:
            self.on_change(ValueError("That date is outside the supported range."));return
        self.apply()

    def today(self):
        self.variable.set(date.today().isoformat());self.apply()

    def check(self,active_day):
        if normalize_date(self.variable.get().strip()) != active_day:
            raise ValueError("Click View to apply the new date before logging an entry.")


class ScrollFrame(tk.Frame):
    def __init__(self,parent,bg=BG):
        super().__init__(parent,bg=bg)
        self.columnconfigure(0,weight=1);self.rowconfigure(0,weight=1)
        self.canvas=tk.Canvas(self,bg=bg,highlightthickness=0,bd=0)
        self.canvas.grid(row=0,column=0,sticky="nsew")
        bar=ttk.Scrollbar(self,orient="vertical",command=self.canvas.yview)
        bar.grid(row=0,column=1,sticky="ns",padx=(5,0))
        self.canvas.configure(yscrollcommand=bar.set)
        self.content=tk.Frame(self.canvas,bg=bg)
        self.window_id=self.canvas.create_window(0,0,anchor="nw",window=self.content)
        self.content.bind("<Configure>",lambda e:self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",lambda e:self.canvas.itemconfigure(self.window_id,width=e.width))
        self.bind_wheel(self.canvas)

    def bind_wheel(self,widget):
        def wheel(event):
            if getattr(event,"num",0)==4:amount=-1
            elif getattr(event,"num",0)==5:amount=1
            else:amount=-int(event.delta/120) if abs(event.delta)>=120 else (-1 if event.delta>0 else 1)
            self.canvas.yview_scroll(amount,"units")
            return "break"
        widget.bind("<MouseWheel>",wheel)
        widget.bind("<Button-4>",wheel);widget.bind("<Button-5>",wheel)
        for child in widget.winfo_children():self.bind_wheel(child)


class Catalog(ScrollFrame):
    """A scrollable card grid that adds columns as its viewport gets wider."""
    def __init__(self,parent,draw_picture,on_select,on_add=None,caption=None):
        super().__init__(parent)
        self.draw_picture=draw_picture;self.on_select=on_select;self.on_add=on_add
        self.caption=caption;self.items=[];self.tiles=[];self.add_buttons=[]
        self.selected=None;self.columns=0;self.enabled=True
        self.content.bind("<Configure>",self._layout,add="+")

    def set_items(self,items):
        for child in self.content.winfo_children():child.destroy()
        self.items=list(items);self.tiles=[];self.add_buttons=[]
        if not self.items:
            label(self.content,"No matches. Try another category or search.",color=MUTED,
                  wraplength=360).pack(anchor="w",padx=12,pady=30)
        for item in self.items:
            tile=card(self.content,padding=12)
            self.draw_picture(tile,item,width=175,height=112).pack(anchor="center")
            label(tile,item.name,size=11,bold=True,wraplength=175,justify="left").pack(anchor="w",pady=(5,3))
            text=self.caption(item) if self.caption else item.category
            detail=label(tile,text,size=9,color=MUTED,wraplength=175,justify="left")
            detail.pack(anchor="w",pady=(0,7))
            if self.on_add:
                add=button(tile,"+ Add",lambda i=item:self.on_add(i),small=True)
                add.pack(fill="x");self.add_buttons.append(add)
                if not self.enabled:add.configure(state="disabled")
            else:
                button(tile,"Select",lambda i=item:self.on_select(i),small=True).pack(fill="x")
            def bind_select(widget,record=item):
                if not isinstance(widget,ThriveButton):
                    widget.bind("<Button-1>",lambda e,i=record:self.on_select(i))
                    widget.configure(cursor="hand2")
                for child in widget.winfo_children():bind_select(child,record)
            bind_select(tile)
            self.bind_wheel(tile)
            self.tiles.append((item,tile,detail))
        self.columns=0;self._layout()
        self.canvas.yview_moveto(0)

    def _layout(self,event=None):
        width=max(self.canvas.winfo_width(),1)
        columns=max(1,min(6,width//220))
        if columns==self.columns:return
        for n in range(6):self.content.columnconfigure(n,weight=0,minsize=0,uniform="")
        for n in range(columns):self.content.columnconfigure(n,weight=1,uniform="catalog")
        for n,(_,tile,_) in enumerate(self.tiles):
            tile.grid(row=n//columns,column=n%columns,sticky="nsew",padx=(0,10),pady=(0,10))
        self.columns=columns
        self.highlight(self.selected)

    def highlight(self,selected):
        self.selected=selected
        for item,tile,_ in self.tiles:
            tile.configure(highlightbackground=MINT_DARK if item.id==selected else BORDER,
                           highlightthickness=2 if item.id==selected else 1)

    def set_enabled(self,enabled):
        self.enabled=enabled
        for b in self.add_buttons:b.configure(state="normal" if enabled else "disabled")

    def update_captions(self):
        if self.caption:
            for item,_,detail in self.tiles:detail.configure(text=self.caption(item))


def data_table(parent,columns):
    frame=tk.Frame(parent,bg=WHITE)
    frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
    tree=ttk.Treeview(frame,columns=tuple(c[0] for c in columns),show="headings",
                      selectmode="browse",style="Thrive.Treeview",height=6)
    for name,title,width in columns:
        tree.heading(name,text=title);tree.column(name,width=width,minwidth=45,anchor="e" if name in ("kcal","load","sets","reps","minutes") else "w")
    tree.grid(row=0,column=0,sticky="nsew")
    bar=ttk.Scrollbar(frame,orient="vertical",command=tree.yview);bar.grid(row=0,column=1,sticky="ns")
    hbar=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview);hbar.grid(row=1,column=0,sticky="ew")
    tree.configure(yscrollcommand=bar.set,xscrollcommand=hbar.set)
    return frame,tree


def number(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")