-- =====================================================================
-- 021: surat.mengetahui : pihak "Mengetahui" di kiri tanda tangan Kepala Desa (opsional, diketik manual).
--   NULL = surat tanpa Mengetahui (termasuk semua surat lama).
--   Bentuk: {"jabatan": "...", "nama": "...", "nip": "..."}; nilai kosong = "" (jabatan & nama dicetak
--   sebagai titik-titik / garis untuk ditulis tangan, NIP tidak dicetak).
-- Aman dijalankan ulang.
-- =====================================================================
BEGIN;

ALTER TABLE surat ADD COLUMN IF NOT EXISTS mengetahui JSONB
    CHECK (mengetahui IS NULL OR jsonb_typeof(mengetahui) = 'object');

COMMIT;
