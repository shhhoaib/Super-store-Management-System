import customtkinter as ctk
from tkinter import ttk, Menu
from ui.base_screen import BaseScreen


class UserScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._check_permission()
        self._build_ui()
        self.refresh()

    def _check_permission(self):
        if not self.managers["auth"].has_permission("manage_users"):
            for w in self.winfo_children():
                w.destroy()
            ctk.CTkLabel(self, text="Access Denied",
                         font=("Segoe UI", 24, "bold"),
                         text_color="#E74C3C").pack(expand=True)
            ctk.CTkLabel(self, text="You do not have permission to manage users.",
                         text_color="#7F8C8D").pack()
            return False
        return True

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        ctk.CTkLabel(header, text="User Management", font=("Segoe UI", 24, "bold"),
                     text_color="#ECF0F1").pack(side="left")
        ctk.CTkButton(header, text="+ Add User", command=self._add_user_dialog,
                      fg_color="#2D9CDB").pack(side="right")
        table_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=10)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=5)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        columns = ("ID", "Full Name", "Username", "Role", "Phone", "Status", "Last Login")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 selectmode="browse")
        col_widths = [50, 150, 120, 100, 120, 80, 160]
        for col, w in zip(columns, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda e: self._edit_user_dialog())
        self.tree.bind("<Button-3>", self._context_menu)
        self._ctx_menu = Menu(self, tearoff=0)
        self._ctx_menu.add_command(label="Edit User", command=self._edit_user_dialog)
        self._ctx_menu.add_command(label="Change Password", command=self._change_password_dialog)
        self._ctx_menu.add_command(label="Activate/Deactivate", command=self._toggle_active)
        self._ctx_menu.add_command(label="Delete User", command=self._delete_user)

    def refresh(self):
        um = self.managers["user"]
        users = um.get_all_users()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for u in users:
            role = u["role"]
            status = "Active" if u.get("is_active") else "Inactive"
            self.tree.insert("", "end", values=(
                u["id"],
                u.get("full_name", ""),
                u["username"],
                role,
                u.get("phone", ""),
                status,
                u.get("last_login", "")[:19] if u.get("last_login") else "",
            ))

    def _context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            try:
                self._ctx_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self._ctx_menu.grab_release()

    def _get_selected_user_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return int(self.tree.item(sel[0], "values")[0])

    def _add_user_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add User")
        dialog.geometry("400x350")
        dialog.transient(self)
        dialog.grab_set()
        main = ctk.CTkFrame(dialog, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)
        entries = {}
        for i, (key, label) in enumerate([
            ("full_name", "Full Name"),
            ("username", "Username*"),
            ("password", "Password*"),
            ("phone", "Phone"),
        ]):
            ctk.CTkLabel(main, text=label).grid(row=i, column=0, sticky="w", pady=4)
            e = ctk.CTkEntry(main, show="*" if key == "password" else "")
            e.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
            entries[key] = e
        ctk.CTkLabel(main, text="Role:").grid(row=4, column=0, sticky="w", pady=4)
        role_selector = ctk.CTkSegmentedButton(main, values=["Admin", "Manager", "Cashier"])
        role_selector.set("Cashier")
        role_selector.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=4)
        err_label = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err_label.grid(row=5, column=0, columnspan=2, pady=5)

        def save():
            try:
                um = self.managers["user"]
                um.add_user(
                    entries["username"].get().strip(),
                    entries["password"].get(),
                    role_selector.get().lower(),
                    entries["full_name"].get().strip(),
                    entries["phone"].get().strip(),
                )
                logger = self.managers.get("logger")
                if logger:
                    user = self.managers["auth"].get_current_user()
                    logger.audit(user["id"], "ADD_USER", "user", None,
                                 f"Added user {entries['username'].get()}")
                self.refresh()
                dialog.destroy()
                self.show_success("User added")
            except Exception as e:
                err_label.configure(text=str(e))

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=save,
                      fg_color="#2D9CDB").pack(side="right", padx=5)

    def _edit_user_dialog(self):
        user_id = self._get_selected_user_id()
        if not user_id:
            return
        um = self.managers["user"]
        user = um.get_user_by_id(user_id)
        if not user:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit User")
        dialog.geometry("400x300")
        dialog.transient(self)
        dialog.grab_set()
        main = ctk.CTkFrame(dialog, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=15)
        main.grid_columnconfigure(1, weight=1)
        full_name_e = ctk.CTkEntry(main)
        full_name_e.insert(0, user.get("full_name", "") or "")
        phone_e = ctk.CTkEntry(main)
        phone_e.insert(0, user.get("phone", "") or "")
        ctk.CTkLabel(main, text="Full Name").grid(row=0, column=0, sticky="w", pady=4)
        full_name_e.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=4)
        ctk.CTkLabel(main, text="Phone").grid(row=1, column=0, sticky="w", pady=4)
        phone_e.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=4)
        ctk.CTkLabel(main, text="Role").grid(row=2, column=0, sticky="w", pady=4)
        role_sel = ctk.CTkSegmentedButton(main, values=["Admin", "Manager", "Cashier"])
        role_sel.set(user["role"].capitalize())
        role_sel.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=4)
        err_label = ctk.CTkLabel(main, text="", text_color="#E74C3C")
        err_label.grid(row=3, column=0, columnspan=2, pady=5)

        def save():
            try:
                um.update_user(
                    user_id,
                    full_name=full_name_e.get().strip(),
                    phone=phone_e.get().strip(),
                    role=role_sel.get().lower(),
                )
                self.refresh()
                dialog.destroy()
                self.show_success("User updated")
            except Exception as e:
                err_label.configure(text=str(e))

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy,
                      fg_color="#7F8C8D").pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=save,
                      fg_color="#2D9CDB").pack(side="right", padx=5)

    def _change_password_dialog(self):
        user_id = self._get_selected_user_id()
        if not user_id:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Change Password")
        dialog.geometry("350x200")
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="New Password:", font=("Segoe UI", 13)).pack(
            pady=(20, 5), padx=20, anchor="w")
        pwd1 = ctk.CTkEntry(dialog, show="*")
        pwd1.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(dialog, text="Confirm Password:", font=("Segoe UI", 13)).pack(
            pady=(5, 5), padx=20, anchor="w")
        pwd2 = ctk.CTkEntry(dialog, show="*")
        pwd2.pack(pady=5, padx=20, fill="x")
        err_label = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
        err_label.pack()

        def save():
            if pwd1.get() != pwd2.get():
                err_label.configure(text="Passwords do not match")
                return
            try:
                um = self.managers["user"]
                um.change_password(user_id, pwd1.get())
                logger = self.managers.get("logger")
                if logger:
                    user = self.managers["auth"].get_current_user()
                    logger.audit(user["id"], "CHANGE_PASSWORD", "user", user_id)
                dialog.destroy()
                self.show_success("Password changed")
            except Exception as e:
                err_label.configure(text=str(e))

        ctk.CTkButton(dialog, text="Save", command=save,
                      fg_color="#2D9CDB").pack(pady=15, padx=20, fill="x")

    def _toggle_active(self):
        user_id = self._get_selected_user_id()
        if not user_id:
            return
        current_user = self.managers["auth"].get_current_user()
        if current_user and current_user["id"] == user_id:
            self.show_error("Cannot deactivate yourself")
            return
        um = self.managers["user"]
        user = um.get_user_by_id(user_id)
        if not user:
            return
        try:
            if user.get("is_active"):
                um.deactivate_user(user_id)
            else:
                um.activate_user(user_id)
            self.refresh()
            self.show_success("User status updated")
        except Exception as e:
            self.show_error(str(e))

    def _delete_user(self):
        user_id = self._get_selected_user_id()
        if not user_id:
            return
        current_user = self.managers["auth"].get_current_user()
        if current_user and current_user["id"] == user_id:
            self.show_error("Cannot delete yourself")
            return
        if self.show_confirm("Delete this user?"):
            try:
                um = self.managers["user"]
                um.delete_user(user_id)
                logger = self.managers.get("logger")
                if logger and current_user:
                    logger.audit(current_user["id"], "DELETE_USER", "user", user_id)
                self.refresh()
                self.show_success("User deleted")
            except Exception as e:
                self.show_error(str(e))
