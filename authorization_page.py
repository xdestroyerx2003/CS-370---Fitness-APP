"""Thrive's sign-in and sign-up page. Accounts are saved on this device (see account_service.py)."""

import tkinter as tk
from tkinter import messagebox
from account_repository import AccountRepository
from account_service import AccountService
from app_shell import ThriveApp, prepare_window
from calorie_repository import CalorieStorageError, default_database_path
from ui_theme import (BG, WHITE, GREEN, MINT, MUTED, ERROR,
                      label, button, entry, card, ScrollFrame)
from illustrations import picture

SIGNUP_FIELDS = ("Full name", "Date of birth", "Email",
                 "Username", "Password", "Confirm password")


class AuthorizationPage(tk.Frame):
    """on_account(account) runs after a successful sign-in or sign-up; on_demo(name) opens the demo profile."""

    def __init__(self, parent, on_account, on_demo, service):
        super().__init__(parent, bg=WHITE)
        self.on_account, self.on_demo, self.service = on_account, on_demo, service
        self.mode = "login"
        self.username = tk.StringVar(self)
        self.password = tk.StringVar(self)
        self.show_password = tk.BooleanVar(self, False)
        self.fields = {name: tk.StringVar(self) for name in SIGNUP_FIELDS}
        self.columnconfigure(0, weight=5, uniform="auth")
        self.columnconfigure(1, weight=5, uniform="auth")
        self.rowconfigure(0, weight=1)
        brand = tk.Frame(self, bg=GREEN, padx=38, pady=32)
        brand.grid(row=0, column=0, sticky="nsew")
        brand.columnconfigure(0, weight=1)
        brand.rowconfigure(1, weight=1)
        brand.rowconfigure(3, weight=1)
        label(brand, "thrive.", size=36, bold=True, color=WHITE).grid(
            row=0, column=0, sticky="nw")
        center = tk.Frame(brand, bg=GREEN)
        center.grid(row=2, column=0, sticky="ew")
        label(center, "YOUR EVERYDAY FITNESS COMPANION", size=9,
              bold=True, color="#a8c8b2").pack(anchor="w")
        label(center, "Build habits.\nFind your balance.", size=32, bold=True,
              color=WHITE, justify="left").pack(anchor="w", pady=(18, 14))
        label(center, "Simple food tracking and everyday movement,\nin one calm space.",
              size=12, color="#cadccf", justify="left").pack(anchor="w")
        preview = card(center, padding=18, bg="#1c3829")
        preview.pack(fill="x", pady=(30, 0))
        picture(preview, "apple", width=72, height=70,
                bg="#1c3829").pack(side="left", padx=(0, 15))
        words = tk.Frame(preview, bg="#1c3829")
        words.pack(side="left", fill="x", expand=True)
        label(words, "Less typing. More living.", size=13,
              bold=True, color=WHITE).pack(anchor="w")
        label(words, "40 foods. 24 exercises.\nA few clicks to log your day.",
              size=10, color="#cadccf", justify="left").pack(anchor="w", pady=(5, 0))
        label(brand, "THRIVE FITNESS", size=9,
              color="#a8c8b2").grid(row=4, column=0, sticky="sw", pady=(24, 0))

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
        label(right, "Your account and data are saved on this device. Passwords are saved only as salted hashes.",
              size=9, color=MUTED, wraplength=380, justify="left").grid(row=3, column=0, sticky="sw", pady=(14, 0))

    def build_login(self):
        form = self.login_form
        label(form, "WELCOME BACK", size=9,
              bold=True, color=MUTED).pack(anchor="w")
        label(form, "A little better, every day.", size=24,
              bold=True).pack(anchor="w", pady=(12, 8))
        label(form, "Sign in to open your Thrive workspace.",
              color=MUTED).pack(anchor="w", pady=(0, 26))
        label(form, "Username", size=10, bold=True).pack(
            anchor="w", pady=(0, 6))
        self.username_entry = entry(form, self.username)
        self.username_entry.pack(fill="x", ipady=3)
        label(form, "Password", size=10, bold=True).pack(
            anchor="w", pady=(17, 6))
        self.password_entry = entry(form, self.password, show="*")
        self.password_entry.pack(fill="x", ipady=3)
        tk.Checkbutton(form, text="Show password", variable=self.show_password, command=self.toggle_password,
                       font=("Arial", 10), fg=MUTED, bg=WHITE, activebackground=WHITE, selectcolor=MINT,
                       bd=0, highlightthickness=0, anchor="w").pack(anchor="w", pady=(8, 10))
        self.login_message = label(
            form, "", size=10, color=ERROR, wraplength=375, justify="left")
        self.login_message.pack(anchor="w", pady=(0, 8))
        button(form, "Sign in", self.sign_in, primary=True).pack(fill="x")
        links = tk.Frame(form, bg=WHITE)
        links.pack(anchor="w", pady=(18, 0))
        button(links, "Create an account", lambda: self.show_mode(
            "signup"), small=True).pack(side="left", padx=(0, 8))
        button(links, "Try the demo profile",
               self.enter_demo, small=True).pack(side="left")
        for box in (self.username_entry, self.password_entry):
            box.bind("<Return>", lambda e: self.sign_in())

    def build_signup(self):
        form = self.signup_form
        label(form, "JOIN THRIVE", size=9, bold=True,
              color=MUTED).pack(anchor="w")
        label(form, "Start your next chapter.", size=24,
              bold=True).pack(anchor="w", pady=(9, 6))
        label(form, "Your account and its data are saved only on this device.",
              size=10, color=MUTED).pack(anchor="w", pady=(0, 6))
        self.signup_entries = {}
        for name, variable in self.fields.items():
            label(form, name + (" (YYYY-MM-DD)" if name == "Date of birth" else ""),
                  size=10, bold=True).pack(anchor="w", pady=(6, 3))
            box = entry(form, variable, **
                        ({"show": "*"} if "assword" in name else {}))
            box.pack(fill="x")
            self.signup_entries[name] = box
        self.signup_entries["Confirm password"].bind(
            "<Return>", lambda e: self.create_account())
        self.signup_message = label(
            form, "", size=10, color=ERROR, wraplength=375, justify="left")
        self.signup_message.pack(anchor="w", pady=(8, 0))
        button(form, "Create account", self.create_account,
               primary=True).pack(fill="x", pady=(8, 6))
        button(form, "< Back to sign in", lambda: self.show_mode(
            "login"), small=True).pack(anchor="w")

    def toggle_password(self):
        self.password_entry.configure(
            show="" if self.show_password.get() else "*")

    def show_mode(self, mode):
        self.mode = mode
        self.login_message.configure(text="")
        self.signup_message.configure(text="")
        self.login_form.pack_forget()
        self.signup_form.pack_forget()
        (self.login_form if mode == "login" else self.signup_form).pack(fill="x")

    def reset(self):
        """Back to an empty sign-in form (used after signing out). No password stays in memory."""
        self.password.set("")
        for variable in self.fields.values():
            variable.set("")
        self.show_mode("login")

    def sign_in(self):
        username, password = self.username.get().strip(), self.password.get()
        # the form never keeps the password once it has been checked
        self.password.set("")
        try:
            account = self.service.login(username, password)
        except (ValueError, CalorieStorageError) as error:
            self.login_message.configure(text=str(error))
            self.password_entry.focus_set()
            return
        self.login_message.configure(text="")
        self.on_account(account)

    def create_account(self):
        values = {name: variable.get()
                  for name, variable in self.fields.items()}
        for variable in (self.fields["Password"], self.fields["Confirm password"]):
            variable.set("")  # clear both password boxes whatever happens next
        try:
            if values["Password"] != values["Confirm password"]:
                raise ValueError("The two passwords do not match.")
            account = self.service.register(
                full_name=values["Full name"], date_of_birth=values["Date of birth"], email=values["Email"],
                username=values["Username"], password=values["Password"])
        except (ValueError, CalorieStorageError) as error:
            self.signup_message.configure(text=str(error))
            return
        for variable in self.fields.values():
            variable.set("")
        self.username.set(account.username)
        # a new athlete goes straight into their own empty workspace
        self.on_account(account)

    def enter_demo(self):
        name = self.username.get().strip() or "there"
        # Passwords never leave this form. Demo entry is not authentication.
        self.password.set("")
        self.on_demo(name)


def main():
    root = tk.Tk()
    prepare_window(root)
    try:
        service = AccountService(AccountRepository(default_database_path()))
    except (ValueError, CalorieStorageError) as error:
        messagebox.showerror("Thrive could not start", str(error), parent=root)
        root.destroy()
        return
    current_app = None

    def return_to_login():
        nonlocal current_app
        service.logout()
        if current_app is not None:
            current_app.destroy()
            current_app = None
        auth.reset()
        auth.pack(fill="both", expand=True)

    def show(build_app):
        nonlocal current_app
        try:
            current_app = build_app()
        except (ValueError, CalorieStorageError) as error:
            messagebox.showerror("Thrive could not start",
                                 str(error), parent=root)
            return
        auth.pack_forget()
        current_app.pack(fill="both", expand=True)

    def enter_account(account):
        show(lambda: ThriveApp.for_account(
            root, account, on_logout=return_to_login, account_service=service))

    def enter_demo(name):
        service.logout()
        show(lambda: ThriveApp(root, display_name=name, on_logout=return_to_login))

    auth = AuthorizationPage(root, enter_account, enter_demo, service)
    auth.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
