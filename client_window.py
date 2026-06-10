import customtkinter as ctk
from tkinter import messagebox
import database as db

ACCENT = "#3b82f6"
SUCCESS = "#10b981"
DANGER = "#ef4444"
WARNING = "#f59e0b"
PURPLE = "#a855f7"
BG_DARK = "#0f172a"
CARD = "#1e293b"
TEXT_MUTED = "#64748b"


class ClientKiosk(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Аптека «Здоровье» — Каталог")
        self.geometry("1200x780")
        self.minsize(900, 600)
        self.configure(fg_color=BG_DARK)

        self._build()
        self._refresh_products()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=CARD, height=70, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(header, text="⚕  " + db.get_setting("pharmacy_name", "Аптека"),
                     font=("Segoe UI", 20, "bold"),
                     text_color=ACCENT).pack(side="left", padx=24)

        ctk.CTkLabel(header, text="Каталог · Самовывоз · Бронирование",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left", padx=8)

        ctk.CTkButton(header, text="🔙 Назад",
                      width=100, height=36,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=self._back).pack(side="right", padx=20)

        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=30, pady=20)

        ctk.CTkLabel(search_frame, text="Поиск лекарства",
                     font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ctk.CTkLabel(search_frame, text="Введите название или действующее вещество",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 12))

        self.search_var = ctk.StringVar()
        e = ctk.CTkEntry(search_frame, textvariable=self.search_var,
                         placeholder_text="🔍  Например: парацетамол, ибупрофен, витамин...",
                         height=48, font=("Segoe UI", 14))
        e.pack(fill="x")
        self.search_var.trace_add("write", lambda *_: self._refresh_products())

        self.products_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.products_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def _back(self):
        self.destroy()
        from main import LoginApp
        LoginApp().mainloop()

    def _refresh_products(self):
        for w in self.products_frame.winfo_children():
            w.destroy()

        products = db.list_products(self.search_var.get())
        currency = db.get_setting("currency", "₽")

        products = [p for p in products if p["stock"] > 0]

        if not products:
            ctk.CTkLabel(self.products_frame,
                         text="Ничего не найдено",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=60)
            return

        grid = ctk.CTkFrame(self.products_frame, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        for c in range(3):
            grid.columnconfigure(c, weight=1)

        for i, p in enumerate(products):
            self._product_card(grid, p, currency, i)

    def _product_card(self, parent, p, currency, idx):
        col = idx % 3
        row_idx = idx // 3

        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.grid(row=row_idx, column=col, padx=8, pady=8, sticky="nsew")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(inner, text=(p.get("category") or "").upper(),
                     font=("Segoe UI", 9, "bold"),
                     text_color=PURPLE,
                     anchor="w").pack(fill="x")

        ctk.CTkLabel(inner, text=p["name"],
                     font=("Segoe UI", 14, "bold"),
                     anchor="w", justify="left",
                     wraplength=280).pack(fill="x", pady=(4, 6))

        if p.get("substance"):
            ctk.CTkLabel(inner, text=f"💊 {p['substance']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x")

        if p.get("manufacturer"):
            ctk.CTkLabel(inner, text=p['manufacturer'],
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x")

        if p["prescription"]:
            ctk.CTkLabel(inner, text="⚠ По рецепту",
                         font=("Segoe UI", 11, "bold"),
                         text_color=DANGER,
                         anchor="w").pack(fill="x", pady=(6, 0))

        ctk.CTkFrame(inner, fg_color="transparent", height=10).pack(fill="x", expand=True)

        ctk.CTkLabel(inner, text=f"{p['price']:.0f} {currency}",
                     font=("Segoe UI", 22, "bold"),
                     text_color=ACCENT,
                     anchor="w").pack(fill="x", pady=(8, 4))

        ctk.CTkLabel(inner, text=f"В наличии: {p['stock']} шт.",
                     font=("Segoe UI", 11),
                     text_color=SUCCESS,
                     anchor="w").pack(fill="x")

        btns = ctk.CTkFrame(inner, fg_color="transparent")
        btns.pack(fill="x", pady=(12, 0))

        ctk.CTkButton(btns, text="📦 Забронировать",
                      height=36, font=("Segoe UI", 12, "bold"),
                      fg_color=ACCENT,
                      command=lambda prod=p: self._reserve(prod)).pack(fill="x")

        if p.get("substance"):
            result = db.find_analogs(p["id"])
            analogs = result.get("analogs", []) if result else []
            if analogs:
                ctk.CTkButton(btns, text=f"🔄 Аналоги ({len(analogs)})",
                              height=30, font=("Segoe UI", 11),
                              fg_color="transparent", border_width=1,
                              border_color=PURPLE, text_color=PURPLE,
                              hover_color="#1e1b4b",
                              command=lambda prod=p: self._show_analogs(prod)).pack(fill="x", pady=(6, 0))

    def _show_analogs(self, product):
        result = db.find_analogs(product["id"])
        analogs = result.get("analogs", []) if result else []

        win = ctk.CTkToplevel(self)
        win.title("Аналоги")
        win.geometry("500x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="Аналоги по действующему веществу",
                     font=("Segoe UI", 16, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win, text=f"💊 {product['substance']}",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 16), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        currency = db.get_setting("currency", "₽")

        for a in analogs:
            row = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8)
            row.pack(fill="x", pady=4)

            inner = ctk.CTkFrame(row, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=10)

            ctk.CTkLabel(inner, text=a["name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(fill="x")
            ctk.CTkLabel(inner, text=a.get("manufacturer", ""),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x")

            bottom = ctk.CTkFrame(inner, fg_color="transparent")
            bottom.pack(fill="x", pady=(6, 0))
            ctk.CTkLabel(bottom, text=f"{a['price']:.0f} {currency}",
                         font=("Segoe UI", 14, "bold"),
                         text_color=ACCENT).pack(side="left")
            ctk.CTkLabel(bottom, text=f"  · {a['stock']} шт.",
                         font=("Segoe UI", 11),
                         text_color=SUCCESS).pack(side="left")

    def _reserve(self, product):
        win = ctk.CTkToplevel(self)
        win.title("Бронирование")
        win.geometry("440x460")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📦 Бронирование",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win, text=product["name"],
                     font=("Segoe UI", 13),
                     text_color=ACCENT,
                     anchor="w").pack(padx=24, pady=(0, 16))

        frame = ctk.CTkFrame(win, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=24)

        ctk.CTkLabel(frame, text="Ваше имя*",
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_name = ctk.CTkEntry(frame, height=38)
        e_name.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(frame, text="Телефон",
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_phone = ctk.CTkEntry(frame, height=38,
                               placeholder_text="+7 ...")
        e_phone.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(frame, text="Количество",
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_qty = ctk.CTkEntry(frame, height=38)
        e_qty.insert(0, "1")
        e_qty.pack(fill="x", pady=(2, 16))

        info = ctk.CTkFrame(frame, fg_color=CARD, corner_radius=8)
        info.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(info, text="ℹ  Заберёте товар в аптеке по предъявлению брони",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     wraplength=360).pack(padx=12, pady=10)

        def submit():
            name = e_name.get().strip()
            if not name:
                messagebox.showerror("Ошибка", "Укажите имя", parent=win)
                return
            try:
                qty = int(e_qty.get() or 1)
            except ValueError:
                qty = 1
            if qty > product["stock"]:
                messagebox.showerror("Ошибка",
                                     f"В наличии только {product['stock']} шт.",
                                     parent=win)
                return

            db.add_reservation(product["id"], name, e_phone.get().strip(), qty)
            messagebox.showinfo("Готово",
                                f"Товар забронирован!\n\n«{product['name']}» × {qty}\n\nЗаберите в аптеке.",
                                parent=win)
            win.destroy()

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=20)
        ctk.CTkButton(btns, text="Забронировать",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=submit).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена",
                      height=42, fg_color="transparent",
                      border_width=1, border_color="#475569",
                      command=win.destroy).pack(side="right")