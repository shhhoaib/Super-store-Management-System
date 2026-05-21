import customtkinter as ctk
import os
from tkinter import ttk
from datetime import datetime, timedelta
from ui.base_screen import BaseScreen

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

KPI_COLORS = [
    {"bg": "#1a1a3a", "accent": "#6C63FF", "icon": "\U0001f4b0"},
    {"bg": "#1a2a1a", "accent": "#00BFA6", "icon": "\U0001f4ca"},
    {"bg": "#2a1a1a", "accent": "#FFA726", "icon": "\u26a0\ufe0f"},
    {"bg": "#1a1a2a", "accent": "#40C4FF", "icon": "\U0001f4e6"},
]


class DashboardScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._auto_refresh_id = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        p = self.managers["theme"].current if self.managers.get("theme") else {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=25, pady=(20, 5))
        header.grid_columnconfigure(0, weight=1)

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left")
        ctk.CTkLabel(title_frame, text="Dashboard", font=("Segoe UI", 26, "bold"),
                     text_color=p.get("text_primary", "#EAEAFF")).pack(anchor="w")
        self.date_label = ctk.CTkLabel(title_frame, text="", font=("Segoe UI", 12),
                                       text_color=p.get("text_muted", "#6B6B8A"))
        self.date_label.pack(anchor="w")

        ctk.CTkButton(header, text="\U0001f5d1  Restore", width=120,
                      fg_color="#E74C3C", hover_color="#c0392b",
                      corner_radius=8, font=("Segoe UI", 12),
                      command=self._confirm_restore).pack(side="right", padx=(0, 6))

        ctk.CTkButton(header, text="\U0001f504  Refresh", width=120,
                      fg_color=p.get("accent", "#6C63FF"),
                      hover_color=p.get("accent_hover", "#5a52e0"),
                      corner_radius=8, font=("Segoe UI", 12),
                      command=self.refresh).pack(side="right", padx=(0, 10))

        self.kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.kpi_frame.grid(row=1, column=0, sticky="ew", padx=25, pady=10)
        for i in range(4):
            self.kpi_frame.grid_columnconfigure(i, weight=1)
        self.kpi_cards = []
        kpi_config = [
            ("Today's Sales", "success", "0.00"),
            ("Transactions", "accent", "0"),
            ("Low Stock Items", "warning", "0"),
            ("Total Products", "info", "0"),
        ]
        for idx, (title, _, _) in enumerate(kpi_config):
            card = ctk.CTkFrame(self.kpi_frame, fg_color=KPI_COLORS[idx]["bg"],
                                corner_radius=14)
            card.grid(row=0, column=idx, sticky="nsew", padx=6, pady=6)
            border_frame = ctk.CTkFrame(card, fg_color=KPI_COLORS[idx]["accent"],
                                        height=4, corner_radius=2)
            border_frame.pack(fill="x", padx=0, pady=0)
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="both", expand=True, padx=16, pady=14)
            icon_label = ctk.CTkLabel(inner, text=KPI_COLORS[idx]["icon"],
                                      font=("Segoe UI", 28),
                                      text_color=KPI_COLORS[idx]["accent"])
            icon_label.pack(anchor="w")
            ctk.CTkLabel(inner, text=title, font=("Segoe UI", 11),
                         text_color=p.get("text_muted", "#6B6B8A"),
                         ).pack(anchor="w", pady=(2, 0))
            value_label = ctk.CTkLabel(inner, text="0",
                                       font=("Segoe UI", 30, "bold"),
                                       text_color=KPI_COLORS[idx]["accent"])
            value_label.pack(anchor="w", pady=(2, 0))
            self.kpi_cards.append({"label": value_label, "title": title,
                                   "theme_key": kpi_config[idx][1]})

        self.charts_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.charts_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=5)
        self.charts_frame.grid_columnconfigure(0, weight=3)
        self.charts_frame.grid_columnconfigure(1, weight=2)
        self.charts_frame.grid_rowconfigure(0, weight=1)

        self.chart_left = ctk.CTkFrame(self.charts_frame,
                                        fg_color=p.get("card_bg", "#1a1a34"),
                                        corner_radius=14)
        self.chart_left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(self.chart_left, text="Last 7 Days Sales",
                     font=("Segoe UI", 13, "bold"),
                     text_color=p.get("text_secondary", "#A0A0C0"),
                     ).pack(anchor="w", padx=16, pady=(12, 0))

        self.chart_right = ctk.CTkFrame(self.charts_frame,
                                         fg_color=p.get("card_bg", "#1a1a34"),
                                         corner_radius=14)
        self.chart_right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ctk.CTkLabel(self.chart_right, text="Sales by Category",
                     font=("Segoe UI", 13, "bold"),
                     text_color=p.get("text_secondary", "#A0A0C0"),
                     ).pack(anchor="w", padx=16, pady=(12, 0))

        self._chart_left_inner = ctk.CTkFrame(self.chart_left, fg_color="transparent")
        self._chart_left_inner.pack(fill="both", expand=True, padx=8, pady=4)
        self._chart_right_inner = ctk.CTkFrame(self.chart_right, fg_color="transparent")
        self._chart_right_inner.pack(fill="both", expand=True, padx=8, pady=4)

        if MATPLOTLIB_AVAILABLE:
            self._init_charts()
        else:
            ctk.CTkLabel(self._chart_left_inner, text="Install matplotlib for charts",
                         text_color="#7F8C8D").pack(expand=True)
            ctk.CTkLabel(self._chart_right_inner, text="Install matplotlib for charts",
                         text_color="#7F8C8D").pack(expand=True)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=3, column=0, sticky="nsew", padx=25, pady=5)
        bottom.grid_columnconfigure(0, weight=1)
        bottom.grid_columnconfigure(1, weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        low_stock_frame = ctk.CTkFrame(bottom, fg_color=p.get("card_bg", "#1a1a34"),
                                        corner_radius=14)
        low_stock_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(low_stock_frame, text="\u26a0\ufe0f  Low Stock Alerts",
                     font=("Segoe UI", 14, "bold"),
                     text_color=p.get("warning", "#FFA726"),
                     ).pack(pady=(12, 5), padx=16, anchor="w")
        self.low_stock_container = ctk.CTkScrollableFrame(
            low_stock_frame, fg_color="transparent", height=160)
        self.low_stock_container.pack(fill="both", expand=True, padx=12, pady=5)

        quick_actions_frame = ctk.CTkFrame(bottom, fg_color=p.get("card_bg", "#1a1a34"),
                                            corner_radius=14)
        quick_actions_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ctk.CTkLabel(quick_actions_frame, text="\u26a1  Quick Actions",
                     font=("Segoe UI", 14, "bold"),
                     text_color=p.get("accent", "#6C63FF"),
                     ).pack(pady=(12, 5), padx=16, anchor="w")
        for text, color, screen_name in [
            ("\U0001f4b3  New Sale", "#00BFA6", "billing"),
            ("\U0001f4e6  Add Product", "#6C63FF", "products"),
            ("\U0001f4c8  View Reports", "#A66CFF", "reports"),
        ]:
            btn = ctk.CTkButton(quick_actions_frame, text=text, fg_color=color,
                                hover_color=color, height=42, corner_radius=10,
                                font=("Segoe UI", 12, "bold"),
                                command=lambda s=screen_name: self.switch_to(s))
            btn.pack(pady=5, padx=20, fill="x")

    def _init_charts(self):
        self.fig_left, self.ax_left = plt.subplots(figsize=(6, 2.8), dpi=80)
        self.canvas_left = FigureCanvasTkAgg(self.fig_left,
                                              master=self._chart_left_inner)
        self.canvas_left.get_tk_widget().pack(fill="both", expand=True)
        self.fig_right, self.ax_right = plt.subplots(figsize=(4, 2.8), dpi=80)
        self.canvas_right = FigureCanvasTkAgg(self.fig_right,
                                               master=self._chart_right_inner)
        self.canvas_right.get_tk_widget().pack(fill="both", expand=True)

    def refresh(self):
        now = datetime.now()
        self.date_label.configure(text=now.strftime("%A, %d %B %Y"))
        try:
            pm = self.managers["product"]
            rm = self.managers["report"]
            daily = rm.get_daily_sales()
            low_stock = pm.get_low_stock_products()
            product_count = pm.get_products_count()
            today_sales = daily.get("total_revenue", 0)
            transactions = daily.get("total_sales_count", 0)
            self.kpi_cards[0]["label"].configure(
                text=self.format_currency(today_sales))
            self.kpi_cards[1]["label"].configure(text=str(transactions))
            self.kpi_cards[2]["label"].configure(text=str(len(low_stock)))
            self.kpi_cards[3]["label"].configure(text=str(product_count))
            for w in self.low_stock_container.winfo_children():
                w.destroy()
            if low_stock:
                for p in low_stock[:10]:
                    row = ctk.CTkFrame(self.low_stock_container,
                                        fg_color="transparent")
                    row.pack(fill="x", pady=2)
                    item_frame = ctk.CTkFrame(row, fg_color="#2a1a1a",
                                               corner_radius=8)
                    item_frame.pack(fill="x", padx=2, pady=1)
                    ctk.CTkLabel(item_frame, text=f"  {p['name']}",
                                 font=("Segoe UI", 12),
                                 text_color="#FF8A80").pack(side="left", padx=8, pady=6)
                    ctk.CTkLabel(item_frame,
                                 text=f"Stock: {p['quantity']} {p.get('unit', 'pcs')}",
                                 font=("Segoe UI", 11),
                                 text_color="#FFA726").pack(side="right", padx=8, pady=6)
            else:
                ctk.CTkLabel(self.low_stock_container, text="\u2714  All stock levels OK",
                             font=("Segoe UI", 13),
                             text_color="#00BFA6").pack(expand=True)
            if MATPLOTLIB_AVAILABLE:
                self._update_charts()
        except Exception as e:
            logger = self.managers.get("logger")
            if logger:
                logger.error(f"Dashboard refresh failed: {e}")
        if self._auto_refresh_id:
            self.after_cancel(self._auto_refresh_id)
        self._auto_refresh_id = self.after(60000, self.refresh)

    def _update_charts(self):
        try:
            rm = self.managers["report"]
            theme = self.managers.get("theme")
            mpl_style = theme.get_matplotlib_style() if theme else {}
            plt.rcParams.update(mpl_style)
            dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
                     for i in range(6, -1, -1)]
            sales_data = rm.get_sales_by_range(dates[0], dates[-1])
            sales_map = {s["date"]: s["revenue"] for s in sales_data}
            revenues = [sales_map.get(d, 0) for d in dates]
            labels = [(datetime.now() - timedelta(days=6 - i)).strftime("%a")
                      for i in range(7)]
            self.ax_left.clear()
            bars = self.ax_left.bar(labels, revenues, color="#6C63FF", width=0.6,
                                     edgecolor="#7B73FF", linewidth=1)
            self.ax_left.set_title("", fontsize=0)
            self.ax_left.set_ylabel("Revenue", fontsize=10, color="#A0A0C0")
            self.ax_left.tick_params(colors="#6B6B8A", labelsize=9)
            self.ax_left.spines["top"].set_visible(False)
            self.ax_left.spines["right"].set_visible(False)
            self.ax_left.spines["left"].set_color("#2a2a4a")
            self.ax_left.spines["bottom"].set_color("#2a2a4a")
            for bar, val in zip(bars, revenues):
                if val > 0:
                    self.ax_left.text(bar.get_x() + bar.get_width() / 2,
                                      bar.get_height(), f"{val:.0f}",
                                      ha="center", va="bottom", fontsize=8,
                                      color="#A0A0C0")
            self.canvas_left.draw()
            cat_sales = rm.get_sales_by_category()
            if cat_sales:
                cat_sales.sort(key=lambda x: x["total_revenue"], reverse=True)
                top = cat_sales[:5]
                other_sum = sum(c["total_revenue"] for c in cat_sales[5:])
                labels_pie = [c["category_name"] for c in top]
                values_pie = [c["total_revenue"] for c in top]
                if other_sum > 0:
                    labels_pie.append("Other")
                    values_pie.append(other_sum)
                colors_pie = ["#6C63FF", "#00BFA6", "#FFA726", "#FF5252",
                              "#A66CFF", "#40C4FF"]
                self.ax_right.clear()
                wedges, texts, autotexts = self.ax_right.pie(
                    values_pie, labels=None, autopct="%1.0f%%",
                    colors=colors_pie[:len(labels_pie)],
                    textprops={"color": "#EAEAFF", "fontsize": 8},
                    pctdistance=0.8,
                    wedgeprops={"linewidth": 2, "edgecolor": "#16162b"},
                )
                self.ax_right.set_title("", fontsize=0)
                if labels_pie:
                    self.ax_right.legend(
                        wedges, labels_pie, loc="lower center",
                        bbox_to_anchor=(0.5, -0.28), ncol=2,
                        fontsize=7, frameon=False,
                        labelcolor="#A0A0C0",
                    )
                self.canvas_right.draw()
        except Exception:
            pass

    def _confirm_restore(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Confirm Restore")
        dialog.geometry("400x220")
        dialog.transient(self)
        dialog.grab_set()
        dialog.focus_force()
        p = self.managers["theme"].current if self.managers.get("theme") else {}
        dialog.configure(fg_color=p.get("card_bg", "#1a1a34"))

        ctk.CTkLabel(dialog, text="\u26a0\ufe0f  Restore Factory Defaults",
                     font=("Segoe UI", 16, "bold"),
                     text_color="#FFA726", fg_color="transparent").pack(pady=(20, 5))
        ctk.CTkLabel(dialog,
                     text="This will erase ALL data (products, sales, customers,\n"
                          "suppliers, users, settings) and restore defaults.\n\n"
                          "This action cannot be undone!",
                     font=("Segoe UI", 12), text_color=p.get("text_muted", "#6B6B8A"),
                     fg_color="transparent", justify="center").pack(pady=8)

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=(10, 16))
        ctk.CTkButton(btn_frame, text="\u2716  Cancel",
                      fg_color="#7F8C8D", hover_color="#5a5a5a",
                      corner_radius=8, font=("Segoe UI", 12),
                      command=dialog.destroy).pack(side="left", padx=6, ipadx=10)
        ctk.CTkButton(btn_frame, text="\U0001f5d1  Restore Everything",
                      fg_color="#E74C3C", hover_color="#c0392b",
                      corner_radius=8, font=("Segoe UI", 12, "bold"),
                      command=lambda: self._do_restore(dialog)).pack(side="left", padx=6, ipadx=10)

    def _do_restore(self, dialog):
        try:
            app = self.managers.get("app")
            db = self.managers.get("db")
            cm = self.managers.get("config")

            if db:
                db.reset_all_data()
            if cm:
                cm.reset_to_defaults()

            if app:
                app.billing_manager.clear_cart()
                app.theme_manager.apply_theme()
                app._load_sidebar_logo(app._sidebar_logo_frame)
                app._update_status_bar()

            dialog.destroy()
            self.after(100, lambda: self.show_success("All data has been restored to factory defaults"))
            self.after(200, lambda: self.switch_to("dashboard"))
        except Exception as e:
            self.show_error(f"Restore failed: {str(e)}")

    def __del__(self):
        if self._auto_refresh_id:
            self.after_cancel(self._auto_refresh_id)
