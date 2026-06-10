import os
from datetime import datetime
from reportlab.lib.pagesizes import A4, A6
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

import database as db


_FONTS_REGISTERED = False


def _register_fonts():
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    candidates = [
        ("DejaVuSans",       "C:\\Windows\\Fonts\\DejaVuSans.ttf"),
        ("DejaVuSans-Bold",  "C:\\Windows\\Fonts\\DejaVuSans-Bold.ttf"),
        ("Arial",            "C:\\Windows\\Fonts\\arial.ttf"),
        ("Arial-Bold",       "C:\\Windows\\Fonts\\arialbd.ttf"),
        ("DejaVuSans",       "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("DejaVuSans-Bold",  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for name, path in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont(name, path))
            except Exception:
                pass
    _FONTS_REGISTERED = True


def _fonts():
    _register_fonts()
    names = pdfmetrics.getRegisteredFontNames()
    regular = "Helvetica"
    bold    = "Helvetica-Bold"
    for cand in ("Arial", "DejaVuSans"):
        if cand in names:
            regular = cand
            break
    for cand in ("Arial-Bold", "DejaVuSans-Bold"):
        if cand in names:
            bold = cand
            break
    return regular, bold


def export_receipt_pdf(sale_id, save_path):
    sale_data = next((s for s in db.list_sales(500) if s["id"] == sale_id), None)
    if not sale_data:
        return None
    items = db.get_sale_items(sale_id)
    currency = db.get_setting("currency", "₽")
    pharmacy = db.get_setting("pharmacy_name", "Аптека")

    regular, bold = _fonts()

    doc = SimpleDocTemplate(
        save_path, pagesize=A6,
        leftMargin=8*mm, rightMargin=8*mm,
        topMargin=8*mm, bottomMargin=8*mm
    )
    styles = getSampleStyleSheet()
    h_pharmacy = ParagraphStyle("h_pharmacy", parent=styles["Normal"],
                                fontName=bold, fontSize=12, alignment=TA_CENTER,
                                spaceAfter=4)
    h_normal = ParagraphStyle("h_normal", parent=styles["Normal"],
                              fontName=regular, fontSize=8, alignment=TA_CENTER,
                              spaceAfter=2)
    h_total = ParagraphStyle("h_total", parent=styles["Normal"],
                             fontName=bold, fontSize=11, alignment=TA_RIGHT,
                             spaceAfter=2)

    story = []
    story.append(Paragraph(pharmacy, h_pharmacy))
    story.append(Paragraph("Кассовый чек", h_normal))
    story.append(Paragraph(f"№ {sale_id}", h_normal))
    dt = sale_data["created_at"][:19].replace("T", " ")
    story.append(Paragraph(dt, h_normal))
    story.append(Paragraph(f"Кассир: {sale_data.get('user_name','')}", h_normal))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph("─" * 40, h_normal))

    data = [["Наименование", "Кол.", "Цена", "Сумма"]]
    for it in items:
        name = it["product_name"]
        if len(name) > 22:
            name = name[:21] + "…"
        data.append([
            name,
            str(it["quantity"]),
            f"{it['price']:.0f}",
            f"{it['quantity']*it['price']:.0f}",
        ])

    t = Table(data, colWidths=[42*mm, 12*mm, 18*mm, 20*mm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), regular),
        ("FONTSIZE", (0,0), (-1,-1), 8),
        ("FONTNAME", (0,0), (-1,0),  bold),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (1,0), (-1,-1), "RIGHT"),
        ("ALIGN", (0,0), (0,-1), "LEFT"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("LINEBELOW", (0,0), (-1,0), 0.5, colors.grey),
    ]))
    story.append(t)

    story.append(Paragraph("─" * 40, h_normal))
    story.append(Spacer(1, 2*mm))

    subtotal = sum(it["quantity"] * it["price"] for it in items)
    if sale_data.get("discount"):
        story.append(Paragraph(f"Без скидки: {subtotal:.2f} {currency}", h_normal))
        story.append(Paragraph(f"Скидка: {sale_data['discount']:.0f} %", h_normal))

    story.append(Paragraph(f"ИТОГО: {sale_data['total']:.2f} {currency}", h_total))

    story.append(Spacer(1, 4*mm))
    story.append(Paragraph("Спасибо за покупку!", h_normal))
    story.append(Paragraph("Берегите здоровье", h_normal))

    doc.build(story)
    return save_path


