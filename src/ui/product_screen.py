import customtkinter as ctk
from tkinter import ttk, messagebox, Menu
from ui.base_screen import BaseScreen


class ProductScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._search_timer = None
        self._current_category_filter = None
        self._sort_column = None
        self._sort_asc = True
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        toolbar.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(toolbar, text="Products", font=("Segoe UI", 24, "bold"),
                     text_color="#ECF0F1").grid(row=0, column=0, padx=(0, 20))
        self.search_var = ctk.StringVar()
        self.search_var.trace("w", self._on_search_debounce)
        search_entry = ctk.CTkEntry(toolbar, placeholder_text="Search products...",
                                    textvariable=self.search_var, width=250)
        search_entry.grid(row=0, column=1, padx=5)
        self.category_filter = ctk.CTkOptionMenu(toolbar, values=["All Categories"],
                                                  command=self._on_category_filter)
        self.category_filter.grid(row=0, column=2, padx=5, sticky="w")
        ctk.CTkButton(toolbar, text="Add Product", command=self._add_product_dialog,
                      fg_color="#2D9CDB").grid(row=0, column=3, padx=5)
        ctk.CTkButton(toolbar, text="Quick Edit", command=self._quick_edit_dialog,
                      fg_color="#27AE60").grid(row=0, column=4, padx=5)
        ctk.CTkButton(toolbar, text="Categories", command=lambda: self.switch_to("categories"),
                      fg_color="#8E44AD").grid(row=0, column=5, padx=5)
        ctk.CTkButton(toolbar, text="Export CSV", command=self._export_csv,
                      fg_color="#7F8C8D").grid(row=0, column=6, padx=5)
        stats_bar = ctk.CTkFrame(self, fg_color="transparent")
        stats_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        self.stats_label = ctk.CTkLabel(stats_bar, text="", font=("Segoe UI", 12),
                                        text_color="#7F8C8D")
        self.stats_label.pack(side="left")
        table_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=20, pady=5)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        columns = ("ID", "Name", "Category", "Barcode", "Buy Price", "Sell Price",
                   "Stock", "Unit", "Supplier", "Status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 selectmode="browse")
        col_widths = [50, 200, 100, 100, 90, 90, 70, 60, 130, 80]
        for col, w in zip(columns, col_widths):
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=w, minwidth=w)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda e: self._edit_product_dialog())
        self.tree.bind("<Button-3>", self._show_context_menu)
        self.context_menu = Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Full Details", command=self._edit_product_dialog)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Edit Selling Price", command=self._edit_price_dialog)
        self.context_menu.add_command(label="Edit Purchase Price", command=self._edit_purchase_price_dialog)
        self.context_menu.add_command(label="Edit Quantity", command=self._edit_quantity_dialog)
        self.context_menu.add_command(label="Change Category", command=self._change_category_dialog)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Add Stock", command=self._quick_add_stock)
        self.context_menu.add_command(label="View Stock Log", command=self._view_stock_log)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Product", command=self._delete_product)

    def refresh(self):
        pm = self.managers["product"]
        cm = self.managers["category"]
        cats = cm.get_all_categories()
        values = ["All Categories"] + [c["name"] for c in cats]
        self.category_filter.configure(values=values)
        self.category_filter.set("All Categories")
        self._current_category_filter = None
        self._load_products()

    def _load_products(self):
        pm = self.managers["product"]
        cat_id = self._current_category_filter
        products = pm.get_all_products(category_id=cat_id)
        self._populate_table(products)

    def _populate_table(self, products):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in products:
            qty = p["quantity"]
            min_stk = p["min_stock"]
            if qty == 0:
                status = "OUT"
            elif qty <= min_stk:
                status = "LOW"
            else:
                status = "OK"
            values = (
                p["id"], p["name"], p.get("category_name", ""),
                p.get("barcode", ""),
                self.format_currency(p["purchase_price"]),
                self.format_currency(p["selling_price"]),
                f"{qty} {p['unit']}",
                p["unit"],
                p.get("supplier_name", ""),
                status,
            )
            tags = ()
            row_id = self.tree.insert("", "end", values=values, tags=tags)
            self.tree.item(row_id, tags=(status,))
        self.tree.tag_configure("OUT", foreground="#E74C3C")
        self.tree.tag_configure("LOW", foreground="#F39C12")
        self.tree.tag_configure("OK", foreground="#27AE60")
        low_count = sum(1 for p in products
                        if p["quantity"] <= p["min_stock"])
        self.stats_label.configure(
            text=f"Total: {len(products)} products  |  Low stock: {low_count}"
        )

    def _on_search_debounce(self, *args):
        if self._search_timer:
            self.after_cancel(self._search_timer)
        self._search_timer = self.after(300, self._apply_filters)

    def _on_category_filter(self, value):
        if value == "All Categories":
            self._current_category_filter = None
        else:
            cm = self.managers["category"]
            cats = cm.get_all_categories()
            match = [c for c in cats if c["name"] == value]
            self._current_category_filter = match[0]["id"] if match else None
        self._apply_filters()

    def _apply_filters(self):
        pm = self.managers["product"]
        query = self.search_var.get().strip()
        cat_id = self._current_category_filter
        if query:
            products = pm.search_products(query, category_id=cat_id)
        else:
            products = pm.get_all_products(category_id=cat_id)
        self._populate_table(products)

    def _sort_by(self, col):
        if self._sort_column == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_column = col
            self._sort_asc = True
        items = self.tree.get_children()
        col_idx = self.tree["columns"].index(col)
        data = []
        for item in items:
            val = self.tree.item(item, "values")[col_idx]
            try:
                val = float(val.replace("Rs. ", "").replace(",", ""))
            except (ValueError, AttributeError):
                pass
            data.append((val, item))
        data.sort(key=lambda x: x[0], reverse=not self._sort_asc)
        for idx, (_, item) in enumerate(data):
            self.tree.move(item, "", idx)

    def _show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            try:
                self.context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self.context_menu.grab_release()

    def _add_product_dialog(self):
        ProductDialog(self, self.managers, None)

    def _edit_product_dialog(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a product")
            return
        values = self.tree.item(selected[0], "values")
        product_id = int(values[0])
        ProductDialog(self, self.managers, product_id)

    def _delete_product(self):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        product_id = int(values[0])
        name = values[1]
        if self.show_confirm(f"Delete product '{name}'?"):
            try:
                pm = self.managers["product"]
                pm.delete_product(product_id)
                logger = self.managers.get("logger")
                if logger:
                    user = self.managers["auth"].get_current_user()
                    logger.audit(user["id"], "DELETE_PRODUCT", "product", product_id, f"Deleted {name}")
                self.show_success("Product deleted")
                self.refresh()
            except Exception as e:
                self.show_error(str(e))

    def _view_stock_log(self):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        product_id = int(values[0])
        im = self.managers["inventory"]
        log = im.get_stock_log(product_id=product_id, days=365)
        if not log:
            self.show_success("No stock log entries found")
            return
        msg = "\n".join(
            f"{l['created_at'][:16]} | {l['change_type']:10s} | {l['quantity_change']:+5.0f} | {l.get('note', '')}"
            for l in log[:50]
        )
        messagebox.showinfo("Stock Log", msg)

    def _quick_add_stock(self):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        product_id = int(values[0])
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Stock")
        dialog.geometry("350x200")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {values[1]}",
                     font=("Segoe UI", 14, "bold")).pack(pady=10)
        ctk.CTkLabel(dialog, text="Quantity to add:").pack()
        qty_entry = ctk.CTkEntry(dialog)
        qty_entry.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Note (optional):").pack()
        note_entry = ctk.CTkEntry(dialog)
        note_entry.pack(pady=5, padx=20, fill="x")

        def do_add():
            try:
                qty = float(qty_entry.get())
                if qty <= 0:
                    raise ValueError("Quantity must be positive")
                im = self.managers["inventory"]
                user = self.managers["auth"].get_current_user()
                im.add_stock(product_id, qty, note_entry.get(), user["id"] if user else None)
                dialog.destroy()
                self.show_success("Stock added")
                self.refresh()
            except Exception as e:
                self.show_error(str(e))

        ctk.CTkButton(dialog, text="Add Stock", command=do_add,
                      fg_color="#27AE60").pack(pady=15, padx=20, fill="x")

    def _get_selected_product(self):
        sel = self.tree.selection()
        if not sel:
            self.show_error("Please select a product")
            return None
        values = self.tree.item(sel[0], "values")
        return int(values[0]), values[1]

    def _edit_price_dialog(self):
        product_info = self._get_selected_product()
        if not product_info:
            return
        product_id, name = product_info
        pm = self.managers["product"]
        p = pm.get_product_by_id(product_id)
        if not p:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Edit Selling Price - {name}")
        dialog.geometry("350x180")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {name}", font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), padx=20, anchor="w")
        ctk.CTkLabel(dialog, text=f"Current Price: {self.format_currency(p['selling_price'])}").pack(padx=20, anchor="w")
        ctk.CTkLabel(dialog, text="New Selling Price:").pack(padx=20, anchor="w")
        entry = ctk.CTkEntry(dialog)
        entry.insert(0, str(p["selling_price"]))
        entry.pack(pady=5, padx=20, fill="x")
        entry.focus()
        err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err.pack()

        def save():
            try:
                val = float(entry.get())
                if val <= 0:
                    raise ValueError("Price must be > 0")
                pm.update_product(product_id, selling_price=val)
                logger = self.managers.get("logger")
                user = self.managers["auth"].get_current_user()
                if logger and user:
                    logger.audit(user["id"], "EDIT_PRODUCT_PRICE", "product", product_id,
                                 f"Selling price: {p['selling_price']} -> {val}")
                dialog.destroy()
                self.refresh()
                self.show_success("Price updated")
            except Exception as e:
                err.configure(text=str(e))

        ctk.CTkButton(dialog, text="Update", command=save, fg_color="#2D9CDB").pack(pady=10, padx=20, fill="x")

    def _edit_purchase_price_dialog(self):
        product_info = self._get_selected_product()
        if not product_info:
            return
        product_id, name = product_info
        pm = self.managers["product"]
        p = pm.get_product_by_id(product_id)
        if not p:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Edit Purchase Price - {name}")
        dialog.geometry("350x180")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {name}", font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), padx=20, anchor="w")
        ctk.CTkLabel(dialog, text=f"Current: {self.format_currency(p['purchase_price'])}").pack(padx=20, anchor="w")
        ctk.CTkLabel(dialog, text="New Purchase Price:").pack(padx=20, anchor="w")
        entry = ctk.CTkEntry(dialog)
        entry.insert(0, str(p["purchase_price"]))
        entry.pack(pady=5, padx=20, fill="x")
        entry.focus()
        err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err.pack()

        def save():
            try:
                val = float(entry.get())
                if val < 0:
                    raise ValueError("Price cannot be negative")
                pm.update_product(product_id, purchase_price=val)
                dialog.destroy()
                self.refresh()
                self.show_success("Purchase price updated")
            except Exception as e:
                err.configure(text=str(e))

        ctk.CTkButton(dialog, text="Update", command=save, fg_color="#F39C12").pack(pady=10, padx=20, fill="x")

    def _edit_quantity_dialog(self):
        product_info = self._get_selected_product()
        if not product_info:
            return
        product_id, name = product_info
        pm = self.managers["product"]
        p = pm.get_product_by_id(product_id)
        if not p:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Edit Quantity - {name}")
        dialog.geometry("350x220")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {name}", font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), padx=20, anchor="w")
        ctk.CTkLabel(dialog, text=f"Current Stock: {p['quantity']} {p['unit']}").pack(padx=20, anchor="w")
        ctk.CTkLabel(dialog, text="Set New Quantity:").pack(padx=20, anchor="w")
        entry = ctk.CTkEntry(dialog)
        entry.insert(0, str(p["quantity"]))
        entry.pack(pady=5, padx=20, fill="x")
        entry.focus()
        ctk.CTkLabel(dialog, text="Reason (optional):").pack(padx=20, anchor="w")
        note = ctk.CTkEntry(dialog)
        note.insert(0, "Manual adjustment")
        note.pack(pady=5, padx=20, fill="x")
        err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err.pack()

        def save():
            try:
                val = float(entry.get())
                if val < 0:
                    raise ValueError("Quantity cannot be negative")
                im = self.managers["inventory"]
                user = self.managers["auth"].get_current_user()
                im.adjust_stock(product_id, val, note.get(), user["id"] if user else None)
                dialog.destroy()
                self.refresh()
                self.show_success(f"Quantity set to {val}")
            except Exception as e:
                err.configure(text=str(e))

        ctk.CTkButton(dialog, text="Update", command=save, fg_color="#27AE60").pack(pady=10, padx=20, fill="x")

    def _change_category_dialog(self):
        product_info = self._get_selected_product()
        if not product_info:
            return
        product_id, name = product_info
        pm = self.managers["product"]
        p = pm.get_product_by_id(product_id)
        if not p:
            return
        cm = self.managers["category"]
        cats = cm.get_all_categories()
        cat_names = [c["name"] for c in cats]
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Change Category - {name}")
        dialog.geometry("350x160")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Product: {name}", font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), padx=20, anchor="w")
        ctk.CTkLabel(dialog, text=f"Current: {p.get('category_name', 'None')}").pack(padx=20, anchor="w")
        cat_menu = ctk.CTkOptionMenu(dialog, values=cat_names)
        cat_menu.set(p.get("category_name", cat_names[0] if cat_names else ""))
        cat_menu.pack(pady=5, padx=20, fill="x")
        err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err.pack()

        def save():
            try:
                selected = cat_menu.get()
                cat_id = None
                for c in cats:
                    if c["name"] == selected:
                        cat_id = c["id"]
                        break
                pm.update_product(product_id, category_id=cat_id)
                dialog.destroy()
                self.refresh()
                self.show_success(f"Category changed to {selected}")
            except Exception as e:
                err.configure(text=str(e))

        ctk.CTkButton(dialog, text="Update", command=save, fg_color="#8E44AD").pack(pady=10, padx=20, fill="x")

    def _quick_edit_dialog(self):
        """Combined price + quantity quick edit for admin."""
        product_info = self._get_selected_product()
        if not product_info:
            return
        product_id, name = product_info
        pm = self.managers["product"]
        p = pm.get_product_by_id(product_id)
        if not p:
            return
        cm = self.managers["category"]
        cats = cm.get_all_categories()
        cat_names = [c["name"] for c in cats]
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Quick Edit - {name}")
        dialog.geometry("400x380")
        dialog.transient(self)
        dialog.grab_set()
        dialog.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(dialog, text=f"Editing: {name}", font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, columnspan=2, padx=20, pady=(15, 10), sticky="w")
        fields = [
            ("Selling Price", str(p["selling_price"]), "#2D9CDB"),
            ("Purchase Price", str(p["purchase_price"]), "#F39C12"),
            ("Quantity", str(p["quantity"]), "#27AE60"),
            ("Min Stock", str(p["min_stock"]), "#E74C3C"),
        ]
        entries = {}
        for i, (label, val, color) in enumerate(fields):
            ctk.CTkLabel(dialog, text=label + ":", font=("Segoe UI", 13)).grid(
                row=i + 1, column=0, padx=20, pady=4, sticky="w")
            e = ctk.CTkEntry(dialog, border_color=color)
            e.insert(0, val)
            e.grid(row=i + 1, column=1, padx=(0, 20), pady=4, sticky="ew")
            entries[label] = e
        ctk.CTkLabel(dialog, text="Category:", font=("Segoe UI", 13)).grid(
            row=5, column=0, padx=20, pady=4, sticky="w")
        cat_menu = ctk.CTkOptionMenu(dialog, values=cat_names)
        cat_menu.set(p.get("category_name", cat_names[0] if cat_names else ""))
        cat_menu.grid(row=5, column=1, padx=(0, 20), pady=4, sticky="ew")
        ctk.CTkLabel(dialog, text="Note:", font=("Segoe UI", 12)).grid(
            row=6, column=0, padx=20, pady=4, sticky="w")
        note_entry = ctk.CTkEntry(dialog)
        note_entry.insert(0, "Quick edit")
        note_entry.grid(row=6, column=1, padx=(0, 20), pady=4, sticky="ew")
        err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err.grid(row=7, column=0, columnspan=2, pady=5)

        def save():
            try:
                sell = float(entries["Selling Price"].get())
                buy = float(entries["Purchase Price"].get())
                qty = float(entries["Quantity"].get())
                min_stk = float(entries["Min Stock"].get())
                if sell <= 0:
                    raise ValueError("Selling price must be > 0")
                if buy < 0:
                    raise ValueError("Purchase price cannot be negative")
                if qty < 0:
                    raise ValueError("Quantity cannot be negative")
                selected = cat_menu.get()
                cat_id = None
                for c in cats:
                    if c["name"] == selected:
                        cat_id = c["id"]
                        break
                pm.update_product(product_id, selling_price=sell, purchase_price=buy,
                                  quantity=qty, min_stock=min_stk, category_id=cat_id)
                user = self.managers["auth"].get_current_user()
                logger = self.managers.get("logger")
                if logger and user:
                    logger.audit(user["id"], "QUICK_EDIT_PRODUCT", "product", product_id,
                                 f"Price={sell}, Qty={qty}, Min={min_stk}, Cat={selected}")
                dialog.destroy()
                self.refresh()
                self.show_success("Product updated")
            except Exception as e:
                err.configure(text=str(e))

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, pady=15, padx=20, sticky="ew")
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=3)
        ctk.CTkButton(btn_frame, text="Save All Changes", command=save,
                      fg_color="#27AE60").pack(side="right", padx=3)

    def _export_csv(self):
        from tkinter import filedialog
        from utils.csv_exporter import export_csv
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not filepath:
            return
        pm = self.managers["product"]
        products = pm.get_all_products()
        try:
            if export_csv(products, filepath):
                self.show_success("CSV exported successfully")
            else:
                self.show_error("No data to export")
        except Exception as e:
            self.show_error(str(e))


