# api/modules/produk_hukum/cetak.py
"""HTML cetak buku A.1/A.2 (fungsi murni). Header/footer = running element supaya teksnya tetap di-escape Jinja."""
from jinja2 import Environment
from markupsafe import Markup

from api.modules.jenis_surat.render import FONT_FACE
from api.utils.template import tgl_indo

KERTAS = {"F4": "330mm 215mm", "A4": "297mm 210mm"}  # mendatar
JUDUL = {"keputusan": ("A.2", "Buku Keputusan Kepala Desa"), "peraturan": ("A.1", "Buku Peraturan di Desa")}
NAMA_JENIS = {"PERDES": "Peraturan Desa", "PERKADES": "Peraturan Kepala Desa", "PERMAKADES": "Peraturan Bersama Kepala Desa"}


def _no_tgl(r, nomor, tanggal):
    return " ".join(x for x in (f"No. {r[nomor]}" if r[nomor] else "", f"Tanggal {tgl_indo(r[tanggal])}" if r[tanggal] else "") if x)


def _ket(r):
    batal = f"DIBATALKAN – {r['alasan_batal']}" if r["status"] == "batal" else ""
    return "; ".join(x for x in (batal, r["keterangan"]) if x)


# (judul kolom, lebar %, isi); sama dengan KOLOM_BUKU di admin-webkarbon/src/services/register.js
KOLOM = {
    "keputusan": [
        ("Nomor dan Tanggal Keputusan Kepala Desa", 19, lambda r: _no_tgl(r, "nomor", "tanggal_ditetapkan")),
        ("Tentang", 30, lambda r: r["tentang"]),
        ("Uraian Singkat", 20, lambda r: r["uraian"]),
        ("Nomor dan Tanggal Dilaporkan", 14, lambda r: _no_tgl(r, "nomor_dilaporkan", "tanggal_dilaporkan")),
        ("Ket.", 12, _ket),
    ],
    "peraturan": [
        ("Jenis Peraturan di Desa", 9, lambda r: NAMA_JENIS[r["jenis"]]),
        ("Nomor dan Tanggal Ditetapkan", 10, lambda r: _no_tgl(r, "nomor", "tanggal_ditetapkan")),
        ("Tentang", 19, lambda r: r["tentang"]),
        ("Uraian Singkat", 11, lambda r: r["uraian"]),
        ("Tanggal Kesepakatan Peraturan Desa", 9, lambda r: tgl_indo(r["tanggal_kesepakatan"])),
        ("Nomor dan Tanggal Dilaporkan", 9, lambda r: _no_tgl(r, "nomor_dilaporkan", "tanggal_dilaporkan")),
        ("Nomor dan Tanggal Diundangkan dalam Lembaran Desa", 10, lambda r: _no_tgl(r, "nomor_lembaran", "tanggal_lembaran")),
        ("Nomor dan Tanggal Diundangkan dalam Berita Desa", 10, lambda r: _no_tgl(r, "nomor_berita", "tanggal_berita")),
        ("Ket.", 8, _ket),
    ],
}

