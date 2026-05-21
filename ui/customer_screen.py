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

        cols = ("ID", "Name", "Phone", "Email", "Type", "Discount", "Visits", "Total Spent")
        self.tree = ttk.Treeview(table_frame, columns=cols,
                                 show="headings", selectmode="browse")
        widths = [40, 200, 120, 180, 80, 70, 60, 100]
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
            self.tree.insert("", "end", iid=str(c["id"]), values=(
                c["id"],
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
