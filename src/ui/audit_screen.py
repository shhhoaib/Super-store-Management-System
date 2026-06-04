import customtkinter as ctk
from tkinter import ttk
from datetime import datetime
from ui.base_screen import BaseScreen


class AuditScreen(BaseScreen):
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
        ctk.CTkLabel(header, text="Audit Trail",
                     font=("Segoe UI", 24, "bold"),
                     text_color=pal.get("text_primary", "#EAEAFF")).pack(side="left")
        self._count_label = ctk.CTkLabel(header, text="",
                                         font=("Segoe UI", 13),
                                         text_color=pal.get("text_muted", "#6B6B8A"))
        self._count_label.pack(side="left", padx=15)

        ctk.CTkButton(header, text="Refresh", width=100,
                      command=self.refresh,
                      fg_color=pal.get("accent", "#6C63FF"),
                      corner_radius=8).pack(side="right", padx=2)

        table_frame = ctk.CTkFrame(self, fg_color=pal.get("card_bg", "#1a1a34"),
                                    corner_radius=14)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=10)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("ID", "User", "Action", "Entity", "Details", "Date")
        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse")
        widths = [40, 100, 120, 80, 300, 150]
        for col, w in zip(columns, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        if p:
            p.style_treeview(self.tree)

    def refresh(self):
        logger = self.managers.get("logger")
        if not logger:
            return
        logs = logger.get_audit_logs(200)
        for item in self.tree.get_children():
            self.tree.delete(item)
        for log in logs:
            user = log.get("username") or f"User #{log['user_id']}"
            self.tree.insert("", "end", iid=str(log["id"]), values=(
                log["id"],
                user,
                log["action"],
                f"{log.get('entity_type', '')} #{log.get('entity_id', '')}",
                log.get("details", "")[:80],
                log.get("created_at", "")[:19],
            ))
        self._count_label.configure(text=f"({len(logs)} entries)")
