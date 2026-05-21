import customtkinter as ctk
from tkinter import ttk, Menu
from ui.base_screen import BaseScreen


class InventoryScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        ctk.CTkLabel(header, text="Inventory", font=("Segoe UI", 24, "bold"),
                     text_color="#ECF0F1").pack(side="left")
        self.kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.kpi_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        for i in range(3):
            self.kpi_frame.grid_columnconfigure(i, weight=1)
        self._kpi_vals = {}
        for idx, (title, color) in enumerate([
            ("Total SKUs", "#2D9CDB"),
            ("Low/Out Stock", "#E74C3C"),
            ("Inventory Value", "#27AE60"),
        ]):
            card = ctk.CTkFrame(self.kpi_frame, fg_color="#1a1a2e",
                                border_color=color, border_width=2)
            card.grid(row=0, column=idx, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(card, text=title, font=("Segoe UI", 12),
                         text_color="#7F8C8D").pack(pady=(15, 0))
            val = ctk.CTkLabel(card, text="0", font=("Segoe UI", 24, "bold"),
                               text_color="#ECF0F1")
            val.pack(pady=(0, 15))
            self._kpi_vals[title] = val
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=2, column=0, sticky="ew", padx=20, pady=5)
        toolbar.grid_columnconfigure(3, weight=1)
        cats = self.managers["category"].get_all_categories()
        cat_names = ["All"] + [c["name"] for c in cats]
        self._cat_filter = ctk.CTkOptionMenu(toolbar, values=cat_names,
                                              command=lambda v: self._refresh_tab1())
        self._cat_filter.grid(row=0, column=0, padx=2)
        self._status_filter = ctk.CTkOptionMenu(toolbar, values=["All", "OK", "LOW", "OUT"],
                                                 command=lambda v: self._refresh_tab1())
        self._status_filter.grid(row=0, column=1, padx=2)
        self._search_var = ctk.StringVar()
        self._search_var.trace("w", lambda *a: self._refresh_tab1())
        ctk.CTkEntry(toolbar, textvariable=self._search_var,
                     placeholder_text="Search name/barcode...", width=200).grid(row=0, column=2, padx=2)
        ctk.CTkButton(toolbar, text="\U0001f50d", width=32,
                      fg_color="#6C63FF", corner_radius=6,
                      command=self._scan_barcode_search).grid(row=0, column=3, padx=1)
        ctk.CTkButton(toolbar, text="Export CSV", command=self._export_csv,
                      fg_color="#7F8C8D").grid(row=0, column=4, padx=2)
        ctk.CTkButton(toolbar, text="Bulk Price Update", command=self._bulk_price_dialog,
                      fg_color="#F39C12").grid(row=0, column=5, padx=2)
        self.tabview = ctk.CTkTabview(self, fg_color="#1a1a2e")
        self.tabview.grid(row=3, column=0, sticky="nsew", padx=20, pady=5)
        self.tab1 = self.tabview.add("Stock Status")
        self.tab2 = self.tabview.add("Stock Log")
        self._build_tab1()
        self._build_tab2()

    def _build_tab1(self):
        self.tab1.grid_columnconfigure(0, weight=1)
        self.tab1.grid_rowconfigure(0, weight=1)
        columns = ("Product", "Category", "Barcode", "Qty", "Min Stock", "Unit", "Status", "Value")
        self.status_tree = ttk.Treeview(self.tab1, columns=columns,
                                        show="headings", selectmode="browse")
        for col in columns:
            self.status_tree.heading(col, text=col)
        self.status_tree.column("Product", width=180)
        self.status_tree.column("Category", width=100)
        self.status_tree.column("Barcode", width=100)
        self.status_tree.column("Qty", width=60)
        self.status_tree.column("Min Stock", width=70)
        self.status_tree.column("Unit", width=50)
        self.status_tree.column("Status", width=60)
        self.status_tree.column("Value", width=80)
        scroll = ttk.Scrollbar(self.tab1, orient="vertical", command=self.status_tree.yview)
        self.status_tree.configure(yscrollcommand=scroll.set)
        self.status_tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.status_tree.bind("<Double-1>", lambda e: self._quick_add_stock_dialog())
        self.status_tree.bind("<Button-3>", self._context_menu)
        self._inv_context = Menu(self, tearoff=0)
        self._inv_context.add_command(label="Add Stock", command=self._quick_add_stock_dialog)
        self._inv_context.add_command(label="Set Min Stock", command=self._set_min_stock_dialog)
        self._inv_context.add_command(label="View History", command=self._view_history)

    def _build_tab2(self):
        self.tab2.grid_columnconfigure(0, weight=1)
        self.tab2.grid_rowconfigure(0, weight=1)
        columns = ("Date", "Product", "Category", "Type", "Change", "Before", "After", "Note", "Staff")
        self.log_tree = ttk.Treeview(self.tab2, columns=columns,
                                     show="headings", selectmode="browse")
        for col in columns:
            self.log_tree.heading(col, text=col)
        widths = [140, 150, 100, 80, 60, 60, 60, 150, 100]
        for col, w in zip(columns, widths):
            self.log_tree.column(col, width=w)
        scroll = ttk.Scrollbar(self.tab2, orient="vertical", command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=scroll.set)
        self.log_tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def refresh(self):
        self._refresh_kpi()
        self._refresh_tab1()
        self._refresh_tab2()

    def _refresh_kpi(self):
        im = self.managers["inventory"]
        summary = im.get_stock_summary()
        self._kpi_vals["Total SKUs"].configure(text=str(summary["total_products"]))
        alert_count = summary["out_of_stock"] + summary["low_stock"]
        self._kpi_vals["Low/Out Stock"].configure(text=str(alert_count))
        self._kpi_vals["Inventory Value"].configure(
            text=self.format_currency(summary["total_inventory_value"]))

    def _scan_barcode_search(self):
        scanner = self.managers.get("barcode")
        if not scanner or not scanner.is_available():
            from tkinter import simpledialog
            barcode = simpledialog.askstring("Search by Barcode",
                                              "Enter barcode to search:", parent=self)
            if barcode:
                self._search_var.set(barcode)
            return
        from tkinter import simpledialog
        barcode = simpledialog.askstring("Scan Barcode",
                                          "Scan or type barcode:", parent=self)
        if barcode:
            self._search_var.set(barcode)

    def _refresh_tab1(self):
        im = self.managers["inventory"]
        items = im.get_stock_status()
        cat = self._cat_filter.get()
        status = self._status_filter.get()
        query = self._search_var.get().strip().lower()
        filtered = []
        for item in items:
            if cat != "All" and item.get("category_name", "") != cat:
                continue
            if status != "All" and item.get("status", "") != status:
                continue
            if query and query not in item["name"].lower():
                continue
            filtered.append(item)
        for row in self.status_tree.get_children():
            self.status_tree.delete(row)
        for item in filtered:
            status_text = item.get("status", "")
            tags = (status_text,)
            value = item["quantity"] * item["selling_price"]
            self.status_tree.insert("", "end", values=(
                item["name"],
                item.get("category_name", ""),
                item.get("barcode", ""),
                item["quantity"],
                item["min_stock"],
                item["unit"],
                status_text,
                self.format_currency(value),
            ), tags=tags)
        self.status_tree.tag_configure("OUT", foreground="#E74C3C")
        self.status_tree.tag_configure("LOW", foreground="#F39C12")
        self.status_tree.tag_configure("OK", foreground="#27AE60")

    def _refresh_tab2(self):
        im = self.managers["inventory"]
        log = im.get_stock_log(days=30)
        for row in self.log_tree.get_children():
            self.log_tree.delete(row)
        for entry in log:
            self.log_tree.insert("", "end", values=(
                entry.get("created_at", "")[:19],
                entry.get("product_name", ""),
                "",
                entry.get("change_type", ""),
                f"{entry.get('quantity_change', 0):+.0f}",
                entry.get("quantity_before", ""),
                entry.get("quantity_after", ""),
                entry.get("note", ""),
                entry.get("user_name", ""),
            ))

    def _context_menu(self, event):
        item = self.status_tree.identify_row(event.y)
        if item:
            self.status_tree.selection_set(item)
            try:
                self._inv_context.tk_popup(event.x_root, event.y_root)
            finally:
                self._inv_context.grab_release()

    def _quick_add_stock_dialog(self):
        sel = self.status_tree.selection()
        if not sel:
            return
        values = self.status_tree.item(sel[0], "values")
        product_name = values[0]
        im = self.managers["inventory"]
        pm = self.managers["product"]
        products = pm.search_products(product_name)
        if not products:
            return
        product_id = products[0]["id"]
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Stock")
        dialog.geometry("350x200")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {product_name}",
                     font=("Segoe UI", 14, "bold")).pack(pady=10)
        ctk.CTkLabel(dialog, text="Quantity:").pack()
        qty = ctk.CTkEntry(dialog)
        qty.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Note:").pack()
        note = ctk.CTkEntry(dialog)
        note.pack(pady=5, padx=20, fill="x")

        def do():
            try:
                q = float(qty.get())
                if q <= 0:
                    raise ValueError("Must be positive")
                user = self.managers["auth"].get_current_user()
                im.add_stock(product_id, q, note.get(), user["id"] if user else None)
                dialog.destroy()
                self.refresh()
                self.show_success("Stock added")
            except Exception as e:
                self.show_error(str(e))

        ctk.CTkButton(dialog, text="Add", command=do,
                      fg_color="#27AE60").pack(pady=15, padx=20, fill="x")

    def _set_min_stock_dialog(self):
        sel = self.status_tree.selection()
        if not sel:
            return
        values = self.status_tree.item(sel[0], "values")
        product_name = values[0]
        dialog = ctk.CTkToplevel(self)
        dialog.title("Set Min Stock")
        dialog.geometry("350x150")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {product_name}",
                     font=("Segoe UI", 14, "bold")).pack(pady=10)
        ctk.CTkLabel(dialog, text="New Min Stock:").pack()
        entry = ctk.CTkEntry(dialog)
        entry.insert(0, values[4])
        entry.pack(pady=5, padx=20, fill="x")

        def do():
            try:
                pm = self.managers["product"]
                pm.update_product(pm.search_products(product_name)[0]["id"],
                                  min_stock=float(entry.get()))
                dialog.destroy()
                self.refresh()
                self.show_success("Updated")
            except Exception as e:
                self.show_error(str(e))

        ctk.CTkButton(dialog, text="Save", command=do,
                      fg_color="#2D9CDB").pack(pady=15, padx=20, fill="x")

    def _view_history(self):
        sel = self.status_tree.selection()
        if not sel:
            return
        values = self.status_tree.item(sel[0], "values")
        product_name = values[0]
        im = self.managers["inventory"]
        pm = self.managers["product"]
        products = pm.search_products(product_name)
        if not products:
            return
        log = im.get_stock_log(product_id=products[0]["id"], days=365)
        if not log:
            self.show_success("No history")
            return
        msg = "\n".join(
            f"{l['created_at'][:16]} | {l['change_type']:10s} | {l['quantity_change']:+5.0f} | {l.get('note', '')}"
            for l in log[:50]
        )
        from tkinter import messagebox
        messagebox.showinfo("Stock History", msg)

    def _bulk_price_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Bulk Price Update")
        dialog.geometry("400x300")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Category:").pack(pady=(15, 2), padx=20, anchor="w")
        cats = self.managers["category"].get_all_categories()
        cat_menu = ctk.CTkOptionMenu(dialog, values=[c["name"] for c in cats])
        cat_menu.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Percentage Change (e.g. 10 for +10%, -5 for -5%):").pack(
            pady=(5, 2), padx=20, anchor="w")
        pct_entry = ctk.CTkEntry(dialog)
        pct_entry.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Apply to:").pack(pady=(5, 2), padx=20, anchor="w")
        price_type = ctk.CTkSegmentedButton(dialog, values=["Selling", "Purchase", "Both"])
        price_type.set("Selling")
        price_type.pack(pady=5, padx=20, fill="x")
        result_label = ctk.CTkLabel(dialog, text="", text_color="#F39C12")
        result_label.pack()

        def preview():
            try:
                pct = float(pct_entry.get())
                cat_name = cat_menu.get()
                cat_id = None
                for c in cats:
                    if c["name"] == cat_name:
                        cat_id = c["id"]
                        break
                im = self.managers["inventory"]
                count = im.bulk_price_update(cat_id, pct, price_type.get().lower())
                result_label.configure(text=f"Updated {count} products")
                self.refresh()
                dialog.destroy()
            except Exception as e:
                result_label.configure(text=str(e))

        ctk.CTkButton(dialog, text="Apply", command=preview,
                      fg_color="#F39C12").pack(pady=15, padx=20, fill="x")

    def _export_csv(self):
        from tkinter import filedialog
        from utils.csv_exporter import export_csv
        filepath = filedialog.asksaveasfilename(defaultextension=".csv",
                                                 filetypes=[("CSV", "*.csv")])
        if not filepath:
            return
        im = self.managers["inventory"]
        items = im.get_stock_status()
        try:
            if export_csv(items, filepath):
                self.show_success("CSV exported successfully")
            else:
                self.show_error("No data to export")
        except Exception as e:
            self.show_error(str(e))
