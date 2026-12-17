# Sistem Peminjaman Peralatan Laboratorium

Proyek kelompok Praktikum Pemrograman Dasar. Aplikasi CLI berbasis Python (OOP)
untuk mengelola mahasiswa, alat, dan transaksi peminjaman.

## Struktur
```
main.py                      # titik masuk program
menu_app.py                  # antarmuka menu
database.py                  # koneksi & semua query MySQL
database_lab.sql             # struktur tabel MySQL
setup_db.py                  # membuat database & tabel dari file .sql
models/                      # enums, mahasiswa, alat, transaksi
managers/                    # mahasiswa_manager, alat_manager, transaksi_manager
```

## Menjalankan
Data disimpan di MySQL/MariaDB (bisa dilihat lewat phpMyAdmin).

1. Jalankan **MySQL** (dan Apache) di XAMPP.
2. `pip install -r requirements.txt`
3. Salin `.env.example` menjadi `.env`, sesuaikan user/password MySQL.
4. Buat database & tabel (sekali saja): `python setup_db.py`
5. Jalankan:
```
python main.py            # data kosong
python main.py --demo     # dengan data contoh
```
`setup_db.py` membaca `database_lab.sql` lalu membuat database + tabel
(`python setup_db.py --reset` untuk menghapus dan membuat ulang).
Alternatif: import `database_lab.sql` manual lewat phpMyAdmin.
Membutuhkan Python 3.10+.

## Aturan bisnis
- Maksimal 2 transaksi aktif per mahasiswa
- Lama peminjaman maksimal 7 hari
- Mahasiswa yang punya transaksi aktif tidak bisa dihapus
- Alat yang sedang dipinjam tidak bisa dihapus
- Mahasiswa/alat yang sudah punya riwayat transaksi tidak bisa dihapus (menjaga riwayat di database)

## Kesepakatan antar modul
- Semua kegagalan dilempar sebagai `ValueError("pesan")`, ditangkap oleh `MenuApp`.
- `buat_transaksi(nim, items, lama_hari)`: `items` = list tuple `(kode_alat, jumlah)`.
- `cari_by_mahasiswa` = semua transaksi mahasiswa; `riwayat_mahasiswa` = hanya yang SELESAI.
- `Transaksi.catat_pengembalian` mengubah item, stok `Alat`, dan status sekaligus.
- `TransaksiManager` yang menambah/menghapus ID transaksi aktif di `Mahasiswa`.

## Anggota
| Nama | Bagian |
|---|---|
| (isi) | Enums, Mahasiswa, MahasiswaManager, MenuApp |
| (isi) | Alat, AlatManager |
| (isi) | Transaksi, ItemPeminjaman, Pengembalian |
| (isi) | TransaksiManager, main.py, integrasi |