class ProductDialog(ctk.CTkToplevel):
    def __init__(self, parent, managers, product_id=None, preselected_category_id=None):
        super().__init__(parent)
        self.parent_screen = parent
        self.managers = managers
        self.product_id = product_id
        self._preselected_category_id = preselected_category_id
        self.title("Add Product" if not product_id else "Edit Product")
        self.geometry("500x550")
        self.transient(parent)
        self.grab_set()
        self._build_form()
        if product_id:
            self._load_product()
        elif preselected_category_id:
            cm = self.managers["category"]
            cat = cm.get_category_by_id(preselected_category_id)
            if cat:
                self._cat_menu.set(cat["name"])
        self.center_on_screen()

    def center_on_screen(self):
        self.update_idletasks()
        w = 500
        h = 550
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_form(self):
        main = ctk.CTkScrollableFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)
        self._entries = {}
        fields = [
            ("name", "Name*", True, False),
            ("barcode", "Barcode", False, True),
            ("sku", "SKU", False, False),
        ]
        for i, (key, label, required, scan_btn) in enumerate(fields):
            ctk.CTkLabel(main, text=label).grid(row=i, column=0, sticky="w", pady=4)
            entry = ctk.CTkEntry(main)
            entry.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
            self._entries[key] = entry
            if scan_btn:
                scan_btn_w = ctk.CTkButton(
                    main, text="\U0001f50d", width=32, height=28,
                    fg_color="#6C63FF", corner_radius=6,
                    command=lambda e=entry: self._scan_barcode(e),
                )
                scan_btn_w.grid(row=i, column=2, padx=(4, 0), pady=4)
        cm = self.managers["category"]
        categories = cm.get_all_categories()
        cat_names = [c["name"] for c in categories]
        ctk.CTkLabel(main, text="Category*").grid(row=4, column=0, sticky="w", pady=4)
        self._cat_menu = ctk.CTkOptionMenu(main, values=cat_names or ["Uncategorized"])
        self._cat_menu.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=4)
        sm = self.managers["supplier"]
        suppliers = sm.get_all_suppliers()
        sup_names = [s["name"] for s in suppliers]
        ctk.CTkLabel(main, text="Supplier").grid(row=5, column=0, sticky="w", pady=4)
        self._sup_menu = ctk.CTkOptionMenu(main, values=["None"] + sup_names)
        self._sup_menu.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=4)
        price_fields = [
            ("purchase_price", "Purchase Price*"),
            ("selling_price", "Selling Price*"),
            ("quantity", "Quantity*"),
            ("min_stock", "Min Stock*"),
        ]
        for i, (key, label) in enumerate(price_fields):
            row = 6 + i
            ctk.CTkLabel(main, text=label).grid(row=row, column=0, sticky="w", pady=4)
            entry = ctk.CTkEntry(main)
            entry.grid(row=row, column=1, sticky="ew", padx=(10, 0), pady=4)
            self._entries[key] = entry
        ctk.CTkLabel(main, text="Unit").grid(row=10, column=0, sticky="w", pady=4)
        self._unit_menu = ctk.CTkOptionMenu(
            main, values=["pcs", "kg", "g", "L", "mL", "box", "dozen"])
        self._unit_menu.grid(row=10, column=1, sticky="ew", padx=(10, 0), pady=4)
        ctk.CTkLabel(main, text="Description").grid(row=11, column=0, sticky="nw", pady=4)
        self._desc_text = ctk.CTkTextbox(main, height=60)
        self._desc_text.grid(row=11, column=1, sticky="ew", padx=(10, 0), pady=4)
        self._error_label = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        self._error_label.grid(row=12, column=0, columnspan=2, pady=5)
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self._save,
                      fg_color="#2D9CDB").pack(side="right", padx=5)

    def _scan_barcode(self, entry):
        scanner = self.managers.get("barcode")
        if not scanner or not scanner.is_available():
            self._error_label.configure(text="Barcode scanner not available (install opencv-python + pyzbar)")
            return
        from tkinter import simpledialog
        choice = simpledialog.askstring(
            "Scan Barcode",
            "Scan barcode now or type the barcode manually:",
            parent=self,
        )
        if choice:
            entry.delete(0, "end")
            entry.insert(0, choice.strip())

    def _load_product(self):
        pm = self.managers["product"]
        p = pm.get_product_by_id(self.product_id)
        if not p:
            return
        self._entries["name"].insert(0, p.get("name", ""))
        self._entries["barcode"].insert(0, p.get("barcode", "") or "")
        self._entries["sku"].insert(0, p.get("sku", "") or "")
        self._entries["purchase_price"].insert(0, str(p.get("purchase_price", "0")))
        self._entries["selling_price"].insert(0, str(p.get("selling_price", "0")))
        self._entries["quantity"].insert(0, str(p.get("quantity", "0")))
        self._entries["min_stock"].insert(0, str(p.get("min_stock", "5")))
        self._unit_menu.set(p.get("unit", "pcs"))
        self._desc_text.insert("1.0", p.get("description", "") or "")
        cat_name = p.get("category_name", "")
        if cat_name:
            self._cat_menu.set(cat_name)
        sup_name = p.get("supplier_name", "")
        if sup_name:
            self._sup_menu.set(sup_name)

    def _save(self):
        try:
            name = self._entries["name"].get().strip()
            if not name:
                raise ValueError("Product name is required")
            cat_name = self._cat_menu.get()
            cm = self.managers["category"]
            cats = cm.get_all_categories()
            cat_id = None
            for c in cats:
                if c["name"] == cat_name:
                    cat_id = c["id"]
                    break
            sup_name = self._sup_menu.get()
            sm = self.managers["supplier"]
            sup_id = None
            if sup_name and sup_name != "None":
                for s in sm.get_all_suppliers():
                    if s["name"] == sup_name:
                        sup_id = s["id"]
                        break
            try:
                purchase_price = float(self._entries["purchase_price"].get() or 0)
            except ValueError:
                raise ValueError("Invalid purchase price")
            try:
                selling_price = float(self._entries["selling_price"].get() or 0)
            except ValueError:
                raise ValueError("Invalid selling price")
            if selling_price <= 0:
                raise ValueError("Selling price must be > 0")
            try:
                quantity = float(self._entries["quantity"].get() or 0)
            except ValueError:
                raise ValueError("Invalid quantity")
            if quantity < 0:
                raise ValueError("Quantity cannot be negative")
            try:
                min_stock = float(self._entries["min_stock"].get() or 5)
            except ValueError:
                raise ValueError("Invalid min stock")
            unit = self._unit_menu.get()
            description = self._desc_text.get("1.0", "end-1c").strip()
            pm = self.managers["product"]
            logger = self.managers.get("logger")
            user = self.managers["auth"].get_current_user()
            if self.product_id:
                pm.update_product(
                    self.product_id, name=name, category_id=cat_id,
                    supplier_id=sup_id, purchase_price=purchase_price,
                    selling_price=selling_price, quantity=quantity,
                    min_stock=min_stock, unit=unit, description=description,
                )
                if logger and user:
                    logger.audit(user["id"], "EDIT_PRODUCT", "product", self.product_id, f"Edited {name}")
            else:
                new_id = pm.add_product(
                    name=name, category_id=cat_id, supplier_id=sup_id,
                    barcode=self._entries["barcode"].get().strip() or None,
                    sku=self._entries["sku"].get().strip() or None,
                    purchase_price=purchase_price, selling_price=selling_price,
                    quantity=quantity, min_stock=min_stock, unit=unit,
                    description=description,
                )
                if logger and user:
                    logger.audit(user["id"], "ADD_PRODUCT", "product", new_id, f"Added {name}")
            self.parent_screen.refresh()
            self.destroy()
        except ValueError as e:
            self._error_label.configure(text=str(e))
        except Exception as e:
            self._error_label.configure(text=f"Error: {str(e)}")
