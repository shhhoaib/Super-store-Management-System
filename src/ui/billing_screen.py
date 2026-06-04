import customtkinter as ctk
import os
from tkinter import ttk, messagebox
from datetime import datetime
from ui.base_screen import BaseScreen


class BillingScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._search_timer = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=1)
        self.grid_propagate(False)

        self._build_master_section()
        self._build_center_section()
        self._build_toolbar()
        self._build_history_section()
        self.focus_barcode()

    # ── Master Section (Top) ──────────────────────────────────────────────
    def _build_master_section(self):
        master = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        master.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        master.grid_columnconfigure(0, weight=1)

        # Invoice info
        info = ctk.CTkFrame(master, fg_color="transparent")
        info.grid(row=0, column=0, sticky="ew", padx=15, pady=(8, 2))
        info.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(info, text="Invoice #:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=0)
        self._invoice_label = ctk.CTkLabel(info, text="---",
                                           font=("Segoe UI", 11, "bold"), text_color="#6C63FF")
        self._invoice_label.grid(row=0, column=1, padx=(4, 20))

        ctk.CTkLabel(info, text="Date:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=2)
        self._date_label = ctk.CTkLabel(info, text="",
                                        font=("Segoe UI", 11), text_color="#1A1A2E")
        self._date_label.grid(row=0, column=3, padx=(4, 0), sticky="w")

        # Customer + Discount
        cust = ctk.CTkFrame(master, fg_color="transparent")
        cust.grid(row=1, column=0, sticky="ew", padx=15, pady=2)
        cust.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(cust, text="Customer:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=0, padx=(0, 4))
        self._customer_menu = ctk.CTkOptionMenu(cust, values=["Walk-in Customer"],
                                                command=self._on_customer_select,
                                                width=200, font=("Segoe UI", 11))
        self._customer_menu.grid(row=0, column=1, sticky="w")

        ctk.CTkLabel(cust, text="Disc %:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=2, padx=(15, 4))
        self._discount_var = ctk.StringVar(value="0")
        self._discount_var.trace("w", lambda *a: self._on_discount_change())
        self._discount_entry = ctk.CTkEntry(cust, textvariable=self._discount_var,
                                             width=60, font=("Segoe UI", 12))
        self._discount_entry.grid(row=0, column=3, sticky="w", padx=(0, 4))
        ctk.CTkLabel(cust, text="%", font=("Segoe UI", 11),
                     text_color="#7F8C8D").grid(row=0, column=4, sticky="w")

        # Barcode + Category + Product
        scan = ctk.CTkFrame(master, fg_color="transparent")
        scan.grid(row=2, column=0, sticky="ew", padx=15, pady=2)
        scan.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(scan, text="Barcode:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=0, padx=(0, 4))
        self.barcode_entry = ctk.CTkEntry(scan, placeholder_text="Scan barcode...",
                                          width=180, height=32, font=("Segoe UI", 13))
        self.barcode_entry.grid(row=0, column=1, padx=(0, 10))
        self.barcode_entry.bind("<Return>", lambda e: self._search_or_add_by_barcode())

        ctk.CTkLabel(scan, text="Category:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=2, padx=(0, 4))
        self._cat_combo = ctk.CTkOptionMenu(scan, values=["All"],
                                            command=self._on_category_select,
                                            width=120, height=32, font=("Segoe UI", 12))
        self._cat_combo.grid(row=0, column=3, padx=(0, 6))

        self._product_combo = ctk.CTkComboBox(scan, values=["Select product..."],
                                              height=32, width=220, font=("Segoe UI", 13),
                                              command=self._on_product_combo_select)
        self._product_combo.grid(row=0, column=4)
        self._product_combo.set("Select product...")
        self._product_combo_map = {}
        self._selected_category = None

        # Payment method
        pmt = ctk.CTkFrame(master, fg_color="transparent")
        pmt.grid(row=3, column=0, sticky="ew", padx=15, pady=(2, 8))
        ctk.CTkLabel(pmt, text="Payment:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").grid(row=0, column=0, padx=(0, 8))
        self.pay_method = ctk.CTkSegmentedButton(pmt, values=["Cash", "Card", "Mobile"],
                                                  selected_color="#2D9CDB")
        self.pay_method.set("Cash")
        self.pay_method.grid(row=0, column=1, sticky="w")

    # ── Center Section: Detail (left) + Summary (right) ──────────────────
    def _build_center_section(self):
        center = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        center.grid(row=1, column=0, sticky="nsew")
        center.grid_columnconfigure(0, weight=1)
        center.grid_columnconfigure(1, weight=0)
        center.grid_rowconfigure(0, weight=1)

        self._build_cart_grid(center)
        self._build_summary_panel(center)

    def _build_cart_grid(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew", padx=(10, 2), pady=5)
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(frame, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        ctk.CTkLabel(hdr, text="Cart Items",
                     font=("Segoe UI", 14, "bold"), text_color="#1A1A2E").pack(side="left")
        self.cart_count_label = ctk.CTkLabel(hdr, text="(0 items)",
                                             font=("Segoe UI", 11), text_color="#5A5A7A")
        self.cart_count_label.pack(side="left", padx=10)

        cols = ("#", "Product", "Qty", "Price", "Subtotal")
        self._cart_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        self._cart_tree.grid(row=1, column=0, sticky="nsew")
        for col in cols:
            self._cart_tree.heading(col, text=col)
        self._cart_tree.column("#", width=35, anchor="center")
        self._cart_tree.column("Product", width=200)
        self._cart_tree.column("Qty", width=60, anchor="center")
        self._cart_tree.column("Price", width=90, anchor="e")
        self._cart_tree.column("Subtotal", width=90, anchor="e")

        sb = ttk.Scrollbar(frame, orient="vertical", command=self._cart_tree.yview)
        sb.grid(row=1, column=1, sticky="ns")
        self._cart_tree.configure(yscrollcommand=sb.set)

        # Quantity adjust row below treeview
        adj = ctk.CTkFrame(frame, fg_color="transparent")
        adj.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        ctk.CTkLabel(adj, text="Selected:",
                     font=("Segoe UI", 10), text_color="#5A5A7A").pack(side="left", padx=(0, 4))
        self._sel_label = ctk.CTkLabel(adj, text="-",
                                       font=("Segoe UI", 10, "bold"), text_color="#1A1A2E")
        self._sel_label.pack(side="left", padx=(0, 8))
        ctk.CTkButton(adj, text="-1", width=32, height=24, fg_color="#E74C3C",
                      font=("Segoe UI", 11, "bold"), corner_radius=4,
                      command=self._dec_selected).pack(side="left", padx=1)
        ctk.CTkButton(adj, text="+1", width=32, height=24, fg_color="#27AE60",
                      font=("Segoe UI", 11, "bold"), corner_radius=4,
                      command=self._inc_selected).pack(side="left", padx=1)
        ctk.CTkButton(adj, text="Remove", width=60, height=24,
                      fg_color="transparent", text_color="#E74C3C",
                      hover_color="#FFE0E0", font=("Segoe UI", 10),
                      corner_radius=4,
                      command=self._remove_selected).pack(side="left", padx=4)

        self._cart_tree.bind("<<TreeviewSelect>>", self._on_cart_select)
        self._cart_tree.bind("<Delete>", lambda e: self._remove_selected())

        p = self.managers["theme_manager"] if "theme_manager" in self.managers else None
        if p and hasattr(p, "style_treeview"):
            p.style_treeview(self._cart_tree)

    def _build_summary_panel(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="#F8F9FA", corner_radius=8, width=240)
        frame.grid(row=0, column=1, sticky="nsew", padx=(2, 10), pady=5)
        frame.grid_propagate(False)

        ctk.CTkLabel(frame, text="Summary",
                     font=("Segoe UI", 14, "bold"), text_color="#1A1A2E").pack(pady=(12, 8))

        self._summary_labels = {}
        for label in ["Subtotal", "Discount", "Tax", "", "TOTAL"]:
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.pack(fill="x", padx=16, pady=1)
            if label == "":
                ctk.CTkLabel(r, text="\u2500" * 18, text_color="#D0D0E8").pack()
                continue
            ctk.CTkLabel(r, text=f"{label}:", font=("Segoe UI", 11),
                         text_color="#5A5A7A").pack(side="left")
            v = ctk.CTkLabel(r, text="0.00", font=("Segoe UI", 13, "bold"),
                             text_color="#1A1A2E" if label != "TOTAL" else "#6C63FF")
            v.pack(side="right")
            self._summary_labels[label] = v

        ctk.CTkLabel(frame, text="", height=8).pack()
        ctk.CTkLabel(frame, text="Paid Amount:", font=("Segoe UI", 11),
                     text_color="#5A5A7A").pack(padx=16, anchor="w")
        self.paid_var = ctk.StringVar()
        self.paid_var.trace("w", lambda *a: self._update_change())
        self.paid_entry = ctk.CTkEntry(frame, textvariable=self.paid_var,
                                       font=("Segoe UI", 14, "bold"), height=32)
        self.paid_entry.pack(fill="x", padx=16, pady=2)
        self.change_label = ctk.CTkLabel(frame, text="Change: 0.00",
                                         font=("Segoe UI", 12), text_color="#27AE60")
        self.change_label.pack(padx=16, pady=2, anchor="w")

        self._special_msg_var = ctk.StringVar()
        ctk.CTkEntry(frame, textvariable=self._special_msg_var,
                     placeholder_text="Special message...",
                     font=("Segoe UI", 10), height=28).pack(fill="x", padx=16, pady=(6, 2))
        self._edit_indicator = ctk.CTkLabel(frame, text="", font=("Segoe UI", 10, "bold"),
                                            text_color="#E74C3C")
        self._edit_indicator.pack(padx=16, pady=2)

    # ── Action Toolbar ────────────────────────────────────────────────────
    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color="#F0F0F5", corner_radius=0, height=44)
        bar.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        bar.grid_columnconfigure(4, weight=1)

        ctk.CTkButton(bar, text="+ Add Item", fg_color="#6C63FF",
                      command=self.focus_barcode,
                      width=100, height=32, font=("Segoe UI", 12)).grid(
            row=0, column=0, padx=(10, 4), pady=6)
        self._process_btn = ctk.CTkButton(bar, text="Save Sale", fg_color="#27AE60",
                                          command=self._process_sale,
                                          width=110, height=32, font=("Segoe UI", 12, "bold"))
        self._process_btn.grid(row=0, column=1, padx=4, pady=6)

        ctk.CTkButton(bar, text="Clear Cart", fg_color="transparent",
                      text_color="#E74C3C", hover_color="#FFE0E0",
                      command=self._clear_cart,
                      width=90, height=32, font=("Segoe UI", 12)).grid(
            row=0, column=5, padx=4, pady=6)

    # ── History Section (Bottom) ──────────────────────────────────────────
    def _build_history_section(self):
        hist = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        hist.grid(row=3, column=0, sticky="nsew")
        hist.grid_rowconfigure(1, weight=1)
        hist.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(hist, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(6, 2))
        ctk.CTkLabel(hdr, text="Recent Invoices",
                     font=("Segoe UI", 13, "bold"), text_color="#1A1A2E").pack(side="left")

        cols = ("Invoice #", "Date", "Customer", "Total", "Payment")
        self._history_tree = ttk.Treeview(hist, columns=cols, show="headings", height=5)
        self._history_tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 8))
        for col in cols:
            self._history_tree.heading(col, text=col)
        self._history_tree.column("Invoice #", width=140)
        self._history_tree.column("Date", width=130)
        self._history_tree.column("Customer", width=180)
        self._history_tree.column("Total", width=100, anchor="e")
        self._history_tree.column("Payment", width=90, anchor="center")
        self._history_tree.bind("<Double-1>", self._on_history_double_click)

        sb = ttk.Scrollbar(hist, orient="vertical", command=self._history_tree.yview)
        sb.grid(row=1, column=1, sticky="ns", pady=(0, 8))
        self._history_tree.configure(yscrollcommand=sb.set)

        p = self.managers.get("theme_manager")
        if p and hasattr(p, "style_treeview"):
            p.style_treeview(self._history_tree)

    # ── Focus ─────────────────────────────────────────────────────────────
    def focus_barcode(self):
        self.barcode_entry.focus()

    # ── Refresh ───────────────────────────────────────────────────────────
    def refresh(self):
        self._populate_categories()
        self._populate_product_combo()
        self.refresh_customers()
        self._refresh_history()
        bm = self.managers["billing"]
        if bm.is_editing():
            sale = bm.get_editing_invoice()
            self._edit_indicator.configure(text=f"Editing: {sale['invoice_number']}")
            self._process_btn.configure(text="Update Sale", fg_color="#E74C3C")
            cname = sale.get("customer_name", "")
            if cname:
                customers = self.managers["customer"].get_all_customers()
                for c in customers:
                    if c["id"] == sale.get("customer_id"):
                        code = c.get("customer_code") or f"CUS-{c['id']:05d}"
                        matched = f"{code} - {c['name']}"
                        if c.get("is_premium"):
                            matched += " \U00002b50"
                        try:
                            self._customer_menu.set(matched or "Walk-in Customer")
                        except Exception:
                            self._customer_menu.set("Walk-in Customer")
                        break
            if sale.get("discount_percent", 0) > 0:
                self._discount_var.set(str(int(sale["discount_percent"])))
            self._special_msg_var.set(sale.get("special_message", ""))
            self.paid_var.set(str(sale.get("total_amount", 0)))
            try:
                self.pay_method.set(sale.get("payment_method", "Cash").capitalize())
            except Exception:
                pass
            self._update_cart_ui()
        else:
            self._edit_indicator.configure(text="")
            self._process_btn.configure(text="Save Sale", fg_color="#27AE60")

    # ── Categories & Products ─────────────────────────────────────────────
    def _populate_categories(self):
        cm = self.managers["category"]
        cats = cm.get_all_categories()
        cat_names = ["All"] + [c["name"] for c in cats]
        self._cat_combo.configure(values=cat_names)
        self._cat_combo.set("All")
        self._selected_category = None

    def _populate_product_combo(self):
        pm = self.managers["product"]
        products = pm.get_all_products(category_id=self._selected_category)
        names = []
        self._product_combo_map = {}
        for p in products:
            lbl = f"{p['name']}  [{self.format_currency(p['selling_price'])}]"
            names.append(lbl)
            self._product_combo_map[lbl] = p["id"]
        if names:
            self._product_combo.configure(values=names)
        else:
            self._product_combo.configure(values=["No products available"])

    def _on_category_select(self, choice):
        if choice == "All":
            self._selected_category = None
        else:
            cm = self.managers["category"]
            for c in cm.get_all_categories():
                if c["name"] == choice:
                    self._selected_category = c["id"]
                    break
        self._populate_product_combo()
        self._product_combo.set("Select product...")

    def _on_product_combo_select(self, choice):
        if choice in ("Select product...", "No products available"):
            return
        pid = self._product_combo_map.get(choice)
        if pid:
            try:
                self._add_to_cart(pid)
                self._product_combo.set("Select product...")
                self.focus_barcode()
            except ValueError as e:
                self.show_error(str(e))

    # ── Barcode / search ──────────────────────────────────────────────────
    def _search_or_add_by_barcode(self):
        query = self.barcode_entry.get().strip()
        if not query:
            return
        if query.startswith("INV-"):
            hm = self.managers.get("billing_history")
            if hm:
                sale = hm.get_sale_by_invoice(query)
                if sale:
                    self._show_receipt(sale, is_past=True)
                    self.barcode_entry.delete(0, "end")
                    return
            self.show_error(f"Invoice '{query}' not found")
            self.barcode_entry.delete(0, "end")
            return
        pm = self.managers["product"]
        product = pm.get_product_by_barcode(query)
        if product:
            try:
                self._add_to_cart(product["id"])
                self.barcode_entry.delete(0, "end")
                return
            except ValueError as e:
                self.show_error(str(e))
                return
        products = pm.search_products(query)
        if products:
            try:
                self._add_to_cart(products[0]["id"])
                self.barcode_entry.delete(0, "end")
            except ValueError as e:
                self.show_error(str(e))
        else:
            self.show_error(f"No product found: {query}")
            self.barcode_entry.delete(0, "end")

    # ── Cart operations ───────────────────────────────────────────────────
    def _add_to_cart(self, product_id):
        bm = self.managers["billing"]
        bm.add_to_cart(product_id, 1)
        self._update_cart_ui()

    def _inc_qty(self, product_id):
        bm = self.managers["billing"]
        for item in bm.get_cart():
            if item["product_id"] == product_id:
                bm.update_cart_quantity(product_id, item["quantity"] + 1)
                self._update_cart_ui()
                return

    def _dec_qty(self, product_id):
        bm = self.managers["billing"]
        for item in bm.get_cart():
            if item["product_id"] == product_id:
                new_qty = item["quantity"] - 1
                if new_qty <= 0:
                    bm.remove_from_cart(product_id)
                else:
                    bm.update_cart_quantity(product_id, new_qty)
                self._update_cart_ui()
                return

    def _remove_cart_item(self, product_id):
        bm = self.managers["billing"]
        bm.remove_from_cart(product_id)
        self._update_cart_ui()

    def _remove_selected(self):
        sel = self._cart_tree.selection()
        if not sel:
            return
        item_id = sel[0]
        vals = self._cart_tree.item(item_id, "values")
        if not vals:
            return
        row_idx = int(vals[0]) - 1
        bm = self.managers["billing"]
        cart = bm.get_cart()
        if 0 <= row_idx < len(cart):
            pid = cart[row_idx]["product_id"]
            bm.remove_from_cart(pid)
            self._update_cart_ui()

    def _inc_selected(self):
        sel = self._cart_tree.selection()
        if not sel:
            return
        vals = self._cart_tree.item(sel[0], "values")
        if not vals:
            return
        row_idx = int(vals[0]) - 1
        bm = self.managers["billing"]
        cart = bm.get_cart()
        if 0 <= row_idx < len(cart):
            self._inc_qty(cart[row_idx]["product_id"])

    def _dec_selected(self):
        sel = self._cart_tree.selection()
        if not sel:
            return
        vals = self._cart_tree.item(sel[0], "values")
        if not vals:
            return
        row_idx = int(vals[0]) - 1
        bm = self.managers["billing"]
        cart = bm.get_cart()
        if 0 <= row_idx < len(cart):
            self._dec_qty(cart[row_idx]["product_id"])

    def _on_cart_select(self, event=None):
        sel = self._cart_tree.selection()
        if sel:
            vals = self._cart_tree.item(sel[0], "values")
            if vals:
                self._sel_label.configure(text=vals[1][:18])
                return
        self._sel_label.configure(text="-")

    def _clear_cart(self):
        if not self.show_confirm("Clear the entire cart?"):
            return
        bm = self.managers["billing"]
        bm.clear_cart()
        self._customer_menu.set("Walk-in Customer")
        self._discount_var.set("0")
        self._special_msg_var.set("")
        self.paid_var.set("")
        self._edit_indicator.configure(text="")
        self._process_btn.configure(text="Save Sale", fg_color="#27AE60")
        self._update_cart_ui()

    # ── Update cart UI (treeview + summary) ───────────────────────────────
    def _update_cart_ui(self):
        bm = self.managers["billing"]
        cart = bm.get_cart()
        sym = self.managers["config"].get("currency_symbol", "Rs.")

        for item in self._cart_tree.get_children():
            self._cart_tree.delete(item)
        for idx, item in enumerate(cart):
            vals = (str(idx + 1),
                    item["name"][:24],
                    str(item["quantity"]),
                    f"{sym}{item['unit_price']:.2f}",
                    f"{sym}{item['subtotal']:.2f}")
            self._cart_tree.insert("", "end", values=vals)

        count = bm.get_cart_count()
        self.cart_count_label.configure(text=f"({count} items)")
        self._summary_labels["Subtotal"].configure(text=self.format_currency(bm.get_subtotal()))
        self._summary_labels["Discount"].configure(text=self.format_currency(bm.get_discount_amount()))
        self._summary_labels["Tax"].configure(text=self.format_currency(bm.get_tax_amount()))
        self._summary_labels["TOTAL"].configure(text=self.format_currency(bm.get_total()))
        self._update_change()
        self._on_cart_select()

    # ── Customers ─────────────────────────────────────────────────────────
    def refresh_customers(self):
        cm = self.managers["customer"]
        customers = cm.get_all_customers()
        names = ["Walk-in Customer"]
        self._customer_map = {None: None}
        for c in customers:
            code = c.get("customer_code") or f"CUS-{c['id']:05d}"
            label = f"{code} - {c['name']}"
            if c.get("is_premium"):
                label += " \U00002b50"
            names.append(label)
            self._customer_map[label] = c
        self._customer_menu.configure(values=names)
        self._customer_menu.set("Walk-in Customer")

    def _on_customer_select(self, choice):
        bm = self.managers["billing"]
        if choice == "Walk-in Customer":
            bm.set_customer(None, "")
            self._discount_var.set("0")
            return
        c = self._customer_map.get(choice)
        if c and c.get("is_premium"):
            rate = c.get("discount_rate", 0)
            if rate > 0:
                self._discount_var.set(str(int(rate)))
                self._on_discount_change()
            bm.set_customer(c["id"], c["name"], rate)

    def _on_discount_change(self):
        try:
            pct = float(self._discount_var.get() or 0)
            if pct < 0:
                pct = 0
            if pct > 100:
                pct = 100
            bm = self.managers["billing"]
            bm.set_discount_percent(pct)
            self._update_cart_ui()
        except ValueError:
            pass

    def _open_customers(self):
        self.switch_to("customers")

    def _update_change(self):
        try:
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            paid = 0
        bm = self.managers["billing"]
        total = bm.get_total()
        change = paid - total
        if change >= 0:
            self.change_label.configure(text=f"Change: {self.format_currency(change)}",
                                        text_color="#27AE60")
        else:
            self.change_label.configure(text=f"Short: {self.format_currency(abs(change))}",
                                        text_color="#E74C3C")

    # ── Process sale ──────────────────────────────────────────────────────
    def _process_sale(self):
        bm = self.managers["billing"]
        if not bm.get_cart():
            self.show_error("Cart is empty")
            return
        try:
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            self.show_error("Invalid paid amount")
            return
        method = self.pay_method.get().lower()
        user = self.managers["auth"].get_current_user()
        if not user:
            self.show_error("Not logged in")
            return
        try:
            bm.set_special_message(self._special_msg_var.get().strip())
            if bm.is_editing():
                invoice = bm.update_sale(user["id"], method, paid)
                logger = self.managers.get("logger")
                if logger:
                    logger.audit(user["id"], "UPDATE_SALE", "sale", invoice["id"],
                                 f"Invoice: {invoice['invoice_number']} edited")
                self._edit_indicator.configure(text="")
                self._process_btn.configure(text="Save Sale", fg_color="#27AE60")
            else:
                invoice = bm.process_sale(user["id"], method, paid)
                logger = self.managers.get("logger")
                if logger:
                    logger.audit(user["id"], "PROCESS_SALE", "sale", invoice["id"],
                                 f"Invoice: {invoice['invoice_number']}")
            self._update_cart_ui()
            self._refresh_history()
            self._show_receipt(invoice)
        except ValueError as e:
            self.show_error(str(e))

    # ── Receipt display ───────────────────────────────────────────────────
    def _show_receipt(self, invoice, is_past=False):
        from tkinter import Toplevel, Frame, Label, Canvas, Scrollbar, Button, NW
        from tkinter.font import Font

        config = self.managers["config"]
        sym = config.get("currency_symbol", "Rs.")
        store = config.get("store_name", "My Superstore")
        addr = config.get("store_address", "")
        phone = config.get("store_phone", "")
        footer = config.get("receipt_footer", "Thank you!")
        rmsg = config.get("receipt_message", "")

        win = Toplevel(self)
        win.title("Receipt - " + invoice["invoice_number"])
        win.configure(bg="white")
        win.geometry("580x850")

        btn_frame = Frame(win, bg="white")
        btn_frame.pack(fill="x", padx=10, pady=6)
        Button(btn_frame, text="Print", bg="#6C63FF", fg="white",
               command=lambda: self._print_receipt(invoice, win),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Save PDF", bg="#40C4FF", fg="white",
               command=lambda: self._save_pdf(invoice),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        if is_past:
            Button(btn_frame, text="Use as Template", bg="#00BFA6", fg="white",
                   command=lambda: self._use_as_template(invoice, win),
                   relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        else:
            Button(btn_frame, text="New Sale", bg="#00BFA6", fg="white",
                   command=lambda: self._close_and_new(win),
                   relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Close", bg="#E74C3C", fg="white",
               command=lambda: self._close_receipt(win),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")

        canvas = Canvas(win, bg="white", highlightthickness=0)
        scrollbar = Scrollbar(win, orient="vertical", command=canvas.yview)
        scroll_frame = Frame(canvas, bg="white")
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor=NW, tags="inner")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def L(parent, text, **kw):
            font = kw.pop("font", ("Segoe UI", 10))
            fg = kw.pop("fg", "black")
            bg = kw.pop("bg", "white")
            return Label(parent, text=text, font=font, fg=fg, bg=bg, **kw)

        body = scroll_frame

        logo_path = config.get("store_logo_path", "")
        if logo_path and os.path.exists(logo_path):
            try:
                from PIL import Image, ImageTk
                pil_img = Image.open(logo_path)
                max_w, max_h = 180, 60
                w_r, h_r = pil_img.size
                ratio = min(max_w / w_r, max_h / h_r, 1)
                pil_img = pil_img.resize((int(w_r * ratio), int(h_r * ratio)), Image.LANCZOS)
                logo_tk = ImageTk.PhotoImage(pil_img)
                logo_lbl = Label(body, image=logo_tk, bg="white")
                logo_lbl.image = logo_tk
                logo_lbl.pack(pady=(10, 2))
            except Exception:
                L(body, store, font=("Segoe UI", 20, "bold"), fg="#1A1A2E").pack(pady=(10, 2))
        else:
            L(body, store, font=("Segoe UI", 20, "bold"), fg="#1A1A2E").pack(pady=(10, 2))

        if addr:
            L(body, addr, fg="#5A5A7A").pack()
        if phone:
            L(body, phone, fg="#5A5A7A").pack()

        barcode_img = self._generate_barcode_image_tk(invoice["invoice_number"])
        if barcode_img:
            lbl = Label(body, image=barcode_img, bg="white")
            lbl.image = barcode_img
            lbl.pack(pady=4)

        Label(body, text="", bg="white").pack(pady=2)

        info_card = Frame(body, bg="#F5F5FF", highlightbackground="#E0E0F0", highlightthickness=1)
        info_card.pack(fill="x", pady=4, padx=5)
        Label(info_card, text="I N V O I C E   I N F O", font=("Segoe UI", 9, "bold"),
              fg="#6C63FF", bg="#F5F5FF").pack(pady=(6, 2))

        def irow(parent, lbl, val, vc="black"):
            r = Frame(parent, bg="#F5F5FF")
            r.pack(fill="x", padx=14, pady=1)
            Label(r, text=lbl, font=("Segoe UI", 10), fg="#5A5A7A", bg="#F5F5FF").pack(side="left")
            Label(r, text=str(val), font=("Segoe UI", 10, "bold"), fg=vc, bg="#F5F5FF").pack(side="right")

        irow(info_card, "Invoice #", invoice["invoice_number"], "#6C63FF")
        irow(info_card, "Date", invoice.get("created_at", "")[:19])
        user = self.managers["auth"].get_current_user()
        irow(info_card, "Cashier", user["full_name"] if user else "")
        cname = invoice.get("customer_name", "")
        cid = invoice.get("customer_id", "")
        if cname:
            cust_code = ""
            if cid:
                cm = self.managers["customer"]
                cust = cm.get_customer_by_id(cid)
                cust_code = cust.get("customer_code", f"CUS-{cid:05d}") if cust else f"CUS-{cid:05d}"
            irow(info_card, "Customer", f"{cname}  [{cust_code}]" if cust_code else cname)

        Label(body, text="", bg="white").pack(pady=2)
        Frame(body, bg="#E0E0F0", height=1).pack(fill="x", pady=2)

        Label(body, text="D E T A I L E D   B I L L", font=("Segoe UI", 11, "bold"),
              fg="#6C63FF", bg="white").pack(pady=(6, 2))

        hdr = Frame(body, bg="#6C63FF")
        hdr.pack(fill="x", pady=2)
        Label(hdr, text="Item Description          Qty     Rate     Total",
              font=("Consolas", 9), fg="white", bg="#6C63FF").pack(padx=8, pady=3)

        for idx, item in enumerate(invoice.get("items", [])):
            bg = "#F8F8FC" if idx % 2 == 0 else "white"
            r = Frame(body, bg=bg)
            r.pack(fill="x", pady=1)
            iname = item.get("name", item.get("product_name", ""))[:22]
            txt = f"{iname:<24s}{item['quantity']:>5.0f}{item['unit_price']:>8.2f}{item['subtotal']:>8.2f}"
            Label(r, text=txt, font=("Consolas", 9), fg="#1A1A2E", bg=bg,
                  anchor="w").pack(padx=8, pady=2, fill="x")

        Frame(body, bg="#E0E0F0", height=1).pack(fill="x", pady=(6, 2))

        smry = Frame(body, bg="#F5F5FF", highlightbackground="#E0E0F0", highlightthickness=1)
        smry.pack(fill="x", pady=4, padx=5)
        Label(smry, text="B I L L   S U M M A R Y", font=("Segoe UI", 10, "bold"),
              fg="#6C63FF", bg="#F5F5FF").pack(pady=(8, 4))

        subt = invoice.get("subtotal", 0)
        disc = invoice.get("discount", 0)
        pct = invoice.get("discount_percent", 0)
        dsc_amt = subt - disc
        tax = invoice.get("tax_amount", 0)
        tot = invoice.get("total_amount", 0)

        def sr(parent, lbl, amt, clr="black", bld=False, sz=11):
            f = ("Segoe UI", sz, "bold") if bld else ("Segoe UI", sz)
            r = Frame(parent, bg="#F5F5FF")
            r.pack(fill="x", padx=16, pady=1)
            Label(r, text=lbl, font=f, fg=clr, bg="#F5F5FF").pack(side="left")
            Label(r, text=f"{sym} {amt:>9.2f}", font=f, fg=clr, bg="#F5F5FF").pack(side="right")

        sr(smry, "Subtotal", subt)
        if disc > 0:
            sr(smry, f"Discount ({pct:.0f}%)", -disc, "#E74C3C")
            sr(smry, "Discounted Amount", dsc_amt, "#00BFA6", True)
        sr(smry, "Tax", tax)
        Frame(smry, bg="#D0D0E8", height=1).pack(fill="x", padx=16, pady=4)
        sr(smry, "TOTAL BILL", tot, "#6C63FF", True, 16)

        Label(body, text="", bg="white").pack(pady=2)
        pay_card = Frame(body, bg="#FAFAFE", highlightbackground="#E0E0F0", highlightthickness=1)
        pay_card.pack(fill="x", pady=4, padx=5)
        Label(pay_card, text="P A Y M E N T   D E T A I L S", font=("Segoe UI", 9, "bold"),
              fg="#6C63FF", bg="#FAFAFE").pack(pady=(6, 2))
        paid = invoice.get("paid_amount", 0)
        change = invoice.get("change_amount", 0)
        method = invoice.get("payment_method", "").upper()
        for lbl, val in [("Paid", f"{sym} {paid:.2f}"),
                          ("Change", f"{sym} {change:.2f}"),
                          ("Payment Mode", method)]:
            r = Frame(pay_card, bg="#FAFAFE")
            r.pack(fill="x", padx=14, pady=1)
            Label(r, text=lbl, font=("Segoe UI", 10), fg="#5A5A7A", bg="#FAFAFE").pack(side="left")
            Label(r, text=val, font=("Segoe UI", 10, "bold"), fg="#1A1A2E",
                  bg="#FAFAFE").pack(side="right")

        smsg = invoice.get("special_message", "")
        if smsg:
            Label(body, text="", bg="white").pack(pady=1)
            Frame(body, bg="#E0E0F0", height=1).pack(fill="x", pady=2)
            holiday = any(w in smsg.lower() for w in ["eid", "mubarak", "ramadan", "diwali", "christmas"])
            mc = "#6C63FF" if holiday else "#1A1A2E"
            Label(body, text=smsg, font=("Segoe UI", 14, "bold" if holiday else "italic"),
                  fg=mc, bg="white").pack(pady=(2, 0))

        Label(body, text="", bg="white").pack(pady=2)
        Frame(body, bg="#E0E0F0", height=1).pack(fill="x", pady=2)
        Label(body, text=footer, font=("Segoe UI", 12, "italic"),
              fg="#00BFA6", bg="white").pack()
        if rmsg:
            Label(body, text=rmsg, font=("Segoe UI", 9), fg="#5A5A7A", bg="white").pack()

        canvas.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        win.grab_set()

    def _close_receipt(self, dialog):
        try:
            dialog.grab_release()
        except Exception:
            pass
        try:
            dialog.destroy()
        except Exception:
            pass

    def _close_and_new(self, dialog):
        dialog.destroy()
        self.focus_barcode()

    def _generate_barcode_image(self, invoice_number):
        from utils.barcode_utils import generate_barcode
        try:
            pil_img = generate_barcode(invoice_number, width=280, height=70)
            if pil_img:
                return ctk.CTkImage(pil_img, size=(280, 70))
        except Exception:
            pass
        return None

    def _generate_barcode_image_tk(self, invoice_number):
        from utils.barcode_utils import generate_barcode
        from PIL import ImageTk
        try:
            pil_img = generate_barcode(invoice_number, width=280, height=70)
            if pil_img:
                return ImageTk.PhotoImage(pil_img)
        except Exception:
            pass
        return None

    def load_invoice_for_edit(self, sale):
        bm = self.managers["billing"]
        bm.set_editing_invoice(sale)
        self._edit_indicator.configure(text=f"Editing: {sale['invoice_number']}")
        self._process_btn.configure(text="Update Sale", fg_color="#E74C3C")
        cname = sale.get("customer_name", "")
        if cname:
            customers = self.managers["customer"].get_all_customers()
            for c in customers:
                if c["id"] == sale.get("customer_id"):
                    code = c.get("customer_code") or f"CUS-{c['id']:05d}"
                    matched = f"{code} - {c['name']}"
                    if c.get("is_premium"):
                        matched += " \U00002b50"
                    self._customer_menu.set(matched or "Walk-in Customer")
                    break
        else:
            self._customer_menu.set("Walk-in Customer")
        if sale.get("discount_percent", 0) > 0:
            self._discount_var.set(str(int(sale["discount_percent"])))
        else:
            self._discount_var.set("0")
        self._special_msg_var.set(sale.get("special_message", ""))
        self.paid_var.set(str(sale.get("total_amount", 0)))
        self.pay_method.set(sale.get("payment_method", "Cash").capitalize())
        self._update_cart_ui()
        self.focus_barcode()

    def _use_as_template(self, invoice, dialog):
        dialog.destroy()
        bm = self.managers["billing"]
        bm.clear_cart()
        for item in invoice.get("items", []):
            bm.add_to_cart(item["product_id"], item["quantity"])
        self._customer_menu.set("Walk-in Customer")
        self._discount_var.set("0")
        self._special_msg_var.set("")
        self._update_cart_ui()
        self.focus_barcode()

    def _prepare_invoice_for_pdf(self, invoice):
        user = self.managers["auth"].get_current_user()
        invoice["cashier_name"] = user["full_name"] if user else ""
        invoice["date"] = invoice.get("created_at", "")
        cid = invoice.get("customer_id")
        if cid:
            cm = self.managers["customer"]
            cust = cm.get_customer_by_id(cid)
            invoice["customer_code"] = cust.get("customer_code", f"CUS-{cid:05d}") if cust else f"CUS-{cid:05d}"
        return invoice

    def _save_pdf(self, invoice):
        from tkinter import filedialog
        pdf_gen = self.managers.get("pdf_gen")
        if not pdf_gen:
            self.show_error("PDF Generator not available")
            return
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"receipt_{invoice['invoice_number']}_{ts}.pdf",
        )
        if not filepath:
            return
        invoice = self._prepare_invoice_for_pdf(invoice)
        success = pdf_gen.generate_receipt(invoice, filepath)
        if success:
            self.show_success(f"PDF saved to {os.path.basename(filepath)}")
        else:
            self.show_error("Failed to generate PDF")

    def _print_receipt(self, invoice, dialog):
        pdf_gen = self.managers.get("pdf_gen")
        if not pdf_gen:
            self.show_error("PDF Generator not available for printing")
            return
        import tempfile
        invoice = self._prepare_invoice_for_pdf(invoice)
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.close()
        success = pdf_gen.generate_receipt(invoice, tmp.name)
        if not success:
            self.show_error("Failed to generate receipt for printing")
            return
        try:
            os.startfile(tmp.name, "print")
            dialog.destroy()
            self.focus_barcode()
        except Exception as e:
            self.show_error(f"Print failed: {str(e)}")

    # ── History ───────────────────────────────────────────────────────────
    def _refresh_history(self):
        for item in self._history_tree.get_children():
            self._history_tree.delete(item)
        hm = self.managers.get("billing_history")
        if not hm:
            return
        sales = hm.get_recent_sales(days=7)
        sym = self.managers["config"].get("currency_symbol", "Rs.")
        for s in sales:
            self._history_tree.insert("", "end", values=(
                s["invoice_number"],
                self.format_date(s.get("created_at", "")),
                s.get("customer_name", "Walk-in") or "Walk-in",
                f"{sym}{s['total_amount']:.2f}",
                s.get("payment_method", "").capitalize(),
            ))

    def _on_history_double_click(self, event):
        sel = self._history_tree.selection()
        if not sel:
            return
        vals = self._history_tree.item(sel[0], "values")
        if not vals:
            return
        inv_no = vals[0]
        hm = self.managers.get("billing_history")
        if hm:
            sale = hm.get_sale_by_invoice(inv_no)
            if sale:
                self._show_receipt(sale, is_past=True)
