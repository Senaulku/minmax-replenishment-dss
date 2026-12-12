
import os
import re
import smtplib
import streamlit as st

from email.message import EmailMessage


# =========================================================
# E-posta ayarları
# =========================================================

def ayar_al(ad, varsayilan=None):
    deger = os.getenv(ad)

    if deger is not None:
        return deger

    try:
        return st.secrets.get(ad, varsayilan)
    except Exception:
        return varsayilan


# =========================================================
# Yönetici e-posta adresleri
# =========================================================

def yonetici_eposta_adresleri(conn):
    # Demo/test: BILDIRIM_ALICI tanımlıysa bildirimler yalnızca bu adrese gider
    sabit = ayar_al("BILDIRIM_ALICI")
    if sabit and str(sabit).strip():
        return [a.strip() for a in str(sabit).split(",") if a.strip()]

    kayitlar = conn.execute("""
        SELECT Email AS email
        FROM Kullanici
        WHERE Rol = 'Yonetici'
          AND Aktif = TRUE
          AND Email IS NOT NULL
          AND TRIM(Email) <> ''
    """).fetchall()

    return [kayit["email"] for kayit in kayitlar]


# =========================================================
# Genel e-posta gönderme fonksiyonu
# =========================================================

def eposta_gonder(alicilar, konu, mesaj, html=None):
    if not alicilar:
        return False, "Aktif yönetici e-posta adresi bulunamadı."

    smtp_host = ayar_al("SMTP_HOST")
    smtp_port = int(ayar_al("SMTP_PORT", "587"))
    smtp_user = ayar_al("SMTP_USER")
    smtp_password = ayar_al("SMTP_PASSWORD")

    if not all([smtp_host, smtp_user, smtp_password]):
        return False, "E-posta ayarları eksik olduğu için bildirim gönderilmedi."

    mail = EmailMessage()
    mail["Subject"] = konu
    mail["From"] = smtp_user
    mail["To"] = ", ".join(alicilar)
    mail.set_content(mesaj)
    if html:
        mail.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(mail)

        return True, "E-posta başarıyla gönderildi."

    except smtplib.SMTPAuthenticationError as hata:
        print("SMTP giriş hatası:", hata)
        return False, "E-posta gönderilemedi: mail hesabının giriş bilgileri kabul edilmedi."
    except smtplib.SMTPServerDisconnected as hata:
        print("SMTP bağlantı hatası:", hata)
        return False, "E-posta gönderilemedi: mail sunucusu bağlantıyı kapattı (uygulama şifresini kontrol edin)."
    except Exception as hata:
        print("SMTP hatası:", hata)
        return False, "E-posta gönderilemedi: mail sunucusuna bağlanılamadı."


# =========================================================
# HTML yardımcıları (Gmail/Outlook uyumlu, satır içi stil)
# =========================================================

import html as _html

RENK = "#7A1E2C"


def _h(deger):
    return _html.escape("" if deger is None else str(deger))


def _tablo_html(basliklar, satirlar, sag=(), sarma_yok=(), genis=False):
    th = "".join(
        f'<th style="text-align:{"right" if i in sag else "left"};padding:6px 10px;'
        f'background:#F6F6F8;border-bottom:1px solid #E2E3E8;font-size:13px">{_h(b)}</th>'
        for i, b in enumerate(basliklar))
    tr = "".join(
        "<tr>" + "".join(
            f'<td style="text-align:{"right" if i in sag else "left"};padding:6px 10px;'
            f'border-bottom:1px solid #EEE;font-size:13px;'
            f'{"white-space:nowrap;" if i in sarma_yok else ""}'
            f'{"color:#B3261E;font-weight:bold;" if h == "KRİTİK" else ""}'
            f'{"color:#9A6700;font-weight:bold;" if h == "UYARI" else ""}">{_h(h)}</td>'
            for i, h in enumerate(satir)) + "</tr>"
        for satir in satirlar)
    return (f'<table style="border-collapse:collapse;border:1px solid #E2E3E8;margin:6px 0 14px;'
            f'{"width:100%;" if genis else ""}">'
            f"<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>")


def _sayfa_html(baslik, govde):
    return (f'<div style="font-family:Arial,Helvetica,sans-serif;color:#1F2024;max-width:720px">'
            f'<div style="background:{RENK};color:#fff;padding:12px 16px;border-radius:8px 8px 0 0;'
            f'font-size:16px;font-weight:bold">Martaş İkmal KDS · {_h(baslik)}</div>'
            f'<div style="border:1px solid #E2E3E8;border-top:none;padding:14px 16px;'
            f'border-radius:0 0 8px 8px">{govde}'
            f'<p style="font-size:12px;color:#7C7E87;margin:12px 0 0">Bu e-posta Martaş İkmal KDS '
            f"tarafından otomatik gönderilmiştir.</p></div></div>")


# =========================================================
# Stok alarmı e-posta bildirimi
# =========================================================

