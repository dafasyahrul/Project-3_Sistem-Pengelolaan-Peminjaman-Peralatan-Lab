-- ============================================================
-- database_lab.sql
-- Struktur database Sistem Peminjaman Peralatan Laboratorium
--
-- Dijalankan otomatis oleh:  python setup_db.py
-- Atau import manual lewat phpMyAdmin: pilih database dulu, lalu
-- tab Import -> pilih file ini -> Go.
-- ============================================================

CREATE TABLE IF NOT EXISTS kategori (
    nama VARCHAR(50) NOT NULL PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS mahasiswa (
    nim VARCHAR(20) NOT NULL PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    no_hp VARCHAR(15) NOT NULL
);

CREATE TABLE IF NOT EXISTS alat (
    kode VARCHAR(20) NOT NULL PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    stok_total INT NOT NULL,
    stok_tersedia INT NOT NULL,
    stok_dipinjam INT NOT NULL DEFAULT 0,
    stok_rusak_ringan INT NOT NULL DEFAULT 0,
    stok_rusak_berat INT NOT NULL DEFAULT 0,
    FOREIGN KEY (kategori) REFERENCES kategori(nama)
);

CREATE TABLE IF NOT EXISTS transaksi (
    id_transaksi VARCHAR(20) NOT NULL PRIMARY KEY,
    nim VARCHAR(20) NOT NULL,
    tanggal_pinjam DATE NOT NULL,
    batas_kembali DATE NOT NULL,
    status VARCHAR(30) NOT NULL,
    FOREIGN KEY (nim) REFERENCES mahasiswa(nim)
);

CREATE TABLE IF NOT EXISTS item_peminjaman (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi VARCHAR(20) NOT NULL,
    kode_alat VARCHAR(20) NOT NULL,
    jumlah INT NOT NULL,
    jumlah_kembali INT NOT NULL DEFAULT 0,
    UNIQUE (id_transaksi, kode_alat),
    FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi),
    FOREIGN KEY (kode_alat) REFERENCES alat(kode)
);

CREATE TABLE IF NOT EXISTS pengembalian (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi VARCHAR(20) NOT NULL,
    kode_alat VARCHAR(20) NOT NULL,
    jumlah INT NOT NULL,
    kondisi VARCHAR(20) NOT NULL,
    tanggal_kembali DATE NOT NULL,
    FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi),
    FOREIGN KEY (kode_alat) REFERENCES alat(kode)
);

-- Data awal kategori
INSERT IGNORE INTO kategori (nama) VALUES
    ('Elektronik'),
    ('Mekanik'),
    ('Optik'),
    ('Umum');
