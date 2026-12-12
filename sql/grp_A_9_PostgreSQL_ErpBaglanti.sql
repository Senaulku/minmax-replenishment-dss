/* =====================================================================
   Martaş Otomotiv – Depo İçi Dinamik Min-Max İkmal KDS
   ERP VERİTABANI BAĞLANTISI (postgres_fdw) ve sp_ErpSenkronize
   VTYS A Grubu – Grup 9          Platform: PostgreSQL 15+
   ---------------------------------------------------------------------
   Excel/CSV yüklemesine ek olarak, ürün / satış / stok verisini kaynak
   sistemin veritabanından DOĞRUDAN okur. Okunan satırlar Excel yolundaki
   gibi ImportBatch + Stg_* tablolarına yazılır ve aynı doğrulama yordamı
   (sp_ExcelVeriDogrula) ile ana tablolara aktarılır; bütün hata kuralları
   ve denetim kayıtları aynen geçerlidir.

   Ön koşul: ERP veritabanı (demo için erp/grp_A_9_ERP_Simulasyon.sql).
   Çalıştırma sırası: Tasarim -> Roller -> Ikmalonerisiekle -> Dogrulama
                      -> Analitik -> bu dosya   (postgres kullanıcısıyla)
     psql -U postgres -d martas_ikmal -f grp_A_9_PostgreSQL_ErpBaglanti.sql

   GERÇEK ERP'YE GEÇİŞ: Yalnızca 1. bölümdeki sunucu adresi, veritabanı adı
   ve okuma kullanıcısı değişir. ERP MS SQL Server ise postgres_fdw yerine
   tds_fdw, Oracle ise oracle_fdw kullanılır; 2. ve 3. bölüm aynı kalır.
   Tekrar çalıştırılabilir.
   ===================================================================== */

/* ---------------------------------------------------------------------
   1. Dış sunucu tanımı (Foreign Data Wrapper)
   --------------------------------------------------------------------- */
CREATE EXTENSION IF NOT EXISTS postgres_fdw;

DROP SCHEMA IF EXISTS erp CASCADE;
DROP SERVER IF EXISTS erp_sunucu CASCADE;

CREATE SERVER erp_sunucu
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host 'localhost', port '5432', dbname 'martas_erp');

-- Yordam sahibi (postgres) ERP'ye yalnızca okuma yetkili hesapla bağlanır
CREATE USER MAPPING FOR CURRENT_USER
    SERVER erp_sunucu
    OPTIONS (user 'erp_okuma', password 'ErpOkuma123');

CREATE SCHEMA erp;
REVOKE ALL ON SCHEMA erp FROM PUBLIC;   -- uygulama rolleri dış tablolara doğrudan erişemez

IMPORT FOREIGN SCHEMA entegrasyon
    LIMIT TO (v_urun, v_satis, v_depo_stok)
    FROM SERVER erp_sunucu INTO erp;


/* ---------------------------------------------------------------------
   2. sp_ErpSenkronize
   p_Urun  : ürün ana verisini ERP'den al        (KaynakSistem = ERP)
   p_Stok  : Mezanin/B2B bakiyelerini depo stok sisteminden al (DEPO_STOK)
             Not: Depo stok sistemindeki sayım esas alınır; bu sistemde yapılan
             transferlerin depo sistemine de işlenmiş olması gerekir.
   p_Satis : satışları ERP'den al                (KaynakSistem = ERP)
             Artımlı: yalnızca sistemdeki son satış gününden SONRAKİ ve
             bugünden ÖNCEKİ günler okunur (bugün tamamlanmadığı için alınmaz).
   p_BatchListesi (çıkış): oluşturulan ImportBatch numaraları
   Tek işlemdir: herhangi bir adımda hata olursa senkronun tamamı geri alınır.
   --------------------------------------------------------------------- */
DROP PROCEDURE IF EXISTS sp_ErpSenkronize(INT, BOOLEAN, BOOLEAN, BOOLEAN, INT[]);

CREATE PROCEDURE sp_ErpSenkronize(
    p_KullaniciID INT,
    p_Urun  BOOLEAN DEFAULT TRUE,
    p_Stok  BOOLEAN DEFAULT FALSE,
    p_Satis BOOLEAN DEFAULT TRUE,
    INOUT p_BatchListesi INT[] DEFAULT NULL
)
LANGUAGE plpgsql
SECURITY DEFINER SET search_path = public, pg_temp
AS $$
DECLARE
    v_depo    INT;
    v_erp     INT;
    v_depostk INT;
    v_batch   INT;
    v_adet    INT;
    v_son     DATE;
