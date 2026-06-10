import customtkinter as ctk
from tkinter import messagebox, ttk, filedialog
import database as db
import exports
import backup
import os
import subprocess
import sys

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

ACCENT = "#3b82f6"
SUCCESS = "#10b981"
DANGER = "#ef4444"
WARNING = "#f59e0b"
PURPLE = "#a855f7"
BG_DARK = "#0f172a"
CARD = "#1e293b"
BORDER = "#334155"
TEXT_MUTED = "#64748b"
SIDEBAR = "#1e293b"


class AdminWindow(ctk.CTk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title(f"Аптека — Администратор: {user['full_name']}")
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(fg_color=BG_DARK)

        self.current_tab = None
        self._build()
        self._open_dashboard()

    def _build(self):
        self.sidebar = ctk.CTkFrame(self, fg_color=SIDEBAR, width=240, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        head = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=60)
        head.pack(fill="x", pady=(10, 8))
        head.pack_propagate(False)
        ctk.CTkLabel(head, text="⚕  Аптека",
                     font=("Segoe UI", 16, "bold"),
                     text_color=ACCENT).pack(padx=18, anchor="w", pady=(4, 0))
        ctk.CTkLabel(head, text="Администратор",
                     font=("Segoe UI", 10),
                     text_color=TEXT_MUTED).pack(padx=18, anchor="w")

        ctk.CTkFrame(self.sidebar, fg_color="#334155", height=1).pack(fill="x", padx=14, pady=(0, 4))

        menu_scroll = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent",
                                              scrollbar_button_color=BORDER,
                                              scrollbar_button_hover_color=TEXT_MUTED)
        menu_scroll.pack(fill="both", expand=True, padx=0, pady=(0, 4))

        self.menu_buttons = {}
        items = [
            ("dashboard", "📊  Дашборд",         self._open_dashboard),
            ("analytics", "📈  Аналитика",       self._open_analytics),
            ("products",  "💊  Товары",          self._open_products),
            ("batches",   "🧪  Партии",          self._open_batches),
            ("prescriptions", "📝  Рецепты",     self._open_prescriptions),
            ("suppliers", "🏭  Поставщики",      self._open_suppliers),
            ("orders",    "📋  Заявки",          self._open_orders),
            ("users",     "👥  Сотрудники",      self._open_users),
            ("sales",     "💰  Продажи",         self._open_sales),
            ("returns",   "↩  Возвраты",         self._open_returns),
            ("reservations","📦  Брони",         self._open_reservations),
            ("audit",     "📋  Журнал событий",  self._open_audit),
            ("export",    "📤  Экспорт",         self._open_export),
            ("backup",    "💾  Бэкап",           self._open_backup),
            ("settings",  "⚙   Настройки",      self._open_settings),
            ("profile",   "🔐  Сменить пароль",  self._open_profile),
        ]
        for key, label, cmd in items:
            btn = ctk.CTkButton(
                menu_scroll, text=label, anchor="w",
                height=34, font=("Segoe UI", 12),
                fg_color="transparent", text_color="#cbd5e1",
                hover_color="#334155",
                command=cmd
            )
            btn.pack(fill="x", padx=6, pady=1)
            self.menu_buttons[key] = btn

        ctk.CTkFrame(self.sidebar, fg_color="#334155", height=1).pack(fill="x", padx=14, pady=(0, 4))
        ctk.CTkButton(self.sidebar, text="🚪  Выйти", anchor="w",
                      height=36, font=("Segoe UI", 12, "bold"),
                      fg_color="transparent", text_color=DANGER,
                      hover_color="#450a0a",
                      command=self._logout).pack(fill="x", padx=10, pady=(0, 10))

        self.main = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.main.pack(side="right", fill="both", expand=True)

    def _set_active(self, key):
        for k, btn in self.menu_buttons.items():
            if k == key:
                btn.configure(fg_color="#334155", text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="#cbd5e1")
        self.current_tab = key

    def _clear_main(self):
        for w in self.main.winfo_children():
            w.destroy()

    def _logout(self):
        self.destroy()
        from main import LoginApp
        LoginApp().mainloop()

    def _open_dashboard(self):
        self._set_active("dashboard")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))

        title_box = ctk.CTkFrame(head, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="Дашборд",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w")
        ctk.CTkLabel(title_box, text=f"Добро пожаловать, {self.user['full_name']}",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w")

        ctk.CTkButton(head, text="🔄 Обновить",
                      height=36, width=120,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=ACCENT, hover_color="#2563eb",
                      command=self._open_dashboard).pack(side="right", pady=(8, 0))

        # Отступ перед карточками
        ctk.CTkFrame(self.main, fg_color="transparent", height=20).pack()

        stats = db.stats_summary()
        currency = db.get_setting("currency", "₽")

        cards_frame = ctk.CTkFrame(self.main, fg_color="transparent")
        cards_frame.pack(fill="x", padx=24)

        cards = [
            (f"{stats['today_total']:,.0f} {currency}", f"Продажи сегодня · {stats['today_count']} чеков", SUCCESS),
            (f"{stats['month_total']:,.0f} {currency}", "Продажи за месяц",                ACCENT),
            (f"{stats['products']}",                    "Товаров в каталоге",              PURPLE),
            (f"{stats['users']}",                       "Сотрудников",                     "#06b6d4"),
        ]
        for i, (val, label, color) in enumerate(cards):
            self._stat_card(cards_frame, val, label, color).grid(row=0, column=i, padx=8, sticky="ew")
            cards_frame.columnconfigure(i, weight=1)

        warn_frame = ctk.CTkFrame(self.main, fg_color="transparent")
        warn_frame.pack(fill="x", padx=24, pady=(20, 0))

        if stats["expiring"] > 0:
            self._alert_card(warn_frame, "⚠", f"{stats['expiring']} товаров со сроком < 30 дней", WARNING).pack(fill="x", pady=4)
        if stats["low_stock"] > 0:
            self._alert_card(warn_frame, "📉", f"{stats['low_stock']} товаров с низким остатком", DANGER).pack(fill="x", pady=4)

        top_frame = ctk.CTkFrame(self.main, fg_color=CARD, corner_radius=12)
        top_frame.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(top_frame, text="🏆  Топ-5 продаваемых товаров",
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=(16, 12))

        if stats["top_products"]:
            for p in stats["top_products"]:
                row = ctk.CTkFrame(top_frame, fg_color="transparent")
                row.pack(fill="x", padx=20, pady=4)
                ctk.CTkLabel(row, text=p["name"],
                             font=("Segoe UI", 13)).pack(side="left", anchor="w")
                ctk.CTkLabel(row, text=f"{p['qty']} шт.",
                             font=("Segoe UI", 13, "bold"),
                             text_color=ACCENT).pack(side="right")
        else:
            ctk.CTkLabel(top_frame, text="Пока нет данных о продажах",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(padx=20, pady=20)

        # Автообновление каждые 30 секунд, пока активен раздел "dashboard"
        if hasattr(self, "_dashboard_after_id") and self._dashboard_after_id:
            try:
                self.after_cancel(self._dashboard_after_id)
            except Exception:
                pass
        self._dashboard_after_id = self.after(30000, self._auto_refresh_dashboard)

    def _auto_refresh_dashboard(self):
        if getattr(self, "current_tab", None) == "dashboard":
            self._open_dashboard()

    def _stat_card(self, parent, value, label, color):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12, height=110)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=value,
                     font=("Segoe UI", 22, "bold"),
                     text_color=color).pack(anchor="w", padx=20, pady=(20, 0))
        ctk.CTkLabel(card, text=label,
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=20)
        return card

    def _alert_card(self, parent, icon, text, color):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10, height=50)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=icon,
                     font=("Segoe UI", 16),
                     text_color=color).pack(side="left", padx=(20, 12))
        ctk.CTkLabel(card, text=text,
                     font=("Segoe UI", 13)).pack(side="left", anchor="w")
        return card

    def _open_analytics(self):
        self._set_active("analytics")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 8))
        ctk.CTkLabel(head, text="Аналитика",
                     font=("Segoe UI", 26, "bold")).pack(side="left")

        ctk.CTkLabel(self.main,
                     text="Графики продаж, категорий и популярности товаров",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 16))

        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._chart_sales_by_day(scroll)

        row = ctk.CTkFrame(scroll, fg_color="transparent")
        row.pack(fill="x", pady=(14, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)

        self._chart_by_category(row, 0)
        self._chart_by_hour(row, 1)

        self._chart_top_products(scroll)
        self._chart_by_employee(scroll)
        self._chart_stock_by_category(scroll)

    def _empty_chart_card(self, parent, title, text):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12, height=200)
        card.pack(fill="x", pady=8)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=title,
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(card, text=text,
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(pady=40)
        return card

    def _make_figure(self, dark=True):
        plt.rcParams.update({
            "font.family": "Segoe UI",
            "axes.edgecolor": "#334155",
            "axes.labelcolor": "#cbd5e1",
            "xtick.color": "#94a3b8",
            "ytick.color": "#94a3b8",
            "axes.titlecolor": "#cbd5e1",
            "axes.grid": True,
            "grid.color": "#1e293b",
            "grid.linestyle": "--",
            "grid.alpha": 0.5,
        })
        fig = Figure(figsize=(8, 3.2), dpi=100, facecolor=CARD)
        return fig

    def _chart_sales_by_day(self, parent):
        data = db.sales_by_day(30)
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(card, text="📈 Продажи за последние 30 дней",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        if not data:
            ctk.CTkLabel(card, text="Пока нет продаж",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        currency = db.get_setting("currency", "₽")
        fig = self._make_figure()
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)

        days     = [d["day"][5:] for d in data]
        totals   = [d["total"] for d in data]
        counts   = [d["cnt"] for d in data]

        ax.bar(days, totals, color=ACCENT, width=0.7, edgecolor="none")
        ax.set_ylabel(f"Выручка, {currency}", fontsize=10)
        ax.set_xlabel("Дата", fontsize=10)
        ax.tick_params(axis="x", rotation=45, labelsize=9)
        ax.tick_params(axis="y", labelsize=9)

        total_sum = sum(totals)
        total_cnt = sum(counts)
        ax.set_title(f"Всего: {total_sum:,.0f} {currency}   ·   {total_cnt} чеков",
                     loc="left", fontsize=11, pad=10)

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=14, pady=(0, 12))

    def _chart_by_category(self, parent, col):
        data = db.sales_by_category()
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.grid(row=0, column=col, sticky="ew", padx=4)

        ctk.CTkLabel(card, text="🥧 Выручка по категориям",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        if not data:
            ctk.CTkLabel(card, text="Пока нет продаж",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        fig = self._make_figure()
        fig.set_size_inches(5.5, 3.6)
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)

        colors = ["#3b82f6", "#a855f7", "#10b981", "#f59e0b",
                  "#ef4444", "#06b6d4", "#ec4899", "#8b5cf6",
                  "#14b8a6", "#f97316"]
        labels    = [d["category"] for d in data]
        revenues  = [d["revenue"] for d in data]
        total_rev = sum(revenues) or 1

        # Рисуем круг БЕЗ подписей на секторах, проценты показываем только если ≥5%
        def fmt(pct):
            return f"{pct:.0f}%" if pct >= 5 else ""

        wedges, texts, autotexts = ax.pie(
            revenues,
            labels=None,
            autopct=fmt,
            colors=colors[:len(data)],
            startangle=90, pctdistance=0.75,
            textprops={"fontsize": 9, "color": "white"},
            wedgeprops={"edgecolor": CARD, "linewidth": 2}
        )
        for at in autotexts:
            at.set_color("white")
            at.set_fontweight("bold")
            at.set_fontsize(9)

        # Отдельная легенда справа с названием категории и процентом
        legend_labels = [
            f"{name} — {rev / total_rev * 100:.0f}%"
            for name, rev in zip(labels, revenues)
        ]
        ax.legend(wedges, legend_labels,
                  loc="center left",
                  bbox_to_anchor=(1.02, 0.5),
                  frameon=False,
                  fontsize=9,
                  labelcolor="#cbd5e1")

        ax.axis("equal")
        fig.subplots_adjust(left=0.02, right=0.62, top=0.95, bottom=0.05)

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=10, pady=(0, 10))

    def _chart_by_hour(self, parent, col):
        data = db.sales_by_hour()
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.grid(row=0, column=col, sticky="ew", padx=4)

        ctk.CTkLabel(card, text="🕐 Загрузка по часам",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        if not data:
            ctk.CTkLabel(card, text="Пока нет продаж",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        hours_full = list(range(0, 24))
        counts_map = {d["hour"]: d["cnt"] for d in data}
        counts = [counts_map.get(h, 0) for h in hours_full]
        labels = [f"{h:02d}" for h in hours_full]

        fig = self._make_figure()
        fig.set_size_inches(5, 3.6)
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)
        ax.plot(labels, counts, marker="o", color=PURPLE,
                linewidth=2, markersize=6, markerfacecolor=PURPLE)
        ax.fill_between(range(len(labels)), counts, alpha=0.2, color=PURPLE)
        ax.set_ylabel("Кол-во продаж", fontsize=10)
        ax.tick_params(axis="x", rotation=45, labelsize=9)
        ax.tick_params(axis="y", labelsize=9)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=10, pady=(0, 10))

    def _chart_top_products(self, parent):
        data = db.top_products(8)
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(card, text="🏆 Топ-8 товаров по выручке",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        if not data:
            ctk.CTkLabel(card, text="Пока нет продаж",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        currency = db.get_setting("currency", "₽")
        fig = self._make_figure()
        fig.set_size_inches(10, 3.6)
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)

        names = [d["name"][:30] + ("..." if len(d["name"]) > 30 else "") for d in data]
        revenues = [d["revenue"] for d in data]

        bars = ax.barh(names, revenues, color=SUCCESS, edgecolor="none")
        ax.invert_yaxis()
        ax.set_xlabel(f"Выручка, {currency}", fontsize=10)
        ax.tick_params(axis="both", labelsize=9)

        for bar, rev in zip(bars, revenues):
            ax.text(bar.get_width(), bar.get_y() + bar.get_height()/2,
                    f"  {rev:,.0f}",
                    va="center", fontsize=9, color="#cbd5e1")

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=14, pady=(0, 12))

    def _chart_by_employee(self, parent):
        data = db.sales_by_employee()
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(card, text="👥 Продажи по сотрудникам",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        active = [d for d in data if d["sales_count"] > 0]
        if not active:
            ctk.CTkLabel(card, text="Пока нет продаж",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        currency = db.get_setting("currency", "₽")
        fig = self._make_figure()
        fig.set_size_inches(10, max(2.5, len(active) * 0.7))
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)

        names = [d["full_name"] for d in active]
        revs  = [d["revenue"] for d in active]
        cnts  = [d["sales_count"] for d in active]

        bars = ax.barh(names, revs, color=ACCENT, edgecolor="none", height=0.6)
        ax.invert_yaxis()
        ax.set_xlabel(f"Выручка, {currency}", fontsize=10)
        ax.tick_params(axis="both", labelsize=10)

        for bar, rev, cnt in zip(bars, revs, cnts):
            ax.text(bar.get_width(), bar.get_y() + bar.get_height()/2,
                    f"  {rev:,.0f} {currency}  ·  {cnt} чеков",
                    va="center", fontsize=9, color="#cbd5e1")

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=14, pady=(0, 12))

    def _chart_stock_by_category(self, parent):
        data = db.stock_by_category()
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(card, text="📦 Складские остатки по категориям",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        if not data:
            ctk.CTkLabel(card, text="Нет товаров",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=30)
            return

        currency = db.get_setting("currency", "₽")
        total_value = sum(d["value"] for d in data)
        ctk.CTkLabel(card,
                     text=f"💰 Общая стоимость остатков: {total_value:,.0f} {currency}",
                     font=("Segoe UI", 12),
                     text_color=SUCCESS).pack(anchor="w", padx=20, pady=(0, 4))

        fig = self._make_figure()
        fig.set_size_inches(10, 3.6)
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)

        cats = [d["category"] for d in data]
        vals = [d["value"] for d in data]

        bars = ax.bar(cats, vals, color=WARNING, edgecolor="none", width=0.6)
        ax.set_ylabel(f"Стоимость, {currency}", fontsize=10)
        ax.tick_params(axis="x", rotation=20, labelsize=9)
        ax.tick_params(axis="y", labelsize=9)

        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                    f"\n{val:,.0f}",
                    ha="center", va="bottom", fontsize=8, color="#cbd5e1")

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=14, pady=(0, 12))

    def _open_products(self):
        self._set_active("products")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 16))

        ctk.CTkLabel(head, text="Каталог товаров",
                     font=("Segoe UI", 26, "bold")).pack(side="left")

        ctk.CTkButton(head, text="＋  Добавить товар",
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, height=38,
                      command=lambda: self._product_form(None)).pack(side="right")

        search_frame = ctk.CTkFrame(self.main, fg_color="transparent")
        search_frame.pack(fill="x", padx=30, pady=(0, 16))
        self.search_var = ctk.StringVar()
        e = ctk.CTkEntry(search_frame, textvariable=self.search_var,
                         placeholder_text="🔍  Поиск по названию, действующему веществу или штрих-коду...",
                         height=40, font=("Segoe UI", 13))
        e.pack(fill="x")
        self.search_var.trace_add("write", lambda *_: self._refresh_products())

        self.prod_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.prod_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_products()

    def _refresh_products(self):
        for w in self.prod_frame.winfo_children():
            w.destroy()

        products = db.list_products(self.search_var.get() if hasattr(self, "search_var") else "")
        currency = db.get_setting("currency", "₽")

        hdr = ctk.CTkFrame(self.prod_frame, fg_color="transparent", height=32)
        hdr.pack(fill="x", padx=4)
        hdr.pack_propagate(False)

        ctk.CTkLabel(hdr, text="Название", font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w").pack(side="left", padx=(16, 8), fill="x", expand=True)
        ctk.CTkLabel(hdr, text="Действующее в-во", font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w", width=200).pack(side="left", padx=8)
        ctk.CTkLabel(hdr, text="Цена", font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w", width=90).pack(side="left", padx=8)
        ctk.CTkLabel(hdr, text="Остаток", font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w", width=70).pack(side="left", padx=8)
        ctk.CTkLabel(hdr, text="Срок", font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w", width=110).pack(side="left", padx=8)
        ctk.CTkLabel(hdr, text="", width=120).pack(side="right", padx=12)

        for p in products:
            self._product_row(p, currency)

    def _product_row(self, p, currency):
        row = ctk.CTkFrame(self.prod_frame, fg_color=CARD, corner_radius=8, height=58)
        row.pack(fill="x", pady=3, padx=4)
        row.pack_propagate(False)

        btns = ctk.CTkFrame(row, fg_color="transparent", width=120)
        btns.pack(side="right", padx=12)
        btns.pack_propagate(False)
        ctk.CTkButton(btns, text="✎", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#334155",
                      command=lambda pid=p["id"]: self._product_form(pid)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="🔍", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#1e3a8a",
                      text_color=ACCENT,
                      command=lambda pid=p["id"]: self._show_analogs(pid)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="✕", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#7f1d1d",
                      text_color=DANGER,
                      command=lambda pid=p["id"], n=p["name"]: self._delete_product(pid, n)).pack(side="left", padx=2)

        ctk.CTkLabel(row, text=p.get("expiry_date") or "—",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED, anchor="w", width=110).pack(side="right", padx=8)

        stock_color = SUCCESS if p["stock"] > 5 else (WARNING if p["stock"] > 0 else DANGER)
        ctk.CTkLabel(row, text=str(p["stock"]),
                     font=("Segoe UI", 13, "bold"),
                     text_color=stock_color, anchor="w", width=70).pack(side="right", padx=8)

        ctk.CTkLabel(row, text=f"{p['price']:.0f} {currency}",
                     font=("Segoe UI", 13, "bold"),
                     anchor="w", width=90).pack(side="right", padx=8)

        ctk.CTkLabel(row, text=p.get("substance") or "—",
                     font=("Segoe UI", 12), width=200,
                     anchor="w", text_color="#94a3b8").pack(side="right", padx=8)

        col1 = ctk.CTkFrame(row, fg_color="transparent")
        col1.pack(side="left", expand=True, fill="both", padx=(16, 8))
        title = ctk.CTkFrame(col1, fg_color="transparent")
        title.pack(anchor="w", pady=(8, 0))
        ctk.CTkLabel(title, text=p["name"], font=("Segoe UI", 13, "bold")).pack(side="left")
        if p["prescription"]:
            ctk.CTkLabel(title, text=" Rx",
                         font=("Segoe UI", 10, "bold"),
                         text_color=DANGER).pack(side="left", padx=(6, 0))
        ctk.CTkLabel(col1, text=p.get("manufacturer") or "",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

    def _product_form(self, product_id):
        win = ctk.CTkToplevel(self)
        win.title("Товар" if product_id else "Новый товар")
        win.geometry("520x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        existing = db.get_product(product_id) if product_id else {}

        ctk.CTkLabel(win, text="Изменить товар" if product_id else "Новый товар",
                     font=("Segoe UI", 20, "bold")).pack(pady=(20, 16), padx=24, anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24)

        entries = {}
        fields = [
            ("name",         "Название*",            "entry"),
            ("substance",    "Действующее вещество", "entry"),
            ("manufacturer", "Производитель",        "entry"),
            ("category",     "Категория",            "entry"),
            ("price",        "Цена* (₽)",            "entry"),
            ("stock",        "Остаток",              "entry"),
            ("barcode",      "Штрих-код",            "entry"),
            ("expiry_date",  "Срок годности (ГГГГ-ММ-ДД)", "entry"),
            ("description",  "Описание",             "text"),
        ]

        for key, label, kind in fields:
            ctk.CTkLabel(scroll, text=label, anchor="w",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(fill="x", pady=(6, 2))
            if kind == "text":
                e = ctk.CTkTextbox(scroll, height=70,
                                   font=("Segoe UI", 12))
                e.pack(fill="x")
                if existing.get(key):
                    e.insert("1.0", str(existing[key]))
            else:
                e = ctk.CTkEntry(scroll, height=36,
                                 font=("Segoe UI", 13))
                e.pack(fill="x")
                if existing.get(key) is not None:
                    e.insert(0, str(existing[key]))
            entries[key] = (e, kind)

        chk_var = ctk.BooleanVar(value=bool(existing.get("prescription")))
        ctk.CTkCheckBox(scroll, text="Рецептурный препарат (Rx)",
                        variable=chk_var,
                        font=("Segoe UI", 12)).pack(anchor="w", pady=12)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=20)

        def save():
            data = {}
            for key, (widget, kind) in entries.items():
                if kind == "text":
                    val = widget.get("1.0", "end-1c").strip()
                else:
                    val = widget.get().strip()
                data[key] = val if val else None

            if not data["name"]:
                messagebox.showerror("Ошибка", "Название обязательно", parent=win)
                return

            try:
                data["price"] = float(data["price"] or 0)
                data["stock"] = int(data["stock"] or 0)
            except ValueError:
                messagebox.showerror("Ошибка", "Цена и остаток должны быть числами", parent=win)
                return

            data["prescription"] = chk_var.get()

            try:
                if product_id:
                    db.update_product(product_id, data)
                else:
                    db.add_product(data)
                win.destroy()
                self._refresh_products()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        ctk.CTkButton(btns, text="Сохранить", height=38,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=38,
                      fg_color="transparent",
                      border_width=1, border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _delete_product(self, pid, name):
        if messagebox.askyesno("Удалить", f"Удалить «{name}»?"):
            db.delete_product(pid)
            self._refresh_products()

    def _show_analogs(self, product_id):
        result = db.find_analogs(product_id)
        original = result["original"]
        analogs = result["analogs"]

        win = ctk.CTkToplevel(self)
        win.title("Поиск аналогов")
        win.geometry("640x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🔍 Поиск аналогов",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win,
                     text="Препараты с тем же действующим веществом",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 16), anchor="w")

        currency = db.get_setting("currency", "₽")

        orig_card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        orig_card.pack(fill="x", padx=24, pady=(0, 14))
        inner = ctk.CTkFrame(orig_card, fg_color="transparent")
        inner.pack(padx=18, pady=14, fill="x")

        ctk.CTkLabel(inner, text="Оригинал:",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        ctk.CTkLabel(inner, text=original["name"],
                     font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(2, 6))

        details = []
        if original.get("substance"):
            details.append(f"Действующее: {original['substance']}")
        if original.get("manufacturer"):
            details.append(f"Производитель: {original['manufacturer']}")
        details.append(f"Цена: {original['price']:.0f} {currency}")
        details.append(f"Остаток: {original['stock']} шт.")

        for d in details:
            ctk.CTkLabel(inner, text=d,
                         font=("Segoe UI", 11),
                         text_color="#cbd5e1",
                         anchor="w").pack(anchor="w")

        if not original.get("substance") or not original["substance"].strip():
            warn = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
            warn.pack(fill="x", padx=24, pady=(0, 14))
            ctk.CTkLabel(warn,
                         text="⚠  Для этого товара не указано действующее вещество.\n"
                              "Добавьте его в карточке товара, чтобы находить аналоги.",
                         font=("Segoe UI", 12),
                         text_color=WARNING,
                         justify="left").pack(padx=18, pady=14)
            ctk.CTkButton(win, text="Закрыть", height=42,
                          fg_color="transparent", border_width=1,
                          border_color="#475569",
                          command=win.destroy).pack(side="right", padx=24, pady=20)
            return

        if not analogs:
            empty = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
            empty.pack(fill="x", padx=24, pady=(0, 14))
            ctk.CTkLabel(empty,
                         text="В каталоге нет других препаратов\n"
                              f"с действующим веществом «{original['substance']}».",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED,
                         justify="center").pack(padx=18, pady=24)
            ctk.CTkButton(win, text="Закрыть", height=42,
                          fg_color="transparent", border_width=1,
                          border_color="#475569",
                          command=win.destroy).pack(side="right", padx=24, pady=20)
            return

        cheaper = [a for a in analogs if a["price_diff"] < 0]
        same = [a for a in analogs if a["price_diff"] == 0]
        more_expensive = [a for a in analogs if a["price_diff"] > 0]

        info_text = f"Найдено: {len(analogs)} аналог"
        if len(analogs) > 1:
            info_text += "а" if 2 <= len(analogs) <= 4 else "ов"
        if cheaper:
            info_text += f"   ·   💚 дешевле: {len(cheaper)}"
        if more_expensive:
            info_text += f"   ·   💰 дороже: {len(more_expensive)}"

        ctk.CTkLabel(win, text=info_text,
                     font=("Segoe UI", 12, "bold"),
                     text_color="#cbd5e1").pack(anchor="w", padx=24, pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        for a in analogs:
            self._analog_row(scroll, a, currency)

        ctk.CTkButton(win, text="Закрыть", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right", padx=24, pady=(0, 20))

    def _analog_row(self, parent, a, currency):
        row = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=8)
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
        mid.pack(fill="x", padx=14, pady=(0, 4))

        info_parts = []
        if a.get("manufacturer"):
            info_parts.append(f"🏭 {a['manufacturer']}")
        info_parts.append(f"💰 {a['price']:.0f} {currency}")

        stock_color = SUCCESS if a["stock"] > 5 else (WARNING if a["stock"] > 0 else DANGER)
        info_parts.append(f"📦 {a['stock']} шт.")

        ctk.CTkLabel(mid, text="   ·   ".join(info_parts),
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(side="left")

        if a["price_diff"] != 0:
            sign = "+" if a["price_diff"] > 0 else ""
            ctk.CTkLabel(mid, text=f"{sign}{a['price_diff']:.0f} {currency}",
                         font=("Segoe UI", 11),
                         text_color=badge_color).pack(side="right")

        if a.get("stock", 0) > 0:
            ctk.CTkFrame(row, fg_color="transparent", height=6).pack()
        else:
            ctk.CTkLabel(row, text="⚠ Нет в наличии",
                         font=("Segoe UI", 10),
                         text_color=DANGER).pack(anchor="w", padx=14, pady=(0, 8))

    def _open_suppliers(self):
        self._set_active("suppliers")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Поставщики",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="＋  Новый поставщик",
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, height=38,
                      command=lambda: self._supplier_form(None)).pack(side="right")

        stats = db.supplier_stats()
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(12, 8))
        for i, (val, label, color) in enumerate([
            (stats["total"],  "Всего поставщиков", ACCENT),
            (stats["active"], "Активных",          SUCCESS),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=6, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=str(val), font=("Segoe UI", 22, "bold"),
                         text_color=color).pack(anchor="w", padx=20, pady=(14, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=20)

        self.sup_search = ctk.StringVar()
        e = ctk.CTkEntry(self.main, textvariable=self.sup_search,
                         placeholder_text="🔍  Поиск по названию, ИНН, контактному лицу или телефону...",
                         height=40, font=("Segoe UI", 13))
        e.pack(fill="x", padx=30, pady=(16, 12))
        self.sup_search.trace_add("write", lambda *_: self._refresh_suppliers())

        self.sup_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.sup_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_suppliers()

    def _refresh_suppliers(self):
        for w in self.sup_frame.winfo_children():
            w.destroy()

        suppliers = db.list_suppliers(search=self.sup_search.get())
        if not suppliers:
            ctk.CTkLabel(self.sup_frame, text="Поставщиков пока нет",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        for s in suppliers:
            self._supplier_row(s)

    def _supplier_row(self, s):
        row = ctk.CTkFrame(self.sup_frame, fg_color=CARD, corner_radius=10, height=88)
        row.pack(fill="x", pady=4)
        row.pack_propagate(False)

        status_color = SUCCESS if s["is_active"] else TEXT_MUTED
        bar = ctk.CTkFrame(row, fg_color=status_color, width=4, corner_radius=0)
        bar.pack(side="left", fill="y")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", expand=True, fill="both", padx=18, pady=10)

        top = ctk.CTkFrame(info, fg_color="transparent")
        top.pack(anchor="w", fill="x")
        ctk.CTkLabel(top, text=f"🏭 {s['name']}",
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        if not s["is_active"]:
            ctk.CTkLabel(top, text="  · НЕАКТИВЕН",
                         font=("Segoe UI", 10, "bold"),
                         text_color=DANGER).pack(side="left")

        contact = s.get("contact_person") or "—"
        phone   = s.get("phone") or "—"
        ctk.CTkLabel(info, text=f"👤 {contact}   📞 {phone}",
                     font=("Segoe UI", 12),
                     text_color="#cbd5e1",
                     anchor="w").pack(anchor="w", pady=(2, 0))

        bottom_text = []
        if s.get("email"): bottom_text.append(f"✉ {s['email']}")
        if s.get("inn"):   bottom_text.append(f"ИНН {s['inn']}")
        if bottom_text:
            ctk.CTkLabel(info, text="   ·   ".join(bottom_text),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(anchor="w")

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(side="right", padx=12)
        ctk.CTkButton(btns, text="📋 Заявка", width=100, height=32,
                      font=("Segoe UI", 11, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda sid=s["id"]: self._order_create_dialog(sid)
                      ).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="✎", width=32, height=32,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#334155",
                      command=lambda sid=s["id"]: self._supplier_form(sid)
                      ).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="✕", width=32, height=32,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#7f1d1d",
                      text_color=DANGER,
                      command=lambda sid=s["id"], n=s["name"]: self._delete_supplier(sid, n)
                      ).pack(side="left", padx=2)

    def _supplier_form(self, supplier_id):
        win = ctk.CTkToplevel(self)
        win.title("Поставщик" if supplier_id else "Новый поставщик")
        win.geometry("520x640")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        existing = db.get_supplier(supplier_id) if supplier_id else {}

        ctk.CTkLabel(win, text="🏭 Поставщик" if supplier_id else "🏭 Новый поставщик",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 16), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24)

        entries = {}
        fields = [
            ("name",           "Название организации*"),
            ("contact_person", "Контактное лицо"),
            ("phone",          "Телефон"),
            ("email",          "Email"),
            ("inn",            "ИНН"),
            ("address",        "Адрес"),
        ]
        for key, label in fields:
            ctk.CTkLabel(scroll, text=label,
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", pady=(6, 2))
            e = ctk.CTkEntry(scroll, height=36, font=("Segoe UI", 13))
            e.pack(fill="x")
            if existing.get(key):
                e.insert(0, str(existing[key]))
            entries[key] = e

        ctk.CTkLabel(scroll, text="Примечания",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", pady=(6, 2))
        e_notes = ctk.CTkTextbox(scroll, height=80, font=("Segoe UI", 12))
        e_notes.pack(fill="x", pady=(0, 12))
        if existing.get("notes"):
            e_notes.insert("1.0", str(existing["notes"]))
        entries["notes"] = e_notes

        active_var = ctk.BooleanVar(value=bool(existing.get("is_active", True)))
        ctk.CTkCheckBox(scroll, text="Активный поставщик",
                        variable=active_var,
                        font=("Segoe UI", 12)).pack(anchor="w", pady=8)

        def save():
            data = {}
            for k, w in entries.items():
                if k == "notes":
                    data[k] = w.get("1.0", "end-1c").strip() or None
                else:
                    data[k] = w.get().strip() or None
            data["is_active"] = active_var.get()

            if not data.get("name"):
                messagebox.showerror("Ошибка", "Название обязательно", parent=win)
                return

            try:
                if supplier_id:
                    db.update_supplier(supplier_id, data)
                else:
                    db.add_supplier(data)
                win.destroy()
                self._refresh_suppliers()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=20)
        ctk.CTkButton(btns, text="Сохранить", height=40,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=40,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _delete_supplier(self, sid, name):
        if messagebox.askyesno("Удалить",
                               f"Удалить поставщика «{name}»?\n"
                               "Внимание: связанные заявки также могут быть удалены."):
            try:
                db.delete_supplier(sid)
                self._refresh_suppliers()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def _open_orders(self):
        self._set_active("orders")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Заявки поставщикам",
                     font=("Segoe UI", 26, "bold")).pack(side="left")

        btns = ctk.CTkFrame(head, fg_color="transparent")
        btns.pack(side="right")
        ctk.CTkButton(btns, text="🤖  Автозаявка",
                      font=("Segoe UI", 13, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=PURPLE, text_color=PURPLE,
                      hover_color="#1e1b4b",
                      height=38,
                      command=self._auto_order_dialog).pack(side="left", padx=4)
        ctk.CTkButton(btns, text="＋  Новая заявка",
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, height=38,
                      command=lambda: self._order_create_dialog(None)).pack(side="left", padx=4)

        stats = db.orders_stats()
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(12, 8))
        labels = [
            (stats["draft"],    "Черновики",     TEXT_MUTED),
            (stats["sent"],     "Отправлены",    ACCENT),
            (stats["partial"],  "Частично",      WARNING),
            (stats["received"], "Принято",       SUCCESS),
        ]
        for i, (val, label, color) in enumerate(labels):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=6, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=str(val), font=("Segoe UI", 22, "bold"),
                         text_color=color).pack(anchor="w", padx=20, pady=(14, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=20)

        filters = ctk.CTkFrame(self.main, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(14, 8))
        self.order_filter = ctk.StringVar(value="all")
        for val, lbl in [("all", "Все"), ("draft", "Черновики"),
                         ("sent", "Отправлены"), ("partial", "Частично"),
                         ("received", "Принято")]:
            ctk.CTkRadioButton(filters, text=lbl, variable=self.order_filter,
                               value=val, font=("Segoe UI", 12),
                               command=self._refresh_orders).pack(side="left", padx=(0, 14))

        self.orders_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.orders_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_orders()

    def _refresh_orders(self):
        for w in self.orders_frame.winfo_children():
            w.destroy()

        orders = db.list_purchase_orders(status_filter=self.order_filter.get())
        if not orders:
            ctk.CTkLabel(self.orders_frame, text="Заявок пока нет",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        currency = db.get_setting("currency", "₽")
        for o in orders:
            self._order_row(o, currency)

    def _order_row(self, o, currency):
        row = ctk.CTkFrame(self.orders_frame, fg_color=CARD, corner_radius=10, height=96)
        row.pack(fill="x", pady=4)
        row.pack_propagate(False)

        status_colors = {
            "draft": TEXT_MUTED, "sent": ACCENT, "partial": WARNING,
            "received": SUCCESS, "cancelled": DANGER
        }
        status_labels = {
            "draft": "ЧЕРНОВИК", "sent": "ОТПРАВЛЕНА",
            "partial": "ЧАСТИЧНО", "received": "ПРИНЯТО", "cancelled": "ОТМЕНЕНА"
        }
        color = status_colors.get(o["status"], TEXT_MUTED)
        status_text = status_labels.get(o["status"], o["status"].upper())

        bar = ctk.CTkFrame(row, fg_color=color, width=4, corner_radius=0)
        bar.pack(side="left", fill="y")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", expand=True, fill="both", padx=18, pady=10)

        top = ctk.CTkFrame(info, fg_color="transparent")
        top.pack(anchor="w", fill="x")
        ctk.CTkLabel(top, text=f"📋 Заявка №{o['id']}",
                     font=("Segoe UI", 14, "bold"),
                     text_color=ACCENT).pack(side="left")
        ctk.CTkLabel(top, text=f"  ·  {status_text}",
                     font=("Segoe UI", 11, "bold"),
                     text_color=color).pack(side="left")

        ctk.CTkLabel(info, text=f"🏭 {o['supplier_name']}",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(2, 0))

        dt = o["created_at"][:16].replace("T", " ")
        ctk.CTkLabel(info, text=f"📅 {dt}   ·   Оформил: {o['user_name']}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

        right_panel = ctk.CTkFrame(row, fg_color="transparent")
        right_panel.pack(side="right", padx=14)

        ctk.CTkLabel(right_panel, text=f"{o['total']:,.0f} {currency}",
                     font=("Segoe UI", 16, "bold"),
                     text_color=ACCENT).pack(anchor="e", pady=(4, 8))

        btns = ctk.CTkFrame(right_panel, fg_color="transparent")
        btns.pack()

        ctk.CTkButton(btns, text="👁 Открыть", height=30, width=110,
                      font=("Segoe UI", 11, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda oid=o["id"]: self._order_view(oid)
                      ).pack(side="left", padx=2)

        if o["status"] not in ("received", "partial"):
            ctk.CTkButton(btns, text="🗑", width=32, height=30,
                          font=("Segoe UI", 12),
                          fg_color="transparent", hover_color="#7f1d1d",
                          text_color=DANGER,
                          command=lambda oid=o["id"]: self._order_delete(oid)
                          ).pack(side="left", padx=2)

    def _order_delete(self, order_id):
        if not messagebox.askyesno("Удалить",
                                   f"Удалить заявку № {order_id}?"):
            return
        try:
            db.delete_purchase_order(order_id)
            self._refresh_orders()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _order_view(self, order_id):
        order = db.get_purchase_order(order_id)
        if not order:
            return

        currency = db.get_setting("currency", "₽")
        win = ctk.CTkToplevel(self)
        win.title(f"Заявка № {order_id}")
        win.geometry("780x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        head = ctk.CTkFrame(win, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(head, text=f"📋 Заявка № {order_id}",
                     font=("Segoe UI", 20, "bold")).pack(side="left")

        status_colors = {
            "draft": TEXT_MUTED, "sent": ACCENT, "partial": WARNING,
            "received": SUCCESS, "cancelled": DANGER
        }
        status_labels = {
            "draft": "ЧЕРНОВИК", "sent": "ОТПРАВЛЕНА",
            "partial": "ЧАСТИЧНО", "received": "ПРИНЯТО", "cancelled": "ОТМЕНЕНА"
        }
        color = status_colors.get(order["status"], TEXT_MUTED)
        ctk.CTkLabel(head, text=status_labels.get(order["status"], order["status"]),
                     font=("Segoe UI", 12, "bold"),
                     text_color=color).pack(side="right")

        info_card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        info_card.pack(fill="x", padx=24, pady=(0, 12))
        inner = ctk.CTkFrame(info_card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(inner, text=f"🏭 {order['supplier_name']}",
                     font=("Segoe UI", 14, "bold"),
                     anchor="w").pack(fill="x")

        contact_parts = []
        if order.get("contact_person"): contact_parts.append(f"👤 {order['contact_person']}")
        if order.get("phone"):          contact_parts.append(f"📞 {order['phone']}")
        if order.get("email"):          contact_parts.append(f"✉ {order['email']}")
        if contact_parts:
            ctk.CTkLabel(inner, text="   ·   ".join(contact_parts),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", pady=(4, 0))

        dt = order["created_at"][:19].replace("T", " ")
        ctk.CTkLabel(inner, text=f"📅 Создана: {dt}  ·  Оформил: {order['user_name']}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x")

        if order.get("sent_at"):
            ctk.CTkLabel(inner, text=f"📤 Отправлена: {order['sent_at'][:19].replace('T', ' ')}",
                         font=("Segoe UI", 11),
                         text_color=ACCENT,
                         anchor="w").pack(fill="x")
        if order.get("received_at"):
            ctk.CTkLabel(inner, text=f"✓ Принята: {order['received_at'][:19].replace('T', ' ')}",
                         font=("Segoe UI", 11),
                         text_color=SUCCESS,
                         anchor="w").pack(fill="x")

        if order.get("notes"):
            ctk.CTkLabel(inner, text=f"📝 {order['notes']}",
                         font=("Segoe UI", 11),
                         text_color="#cbd5e1",
                         anchor="w",
                         wraplength=700).pack(fill="x", pady=(4, 0))

        ctk.CTkLabel(win, text="Позиции заявки",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=24, pady=(8, 4))

        items_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=260)
        items_frame.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        qty_vars = {}
        is_receivable = order["status"] in ("sent", "partial")

        for it in order["items"]:
            card = ctk.CTkFrame(items_frame, fg_color=CARD, corner_radius=8)
            card.pack(fill="x", pady=3)

            row_inner = ctk.CTkFrame(card, fg_color="transparent")
            row_inner.pack(fill="x", padx=12, pady=10)

            left = ctk.CTkFrame(row_inner, fg_color="transparent")
            left.pack(side="left", expand=True, fill="x")
            ctk.CTkLabel(left, text=it["product_name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(fill="x")
            ctk.CTkLabel(left,
                         text=f"Заказано: {it['quantity']} шт.   ·   Принято: {it['received_qty']}   ·   "
                              f"Цена: {it['price']:.0f} {currency}   ·   Текущий остаток: {it['current_stock']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x")

            if is_receivable:
                ctrl = ctk.CTkFrame(row_inner, fg_color="transparent")
                ctrl.pack(side="right")
                qty_var = ctk.StringVar(value=str(it["received_qty"]))
                qty_vars[it["id"]] = (qty_var, it["quantity"])

                def make_h(var, max_v, delta):
                    def h():
                        try: v = int(var.get() or 0)
                        except: v = 0
                        v = max(0, min(max_v, v + delta))
                        var.set(str(v))
                    return h

                ctk.CTkButton(ctrl, text="−", width=28, height=28,
                              font=("Segoe UI", 14),
                              command=make_h(qty_var, it["quantity"], -1)
                              ).pack(side="left")
                ctk.CTkEntry(ctrl, textvariable=qty_var, width=54,
                             height=28, justify="center").pack(side="left", padx=2)
                ctk.CTkButton(ctrl, text="+", width=28, height=28,
                              font=("Segoe UI", 14),
                              command=make_h(qty_var, it["quantity"], 1)
                              ).pack(side="left")

        total_row = ctk.CTkFrame(win, fg_color=CARD, corner_radius=8)
        total_row.pack(fill="x", padx=24, pady=(0, 12))
        ctk.CTkLabel(total_row, text=f"ИТОГО:  {order['total']:,.2f} {currency}",
                     font=("Segoe UI", 14, "bold"),
                     text_color=SUCCESS).pack(padx=16, pady=10, anchor="e")

        action_btns = ctk.CTkFrame(win, fg_color="transparent")
        action_btns.pack(fill="x", padx=24, pady=(0, 20))

        if order["status"] == "draft":
            def send():
                if messagebox.askyesno("Отправить",
                                       f"Отправить заявку поставщику «{order['supplier_name']}»?",
                                       parent=win):
                    db.update_purchase_order_status(order_id, "sent")
                    win.destroy()
                    self._refresh_orders()
            ctk.CTkButton(action_btns, text="📤 Отправить поставщику",
                          height=40, font=("Segoe UI", 12, "bold"),
                          fg_color=ACCENT,
                          command=send).pack(side="left", padx=(0, 6), fill="x", expand=True)

        if is_receivable and qty_vars:
            def receive():
                received_items = []
                for item_id, (var, _) in qty_vars.items():
                    try:
                        qty = int(var.get() or 0)
                    except ValueError:
                        qty = 0
                    received_items.append({"item_id": item_id, "received_qty": qty})

                try:
                    db.receive_purchase_order(order_id, received_items, self.user["id"])
                    messagebox.showinfo("Готово",
                                        "Приёмка оформлена.\nОстатки товаров обновлены.",
                                        parent=win)
                    win.destroy()
                    self._refresh_orders()
                except Exception as e:
                    messagebox.showerror("Ошибка", str(e), parent=win)

            ctk.CTkButton(action_btns, text="✓ Сохранить приёмку",
                          height=40, font=("Segoe UI", 12, "bold"),
                          fg_color=SUCCESS, hover_color="#059669",
                          command=receive).pack(side="left", padx=(0, 6), fill="x", expand=True)

        ctk.CTkButton(action_btns, text="Закрыть", height=40,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _order_create_dialog(self, preselected_supplier_id=None, preselected_products=None):
        suppliers = db.list_suppliers(active_only=True)
        if not suppliers:
            messagebox.showinfo("Нет поставщиков",
                                "Сначала добавьте хотя бы одного поставщика в разделе «🏭 Поставщики».")
            return

        products = db.list_products()
        if not products:
            messagebox.showerror("Ошибка", "В каталоге нет товаров")
            return

        win = ctk.CTkToplevel(self)
        win.title("Новая заявка")
        win.geometry("780x720")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📋 Новая заявка поставщику",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 12), anchor="w")

        currency = db.get_setting("currency", "₽")

        top = ctk.CTkFrame(win, fg_color="transparent")
        top.pack(fill="x", padx=24, pady=(0, 8))
        ctk.CTkLabel(top, text="Поставщик:",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left", padx=(0, 8))

        supplier_names = [s["name"] for s in suppliers]
        supplier_var = ctk.StringVar()
        if preselected_supplier_id:
            for s in suppliers:
                if s["id"] == preselected_supplier_id:
                    supplier_var.set(s["name"])
                    break
        if not supplier_var.get():
            supplier_var.set(supplier_names[0])

        ctk.CTkOptionMenu(top, variable=supplier_var, values=supplier_names,
                          fg_color=CARD, button_color=ACCENT,
                          height=36, width=380,
                          font=("Segoe UI", 12),
                          dropdown_font=("Segoe UI", 12)).pack(side="left")

        ctk.CTkLabel(win, text="Добавьте товары в заявку",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(10, 4))

        add_row = ctk.CTkFrame(win, fg_color=CARD, corner_radius=8)
        add_row.pack(fill="x", padx=24, pady=(0, 8))
        add_inner = ctk.CTkFrame(add_row, fg_color="transparent")
        add_inner.pack(fill="x", padx=12, pady=10)

        product_names = [f"{p['name']}  ·  ост. {p['stock']}" for p in products]
        prod_var = ctk.StringVar(value=product_names[0])

        ctk.CTkOptionMenu(add_inner, variable=prod_var, values=product_names,
                          fg_color="#0f172a", button_color=ACCENT,
                          height=34, width=380,
                          font=("Segoe UI", 12),
                          dropdown_font=("Segoe UI", 11)).pack(side="left", padx=(0, 8))

        qty_var = ctk.StringVar(value="10")
        ctk.CTkLabel(add_inner, text="Кол-во:",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(side="left", padx=(8, 4))
        ctk.CTkEntry(add_inner, textvariable=qty_var, width=70,
                     height=34, justify="center").pack(side="left")

        price_var = ctk.StringVar(value="")
        ctk.CTkLabel(add_inner, text="Цена закупки:",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(side="left", padx=(8, 4))
        ctk.CTkEntry(add_inner, textvariable=price_var, width=80,
                     height=34, justify="center",
                     placeholder_text="авто").pack(side="left")

        items_list = []
        items_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=250)
        items_frame.pack(fill="both", expand=True, padx=24, pady=(8, 8))

        lbl_total = ctk.CTkLabel(win, text=f"ИТОГО:  0 {currency}",
                                  font=("Segoe UI", 15, "bold"),
                                  text_color=SUCCESS)
        lbl_total.pack(anchor="e", padx=30, pady=(0, 8))

        def refresh_items():
            for w in items_frame.winfo_children():
                w.destroy()

            if not items_list:
                ctk.CTkLabel(items_frame, text="Добавьте товары в заявку выше",
                             font=("Segoe UI", 12),
                             text_color=TEXT_MUTED).pack(pady=20)
                lbl_total.configure(text=f"ИТОГО:  0 {currency}")
                return

            total = 0
            for idx, it in enumerate(items_list):
                line = ctk.CTkFrame(items_frame, fg_color="#0f172a", corner_radius=8)
                line.pack(fill="x", pady=2)

                row = ctk.CTkFrame(line, fg_color="transparent")
                row.pack(fill="x", padx=12, pady=8)

                left = ctk.CTkFrame(row, fg_color="transparent")
                left.pack(side="left", expand=True, fill="x")
                ctk.CTkLabel(left, text=it["name"],
                             font=("Segoe UI", 12, "bold"),
                             anchor="w").pack(fill="x")
                subtotal = it["quantity"] * it["price"]
                ctk.CTkLabel(left,
                             text=f"{it['quantity']} шт. × {it['price']:.0f} = {subtotal:.0f} {currency}",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED,
                             anchor="w").pack(fill="x")
                total += subtotal

                ctk.CTkButton(row, text="✕", width=28, height=28,
                              font=("Segoe UI", 12),
                              fg_color="transparent", hover_color="#7f1d1d",
                              text_color=DANGER,
                              command=lambda i=idx: (items_list.pop(i), refresh_items())
                              ).pack(side="right")

            lbl_total.configure(text=f"ИТОГО:  {total:,.2f} {currency}")

        def add_item():
            choice = prod_var.get()
            selected_product = None
            for i, name in enumerate(product_names):
                if name == choice:
                    selected_product = products[i]
                    break
            if not selected_product:
                return

            try:
                qty = int(qty_var.get() or 0)
                if qty < 1:
                    messagebox.showerror("Ошибка", "Количество должно быть больше 0", parent=win)
                    return
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректное количество", parent=win)
                return

            price_text = price_var.get().strip()
            if price_text:
                try:
                    price = float(price_text.replace(",", "."))
                except ValueError:
                    messagebox.showerror("Ошибка", "Некорректная цена", parent=win)
                    return
            else:
                price = round(selected_product["price"] * 0.7, 2)

            for it in items_list:
                if it["product_id"] == selected_product["id"]:
                    it["quantity"] += qty
                    refresh_items()
                    return

            items_list.append({
                "product_id": selected_product["id"],
                "name":       selected_product["name"],
                "quantity":   qty,
                "price":      price,
            })
            refresh_items()

        ctk.CTkButton(add_inner, text="＋ Добавить",
                      height=34, width=110,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=ACCENT,
                      command=add_item).pack(side="left", padx=(8, 0))

        if preselected_products:
            for p in preselected_products:
                items_list.append({
                    "product_id": p["id"],
                    "name":       p["name"],
                    "quantity":   max(20 - p["stock"], 10),
                    "price":      round(p["price"] * 0.7, 2),
                })

        refresh_items()

        ctk.CTkLabel(win, text="Примечания",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=24)
        e_notes = ctk.CTkEntry(win, height=34,
                               placeholder_text="Срок доставки, особые условия...")
        e_notes.pack(fill="x", padx=24, pady=(2, 10))

        def submit():
            if not items_list:
                messagebox.showwarning("Внимание", "Добавьте хотя бы одну позицию",
                                       parent=win)
                return

            sup = next((s for s in suppliers if s["name"] == supplier_var.get()), None)
            if not sup:
                messagebox.showerror("Ошибка", "Выберите поставщика", parent=win)
                return

            try:
                order_id = db.create_purchase_order(
                    sup["id"], self.user["id"],
                    items_list, notes=e_notes.get().strip()
                )
                messagebox.showinfo("Готово",
                                    f"Заявка № {order_id} создана.\n"
                                    f"Откройте её и нажмите «Отправить поставщику».",
                                    parent=win)
                win.destroy()
                self._open_orders()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        action_btns = ctk.CTkFrame(win, fg_color="transparent")
        action_btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(action_btns, text="📋 Создать заявку",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT,
                      command=submit).pack(side="right", padx=(8, 0))
        ctk.CTkButton(action_btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _auto_order_dialog(self):
        suggestions = db.auto_replenishment_suggestions(threshold=5)
        if not suggestions:
            messagebox.showinfo("Нет необходимости",
                                "Все товары имеют достаточный остаток (>5 шт.).")
            return

        if not messagebox.askyesno(
            "Автозаявка",
            f"Найдено {len(suggestions)} товаров с низким остатком (≤ 5 шт.).\n\n"
            f"Создать черновик заявки со всеми этими товарами?\n"
            f"Количество к закупке будет предложено автоматически, "
            f"вы сможете отредактировать его перед отправкой."
        ):
            return

        self._order_create_dialog(preselected_products=suggestions)

    def _open_users(self):
        self._set_active("users")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 16))
        ctk.CTkLabel(head, text="Сотрудники",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="＋  Новый сотрудник",
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, height=38,
                      command=self._user_form).pack(side="right")

        self.users_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.users_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_users()

    def _refresh_users(self):
        for w in self.users_frame.winfo_children():
            w.destroy()

        for u in db.list_users():
            row = ctk.CTkFrame(self.users_frame, fg_color=CARD, corner_radius=8, height=64)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)

            initial = u["full_name"][0].upper() if u["full_name"] else "?"
            ctk.CTkLabel(row, text=initial, width=44, height=44,
                         font=("Segoe UI", 18, "bold"),
                         fg_color=ACCENT, corner_radius=22).pack(side="left", padx=14)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="both", pady=10)

            top = ctk.CTkFrame(info, fg_color="transparent")
            top.pack(anchor="w")
            ctk.CTkLabel(top, text=u["full_name"],
                         font=("Segoe UI", 14, "bold")).pack(side="left")
            role_color = DANGER if u["role"] == "admin" else ACCENT
            role_text = "Администратор" if u["role"] == "admin" else "Фармацевт"
            ctk.CTkLabel(top, text=f"  • {role_text}",
                         font=("Segoe UI", 12),
                         text_color=role_color).pack(side="left")

            ctk.CTkLabel(info, text=f"@{u['username']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")

            if u["username"] != "admin":
                ctk.CTkButton(row, text="✕", width=32, height=28,
                              font=("Segoe UI", 13),
                              fg_color="transparent",
                              hover_color="#7f1d1d",
                              text_color=DANGER,
                              command=lambda uid=u["id"], n=u["full_name"]: self._delete_user(uid, n)
                              ).pack(side="right", padx=14)

    def _user_form(self):
        win = ctk.CTkToplevel(self)
        win.title("Новый сотрудник")
        win.geometry("440x460")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="Новый сотрудник",
                     font=("Segoe UI", 20, "bold")).pack(pady=(20, 16), padx=24, anchor="w")

        frame = ctk.CTkFrame(win, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=24)

        ctk.CTkLabel(frame, text="ФИО", text_color=TEXT_MUTED).pack(anchor="w")
        e_name = ctk.CTkEntry(frame, height=36)
        e_name.pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(frame, text="Логин", text_color=TEXT_MUTED).pack(anchor="w")
        e_user = ctk.CTkEntry(frame, height=36)
        e_user.pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(frame, text="Пароль", text_color=TEXT_MUTED).pack(anchor="w")
        e_pass = ctk.CTkEntry(frame, height=36, show="●")
        e_pass.pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(frame, text="Роль", text_color=TEXT_MUTED).pack(anchor="w")
        role_var = ctk.StringVar(value="pharmacist")
        opt = ctk.CTkOptionMenu(frame, variable=role_var,
                                values=["pharmacist", "admin"],
                                fg_color=CARD, button_color=ACCENT,
                                height=36)
        opt.pack(fill="x", pady=(2, 16))

        def save():
            n = e_name.get().strip()
            u = e_user.get().strip()
            p = e_pass.get()
            if not (n and u and p):
                messagebox.showerror("Ошибка", "Заполните все поля", parent=win)
                return
            try:
                db.add_user(u, p, n, role_var.get())
                win.destroy()
                self._refresh_users()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="Сохранить", height=38,
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=38,
                      fg_color="transparent", border_width=1,
                      command=win.destroy).pack(side="right")

    def _delete_user(self, uid, name):
        if messagebox.askyesno("Удалить", f"Удалить сотрудника «{name}»?"):
            db.delete_user(uid)
            self._refresh_users()

    def _open_sales(self):
        self._set_active("sales")
        self._clear_main()

        ctk.CTkLabel(self.main, text="История продаж",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 16))

        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        sales = db.list_sales(200)
        currency = db.get_setting("currency", "₽")

        if not sales:
            ctk.CTkLabel(scroll, text="Продаж пока нет",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        for s in sales:
            ret_info = db.sale_has_returns(s["id"])
            has_returns = ret_info["count"] > 0
            fully_returned = has_returns and abs(ret_info["total"] - s["total"]) < 0.01

            row_height = 88 if has_returns else 72
            row = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8, height=row_height)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="both", padx=20, pady=12)

            title_row = ctk.CTkFrame(info, fg_color="transparent")
            title_row.pack(anchor="w", fill="x")
            ctk.CTkLabel(title_row, text=f"Чек #{s['id']}",
                         font=("Segoe UI", 14, "bold")).pack(side="left")

            if fully_returned:
                badge = ctk.CTkLabel(title_row,
                                      text="  ↩ ВОЗВРАЩЁН ПОЛНОСТЬЮ",
                                      font=("Segoe UI", 10, "bold"),
                                      text_color=DANGER)
                badge.pack(side="left", padx=(8, 0))
            elif has_returns:
                badge = ctk.CTkLabel(title_row,
                                      text="  ↩ ЧАСТИЧНЫЙ ВОЗВРАТ",
                                      font=("Segoe UI", 10, "bold"),
                                      text_color=WARNING)
                badge.pack(side="left", padx=(8, 0))

            dt = s["created_at"][:16].replace("T", " ")
            ctk.CTkLabel(info, text=f"{dt}  ·  {s['user_name']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")

            if has_returns:
                ctk.CTkLabel(info,
                             text=f"  ↩ Возвращено: {ret_info['count']} операц., -{ret_info['total']:,.2f} {currency}",
                             font=("Segoe UI", 11),
                             text_color=WARNING).pack(anchor="w", pady=(2, 0))

            if not fully_returned:
                ctk.CTkButton(row, text="↩ Возврат", width=100, height=32,
                              font=("Segoe UI", 11, "bold"),
                              fg_color="transparent", border_width=1,
                              border_color=WARNING, text_color=WARNING,
                              hover_color="#451a03",
                              command=lambda sid=s["id"]: self._open_return_dialog(sid)
                              ).pack(side="right", padx=4)

            ctk.CTkButton(row, text="📄 PDF", width=80, height=32,
                          font=("Segoe UI", 11, "bold"),
                          fg_color="transparent", border_width=1,
                          border_color=ACCENT, text_color=ACCENT,
                          hover_color="#1e3a8a",
                          command=lambda sid=s["id"]: self._export_sale_pdf(sid)
                          ).pack(side="right", padx=4)

            total_color = DANGER if fully_returned else (WARNING if has_returns else SUCCESS)
            ctk.CTkLabel(row, text=f"{s['total']:,.2f} {currency}",
                         font=("Segoe UI", 18, "bold"),
                         text_color=total_color).pack(side="right", padx=20)

    def _open_returns(self):
        self._set_active("returns")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Возвраты",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        ctk.CTkLabel(self.main,
                     text="История возвратов товаров",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 16))

        stats = db.returns_stats()
        currency = db.get_setting("currency", "₽")

        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(0, 16))
        for i, (val, label, color) in enumerate([
            (f"{stats['today_total']:,.0f} {currency}",
             f"Сегодня · {stats['today_count']} операций", WARNING),
            (f"{stats['month_total']:,.0f} {currency}",
             f"За месяц · {stats['month_count']} операций", DANGER),
            (f"{stats['total_total']:,.0f} {currency}",
             f"За всё время · {stats['total_count']} операций", "#06b6d4"),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=90)
            card.grid(row=0, column=i, padx=6, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=val, font=("Segoe UI", 18, "bold"),
                         text_color=color).pack(anchor="w", padx=20, pady=(14, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=20)

        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        returns = db.list_returns(300)

        if not returns:
            ctk.CTkLabel(scroll, text="Возвратов пока не было",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=60)
            return

        for r in returns:
            self._return_row(scroll, r, currency)

    def _return_row(self, parent, r, currency):
        row = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10)
        row.pack(fill="x", pady=4)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))

        ctk.CTkLabel(head, text=f"↩ Возврат № {r['id']}",
                     font=("Segoe UI", 14, "bold"),
                     text_color=WARNING).pack(side="left")
        ctk.CTkLabel(head, text=f"   из чека № {r['sale_id']}",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left")

        ctk.CTkLabel(head, text=f"{r['total']:,.2f} {currency}",
                     font=("Segoe UI", 16, "bold"),
                     text_color=DANGER).pack(side="right")

        dt = r["created_at"][:16].replace("T", " ")
        ctk.CTkLabel(row, text=f"📅 {dt}   ·   👤 Оформил: {r['user_name']}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", padx=18)

        items = db.get_return_items(r["id"])
        items_frame = ctk.CTkFrame(row, fg_color="transparent")
        items_frame.pack(fill="x", padx=18, pady=(4, 4))
        for it in items:
            ctk.CTkLabel(items_frame,
                         text=f"   ▸ {it['product_name']}  ×  {it['quantity']} шт.  "
                              f"=  {it['quantity']*it['price']:,.0f} {currency}",
                         font=("Segoe UI", 12),
                         text_color="#cbd5e1",
                         anchor="w").pack(fill="x")

        if r.get("reason"):
            ctk.CTkLabel(row,
                         text=f"📝 Причина: {r['reason']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", padx=18, pady=(0, 12))
        else:
            ctk.CTkFrame(row, fg_color="transparent", height=8).pack()

    def _open_return_dialog(self, sale_id):
        data = db.get_sale_with_items_for_return(sale_id)
        if not data:
            messagebox.showerror("Ошибка", "Чек не найден")
            return

        sale = data["sale"]
        items = data["items"]
        currency = db.get_setting("currency", "₽")

        available_items = [it for it in items if it["available_to_return"] > 0]

        if not available_items:
            messagebox.showinfo(
                "Все товары возвращены",
                f"По чеку № {sale_id} все позиции уже возвращены."
            )
            return

        win = ctk.CTkToplevel(self)
        win.title(f"Возврат по чеку № {sale_id}")
        win.geometry("680x640")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text=f"↩ Возврат товара",
                     font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(win,
                     text=f"Чек № {sale_id}   ·   {sale['created_at'][:16].replace('T',' ')}   ·   "
                          f"Итого: {sale['total']:,.2f} {currency}",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=24, pady=(0, 14))

        hint = ctk.CTkFrame(win, fg_color=CARD, corner_radius=8)
        hint.pack(fill="x", padx=24, pady=(0, 12))
        ctk.CTkLabel(hint,
                     text="ℹ Укажите количество к возврату напротив каждой позиции (0 — не возвращать).\n"
                          "Возвращённые товары вернутся на склад.",
                     font=("Segoe UI", 11),
                     text_color="#cbd5e1",
                     justify="left").pack(padx=14, pady=10, anchor="w")

        list_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=280)
        list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        qty_vars = {}
        for it in available_items:
            card = ctk.CTkFrame(list_frame, fg_color=CARD, corner_radius=8)
            card.pack(fill="x", pady=4)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(top, text=it["product_name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(top, text=f"{it['price']:.0f} {currency}/шт",
                         font=("Segoe UI", 12),
                         text_color=ACCENT).pack(side="right")

            bottom = ctk.CTkFrame(card, fg_color="transparent")
            bottom.pack(fill="x", padx=14, pady=(0, 10))

            info_text = f"Продано: {it['quantity']} шт."
            if it["already_returned"] > 0:
                info_text += f"   ·   Уже возвращено: {it['already_returned']} шт."
            info_text += f"   ·   Можно вернуть: {it['available_to_return']} шт."

            ctk.CTkLabel(bottom, text=info_text,
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(side="left")

            qty_var = ctk.StringVar(value="0")
            qty_vars[it["product_id"]] = (qty_var, it["available_to_return"], it["price"])

            qty_box = ctk.CTkFrame(bottom, fg_color="transparent")
            qty_box.pack(side="right")

            def make_handler(var, max_v, delta):
                def handler():
                    try:
                        v = int(var.get() or 0)
                    except ValueError:
                        v = 0
                    v += delta
                    v = max(0, min(max_v, v))
                    var.set(str(v))
                    update_total()
                return handler

            ctk.CTkButton(qty_box, text="−", width=28, height=28,
                          font=("Segoe UI", 14),
                          command=make_handler(qty_var, it["available_to_return"], -1)
                          ).pack(side="left")
            entry = ctk.CTkEntry(qty_box, textvariable=qty_var, width=50,
                                 height=28, justify="center")
            entry.pack(side="left", padx=2)
            ctk.CTkButton(qty_box, text="+", width=28, height=28,
                          font=("Segoe UI", 14),
                          command=make_handler(qty_var, it["available_to_return"], 1)
                          ).pack(side="left")

        ctk.CTkLabel(win, text="Причина возврата (необязательно)",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=24)
        e_reason = ctk.CTkEntry(win, height=36,
                                placeholder_text="Например: брак, не подошёл, ошибка кассира")
        e_reason.pack(fill="x", padx=24, pady=(2, 12))

        total_frame = ctk.CTkFrame(win, fg_color=CARD, corner_radius=8)
        total_frame.pack(fill="x", padx=24, pady=(0, 12))
        lbl_total = ctk.CTkLabel(total_frame, text="Сумма возврата:  0 ₽",
                                 font=("Segoe UI", 14, "bold"),
                                 text_color=DANGER)
        lbl_total.pack(padx=16, pady=10)

        def update_total():
            total = 0
            for var, _, price in qty_vars.values():
                try:
                    total += int(var.get() or 0) * price
                except ValueError:
                    pass
            lbl_total.configure(text=f"Сумма возврата:  {total:,.2f} {currency}")

        for qv, _, _ in qty_vars.values():
            qv.trace_add("write", lambda *_: update_total())

        def submit():
            return_items = []
            for pid, (var, _, _) in qty_vars.items():
                try:
                    q = int(var.get() or 0)
                except ValueError:
                    q = 0
                if q > 0:
                    return_items.append({"product_id": pid, "quantity": q})

            if not return_items:
                messagebox.showwarning("Внимание", "Не выбрано ни одной позиции",
                                       parent=win)
                return

            if not messagebox.askyesno("Подтверждение",
                                        "Оформить возврат? Товары вернутся на склад.",
                                        parent=win):
                return

            try:
                db.create_return(sale_id, self.user["id"], return_items,
                                 e_reason.get().strip())
                messagebox.showinfo("Готово", "Возврат оформлен", parent=win)
                win.destroy()
                self._open_sales()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="↩ Оформить возврат", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=WARNING, hover_color="#d97706",
                      text_color="#1f1402",
                      command=submit).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _open_reservations(self):
        self._set_active("reservations")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Бронирование товаров",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 16))

        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        reservations = db.list_reservations()
        currency = db.get_setting("currency", "₽")

        if not reservations:
            ctk.CTkLabel(scroll, text="Активных броней нет",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        for r in reservations:
            row = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8, height=80)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="both", padx=20, pady=10)

            ctk.CTkLabel(info, text=r["product_name"],
                         font=("Segoe UI", 14, "bold")).pack(anchor="w")
            phone = f"  ·  📞 {r['client_phone']}" if r.get("client_phone") else ""
            ctk.CTkLabel(info, text=f"👤 {r['client_name']}{phone}  ·  {r['quantity']} шт.",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(anchor="w")
            dt = r["created_at"][:16].replace("T", " ")
            ctk.CTkLabel(info, text=dt,
                         font=("Segoe UI", 10),
                         text_color=TEXT_MUTED).pack(anchor="w")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=14)
            ctk.CTkButton(btns, text="✓ Выдать", height=32, width=90,
                          fg_color=SUCCESS, hover_color="#059669",
                          command=lambda rid=r["id"]: self._complete_res(rid)).pack(side="left", padx=4)
            ctk.CTkButton(btns, text="Отменить", height=32, width=90,
                          fg_color="transparent", border_width=1,
                          border_color=DANGER, text_color=DANGER,
                          hover_color="#7f1d1d",
                          command=lambda rid=r["id"]: self._cancel_res(rid)).pack(side="left", padx=4)

    def _complete_res(self, rid):
        db.complete_reservation(rid)
        self._open_reservations()

    def _cancel_res(self, rid):
        db.cancel_reservation(rid)
        self._open_reservations()

    # ==================== ПАРТИИ ТОВАРОВ ====================

    def _open_batches(self):
        self._set_active("batches")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Партии товаров",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="+ Добавить партию",
                      height=38, width=170,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=lambda: self._batch_dialog(None)
                      ).pack(side="right")
        ctk.CTkLabel(self.main,
                     text="Учёт партий лекарственных препаратов. При продаже автоматически списывается из партии с ближайшим сроком (FIFO).",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED,
                     wraplength=900,
                     justify="left").pack(anchor="w", padx=30, pady=(0, 14))

        stats = db.batches_stats()
        currency = db.get_setting("currency", "₽")
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(0, 14))
        for i, (val, label, color) in enumerate([
            (str(stats["total_batches"]),  "Активных партий",       SUCCESS),
            (str(stats["expiring_soon"]),  "Истекают в 30 дней",    WARNING),
            (f"{stats['expired_batches']} ({stats['expired_qty']} шт.)",
             "Просрочено",          DANGER),
            (f"{stats['total_value']:,.0f} {currency}",
             "Стоимость остатков",  ACCENT),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=4, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=val, font=("Segoe UI", 18, "bold"),
                         text_color=color).pack(anchor="w", padx=14, pady=(10, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=14)

        filt = ctk.CTkFrame(self.main, fg_color="transparent")
        filt.pack(fill="x", padx=24, pady=(0, 8))

        self.batch_filter = ctk.StringVar(value="all")

        def set_filter(val):
            self.batch_filter.set(val)
            self._refresh_batches()

        for label, val, color in [
            ("Все",          "all",      ACCENT),
            ("Истекают",     "expiring", WARNING),
            ("Просрочены",   "expired",  DANGER),
        ]:
            ctk.CTkButton(filt, text=label,
                          width=110, height=32,
                          font=("Segoe UI", 11, "bold"),
                          fg_color="transparent",
                          border_width=1,
                          border_color=color, text_color=color,
                          hover_color="#1e3a8a",
                          command=lambda v=val: set_filter(v)
                          ).pack(side="left", padx=4)

        self.batches_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.batches_frame.pack(fill="both", expand=True, padx=24, pady=(8, 20))
        self._refresh_batches()

    def _refresh_batches(self):
        for w in self.batches_frame.winfo_children():
            w.destroy()

        f = self.batch_filter.get() if hasattr(self, "batch_filter") else "all"

        if f == "expiring":
            batches = db.list_batches(only_expiring=True)
        elif f == "expired":
            all_batches = db.list_batches(only_available=True)
            from datetime import datetime
            today = datetime.now().strftime("%Y-%m-%d")
            batches = [b for b in all_batches
                       if b.get("expiry_date") and b["expiry_date"] < today]
        else:
            batches = db.list_batches(only_available=True)

        if not batches:
            empty = ctk.CTkFrame(self.batches_frame, fg_color=CARD, corner_radius=12)
            empty.pack(fill="x", pady=20)
            ctk.CTkLabel(empty,
                         text="🧪  Партий нет",
                         font=("Segoe UI", 16, "bold")).pack(pady=(20, 4))
            ctk.CTkLabel(empty,
                         text="Партии создаются автоматически при приёмке заявок\n"
                              "или вручную кнопкой выше",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED,
                         justify="center").pack(pady=(0, 20))
            return

        for b in batches:
            self._batch_row(b)

    def _batch_row(self, b):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        soon = (datetime.now()).strftime("%Y-%m-%d")

        expired = b.get("expiry_date") and b["expiry_date"] < today
        days_left = None
        if b.get("expiry_date"):
            try:
                d = datetime.strptime(b["expiry_date"], "%Y-%m-%d")
                days_left = (d - datetime.now()).days
            except Exception:
                pass

        if expired:
            badge_color = DANGER
            badge_text = "⚠ ПРОСРОЧЕНА"
        elif days_left is not None and days_left <= 30:
            badge_color = WARNING
            badge_text = f"⏰ {days_left} дн."
        else:
            badge_color = SUCCESS
            badge_text = None

        row = ctk.CTkFrame(self.batches_frame, fg_color=CARD, corner_radius=10)
        row.pack(fill="x", pady=4)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))

        ctk.CTkLabel(head, text=f"💊 {b['product_name']}",
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        if b.get("series"):
            ctk.CTkLabel(head, text=f"  ·  серия {b['series']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(side="left")

        if badge_text:
            ctk.CTkLabel(head, text=badge_text,
                         font=("Segoe UI", 11, "bold"),
                         text_color=badge_color).pack(side="right")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(fill="x", padx=18, pady=(0, 4))

        currency = db.get_setting("currency", "₽")
        parts = [
            f"📦 {b['quantity']} из {b['initial_qty']} шт.",
        ]
        if b.get("expiry_date"):
            parts.append(f"📅 срок до {b['expiry_date']}")
        if b.get("purchase_price"):
            parts.append(f"💰 закупка {b['purchase_price']:.2f} {currency}")
        if b.get("supplier_name"):
            parts.append(f"🏭 {b['supplier_name']}")

        ctk.CTkLabel(info, text="   ·   ".join(parts),
                     font=("Segoe UI", 11),
                     text_color="#cbd5e1",
                     anchor="w").pack(fill="x")

        if b.get("notes"):
            ctk.CTkLabel(row, text=f"📝 {b['notes']}",
                         font=("Segoe UI", 10),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", padx=18, pady=(0, 2))

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(fill="x", padx=14, pady=(4, 10))

        ctk.CTkButton(btns, text="✎ Изменить", width=110, height=30,
                      font=("Segoe UI", 11),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda bid=b["id"]: self._batch_dialog(bid)
                      ).pack(side="left", padx=2)

        if expired:
            ctk.CTkButton(btns, text="🗑 Списать", width=110, height=30,
                          font=("Segoe UI", 11, "bold"),
                          fg_color=DANGER, hover_color="#b91c1c",
                          command=lambda bid=b["id"], n=b["product_name"]: self._write_off_batch(bid, n)
                          ).pack(side="left", padx=2)

    def _batch_dialog(self, batch_id):
        editing = batch_id is not None
        existing = db.get_batch(batch_id) if editing else None

        win = ctk.CTkToplevel(self)
        win.title("Партия товара")
        win.geometry("520x620")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win,
                     text="Редактирование партии" if editing else "Новая партия",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 12), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        products = db.list_products()
        product_map = {p["name"]: p["id"] for p in products}
        suppliers = [None] + db.list_suppliers()
        supplier_map = {"(не указан)": None}
        for s in suppliers:
            if s:
                supplier_map[s["name"]] = s["id"]

        ctk.CTkLabel(scroll, text="Товар *",
                     font=("Segoe UI", 11), text_color=TEXT_MUTED).pack(anchor="w")

        if editing:
            ctk.CTkLabel(scroll, text=existing["product_name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(fill="x", pady=(2, 12))
            product_var = ctk.StringVar(value=existing["product_name"])
        else:
            product_var = ctk.StringVar(value=products[0]["name"] if products else "")
            ctk.CTkOptionMenu(scroll, variable=product_var,
                              values=list(product_map.keys()),
                              fg_color=CARD, button_color=ACCENT,
                              height=36, font=("Segoe UI", 12),
                              dropdown_font=("Segoe UI", 12)
                              ).pack(fill="x", pady=(2, 12))

        fields = {}
        for key, label, placeholder, default in [
            ("series", "Серия / номер партии", "A-001", existing["series"] if editing else ""),
            ("quantity", "Количество *", "100", str(existing["quantity"]) if editing else "0"),
            ("purchase_price", "Закупочная цена за шт.", "50.00",
             f"{existing['purchase_price']:.2f}" if editing else "0.00"),
            ("expiry_date", "Срок годности (ГГГГ-ММ-ДД)", "2026-12-31",
             existing["expiry_date"] if editing and existing.get("expiry_date") else ""),
            ("notes", "Примечания", "...",
             existing["notes"] if editing and existing.get("notes") else ""),
        ]:
            ctk.CTkLabel(scroll, text=label,
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")
            e = ctk.CTkEntry(scroll, height=36, font=("Segoe UI", 12),
                             placeholder_text=placeholder)
            e.pack(fill="x", pady=(2, 10))
            if default:
                e.insert(0, default)
            fields[key] = e

        if not editing:
            ctk.CTkLabel(scroll, text="Поставщик",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")
            supplier_var = ctk.StringVar(value="(не указан)")
            ctk.CTkOptionMenu(scroll, variable=supplier_var,
                              values=list(supplier_map.keys()),
                              fg_color=CARD, button_color=ACCENT,
                              height=36, font=("Segoe UI", 12),
                              dropdown_font=("Segoe UI", 12)
                              ).pack(fill="x", pady=(2, 10))
        else:
            supplier_var = None

        def save():
            try:
                qty = int(fields["quantity"].get() or 0)
                if qty <= 0:
                    messagebox.showwarning("Внимание", "Количество должно быть > 0", parent=win)
                    return
                try:
                    price = float(fields["purchase_price"].get() or 0)
                except ValueError:
                    price = 0
                series = fields["series"].get().strip() or None
                expiry = fields["expiry_date"].get().strip() or None
                notes = fields["notes"].get().strip() or None

                if editing:
                    db.update_batch(batch_id, series=series, expiry_date=expiry,
                                    purchase_price=price, notes=notes)
                    diff = qty - existing["quantity"]
                    if diff != 0:
                        import sqlite3
                        with db.get_db() as c:
                            c.execute(
                                "UPDATE product_batches SET quantity = ? WHERE id = ?",
                                (qty, batch_id)
                            )
                            c.execute(
                                "UPDATE products SET stock = stock + ? WHERE id = ?",
                                (diff, existing["product_id"])
                            )
                else:
                    pid = product_map.get(product_var.get())
                    if not pid:
                        messagebox.showwarning("Внимание", "Выберите товар", parent=win)
                        return
                    sup_id = supplier_map.get(supplier_var.get()) if supplier_var else None
                    db.add_batch(pid, series, qty, price, expiry,
                                 supplier_id=sup_id, notes=notes)

                win.destroy()
                self._refresh_batches()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="Сохранить", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _write_off_batch(self, batch_id, product_name):
        if not messagebox.askyesno(
            "Списать партию",
            f"Списать просроченную партию товара «{product_name}»?\n\n"
            "Количество в партии станет 0, остаток товара уменьшится."
        ):
            return
        try:
            db.write_off_batch(batch_id)
            self._refresh_batches()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _open_prescriptions(self):
        self._set_active("prescriptions")
        self._clear_main()
        db.update_prescription_statuses()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 8))
        ctk.CTkLabel(head, text="Рецепты",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="＋  Новый рецепт",
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, height=38,
                      command=lambda: self._prescription_form(None)).pack(side="right")

        stats = db.prescription_stats()
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(8, 0))
        for i, (val, label, color) in enumerate([
            (stats["active"],  "Активные",  SUCCESS),
            (stats["used"],    "Использованы", ACCENT),
            (stats["expired"], "Истекшие",  DANGER),
            (stats["total"],   "Всего",     PURPLE),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=6, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=str(val), font=("Segoe UI", 22, "bold"),
                         text_color=color).pack(anchor="w", padx=20, pady=(14, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=20)

        filters = ctk.CTkFrame(self.main, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(16, 8))

        self.rx_filter = ctk.StringVar(value="all")
        for val, lbl in [("all", "Все"), ("active", "Активные"),
                         ("used", "Использованы"), ("expired", "Истекшие")]:
            btn = ctk.CTkRadioButton(filters, text=lbl, variable=self.rx_filter,
                                     value=val, font=("Segoe UI", 12),
                                     command=self._refresh_prescriptions)
            btn.pack(side="left", padx=(0, 16))

        self.rx_search = ctk.StringVar()
        e = ctk.CTkEntry(self.main, textvariable=self.rx_search,
                         placeholder_text="🔍  ФИО пациента, врач, серия/номер бланка, препарат...",
                         height=40, font=("Segoe UI", 13))
        e.pack(fill="x", padx=30, pady=(0, 14))
        self.rx_search.trace_add("write", lambda *_: self._refresh_prescriptions())

        self.rx_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.rx_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_prescriptions()

    def _refresh_prescriptions(self):
        for w in self.rx_frame.winfo_children():
            w.destroy()

        items = db.list_prescriptions(self.rx_filter.get(), self.rx_search.get())

        if not items:
            ctk.CTkLabel(self.rx_frame, text="Рецепты не найдены",
                         font=("Segoe UI", 14),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        for r in items:
            self._prescription_row(r)

    def _prescription_row(self, r):
        row = ctk.CTkFrame(self.rx_frame, fg_color=CARD, corner_radius=10, height=92)
        row.pack(fill="x", pady=4, padx=4)
        row.pack_propagate(False)

        status_colors = {"active": SUCCESS, "used": ACCENT,
                         "expired": DANGER, "cancelled": TEXT_MUTED}
        status_text = {"active": "АКТИВЕН", "used": "ИСПОЛЬЗОВАН",
                       "expired": "ИСТЁК", "cancelled": "ОТМЕНЁН"}

        bar = ctk.CTkFrame(row, fg_color=status_colors.get(r["status"], TEXT_MUTED),
                           width=4, corner_radius=0)
        bar.pack(side="left", fill="y")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", expand=True, fill="both", padx=18, pady=10)

        top = ctk.CTkFrame(info, fg_color="transparent")
        top.pack(anchor="w", fill="x")
        ctk.CTkLabel(top, text=f"№ {r['series']}-{r['number']}",
                     font=("Segoe UI", 13, "bold"),
                     text_color=ACCENT).pack(side="left")
        ctk.CTkLabel(top, text=f"  ·  {status_text.get(r['status'], r['status'])}",
                     font=("Segoe UI", 11, "bold"),
                     text_color=status_colors.get(r["status"], TEXT_MUTED)).pack(side="left")

        ctk.CTkLabel(info, text=f"💊 {r['product_name']}  ·  {r['quantity_used']}/{r['quantity']} шт.",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(2, 0))

        ctk.CTkLabel(info, text=f"👤 {r['patient_name']}   🩺 {r['doctor_name']}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

        ctk.CTkLabel(info, text=f"📅 Выписан: {r['issue_date']}   ⏳ Действителен до: {r['expiry_date']}",
                     font=("Segoe UI", 10),
                     text_color=TEXT_MUTED).pack(anchor="w")

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(side="right", padx=12)
        ctk.CTkButton(btns, text="👁", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#334155",
                      command=lambda rid=r["id"]: self._prescription_view(rid)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="📄", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#334155",
                      text_color=ACCENT,
                      command=lambda rid=r["id"]: self._export_prescription_pdf(rid)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="✕", width=32, height=28,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#7f1d1d",
                      text_color=DANGER,
                      command=lambda rid=r["id"]: self._prescription_delete(rid)).pack(side="left", padx=2)

    def _prescription_view(self, rid):
        r = db.get_prescription(rid)
        if not r:
            return

        win = ctk.CTkToplevel(self)
        win.title(f"Рецепт № {r['series']}-{r['number']}")
        win.geometry("520x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text=f"📋 Рецепт № {r['series']}-{r['number']}",
                     font=("Segoe UI", 18, "bold")).pack(padx=24, pady=(20, 4), anchor="w")

        status_colors = {"active": SUCCESS, "used": ACCENT, "expired": DANGER}
        status_text = {"active": "АКТИВЕН", "used": "ИСПОЛЬЗОВАН", "expired": "ИСТЁК"}
        ctk.CTkLabel(win,
                     text=status_text.get(r["status"], r["status"]),
                     font=("Segoe UI", 12, "bold"),
                     text_color=status_colors.get(r["status"], TEXT_MUTED)).pack(padx=24, pady=(0, 16), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        def field(label, value):
            ctk.CTkLabel(scroll, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED, anchor="w").pack(fill="x", pady=(8, 0))
            ctk.CTkLabel(scroll, text=value or "—", font=("Segoe UI", 13),
                         anchor="w").pack(fill="x")

        field("Препарат",         r["product_name"])
        field("Дозировка",        r.get("dosage"))
        field("Количество",       f"{r['quantity_used']} из {r['quantity']} шт. использовано")
        field("Пациент",          r["patient_name"])
        field("Дата рождения",    r.get("patient_birth"))
        field("Врач",             r["doctor_name"])
        field("Медучреждение",    r.get("clinic"))
        field("Дата выписки",     r["issue_date"])
        field("Действителен до",  r["expiry_date"])
        if r.get("notes"):
            field("Примечания",   r["notes"])

        ctk.CTkButton(win, text="Закрыть", height=40,
                      fg_color=ACCENT, command=win.destroy).pack(fill="x", padx=24, pady=(0, 20))

    def _prescription_delete(self, rid):
        if messagebox.askyesno("Удалить", "Удалить этот рецепт из системы?"):
            db.delete_prescription(rid)
            self._refresh_prescriptions()
            self._open_prescriptions()

    def _prescription_form(self, prescription_id):
        win = ctk.CTkToplevel(self)
        win.title("Новый рецепт")
        win.geometry("560x720")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📝 Новый рецепт",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 16), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24)

        from datetime import date, timedelta
        today = date.today().isoformat()
        default_expiry = (date.today() + timedelta(days=60)).isoformat()

        rx_products = [p for p in db.list_products() if p["prescription"]]

        if not rx_products:
            ctk.CTkLabel(scroll,
                         text="⚠ Нет рецептурных препаратов в каталоге.\nОтметьте «Rx» у нужных товаров.",
                         font=("Segoe UI", 12),
                         text_color=WARNING,
                         justify="left").pack(pady=20)
            ctk.CTkButton(win, text="Закрыть", height=40, fg_color=ACCENT,
                          command=win.destroy).pack(fill="x", padx=24, pady=(0, 20))
            return

        product_names = [f"{p['name']}" for p in rx_products]
        product_var = ctk.StringVar(value=product_names[0])

        def lbl(text):
            return ctk.CTkLabel(scroll, text=text, font=("Segoe UI", 11),
                                text_color=TEXT_MUTED, anchor="w")

        def entry(default=""):
            e = ctk.CTkEntry(scroll, height=36, font=("Segoe UI", 12))
            if default:
                e.insert(0, default)
            return e

        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill="x", pady=(4, 0))

        col_a = ctk.CTkFrame(row1, fg_color="transparent")
        col_a.pack(side="left", expand=True, fill="x", padx=(0, 8))
        ctk.CTkLabel(col_a, text="Серия", font=("Segoe UI", 11),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_series = ctk.CTkEntry(col_a, height=36, placeholder_text="148-РФ")
        e_series.pack(fill="x")

        col_b = ctk.CTkFrame(row1, fg_color="transparent")
        col_b.pack(side="left", expand=True, fill="x", padx=(8, 0))
        ctk.CTkLabel(col_b, text="Номер", font=("Segoe UI", 11),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_number = ctk.CTkEntry(col_b, height=36, placeholder_text="000123")
        e_number.pack(fill="x")

        lbl("Препарат*").pack(fill="x", pady=(10, 2))
        opt = ctk.CTkOptionMenu(scroll, variable=product_var, values=product_names,
                                fg_color=CARD, button_color=ACCENT,
                                height=36, font=("Segoe UI", 12),
                                dropdown_font=("Segoe UI", 12))
        opt.pack(fill="x")

        lbl("Дозировка").pack(fill="x", pady=(10, 2))
        e_dosage = ctk.CTkEntry(scroll, height=36,
                                placeholder_text="по 1 таб. 2 раза в день, 7 дней")

        e_dosage.pack(fill="x")

        lbl("Количество (шт.)").pack(fill="x", pady=(10, 2))
        e_qty = ctk.CTkEntry(scroll, height=36)
        e_qty.insert(0, "1")
        e_qty.pack(fill="x")

        lbl("ФИО пациента*").pack(fill="x", pady=(10, 2))
        e_patient = ctk.CTkEntry(scroll, height=36)
        e_patient.pack(fill="x")

        lbl("Дата рождения пациента").pack(fill="x", pady=(10, 2))
        e_birth = ctk.CTkEntry(scroll, height=36, placeholder_text="ГГГГ-ММ-ДД")
        e_birth.pack(fill="x")

        lbl("ФИО врача*").pack(fill="x", pady=(10, 2))
        e_doctor = ctk.CTkEntry(scroll, height=36)
        e_doctor.pack(fill="x")

        lbl("Медучреждение").pack(fill="x", pady=(10, 2))
        e_clinic = ctk.CTkEntry(scroll, height=36,
                                placeholder_text="ГБУЗ «Поликлиника №...»")
        e_clinic.pack(fill="x")

        row2 = ctk.CTkFrame(scroll, fg_color="transparent")
        row2.pack(fill="x", pady=(10, 0))

        col_c = ctk.CTkFrame(row2, fg_color="transparent")
        col_c.pack(side="left", expand=True, fill="x", padx=(0, 8))
        ctk.CTkLabel(col_c, text="Дата выписки", font=("Segoe UI", 11),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_issue = ctk.CTkEntry(col_c, height=36)
        e_issue.insert(0, today)
        e_issue.pack(fill="x")

        col_d = ctk.CTkFrame(row2, fg_color="transparent")
        col_d.pack(side="left", expand=True, fill="x", padx=(8, 0))
        ctk.CTkLabel(col_d, text="Действителен до", font=("Segoe UI", 11),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_expiry = ctk.CTkEntry(col_d, height=36)
        e_expiry.insert(0, default_expiry)
        e_expiry.pack(fill="x")

        lbl("Примечания").pack(fill="x", pady=(10, 2))
        e_notes = ctk.CTkTextbox(scroll, height=60, font=("Segoe UI", 12))
        e_notes.pack(fill="x", pady=(0, 10))

        def save():
            series   = e_series.get().strip()
            number   = e_number.get().strip()
            patient  = e_patient.get().strip()
            doctor   = e_doctor.get().strip()

            if not (series and number and patient and doctor):
                messagebox.showerror("Ошибка",
                                     "Заполните серию, номер, пациента и врача",
                                     parent=win)
                return

            try:
                qty = int(e_qty.get() or 1)
                if qty < 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Количество должно быть числом ≥ 1",
                                     parent=win)
                return

            selected_product = next(
                (p for p in rx_products if p["name"] == product_var.get()),
                rx_products[0]
            )

            db.add_prescription({
                "series":        series,
                "number":        number,
                "doctor_name":   doctor,
                "clinic":        e_clinic.get().strip() or None,
                "patient_name":  patient,
                "patient_birth": e_birth.get().strip() or None,
                "product_id":    selected_product["id"],
                "dosage":        e_dosage.get().strip() or None,
                "quantity":      qty,
                "issue_date":    e_issue.get().strip() or today,
                "expiry_date":   e_expiry.get().strip() or default_expiry,
                "notes":         e_notes.get("1.0", "end-1c").strip() or None,
            })

            win.destroy()
            self._open_prescriptions()

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="Сохранить", height=40,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=40,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _open_export(self):
        self._set_active("export")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Экспорт документов",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        ctk.CTkLabel(self.main,
                     text="Выгрузка отчётов в PDF и Excel для отчётности и анализа",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 20))

        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._export_card(scroll,
            "📊 Отчёт по продажам (Excel)",
            "Список всех чеков с детализацией по товарам. Два листа: сводка и детализация.",
            "Скачать .xlsx",
            self._do_export_sales)

        self._export_card(scroll,
            "💊 Каталог товаров (Excel)",
            "Полная выгрузка каталога: цены, остатки, штрих-коды, сроки годности, признак Rx.",
            "Скачать .xlsx",
            self._do_export_products)

        self._export_card(scroll,
            "📦 Отчёт по остаткам (Excel)",
            "Товары с истекающим сроком годности (< 30 дней) и с низким остатком (≤ 5 шт.).",
            "Скачать .xlsx",
            self._do_export_stock)

        ctk.CTkLabel(scroll, text="\nИмпорт каталога из Excel",
                     font=("Segoe UI", 14, "bold"),
                     text_color=TEXT_MUTED).pack(anchor="w", pady=(20, 8))

        self._export_card(scroll,
            "📋 Скачать шаблон для импорта",
            "Файл .xlsx с примерами заполнения. Откройте в Excel, впишите свои товары и сохраните.",
            "📋 Шаблон",
            self._do_download_import_template)

        self._export_card(scroll,
            "📥 Импортировать товары из Excel",
            "Загрузите заполненный файл — система покажет предпросмотр и предложит обновить каталог.",
            "📥 Импорт",
            self._do_import_products)

        ctk.CTkLabel(scroll, text="\nПечатные формы (PDF)",
                     font=("Segoe UI", 14, "bold"),
                     text_color=TEXT_MUTED).pack(anchor="w", pady=(20, 8))

        info = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=10)
        info.pack(fill="x", pady=4)
        ctk.CTkLabel(info,
                     text="ℹ  PDF-чек скачивается из раздела «💰 Продажи» (кнопка PDF у каждого чека).\n"
                          "    PDF рецептурного бланка скачивается из раздела «📝 Рецепты» (кнопка PDF у каждого рецепта).",
                     font=("Segoe UI", 12),
                     text_color="#cbd5e1",
                     justify="left").pack(anchor="w", padx=16, pady=14)

    def _export_card(self, parent, title, description, btn_text, command):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", pady=6)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=16)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.pack(side="left", expand=True, fill="x")

        ctk.CTkLabel(left, text=title,
                     font=("Segoe UI", 14, "bold"),
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(left, text=description,
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w", justify="left",
                     wraplength=700).pack(fill="x", pady=(4, 0))

        ctk.CTkButton(inner, text=btn_text,
                      height=38, width=160,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=ACCENT,
                      command=command).pack(side="right", padx=(12, 0))

    def _ask_save(self, default_name, filetype):
        if filetype == "xlsx":
            ft = [("Excel файл", "*.xlsx")]
        else:
            ft = [("PDF файл", "*.pdf")]
        return filedialog.asksaveasfilename(
            parent=self,
            defaultextension="." + filetype,
            filetypes=ft,
            initialfile=default_name
        )

    def _open_file(self, path):
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception:
            pass

    def _do_export_sales(self):
        path = self._ask_save("Отчёт_по_продажам", "xlsx")
        if not path:
            return
        try:
            exports.export_sales_xlsx(path)
            if messagebox.askyesno("Готово",
                                   f"Файл сохранён:\n{path}\n\nОткрыть?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_export_products(self):
        path = self._ask_save("Каталог_товаров", "xlsx")
        if not path:
            return
        try:
            exports.export_products_xlsx(path)
            if messagebox.askyesno("Готово",
                                   f"Файл сохранён:\n{path}\n\nОткрыть?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_export_stock(self):
        path = self._ask_save("Отчёт_остатки", "xlsx")
        if not path:
            return
        try:
            exports.export_stock_report_xlsx(path)
            if messagebox.askyesno("Готово",
                                   f"Файл сохранён:\n{path}\n\nОткрыть?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_download_import_template(self):
        path = self._ask_save("Шаблон_импорта_товаров", "xlsx")
        if not path:
            return
        try:
            exports.generate_import_template(path)
            if messagebox.askyesno("Готово",
                                   f"Шаблон сохранён:\n{path}\n\n"
                                   "Откройте файл, замените примеры на свои товары "
                                   "и загрузите обратно через кнопку «Импорт».\n\nОткрыть сейчас?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_import_products(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Выберите Excel-файл для импорта",
            filetypes=[("Excel файл", "*.xlsx"), ("Все файлы", "*.*")]
        )
        if not path:
            return

        try:
            result = exports.parse_import_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка чтения файла", str(e))
            return

        items = result["items"]
        errors = result["errors"]

        if not items:
            msg = "В файле не найдено товаров для импорта."
            if errors:
                msg += "\n\nОшибки:\n" + "\n".join(errors[:10])
            messagebox.showwarning("Импорт отменён", msg)
            return

        self._import_preview_dialog(items, errors)

    def _import_preview_dialog(self, items, errors):
        win = ctk.CTkToplevel(self)
        win.title("Предпросмотр импорта")
        win.geometry("820x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📥 Предпросмотр импорта товаров",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win,
                     text=f"Найдено товаров: {len(items)}.   "
                          f"Ошибок в файле: {len(errors)}.",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 12), anchor="w")

        existing = db.list_products()
        by_barcode = {p["barcode"]: p for p in existing if p.get("barcode")}
        by_name = {p["name"].lower().strip(): p for p in existing}

        new_count = 0
        update_count = 0
        for it in items:
            if (it.get("barcode") and it["barcode"] in by_barcode) or \
               it["name"].lower().strip() in by_name:
                update_count += 1
            else:
                new_count += 1

        stats_box = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        stats_box.pack(fill="x", padx=24, pady=(0, 12))
        stats_inner = ctk.CTkFrame(stats_box, fg_color="transparent")
        stats_inner.pack(padx=18, pady=14, fill="x")
        ctk.CTkLabel(stats_inner,
                     text=f"➕  Новых товаров: {new_count}",
                     font=("Segoe UI", 13, "bold"),
                     text_color=SUCCESS).pack(side="left", padx=(0, 24))
        ctk.CTkLabel(stats_inner,
                     text=f"✎  Совпадений (можно обновить): {update_count}",
                     font=("Segoe UI", 13, "bold"),
                     text_color=ACCENT).pack(side="left")

        ctk.CTkLabel(win, text="Список товаров из файла",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=24, pady=(0, 4))

        list_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=260)
        list_frame.pack(fill="x", padx=20, pady=(0, 10))

        for it in items[:200]:
            match = (by_barcode.get(it.get("barcode"))
                     or by_name.get(it["name"].lower().strip()))

            row = ctk.CTkFrame(list_frame, fg_color=CARD, corner_radius=6)
            row.pack(fill="x", pady=2)

            badge_text = "✎ обновить" if match else "➕ новый"
            badge_color = ACCENT if match else SUCCESS

            ctk.CTkLabel(row, text=badge_text,
                         font=("Segoe UI", 10, "bold"),
                         text_color=badge_color,
                         width=80).pack(side="left", padx=(10, 4), pady=8)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="x", pady=6)
            ctk.CTkLabel(info, text=it["name"],
                         font=("Segoe UI", 12, "bold"),
                         anchor="w").pack(fill="x")
            details = f"{it['price']:.0f}  ·  {it['stock']} шт."
            if it.get("category"):
                details += f"  ·  {it['category']}"
            if it.get("barcode"):
                details += f"  ·  📊 {it['barcode']}"
            if it.get("prescription"):
                details += "  ·  Rx"
            ctk.CTkLabel(info, text=details,
                         font=("Segoe UI", 10),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x")

        if len(items) > 200:
            ctk.CTkLabel(list_frame,
                         text=f"... и ещё {len(items) - 200} товаров",
                         font=("Segoe UI", 11, "italic"),
                         text_color=TEXT_MUTED).pack(pady=6)

        if errors:
            ctk.CTkLabel(win, text=f"⚠ Ошибки в файле ({len(errors)}):",
                         font=("Segoe UI", 12, "bold"),
                         text_color=WARNING).pack(anchor="w", padx=24, pady=(8, 4))
            err_text = "\n".join(errors[:5])
            if len(errors) > 5:
                err_text += f"\n... и ещё {len(errors) - 5}"
            ctk.CTkLabel(win, text=err_text,
                         font=("Segoe UI", 10),
                         text_color=DANGER,
                         justify="left").pack(anchor="w", padx=24, pady=(0, 4))

        ctk.CTkLabel(win, text="Режим импорта:",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=24, pady=(8, 4))

        mode_var = ctk.StringVar(value="update")
        mode_frame = ctk.CTkFrame(win, fg_color="transparent")
        mode_frame.pack(fill="x", padx=24, pady=(0, 12))
        ctk.CTkRadioButton(mode_frame, value="update", variable=mode_var,
                            text="Обновить совпавшие + добавить новые",
                            font=("Segoe UI", 11)).pack(anchor="w", pady=2)
        ctk.CTkRadioButton(mode_frame, value="add", variable=mode_var,
                            text="Только добавить новые (существующие пропустить)",
                            font=("Segoe UI", 11)).pack(anchor="w", pady=2)

        def submit():
            mode = mode_var.get()
            try:
                stats = exports.import_products(items, mode=mode)
                messagebox.showinfo(
                    "Импорт завершён",
                    f"✓ Добавлено: {stats['added']}\n"
                    f"✓ Обновлено: {stats['updated']}\n"
                    f"✓ Пропущено: {stats['skipped']}",
                    parent=win
                )
                win.destroy()
                self._open_products()
            except Exception as e:
                messagebox.showerror("Ошибка импорта", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="✓ Импортировать", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=submit).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _export_sale_pdf(self, sale_id):
        path = self._ask_save(f"Чек_{sale_id}", "pdf")
        if not path:
            return
        try:
            exports.export_receipt_pdf(sale_id, path)
            if messagebox.askyesno("Готово",
                                   f"Чек сохранён:\n{path}\n\nОткрыть?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _export_prescription_pdf(self, rx_id):
        path = self._ask_save(f"Рецепт_{rx_id}", "pdf")
        if not path:
            return
        try:
            exports.export_prescription_pdf(rx_id, path)
            if messagebox.askyesno("Готово",
                                   f"Рецепт сохранён:\n{path}\n\nОткрыть?"):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _open_backup(self):
        self._set_active("backup")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Резервное копирование",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        ctk.CTkLabel(self.main,
                     text="Создание и восстановление резервных копий базы данных",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 20))

        actions = ctk.CTkFrame(self.main, fg_color="transparent")
        actions.pack(fill="x", padx=24, pady=(0, 16))

        create_card = ctk.CTkFrame(actions, fg_color=CARD, corner_radius=12)
        create_card.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkLabel(create_card, text="💾  Создать резервную копию",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(create_card,
                     text="Сохранит копию базы в папку backups/ рядом с приложением.\n"
                          "Имя файла содержит дату и время создания.",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     justify="left").pack(anchor="w", padx=20, pady=(0, 12))
        ctk.CTkButton(create_card, text="💾 Создать бэкап сейчас",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=self._do_create_backup).pack(fill="x", padx=20, pady=(0, 16))

        restore_card = ctk.CTkFrame(actions, fg_color=CARD, corner_radius=12)
        restore_card.pack(side="left", fill="x", expand=True, padx=(8, 0))

        ctk.CTkLabel(restore_card, text="📁  Восстановить из файла",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(restore_card,
                     text="Восстановит базу из .db-файла, выбранного на компьютере.\n"
                          "Текущая база будет сохранена как страховочная копия.",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     justify="left").pack(anchor="w", padx=20, pady=(0, 12))
        ctk.CTkButton(restore_card, text="📁 Выбрать файл и восстановить",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=WARNING, text_color=WARNING,
                      hover_color="#451a03",
                      command=self._do_restore_browse).pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkLabel(self.main, text="Существующие резервные копии",
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=30, pady=(12, 8))

        self.backups_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.backups_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_backups()

    def _refresh_backups(self):
        for w in self.backups_frame.winfo_children():
            w.destroy()

        items = backup.list_backups()
        if not items:
            empty = ctk.CTkFrame(self.backups_frame, fg_color=CARD, corner_radius=12)
            empty.pack(fill="x", pady=8)
            ctk.CTkLabel(empty,
                         text="📭  Резервных копий пока нет.\n"
                              "Создайте первую кнопкой выше.",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED).pack(padx=20, pady=24)
            return

        for b in items:
            self._backup_row(b)

    def _backup_row(self, b):
        row = ctk.CTkFrame(self.backups_frame, fg_color=CARD, corner_radius=10, height=78)
        row.pack(fill="x", pady=4)
        row.pack_propagate(False)

        is_safety = b["name"].startswith("pre_restore_")
        icon_color = WARNING if is_safety else SUCCESS
        icon_text = "🛡" if is_safety else "💾"

        ctk.CTkLabel(row, text=icon_text,
                     font=("Segoe UI", 24),
                     text_color=icon_color,
                     width=60).pack(side="left", padx=(14, 4))

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", expand=True, fill="both", pady=12)

        prefix = "Страховочная копия — " if is_safety else ""
        ctk.CTkLabel(info, text=f"{prefix}{b['name']}",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ctk.CTkLabel(info,
                     text=f"📅 {b['mtime'].strftime('%d.%m.%Y %H:%M:%S')}   ·   "
                          f"📦 {backup.format_size(b['size'])}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w", pady=(2, 0))

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(side="right", padx=14)
        ctk.CTkButton(btns, text="↺ Восстановить", width=130, height=32,
                      font=("Segoe UI", 11, "bold"),
                      fg_color="transparent", border_width=1,
                      border_color=WARNING, text_color=WARNING,
                      hover_color="#451a03",
                      command=lambda p=b["path"]: self._do_restore(p)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="💾 Сохранить как...", width=140, height=32,
                      font=("Segoe UI", 11),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda p=b["path"], n=b["name"]: self._do_export_backup(p, n)
                      ).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="🗑", width=36, height=32,
                      font=("Segoe UI", 13),
                      fg_color="transparent", hover_color="#7f1d1d",
                      text_color=DANGER,
                      command=lambda p=b["path"], n=b["name"]: self._do_delete_backup(p, n)
                      ).pack(side="left", padx=2)

    def _do_create_backup(self):
        try:
            path = backup.create_backup()
            messagebox.showinfo("Готово",
                                f"Резервная копия создана:\n{path}")
            self._refresh_backups()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_restore_browse(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Выберите файл резервной копии",
            filetypes=[("База данных", "*.db"), ("Все файлы", "*.*")]
        )
        if not path:
            return
        self._do_restore(path)

    def _do_restore(self, path):
        confirm = messagebox.askyesno(
            "Подтверждение восстановления",
            f"Восстановить базу из файла:\n{os.path.basename(path)}?\n\n"
            f"⚠ ВСЕ ТЕКУЩИЕ ДАННЫЕ БУДУТ ЗАМЕНЕНЫ.\n"
            f"(Перед заменой создастся страховочная копия.)\n\n"
            f"После восстановления приложение закроется — запустите его заново."
        )
        if not confirm:
            return

        try:
            backup.restore_from(path)
            messagebox.showinfo(
                "Готово",
                "База восстановлена.\n\nПриложение сейчас закроется. "
                "Запустите его заново, чтобы увидеть восстановленные данные."
            )
            self.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка восстановления", str(e))

    def _do_export_backup(self, src_path, src_name):
        target = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".db",
            filetypes=[("База данных", "*.db")],
            initialfile=src_name
        )
        if not target:
            return
        try:
            import shutil
            shutil.copy2(src_path, target)
            messagebox.showinfo("Готово", f"Копия сохранена:\n{target}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _do_delete_backup(self, path, name):
        if not messagebox.askyesno("Удалить",
                                   f"Удалить резервную копию?\n{name}"):
            return
        try:
            backup.delete_backup(path)
            self._refresh_backups()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    # ==================== ПОСТАВЩИКИ ====================

    def _open_suppliers(self):
        self._set_active("suppliers")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Поставщики",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="+ Новый поставщик",
                      height=38, width=180,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=lambda: self._supplier_form(None)
                      ).pack(side="right")
        ctk.CTkLabel(self.main,
                     text="Справочник поставщиков лекарственных препаратов",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 16))

        self.suppliers_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.suppliers_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._refresh_suppliers()

    def _refresh_suppliers(self):
        for w in self.suppliers_frame.winfo_children():
            w.destroy()

        suppliers = db.list_suppliers(include_inactive=True)
        if not suppliers:
            empty = ctk.CTkFrame(self.suppliers_frame, fg_color=CARD, corner_radius=12)
            empty.pack(fill="x", pady=20)
            ctk.CTkLabel(empty, text="🏭  Поставщиков пока нет",
                         font=("Segoe UI", 16, "bold")).pack(pady=(20, 4))
            ctk.CTkLabel(empty,
                         text="Добавьте первого поставщика кнопкой выше",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(pady=(0, 20))
            return

        for s in suppliers:
            self._supplier_row(s)

    def _supplier_row(self, s):
        is_active = s.get("is_active", 1) == 1
        row = ctk.CTkFrame(self.suppliers_frame, fg_color=CARD, corner_radius=10)
        row.pack(fill="x", pady=4)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))

        name_color = "#cbd5e1" if is_active else TEXT_MUTED
        ctk.CTkLabel(head, text=f"🏭 {s['name']}",
                     font=("Segoe UI", 15, "bold"),
                     text_color=name_color).pack(side="left")
        if not is_active:
            ctk.CTkLabel(head, text="  (архив)",
                         font=("Segoe UI", 11),
                         text_color=DANGER).pack(side="left")

        stats = db.supplier_stats(s["id"])
        if stats["orders_count"]:
            currency = db.get_setting("currency", "₽")
            ctk.CTkLabel(head,
                         text=f"📋 {stats['orders_count']} заявок  ·  💰 {stats['total_spent']:,.0f} {currency}",
                         font=("Segoe UI", 11),
                         text_color=SUCCESS).pack(side="right", padx=(0, 8))

        info_lines = []
        if s.get("contact_person"):
            info_lines.append(f"👤 {s['contact_person']}")
        if s.get("phone"):
            info_lines.append(f"📞 {s['phone']}")
        if s.get("email"):
            info_lines.append(f"✉ {s['email']}")
        if s.get("inn"):
            info_lines.append(f"ИНН: {s['inn']}")
        if info_lines:
            ctk.CTkLabel(row, text="   ·   ".join(info_lines),
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", padx=18)

        if s.get("address"):
            ctk.CTkLabel(row, text=f"📍 {s['address']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", padx=18, pady=(2, 0))

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(fill="x", padx=14, pady=(8, 10))

        ctk.CTkButton(btns, text="✎ Редактировать", width=130, height=30,
                      font=("Segoe UI", 11),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda sid=s["id"]: self._supplier_form(sid)
                      ).pack(side="left", padx=2)
        if is_active:
            ctk.CTkButton(btns, text="📋 Создать заявку", width=140, height=30,
                          font=("Segoe UI", 11),
                          fg_color="transparent", border_width=1,
                          border_color=SUCCESS, text_color=SUCCESS,
                          hover_color="#064e3b",
                          command=lambda sid=s["id"]: self._order_create_dialog(sid)
                          ).pack(side="left", padx=2)
            ctk.CTkButton(btns, text="🗑", width=36, height=30,
                          font=("Segoe UI", 13),
                          fg_color="transparent", hover_color="#7f1d1d",
                          text_color=DANGER,
                          command=lambda sid=s["id"], n=s["name"]: self._delete_supplier(sid, n)
                          ).pack(side="left", padx=2)

    def _supplier_form(self, supplier_id):
        editing = supplier_id is not None
        data = db.get_supplier(supplier_id) if editing else {}

        win = ctk.CTkToplevel(self)
        win.title("Поставщик")
        win.geometry("520x600")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win,
                     text="Редактирование поставщика" if editing else "Новый поставщик",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 16), anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        fields = {}
        for key, label, placeholder in [
            ("name", "Название организации *", "ООО Фармимпорт"),
            ("contact_person", "Контактное лицо", "Петров П.П."),
            ("phone", "Телефон", "+7 495 123-45-67"),
            ("email", "Email", "info@example.ru"),
            ("inn", "ИНН", "7701234567"),
            ("address", "Адрес", "г. Москва, ул. ..."),
            ("notes", "Примечания", "Условия поставки, скидки..."),
        ]:
            ctk.CTkLabel(scroll, text=label,
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w")
            e = ctk.CTkEntry(scroll, height=36, font=("Segoe UI", 12),
                             placeholder_text=placeholder)
            e.pack(fill="x", pady=(2, 10))
            if editing and data.get(key):
                e.insert(0, data[key])
            fields[key] = e

        def save():
            payload = {k: e.get().strip() for k, e in fields.items()}
            if not payload["name"]:
                messagebox.showwarning("Внимание",
                                       "Название обязательно",
                                       parent=win)
                return
            try:
                if editing:
                    db.update_supplier(supplier_id, payload)
                else:
                    db.add_supplier(payload)
                win.destroy()
                self._refresh_suppliers()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="Сохранить", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _delete_supplier(self, sid, name):
        if not messagebox.askyesno("Удалить",
                                   f"Удалить поставщика «{name}»?\n\n"
                                   "Если по нему есть заявки — он будет переведён в архив."):
            return
        try:
            db.delete_supplier(sid)
            self._refresh_suppliers()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    # ==================== ЗАЯВКИ ====================

    def _open_orders(self):
        self._set_active("orders")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Заявки поставщикам",
                     font=("Segoe UI", 26, "bold")).pack(side="left")

        btns_head = ctk.CTkFrame(head, fg_color="transparent")
        btns_head.pack(side="right")
        ctk.CTkButton(btns_head, text="🤖 Автозаявка",
                      height=38, width=150,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=PURPLE, hover_color="#7e22ce",
                      command=self._auto_order_dialog
                      ).pack(side="left", padx=4)
        ctk.CTkButton(btns_head, text="+ Новая заявка",
                      height=38, width=150,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=lambda: self._order_create_dialog(None)
                      ).pack(side="left", padx=4)

        ctk.CTkLabel(self.main,
                     text="Заявки на пополнение запасов и приёмка товара",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 12))

        stats = db.orders_stats()
        currency = db.get_setting("currency", "₽")
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(0, 14))
        for i, (val, label, color) in enumerate([
            (str(stats["draft"]),    "Черновики",         TEXT_MUTED),
            (str(stats["sent"]),     "Отправлено",        ACCENT),
            (str(stats["partial"]),  "Частично получено", WARNING),
            (str(stats["received"]), "Получено полностью", SUCCESS),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=4, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=val, font=("Segoe UI", 22, "bold"),
                         text_color=color).pack(anchor="w", padx=18, pady=(10, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=18)

        self.orders_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.orders_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._refresh_orders()

    def _refresh_orders(self):
        for w in self.orders_frame.winfo_children():
            w.destroy()

        orders = db.list_purchase_orders()
        if not orders:
            ctk.CTkLabel(self.orders_frame,
                         text="📋  Заявок пока нет.\n"
                              "Создайте первую заявку или используйте автозаявку для товаров с низким остатком.",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED,
                         justify="center").pack(pady=60)
            return

        for o in orders:
            self._order_row(o)

    def _order_row(self, o):
        currency = db.get_setting("currency", "₽")

        status_info = {
            "draft":     ("📝 ЧЕРНОВИК",       TEXT_MUTED),
            "sent":      ("📤 ОТПРАВЛЕНА",     ACCENT),
            "partial":   ("📦 ЧАСТИЧНО ПОЛУЧЕНА", WARNING),
            "received":  ("✓ ПОЛУЧЕНА",        SUCCESS),
            "cancelled": ("✕ ОТМЕНЕНА",        DANGER),
        }
        status_text, status_color = status_info.get(o["status"], (o["status"], TEXT_MUTED))

        row = ctk.CTkFrame(self.orders_frame, fg_color=CARD, corner_radius=10)
        row.pack(fill="x", pady=4)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))

        ctk.CTkLabel(head, text=f"Заявка #{o['id']}",
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(head, text=f"   {status_text}",
                     font=("Segoe UI", 11, "bold"),
                     text_color=status_color).pack(side="left")

        ctk.CTkLabel(head, text=f"{o['total']:,.2f} {currency}",
                     font=("Segoe UI", 16, "bold"),
                     text_color=SUCCESS).pack(side="right")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(fill="x", padx=18, pady=(2, 4))
        dt = o["created_at"][:16].replace("T", " ")
        ctk.CTkLabel(info,
                     text=f"🏭 {o['supplier_name']}   ·   📅 {dt}   ·   👤 {o['user_name']}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(anchor="w")

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(fill="x", padx=14, pady=(4, 10))

        ctk.CTkButton(btns, text="👁 Открыть", width=110, height=30,
                      font=("Segoe UI", 11),
                      fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT,
                      hover_color="#1e3a8a",
                      command=lambda oid=o["id"]: self._order_view(oid)
                      ).pack(side="left", padx=2)

        if o["status"] == "draft":
            ctk.CTkButton(btns, text="📤 Отправить", width=120, height=30,
                          font=("Segoe UI", 11),
                          fg_color=SUCCESS, hover_color="#059669",
                          command=lambda oid=o["id"]: self._order_send(oid)
                          ).pack(side="left", padx=2)

        if o["status"] in ("sent", "partial"):
            ctk.CTkButton(btns, text="📦 Приёмка", width=110, height=30,
                          font=("Segoe UI", 11, "bold"),
                          fg_color=WARNING, hover_color="#d97706",
                          text_color="#1f1402",
                          command=lambda oid=o["id"]: self._order_view(oid)
                          ).pack(side="left", padx=2)

        if o["status"] in ("draft", "cancelled"):
            ctk.CTkButton(btns, text="🗑", width=36, height=30,
                          font=("Segoe UI", 13),
                          fg_color="transparent", hover_color="#7f1d1d",
                          text_color=DANGER,
                          command=lambda oid=o["id"]: self._order_delete(oid)
                          ).pack(side="left", padx=2)

    def _order_send(self, oid):
        if not messagebox.askyesno("Отправить",
                                    "Отправить заявку поставщику?\n\n"
                                    "После отправки заявку нельзя будет изменить."):
            return
        try:
            db.update_order_status(oid, "sent")
            self._refresh_orders()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _order_delete(self, oid):
        if not messagebox.askyesno("Удалить", f"Удалить заявку #{oid}?"):
            return
        try:
            db.delete_purchase_order(oid)
            self._refresh_orders()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _order_view(self, oid):
        data = db.get_purchase_order(oid)
        if not data:
            return
        order = data["order"]
        items = data["items"]
        currency = db.get_setting("currency", "₽")

        win = ctk.CTkToplevel(self)
        win.title(f"Заявка #{oid}")
        win.geometry("760x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        head = ctk.CTkFrame(win, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(head, text=f"Заявка #{oid}",
                     font=("Segoe UI", 22, "bold")).pack(side="left")

        status_info = {
            "draft":     ("📝 ЧЕРНОВИК",       TEXT_MUTED),
            "sent":      ("📤 ОТПРАВЛЕНА",     ACCENT),
            "partial":   ("📦 ЧАСТИЧНО",       WARNING),
            "received":  ("✓ ПОЛУЧЕНА",        SUCCESS),
            "cancelled": ("✕ ОТМЕНЕНА",        DANGER),
        }
        st_text, st_color = status_info.get(order["status"], (order["status"], TEXT_MUTED))
        ctk.CTkLabel(head, text=st_text,
                     font=("Segoe UI", 12, "bold"),
                     text_color=st_color).pack(side="right")

        info_card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        info_card.pack(fill="x", padx=24, pady=(8, 14))
        ctk.CTkLabel(info_card,
                     text=f"🏭 Поставщик: {order['supplier_name']}",
                     font=("Segoe UI", 13, "bold"),
                     anchor="w").pack(fill="x", padx=14, pady=(10, 2))
        ctk.CTkLabel(info_card,
                     text=f"👤 Оформил: {order['user_name']}   ·   "
                          f"📅 Создана: {order['created_at'][:16].replace('T', ' ')}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", padx=14, pady=(0, 10))
        if order.get("notes"):
            ctk.CTkLabel(info_card,
                         text=f"📝 {order['notes']}",
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED,
                         anchor="w", wraplength=680, justify="left").pack(fill="x", padx=14, pady=(0, 10))

        can_receive = order["status"] in ("sent", "partial")

        ctk.CTkLabel(win,
                     text="Состав заявки" + ("  (укажите принятое количество)" if can_receive else ""),
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=24, pady=(4, 6))

        items_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=300)
        items_frame.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        qty_vars = {}
        for it in items:
            card = ctk.CTkFrame(items_frame, fg_color=CARD, corner_radius=8)
            card.pack(fill="x", pady=3)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(top, text=it["product_name"],
                         font=("Segoe UI", 13, "bold"),
                         anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(top,
                         text=f"{it['quantity']*it['price']:,.0f} {currency}",
                         font=("Segoe UI", 12),
                         text_color=SUCCESS).pack(side="right")

            bottom = ctk.CTkFrame(card, fg_color="transparent")
            bottom.pack(fill="x", padx=14, pady=(0, 10))

            remaining = it["quantity"] - it["received_qty"]
            info_text = f"Заказано: {it['quantity']} шт.  ·  Цена: {it['price']:.0f} {currency}/шт"
            if it["received_qty"] > 0:
                info_text += f"  ·  Принято: {it['received_qty']} шт."
            if can_receive and remaining > 0:
                info_text += f"  ·  Осталось принять: {remaining} шт."

            ctk.CTkLabel(bottom, text=info_text,
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(side="left")

            if can_receive and remaining > 0:
                qty_var = ctk.StringVar(value="0")
                qty_vars[it["product_id"]] = (qty_var, remaining)

                qty_box = ctk.CTkFrame(bottom, fg_color="transparent")
                qty_box.pack(side="right")

                def make_handler(var, max_v, delta):
                    def handler():
                        try:
                            v = int(var.get() or 0)
                        except ValueError:
                            v = 0
                        v += delta
                        v = max(0, min(max_v, v))
                        var.set(str(v))
                    return handler

                def make_full(var, max_v):
                    def handler():
                        var.set(str(max_v))
                    return handler

                ctk.CTkButton(qty_box, text="−", width=28, height=28,
                              font=("Segoe UI", 14),
                              command=make_handler(qty_var, remaining, -1)
                              ).pack(side="left")
                e = ctk.CTkEntry(qty_box, textvariable=qty_var, width=50,
                                 height=28, justify="center")
                e.pack(side="left", padx=2)
                ctk.CTkButton(qty_box, text="+", width=28, height=28,
                              font=("Segoe UI", 14),
                              command=make_handler(qty_var, remaining, 1)
                              ).pack(side="left")
                ctk.CTkButton(qty_box, text="всё", width=42, height=28,
                              font=("Segoe UI", 10),
                              fg_color=SUCCESS,
                              command=make_full(qty_var, remaining)
                              ).pack(side="left", padx=(4, 0))

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(8, 20))

        if can_receive and qty_vars:
            def submit_receive():
                received = []
                for pid, (var, _) in qty_vars.items():
                    try:
                        q = int(var.get() or 0)
                    except ValueError:
                        q = 0
                    if q > 0:
                        received.append({"product_id": pid, "quantity": q})

                if not received:
                    messagebox.showwarning("Внимание",
                                           "Не указано количество ни по одной позиции",
                                           parent=win)
                    return

                if not messagebox.askyesno("Подтверждение",
                                           "Оформить приёмку? Товар поступит на склад.",
                                           parent=win):
                    return

                try:
                    new_status = db.receive_order_items(oid, received)
                    msg = ("✓ Заявка получена полностью"
                           if new_status == "received"
                           else "📦 Частичная приёмка оформлена")
                    messagebox.showinfo("Готово", msg, parent=win)
                    win.destroy()
                    self._refresh_orders()
                except Exception as e:
                    messagebox.showerror("Ошибка", str(e), parent=win)

            ctk.CTkButton(btns, text="📦 Оформить приёмку",
                          height=42, font=("Segoe UI", 13, "bold"),
                          fg_color=WARNING, hover_color="#d97706",
                          text_color="#1f1402",
                          command=submit_receive).pack(side="right", padx=(8, 0))

        ctk.CTkButton(btns, text="Закрыть",
                      height=42, font=("Segoe UI", 13),
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _order_create_dialog(self, supplier_id=None, prefill_items=None):
        suppliers = db.list_suppliers()
        if not suppliers:
            messagebox.showwarning("Внимание",
                                   "Сначала добавьте хотя бы одного поставщика")
            self._open_suppliers()
            return

        products = db.list_products()
        if not products:
            messagebox.showwarning("Внимание", "В каталоге нет товаров")
            return

        win = ctk.CTkToplevel(self)
        win.title("Новая заявка")
        win.geometry("780x680")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="📋  Новая заявка поставщику",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 12), anchor="w")

        top = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        top.pack(fill="x", padx=24, pady=(0, 12))
        top_inner = ctk.CTkFrame(top, fg_color="transparent")
        top_inner.pack(fill="x", padx=14, pady=12)

        ctk.CTkLabel(top_inner, text="Поставщик:",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left", padx=(0, 8))

        supplier_map = {s["name"]: s["id"] for s in suppliers}
        default_supplier = suppliers[0]["name"]
        if supplier_id:
            for s in suppliers:
                if s["id"] == supplier_id:
                    default_supplier = s["name"]
                    break

        supplier_var = ctk.StringVar(value=default_supplier)
        ctk.CTkOptionMenu(top_inner, variable=supplier_var,
                          values=list(supplier_map.keys()),
                          fg_color=BG_DARK, button_color=ACCENT,
                          height=34, width=280,
                          font=("Segoe UI", 12),
                          dropdown_font=("Segoe UI", 12)).pack(side="left")

        ctk.CTkLabel(win, text="Состав заявки",
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=24, pady=(4, 6))

        cart = []
        cart_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=280)
        cart_frame.pack(fill="x", padx=20, pady=(0, 8))

        total_label = ctk.CTkLabel(win, text="Итого: 0 ₽",
                                    font=("Segoe UI", 14, "bold"),
                                    text_color=SUCCESS)

        def refresh_cart():
            for w in cart_frame.winfo_children():
                w.destroy()
            currency = db.get_setting("currency", "₽")
            if not cart:
                ctk.CTkLabel(cart_frame,
                             text="В заявке пока нет товаров.\n"
                                  "Используйте поиск ниже, чтобы добавить позиции.",
                             font=("Segoe UI", 12),
                             text_color=TEXT_MUTED,
                             justify="center").pack(pady=30)
                total_label.configure(text=f"Итого: 0 {currency}")
                return

            total = 0
            for i, item in enumerate(cart):
                product = next(p for p in products if p["id"] == item["product_id"])
                line = item["quantity"] * item["price"]
                total += line

                row = ctk.CTkFrame(cart_frame, fg_color=CARD, corner_radius=8)
                row.pack(fill="x", pady=3)

                top_row = ctk.CTkFrame(row, fg_color="transparent")
                top_row.pack(fill="x", padx=12, pady=(8, 2))
                ctk.CTkLabel(top_row, text=product["name"],
                             font=("Segoe UI", 12, "bold"),
                             anchor="w").pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(top_row, text=f"{line:,.0f} {currency}",
                             font=("Segoe UI", 12),
                             text_color=SUCCESS).pack(side="right")

                bot_row = ctk.CTkFrame(row, fg_color="transparent")
                bot_row.pack(fill="x", padx=12, pady=(0, 8))
                ctk.CTkLabel(bot_row,
                             text=f"Остаток: {product['stock']} шт.   ·   "
                                  f"Количество:",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED).pack(side="left")

                qty_var = ctk.StringVar(value=str(item["quantity"]))
                price_var = ctk.StringVar(value=f"{item['price']:.2f}")

                def make_qty_change(idx, var):
                    def handler(*args):
                        try:
                            cart[idx]["quantity"] = max(1, int(var.get() or 1))
                        except ValueError:
                            pass
                        refresh_cart()
                    return handler

                def make_price_change(idx, var):
                    def handler(*args):
                        try:
                            cart[idx]["price"] = max(0, float(var.get() or 0))
                        except ValueError:
                            pass
                    return handler

                qty_entry = ctk.CTkEntry(bot_row, textvariable=qty_var,
                                          width=60, height=28, justify="center")
                qty_entry.pack(side="left", padx=4)
                qty_var.trace_add("write", make_qty_change(i, qty_var))

                ctk.CTkLabel(bot_row, text=" × Цена:",
                             font=("Segoe UI", 11),
                             text_color=TEXT_MUTED).pack(side="left")
                price_entry = ctk.CTkEntry(bot_row, textvariable=price_var,
                                            width=80, height=28, justify="center")
                price_entry.pack(side="left", padx=4)
                price_var.trace_add("write", make_price_change(i, price_var))

                def make_remove(idx):
                    def handler():
                        cart.pop(idx)
                        refresh_cart()
                    return handler

                ctk.CTkButton(bot_row, text="✕", width=28, height=28,
                              font=("Segoe UI", 13),
                              fg_color="transparent", hover_color="#7f1d1d",
                              text_color=DANGER,
                              command=make_remove(i)).pack(side="right")

            total_label.configure(text=f"Итого: {total:,.2f} {currency}")

        if prefill_items:
            for it in prefill_items:
                cart.append({
                    "product_id": it["product_id"],
                    "quantity": it["suggested_qty"],
                    "price": it["price"] * 0.7,
                })

        add_box = ctk.CTkFrame(win, fg_color=CARD, corner_radius=10)
        add_box.pack(fill="x", padx=24, pady=(4, 8))

        product_var = ctk.StringVar()
        product_names = [p["name"] for p in products]

        def add_to_cart():
            name = product_var.get()
            if not name:
                return
            product = next((p for p in products if p["name"] == name), None)
            if not product:
                return
            for it in cart:
                if it["product_id"] == product["id"]:
                    it["quantity"] += 10
                    refresh_cart()
                    return
            cart.append({
                "product_id": product["id"],
                "quantity": 10,
                "price": product["price"] * 0.7,
            })
            refresh_cart()

        ctk.CTkLabel(add_box, text="Добавить товар:",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(side="left", padx=(14, 8), pady=12)
        ctk.CTkOptionMenu(add_box, variable=product_var,
                          values=product_names,
                          fg_color=BG_DARK, button_color=ACCENT,
                          height=34, width=380,
                          font=("Segoe UI", 11),
                          dropdown_font=("Segoe UI", 11)).pack(side="left", padx=4, pady=12)
        ctk.CTkButton(add_box, text="+ Добавить", width=110, height=34,
                      font=("Segoe UI", 11, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=add_to_cart).pack(side="left", padx=4, pady=12)

        total_label.pack(anchor="e", padx=24, pady=(4, 0))

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(8, 20))

        def submit():
            if not cart:
                messagebox.showwarning("Внимание",
                                       "Добавьте хотя бы один товар",
                                       parent=win)
                return
            try:
                supplier_id_chosen = supplier_map[supplier_var.get()]
                items_payload = [
                    {"product_id": it["product_id"],
                     "quantity": it["quantity"],
                     "price": it["price"]}
                    for it in cart
                ]
                db.create_purchase_order(supplier_id_chosen, self.user["id"],
                                          items_payload)
                messagebox.showinfo("Готово", "Заявка создана в статусе «Черновик»",
                                    parent=win)
                win.destroy()
                self._open_orders()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        ctk.CTkButton(btns, text="✓ Создать заявку",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=submit).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

        refresh_cart()

    def _auto_order_dialog(self):
        suggestions = db.auto_replenishment_suggestions(threshold=5, target_qty=20)
        if not suggestions:
            messagebox.showinfo("Автозаявка",
                                "Все товары в достаточном количестве.\n"
                                "Автозаявка не нужна.")
            return
        suppliers = db.list_suppliers()
        if not suppliers:
            messagebox.showwarning("Внимание",
                                   "Сначала добавьте хотя бы одного поставщика")
            self._open_suppliers()
            return

        if not messagebox.askyesno(
            "Автозаявка",
            f"Найдено {len(suggestions)} товаров с низким остатком.\n\n"
            "Создать черновик заявки?\n"
            "Цены установятся как 70% от розничной — отредактируйте перед отправкой."
        ):
            return

        self._order_create_dialog(supplier_id=None, prefill_items=suggestions)

    # ==================== ПАРТИИ ====================

    def _open_batches(self):
        self._set_active("batches")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Партии товаров",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkButton(head, text="+ Новая партия",
                      height=38, width=160,
                      font=("Segoe UI", 12, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=self._batch_add_dialog
                      ).pack(side="right")

        ctk.CTkLabel(self.main,
                     text="Учёт партий с разными сериями, сроками годности и закупочными ценами. "
                          "При продаже автоматически списывается партия с ближайшим сроком (FIFO).",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED,
                     wraplength=900,
                     justify="left").pack(anchor="w", padx=30, pady=(0, 14))

        stats = db.batches_stats()
        currency = db.get_setting("currency", "₽")
        cards = ctk.CTkFrame(self.main, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=(0, 14))
        for i, (val, label, color) in enumerate([
            (str(stats["total_batches"]),
             "Активных партий", ACCENT),
            (str(stats["expiring_soon"]),
             "Скоро истечёт (≤30 дн.)", WARNING),
            (str(stats["expired_batches"]),
             f"Просрочено ({stats['expired_qty']} шт.)", DANGER),
            (f"{stats['total_value']:,.0f} {currency}",
             "Стоимость остатков", SUCCESS),
        ]):
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=10, height=80)
            card.grid(row=0, column=i, padx=4, sticky="ew")
            cards.columnconfigure(i, weight=1)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=val, font=("Segoe UI", 20, "bold"),
                         text_color=color).pack(anchor="w", padx=18, pady=(10, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(anchor="w", padx=18)

        filters = ctk.CTkFrame(self.main, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 10))

        self.batch_filter_var = ctk.StringVar(value="all")
        for label, value in [
            ("Все партии", "all"),
            ("⚠ Истекающие (≤30 дн.)", "expiring"),
            ("❌ Просроченные", "expired"),
            ("✓ Действующие", "available"),
        ]:
            ctk.CTkRadioButton(filters, text=label,
                               variable=self.batch_filter_var, value=value,
                               command=self._refresh_batches,
                               font=("Segoe UI", 11)).pack(side="left", padx=8)

        self.batches_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.batches_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._refresh_batches()

    def _refresh_batches(self):
        for w in self.batches_frame.winfo_children():
            w.destroy()

        flt = self.batch_filter_var.get() if hasattr(self, "batch_filter_var") else "all"
        if flt == "expiring":
            batches = db.list_batches(only_expiring=True)
        elif flt == "available":
            batches = db.list_batches(only_available=True)
        else:
            batches = db.list_batches()
            if flt == "expired":
                from datetime import date
                today_s = date.today().isoformat()
                batches = [b for b in batches
                           if b["quantity"] > 0
                           and b.get("expiry_date") and b["expiry_date"] < today_s]

        if not batches:
            ctk.CTkLabel(self.batches_frame,
                         text="🧪  Партий не найдено по выбранному фильтру.",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED).pack(pady=60)
            return

        for b in batches:
            self._batch_row(b)

    def _batch_row(self, b):
        from datetime import date
        today_s = date.today().isoformat()

        is_empty = b["quantity"] == 0
        is_expired = b.get("expiry_date") and b["expiry_date"] < today_s and b["quantity"] > 0
        is_expiring = (b.get("expiry_date") and
                       today_s <= b["expiry_date"] <=
                       (date.today().replace(day=1).isoformat()[:8] + "30") and
                       b["quantity"] > 0)

        row = ctk.CTkFrame(self.batches_frame, fg_color=CARD, corner_radius=10)
        row.pack(fill="x", pady=4)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(10, 4))

        ctk.CTkLabel(head, text=f"🧪 {b['product_name']}",
                     font=("Segoe UI", 14, "bold")).pack(side="left")

        if is_expired:
            badge_text = "❌ ПРОСРОЧЕНО"
            badge_color = DANGER
        elif is_empty:
            badge_text = "✓ ИСЧЕРПАНА"
            badge_color = TEXT_MUTED
        elif b.get("expiry_date") and b["expiry_date"] <= (
            __import__("datetime").datetime.now().date().replace(day=1).isoformat()):
            badge_text = "⚠ СКОРО ИСТЕЧЁТ"
            badge_color = WARNING
        else:
            badge_text = "✓ ДЕЙСТВУЕТ"
            badge_color = SUCCESS

        ctk.CTkLabel(head, text="   " + badge_text,
                     font=("Segoe UI", 11, "bold"),
                     text_color=badge_color).pack(side="left")

        qty_color = DANGER if is_empty else SUCCESS
        ctk.CTkLabel(head, text=f"{b['quantity']} / {b['initial_qty']} шт.",
                     font=("Segoe UI", 14, "bold"),
                     text_color=qty_color).pack(side="right")

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(fill="x", padx=18, pady=(0, 4))

        parts = []
        if b.get("series"):
            parts.append(f"📦 Серия: {b['series']}")
        if b.get("expiry_date"):
            parts.append(f"📅 До: {b['expiry_date']}")
        if b.get("purchase_price"):
            parts.append(f"💰 Закуп.: {b['purchase_price']:.0f}")
        if b.get("supplier_name"):
            parts.append(f"🏭 {b['supplier_name']}")

        ctk.CTkLabel(info, text="   ·   ".join(parts),
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED,
                     anchor="w").pack(anchor="w")

        rcv = b["received_at"][:10] if b.get("received_at") else "—"
        ctk.CTkLabel(info, text=f"Поступила: {rcv}",
                     font=("Segoe UI", 10),
                     text_color=TEXT_MUTED).pack(anchor="w")

        if b.get("notes"):
            ctk.CTkLabel(row, text=f"📝 {b['notes']}",
                         font=("Segoe UI", 10),
                         text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", padx=18)

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(fill="x", padx=14, pady=(6, 10))

        if not is_empty:
            ctk.CTkButton(btns, text="✎ Редактировать", width=130, height=30,
                          font=("Segoe UI", 11),
                          fg_color="transparent", border_width=1,
                          border_color=ACCENT, text_color=ACCENT,
                          hover_color="#1e3a8a",
                          command=lambda bid=b["id"]: self._batch_edit_dialog(bid)
                          ).pack(side="left", padx=2)
            ctk.CTkButton(btns, text="🗑 Списать", width=110, height=30,
                          font=("Segoe UI", 11),
                          fg_color="transparent", border_width=1,
                          border_color=DANGER, text_color=DANGER,
                          hover_color="#7f1d1d",
                          command=lambda bid=b["id"]: self._batch_writeoff(bid)
                          ).pack(side="left", padx=2)

    def _batch_add_dialog(self):
        products = db.list_products()
        if not products:
            messagebox.showwarning("Внимание", "Сначала добавьте товары в каталог")
            return

        win = ctk.CTkToplevel(self)
        win.title("Новая партия")
        win.geometry("520x540")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🧪 Новая партия товара",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 16), anchor="w")

        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        ctk.CTkLabel(body, text="Товар *",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        product_var = ctk.StringVar(value=products[0]["name"])
        product_map = {p["name"]: p["id"] for p in products}
        ctk.CTkOptionMenu(body, variable=product_var,
                          values=list(product_map.keys()),
                          fg_color=CARD, button_color=ACCENT,
                          height=36,
                          font=("Segoe UI", 12),
                          dropdown_font=("Segoe UI", 12)).pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(body, text="Серия партии",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_series = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12),
                                 placeholder_text="например, 240517-01")
        e_series.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(body, text="Количество *",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_qty = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12),
                              placeholder_text="50")
        e_qty.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(body, text="Закупочная цена за единицу *",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_price = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12),
                                placeholder_text="80.00")
        e_price.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(body, text="Срок годности (ГГГГ-ММ-ДД) *",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_expiry = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12),
                                 placeholder_text="2027-12-31")
        e_expiry.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(body, text="Поставщик",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        suppliers = db.list_suppliers()
        supplier_options = ["— не указан —"] + [s["name"] for s in suppliers]
        supplier_var = ctk.StringVar(value=supplier_options[0])
        ctk.CTkOptionMenu(body, variable=supplier_var,
                          values=supplier_options,
                          fg_color=CARD, button_color=ACCENT,
                          height=36,
                          font=("Segoe UI", 12),
                          dropdown_font=("Segoe UI", 12)).pack(fill="x", pady=(2, 12))

        def save():
            try:
                qty = int(e_qty.get())
                if qty <= 0:
                    raise ValueError("Количество должно быть положительным")
            except ValueError:
                messagebox.showwarning("Внимание",
                                       "Введите корректное количество (целое число)",
                                       parent=win)
                return
            try:
                price = float(e_price.get())
                if price < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Внимание",
                                       "Введите корректную цену",
                                       parent=win)
                return

            expiry = e_expiry.get().strip()
            if expiry:
                try:
                    from datetime import datetime as dt
                    dt.strptime(expiry, "%Y-%m-%d")
                except ValueError:
                    messagebox.showwarning("Внимание",
                                           "Дата должна быть в формате ГГГГ-ММ-ДД",
                                           parent=win)
                    return

            supplier_id = None
            if supplier_var.get() != supplier_options[0]:
                for s in suppliers:
                    if s["name"] == supplier_var.get():
                        supplier_id = s["id"]
                        break

            try:
                db.add_batch(
                    product_id=product_map[product_var.get()],
                    series=e_series.get().strip() or None,
                    quantity=qty,
                    purchase_price=price,
                    expiry_date=expiry or None,
                    supplier_id=supplier_id,
                )
                win.destroy()
                self._refresh_batches()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="✓ Добавить партию", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=SUCCESS, hover_color="#059669",
                      command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _batch_edit_dialog(self, batch_id):
        batch = db.get_batch(batch_id)
        if not batch:
            return

        win = ctk.CTkToplevel(self)
        win.title("Редактирование партии")
        win.geometry("520x460")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text=f"🧪 Партия #{batch_id}",
                     font=("Segoe UI", 20, "bold")).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(win,
                     text=f"{batch['product_name']}   ·   "
                          f"Остаток: {batch['quantity']} / {batch['initial_qty']} шт.",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(padx=24, pady=(0, 14), anchor="w")

        body = ctk.CTkFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 14))

        ctk.CTkLabel(body, text="Серия",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_series = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12))
        e_series.pack(fill="x", pady=(2, 12))
        if batch.get("series"):
            e_series.insert(0, batch["series"])

        ctk.CTkLabel(body, text="Срок годности (ГГГГ-ММ-ДД)",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_expiry = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12))
        e_expiry.pack(fill="x", pady=(2, 12))
        if batch.get("expiry_date"):
            e_expiry.insert(0, batch["expiry_date"])

        ctk.CTkLabel(body, text="Закупочная цена",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_price = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12))
        e_price.pack(fill="x", pady=(2, 12))
        if batch.get("purchase_price"):
            e_price.insert(0, str(batch["purchase_price"]))

        ctk.CTkLabel(body, text="Примечание",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")
        e_notes = ctk.CTkEntry(body, height=36, font=("Segoe UI", 12))
        e_notes.pack(fill="x", pady=(2, 0))
        if batch.get("notes"):
            e_notes.insert(0, batch["notes"])

        def save():
            try:
                price = None
                if e_price.get().strip():
                    price = float(e_price.get())
                expiry = e_expiry.get().strip() or None
                if expiry:
                    from datetime import datetime as dt
                    dt.strptime(expiry, "%Y-%m-%d")
                db.update_batch(
                    batch_id,
                    series=e_series.get().strip() or None,
                    expiry_date=expiry,
                    purchase_price=price,
                    notes=e_notes.get().strip() or None,
                )
                win.destroy()
                self._refresh_batches()
            except ValueError:
                messagebox.showwarning("Внимание",
                                       "Проверьте формат даты (ГГГГ-ММ-ДД) и цены",
                                       parent=win)
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(8, 20))
        ctk.CTkButton(btns, text="Сохранить", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT,
                      command=save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    def _batch_writeoff(self, batch_id):
        batch = db.get_batch(batch_id)
        if not batch:
            return

        win = ctk.CTkToplevel(self)
        win.title("Списание партии")
        win.geometry("460x300")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color=BG_DARK)

        ctk.CTkLabel(win, text="🗑 Списание партии",
                     font=("Segoe UI", 18, "bold")).pack(padx=24, pady=(20, 8), anchor="w")
        ctk.CTkLabel(win,
                     text=f"Партия #{batch_id}: {batch['product_name']}\n"
                          f"К списанию: {batch['quantity']} шт.\n"
                          f"Срок годности: {batch.get('expiry_date') or '—'}",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED,
                     justify="left").pack(padx=24, pady=(0, 14), anchor="w")

        ctk.CTkLabel(win, text="Причина списания",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(padx=24, anchor="w")
        e_reason = ctk.CTkEntry(win, height=36, font=("Segoe UI", 12),
                                 placeholder_text="например: истёк срок годности")
        e_reason.pack(fill="x", padx=24, pady=(2, 14))
        e_reason.insert(0, "Истёк срок годности")

        def confirm():
            try:
                db.write_off_batch(batch_id, e_reason.get().strip() or "Списание")
                win.destroy()
                self._refresh_batches()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=win)

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(0, 20))
        ctk.CTkButton(btns, text="🗑 Списать", height=42,
                      font=("Segoe UI", 13, "bold"),
                      fg_color=DANGER, hover_color="#991b1b",
                      command=confirm).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btns, text="Отмена", height=42,
                      fg_color="transparent", border_width=1,
                      border_color="#475569",
                      command=win.destroy).pack(side="right")

    # ==================== АУДИТ ====================

    def _open_audit(self):
        self._set_active("audit")
        self._clear_main()

        head = ctk.CTkFrame(self.main, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(24, 4))
        ctk.CTkLabel(head, text="Журнал событий",
                     font=("Segoe UI", 26, "bold")).pack(side="left")
        ctk.CTkLabel(self.main,
                     text="Все действия пользователей в системе",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 14))

        filters = ctk.CTkFrame(self.main, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 12))

        self.audit_action_var = ctk.StringVar(value="all")
        action_types = ["all"] + db.audit_action_types()
        action_labels = {
            "all": "Все действия",
            "login": "🔓 Вход",
            "product_add": "➕ Добавление товаров",
            "product_edit": "✎ Изменение товаров",
            "product_delete": "✕ Удаление товаров",
            "sale_create": "💰 Продажи",
            "return_create": "↩ Возвраты",
            "prescription_add": "📝 Добавление рецептов",
            "password_change": "🔐 Смена пароля",
        }
        display_options = [action_labels.get(a, a) for a in action_types]

        ctk.CTkLabel(filters, text="Тип действия:",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED).pack(side="left", padx=(0, 8))

        action_var_display = ctk.StringVar(value=action_labels["all"])

        def on_action_change(choice):
            for k, v in action_labels.items():
                if v == choice:
                    self.audit_action_var.set(k)
                    break
            else:
                self.audit_action_var.set(choice)
            self._refresh_audit()

        opt = ctk.CTkOptionMenu(filters, variable=action_var_display,
                                values=display_options,
                                command=on_action_change,
                                fg_color=CARD, button_color=ACCENT,
                                height=36, width=240,
                                font=("Segoe UI", 12),
                                dropdown_font=("Segoe UI", 12))
        opt.pack(side="left", padx=(0, 16))

        self.audit_search = ctk.StringVar()
        e = ctk.CTkEntry(filters, textvariable=self.audit_search,
                         placeholder_text="🔍  Поиск по описанию или сотруднику...",
                         height=36, font=("Segoe UI", 12))
        e.pack(side="left", fill="x", expand=True)
        self.audit_search.trace_add("write", lambda *_: self._refresh_audit())

        self.audit_frame = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.audit_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self._refresh_audit()

    def _refresh_audit(self):
        for w in self.audit_frame.winfo_children():
            w.destroy()

        action = self.audit_action_var.get() if hasattr(self, "audit_action_var") else "all"
        search = self.audit_search.get() if hasattr(self, "audit_search") else ""

        entries = db.list_audit(500, action_type=action, search=search)
        if not entries:
            ctk.CTkLabel(self.audit_frame,
                         text="Нет записей по выбранным фильтрам",
                         font=("Segoe UI", 13),
                         text_color=TEXT_MUTED).pack(pady=40)
            return

        action_colors = {
            "login":            "#06b6d4",
            "product_add":      SUCCESS,
            "product_edit":     ACCENT,
            "product_delete":   DANGER,
            "sale_create":      SUCCESS,
            "return_create":    WARNING,
            "prescription_add": PURPLE,
            "password_change":  WARNING,
        }
        action_icons = {
            "login":            "🔓",
            "product_add":      "➕",
            "product_edit":     "✎",
            "product_delete":   "✕",
            "sale_create":      "💰",
            "return_create":    "↩",
            "prescription_add": "📝",
            "password_change":  "🔐",
        }

        for e in entries:
            row = ctk.CTkFrame(self.audit_frame, fg_color=CARD, corner_radius=8, height=64)
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)

            color = action_colors.get(e["action"], TEXT_MUTED)
            icon = action_icons.get(e["action"], "•")

            ctk.CTkLabel(row, text=icon,
                         font=("Segoe UI", 18),
                         text_color=color,
                         width=44).pack(side="left", padx=(14, 6))

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", expand=True, fill="both", pady=10)

            top = ctk.CTkFrame(info, fg_color="transparent")
            top.pack(anchor="w", fill="x")
            role_badge = "👑" if e.get("user_role") == "admin" else "👤"
            ctk.CTkLabel(top, text=f"{role_badge} {e['user_name']}",
                         font=("Segoe UI", 12, "bold")).pack(side="left")
            ctk.CTkLabel(top, text=f"  ·  {e['action']}",
                         font=("Segoe UI", 11),
                         text_color=color).pack(side="left")

            if e.get("details"):
                ctk.CTkLabel(info, text=e["details"],
                             font=("Segoe UI", 11),
                             text_color="#cbd5e1",
                             anchor="w").pack(anchor="w")

            dt = e["created_at"][:19].replace("T", " ")
            ctk.CTkLabel(row, text=dt,
                         font=("Segoe UI", 11),
                         text_color=TEXT_MUTED).pack(side="right", padx=18)

    def _open_profile(self):
        self._set_active("profile")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Профиль и пароль",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        ctk.CTkLabel(self.main,
                     text="Сменить свой пароль для входа в систему",
                     font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w", padx=30, pady=(0, 24))

        card = ctk.CTkFrame(self.main, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", padx=24)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=32, pady=24, fill="x")

        info_box = ctk.CTkFrame(inner, fg_color="transparent")
        info_box.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(info_box, text=self.user["full_name"][0].upper(),
                     width=56, height=56,
                     font=("Segoe UI", 22, "bold"),
                     fg_color=ACCENT, corner_radius=28).pack(side="left", padx=(0, 14))

        text_box = ctk.CTkFrame(info_box, fg_color="transparent")
        text_box.pack(side="left", fill="y")
        ctk.CTkLabel(text_box, text=self.user["full_name"],
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(4, 0))
        role_text = "Администратор" if self.user["role"] == "admin" else "Фармацевт"
        ctk.CTkLabel(text_box, text=f"@{self.user['username']}  ·  {role_text}",
                     font=("Segoe UI", 11),
                     text_color=TEXT_MUTED).pack(anchor="w")

        ctk.CTkLabel(inner, text="Текущий пароль",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_old = ctk.CTkEntry(inner, height=38, show="●", font=("Segoe UI", 13))
        e_old.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(inner, text="Новый пароль",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_new = ctk.CTkEntry(inner, height=38, show="●", font=("Segoe UI", 13))
        e_new.pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(inner, text="Повторите новый пароль",
                     font=("Segoe UI", 12),
                     text_color=TEXT_MUTED, anchor="w").pack(fill="x")
        e_new2 = ctk.CTkEntry(inner, height=38, show="●", font=("Segoe UI", 13))
        e_new2.pack(fill="x", pady=(2, 14))

        lbl_err = ctk.CTkLabel(inner, text="", text_color=DANGER, font=("Segoe UI", 12))
        lbl_err.pack()

        def change():
            old = e_old.get()
            new = e_new.get()
            new2 = e_new2.get()
            if not (old and new and new2):
                lbl_err.configure(text="Заполните все поля", text_color=DANGER)
                return
            if new != new2:
                lbl_err.configure(text="Новые пароли не совпадают", text_color=DANGER)
                return
            ok, msg = db.change_password(self.user["id"], old, new)
            if not ok:
                lbl_err.configure(text=msg, text_color=DANGER)
                return
            db.log_action(self.user["id"], "password_change", "user", self.user["id"],
                          "Сменил свой пароль")
            e_old.delete(0, "end")
            e_new.delete(0, "end")
            e_new2.delete(0, "end")
            lbl_err.configure(text="✓ Пароль изменён", text_color=SUCCESS)

        ctk.CTkButton(inner, text="Сменить пароль",
                      height=42, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, hover_color="#2563eb",
                      command=change).pack(fill="x", pady=(16, 0))

    def _open_settings(self):
        self._set_active("settings")
        self._clear_main()

        ctk.CTkLabel(self.main, text="Настройки",
                     font=("Segoe UI", 26, "bold")).pack(anchor="w", padx=30, pady=(24, 24))

        card = ctk.CTkFrame(self.main, fg_color=CARD, corner_radius=12)
        card.pack(fill="x", padx=24)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=28, pady=24)

        fields = [
            ("pharmacy_name", "Название аптеки",   "text"),
            ("currency",      "Валюта",            "text"),
            ("markup",        "Наценка по умолчанию (%)", "number"),
            ("discount",      "Стандартная скидка (%)",   "number"),
        ]

        widgets = {}
        for key, label, _ in fields:
            ctk.CTkLabel(inner, text=label, anchor="w",
                         font=("Segoe UI", 12),
                         text_color=TEXT_MUTED).pack(fill="x", pady=(8, 2))
            e = ctk.CTkEntry(inner, height=36, font=("Segoe UI", 13))
            e.pack(fill="x")
            e.insert(0, db.get_setting(key, ""))
            widgets[key] = e

        def save():
            for key, w in widgets.items():
                db.set_setting(key, w.get())
            messagebox.showinfo("Готово", "Настройки сохранены")

        ctk.CTkButton(inner, text="Сохранить",
                      height=40, font=("Segoe UI", 13, "bold"),
                      fg_color=ACCENT, command=save).pack(fill="x", pady=(20, 0))