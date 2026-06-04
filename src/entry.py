import sys
import os
from pathlib import Path
from datetime import datetime

import customtkinter as ctk
from tkinter import messagebox

sys.path.insert(0, str(Path(__file__).parent))

from database.db_manager import DatabaseManager
from managers.auth_manager import AuthManager
from managers.product_manager import ProductManager
from managers.category_manager import CategoryManager
from managers.billing_manager import BillingManager
from managers.billing_history_manager import BillingHistoryManager
from managers.inventory_manager import InventoryManager
from managers.report_manager import ReportManager
from managers.supplier_manager import SupplierManager
from managers.user_manager import UserManager
from managers.customer_manager import CustomerManager
from utils.config_manager import ConfigManager
from utils.theme_manager import ThemeManager, style_nav_button
from utils.logger import Logger, logger as default_logger
from utils.pdf_generator import PDFGenerator
from utils.barcode_scanner import BarcodeScanner
from ui.login_screen import LoginScreen
from ui.dashboard import DashboardScreen
from ui.product_screen import ProductScreen
from ui.category_screen import CategoryScreen
from ui.billing_screen import BillingScreen
from ui.inventory_screen import InventoryScreen
from ui.reports_screen import ReportsScreen
from ui.supplier_screen import SupplierScreen
from ui.user_screen import UserScreen
from ui.settings_screen import SettingsScreen
from ui.billing_history_screen import BillingHistoryScreen
from ui.customer_screen import CustomerScreen
from ui.audit_screen import AuditScreen


NAV_ITEMS = [
    ("dashboard", "\U0001f4ca", "Dashboard", "#6C63FF"),
    ("products", "\U0001f4e6", "Products", "#00BFA6"),
    ("categories", "\U0001f4c1", "Categories", "#FFA726"),
    ("inventory", "\U0001f4cb", "Inventory", "#40C4FF"),
    ("billing", "\U0001f9fe", "Billing / POS", "#FF6B6B"),
    ("history", "\U0001f4cb", "History", "#FF6B6B"),
    ("reports", "\U0001f4c8", "Reports", "#A66CFF"),
    ("suppliers", "\U0001f3ed", "Suppliers", "#FF8A65"),
    ("customers", "\U0001f465", "Customers", "#FFD700"),
    ("users", "\U0001f464", "Users", "#4DD0E1"),
    ("audit", "\U0001f50d", "Audit Trail", "#E74C3C"),
    ("settings", "\u2699\ufe0f", "Settings", "#90A4AE"),
]

