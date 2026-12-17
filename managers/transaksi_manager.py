from datetime import date, timedelta

import database as db    # Mengimpor fungsi-fungsi database dengan nama singkat db.
from models.enums import KondisiAlat
from models.transaksi import Transaksi

MAKS_LAMA_HARI = 7


class TransaksiManager:

    def __init__(self, mahasiswa_mgr, alat_mgr):
        self.__mahasiswa_mgr = mahasiswa_mgr
        self.__alat_mgr = alat_mgr

    def buat_transaksi(self, nim: str, items: list[tuple[str, int]],    # Menerima NIM dan daftar kode alat beserta jumlahnya.
                       lama_hari: int = MAKS_LAMA_HARI,    # Menentukan lama peminjaman, secara default 7 hari.
                       tanggal_pinjam: date | None = None) -> Transaksi:    # Menerima tanggal pinjam atau menggunakan tanggal hari ini.
        with db.koneksi() as cur:    # Membuka koneksi database dan mengelola transaksi SQL.
            mhs = db.ambil_mahasiswa(cur, nim)    # Mengambil data mahasiswa berdasarkan NIM.
            if not mhs.bisa_meminjam():    # Memeriksa apakah mahasiswa masih boleh melakukan peminjaman.
                raise ValueError("Mahasiswa sudah mencapai batas 2 transaksi aktif.")    # Menghentikan proses jika batas 2 transaksi aktif tercapai.
            if not 1 <= lama_hari <= MAKS_LAMA_HARI:    # Memastikan lama peminjaman berada antara 1 sampai 7 hari.
                raise ValueError(f"Lama peminjaman harus 1-{MAKS_LAMA_HARI} hari.")    # Menampilkan error jika durasi tidak sesuai.
            if not items:    # Memeriksa apakah daftar alat yang dipinjam kosong.
                raise ValueError("Transaksi harus berisi minimal 1 alat.")    # Menghentikan proses jika belum ada alat yang dipilih.

            gabungan: dict[str, int] = {}    # Menyiapkan dictionary untuk menggabungkan kode alat yang sama.
            for kode, jumlah in items:    # Mengulang setiap kode alat dan jumlah yang diminta.
                kode = kode.strip().upper()    # Menghapus spasi dan mengubah kode alat menjadi huruf kapital.
                gabungan[kode] = gabungan.get(kode, 0) + jumlah    # Menjumlahkan jumlah alat jika kode yang sama muncul lebih dari sekali.
            daftar_alat = {}    # Menyiapkan dictionary untuk menyimpan data alat yang berhasil diperiksa.
            for kode, jumlah in gabungan.items():    # Memeriksa setiap alat yang sudah digabungkan.
                alat = db.ambil_alat(cur, kode)    # Mengambil data alat berdasarkan kode.
                if not alat.cukup_stok(jumlah):    # Memeriksa apakah stok alat mencukupi jumlah yang diminta.
                    raise ValueError(    # Menghentikan proses jika stok tidak mencukupi.
                        f"Stok '{alat.nama}' tidak cukup "    # Menyusun informasi nama alat yang stoknya kurang.
                        f"(diminta {jumlah}, tersedia {alat.stok_tersedia}).")    # Menampilkan jumlah yang diminta dan stok tersedia.
                daftar_alat[kode] = alat    # Menyimpan objek alat yang sudah lolos pemeriksaan stok.

            tanggal_pinjam = tanggal_pinjam or date.today()    # Menggunakan tanggal hari ini jika tanggal pinjam tidak diberikan.
            trx = Transaksi(db.id_transaksi_berikutnya(cur), mhs, tanggal_pinjam,    # Membuat objek transaksi dengan ID berikutnya, mahasiswa, dan tanggal pinjam.
                            tanggal_pinjam + timedelta(days=lama_hari))    # Menghitung tanggal batas pengembalian.
            for kode, jumlah in gabungan.items():    # Mengulang daftar alat yang akan dipinjam.
                alat = daftar_alat[kode]    # Mengambil objek alat dari dictionary yang sudah diperiksa.
                trx.tambah_item(alat, jumlah)    # Menambahkan alat dan jumlahnya ke dalam transaksi.
                alat.keluarkan_untuk_dipinjam(jumlah)    # Mengurangi stok tersedia karena alat sedang dipinjam.
            mhs.tambah_transaksi_aktif(trx.id_transaksi)    # Mencatat ID transaksi sebagai transaksi aktif milik mahasiswa.
            db.insert_transaksi(cur, trx)    # Menyimpan data transaksi beserta itemnya ke database.
        return trx    # Mengembalikan objek transaksi yang berhasil dibuat.

    def proses_pengembalian(self, id_trx: str, kode: str, jumlah: int,    # Menerima ID transaksi, kode alat, dan jumlah yang dikembalikan.
                            kondisi: KondisiAlat,
                            tanggal: date | None = None) -> Transaksi:
        id_trx = id_trx.strip().upper()
        with db.koneksi() as cur:
            trx = db.ambil_transaksi(cur, id_trx)    # Mengambil data transaksi berdasarkan ID.
            if not trx.masih_aktif():
                raise ValueError(f"Transaksi {id_trx} sudah selesai.")
            trx.catat_pengembalian(kode, jumlah, kondisi, tanggal)    # Mencatat pengembalian sekaligus memperbarui kondisi dan stok alat.
            if not trx.masih_aktif():
                trx.mahasiswa.hapus_transaksi_aktif(trx.id_transaksi)
            db.simpan_perubahan_transaksi(cur, trx)
        return trx

    def cari_by_mahasiswa(self, nim: str) -> list[Transaksi]:    # Mencari seluruh transaksi berdasarkan NIM mahasiswa.
        with db.koneksi() as cur:
            db.ambil_mahasiswa(cur, nim)  # pastikan mahasiswa ada
            return db.transaksi_milik(cur, nim)

    def riwayat_mahasiswa(self, nim: str) -> list[Transaksi]:    # Mengambil riwayat transaksi mahasiswa yang sudah selesai.
        selesai = [t for t in self.cari_by_mahasiswa(nim) if not t.masih_aktif()]    # Memilih transaksi yang sudah tidak aktif.
        return sorted(selesai, key=lambda t: t.tanggal_pinjam, reverse=True)    # Mengurutkan riwayat berdasarkan tanggal terbaru.

    def transaksi_aktif(self) -> list[Transaksi]:
        return [t for t in self.semua() if t.masih_aktif()]

    def alat_sedang_dipinjam(self) -> list[str]:
        hasil = []
        for t in self.transaksi_aktif():
            for i in t.daftar_item:
                if i.sisa() > 0:
                    hasil.append(
                        f"{i.alat.nama} ({i.alat.kode}) x{i.sisa()} - "
                        f"{t.mahasiswa.nama} - {t.id_transaksi} - "
                        f"batas {t.batas_kembali}"
                        + (" [TERLAMBAT]" if t.terlambat() else ""))
        return hasil

    def semua(self) -> list[Transaksi]:
        with db.koneksi() as cur:
            return db.semua_transaksi(cur)

    def jumlah_transaksi_selesai(self) -> int:
        return sum(1 for t in self.semua() if not t.masih_aktif())

    def jumlah_transaksi_aktif(self) -> int:
        return len(self.transaksi_aktif())

    def alat_paling_sering_dipinjam(self) -> list[tuple]:
        hitung: dict[str, list] = {}
        for t in self.semua():
            for i in t.daftar_item:
                kode = i.alat.kode
                if kode not in hitung:
                    hitung[kode] = [i.alat, 0, 0]
                hitung[kode][1] += 1
                hitung[kode][2] += i.jumlah
        return sorted((tuple(v) for v in hitung.values()),
                      key=lambda x: (-x[1], -x[2], x[0].kode))

    def mahasiswa_paling_sering_meminjam(self) -> list[tuple]:
        hitung: dict[str, list] = {}
        for t in self.semua():
            nim = t.mahasiswa.nim
            if nim not in hitung:
                hitung[nim] = [t.mahasiswa, 0]
            hitung[nim][1] += 1
        return sorted((tuple(v) for v in hitung.values()),
                      key=lambda x: (-x[1], x[0].nim))