def alarm_bildir(conn, son_id):
    """son_id'den sonra oluşan açık alarmları ürün ve stok bilgisiyle yöneticilere gönderir."""

    alarmlar = conn.execute("""
        SELECT a.AlarmID AS id, a.Mesaj AS mesaj, a.AlarmTarihi AS tarih,
               u.UrunKodu AS kod, u.UrunAdi AS ad,
               s.MezaninStok AS mezanin, s.B2BStok AS b2b
        FROM StokAlarm a
        JOIN Urun u ON u.UrunID = a.UrunID
        LEFT JOIN Stok s ON s.DepoID = a.DepoID AND s.UrunID = a.UrunID
        WHERE a.AlarmID > %s
          AND a.Kapandi = FALSE
        ORDER BY (a.Mesaj LIKE 'KRİTİK%%') DESC, u.UrunKodu
    """, (son_id,)).fetchall()

    if not alarmlar:
        return "Yeni alarm yok."

    kritik = sum(1 for a in alarmlar if str(a["mesaj"]).startswith("KRİTİK"))
    uyari = len(alarmlar) - kritik
    zaman = alarmlar[0]["tarih"].strftime("%d.%m.%Y %H:%M") if alarmlar[0]["tarih"] else ""

    def durum(m):
        return "KRİTİK" if str(m).startswith("KRİTİK") else "UYARI"

    def aciklama(m):
        # Alarmlar ekranındaki kısa biçim: "B2B yetersiz · İhtiyaç 32 · Mevcut B2B 3 · Önerilen 3"
        m = str(m)
        r = re.search(r"İhtiyaç: (\d+), mevcut B2B: (\d+), önerilen ikmal: (\d+)", m)
        if r:
            return f"B2B yetersiz · İhtiyaç {r[1]} · Mevcut B2B {r[2]} · Önerilen {r[3]}"
        r = re.search(r"İhtiyaç miktarı: (\d+)", m)
        if r:
            return f"B2B stoğu yok · İhtiyaç {r[1]}"
        return m

    satirlar = [(durum(a["mesaj"]), a["kod"], a["ad"], a["mezanin"], a["b2b"], aciklama(a["mesaj"]))
                for a in alarmlar]

    duz = (f"Martaş İkmal KDS - Kritik Stok Alarmı\n"
           f"{'-' * 45}\n"
           f"Tarih   : {zaman}\n"
           f"Toplam  : {len(alarmlar)} yeni alarm ({kritik} kritik, {uyari} uyarı)\n\n")
    duz += "\n".join(f"[{d}] {k} - {ad} | Mezanin {m} | B2B {b} | {acik}"
                     for d, k, ad, m, b, acik in satirlar)
    duz += ("\n\nKRİTİK: B2B'de hiç stok yok, ikmal yapılamaz; tedarik gerekir.\n"
            "UYARI : B2B stoğu ihtiyacı karşılamıyor; kısmi ikmal önerildi.\n"
            "Ayrıntı: Kritik Stok Alarmları ekranı")

    govde = (f'<p style="margin:0 0 10px">{_h(zaman)} itibarıyla <b>{len(alarmlar)} yeni stok alarmı</b> '
             f'oluştu: <b style="color:#B3261E">{kritik} kritik</b>, {uyari} uyarı.</p>'
             + _tablo_html(["Durum", "Ürün Kodu", "Ürün Adı", "Mezanin", "B2B", "Açıklama"],
                           satirlar, sag=(3, 4), sarma_yok=(0, 1), genis=True)
             + '<p style="font-size:13px;margin:0">KRİTİK: B2B\'de hiç stok yok, ikmal yapılamaz; tedarik '
               'gerekir. UYARI: B2B stoğu ihtiyacı karşılamıyor; kısmi ikmal önerildi.<br>'
               'Ayrıntı: <b>Kritik Stok Alarmları</b> ekranı.</p>')

    _, sonuc = eposta_gonder(
        yonetici_eposta_adresleri(conn),
        f"Martaş İkmal KDS: {len(alarmlar)} yeni stok alarmı ({kritik} kritik)",
        duz,
        _sayfa_html("Kritik Stok Alarmı", govde),
    )
    return sonuc


# =========================================================
# Veri yükleme (ImportBatch) hata bildirimi
# =========================================================

TUR_ADI = {"URUN": "Ürün", "STOK": "Stok", "SATIS": "Satış"}


