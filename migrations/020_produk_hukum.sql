-- =====================================================================
-- 020: Buku register produk hukum desa
--   A.1 Buku Peraturan di Desa (PERDES, PERKADES, PERMAKADES) & A.2 Buku Keputusan Kepala Desa (KEPUTUSAN).
--   Hanya register nomor + PDF opsional; isi dokumen disusun di luar sistem (Word).
--   Nomor urut per jenis per tahun; nomor batal hangus (baris tidak dihapus).
--   Permission memakai surat.view / surat.terbitkan / surat.cancel yang sudah ada. Aman dijalankan ulang.
-- =====================================================================
BEGIN;

CREATE TABLE IF NOT EXISTS produk_hukum (
    id_produk_hukum     INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    jenis               VARCHAR(20)  NOT NULL CHECK (jenis IN ('KEPUTUSAN', 'PERDES', 'PERKADES', 'PERMAKADES')),
    nomor               INTEGER      NOT NULL CHECK (nomor > 0),
    tanggal_ditetapkan  DATE         NOT NULL,
    tahun               INTEGER      NOT NULL GENERATED ALWAYS AS (EXTRACT(YEAR FROM tanggal_ditetapkan)::int) STORED,
    tentang             TEXT         NOT NULL,
    uraian              TEXT,
    tanggal_kesepakatan DATE,                      -- hanya PERDES (kesepakatan dengan BPD)
    nomor_dilaporkan    VARCHAR(50),
    tanggal_dilaporkan  DATE,
    nomor_lembaran      VARCHAR(50),               -- Lembaran Desa: hanya PERDES
    tanggal_lembaran    DATE,
    nomor_berita        VARCHAR(50),               -- Berita Desa: hanya PERKADES & PERMAKADES
    tanggal_berita      DATE,
    keterangan          TEXT,
    pdf_path            VARCHAR(255),
    status              VARCHAR(10)  NOT NULL DEFAULT 'aktif' CHECK (status IN ('aktif', 'batal')),
    alasan_batal        TEXT,

    created_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
    created_by          INTEGER      REFERENCES users (id_user),
    updated_at          TIMESTAMPTZ,
    updated_by          INTEGER      REFERENCES users (id_user),

    -- termasuk yang batal: nomor hangus tidak dipakai ulang
    CONSTRAINT uq_produk_hukum_nomor UNIQUE (jenis, tahun, nomor),
    CONSTRAINT ck_produk_hukum_batal_beralasan CHECK (status <> 'batal' OR alasan_batal IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS ix_produk_hukum_tahun ON produk_hukum (tahun);

COMMIT;
