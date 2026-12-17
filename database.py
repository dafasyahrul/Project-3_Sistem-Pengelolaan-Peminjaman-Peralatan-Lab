import os
from contextlib import contextmanager
from datetime import date

import mysql.connector
from dotenv import load_dotenv

from models.alat import Alat
from models.enums import KondisiAlat, StatusTransaksi
from models.mahasiswa import Mahasiswa
from models.transaksi import ItemPeminjaman, Pengembalian, Transaksi

load_dotenv()

KATEGORI_AWAL = ("Elektronik", "Mekanik", "Optik", "Umum")

def konfigurasi(dengan_database: bool = True) -> dict: # Mengumpulkan pengaturan koneksi ke dalam satu dictionary.
    cfg = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "charset": "utf8mb4",
    }
    if dengan_database: # dengan_database=True  -> sambung langsung ke database db_lab (dipakai aplikasi)
        cfg["database"] = os.getenv("DB_NAME", "db_lab")
    return cfg


def get_connection(): # Membuka satu koneksi baru ke MySQL memakai pengaturan di atas.
    return mysql.connector.connect(**konfigurasi())


def cek_koneksi() -> None:
    """Pastikan MySQL menyala dan tabel sudah dibuat (via setup_db.py)."""
    # Buka koneksi; kalau gagal, koneksi() melempar ValueError
    with koneksi() as cur:
        try:
            # Query ringan untuk memastikan tabel kategori ada
            cur.execute("SELECT 1 FROM kategori LIMIT 1")
        except mysql.connector.Error:
            # Query gagal, dianggap tabel belum dibuat
            raise ValueError("Tabel belum dibuat. Jalankan dulu: python setup_db.py")


@contextmanager
def koneksi():
    try:
        conn = get_connection()
    except mysql.connector.Error as e:
        raise ValueError(f"Tidak bisa terhubung ke database: {e}") from e
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        yield cur # yield = di sinilah isi blok "with" dijalankan (cursor diberikan).
        conn.commit()
    except mysql.connector.Error as e:
        conn.rollback()
        raise ValueError(f"Kesalahan database: {e}") from e
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# kategori
def semua_kategori(cur) -> list[str]:  # mengambil semua nama kategori dari tabel `kategori`
    cur.execute("SELECT nama FROM kategori ORDER BY nama")  # query SQL: ambil kolom nama, urut abjad
    return [r["nama"] for r in cur.fetchall()]  # ubah hasil query (list dict) menjadi list nama kategori


def tambah_kategori(cur, nama: str) -> None:  # menyimpan satu kategori baru ke tabel `kategori`
    cur.execute("INSERT INTO kategori (nama) VALUES (%s)", (nama,))  # %s = placeholder aman (mencegah SQL injection)


# alat
def _bentuk_alat(r: dict) -> Alat:  # fungsi internal: mengubah satu baris tabel `alat` menjadi objek Alat
    return Alat.dari_db(r["kode"], r["nama"], r["kategori"], r["stok_total"],  # panggil factory Alat.dari_db dengan nilai dari kolom tabel
                        r["stok_tersedia"], r["stok_dipinjam"],  # kolom stok tersedia dan dipinjam
                        r["stok_rusak_ringan"], r["stok_rusak_berat"])  # kolom stok rusak ringan dan rusak berat


def ambil_alat(cur, kode: str) -> Alat:  # mengambil satu alat dari database berdasarkan kode
    kode = kode.strip().upper()  # rapikan kode: buang spasi dan jadikan huruf besar
    cur.execute("SELECT * FROM alat WHERE kode = %s", (kode,))  # query: ambil baris alat dengan kode tersebut
    row = cur.fetchone()  # ambil satu baris hasil (None jika tidak ada)
    if row is None:  # jika alat tidak ditemukan
        raise ValueError(f"Alat dengan kode {kode} tidak ditemukan.")  # lempar error
    return _bentuk_alat(row)  # ubah baris menjadi objek Alat lalu kembalikan


def semua_alat(cur) -> list[Alat]:  # mengambil seluruh alat dari database
    cur.execute("SELECT * FROM alat ORDER BY kode")  # query: semua baris alat, urut berdasarkan kode
    return [_bentuk_alat(r) for r in cur.fetchall()]  # ubah setiap baris menjadi objek Alat


