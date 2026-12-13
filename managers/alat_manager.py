# === FILE UTUH: timpa managers/alat_manager.py ===
"""Pengelola data Alat dan kategori (disimpan di tabel `alat` & `kategori`)."""
import database as db
from models.alat import Alat


class AlatManager:
    KATEGORI_AWAL = db.KATEGORI_AWAL

    def tambah_kategori(self, nama: str) -> None:
        nama = nama.strip().title()
        if not nama:
            raise ValueError("Nama kategori tidak boleh kosong.")
        with db.koneksi() as cur:
            if nama in db.semua_kategori(cur):
                raise ValueError(f"Kategori '{nama}' sudah ada.")
            db.tambah_kategori(cur, nama)

    def semua_kategori(self) -> list[str]:
        with db.koneksi() as cur:
            return db.semua_kategori(cur)

    @staticmethod
    def _normalisasi_kategori(cur, kategori: str) -> str:
        kategori = kategori.strip().title()
        daftar = db.semua_kategori(cur)
        if kategori not in daftar:
            raise ValueError(
                f"Kategori '{kategori}' belum ada. Pilihan: "
                f"{', '.join(daftar)} (atau tambah kategori dulu).")
        return kategori

    def tambah(self, kode: str, nama: str, kategori: str, stok: int) -> Alat:
        kode = kode.strip().upper()
        if not kode:
            raise ValueError("Kode alat tidak boleh kosong.")
        if not nama.strip():
            raise ValueError("Nama alat tidak boleh kosong.")
        with db.koneksi() as cur:
            if db.kode_alat_ada(cur, kode):
                raise ValueError(f"Kode alat {kode} sudah terdaftar.")
            kategori = self._normalisasi_kategori(cur, kategori)
            alat = Alat(kode, nama.strip(), kategori, stok)
            db.insert_alat(cur, alat)
        return alat

    def ubah(self, kode: str, nama: str, kategori: str) -> None:
        with db.koneksi() as cur:
            alat = db.ambil_alat(cur, kode)
            if not nama.strip():
                raise ValueError("Nama alat tidak boleh kosong.")
            alat.ubah_data(nama.strip(), self._normalisasi_kategori(cur, kategori))
            db.update_alat(cur, alat)

    def hapus(self, kode: str) -> None:
        with db.koneksi() as cur:
            alat = db.ambil_alat(cur, kode)
            if not alat.bisa_dihapus():
                raise ValueError("Alat tidak dapat dihapus karena sedang dipinjam.")
            if db.alat_punya_riwayat(cur, alat.kode):
                raise ValueError(
                    "Alat tidak dapat dihapus karena sudah punya riwayat "
                    "peminjaman tersimpan di database.")
            db.delete_alat(cur, alat.kode)

    def ambil(self, kode: str) -> Alat:
        with db.koneksi() as cur:
            return db.ambil_alat(cur, kode)

    def cari(self, kata_kunci: str) -> list[Alat]:
        kunci = kata_kunci.strip().lower()
        return [a for a in self.semua()
                if kunci in a.kode.lower() or kunci in a.nama.lower()
                or kunci in a.kategori.lower()]

    def semua(self) -> list[Alat]:
        with db.koneksi() as cur:
            return db.semua_alat(cur)

    def daftar_tersedia(self) -> list[Alat]:
        return [a for a in self.semua() if a.stok_tersedia > 0]

    def daftar_dipinjam(self) -> list[Alat]:
        return [a for a in self.semua() if a.stok_dipinjam > 0]

    def daftar_rusak(self) -> list[Alat]:
        return [a for a in self.semua() if a.ada_rusak()]
