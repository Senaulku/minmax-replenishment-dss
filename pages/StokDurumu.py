# pages/StokDurumu.py - Ekran 3: Mevcut stok durumu (yalnizca Yonetici)
import html
from io import BytesIO

import pandas as pd
import streamlit as st

from ui import IKON

from db import giris_gerekli, tablo

st.set_page_config(page_title="Stok Durumu | Martaş İkmal KDS", page_icon=IKON, layout="wide")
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
    div[data-baseweb="input"] {
        background: #FFFFFF !important; border: 1px solid #CFD1D8 !important;
        border-radius: 8px !important; }
    div[data-baseweb="input"] > div { background: transparent !important; }
    [data-testid="stCheckbox"] label:has(input:checked) > div:first-child { background: #7A1E2C; }
    .tablo-kutu { max-height: 440px; overflow: auto; border: 1px solid #E2E3E8; border-radius: 8px; }
    .tablo { width: 100%; border-collapse: collapse; font-size: 13px; color: #1F2024; margin: 0; }
    .tablo th, .tablo td {
        border: none !important; border-bottom: 1px solid #E8E9ED !important;
        padding: 6px 10px; text-align: right; white-space: nowrap; }
    .tablo th { position: sticky; top: 0; background: #F6F6F8; font-weight: 700; }
    .tablo .sol { text-align: left; }
    .pill { display: inline-block; padding: 1px 10px; border-radius: 999px; font-weight: 700; font-size: 12px; }
    .pill.evet { background: #FBE3E3; color: #9B1C1C; }
    .pill.hayir { background: #E5F4E9; color: #17602F; }
    .pill.kritik { background: #B3261E; color: #FFFFFF; }
    .tablo tr.kritik td { background: #FDECEC; }
    .tablo td.gun-acil { color: #B3261E; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

SORGU = """
    SELECT UrunKodu, UrunAdi, MezaninStok, B2BStok, GunlukSatisHizi,
           AylikSatisHizi, MinimumStok, HedefStok, IkmalGerekliMi
    FROM vw_StokDurumu
    ORDER BY UrunKodu
"""
KOLONLAR = ["Ürün Kodu", "Ürün Adı", "Mezanin", "B2B", "Günlük hız",
            "Aylık hız", "Min. stok", "Hedef stok", "İkmal?"]
GOSTERILEN = KOLONLAR[:6] + ["Yeter (gün)"] + KOLONLAR[6:]


def veri_getir() -> pd.DataFrame:
    df = tablo(SORGU)
    df.columns = KOLONLAR
    # Aylık hız görünümden gelir; yuvarlanmış günlük hız × 30 kullanılmaz
    df[["Günlük hız", "Aylık hız"]] = df[["Günlük hız", "Aylık hız"]].astype(float)
    # Mezanin stoğu mevcut satış hızıyla kaç gün yeter (satışı yoksa boş)
    df["Yeter (gün)"] = (df["Mezanin"] / df["Günlük hız"].where(df["Günlük hız"] > 0)).round(1)
    return df[GOSTERILEN]


def ondalik(sayi: float) -> str:
    return f"{sayi:.2f}".replace(".", ",")


try:
    genel = tablo("SELECT MinGun, HedefGun, DonemGunSayisi FROM Parametre WHERE UrunID IS NULL")
    min_gun, hedef_gun, donem = (int(x) for x in genel.iloc[0])
except Exception:
    min_gun, hedef_gun, donem = 10, 30, 30

st.title("Stok Durumu")
st.markdown(
    f'<p class="alt">Satış hızı, bugün hariç son {donem} günün satışlarından hesaplanır. '
    "Mezanin stoğu minimum stoğun altına düşen ürünler için ikmal gerekir.</p>",
    unsafe_allow_html=True,
)

try:
    df = veri_getir()
except Exception as hata:
    print("Stok durumu okunamadı:", hata)
    st.error("Stok bilgileri okunamadı. Veritabanı bağlantısını kontrol edin.")
    st.stop()
if df.empty:
    st.info("Henüz stok verisi yok. Önce veri yükleyin.")
    st.stop()

# ---------- Ozet kartlari ----------
gerekli = df["İkmal?"] == "Evet"
kritik = gerekli & (df["B2B"] == 0)  # ikmal gerekiyor ama B2B'de stok yok
kartlar = [
    ("Aktif ürün", len(df), ""),
    ("İkmal gereken", int(gerekli.sum()), "kirmizi"),
    ("Kritik: B2B stoğu 0 olan (ikmal gereken)", int(kritik.sum()), "kirmizi"),
]
for kolon, (baslik, deger, sinif) in zip(st.columns(3), kartlar):
    kolon.markdown(f'<div class="kpi"><small>{baslik}</small><b class="{sinif}">{deger}</b></div>',
                   unsafe_allow_html=True)

# ---------- Arama, filtre, disa aktarma ----------
st.write("")
k1, k2, k3 = st.columns([3.4, 1.8, 1], vertical_alignment="bottom")
arama = k1.text_input("Ara (ürün kodu veya adı)", placeholder="ör. SAC-311902 veya balata").strip()
filtre = k2.segmented_control("Göster", ["Tümü", "İkmal gereken", "Kritik"], default="Tümü",
                              label_visibility="collapsed") or "Tümü"

liste = {"Tümü": df, "İkmal gereken": df[gerekli], "Kritik": df[kritik]}[filtre]
if arama:
    liste = liste[liste["Ürün Kodu"].str.contains(arama, case=False, regex=False, na=False)
                  | liste["Ürün Adı"].str.contains(arama, case=False, regex=False, na=False)]
# Sıra: kritik → ikmal gereken (en az gün yeten üstte) → diğerleri (ürün koduna göre)
sira = pd.Series(2, index=liste.index)
sira[liste["İkmal?"] == "Evet"] = 1
sira[(liste["İkmal?"] == "Evet") & (liste["B2B"] == 0)] = 0
gun_sira = liste["Yeter (gün)"].where(sira < 2)
liste = liste.assign(_s=sira, _g=gun_sira).sort_values(["_s", "_g", "Ürün Kodu"], na_position="last") \
             .drop(columns=["_s", "_g"])

dosya = BytesIO()
liste.to_excel(dosya, index=False, sheet_name="Stok Durumu")
k3.download_button("Excel'e aktar", dosya.getvalue(), file_name="stok_durumu.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/download:",
                   use_container_width=True)

# ---------- Tablo ----------
if liste.empty:
    st.info("Filtrelere uyan ürün bulunamadı.")
    st.stop()

basliklar = "".join(
    f'<th class="{"sol" if ad in ("Ürün Kodu", "Ürün Adı") else ""}">{ad}</th>' for ad in df.columns
)
satirlar = ""
for kod, ad, mezanin, b2b, gunluk, aylik, gun, minimum, hedef, ikmal in liste.itertuples(index=False, name=None):
    krit = ikmal == "Evet" and b2b == 0
    sinif, etiket = ("kritik", "Kritik") if krit else (("evet", "Evet") if ikmal == "Evet" else ("hayir", "Hayır"))
    gun_metin = "—" if pd.isna(gun) else f"{gun:.1f}".replace(".", ",")
    gun_sinif = ' class="gun-acil"' if ikmal == "Evet" else ""
    tr_sinif = ' class="kritik"' if krit else ""
    satirlar += (
        f'<tr{tr_sinif}><td class="sol">{html.escape(str(kod))}</td>'
        f'<td class="sol">{html.escape(str(ad))}</td>'
        f"<td>{mezanin}</td><td>{b2b}</td><td>{ondalik(gunluk)}</td><td>{ondalik(aylik)}</td>"
        f"<td{gun_sinif}>{gun_metin}</td>"
        f'<td>{minimum}</td><td>{hedef}</td><td><span class="pill {sinif}">{etiket}</span></td></tr>'
    )
st.markdown(
    f'<div class="tablo-kutu"><table class="tablo"><thead><tr>{basliklar}</tr></thead>'
    f"<tbody>{satirlar}</tbody></table></div>",
    unsafe_allow_html=True,
)
st.markdown(
    '<p class="alt">Sıralama: önce kritik ürünler (B2B\'de stok yok), sonra ikmal gerekenler '
    "(stoğu en az gün yeten üstte). "
    "Yeter (gün) = Mezanin ÷ günlük hız. Ürüne özel parametre yoksa genel varsayılan "
    f"(minimum {min_gun} gün, hedef {hedef_gun} gün) kullanılır.</p>",
    unsafe_allow_html=True,
)