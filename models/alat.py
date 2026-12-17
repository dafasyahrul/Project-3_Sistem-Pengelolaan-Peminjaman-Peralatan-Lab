"""Kelas entitas Alat (stok dikelola per kondisi)."""
from models.enums import KondisiAlat  # mengimpor enum KondisiAlat (BAIK, RUSAK_RINGAN, RUSAK_BERAT) untuk status alat yang dikembalikan

class Alat:  # class Alat = cetakan (model) untuk satu jenis alat lab beserta rincian stoknya
    def __init__(self, kode: str, nama: str, kategori: str, stok_total: int):  # constructor: jalan otomatis saat objek Alat baru dibuat
        if stok_total < 1:  # validasi: stok awal tidak boleh kurang dari 1
            raise ValueError("Stok harus minimal 1.")  # lempar error; pesannya nanti ditangkap oleh MenuApp
        self.__kode = kode  # atribut private (diawali __): kode unik alat, mis. "A01"
        self.__nama = nama  # atribut private: nama alat, mis. "Multimeter"
        self.__kategori = kategori  # atribut private: kategori alat, mis. "Elektronik"
        self.__stok_total = stok_total  # atribut private: jumlah seluruh unit alat yang dimiliki lab
        self.__stok_tersedia = stok_total  # unit yang siap dipinjam; awalnya sama dengan stok total
        self.__stok_dipinjam = 0  # unit yang sedang dipinjam; awalnya 0
        self.__stok_rusak_ringan = 0  # unit yang kembali dalam kondisi rusak ringan; awalnya 0
        self.__stok_rusak_berat = 0  # unit yang kembali dalam kondisi rusak berat; awalnya 0

    @classmethod  # method milik class (bukan objek): dipanggil lewat Alat.dari_db(...)
    def dari_db(cls, kode, nama, kategori, stok_total, stok_tersedia,
                stok_dipinjam, stok_rusak_ringan, stok_rusak_berat) -> "Alat":  # factory method: membentuk objek Alat dari satu baris tabel `alat` di MySQL
        """Bentuk objek dari baris database (tanpa validasi stok awal)."""
        obj = cls.__new__(cls)  # membuat objek kosong TANPA menjalankan __init__ (supaya stok bisa diisi sesuai isi database)
        obj.__kode = kode  # isi atribut kode dari database
        obj.__nama = nama  # isi atribut nama dari database
        obj.__kategori = kategori  # isi atribut kategori dari database
        obj.__stok_total = stok_total  # isi stok total dari database
        obj.__stok_tersedia = stok_tersedia  # isi stok tersedia dari database (bisa sudah berkurang karena dipinjam)
        obj.__stok_dipinjam = stok_dipinjam  # isi stok yang sedang dipinjam dari database
        obj.__stok_rusak_ringan = stok_rusak_ringan  # isi stok rusak ringan dari database
        obj.__stok_rusak_berat = stok_rusak_berat  # isi stok rusak berat dari database
        return obj  # kembalikan objek Alat yang sudah terisi lengkap

    @property  # getter: atribut private bisa dibaca seperti atribut biasa (alat.kode), tapi tidak bisa diubah langsung
    def kode(self) -> str:  # getter kode alat
        return self.__kode  # mengembalikan nilai kode

    @property  # getter
    def nama(self) -> str:  # getter nama alat
        return self.__nama  # mengembalikan nilai nama

    @property  # getter
    def kategori(self) -> str:  # getter kategori alat
        return self.__kategori  # mengembalikan nilai kategori

    @property  # getter
    def stok_total(self) -> int:  # getter jumlah seluruh unit
        return self.__stok_total  # mengembalikan stok total

    @property  # getter
    def stok_tersedia(self) -> int:  # getter jumlah unit yang bisa dipinjam
        return self.__stok_tersedia  # mengembalikan stok tersedia

    @property  # getter
    def stok_dipinjam(self) -> int:  # getter jumlah unit yang sedang dipinjam
        return self.__stok_dipinjam  # mengembalikan stok dipinjam

    @property  # getter
    def stok_rusak_ringan(self) -> int:  # getter jumlah unit rusak ringan
        return self.__stok_rusak_ringan  # mengembalikan stok rusak ringan

    @property  # getter
    def stok_rusak_berat(self) -> int:  # getter jumlah unit rusak berat
        return self.__stok_rusak_berat  # mengembalikan stok rusak berat

    
    def ubah_data(self, nama: str, kategori: str) -> None:  # mengubah nama dan kategori alat (stok tidak ikut berubah)
        self.__nama = nama  # ganti nama dengan nilai baru
        self.__kategori = kategori  # ganti kategori dengan nilai baru

    def cukup_stok(self, jumlah: int) -> bool:  # mengecek apakah jumlah yang diminta masih cukup untuk dipinjam
        return 0 < jumlah <= self.__stok_tersedia  # True jika jumlah lebih dari 0 dan tidak melebihi stok tersedia

    def keluarkan_untuk_dipinjam(self, jumlah: int) -> None:  # dipanggil saat alat dipinjam: memindahkan stok dari tersedia ke dipinjam
        if not self.cukup_stok(jumlah):  # jika stok tidak mencukupi
            raise ValueError(  # lempar error dengan pesan yang jelas
                f"Stok '{self.__nama}' tidak cukup "
                f"(diminta {jumlah}, tersedia {self.__stok_tersedia})."
            )
        self.__stok_tersedia -= jumlah  # kurangi stok tersedia
        self.__stok_dipinjam += jumlah  # tambah stok dipinjam

    def terima_kembali(self, jumlah: int, kondisi: KondisiAlat) -> None:  # dipanggil saat alat dikembalikan: memindahkan stok sesuai kondisi alat
        if jumlah < 1 or jumlah > self.__stok_dipinjam:  # validasi: jumlah minimal 1 dan tidak boleh melebihi yang sedang dipinjam
            raise ValueError(  # lempar error jika jumlah tidak valid
                f"Jumlah kembali tidak valid untuk '{self.__nama}' "
                f"(sedang dipinjam {self.__stok_dipinjam})."
            )
        self.__stok_dipinjam -= jumlah  # kurangi stok yang sedang dipinjam
        if kondisi == KondisiAlat.BAIK:  # jika dikembalikan dalam kondisi baik
            self.__stok_tersedia += jumlah  # stok kembali ke tersedia, siap dipinjam lagi
        elif kondisi == KondisiAlat.RUSAK_RINGAN:  # jika rusak ringan
            self.__stok_rusak_ringan += jumlah  # masuk ke stok rusak ringan
        else:  # selain itu berarti rusak berat
            self.__stok_rusak_berat += jumlah  # masuk ke stok rusak berat

    def bisa_dihapus(self) -> bool:  # aturan bisnis: cek apakah alat boleh dihapus
        return self.__stok_dipinjam == 0  # True hanya jika tidak ada unit yang sedang dipinjam

    def ada_rusak(self) -> bool:  # mengecek apakah alat ini punya unit yang rusak
        return (self.__stok_rusak_ringan + self.__stok_rusak_berat) > 0  # True jika jumlah rusak ringan + rusak berat lebih dari 0

    def __str__(self) -> str:  # method khusus: menentukan tulisan yang tampil saat objek di-print()
        return (f"[{self.__kode}] {self.__nama} ({self.__kategori}) | "  # baris 1: kode, nama, kategori
                f"Total: {self.__stok_total} | Tersedia: {self.__stok_tersedia} | "  # baris 2: stok total & tersedia
                f"Dipinjam: {self.__stok_dipinjam} | "  # baris 3: stok dipinjam
                f"Rusak ringan: {self.__stok_rusak_ringan} | "  # baris 4: stok rusak ringan
                f"Rusak berat: {self.__stok_rusak_berat}")  # baris 5: stok rusak berat