TEMPLATE = Environment(autoescape=True).from_string("""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<title>{{ nama }} {{ desa }} Tahun {{ tahun }}</title>
<meta name="author" content="Pemerintah Desa {{ desa }}">
<meta name="description" content="{{ kode }} {{ nama }}, {{ wilayah }}, Tahun {{ tahun }}">
<meta name="keywords" content="{{ nama }}, administrasi umum desa, {{ desa }}, {{ tahun }}">
<meta name="dcterms.created" content="{{ waktu.isoformat(timespec='seconds') }}">
<style>
{{ font_face }}
@page {
  size: {{ kertas }}; margin: 22mm 12mm 18mm;
  @top-left { content: element(kiri); vertical-align: bottom; padding-bottom: 1.5mm; margin-bottom: 4mm; border-bottom: .6pt solid #000; width: 60%; }
  @top-right { content: element(kanan); vertical-align: bottom; padding-bottom: 1.5mm; margin-bottom: 4mm; border-bottom: .6pt solid #000; width: 40%; }
  @bottom-left { content: element(bawah); vertical-align: top; padding-top: 1.5mm; margin-top: 4mm; border-top: .6pt solid #000; width: 75%; }
  @bottom-right { content: "Halaman " counter(page) " dari " counter(pages); font: 8.5pt "Surat Serif", serif; text-align: right;
    vertical-align: top; padding-top: 1.5mm; margin-top: 4mm; border-top: .6pt solid #000; width: 25%; }
}
body { font: 10pt/1.3 "Surat Serif", serif; color: #000; }
.lari { font-size: 8.5pt; }
#kiri { position: running(kiri); } #kanan { position: running(kanan); text-align: right; } #bawah { position: running(bawah); }
h1 { font-size: 12pt; margin: 0; text-transform: uppercase; } h1 + p { margin: 0 0 3mm; }
.buku { width: 100%; border-collapse: collapse; table-layout: fixed; }
.buku th, .buku td { border: .6pt solid #000; padding: 1mm 1.5mm; vertical-align: top; overflow-wrap: break-word; }
.buku th { vertical-align: middle; text-align: center; } .buku .judul th { text-transform: uppercase; font-size: {{ 9 if kolom|length < 7 else 8 }}pt; padding: 1mm .5mm; overflow-wrap: normal; }
.buku .angka th { font-weight: normal; } .buku tr { break-inside: avoid; } .urut { text-align: center; }
.ttd { width: 100%; margin-top: 8mm; break-inside: avoid; } .ttd td { width: 50%; vertical-align: top; }
.ruang { height: 20mm; } .nama { font-weight: bold; text-decoration: underline; }
</style></head><body>
<div class="lari" id="kiri">Pemerintah {{ wilayah }}</div>
<div class="lari" id="kanan">{{ kode }} {{ nama }} Tahun {{ tahun }}</div>
<div class="lari" id="bawah">Dicetak dari Sistem Administrasi Desa {{ desa }} pada {{ tgl(waktu.date()) }} pukul {{ waktu.strftime("%H.%M") }} WITA</div>
<h1>{{ kode }} {{ nama }}</h1><p>Tahun {{ tahun }}</p>
<table class="buku"><colgroup><col style="width: 5%">{% for _, lebar, _ in kolom %}<col style="width: {{ lebar }}%">{% endfor %}</colgroup>
<thead><tr class="judul"><th>Nomor Urut</th>{% for judul, _, _ in kolom %}<th>{{ judul }}</th>{% endfor %}</tr>
<tr class="angka">{% for i in range(1, kolom|length + 2) %}<th>{{ i }}</th>{% endfor %}</tr></thead>
<tbody>{% for r in rows %}<tr><td class="urut">{{ loop.index }}</td>{% for _, _, isi in kolom %}<td>{{ isi(r) or "" }}</td>{% endfor %}</tr>{% endfor %}</tbody></table>
<table class="ttd"><tr><td>Mengetahui :<br>Kepala Desa {{ desa }}</td><td>{{ desa }}, ____ / ____________________ / 20____<br>Sekretaris Desa</td></tr>
<tr><td class="ruang"></td><td></td></tr>
<tr>{% for n in (kades, sekdes) %}<td>{% if n %}<span class="nama">{{ n }}</span>{% else %}______________________________{% endif %}</td>{% endfor %}</tr></table>
</body></html>""")


def render_buku(*, buku, tahun, rows, settings, kades, sekdes, waktu):
    kode, nama = JUDUL[buku]
    desa = settings["desa.nama"]
    return TEMPLATE.render(
        font_face=Markup(FONT_FACE), kertas=KERTAS.get(settings["surat.ukuran_kertas"], KERTAS["F4"]), kode=kode, nama=nama, desa=desa, tahun=tahun, rows=rows, kolom=KOLOM[buku],
        wilayah=f"Desa {desa}, Kecamatan {settings['desa.kecamatan']}, Kabupaten {settings['desa.kabupaten']}",
        kades=kades, sekdes=sekdes, waktu=waktu, tgl=tgl_indo)
