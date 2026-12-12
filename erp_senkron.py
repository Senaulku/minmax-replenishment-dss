# erp_senkron.py - ERP veritabanından otomatik veri alma (sp_ErpSenkronize)
#
# 1) Arayüzden: Veri Yükleme ekranındaki "ERP'den şimdi al" düğmesi senkronize() fonksiyonunu çağırır.
# 2) Zamanlanmış görev olarak (ör. her gece 02:00, Windows Görev Zamanlayıcı):
#        python erp_senkron.py            -> ürün + satış al, ikmal önerilerini üret
#        python erp_senkron.py --stok     -> depo stok bakiyelerini de al
#    Ayarları .streamlit/secrets.toml dosyasından okur (rol_yonetici hesabı).

import os
import sys
from datetime import datetime

TUR_ADI = {"URUN": "Ürün", "STOK": "Stok", "SATIS": "Satış"}


def senkronize(conn, kullanici_id, urun=True, stok=False, satis=True):
    """sp_ErpSenkronize'yi çağırır; oluşan yükleme partilerinin özetini döndürür."""

    satir = conn.execute(
        "CALL sp_ErpSenkronize(%s, %s, %s, %s, NULL)",
        (kullanici_id, urun, stok, satis),
    ).fetchone()
    batchler = list(satir["p_batchlistesi"] or [])
    if not batchler:
        return []

    return conn.execute(
        """
        SELECT b.BatchID AS batch, k.SistemKodu AS kaynak, b.VeriTuru AS tur,
               b.ToplamSatir AS toplam, b.GecerliSatir AS gecerli, b.HataliSatir AS hatali
        FROM ImportBatch b
        JOIN KaynakSistem k ON k.KaynakSistemID = b.KaynakSistemID
        WHERE b.BatchID = ANY(%s)
        ORDER BY b.BatchID
        """,
        (batchler,),
    ).fetchall()


# ---------------------------------------------------------------------
# Komut satırı / zamanlanmış görev
# ---------------------------------------------------------------------

def _ayarlar():
    import tomllib

    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".streamlit", "secrets.toml")
    with open(yol, "rb") as dosya:
        return tomllib.load(dosya)


def main():
    import psycopg
    from psycopg.rows import dict_row

    # e-posta modülü ayarları çalışma klasöründeki .streamlit/secrets.toml'dan okur
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    from email_notifications import alarm_bildir, importbatch_hata_bildir

    a = _ayarlar()
    stok = "--stok" in sys.argv
    zaman = datetime.now().strftime("%d.%m.%Y %H:%M")

    with psycopg.connect(
        host=a.get("DB_HOST", "localhost"), port=int(a.get("DB_PORT", 5432)),
        dbname=a.get("DB_NAME", "martas_ikmal"), user=a["DB_YONETICI_USER"],
        password=a["DB_YONETICI_PASSWORD"], row_factory=dict_row, connect_timeout=10,
    ) as conn:
        yonetici = conn.execute(
            "SELECT KullaniciID AS id FROM Kullanici WHERE Rol = 'Yonetici' AND Aktif "
            "ORDER BY KullaniciID LIMIT 1"
        ).fetchone()
        if not yonetici:
            print(f"[{zaman}] Aktif yönetici bulunamadı; senkron yapılmadı.")
            return 1

        sonuc = senkronize(conn, yonetici["id"], urun=True, stok=stok, satis=True)
        if not sonuc:
            print(f"[{zaman}] ERP'de yeni veri yok.")
        for b in sonuc:
            print(f"[{zaman}] #{b['batch']} {b['kaynak']}/{TUR_ADI[b['tur']]}: "
                  f"{b['toplam']} satır, {b['gecerli']} geçerli, {b['hatali']} hatalı")

        hatali = [b for b in sonuc if b["hatali"]]
        if hatali:
            print("   E-posta:", importbatch_hata_bildir(
                conn, [b["batch"] for b in hatali], sum(b["hatali"] for b in hatali)))

        # Yeni veriyle ikmal önerilerini üret
        son_alarm = conn.execute("SELECT COALESCE(MAX(AlarmID), 0) AS id FROM StokAlarm").fetchone()["id"]
        oncesi = conn.execute("SELECT COALESCE(MAX(EmirID), 0) AS id FROM IkmalEmri").fetchone()["id"]
        conn.execute("CALL sp_IkmalOnerisiUret()")
        yeni = conn.execute("SELECT COUNT(*) AS n FROM IkmalEmri WHERE EmirID > %s", (oncesi,)).fetchone()["n"]
        alarm = conn.execute("SELECT COUNT(*) AS n FROM StokAlarm WHERE AlarmID > %s",
                             (son_alarm,)).fetchone()["n"]
        conn.commit()
        print(f"[{zaman}] İkmal önerisi: {yeni} yeni öneri, {alarm} yeni alarm.")
        if alarm:
            print("   E-posta:", alarm_bildir(conn, son_alarm))
    return 0


if __name__ == "__main__":
    sys.exit(main())
