import customtkinter as ctk
from tkinter import ttk

PALETTES = {
    "dark": {
        "bg_primary": "#0d0d1a",
        "bg_secondary": "#16162b",
        "bg_tertiary": "#1f1f3a",
        "sidebar_bg": "#0f0f21",
        "accent": "#6C63FF",
        "accent_hover": "#5a52e0",
        "success": "#00BFA6",
        "warning": "#FFA726",
        "danger": "#FF5252",
        "info": "#40C4FF",
        "text_primary": "#EAEAFF",
        "text_secondary": "#A0A0C0",
        "text_muted": "#6B6B8A",
        "border": "#2a2a4a",
        "card_bg": "#1a1a34",
        "card_border": "#2d2d55",
        "nav_inactive": "#282848",
        "nav_hover": "#3a3a6a",
        "nav_active": "#6C63FF",
        "treeview_odd": "#1a1a34",
        "treeview_even": "#1f1f3a",
        "treeview_selected": "#6C63FF",
        "button_3d_top": "#7B73FF",
        "button_3d_bottom": "#4A42CC",
        "shadow": "#080812",
        "glow": "rgba(108, 99, 255, 0.15)",
    },
    "light": {
        "bg_primary": "#F0F0F8",
        "bg_secondary": "#FFFFFF",
        "bg_tertiary": "#E4E4F0",
        "sidebar_bg": "#2C2C54",
        "accent": "#6C63FF",
        "accent_hover": "#5a52e0",
        "success": "#00BFA6",
        "warning": "#FFA726",
        "danger": "#FF5252",
        "info": "#40C4FF",
        "text_primary": "#1A1A2E",
        "text_secondary": "#5A5A7A",
        "text_muted": "#9A9AB0",
        "border": "#D0D0E0",
        "card_bg": "#FFFFFF",
        "card_border": "#D8D8E8",
        "nav_inactive": "#3A3A6A",
        "nav_hover": "#4A4A8A",
        "nav_active": "#6C63FF",
        "treeview_odd": "#FFFFFF",
        "treeview_even": "#F4F4FC",
        "treeview_selected": "#6C63FF",
        "button_3d_top": "#7B73FF",
        "button_3d_bottom": "#4A42CC",
        "shadow": "#1A1A2E",
        "glow": "rgba(108, 99, 255, 0.10)",
    },
}


def style_button_3d(btn: ctk.CTkButton, accent: str = None, text_color: str = None):
    btn.configure(
        border_width=2,
        border_color="#3d3d6d",
        fg_color="#222248",
        hover_color="#3a3a6a",
        text_color="#EAEAFF",
        corner_radius=8,
    )
    return btn


def style_nav_button(btn: ctk.CTkButton, is_active: bool = False, palette: dict = None):
    if palette is None:
        palette = PALETTES["dark"]
    if is_active:
        btn.configure(
            fg_color=palette["nav_active"],
            hover_color=palette["accent_hover"],
            text_color="#FFFFFF",
            border_width=1,
            border_color=palette["button_3d_top"],
            corner_radius=10,
        )
    else:
        btn.configure(
            fg_color="transparent",
            hover_color=palette["nav_hover"],
            text_color=palette["text_secondary"],
            border_width=0,
            corner_radius=10,
        )
    return btn


class ThemeManager:
    def __init__(self, config_manager):
        self._config = config_manager
        self._observers = []
        self.current = PALETTES["dark"]

    def on_theme_changed(self, callback):
        self._observers.append(callback)

    def remove_observer(self, callback):
        if callback in self._observers:
            self._observers.remove(callback)

    def _notify(self):
        for cb in self._observers:
            try:
                cb(self.current)
            except Exception:
                pass

    def apply_theme(self, mode: str = None):
        if mode is None:
            mode = self._config.get("theme", "dark")
        ctk.set_appearance_mode(mode)
        if mode in PALETTES:
            self.current = PALETTES[mode]
        self._config.set("theme", mode)
        self._notify()

    def get(self, key: str):
        return self.current.get(key, "#ffffff")

    def style_treeview(self, tree: ttk.Treeview, show_grid: bool = True):
        style = ttk.Style()
        style.theme_use("clam")
        bg_odd = self.get("treeview_odd")
        bg_even = self.get("treeview_even")
        bg_selected = self.get("treeview_selected")
        fg = self.get("text_primary")
        heading_bg = self.get("bg_tertiary")
        heading_fg = self.get("text_primary")
        style.configure("Treeview",
                        background=bg_even,
                        foreground=fg,
                        fieldbackground=bg_even,
                        rowheight=32,
                        font=("Segoe UI", 12))
        style.map("Treeview",
                  background=[("selected", bg_selected)],
                  foreground=[("selected", "#FFFFFF")])
        style.configure("Treeview.Heading",
                        background=heading_bg,
                        foreground=heading_fg,
                        font=("Segoe UI", 12, "bold"),
                        relief="flat")
        style.map("Treeview.Heading",
                  background=[("active", self.get("accent"))])
        tree.tag_configure("oddrow", background=bg_odd)
        tree.tag_configure("evenrow", background=bg_even)
        if show_grid:
            style.configure("Treeview", borderwidth=0)
        return style

    def get_matplotlib_style(self):
        return {
            "figure.facecolor": self.get("bg_primary"),
            "axes.facecolor": self.get("bg_secondary"),
            "axes.edgecolor": self.get("border"),
            "axes.labelcolor": self.get("text_primary"),
            "text.color": self.get("text_primary"),
            "xtick.color": self.get("text_secondary"),
            "ytick.color": self.get("text_secondary"),
            "grid.color": self.get("border"),
        }

    def get_accent(self):
        return self.get("accent")

    def toggle_theme(self):
        current = self._config.get("theme", "dark")
        new_mode = "light" if current == "dark" else "dark"
        self.apply_theme(new_mode)
