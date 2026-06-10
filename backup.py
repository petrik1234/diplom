import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

DB_FILE = "pharmacy.db"
BACKUP_DIR = "backups"


def ensure_backup_dir():
    Path(BACKUP_DIR).mkdir(exist_ok=True)


def create_backup(target_path=None):
    if not os.path.exists(DB_FILE):
        raise FileNotFoundError(f"База {DB_FILE} не найдена")

    if target_path is None:
        ensure_backup_dir()
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        target_path = os.path.join(BACKUP_DIR, f"backup_{stamp}.db")

    src = sqlite3.connect(DB_FILE)
    try:
        dst = sqlite3.connect(target_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()

    return target_path


def list_backups():
    if not os.path.exists(BACKUP_DIR):
        return []
    items = []
    for name in os.listdir(BACKUP_DIR):
        if name.endswith(".db"):
            path = os.path.join(BACKUP_DIR, name)
            stat = os.stat(path)
            items.append({
                "name": name,
                "path": path,
                "size": stat.st_size,
                "mtime": datetime.fromtimestamp(stat.st_mtime),
            })
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


def restore_from(backup_path):
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Файл бэкапа не найден: {backup_path}")

    try:
        c = sqlite3.connect(backup_path)
        c.execute("SELECT COUNT(*) FROM users")
        c.execute("SELECT COUNT(*) FROM products")
        c.close()
    except sqlite3.DatabaseError as e:
        raise ValueError(f"Файл повреждён или это не база аптеки: {e}")

    if os.path.exists(DB_FILE):
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        ensure_backup_dir()
        safety_copy = os.path.join(BACKUP_DIR, f"pre_restore_{stamp}.db")
        shutil.copy2(DB_FILE, safety_copy)

    shutil.copy2(backup_path, DB_FILE)
    return True


def delete_backup(backup_path):
    if not os.path.abspath(backup_path).startswith(os.path.abspath(BACKUP_DIR)):
        raise ValueError("Можно удалять только файлы из папки backups")
    if os.path.exists(backup_path):
        os.remove(backup_path)


def cleanup_old_backups(keep_last=10):
    backups = list_backups()
    for b in backups[keep_last:]:
        try:
            os.remove(b["path"])
        except Exception:
            pass


def format_size(bytes_size):
    if bytes_size < 1024:
        return f"{bytes_size} B"
    if bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    return f"{bytes_size / (1024*1024):.2f} MB"