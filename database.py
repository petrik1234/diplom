import sqlite3
import hashlib
from datetime import datetime, date
from contextlib import contextmanager

DB_FILE = "pharmacy.db"

_current_user_id = None

def set_current_user(user_id):
    global _current_user_id
    _current_user_id = user_id

def get_current_user_id():
    return _current_user_id


def _h(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("PYLOWER", 1, lambda s: s.lower() if s else "")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT UNIQUE NOT NULL,
            password    TEXT NOT NULL,
            full_name   TEXT NOT NULL,
            role        TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            substance       TEXT,
            manufacturer    TEXT,
            category        TEXT,
            price           REAL NOT NULL,
            stock           INTEGER NOT NULL DEFAULT 0,
            barcode         TEXT UNIQUE,
            expiry_date     TEXT,
            prescription    INTEGER NOT NULL DEFAULT 0,
            description     TEXT
        );

        CREATE TABLE IF NOT EXISTS sales (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            total       REAL NOT NULL,
            discount    REAL NOT NULL DEFAULT 0,
            created_at  TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS sale_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id     INTEGER NOT NULL,
            product_id  INTEGER NOT NULL,
            quantity    INTEGER NOT NULL,
            price       REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS reservations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  INTEGER NOT NULL,
            client_name TEXT NOT NULL,
            client_phone TEXT,
            quantity    INTEGER NOT NULL DEFAULT 1,
            status      TEXT NOT NULL DEFAULT 'active',
            created_at  TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE IF NOT EXISTS prescriptions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            series          TEXT NOT NULL,
            number          TEXT NOT NULL,
            doctor_name     TEXT NOT NULL,
            clinic          TEXT,
            patient_name    TEXT NOT NULL,
            patient_birth   TEXT,
            product_id      INTEGER NOT NULL,
            dosage          TEXT,
            quantity        INTEGER NOT NULL DEFAULT 1,
            quantity_used   INTEGER NOT NULL DEFAULT 0,
            issue_date      TEXT NOT NULL,
            expiry_date     TEXT NOT NULL,
            status          TEXT NOT NULL DEFAULT 'active',
            sale_id         INTEGER,
            created_at      TEXT NOT NULL,
            notes           TEXT,
            FOREIGN KEY (product_id) REFERENCES products(id),
            FOREIGN KEY (sale_id) REFERENCES sales(id)
        );

        CREATE TABLE IF NOT EXISTS returns (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id      INTEGER NOT NULL,
            user_id      INTEGER NOT NULL,
            total        REAL NOT NULL,
            reason       TEXT,
            created_at   TEXT NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS return_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            return_id    INTEGER NOT NULL,
            product_id   INTEGER NOT NULL,
            quantity     INTEGER NOT NULL,
            price        REAL NOT NULL,
            FOREIGN KEY (return_id) REFERENCES returns(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            action      TEXT NOT NULL,
            target_type TEXT,
            target_id   INTEGER,
            details     TEXT,
            created_at  TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS suppliers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            contact_person TEXT,
            phone       TEXT,
            email       TEXT,
            address     TEXT,
            inn         TEXT,
            notes       TEXT,
            is_active   INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS purchase_orders (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id  INTEGER NOT NULL,
            user_id      INTEGER NOT NULL,
            status       TEXT NOT NULL DEFAULT 'draft',
            total        REAL NOT NULL DEFAULT 0,
            notes        TEXT,
            created_at   TEXT NOT NULL,
            sent_at      TEXT,
            received_at  TEXT,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS purchase_order_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id    INTEGER NOT NULL,
            product_id  INTEGER NOT NULL,
            quantity    INTEGER NOT NULL,
            price       REAL NOT NULL DEFAULT 0,
            received_qty INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (order_id) REFERENCES purchase_orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS product_batches (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id      INTEGER NOT NULL,
            series          TEXT,
            quantity        INTEGER NOT NULL DEFAULT 0,
            initial_qty     INTEGER NOT NULL DEFAULT 0,
            purchase_price  REAL NOT NULL DEFAULT 0,
            expiry_date     TEXT,
            received_at     TEXT NOT NULL,
            supplier_id     INTEGER,
            order_id        INTEGER,
            notes           TEXT,
            FOREIGN KEY (product_id) REFERENCES products(id),
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id),
            FOREIGN KEY (order_id) REFERENCES purchase_orders(id)
        );

        CREATE INDEX IF NOT EXISTS idx_batches_product ON product_batches(product_id);
        CREATE INDEX IF NOT EXISTS idx_batches_expiry  ON product_batches(expiry_date);
        """)

        cur = c.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            now = datetime.now().isoformat()
            c.executemany(
                "INSERT INTO users (username, password, full_name, role, created_at) VALUES (?, ?, ?, ?, ?)",
                [
                    ("admin", _h("admin"), "Администратор",        "admin",      now),
                    ("farm",  _h("farm"),  "Иванов Иван Иванович", "pharmacist", now),
                ]
            )

        cur = c.execute("SELECT COUNT(*) FROM settings")
        if cur.fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO settings (key, value) VALUES (?, ?)",
                [
                    ("markup",   "30"),
                    ("discount", "5"),
                    ("currency", "₽"),
                    ("pharmacy_name", "Аптека «Здоровье»"),
                ]
            )


def authenticate(username, password):
    with get_db() as c:
        row = c.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username.strip(), _h(password))
        ).fetchone()
        if row:
            user = dict(row)
            try:
                c.execute("""
                    INSERT INTO audit_log (user_id, action, target_type, details, created_at)
                    VALUES (?, 'login', 'session', ?, ?)
                """, (user["id"], f"Вход в систему ({user['role']})",
                      datetime.now().isoformat()))
            except Exception:
                pass
            return user
        return None


def get_setting(key, default=""):
    with get_db() as c:
        row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key, value):
    with get_db() as c:
        c.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value))
        )


def list_users():
    with get_db() as c:
        rows = c.execute("SELECT * FROM users ORDER BY id").fetchall()
        return [dict(r) for r in rows]


def add_user(username, password, full_name, role):
    with get_db() as c:
        c.execute(
            "INSERT INTO users (username, password, full_name, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, _h(password), full_name, role, datetime.now().isoformat())
        )


def delete_user(user_id):
    with get_db() as c:
        c.execute("DELETE FROM users WHERE id = ? AND username != 'admin'", (user_id,))


def list_products(search=""):
    with get_db() as c:
        if search:
            q = f"%{search.lower()}%"
            rows = c.execute(
                "SELECT * FROM products WHERE PYLOWER(name) LIKE ? OR PYLOWER(substance) LIKE ? OR barcode LIKE ? ORDER BY name",
                (q, q, q)
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [dict(r) for r in rows]


def get_product(product_id):
    with get_db() as c:
        row = c.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return dict(row) if row else None


def get_product_by_barcode(barcode):
    with get_db() as c:
        row = c.execute("SELECT * FROM products WHERE barcode = ?", (barcode,)).fetchone()
        return dict(row) if row else None


def find_analogs(substance, exclude_id=None):
    if not substance:
        return []
    with get_db() as c:
        if exclude_id:
            rows = c.execute(
                "SELECT * FROM products WHERE substance = ? AND id != ? AND stock > 0",
                (substance, exclude_id)
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM products WHERE substance = ? AND stock > 0",
                (substance,)
            ).fetchall()
        return [dict(r) for r in rows]


def add_product(data):
    with get_db() as c:
        cur = c.execute("""
            INSERT INTO products (name, substance, manufacturer, category, price, stock, barcode, expiry_date, prescription, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("name"), data.get("substance"), data.get("manufacturer"),
            data.get("category"), data.get("price"), data.get("stock", 0),
            data.get("barcode"), data.get("expiry_date"),
            1 if data.get("prescription") else 0,
            data.get("description")
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'product_add', 'product', ?, ?, ?)",
                      (_current_user_id, cur.lastrowid,
                       f"Добавлен товар: {data.get('name')}",
                       datetime.now().isoformat()))


def update_product(product_id, data):
    with get_db() as c:
        c.execute("""
            UPDATE products SET
                name = ?, substance = ?, manufacturer = ?, category = ?,
                price = ?, stock = ?, barcode = ?, expiry_date = ?,
                prescription = ?, description = ?
            WHERE id = ?
        """, (
            data.get("name"), data.get("substance"), data.get("manufacturer"),
            data.get("category"), data.get("price"), data.get("stock", 0),
            data.get("barcode"), data.get("expiry_date"),
            1 if data.get("prescription") else 0,
            data.get("description"),
            product_id
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'product_edit', 'product', ?, ?, ?)",
                      (_current_user_id, product_id,
                       f"Изменён товар: {data.get('name')}",
                       datetime.now().isoformat()))


def delete_product(product_id):
    with get_db() as c:
        row = c.execute("SELECT name FROM products WHERE id = ?", (product_id,)).fetchone()
        name = row["name"] if row else "?"
        c.execute("DELETE FROM products WHERE id = ?", (product_id,))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'product_delete', 'product', ?, ?, ?)",
                      (_current_user_id, product_id,
                       f"Удалён товар: {name}",
                       datetime.now().isoformat()))


