import customtkinter as ctk
from tkinter import ttk
from ui.base_screen import BaseScreen


class CustomerScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        p = self.managers.get("theme")
        pal = p.current if p else {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=25, pady=(20, 5))
        header.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(header, text="\U0001f465  Customers",
                     font=("Segoe UI", 24, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).grid(row=0, column=0)
        self._count_label = ctk.CTkLabel(header, text="",
                                         font=("Segoe UI", 13),
                                         text_color=pal.get("text_muted", "#6B6B8A"))
        self._count_label.grid(row=0, column=1, padx=15)

        self._search_var = ctk.StringVar()
        self._search_var.trace("w", lambda *a: self._do_search())
        ctk.CTkEntry(header, textvariable=self._search_var,
                     placeholder_text="Search name/phone...",
                     width=200).grid(row=0, column=2, padx=5, sticky="e")
        ctk.CTkButton(header, text="+ Add Customer",
                      command=self._add_dialog,
                      fg_color="#6C63FF", corner_radius=8,
                      ).grid(row=0, column=3, padx=5)

        stats_bar = ctk.CTkFrame(self, fg_color="transparent")
        stats_bar.grid(row=1, column=0, sticky="ew", padx=25, pady=5)

        table_frame = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"),
                                    corner_radius=14)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=5)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        cols = ("Code", "Name", "Phone", "Email", "Type", "Discount", "Visits", "Total Spent")
        self.tree = ttk.Treeview(table_frame, columns=cols,
                                 show="headings", selectmode="browse")
        widths = [90, 200, 120, 180, 80, 70, 60, 100]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda e: self._edit_dialog())
        self.tree.bind("<Button-3>", self._show_context_menu)

        self._ctx_menu = ctk.CTkFrame(self, fg_color="transparent")

        ctk.CTkButton(header, text="View History",
                      command=self._view_purchase_history,
                      fg_color="#A66CFF", corner_radius=8,
                      ).grid(row=0, column=4, padx=5)

        if p:
            p.style_treeview(self.tree)

    def refresh(self):
        cm = self.managers["customer"]
        customers = cm.get_all_customers()
        self._populate(customers)

    def _populate(self, customers):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for c in customers:
            ctype = "\U00002b50 Premium" if c["is_premium"] else "Regular"
            code = c.get("customer_code") or f"CUS-{c['id']:05d}"
            self.tree.insert("", "end", iid=str(c["id"]), values=(
                code,
                c["name"],
                c.get("phone", ""),
                c.get("email", ""),
                ctype,
                f"{c.get('discount_rate', 0)}%",
                c.get("total_visits", 0),
                f"{c.get('total_spent', 0):.2f}",
            ))
        self._count_label.configure(text=f"({len(customers)} customers)")

    def _do_search(self):
        q = self._search_var.get().strip()
        cm = self.managers["customer"]
        if q:
            self._populate(cm.search_customers(q))
        else:
            self.refresh()

    def _show_context_menu(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        menu = ctk.CTkToplevel(self)
        menu.title("")
        menu.geometry(f"+{event.x_root}+{event.y_root}")
        menu.transient(self)
        menu.grab_set()
        menu.overrideredirect(True)
        menu.focus()
        ctk.CTkButton(menu, text="Edit Customer",
                      command=lambda: self._edit_dialog() or menu.destroy(),
                      fg_color="transparent", hover_color="#2a2a3e",
                      anchor="w", width=160).pack(fill="x", padx=2, pady=2)
        ctk.CTkButton(menu, text="Delete Customer",
                      command=lambda: self._delete() or menu.destroy(),
                      fg_color="transparent", hover_color="#2a2a3e",
                      anchor="w", width=160).pack(fill="x", padx=2, pady=2)
        menu.bind("<FocusOut>", lambda e: menu.destroy())

    def _add_dialog(self):
        CustomerDialog(self, self.managers, None)

    def _edit_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        cm = self.managers["customer"]
        cust = cm.get_customer_by_id(cid)
        if cust:
            CustomerDialog(self, self.managers, cust)

    def _delete(self):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        cm = self.managers["customer"]
        cust = cm.get_customer_by_id(cid)
        if not cust:
            return
        if self.show_confirm(f"Delete customer '{cust['name']}'?"):
            cm.delete_customer(cid)
            self.refresh()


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

    def _view_purchase_history(self):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        cm = self.managers["customer"]
        cust = cm.get_customer_by_id(cid)
        if not cust:
            return
        hm = self.managers.get("billing_history")
        if not hm:
            return
        sales = hm.get_sales_by_customer(cid)
        win = ctk.CTkToplevel(self)
        win.title(f"Purchase History - {cust['name']}")
        win.geometry("850x550")
        win.transient(self)
        win.grab_set()
        p = self.managers.get("theme")
        pal = p.current if p else {}
        win.configure(fg_color=pal.get("card_bg", "#1a1a34"))
        main = ctk.CTkFrame(win, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=15, pady=15)
        header_frame = ctk.CTkFrame(main, fg_color="transparent")
        header_frame.pack(fill="x")
        ctk.CTkLabel(header_frame, text=f"Purchase History: {cust['name']}",
                     font=("Segoe UI", 18, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).pack(anchor="w")
        ctk.CTkLabel(header_frame, text=f"Total Spent: ${cust.get('total_spent', 0):.2f}  |  "
                                        f"Visits: {cust.get('total_visits', 0)}",
                     font=("Segoe UI", 12),
                     text_color=pal.get("text_muted", "#6B6B8A")).pack(anchor="w", pady=(0, 10))
        if not sales:
            ctk.CTkLabel(main, text="No purchase history found.",
                         font=("Segoe UI", 13),
                         text_color="#7F8C8D").pack(expand=True)
            return
        cols = ("Invoice #", "Date", "Items", "Total", "Method")
        tree = ttk.Treeview(main, columns=cols, show="headings", height=12)
        for col, w in zip(cols, [140, 160, 60, 90, 80]):
            tree.heading(col, text=col)
            tree.column(col, width=w)
        tree.pack(fill="both", expand=True, pady=(0, 10))
        if p:
            p.style_treeview(tree)
        sale_map = {}
        for s in sales:
            inv = s["invoice_number"]
            sale_map[inv] = s
            tree.insert("", "end", values=(
                inv,
                s.get("created_at", "")[:19],
                len(s.get("items", [])),
                f"${s['total_amount']:.2f}",
                s.get("payment_method", "").upper(),
            ))
        btn_frame = ctk.CTkFrame(main, fg_color="transparent")
        btn_frame.pack(fill="x")
        ctk.CTkButton(btn_frame, text="View Receipt", fg_color="#6C63FF",
                      command=lambda: self._show_customer_receipt(tree, sale_map, win),
                      width=120).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Close", fg_color="#7F8C8D",
                      command=win.destroy, width=100).pack(side="right", padx=5)
        tree.bind("<Double-1>", lambda e: self._show_customer_receipt(tree, sale_map, win))

    def _show_customer_receipt(self, tree, sale_map, parent_win):
        sel = tree.selection()
        if not sel:
            return
        inv = tree.item(sel[0], "values")[0]
        sale = sale_map.get(inv)
        if not sale:
            return
        from tkinter import Toplevel, Frame, Label, Canvas, Scrollbar, Button, NW
        config = self.managers["config"]
        sym = config.get("currency_symbol", "Rs.")
        store = config.get("store_name", "My Superstore")
        addr = config.get("store_address", "")
        phone = config.get("store_phone", "")
        footer = config.get("receipt_footer", "Thank you!")
        rmsg = config.get("receipt_message", "")
        win = Toplevel(parent_win)
        win.title(f"Receipt - {sale['invoice_number']}")
        win.configure(bg="white")
        win.geometry("580x700")
        btn_frame = Frame(win, bg="white")
        btn_frame.pack(fill="x", padx=10, pady=6)
        Button(btn_frame, text="Reprint PDF", bg="#6C63FF", fg="white",
               command=lambda: self._reprint_customer_pdf(sale),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Close", bg="#E74C3C", fg="white",
               command=win.destroy,
               relief="flat", padx=8, pady=2).pack(side="right", padx=2, expand=True, fill="x")
        canvas = Canvas(win, bg="white", highlightthickness=0)
        scrollbar = Scrollbar(win, orient="vertical", command=canvas.yview)
        scroll_frame = Frame(canvas, bg="white")
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor=NW, tags="inner")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        body = scroll_frame
        def L(parent, text, **kw):
            font = kw.pop("font", ("Segoe UI", 10))
            fg = kw.pop("fg", "black")
            bg = kw.pop("bg", "white")
            return Label(parent, text=text, font=font, fg=fg, bg=bg, **kw)
        L(body, store, font=("Segoe UI", 20, "bold"), fg="#1A1A2E").pack(pady=(10, 2))
        if addr:
            L(body, addr, fg="#5A5A7A").pack()
        if phone:
            L(body, phone, fg="#5A5A7A").pack()
        barcode_img = self._generate_barcode_image_tk(sale["invoice_number"])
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
        irow(info_card, "Invoice #", sale["invoice_number"], "#6C63FF")
        irow(info_card, "Date", sale.get("created_at", "")[:19])
        irow(info_card, "Cashier", sale.get("cashier_name", ""))
        cname = sale.get("customer_name", "")
        cid = sale.get("customer_id", "")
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
        for idx, item in enumerate(sale.get("items", [])):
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
        subt = sale.get("subtotal", 0)
        disc = sale.get("discount", 0)
        pct = sale.get("discount_percent", 0)
        dsc_amt = subt - disc
        tax = sale.get("tax_amount", 0)
        tot = sale.get("total_amount", 0)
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
        paid = sale.get("paid_amount", 0)
        change = sale.get("change_amount", 0)
        method = sale.get("payment_method", "").upper()
        for lbl, val in [("Paid", f"{sym} {paid:.2f}"),
                          ("Change", f"{sym} {change:.2f}"),
                          ("Payment Mode", method)]:
            r = Frame(pay_card, bg="#FAFAFE")
            r.pack(fill="x", padx=14, pady=1)
            Label(r, text=lbl, font=("Segoe UI", 10), fg="#5A5A7A", bg="#FAFAFE").pack(side="left")
            Label(r, text=val, font=("Segoe UI", 10, "bold"), fg="#1A1A2E",
                  bg="#FAFAFE").pack(side="right")
        smsg = sale.get("special_message", "")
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

    def _reprint_customer_pdf(self, sale):
        from tkinter import filedialog
        pdf_gen = self.managers.get("pdf_gen")
        if not pdf_gen:
            self.show_error("PDF Generator not available")
            return
        user = self.managers["auth"].get_current_user()
        sale["cashier_name"] = user["full_name"] if user else ""
        sale["date"] = sale.get("created_at", "")
        cid = sale.get("customer_id")
        if cid:
            cm = self.managers["customer"]
            cust = cm.get_customer_by_id(cid)
            sale["customer_code"] = cust.get("customer_code", f"CUS-{cid:05d}") if cust else f"CUS-{cid:05d}"
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"receipt_{sale['invoice_number']}_{ts}.pdf",
        )
        if not filepath:
            return
        success = pdf_gen.generate_receipt(sale, filepath)
        if success:
            self.show_success(f"PDF saved to {filepath}")
        else:
            self.show_error("Failed to generate PDF")

