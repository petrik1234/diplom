import customtkinter as ctk
from tkinter import messagebox
import database as db
from datetime import datetime

ACCENT = "#3b82f6"
SUCCESS = "#10b981"
DANGER = "#ef4444"
WARNING = "#f59e0b"
PURPLE = "#a855f7"
BG_DARK = "#0f172a"
CARD = "#1e293b"
TEXT_MUTED = "#64748b"
SIDEBAR = "#1e293b"


class PharmacistWindow(ctk.CTk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title(f"Аптека — Касса · {user['full_name']}")
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(fg_color=BG_DARK)

        self.cart = []
        self.discount = 0

        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=SIDEBAR, height=60, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(header, text="⚕  Касса",
                     font=("Segoe UI", 18, "bold"),
                     text_color=ACCENT).pack(side="left", padx=24)

        ctk.CTkLabel(header, text=f"👤 {self.user['full_name']}",
                     font=("Segoe UI", 13),
                     text_color="#cbd5e1").pack(side="left", padx=14)

        ctk.CTkButton(header, text="🚪 Выход",
                      width=90, height=32,
                      fg_color="transparent", text_color=DANGER,
                      hover_color="#450a0a",
                      command=self._logout).pack(side="right", padx=20)

        ctk.CTkButton(header, text="🔐 Пароль",
                      width=100, height=32,
                      font=("Segoe UI", 12),
                      fg_color="transparent", border_width=1,
                      border_color="#475569", text_color="#cbd5e1",
                      hover_color="#334155",
                      command=self._change_password_dialog).pack(side="right", padx=4)

        self.btn_reservations = ctk.CTkButton(
            header, text="📦 Брони",
            width=120, height=32,
            font=("Segoe UI", 12, "bold"),
            fg_color="transparent",
            border_width=1, border_color=ACCENT,
            text_color=ACCENT, hover_color="#1e3a8a",
            command=self._toggle_reservations
        )
        self.btn_reservations.pack(side="right", padx=4)

        self.btn_returns = ctk.CTkButton(
            header, text="🔄 Возврат",
            width=120, height=32,
            font=("Segoe UI", 12, "bold"),
            fg_color="transparent",
            border_width=1, border_color=WARNING,
            text_color=WARNING, hover_color="#451a03",
            command=self._open_returns_dialog
        )
        self.btn_returns.pack(side="right", padx=4)

        self.btn_pos = ctk.CTkButton(
            header, text="🛒 Касса",
            width=120, height=32,
            font=("Segoe UI", 12, "bold"),
            fg_color=ACCENT, hover_color="#2563eb",
            command=self._toggle_pos
        )
        self.btn_pos.pack(side="right", padx=4)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)

        self._build_pos_view()

    def _build_pos_view(self):
        for w in self.body.winfo_children():
            w.destroy()

        left = ctk.CTkFrame(self.body, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=(20, 10), pady=20)

        ctk.CTkLabel(left, text="Каталог товаров",
                     font=("Segoe UI", 20, "bold")).pack(anchor="w")

        search_box = ctk.CTkFrame(left, fg_color="transparent")
        search_box.pack(fill="x", pady=(12, 16))

        self.search_var = ctk.StringVar()
        e = ctk.CTkEntry(search_box, textvariable=self.search_var,
                         placeholder_text="🔍  Название, действующее вещество, штрих-код...",
                         height=44, font=("Segoe UI", 14))
        e.pack(side="left", fill="x", expand=True)
        e.focus_set()
        self.search_var.trace_add("write", lambda *_: self._refresh_products())
        e.bind("<Return>", lambda _: self._scan_barcode())

        ctk.CTkButton(search_box, text="📷 Скан",
                      height=44, width=100,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=PURPLE, hover_color="#7c3aed",
                      command=self._scan_barcode).pack(side="left", padx=(8, 0))

        self.products_frame = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.products_frame.pack(fill="both", expand=True)

        right = ctk.CTkFrame(self.body, fg_color=CARD, corner_radius=12, width=420)
        right.pack(side="right", fill="y", padx=(10, 20), pady=20)
        right.pack_propagate(False)

        ctk.CTkLabel(right, text="🛒 Корзина",
                     font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=20, pady=(20, 8))

        self.cart_frame = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.cart_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        sep = ctk.CTkFrame(right, fg_color="#334155", height=1)
        sep.pack(fill="x", padx=20, pady=(8, 0))

        totals = ctk.CTkFrame(right, fg_color="transparent")
        totals.pack(fill="x", padx=20, pady=12)

        discount_row = ctk.CTkFrame(totals, fg_color="transparent")
        discount_row.pack(fill="x", pady=4)
        ctk.CTkLabel(discount_row, text="Скидка (%):",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left")
        self.discount_var = ctk.StringVar(value="0")
        e_disc = ctk.CTkEntry(discount_row, textvariable=self.discount_var,
                              width=70, height=28, justify="right")
        e_disc.pack(side="right")
        self.discount_var.trace_add("write", lambda *_: self._refresh_cart())

        total_row = ctk.CTkFrame(totals, fg_color="transparent")
        total_row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(total_row, text="К оплате:",
                     font=("Segoe UI", 14)).pack(side="left")
        self.lbl_total = ctk.CTkLabel(total_row, text="0 ₽",
                                       font=("Segoe UI", 22, "bold"),
                                       text_color=SUCCESS)
        self.lbl_total.pack(side="right")

        ctk.CTkButton(right, text="✓  Оформить продажу",
                      height=48, font=("Segoe UI", 15, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=self._checkout).pack(fill="x", padx=20, pady=(8, 6))

        ctk.CTkButton(right, text="✕  Очистить корзину",
                      height=36, font=("Segoe UI", 12),
                      fg_color="transparent", border_width=1,
                      border_color="#475569", hover_color="#334155",
                      command=self._clear_cart).pack(fill="x", padx=20, pady=(0, 20))

        self._refresh_products()
        self._refresh_cart()

    def _build_reservations_view(self):
        for w in self.body.winfo_children():
            w.destroy()

        wrap = ctk.CTkFrame(self.body, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=24, pady=20)

        head = ctk.CTkFrame(wrap, fg_color="transparent")
        head.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(head, text="📦 Брони товаров",
                     font=("Segoe UI", 22, "bold")).pack(side="left")

        self.res_frame = ctk.CTkScrollableFrame(wrap, fg_color="transparent")
        self.res_frame.pack(fill="both", expand=True)

        self._refresh_reservations()

    def _refresh_reservations(self):
        for w in self.res_frame.winfo_children():
            w.destroy()

        reservations = db.list_reservations()
        currency = db.get_setting("currency", "₽")

        if not reservations:
            ctk.CTkLabel(self.res_frame, text="Активных броней нет",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=60)
            return

        for r in reservations:
            row = ctk.CTkFrame(self.res_frame, fg_color=CARD, corner_radius=10, height=88)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="both", padx=20, pady=12)

            top = ctk.CTkFrame(info, fg_color="transparent")
            top.pack(anchor="w", fill="x")
            ctk.CTkLabel(top, text=r["product_name"],
                         font=("Segoe UI", 14, "bold")).pack(side="left")
            ctk.CTkLabel(top, text=f"  ×  {r['quantity']} шт.",
                         font=("Segoe UI", 13),
                         text_color=ACCENT).pack(side="left")
            ctk.CTkLabel(top, text=f"   {r['price'] * r['quantity']:.0f} {currency}",
                         font=("Segoe UI", 13, "bold"),
                         text_color=SUCCESS).pack(side="left")

            phone = f"  ·  📞 {r['client_phone']}" if r.get("client_phone") else ""
            ctk.CTkLabel(info, text=f"👤 {r['client_name']}{phone}",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(anchor="w", pady=(2, 0))
            dt = r["created_at"][:16].replace("T", " ")
            ctk.CTkLabel(info, text=f"🕐 {dt}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=14)
            ctk.CTkButton(btns, text="✓  Выдать", height=36, width=110,
                          font=("Segoe UI", 12, "bold"),
                          fg_color=SUCCESS, hover_color="#059669",
                          command=lambda rid=r["id"]: self._complete_res(rid)).pack(side="left", padx=4)
            ctk.CTkButton(btns, text="Отменить", height=36, width=100,
                          font=("Segoe UI", 12),
                          fg_color="transparent", border_width=1,
                          border_color=DANGER, text_color=DANGER,
                          hover_color="#7f1d1d",
                          command=lambda rid=r["id"]: self._cancel_res(rid)).pack(side="left", padx=4)

    def _toggle_pos(self):
        self.btn_pos.configure(fg_color=ACCENT, text_color="white", border_width=0)
        self.btn_reservations.configure(fg_color="transparent", text_color=ACCENT, border_width=1)
        self._build_pos_view()

    def _toggle_reservations(self):
        self.btn_reservations.configure(fg_color=ACCENT, text_color="white", border_width=0)
        self.btn_pos.configure(fg_color="transparent", text_color=ACCENT, border_width=1)
        self._build_reservations_view()

    def _complete_res(self, rid):
        from tkinter import messagebox
        if messagebox.askyesno("Выдать товар",
                               "Подтвердить выдачу товара клиенту?",
                               parent=self):
            db.complete_reservation(rid)
            self._refresh_reservations()

    def _cancel_res(self, rid):
        from tkinter import messagebox
        if messagebox.askyesno("Отменить бронь",
                               "Отменить эту бронь?",
                               parent=self):
            db.cancel_reservation(rid)
            self._refresh_reservations()

    def _open_returns_dialog(self):
        win = ctk.CTkToplevel(self)
        win.title("Возврат товара")
        win.geometry("780x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🔄 Возврат товара",
                     font=("Segoe UI", 22, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win, text="Найдите чек по номеру или выберите из списка за сегодня",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 16), anchor="w")

        search_frame = ctk.CTkFrame(win, fg_color="transparent")
        search_frame.pack(fill="x", padx=24, pady=(0, 12))

        ctk.CTkLabel(search_frame, text="Номер чека:",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left", padx=(0, 8))

        e_search = ctk.CTkEntry(search_frame, height=38, width=120,
                                font=("Segoe UI", 13),
                                placeholder_text="например: 5")
        e_search.pack(side="left")

        content = ctk.CTkFrame(win, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        def show_sale(sale_id):
            for w in content.winfo_children():
                w.destroy()

            sale = db.find_sale_by_id(sale_id)
            if not sale:
                ctk.CTkLabel(content,
                             text=f"Чек № {sale_id} не найден",
                             font=("Segoe UI", 14),
                             text_color=DANGER).pack(pady=40)
                return

            currency = db.get_setting("currency", "₽")
            dt = sale["created_at"][:19].replace("T", " ")

            head = ctk.CTkFrame(content, fg_color=CARD, corner_radius=10)
            head.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(head, text=f"Чек № {sale_id}",
                         font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=16, pady=(12, 2))
            ctk.CTkLabel(head, text=f"📅 {dt}   ·   👤 {sale['user_name']}   ·   💰 {sale['total']:.2f} {currency}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(0, 12))

            ctk.CTkLabel(content, text="Выберите товары и количество для возврата:",
                         font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(4, 8))

            items_scroll = ctk.CTkScrollableFrame(content, fg_color="transparent",
                                                   height=220)
            items_scroll.pack(fill="x", pady=(0, 12))

            return_qty_vars = {}

            for item in sale["items"]:
                if item["available_to_return"] <= 0:
                    row = ctk.CTkFrame(items_scroll, fg_color=CARD, corner_radius=8)
                    row.pack(fill="x", pady=3)
                    ctk.CTkLabel(row, text=f"✓ {item['product_name']}",
                                 font=("Segoe UI", 12),
                                 text_color=TEXT_MUTED).pack(side="left", padx=14, pady=10)
                    ctk.CTkLabel(row,
                                 text=f"полностью возвращён ({item['returned']}/{item['quantity']})",
                                 font=("Segoe UI", 11),
                                 text_color=SUCCESS).pack(side="right", padx=14)
                    continue

                row = ctk.CTkFrame(items_scroll, fg_color=CARD, corner_radius=8)
                row.pack(fill="x", pady=3)

                info_box = ctk.CTkFrame(row, fg_color="transparent")
                info_box.pack(side="left", expand=True, fill="x", padx=14, pady=10)

                ctk.CTkLabel(info_box, text=item["product_name"],
                             font=("Segoe UI", 13, "bold")).pack(anchor="w")
                returned_note = f"  (уже возвращено: {item['returned']})" if item["returned"] else ""
                ctk.CTkLabel(info_box,
                             text=f"💰 {item['price']:.0f} {currency}   ·   "
                                  f"куплено {item['quantity']}{returned_note}",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED).pack(anchor="w")

                qty_box = ctk.CTkFrame(row, fg_color="transparent")
                qty_box.pack(side="right", padx=14)

                ctk.CTkLabel(qty_box, text="К возврату:",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED).pack(side="left", padx=(0, 6))

                var = ctk.IntVar(value=0)
                return_qty_vars[item["product_id"]] = (var, item)

                def make_dec(v=var, mx=item["available_to_return"]):
                    return lambda: v.set(max(0, v.get() - 1))

                def make_inc(v=var, mx=item["available_to_return"]):
                    return lambda: v.set(min(mx, v.get() + 1))

                ctk.CTkButton(qty_box, text="−", width=26, height=26,
                              font=("Segoe UI", 14),
                              command=make_dec()).pack(side="left")
                ctk.CTkLabel(qty_box, textvariable=var,
                             font=("Segoe UI", 13, "bold"),
                             width=30).pack(side="left")
                ctk.CTkButton(qty_box, text="+", width=26, height=26,
                              font=("Segoe UI", 14),
                              command=make_inc()).pack(side="left")
                ctk.CTkLabel(qty_box, text=f"/ {item['available_to_return']}",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED).pack(side="left", padx=(4, 0))

            ctk.CTkLabel(content, text="Причина возврата:",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(anchor="w", pady=(8, 2))

            e_reason = ctk.CTkEntry(content, height=36, font=("Segoe UI", 12),
                                    placeholder_text="Например: брак, истёк срок, передумал...")
            e_reason.pack(fill="x")

            total_label = ctk.CTkLabel(content, text="К возврату: 0 ₽",
                                        font=("Segoe UI", 16, "bold"),
                                        text_color=WARNING)
            total_label.pack(anchor="e", pady=(12, 8))

            def update_total(*_):
                total = 0
                for product_id, (var, item) in return_qty_vars.items():
                    total += var.get() * item["price"]
                total_label.configure(text=f"К возврату: {total:.2f} {currency}")

            for var, _ in return_qty_vars.values():
                var.trace_add("write", update_total)

            def do_return():
                items_to_return = []
                for product_id, (var, item) in return_qty_vars.items():
                    qty = var.get()
                    if qty > 0:
                        items_to_return.append({
                            "product_id": product_id,
                            "quantity":   qty,
                            "price":      item["price"]
                        })

                if not items_to_return:
                    messagebox.showwarning("Внимание",
                                           "Укажите количество товара к возврату",
                                           parent=win)
                    return

                reason = e_reason.get().strip()
                total = sum(i["quantity"] * i["price"] for i in items_to_return)

                if not messagebox.askyesno(
                    "Подтверждение",
                    f"Оформить возврат на сумму {total:.2f} {currency}?\n\n"
                    f"Товары вернутся на склад.",
                    parent=win
                ):
                    return

                try:
                    return_id = db.create_return(sale_id, self.user["id"],
                                                  items_to_return, reason)
                    messagebox.showinfo("Готово",
                                        f"Возврат № {return_id} оформлен.\n"
                                        f"Сумма: {total:.2f} {currency}",
                                        parent=win)
                    win.destroy()
                    self._refresh_products()
                except Exception as e:
                    messagebox.showerror("Ошибка", str(e), parent=win)

            btns = ctk.CTkFrame(content, fg_color="transparent")
            btns.pack(fill="x")
            ctk.CTkButton(btns, text="✓ Оформить возврат",
                          height=44, font=("Segoe UI", 13, "bold"),
                          fg_color=WARNING, hover_color="#b45309",
                          command=do_return).pack(side="right", padx=(8, 0))
            ctk.CTkButton(btns, text="Отмена",
                          height=44, font=("Segoe UI", 12),
                          fg_color="transparent", border_width=1,
                          border_color="#475569",
                          command=win.destroy).pack(side="right")

        def search_sale():
            text = e_search.get().strip()
            if not text:
                return
            try:
                sale_id = int(text)
            except ValueError:
                messagebox.showerror("Ошибка",
                                     "Номер чека должен быть числом",
                                     parent=win)
                return
            show_sale(sale_id)

        ctk.CTkButton(search_frame, text="🔍 Найти",
                      height=38, width=110,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=ACCENT,
                      command=search_sale).pack(side="left", padx=(8, 16))

        e_search.bind("<Return>", lambda _: search_sale())

        sales = db.sales_today()
        if sales:
            ctk.CTkLabel(content, text="Чеки за сегодня:",
                         font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

            today_scroll = ctk.CTkScrollableFrame(content, fg_color="transparent",
                                                    height=400)
            today_scroll.pack(fill="both", expand=True)

            currency = db.get_setting("currency", "₽")
            for s in sales:
                row = ctk.CTkFrame(today_scroll, fg_color=CARD, corner_radius=8, height=56)
                row.pack(fill="x", pady=3)
                row.pack_propagate(False)

                ctk.CTkLabel(row, text=f"#{s['id']}",
                             font=("Segoe UI", 14, "bold"),
                             text_color=ACCENT,
                             width=60).pack(side="left", padx=(14, 4))

                info = ctk.CTkFrame(row, fg_color="transparent")
                info.pack(side="left", expand=True, fill="x", pady=8)

                dt = s["created_at"][11:16]
                ctk.CTkLabel(info, text=f"{dt} · {s['user_name']}",
                             font=("Segoe UI", 12),
                             anchor="w").pack(fill="x")

                returns_info = db.sale_has_returns(s["id"])
                if returns_info["count"]:
                    ctk.CTkLabel(info,
                                 text=f"⟲ возвратов: {returns_info['count']} на {returns_info['total']:.0f} {currency}",
                                 font=("Segoe UI", 10),
                                 text_color=WARNING).pack(anchor="w")

                ctk.CTkLabel(row, text=f"{s['total']:.2f} {currency}",
                             font=("Segoe UI", 13, "bold"),
                             text_color=SUCCESS).pack(side="right", padx=12)

                ctk.CTkButton(row, text="Открыть",
                              width=90, height=30,
                              font=("Segoe UI", 11),
                              fg_color="transparent", border_width=1,
                              border_color=ACCENT, text_color=ACCENT,
                              hover_color="#1e3a8a",
                              command=lambda sid=s["id"]: show_sale(sid)
                              ).pack(side="right", padx=(0, 12))
        else:
            ctk.CTkLabel(content,
                         text="Сегодня продаж ещё не было.\nВведите номер чека выше.",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED,
                         justify="center").pack(pady=40)

    def _logout(self):
        self.destroy()
        from main import LoginApp
        LoginApp().mainloop()

    def _change_password_dialog(self):
        win = ctk.CTkToplevel(self)
        win.title("Смена пароля")
        win.geometry("420x440")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🔐 Смена пароля",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 16), anchor="w")

        info = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        info.pack(fill="x", padx=24, pady=(0, 16))
        ctk.CTkLabel(info, text=self.user["full_name"][0].upper(),
                     width=46, height=46,
                     font=("Segoe UI", 18, "bold"),
                     fg_color=ACCENT, corner_radius=23).pack(side="left", padx=12, pady=12)
        text_box = ctk.CTkFrame(info, fg_color="transparent")
        text_box.pack(side="left", fill="y", pady=8)
        ctk.CTkLabel(text_box, text=self.user["full_name"],
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(text_box, text=f"@{self.user['username']}  ·  Фармацевт",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

        body = ctk.CTkFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 14))

        ctk.CTkLabel(body, text="Текущий пароль",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_old = ctk.CTkEntry(body, height=36, show="●", font=("Segoe UI", 12))
        e_old.pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(body, text="Новый пароль",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_new = ctk.CTkEntry(body, height=36, show="●", font=("Segoe UI", 12))
        e_new.pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(body, text="Повторите новый пароль",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_new2 = ctk.CTkEntry(body, height=36, show="●", font=("Segoe UI", 12))
        e_new2.pack(fill="x", pady=(2, 10))

        lbl_msg = ctk.CTkLabel(body, text="", font=("Segoe UI", 11))
        lbl_msg.pack(pady=(4, 0))

        def change():
            old = e_old.get()
            new = e_new.get()
            new2 = e_new2.get()
            if not (old and new and new2):
                lbl_msg.configure(text="Заполните все поля", text_color=DANGER)
                return
            if new != new2:
                lbl_msg.configure(text="Новые пароли не совпадают", text_color=DANGER)
                return
            ok, msg = db.change_password(self.user["id"], old, new)
            if not ok:
                lbl_msg.configure(text=msg, text_color=DANGER)
                return
            db.log_action(self.user["id"], "password_change", "user", self.user["id"],
                          "Сменил свой пароль")
            e_old.delete(0, "end")
            e_new.delete(0, "end")
            e_new2.delete(0, "end")
            lbl_msg.configure(text="✓ Пароль успешно изменён", text_color=SUCCESS)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="Сменить пароль", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, hover_color="#2563eb",
                      command=change).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Закрыть", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _refresh_products(self):
        for w in self.products_frame.winfo_children():
            w.destroy()

        products = db.list_products(self.search_var.get())
        currency = db.get_setting("currency", "₽")

        if not products:
            ctk.CTkLabel(self.products_frame,
                         text="Ничего не найдено",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        for p in products:
            self._product_card(p, currency)

    def _product_card(self, p, currency):
        row = ctk.CTkFrame(self.products_frame, fg_color=CARD,
                           corner_radius=10, height=72, cursor="hand2")
        row.pack(fill="x", pady=3)
        row.pack_propagate(False)

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", expand=True, fill="both", padx=16, pady=10)

        title = ctk.CTkFrame(info, fg_color="transparent")
        title.pack(anchor="w")
        ctk.CTkLabel(title, text=p["name"],
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        if p["prescription"]:
            ctk.CTkLabel(title, text=" Rx",
                         font=("Segoe UI", 10, "bold"),
                         text_color=DANGER).pack(side="left", padx=(6, 0))

        sub = p.get("substance") or ""
        manuf = p.get("manufacturer") or ""
        meta = " · ".join(filter(None, [sub, manuf]))
        ctk.CTkLabel(info, text=meta,
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

        right_panel = ctk.CTkFrame(row, fg_color="transparent")
        right_panel.pack(side="right", padx=14)

        ctk.CTkLabel(right_panel, text=f"{p['price']:.0f} {currency}",
                     font=("Segoe UI", 16, "bold"),
                     text_color=ACCENT).pack(anchor="e")

        stock_color = SUCCESS if p["stock"] > 5 else (WARNING if p["stock"] > 0 else DANGER)
        ctk.CTkLabel(right_panel, text=f"остаток: {p['stock']} шт.",
                     font=("Segoe UI", 11),
                     text_color=stock_color).pack(anchor="e")

        if p.get("substance") and p["substance"].strip():
            ctk.CTkButton(right_panel, text="🔍 аналоги",
                          width=84, height=22,
                          font=("Segoe UI", 10),
                          fg_color="transparent", border_width=1,
                          border_color=ACCENT, text_color=ACCENT,
                          hover_color="#1e3a8a",
                          command=lambda pid=p["id"]: self._show_analogs(pid)).pack(anchor="e", pady=(4, 0))

        if p["stock"] > 0:
            for w in [row, info]:
                w.bind("<Button-1>", lambda e, prod=p: self._add_to_cart(prod))
            for child in info.winfo_children():
                try:
                    child.bind("<Button-1>", lambda e, prod=p: self._add_to_cart(prod))
                except Exception:
                    pass

    def _show_analogs(self, product_id):
        result = db.find_analogs(product_id)
        original = result["original"]
        analogs = result["analogs"]
        currency = db.get_setting("currency", "₽")

        win = ctk.CTkToplevel(self)
        win.title("Аналоги")
        win.geometry("640x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🔍 Аналоги препарата",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win,
                     text="Препараты с тем же действующим веществом",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 16), anchor="w")

        orig_card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        orig_card.pack(fill="x", padx=24, pady=(0, 14))
        inner = ctk.CTkFrame(orig_card, fg_color="transparent")
        inner.pack(padx=18, pady=14, fill="x")

        ctk.CTkLabel(inner, text="Выбранный препарат:",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        ctk.CTkLabel(inner, text=original["name"],
                     font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(2, 6))
        ctk.CTkLabel(inner,
                     text=f"Действующее: {original.get('substance', '—')}  ·  "
                          f"Цена: {original['price']:.0f} {currency}  ·  "
                          f"Остаток: {original['stock']} шт.",
                     font=("Segoe UI", 11),
                     text_color="#cbd5e1",
                     anchor="w").pack(anchor="w")

        if not analogs:
            empty = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
            empty.pack(fill="x", padx=24, pady=(0, 14))
            ctk.CTkLabel(empty,
                         text="В каталоге нет других препаратов\n"
                              f"с действующим веществом «{original.get('substance', '—')}».",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED,
                         justify="center").pack(padx=18, pady=24)
            ctk.CTkButton(win, text="Закрыть", height=42,
                          fg_color="transparent", border_width=1,
                          border_color="#475569",
                          command=win.destroy).pack(side="right", padx=24, pady=20)
            return

        cheaper = [a for a in analogs if a["price_diff"] < 0]
        info_text = f"Найдено {len(analogs)} аналог"
        if len(analogs) > 1:
            info_text += "а" if 2 <= len(analogs) <= 4 else "ов"
        if cheaper:
            info_text += f"   ·   💚 дешевле: {len(cheaper)}"

        ctk.CTkLabel(win, text=info_text,
                     font=("Segoe UI", 12, "bold"),
                     text_color="#cbd5e1").pack(anchor="w", padx=24, pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        for a in analogs:
            row = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8)
            row.pack(fill="x", pady=3)

            top = ctk.CTkFrame(row, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 2))

            ctk.CTkLabel(top, text=a["name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(side="left")

            if a["price_diff"] < 0:
                badge = f"💚 дешевле на {abs(a['price_percent'])}%"
                badge_color = SUCCESS
            elif a["price_diff"] > 0:
                badge = f"💰 дороже на {a['price_percent']}%"
                badge_color = WARNING
            else:
                badge = "= та же цена"
                badge_color = TEXT_MUTED

            ctk.CTkLabel(top, text=badge,
                         font=("Segoe UI", 11, "bold"),
                         text_color=badge_color).pack(side="right")

            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(fill="x", padx=14, pady=(0, 8))

            info_parts = []
            if a.get("manufacturer"):
                info_parts.append(f"🏭 {a['manufacturer']}")
            info_parts.append(f"💰 {a['price']:.0f} {currency}")
            stock_label = f"📦 {a['stock']} шт."
            info_parts.append(stock_label)

            ctk.CTkLabel(mid, text="   ·   ".join(info_parts),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(side="left")

            if a["stock"] > 0:
                ctk.CTkButton(mid, text="+ в корзину",
                              width=110, height=26,
                              font=("Segoe UI", 10, "bold"),
                              fg_color=SUCCESS, hover_color="#059669",
                              command=lambda prod=a, w=win: self._add_analog_to_cart(prod, w)
                              ).pack(side="right")
            else:
                ctk.CTkLabel(mid, text="нет в наличии",
                             font=("Segoe UI", 10),
                             text_color=DANGER).pack(side="right")

        ctk.CTkButton(win, text="Закрыть", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right", padx=24, pady=(0, 20))

    def _add_analog_to_cart(self, product, window):
        self._add_to_cart(product)
        window.destroy()

    def _scan_barcode(self):
        code = self.search_var.get().strip()
        if not code:
            return
        product = db.get_product_by_barcode(code)
        if product:
            self._add_to_cart(product)
            self.search_var.set("")
        else:
            self._refresh_products()

    def _add_to_cart(self, product):
        if product["prescription"]:
            existing = next((i for i in self.cart if i["product_id"] == product["id"]), None)
            if existing and existing.get("prescription_id"):
                if existing["quantity"] >= product["stock"]:
                    messagebox.showwarning("Внимание",
                                           f"На складе только {product['stock']} шт.",
                                           parent=self)
                    return
                rx_id = existing["prescription_id"]
                rx = db.get_prescription(rx_id)
                if rx and (existing["quantity"] + 1) > (rx["quantity"] - rx["quantity_used"]):
                    messagebox.showwarning("Лимит рецепта",
                                           f"По этому рецепту можно отпустить ещё "
                                           f"{rx['quantity'] - rx['quantity_used'] - existing['quantity']} шт.",
                                           parent=self)
                    return
                existing["quantity"] += 1
                self._refresh_cart()
                return

            self._choose_prescription_dialog(product)
            return

        for item in self.cart:
            if item["product_id"] == product["id"]:
                if item["quantity"] >= product["stock"]:
                    messagebox.showwarning("Внимание",
                                           f"На складе только {product['stock']} шт.",
                                           parent=self)
                    return
                item["quantity"] += 1
                self._refresh_cart()
                return

        if product["stock"] <= 0:
            return

        self.cart.append({
            "product_id":      product["id"],
            "name":            product["name"],
            "price":            product["price"],
            "quantity":         1,
            "max_stock":        product["stock"],
            "prescription_id":  None,
        })
        self._refresh_cart()

    def _choose_prescription_dialog(self, product):
        active_rxs = db.get_active_prescriptions_for_product(product["id"])

        win = ctk.CTkToplevel(self)
        win.title("Выбор рецепта")
        win.geometry("520x520")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📋 Выбор рецепта",
                     font=("Segoe UI", 18, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win, text=product["name"],
                     font=("Segoe UI", 13),
                     text_color=ACCENT).pack(padx=24, pady=(0, 16), anchor="w")

        ctk.CTkLabel(win, text="Препарат отпускается только по рецепту.\nВыберите активный рецепт пациента:",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED,
                     justify="left").pack(padx=24, anchor="w", pady=(0, 12))

        if not active_rxs:
            warn = ctk.CTkFrame(win, fg_color="#7f1d1d", corner_radius=8)
            warn.pack(fill="x", padx=24, pady=(0, 12))
            ctk.CTkLabel(warn,
                         text="⚠ Нет активных рецептов на этот препарат.\n"
                              "Зарегистрируйте рецепт через администратора.",
                         font=("Segoe UI", 12),
                         justify="left",
                         text_color="white").pack(padx=14, pady=10)

            ctk.CTkButton(win, text="Закрыть", height=40,
                          fg_color=ACCENT,
                          command=win.destroy).pack(fill="x", padx=24, pady=20)
            return

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        for r in active_rxs:
            available = r["quantity"] - r["quantity_used"]
            card = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=10)
            card.pack(fill="x", pady=4)

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=10)

            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            ctk.CTkLabel(top, text=f"№ {r['series']}-{r['number']}",
                         font=("Segoe UI", 13, "bold"),
                         text_color=ACCENT).pack(side="left")
            ctk.CTkLabel(top, text=f"   осталось: {available} из {r['quantity']} шт.",
                         font=("Segoe UI", 11),
                         text_color=SUCCESS).pack(side="left")

            ctk.CTkLabel(inner, text=f"👤 {r['patient_name']}",
                         font=("Segoe UI", 12)).pack(anchor="w", pady=(4, 0))
            ctk.CTkLabel(inner, text=f"🩺 {r['doctor_name']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")
            ctk.CTkLabel(inner, text=f"⏳ Действителен до: {r['expiry_date']}",
                         font=("Segoe UI", 10),
                         text_color=TEXT_MUTED).pack(anchor="w")

            def select(rx=r):
                self.cart.append({
                    "product_id":      product["id"],
                    "name":            product["name"],
                    "price":            product["price"],
                    "quantity":         1,
                    "max_stock":        product["stock"],
                    "prescription_id":  rx["id"],
                    "prescription_label": f"№ {rx['series']}-{rx['number']}",
                })
                self._refresh_cart()
                win.destroy()

            ctk.CTkButton(inner, text="✓ Выбрать этот рецепт",
                          height=32, font=("Segoe UI", 12, "bold"),
                          fg_color=ACCENT,
                          command=select).pack(fill="x", pady=(8, 0))

        ctk.CTkButton(win, text="Отмена", height=38,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(fill="x", padx=24, pady=(0, 16))

    def _refresh_cart(self):
        for w in self.cart_frame.winfo_children():
            w.destroy()

        currency = db.get_setting("currency", "₽")

        if not self.cart:
            ctk.CTkLabel(self.cart_frame,
                         text="Корзина пуста",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED).pack(pady=40)
            self.lbl_total.configure(text=f"0 {currency}")
            return

        for i, item in enumerate(self.cart):
            row = ctk.CTkFrame(self.cart_frame, fg_color="#0f172a",
                               corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)

            top = ctk.CTkFrame(row, fg_color="transparent")
            top.pack(fill="x", padx=10, pady=(8, 2))

            ctk.CTkLabel(top, text=item["name"],
                         font=("Segoe UI", 12, "bold"),
                         anchor="w").pack(side="left", fill="x", expand=True)

            ctk.CTkButton(top, text="✕", width=24, height=20,
                          font=("Segoe UI", 11),
                          fg_color="transparent", text_color=DANGER,
                          hover_color="#7f1d1d",
                          command=lambda idx=i: self._remove_item(idx)
                          ).pack(side="right")

            if item.get("prescription_label"):
                ctk.CTkLabel(row, text=f"📋 {item['prescription_label']}",
                             font=("Segoe UI", 10, "bold"),
                             text_color=PURPLE,
                             anchor="w").pack(fill="x", padx=10)

            bottom = ctk.CTkFrame(row, fg_color="transparent")
            bottom.pack(fill="x", padx=10, pady=(2, 8))

            qty_box = ctk.CTkFrame(bottom, fg_color="transparent")
            qty_box.pack(side="left")
            ctk.CTkButton(qty_box, text="−", width=26, height=26,
                          font=("Segoe UI", 14),
                          command=lambda idx=i: self._change_qty(idx, -1)
                          ).pack(side="left")
            ctk.CTkLabel(qty_box, text=f" {item['quantity']} ",
                         font=("Segoe UI", 13, "bold"),
                         width=30).pack(side="left")
            ctk.CTkButton(qty_box, text="+", width=26, height=26,
                          font=("Segoe UI", 14),
                          command=lambda idx=i: self._change_qty(idx, 1)
                          ).pack(side="left")

            subtotal = item["price"] * item["quantity"]
            ctk.CTkLabel(bottom, text=f"{subtotal:.0f} {currency}",
                         font=("Segoe UI", 13, "bold"),
                         text_color=ACCENT).pack(side="right")

        subtotal = sum(i["price"] * i["quantity"] for i in self.cart)
        try:
            disc = float(self.discount_var.get() or 0)
        except ValueError:
            disc = 0
        total = subtotal * (1 - disc / 100)
        self.lbl_total.configure(text=f"{total:,.0f} {currency}")

    def _change_qty(self, idx, delta):
        item = self.cart[idx]
        new_qty = item["quantity"] + delta
        if new_qty <= 0:
            del self.cart[idx]
        elif new_qty > item["max_stock"]:
            messagebox.showwarning("Внимание",
                                   f"На складе только {item['max_stock']} шт.",
                                   parent=self)
            return
        else:
            item["quantity"] = new_qty
        self._refresh_cart()

    def _remove_item(self, idx):
        del self.cart[idx]
        self._refresh_cart()

    def _clear_cart(self):
        if not self.cart:
            return
        if messagebox.askyesno("Очистить", "Очистить корзину?", parent=self):
            self.cart = []
            self.discount_var.set("0")
            self._refresh_cart()

    def _checkout(self):
        if not self.cart:
            messagebox.showinfo("Корзина пуста", "Добавьте товары перед оформлением",
                                parent=self)
            return

        try:
            disc = float(self.discount_var.get() or 0)
        except ValueError:
            disc = 0

        items = [{
            "product_id": i["product_id"],
            "quantity":   i["quantity"],
            "price":      i["price"]
        } for i in self.cart]

        try:
            sale_id = db.create_sale(self.user["id"], items, disc)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e), parent=self)
            return

        for cart_item in self.cart:
            if cart_item.get("prescription_id"):
                db.use_prescription(cart_item["prescription_id"],
                                    cart_item["quantity"], sale_id)

        self._show_receipt(sale_id)

        self.cart = []
        self.discount_var.set("0")
        self._refresh_cart()
        self._refresh_products()

    def _show_receipt(self, sale_id):
        win = ctk.CTkToplevel(self)
        win.title(f"Чек #{sale_id}")
        win.geometry("400x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        sale = next((s for s in db.list_sales(50) if s["id"] == sale_id), None)
        items = db.get_sale_items(sale_id)
        currency = db.get_setting("currency", "₽")
        pharmacy_name = db.get_setting("pharmacy_name", "Аптека")

        ctk.CTkLabel(win, text="✓", font=("Segoe UI", 56),
                     text_color=SUCCESS).pack(pady=(20, 0))
        ctk.CTkLabel(win, text="Продажа оформлена",
                     font=("Segoe UI", 18, "bold")).pack()

        receipt = ctk.CTkFrame(win, fg_color=CARD, corner_radius=12)
        receipt.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(receipt, text=pharmacy_name,
                     font=("Segoe UI", 14, "bold")).pack(pady=(16, 4))
        ctk.CTkLabel(receipt, text=f"Чек № {sale_id}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack()
        if sale:
            ctk.CTkLabel(receipt, text=sale["created_at"][:16].replace("T", " "),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(pady=(0, 12))

        ctk.CTkFrame(receipt, fg_color="#334155", height=1).pack(fill="x", padx=20)

        items_frame = ctk.CTkScrollableFrame(receipt, fg_color="transparent",
                                              height=280)
        items_frame.pack(fill="x", padx=16, pady=10)

        for it in items:
            row = ctk.CTkFrame(items_frame, fg_color="transparent")
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=it["product_name"],
                         font=("Segoe UI", 12),
                         anchor="w").pack(anchor="w")
            ctk.CTkLabel(row,
                         text=f"  {it['quantity']} × {it['price']:.0f} = {it['quantity']*it['price']:.0f} {currency}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(anchor="w")

        ctk.CTkFrame(receipt, fg_color="#334155", height=1).pack(fill="x", padx=20)

        if sale:
            total_row = ctk.CTkFrame(receipt, fg_color="transparent")
            total_row.pack(fill="x", padx=20, pady=14)
            ctk.CTkLabel(total_row, text="ИТОГО:",
                         font=("Segoe UI", 14, "bold")).pack(side="left")
            ctk.CTkLabel(total_row, text=f"{sale['total']:,.2f} {currency}",
                         font=("Segoe UI", 18, "bold"),
                         text_color=SUCCESS).pack(side="right")

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))

        def save_pdf():
            from tkinter import filedialog, messagebox
            import exports, os, subprocess, sys as _sys
            path = filedialog.asksaveasfilename(
                parent=win, defaultextension=".pdf",
                filetypes=[("PDF файл", "*.pdf")],
                initialfile=f"Чек_{sale_id}"
            )
            if not path:
                return
            try:
                exports.export_receipt_pdf(sale_id, path)
                if messagebox.askyesno("Готово", f"Сохранён: {path}\n\nОткрыть?", parent=win):
                    if _sys.platform == "win32":
                        os.startfile(path)
                    elif _sys.platform == "darwin":
                        subprocess.run(["open", path])
                    else:
                        subprocess.run(["xdg-open", path])
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        ctk.CTkButton(btns, text="📄 Сохранить PDF",
                      height=42, font=("Segoe UI", 12, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=save_pdf).pack(side="left", fill="x", expand=True, padx=(0, 6))

        ctk.CTkButton(btns, text="Закрыть",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT,
                      command=win.destroy).pack(side="right", fill="x", expand=True, padx=(6, 0))