def kode_alat_ada(cur, kode: str) -> bool:  # mengecek apakah kode alat sudah terdaftar
    cur.execute("SELECT 1 AS x FROM alat WHERE kode = %s", (kode,))  # query ringan: cukup cek ada atau tidaknya baris
    return cur.fetchone() is not None  # True jika ada baris hasil, False jika tidak


def insert_alat(cur, a: Alat) -> None:  # menyimpan alat baru ke tabel `alat`
    cur.execute(  # menjalankan query INSERT
        "INSERT INTO alat (kode, nama, kategori, stok_total, stok_tersedia, "  # daftar kolom tujuan (bagian 1)
        "stok_dipinjam, stok_rusak_ringan, stok_rusak_berat) "  # daftar kolom tujuan (bagian 2)
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",  # 8 placeholder, satu untuk tiap kolom
        (a.kode, a.nama, a.kategori, a.stok_total, a.stok_tersedia,  # nilai yang diisikan: diambil dari objek Alat
         a.stok_dipinjam, a.stok_rusak_ringan, a.stok_rusak_berat))  # sisa nilai untuk kolom stok


def update_alat(cur, a: Alat) -> None:  # memperbarui data & stok alat yang sudah ada (juga dipakai bagian transaksi)
    cur.execute(  # menjalankan query UPDATE
        "UPDATE alat SET nama = %s, kategori = %s, stok_total = %s, "  # kolom yang diperbarui (bagian 1)
        "stok_tersedia = %s, stok_dipinjam = %s, stok_rusak_ringan = %s, "  # kolom yang diperbarui (bagian 2)
        "stok_rusak_berat = %s WHERE kode = %s",  # kolom terakhir, dan syarat: hanya alat dengan kode ini
        (a.nama, a.kategori, a.stok_total, a.stok_tersedia, a.stok_dipinjam,  # nilai baru dari objek Alat
         a.stok_rusak_ringan, a.stok_rusak_berat, a.kode))  # sisa nilai, terakhir kode untuk klausa WHERE


def alat_punya_riwayat(cur, kode: str) -> bool:  # mengecek apakah alat pernah muncul di transaksi peminjaman
    cur.execute("SELECT 1 AS x FROM item_peminjaman WHERE kode_alat = %s LIMIT 1",  # cari satu baris di tabel item_peminjaman dengan kode ini
                (kode,))  # nilai untuk placeholder %s
    return cur.fetchone() is not None  # True jika alat pernah dipinjam (punya riwayat)


def delete_alat(cur, kode: str) -> None:  # menghapus alat dari tabel `alat`
    cur.execute("DELETE FROM alat WHERE kode = %s", (kode,))  # query DELETE untuk alat dengan kode tersebut


# Mahasiswa
def _transaksi_aktif_per_nim(cur, daftar_nim: list[str]) -> dict[str, list[str]]:
    hasil: dict[str, list[str]] = {n: [] for n in daftar_nim}
    if not daftar_nim:
        return hasil
    ph = ",".join(["%s"] * len(daftar_nim))
    cur.execute(
        f"SELECT nim, id_transaksi FROM transaksi "
        f"WHERE status <> %s AND nim IN ({ph}) "
        f"ORDER BY LENGTH(id_transaksi), id_transaksi",
        [StatusTransaksi.SELESAI.value, *daftar_nim])
    for r in cur.fetchall():
        hasil[r["nim"]].append(r["id_transaksi"])
    return hasil


def _bentuk_mahasiswa(cur, rows: list[dict]) -> list[Mahasiswa]:
    aktif = _transaksi_aktif_per_nim(cur, [r["nim"] for r in rows])
    return [Mahasiswa.dari_db(r["nim"], r["nama"], r["no_hp"], aktif[r["nim"]])
            for r in rows]


