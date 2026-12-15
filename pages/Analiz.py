# pages/Analiz.py - Analiz ve Raporlar (IKM-İG-7.5, 7.6, 7.7) - yalnizca Yonetici
from io import BytesIO

import pandas as pd
import streamlit as st

from ui import IKON

from db import giris_gerekli, tablo

st.set_page_config(page_title="Analiz ve Raporlar | Martaş İkmal KDS", page_icon=IKON, layout="wide")
giris_gerekli(("Yonetici",))

st.markdown(
    """
    <style>
    .block-container { max-width: 1200px; padding: 3rem 1.5rem 2rem; }
    .alt { font-size: 14px; color: #7C7E87; margin: 0 0 6px; }
    .kpi { border: 1px solid #E2E3E8; border-radius: 10px; padding: 8px 14px; }
    .kpi small { font-size: 13px; color: #62646C; }
    .kpi b { display: block; font-size: 26px; line-height: 1.2; color: #1F2024; }
    .kpi b.kirmizi { color: #B3261E; }
    .kpi b.yesil { color: #17602F; }
    .stTabs [aria-selected="true"] p { color: #7A1E2C; font-weight: 700; }
    .stTabs [data-baseweb="tab-highlight"] { background-color: #7A1E2C; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Analiz ve Raporlar", anchor=False)
st.markdown(
    '<p class="alt">Veritabanındaki analitik görünümlerden (vw_AciliyetSirasi, vw_StokMutabakat, '
    "vw_VeriAktarimHata, vw_KronikAlarm, vw_EmirSureleri) anlık olarak okunur.</p>",
    unsafe_allow_html=True,
)


def oku(sql: str, kolonlar: dict) -> pd.DataFrame | None:
    try:
        df = tablo(sql)
    except Exception as hata:
        print("Analiz sorgusu okunamadı:", hata)
        st.error("Rapor okunamadı. Analitik görünümlerin kurulu olduğunu kontrol edin "
                 "(grp_A_9_PostgreSQL_Analitik.sql).")
        return None
    return df.rename(columns=kolonlar)[list(kolonlar.values())]


def kartlar(degerler):
    for kolon, (baslik, deger, sinif) in zip(st.columns(len(degerler)), degerler):
        kolon.markdown(f'<div class="kpi"><small>{baslik}</small><b class="{sinif}">{deger}</b></div>',
                       unsafe_allow_html=True)


def excel(df: pd.DataFrame, ad: str):
    dosya = BytesIO()
    cikti = df.copy()
    for kolon in cikti.columns:  # tarihler ekrandaki gibi: 12.12.2026 16:51
        if pd.api.types.is_datetime64_any_dtype(cikti[kolon]):
            cikti[kolon] = cikti[kolon].dt.strftime("%d.%m.%Y %H:%M")
    cikti.to_excel(dosya, index=False, sheet_name=ad[:31])
    st.download_button("Excel'e aktar", dosya.getvalue(), file_name=f"{ad}.xlsx", key=f"x_{ad}",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/download:")


def goster(df: pd.DataFrame, **ayar):
    # Boş satır göstermemek için yükseklik satır sayısına göre; boş değerler "—"
    yukseklik = min(440, 38 + 35 * max(len(df), 1))
    # Ondalıklar Türkçe biçimde (2,35; binlik ayırıcı nokta): tarayıcı diline göre "localized"
    df = df.copy()
    for kolon in df.columns:
        if kolon not in ayar and (pd.api.types.is_float_dtype(df[kolon]) or df[kolon].dtype == object
                                  and df[kolon].map(lambda v: hasattr(v, "as_tuple")).any()):
            df[kolon] = pd.to_numeric(df[kolon], errors="coerce").round(2)
            ayar[kolon] = st.column_config.NumberColumn(format="localized")
    st.dataframe(df, hide_index=True, use_container_width=True, height=yukseklik, column_config=ayar)


s1, s2, s3, s4, s5 = st.tabs(["Aciliyet sırası", "Stok mutabakatı", "Veri aktarım hataları",
                               "Kronik alarmlar", "Emir süreleri"])

# ---------- 1. Aciliyet sırası (IKM-İG-7.5) ----------
with s1:
    st.markdown('<p class="alt">Mezanin stoğunun mevcut satış hızıyla kaç gün yeteceği. '
                "Yeterlilik günü minimum günün altındaki ürünler acildir.</p>", unsafe_allow_html=True)
    df = oku("SELECT * FROM vw_AciliyetSirasi", {
        "aciliyetsirasi": "Sıra", "urunkodu": "Ürün Kodu", "urunadi": "Ürün Adı",
        "mezaninstok": "Mezanin", "b2bstok": "B2B", "gunluksatishizi": "Günlük hız",
        "yeterlilikgunu": "Yeterlilik (gün)", "etkinmingun": "Min. gün", "aciliyet": "Durum"})
    if df is not None:
        kartlar([("Acil", int((df["Durum"] == "Acil").sum()), "kirmizi"),
                 ("Yeterli", int((df["Durum"] == "Yeterli").sum()), "yesil"),
                 ("Satışı olmayan", int((df["Durum"] == "Satış yok").sum()), "")])
        sadece_acil = st.toggle("Yalnızca acil ürünler", value=True)
        liste = df[df["Durum"] == "Acil"] if sadece_acil else df
        goster(liste)
        excel(liste, "aciliyet_sirasi")

# ---------- 2. Stok mutabakatı (IKM-İG-7.6 a) ----------
with s2:
    st.markdown('<p class="alt">Stok tablosundaki bakiye, stok hareketlerinden yeniden hesaplanan '
                "bakiyeyle karşılaştırılır. Fark sıfırsa kayıtlar tutarlıdır.</p>", unsafe_allow_html=True)
    df = oku("SELECT * FROM vw_StokMutabakat", {
        "urunkodu": "Ürün Kodu", "urunadi": "Ürün Adı", "mezaninstok": "Mezanin (stok)",
        "mezaninhareketbakiye": "Mezanin (hareket)", "mezaninfark": "Mezanin fark",
        "b2bstok": "B2B (stok)", "b2bhareketbakiye": "B2B (hareket)", "b2bfark": "B2B fark",
        "hareketsayisi": "Hareket sayısı", "durum": "Durum"})
    if df is not None:
        uyumsuz = int((df["Durum"] != "Uyumlu").sum())
        kartlar([("Kontrol edilen ürün", len(df), ""),
                 ("Uyumlu", len(df) - uyumsuz, "yesil"),
                 ("Uyumsuz", uyumsuz, "kirmizi" if uyumsuz else "")])
        if uyumsuz == 0:
            st.success("Tüm ürünlerde stok bakiyesi hareket kayıtlarıyla uyumlu.")
        goster(df)
        excel(df, "stok_mutabakati")

# ---------- 3. Veri aktarım hataları (IKM-İG-7.6 b) ----------
with s3:
    st.markdown('<p class="alt">Kaynak sistem bazında yüklenen satırlar ve hata oranı. '
                "Hangi sistemden gelen verinin daha çok temizlik gerektirdiğini gösterir.</p>",
                unsafe_allow_html=True)
    df = oku("SELECT * FROM vw_VeriAktarimHata", {
        "sistemkodu": "Kaynak", "sistemadi": "Sistem adı", "dosyasayisi": "Yükleme sayısı",
        "toplamsatir": "Toplam satır", "gecerlisatir": "Geçerli", "hatalisatir": "Hatalı",
        "hataorani": "Hata oranı (%)", "toplamhatadapay": "Tüm hatalardaki payı (%)"})
    if df is not None:
        goster(df.apply(lambda k: k.map(lambda v: "—" if pd.isna(v) else str(v))))
        grafik = df[df["Toplam satır"] > 0].set_index("Kaynak")[["Geçerli", "Hatalı"]]
        if not grafik.empty:
            st.bar_chart(grafik, color=["#9AA0A6", "#B3261E"], horizontal=True, height=220)
        excel(df, "veri_aktarim_hatalari")

# ---------- 4. Kronik alarmlar (IKM-İG-7.7 a) ----------
with s4:
    st.markdown('<p class="alt">En çok kritik stok alarmı üreten ürünler. Sürekli alarm veren ürünlerde '
                "B2B stoğu kronik olarak yetersizdir; tedarik tarafına bildirilmelidir.</p>",
                unsafe_allow_html=True)
    df = oku("SELECT * FROM vw_KronikAlarm", {
        "sira": "Sıra", "urunkodu": "Ürün Kodu", "urunadi": "Ürün Adı", "alarmsayisi": "Toplam alarm",
        "acikalarm": "Açık", "son30gun": "Son 30 gün", "ilkalarm": "İlk alarm", "sonalarm": "Son alarm"})
    if df is not None:
        if df.empty:
            st.info("Henüz alarm kaydı yok.")
        else:
            goster(df, **{"İlk alarm": st.column_config.DatetimeColumn(format="DD.MM.YYYY HH:mm"),
                          "Son alarm": st.column_config.DatetimeColumn(format="DD.MM.YYYY HH:mm")})
            excel(df, "kronik_alarmlar")

# ---------- 5. Emir süreleri (IKM-İG-7.7 b) ----------
with s5:
    st.markdown('<p class="alt">Tamamlanan emirlerde öneriden onaya ve onaydan transfere geçen ortalama '
                "süre (dakika). İlk satır tüm ürünlerin genel ortalamasıdır.</p>", unsafe_allow_html=True)
    df = oku("SELECT * FROM vw_EmirSureleri", {
        "urunkodu": "Ürün Kodu", "urunadi": "Ürün Adı", "tamamlananemir": "Tamamlanan emir",
        "ortonaysuresidk": "Ort. onay süresi (dk)", "orttransfersuresidk": "Ort. transfer süresi (dk)",
        "orttoplamsuredk": "Ort. toplam süre (dk)"})
    if df is not None:
        if df.empty or int(df["Tamamlanan emir"].fillna(0).max()) == 0:
            st.info("Henüz tamamlanan emir yok.")
        else:
            genel = df.iloc[0]
            kartlar([("Tamamlanan emir", int(genel["Tamamlanan emir"]), ""),
                     ("Ort. onay süresi", f'{float(genel["Ort. onay süresi (dk)"]):.1f} dk'.replace(".", ","), ""),
                     ("Ort. transfer süresi", f'{float(genel["Ort. transfer süresi (dk)"]):.1f} dk'.replace(".", ","), "")])
            goster(df)
            excel(df, "emir_sureleri")
