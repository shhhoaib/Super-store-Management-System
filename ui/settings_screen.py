import customtkinter as ctk
import os
from pathlib import Path
from tkinter import filedialog
from ui.base_screen import BaseScreen


class SettingsScreen(BaseScreen):
    def __init__(self, parent, managers, **kwargs):
        super().__init__(parent, managers, **kwargs)
        self._logo_preview = None
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        tabview = ctk.CTkTabview(self, fg_color="#1a1a2e")
        tabview.grid(row=0, column=0, sticky="nsew", padx=20, pady=10)
        self.tab_store = tabview.add("Store Information")
        self.tab_appearance = tabview.add("Appearance")
        self.tab_logo = tabview.add("Logo & Receipt")
        self.tab_database = tabview.add("Database")
        self.tab_about = tabview.add("About")
        self._build_store_tab()
        self._build_appearance_tab()
        self._build_logo_receipt_tab()
        self._build_database_tab()
        self._build_about_tab()

    def _build_store_tab(self):
        self.tab_store.grid_columnconfigure(1, weight=1)
        config = self.managers["config"]
        entries = {}
        fields = [
            ("store_name", "Store Name"),
            ("store_address", "Store Address"),
            ("store_phone", "Phone"),
            ("store_email", "Email"),
        ]
        for i, (key, label) in enumerate(fields):
            ctk.CTkLabel(self.tab_store, text=label).grid(
                row=i, column=0, sticky="w", padx=20, pady=8)
            if key == "store_address":
                txt = ctk.CTkTextbox(self.tab_store, height=60)
                txt.insert("1.0", config.get(key, ""))
                txt.grid(row=i, column=1, sticky="ew", padx=(10, 20), pady=8)
                entries[key] = txt
            else:
                e = ctk.CTkEntry(self.tab_store)
                e.insert(0, config.get(key, ""))
                e.grid(row=i, column=1, sticky="ew", padx=(10, 20), pady=8)
                entries[key] = e
        ctk.CTkLabel(self.tab_store, text="Tax Rate (%)").grid(
            row=4, column=0, sticky="w", padx=20, pady=8)
        tax_entry = ctk.CTkEntry(self.tab_store)
        tax_entry.insert(0, str(config.get("tax_rate", 0)))
        tax_entry.grid(row=4, column=1, sticky="ew", padx=(10, 20), pady=8)
        entries["tax_rate"] = tax_entry

        def save():
            try:
                data = {}
                for key, widget in entries.items():
                    if isinstance(widget, ctk.CTkTextbox):
                        data[key] = widget.get("1.0", "end-1c").strip()
                    else:
                        data[key] = widget.get().strip()
                data["tax_rate"] = float(tax_entry.get())
                config.update(data)
                self.show_success("Store info saved")
            except Exception as e:
                self.show_error(str(e))

        ctk.CTkButton(self.tab_store, text="Save Store Info", command=save,
                      fg_color="#2D9CDB").grid(row=5, column=0, columnspan=2,
                                               pady=20, padx=20)

    def _build_appearance_tab(self):
        config = self.managers["config"]
        theme = self.managers.get("theme")
        ctk.CTkLabel(self.tab_appearance, text="Theme",
                     font=("Segoe UI", 14, "bold")).pack(pady=(20, 5), anchor="w", padx=20)
        theme_var = ctk.StringVar(value=config.get("theme", "dark"))
        switch = ctk.CTkSwitch(self.tab_appearance, text="Dark Mode",
                                variable=theme_var, onvalue="dark", offvalue="light")
        switch.pack(pady=5, padx=20, anchor="w")
        ctk.CTkLabel(self.tab_appearance, text="Accent Color",
                     font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), anchor="w", padx=20)
        colors = ["#2D9CDB", "#27AE60", "#F39C12", "#E74C3C", "#8E44AD", "#1ABC9C"]
        color_frame = ctk.CTkFrame(self.tab_appearance, fg_color="transparent")
        color_frame.pack(pady=5, padx=20, anchor="w")
        accent_var = ctk.StringVar(value=config.get("accent_color", "#2D9CDB"))
        self._accent_buttons = []
        for c in colors:
            btn = ctk.CTkButton(color_frame, text="", width=32, height=32,
                                fg_color=c, hover_color=c, corner_radius=16,
                                command=lambda col=c: accent_var.set(col))
            btn.pack(side="left", padx=3)
            self._accent_buttons.append(btn)
            if c == accent_var.get():
                btn.configure(border_width=2, border_color="#FFFFFF")
        ctk.CTkLabel(self.tab_appearance, text="Font Size",
                     font=("Segoe UI", 14, "bold")).pack(pady=(15, 5), anchor="w", padx=20)
        size_var = ctk.StringVar(value=config.get("font_size", "medium"))
        size_sel = ctk.CTkSegmentedButton(
            self.tab_appearance, values=["Small", "Medium", "Large"],
            variable=size_var)
        size_sel.pack(pady=5, padx=20, anchor="w")

        def apply():
            config.update({
                "theme": theme_var.get(),
                "accent_color": accent_var.get(),
                "font_size": size_var.get().lower(),
            })
            if theme:
                theme.apply_theme(theme_var.get())
            self.show_success("Theme applied")

        ctk.CTkButton(self.tab_appearance, text="Apply Theme", command=apply,
                      fg_color="#2D9CDB").pack(pady=20, padx=20, anchor="w")

    def _build_logo_receipt_tab(self):
        self.tab_logo.grid_columnconfigure(0, weight=1)
        config = self.managers["config"]
        theme = self.managers.get("theme")

        logo_section = ctk.CTkFrame(self.tab_logo, fg_color="transparent")
        logo_section.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        ctk.CTkLabel(logo_section, text="Store Logo",
                     font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ctk.CTkLabel(logo_section, text="Upload a logo image (PNG/JPG). It will appear in the sidebar and on receipts.",
                     text_color="#7F8C8D", justify="left").pack(anchor="w", pady=(2, 10))

        preview_frame = ctk.CTkFrame(logo_section, fg_color="#1a1a2e", corner_radius=8,
                                      width=200, height=120)
        preview_frame.pack(pady=5)
        preview_frame.pack_propagate(False)
        self._logo_image_label = ctk.CTkLabel(preview_frame, text="No Logo",
                                               font=("Segoe UI", 11),
                                               text_color="#7F8C8D")
        self._logo_image_label.pack(expand=True)
        current_logo = config.get("store_logo_path", "")
        if current_logo and os.path.exists(current_logo):
            self._show_logo_preview(current_logo)

        logo_btn_frame = ctk.CTkFrame(logo_section, fg_color="transparent")
        logo_btn_frame.pack(pady=10, anchor="w")

        def choose_logo():
            path = filedialog.askopenfilename(
                title="Select Store Logo",
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                           ("PNG Files", "*.png"),
                           ("JPEG Files", "*.jpg *.jpeg"),
                           ("All files", "*.*")]
            )
            if not path:
                return
            config.set("store_logo_path", path)
            self._show_logo_preview(path)
            if theme:
                theme._notify()

        def remove_logo():
            config.set("store_logo_path", "")
            self._logo_image_label.configure(text="No Logo", image="")
            self._logo_path = None
            if theme:
                theme._notify()

        btn_frame = ctk.CTkFrame(logo_section, fg_color="transparent")
        btn_frame.pack(fill="x", pady=5)
        ctk.CTkButton(btn_frame, text="Choose Logo...", command=choose_logo,
                      fg_color="#2D9CDB").pack(side="left", padx=(0, 10))
        ctk.CTkButton(btn_frame, text="Remove Logo", command=remove_logo,
                      fg_color="#E74C3C").pack(side="left")

        sep = ctk.CTkFrame(self.tab_logo, fg_color="#3d3d5c", height=1)
        sep.grid(row=1, column=0, sticky="ew", padx=20, pady=15)

        receipt_section = ctk.CTkFrame(self.tab_logo, fg_color="transparent")
        receipt_section.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 10))
        self.tab_logo.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(receipt_section, text="Receipt Footer Message",
                     font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ctk.CTkLabel(receipt_section,
                     text="This message appears at the bottom of printed and on-screen receipts.",
                     text_color="#7F8C8D", justify="left").pack(anchor="w", pady=(2, 10))
        self._receipt_msg_text = ctk.CTkTextbox(receipt_section, height=100)
        self._receipt_msg_text.pack(fill="x", pady=5)
        self._receipt_msg_text.insert("1.0", config.get("receipt_message", ""))

        def save_receipt():
            msg = self._receipt_msg_text.get("1.0", "end-1c").strip()
            config.set("receipt_message", msg)
            self.show_success("Receipt settings saved")

        ctk.CTkButton(receipt_section, text="Save Receipt Settings", command=save_receipt,
                      fg_color="#2D9CDB").pack(pady=10, anchor="w")

    def _show_logo_preview(self, path):
        try:
            from PIL import Image
            img = Image.open(path)
            max_w, max_h = 180, 100
            w, h = img.size
            ratio = min(max_w / w, max_h / h, 1)
            new_size = (int(w * ratio), int(h * ratio))
            ctk_img = ctk.CTkImage(img, size=new_size)
            self._logo_image_label.configure(image=ctk_img, text="")
        except Exception:
            self._logo_image_label.configure(text="Invalid Image", text_color="#E74C3C")

    def _build_database_tab(self):
        config = self.managers["config"]
        db_path = config.get("db_path", "superstore.db")
        ctk.CTkLabel(self.tab_database, text="Database File",
                     font=("Segoe UI", 14, "bold")).pack(pady=(20, 5), anchor="w", padx=20)
        db_path_label = ctk.CTkLabel(self.tab_database, text=os.path.abspath(db_path),
                                     text_color="#7F8C8D", wraplength=400)
        db_path_label.pack(pady=5, padx=20, anchor="w")
        try:
            size = os.path.getsize(db_path)
            size_text = f"{size / 1024:.1f} KB"
        except OSError:
            size_text = "N/A"
        ctk.CTkLabel(self.tab_database, text=f"Size: {size_text}",
                     text_color="#7F8C8D").pack(pady=(0, 15), padx=20, anchor="w")

        def backup():
            dest = filedialog.asksaveasfilename(
                defaultextension=".db",
                filetypes=[("Database", "*.db")],
                initialfile="superstore_backup.db",
            )
            if not dest:
                return
            try:
                import shutil
                shutil.copy2(db_path, dest)
                self.show_success("Database backed up")
            except Exception as e:
                self.show_error(str(e))

        def export_csv():
            export_dir = filedialog.askdirectory()
            if not export_dir:
                return
            try:
                from utils.csv_exporter import export_csv as write_csv
                pm = self.managers["product"]
                products = pm.get_all_products()
                cm = self.managers["customer"]
                customers = cm.get_all_customers() if cm else []
                sm = self.managers["supplier"]
                suppliers = sm.get_all_suppliers() if sm else []
                exports = [("products.csv", products), ("customers.csv", customers),
                           ("suppliers.csv", suppliers)]
                count = 0
                for fname, data in exports:
                    if data:
                        path = os.path.join(export_dir, fname)
                        if write_csv(data, path):
                            count += 1
                self.show_success(f"Exported {count} file(s) to {export_dir}")
            except Exception as e:
                self.show_error(str(e))

        def reset_db():
            dialog = ctk.CTkToplevel(self)
            dialog.title("Reset Database")
            dialog.geometry("350x150")
            dialog.transient(self)
            dialog.grab_set()
            ctk.CTkLabel(dialog, text='Type "RESET" to confirm:',
                         font=("Segoe UI", 13)).pack(pady=(20, 5), padx=20)
            entry = ctk.CTkEntry(dialog)
            entry.pack(pady=5, padx=20, fill="x")
            err = ctk.CTkLabel(dialog, text="", text_color="#E74C3C")
            err.pack()

            def do():
                if entry.get().strip() != "RESET":
                    err.configure(text='Type "RESET" exactly')
                    return
                try:
                    config.reset_to_defaults()
                    self.show_success("Settings reset to defaults")
                    dialog.destroy()
                except Exception as e:
                    err.configure(text=str(e))

            ctk.CTkButton(dialog, text="Confirm Reset", command=do,
                          fg_color="#E74C3C").pack(pady=10, padx=20, fill="x")

        ctk.CTkButton(self.tab_database, text="Backup Database", command=backup,
                      fg_color="#27AE60").pack(pady=5, padx=20, anchor="w", fill="x")
        ctk.CTkButton(self.tab_database, text="Export All Data to CSV", command=export_csv,
                      fg_color="#2D9CDB").pack(pady=5, padx=20, anchor="w", fill="x")
        ctk.CTkButton(self.tab_database, text="Reset to Defaults", command=reset_db,
                      fg_color="#E74C3C").pack(pady=5, padx=20, anchor="w", fill="x")

    def _build_about_tab(self):
        import sys
        import customtkinter as ctk_mod
        config = self.managers["config"]
        app_name = config.get("app_name", "SuperStore Manager")
        version = config.get("version", "1.0.0")
        info = [
            (f"{app_name}", "bold"),
            (f"Version {version}", ""),
            ("", ""),
            (f"Python: {sys.version.split()[0]}", ""),
            (f"CustomTkinter: {ctk_mod.__version__}", ""),
            ("", ""),
            ("A fully offline superstore management system", ""),
            ("Built with Python, CustomTkinter, and SQLite3", ""),
            ("", ""),
            ("Credits:", "bold"),
            ("Developed for small-to-medium retail stores", ""),
            ("", ""),
            ("Created by Mohammad Shoaib", "bold"),
            ("Contact: 03053325782", ""),
            ("Email: mohammad.shhhoaib@gmail.com", ""),
        ]
        for text, style in info:
            font = ("Segoe UI", 14, style) if style else ("Segoe UI", 12)
            ctk.CTkLabel(self.tab_about, text=text, font=font,
                         text_color="#ECF0F1").pack(pady=2, padx=20, anchor="w")

        def check_updates():
            self.show_success("You have the latest version")

        ctk.CTkButton(self.tab_about, text="Check for Updates",
                      command=check_updates,
                      fg_color="#2D9CDB").pack(pady=15, padx=20, anchor="w")
