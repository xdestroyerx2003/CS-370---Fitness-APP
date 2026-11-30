"""My profile: change the profile name, profile picture and bio."""

from dataclasses import replace
import tkinter as tk
from tkinter import filedialog
from avatars import AvatarView, import_picture, delete_picture
from calorie_repository import CalorieStorageError
from social_models import AVATAR_COLORS, BIO_MAX, USERNAME_MAX, clean_username, clean_bio
from ui_theme import (BG, WHITE, GREEN, MINT_DARK, MUTED, ERROR, BORDER, TEXT, FONT,
                      label, button, card, entry, ScrollFrame)


class ProfilePage(ScrollFrame):
    def __init__(self, parent, social_service, profile_id, on_change=None, on_open_friends=None):
        super().__init__(parent)
        self.social, self.profile_id = social_service, profile_id
        self.on_change, self.on_open_friends = on_change, on_open_friends
        self.profile = None
        self.color = 0
        self.saved_file = None   # picture currently saved on the profile
        # picture shown in the form (may be a new, unsaved upload)
        self.picture_file = None
        self.username = tk.StringVar(self)
        body = self.content
        body.columnconfigure(0, weight=1)
        label(body, "My profile", size=26, bold=True).grid(
            row=0, column=0, sticky="w")
        label(body, "This is how you appear to your friends.", size=10,
              color=MUTED).grid(row=1, column=0, sticky="w", pady=(2, 16))

        form = card(body, padding=22)
        form.grid(row=2, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)

        left = tk.Frame(form, bg=WHITE)
        left.grid(row=0, column=0, sticky="n", padx=(0, 28))
        self.avatar = AvatarView(left, social_service, size=128)
        self.avatar.pack()
        button(left, "Upload picture...", self.choose_picture,
               small=True).pack(fill="x", pady=(12, 0))
        self.remove_button = button(
            left, "Remove picture", self.remove_picture, small=True)
        self.remove_button.pack(fill="x", pady=(6, 0))

        right = tk.Frame(form, bg=WHITE)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        label(right, "Profile color", size=10, bold=True).grid(
            row=0, column=0, sticky="w")
        swatches = tk.Frame(right, bg=WHITE)
        swatches.grid(row=1, column=0, sticky="w", pady=(6, 16))
        self.swatches = []
        for index, (background, _) in enumerate(AVATAR_COLORS):
            box = tk.Canvas(swatches, width=34, height=34, bg=WHITE, highlightthickness=2,
                            highlightbackground=WHITE, cursor="hand2", bd=0)
            box.create_rectangle(4, 4, 31, 31, fill=background, outline=BORDER)
            box.bind("<Button-1>", lambda e, i=index: self.pick_color(i))
            box.pack(side="left", padx=(0, 6))
            self.swatches.append(box)
        label(right, "Profile name", size=10, bold=True).grid(
            row=2, column=0, sticky="w")
        self.name_box = entry(right, self.username)
        self.name_box.grid(row=3, column=0, sticky="ew", pady=(6, 3))
        label(right, f"3 to {USERNAME_MAX} characters. Letters, numbers, spaces and . _ ' -",
              size=9, color=MUTED).grid(row=4, column=0, sticky="w", pady=(0, 14))
        bio_head = tk.Frame(right, bg=WHITE)
        bio_head.grid(row=5, column=0, sticky="ew")
        label(bio_head, "Bio", size=10, bold=True).pack(side="left")
        self.counter = label(bio_head, "", size=9, color=MUTED)
        self.counter.pack(side="right")
        self.bio_box = tk.Text(right, height=5, wrap="word", font=(FONT, 11), bg=WHITE, fg=TEXT,
                               insertbackground=GREEN, relief="flat", highlightthickness=1,
                               highlightbackground=BORDER, highlightcolor=MINT_DARK, bd=6, undo=True)
        self.bio_box.grid(row=6, column=0, sticky="ew", pady=(6, 0))
        self.bio_box.bind("<KeyRelease>", lambda e: self.update_counter())

        actions = tk.Frame(form, bg=WHITE)
        actions.grid(row=1, column=0, columnspan=2, sticky="w", pady=(20, 0))
        self.save_button = button(
            actions, "Save profile", self.save, primary=True)
        self.save_button.pack(side="left")
        self.status = label(form, "", size=10, color=MUTED,
                            wraplength=640, justify="left")
        self.status.grid(row=2, column=0, columnspan=2,
                         sticky="w", pady=(12, 0))

        friends = card(body, padding=16)
        friends.grid(row=3, column=0, sticky="ew", pady=(16, 0))
        label(friends, "Friends", size=15, bold=True).pack(anchor="w")
        self.friend_note = label(friends, "", size=10, color=MUTED)
        self.friend_note.pack(anchor="w", pady=(3, 9))
        if on_open_friends:
            button(friends, "Open friends", on_open_friends,
                   small=True).pack(anchor="w")
        self.bind_wheel(body)
        self.refresh(force=True)
        # typing a name updates the picture and the Save button
        self.username.trace_add("write", lambda *a: self.redraw())

    # --- form state -------------------------------------------------------------
    def current_bio(self):
        return self.bio_box.get("1.0", "end-1c")

    def dirty(self):
        p = self.profile
        return p is not None and (self.username.get() != p.username or self.current_bio() != p.bio
                                  or self.color != p.avatar_color or self.picture_file != self.saved_file)

    def refresh(self, force=False):
        if not force and self.dirty():
            return  # keep unsaved edits when the user navigates away and back
        try:
            self.profile = self.social.get_profile(self.profile_id)
            friend_count = len(self.social.friends(self.profile_id))
        except (ValueError, CalorieStorageError) as error:
            self.say(str(error), error=True)
            return
        self.drop_unsaved_picture()
        self.saved_file = self.picture_file = self.profile.avatar_file
        self.color = self.profile.avatar_color
        self.username.set(self.profile.username)
        self.bio_box.delete("1.0", "end")
        self.bio_box.insert("1.0", self.profile.bio)
        self.friend_note.configure(text="You have no friends yet." if friend_count == 0 else
                                   f"You have {friend_count} friend{'s' if friend_count != 1 else ''}.")
        self.update_counter()
        self.redraw()

    def redraw(self):
        if self.profile is None:
            return
        preview = replace(
            self.profile, username=self.username.get().strip() or self.profile.username)
        path = self.social.avatar_dir / self.picture_file if self.picture_file else False
        self.avatar.show(preview, color=self.color, picture=path)
        for index, box in enumerate(self.swatches):
            box.configure(highlightbackground=GREEN if index ==
                          self.color and not self.picture_file else WHITE)
        self.remove_button.configure(
            state="normal" if self.picture_file else "disabled")
        self.update_save_state()

    def update_save_state(self):
        """Save is available only for a valid change that is not saved yet. When the form is invalid,
        the line under the button says why; otherwise that line stays empty."""
        problem = None
        if self.profile is not None:
            try:
                clean_username(self.username.get())
                clean_bio(self.current_bio())
            except ValueError as error:
                problem = str(error)
        can_save = self.profile is not None and problem is None and self.dirty()
        self.save_button.configure(state="normal" if can_save else "disabled")
        self.say(problem or "", error=True)

    def update_counter(self):
        length = len(self.current_bio().strip())
        self.counter.configure(
            text=f"{length}/{BIO_MAX}", fg=ERROR if length > BIO_MAX else MUTED)
        self.redraw()

    def say(self, text, error=False):
        self.status.configure(text=text, fg=ERROR if error else MINT_DARK)

    # --- picture ----------------------------------------------------------------
    def pick_color(self, index):
        self.color = index
        self.drop_unsaved_picture()
        self.picture_file = None  # choosing a built-in picture replaces any upload
        self.redraw()

    def choose_picture(self):
        path = filedialog.askopenfilename(parent=self, title="Choose a profile picture",
                                          filetypes=[("Pictures", "*.png *.gif *.jpg *.jpeg *.bmp *.webp"), ("All files", "*.*")])
        if not path:
            return
        try:
            stored = import_picture(
                path, self.social.avatar_dir, self.profile_id)
        except ValueError as error:
            self.say(str(error), error=True)
            return
        self.drop_unsaved_picture()
        self.picture_file = stored
        self.redraw()

    def remove_picture(self):
        self.drop_unsaved_picture()
        self.picture_file = None
        self.redraw()

    def drop_unsaved_picture(self):
        """Delete an uploaded picture that was never saved to the profile."""
        if self.picture_file and self.picture_file != self.saved_file:
            delete_picture(self.social.avatar_dir, self.picture_file)
            self.picture_file = self.saved_file

    # --- save -------------------------------------------------------------------
    def save(self):
        if not self.dirty():
            return  # nothing new to save
        try:
            profile = self.social.update_profile(self.profile_id, self.username.get(), self.current_bio(),
                                                 self.color, self.picture_file)
        except (ValueError, CalorieStorageError) as error:
            self.say(str(error), error=True)
            return
        if self.saved_file and self.saved_file != profile.avatar_file:
            delete_picture(self.social.avatar_dir, self.saved_file)
        self.profile = profile
        self.saved_file = self.picture_file = profile.avatar_file
        self.username.set(profile.username)
        self.update_counter()  # the form now matches the saved profile, so Save turns off again
        if self.on_change:
            self.on_change(profile)
