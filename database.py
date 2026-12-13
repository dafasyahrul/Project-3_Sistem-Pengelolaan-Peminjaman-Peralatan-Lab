import os
from contextlib import contextmanager
from datetime import date

import mysql.connector
from dotenv import load_dotenv

from models.alat import Alat
from models.enums import KondisiAlat, StatusTransaksi
from models.mahasiswa import Mahasiswa
from models.transaksi import ItemPeminjaman, Pengembalian, Transaksi

load_dotenv()

KATEGORI_AWAL = ("Elektronik", "Mekanik", "Optik", "Umum")

def konfigurasi(dengan_database: bool = True) -> dict:
    cfg = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "charset": "utf8mb4",
    }
    if dengan_database:
        cfg["database"] = os.getenv("DB_NAME", "db_lab")
    return cfg


def get_connection():
    return mysql.connector.connect(**konfigurasi())


def cek_koneksi() -> None:
    with koneksi() as cur:
        try:
            cur.execute("SELECT 1 FROM kategori LIMIT 1")
        except mysql.connector.Error:
            raise ValueError("Tabel belum dibuat. Jalankan dulu: python setup_db.py")


@contextmanager
def koneksi():
    try:
        conn = get_connection()
    except mysql.connector.Error as e:
        raise ValueError(f"Tidak bisa terhubung ke database: {e}") from e
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        yield cur
        conn.commit()
    except mysql.connector.Error as e:
        conn.rollback()
        raise ValueError(f"Kesalahan database: {e}") from e
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
