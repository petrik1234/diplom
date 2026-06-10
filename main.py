import customtkinter as ctk
from tkinter import messagebox
import database as db
import seed_data

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCENT       = "#3b82f6"
ACCENT_HOVER = "#2563eb"
SUCCESS      = "#10b981"
DANGER       = "#ef4444"
WARNING      = "#f59e0b"
PURPLE       = "#a855f7"
BG_DARK      = "#0f172a"
CARD         = "#1e293b"
TEXT_MUTED   = "#64748b"


class LoginApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Аптека «Здоровье» — Вход")
        self.geometry("520x720")
        self.minsize(520, 720)
        self.configure(fg_color=BG_DARK)

        self._build()

    def _build(self):
        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.pack(expand=True, fill="both", padx=40, pady=40)

        ctk.CTkLabel(wrap, text="⚕", font=("Segoe UI", 72),
                     text_color=ACCENT).pack(pady=(20, 0))

        ctk.CTkLabel(wrap, text="Аптека «Здоровье»",
                     font=("Segoe UI", 24, "bold")).pack(pady=(0, 4))

        ctk.CTkLabel(wrap, text="Система автоматизации",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(pady=(0, 30))

        card = ctk.CTkFrame(wrap, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=(0, 16))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=28, pady=24, fill="x")

        ctk.CTkLabel(inner, text="Логин", anchor="w",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(fill="x")
        self.e_user = ctk.CTkEntry(inner, height=38,
                                   font=("Segoe UI", 13))
        self.e_user.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(inner, text="Пароль", anchor="w",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(fill="x")
        self.e_pass = ctk.CTkEntry(inner, height=38, show="●",
                                   font=("Segoe UI", 13))
        self.e_pass.pack(fill="x", pady=(2, 16))
        self.e_pass.bind("<Return>", lambda _: self._login())

        self.lbl_err = ctk.CTkLabel(inner, text="",
                                    text_color=DANGER,
                                    font=("Segoe UI", 12))
        self.lbl_err.pack()

        ctk.CTkButton(inner, text="Войти как сотрудник",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=self._login).pack(fill="x", pady=(8, 0))

        sep = ctk.CTkFrame(wrap, fg_color="transparent")
        sep.pack(fill="x", pady=10)
        ctk.CTkFrame(sep, fg_color="#334155", height=1).pack(fill="x", side="left", expand=True, padx=(0, 12), pady=10)
        ctk.CTkLabel(sep, text="или", text_color=TEXT_MUTED,
                     font=("Segoe UI", 11)).pack(side="left")
        ctk.CTkFrame(sep, fg_color="#334155", height=1).pack(fill="x", side="left", expand=True, padx=(12, 0), pady=10)

        ctk.CTkButton(wrap, text="🛒  Войти как покупатель",
                      height=46, font=("Segoe UI", 13, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=PURPLE, text_color=PURPLE,
                      hover_color="#1e1b4b",
                      command=self._open_kiosk).pack(fill="x")

        ctk.CTkLabel(wrap, text="Демо-доступ:  admin/admin   farm/farm",
                     font=("Segoe UI", 10),
                     text_color=TEXT_MUTED).pack(pady=(20, 0))

    def _login(self):
        username = self.e_user.get().strip()
        password = self.e_pass.get()

        if not username or not password:
            self.lbl_err.configure(text="Заполните все поля")
            return

        user = db.authenticate(username, password)
        if not user:
            self.lbl_err.configure(text="Неверный логин или пароль")
            return

        self.lbl_err.configure(text="")
        self.destroy()

        if user["role"] == "admin":
            from admin_window import AdminWindow
            AdminWindow(user).mainloop()
        elif user["role"] == "pharmacist":
            from pharmacist_window import PharmacistWindow
            PharmacistWindow(user).mainloop()
        else:
            messagebox.showerror("Ошибка", "Неизвестная роль пользователя")
            LoginApp().mainloop()

    def _open_kiosk(self):
        self.destroy()
        from client_window import ClientKiosk
        ClientKiosk().mainloop()


if __name__ == "__main__":
    db.init_db()
    seed_data.seed()
    LoginApp().mainloop()