"""Friends: browse people, add or remove friends and view their profiles (all stored locally)."""

import tkinter as tk
from avatars import AvatarView
from calorie_repository import CalorieStorageError
from ui_theme import (BG, WHITE, GREEN, GREEN_HOVER, MINT, MINT_DARK, MUTED, ERROR,
                      label, button, card, entry, ScrollFrame)


class FriendsPage(tk.Frame):
    def __init__(self, parent, social_service, profile_id, on_change=None):
        super().__init__(parent, bg=BG)
        self.social, self.profile_id, self.on_change = social_service, profile_id, on_change
        self.tab = "friends"
        self.open_profile_id = None
        self.search = tk.StringVar(self)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        label(self, "Friends", size=26, bold=True).grid(row=0, column=0, sticky="w")
        label(self, "Add people to your friend list and view their profiles. Everything stays on this device.",
              size=10, color=MUTED).grid(row=1, column=0, sticky="w", pady=(2, 14))

        self.toolbar = tk.Frame(self, bg=BG)
        self.toolbar.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self.tab_buttons = {}
        for key in ("friends", "find"):
            b = tk.Button(self.toolbar, command=lambda k=key: self.show_tab(k), font=("Arial", 11, "bold"),
                          padx=14, pady=8, relief="flat", bd=0, highlightthickness=0, cursor="hand2")
            b.pack(side="left", padx=(0, 8))
            self.tab_buttons[key] = b
        box = entry(self.toolbar, self.search, width=24)
        box.pack(side="right")
        label(self.toolbar, "Search", size=10, color=MUTED).pack(side="right", padx=(0, 8))
        self.search.trace_add("write", lambda *a: self.render_list())

        self.list_view = ScrollFrame(self)
        self.list_view.grid(row=3, column=0, sticky="nsew")
        self.list_view.content.columnconfigure(0, weight=1)
        self.detail = tk.Frame(self, bg=BG)
        self.notice = label(self, "", size=10, color=MUTED)
        self.notice.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.refresh()

    # --- shared helpers -----------------------------------------------------------
    def say(self, text, error=False):
        self.notice.configure(text=text, fg=ERROR if error else MINT_DARK)

    def changed(self):
        if self.on_change:
            self.on_change()

    def toggle_friend(self, person, is_friend):
        try:
            if is_friend:
                self.social.remove_friend(self.profile_id, person.profile_id)
                self.say(f"Removed {person.username} from your friends.")
            else:
                self.social.add_friend(self.profile_id, person.profile_id)
                self.say(f"Added {person.username} to your friends.")
        except (ValueError, CalorieStorageError) as error:
            self.say(str(error), error=True)
            return
        self.changed()
        self.refresh(keep_notice=True)

    def refresh(self, keep_notice=False):
        if not keep_notice:
            self.say("")
        if self.open_profile_id is not None:
            self.show_profile(self.open_profile_id)
        else:
            self.render_list()

    # --- list view ----------------------------------------------------------------
    def show_tab(self, key):
        self.tab = key
        self.search.set("")
        self.close_profile()
        self.render_list()

    def render_list(self):
        host = self.list_view.content
        for child in host.winfo_children():
            child.destroy()
        try:
            friends = self.social.friends(self.profile_id)
            others = self.social.people_to_add(self.profile_id)
            shown = self.social.friends(self.profile_id, self.search.get()) if self.tab == "friends" \
                else self.social.people_to_add(self.profile_id, self.search.get())
        except (ValueError, CalorieStorageError) as error:
            label(host, str(error), color=ERROR).grid(row=0, column=0, sticky="w", pady=20)
            return
        counts = {"friends": len(friends), "find": len(others)}
        for key, b in self.tab_buttons.items():
            text = "My friends" if key == "friends" else "Find people"
            active = key == self.tab
            b.configure(text=f"{text} ({counts[key]})", bg=MINT if active else WHITE, fg=GREEN,
                        activebackground=MINT, activeforeground=GREEN)
        if not shown:
            if self.search.get().strip():
                message = "No one matches that search."
            elif self.tab == "friends":
                message = "No friends yet. Open Find people to add some."
            else:
                message = "You have added everyone. Nice."
            label(host, message, size=12, color=MUTED).grid(row=0, column=0, sticky="w", pady=24, padx=4)
            if self.tab == "friends" and not self.search.get().strip():
                button(host, "Find people", lambda: self.show_tab("find"), small=True).grid(row=1, column=0, sticky="w", padx=4)
        for row, person in enumerate(shown):
            self.person_row(host, row, person, is_friend=self.tab == "friends")
        self.list_view.bind_wheel(host)
        self.list_view.canvas.yview_moveto(0)

    def person_row(self, host, row, person, is_friend):
        tile = card(host, padding=12)
        tile.grid(row=row, column=0, sticky="ew", pady=(0, 9))
        tile.columnconfigure(1, weight=1)
        avatar = AvatarView(tile, self.social, size=52)
        avatar.grid(row=0, column=0, rowspan=2, padx=(0, 14))
        avatar.show(person)
        name = tk.Frame(tile, bg=WHITE)
        name.grid(row=0, column=1, sticky="w")
        label(name, person.username, size=13, bold=True).pack(side="left")
        if person.is_sample:
            label(name, "SAMPLE", size=8, bold=True, color=MINT_DARK).pack(side="left", padx=(8, 0), pady=(3, 0))
        first_line = person.bio.split("\n")[0] if person.bio else "No bio yet."
        label(tile, first_line if len(first_line) <= 90 else first_line[:87] + "...", size=10, color=MUTED,
              wraplength=520, justify="left").grid(row=1, column=1, sticky="w")
        buttons = tk.Frame(tile, bg=WHITE)
        buttons.grid(row=0, column=2, rowspan=2, padx=(12, 0))
        button(buttons, "View", lambda p=person: self.show_profile(p.profile_id), small=True).pack(side="left", padx=(0, 6))
        button(buttons, "Remove" if is_friend else "+ Add", lambda p=person, f=is_friend: self.toggle_friend(p, f),
               primary=not is_friend, small=True).pack(side="left")

    # --- profile view -------------------------------------------------------------
    def close_profile(self):
        self.open_profile_id = None
        self.detail.grid_remove()
        self.toolbar.grid()
        self.list_view.grid()

    def show_profile(self, person_id):
        try:
            person = self.social.get_profile(person_id)
            is_friend = self.social.is_friend(self.profile_id, person_id)
        except (ValueError, CalorieStorageError) as error:
            self.close_profile()
            self.render_list()
            self.say(str(error), error=True)
            return
        self.open_profile_id = person_id
        self.toolbar.grid_remove()
        self.list_view.grid_remove()
        for child in self.detail.winfo_children():
            child.destroy()
        self.detail.grid(row=3, column=0, sticky="nsew")
        self.detail.columnconfigure(0, weight=1)
        button(self.detail, "< Back", lambda: (self.close_profile(), self.render_list()), small=True).grid(row=0, column=0, sticky="w", pady=(0, 12))
        tile = card(self.detail, padding=24)
        tile.grid(row=1, column=0, sticky="ew")
        tile.columnconfigure(1, weight=1)
        avatar = AvatarView(tile, self.social, size=128)
        avatar.grid(row=0, column=0, rowspan=4, sticky="n", padx=(0, 26))
        avatar.show(person)
        label(tile, person.username, size=24, bold=True).grid(row=0, column=1, sticky="w")
        if person.is_sample:
            label(tile, "SAMPLE PROFILE", size=8, bold=True, color=MINT_DARK).grid(row=1, column=1, sticky="w", pady=(2, 0))
        label(tile, person.bio or "No bio yet.", size=12, color=MUTED if not person.bio else "#223b2e",
              wraplength=520, justify="left").grid(row=2, column=1, sticky="w", pady=(10, 14))
        facts = tk.Frame(tile, bg=WHITE)
        facts.grid(row=3, column=1, sticky="w")
        details = []
        if person.focus:
            details.append(("TRAINING FOCUS", person.focus))
        if person.streak is not None:
            details.append(("DAY STREAK", str(person.streak)))
        details.append(("STATUS", "Friend" if is_friend else "Not a friend yet"))
        for column, (title, value) in enumerate(details):
            cell = tk.Frame(facts, bg=MINT, padx=14, pady=9)
            cell.grid(row=0, column=column, padx=(0, 10))
            label(cell, title, size=8, bold=True, color=MINT_DARK).pack(anchor="w")
            label(cell, value, size=13, bold=True, color=GREEN).pack(anchor="w", pady=(2, 0))
        button(tile, "Remove friend" if is_friend else "+ Add friend",
               lambda: self.toggle_friend(person, is_friend), primary=not is_friend).grid(row=4, column=1, sticky="w", pady=(18, 0))
        if person.is_sample:
            label(self.detail, "Sample profiles are made-up demo accounts. Their training details are not real data.",
                  size=9, color=MUTED).grid(row=2, column=0, sticky="w", pady=(10, 0))
