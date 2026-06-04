import os
import customtkinter as ctk
from tkinter import ttk
from tkcalendar import DateEntry
from ui.base_screen import BaseScreen
from datetime import datetime


class SupplierScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._selected_supplier = None
        self._recip_map = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        p = self.managers.get("theme")
        pal = p.current if p else {}

        # ── LEFT: Supplier list ──
        left = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"), width=280, corner_radius=10)
        left.grid(row=0, column=0, sticky="ns", padx=(20, 5), pady=10)
        left.grid_propagate(False)

        ctk.CTkLabel(left, text="Suppliers", font=("Segoe UI", 18, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).pack(pady=(15, 0), padx=15, anchor="w")
        self._count_lbl = ctk.CTkLabel(left, text="", font=("Segoe UI", 11),
                                       text_color=pal.get("text_muted", "#6B6B8A"))
        self._count_lbl.pack(padx=15, anchor="w")

        self._search_var = ctk.StringVar()
        self._search_var.trace("w", lambda *a: self._filter_list())
        ctk.CTkEntry(left, textvariable=self._search_var,
                     placeholder_text="Search...").pack(pady=(8, 8), padx=15, fill="x")
        ctk.CTkButton(left, text="+ Add Supplier", command=self._add_supplier_dialog,
                      fg_color="#6C63FF").pack(pady=(0, 8), padx=15, fill="x")
        self._list_frame = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self._list_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # ── RIGHT: Detail panel ──
        right = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"), corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 20), pady=10)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(4, weight=1)

        # Right panel rows:
        # 0: Header (Edit, +Bill, +Payment, Statement)
        # 1: Summary cards (Total Bills, Total Paid, Remaining)
        # 2: Info bar
        # 3: Filter frame (From/To dates, Go, Export)
        # 4: Ledger treeview (expands)
        # 5: Status bar

        # Header row
        hdr = ctk.CTkFrame(right, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        hdr.grid_columnconfigure(0, weight=1)
        self._detail_header = ctk.CTkLabel(hdr, text="Select a supplier",
                                           font=("Segoe UI", 20, "bold"),
                                           text_color=pal.get("text_primary", "#EAEAFF"))
        self._detail_header.grid(row=0, column=0, sticky="w")

        btn_hdr = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_hdr.grid(row=0, column=1, sticky="e")
        self._edit_btn = ctk.CTkButton(btn_hdr, text="Edit", width=50, fg_color="#FFA726",
                                       command=self._edit_supplier_dialog)
        self._edit_btn.pack(side="left", padx=2)
        self._bill_btn = ctk.CTkButton(btn_hdr, text="+ Bill", width=65, fg_color="#E74C3C",
                                       command=lambda: self._open_txn_dialog("purchase_invoice"))
        self._bill_btn.pack(side="left", padx=2)
        self._pay_btn = ctk.CTkButton(btn_hdr, text="+ Payment", width=80, fg_color="#27AE60",
                                      command=lambda: self._open_txn_dialog("payment_given"))
        self._pay_btn.pack(side="left", padx=2)
        self._stmt_btn = ctk.CTkButton(btn_hdr, text="Statement", width=75, fg_color="#6C63FF",
                                       command=self._show_statement_dialog)
        self._stmt_btn.pack(side="left", padx=2)
        self._refresh_btn = ctk.CTkButton(btn_hdr, text="\u21bb", width=35, fg_color="#7F8C8D",
                                          command=self.refresh)
        self._refresh_btn.pack(side="left", padx=2)
        self._toggle_buttons(False)

        # Summary cards: Dashboard-style payment overview
        sf = ctk.CTkFrame(right, fg_color="transparent")
        sf.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        sf.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._stat_labels = {}
        self._stat_cards = {}
        dash_stats = [
            ("\u2211  Total Bills", "total_purchases", "#E74C3C", "Total purchase amount"),
            ("\u2713  Total Paid", "total_payments_given", "#27AE60", "Payments made to supplier"),
            ("\u25b6  Outstanding", "outstanding_balance", "#FFA726", "Amount due to supplier"),
            ("\u2691  Status", "status", "#6C63FF", "Account status"),
        ]
        for i, (label, key, color, subtitle) in enumerate(dash_stats):
            card = ctk.CTkFrame(sf, fg_color=pal.get("bg_secondary", "#16162b"), corner_radius=10,
                                border_width=1, border_color=color)
            card.grid(row=0, column=i, sticky="nsew", padx=4)
            card.grid_columnconfigure(0, weight=1)
            # Accent top bar
            accent = ctk.CTkFrame(card, fg_color=color, height=3, corner_radius=0)
            accent.grid(row=0, column=0, sticky="ew")
            accent.grid_propagate(False)
            # Label
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 10, "bold"),
                         text_color=color).grid(row=1, column=0, pady=(8, 0), padx=8, sticky="w")
            # Amount / status value
            lbl = ctk.CTkLabel(card, text="0.00", font=("Segoe UI", 20, "bold"),
                               text_color=pal.get("text_primary", "#EAEAFF"))
            lbl.grid(row=2, column=0, pady=(0, 2), padx=8, sticky="w")
            self._stat_labels[key] = lbl
            # Subtitle
            ctk.CTkLabel(card, text=subtitle, font=("Segoe UI", 8),
                         text_color=pal.get("text_muted", "#6B6B8A")
                         ).grid(row=3, column=0, pady=(0, 6), padx=8, sticky="w")
            self._stat_cards[key] = card

        # Supplier info bar
        info_bar = ctk.CTkFrame(right, fg_color="transparent")
        info_bar.grid(row=2, column=0, sticky="ew", padx=20, pady=2)
        self._info_lbl = ctk.CTkLabel(info_bar, text="", font=("Segoe UI", 11),
                                      text_color=pal.get("text_muted", "#6B6B8A"), anchor="w")
        self._info_lbl.pack(fill="x")

        # Ledger table with date filter
        ff = ctk.CTkFrame(right, fg_color="transparent")
        ff.grid(row=3, column=0, sticky="ew", padx=20, pady=(5, 2))
        ctk.CTkLabel(ff, text="From:", font=("Segoe UI", 11)).pack(side="left", padx=2)
        self._from_de = DateEntry(ff, date_pattern="yyyy-mm-dd", width=10,
                                  background="#1a1a34", foreground="#EAEAFF",
                                  borderwidth=0, selectbackground="#6C63FF")
        self._from_de.set_date(datetime(2000, 1, 1))
        self._from_de.pack(side="left", padx=2)
        ctk.CTkLabel(ff, text="To:", font=("Segoe UI", 11)).pack(side="left", padx=2)
        self._to_de = DateEntry(ff, date_pattern="yyyy-mm-dd", width=10,
                                background="#1a1a34", foreground="#EAEAFF",
                                borderwidth=0, selectbackground="#6C63FF")
        self._to_de.pack(side="left", padx=2)
        ctk.CTkButton(ff, text="Go", width=45, fg_color="#6C63FF",
                      command=self._refresh_ledger).pack(side="left", padx=2)
        ctk.CTkButton(ff, text="Reset", width=50, fg_color="#7F8C8D",
                      command=self._reset_date_filter).pack(side="left", padx=2)
        ctk.CTkButton(ff, text="Export", width=60, fg_color="#2D9CDB",
                      command=self._export_ledger).pack(side="left", padx=2)
        ctk.CTkLabel(ff, text="[Del]=Delete entry", font=("Segoe UI", 9),
                     text_color=pal.get("text_muted", "#6B6B8A")).pack(side="right", padx=5)

        cols = ("Date", "Type", "Ref #", "Description", "Amount", "Balance", "Receipt")
        self._tree = ttk.Treeview(right, columns=cols, show="headings", height=12)
        widths = [120, 110, 90, 180, 90, 100, 70]
        for col, w in zip(cols, widths):
            self._tree.heading(col, text=col)
            anchor = "center" if col == "Receipt" else ("e" if col in ("Amount", "Balance") else "w")
            self._tree.column(col, width=w, anchor=anchor)
        self._tree.grid(row=4, column=0, sticky="nsew", padx=20, pady=3)
        ts = ttk.Scrollbar(right, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=ts.set)
        ts.grid(row=4, column=1, sticky="ns")

        if p:
            p.style_treeview(self._tree)

        self._tree.tag_configure("debit", foreground="#E74C3C")
        self._tree.tag_configure("credit", foreground="#27AE60")
        self._tree.tag_configure("debit_bg", background="#2D1B1B")
        self._tree.tag_configure("credit_bg", background="#1B2D1B")

        self._tree.bind("<Delete>", lambda e: self._delete_ledger_entry())
        self._tree.bind("<Double-1>", lambda e: self._on_ledger_double_click())

        # Status bar
        self._status_lbl = ctk.CTkLabel(right, text="", font=("Segoe UI", 10),
                                        text_color=pal.get("text_muted", "#6B6B8A"))
        self._status_lbl.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 5))

    def _toggle_buttons(self, show):
        s = "normal" if show else "disabled"
        for b in [self._edit_btn, self._bill_btn, self._pay_btn, self._stmt_btn]:
            b.configure(state=s)

    def _get_user_id(self):
        u = self.managers["auth"].get_current_user()
        return u["id"] if u else 1

    # ── Supplier list ──

    def refresh(self):
        sm = self.managers["supplier"]
        suppliers = sm.get_all_suppliers()
        self._rebuild_list(suppliers)
        if self._selected_supplier:
            fresh = sm.get_supplier_by_id(self._selected_supplier["id"])
            if fresh:
                self._selected_supplier = fresh
                self._select_supplier(fresh["id"])

    def _rebuild_list(self, suppliers):
        for w in self._list_frame.winfo_children():
            w.destroy()
        p = self.managers.get("theme")
        pal = p.current if p else {}
        for idx, s in enumerate(suppliers):
            if idx > 0 and idx % 10 == 0:
                self.update_idletasks()
            card = ctk.CTkFrame(self._list_frame, fg_color=pal.get("bg_tertiary", "#1f1f3a"),
                                corner_radius=8, cursor="hand2")
            card.pack(fill="x", pady=2, padx=2)
            card.bind("<Button-1>", lambda e, sid=s["id"]: self._select_supplier(sid))
            code = s.get("supplier_code", "")
            name = f"{code} - {s['name']}" if code else s["name"]
            ctk.CTkLabel(card, text=name, font=("Segoe UI", 13, "bold"),
                         text_color=pal.get("text_primary", "#EAEAFF")).pack(anchor="w", padx=10, pady=(6, 0))
            bal = s.get("outstanding_balance", 0)
            if bal > 0:
                bt = f"Due: {self.format_currency(bal)}"
                bc = "#FF5252"
            else:
                adv = s.get("advance_balance", 0)
                bt = f"Advance: {self.format_currency(adv)}" if adv > 0 else "Settled"
                bc = "#6C63FF" if adv > 0 else pal.get("text_muted", "#6B6B8A")
            ctk.CTkLabel(card, text=bt, font=("Segoe UI", 10, "bold"),
                         text_color=bc).pack(anchor="w", padx=10, pady=(0, 6))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, sid=s["id"]: self._select_supplier(sid))
        self._count_lbl.configure(text=f"({len(suppliers)} suppliers)")

    def _filter_list(self):
        q = self._search_var.get().strip()
        sm = self.managers["supplier"]
        self._rebuild_list(sm.search_suppliers(q) if q else sm.get_all_suppliers())
        self._selected_supplier = None
        self._detail_header.configure(text="Select a supplier")
        self._toggle_buttons(False)
        for item in self._tree.get_children():
            self._tree.delete(item)

    def _select_supplier(self, sid):
        sm = self.managers["supplier"]
        sup = sm.get_supplier_by_id(sid)
        if not sup:
            return
        self._selected_supplier = sup
        self._toggle_buttons(True)
        code = sup.get("supplier_code", "")
        self._detail_header.configure(text=f"{code} - {sup['name']}" if code else sup["name"])
        for key in self._stat_labels:
            if key == "status":
                out = sup.get("outstanding_balance", 0)
                adv = sup.get("advance_balance", 0)
                if out > 0:
                    stxt = f"Due {self.format_currency(out)}"
                    sc = "#FF5252"
                    self._stat_cards[key].configure(border_color="#FF5252")
                elif adv > 0:
                    stxt = f"Advance {self.format_currency(adv)}"
                    sc = "#6C63FF"
                    self._stat_cards[key].configure(border_color="#6C63FF")
                else:
                    stxt = "\u2713 Settled"
                    sc = "#27AE60"
                    self._stat_cards[key].configure(border_color="#27AE60")
                self._stat_labels[key].configure(text=stxt, text_color=sc)
            else:
                self._stat_labels[key].configure(text=self.format_currency(sup.get(key, 0)))
        info_parts = []
        if sup.get("contact_person"):
            info_parts.append(f"Contact: {sup['contact_person']}")
        if sup.get("phone"):
            info_parts.append(f"Phone: {sup['phone']}")
        if sup.get("gst_number"):
            info_parts.append(f"GST: {sup['gst_number']}")
        if sup.get("business_type"):
            info_parts.append(f"Type: {sup['business_type']}")
        if sup.get("address"):
            info_parts.append(f"Address: {sup['address']}")
        self._info_lbl.configure(text="  |  ".join(info_parts) if info_parts else "")
        self._refresh_ledger()
        ltx = sup.get("last_transaction_date", "") or "N/A"
        lpy = sup.get("last_payment_date", "") or "N/A"
        self._status_lbl.configure(text=f"Last: {ltx[:16] if ltx != 'N/A' else 'N/A'}  |  Last Payment: {lpy[:16] if lpy != 'N/A' else 'N/A'}")

    # ── Add / Edit supplier ──

    def _add_supplier_dialog(self):
        self._supplier_form(None)

    def _edit_supplier_dialog(self):
        if self._selected_supplier:
            self._supplier_form(self._selected_supplier)

    def _supplier_form(self, supplier):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Edit Supplier" if supplier else "Add Supplier")
        dlg.geometry("480x480")
        dlg.transient(self)
        dlg.grab_set()

        main = ctk.CTkScrollableFrame(dlg, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)

        entries = {}
        fields = [("name", "Name*"), ("contact_person", "Contact Person"),
                  ("phone", "Phone"), ("email", "Email"), ("business_type", "Business Type"),
                  ("gst_number", "GST Number")]
        for i, (k, lbl) in enumerate(fields):
            ctk.CTkLabel(main, text=lbl).grid(row=i, column=0, sticky="w", pady=3)
            e = ctk.CTkEntry(main)
            e.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=3)
            entries[k] = e

        ctk.CTkLabel(main, text="Address").grid(row=6, column=0, sticky="nw", pady=3)
        addr = ctk.CTkTextbox(main, height=45)
        addr.grid(row=6, column=1, sticky="ew", padx=(10, 0), pady=3)

        ctk.CTkLabel(main, text="Opening Balance").grid(row=7, column=0, sticky="w", pady=3)
        ob_v = ctk.StringVar(value="0")
        ob_e = ctk.CTkEntry(main, textvariable=ob_v)
        ob_e.grid(row=7, column=1, sticky="ew", padx=(10, 0), pady=3)

        ctk.CTkLabel(main, text="Notes").grid(row=8, column=0, sticky="nw", pady=3)
        nt = ctk.CTkTextbox(main, height=45)
        nt.grid(row=8, column=1, sticky="ew", padx=(10, 0), pady=3)

        err = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err.grid(row=9, column=0, columnspan=2, pady=5)

        if supplier:
            entries["name"].insert(0, supplier.get("name", ""))
            entries["contact_person"].insert(0, supplier.get("contact_person", "") or "")
            entries["phone"].insert(0, supplier.get("phone", "") or "")
            entries["email"].insert(0, supplier.get("email", "") or "")
            entries["business_type"].insert(0, supplier.get("business_type", "") or "")
            entries["gst_number"].insert(0, supplier.get("gst_number", "") or "")
            addr.insert("1.0", supplier.get("address", "") or "")
            ob_v.set(str(supplier.get("opening_balance", 0)))
            ob_e.configure(state="disabled")
            nt.insert("1.0", supplier.get("notes", "") or "")

        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(fill="x", padx=20, pady=12)
        ctk.CTkButton(bf, text="Cancel", command=dlg.destroy, fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(bf, text="Save", fg_color="#6C63FF",
                      command=lambda: self._save_supplier(supplier, entries, ob_v, nt, addr, err, dlg)
                      ).pack(side="right", padx=5)

    def _save_supplier(self, supplier, entries, ob_v, nt, addr, err, dlg):
        sm = self.managers["supplier"]
        try:
            name = entries["name"].get().strip()
            if not name:
                raise ValueError("Name is required")
            if supplier:
                sm.update_supplier(supplier["id"], name=name,
                                   contact_person=entries["contact_person"].get().strip(),
                                   phone=entries["phone"].get().strip(),
                                   email=entries["email"].get().strip(),
                                   address=addr.get("1.0", "end-1c").strip(),
                                   business_type=entries["business_type"].get().strip(),
                                   gst_number=entries["gst_number"].get().strip(),
                                   notes=nt.get("1.0", "end-1c").strip())
                self._log("UPDATE_SUPPLIER", "supplier", supplier["id"], f"Updated: {name}")
            else:
                ob = float(ob_v.get() or 0)
                sid = sm.add_supplier(name=name,
                                      contact_person=entries["contact_person"].get().strip(),
                                      phone=entries["phone"].get().strip(),
                                      email=entries["email"].get().strip(),
                                      address=addr.get("1.0", "end-1c").strip(),
                                      business_type=entries["business_type"].get().strip(),
                                      gst_number=entries["gst_number"].get().strip(),
                                      notes=nt.get("1.0", "end-1c").strip(),
                                      opening_balance=ob)
                self._log("CREATE_SUPPLIER", "supplier", sid, f"Created: {name}")
            dlg.destroy()
            self.update_idletasks()
            self.refresh()
        except ValueError as e:
            err.configure(text=str(e))

    def _log(self, action, entity, eid, details):
        logger = self.managers.get("logger")
        if logger:
            user = self.managers["auth"].get_current_user() or {}
            logger.audit(user.get("id", 1), action, entity, eid, details)

    # ── Transaction dialog ──

    def _open_txn_dialog(self, default_type):
        if not self._selected_supplier:
            return
        sup = self._selected_supplier
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"{'Bill' if default_type == 'purchase_invoice' else 'Payment'} - {sup['name']}")
        dlg.geometry("500x440")
        dlg.transient(self)
        dlg.grab_set()

        main = ctk.CTkFrame(dlg, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(main, text="Supplier:", font=("Segoe UI", 12, "bold")).grid(row=r, column=0, sticky="w")
        code = sup.get("supplier_code", "")
        ctk.CTkLabel(main, text=f"{code} - {sup['name']}", font=("Segoe UI", 12)).grid(row=r, column=1, sticky="w", padx=(10, 0))
        r += 1

        ctk.CTkLabel(main, text="Type*:").grid(row=r, column=0, sticky="w", pady=4)
        types = ["purchase_invoice", "payment_given", "payment_received", "debit_adjustment", "credit_adjustment"]
        tv = ctk.StringVar(value=default_type)
        ctk.CTkOptionMenu(main, values=types, variable=tv, width=180).grid(row=r, column=1, sticky="w", padx=(10, 0), pady=4)
        r += 1

        ctk.CTkLabel(main, text="Date:").grid(row=r, column=0, sticky="w", pady=4)
        de = DateEntry(main, date_pattern="yyyy-mm-dd", width=12,
                       background="#1a1a34", foreground="#EAEAFF",
                       borderwidth=0, selectbackground="#6C63FF")
        de.grid(row=r, column=1, sticky="w", padx=(10, 0), pady=4)
        r += 1

        ctk.CTkLabel(main, text="Amount*:").grid(row=r, column=0, sticky="w", pady=4)
        av = ctk.StringVar()
        if default_type == "payment_given" and sup.get("outstanding_balance", 0) > 0:
            av.set(f"{sup['outstanding_balance']:.2f}")
        elif default_type == "purchase_invoice":
            psum = self.managers["supplier"].get_supplier_purchase_summary(sup["id"])
            if psum and psum.get("total_stock_value", 0) > 0:
                av.set(f"{psum['total_stock_value']:.2f}")
        ctk.CTkEntry(main, textvariable=av, width=140).grid(row=r, column=1, sticky="w", padx=(10, 0), pady=4)
        r += 1

        ctk.CTkLabel(main, text="Ref #:").grid(row=r, column=0, sticky="w", pady=4)
        rv = ctk.StringVar()
        ctk.CTkEntry(main, textvariable=rv, width=180).grid(row=r, column=1, sticky="w", padx=(10, 0), pady=4)
        r += 1

        ctk.CTkLabel(main, text="Description:").grid(row=r, column=0, sticky="nw", pady=4)
        dt = ctk.CTkTextbox(main, height=45)
        dt.grid(row=r, column=1, sticky="ew", padx=(10, 0), pady=4)
        r += 1

        ctk.CTkLabel(main, text="Recipient:").grid(row=r, column=0, sticky="w", pady=4)
        rff = ctk.CTkFrame(main, fg_color="transparent")
        rff.grid(row=r, column=1, sticky="ew", padx=(10, 0), pady=4)
        rff.grid_columnconfigure(0, weight=1)
        sm = self.managers["supplier"]
        recs = sm.get_recipients(sup["id"])
        rvals = ["None"] + [f"{x['name']} ({x.get('phone','')})" for x in recs]
        self._recip_map = {}
        for x in recs:
            self._recip_map[f"{x['name']} ({x.get('phone','')})"] = x["id"]
        rvv = ctk.StringVar(value="None")
        recip_menu = ctk.CTkOptionMenu(rff, values=rvals, variable=rvv, width=170)
        recip_menu.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(rff, text="+ New", width=50, fg_color="#2D9CDB",
                      command=lambda: self._quick_recipient(sup["id"], rvv, rvals, recip_menu)
                      ).grid(row=0, column=1, padx=(5, 0))

        err = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err.grid(row=r + 1, column=0, columnspan=2, pady=5)

        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(fill="x", padx=20, pady=12)
        ctk.CTkButton(bf, text="Cancel", command=dlg.destroy, fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(bf, text="Save", fg_color="#27AE60",
                      command=lambda: self._save_txn(sup["id"], tv.get(), av.get(), rv.get(),
                                                     dt.get("1.0", "end-1c").strip(),
                                                     rvv.get(), de.get(), err, dlg)
                      ).pack(side="right", padx=5)

    def _quick_recipient(self, sid, rvv, rvals, recip_menu):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Add Recipient")
        dlg.geometry("380x300")
        dlg.transient(self)
        dlg.grab_set()

        main = ctk.CTkFrame(dlg, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=12)
        main.grid_columnconfigure(1, weight=1)

        entries = {}
        for i, (k, lbl) in enumerate([("name", "Name*"), ("phone", "Phone"),
                                       ("designation", "Designation")]):
            ctk.CTkLabel(main, text=lbl).grid(row=i, column=0, sticky="w", pady=3)
            e = ctk.CTkEntry(main)
            e.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=3)
            entries[k] = e

        err = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err.grid(row=3, column=0, columnspan=2, pady=5)

        def save():
            sm = self.managers["supplier"]
            try:
                name = entries["name"].get().strip()
                if not name:
                    raise ValueError("Name is required")
                rid = sm.add_recipient(sid, name, entries["phone"].get().strip(),
                                       entries["designation"].get().strip())
                nl = f"{name} ({entries['phone'].get().strip()})"
                rvals.append(nl)
                self._recip_map[nl] = rid
                recip_menu.configure(values=rvals)
                rvv.set(nl)
                dlg.destroy()
            except ValueError as e:
                err.configure(text=str(e))

        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(bf, text="Cancel", command=dlg.destroy, fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(bf, text="Save", fg_color="#6C63FF", command=save).pack(side="right", padx=5)

    def _save_txn(self, sid, txn_type, amt_str, ref, desc, recip_label, date_str, err, dlg):
        sm = self.managers["supplier"]
        try:
            amt = float(amt_str)
            if amt <= 0:
                raise ValueError("Amount must be positive")
            rid = self._recip_map.get(recip_label) if recip_label != "None" else None
            tid = sm.add_transaction(supplier_id=sid, transaction_type=txn_type, amount=amt,
                                     reference_number=ref, description=desc,
                                     recipient_id=rid, transaction_date=date_str,
                                     user_id=self._get_user_id())
            self._log("ADD_TRANSACTION", "supplier_ledger", tid, f"{txn_type} {amt}")
            dlg.destroy()
            self.update_idletasks()
            self._select_supplier(sid)
        except ValueError as e:
            err.configure(text=str(e))

    # ── Ledger ──

    def _reset_date_filter(self):
        self._from_de.set_date(datetime(2000, 1, 1))
        self._to_de.set_date(datetime.now())
        self._refresh_ledger()

    def _refresh_ledger(self):
        for item in self._tree.get_children():
            self._tree.delete(item)
        if not self._selected_supplier:
            return
        sm = self.managers["supplier"]
        df = self._from_de.get() or None
        dt = self._to_de.get() or None
        entries = sm.get_ledger(self._selected_supplier["id"], date_from=df, date_to=dt)
        sym = self.managers["config"].get("currency_symbol", "Rs.")
        for e in entries:
            is_debit = e["transaction_type"] in ("purchase_invoice", "debit_adjustment")
            is_payment = e["transaction_type"] in ("payment_given", "payment_received")
            amt = e["debit"] if e["debit"] else e["credit"]
            prefix = "+" if is_debit else "\u2212"
            tag = "debit" if is_debit else "credit"
            self._tree.insert("", "end", iid=str(e["id"]), tags=(tag,), values=(
                e.get("transaction_date", "")[:16],
                e["transaction_type"].replace("_", " ").title(),
                e.get("reference_number", ""),
                e.get("description", ""),
                f"{prefix} {sym} {amt:.2f}",
                f"{sym} {e['running_balance']:.2f}",
                "\U0001f4ea" if is_payment else "",
            ))

    def _delete_ledger_entry(self):
        sel = self._tree.selection()
        if not sel or not self.show_confirm("Delete this transaction?\nBalances will be recalculated."):
            return
        sm = self.managers["supplier"]
        txn_id = int(sel[0])
        sm.delete_transaction(txn_id)
        self._log("DELETE_TRANSACTION", "supplier_ledger", txn_id, f"Deleted entry #{txn_id}")
        self.update_idletasks()
        if self._selected_supplier:
            self._select_supplier(self._selected_supplier["id"])

    def _on_ledger_double_click(self):
        sel = self._tree.selection()
        if not sel:
            return
        sm = self.managers["supplier"]
        txn = sm.get_ledger_by_id(int(sel[0]))
        if not txn:
            return
        if txn["transaction_type"] in ("payment_given", "payment_received"):
            self._print_payment_receipt(txn)
        else:
            self.show_error("Receipt available for payments only")

    def _export_ledger(self):
        if not self._selected_supplier:
            return
        try:
            from utils.csv_exporter import export_to_excel
        except ImportError:
            self.show_error("Export not available")
            return
        sm = self.managers["supplier"]
        df = self._from_de.get() or None
        dt = self._to_de.get() or None
        entries = sm.get_ledger(self._selected_supplier["id"], date_from=df, date_to=dt)
        if not entries:
            self.show_error("No data")
            return
        from tkinter import filedialog
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        code = self._selected_supplier.get("supplier_code", f"SPL-{self._selected_supplier['id']:05d}")
        fp = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")],
                                          initialfile=f"ledger_{code}_{ts}.xlsx")
        if not fp:
            return
        headers = ["Date", "Type", "Ref #", "Description", "Amount", "Balance"]
        rows = [[e.get("transaction_date", "")[:16], e["transaction_type"].replace("_", " ").title(),
                 e.get("reference_number", ""), e.get("description", ""),
                 e["debit"] or e["credit"], e["running_balance"]] for e in entries]
        export_to_excel(headers, rows, fp, f"Ledger {code}")
        self.show_success("Exported")

    # ── Payment Receipt ──

    def _print_payment_receipt(self, txn):
        from utils.pdf_generator import generate_payment_receipt
        from tkinter import filedialog
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        code = self._selected_supplier.get("supplier_code", f"SPL-{self._selected_supplier['id']:05d}")
        fp = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
                                          initialfile=f"receipt_{code}_{ts}.pdf")
        if not fp:
            return
        sup = self._selected_supplier
        config = self.managers["config"]
        success = generate_payment_receipt(txn, sup, fp, config)
        if success:
            self.show_success(f"Receipt saved: {os.path.basename(fp)}")
        else:
            self.show_error("Receipt generation failed")

    # ── Statement dialog ──

    def _show_statement_dialog(self):
        if not self._selected_supplier:
            return
        sup = self._selected_supplier
        sm = self.managers["supplier"]
        stmt = sm.get_account_statement(sup["id"])
        if not stmt:
            return
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Account Statement - {sup['name']}")
        dlg.geometry("750x500")
        dlg.transient(self)
        dlg.grab_set()

        sym = self.managers["config"].get("currency_symbol", "Rs.")
        hf = ctk.CTkFrame(dlg, fg_color="transparent")
        hf.pack(fill="x", padx=15, pady=(10, 2))
        ctk.CTkLabel(hf, text=f"Statement: {sup['name']}", font=("Segoe UI", 16, "bold")).pack(side="left")

        smry = ctk.CTkFrame(dlg, fg_color="transparent")
        smry.pack(fill="x", padx=15, pady=5)
        for k, lbl, c in [("opening", "Opening", "#7F8C8D"), ("total_debit", "Total Bills", "#E74C3C"),
                           ("total_credit", "Total Paid", "#27AE60"), ("closing", "Remaining", "#FFA726")]:
            card = ctk.CTkFrame(smry, fg_color="#1f1f3a", corner_radius=6)
            card.pack(side="left", fill="x", expand=True, padx=2)
            ctk.CTkLabel(card, text=lbl, font=("Segoe UI", 9), text_color="#6B6B8A").pack(pady=(4, 0))
            val = stmt["opening_balance"] if k == "opening" else (
                  stmt["total_debit"] if k == "total_debit" else (
                  stmt["total_credit"] if k == "total_credit" else stmt["closing_balance"]))
            ctk.CTkLabel(card, text=f"{sym} {val:.2f}", font=("Segoe UI", 14, "bold"),
                         text_color=c).pack(pady=(0, 4))

        cols = ("Date", "Type", "Ref #", "Description", "Amount", "Balance")
        tree = ttk.Treeview(dlg, columns=cols, show="headings", height=14)
        for col, w in zip(cols, [120, 110, 100, 230, 90, 100]):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="e" if col in ("Amount", "Balance") else "w")
        tree.pack(fill="both", expand=True, padx=15, pady=5)
        tsb = ttk.Scrollbar(dlg, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=tsb.set)
        tsb.pack(side="right", fill="y")
        p = self.managers.get("theme")
        if p:
            p.style_treeview(tree)

        for e in stmt["entries"]:
            amt = e["debit"] if e["debit"] else e["credit"]
            tree.insert("", "end", values=(
                e.get("transaction_date", "")[:16],
                e["transaction_type"].replace("_", " ").title(),
                e.get("reference_number", ""),
                e.get("description", ""),
                f"{sym} {amt:.2f}",
                f"{sym} {e['running_balance']:.2f}",
            ))

        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(fill="x", padx=15, pady=8)
        ctk.CTkButton(bf, text="Print PDF", fg_color="#27AE60",
                      command=lambda: self._print_stmt(stmt)).pack(side="left", padx=2)
        ctk.CTkButton(bf, text="Export Excel", fg_color="#2D9CDB",
                      command=lambda: self._export_stmt(stmt)).pack(side="left", padx=2)
        ctk.CTkButton(bf, text="Close", fg_color="#7F8C8D", command=dlg.destroy).pack(side="right", padx=2)

    def _print_stmt(self, stmt):
        from utils.pdf_generator import generate_supplier_statement
        from tkinter import filedialog
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        code = stmt["supplier"].get("supplier_code", f"SPL-{stmt['supplier']['id']:05d}")
        fp = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
                                          initialfile=f"statement_{code}_{ts}.pdf")
        if not fp:
            return
        success = generate_supplier_statement(stmt, fp, self.managers["config"])
        if success:
            self.show_success(f"Saved {fp}")
        else:
            self.show_error("PDF generation failed")

    def _export_stmt(self, stmt):
        try:
            from utils.csv_exporter import export_to_excel
        except ImportError:
            self.show_error("Export not available")
            return
        from tkinter import filedialog
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        code = stmt["supplier"].get("supplier_code", f"SPL-{stmt['supplier']['id']:05d}")
        fp = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")],
                                          initialfile=f"statement_{code}_{ts}.xlsx")
        if not fp:
            return
        headers = ["Date", "Type", "Ref #", "Description", "Amount", "Balance"]
        rows = [[e.get("transaction_date", "")[:16], e["transaction_type"].replace("_", " ").title(),
                 e.get("reference_number", ""), e.get("description", ""),
                 e["debit"] or e["credit"], e["running_balance"]] for e in stmt["entries"]]
        export_to_excel(headers, rows, fp, f"Statement {code}")
        self.show_success("Exported")