def export_prescription_pdf(prescription_id, save_path):
    rx = db.get_prescription(prescription_id)
    if not rx:
        return None

    regular, bold = _fonts()

    doc = SimpleDocTemplate(
        save_path, pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=20*mm, bottomMargin=20*mm
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", fontName=bold, fontSize=16, alignment=TA_CENTER,
                        spaceAfter=12)
    h2 = ParagraphStyle("h2", fontName=bold, fontSize=11, alignment=TA_LEFT,
                        textColor=colors.HexColor("#3b82f6"), spaceAfter=4)
    p = ParagraphStyle("p", fontName=regular, fontSize=11, alignment=TA_LEFT,
                       spaceAfter=4)
    p_muted = ParagraphStyle("p_muted", parent=p, textColor=colors.grey,
                              fontSize=10)

    story = []
    pharmacy = db.get_setting("pharmacy_name", "Аптека")
    story.append(Paragraph(pharmacy, h1))
    story.append(Paragraph(f"<b>РЕЦЕПТУРНЫЙ БЛАНК № {rx['series']}-{rx['number']}</b>", h1))
    story.append(Spacer(1, 6*mm))

    status_text = {"active": "АКТИВЕН", "used": "ИСПОЛЬЗОВАН",
                   "expired": "ИСТЁК", "cancelled": "ОТМЕНЁН"}.get(rx["status"], rx["status"])
    story.append(Paragraph(f"Статус: <b>{status_text}</b>", p))
    story.append(Spacer(1, 4*mm))

    info = [
        ["Пациент:",        rx["patient_name"] or ""],
        ["Дата рождения:",  rx.get("patient_birth") or "—"],
        ["Препарат:",       rx["product_name"]],
        ["Дозировка:",      rx.get("dosage") or "—"],
        ["Количество:",     f"{rx['quantity_used']} из {rx['quantity']} шт."],
        ["Врач:",           rx["doctor_name"]],
        ["Медучреждение:",  rx.get("clinic") or "—"],
        ["Дата выписки:",   rx["issue_date"]],
        ["Действителен до:",rx["expiry_date"]],
    ]
    t = Table(info, colWidths=[55*mm, 110*mm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), regular),
        ("FONTSIZE", (0,0), (-1,-1), 11),
        ("FONTNAME", (0,0), (0,-1), bold),
        ("TEXTCOLOR", (0,0), (0,-1), colors.HexColor("#475569")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#e2e8f0")),
    ]))
    story.append(t)

    if rx.get("notes"):
        story.append(Spacer(1, 6*mm))
        story.append(Paragraph("Примечания:", h2))
        story.append(Paragraph(rx["notes"], p))

    story.append(Spacer(1, 20*mm))
    sign = Table([
        ["Подпись врача:    ____________________", "Печать:"],
    ], colWidths=[100*mm, 65*mm])
    sign.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), regular),
        ("FONTSIZE", (0,0), (-1,-1), 11),
    ]))
    story.append(sign)

    doc.build(story)
    return save_path


def _xlsx_styles():
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="3b82f6")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    border_thin = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )
    money_fmt   = '#,##0.00 ₽'
    title_font  = Font(name="Calibri", size=16, bold=True, color="1e293b")
    sub_font    = Font(name="Calibri", size=11, italic=True, color="64748b")
    return {
        "header_font": header_font, "header_fill": header_fill,
        "header_align": header_align, "border": border_thin,
        "money": money_fmt, "title": title_font, "sub": sub_font,
    }


