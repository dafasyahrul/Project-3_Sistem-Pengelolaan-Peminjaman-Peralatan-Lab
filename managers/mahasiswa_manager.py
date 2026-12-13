import database as db
from models.mahasiswa import Mahasiswa


class MahasiswaManager:
    """Pengelola data mahasiswa (disimpan di tabel `mahasiswa`)."""

    @staticmethod
    def _validasi(nim: str, nama: str, no_hp: str) -> None:
        if not nim or not nim.isdigit():
            raise ValueError("NIM harus berupa angka dan tidak boleh kosong.")
        if not nama.strip():
            raise ValueError("Nama tidak boleh kosong.")
        if not no_hp.isdigit() or not (9 <= len(no_hp) <= 15):
            raise ValueError("No HP harus angka sepanjang 9-15 digit.")

    def tambah(self, nim: str, nama: str, no_hp: str) -> Mahasiswa:
        self._validasi(nim, nama, no_hp)
        with db.koneksi() as cur:
            if db.nim_ada(cur, nim):
                raise ValueError(f"NIM {nim} sudah terdaftar.")
            mhs = Mahasiswa(nim, nama.strip(), no_hp)
            db.insert_mahasiswa(cur, mhs)
        return mhs

    def ubah(self, nim: str, nama: str, no_hp: str) -> None:
        with db.koneksi() as cur:
            mhs = db.ambil_mahasiswa(cur, nim)
            self._validasi(nim, nama, no_hp)
            mhs.ubah_data(nama.strip(), no_hp)
            db.update_mahasiswa(cur, mhs)

    def hapus(self, nim: str) -> None:
        with db.koneksi() as cur:
            mhs = db.ambil_mahasiswa(cur, nim)
            if mhs.punya_transaksi_aktif():
                raise ValueError(
                    "Mahasiswa tidak dapat dihapus karena masih punya transaksi aktif.")
            if db.punya_riwayat_transaksi(cur, nim):
                raise ValueError(
                    "Mahasiswa tidak dapat dihapus karena sudah punya riwayat "
                    "transaksi tersimpan di database.")
            db.delete_mahasiswa(cur, nim)

    def cari(self, kata_kunci: str) -> list[Mahasiswa]:
        kunci = kata_kunci.strip().lower()
        return [m for m in self.semua()
                if kunci in m.nim.lower() or kunci in m.nama.lower()]

    def ambil(self, nim: str) -> Mahasiswa:
        with db.koneksi() as cur:
            return db.ambil_mahasiswa(cur, nim)

    def semua(self) -> list[Mahasiswa]:
        with db.koneksi() as cur:
            return db.semua_mahasiswa(cur)