SCREEN_MAP = {
    "dashboard": DashboardScreen,
    "products": ProductScreen,
    "categories": CategoryScreen,
    "billing": BillingScreen,
    "history": BillingHistoryScreen,
    "customers": CustomerScreen,
    "inventory": InventoryScreen,
    "reports": ReportsScreen,
    "suppliers": SupplierScreen,
    "users": UserScreen,
    "audit": AuditScreen,
    "settings": SettingsScreen,
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self._init_services()
        self._init_window()
        self._init_theme()
        self._current_user = None
        self._current_screen_name = None
        self._sidebar_buttons = {}
        self._sidebar_logo_label = None
        self._show_login()

    def _init_services(self):
        self.config_manager = ConfigManager("data/settings.json")
        self.logger = default_logger
        self.db = DatabaseManager(self.config_manager.get("db_path", "data/superstore.db"))
        self.db.initialize()
        self.logger.set_db(self.db)
        self.auth_manager = AuthManager(self.db)
        self.product_manager = ProductManager(self.db)
        self.category_manager = CategoryManager(self.db)
        self.billing_manager = BillingManager(self.db, self.product_manager)
        self.inventory_manager = InventoryManager(self.db, self.product_manager)
        self.report_manager = ReportManager(self.db)
        self.supplier_manager = SupplierManager(self.db)
        self.user_manager = UserManager(self.db)
        self.theme_manager = ThemeManager(self.config_manager)
        self.pdf_generator = PDFGenerator(self.config_manager)
        self.barcode_scanner = BarcodeScanner()
        self.billing_history_manager = BillingHistoryManager(self.db)
        self.customer_manager = CustomerManager(self.db)
        self._managers = {
            "app": self,
            "db": self.db,
            "auth": self.auth_manager,
            "product": self.product_manager,
            "category": self.category_manager,
            "billing": self.billing_manager,
            "billing_history": self.billing_history_manager,
            "customer": self.customer_manager,
            "inventory": self.inventory_manager,
            "report": self.report_manager,
            "supplier": self.supplier_manager,
            "user": self.user_manager,
            "config": self.config_manager,
            "theme": self.theme_manager,
            "logger": self.logger,
            "pdf_gen": self.pdf_generator,
            "barcode": self.barcode_scanner,
        }

    def _init_window(self):
        title = self.config_manager.get("app_name", "SuperStore Manager")
        self.title(title)
        self.geometry("1280x800")
        self.minsize(1024, 720)
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _init_theme(self):
        self.theme_manager.apply_theme()

    def center_window(self):
        self.update_idletasks()
        w = 1280
        h = 800
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _show_login(self):
        self.login_screen = LoginScreen(
            self, self.auth_manager, self._on_login_success, self.config_manager
        )
        self.login_screen.pack(fill="both", expand=True)

    def _on_login_success(self, user):
        self._current_user = user
        self.logger.audit(user["id"], "LOGIN", "user", user["id"],
                          f"User {user['username']} logged in")
        self.login_screen.destroy()
        self._build_main_layout()
        self.switch_screen("billing")

    def _build_main_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        p = self.theme_manager.current
        self._sidebar = ctk.CTkFrame(self, width=220, fg_color=p["sidebar_bg"],
                                      corner_radius=0)
        self._sidebar.grid(row=0, column=0, sticky="ns")
        self._sidebar.grid_propagate(False)

        logo_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        logo_frame.pack(pady=(20, 5), padx=15, fill="x")
        self._sidebar_logo_frame = logo_frame
        self._load_sidebar_logo(logo_frame)

        divider = ctk.CTkFrame(self._sidebar, fg_color=p["border"], height=1)
        divider.pack(fill="x", padx=15, pady=5)

        self._nav_frame = ctk.CTkScrollableFrame(self._sidebar,
                                                   fg_color="transparent", width=210)
        self._nav_frame.pack(fill="both", expand=True, padx=8, pady=(5, 0))

        for key, icon, label, color in NAV_ITEMS:
            btn = ctk.CTkButton(
                self._nav_frame, text=f"  {icon}  {label}", anchor="w",
                fg_color="transparent", hover_color=p["nav_hover"],
                height=42, font=("Segoe UI", 13),
                corner_radius=10, border_width=0,
                command=lambda k=key: self.switch_screen(k),
            )
            btn.pack(fill="x", pady=2)
            btn._nav_color = color
            self._sidebar_buttons[key] = btn

        divider2 = ctk.CTkFrame(self._sidebar, fg_color=p["border"], height=1)
        divider2.pack(fill="x", padx=15, pady=8)

        user_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        user_frame.pack(fill="x", padx=15, pady=(0, 5))
        self._sidebar_user_label = ctk.CTkLabel(
            user_frame, text="", font=("Segoe UI", 11),
            text_color=p["text_muted"], anchor="w",
        )
        self._sidebar_user_label.pack(fill="x")

        theme_btn_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        theme_btn_frame.pack(fill="x", padx=12, pady=(0, 12))
        self._theme_toggle_btn = ctk.CTkButton(
            theme_btn_frame, text="", anchor="center",
            fg_color=p["nav_inactive"], hover_color=p["nav_hover"],
            height=38, font=("Segoe UI", 12, "bold"),
            corner_radius=10, border_width=2, border_color=p["border"],
            command=self._toggle_theme,
        )
        self._theme_toggle_btn.pack(fill="x")

        self._logout_btn = ctk.CTkButton(
            self._sidebar, text="\U0001f6aa  Logout", anchor="center",
            fg_color="#E74C3C", hover_color="#c0392b",
            height=36, font=("Segoe UI", 12, "bold"),
            corner_radius=10,
            command=self._do_logout,
        )
        self._logout_btn.pack(fill="x", padx=12, pady=(0, 12))

        self._content_area = ctk.CTkFrame(self, fg_color=p["bg_primary"],
                                           corner_radius=0)
        self._content_area.grid(row=0, column=1, sticky="nsew")
        self._content_area.grid_columnconfigure(0, weight=1)
        self._content_area.grid_rowconfigure(0, weight=1)

        self._status_bar = ctk.CTkFrame(self, fg_color=p["sidebar_bg"],
                                         height=32, corner_radius=0)
        self._status_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        self._status_label = ctk.CTkLabel(
            self._status_bar, text="",
            font=("Segoe UI", 11), text_color=p["text_muted"],
        )
        self._status_label.pack(side="left", padx=15)

        self._update_theme_toggle_text()
        self.theme_manager.on_theme_changed(self._on_theme_changed)
        self._update_status_bar()
        self._update_clock()
        self._cleanup_old_sales()

    def _load_sidebar_logo(self, parent):
        for w in parent.winfo_children():
            w.destroy()
        logo_path = self.config_manager.get("store_logo_path", "")
        if logo_path and os.path.exists(logo_path):
            try:
                from PIL import Image
                img = Image.open(logo_path)
                max_w, max_h = 140, 60
                w, h = img.size
                ratio = min(max_w / w, max_h / h, 1)
                new_size = (int(w * ratio), int(h * ratio))
                logo_img = ctk.CTkImage(img, size=new_size)
                self._sidebar_logo_label = ctk.CTkLabel(parent, image=logo_img, text="")
                self._sidebar_logo_label.pack()
                return
            except Exception:
                pass
        store_name = self.config_manager.get("store_name", "SuperStore")
        ctk.CTkLabel(parent, text=store_name, font=("Segoe UI", 16, "bold"),
                     text_color=self.theme_manager.get("text_primary")).pack(pady=(5, 0))

    def _toggle_theme(self):
        self.theme_manager.toggle_theme()

    def _update_theme_toggle_text(self):
        p = self.theme_manager.current
        current = self.config_manager.get("theme", "dark")
        if current == "dark":
            self._theme_toggle_btn.configure(
                text="\u2600  Light Mode",
                fg_color=p["nav_inactive"],
                border_color=p["border"],
            )
        else:
            self._theme_toggle_btn.configure(
                text="\U0001f319  Dark Mode",
                fg_color=p["nav_inactive"],
                border_color=p["border"],
            )

    def _on_theme_changed(self, palette):
        self._sidebar.configure(fg_color=palette["sidebar_bg"])
        self._content_area.configure(fg_color=palette["bg_primary"])
        self._status_bar.configure(fg_color=palette["sidebar_bg"])
        self._status_label.configure(text_color=palette["text_muted"])
        self._update_theme_toggle_text()
        for key, btn in self._sidebar_buttons.items():
            is_active = key == self._current_screen_name
            style_nav_button(btn, is_active, palette)
        if self._current_user:
            name = self._current_user.get("full_name", self._current_user["username"])
            self._sidebar_user_label.configure(
                text=f"\U0001f464  {name}",
                text_color=palette["text_muted"],
            )
        self._refresh_current_screen()

    def _refresh_current_screen(self):
        if self._current_screen_name:
            cls = SCREEN_MAP.get(self._current_screen_name)
            if cls:
                for w in self._content_area.winfo_children():
                    w.destroy()
                screen = cls(self._content_area, self._managers)
                screen.pack(fill="both", expand=True)
                screen.refresh()

    def switch_screen(self, screen_name):
        self._current_screen_name = screen_name
        p = self.theme_manager.current
        for key, btn in self._sidebar_buttons.items():
            is_active = key == screen_name
            style_nav_button(btn, is_active, p)
        for w in self._content_area.winfo_children():
            w.destroy()
        cls = SCREEN_MAP.get(screen_name)
        if cls:
            screen = cls(self._content_area, self._managers)
            screen.pack(fill="both", expand=True)
            screen.refresh()

    def _update_status_bar(self):
        if self._current_user:
            name = self._current_user.get("full_name", self._current_user["username"])
            role = self._current_user.get("role", "").capitalize()
            version = self.config_manager.get("version", "1.0.0")
            p = self.theme_manager.current
            self._status_label.configure(
                text=f"User: {name} ({role})  |  v{version}"
            )
            self._sidebar_user_label.configure(
                text=f"\U0001f464  {name}",
                text_color=p["text_muted"],
            )

    def _update_clock(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        current = self._status_label.cget("text")
        base = current.split("  |  ")[0] if "  |  " in current else current
        self._status_label.configure(text=f"{base}  |  {now}")
        self.after(1000, self._update_clock)

    def _cleanup_old_sales(self):
        try:
            deleted = self.billing_history_manager.cleanup_old_sales(3)
            if deleted:
                self.logger.info(f"Auto-cleaned {deleted} old sale(s) (>3 days)")
        except Exception:
            pass

    def _do_logout(self):
        if not messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            return
        if self._current_user:
            self.logger.audit(
                self._current_user["id"], "LOGOUT", "user",
                self._current_user["id"],
                f"User {self._current_user['username']} logged out"
            )
        self.auth_manager.logout()
        self._current_user = None
        self._current_screen_name = None
        self._sidebar_buttons = {}
        self._sidebar_logo_label = None
        for w in self.winfo_children():
            w.destroy()
        self._show_login()

    def _on_close(self):
        if messagebox.askokcancel("Exit", "Are you sure you want to exit?"):
            if self._current_user:
                self.logger.audit(
                    self._current_user["id"], "LOGOUT", "user",
                    self._current_user["id"],
                    f"User {self._current_user['username']} logged out"
                )
            self.db.close()
            self.destroy()


def global_exception_handler(exc_type, exc_value, exc_traceback):
    default_logger.critical(
        f"Uncaught exception: {exc_value}",
        exc_info=(exc_type, exc_value, exc_traceback),
    )
    messagebox.showerror("Critical Error",
                         f"An unexpected error occurred:\n{exc_value}")


if __name__ == "__main__":
    sys.excepthook = global_exception_handler
    app = App()
    app.mainloop()
