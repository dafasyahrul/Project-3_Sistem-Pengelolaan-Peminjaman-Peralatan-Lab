"""Membuat database & tabel dari database_lab.sql.

Cara pakai:
    python setup_db.py            # buat database + tabel (aman diulang)
    python setup_db.py --reset    # HAPUS database lalu buat ulang (data hilang!)
"""
import sys
from pathlib import Path

import mysql.connector

from database import konfigurasi
# Lokasi database_lab.sql, di folder yang sama dengan setup_db.py
FILE_SQL = Path(__file__).with_name("database_lab.sql")

# Memecah isi file .sql menjadi daftar perintah
def baca_perintah_sql(path: Path) -> list[str]:
    """Pecah isi file .sql menjadi daftar perintah (abaikan komentar --)."""
    # Baca file, pecah per baris, buang baris yang diawali --
    baris = [b for b in path.read_text(encoding="utf-8").splitlines()
             if not b.strip().startswith("--")]
    # Gabungkan lagi, pecah per titik koma, buang yang kosong
    return [p.strip() for p in "\n".join(baris).split(";") if p.strip()]

def main() -> None:
    # Pengaturan TANPA nama database, karena databasenya mungkin belum ada
    cfg = konfigurasi(dengan_database=False)
    # Ambil nama database dari pengaturan (default db_lab)
    nama_db = konfigurasi()["database"]

    # Kalau file SQL tidak ada, tampilkan error dan berhenti
    if not FILE_SQL.exists():
        print(f"[ERROR] File {FILE_SQL.name} tidak ditemukan.")
        sys.exit(1) # 1 artinya berhenti karena error

    # Coba sambung ke server MySQL
    try:
        conn = mysql.connector.connect(**cfg) # ** membongkar dictionary jadi argumen
    except mysql.connector.Error as e:
        print(f"[ERROR] Tidak bisa terhubung ke MySQL: {e}")
        print("Pastikan MySQL di XAMPP sudah di-Start dan isi file .env benar.")
        sys.exit(1)

    # Cursor untuk menjalankan perintah SQL
    cur = conn.cursor()
    try:
        # Apakah program dijalankan dengan --reset?
        if "--reset" in sys.argv:
            # Konfirmasi dulu, harus persis "YA"
            if input(f"Yakin hapus database '{nama_db}' beserta datanya? (ketik YA): ") != "YA":
                print("Dibatalkan.")
                return
            # Hapus database kalau ada
            cur.execute(f"DROP DATABASE IF EXISTS `{nama_db}`")
            print(f"Database '{nama_db}' dihapus.")

        # Buat database kalau belum ada, utf8mb4 mendukung semua karakter
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{nama_db}` "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
        # Pilih database tersebut
        cur.execute(f"USE `{nama_db}`")
        # Baca semua perintah dari file SQL
        perintah = baca_perintah_sql(FILE_SQL)
        # Jalankan satu per satu
        for p in perintah:
            cur.execute(p)
        # Simpan perubahan
        conn.commit()
        print(f"Berhasil: database '{nama_db}' siap ({len(perintah)} perintah SQL dijalankan).")
    except mysql.connector.Error as e:
        # Batalkan perubahan yang belum tersimpan
        conn.rollback()
        print(f"[ERROR] Gagal menjalankan SQL: {e}")
        sys.exit(1)
    finally:
        # Selalu tutup cursor dan koneksi
        cur.close()
        conn.close()

# main() hanya jalan kalau file ini dijalankan langsung, bukan di-import
if __name__ == "__main__":
    main()
