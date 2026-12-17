"""Pengelola data Alat dan kategori (disimpan di tabel `alat` & `kategori`)."""
import database as db  # mengimpor database.py dengan nama pendek `db`, dipakai untuk menjalankan query MySQL
from models.alat import Alat  # mengimpor class entitas Alat


class AlatManager:  # Manager = kelas yang menerapkan aturan bisnis dan mengelola data Alat & kategori lewat database
    KATEGORI_AWAL = db.KATEGORI_AWAL  # atribut kelas: daftar kategori bawaan (Elektronik, Mekanik, Optik, Umum)

    def tambah_kategori(self, nama: str) -> None:  # menambah kategori alat baru
        nama = nama.strip().title()  # buang spasi di pinggir dan ubah awal kata jadi kapital ("kimia" -> "Kimia")
        if not nama:  # jika nama kosong
            raise ValueError("Nama kategori tidak boleh kosong.")  # tolak dengan pesan error
        with db.koneksi() as cur:  # buka koneksi MySQL (otomatis commit jika sukses, rollback jika gagal, lalu ditutup)
            if nama in db.semua_kategori(cur):  # cek apakah kategori sudah ada di database
                raise ValueError(f"Kategori '{nama}' sudah ada.")  # tolak jika duplikat
            db.tambah_kategori(cur, nama)  # simpan kategori baru ke tabel `kategori`

    def semua_kategori(self) -> list[str]:  # mengambil semua nama kategori
        with db.koneksi() as cur:  # buka koneksi database
            return db.semua_kategori(cur)  # kembalikan daftar kategori (urut abjad) dari database

    @staticmethod  # method statis: tidak butuh objek (self), hanya butuh parameter yang diberikan
    def _normalisasi_kategori(cur, kategori: str) -> str:  # method internal (diawali _): merapikan & memvalidasi kategori
        kategori = kategori.strip().title()  # rapikan penulisan kategori
        daftar = db.semua_kategori(cur)  # ambil daftar kategori yang valid dari database
        if kategori not in daftar:  # jika kategori belum terdaftar
            raise ValueError(  # tolak dan tampilkan pilihan yang tersedia
                f"Kategori '{kategori}' belum ada. Pilihan: "
                f"{', '.join(daftar)} (atau tambah kategori dulu).")
        return kategori  # kembalikan kategori yang sudah rapi dan valid

    def tambah(self, kode: str, nama: str, kategori: str, stok: int) -> Alat:  # menambah alat baru
        kode = kode.strip().upper()  # rapikan kode: buang spasi dan jadikan huruf besar ("a01" -> "A01")
        if not kode:  # jika kode kosong
            raise ValueError("Kode alat tidak boleh kosong.")  # tolak
        if not nama.strip():  # jika nama kosong
            raise ValueError("Nama alat tidak boleh kosong.")  # tolak
        with db.koneksi() as cur:  # buka koneksi database
            if db.kode_alat_ada(cur, kode):  # cek apakah kode sudah dipakai alat lain
                raise ValueError(f"Kode alat {kode} sudah terdaftar.")  # tolak jika duplikat
            kategori = self._normalisasi_kategori(cur, kategori)  # validasi kategori (harus sudah ada)
            alat = Alat(kode, nama.strip(), kategori, stok)  # buat objek Alat (stok < 1 akan ditolak oleh class Alat)
            db.insert_alat(cur, alat)  # simpan alat ke tabel `alat`
        return alat  # kembalikan objek alat yang baru dibuat

    def ubah(self, kode: str, nama: str, kategori: str) -> None:  # mengubah nama dan kategori alat
        with db.koneksi() as cur:  # buka koneksi database
            alat = db.ambil_alat(cur, kode)  # ambil alat dari database (error jika kode tidak ditemukan)
            if not nama.strip():  # jika nama baru kosong
                raise ValueError("Nama alat tidak boleh kosong.")  # tolak
            alat.ubah_data(nama.strip(), self._normalisasi_kategori(cur, kategori))  # ubah data pada objek, kategori divalidasi dulu
            db.update_alat(cur, alat)  # simpan perubahan ke database

    def hapus(self, kode: str) -> None:  # menghapus alat dengan memeriksa aturan bisnis
        with db.koneksi() as cur:  # buka koneksi database
            alat = db.ambil_alat(cur, kode)  # ambil alat dari database
            if not alat.bisa_dihapus():  # aturan 1: alat yang sedang dipinjam tidak boleh dihapus
                raise ValueError("Alat tidak dapat dihapus karena sedang dipinjam.")  # tolak
            if db.alat_punya_riwayat(cur, alat.kode):  # aturan 2: alat yang pernah dipinjam (ada riwayat) tidak boleh dihapus
                raise ValueError(  # tolak dengan penjelasan
                    "Alat tidak dapat dihapus karena sudah punya riwayat "
                    "peminjaman tersimpan di database.")
            db.delete_alat(cur, alat.kode)  # hapus alat dari tabel `alat`

    def ambil(self, kode: str) -> Alat:  # mengambil satu alat berdasarkan kode
        with db.koneksi() as cur:  # buka koneksi database
            return db.ambil_alat(cur, kode)  # kembalikan objek Alat (error jika tidak ditemukan)

    def cari(self, kata_kunci: str) -> list[Alat]:  # mencari alat berdasarkan kata kunci
        kunci = kata_kunci.strip().lower()  # rapikan kata kunci dan jadikan huruf kecil
        return [a for a in self.semua()  # list comprehension: ambil alat dari seluruh daftar alat
                if kunci in a.kode.lower() or kunci in a.nama.lower()  # yang kode atau namanya memuat kata kunci
                or kunci in a.kategori.lower()]  # atau kategorinya memuat kata kunci

    def semua(self) -> list[Alat]:  # mengambil seluruh daftar alat
        with db.koneksi() as cur:  # buka koneksi database
            return db.semua_alat(cur)  # kembalikan semua alat, urut berdasarkan kode

    def daftar_tersedia(self) -> list[Alat]:  # daftar alat yang masih bisa dipinjam
        return [a for a in self.semua() if a.stok_tersedia > 0]  # filter alat dengan stok tersedia lebih dari 0

    def daftar_dipinjam(self) -> list[Alat]:  # daftar alat yang sedang dipinjam
        return [a for a in self.semua() if a.stok_dipinjam > 0]  # filter alat dengan stok dipinjam lebih dari 0

    def daftar_rusak(self) -> list[Alat]:  # daftar alat yang punya unit rusak
        return [a for a in self.semua() if a.ada_rusak()]  # filter alat yang ada unit rusak (ringan/berat)
