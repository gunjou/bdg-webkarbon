-- =====================================================================
-- 024: ukuran kertas umum surat menjadi A4 (jenis surat dengan skema_form.kertas sendiri tidak terpengaruh).
--   Surat yang PDF-nya sudah ada dicatat memakai ukuran lama, agar petunjuk kertas & cetak ulangnya tetap cocok.
-- Aman dijalankan ulang.
-- =====================================================================
BEGIN;

UPDATE surat SET skema_form = skema_form || jsonb_build_object('kertas',
    COALESCE((SELECT value #>> '{}' FROM settings WHERE key = 'surat.ukuran_kertas'), 'F4'))
WHERE pdf_path IS NOT NULL AND skema_form->>'kertas' IS NULL;

INSERT INTO settings (key, value, description, created_at)
VALUES ('surat.ukuran_kertas', '"A4"', 'Ukuran kertas PDF surat', now())
ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = now();

COMMIT;
