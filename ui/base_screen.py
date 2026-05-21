import customtkinter as ctk
from tkinter import messagebox, ttk
from datetime import datetime


class BaseScreen(ctk.CTkFrame):
    def __init__(self, parent, managers: dict, **kwargs):
        super().__init__(parent, **kwargs)
        self.managers = managers
        self.app = managers.get("app")

    def refresh(self):
        pass

    def show_error(self, message):
        messagebox.showerror("Error", message)

    def show_success(self, message):
        messagebox.showinfo("Success", message)

    def show_confirm(self, message):
        return messagebox.askyesno("Confirm", message)

    def format_currency(self, amount):
        cm = self.managers.get("config")
        if cm:
            return cm.format_currency(amount)
        return f"Rs. {amount:,.2f}"

    def format_date(self, dt):
        if not dt:
            return ""
        try:
            d = datetime.fromisoformat(dt)
            return d.strftime("%d %b %Y")
        except (ValueError, TypeError):
            return str(dt)[:10]

    def switch_to(self, screen_name):
        if self.app:
            self.app.switch_screen(screen_name)
