"""Register produk hukum. DB & storage di-mock."""
import unittest
from datetime import date
from unittest.mock import patch

from sqlalchemy.exc import IntegrityError

from api.modules.produk_hukum import service
from api.shared.exceptions import ValidationError

A = {"jenis": "KEPUTUSAN", "nomor": 1, "tanggal_ditetapkan": "2022-01-03", "tentang": "Penunjukan PKPKD dan PPKD"}
AKTIF = {"id_produk_hukum": 1, "status": "aktif", "pdf_path": "produk-hukum/lama.pdf"}


class CleanTest(unittest.TestCase):
    def test_kosong_jadi_null(self):
        out = service._clean({**A, "nomor": "7", "uraian": " ", "tanggal_dilaporkan": ""})
        self.assertEqual((out["nomor"], out["uraian"], out["tanggal_dilaporkan"]), (7, None, None))

    def test_ditolak(self):
        for ubah in ({"jenis": "X"}, {"nomor": 0}, {"nomor": None}, {"nomor": "1a"}, {"tentang": " "},
                     {"tanggal_ditetapkan": "03-01-2022"}, {"tanggal_ditetapkan": "2202-01-03"},
                     {"nomor_lembaran": "1"}, {"jenis": "PERDES", "nomor_berita": "1"},
                     {"jenis": "PERKADES", "tanggal_kesepakatan": "2022-01-01"}, {"nomor_dilaporkan": "x" * 51}):
            with self.subTest(ubah), self.assertRaises(ValidationError):
                service._clean({**A, **ubah})

    def test_perdes_lengkap(self):
        out = service._clean({**A, "jenis": "PERDES", "nomor_lembaran": "2", "tanggal_kesepakatan": "2022-01-01"})
        self.assertEqual(out["nomor_lembaran"], "2")


class NomorTest(unittest.TestCase):
    def test_nomor_bentrok_jadi_422(self):
        galat = IntegrityError("", {}, Exception('violates "uq_produk_hukum_nomor"'))
        with patch.object(service.query, "insert", side_effect=galat), self.assertRaises(ValidationError) as c:
            service.create(A, 1)
        self.assertIn("Nomor 1 tahun 2022", c.exception.message)

    def test_batal_tidak_bisa_diubah(self):
        with patch.object(service.query, "get_by_id", return_value={**AKTIF, "status": "batal"}):
            for aksi in (lambda: service.update(1, A, 1), lambda: service.batalkan(1, "x", 1),
                         lambda: service.simpan_pdf(1, b"%PDF-", 1), lambda: service.hapus_pdf(1, 1)):
                with self.assertRaises(ValidationError):
                    aksi()


@patch.object(service.query, "nomor_terpakai", return_value={("KEPUTUSAN", 2022, 5)})
@patch.object(service.query, "insert_many")
class BulkTest(unittest.TestCase):
    def test_simpan_dan_dry_run(self, ins, _):
        rows = [A, {**A, "jenis": "PERDES"}, {**A, "tanggal_ditetapkan": "2023-01-03"}]  # nomor sama, jenis/tahun beda
        self.assertFalse(service.bulk(rows, True, 1)["saved"])
        ins.assert_not_called()
        self.assertTrue(service.bulk(rows, False, 1)["saved"])
        self.assertEqual(len(ins.call_args[0][0]), 3)

    def test_satu_salah_batal_semua(self, ins, _):
        r = service.bulk([A, {**A, "nomor": 5}, A, None], False, 1)
        self.assertEqual([e["baris"] for e in r["errors"]], [2, 3, 4])
        ins.assert_not_called()


@patch.object(service, "delete_file")
@patch.object(service, "save_file", return_value="produk-hukum/baru.pdf")
@patch.object(service.query, "get_by_id", return_value=AKTIF)
class PdfTest(unittest.TestCase):
    def test_ganti_menghapus_file_lama(self, _, save, hapus):
        with patch.object(service.query, "set_pdf", return_value={"pdf_path": AKTIF["pdf_path"]}):
            service.simpan_pdf(1, b"%PDF-1.7", 1)
        hapus.assert_called_once_with(AKTIF["pdf_path"])

    def test_gagal_simpan_menghapus_file_baru(self, _, save, hapus):
        with patch.object(service.query, "set_pdf", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            service.simpan_pdf(1, b"%PDF-1.7", 1)
        hapus.assert_called_once_with("produk-hukum/baru.pdf")

    def test_tipe_dan_ukuran(self, _, save, hapus):
        for isi in (b"", b"\xff\xd8\xff", b"%PDF-" + b"0" * service.MAX_PDF):
            with self.assertRaises(ValidationError):
                service.simpan_pdf(1, isi, 1)
        save.assert_not_called()


class CetakTest(unittest.TestCase):
    ROW = {"jenis": "PERDES", "nomor": 1, "tentang": "<b>APBDes</b>", "uraian": None, "keterangan": None, "status": "batal",
           "alasan_batal": "Salah", "tanggal_ditetapkan": date(2026, 1, 15), "tanggal_kesepakatan": None, "nomor_dilaporkan": None,
           "tanggal_dilaporkan": None, "nomor_lembaran": "1", "tanggal_lembaran": date(2026, 1, 16), "nomor_berita": None,
           "tanggal_berita": None}

    def html(self, buku, pegawai):
        with patch.object(service.query, "get_buku", return_value=[self.ROW]), \
                patch.object(service.settings_service.query, "get_values", return_value={}), \
                patch.object(service.surat_service.query, "get_penandatangan", return_value=pegawai), \
                patch.object(service, "to_pdf", side_effect=lambda h: h):
            return service.cetak(buku, 2026)

    def test_nama_pejabat_dan_isi_di_escape(self):
        html, nama = self.html("peraturan", [{"jabatan": "Kepala Desa", "full_name": "KADES A"}, {"jabatan": "Sekretaris Desa ", "full_name": "SEKDES B"}])
        for teks in ("KADES A", "SEKDES B", "&lt;b&gt;APBDes", "DIBATALKAN – Salah", "No. 1 Tanggal 16 Januari 2026",
                     "<title>Buku Peraturan di Desa Karang Bongkot Tahun 2026</title>"):
            self.assertIn(teks, html)
        self.assertEqual(nama, "Buku Peraturan di Desa Tahun 2026.pdf")

    def test_pejabat_belum_ada_tetap_bisa_dicetak(self):
        self.assertEqual(self.html("keputusan", [])[0].count("______________________________</td>"), 2)


if __name__ == "__main__":
    unittest.main()