def expiring_products(days=30):
    with get_db() as c:
        rows = c.execute("""
            SELECT * FROM products
            WHERE expiry_date IS NOT NULL
              AND expiry_date != ''
              AND date(expiry_date) <= date('now', '+' || ? || ' days')
            ORDER BY expiry_date
        """, (days,)).fetchall()
        return [dict(r) for r in rows]


def low_stock_products(threshold=5):
    with get_db() as c:
        rows = c.execute(
            "SELECT * FROM products WHERE stock <= ? ORDER BY stock",
            (threshold,)
        ).fetchall()
        return [dict(r) for r in rows]


def create_sale(user_id, items, discount=0):
    with get_db() as c:
        total = sum(i["quantity"] * i["price"] for i in items)
        total_after_discount = total * (1 - discount / 100)

        cur = c.execute(
            "INSERT INTO sales (user_id, total, discount, created_at) VALUES (?, ?, ?, ?)",
            (user_id, total_after_discount, discount, datetime.now().isoformat())
        )
        sale_id = cur.lastrowid

        for item in items:
            c.execute(
                "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (sale_id, item["product_id"], item["quantity"], item["price"])
            )

            pid = item["product_id"]
            qty = item["quantity"]

            batches_total = c.execute(
                "SELECT COALESCE(SUM(quantity), 0) as t FROM product_batches WHERE product_id = ?",
                (pid,)
            ).fetchone()["t"]

            if batches_total > 0:
                deduct_from_batches_fifo(c, pid, qty)

            c.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (qty, pid)
            )

        c.execute(
            "INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'sale_create', 'sale', ?, ?, ?)",
            (user_id, sale_id,
             f"Оформлена продажа #{sale_id} на {total_after_discount:.2f}, позиций: {len(items)}",
             datetime.now().isoformat()))

        return sale_id


