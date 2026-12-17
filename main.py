import sys

import database
from managers.alat_manager import AlatManager
from managers.mahasiswa_manager import MahasiswaManager
from managers.transaksi_manager import TransaksiManager
from menu_app import MenuApp

def muat_data_contoh(mahasiswa_mgr, alat_mgr) -> None:  # mengisi data contoh (dipanggil saat program dijalankan dengan --demo)
    """Isi data contoh; data yang sudah ada di database dilewati."""
    contoh = [  # daftar data contoh berpasangan: (method yang dipanggil, argumennya)
        (mahasiswa_mgr.tambah, ("2400001", "Budi Santoso", "081234567890")),  # mahasiswa contoh 1: NIM, nama, no HP
        (mahasiswa_mgr.tambah, ("2400002", "Siti Aminah", "085612345678")),  # mahasiswa contoh 2
        (alat_mgr.tambah, ("A01", "Multimeter", "Elektronik", 5)),  # alat contoh 1: kode, nama, kategori, stok
        (alat_mgr.tambah, ("A02", "Osiloskop", "Elektronik", 2)),  # alat contoh 2
        (alat_mgr.tambah, ("A03", "Mikroskop", "Optik", 3)),  # alat contoh 3
    ]
    for fungsi, argumen in contoh:  # ulangi untuk setiap pasangan data contoh
        try:  # coba simpan data contoh
            fungsi(*argumen)  # panggil method tambah dengan argumennya (tanda * membuka tuple jadi argumen terpisah)
        except ValueError:  # jika gagal karena data sudah ada di database
            pass  # sudah ada di database

def main() -> None:
    try:
        database.cek_koneksi()
    except ValueError as e:
        print(f"[ERROR] {e}")
        print("Pastikan MySQL di XAMPP sudah di-Start, isi .env benar, "
              "dan setup_db.py sudah dijalankan.")
        sys.exit(1)

    mahasiswa_mgr = MahasiswaManager()
    alat_mgr = AlatManager()
    transaksi_mgr = TransaksiManager(mahasiswa_mgr, alat_mgr)
    if "--demo" in sys.argv:
        muat_data_contoh(mahasiswa_mgr, alat_mgr)
        print("[Mode demo] Data contoh dimuat.")
    MenuApp(mahasiswa_mgr, alat_mgr, transaksi_mgr).jalankan()

if __name__ == "__main__":
    main()
