/* =====================================================================
   Martaş Otomotiv – Depo İçi Dinamik Min-Max İkmal KDS
   Performans testi (IKM-FOG-1.1): EXPLAIN ANALYZE ile indeks doğrulaması
   Beklenen: indeksli planda "Index Only Scan using ix_satis_tarih";
             indeks kaldırılınca "Seq Scan on satis" (tüm tablo okunur).
   VTYS A Grubu – Grup 9          Platform: PostgreSQL 15+
   ---------------------------------------------------------------------
   UYARI: Yalnızca AYRI bir test veritabanında çalıştırın; tabloları büyük
   sentetik veriyle doldurur ve test süresince indeksi kaldırıp geri kurar.
     createdb martas_perf
     psql -d martas_perf -f grp_A_9_PostgreSQL_Tasarim.sql
     psql -d martas_perf -f grp_A_9_PostgreSQL_Roller.sql
     psql -d martas_perf -f Ikmalonerisiekle.sql
     psql -d martas_perf -f kullanici_ekle.sql
     psql -d martas_perf -P pager=off -f grp_A_9_PostgreSQL_Performans.sql
   ===================================================================== */
\timing on
\set ON_ERROR_STOP on

-- 1) Sentetik veri: 5.000 ürün, 365 gün, ürün-günlerin ~%55'inde satış (~1 milyon satır)
INSERT INTO Urun (UrunKodu, UrunAdi)
SELECT 'P-' || lpad(g::TEXT, 5, '0'), 'Test ürünü ' || g
FROM generate_series(1, 5000) g;

INSERT INTO Stok (DepoID, UrunID, MezaninStok, B2BStok)
SELECT 1, UrunID, (random() * 60)::INT, (random() * 200)::INT FROM Urun;

INSERT INTO Satis (DepoID, UrunID, SatisTarihi, Miktar)
SELECT 1, u.UrunID, CURRENT_DATE - d, 1 + (random() * 9)::INT
FROM Urun u CROSS JOIN generate_series(1, 365) d
WHERE random() < 0.55;

ANALYZE;
SELECT COUNT(*) AS satis_satiri FROM Satis;

-- 2) İNDEKSLİ: tek ürünün stok durumu (ekrandaki arama / ürün detayı)
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM vw_StokDurumu WHERE UrunKodu = 'P-02500';

-- 3) İNDEKSLİ: tüm ürünlerin stok durumu (Stok Durumu ekranı)
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM vw_StokDurumu;

-- 4) İNDEKSLİ: öneri üretimi (sp_IkmalOnerisiUret, set-based)
BEGIN;
CALL sp_IkmalOnerisiUret();
SELECT COUNT(*) AS uretilen_oneri FROM IkmalEmri;
ROLLBACK;

-- 5) KARŞILAŞTIRMA: dönem indeksi geçici olarak kaldırılır
BEGIN;
DROP INDEX ix_satis_tarih;

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM vw_StokDurumu WHERE UrunKodu = 'P-02500';

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM vw_StokDurumu;

CALL sp_IkmalOnerisiUret();
ROLLBACK;   -- indeks ve veriler eski haline döner

-- 6) İndeksin geri geldiği doğrulanır
SELECT indexname FROM pg_indexes WHERE tablename = 'satis';
