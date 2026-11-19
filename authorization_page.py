"""Thrive's sign-in layout. Account authentication is still a team integration task."""

import tkinter as tk
from tkinter import messagebox
from app_shell import ThriveApp, prepare_window
from calorie_repository import CalorieStorageError
from ui_theme import (BG, WHITE, GREEN, MINT, MUTED, ERROR, label, button, entry, card, ScrollFrame)
from illustrations import picture


class AuthorizationPage(tk.Frame):
    def __init__(self, parent, on_enter):
        super().__init__(parent, bg=WHITE)
        self.on_enter = on_enter
        self.mode = "login"
        self.username = tk.StringVar(self)
        self.password = tk.StringVar(self)
        self.show_password = tk.BooleanVar(self, False)
        self.fields = {name: tk.StringVar(self) for name in ("Full name", "Date of birth", "Email", "Username", "Password")}
        self.columnconfigure(0, weight=5, uniform="auth")
        self.columnconfigure(1, weight=5, uniform="auth")
        self.rowconfigure(0, weight=1)
        brand = tk.Frame(self, bg=GREEN, padx=38, pady=32)
        brand.grid(row=0, column=0, sticky="nsew")
        brand.columnconfigure(0, weight=1)
        brand.rowconfigure(1, weight=1)
        brand.rowconfigure(3, weight=1)
        label(brand, "thrive.", size=36, bold=True, color=WHITE).grid(row=0, column=0, sticky="nw")
        center = tk.Frame(brand, bg=GREEN)
        center.grid(row=2, column=0, sticky="ew")
        label(center, "YOUR EVERYDAY FITNESS COMPANION", size=9, bold=True, color="#a8c8b2").pack(anchor="w")
        label(center, "Build habits.\nFind your balance.", size=32, bold=True, color=WHITE, justify="left").pack(anchor="w", pady=(18, 14))
        label(center, "Simple food tracking and everyday movement,\nin one calm space.", size=12, color="#cadccf", justify="left").pack(anchor="w")
        preview = card(center, padding=18, bg="#1c3829")
        preview.pack(fill="x", pady=(30, 0))
        picture(preview, "apple", width=72, height=70, bg="#1c3829").pack(side="left", padx=(0, 15))
        words = tk.Frame(preview, bg="#1c3829")
        words.pack(side="left", fill="x", expand=True)
        label(words, "Less typing. More living.", size=13, bold=True, color=WHITE).pack(anchor="w")
        label(words, "40 foods. 24 exercises.\nA few clicks to log your day.", size=10, color="#cadccf", justify="left").pack(anchor="w", pady=(5, 0))
        label(brand, "THRIVE FITNESS  /  TEAM 1", size=9, color="#a8c8b2").grid(row=4, column=0, sticky="sw", pady=(24, 0))

        right = tk.Frame(self, bg=WHITE, padx=34, pady=25)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)
        self.form_host = tk.Frame(right, bg=WHITE)
        self.form_host.grid(row=1, column=0, sticky="ew")
        self.login_form = tk.Frame(self.form_host, bg=WHITE)
        self.signup_form = tk.Frame(self.form_host, bg=WHITE)
        self.build_login()
        self.build_signup()
        self.show_mode("login")
        label(right, "School project preview | Accounts are not connected yet.", size=9, color=MUTED, wraplength=380, justify="left").grid(row=3, column=0, sticky="sw", pady=(20, 0))

    def build_login(self):
        form = self.login_form
        label(form, "WELCOME BACK", size=9, bold=True, color=MUTED).pack(anchor="w")
        label(form, "A little better, every day.", size=24, bold=True).pack(anchor="w", pady=(12, 8))
        label(form, "Open your Thrive workspace.", color=MUTED).pack(anchor="w", pady=(0, 26))
        label(form, "Username", size=10, bold=True).pack(anchor="w", pady=(0, 6))
        self.username_entry = entry(form, self.username)
        self.username_entry.pack(fill="x", ipady=3)
        label(form, "Password", size=10, bold=True).pack(anchor="w", pady=(17, 6))
        self.password_entry = entry(form, self.password, show="*")
        self.password_entry.pack(fill="x", ipady=3)
        tk.Checkbutton(form, text="Show password", variable=self.show_password, command=self.toggle_password,
                       font=("Arial", 10), fg=MUTED, bg=WHITE, activebackground=WHITE, selectcolor=MINT,
                       bd=0, highlightthickness=0, anchor="w").pack(anchor="w", pady=(8, 18))
        button(form, "Continue to demo", self.enter_demo, primary=True).pack(fill="x")
        label(form, "No credentials required. Everyone uses the same local demo profile.", size=9, color=MUTED,
              wraplength=375, justify="left").pack(anchor="w", pady=(10, 20))
        button(form, "Preview the sign-up form", lambda: self.show_mode("signup"), small=True).pack(anchor="w")
        self.password_entry.bind("<Return>", lambda e: self.enter_demo())

    def build_signup(self):
        form = self.signup_form
        label(form, "JOIN THRIVE", size=9, bold=True, color=MUTED).pack(anchor="w")
        label(form, "Start your next chapter.", size=24, bold=True).pack(anchor="w", pady=(9, 6))
        label(form, "Sign-up preview. Details are not saved.", size=10, color=MUTED).pack(anchor="w", pady=(0, 12))
        for name, variable in self.fields.items():
            label(form, name + (" (YYYY-MM-DD)" if name == "Date of birth" else ""), size=10, bold=True).pack(anchor="w", pady=(8, 4))
            entry(form, variable, **({"show": "*"} if name == "Password" else {})).pack(fill="x")
        button(form, "Preview create account", self.create_account, primary=True).pack(fill="x", pady=(19, 8))
        button(form, "< Back to sign in", lambda: self.show_mode("login"), small=True).pack(anchor="w")

    def toggle_password(self):
        self.password_entry.configure(show="" if self.show_password.get() else "*")

    def show_mode(self, mode):
        self.mode = mode
        self.login_form.pack_forget()
        self.signup_form.pack_forget()
        (self.login_form if mode == "login" else self.signup_form).pack(fill="x")

    def create_account(self):
        messagebox.showinfo("Sign-up preview", "The sign-up layout is ready for your team's authentication backend. No account or personal details have been saved. Use Continue to demo to explore the app.", parent=self)
        for variable in self.fields.values(): variable.set("")
        self.show_mode("login")

    def enter_demo(self):
        name = self.username.get().strip() or "there"
        # Passwords never leave this form. Demo entry is not authentication.
        self.password.set("")
        self.on_enter(name)


def main():
    root = tk.Tk()
    prepare_window(root)
    current_app = None

    def return_to_login():
        nonlocal current_app
        if current_app is not None:
            current_app.destroy()
            current_app = None
        auth.password.set("")
        auth.show_mode("login")
        auth.pack(fill="both", expand=True)

    def enter(name):
        nonlocal current_app
        try:
            current_app = ThriveApp(root, display_name=name, on_logout=return_to_login)
        except (ValueError, CalorieStorageError) as error:
            messagebox.showerror("Thrive could not start", str(error), parent=root)
            return
        auth.pack_forget()
        current_app.pack(fill="both", expand=True)

    auth = AuthorizationPage(root, enter)
    auth.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