def importbatch_hata_bildir(conn, batch_id, hatali_satir_sayisi, hata_detaylari=None):
    """Hatalı satır içeren yükleme(ler) için dosya, kaynak, sonuç ve hata dağılımını gönderir.
    batch_id tek bir numara ya da numara listesi olabilir (ERP senkronu birden çok parti üretir)."""

    if hatali_satir_sayisi <= 0:
        return "Hatalı satır bulunmadığı için e-posta gönderilmedi."

    idler = list(batch_id) if isinstance(batch_id, (list, tuple)) else [batch_id]

    partiler = conn.execute("""
        SELECT b.BatchID AS id, b.DosyaAdi AS dosya, b.VeriTuru AS tur, k.SistemKodu AS kaynak,
               b.ToplamSatir AS toplam, b.GecerliSatir AS gecerli, b.HataliSatir AS hatali,
               b.YuklemeTarihi AS tarih, u.AdSoyad AS yukleyen
        FROM ImportBatch b
        JOIN KaynakSistem k ON k.KaynakSistemID = b.KaynakSistemID
        LEFT JOIN Kullanici u ON u.KullaniciID = b.YukleyenID
        WHERE b.BatchID = ANY(%s)
        ORDER BY b.BatchID
    """, (idler,)).fetchall()

    hatalar = conn.execute("""
        SELECT BatchID AS id, SatirNo AS satir, UrunKodu AS kod, HataMesaji AS hata
        FROM (
            SELECT BatchID, SatirNo, UrunKodu, HataMesaji, Gecerli FROM Stg_Urun  WHERE BatchID = ANY(%s)
            UNION ALL
            SELECT BatchID, SatirNo, UrunKodu, HataMesaji, Gecerli FROM Stg_Stok  WHERE BatchID = ANY(%s)
            UNION ALL
            SELECT BatchID, SatirNo, UrunKodu, HataMesaji, Gecerli FROM Stg_Satis WHERE BatchID = ANY(%s)
        ) x
        WHERE Gecerli = FALSE
        ORDER BY BatchID, SatirNo
    """, (idler, idler, idler)).fetchall()

    dagilim = {}
    for h in hatalar:
        dagilim[h["hata"]] = dagilim.get(h["hata"], 0) + 1
    dagilim = sorted(dagilim.items(), key=lambda x: (-x[1], x[0]))

    toplam_hatali = sum(p["hatali"] for p in partiler) or hatali_satir_sayisi
    tek = len(partiler) == 1
    ilk = partiler[0] if partiler else None
    konu_adi = (ilk["dosya"] if tek and ilk else f"{len(partiler)} yükleme")

    # ---------- Düz metin ----------
    duz = f"Martaş İkmal KDS - Veri Yükleme Hata Bildirimi\n{'-' * 45}\n"
    for p in partiler:
        duz += (f"Yükleme #{p['id']}: {p['dosya']}\n"
                f"  Kaynak / tür : {p['kaynak']} / {TUR_ADI.get(p['tur'], p['tur'])}\n"
                f"  Yükleyen     : {p['yukleyen'] or '-'} · {p['tarih']:%d.%m.%Y %H:%M}\n"
                f"  Sonuç        : {p['toplam']} satır · {p['gecerli']} aktarıldı · {p['hatali']} hatalı\n")
    duz += "\nHata dağılımı:\n" + "\n".join(f"  {ad}: {n}" for ad, n in dagilim)
    duz += "\n\nİlk hatalı satırlar:\n" + "\n".join(
        f"  Satır {h['satir']} · {h['kod'] or '—'} · {h['hata']}" for h in hatalar[:10])
    duz += ("\n\nHatalı satırlar ana tablolara aktarılmadı; geçerli satırlar aktarıldı.\n"
            "Ayrıntı: Veri Yükleme ekranı > Hatalı satırlar (Excel'e aktar)")

    # ---------- HTML ----------
    ozet = [(f"#{p['id']}", p["dosya"], f"{p['kaynak']} / {TUR_ADI.get(p['tur'], p['tur'])}",
             f"{p['yukleyen'] or '-'}, {p['tarih']:%d.%m.%Y %H:%M}", p["toplam"], p["gecerli"], p["hatali"])
            for p in partiler]
    govde = (f'<p style="margin:0 0 10px"><b style="color:#B3261E">{toplam_hatali} hatalı satır</b> '
             f"ana tablolara aktarılmadı; geçerli satırlar aktarıldı.</p>"
             + _tablo_html(["No", "Dosya", "Kaynak / tür", "Yükleyen", "Toplam", "Aktarılan", "Hatalı"],
                           ozet, sag=(4, 5, 6), genis=True)
             + "<b>Hata dağılımı</b>"
             + _tablo_html(["Hata", "Satır"], dagilim, sag=(1,))
             + f"<b>İlk hatalı satırlar</b> ({min(10, len(hatalar))} / {len(hatalar)})"
             + _tablo_html(["Satır No", "Ürün Kodu", "Hata"],
                           [(h["satir"], h["kod"] or "—", h["hata"]) for h in hatalar[:10]], sag=(0,), sarma_yok=(1,))
             + '<p style="font-size:13px;margin:0">Tüm liste: <b>Veri Yükleme</b> ekranı &gt; '
               "Hatalı satırlar &gt; Excel'e aktar.</p>")

    _, sonuc = eposta_gonder(
        yonetici_eposta_adresleri(conn),
        f"Martaş İkmal KDS: {konu_adi} – {toplam_hatali} hatalı satır",
        duz,
        _sayfa_html("Veri Yükleme Hata Bildirimi", govde),
    )
    return sonuc
