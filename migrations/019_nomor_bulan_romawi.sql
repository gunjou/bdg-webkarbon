-- =====================================================================
-- 019: Sisipkan {bulan} (romawi) sebelum {tahun} pada format nomor surat
--   yang sudah tersimpan. Counter tidak berubah (tetap per tahun).
--   Tanpa baris tersimpan -> default kode sudah memuat {bulan}. Aman dijalankan ulang.
-- =====================================================================
BEGIN;

UPDATE settings
   SET value = to_jsonb(replace(value #>> '{}', '{tahun}', '{bulan}/{tahun}')), updated_at = now()
 WHERE key = 'surat.format_nomor'
   AND value #>> '{}' LIKE '%{tahun}%'
   AND value #>> '{}' NOT LIKE '%{bulan}%';

COMMIT;