def list_sales(limit=100):
    with get_db() as c:
        rows = c.execute("""
            SELECT s.*, u.full_name as user_name
            FROM sales s
            JOIN users u ON u.id = s.user_id
            ORDER BY s.created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_sale_items(sale_id):
    with get_db() as c:
        rows = c.execute("""
            SELECT si.*, p.name as product_name
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            WHERE si.sale_id = ?
        """, (sale_id,)).fetchall()
        return [dict(r) for r in rows]


def stats_summary():
    with get_db() as c:
        today_sales = c.execute(
            "SELECT COALESCE(SUM(total), 0) as t, COUNT(*) as c FROM sales WHERE date(created_at) = date('now', 'localtime')"
        ).fetchone()
        month_sales = c.execute(
            "SELECT COALESCE(SUM(total), 0) as t FROM sales WHERE date(created_at) >= date('now', 'localtime', 'start of month')"
        ).fetchone()
        total_products = c.execute("SELECT COUNT(*) as c FROM products").fetchone()
        total_users    = c.execute("SELECT COUNT(*) as c FROM users").fetchone()
        low_stock      = c.execute("SELECT COUNT(*) as c FROM products WHERE stock <= 5").fetchone()
        expiring       = c.execute(
            "SELECT COUNT(*) as c FROM products WHERE expiry_date != '' AND date(expiry_date) <= date('now', 'localtime', '+30 days')"
        ).fetchone()

        top_products = c.execute("""
            SELECT p.name, SUM(si.quantity) as qty
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            GROUP BY si.product_id
            ORDER BY qty DESC
            LIMIT 5
        """).fetchall()

        return {
            "today_total":  today_sales["t"],
            "today_count":  today_sales["c"],
            "month_total":  month_sales["t"],
            "products":     total_products["c"],
            "users":        total_users["c"],
            "low_stock":    low_stock["c"],
            "expiring":     expiring["c"],
            "top_products": [dict(r) for r in top_products],
        }


def add_reservation(product_id, client_name, client_phone, quantity=1):
    with get_db() as c:
        c.execute("""
            INSERT INTO reservations (product_id, client_name, client_phone, quantity, status, created_at)
            VALUES (?, ?, ?, ?, 'active', ?)
        """, (product_id, client_name, client_phone, quantity, datetime.now().isoformat()))


def list_reservations():
    with get_db() as c:
        rows = c.execute("""
            SELECT r.*, p.name as product_name, p.price
            FROM reservations r
            JOIN products p ON p.id = r.product_id
            WHERE r.status = 'active'
            ORDER BY r.created_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def complete_reservation(res_id):
    with get_db() as c:
        c.execute("UPDATE reservations SET status = 'completed' WHERE id = ?", (res_id,))


def cancel_reservation(res_id):
    with get_db() as c:
        c.execute("UPDATE reservations SET status = 'cancelled' WHERE id = ?", (res_id,))


def add_prescription(data):
    with get_db() as c:
        c.execute("""
            INSERT INTO prescriptions (
                series, number, doctor_name, clinic, patient_name, patient_birth,
                product_id, dosage, quantity, issue_date, expiry_date,
                status, created_at, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
        """, (
            data.get("series"), data.get("number"), data.get("doctor_name"),
            data.get("clinic"), data.get("patient_name"), data.get("patient_birth"),
            data.get("product_id"), data.get("dosage"), data.get("quantity", 1),
            data.get("issue_date"), data.get("expiry_date"),
            datetime.now().isoformat(), data.get("notes")
        ))


def list_prescriptions(status_filter=None, search=""):
    with get_db() as c:
        where = []
        params = []

        if status_filter and status_filter != "all":
            where.append("p.status = ?")
            params.append(status_filter)

        if search:
            q = f"%{search.lower()}%"
            where.append(
                "(PYLOWER(p.patient_name) LIKE ? OR PYLOWER(p.doctor_name) LIKE ? "
                "OR p.series LIKE ? OR p.number LIKE ? OR PYLOWER(prod.name) LIKE ?)"
            )
            params.extend([q, q, q, q, q])

        where_sql = "WHERE " + " AND ".join(where) if where else ""

        rows = c.execute(f"""
            SELECT p.*, prod.name as product_name, prod.prescription as is_rx
            FROM prescriptions p
            JOIN products prod ON prod.id = p.product_id
            {where_sql}
            ORDER BY p.created_at DESC
        """, params).fetchall()
        return [dict(r) for r in rows]


def get_prescription(prescription_id):
    with get_db() as c:
        row = c.execute("""
            SELECT p.*, prod.name as product_name
            FROM prescriptions p
            JOIN products prod ON prod.id = p.product_id
            WHERE p.id = ?
        """, (prescription_id,)).fetchone()
        return dict(row) if row else None


def get_active_prescriptions_for_product(product_id):
    with get_db() as c:
        c.execute("""
            UPDATE prescriptions
            SET status = 'expired'
            WHERE status = 'active' AND date(expiry_date) < date('now', 'localtime')
        """)

        rows = c.execute("""
            SELECT p.*, prod.name as product_name
            FROM prescriptions p
            JOIN products prod ON prod.id = p.product_id
            WHERE p.product_id = ?
              AND p.status = 'active'
              AND p.quantity_used < p.quantity
            ORDER BY p.expiry_date
        """, (product_id,)).fetchall()
        return [dict(r) for r in rows]


def use_prescription(prescription_id, quantity, sale_id):
    with get_db() as c:
        row = c.execute(
            "SELECT quantity, quantity_used FROM prescriptions WHERE id = ?",
            (prescription_id,)
        ).fetchone()
        if not row:
            return False

        new_used = row["quantity_used"] + quantity
        if new_used > row["quantity"]:
            return False

        new_status = "used" if new_used >= row["quantity"] else "active"

        c.execute("""
            UPDATE prescriptions
            SET quantity_used = ?, status = ?, sale_id = COALESCE(sale_id, ?)
            WHERE id = ?
        """, (new_used, new_status, sale_id, prescription_id))
        return True


def update_prescription_statuses():
    with get_db() as c:
        c.execute("""
            UPDATE prescriptions
            SET status = 'expired'
            WHERE status = 'active' AND date(expiry_date) < date('now', 'localtime')
        """)


def delete_prescription(prescription_id):
    with get_db() as c:
        c.execute("DELETE FROM prescriptions WHERE id = ?", (prescription_id,))


def prescription_stats():
    with get_db() as c:
        c.execute("""
            UPDATE prescriptions
            SET status = 'expired'
            WHERE status = 'active' AND date(expiry_date) < date('now', 'localtime')
        """)
        active   = c.execute("SELECT COUNT(*) as c FROM prescriptions WHERE status = 'active'").fetchone()
        used     = c.execute("SELECT COUNT(*) as c FROM prescriptions WHERE status = 'used'").fetchone()
        expired  = c.execute("SELECT COUNT(*) as c FROM prescriptions WHERE status = 'expired'").fetchone()
        total    = c.execute("SELECT COUNT(*) as c FROM prescriptions").fetchone()
        return {
            "active":  active["c"],
            "used":    used["c"],
            "expired": expired["c"],
            "total":   total["c"],
        }

def sales_by_day(days=30):
    with get_db() as c:
        rows = c.execute("""
            SELECT date(created_at) as day,
                   COUNT(*) as cnt,
                   COALESCE(SUM(total), 0) as total
            FROM sales
            WHERE date(created_at) >= date('now', '-' || ? || ' days')
            GROUP BY date(created_at)
            ORDER BY day
        """, (days,)).fetchall()
        return [dict(r) for r in rows]


def sales_by_category():
    with get_db() as c:
        rows = c.execute("""
            SELECT COALESCE(p.category, 'Без категории') as category,
                   COUNT(si.id) as items_count,
                   COALESCE(SUM(si.quantity), 0) as qty,
                   COALESCE(SUM(si.quantity * si.price), 0) as revenue
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            GROUP BY p.category
            ORDER BY revenue DESC
        """).fetchall()
        return [dict(r) for r in rows]


def top_products(limit=10):
    with get_db() as c:
        rows = c.execute("""
            SELECT p.name, p.category,
                   SUM(si.quantity) as qty,
                   SUM(si.quantity * si.price) as revenue
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            GROUP BY si.product_id
            ORDER BY revenue DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]


def sales_by_employee():
    with get_db() as c:
        rows = c.execute("""
            SELECT u.full_name,
                   COUNT(s.id) as sales_count,
                   COALESCE(SUM(s.total), 0) as revenue
            FROM users u
            LEFT JOIN sales s ON s.user_id = u.id
            WHERE u.role = 'pharmacist'
            GROUP BY u.id
            ORDER BY revenue DESC
        """).fetchall()
        return [dict(r) for r in rows]


def sales_by_hour():
    with get_db() as c:
        rows = c.execute("""
            SELECT CAST(strftime('%H', created_at) AS INTEGER) as hour,
                   COUNT(*) as cnt,
                   COALESCE(SUM(total), 0) as total
            FROM sales
            GROUP BY hour
            ORDER BY hour
        """).fetchall()
        return [dict(r) for r in rows]


def stock_by_category():
    with get_db() as c:
        rows = c.execute("""
            SELECT COALESCE(category, 'Без категории') as category,
                   COUNT(*) as products,
                   COALESCE(SUM(stock), 0) as total_stock,
                   COALESCE(SUM(price * stock), 0) as value
            FROM products
            GROUP BY category
            ORDER BY value DESC
        """).fetchall()
        return [dict(r) for r in rows]


def find_sale_by_id(sale_id):
    with get_db() as c:
        row = c.execute("""
            SELECT s.*, u.full_name as user_name
            FROM sales s
            JOIN users u ON u.id = s.user_id
            WHERE s.id = ?
        """, (sale_id,)).fetchone()
        if not row:
            return None
        sale = dict(row)

        items_rows = c.execute("""
            SELECT si.*, p.name as product_name
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            WHERE si.sale_id = ?
        """, (sale_id,)).fetchall()
        sale["items"] = [dict(r) for r in items_rows]

        already_returned = c.execute("""
            SELECT ri.product_id, COALESCE(SUM(ri.quantity), 0) as qty
            FROM return_items ri
            JOIN returns r ON r.id = ri.return_id
            WHERE r.sale_id = ?
            GROUP BY ri.product_id
        """, (sale_id,)).fetchall()
        returned_map = {row["product_id"]: row["qty"] for row in already_returned}

        for item in sale["items"]:
            item["returned"] = returned_map.get(item["product_id"], 0)
            item["available_to_return"] = item["quantity"] - item["returned"]

        return sale


def sales_today():
    with get_db() as c:
        rows = c.execute("""
            SELECT s.*, u.full_name as user_name
            FROM sales s
            JOIN users u ON u.id = s.user_id
            WHERE date(s.created_at) = date('now', 'localtime')
            ORDER BY s.created_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def sale_has_returns(sale_id):
    with get_db() as c:
        row = c.execute(
            "SELECT COUNT(*) as c, COALESCE(SUM(total), 0) as t "
            "FROM returns WHERE sale_id = ?",
            (sale_id,)
        ).fetchone()
        return {"count": row["c"], "total": row["t"]}


def get_returned_quantities(sale_id):
    with get_db() as c:
        rows = c.execute("""
            SELECT product_id, COALESCE(SUM(quantity), 0) as returned_qty
            FROM return_items ri
            JOIN returns r ON r.id = ri.return_id
            WHERE r.sale_id = ?
            GROUP BY product_id
        """, (sale_id,)).fetchall()
        return {r["product_id"]: r["returned_qty"] for r in rows}


def get_sale_with_items_for_return(sale_id):
    with get_db() as c:
        sale = c.execute("""
            SELECT s.*, u.full_name as user_name
            FROM sales s
            JOIN users u ON u.id = s.user_id
            WHERE s.id = ?
        """, (sale_id,)).fetchone()
        if not sale:
            return None

        items_rows = c.execute("""
            SELECT si.*, p.name as product_name, p.stock as current_stock
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            WHERE si.sale_id = ?
        """, (sale_id,)).fetchall()

    returned = get_returned_quantities(sale_id)
    items = []
    for r in items_rows:
        already_returned = returned.get(r["product_id"], 0)
        items.append({
            **dict(r),
            "already_returned": already_returned,
            "available_to_return": r["quantity"] - already_returned,
        })

    return {"sale": dict(sale), "items": items}


def create_return(sale_id, user_id, items, reason=""):
    if not items:
        raise ValueError("Не выбраны позиции для возврата")

    with get_db() as c:
        sale = c.execute("SELECT id FROM sales WHERE id = ?", (sale_id,)).fetchone()
        if not sale:
            raise ValueError("Чек не найден")

        already_returned = {}
        rows = c.execute("""
            SELECT ri.product_id, COALESCE(SUM(ri.quantity), 0) as q
            FROM return_items ri
            JOIN returns r ON r.id = ri.return_id
            WHERE r.sale_id = ?
            GROUP BY ri.product_id
        """, (sale_id,)).fetchall()
        for r in rows:
            already_returned[r["product_id"]] = r["q"]

        sale_items_rows = c.execute(
            "SELECT product_id, quantity, price FROM sale_items WHERE sale_id = ?",
            (sale_id,)
        ).fetchall()
        sold_qty = {r["product_id"]: r["quantity"] for r in sale_items_rows}
        sold_price = {r["product_id"]: r["price"] for r in sale_items_rows}

        for it in items:
            pid = it["product_id"]
            qty = it["quantity"]
            if pid not in sold_qty:
                raise ValueError("Товар не из этого чека")
            max_available = sold_qty[pid] - already_returned.get(pid, 0)
            if qty < 1 or qty > max_available:
                raise ValueError(
                    f"Нельзя вернуть {qty} шт.: максимум {max_available}"
                )

        total = sum(it["quantity"] * sold_price[it["product_id"]] for it in items)

        cur = c.execute("""
            INSERT INTO returns (sale_id, user_id, total, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (sale_id, user_id, total, reason, datetime.now().isoformat()))
        return_id = cur.lastrowid

        for it in items:
            pid = it["product_id"]
            qty = it["quantity"]
            c.execute("""
                INSERT INTO return_items (return_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (return_id, pid, qty, sold_price[pid]))
            c.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (qty, pid)
            )

            batches_total = c.execute(
                "SELECT COALESCE(SUM(quantity), 0) as t FROM product_batches WHERE product_id = ?",
                (pid,)
            ).fetchone()["t"]
            if batches_total >= 0:
                latest = c.execute("""
                    SELECT id FROM product_batches
                    WHERE product_id = ?
                    ORDER BY (expiry_date IS NULL), expiry_date DESC, received_at DESC
                    LIMIT 1
                """, (pid,)).fetchone()
                if latest:
                    c.execute(
                        "UPDATE product_batches SET quantity = quantity + ? WHERE id = ?",
                        (qty, latest["id"])
                    )
                else:
                    c.execute("""
                        INSERT INTO product_batches
                            (product_id, series, quantity, initial_qty,
                             purchase_price, expiry_date, received_at, notes)
                        VALUES (?, NULL, ?, ?, 0, NULL, ?, 'Возврат покупателя')
                    """, (pid, qty, qty, datetime.now().isoformat()))

        rx_rows = c.execute(
            "SELECT id, product_id, quantity_used FROM prescriptions WHERE sale_id = ?",
            (sale_id,)
        ).fetchall()
        returned_by_product = {}
        for it in items:
            returned_by_product[it["product_id"]] = returned_by_product.get(
                it["product_id"], 0
            ) + it["quantity"]

        for rx in rx_rows:
            if rx["product_id"] in returned_by_product:
                returned_qty = returned_by_product[rx["product_id"]]
                new_used = max(0, rx["quantity_used"] - returned_qty)
                new_status = "active" if new_used < rx["quantity_used"] else "used"
                if new_used == 0:
                    new_status = "active"
                c.execute(
                    "UPDATE prescriptions SET quantity_used = ?, status = ? WHERE id = ?",
                    (new_used, new_status, rx["id"])
                )

        return return_id


def list_returns(limit=200):
    with get_db() as c:
        rows = c.execute("""
            SELECT r.*, u.full_name as user_name, r.sale_id as sale_id
            FROM returns r
            JOIN users u ON u.id = r.user_id
            ORDER BY r.created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_return_items(return_id):
    with get_db() as c:
        rows = c.execute("""
            SELECT ri.*, p.name as product_name
            FROM return_items ri
            JOIN products p ON p.id = ri.product_id
            WHERE ri.return_id = ?
        """, (return_id,)).fetchall()
        return [dict(r) for r in rows]


def returns_stats():
    with get_db() as c:
        today = c.execute(
            "SELECT COUNT(*) as cnt, COALESCE(SUM(total), 0) as t FROM returns WHERE date(created_at) = date('now', 'localtime')"
        ).fetchone()
        month = c.execute(
            "SELECT COUNT(*) as cnt, COALESCE(SUM(total), 0) as t FROM returns WHERE date(created_at) >= date('now', 'localtime', 'start of month')"
        ).fetchone()
        total = c.execute(
            "SELECT COUNT(*) as cnt, COALESCE(SUM(total), 0) as t FROM returns"
        ).fetchone()
        return {
            "today_count": today["cnt"], "today_total": today["t"],
            "month_count": month["cnt"], "month_total": month["t"],
            "total_count": total["cnt"], "total_total": total["t"],
        }


def find_sale_by_id(sale_id):
    data = get_sale_with_items_for_return(sale_id)
    if not data:
        return None
    sale = data["sale"]
    items = []
    for it in data["items"]:
        items.append({
            "product_id":        it["product_id"],
            "product_name":      it["product_name"],
            "quantity":          it["quantity"],
            "price":             it["price"],
            "returned":          it["already_returned"],
            "available_to_return": it["available_to_return"],
        })
    return {
        "id":          sale["id"],
        "created_at":  sale["created_at"],
        "user_name":   sale["user_name"],
        "total":       sale["total"],
        "discount":    sale.get("discount", 0),
        "items":       items,
    }


def sales_today():
    with get_db() as c:
        rows = c.execute("""
            SELECT s.*, u.full_name as user_name
            FROM sales s
            JOIN users u ON u.id = s.user_id
            WHERE date(s.created_at) = date('now', 'localtime')
            ORDER BY s.created_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def sale_has_returns(sale_id):
    with get_db() as c:
        row = c.execute("""
            SELECT COUNT(*) as count, COALESCE(SUM(total), 0) as total
            FROM returns WHERE sale_id = ?
        """, (sale_id,)).fetchone()
        return {"count": row["count"], "total": row["total"]}


def log_action(user_id, action, target_type=None, target_id=None, details=None):
    if user_id is None:
        return
    with get_db() as c:
        c.execute("""
            INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, action, target_type, target_id, details, datetime.now().isoformat()))


def list_audit(limit=500, user_id=None, action_type=None, search=""):
    with get_db() as c:
        where = []
        params = []
        if user_id:
            where.append("a.user_id = ?")
            params.append(user_id)
        if action_type and action_type != "all":
            where.append("a.action = ?")
            params.append(action_type)
        if search:
            q = f"%{search.lower()}%"
            where.append("(PYLOWER(a.details) LIKE ? OR PYLOWER(u.full_name) LIKE ?)")
            params.extend([q, q])
        params.append(limit)
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        rows = c.execute(f"""
            SELECT a.*, u.full_name as user_name, u.role as user_role
            FROM audit_log a
            JOIN users u ON u.id = a.user_id
            {where_sql}
            ORDER BY a.created_at DESC
            LIMIT ?
        """, params).fetchall()
        return [dict(r) for r in rows]


def audit_action_types():
    with get_db() as c:
        rows = c.execute("SELECT DISTINCT action FROM audit_log ORDER BY action").fetchall()
        return [r["action"] for r in rows]


def change_password(user_id, old_password, new_password):
    with get_db() as c:
        row = c.execute(
            "SELECT password FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not row:
            return False, "Пользователь не найден"
        if row["password"] != _h(old_password):
            return False, "Неверный текущий пароль"
        if len(new_password) < 3:
            return False, "Новый пароль слишком короткий"
        c.execute("UPDATE users SET password = ? WHERE id = ?",
                  (_h(new_password), user_id))
        return True, "Пароль изменён"


def add_supplier(data):
    with get_db() as c:
        cur = c.execute("""
            INSERT INTO suppliers (name, contact_person, phone, email, address, inn, notes, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """, (
            data.get("name"), data.get("contact_person"), data.get("phone"),
            data.get("email"), data.get("address"), data.get("inn"),
            data.get("notes"), datetime.now().isoformat()
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_add', 'supplier', ?, ?, ?)",
                      (_current_user_id, cur.lastrowid,
                       f"Добавлен поставщик: {data.get('name')}",
                       datetime.now().isoformat()))
        return cur.lastrowid


def update_supplier(supplier_id, data):
    with get_db() as c:
        c.execute("""
            UPDATE suppliers SET
                name = ?, contact_person = ?, phone = ?, email = ?,
                address = ?, inn = ?, notes = ?, is_active = ?
            WHERE id = ?
        """, (
            data.get("name"), data.get("contact_person"), data.get("phone"),
            data.get("email"), data.get("address"), data.get("inn"),
            data.get("notes"), 1 if data.get("is_active", True) else 0,
            supplier_id
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_edit', 'supplier', ?, ?, ?)",
                      (_current_user_id, supplier_id,
                       f"Изменён поставщик: {data.get('name')}",
                       datetime.now().isoformat()))


def delete_supplier(supplier_id):
    with get_db() as c:
        row = c.execute("SELECT name FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        name = row["name"] if row else "?"
        c.execute("DELETE FROM suppliers WHERE id = ?", (supplier_id,))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_delete', 'supplier', ?, ?, ?)",
                      (_current_user_id, supplier_id,
                       f"Удалён поставщик: {name}",
                       datetime.now().isoformat()))


def list_suppliers(active_only=False, search=""):
    with get_db() as c:
        where = []
        params = []
        if active_only:
            where.append("is_active = 1")
        if search:
            q = f"%{search.lower()}%"
            where.append("(PYLOWER(name) LIKE ? OR PYLOWER(contact_person) LIKE ? OR phone LIKE ? OR inn LIKE ?)")
            params.extend([q, q, q, q])
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        rows = c.execute(f"SELECT * FROM suppliers {where_sql} ORDER BY name", params).fetchall()
        return [dict(r) for r in rows]


def get_supplier(supplier_id):
    with get_db() as c:
        row = c.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        return dict(row) if row else None


def supplier_stats():
    with get_db() as c:
        total = c.execute("SELECT COUNT(*) as c FROM suppliers").fetchone()
        active = c.execute("SELECT COUNT(*) as c FROM suppliers WHERE is_active = 1").fetchone()
        return {"total": total["c"], "active": active["c"]}


def create_purchase_order(supplier_id, user_id, items, notes=""):
    if not items:
        raise ValueError("Не выбрано ни одной позиции для заявки")

    with get_db() as c:
        total = sum(it["quantity"] * it["price"] for it in items)
        cur = c.execute("""
            INSERT INTO purchase_orders (supplier_id, user_id, status, total, notes, created_at)
            VALUES (?, ?, 'draft', ?, ?, ?)
        """, (supplier_id, user_id, total, notes, datetime.now().isoformat()))
        order_id = cur.lastrowid

        for it in items:
            c.execute("""
                INSERT INTO purchase_order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, it["product_id"], it["quantity"], it["price"]))

        c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_create', 'order', ?, ?, ?)",
                  (user_id, order_id,
                   f"Создана заявка #{order_id}, позиций: {len(items)}, сумма: {total:.2f}",
                   datetime.now().isoformat()))
        return order_id


def list_purchase_orders(status_filter=None, limit=200):
    with get_db() as c:
        where = []
        params = []
        if status_filter and status_filter != "all":
            where.append("o.status = ?")
            params.append(status_filter)
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        params.append(limit)
        rows = c.execute(f"""
            SELECT o.*, s.name as supplier_name, u.full_name as user_name
            FROM purchase_orders o
            JOIN suppliers s ON s.id = o.supplier_id
            JOIN users u ON u.id = o.user_id
            {where_sql}
            ORDER BY o.created_at DESC
            LIMIT ?
        """, params).fetchall()
        return [dict(r) for r in rows]


def get_purchase_order(order_id):
    with get_db() as c:
        order = c.execute("""
            SELECT o.*, s.name as supplier_name, s.contact_person, s.phone, s.email,
                   u.full_name as user_name
            FROM purchase_orders o
            JOIN suppliers s ON s.id = o.supplier_id
            JOIN users u ON u.id = o.user_id
            WHERE o.id = ?
        """, (order_id,)).fetchone()
        if not order:
            return None

        items = c.execute("""
            SELECT oi.*, p.name as product_name, p.stock as current_stock,
                   p.barcode, p.category
            FROM purchase_order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = ?
            ORDER BY p.name
        """, (order_id,)).fetchall()

        return {**dict(order), "items": [dict(i) for i in items]}


def update_purchase_order_status(order_id, new_status):
    with get_db() as c:
        timestamp_field = None
        if new_status == "sent":
            timestamp_field = "sent_at"
        elif new_status == "received":
            timestamp_field = "received_at"

        if timestamp_field:
            c.execute(f"UPDATE purchase_orders SET status = ?, {timestamp_field} = ? WHERE id = ?",
                      (new_status, datetime.now().isoformat(), order_id))
        else:
            c.execute("UPDATE purchase_orders SET status = ? WHERE id = ?",
                      (new_status, order_id))

        if _current_user_id:
            status_label = {
                "draft": "черновик", "sent": "отправлена",
                "received": "принята", "cancelled": "отменена"
            }.get(new_status, new_status)
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_status', 'order', ?, ?, ?)",
                      (_current_user_id, order_id,
                       f"Заявка #{order_id} → {status_label}",
                       datetime.now().isoformat()))


def receive_purchase_order(order_id, received_items, user_id):
    """received_items: [{item_id, received_qty}, ...]"""
    with get_db() as c:
        for ri in received_items:
            row = c.execute(
                "SELECT product_id, quantity, received_qty FROM purchase_order_items WHERE id = ?",
                (ri["item_id"],)
            ).fetchone()
            if not row:
                continue

            new_received = ri["received_qty"]
            delta = new_received - row["received_qty"]

            if delta != 0:
                c.execute(
                    "UPDATE purchase_order_items SET received_qty = ? WHERE id = ?",
                    (new_received, ri["item_id"])
                )
                c.execute(
                    "UPDATE products SET stock = stock + ? WHERE id = ?",
                    (delta, row["product_id"])
                )

        all_items = c.execute(
            "SELECT quantity, received_qty FROM purchase_order_items WHERE order_id = ?",
            (order_id,)
        ).fetchall()
        all_received = all(r["received_qty"] >= r["quantity"] for r in all_items)
        any_received = any(r["received_qty"] > 0 for r in all_items)

        if all_received:
            c.execute(
                "UPDATE purchase_orders SET status = 'received', received_at = ? WHERE id = ?",
                (datetime.now().isoformat(), order_id)
            )
            status = "received"
        elif any_received:
            c.execute(
                "UPDATE purchase_orders SET status = 'partial' WHERE id = ?",
                (order_id,)
            )
            status = "partial"
        else:
            status = "sent"

        c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_receive', 'order', ?, ?, ?)",
                  (user_id, order_id,
                   f"Приёмка заявки #{order_id} → статус: {status}",
                   datetime.now().isoformat()))


