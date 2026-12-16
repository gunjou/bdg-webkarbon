# api/modules/produk_hukum/service.py
"""Buku register produk hukum desa: A.2 Keputusan Kepala Desa & A.1 Peraturan di Desa.
- Hanya mencatat nomor + PDF opsional (ekspor Word, maks 2 MB); isi dokumen disusun di luar sistem.
- Nomor unik per jenis per tahun; tahun = tahun tanggal_ditetapkan. Boleh diisi manual (data lama / impor).
- Batal = nomor hangus: baris tetap ada, tidak bisa diubah lagi.
- Kesepakatan & Lembaran Desa hanya PERDES; Berita Desa hanya PERKADES/PERMAKADES."""
import os
import re
from datetime import date

from sqlalchemy.exc import IntegrityError

from api.core.storage import delete_file, full_path, save_file
from api.modules.jenis_surat.render import to_pdf
from api.modules.settings import service as settings_service
from api.modules.surat import service as surat_service
from api.shared.exceptions import NotFoundError, ValidationError
from api.utils.datetime import get_wita
from . import query
from .cetak import JUDUL, render_buku

BUKU = {"keputusan": ("KEPUTUSAN",), "peraturan": ("PERDES", "PERKADES", "PERMAKADES")}
JENIS = {j for jenis in BUKU.values() for j in jenis}
KHUSUS = {"tanggal_kesepakatan": ("PERDES",), "nomor_lembaran": ("PERDES",), "tanggal_lembaran": ("PERDES",),
          "nomor_berita": ("PERKADES", "PERMAKADES"), "tanggal_berita": ("PERKADES", "PERMAKADES")}
MAX_PDF = 2 * 1024 * 1024
MAX_BULK = 1000


def _tahun(tahun):
    tahun = tahun or get_wita().year
    if not 1945 <= tahun <= 2100:
        raise ValidationError("Tahun tidak valid", {"tahun": "1945-2100"})
    return tahun


def _clean(data):
    out = {c: str(data.get(c) if data.get(c) is not None else "").strip() or None for c in query.COLUMNS}
    out["jenis"] = (out["jenis"] or "").upper()
    if out["jenis"] not in JENIS:
        raise ValidationError("Jenis tidak valid", {"jenis": " / ".join(sorted(JENIS))})
    if not re.fullmatch(r"[0-9]{1,5}", out["nomor"] or "") or int(out["nomor"]) < 1:
        raise ValidationError("Nomor harus angka mulai dari 1", {"nomor": "Angka 1-99999"})
    out["nomor"] = int(out["nomor"])
    for k in ("tanggal_ditetapkan", "tentang"):
        if not out[k]:
            raise ValidationError("Tanggal ditetapkan dan tentang wajib diisi", {k: "required"})
    for k, v in out.items():
        if k.startswith("tanggal_") and v:
            try:
                out[k] = date.fromisoformat(v)
            except ValueError:
                raise ValidationError("Tanggal tidak valid", {k: "Format YYYY-MM-DD"})
            if not 1945 <= out[k].year <= get_wita().year + 1:
                raise ValidationError("Tahun pada tanggal tidak wajar", {k: "Periksa tahunnya"})
        elif k != "nomor" and v and len(v) > (maks := 50 if k.startswith("nomor_") else 1000):
            raise ValidationError("Isian terlalu panjang", {k: f"Maks {maks} karakter"})
    salah = {k: f"Hanya untuk {'/'.join(j)}" for k, j in KHUSUS.items() if out[k] and out["jenis"] not in j}
    if salah:
        raise ValidationError("Ada isian yang tidak berlaku untuk jenis ini", salah)
    return out


def _nomor_dipakai(nomor, tahun):
    return ValidationError(f"Nomor {nomor} tahun {tahun} sudah dipakai", {"nomor": "Sudah dipakai"})


def _simpan(fn, data):
    """Keunikan nomor dijaga constraint DB (aman bila dua orang menyimpan bersamaan)."""
    try:
        return fn()
    except IntegrityError as e:
        if "uq_produk_hukum_nomor" not in str(e.orig):
            raise
        raise _nomor_dipakai(data["nomor"], data["tanggal_ditetapkan"].year)


def buku(nama, tahun=None):
    return query.get_buku(BUKU[nama], _tahun(tahun))


def cetak(nama, tahun=None):
    """(PDF buku setahun, nama file). Nama Kades & Sekdes dari data pegawai (sumber yang sama dengan penandatangan surat)."""
    tahun = _tahun(tahun)
    cfg = settings_service.get_all()
    pejabat = {}
    for p in surat_service.list_penandatangan():
        pejabat.setdefault(p["jabatan"].strip().lower(), p["full_name"])
    html = render_buku(buku=nama, tahun=tahun, rows=query.get_buku(BUKU[nama], tahun), settings=cfg,
                       kades=pejabat.get("kepala desa"), sekdes=pejabat.get("sekretaris desa"), waktu=get_wita())
    return to_pdf(html), f"{JUDUL[nama][1]} Tahun {tahun}.pdf"


