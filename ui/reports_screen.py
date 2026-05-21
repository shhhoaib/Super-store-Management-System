import customtkinter as ctk
from tkinter import ttk
from datetime import datetime, timedelta
from ui.base_screen import BaseScreen

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

try:
    from tkcalendar import DateEntry
    DATE_PICKER_AVAILABLE = True
except ImportError:
    DATE_PICKER_AVAILABLE = False


class ReportsScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._current_report = "Daily Summary"
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        sidebar = ctk.CTkFrame(self, fg_color="#1a1a2e", width=200, corner_radius=10)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(20, 5), pady=10)
        sidebar.grid_propagate(False)
        ctk.CTkLabel(sidebar, text="Reports", font=("Segoe UI", 18, "bold"),
                     text_color="#ECF0F1").pack(pady=(15, 10))
        self._report_btns = {}
        for report in ["Daily Summary", "Sales by Date Range", "Top Selling Products",
                        "Sales by Category", "Cashier Performance", "Inventory Value",
                        "Payment Methods"]:
            btn = ctk.CTkButton(sidebar, text=report, anchor="w",
                                fg_color="transparent", hover_color="#2a2a3e",
                                command=lambda r=report: self._select_report(r))
            btn.pack(fill="x", padx=10, pady=2)
            self._report_btns[report] = btn
        self.main_area = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=(5, 20), pady=10)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(2, weight=1)
        self._select_report("Daily Summary")

    def _select_report(self, report):
        self._current_report = report
        for name, btn in self._report_btns.items():
            btn.configure(fg_color="#2D9CDB" if name == report else "transparent",
                          text_color="#FFFFFF" if name == report else "#BDC3C7")
        self._build_filters()
        self._generate_report()

    def _build_filters(self):
        for w in self.main_area.winfo_children():
            w.destroy()
        filter_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        filter_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        ctk.CTkLabel(filter_frame, text=self._current_report,
                     font=("Segoe UI", 20, "bold"), text_color="#ECF0F1").pack(side="left")
        self._filter_widgets = {}
        f2 = ctk.CTkFrame(self.main_area, fg_color="transparent")
        f2.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        is_range = self._current_report in ("Sales by Date Range", "Cashier Performance",
                                             "Top Selling Products")
        today = datetime.now()
        if DATE_PICKER_AVAILABLE:
            if is_range:
                self._filter_widgets["start"] = DateEntry(f2, width=12, borderwidth=2,
                                                          year=today.year, month=today.month)
                self._filter_widgets["start"].pack(side="left", padx=2)
                ctk.CTkLabel(f2, text="to").pack(side="left", padx=2)
                self._filter_widgets["end"] = DateEntry(f2, width=12, borderwidth=2,
                                                        year=today.year, month=today.month)
                self._filter_widgets["end"].pack(side="left", padx=2)
            else:
                self._filter_widgets["date"] = DateEntry(f2, width=12, borderwidth=2,
                                                         year=today.year, month=today.month)
                self._filter_widgets["date"].pack(side="left", padx=2)
        else:
            if is_range:
                ctk.CTkLabel(f2, text="From:").pack(side="left", padx=2)
                self._filter_widgets["start"] = ctk.CTkEntry(f2, width=100)
                self._filter_widgets["start"].insert(0, (today - timedelta(days=30)).strftime("%Y-%m-%d"))
                self._filter_widgets["start"].pack(side="left", padx=2)
                ctk.CTkLabel(f2, text="To:").pack(side="left", padx=2)
                self._filter_widgets["end"] = ctk.CTkEntry(f2, width=100)
                self._filter_widgets["end"].insert(0, today.strftime("%Y-%m-%d"))
                self._filter_widgets["end"].pack(side="left", padx=2)
            else:
                ctk.CTkLabel(f2, text="Date:").pack(side="left", padx=2)
                self._filter_widgets["date"] = ctk.CTkEntry(f2, width=120)
                self._filter_widgets["date"].insert(0, today.strftime("%Y-%m-%d"))
                self._filter_widgets["date"].pack(side="left", padx=2)
        ctk.CTkButton(f2, text="Generate", command=self._generate_report,
                      fg_color="#2D9CDB").pack(side="left", padx=5)
        ctk.CTkButton(f2, text="Export CSV", command=self._export_csv,
                      fg_color="#7F8C8D").pack(side="left", padx=2)
        ctk.CTkButton(f2, text="Export PDF", command=self._export_pdf,
                      fg_color="#8E44AD").pack(side="left", padx=2)
        self._report_content = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        self._report_content.grid(row=2, column=0, sticky="nsew", padx=20, pady=5)

    def _get_date_params(self):
        is_range = self._current_report in ("Sales by Date Range", "Cashier Performance",
                                             "Top Selling Products")
        if is_range:
            try:
                start = self._filter_widgets["start"].get()
            except AttributeError:
                start = self._filter_widgets["start"].get()
            try:
                end = self._filter_widgets["end"].get()
            except AttributeError:
                end = self._filter_widgets["end"].get()
            return start, end
        else:
            try:
                date = self._filter_widgets["date"].get()
            except AttributeError:
                date = self._filter_widgets["date"].get()
            return date, None

    def _generate_report(self):
        for w in self._report_content.winfo_children():
            w.destroy()
        rm = self.managers["report"]
        try:
            if self._current_report == "Daily Summary":
                date, _ = self._get_date_params()
                data = rm.get_daily_sales(date)
                self._show_kpi_row(data)
                hourly = rm.get_hourly_sales(date)
                if hourly and MATPLOTLIB_AVAILABLE:
                    self._show_bar_chart(
                        [f"{h['hour']:02d}:00" for h in hourly],
                        [h["revenue"] for h in hourly],
                        "Hourly Sales Distribution",
                    )
                self._show_table(data)
            elif self._current_report == "Sales by Date Range":
                start, end = self._get_date_params()
                data = rm.get_sales_by_range(start, end)
                if data:
                    if MATPLOTLIB_AVAILABLE:
                        self._show_line_chart(
                            [d["date"] for d in data],
                            [d["revenue"] for d in data],
                            "Revenue Trend",
                        )
                    self._show_data_table(data)
            elif self._current_report == "Top Selling Products":
                start, end = self._get_date_params()
                data = rm.get_top_products(10, start, end)
                if data:
                    if MATPLOTLIB_AVAILABLE:
                        names = [d["product_name"][:15] for d in data]
                        revs = [d["total_revenue"] for d in data]
                        self._show_bar_chart(names, revs, "Top Products by Revenue",
                                             horizontal=True)
                    self._show_data_table(data)
            elif self._current_report == "Sales by Category":
                start, end = self._get_date_params()
                data = rm.get_sales_by_category(start, end)
                if data:
                    if MATPLOTLIB_AVAILABLE:
                        self._show_pie_chart(
                            [d["category_name"] for d in data],
                            [d["total_revenue"] for d in data],
                        )
                    total_rev = sum(d["total_revenue"] for d in data)
                    for d in data:
                        d["share"] = f"{(d['total_revenue'] / total_rev * 100):.1f}%" if total_rev else "0%"
                    self._show_data_table(data)
            elif self._current_report == "Cashier Performance":
                start, end = self._get_date_params()
                data = rm.get_cashier_performance(start, end)
                if data:
                    if MATPLOTLIB_AVAILABLE:
                        self._show_bar_chart(
                            [d["cashier_name"] for d in data],
                            [d["total_revenue"] for d in data],
                            "Cashier Performance",
                        )
                    self._show_data_table(data)
            elif self._current_report == "Inventory Value":
                im = self.managers["inventory"]
                data = im.get_inventory_value_by_category()
                if data:
                    self._show_data_table(data)
            elif self._current_report == "Payment Methods":
                start, end = self._get_date_params()
                data = rm.get_payment_methods_summary(start, end)
                if data:
                    if MATPLOTLIB_AVAILABLE:
                        self._show_pie_chart(
                            [d["payment_method"] for d in data],
                            [d["total_amount"] for d in data],
                        )
                    self._show_data_table(data)
        except Exception as e:
            ctk.CTkLabel(self._report_content, text=f"Error: {str(e)}",
                         text_color="#E74C3C").pack(pady=20)

    def _show_kpi_row(self, data):
        frame = ctk.CTkFrame(self._report_content, fg_color="transparent")
        frame.pack(fill="x", pady=5)
        for i, (key, label, color) in enumerate([
            ("total_sales_count", "Sales", "#2D9CDB"),
            ("total_revenue", "Revenue", "#27AE60"),
            ("total_discount", "Discount", "#F39C12"),
            ("total_tax", "Tax", "#8E44AD"),
            ("net_revenue", "Net Revenue", "#2D9CDB"),
        ]):
            card = ctk.CTkFrame(frame, fg_color="#2a2a3e", border_color=color, border_width=2)
            card.grid(row=0, column=i, sticky="nsew", padx=3)
            frame.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 10),
                         text_color="#7F8C8D").pack(pady=(8, 0))
            val = data.get(key, 0)
            text = self.format_currency(val) if "revenue" in key or "tax" in key or "discount" in key else str(val)
            ctk.CTkLabel(card, text=text, font=("Segoe UI", 16, "bold"),
                         text_color="#ECF0F1").pack(pady=(0, 8))

    def _show_data_table(self, data):
        if not data:
            ctk.CTkLabel(self._report_content, text="No data available",
                         text_color="#7F8C8D").pack(pady=20)
            return
        frame = ctk.CTkFrame(self._report_content, fg_color="transparent")
        frame.pack(fill="both", expand=True, pady=5)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        columns = list(data[0].keys())
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        for row_data in data:
            tree.insert("", "end", values=list(row_data.values()))

    def _show_bar_chart(self, labels, values, title, horizontal=False):
        fig, ax = plt.subplots(figsize=(8, 3), dpi=80)
        theme = self.managers.get("theme")
        if theme:
            plt.rcParams.update(theme.get_matplotlib_style())
        if horizontal:
            ax.barh(labels, values, color="#2D9CDB")
        else:
            ax.bar(labels, values, color="#2D9CDB")
        ax.set_title(title, fontsize=12, color="#ECF0F1")
        ax.tick_params(colors="#7F8C8D", labelsize=9)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self._report_content)
        canvas.get_tk_widget().pack(fill="x", pady=10)
        canvas.draw()

    def _show_line_chart(self, labels, values, title):
        fig, ax = plt.subplots(figsize=(8, 3), dpi=80)
        theme = self.managers.get("theme")
        if theme:
            plt.rcParams.update(theme.get_matplotlib_style())
        ax.plot(labels, values, color="#2D9CDB", marker="o", linewidth=2)
        ax.fill_between(labels, values, alpha=0.1, color="#2D9CDB")
        ax.set_title(title, fontsize=12, color="#ECF0F1")
        ax.tick_params(colors="#7F8C8D", labelsize=9)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self._report_content)
        canvas.get_tk_widget().pack(fill="x", pady=10)
        canvas.draw()

    def _show_pie_chart(self, labels, values):
        fig, ax = plt.subplots(figsize=(5, 4), dpi=80)
        theme = self.managers.get("theme")
        if theme:
            plt.rcParams.update(theme.get_matplotlib_style())
        colors_pie = ["#2D9CDB", "#27AE60", "#F39C12", "#E74C3C", "#8E44AD", "#95A5A6"]
        wedges, texts, autotexts = ax.pie(
            values, labels=None, autopct="%1.0f%%",
            colors=colors_pie[:len(labels)],
            textprops={"color": "#ECF0F1", "fontsize": 9},
        )
        ax.legend(wedges, labels, loc="lower center", bbox_to_anchor=(0.5, -0.2),
                  ncol=2, fontsize=8, frameon=False, labelcolor="#ECF0F1")
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self._report_content)
        canvas.get_tk_widget().pack(fill="x", pady=10)
        canvas.draw()

    def _show_table(self, data):
        pass

    def _export_csv(self):
        from tkinter import filedialog
        from utils.csv_exporter import export_csv
        rm = self.managers["report"]
        filepath = filedialog.asksaveasfilename(defaultextension=".csv",
                                                 filetypes=[("CSV", "*.csv")])
        if not filepath:
            return
        try:
            start, end = self._get_date_params()
            if self._current_report == "Daily Summary":
                data = [rm.get_daily_sales(start)]
            elif self._current_report == "Sales by Date Range":
                data = rm.get_sales_by_range(start, end)
            elif self._current_report == "Top Selling Products":
                data = rm.get_top_products(50, start, end)
            elif self._current_report == "Sales by Category":
                data = rm.get_sales_by_category(start, end)
            elif self._current_report == "Cashier Performance":
                data = rm.get_cashier_performance(start, end)
            elif self._current_report == "Payment Methods":
                data = rm.get_payment_methods_summary(start, end)
            elif self._current_report == "Inventory Value":
                im = self.managers["inventory"]
                data = im.get_inventory_value_by_category()
            else:
                data = []
            if export_csv(data, filepath):
                self.show_success("CSV exported successfully")
            else:
                self.show_error("No data to export")
        except Exception as e:
            self.show_error(str(e))

    def _export_pdf(self):
        from tkinter import filedialog
        pdf_gen = self.managers.get("pdf_gen")
        if not pdf_gen:
            self.show_error("PDF Generator not available")
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".pdf",
                                                 filetypes=[("PDF", "*.pdf")])
        if not filepath:
            return
        try:
            rm = self.managers["report"]
            start, end = self._get_date_params()
            if self._current_report == "Daily Summary":
                data = {"data": [rm.get_daily_sales(start)]}
            elif self._current_report == "Sales by Date Range":
                data = {"data": rm.get_sales_by_range(start, end)}
            elif self._current_report == "Top Selling Products":
                data = {"data": rm.get_top_products(50, start, end)}
            elif self._current_report == "Sales by Category":
                data = {"data": rm.get_sales_by_category(start, end)}
            elif self._current_report == "Cashier Performance":
                data = {"data": rm.get_cashier_performance(start, end)}
            elif self._current_report == "Payment Methods":
                data = {"data": rm.get_payment_methods_summary(start, end)}
            elif self._current_report == "Inventory Value":
                im = self.managers["inventory"]
                data = {"data": im.get_inventory_value_by_category()}
            else:
                data = {"data": []}
            ok = pdf_gen.generate_sales_report(data, filepath, self._current_report)
            if ok:
                self.show_success("PDF exported")
            else:
                self.show_error("PDF generation failed")
        except Exception as e:
            self.show_error(str(e))
