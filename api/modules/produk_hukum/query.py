# api/modules/produk_hukum/query.py
from sqlalchemy import text

from api.core.database import get_engine
from api.utils.datetime import get_wita

COLUMNS = ("jenis", "nomor", "tanggal_ditetapkan", "tentang", "uraian", "tanggal_kesepakatan", "nomor_dilaporkan",
           "tanggal_dilaporkan", "nomor_lembaran", "tanggal_lembaran", "nomor_berita", "tanggal_berita", "keterangan")

_INSERT = f"""
    INSERT INTO produk_hukum ({", ".join(COLUMNS)}, created_at, created_by)
    VALUES ({", ".join(":" + c for c in COLUMNS)}, :now, :id_user)
"""


def get_buku(jenis, tahun):
    """Keputusan urut nomor; peraturan (campuran jenis) urut tanggal ditetapkan."""
    sql = text("""
        SELECT * FROM produk_hukum WHERE jenis = ANY(:jenis) AND tahun = :tahun
        ORDER BY CASE WHEN jenis <> 'KEPUTUSAN' THEN tanggal_ditetapkan END, nomor, id_produk_hukum
    """)
    with get_engine().connect() as conn:
        return conn.execute(sql, {"jenis": list(jenis), "tahun": tahun}).mappings().all()


def get_by_id(id_produk_hukum):
    sql = text("SELECT * FROM produk_hukum WHERE id_produk_hukum = :id")
    with get_engine().connect() as conn:
        return conn.execute(sql, {"id": id_produk_hukum}).mappings().first()


def max_nomor(jenis, tahun):
    sql = text("SELECT COALESCE(MAX(nomor), 0) FROM produk_hukum WHERE jenis = :jenis AND tahun = :tahun")
    with get_engine().connect() as conn:
        return conn.execute(sql, {"jenis": jenis, "tahun": tahun}).scalar()


def nomor_terpakai(tahun):
    """set (jenis, tahun, nomor) pada daftar tahun; satu query untuk impor bulk."""
    sql = text("SELECT jenis, tahun, nomor FROM produk_hukum WHERE tahun = ANY(:tahun)")
    with get_engine().connect() as conn:
        return {tuple(r) for r in conn.execute(sql, {"tahun": list(tahun)})}


def insert(data, id_user):
    sql = text(_INSERT + " RETURNING id_produk_hukum")
    with get_engine().begin() as conn:
        return conn.execute(sql, {**data, "now": get_wita(), "id_user": id_user}).scalar()


def insert_many(rows, id_user):
    """Satu transaksi: gagal satu, batal semua."""
    now = get_wita()
    with get_engine().begin() as conn:
        conn.execute(text(_INSERT), [{**d, "now": now, "id_user": id_user} for d in rows])


def update(id_produk_hukum, data, id_user):
    sql = text(f"""
        UPDATE produk_hukum SET {", ".join(f"{c} = :{c}" for c in COLUMNS)}, updated_at = :now, updated_by = :id_user
        WHERE id_produk_hukum = :id AND status = 'aktif'
    """)
    with get_engine().begin() as conn:
        return conn.execute(sql, {**data, "id": id_produk_hukum, "now": get_wita(), "id_user": id_user}).rowcount


def set_batal(id_produk_hukum, alasan, id_user):
    sql = text("""
        UPDATE produk_hukum SET status = 'batal', alasan_batal = :alasan, updated_at = :now, updated_by = :id_user
        WHERE id_produk_hukum = :id AND status = 'aktif'
    """)
    with get_engine().begin() as conn:
        params = {"id": id_produk_hukum, "alasan": alasan, "now": get_wita(), "id_user": id_user}
        return conn.execute(sql, params).rowcount


def set_pdf(id_produk_hukum, path, id_user):
    """Ganti path PDF; kembalikan baris {pdf_path: path lama}, atau None bila tidak ada / sudah batal."""
    lama = text("SELECT pdf_path FROM produk_hukum WHERE id_produk_hukum = :id AND status = 'aktif' FOR UPDATE")
    ubah = text("""
        UPDATE produk_hukum SET pdf_path = :path, updated_at = :now, updated_by = :id_user WHERE id_produk_hukum = :id
    """)
    with get_engine().begin() as conn:
        row = conn.execute(lama, {"id": id_produk_hukum}).mappings().first()
        if row:
            conn.execute(ubah, {"id": id_produk_hukum, "path": path, "now": get_wita(), "id_user": id_user})
        return row