def nomor_berikutnya(jenis, tahun=None):
    tahun = _tahun(tahun)
    return {"jenis": jenis, "tahun": tahun, "nomor": query.max_nomor(jenis, tahun) + 1}


def get(id_produk_hukum):
    row = query.get_by_id(id_produk_hukum)
    if not row:
        raise NotFoundError("Data register tidak ditemukan")
    return row


def _aktif(id_produk_hukum):
    row = get(id_produk_hukum)
    if row["status"] != "aktif":
        raise ValidationError("Nomor sudah dibatalkan, tidak bisa diubah")
    return row


def create(data, id_user):
    out = _clean(data)
    return get(_simpan(lambda: query.insert(out, id_user), out))


def update(id_produk_hukum, data, id_user):
    _aktif(id_produk_hukum)
    out = _clean(data)
    if not _simpan(lambda: query.update(id_produk_hukum, out, id_user), out):
        raise ValidationError("Nomor sudah dibatalkan, tidak bisa diubah")
    return get(id_produk_hukum)


def batalkan(id_produk_hukum, alasan, id_user):
    alasan = (alasan or "").strip()
    if not alasan:
        raise ValidationError("Alasan pembatalan wajib diisi", {"alasan": "required"})
    _aktif(id_produk_hukum)
    if not query.set_batal(id_produk_hukum, alasan, id_user):
        raise ValidationError("Nomor sudah dibatalkan")
    return get(id_produk_hukum)


def bulk(rows, dry_run, id_user):
    """Semua divalidasi dulu; tersimpan hanya jika tidak ada error dan bukan dry_run."""
    if not isinstance(rows, list) or not rows:
        raise ValidationError("Data kosong", {"rows": "Minimal 1 baris"})
    if len(rows) > MAX_BULK:
        raise ValidationError(f"Maksimal {MAX_BULK} baris per impor", {"rows": f"Maks {MAX_BULK}"})
    clean, errors = [], []
    for i, data in enumerate(rows, 1):
        try:
            clean.append((i, _clean(data if isinstance(data, dict) else {})))
        except ValidationError as e:
            errors.append({"baris": i, "message": e.message, "errors": e.errors})
    terpakai = query.nomor_terpakai({d["tanggal_ditetapkan"].year for _, d in clean})
    di_file, valid = {}, []
    for i, d in clean:
        kunci = (d["jenis"], d["tanggal_ditetapkan"].year, d["nomor"])
        if kunci in terpakai:
            e = _nomor_dipakai(d["nomor"], kunci[1])
            errors.append({"baris": i, "message": e.message, "errors": e.errors})
        elif kunci in di_file:
            errors.append({"baris": i, "message": f"Nomor {d['nomor']} tahun {kunci[1]} sama dengan baris {di_file[kunci]}",
                           "errors": {"nomor": "Ganda di file"}})
        else:
            di_file[kunci] = i
            valid.append(d)
    simpan = not errors and not dry_run
    if simpan:
        try:
            query.insert_many(valid, id_user)
        except IntegrityError as e:
            if "uq_produk_hukum_nomor" not in str(e.orig):
                raise
            raise ValidationError("Ada nomor yang baru saja dipakai pengguna lain, ulangi impor")
    return {"total": len(rows), "valid": len(valid), "errors": sorted(errors, key=lambda e: e["baris"]), "saved": simpan}


# ---------------------------------------------------------------- PDF

def simpan_pdf(id_produk_hukum, file_bytes, id_user):
    _aktif(id_produk_hukum)
    if len(file_bytes) > MAX_PDF:
        raise ValidationError("Ukuran PDF maksimal 2 MB", {"file": "Maks 2 MB"})
    if not file_bytes.startswith(b"%PDF-"):
        raise ValidationError("File harus PDF", {"file": "Tipe tidak didukung"})
    path = save_file(file_bytes, "produk-hukum", "pdf")
    try:
        lama = query.set_pdf(id_produk_hukum, path, id_user)
    except Exception:
        delete_file(path)
        raise
    if not lama:
        delete_file(path)
        raise ValidationError("Nomor sudah dibatalkan, tidak bisa diubah")
    delete_file(lama["pdf_path"])
    return get(id_produk_hukum)


def hapus_pdf(id_produk_hukum, id_user):
    _aktif(id_produk_hukum)
    lama = query.set_pdf(id_produk_hukum, None, id_user)
    if not lama:
        raise ValidationError("Nomor sudah dibatalkan, tidak bisa diubah")
    delete_file(lama["pdf_path"])
    return get(id_produk_hukum)


def get_pdf_file(id_produk_hukum):
    row = get(id_produk_hukum)
    full = row["pdf_path"] and full_path(row["pdf_path"])
    if not full or not os.path.exists(full):
        raise NotFoundError("PDF belum diunggah")
    return full, f"{row['jenis'].lower()}-{row['nomor']}-{row['tahun']}.pdf"