BEGIN
    p_BatchListesi := ARRAY[]::INT[];

    IF NOT EXISTS (SELECT 1 FROM Kullanici
                   WHERE KullaniciID = p_KullaniciID AND Aktif AND Rol = 'Yonetici') THEN
        RAISE EXCEPTION 'ERP senkronu yalnızca aktif bir Yönetici adına çalıştırılabilir.'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    SELECT DepoID INTO v_depo FROM Depo WHERE Aktif ORDER BY DepoID LIMIT 1;
    SELECT KaynakSistemID INTO v_erp     FROM KaynakSistem WHERE SistemKodu = 'ERP'       AND Aktif;
    SELECT KaynakSistemID INTO v_depostk FROM KaynakSistem WHERE SistemKodu = 'DEPO_STOK' AND Aktif;
    IF v_depo IS NULL OR v_erp IS NULL OR v_depostk IS NULL THEN
        RAISE EXCEPTION 'Depo veya kaynak sistem (ERP / DEPO_STOK) tanımı bulunamadı.';
    END IF;

    /* ---------- Ürün ---------- */
    IF p_Urun THEN
        SELECT COUNT(*) INTO v_adet FROM erp.v_urun;
        IF v_adet > 0 THEN
            INSERT INTO ImportBatch (KaynakSistemID, DepoID, VeriTuru, DosyaAdi, ToplamSatir, YukleyenID)
            VALUES (v_erp, v_depo, 'URUN', 'ERP veritabanı (otomatik senkron)', v_adet, p_KullaniciID)
            RETURNING BatchID INTO v_batch;

            INSERT INTO Stg_Urun (BatchID, SatirNo, UrunKodu, UrunAdi, Birim)
            SELECT v_batch, ROW_NUMBER() OVER (ORDER BY urun_kodu), urun_kodu, urun_adi, birim
            FROM erp.v_urun;

            CALL sp_ExcelVeriDogrula(v_batch);
            p_BatchListesi := p_BatchListesi || v_batch;
        END IF;
    END IF;

    /* ---------- Stok ---------- */
    IF p_Stok THEN
        SELECT COUNT(*) INTO v_adet FROM erp.v_depo_stok;
        IF v_adet > 0 THEN
            INSERT INTO ImportBatch (KaynakSistemID, DepoID, VeriTuru, DosyaAdi, ToplamSatir, YukleyenID)
            VALUES (v_depostk, v_depo, 'STOK', 'Depo stok sistemi (otomatik senkron)', v_adet, p_KullaniciID)
            RETURNING BatchID INTO v_batch;

            INSERT INTO Stg_Stok (BatchID, SatirNo, UrunKodu, MezaninStok, B2BStok)
            SELECT v_batch, ROW_NUMBER() OVER (ORDER BY urun_kodu), urun_kodu,
                   mezanin_stok::TEXT, b2b_stok::TEXT
            FROM erp.v_depo_stok;

            CALL sp_ExcelVeriDogrula(v_batch);
            p_BatchListesi := p_BatchListesi || v_batch;
        END IF;
    END IF;

    /* ---------- Satış (artımlı) ---------- */
    IF p_Satis THEN
        SELECT MAX(SatisTarihi) INTO v_son FROM Satis WHERE DepoID = v_depo;

        CREATE TEMP TABLE tmp_erp_satis ON COMMIT DROP AS
        SELECT belge_no, satis_tarihi, urun_kodu, miktar
        FROM erp.v_satis
        WHERE satis_tarihi > COALESCE(v_son, DATE '1900-01-01')   -- WHERE koşulu ERP sunucusunda çalışır
          AND satis_tarihi < CURRENT_DATE;

        SELECT COUNT(*) INTO v_adet FROM tmp_erp_satis;
        IF v_adet > 0 THEN
            INSERT INTO ImportBatch (KaynakSistemID, DepoID, VeriTuru, DosyaAdi, ToplamSatir, YukleyenID)
            VALUES (v_erp, v_depo, 'SATIS', 'ERP veritabanı (otomatik senkron)', v_adet, p_KullaniciID)
            RETURNING BatchID INTO v_batch;

            INSERT INTO Stg_Satis (BatchID, SatirNo, UrunKodu, SatisTarihi, Miktar)
            SELECT v_batch, ROW_NUMBER() OVER (ORDER BY satis_tarihi, belge_no), urun_kodu,
                   satis_tarihi::TEXT, miktar::TEXT
            FROM tmp_erp_satis;

            CALL sp_ExcelVeriDogrula(v_batch);
            p_BatchListesi := p_BatchListesi || v_batch;
        END IF;
        DROP TABLE tmp_erp_satis;
    END IF;
END $$;

REVOKE ALL ON PROCEDURE sp_ErpSenkronize(INT, BOOLEAN, BOOLEAN, BOOLEAN, INT[]) FROM PUBLIC;
GRANT EXECUTE ON PROCEDURE sp_ErpSenkronize(INT, BOOLEAN, BOOLEAN, BOOLEAN, INT[]) TO rol_yonetici;


/* ---------------------------------------------------------------------
   3. Bağlantı kontrolü: ERP'de kaç kayıt görünüyor?
   --------------------------------------------------------------------- */
SELECT (SELECT COUNT(*) FROM erp.v_urun)      AS erp_urun,
       (SELECT COUNT(*) FROM erp.v_depo_stok) AS erp_depo_stok,
       (SELECT COUNT(*) FROM erp.v_satis)     AS erp_satis,
       (SELECT MAX(satis_tarihi) FROM erp.v_satis) AS erp_son_satis_gunu;
