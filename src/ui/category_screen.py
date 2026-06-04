import customtkinter as ctk
from tkinter import ttk, Menu
from ui.base_screen import BaseScreen


class CategoryScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._selected_category = None
        self._category_widgets = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        left_panel = ctk.CTkFrame(self, fg_color="#1a1a2e", width=280, corner_radius=10)
        left_panel.grid(row=0, column=0, sticky="ns", padx=(20, 5), pady=10)
        left_panel.grid_propagate(False)
        ctk.CTkLabel(left_panel, text="Categories", font=("Segoe UI", 18, "bold"),
                     text_color="#ECF0F1").pack(pady=(15, 5), padx=15, anchor="w")
        ctk.CTkButton(left_panel, text="+ Add Category", command=self._add_category_dialog,
                      fg_color="#2D9CDB", height=35).pack(pady=(0, 10), padx=15, fill="x")
        self.cat_scroll = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self.cat_scroll.pack(fill="both", expand=True, padx=10, pady=5)
        self.right_panel = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 20), pady=10)
        self.right_panel.grid_columnconfigure(0, weight=1)
        self.right_panel.grid_rowconfigure(1, weight=1)
        self.right_header = ctk.CTkLabel(self.right_panel, text="Select a category",
                                         font=("Segoe UI", 18, "bold"), text_color="#ECF0F1")
        self.right_header.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
        search_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        search_frame.grid(row=1, column=0, sticky="ew", padx=20)
        self._search_var = ctk.StringVar()
        self._search_var.trace("w", lambda *a: self._filter_products())
        ctk.CTkEntry(search_frame, textvariable=self._search_var,
                     placeholder_text="Search in category...").pack(fill="x")
        table_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        table_frame.grid(row=2, column=0, sticky="nsew", padx=20, pady=(5, 10))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        columns = ("Name", "Price", "Stock", "Status")
        self.prod_tree = ttk.Treeview(table_frame, columns=columns,
                                      show="headings", height=8)
        for col in columns:
            self.prod_tree.heading(col, text=col)
        self.prod_tree.column("Name", width=200)
        self.prod_tree.column("Price", width=100)
        self.prod_tree.column("Stock", width=80)
        self.prod_tree.column("Status", width=80)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.prod_tree.yview)
        self.prod_tree.configure(yscrollcommand=scroll.set)
        self.prod_tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def refresh(self):
        cm = self.managers["category"]
        categories = cm.get_all_categories()
        for w in self.cat_scroll.winfo_children():
            w.destroy()
        if not categories:
            ctk.CTkLabel(self.cat_scroll, text="No categories",
                         text_color="#7F8C8D").pack(pady=20)
            return
        self._category_widgets = {}
        for cat in categories:
            frame = ctk.CTkFrame(self.cat_scroll, fg_color="#2a2a3e",
                                 corner_radius=8, cursor="hand2")
            frame.pack(fill="x", pady=3, padx=2)
            frame.bind("<Button-1>", lambda e, c=cat: self._select_category(c))
            frame.bind("<Button-3>", lambda e, c=cat: self._show_category_menu(e, c))
            emojis = {"Trader": "🏪", "Grocery": "🛒", "Dairy": "🥛",
                      "Beverages": "🥤", "Household": "🏠", "Electronics": "⚡"}
            emoji = emojis.get(cat["name"], "📦")
            ctk.CTkLabel(frame, text=f"{emoji}  {cat['name']}",
                         font=("Segoe UI", 14, "bold"),
                         text_color="#ECF0F1").pack(anchor="w", padx=10, pady=(8, 0))
            info = f"{cat['product_count']} products"
            if cat["product_count"] > 0:
                low = sum(1 for p in cm.get_products_in_category(cat["id"])
                          if p["quantity"] <= p["min_stock"])
                if low > 3:
                    info += f"  ⚠️ {low} low"
            ctk.CTkLabel(frame, text=info, font=("Segoe UI", 11),
                         text_color="#7F8C8D").pack(anchor="w", padx=10, pady=(0, 8))
            self._category_widgets[cat["id"]] = frame
        if categories:
            self._select_category(categories[0])

    def _select_category(self, cat):
        self._selected_category = cat
        self.right_header.configure(
            text=f"{cat['name']}  ({cat['product_count']} products)")
        cm = self.managers["category"]
        products = cm.get_products_in_category(cat["id"])
        self._populate_products(products)

    def _populate_products(self, products):
        for item in self.prod_tree.get_children():
            self.prod_tree.delete(item)
        for p in products:
            qty = p["quantity"]
            if qty == 0:
                status = "OUT"
            elif qty <= p["min_stock"]:
                status = "LOW"
            else:
                status = "OK"
            self.prod_tree.insert("", "end", values=(
                p["name"],
                self.format_currency(p["selling_price"]),
                f"{qty} {p['unit']}",
                status,
            ))

    def _filter_products(self):
        if not self._selected_category:
            return
        cm = self.managers["category"]
        products = cm.get_products_in_category(self._selected_category["id"])
        query = self._search_var.get().strip().lower()
        if query:
            products = [p for p in products if query in p["name"].lower()]
        self._populate_products(products)

    def _add_category_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Category")
        dialog.geometry("350x250")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Category Name*:").pack(pady=(15, 2), padx=20, anchor="w")
        name_entry = ctk.CTkEntry(dialog)
        name_entry.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Description:").pack(pady=(5, 2), padx=20, anchor="w")
        desc_entry = ctk.CTkEntry(dialog)
        desc_entry.pack(pady=5, padx=20, fill="x")
        err_label = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err_label.pack()

        def save():
            try:
                cm = self.managers["category"]
                cm.add_category(name_entry.get().strip(), desc_entry.get().strip())
                self.refresh()
                dialog.destroy()
                self.show_success("Category added")
            except Exception as e:
                err_label.configure(text=str(e))

        ctk.CTkButton(dialog, text="Save", command=save,
                      fg_color="#2D9CDB").pack(pady=15, padx=20, fill="x")

    def _show_category_menu(self, event, cat):
        menu = Menu(self, tearoff=0)
        menu.add_command(label="Edit Category", command=lambda: self._edit_category_dialog(cat))
        menu.add_command(label="Add Product Here", command=lambda: self._add_product_to_category(cat))
        if cat["product_count"] == 0:
            menu.add_separator()
            menu.add_command(label="Delete Category", command=lambda: self._delete_category(cat))
        else:
            menu.add_separator()
            menu.add_command(label=f"Delete ({cat['product_count']} products exist)", state="disabled")
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _edit_category_dialog(self, cat):
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Edit Category - {cat['name']}")
        dialog.geometry("350x250")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Category Name*:").pack(pady=(15, 2), padx=20, anchor="w")
        name_entry = ctk.CTkEntry(dialog)
        name_entry.insert(0, cat["name"])
        name_entry.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Description:").pack(pady=(5, 2), padx=20, anchor="w")
        desc_entry = ctk.CTkEntry(dialog)
        desc_entry.insert(0, cat.get("description", "") or "")
        desc_entry.pack(pady=5, padx=20, fill="x")
        err_label = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err_label.pack()

        def save():
            try:
                cm = self.managers["category"]
                cm.update_category(cat["id"], name=name_entry.get().strip(),
                                   description=desc_entry.get().strip())
                self.refresh()
                dialog.destroy()
                self.show_success("Category updated")
            except Exception as e:
                err_label.configure(text=str(e))

        ctk.CTkButton(dialog, text="Save", command=save,
                      fg_color="#2D9CDB").pack(pady=15, padx=20, fill="x")

    def _delete_category(self, cat):
        if self.show_confirm(f"Delete category '{cat['name']}'?\nProducts must be moved first."):
            try:
                cm = self.managers["category"]
                cm.delete_category(cat["id"])
                self.refresh()
                self.show_success("Category deleted")
            except ValueError as e:
                self.show_error(str(e))

    def _add_product_to_category(self, cat):
        from ui.product_screen import ProductDialog
        ProductDialog(self, self.managers, None, preselected_category_id=cat["id"])
