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


# ----------------------------------------------------------------- kategori
def semua_kategori(cur) -> list[str]:
    cur.execute("SELECT nama FROM kategori ORDER BY nama")
    return [r["nama"] for r in cur.fetchall()]


def tambah_kategori(cur, nama: str) -> None:
    cur.execute("INSERT INTO kategori (nama) VALUES (%s)", (nama,))


# --------------------------------------------------------------------- alat
def _bentuk_alat(r: dict) -> Alat:
    return Alat.dari_db(r["kode"], r["nama"], r["kategori"], r["stok_total"],
                        r["stok_tersedia"], r["stok_dipinjam"],
                        r["stok_rusak_ringan"], r["stok_rusak_berat"])


def ambil_alat(cur, kode: str) -> Alat:
    kode = kode.strip().upper()
    cur.execute("SELECT * FROM alat WHERE kode = %s", (kode,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Alat dengan kode {kode} tidak ditemukan.")
    return _bentuk_alat(row)


def semua_alat(cur) -> list[Alat]:
    cur.execute("SELECT * FROM alat ORDER BY kode")
    return [_bentuk_alat(r) for r in cur.fetchall()]


def kode_alat_ada(cur, kode: str) -> bool:
    cur.execute("SELECT 1 AS x FROM alat WHERE kode = %s", (kode,))
    return cur.fetchone() is not None


def insert_alat(cur, a: Alat) -> None:
    cur.execute(
        "INSERT INTO alat (kode, nama, kategori, stok_total, stok_tersedia, "
        "stok_dipinjam, stok_rusak_ringan, stok_rusak_berat) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (a.kode, a.nama, a.kategori, a.stok_total, a.stok_tersedia,
         a.stok_dipinjam, a.stok_rusak_ringan, a.stok_rusak_berat))


def update_alat(cur, a: Alat) -> None:
    cur.execute(
        "UPDATE alat SET nama = %s, kategori = %s, stok_total = %s, "
        "stok_tersedia = %s, stok_dipinjam = %s, stok_rusak_ringan = %s, "
        "stok_rusak_berat = %s WHERE kode = %s",
        (a.nama, a.kategori, a.stok_total, a.stok_tersedia, a.stok_dipinjam,
         a.stok_rusak_ringan, a.stok_rusak_berat, a.kode))


def alat_punya_riwayat(cur, kode: str) -> bool:
    cur.execute("SELECT 1 AS x FROM item_peminjaman WHERE kode_alat = %s LIMIT 1",
                (kode,))
    return cur.fetchone() is not None


def delete_alat(cur, kode: str) -> None:
    cur.execute("DELETE FROM alat WHERE kode = %s", (kode,))
