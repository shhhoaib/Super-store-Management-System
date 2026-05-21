import customtkinter as ctk
from tkinter import ttk
from ui.base_screen import BaseScreen


class SupplierScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._selected_supplier = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(self, fg_color="#1a1a2e", width=350, corner_radius=10)
        left.grid(row=0, column=0, sticky="ns", padx=(20, 5), pady=10)
        left.grid_propagate(False)
        ctk.CTkLabel(left, text="Suppliers", font=("Segoe UI", 18, "bold"),
                     text_color="#ECF0F1").pack(pady=(15, 5), padx=15, anchor="w")
        self._search_var = ctk.StringVar()
        self._search_var.trace("w", lambda *a: self._filter_list())
        ctk.CTkEntry(left, textvariable=self._search_var,
                     placeholder_text="Search suppliers...").pack(pady=(0, 10), padx=15, fill="x")
        ctk.CTkButton(left, text="+ Add Supplier", command=self._add_supplier_dialog,
                      fg_color="#2D9CDB").pack(pady=(0, 10), padx=15, fill="x")
        self._list_frame = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self._list_frame.pack(fill="both", expand=True, padx=10, pady=5)
        right = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 20), pady=10)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)
        self._detail_header = ctk.CTkLabel(right, text="Select a supplier",
                                           font=("Segoe UI", 18, "bold"), text_color="#ECF0F1")
        self._detail_header.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
        self._detail_info = ctk.CTkFrame(right, fg_color="transparent")
        self._detail_info.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        self._detail_info.grid_columnconfigure(1, weight=1)
        self._detail_fields = {}
        for i, key in enumerate(["Contact", "Phone", "Email", "Address"]):
            ctk.CTkLabel(self._detail_info, text=f"{key}:",
                         font=("Segoe UI", 12, "bold"), text_color="#7F8C8D").grid(
                row=i, column=0, sticky="w", pady=2)
            lbl = ctk.CTkLabel(self._detail_info, text="", font=("Segoe UI", 12),
                               text_color="#ECF0F1", anchor="w", wraplength=300)
            lbl.grid(row=i, column=1, sticky="w", padx=(10, 0), pady=2)
            self._detail_fields[key] = lbl
        self._detail_stats = ctk.CTkFrame(right, fg_color="transparent")
        self._detail_stats.grid(row=2, column=0, sticky="ew", padx=20, pady=5)
        for i, key in enumerate(["Product Count", "Stock Value"]):
            card = ctk.CTkFrame(self._detail_stats, fg_color="#2a2a3e", corner_radius=8)
            card.grid(row=0, column=i, sticky="nsew", padx=3)
            self._detail_stats.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(card, text=key, font=("Segoe UI", 10),
                         text_color="#7F8C8D").pack(pady=(8, 0))
            lbl = ctk.CTkLabel(card, text="0", font=("Segoe UI", 16, "bold"),
                               text_color="#ECF0F1")
            lbl.pack(pady=(0, 8))
            self._detail_fields[key] = lbl
        self._product_list = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self._product_list.grid(row=3, column=0, sticky="nsew", padx=20, pady=5)

    def refresh(self):
        sm = self.managers["supplier"]
        suppliers = sm.get_all_suppliers()
        for w in self._list_frame.winfo_children():
            w.destroy()
        for sup in suppliers:
            card = ctk.CTkFrame(self._list_frame, fg_color="#2a2a3e", corner_radius=8,
                                cursor="hand2")
            card.pack(fill="x", pady=3, padx=2)
            card.bind("<Button-1>", lambda e, s=sup: self._select_supplier(s))
            ctk.CTkLabel(card, text=sup["name"], font=("Segoe UI", 14, "bold"),
                         text_color="#ECF0F1").pack(anchor="w", padx=10, pady=(8, 0))
            info = sup.get("contact_person", "") or ""
            if sup.get("phone"):
                info += f"  |  {sup['phone']}"
            ctk.CTkLabel(card, text=info, font=("Segoe UI", 11),
                         text_color="#7F8C8D").pack(anchor="w", padx=10, pady=(0, 2))
            ctk.CTkLabel(card, text=f"{sup.get('product_count', 0)} products",
                         font=("Segoe UI", 10), text_color="#2D9CDB").pack(
                anchor="w", padx=10, pady=(0, 8))
        if suppliers:
            self._select_supplier(suppliers[0])

    def _filter_list(self):
        query = self._search_var.get().strip()
        if not query:
            self.refresh()
            return
        sm = self.managers["supplier"]
        suppliers = sm.search_suppliers(query)
        for w in self._list_frame.winfo_children():
            w.destroy()
        for sup in suppliers:
            card = ctk.CTkFrame(self._list_frame, fg_color="#2a2a3e", corner_radius=8,
                                cursor="hand2")
            card.pack(fill="x", pady=3)
            card.bind("<Button-1>", lambda e, s=sup: self._select_supplier(s))
            ctk.CTkLabel(card, text=sup["name"], font=("Segoe UI", 14, "bold"),
                         text_color="#ECF0F1").pack(anchor="w", padx=10, pady=(8, 0))
            ctk.CTkLabel(card, text=f"{sup.get('product_count', 0)} products",
                         font=("Segoe UI", 10), text_color="#2D9CDB").pack(
                anchor="w", padx=10, pady=(0, 8))

    def _select_supplier(self, sup):
        self._selected_supplier = sup
        self._detail_header.configure(text=sup["name"])
        self._detail_fields["Contact"].configure(text=sup.get("contact_person", ""))
        self._detail_fields["Phone"].configure(text=sup.get("phone", ""))
        self._detail_fields["Email"].configure(text=sup.get("email", ""))
        self._detail_fields["Address"].configure(text=sup.get("address", ""))
        sm = self.managers["supplier"]
        summary = sm.get_supplier_purchase_summary(sup["id"])
        self._detail_fields["Product Count"].configure(text=str(summary.get("product_count", 0)))
        self._detail_fields["Stock Value"].configure(
            text=self.format_currency(summary.get("total_stock_value", 0)))
        products = sm.get_supplier_products(sup["id"])
        for w in self._product_list.winfo_children():
            w.destroy()
        if products:
            for p in products:
                f = ctk.CTkFrame(self._product_list, fg_color="#2a2a3e", corner_radius=5)
                f.pack(fill="x", pady=2)
                ctk.CTkLabel(f, text=p["name"], font=("Segoe UI", 12),
                             text_color="#ECF0F1").pack(side="left", padx=10, pady=5)
                ctk.CTkLabel(f, text=self.format_currency(p["selling_price"]),
                             font=("Segoe UI", 12), text_color="#2D9CDB").pack(
                    side="right", padx=10)
                ctk.CTkLabel(f, text=f"Stock: {p['quantity']}",
                             font=("Segoe UI", 11), text_color="#7F8C8D").pack(
                    side="right", padx=5)
        else:
            ctk.CTkLabel(self._product_list, text="No products from this supplier",
                         text_color="#7F8C8D").pack(pady=20)

    def _add_supplier_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Supplier")
        dialog.geometry("450x400")
        dialog.transient(self)
        dialog.grab_set()
        main = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)
        entries = {}
        for i, (key, label, req) in enumerate([
            ("name", "Name*", True),
            ("contact_person", "Contact Person", False),
            ("phone", "Phone", False),
            ("email", "Email", False),
        ]):
            ctk.CTkLabel(main, text=label).grid(row=i, column=0, sticky="w", pady=4)
            e = ctk.CTkEntry(main)
            e.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
            entries[key] = e
        ctk.CTkLabel(main, text="Address:").grid(row=4, column=0, sticky="nw", pady=4)
        addr_text = ctk.CTkTextbox(main, height=60)
        addr_text.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=4)
        ctk.CTkLabel(main, text="Notes:").grid(row=5, column=0, sticky="nw", pady=4)
        notes_text = ctk.CTkTextbox(main, height=60)
        notes_text.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=4)
        err_label = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err_label.grid(row=6, column=0, columnspan=2, pady=5)

        def save():
            try:
                sm = self.managers["supplier"]
                sm.add_supplier(
                    entries["name"].get().strip(),
                    entries["contact_person"].get().strip(),
                    entries["phone"].get().strip(),
                    entries["email"].get().strip(),
                    addr_text.get("1.0", "end-1c").strip(),
                    notes_text.get("1.0", "end-1c").strip(),
                )
                self.refresh()
                dialog.destroy()
                self.show_success("Supplier added")
            except Exception as e:
                err_label.configure(text=str(e))

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=save,
                      fg_color="#2D9CDB").pack(side="right", padx=5)