def delete_purchase_order(order_id):
    with get_db() as c:
        row = c.execute("SELECT status FROM purchase_orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            return False
        if row["status"] in ("received", "partial"):
            raise ValueError("Нельзя удалить заявку с принятым товаром")

        c.execute("DELETE FROM purchase_orders WHERE id = ?", (order_id,))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_delete', 'order', ?, ?, ?)",
                      (_current_user_id, order_id,
                       f"Удалена заявка #{order_id}",
                       datetime.now().isoformat()))
        return True


def orders_stats():
    with get_db() as c:
        draft     = c.execute("SELECT COUNT(*) as c FROM purchase_orders WHERE status = 'draft'").fetchone()
        sent      = c.execute("SELECT COUNT(*) as c FROM purchase_orders WHERE status = 'sent'").fetchone()
        partial   = c.execute("SELECT COUNT(*) as c FROM purchase_orders WHERE status = 'partial'").fetchone()
        received  = c.execute("SELECT COUNT(*) as c FROM purchase_orders WHERE status = 'received'").fetchone()
        total     = c.execute("SELECT COUNT(*) as c FROM purchase_orders").fetchone()
        return {
            "draft": draft["c"], "sent": sent["c"], "partial": partial["c"],
            "received": received["c"], "total": total["c"],
        }


