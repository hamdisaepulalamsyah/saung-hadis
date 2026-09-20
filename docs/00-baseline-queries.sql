-- ══════════════════════════════════════════════════════════
-- FASE 0 — QUERY BASELINE SAUNG HADIS
-- Jalankan terhadap saung_master.db, catat hasilnya ke
-- docs/00-baseline.md (format sudah disiapkan di bawah).
--
-- Cara jalankan (pilih salah satu):
--   sqlite3 saung_master.db < 00-baseline-queries.sql
--   atau paste satu-satu ke sqlite3 CLI / DB Browser for SQLite
-- ══════════════════════════════════════════════════════════

.headers on
.mode column

-- 1. Total hadis per kitab
SELECT b.name_id AS kitab, COUNT(h.id) AS total_hadis
FROM books b LEFT JOIN hadiths h ON h.book_id = b.id
GROUP BY b.id ORDER BY b.sort_order;

-- 2. Berapa % hadis punya sanad terparsing (sanad_nodes ada)
SELECT
  COUNT(DISTINCT h.id) AS total_hadis,
  COUNT(DISTINCT sc.hadith_id) AS punya_sanad_chain,
  ROUND(100.0 * COUNT(DISTINCT sc.hadith_id) / COUNT(DISTINCT h.id), 1) AS persen
FROM hadiths h
LEFT JOIN sanad_chains sc ON sc.hadith_id = h.id;

-- 3. Berapa % simpul sanad yang sudah resolved ke rawi_id
SELECT
  COUNT(*) AS total_simpul,
  SUM(resolved) AS sudah_resolved,
  ROUND(100.0 * SUM(resolved) / COUNT(*), 1) AS persen
FROM sanad_nodes;

-- 4. Berapa % hadis punya derajat DENGAN penilai (graded_by terisi)
SELECT
  COUNT(DISTINCT h.id) AS total_hadis,
  COUNT(DISTINCT CASE WHEN g.graded_by IS NOT NULL AND g.graded_by != ''
                  THEN h.id END) AS punya_derajat_bersumber,
  ROUND(100.0 * COUNT(DISTINCT CASE WHEN g.graded_by IS NOT NULL
        AND g.graded_by != '' THEN h.id END) / COUNT(DISTINCT h.id), 1) AS persen
FROM hadiths h
LEFT JOIN gradings g ON g.hadith_id = h.id;

-- 5. Berapa % hadis punya terjemahan Indonesia
SELECT
  COUNT(DISTINCT h.id) AS total_hadis,
  COUNT(DISTINCT t.hadith_id) AS punya_terjemah,
  ROUND(100.0 * COUNT(DISTINCT t.hadith_id) / COUNT(DISTINCT h.id), 1) AS persen
FROM hadiths h
LEFT JOIN translations t ON t.hadith_id = h.id AND t.lang = 'id';

-- 6. Berapa perawi yang sudah punya data jarh wa ta'dil
SELECT
  COUNT(*) AS total_perawi,
  COUNT(DISTINCT rc.rawi_id) AS punya_penilaian,
  ROUND(100.0 * COUNT(DISTINCT rc.rawi_id) / COUNT(*), 1) AS persen
FROM rawi r
LEFT JOIN rawi_critique rc ON rc.rawi_id = r.id;

-- 7. Berapa hadis yang punya relasi takhrij (mutaba'at/syawahid)
SELECT
  COUNT(DISTINCT h.id) AS total_hadis,
  COUNT(DISTINCT ct.hadith_id) AS punya_takhrij,
  ROUND(100.0 * COUNT(DISTINCT ct.hadith_id) / COUNT(DISTINCT h.id), 1) AS persen
FROM hadiths h
LEFT JOIN cross_takhrij ct ON ct.hadith_id = h.id;

-- 8. Berapa baris di antrian quarantine (harus 0 sebelum Fase 1 selesai)
SELECT status, COUNT(*) AS jumlah
FROM quarantine
GROUP BY status;

-- 9. Berapa hadis yang TIDAK punya source_id (harus 0)
SELECT COUNT(*) AS hadis_tanpa_sumber
FROM hadiths
WHERE source_id IS NULL;

-- 10. Ukuran database & jumlah baris per tabel utama
SELECT 'hadiths' AS tabel, COUNT(*) AS jumlah FROM hadiths
UNION ALL SELECT 'rawi', COUNT(*) FROM rawi
UNION ALL SELECT 'sanad_nodes', COUNT(*) FROM sanad_nodes
UNION ALL SELECT 'gradings', COUNT(*) FROM gradings
UNION ALL SELECT 'cross_takhrij', COUNT(*) FROM cross_takhrij
UNION ALL SELECT 'translations', COUNT(*) FROM translations
UNION ALL SELECT 'fawaid', COUNT(*) FROM fawaid;

-- ══════════════════════════════════════════════════════════
-- CATATAN: bila skema database Anda saat ini BELUM sepersis
-- skema di docs/00-master-spec.md §5.2 (kemungkinan besar
-- belum, karena skema itu adalah target Fase 1-2), beberapa
-- query di atas akan error "no such table". Itu WAJAR dan
-- justru itu sendiri sudah menjadi baseline: catat tabel mana
-- yang belum ada / masih berbeda strukturnya.
-- ══════════════════════════════════════════════════════════
