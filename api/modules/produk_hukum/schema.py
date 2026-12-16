# api/modules/produk_hukum/schema.py
from flask_restx import fields, reqparse
from werkzeug.datastructures import FileStorage

from . import ns

JENIS = ("KEPUTUSAN", "PERDES", "PERKADES", "PERMAKADES")

buku_parser = reqparse.RequestParser()
buku_parser.add_argument("buku", choices=("keputusan", "peraturan"), required=True, location="args")
buku_parser.add_argument("tahun", type=int, location="args", help="default tahun ini")

nomor_parser = reqparse.RequestParser()
nomor_parser.add_argument("jenis", choices=JENIS, required=True, location="args")
nomor_parser.add_argument("tahun", type=int, location="args", help="default tahun ini")

pdf_parser = reqparse.RequestParser()
pdf_parser.add_argument("file", type=FileStorage, location="files", required=True, help="PDF, maks 2 MB")

_isian = {
    "jenis": fields.String(required=True, enum=JENIS, example="KEPUTUSAN"),
    "nomor": fields.Integer(required=True, min=1, example=12, description="Unik per jenis per tahun"),
    "tanggal_ditetapkan": fields.String(required=True, example="2026-12-02", description="YYYY-MM-DD; menentukan tahun buku"),
    "tentang": fields.String(required=True, max_length=1000, example="Pengangkatan PIC Tim Pembina Posyandu"),
    "uraian": fields.String(max_length=1000),
    "tanggal_kesepakatan": fields.String(example="2026-11-20", description="Hanya PERDES"),
    "nomor_dilaporkan": fields.String(max_length=50, example="1"),
    "tanggal_dilaporkan": fields.String(example="2026-12-05"),
    "nomor_lembaran": fields.String(max_length=50, description="Lembaran Desa, hanya PERDES"),
    "tanggal_lembaran": fields.String(description="Hanya PERDES"),
    "nomor_berita": fields.String(max_length=50, description="Berita Desa, hanya PERKADES/PERMAKADES"),
    "tanggal_berita": fields.String(description="Hanya PERKADES/PERMAKADES"),
    "keterangan": fields.String(max_length=1000),
}
produk_hukum_input = ns.model("ProdukHukumInput", _isian)
batal_input = ns.model("ProdukHukumBatal", {"alasan": fields.String(required=True, min_length=1, example="Salah nomor")})

produk_hukum_out = ns.model("ProdukHukum", {
    "id_produk_hukum": fields.Integer(example=1),
    **_isian,
    "tahun": fields.Integer(example=2026),
    "status": fields.String(enum=["aktif", "batal"]),
    "alasan_batal": fields.String(),
    "ada_pdf": fields.Boolean(description="true = bisa diunduh lewat /{id}/pdf"),
    "created_at": fields.DateTime(),
    "created_by": fields.Integer(),
    "updated_at": fields.DateTime(),
    "updated_by": fields.Integer(),
})
nomor_out = ns.model("ProdukHukumNomor", {
    "jenis": fields.String(example="KEPUTUSAN"),
    "tahun": fields.Integer(example=2026),
    "nomor": fields.Integer(example=13, description="Nomor terbesar tahun itu + 1 (termasuk yang batal)"),
})

bulk_input = ns.model("ProdukHukumBulkInput", {
    "rows": fields.List(fields.Nested(produk_hukum_input), required=True, description="Maks 1000 baris"),
    "dry_run": fields.Integer(enum=[0, 1], default=0, description="1 = cek saja, tidak disimpan"),
})
bulk_error = ns.model("ProdukHukumBulkError", {
    "baris": fields.Integer(example=3, description="Nomor baris di rows, mulai 1"),
    "message": fields.String(example="Nomor 3 tahun 2022 sudah dipakai"),
    "errors": fields.Raw(example={"nomor": "Sudah dipakai"}),
})
bulk_out = ns.model("ProdukHukumBulkResult", {
    "total": fields.Integer(example=9),
    "valid": fields.Integer(example=8),
    "errors": fields.List(fields.Nested(bulk_error)),
    "saved": fields.Boolean(description="true = semua baris tersimpan; false = tidak ada yang tersimpan"),
})