def auto_replenishment_suggestions(threshold=5):
    """Товары с низким остатком — кандидаты на пополнение"""
    with get_db() as c:
        rows = c.execute("""
            SELECT * FROM products WHERE stock <= ? ORDER BY stock, name
        """, (threshold,)).fetchall()
        return [dict(r) for r in rows]


def add_supplier(data):
    with get_db() as c:
        cur = c.execute("""
            INSERT INTO suppliers (name, contact_person, phone, email, address, inn, notes, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """, (
            data.get("name"), data.get("contact_person"),
            data.get("phone"), data.get("email"),
            data.get("address"), data.get("inn"),
            data.get("notes"),
            datetime.now().isoformat()
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_add', 'supplier', ?, ?, ?)",
                      (_current_user_id, cur.lastrowid,
                       f"Добавлен поставщик: {data.get('name')}",
                       datetime.now().isoformat()))
        return cur.lastrowid


def update_supplier(supplier_id, data):
    with get_db() as c:
        c.execute("""
            UPDATE suppliers SET
                name = ?, contact_person = ?, phone = ?,
                email = ?, address = ?, inn = ?, notes = ?
            WHERE id = ?
        """, (
            data.get("name"), data.get("contact_person"),
            data.get("phone"), data.get("email"),
            data.get("address"), data.get("inn"),
            data.get("notes"),
            supplier_id
        ))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_edit', 'supplier', ?, ?, ?)",
                      (_current_user_id, supplier_id,
                       f"Изменён поставщик: {data.get('name')}",
                       datetime.now().isoformat()))


