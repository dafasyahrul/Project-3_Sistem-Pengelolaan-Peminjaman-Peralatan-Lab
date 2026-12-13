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

def konfigurasi(dengan_database: bool = True) -> dict:
    cfg = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "charset": "utf8mb4",
    }
    if dengan_database:
        cfg["database"] = os.getenv("DB_NAME", "db_lab")
    return cfg


def get_connection():
    return mysql.connector.connect(**konfigurasi())


def cek_koneksi() -> None:
    with koneksi() as cur:
        try:
            cur.execute("SELECT 1 FROM kategori LIMIT 1")
        except mysql.connector.Error:
            raise ValueError("Tabel belum dibuat. Jalankan dulu: python setup_db.py")


@contextmanager
def koneksi():
    try:
        conn = get_connection()
    except mysql.connector.Error as e:
        raise ValueError(f"Tidak bisa terhubung ke database: {e}") from e
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        yield cur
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


# ----------------------------------------------------------------- kategori
def semua_kategori(cur) -> list[str]:
    cur.execute("SELECT nama FROM kategori ORDER BY nama")
    return [r["nama"] for r in cur.fetchall()]


def tambah_kategori(cur, nama: str) -> None:
    cur.execute("INSERT INTO kategori (nama) VALUES (%s)", (nama,))


# --------------------------------------------------------------------- alat
def _bentuk_alat(r: dict) -> Alat:
    return Alat.dari_db(r["kode"], r["nama"], r["kategori"], r["stok_total"],
                        r["stok_tersedia"], r["stok_dipinjam"],
                        r["stok_rusak_ringan"], r["stok_rusak_berat"])


