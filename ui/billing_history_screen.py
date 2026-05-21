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
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=25, pady=(20, 5))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="\U0001f4cb  Billing History",
                     font=("Segoe UI", 24, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).pack(side="left")
        self._count_label = ctk.CTkLabel(header, text="",
                                         font=("Segoe UI", 13),
                                         text_color=pal.get("text_muted", "#6B6B8A"))
        self._count_label.pack(side="left", padx=15)

        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.pack(side="right")
        ctk.CTkButton(btn_frame, text="\U0001f504  Refresh", width=100,
                      command=self.refresh,
                      fg_color=pal.get("accent", "#6C63FF"),
                      corner_radius=8).pack(side="left", padx=2)

        table_frame = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"),
                                    corner_radius=14)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=10)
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

    def _show_receipt_dialog(self, sale):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Receipt - " + sale["invoice_number"])
        dialog.geometry("420x650")
        dialog.transient(self)
        dialog.grab_set()
        main = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        config = self.managers["config"]
        store_name = config.get("store_name", "My Superstore")
        store_addr = config.get("store_address", "")
        store_phone = config.get("store_phone", "")
        logo_path = config.get("store_logo_path", "")
        if logo_path and os.path.exists(logo_path):
            try:
                from PIL import Image
                img = Image.open(logo_path)
                max_w, max_h = 160, 60
                w, h = img.size
                ratio = min(max_w / w, max_h / h, 1)
                new_size = (int(w * ratio), int(h * ratio))
                ctk_img = ctk.CTkImage(img, size=new_size)
                ctk.CTkLabel(main, image=ctk_img, text="").pack(pady=(0, 5))
            except Exception:
                ctk.CTkLabel(main, text=store_name, font=("Segoe UI", 20, "bold"),
                             text_color="#ECF0F1").pack()
        else:
            ctk.CTkLabel(main, text=store_name, font=("Segoe UI", 20, "bold"),
                         text_color="#ECF0F1").pack()
        if store_addr:
            ctk.CTkLabel(main, text=store_addr, text_color="#7F8C8D").pack()
        if store_phone:
            ctk.CTkLabel(main, text=f"Tel: {store_phone}", text_color="#7F8C8D").pack()
        ctk.CTkLabel(main, text="\u2500" * 35, text_color="#3d3d5c").pack()
        ctk.CTkLabel(main,
                     text=f"Invoice: {sale['invoice_number']}\n"
                          f"Date: {sale.get('created_at', '')[:19]}\n"
                          f"Cashier: {sale.get('cashier_name', '')}",
                     text_color="#BDC3C7", justify="left").pack(anchor="w")
        ctk.CTkLabel(main, text="\u2500" * 35, text_color="#3d3d5c").pack()
        for item in sale.get("items", []):
            ctk.CTkLabel(main,
                         text=f"{item['product_name'][:25]:25s}  "
                              f"{item['quantity']:5.0f}  "
                              f"{item['unit_price']:7.2f}  "
                              f"{item['subtotal']:8.2f}",
                         font=("Courier New", 10), text_color="#ECF0F1",
                         anchor="w").pack(fill="x")
        ctk.CTkLabel(main, text="\u2500" * 35, text_color="#3d3d5c").pack()
        for label, key in [("Subtotal:", "subtotal"), ("Discount:", "discount"),
                            ("Tax:", "tax_amount"), ("TOTAL:", "total_amount")]:
            val = sale.get(key, 0)
            is_total = "TOTAL" in label
            ctk.CTkLabel(main,
                         text=f"{label:20s} {val:>8.2f}",
                         font=("Courier New" if not is_total else
                               ("Courier New", 12, "bold")),
                         text_color="#ECF0F1" if not is_total else "#6C63FF",
                         ).pack(anchor="e")
        ctk.CTkLabel(main,
                     text=f"Paid: {sale['paid_amount']:.2f}  "
                          f"Change: {sale['change_amount']:.2f}",
                     text_color="#BDC3C7").pack(anchor="e")
        ctk.CTkLabel(main,
                     text=f"Payment: {sale['payment_method'].upper()}",
                     text_color="#BDC3C7").pack(anchor="e")
        ctk.CTkLabel(main, text="\u2500" * 35, text_color="#3d3d5c").pack()
        ctk.CTkLabel(main, text=config.get("receipt_footer", "Thank you!"),
                     font=("Segoe UI", 12, "italic"),
                     text_color="#00BFA6").pack()
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(btn_frame, text="Reprint PDF",
                      command=lambda: self._reprint_pdf(sale),
                      fg_color="#6C63FF").pack(side="left", padx=5, expand=True, fill="x")
        ctk.CTkButton(btn_frame, text="Close", command=dialog.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5, expand=True, fill="x")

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