def delete_supplier(supplier_id):
    with get_db() as c:
        row = c.execute("SELECT name FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        name = row["name"] if row else "?"
        orders = c.execute(
            "SELECT COUNT(*) as cnt FROM purchase_orders WHERE supplier_id = ?",
            (supplier_id,)
        ).fetchone()
        if orders["cnt"] > 0:
            c.execute("UPDATE suppliers SET is_active = 0 WHERE id = ?", (supplier_id,))
            action = "deactivated"
        else:
            c.execute("DELETE FROM suppliers WHERE id = ?", (supplier_id,))
            action = "deleted"
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'supplier_delete', 'supplier', ?, ?, ?)",
                      (_current_user_id, supplier_id,
                       f"Поставщик {action}: {name}",
                       datetime.now().isoformat()))


def list_suppliers(include_inactive=False):
    with get_db() as c:
        if include_inactive:
            rows = c.execute("SELECT * FROM suppliers ORDER BY is_active DESC, name").fetchall()
        else:
            rows = c.execute("SELECT * FROM suppliers WHERE is_active = 1 ORDER BY name").fetchall()
        return [dict(r) for r in rows]


def get_supplier(supplier_id):
    with get_db() as c:
        row = c.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        return dict(row) if row else None


def supplier_stats(supplier_id):
    with get_db() as c:
        row = c.execute("""
            SELECT COUNT(*) as orders_count,
                   COALESCE(SUM(CASE WHEN status='received' THEN total ELSE 0 END), 0) as total_spent,
                   MAX(created_at) as last_order
            FROM purchase_orders WHERE supplier_id = ?
        """, (supplier_id,)).fetchone()
        return dict(row)