def ambil_alat(cur, kode: str) -> Alat:
    kode = kode.strip().upper()
    cur.execute("SELECT * FROM alat WHERE kode = %s", (kode,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Alat dengan kode {kode} tidak ditemukan.")
    return _bentuk_alat(row)


def semua_alat(cur) -> list[Alat]:
    cur.execute("SELECT * FROM alat ORDER BY kode")
    return [_bentuk_alat(r) for r in cur.fetchall()]


def kode_alat_ada(cur, kode: str) -> bool:
    cur.execute("SELECT 1 AS x FROM alat WHERE kode = %s", (kode,))
    return cur.fetchone() is not None


def insert_alat(cur, a: Alat) -> None:
    cur.execute(
        "INSERT INTO alat (kode, nama, kategori, stok_total, stok_tersedia, "
        "stok_dipinjam, stok_rusak_ringan, stok_rusak_berat) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (a.kode, a.nama, a.kategori, a.stok_total, a.stok_tersedia,
         a.stok_dipinjam, a.stok_rusak_ringan, a.stok_rusak_berat))


def update_alat(cur, a: Alat) -> None:
    cur.execute(
        "UPDATE alat SET nama = %s, kategori = %s, stok_total = %s, "
        "stok_tersedia = %s, stok_dipinjam = %s, stok_rusak_ringan = %s, "
        "stok_rusak_berat = %s WHERE kode = %s",
        (a.nama, a.kategori, a.stok_total, a.stok_tersedia, a.stok_dipinjam,
         a.stok_rusak_ringan, a.stok_rusak_berat, a.kode))


def alat_punya_riwayat(cur, kode: str) -> bool:
    cur.execute("SELECT 1 AS x FROM item_peminjaman WHERE kode_alat = %s LIMIT 1",
                (kode,))
    return cur.fetchone() is not None


def delete_alat(cur, kode: str) -> None:
    cur.execute("DELETE FROM alat WHERE kode = %s", (kode,))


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
def _muat_transaksi(cur, where: str = "", params: tuple = ()) -> list[Transaksi]:
    cur.execute(f"SELECT * FROM transaksi {where} "
                f"ORDER BY LENGTH(id_transaksi), id_transaksi", params)
    rows = cur.fetchall()
    if not rows:
        return []

    ids = [r["id_transaksi"] for r in rows]
    ph = ",".join(["%s"] * len(ids))
    cur.execute(f"SELECT * FROM item_peminjaman WHERE id_transaksi IN ({ph}) "
                f"ORDER BY id", ids)
    item_rows = cur.fetchall()
    cur.execute(f"SELECT * FROM pengembalian WHERE id_transaksi IN ({ph}) "
                f"ORDER BY id", ids)
    kembali_rows = cur.fetchall()

    kode_set = sorted({r["kode_alat"] for r in item_rows})
    alat_map: dict[str, Alat] = {}
    if kode_set:
        pk = ",".join(["%s"] * len(kode_set))
        cur.execute(f"SELECT * FROM alat WHERE kode IN ({pk})", kode_set)
        alat_map = {r["kode"]: _bentuk_alat(r) for r in cur.fetchall()}

    nim_set = sorted({r["nim"] for r in rows})
    pn = ",".join(["%s"] * len(nim_set))
    cur.execute(f"SELECT * FROM mahasiswa WHERE nim IN ({pn})", nim_set)
    mhs_map = {m.nim: m for m in _bentuk_mahasiswa(cur, cur.fetchall())}

    hasil = []
    for r in rows:
        tid = r["id_transaksi"]
        items = [ItemPeminjaman.dari_db(alat_map[i["kode_alat"]], i["jumlah"],
                                        i["jumlah_kembali"])
                 for i in item_rows if i["id_transaksi"] == tid]
        kembali = [Pengembalian(alat_map[k["kode_alat"]], k["jumlah"],
                                KondisiAlat(k["kondisi"]), k["tanggal_kembali"])
                   for k in kembali_rows if k["id_transaksi"] == tid]
        hasil.append(Transaksi.dari_db(
            tid, mhs_map[r["nim"]], r["tanggal_pinjam"], r["batas_kembali"],
            StatusTransaksi(r["status"]), items, kembali))
    return hasil


def ambil_transaksi(cur, id_trx: str) -> Transaksi:
    hasil = _muat_transaksi(cur, "WHERE id_transaksi = %s", (id_trx,))
    if not hasil:
        raise ValueError(f"Transaksi {id_trx} tidak ditemukan.")
    return hasil[0]


def semua_transaksi(cur) -> list[Transaksi]:
    return _muat_transaksi(cur)


def transaksi_milik(cur, nim: str) -> list[Transaksi]:
    return _muat_transaksi(cur, "WHERE nim = %s", (nim,))


def id_transaksi_berikutnya(cur) -> str:
    cur.execute("SELECT COALESCE(MAX(CAST(SUBSTRING(id_transaksi, 5) AS UNSIGNED)), 0) + 1 "
                "AS n FROM transaksi")
    return f"TRX-{int(cur.fetchone()['n']):03d}"


def insert_transaksi(cur, trx: Transaksi) -> None:
    cur.execute(
        "INSERT INTO transaksi (id_transaksi, nim, tanggal_pinjam, batas_kembali, status) "
        "VALUES (%s, %s, %s, %s, %s)",
        (trx.id_transaksi, trx.mahasiswa.nim, trx.tanggal_pinjam,
         trx.batas_kembali, trx.status.value))
    for item in trx.daftar_item:
        cur.execute(
            "INSERT INTO item_peminjaman (id_transaksi, kode_alat, jumlah, jumlah_kembali) "
            "VALUES (%s, %s, %s, %s)",
            (trx.id_transaksi, item.alat.kode, item.jumlah, item.jumlah_kembali))
        update_alat(cur, item.alat)


def simpan_perubahan_transaksi(cur, trx: Transaksi) -> None:
    for item in trx.daftar_item:
        update_alat(cur, item.alat)
        cur.execute(
            "UPDATE item_peminjaman SET jumlah_kembali = %s "
            "WHERE id_transaksi = %s AND kode_alat = %s",
            (item.jumlah_kembali, trx.id_transaksi, item.alat.kode))
    cur.execute("UPDATE transaksi SET status = %s WHERE id_transaksi = %s",
                (trx.status.value, trx.id_transaksi))

    cur.execute("SELECT COUNT(*) AS n FROM pengembalian WHERE id_transaksi = %s",
                (trx.id_transaksi,))
    sudah_tersimpan = int(cur.fetchone()["n"])
    for p in trx.daftar_pengembalian[sudah_tersimpan:]:
        cur.execute(
            "INSERT INTO pengembalian (id_transaksi, kode_alat, jumlah, kondisi, "
            "tanggal_kembali) VALUES (%s, %s, %s, %s, %s)",
            (trx.id_transaksi, p.alat.kode, p.jumlah, p.kondisi.value,
             p.tanggal_kembali))