class CustomerDialog(ctk.CTkToplevel):
    def __init__(self, parent_screen, managers, customer):
        super().__init__(parent_screen)
        self.parent_screen = parent_screen
        self.managers = managers
        self.customer = customer
        self.title("Edit Customer" if customer else "Add Customer")
        self.geometry("450x400")
        self.transient(parent_screen)
        self.grab_set()
        self._build_form()
        if customer:
            self._load()
        self.center_on_screen()

    def center_on_screen(self):
        self.update_idletasks()
        w, h = 450, 400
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
            ("name", "Name*"),
            ("phone", "Phone"),
            ("email", "Email"),
            ("address", "Address"),
        ]
        for i, (key, label) in enumerate(fields):
            ctk.CTkLabel(main, text=label).grid(row=i, column=0, sticky="w", pady=4)
            if key == "address":
                txt = ctk.CTkTextbox(main, height=50)
                txt.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
                self._entries[key] = txt
            else:
                e = ctk.CTkEntry(main)
                e.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
                self._entries[key] = e
        self._premium_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(main, text="Premium Customer",
                        variable=self._premium_var,
                        command=self._toggle_premium,
                        font=("Segoe UI", 12),
                        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=6)
        ctk.CTkLabel(main, text="Discount Rate (%)").grid(row=6, column=0, sticky="w", pady=4)
        self._discount_var = ctk.StringVar(value="0")
        self._discount_entry = ctk.CTkEntry(main, textvariable=self._discount_var, width=80)
        self._discount_entry.grid(row=6, column=1, sticky="w", padx=(10, 0), pady=4)
        self._discount_entry.configure(state="disabled", text_color="#6B6B8A")
        ctk.CTkLabel(main, text="Notes").grid(row=7, column=0, sticky="nw", pady=4)
        self._notes_text = ctk.CTkTextbox(main, height=50)
        self._notes_text.grid(row=7, column=1, sticky="ew", padx=(10, 0), pady=4)
        self._error_label = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        self._error_label.grid(row=8, column=0, columnspan=2, pady=5)
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self._save,
                      fg_color="#6C63FF").pack(side="right", padx=5)

    def _toggle_premium(self):
        if self._premium_var.get():
            self._discount_entry.configure(state="normal", text_color="#EAEAFF")
        else:
            self._discount_entry.configure(state="disabled", text_color="#6B6B8A")
            self._discount_var.set("0")

    def _load(self):
        c = self.customer
        self._entries["name"].insert(0, c.get("name", ""))
        self._entries["phone"].insert(0, c.get("phone", "") or "")
        self._entries["email"].insert(0, c.get("email", "") or "")
        self._entries["address"].insert("1.0", c.get("address", "") or "")
        if c.get("is_premium"):
            self._premium_var.set(True)
            self._discount_var.set(str(c.get("discount_rate", 0)))
            self._toggle_premium()
        self._notes_text.insert("1.0", c.get("notes", "") or "")

    def _save(self):
        try:
            name = self._entries["name"].get().strip()
            if not name:
                raise ValueError("Name is required")
            phone = self._entries["phone"].get().strip()
            email = self._entries["email"].get().strip()
            address = self._entries["address"].get("1.0", "end-1c").strip()
            is_premium = self._premium_var.get()
            discount_rate = 0
            if is_premium:
                try:
                    discount_rate = float(self._discount_var.get() or 0)
                except ValueError:
                    raise ValueError("Invalid discount rate")
                if discount_rate < 0 or discount_rate > 100:
                    raise ValueError("Discount must be 0-100")
            notes = self._notes_text.get("1.0", "end-1c").strip()
            cm = self.managers["customer"]
            if self.customer:
                cm.update_customer(
                    self.customer["id"],
                    name=name, phone=phone, email=email, address=address,
                    is_premium=is_premium, discount_rate=discount_rate,
                    notes=notes,
                )
            else:
                cm.add_customer(
                    name=name, phone=phone, email=email, address=address,
                    is_premium=is_premium, discount_rate=discount_rate,
                    notes=notes,
                )
            self.parent_screen.refresh()
            self.destroy()
        except ValueError as e:
            self._error_label.configure(text=str(e))
