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

# Mahasiswa
def _transaksi_aktif_per_nim(cur, daftar_nim: list[str]) -> dict[str, list[str]]:
    hasil: dict[str, list[str]] = {n: [] for n in daftar_nim}
    if not daftar_nim:
        return hasil
    ph = ",".join(["%s"] * len(daftar_nim))
    cur.execute(
        f"SELECT nim, id_transaksi FROM transaksi "
        f"WHERE status <> %s AND nim IN ({ph}) "
        f"ORDER BY LENGTH(id_transaksi), id_transaksi",
        [StatusTransaksi.SELESAI.value, *daftar_nim])
    for r in cur.fetchall():
        hasil[r["nim"]].append(r["id_transaksi"])
    return hasil


def _bentuk_mahasiswa(cur, rows: list[dict]) -> list[Mahasiswa]:
    aktif = _transaksi_aktif_per_nim(cur, [r["nim"] for r in rows])
    return [Mahasiswa.dari_db(r["nim"], r["nama"], r["no_hp"], aktif[r["nim"]])
            for r in rows]


def ambil_mahasiswa(cur, nim: str) -> Mahasiswa:
    cur.execute("SELECT * FROM mahasiswa WHERE nim = %s", (nim,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Mahasiswa dengan NIM {nim} tidak ditemukan.")
    return _bentuk_mahasiswa(cur, [row])[0]


def semua_mahasiswa(cur) -> list[Mahasiswa]:
    cur.execute("SELECT * FROM mahasiswa ORDER BY nim")
    return _bentuk_mahasiswa(cur, cur.fetchall())


def nim_ada(cur, nim: str) -> bool:
    cur.execute("SELECT 1 AS x FROM mahasiswa WHERE nim = %s", (nim,))
    return cur.fetchone() is not None


def insert_mahasiswa(cur, mhs: Mahasiswa) -> None:
    cur.execute("INSERT INTO mahasiswa (nim, nama, no_hp) VALUES (%s, %s, %s)",
                (mhs.nim, mhs.nama, mhs.no_hp))


def update_mahasiswa(cur, mhs: Mahasiswa) -> None:
    cur.execute("UPDATE mahasiswa SET nama = %s, no_hp = %s WHERE nim = %s",
                (mhs.nama, mhs.no_hp, mhs.nim))


def punya_riwayat_transaksi(cur, nim: str) -> bool:
    cur.execute("SELECT 1 AS x FROM transaksi WHERE nim = %s LIMIT 1", (nim,))
    return cur.fetchone() is not None


def delete_mahasiswa(cur, nim: str) -> None:
    cur.execute("DELETE FROM mahasiswa WHERE nim = %s", (nim,))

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
