/* =====================================================================
   Martaş Otomotiv – Depo İçi Dinamik Min-Max İkmal KDS
   Performans güncellemesi (mevcut, verisi yüklü veritabanı için)
   VTYS A Grubu – Grup 9          Platform: PostgreSQL 15+
   ---------------------------------------------------------------------
   Tasarim.sql'in yeni sürümüyle kurulan veritabanında bu dosyaya gerek yoktur.
   Veriyi silmez; tekrar çalıştırılabilir.
     psql -d martas_ikmal -f grp_A_9_PostgreSQL_Guncelleme.sql
   ===================================================================== */

CREATE INDEX IF NOT EXISTS ix_satis_tarih
    ON Satis (SatisTarihi)
    INCLUDE (DepoID, UrunID, Miktar);

CREATE OR REPLACE VIEW vw_GunlukSatisHizi AS
/* Dönem başlangıcı skaler alt sorguyla hesaplanır: planlayıcı bunu sabit
   parametre gibi kullanıp ix_satis_tarih üzerinde Index Only Scan yapar
   (EXPLAIN ANALYZE sonucu için bkz. grp_A_9_PostgreSQL_Performans.sql). */
WITH genel AS (
    SELECT DonemGunSayisi
    FROM Parametre
    WHERE UrunID IS NULL
),
donem AS (
    SELECT
        sa.DepoID,
        sa.UrunID,
        SUM(sa.Miktar) AS Toplam
    FROM Satis sa
    WHERE sa.SatisTarihi >= CURRENT_DATE
                            - (SELECT DonemGunSayisi FROM Parametre WHERE UrunID IS NULL)
      AND sa.SatisTarihi <  CURRENT_DATE
    GROUP BY sa.DepoID, sa.UrunID
)
SELECT
    s.DepoID,
    s.UrunID,
    g.DonemGunSayisi,

    COALESCE(d.Toplam, 0) AS DonemSatisToplami,

    CAST(
        COALESCE(d.Toplam, 0)::NUMERIC
        / g.DonemGunSayisi
        AS NUMERIC(10,2)
    ) AS GunlukSatisHizi

FROM Stok s

JOIN Urun u
    ON u.UrunID = s.UrunID
   AND u.Aktif

CROSS JOIN genel g

LEFT JOIN donem d
    ON d.DepoID = s.DepoID
   AND d.UrunID = s.UrunID;

ANALYZE Satis;
