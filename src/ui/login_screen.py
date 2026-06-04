import customtkinter as ctk
import tkinter as tk
from PIL import Image
import os
import random

HADITHS = [
    "\"The truthful and trustworthy merchant will be with the prophets, the truthful, and the martyrs.\" \u2014 Tirmidhi",
    "\"Blessed is the person who earns a lawful (halal) income.\" \u2014 Bukhari",
    "\"Give the worker his wages before his sweat dries.\" \u2014 Ibn Majah",
    "\"The best earning is that of a man from his own work.\" \u2014 Ahmad",
    "\"Whoever cheats us is not one of us.\" \u2014 Muslim",
    "\"There is blessing in your business when you are honest.\" \u2014 Bukhari",
    "\"Be honest in trade, for Allah loves the honest trader.\" \u2014 Various",
    "\"Seek lawful provisions, for it is an obligation after the obligatory.\" \u2014 Tabarani",
    "\"The honest, trustworthy merchant is with the prophets.\" \u2014 Ibn Majah",
    "\"Moderation in spending is half of living.\" \u2014 Bayhaqi",
]


class LoginScreen(ctk.CTkFrame):
    def __init__(self, parent, auth_manager, on_success_callback, config_manager):
        super().__init__(parent, fg_color="#0a0a1a")
        self.parent = parent
        self.auth_manager = auth_manager
        self.on_success = on_success_callback
        self.config = config_manager
        self._hadith_index = 0
        self._build_ui()
        self._animate_in()

    def _build_ui(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Decorative background circles ──
        for cx, cy, r, clr in [
            (0.85, 0.15, 280, "#6C63FF"),
            (0.15, 0.85, 220, "#00BFA6"),
            (0.5, 0.5, 400, "#1a1a3a"),
        ]:
            canvas = tk.Canvas(self, highlightthickness=0, bg="#0a0a1a")
            canvas.place(relx=cx, rely=cy, anchor="center", width=r * 2, height=r * 2)
            canvas.create_oval(0, 0, r * 2, r * 2, fill=clr, outline="")

        # ── Main login card ──
        card = ctk.CTkFrame(self, width=420, height=520, corner_radius=20,
                            fg_color="#12122a",
                            border_color="#2a2a5a", border_width=2)
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.grid_propagate(False)

        # ── Logo (admin-uploaded from settings) ──
        logo_path = self.config.get("store_logo_path", "")
        if logo_path and os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                max_sz = 80
                w, h = img.size
                ratio = min(max_sz / w, max_sz / h, 1)
                nw, nh = int(w * ratio), int(h * ratio)
                logo_img = ctk.CTkImage(img, size=(nw, nh))
                ctk.CTkLabel(card, image=logo_img, text="",
                             fg_color="transparent").pack(pady=(28, 4))
            except Exception:
                ctk.CTkLabel(card, text=self.config.get("store_name", "S")[0].upper(),
                             font=("Segoe UI", 40, "bold"),
                             text_color="#6C63FF", fg_color="transparent").pack(pady=(28, 4))
        else:
            ctk.CTkLabel(card, text=self.config.get("store_name", "S")[0].upper(),
                         font=("Segoe UI", 40, "bold"),
                         text_color="#6C63FF", fg_color="transparent").pack(pady=(28, 4))

        # ── Store Name ──
        store_name = self.config.get("store_name", "My Superstore")
        ctk.CTkLabel(card, text=store_name, font=("Segoe UI", 20, "bold"),
                     text_color="#EAEAFF", fg_color="transparent").pack(pady=(0, 2))
        ctk.CTkLabel(card, text="Sign in to your account", font=("Segoe UI", 11),
                     text_color="#5A5A8A", fg_color="transparent").pack(pady=(0, 18))

        # ── Username ──
        username_frame = ctk.CTkFrame(card, fg_color="#1a1a3a", corner_radius=10,
                                       border_color="#2a2a5a", border_width=1)
        username_frame.pack(pady=(0, 10), padx=40, fill="x")
        ctk.CTkLabel(username_frame, text="\U0001f464", font=("Segoe UI", 14),
                     fg_color="transparent", text_color="#6C63FF").pack(side="left", padx=(10, 0))
        self.username_entry = ctk.CTkEntry(username_frame, placeholder_text="Username",
                                            height=36, font=("Segoe UI", 13),
                                            fg_color="transparent", border_width=0)
        self.username_entry.pack(side="left", fill="x", expand=True, padx=(4, 10), pady=4)

        # ── Password ──
        password_frame = ctk.CTkFrame(card, fg_color="#1a1a3a", corner_radius=10,
                                       border_color="#2a2a5a", border_width=1)
        password_frame.pack(pady=(0, 10), padx=40, fill="x")
        ctk.CTkLabel(password_frame, text="\U0001f512", font=("Segoe UI", 14),
                     fg_color="transparent", text_color="#6C63FF").pack(side="left", padx=(10, 0))
        self.password_entry = ctk.CTkEntry(password_frame, placeholder_text="Password",
                                            show="*", height=36, font=("Segoe UI", 13),
                                            fg_color="transparent", border_width=0)
        self.password_entry.pack(side="left", fill="x", expand=True, padx=(4, 10), pady=4)

        # ── Error label ──
        self.error_label = ctk.CTkLabel(card, text="", text_color="#FF5252",
                                         font=("Segoe UI", 11))
        self.error_label.pack(pady=(0, 4))

        # ── Login button ──
        self.login_btn = ctk.CTkButton(card, text="    Sign In    ", height=42,
                                        font=("Segoe UI", 14, "bold"),
                                        fg_color="#6C63FF", hover_color="#5a52e0",
                                        corner_radius=10,
                                        command=self._do_login)
        self.login_btn.pack(pady=(2, 8), padx=40, fill="x")

        # ── Hadith rotation ──
        hadith_card = ctk.CTkFrame(card, fg_color="#0d0d22", corner_radius=10,
                                    border_color="#2a2a5a", border_width=1)
        hadith_card.pack(fill="x", padx=40, pady=(6, 0))
        ctk.CTkLabel(hadith_card, text="\u2728  Hadith of the Day",
                     font=("Segoe UI", 9, "bold"), text_color="#B8860B",
                     fg_color="transparent").pack(pady=(6, 0))
        self.hadith_label = ctk.CTkLabel(hadith_card, text="",
                                          font=("Segoe UI", 9, "italic"),
                                          text_color="#8A8AB0",
                                          fg_color="transparent", wraplength=320,
                                          justify="center")
        self.hadith_label.pack(padx=12, pady=(2, 8))
        self._next_hadith()

        # ── Version ──
        version = self.config.get("version", "1.0.0")
        ctk.CTkLabel(card, text=f"v{version}", font=("Segoe UI", 9),
                     text_color="#4A4A6A", fg_color="transparent").pack(pady=(8, 12))

        # ── Bindings ──
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())
        self.password_entry.bind("<Return>", lambda e: self._do_login())
        self.username_entry.focus()

    def _next_hadith(self):
        hadith = HADITHS[self._hadith_index % len(HADITHS)]
        self.hadith_label.configure(text=hadith)
        self._hadith_index += 1
        self.after(10000, self._next_hadith)

    def _do_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            self.error_label.configure(text="Please enter username and password")
            return
        self.login_btn.configure(state="disabled", text="Signing in...")
        self.update()
        try:
            user = self.auth_manager.login(username, password)
            if user:
                self.on_success(user)
            else:
                self.error_label.configure(text="Invalid username or password")
                self.password_entry.delete(0, "end")
                self.username_entry.focus()
        except Exception as e:
            self.error_label.configure(text=f"Error: {str(e)}")
        finally:
            try:
                self.login_btn.configure(state="normal", text="    Sign In    ")
            except Exception:
                pass

    def _animate_in(self):
        self._alpha = 0.0
        self._step = 0.05

        def fade():
            self._alpha += self._step
            if self._alpha >= 1.0:
                self._alpha = 1.0
                return
            self.after(20, fade)

        self.after(50, fade)
