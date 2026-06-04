import customtkinter as ctk
import os
from tkinter import ttk
from datetime import datetime
from ui.base_screen import BaseScreen


class BillingHistoryScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        p = self.managers.get("theme")
        pal = p.current if p else {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=25, pady=(20, 5))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="\U0001f4cb  Billing History",
                     font=("Segoe UI", 24, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).pack(side="left")

        self.barcode_entry = ctk.CTkEntry(header,
                                           placeholder_text="Scan barcode or invoice # to search...",
                                           height=38, font=("Segoe UI", 14), width=320)
        self.barcode_entry.pack(side="right", padx=(10, 5))
        self.barcode_entry.bind("<Return>", lambda e: self._search_by_barcode())

        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.pack(side="right")
        ctk.CTkButton(btn_frame, text="\U0001f504  Refresh", width=100,
                      command=self.refresh,
                      fg_color=pal.get("accent", "#6C63FF"),
                      corner_radius=8).pack(side="left", padx=2)

        self._count_label = ctk.CTkLabel(self, text="",
                                         font=("Segoe UI", 13),
                                         text_color=pal.get("text_muted", "#6B6B8A"))
        self._count_label.grid(row=1, column=0, sticky="w", padx=25, pady=(0, 5))

        table_frame = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"),
                                    corner_radius=14)
        table_frame.grid(row=3, column=0, sticky="nsew", padx=25, pady=5)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("Invoice #", "Date", "Cashier", "Items", "Total", "Paid", "Change", "Method")
        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse")
        widths = [130, 150, 130, 60, 90, 90, 80, 80]
        for col, w in zip(columns, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda e: self._view_receipt())
        self.tree.bind("<Return>", lambda e: self._view_receipt())

        if p:
            p.style_treeview(self.tree)

    def _search_by_barcode(self):
        query = self.barcode_entry.get().strip()
        if not query:
            return
        self.barcode_entry.delete(0, "end")
        hm = self.managers.get("billing_history")
        if not hm:
            return
        if query.upper().startswith("INV-"):
            sale = hm.get_sale_by_invoice(query.upper())
            if sale:
                for item in self.tree.get_children():
                    self.tree.selection_set((str(sale["id"]),))
                    self.tree.see(str(sale["id"]))
                self._show_receipt_dialog(sale)
                return
        pm = self.managers.get("product")
        product = pm.get_product_by_barcode(query) if pm else None
        if product:
            sales = hm.get_recent_sales(365)
            matching = [s for s in sales
                        if any(i["product_id"] == product["id"] for i in s.get("items", []))]
            if matching:
                for item in self.tree.get_children():
                    self.tree.delete(item)
                for s in matching:
                    self.tree.insert("", "end", iid=str(s["id"]), values=(
                        s["invoice_number"],
                        s["created_at"][:19] if s.get("created_at") else "",
                        s.get("cashier_name", ""),
                        len(s.get("items", [])),
                        f"{s['total_amount']:.2f}",
                        f"{s['paid_amount']:.2f}",
                        f"{s['change_amount']:.2f}",
                        s.get("payment_method", "").upper(),
                    ))
                self._count_label.configure(
                    text=f"({len(matching)} sale(s) found for product '{product['name']}')"
                )
                return
        self.show_error(f"No results found for '{query}'")

    def refresh(self):
        hm = self.managers.get("billing_history")
        if not hm:
            return
        sales = hm.get_recent_sales(3)
        for item in self.tree.get_children():
            self.tree.delete(item)
        for s in sales:
            item_count = len(s.get("items", []))
            self.tree.insert("", "end", iid=str(s["id"]), values=(
                s["invoice_number"],
                s["created_at"][:19] if s.get("created_at") else "",
                s.get("cashier_name", ""),
                item_count,
                f"{s['total_amount']:.2f}",
                f"{s['paid_amount']:.2f}",
                f"{s['change_amount']:.2f}",
                s.get("payment_method", "").upper(),
            ))
        count = len(sales)
        self._count_label.configure(
            text=f"({count} transaction{'s' if count != 1 else ''} in last 3 days)"
        )

    def _view_receipt(self):
        sel = self.tree.selection()
        if not sel:
            return
        sale_id = int(sel[0])
        hm = self.managers.get("billing_history")
        sale = hm.get_sale_by_id(sale_id) if hm else None
        if not sale:
            self.show_error("Sale not found")
            return
        self._show_receipt_dialog(sale)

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

    def _show_receipt_dialog(self, sale):
        from tkinter import Toplevel, Frame, Label, Canvas, Scrollbar, Button, NW

        config = self.managers["config"]
        sym = config.get("currency_symbol", "Rs.")
        store = config.get("store_name", "My Superstore")
        addr = config.get("store_address", "")
        phone = config.get("store_phone", "")
        footer = config.get("receipt_footer", "Thank you!")

        win = Toplevel(self)
        win.title("Receipt - " + sale["invoice_number"])
        win.configure(bg="white")
        win.geometry("580x850")

        btn_frame = Frame(win, bg="white")
        btn_frame.pack(fill="x", padx=10, pady=6)
        Button(btn_frame, text="Reprint PDF", bg="#6C63FF", fg="white",
               command=lambda: self._reprint_pdf(sale),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Return/Refund", bg="#FFA726", fg="white",
               command=lambda: self._return_dialog(sale, win),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Use as Template", bg="#00BFA6", fg="white",
               command=lambda: self._use_as_template(sale, win),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Edit Invoice", bg="#E67E22", fg="white",
               command=lambda: self._edit_invoice(sale, win),
               relief="flat", padx=8, pady=2).pack(side="left", padx=2, expand=True, fill="x")
        Button(btn_frame, text="Close", bg="#E74C3C", fg="white",
               command=win.destroy,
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
            iname = item.get("product_name", item.get("name", ""))[:22]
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
            sr(smry, "Discount", -disc, "#E74C3C")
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

        canvas.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        win.grab_set()

    def _use_as_template(self, sale, dialog):
        dialog.destroy()
        self.app.switch_screen("billing")
        bm = self.managers.get("billing")
        if bm:
            bm.clear_cart()
            for item in sale.get("items", []):
                bm.add_to_cart(item["product_id"], item["quantity"])

    def _edit_invoice(self, sale, dialog):
        dialog.destroy()
        bm = self.managers.get("billing")
        if bm:
            bm.set_editing_invoice(sale)
        self.app.switch_screen("billing")

    def _return_dialog(self, sale, parent_win):
        from tkinter import Toplevel, Frame, Label, Button, Checkbutton, IntVar, Entry
        win = Toplevel(parent_win)
        win.title("Return Items - " + sale["invoice_number"])
        win.geometry("550x500")
        win.transient(parent_win)
        win.grab_set()
        win.configure(bg="#1a1a34")

        main_frame = ctk.CTkScrollableFrame(win, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=10)

        ctk.CTkLabel(main_frame, text=f"Return Items - {sale['invoice_number']}",
                     font=("Segoe UI", 16, "bold"),
                     text_color="#EAEAFF").pack(anchor="w")
        ctk.CTkLabel(main_frame, text="Select items and enter quantity to return",
                     font=("Segoe UI", 11),
                     text_color="#6B6B8A").pack(anchor="w", pady=(0, 10))

        items = sale.get("items", [])
        if not items:
            ctk.CTkLabel(main_frame, text="No items in this sale").pack()
            return

        self._return_vars = {}
        for item in items:
            qty = int(item["quantity"])
            if qty <= 0:
                continue
            row = ctk.CTkFrame(main_frame, fg_color="#2a2a3e", corner_radius=6)
            row.pack(fill="x", pady=3)
            var = IntVar(value=0)
            cb = ctk.CTkCheckBox(row, text=item.get("product_name", item.get("name", "")),
                                 variable=var, onvalue=qty, offvalue=0,
                                 font=("Segoe UI", 12), text_color="#EAEAFF")
            cb.pack(side="left", padx=8, pady=6)
            Label(row, text=f"Qty: {qty}  @ ${item['unit_price']:.2f}",
                  font=("Segoe UI", 10), fg="#A0A0C0", bg="#2a2a3e").pack(side="right", padx=8)
            self._return_vars[item["product_id"]] = {"var": var, "item": item}

        err_lbl = ctk.CTkLabel(main_frame, text="", text_color="#E74C3C")
        err_lbl.pack(pady=5)

        btn_row = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_row.pack(fill="x", pady=10)
        ctk.CTkButton(btn_row, text="Cancel", command=win.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_row, text="Process Return", fg_color="#FFA726",
                      command=lambda: self._do_return(sale, win, err_lbl)).pack(side="right", padx=5)

    def _do_return(self, sale, win, err_lbl):
        return_items = []
        for pid, data in self._return_vars.items():
            qty = data["var"].get()
            if qty > 0:
                return_items.append({**data["item"], "return_qty": qty, "product_id": pid})
        if not return_items:
            err_lbl.configure(text="Select at least one item to return")
            return
        bm = self.managers.get("billing")
        user = self.managers["auth"].get_current_user()
        try:
            refund = bm.process_return(sale["id"], return_items, user["id"])
            logger = self.managers.get("logger")
            if logger:
                logger.audit(user["id"], "RETURN", "sale", sale["id"],
                             f"Return processed for {sale['invoice_number']}, refund: ${refund:.2f}")
            self.show_success(f"Return processed. Refund: ${refund:.2f}")
            win.destroy()
            self.refresh()
        except ValueError as e:
            err_lbl.configure(text=str(e))

    def _reprint_pdf(self, sale):
        from tkinter import filedialog
        pdf_gen = self.managers.get("pdf_gen")
        if not pdf_gen:
            self.show_error("PDF Generator not available")
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"receipt_{sale['invoice_number']}.pdf",
        )
        if not filepath:
            return
        sale["cashier_name"] = sale.get("cashier_name", "")
        sale["date"] = sale.get("created_at", "")
        success = pdf_gen.generate_receipt(sale, filepath)
        if success:
            self.show_success("PDF saved")
        else:
            self.show_error("Failed to generate PDF")