def create_purchase_order(supplier_id, user_id, items, notes=""):
    if not items:
        raise ValueError("Не указаны позиции для заявки")
    with get_db() as c:
        total = sum(it["quantity"] * it["price"] for it in items)
        cur = c.execute("""
            INSERT INTO purchase_orders (supplier_id, user_id, status, total, notes, created_at)
            VALUES (?, ?, 'draft', ?, ?, ?)
        """, (supplier_id, user_id, total, notes, datetime.now().isoformat()))
        order_id = cur.lastrowid
        for it in items:
            c.execute("""
                INSERT INTO purchase_order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, it["product_id"], it["quantity"], it["price"]))
        c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_create', 'order', ?, ?, ?)",
                  (user_id, order_id,
                   f"Создана заявка #{order_id} на {total:.2f}, позиций: {len(items)}",
                   datetime.now().isoformat()))
        return order_id


def list_purchase_orders(status_filter=None, limit=200):
    with get_db() as c:
        if status_filter and status_filter != "all":
            rows = c.execute("""
                SELECT o.*, s.name as supplier_name, u.full_name as user_name
                FROM purchase_orders o
                JOIN suppliers s ON s.id = o.supplier_id
                JOIN users u ON u.id = o.user_id
                WHERE o.status = ?
                ORDER BY o.created_at DESC
                LIMIT ?
            """, (status_filter, limit)).fetchall()
        else:
            rows = c.execute("""
                SELECT o.*, s.name as supplier_name, u.full_name as user_name
                FROM purchase_orders o
                JOIN suppliers s ON s.id = o.supplier_id
                JOIN users u ON u.id = o.user_id
                ORDER BY o.created_at DESC
                LIMIT ?
            """, (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_purchase_order(order_id):
    with get_db() as c:
        order = c.execute("""
            SELECT o.*, s.name as supplier_name, s.contact_person, s.phone, s.email,
                   u.full_name as user_name
            FROM purchase_orders o
            JOIN suppliers s ON s.id = o.supplier_id
            JOIN users u ON u.id = o.user_id
            WHERE o.id = ?
        """, (order_id,)).fetchone()
        if not order:
            return None
        items = c.execute("""
            SELECT oi.*, p.name as product_name, p.category, p.stock as current_stock
            FROM purchase_order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = ?
        """, (order_id,)).fetchall()
        return {"order": dict(order), "items": [dict(it) for it in items]}


def update_order_status(order_id, new_status):
    with get_db() as c:
        if new_status == "sent":
            c.execute("UPDATE purchase_orders SET status = 'sent', sent_at = ? WHERE id = ?",
                      (datetime.now().isoformat(), order_id))
        elif new_status == "cancelled":
            c.execute("UPDATE purchase_orders SET status = 'cancelled' WHERE id = ?",
                      (order_id,))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_status', 'order', ?, ?, ?)",
                      (_current_user_id, order_id,
                       f"Статус заявки #{order_id} изменён на: {new_status}",
                       datetime.now().isoformat()))


def receive_order_items(order_id, received_items):
    """Принять товары по заявке. Каждый элемент received_items может содержать:
    product_id, quantity (обязательно), series, expiry_date (опционально)."""
    with get_db() as c:
        order = c.execute("SELECT * FROM purchase_orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise ValueError("Заявка не найдена")
        if order["status"] not in ("sent", "partial"):
            raise ValueError(f"Нельзя принять заявку в статусе '{order['status']}'")

        order_items = c.execute(
            "SELECT * FROM purchase_order_items WHERE order_id = ?",
            (order_id,)
        ).fetchall()
        items_map = {it["product_id"]: dict(it) for it in order_items}

        for ri in received_items:
            pid = ri["product_id"]
            qty = ri["quantity"]
            if pid not in items_map:
                raise ValueError("Товар не из этой заявки")
            it = items_map[pid]
            max_remaining = it["quantity"] - it["received_qty"]
            if qty < 0 or qty > max_remaining:
                raise ValueError(f"Можно принять не более {max_remaining} шт.")

        for ri in received_items:
            pid = ri["product_id"]
            qty = ri["quantity"]
            if qty == 0:
                continue
            it = items_map[pid]
            c.execute(
                "UPDATE purchase_order_items SET received_qty = received_qty + ? WHERE id = ?",
                (qty, it["id"])
            )
            c.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (qty, pid)
            )

            c.execute("""
                INSERT INTO product_batches
                    (product_id, series, quantity, initial_qty, purchase_price,
                     expiry_date, received_at, supplier_id, order_id, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pid,
                ri.get("series"),
                qty, qty,
                it["price"],
                ri.get("expiry_date"),
                datetime.now().isoformat(),
                order["supplier_id"],
                order_id,
                f"Приёмка по заявке #{order_id}"
            ))

        order_items_after = c.execute(
            "SELECT quantity, received_qty FROM purchase_order_items WHERE order_id = ?",
            (order_id,)
        ).fetchall()
        all_received = all(it["received_qty"] >= it["quantity"] for it in order_items_after)
        any_received = any(it["received_qty"] > 0 for it in order_items_after)

        if all_received:
            new_status = "received"
            c.execute("UPDATE purchase_orders SET status = ?, received_at = ? WHERE id = ?",
                      (new_status, datetime.now().isoformat(), order_id))
        elif any_received:
            new_status = "partial"
            c.execute("UPDATE purchase_orders SET status = ? WHERE id = ?",
                      (new_status, order_id))
        else:
            new_status = order["status"]

        if _current_user_id:
            received_total = sum(r["quantity"] for r in received_items if r["quantity"] > 0)
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_receive', 'order', ?, ?, ?)",
                      (_current_user_id, order_id,
                       f"Приёмка заявки #{order_id}: получено {received_total} шт., статус: {new_status}",
                       datetime.now().isoformat()))

        return new_status


def delete_purchase_order(order_id):
    with get_db() as c:
        row = c.execute("SELECT status FROM purchase_orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            return
        if row["status"] in ("received", "partial"):
            raise ValueError("Нельзя удалить заявку, по которой уже получен товар")
        c.execute("DELETE FROM purchase_orders WHERE id = ?", (order_id,))
        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'order_delete', 'order', ?, ?, ?)",
                      (_current_user_id, order_id,
                       f"Удалена заявка #{order_id}",
                       datetime.now().isoformat()))


def orders_stats():
    with get_db() as c:
        rows = c.execute("""
            SELECT status, COUNT(*) as cnt, COALESCE(SUM(total), 0) as total
            FROM purchase_orders
            GROUP BY status
        """).fetchall()
        result = {"draft": 0, "sent": 0, "partial": 0, "received": 0, "cancelled": 0,
                  "total_count": 0, "total_value": 0}
        for r in rows:
            result[r["status"]] = r["cnt"]
            result["total_count"] += r["cnt"]
            if r["status"] == "received":
                result["total_value"] += r["total"]
        return result


def auto_replenishment_suggestions(threshold=5, target_qty=20):
    with get_db() as c:
        rows = c.execute("""
            SELECT id, name, stock, price, category
            FROM products
            WHERE stock <= ?
            ORDER BY stock ASC, name
        """, (threshold,)).fetchall()
        suggestions = []
        for r in rows:
            need = max(1, target_qty - r["stock"])
            suggestions.append({
                "product_id": r["id"],
                "product_name": r["name"],
                "category": r["category"],
                "current_stock": r["stock"],
                "suggested_qty": need,
                "price": r["price"],
            })
        return suggestions


