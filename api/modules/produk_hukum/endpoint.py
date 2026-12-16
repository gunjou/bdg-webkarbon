# api/modules/produk_hukum/endpoint.py
from io import BytesIO

from flask import request, send_file
from flask_jwt_extended import get_jwt_identity
from flask_restx import Resource

from api.core.security import permission_required
from api.shared.docs import api_doc, file_doc
from api.shared.response import success
from api.utils.timing import measure_execution_time
from . import ns, service
from .schema import (batal_input, buku_parser, bulk_input, bulk_out, nomor_out, nomor_parser, pdf_parser,
                     produk_hukum_input, produk_hukum_out)

VIEW = ["surat.view", "surat.create"]
TULIS = "surat.terbitkan"  # mencatat register = menerbitkan nomor


def _uid():
    return int(get_jwt_identity())


def _strip(row):
    """Path file tidak dikirim ke client (unduh lewat /pdf)."""
    return {**{k: v for k, v in row.items() if k != "pdf_path"}, "ada_pdf": bool(row["pdf_path"])}


@ns.route("")
class ProdukHukumList(Resource):
    @api_doc(ns, produk_hukum_out, many=True, errors=(400, 401, 403, 422))
    @ns.expect(buku_parser)
    @permission_required(VIEW)
    @measure_execution_time
    def get(self):
        """Akses: surat.view / surat.create. Isi satu buku setahun (termasuk yang batal), tanpa pagination."""
        args = buku_parser.parse_args()
        return success([_strip(r) for r in service.buku(args["buku"], args["tahun"])])

    @api_doc(ns, produk_hukum_out, status=201, errors=(400, 401, 403, 422))
    @ns.expect(produk_hukum_input)  # tanpa validate: field opsional boleh null/"", divalidasi di service
    @permission_required(TULIS)
    @measure_execution_time
    def post(self):
        """Akses: surat.terbitkan. Catat nomor baru."""
        return success(_strip(service.create(request.get_json(), _uid())), "Nomor berhasil didaftarkan", 201)


@ns.route("/cetak")
class ProdukHukumCetak(Resource):
    @file_doc(ns, mimetype="application/pdf", errors=(400, 401, 403, 422))
    @ns.expect(buku_parser)
    @permission_required(VIEW)
    def get(self):
        """Akses: surat.view / surat.create. PDF satu buku setahun, siap cetak (header, nomor halaman, nama Kades & Sekdes)."""
        args = buku_parser.parse_args()
        pdf, nama = service.cetak(args["buku"], args["tahun"])
        return send_file(BytesIO(pdf), mimetype="application/pdf", download_name=nama)


@ns.route("/nomor-berikutnya")
class ProdukHukumNomor(Resource):
    @api_doc(ns, nomor_out, errors=(400, 401, 403, 422))
    @ns.expect(nomor_parser)
    @permission_required(TULIS)
    @measure_execution_time
    def get(self):
        """Akses: surat.terbitkan. Usulan nomor berikutnya (belum dipesan sampai disimpan)."""
        args = nomor_parser.parse_args()
        return success(service.nomor_berikutnya(args["jenis"], args["tahun"]))


@ns.route("/bulk")
class ProdukHukumBulk(Resource):
    @api_doc(ns, bulk_out, errors=(400, 401, 403, 422))
    @ns.expect(bulk_input)
    @permission_required(TULIS)
    @measure_execution_time
    def post(self):
        """Akses: surat.terbitkan. Impor banyak baris (semua atau tidak sama sekali).
        dry_run=1 hanya memvalidasi. Error per baris ada di data.errors (status tetap 200)."""
        body = request.get_json() or {}
        data = service.bulk(body.get("rows"), body.get("dry_run") == 1, _uid())
        msg = "Register berhasil diimpor" if data["saved"] else "Ada baris yang tidak valid" if data["errors"] else "Data valid"
        return success(data, msg)


@ns.route("/<int:id_produk_hukum>")
class ProdukHukumDetail(Resource):
    @api_doc(ns, produk_hukum_out, errors=(401, 403, 404))
    @permission_required(VIEW)
    @measure_execution_time
    def get(self, id_produk_hukum):
        """Akses: surat.view / surat.create. Detail."""
        return success(_strip(service.get(id_produk_hukum)))

    @api_doc(ns, produk_hukum_out, errors=(400, 401, 403, 404, 422))
    @ns.expect(produk_hukum_input)  # tanpa validate: field opsional boleh null/"", divalidasi di service
    @permission_required(TULIS)
    @measure_execution_time
    def put(self, id_produk_hukum):
        """Akses: surat.terbitkan. Ubah data (kirim semua field); ditolak bila sudah batal."""
        return success(_strip(service.update(id_produk_hukum, request.get_json(), _uid())), "Register berhasil diubah")


@ns.route("/<int:id_produk_hukum>/batal")
class ProdukHukumBatal(Resource):
    @api_doc(ns, produk_hukum_out, errors=(400, 401, 403, 404, 422))
    @ns.expect(batal_input, validate=True)
    @permission_required("surat.cancel")
    @measure_execution_time
    def post(self, id_produk_hukum):
        """Akses: surat.cancel. Batalkan; nomor hangus, tidak dipakai ulang."""
        data = service.batalkan(id_produk_hukum, request.get_json()["alasan"], _uid())
        return success(_strip(data), "Nomor berhasil dibatalkan")


@ns.route("/<int:id_produk_hukum>/pdf")
class ProdukHukumPdf(Resource):
    @file_doc(ns, mimetype="application/pdf")
    @permission_required(VIEW)
    def get(self, id_produk_hukum):
        """Akses: surat.view / surat.create. Unduh PDF."""
        path, nama = service.get_pdf_file(id_produk_hukum)
        return send_file(path, mimetype="application/pdf", download_name=nama)

    @api_doc(ns, produk_hukum_out, errors=(400, 401, 403, 404, 413, 422))
    @ns.expect(pdf_parser)
    @permission_required(TULIS)
    @measure_execution_time
    def post(self, id_produk_hukum):
        """Akses: surat.terbitkan. Unggah / ganti PDF (ekspor Word, maks 2 MB)."""
        data = service.simpan_pdf(id_produk_hukum, pdf_parser.parse_args()["file"].read(), _uid())
        return success(_strip(data), "PDF berhasil disimpan")

    @api_doc(ns, produk_hukum_out, errors=(401, 403, 404, 422))
    @permission_required(TULIS)
    @measure_execution_time
    def delete(self, id_produk_hukum):
        """Akses: surat.terbitkan. Hapus PDF (nomor tetap tercatat)."""
        return success(_strip(service.hapus_pdf(id_produk_hukum, _uid())), "PDF berhasil dihapus")
