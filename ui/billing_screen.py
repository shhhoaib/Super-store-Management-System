import customtkinter as ctk
import os
from ui.base_screen import BaseScreen


class BillingScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._search_timer = None
        self._cart_row_frames = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(20, 5), pady=10)
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)
        self.barcode_entry = ctk.CTkEntry(left, placeholder_text="Scan barcode or search product...",
                                          height=45, font=("Segoe UI", 16))
        self.barcode_entry.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.barcode_entry.bind("<Return>", lambda e: self._search_or_add_by_barcode())
        cat_frame = ctk.CTkScrollableFrame(left, fg_color="transparent",
                                           orientation="horizontal", height=40)
        cat_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._category_buttons = {}
        ctk.CTkButton(cat_frame, text="All", command=lambda: self._filter_grid(None),
                      fg_color="#2D9CDB", width=60, height=30).pack(side="left", padx=2)
        cm = self.managers["category"]
        for cat in cm.get_all_categories():
            btn = ctk.CTkButton(cat_frame, text=cat["name"],
                                command=lambda c=cat["id"]: self._filter_grid(c),
                                fg_color="#2a2a3e", width=80, height=30,
                                hover_color="#3d3d5c")
            btn.pack(side="left", padx=2)
            self._category_buttons[cat["id"]] = btn
        self.grid_scroll = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.grid_scroll.grid(row=2, column=0, sticky="nsew")
        self._current_filter = None

        right = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 20), pady=10)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        cart_header = ctk.CTkFrame(right, fg_color="transparent")
        cart_header.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 5))
        ctk.CTkLabel(cart_header, text="Cart", font=("Segoe UI", 18, "bold"),
                     text_color="#ECF0F1").pack(side="left")
        self.cart_count_label = ctk.CTkLabel(cart_header, text="(0 items)",
                                             font=("Segoe UI", 13), text_color="#7F8C8D")
        self.cart_count_label.pack(side="left", padx=10)

        self.cart_scroll = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.cart_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

        extra_frame = ctk.CTkFrame(right, fg_color="transparent")
        extra_frame.grid(row=2, column=0, sticky="ew", padx=15, pady=2)
        extra_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(extra_frame, text="Customer:", font=("Segoe UI", 11),
                     text_color="#7F8C8D").grid(row=0, column=0, sticky="w", padx=(0, 4))
        self._customer_var = ctk.StringVar(value="Walk-in Customer")
        self._customer_menu = ctk.CTkOptionMenu(extra_frame, values=["Walk-in Customer"],
                                                  command=self._on_customer_select,
                                                  width=140, font=("Segoe UI", 11))
        self._customer_menu.grid(row=0, column=1, sticky="ew")
        self._customer_menu.set("Walk-in Customer")
        ctk.CTkButton(extra_frame, text="+", width=28, height=28,
                      fg_color="#6C63FF", corner_radius=6, font=("Segoe UI", 12),
                      command=self._open_customers).grid(row=0, column=2, padx=(3, 0))

        ctk.CTkLabel(extra_frame, text="Disc %:", font=("Segoe UI", 11),
                     text_color="#7F8C8D").grid(row=1, column=0, sticky="w", padx=(0, 4), pady=(4, 0))
        self._discount_var = ctk.StringVar(value="0")
        self._discount_var.trace("w", lambda *a: self._on_discount_change())
        self._discount_entry = ctk.CTkEntry(extra_frame, textvariable=self._discount_var,
                                             width=60, font=("Segoe UI", 12))
        self._discount_entry.grid(row=1, column=1, sticky="w", padx=(0, 0), pady=(4, 0))
        ctk.CTkLabel(extra_frame, text="%", font=("Segoe UI", 11),
                     text_color="#7F8C8D").grid(row=1, column=2, sticky="w", pady=(4, 0))

        summary_frame = ctk.CTkFrame(right, fg_color="transparent")
        summary_frame.grid(row=3, column=0, sticky="ew", padx=15, pady=5)
        self._summary_labels = {}
        for label in ["Subtotal", "Discount", "Tax", "", "TOTAL"]:
            row = ctk.CTkFrame(summary_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            if label == "":
                ctk.CTkLabel(row, text="\u2500" * 30, text_color="#3d3d5c").pack()
                continue
            lbl = ctk.CTkLabel(row, text=f"{label}:", font=("Segoe UI", 12),
                               text_color="#7F8C8D")
            lbl.pack(side="left")
            val = ctk.CTkLabel(row, text="0.00", font=("Segoe UI", 14, "bold"),
                               text_color="#ECF0F1" if label != "TOTAL" else "#2D9CDB")
            val.pack(side="right")
            self._summary_labels[label] = val
        pay_frame = ctk.CTkFrame(right, fg_color="transparent")
        pay_frame.grid(row=4, column=0, sticky="ew", padx=15, pady=5)
        self.pay_method = ctk.CTkSegmentedButton(pay_frame, values=["Cash", "Card", "Mobile"],
                                                  selected_color="#2D9CDB")
        self.pay_method.set("Cash")
        self.pay_method.pack(fill="x", pady=3)
        paid_frame = ctk.CTkFrame(pay_frame, fg_color="transparent")
        paid_frame.pack(fill="x", pady=3)
        ctk.CTkLabel(paid_frame, text="Paid:", font=("Segoe UI", 13)).pack(side="left")
        self.paid_var = ctk.StringVar()
        self.paid_var.trace("w", lambda *a: self._update_change())
        self.paid_entry = ctk.CTkEntry(paid_frame, textvariable=self.paid_var,
                                       font=("Segoe UI", 16, "bold"), height=35)
        self.paid_entry.pack(side="right", fill="x", expand=True, padx=(10, 0))
        self.change_label = ctk.CTkLabel(pay_frame, text="Change: 0.00",
                                         font=("Segoe UI", 13), text_color="#27AE60")
        self.change_label.pack(pady=2, anchor="e")
        process_btn = ctk.CTkButton(right, text="PROCESS SALE", height=45,
                                    font=("Segoe UI", 15, "bold"),
                                    fg_color="#27AE60", hover_color="#1e8449",
                                    command=self._process_sale)
        process_btn.grid(row=5, column=0, sticky="ew", padx=15, pady=5)
        self._special_msg_var = ctk.StringVar()
        special_entry = ctk.CTkEntry(right, textvariable=self._special_msg_var,
                                      placeholder_text="Special message (Eid, Ramadan...)",
                                      font=("Segoe UI", 11), height=30)
        special_entry.grid(row=6, column=0, sticky="ew", padx=15, pady=2)

        ctk.CTkButton(right, text="Clear Cart", fg_color="transparent",
                      text_color="#E74C3C", command=self._clear_cart,
                      hover_color="#2a2a3e").grid(row=7, column=0, sticky="ew",
                                                  padx=15, pady=(2, 10))
        self.focus_barcode()

    def focus_barcode(self):
        self.barcode_entry.focus()

    def refresh(self):
        self._render_product_grid(None)
        self.refresh_customers()

    def _render_product_grid(self, category_id):
        pm = self.managers["product"]
        products = pm.get_all_products(category_id=category_id)
        for w in self.grid_scroll.winfo_children():
            w.destroy()
        row_frame = None
        for idx, p in enumerate(products):
            if idx % 4 == 0:
                row_frame = ctk.CTkFrame(self.grid_scroll, fg_color="transparent")
                row_frame.pack(fill="x", pady=2)
                for i in range(4):
                    row_frame.grid_columnconfigure(i, weight=1)
            card = ctk.CTkFrame(row_frame, fg_color="#2a2a3e", corner_radius=8,
                                cursor="hand2")
            card.grid(row=0, column=idx % 4, sticky="nsew", padx=3, pady=3)
            name = p["name"][:20] + "..." if len(p["name"]) > 20 else p["name"]
            ctk.CTkLabel(card, text=name, font=("Segoe UI", 12, "bold"),
                         text_color="#ECF0F1").pack(pady=(8, 2), padx=5, anchor="w")
            cat_name = p.get("category_name", "")
            ctk.CTkLabel(card, text=cat_name, font=("Segoe UI", 9),
                         text_color="#7F8C8D").pack(anchor="w", padx=5)
            ctk.CTkLabel(card, text=self.format_currency(p["selling_price"]),
                         font=("Segoe UI", 16, "bold"),
                         text_color="#2D9CDB").pack(pady=(2, 5))
            qty = p["quantity"]
            if qty == 0:
                stock_text = "Out of stock"
                stock_color = "#E74C3C"
                can_add = False
            elif qty <= p["min_stock"]:
                stock_text = f"Stock: {qty}"
                stock_color = "#F39C12"
                can_add = True
            else:
                stock_text = f"Stock: {qty}"
                stock_color = "#27AE60"
                can_add = True
            ctk.CTkLabel(card, text=stock_text, font=("Segoe UI", 10),
                         text_color=stock_color).pack()
            if can_add:
                ctk.CTkButton(card, text="Add", width=60, height=25,
                              fg_color="#2D9CDB", font=("Segoe UI", 11),
                              command=lambda pid=p["id"]: self._add_to_cart(pid)
                              ).pack(pady=5)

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
        self._filter_product_grid_by_search(query)

    def _filter_grid(self, category_id):
        self._current_filter = category_id
        self._render_product_grid(category_id)

    def _filter_product_grid_by_search(self, query):
        pm = self.managers["product"]
        products = pm.search_products(query)
        for w in self.grid_scroll.winfo_children():
            w.destroy()
        row_frame = None
        for idx, p in enumerate(products):
            if idx % 4 == 0:
                row_frame = ctk.CTkFrame(self.grid_scroll, fg_color="transparent")
                row_frame.pack(fill="x", pady=2)
                for i in range(4):
                    row_frame.grid_columnconfigure(i, weight=1)
            card = ctk.CTkFrame(row_frame, fg_color="#2a2a3e", corner_radius=8)
            card.grid(row=0, column=idx % 4, sticky="nsew", padx=3, pady=3)
            ctk.CTkLabel(card, text=p["name"][:20], font=("Segoe UI", 12, "bold"),
                         text_color="#ECF0F1").pack(pady=(8, 2))
            ctk.CTkLabel(card, text=self.format_currency(p["selling_price"]),
                         font=("Segoe UI", 16, "bold"),
                         text_color="#2D9CDB").pack(pady=2)
            ctk.CTkButton(card, text="Add", width=60, height=25,
                          fg_color="#2D9CDB",
                          command=lambda pid=p["id"]: self._add_to_cart(pid)
                          ).pack(pady=5)

    def _add_to_cart(self, product_id):
        bm = self.managers["billing"]
        bm.add_to_cart(product_id, 1)
        self._update_cart_ui()

    def _update_cart_ui(self):
        bm = self.managers["billing"]
        cart = bm.get_cart()
        for w in self.cart_scroll.winfo_children():
            w.destroy()
        self._cart_row_frames.clear()
        sym = self.managers["config"].get("currency_symbol", "Rs.")
        for idx, item in enumerate(cart):
            bg = "#2a2a3e" if idx % 2 == 0 else "#1e1e32"
            row = ctk.CTkFrame(self.cart_scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=2, padx=2)
            row.grid_columnconfigure(0, weight=1)
            name_lbl = ctk.CTkLabel(row, text=item["name"][:18],
                                    font=("Segoe UI", 12, "bold"),
                                    text_color="#ECF0F1", anchor="w")
            name_lbl.grid(row=0, column=0, sticky="w", padx=(8, 4), pady=(4, 0))
            qty_frame = ctk.CTkFrame(row, fg_color="transparent")
            qty_frame.grid(row=1, column=0, sticky="w", padx=(8, 0), pady=(0, 4))
            btn_s = 26
            ctk.CTkButton(qty_frame, text="-", width=btn_s, height=btn_s,
                          fg_color="#E74C3C", hover_color="#c0392b",
                          font=("Segoe UI", 14, "bold"), corner_radius=4,
                          command=lambda pid=item["product_id"]: self._dec_qty(pid)
                          ).pack(side="left", padx=(0, 4))
            ctk.CTkLabel(qty_frame, text=str(item["quantity"]),
                         font=("Segoe UI", 14, "bold"),
                         text_color="#FFFFFF", width=28, anchor="center").pack(side="left")
            ctk.CTkButton(qty_frame, text="+", width=btn_s, height=btn_s,
                          fg_color="#27AE60", hover_color="#1e8449",
                          font=("Segoe UI", 14, "bold"), corner_radius=4,
                          command=lambda pid=item["product_id"]: self._inc_qty(pid)
                          ).pack(side="left", padx=(4, 0))
            price_text = f"{sym} {item['unit_price']:.2f}"
            ctk.CTkLabel(row, text=price_text, font=("Segoe UI", 11),
                         text_color="#7F8C8D").grid(row=0, column=1, padx=4, pady=(4, 0))
            sub_text = f"{sym} {item['subtotal']:.2f}"
            ctk.CTkLabel(row, text=sub_text, font=("Segoe UI", 13, "bold"),
                         text_color="#2D9CDB").grid(row=1, column=1, padx=4, pady=(0, 4))
            ctk.CTkButton(row, text="\u2716", width=btn_s, height=btn_s,
                          fg_color="transparent", text_color="#E74C3C",
                          hover_color="#3d1a1a", font=("Segoe UI", 12),
                          corner_radius=4,
                          command=lambda pid=item["product_id"]: self._remove_cart_item(pid)
                          ).grid(row=0, column=2, rowspan=2, padx=(4, 8), pady=2)
        count = bm.get_cart_count()
        self.cart_count_label.configure(text=f"({count} items)")
        subtotal = bm.get_subtotal()
        discount = bm.get_discount_amount()
        tax = bm.get_tax_amount()
        total = bm.get_total()
        self._summary_labels["Subtotal"].configure(text=self.format_currency(subtotal))
        self._summary_labels["Discount"].configure(text=self.format_currency(discount))
        self._summary_labels["Tax"].configure(text=self.format_currency(tax))
        self._summary_labels["TOTAL"].configure(text=self.format_currency(total))
        self._update_change()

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

    def refresh_customers(self):
        cm = self.managers["customer"]
        customers = cm.get_all_customers()
        names = ["Walk-in Customer"]
        self._customer_map = {None: None}
        for c in customers:
            label = c["name"]
            if c.get("is_premium"):
                label += " \U00002b50"
            names.append(label)
            self._customer_map[label] = c
        menu = self._customer_menu
        menu.configure(values=names)
        menu.set("Walk-in Customer")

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

    def _clear_cart(self):
        if not self.show_confirm("Clear the entire cart?"):
            return
        bm = self.managers["billing"]
        bm.clear_cart()
        self._customer_menu.set("Walk-in Customer")
        self._discount_var.set("0")
        self._special_msg_var.set("")
        self._update_cart_ui()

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
            invoice = bm.process_sale(user["id"], method, paid)
            logger = self.managers.get("logger")
            if logger:
                logger.audit(user["id"], "PROCESS_SALE", "sale", invoice["id"],
                             f"Invoice: {invoice['invoice_number']}")
            self._update_cart_ui()
            self._show_receipt(invoice)
        except ValueError as e:
            self.show_error(str(e))

    def _show_receipt(self, invoice, is_past=False):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Receipt")
        dialog.geometry("440x760")
        dialog.transient(self)
        dialog.focus_force()
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._close_receipt(dialog))
        dialog.configure(fg_color="#FFFFFF")

        config = self.managers["config"]
        sym = config.get("currency_symbol", "Rs.")

        top_buttons = ctk.CTkFrame(dialog, fg_color="#FFFFFF", corner_radius=0)
        top_buttons.pack(side="top", fill="x", padx=0, pady=0)
        btn_sep = ctk.CTkFrame(top_buttons, fg_color="#E0E0F0", height=1)
        btn_sep.pack(fill="x")
        btn_row = ctk.CTkFrame(top_buttons, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(8, 8))
        ctk.CTkButton(btn_row, text="\U0001f5a8  Print",
                      command=lambda: self._print_receipt(invoice, dialog),
                      fg_color="#6C63FF", hover_color="#5a52e0",
                      corner_radius=8, font=("Segoe UI", 12, "bold"),
                      ).pack(side="left", padx=2, expand=True, fill="x")
        ctk.CTkButton(btn_row, text="\U0001f4be  Save PDF",
                      command=lambda: self._save_pdf(invoice),
                      fg_color="#40C4FF", hover_color="#35a8d4",
                      corner_radius=8, font=("Segoe UI", 12),
                      ).pack(side="left", padx=2, expand=True, fill="x")
        if is_past:
            ctk.CTkButton(btn_row, text="\U0001f504  Use as Template",
                          command=lambda: self._use_as_template(invoice, dialog),
                          fg_color="#00BFA6", hover_color="#00a88f",
                          corner_radius=8, font=("Segoe UI", 12, "bold"),
                          ).pack(side="left", padx=2, expand=True, fill="x")
        else:
            ctk.CTkButton(btn_row, text="\U0001f504  New Sale",
                          command=lambda: self._close_and_new(dialog),
                          fg_color="#00BFA6", hover_color="#00a88f",
                          corner_radius=8, font=("Segoe UI", 12, "bold"),
                          ).pack(side="left", padx=2, expand=True, fill="x")
        ctk.CTkButton(btn_row, text="\u2716  Close",
                      command=lambda: self._close_receipt(dialog),
                      fg_color="#E74C3C", hover_color="#c0392b",
                      corner_radius=8, font=("Segoe UI", 12),
                      ).pack(side="left", padx=2, expand=True, fill="x")

        scroll = ctk.CTkScrollableFrame(dialog, fg_color="#FFFFFF", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        body = ctk.CTkFrame(scroll, fg_color="#FFFFFF", corner_radius=0)
        body.pack(fill="both", expand=True, padx=16, pady=8)

        logo_path = config.get("store_logo_path", "")
        if logo_path and os.path.exists(logo_path):
            try:
                from PIL import Image
                img = Image.open(logo_path)
                max_w, max_h = 160, 60
                w, h = img.size
                ratio = min(max_w / w, max_h / h, 1)
                nw, nh = int(w * ratio), int(h * ratio)
                ctk_img = ctk.CTkImage(img, size=(nw, nh))
                ctk.CTkLabel(body, image=ctk_img, text="",
                             fg_color="transparent").pack(pady=(0, 4))
            except Exception:
                pass
        ctk.CTkLabel(body, text=config.get("store_name", "My Superstore"),
                     font=("Segoe UI", 20, "bold"), text_color="#1A1A2E",
                     fg_color="transparent").pack()
        addr = config.get("store_address", "")
        phone = config.get("store_phone", "")
        if addr:
            ctk.CTkLabel(body, text=addr, font=("Segoe UI", 10),
                         text_color="#5A5A7A", fg_color="transparent").pack()
        if phone:
            ctk.CTkLabel(body, text=f"\u260e  {phone}", font=("Segoe UI", 10),
                         text_color="#5A5A7A", fg_color="transparent").pack()

        # ── BARCODE ──
        barcode_img = self._generate_barcode_image(invoice["invoice_number"])
        if barcode_img:
            ctk.CTkLabel(body, image=barcode_img, text="",
                         fg_color="transparent").pack(pady=(4, 2))

        ctk.CTkLabel(body, text="", fg_color="transparent").pack(pady=2)
        info_card = ctk.CTkFrame(body, fg_color="#F5F5FF", corner_radius=10)
        info_card.pack(fill="x", pady=4)

        ctk.CTkLabel(info_card, text="I N V O I C E   I N F O",
                     font=("Segoe UI", 9, "bold"), text_color="#6C63FF",
                     fg_color="transparent").pack(pady=(6, 2))

        def info_row(parent, label, val, val_color="#1A1A2E"):
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=1)
            ctk.CTkLabel(r, text=label, font=("Segoe UI", 10),
                         text_color="#5A5A7A", fg_color="transparent").pack(side="left")
            ctk.CTkLabel(r, text=val, font=("Segoe UI", 10, "bold"),
                         text_color=val_color, fg_color="transparent").pack(side="right")

        info_row(info_card, "Invoice #", invoice["invoice_number"], "#6C63FF")
        info_row(info_card, "Date", invoice.get("created_at", "")[:19])
        user = self.managers["auth"].get_current_user()
        cashier_name = user["full_name"] if user else ""
        info_row(info_card, "Cashier", cashier_name)

        customer_name = invoice.get("customer_name", "")
        customer_id = invoice.get("customer_id", "")
        if customer_name:
            cid_text = f"#{customer_id}" if customer_id else ""
            info_row(info_card, "Customer", f"{customer_name}  {cid_text}" if cid_text else customer_name)

        ctk.CTkLabel(body, text="", fg_color="transparent").pack(pady=2)
        div = ctk.CTkFrame(body, fg_color="#E0E0F0", height=1)
        div.pack(fill="x", pady=2)

        ctk.CTkLabel(body, text="D E T A I L E D   B I L L",
                     font=("Segoe UI", 11, "bold"), text_color="#6C63FF",
                     fg_color="transparent").pack(pady=(6, 2))

        hdr_bar = ctk.CTkFrame(body, fg_color="#6C63FF", corner_radius=6)
        hdr_bar.pack(fill="x", pady=(2, 2))
        ctk.CTkLabel(hdr_bar,
                     text=f"{'Item Description':<24s}{'Qty':>5s}{'Rate':>8s}{'Total':>8s}",
                     font=("Consolas", 9), text_color="#FFFFFF",
                     fg_color="transparent").pack(padx=8, pady=3)

        for idx, item in enumerate(invoice.get("items", [])):
            bg = "#F8F8FC" if idx % 2 == 0 else "#FFFFFF"
            r = ctk.CTkFrame(body, fg_color=bg, corner_radius=4)
            r.pack(fill="x", pady=1)
            ctk.CTkLabel(r,
                         text=f"{item['name'][:22]:<24s}"
                              f"{item['quantity']:>5.0f}"
                              f"{item['unit_price']:>8.2f}"
                              f"{item['subtotal']:>8.2f}",
                         font=("Consolas", 9), text_color="#1A1A2E",
                         fg_color=bg, anchor="w").pack(padx=8, pady=2, fill="x")

        div2 = ctk.CTkFrame(body, fg_color="#E0E0F0", height=1)
        div2.pack(fill="x", pady=(6, 2))

        summary = ctk.CTkFrame(body, fg_color="#F5F5FF", corner_radius=12)
        summary.pack(fill="x", pady=4)

        ctk.CTkLabel(summary, text="B I L L   S U M M A R Y",
                     font=("Segoe UI", 10, "bold"), text_color="#6C63FF",
                     fg_color="transparent").pack(pady=(8, 4))

        subtotal = invoice.get("subtotal", 0)
        discount = invoice.get("discount", 0)
        pct = invoice.get("discount_percent", 0)
        discounted_amt = subtotal - discount
        tax = invoice.get("tax_amount", 0)
        total = invoice.get("total_amount", 0)

        def sr(parent, label, amount, clr="#1A1A2E", bld=False, sz=11):
            f = ("Segoe UI", sz, "bold") if bld else ("Segoe UI", sz)
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(fill="x", padx=16, pady=1)
            ctk.CTkLabel(r, text=label, font=f, text_color=clr,
                         fg_color="transparent").pack(side="left")
            ctk.CTkLabel(r, text=f"{sym} {amount:>9.2f}", font=f, text_color=clr,
                         fg_color="transparent").pack(side="right")

        sr(summary, "Subtotal", subtotal)
        if discount > 0:
            sr(summary, f"Discount ({pct:.0f}%)", -discount, "#E74C3C")
            sr(summary, "Discounted Amount", discounted_amt, "#00BFA6", True)
        sr(summary, "Tax", tax)
        dash = ctk.CTkFrame(summary, fg_color="#D0D0E8", height=1)
        dash.pack(fill="x", padx=16, pady=4)
        sr(summary, "TOTAL BILL", total, "#6C63FF", True, 16)

        ctk.CTkLabel(body, text="", fg_color="transparent").pack(pady=2)
        pay_card = ctk.CTkFrame(body, fg_color="#FAFAFE", corner_radius=10)
        pay_card.pack(fill="x", pady=2)
        ctk.CTkLabel(pay_card, text="P A Y M E N T   D E T A I L S",
                     font=("Segoe UI", 9, "bold"), text_color="#6C63FF",
                     fg_color="transparent").pack(pady=(6, 2))
        paid = invoice.get("paid_amount", 0)
        change = invoice.get("change_amount", 0)
        method = invoice.get("payment_method", "").upper()
        for lbl, val in [("Paid", f"{sym} {paid:.2f}"),
                          ("Change", f"{sym} {change:.2f}"),
                          ("Payment Mode", method)]:
            r = ctk.CTkFrame(pay_card, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=1)
            ctk.CTkLabel(r, text=lbl, font=("Segoe UI", 10), text_color="#5A5A7A",
                         fg_color="transparent").pack(side="left")
            ctk.CTkLabel(r, text=val, font=("Segoe UI", 10, "bold"), text_color="#1A1A2E",
                         fg_color="transparent").pack(side="right")

        special_msg = invoice.get("special_message", "")
        if special_msg:
            ctk.CTkLabel(body, text="", fg_color="transparent").pack(pady=1)
            sp_sep = ctk.CTkFrame(body, fg_color="#E0E0F0", height=1)
            sp_sep.pack(fill="x", pady=2)
            is_holiday = any(w in special_msg.lower()
                             for w in ["eid", "mubarak", "ramadan", "diwali", "christmas"])
            msg_color = "#6C63FF" if is_holiday else "#1A1A2E"
            ctk.CTkLabel(body, text=special_msg,
                         font=("Segoe UI", 14, "bold" if is_holiday else "italic"),
                         text_color=msg_color, fg_color="transparent").pack(pady=(2, 0))

        ctk.CTkLabel(body, text="", fg_color="transparent").pack(pady=2)
        ft_sep = ctk.CTkFrame(body, fg_color="#E0E0F0", height=1)
        ft_sep.pack(fill="x", pady=2)
        ctk.CTkLabel(body, text=config.get("receipt_footer", "Thank you!"),
                     font=("Segoe UI", 12, "italic"), text_color="#00BFA6",
                     fg_color="transparent").pack()
        rmsg = config.get("receipt_message", "")
        if rmsg:
            ctk.CTkLabel(body, text=rmsg, font=("Segoe UI", 9),
                         text_color="#5A5A7A", fg_color="transparent").pack()

        self.focus_barcode()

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
                from PIL import Image
                return ctk.CTkImage(pil_img, size=(280, 70))
        except Exception:
            pass
        return None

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
