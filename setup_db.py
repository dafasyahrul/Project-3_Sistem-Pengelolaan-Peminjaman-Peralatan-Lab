"""Membuat database & tabel dari database_lab.sql.

Cara pakai:
    python setup_db.py            # buat database + tabel (aman diulang)
    python setup_db.py --reset    # HAPUS database lalu buat ulang (data hilang!)
"""
import sys
from pathlib import Path

import mysql.connector

from database import konfigurasi

FILE_SQL = Path(__file__).with_name("database_lab.sql")


def baca_perintah_sql(path: Path) -> list[str]:
    """Pecah isi file .sql menjadi daftar perintah (abaikan komentar --)."""
    baris = [b for b in path.read_text(encoding="utf-8").splitlines()
             if not b.strip().startswith("--")]
    return [p.strip() for p in "\n".join(baris).split(";") if p.strip()]


def main() -> None:
    cfg = konfigurasi(dengan_database=False)
    nama_db = konfigurasi()["database"]

    if not FILE_SQL.exists():
        print(f"[ERROR] File {FILE_SQL.name} tidak ditemukan.")
        sys.exit(1)

    try:
        conn = mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:
        print(f"[ERROR] Tidak bisa terhubung ke MySQL: {e}")
        print("Pastikan MySQL di XAMPP sudah di-Start dan isi file .env benar.")
        sys.exit(1)

    cur = conn.cursor()
    try:
        if "--reset" in sys.argv:
            if input(f"Yakin hapus database '{nama_db}' beserta datanya? (ketik YA): ") != "YA":
                print("Dibatalkan.")
                return
            cur.execute(f"DROP DATABASE IF EXISTS `{nama_db}`")
            print(f"Database '{nama_db}' dihapus.")

        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{nama_db}` "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
        cur.execute(f"USE `{nama_db}`")
        perintah = baca_perintah_sql(FILE_SQL)
        for p in perintah:
            cur.execute(p)
        conn.commit()
        print(f"Berhasil: database '{nama_db}' siap ({len(perintah)} perintah SQL dijalankan).")
    except mysql.connector.Error as e:
        conn.rollback()
        print(f"[ERROR] Gagal menjalankan SQL: {e}")
        sys.exit(1)
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