def ambil_mahasiswa(cur, nim: str) -> Mahasiswa:
    cur.execute("SELECT * FROM mahasiswa WHERE nim = %s", (nim,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Mahasiswa dengan NIM {nim} tidak ditemukan.")
    return _bentuk_mahasiswa(cur, [row])[0]


def semua_mahasiswa(cur) -> list[Mahasiswa]:
    cur.execute("SELECT * FROM mahasiswa ORDER BY nim")
    return _bentuk_mahasiswa(cur, cur.fetchall())


def nim_ada(cur, nim: str) -> bool:
    cur.execute("SELECT 1 AS x FROM mahasiswa WHERE nim = %s", (nim,))
    return cur.fetchone() is not None


def insert_mahasiswa(cur, mhs: Mahasiswa) -> None:
    cur.execute("INSERT INTO mahasiswa (nim, nama, no_hp) VALUES (%s, %s, %s)",
                (mhs.nim, mhs.nama, mhs.no_hp))


def update_mahasiswa(cur, mhs: Mahasiswa) -> None:
    cur.execute("UPDATE mahasiswa SET nama = %s, no_hp = %s WHERE nim = %s",
                (mhs.nama, mhs.no_hp, mhs.nim))


def punya_riwayat_transaksi(cur, nim: str) -> bool:
    cur.execute("SELECT 1 AS x FROM transaksi WHERE nim = %s LIMIT 1", (nim,))
    return cur.fetchone() is not None


def delete_mahasiswa(cur, nim: str) -> None:
    cur.execute("DELETE FROM mahasiswa WHERE nim = %s", (nim,))


# Transaksi

# Memuat data transaksi
def _muat_transaksi(cur, where: str = "", params: tuple = ()) -> list[Transaksi]:
    cur.execute(f"SELECT * FROM transaksi {where} "
                f"ORDER BY LENGTH(id_transaksi), id_transaksi", params)    # Mengambil data transaksi dan mengurutkan berdasarkan ID.
    rows = cur.fetchall()    # Mengambil seluruh hasil query.
    if not rows:
        return []    # Mengembalikan list kosong jika tidak ada transaksi.

    ids = [r["id_transaksi"] for r in rows]    # Mengumpulkan seluruh ID transaksi.
    ph = ",".join(["%s"] * len(ids))    # Membuat placeholder sesuai jumlah ID.
    cur.execute(f"SELECT * FROM item_peminjaman WHERE id_transaksi IN ({ph}) "
                f"ORDER BY id", ids)    # Mengambil seluruh item dari transaksi tersebut.
    item_rows = cur.fetchall()
    cur.execute(f"SELECT * FROM pengembalian WHERE id_transaksi IN ({ph}) "
                f"ORDER BY id", ids)    # Mengambil seluruh riwayat pengembalian.
    kembali_rows = cur.fetchall()

    kode_set = sorted({r["kode_alat"] for r in item_rows})    # Mengumpulkan kode alat yang unik.
    alat_map: dict[str, Alat] = {}
    if kode_set:
        pk = ",".join(["%s"] * len(kode_set))
        cur.execute(f"SELECT * FROM alat WHERE kode IN ({pk})", kode_set)    # Mengambil data alat berdasarkan kode.
        alat_map = {r["kode"]: _bentuk_alat(r) for r in cur.fetchall()}    # Membentuk objek alat dan menyimpannya berdasarkan kode.

    nim_set = sorted({r["nim"] for r in rows})    # Mengumpulkan NIM mahasiswa yang unik.
    pn = ",".join(["%s"] * len(nim_set))
    cur.execute(f"SELECT * FROM mahasiswa WHERE nim IN ({pn})", nim_set)    # Mengambil data mahasiswa terkait.
    mhs_map = {m.nim: m for m in _bentuk_mahasiswa(cur, cur.fetchall())}    # Membentuk objek mahasiswa berdasarkan NIM.

    hasil = []
    for r in rows:
        tid = r["id_transaksi"]
        items = [ItemPeminjaman.dari_db(alat_map[i["kode_alat"]], i["jumlah"],
                                        i["jumlah_kembali"])
                 for i in item_rows if i["id_transaksi"] == tid]    # Membentuk kembali daftar item untuk setiap transaksi.
        kembali = [Pengembalian(alat_map[k["kode_alat"]], k["jumlah"],
                                KondisiAlat(k["kondisi"]), k["tanggal_kembali"])
                   for k in kembali_rows if k["id_transaksi"] == tid]    # Membentuk kembali riwayat pengembalian.
        hasil.append(Transaksi.dari_db(    # Membentuk objek transaksi lengkap dari data database.
            tid, mhs_map[r["nim"]], r["tanggal_pinjam"], r["batas_kembali"],
            StatusTransaksi(r["status"]), items, kembali))
    return hasil    # Mengembalikan seluruh transaksi dalam bentuk objek Transaksi.


# Fungsi pengambilan transaksi
def ambil_transaksi(cur, id_trx: str) -> Transaksi:
    hasil = _muat_transaksi(cur, "WHERE id_transaksi = %s", (id_trx,))    # Mengambil transaksi berdasarkan ID.
    if not hasil:
        raise ValueError(f"Transaksi {id_trx} tidak ditemukan.")    # Menampilkan error jika transaksi tidak ditemukan.
    return hasil[0]    # Mengembalikan satu objek transaksi.


def semua_transaksi(cur) -> list[Transaksi]:
    return _muat_transaksi(cur)    # Mengambil seluruh transaksi.


def transaksi_milik(cur, nim: str) -> list[Transaksi]:
    return _muat_transaksi(cur, "WHERE nim = %s", (nim,))    # Mengambil transaksi berdasarkan NIM mahasiswa.


# Membuat ID transaksi
def id_transaksi_berikutnya(cur) -> str:
    cur.execute("SELECT COALESCE(MAX(CAST(SUBSTRING(id_transaksi, 5) AS UNSIGNED)), 0) + 1 "
                "AS n FROM transaksi")    # Mengambil angka ID terbesar lalu menambahkannya satu.
    return f"TRX-{int(cur.fetchone()['n']):03d}"    # Membentuk ID dengan format TRX-001, TRX-002, dan seterusnya.


# Menyimpan transaksi baru
def insert_transaksi(cur, trx: Transaksi) -> None:
    cur.execute(
        "INSERT INTO transaksi (id_transaksi, nim, tanggal_pinjam, batas_kembali, status) "
        "VALUES (%s, %s, %s, %s, %s)",    # Menyimpan data utama transaksi ke tabel transaksi.
        (trx.id_transaksi, trx.mahasiswa.nim, trx.tanggal_pinjam,
         trx.batas_kembali, trx.status.value))
    for item in trx.daftar_item:
        cur.execute(
            "INSERT INTO item_peminjaman (id_transaksi, kode_alat, jumlah, jumlah_kembali) "
            "VALUES (%s, %s, %s, %s)",    # Menyimpan setiap alat yang dipinjam ke tabel item_peminjaman.
            (trx.id_transaksi, item.alat.kode, item.jumlah, item.jumlah_kembali))
        update_alat(cur, item.alat)    # Memperbarui data stok alat setelah peminjaman.


# Memperbarui transaksi
def simpan_perubahan_transaksi(cur, trx: Transaksi) -> None:
    for item in trx.daftar_item:
        update_alat(cur, item.alat)    # Memperbarui stok dan kondisi alat.
        cur.execute(
            "UPDATE item_peminjaman SET jumlah_kembali = %s "    # Memperbarui jumlah alat yang sudah dikembalikan.
            "WHERE id_transaksi = %s AND kode_alat = %s",
            (item.jumlah_kembali, trx.id_transaksi, item.alat.kode))
    cur.execute("UPDATE transaksi SET status = %s WHERE id_transaksi = %s",
                (trx.status.value, trx.id_transaksi))    # Memperbarui status transaksi.

    cur.execute("SELECT COUNT(*) AS n FROM pengembalian WHERE id_transaksi = %s",
                (trx.id_transaksi,))    # Menghitung jumlah riwayat pengembalian yang sudah tersimpan.
    sudah_tersimpan = int(cur.fetchone()["n"])    # Mengambil jumlah riwayat yang sudah ada di database.
    for p in trx.daftar_pengembalian[sudah_tersimpan:]:    # Mengambil hanya riwayat pengembalian yang belum tersimpan.
        cur.execute(
            "INSERT INTO pengembalian (id_transaksi, kode_alat, jumlah, kondisi, "
            "tanggal_kembali) VALUES (%s, %s, %s, %s, %s)",    # Menambahkan riwayat pengembalian baru.
            (trx.id_transaksi, p.alat.kode, p.jumlah, p.kondisi.value,
             p.tanggal_kembali))
