"""Account management for signed-in Thrive administrators."""

import tkinter as tk
from tkinter import messagebox

from calorie_repository import CalorieStorageError
from ui_theme import BG, ERROR, MUTED, StatCard, button, card, data_table, entry, label


class AdminPage(tk.Frame):
    def __init__(self, parent, account_service):
        super().__init__(parent, bg=BG)
        self.accounts = account_service
        self.rows = {}
        self.query = tk.StringVar(self)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        label(self, "Admin", size=26, bold=True).grid(row=0, column=0, sticky="w")
        label(self, "Search local accounts and manage sign-in access.", color=MUTED).grid(
            row=1, column=0, sticky="w", pady=(2, 16)
        )

        stats = tk.Frame(self, bg=BG)
        stats.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        self.stats = []
        for column, title in enumerate(("Registered accounts", "Active", "Suspended")):
            stats.columnconfigure(column, weight=1, uniform="admin-stats")
            stat = StatCard(stats, title, dark=column == 0)
            stat.grid(row=0, column=column, sticky="ew", padx=(0, 10) if column < 2 else 0)
            self.stats.append(stat)

        directory = card(self)
        directory.grid(row=3, column=0, sticky="nsew")
        directory.columnconfigure(0, weight=1)
        directory.rowconfigure(2, weight=1)
        label(directory, "Accounts", size=15, bold=True).grid(row=0, column=0, sticky="w")

        toolbar = tk.Frame(directory, bg=directory.cget("bg"))
        toolbar.grid(row=1, column=0, sticky="ew", pady=(12, 10))
        label(toolbar, "Name, username or email", size=10, bold=True).pack(side="left")
        entry(toolbar, self.query, width=18).pack(side="left", fill="x", expand=True, padx=10)
        button(toolbar, "Refresh", self.refresh, small=True).pack(side="right")

        table, self.tree = data_table(directory, (
            ("username", "Username", 120), ("name", "Full name", 155),
            ("email", "Email", 205), ("role", "Role", 108), ("status", "Sign-in", 90),
        ))
        table.grid(row=2, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.update_action)

        footer = tk.Frame(directory, bg=directory.cget("bg"))
        footer.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.results = label(footer, size=10, color=MUTED)
        self.results.pack(side="left", fill="x", expand=True)
        self.action = button(footer, "Suspend sign-in", self.change_sign_in, small=True)
        self.action.pack(side="right")
        self.status = label(directory, size=10)
        self.status.grid(row=4, column=0, sticky="w", pady=(7, 0))

        self.query.trace_add("write", self.render_accounts)
        self.refresh()

    def refresh(self):
        try:
            self.rows = {
                str(account.profile_id): account for account in self.accounts.list_managed_accounts()
            }
        except (ValueError, CalorieStorageError) as error:
            self.rows.clear()
            self.render_accounts()
            for stat in self.stats:
                stat.value.set("—")
            self.status.configure(text=str(error), fg=ERROR)
            return False

        count = len(self.rows)
        suspended = sum(account.is_suspended for account in self.rows.values())
        for stat, value in zip(self.stats, (count, count - suspended, suspended)):
            stat.value.set(str(value))
        self.status.configure(text="")
        self.render_accounts()
        return True

    def render_accounts(self, *_):
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        query = self.query.get().strip().casefold()
        shown = 0
        for key, account in self.rows.items():
            if not any(query in value.casefold() for value in (
                account.full_name, account.username, account.email
            )):
                continue
            self.tree.insert("", "end", iid=key, values=(
                account.username, account.full_name, account.email,
                "Administrator" if account.is_admin else "Member",
                "Suspended" if account.is_suspended else "Active",
            ))
            shown += 1
        if selected and self.tree.exists(selected[0]):
            self.tree.selection_set(selected[0])
            self.tree.see(selected[0])
        self.results.configure(
            text=f"Showing {shown} of {len(self.rows)} accounts" if shown else "No matching accounts"
        )
        self.update_action()

    def selected_account(self):
        selection = self.tree.selection()
        return self.rows.get(selection[0]) if selection else None

    def update_action(self, _event=None):
        account = self.selected_account()
        self.action.configure(
            text="Restore sign-in" if account and account.is_suspended else "Suspend sign-in",
            state="normal" if account and not account.is_admin else "disabled",
        )

    def change_sign_in(self):
        account = self.selected_account()
        if account is None or account.is_admin:
            return
        suspend = not account.is_suspended
        if suspend and not messagebox.askyesno(
            "Suspend sign-in",
            f"Suspend new sign-ins for {account.username}? Their saved fitness data will be kept.",
            parent=self,
        ):
            return

        try:
            self.accounts.set_account_suspended(account.profile_id, suspend)
        except (ValueError, CalorieStorageError) as error:
            self.refresh()
            self.status.configure(text=str(error), fg=ERROR)
            return
        if self.refresh():
            change = "suspended" if suspend else "restored"
            self.status.configure(text=f"Sign-in {change} for {account.username}.", fg=MUTED)