def export_sales_xlsx(save_path, date_from=None, date_to=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт по продажам"

    st = _xlsx_styles()
    pharmacy = db.get_setting("pharmacy_name", "Аптека")
    currency = db.get_setting("currency", "₽")

    ws["A1"] = pharmacy
    ws["A1"].font = st["title"]
    ws.merge_cells("A1:E1")

    period = "за весь период"
    if date_from and date_to:
        period = f"за период {date_from} — {date_to}"
    elif date_from:
        period = f"с {date_from}"
    elif date_to:
        period = f"по {date_to}"

    ws["A2"] = f"Отчёт по продажам {period}"
    ws["A2"].font = st["sub"]
    ws.merge_cells("A2:E2")

    ws["A3"] = f"Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    ws["A3"].font = st["sub"]
    ws.merge_cells("A3:E3")

    headers = ["№ чека", "Дата и время", "Кассир", "Скидка %", "Сумма"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(row=5, column=i, value=h)
        cell.font = st["header_font"]
        cell.fill = st["header_fill"]
        cell.alignment = st["header_align"]
        cell.border = st["border"]

    sales = db.list_sales(10000)
    if date_from:
        sales = [s for s in sales if s["created_at"][:10] >= date_from]
    if date_to:
        sales = [s for s in sales if s["created_at"][:10] <= date_to]

    row = 6
    total_sum = 0
    for s in sales:
        dt = s["created_at"][:19].replace("T", " ")
        ws.cell(row=row, column=1, value=s["id"])
        ws.cell(row=row, column=2, value=dt)
        ws.cell(row=row, column=3, value=s["user_name"])
        ws.cell(row=row, column=4, value=s["discount"])
        c = ws.cell(row=row, column=5, value=s["total"])
        c.number_format = st["money"]
        for col in range(1, 6):
            ws.cell(row=row, column=col).border = st["border"]
        total_sum += s["total"]
        row += 1

    ws.cell(row=row, column=4, value="ИТОГО:").font = Font(bold=True)
    total_cell = ws.cell(row=row, column=5, value=total_sum)
    total_cell.font = Font(bold=True, color="10b981")
    total_cell.number_format = st["money"]

    widths = [10, 22, 28, 12, 18]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws2 = wb.create_sheet("Детализация чеков")
    ws2["A1"] = "Детализация чеков"
    ws2["A1"].font = st["title"]
    ws2.merge_cells("A1:E1")

    detail_headers = ["№ чека", "Дата", "Товар", "Кол-во", "Цена", "Сумма"]
    for i, h in enumerate(detail_headers, 1):
        cell = ws2.cell(row=3, column=i, value=h)
        cell.font = st["header_font"]
        cell.fill = st["header_fill"]
        cell.alignment = st["header_align"]
        cell.border = st["border"]

    r = 4
    for s in sales:
        items = db.get_sale_items(s["id"])
        dt = s["created_at"][:10]
        for it in items:
            ws2.cell(row=r, column=1, value=s["id"])
            ws2.cell(row=r, column=2, value=dt)
            ws2.cell(row=r, column=3, value=it["product_name"])
            ws2.cell(row=r, column=4, value=it["quantity"])
            c = ws2.cell(row=r, column=5, value=it["price"])
            c.number_format = st["money"]
            c = ws2.cell(row=r, column=6, value=it["quantity"]*it["price"])
            c.number_format = st["money"]
            for col in range(1, 7):
                ws2.cell(row=r, column=col).border = st["border"]
            r += 1

    widths2 = [10, 14, 42, 10, 14, 16]
    for i, w in enumerate(widths2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    wb.save(save_path)
    return save_path


def export_products_xlsx(save_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Каталог товаров"
    st = _xlsx_styles()

    ws["A1"] = "Каталог товаров"
    ws["A1"].font = st["title"]
    ws.merge_cells("A1:I1")
    ws["A2"] = f"Выгружен: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    ws["A2"].font = st["sub"]
    ws.merge_cells("A2:I2")

    headers = ["ID", "Название", "Действующее в-во", "Производитель",
               "Категория", "Цена", "Остаток", "Штрих-код", "Срок", "Rx"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=i, value=h)
        cell.font = st["header_font"]
        cell.fill = st["header_fill"]
        cell.alignment = st["header_align"]
        cell.border = st["border"]

    row = 5
    total_value = 0
    for p in db.list_products():
        ws.cell(row=row, column=1, value=p["id"])
        ws.cell(row=row, column=2, value=p["name"])
        ws.cell(row=row, column=3, value=p.get("substance"))
        ws.cell(row=row, column=4, value=p.get("manufacturer"))
        ws.cell(row=row, column=5, value=p.get("category"))
        c = ws.cell(row=row, column=6, value=p["price"])
        c.number_format = st["money"]
        ws.cell(row=row, column=7, value=p["stock"])
        ws.cell(row=row, column=8, value=p.get("barcode"))
        ws.cell(row=row, column=9, value=p.get("expiry_date"))
        ws.cell(row=row, column=10, value="Да" if p["prescription"] else "")
        for col in range(1, 11):
            ws.cell(row=row, column=col).border = st["border"]
        total_value += p["price"] * p["stock"]
        row += 1

    ws.cell(row=row + 1, column=5, value="Стоимость остатков:").font = Font(bold=True)
    c = ws.cell(row=row + 1, column=6, value=total_value)
    c.number_format = st["money"]
    c.font = Font(bold=True, color="10b981")

    widths = [6, 38, 28, 22, 22, 12, 10, 18, 14, 8]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    wb.save(save_path)
    return save_path


def export_stock_report_xlsx(save_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт по остаткам"
    st = _xlsx_styles()

    ws["A1"] = "Отчёт по остаткам и срокам годности"
    ws["A1"].font = st["title"]
    ws.merge_cells("A1:F1")
    ws["A2"] = f"Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    ws["A2"].font = st["sub"]
    ws.merge_cells("A2:F2")

    ws["A4"] = "⚠ Истекающие сроки (< 30 дней)"
    ws["A4"].font = Font(bold=True, size=13, color="f59e0b")
    ws.merge_cells("A4:F4")

    headers = ["ID", "Название", "Категория", "Остаток", "Цена", "Срок"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(row=5, column=i, value=h)
        cell.font = st["header_font"]
        cell.fill = st["header_fill"]
        cell.alignment = st["header_align"]
        cell.border = st["border"]

    row = 6
    for p in db.expiring_products(30):
        ws.cell(row=row, column=1, value=p["id"])
        ws.cell(row=row, column=2, value=p["name"])
        ws.cell(row=row, column=3, value=p.get("category"))
        ws.cell(row=row, column=4, value=p["stock"])
        c = ws.cell(row=row, column=5, value=p["price"])
        c.number_format = st["money"]
        ws.cell(row=row, column=6, value=p.get("expiry_date"))
        for col in range(1, 7):
            ws.cell(row=row, column=col).border = st["border"]
        row += 1

    row += 2
    ws.cell(row=row, column=1, value="📉 Низкий остаток (≤ 5 шт.)").font = Font(bold=True, size=13, color="ef4444")
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    row += 1

    for i, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=i, value=h)
        cell.font = st["header_font"]
        cell.fill = st["header_fill"]
        cell.alignment = st["header_align"]
        cell.border = st["border"]
    row += 1

    for p in db.low_stock_products(5):
        ws.cell(row=row, column=1, value=p["id"])
        ws.cell(row=row, column=2, value=p["name"])
        ws.cell(row=row, column=3, value=p.get("category"))
        ws.cell(row=row, column=4, value=p["stock"])
        c = ws.cell(row=row, column=5, value=p["price"])
        c.number_format = st["money"]
        ws.cell(row=row, column=6, value=p.get("expiry_date"))
        for col in range(1, 7):
            ws.cell(row=row, column=col).border = st["border"]
        row += 1

    widths = [6, 38, 22, 12, 12, 14]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    wb.save(save_path)
    return save_path


def generate_import_template(save_path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Шаблон импорта"

    title_font = Font(name="Calibri", size=14, bold=True, color="1e293b")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="3b82f6")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    note_font = Font(name="Calibri", size=10, italic=True, color="64748b")
    required_font = Font(name="Calibri", size=10, bold=True, color="ef4444")

    border_thin = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws["A1"] = "Шаблон для импорта товаров"
    ws["A1"].font = title_font
    ws.merge_cells("A1:I1")

    ws["A2"] = "Заполните строки данными о товарах и сохраните файл. Затем загрузите его через раздел «Импорт» в админ-панели."
    ws["A2"].font = note_font
    ws.merge_cells("A2:I2")

    ws["A3"] = "Поля, отмеченные * — обязательные."
    ws["A3"].font = required_font
    ws.merge_cells("A3:I3")

    headers = [
        ("Название *",        30, "Парацетамол 500мг №10"),
        ("Действующее в-во",  22, "Парацетамол"),
        ("Производитель",     22, "Фармстандарт"),
        ("Категория",         18, "Обезболивающие"),
        ("Цена *",            10, "85"),
        ("Остаток",           10, "50"),
        ("Штрих-код",         18, "4607004471117"),
        ("Срок (ГГГГ-ММ-ДД)", 16, "2027-12-31"),
        ("Rx (1/0)",          10, "0"),
    ]

    for i, (h, w, _) in enumerate(headers, 1):
        cell = ws.cell(row=5, column=i, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = border_thin
        ws.column_dimensions[get_column_letter(i)].width = w

    examples = [
        ("Парацетамол 500мг №10", "Парацетамол",    "Фармстандарт",  "Обезболивающие",
         85,  50, "4607004471117", "2027-12-31", 0),
        ("Аспирин 100мг №20",     "Ацетилсалициловая кислота", "Bayer", "Сердечные",
         180, 30, "4007928000010", "2026-08-15", 0),
        ("Амоксициллин 500мг №16","Амоксициллин",   "Sandoz",        "Антибиотики",
         220, 25, "8717419021004", "2026-12-01", 1),
    ]
    for ri, ex in enumerate(examples, 6):
        for ci, val in enumerate(ex, 1):
            cell = ws.cell(row=ri, column=ci, value=val)
            cell.border = border_thin

    ws["A10"] = "↑ Удалите примеры выше и впишите свои товары начиная со строки 6"
    ws["A10"].font = note_font
    ws.merge_cells("A10:I10")

    wb.save(save_path)
    return save_path


def parse_import_file(file_path):
    from openpyxl import load_workbook

    wb = load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"items": [], "errors": ["Файл пуст"]}

    header_row_idx = None
    for i, row in enumerate(rows):
        if row and any(
            isinstance(c, str) and ("назван" in c.lower() or "наимен" in c.lower())
            for c in row if c
        ):
            header_row_idx = i
            break

    if header_row_idx is None:
        return {
            "items": [],
            "errors": ["Не найдена строка заголовков. Скачайте и используйте шаблон импорта."]
        }

    data_rows = rows[header_row_idx + 1:]

    items = []
    errors = []
    for i, row in enumerate(data_rows, header_row_idx + 2):
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue

        def get(idx, default=None):
            return row[idx] if idx < len(row) else default

        name = (str(get(0)) if get(0) is not None else "").strip()
        if not name:
            continue

        if "наимен" in name.lower() or "назван" in name.lower():
            continue
        if name.startswith("↑") or name.startswith("→") or name.startswith("←"):
            continue

        try:
            price_raw = get(4)
            if price_raw is None or str(price_raw).strip() == "":
                errors.append(f"Строка {i}: не указана цена для «{name}»")
                continue
            price = float(str(price_raw).replace(",", ".").replace(" ", ""))
            if price < 0:
                errors.append(f"Строка {i}: отрицательная цена для «{name}»")
                continue
        except (ValueError, TypeError):
            errors.append(f"Строка {i}: некорректная цена «{price_raw}» для «{name}»")
            continue

        try:
            stock_raw = get(5)
            if stock_raw is None or str(stock_raw).strip() == "":
                stock = 0
            else:
                stock = int(float(str(stock_raw).replace(",", ".").replace(" ", "")))
                if stock < 0:
                    stock = 0
        except (ValueError, TypeError):
            errors.append(f"Строка {i}: некорректный остаток «{stock_raw}» для «{name}»")
            continue

        substance = str(get(1)).strip() if get(1) else None
        manufacturer = str(get(2)).strip() if get(2) else None
        category = str(get(3)).strip() if get(3) else None

        barcode_raw = get(6)
        if barcode_raw is None:
            barcode = None
        else:
            barcode = str(barcode_raw).strip()
            if barcode.endswith(".0"):
                barcode = barcode[:-2]
            if not barcode:
                barcode = None

        expiry_raw = get(7)
        if expiry_raw is None or str(expiry_raw).strip() == "":
            expiry_date = None
        else:
            if hasattr(expiry_raw, "strftime"):
                expiry_date = expiry_raw.strftime("%Y-%m-%d")
            else:
                expiry_date = str(expiry_raw).strip()
                if "T" in expiry_date:
                    expiry_date = expiry_date.split("T")[0]
                try:
                    from datetime import datetime as _dt
                    _dt.strptime(expiry_date, "%Y-%m-%d")
                except ValueError:
                    errors.append(
                        f"Строка {i}: некорректная дата «{expiry_raw}» для «{name}». "
                        f"Используйте формат ГГГГ-ММ-ДД."
                    )
                    continue

        rx_raw = get(8)
        if rx_raw is None or str(rx_raw).strip() == "":
            prescription = 0
        else:
            rx_str = str(rx_raw).strip().lower()
            if rx_str in ("1", "да", "true", "yes", "rx", "+", "y"):
                prescription = 1
            else:
                prescription = 0

        items.append({
            "row":          i,
            "name":         name,
            "substance":    substance,
            "manufacturer": manufacturer,
            "category":     category,
            "price":        price,
            "stock":        stock,
            "barcode":      barcode,
            "expiry_date":  expiry_date,
            "prescription": prescription,
        })

    return {"items": items, "errors": errors}


def import_products(items, mode="update", db_module=None):
    if db_module is None:
        import database as db_module

    existing = db_module.list_products()
    by_barcode = {p["barcode"]: p for p in existing if p.get("barcode")}
    by_name = {p["name"].lower().strip(): p for p in existing}

    added = 0
    updated = 0
    skipped = 0

    for it in items:
        match = None
        if it.get("barcode") and it["barcode"] in by_barcode:
            match = by_barcode[it["barcode"]]
        elif it["name"].lower().strip() in by_name:
            match = by_name[it["name"].lower().strip()]

        payload = {
            "name":         it["name"],
            "substance":    it["substance"],
            "manufacturer": it["manufacturer"],
            "category":     it["category"],
            "price":        it["price"],
            "stock":        it["stock"],
            "barcode":      it["barcode"],
            "expiry_date":  it["expiry_date"],
            "prescription": it["prescription"],
            "description":  None,
        }

        if match:
            if mode == "update":
                db_module.update_product(match["id"], payload)
                updated += 1
            else:
                skipped += 1
        else:
            db_module.add_product(payload)
            added += 1

    return {"added": added, "updated": updated, "skipped": skipped}