def add_batch(product_id, series, quantity, purchase_price, expiry_date,
              supplier_id=None, order_id=None, notes=None):
    with get_db() as c:
        cur = c.execute("""
            INSERT INTO product_batches (
                product_id, series, quantity, initial_qty,
                purchase_price, expiry_date, received_at,
                supplier_id, order_id, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (product_id, series, quantity, quantity,
              purchase_price, expiry_date, datetime.now().isoformat(),
              supplier_id, order_id, notes))
        batch_id = cur.lastrowid

        c.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (quantity, product_id)
        )

        row = c.execute("""
            SELECT MIN(expiry_date) as nearest_expiry
            FROM product_batches
            WHERE product_id = ? AND quantity > 0
        """, (product_id,)).fetchone()
        if row and row["nearest_expiry"]:
            c.execute(
                "UPDATE products SET expiry_date = ? WHERE id = ?",
                (row["nearest_expiry"], product_id)
            )

        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'batch_add', 'batch', ?, ?, ?)",
                      (_current_user_id, batch_id,
                       f"Добавлена партия #{batch_id}: серия {series or '—'}, кол-во {quantity}, срок до {expiry_date or '—'}",
                       datetime.now().isoformat()))
        return batch_id


def list_batches(product_id=None, only_available=False, only_expiring=False):
    with get_db() as c:
        conditions = []
        params = []
        if product_id:
            conditions.append("b.product_id = ?")
            params.append(product_id)
        if only_available:
            conditions.append("b.quantity > 0")
        if only_expiring:
            conditions.append("date(b.expiry_date) <= date('now', 'localtime', '+30 days') AND b.quantity > 0")

        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        rows = c.execute(f"""
            SELECT b.*, p.name as product_name, p.category,
                   s.name as supplier_name
            FROM product_batches b
            JOIN products p ON p.id = b.product_id
            LEFT JOIN suppliers s ON s.id = b.supplier_id
            {where}
            ORDER BY b.expiry_date ASC, b.received_at ASC
        """, params).fetchall()
        return [dict(r) for r in rows]


def get_batch(batch_id):
    with get_db() as c:
        row = c.execute("""
            SELECT b.*, p.name as product_name, s.name as supplier_name
            FROM product_batches b
            JOIN products p ON p.id = b.product_id
            LEFT JOIN suppliers s ON s.id = b.supplier_id
            WHERE b.id = ?
        """, (batch_id,)).fetchone()
        return dict(row) if row else None


def get_available_batches_fifo(product_id):
    with get_db() as c:
        rows = c.execute("""
            SELECT * FROM product_batches
            WHERE product_id = ? AND quantity > 0
              AND (date(expiry_date) >= date('now', 'localtime') OR expiry_date IS NULL)
            ORDER BY
                CASE WHEN expiry_date IS NULL THEN 1 ELSE 0 END,
                expiry_date ASC,
                received_at ASC
        """, (product_id,)).fetchall()
        return [dict(r) for r in rows]


def get_total_available_stock(product_id):
    with get_db() as c:
        batches = get_available_batches_fifo(product_id)
        if batches:
            return sum(b["quantity"] for b in batches)
        row = c.execute("SELECT stock FROM products WHERE id = ?",
                        (product_id,)).fetchone()
        return row["stock"] if row else 0


def deduct_from_batches_fifo(c, product_id, quantity_needed):
    rows = c.execute("""
        SELECT * FROM product_batches
        WHERE product_id = ? AND quantity > 0
          AND (date(expiry_date) >= date('now', 'localtime') OR expiry_date IS NULL)
        ORDER BY
            CASE WHEN expiry_date IS NULL THEN 1 ELSE 0 END,
            expiry_date ASC,
            received_at ASC
    """, (product_id,)).fetchall()

    if not rows:
        return [{"batch_id": None, "quantity": quantity_needed}]

    total_available = sum(r["quantity"] for r in rows)
    if total_available < quantity_needed:
        raise ValueError(
            f"Недостаточно товара в партиях: нужно {quantity_needed}, доступно {total_available}"
        )

    deductions = []
    remaining = quantity_needed
    for row in rows:
        if remaining <= 0:
            break
        take = min(row["quantity"], remaining)
        c.execute(
            "UPDATE product_batches SET quantity = quantity - ? WHERE id = ?",
            (take, row["id"])
        )
        deductions.append({"batch_id": row["id"], "quantity": take})
        remaining -= take

    new_expiry_row = c.execute("""
        SELECT MIN(expiry_date) as nearest_expiry
        FROM product_batches
        WHERE product_id = ? AND quantity > 0
    """, (product_id,)).fetchone()
    if new_expiry_row:
        c.execute(
            "UPDATE products SET expiry_date = ? WHERE id = ?",
            (new_expiry_row["nearest_expiry"], product_id)
        )

    return deductions


def update_batch(batch_id, series=None, expiry_date=None, purchase_price=None, notes=None):
    with get_db() as c:
        existing = c.execute(
            "SELECT * FROM product_batches WHERE id = ?", (batch_id,)
        ).fetchone()
        if not existing:
            raise ValueError("Партия не найдена")

        c.execute("""
            UPDATE product_batches SET
                series = COALESCE(?, series),
                expiry_date = COALESCE(?, expiry_date),
                purchase_price = COALESCE(?, purchase_price),
                notes = COALESCE(?, notes)
            WHERE id = ?
        """, (series, expiry_date, purchase_price, notes, batch_id))

        if expiry_date:
            new_row = c.execute("""
                SELECT MIN(expiry_date) as nearest
                FROM product_batches
                WHERE product_id = ? AND quantity > 0
            """, (existing["product_id"],)).fetchone()
            if new_row and new_row["nearest"]:
                c.execute(
                    "UPDATE products SET expiry_date = ? WHERE id = ?",
                    (new_row["nearest"], existing["product_id"])
                )

        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'batch_edit', 'batch', ?, ?, ?)",
                      (_current_user_id, batch_id,
                       f"Изменена партия #{batch_id}",
                       datetime.now().isoformat()))


def write_off_batch(batch_id, reason="Списание просроченной партии"):
    with get_db() as c:
        batch = c.execute(
            "SELECT * FROM product_batches WHERE id = ?", (batch_id,)
        ).fetchone()
        if not batch:
            raise ValueError("Партия не найдена")
        qty = batch["quantity"]
        if qty == 0:
            raise ValueError("Партия уже пуста")

        c.execute(
            "UPDATE product_batches SET quantity = 0, notes = ? WHERE id = ?",
            (f"Списано: {reason}", batch_id)
        )
        c.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ?",
            (qty, batch["product_id"])
        )

        new_row = c.execute("""
            SELECT MIN(expiry_date) as nearest
            FROM product_batches
            WHERE product_id = ? AND quantity > 0
        """, (batch["product_id"],)).fetchone()
        if new_row:
            c.execute(
                "UPDATE products SET expiry_date = ? WHERE id = ?",
                (new_row["nearest"], batch["product_id"])
            )

        if _current_user_id:
            c.execute("INSERT INTO audit_log (user_id, action, target_type, target_id, details, created_at) VALUES (?, 'batch_writeoff', 'batch', ?, ?, ?)",
                      (_current_user_id, batch_id,
                       f"Списана партия #{batch_id}: {qty} шт. ({reason})",
                       datetime.now().isoformat()))


def batches_stats():
    with get_db() as c:
        total = c.execute(
            "SELECT COUNT(*) as cnt FROM product_batches WHERE quantity > 0"
        ).fetchone()
        expiring_30 = c.execute("""
            SELECT COUNT(*) as cnt FROM product_batches
            WHERE quantity > 0
              AND date(expiry_date) <= date('now', 'localtime', '+30 days')
              AND date(expiry_date) >= date('now', 'localtime')
        """).fetchone()
        expired = c.execute("""
            SELECT COUNT(*) as cnt, COALESCE(SUM(quantity), 0) as qty
            FROM product_batches
            WHERE quantity > 0 AND date(expiry_date) < date('now', 'localtime')
        """).fetchone()
        total_value = c.execute("""
            SELECT COALESCE(SUM(quantity * purchase_price), 0) as v
            FROM product_batches WHERE quantity > 0
        """).fetchone()
        return {
            "total_batches": total["cnt"],
            "expiring_soon": expiring_30["cnt"],
            "expired_batches": expired["cnt"],
            "expired_qty": expired["qty"],
            "total_value": total_value["v"],
        }


def sync_stock_from_batches():
    with get_db() as c:
        rows = c.execute("""
            SELECT product_id, COALESCE(SUM(quantity), 0) as total
            FROM product_batches
            GROUP BY product_id
        """).fetchall()
        for r in rows:
            c.execute(
                "UPDATE products SET stock = ? WHERE id = ?",
                (r["total"], r["product_id"])
            )


def find_analogs(product_id):
    """Находит товары с тем же действующим веществом."""
    with get_db() as c:
        original = c.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not original:
            return {"original": None, "analogs": []}
        original = dict(original)

        substance = original.get("substance")
        if not substance or not substance.strip():
            return {"original": original, "analogs": []}

        rows = c.execute("""
            SELECT * FROM products
            WHERE PYLOWER(TRIM(substance)) = PYLOWER(TRIM(?))
              AND id != ?
            ORDER BY price ASC
        """, (substance, product_id)).fetchall()

        analogs = []
        for r in rows:
            a = dict(r)
            diff = a["price"] - original["price"]
            if original["price"] > 0:
                percent = round((diff / original["price"]) * 100)
            else:
                percent = 0
            a["price_diff"] = diff
            a["price_percent"] = percent
            analogs.append(a)

        return {"original": original, "analogs": analogs}