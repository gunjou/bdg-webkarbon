"""Data uji buku Keputusan & Peraturan, lengkap dengan PDF. Semua baris ditandai keterangan "DATA UJI".

Jalankan DI SERVER (PDF ditulis ke UPLOAD_DIR mesin ini; dari laptop lewat tunnel DB, PDF-nya tidak sampai ke server):
    cd /srv/webkarbon/bdg-webkarbon && ../venv/bin/python scripts/seed_produk_hukum.py            # tambah
    cd /srv/webkarbon/bdg-webkarbon && ../venv/bin/python scripts/seed_produk_hukum.py --hapus    # hapus semua data uji

Aman diulang: nomor yang sudah dipakai dilewati, data lain tidak disentuh.
Jangan ubah keterangan data uji dari aplikasi; --hapus mengenalinya dari awalan "DATA UJI".
"""
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text  # noqa: E402

from api.core import config  # noqa: E402
from api.core.database import get_engine  # noqa: E402
from api.core.storage import delete_file  # noqa: E402
from api.modules.jenis_surat.render import to_pdf  # noqa: E402
from api.modules.produk_hukum import service  # noqa: E402
from api.shared.exceptions import ValidationError  # noqa: E402
from api.utils.template import tgl_indo  # noqa: E402

TANDA = "DATA UJI"
NAMA = {"KEPUTUSAN": "Keputusan Kepala Desa", "PERDES": "Peraturan Desa", "PERKADES": "Peraturan Kepala Desa",
        "PERMAKADES": "Peraturan Bersama Kepala Desa"}


def k(nomor, tanggal, tentang, uraian="", **x):
    return {"jenis": "KEPUTUSAN", "nomor": nomor, "tanggal_ditetapkan": tanggal, "tentang": tentang, "uraian": uraian, **x}


def p(jenis, nomor, tanggal, tentang, uraian="", **x):
    return {**k(nomor, tanggal, tentang, uraian, **x), "jenis": jenis}


DATA = [
    # contoh buku dari desa
    k(1, "2022-01-03", "Penunjukan PKPKD dan PPKD", "Pelaksana Pengelola Keuangan Desa", nomor_dilaporkan="1", tanggal_dilaporkan="2022-01-21"),
    k(2, "2022-01-03", "Susunan Staf Pembantu Perangkat Desa", "Staf Pembantu KASI, KAUR dan KADUS"),
    k(3, "2022-01-03", "Pengangkatan Operator SIKS-NG", "Staf Pengolah data DTKS"),
    k(4, "2022-01-03", "Pengangkatan Staf Administrasi BPD"),
    k(5, "2022-01-03", "Penunjukan KAUR Keuangan Sebagai Bendahara Desa"),
    k(6, "2022-01-03", "Penunjukan Tim Penyusun LPPD dan LKPPD"),
    k(7, "2022-01-03", "Kader Pembangunan Manusia (KPM)"),
    k(8, "2022-01-03", "Pengangkatan Pendamping Desa Posyandu"),
    k(9, "2022-01-03", "Pengangkatan Guru Ngaji Se-Desa Karang Bongkot"),
    # tahun berjalan; "batal" = dibatalkan setelah dibuat
    k(1, "2026-01-05", "Penunjukan PKPKD dan PPKD Tahun Anggaran 2026", "Pelaksana Pengelola Keuangan Desa", nomor_dilaporkan="1", tanggal_dilaporkan="2026-01-12"),
    k(2, "2026-01-05", "Pengangkatan Kader Posyandu Tahun 2026", batal="Salah tahun anggaran"),
    k(3, "2026-12-02", "Pengangkatan Personal In Charge (PIC) Tim Pembina Pos Pelayanan Terpadu Desa Karang Bongkot", "PIC TP Posyandu Desa"),
    p("PERDES", 1, "2026-01-15", "Anggaran Pendapatan dan Belanja Desa Tahun Anggaran 2026", "APBDes 2026", tanggal_kesepakatan="2026-01-10",
      nomor_dilaporkan="2", tanggal_dilaporkan="2026-01-20", nomor_lembaran="1", tanggal_lembaran="2026-01-16"),
    p("PERDES", 2, "2026-03-10", "Pengelolaan Sampah Desa", tanggal_kesepakatan="2026-03-02", nomor_lembaran="2", tanggal_lembaran="2026-03-11"),
    p("PERKADES", 1, "2026-02-02", "Daftar Penerima Bantuan Langsung Tunai Dana Desa Tahun 2026", "BLT Dana Desa", nomor_berita="1", tanggal_berita="2026-02-03"),
    p("PERMAKADES", 1, "2026-06-08", "Kerja Sama Pengelolaan Saluran Irigasi Antar Desa", nomor_berita="2", tanggal_berita="2026-06-09"),
]


def pdf(row):
    nama, tentang = escape(NAMA[row["jenis"]]), escape(row["tentang"])
    return to_pdf(f"""<style>@page {{ size: A4; margin: 2.5cm }} body {{ font: 12pt serif; line-height: 1.5 }} .c {{ text-align: center }}</style>
        <p class="c"><b>CONTOH DOKUMEN – DATA UJI, BUKAN DOKUMEN RESMI</b></p>
        <p class="c">KABUPATEN LOMBOK BARAT<br>{nama.upper()} KARANG BONGKOT<br>NOMOR {row["nomor"]} TAHUN {row["tahun"]}</p>
        <p class="c">TENTANG<br>{tentang.upper()}</p>
        <p>Isi dokumen ini hanya untuk menguji unggah, pratinjau, dan unduh PDF pada menu Buku.</p>
        <p>Tanggal ditetapkan: {tgl_indo(row["tanggal_ditetapkan"])}</p>""")


def tambah():
    baru = 0
    for data in DATA:
        try:
            row = service.create({**data, "keterangan": TANDA}, None)
        except ValidationError as e:
            print(f"lewati {data['jenis']}: {e.message}")
            continue
        service.simpan_pdf(row["id_produk_hukum"], pdf(row), None)
        if data.get("batal"):
            service.batalkan(row["id_produk_hukum"], data["batal"], None)
        baru += 1
    print(f"{baru} data uji ditambahkan")


def hapus():
    with get_engine().begin() as conn:
        rows = conn.execute(text("DELETE FROM produk_hukum WHERE keterangan LIKE :t RETURNING pdf_path"), {"t": TANDA + "%"}).all()
    for (path,) in rows:  # file dihapus setelah transaksi berhasil
        delete_file(path)
    print(f"{len(rows)} data uji dihapus")


if __name__ == "__main__":
    argumen = sys.argv[1:]
    if argumen not in ([], ["--hapus"]):
        sys.exit(__doc__)
    print(f"Database: {config.DB_NAME}@{config.DB_HOST}:{config.DB_PORT} | file: {config.UPLOAD_DIR}")
    hapus() if argumen else tambah()
