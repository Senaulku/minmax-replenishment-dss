
# ui.py - ortak yan menu (sidebar) ve ortak sayfa stili

import html
import json

import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

# Tüm sayfalarda aynı sekme simgesi (bordo "M")
IKON = str(Path(__file__).parent / "assets" / "favicon.png")


# (dosya yolu, etiket, izinli roller)
MENU = [
    ("pages/StokDurumu.py", "Stok Durumu", ("Yonetici",)),
    ("pages/veri_yukleme.py", "Veri Yükleme", ("Yonetici",)),
    ("pages/parametre_kod_esleme.py", "Parametre ve Kod Eşleme", ("Yonetici",)),
    ("pages/Ikmal_Onerisi.py", "İkmal Önerileri", ("Yonetici",)),
    ("pages/Alarmlar.py", "Kritik Stok Alarmları", ("Yonetici",)),
    ("pages/Hareket_Kaydi.py", "Hareket ve Denetim", ("Yonetici",)),
    ("pages/Analiz.py", "Analiz ve Raporlar", ("Yonetici",)),
    ("pages/Transfer.py", "Transfer Görevlerim", ("DepoPersoneli",)),
]

ROL_ADI = {
    "Yonetici": "Yönetici",
    "DepoPersoneli": "Depo Personeli"
}

DEPO_ADI = "Gebze Deposu (1044)"


STIL = """
<style>

/* ---------- Streamlit'in Türkçeleştirilemeyen öğeleri ---------- */
[data-testid="stHeaderActionElements"] { display: none !important; }   /* başlık bağlantı simgesi */
.vega-embed .vega-actions, .vega-embed > details { display: none !important; }  /* grafik menüsü */
[data-testid="stStatusWidget"] { visibility: hidden; }                   /* "Running..." göstergesi */
div[data-testid="stElementContainer"]:has(iframe[title="st.iframe"]) { display: none; }  /* çeviri bileşeni */

/* ---------- Genel sayfa ---------- */
.stApp {
    background: #FFFFFF;
    color: #1F2024;
}

[data-testid="stMain"] h1 {
    font-size: 28px;
    color: #1F2024;
}

[data-testid="stMain"] h2,
[data-testid="stMain"] h3 {
    font-size: 19px;
    color: #1F2024;
}

[data-testid="stMain"] button[kind="primary"] {
    background: #7A1E2C;
    border: 1px solid #7A1E2C;
    color: #FFFFFF;
    border-radius: 8px;
}

[data-testid="stMain"] [data-testid="stDownloadButton"] button {
    background: #FFFFFF;
    border: 1px solid #7A1E2C;
    color: #7A1E2C;
    border-radius: 8px;
}

[data-testid="stMetric"] {
    border: 1px solid #E2E3E8;
    border-radius: 10px;
    padding: 8px 14px;
}


/* ---------- Yan menu ---------- */
[data-testid="stSidebarNav"] {
    display: none;
}

section[data-testid="stSidebar"] {
    background: #F1F2F6;
}

.sb-marka {
    font-size: 18px;
    font-weight: 700;
    color: #7A1E2C;
    margin: 0;
}

.sb-depo {
    font-size: 13px;
    color: #7C7E87;
    margin: 0 0 12px;
}

.sb-kullanici {
    background: #FFFFFF;
    border: 1px solid #D9DBE1;
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 10px;
    font-size: 14px;
    color: #1F2024;
}

section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 10px;
    border-radius: 8px;
    background: transparent;
}

section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]::before {
    content: "";
    width: 13px;
    height: 13px;
    flex: none;
    box-sizing: border-box;
    border: 1px solid #8A8C94;
    border-radius: 50%;
}

section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] p {
    font-size: 14px;
    color: #1F2024;
    white-space: normal;
}

section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
    background: #FFFFFF;
}

section[data-testid="stSidebar"] .st-key-nav_aktif a {
    background: #FFFFFF;
}

section[data-testid="stSidebar"] .st-key-nav_aktif a::before {
    width: 17px;
    height: 17px;
    border: 3px solid #7A1E2C;
}

section[data-testid="stSidebar"] .st-key-nav_aktif a p {
    color: #7A1E2C;
    font-weight: 700;
}

section[data-testid="stSidebar"] .st-key-cikis_dugmesi button {
    width: auto;
    min-height: 0;
    background: transparent;
    border: none;
    padding: 8px 10px;
    color: #7A1E2C;
}

section[data-testid="stSidebar"] .st-key-cikis_dugmesi button p {
    font-weight: 400;
}

section[data-testid="stSidebar"] .st-key-cikis_dugmesi button:hover {
    background: #FFFFFF;
    color: #7A1E2C;
}

</style>
"""


# ---------------------------------------------------------------------
# Arayüzü tamamen Türkçe göstermek: Streamlit'in kendi (İngilizce) metinleri
# tarayıcıda Türkçeye çevrilir. Tablo menüleri, araç çubuğu ipuçları, seçim kutusu
# ipuçları ve tarih seçici takvimi bu yolla Türkçe görünür.
# ---------------------------------------------------------------------
CEVIRI = {
    # Tablo araç çubuğu ve sütun menüsü
    "Download as CSV": "CSV olarak indir", "Search": "Ara", "Fullscreen": "Tam ekran",
    "Close fullscreen": "Tam ekrandan çık", "Show/hide columns": "Sütunları göster/gizle",
    "Sort ascending": "Artan sırala", "Sort descending": "Azalan sırala", "Autosize": "Otomatik genişlik",
    "Pin column": "Sütunu sabitle", "Unpin column": "Sabitlemeyi kaldır", "Hide column": "Sütunu gizle",
    "Format": "Biçim", "Automatic": "Otomatik", "Localized": "Yerel", "Plain": "Düz", "Compact": "Kısa",
    "Scientific": "Bilimsel", "Engineering": "Mühendislik", "Percent": "Yüzde", "Accounting": "Muhasebe",
    "Dollar": "Dolar", "Euro": "Euro", "Yen": "Yen", "Calendar": "Takvim", "Relative": "Göreli",
    "Distance": "Uzaklık", "Show all": "Tümünü göster", "Hide all": "Tümünü gizle",
    "Clear selection": "Seçimi temizle", "Copy": "Kopyala", "Add row": "Satır ekle",
    "Delete row": "Satırı sil", "Delete rows": "Satırları sil", "Show data": "Veriyi göster",
    # Seçim kutuları, sayı girişi, dosya yükleme
    "Choose an option": "Seçiniz", "Choose options": "Seçiniz", "No results": "Sonuç yok",
    "Clear all": "Tümünü temizle", "Selected values": "Seçilenler", "Select all": "Tümünü seç",
    "Increment": "Artır", "Decrement": "Azalt", "Open": "Aç", "Close": "Kapat", "Clear": "Temizle",
    "Remove": "Kaldır", "Press Enter to apply": "Uygulamak için Enter'a basın",
    "Press Enter to submit form": "Göndermek için Enter'a basın", "Browse files": "Dosya seç",
    "Drag and drop file here": "Dosyayı buraya sürükleyin", "Drag and drop files here": "Dosyaları buraya sürükleyin",
    "Upload": "Yükle", "Delete": "Sil", "Sidebar": "Yan menü", "file upload": "dosya yükleme",
    # Kenar çubuğu ve durum göstergesi
    "Collapse sidebar": "Menüyü daralt", "Expand sidebar": "Menüyü genişlet", "Running...": "Çalışıyor...",
    "Stop": "Durdur",
    # Tarih seçici
    "Choose date": "Tarih seçin", "Choose date range": "Tarih aralığı seçin",
    "Previous month.": "Önceki ay", "Next month.": "Sonraki ay", "Date range": "Hazır aralık",
    "Select...": "Seçin...", "Past Week": "Son 1 hafta", "Past Month": "Son 1 ay", "Past 3 Months": "Son 3 ay",
    "Past 6 Months": "Son 6 ay", "Past Year": "Son 1 yıl", "Past 2 Years": "Son 2 yıl",
    "January": "Ocak", "February": "Şubat", "March": "Mart", "April": "Nisan", "May": "Mayıs",
    "June": "Haziran", "July": "Temmuz", "August": "Ağustos", "September": "Eylül",
    "October": "Ekim", "November": "Kasım", "December": "Aralık",
}

# Kalıplı metinler: (düzenli ifade, Türkçe karşılık)
KALIP = [
    [r"^Remove (.+)$", "Kaldır: $1"],
    [r"^Help for (.+)$", "$1 için yardım"],
    [r"^Limit (\d+)MB per file(.*)$", "Dosya başına en fazla $1 MB$2"],
    [r"^(\d+)MB per file(.*)$", "Dosya başına en fazla $1 MB$2"],
    [r"^(\S+) files are not allowed\.?$", "$1 dosyaları desteklenmiyor."],
    [r"^File must be (.+)$", "Dosya türü şunlardan biri olmalı: $1"],
    [r"^File must be (\d+(?:\.\d+)?)\s?MB or smaller\.?$", "Dosya en fazla $1 MB olmalı."],
    [r"^(\d+) rows?$", "$1 satır"],
    [r"^day, (.+) start date$", "$1 başlangıç günü"], [r"^day, (.+) end date$", "$1 bitiş günü"],
    [r"^month, (.+) start date$", "$1 başlangıç ayı"], [r"^month, (.+) end date$", "$1 bitiş ayı"],
    [r"^year, (.+) start date$", "$1 başlangıç yılı"], [r"^year, (.+) end date$", "$1 bitiş yılı"],
    [r"^(.+) start date$", "$1 başlangıç tarihi"], [r"^(.+) end date$", "$1 bitiş tarihi"],
    [r"^(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})$", "AY $2"],
]

# Ana sayfada (window.parent) çalışan çeviri kodu; sayfa değişse de çalışmaya devam eder.
_ANA_KOD = r"""(function () {
  const SOZ = __SOZ__, KALIP = __KALIP__.map(k => [new RegExp(k[0]), k[1]]);
  const AY = {January:'Ocak',February:'Şubat',March:'Mart',April:'Nisan',May:'Mayıs',June:'Haziran',
              July:'Temmuz',August:'Ağustos',September:'Eylül',October:'Ekim',November:'Kasım',December:'Aralık'};
  function cevir(t) {
    if (!t) return t;
    const s = t.trim();
    if (!s) return t;
    if (Object.prototype.hasOwnProperty.call(SOZ, s)) return t.replace(s, SOZ[s]);
    for (const [re, k] of KALIP) {
      const m = s.match(re);
      if (m) {
        let y = k.replace(/[$](\d)/g, (_, i) => m[+i] || '');
        if (y.startsWith('AY ')) y = (AY[m[1]] || m[1]) + y.slice(2);
        return t.replace(s, y);
      }
    }
    return t;
  }
  function isle() {
    const kok = document.body;
    const yur = document.createTreeWalker(kok, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = yur.nextNode())) {
      const p = n.parentElement;
      if (!p || p.closest('[data-testid="stMarkdownContainer"], textarea, input, [contenteditable]')) continue;
      const y = cevir(n.nodeValue);
      if (y !== n.nodeValue) n.nodeValue = y;
    }
    // Takvim gün başlıkları (Pazar ile başlayan 7 tek harfli sütun)
    for (const tr of kok.querySelectorAll('tr')) {
      const th = [...tr.children].filter(e => e.tagName === 'TH');
      if (th.length === 7 && th.every(e => /^[SMTWF]$/.test(e.textContent.trim())))
        th.forEach((e, i) => { e.textContent = ['Pz', 'Pt', 'Sa', 'Ça', 'Pe', 'Cu', 'Ct'][i]; });
    }
    for (const e of kok.querySelectorAll('[title],[aria-label],[placeholder]')) {
      for (const a of ['title', 'aria-label', 'placeholder']) {
        const v = e.getAttribute(a);
        if (v) { const y = cevir(v); if (y !== v) e.setAttribute(a, y); }
      }
    }
  }
  window.__trCeviri = isle;
  isle();
  let bekliyor = false;
  new MutationObserver(() => {
    if (bekliyor) return;
    bekliyor = true;
    requestAnimationFrame(() => { bekliyor = false; isle(); });
  }).observe(document.body, {subtree: true, childList: true, characterData: true,
                             attributes: true, attributeFilter: ['title', 'aria-label', 'placeholder']});
})();"""

_CEVIRI_JS = """<script>
(function () {
  const w = window.parent, d = w.document;
  if (w.__trCeviri) { w.__trCeviri(); return; }
  const sc = d.createElement('script');
  sc.textContent = __KOD__;
  d.head.appendChild(sc);
})();
</script>"""


def turkce_arayuz():
    """Streamlit'in yerleşik İngilizce metinlerini tarayıcıda Türkçeye çevirir (görünmez bileşen)."""
    kod = (_ANA_KOD.replace("__SOZ__", json.dumps(CEVIRI, ensure_ascii=False))
                   .replace("__KALIP__", json.dumps(KALIP, ensure_ascii=False)))
    components.html(_CEVIRI_JS.replace("__KOD__", json.dumps(kod, ensure_ascii=False)), height=0)


def _aktif_mi(yol: str) -> bool:
    """Adres cubugundaki sayfa bu menu ogesi mi?"""

    adres = getattr(
        getattr(st, "context", None),
        "url",
        None
    ) or ""

    sayfa = yol.split("/")[-1].removesuffix(".py")

    return adres.split("?")[0].rstrip("/").endswith("/" + sayfa)


def sidebar_goster(kullanici: dict):
    """Yan menuyu cizer: depo, kullanici, rolune uygun ekranlar ve cikis."""

    st.markdown(STIL, unsafe_allow_html=True)
    turkce_arayuz()

    rol = ROL_ADI.get(
        kullanici["rol"],
        kullanici["rol"]
    )

    with st.sidebar:

        # Logo ve kullanici bilgileri
        st.markdown(
            f'<p class="sb-marka">Martaş İkmal KDS</p>'
            f'<p class="sb-depo">{DEPO_ADI}</p>'
            f'<div class="sb-kullanici">'
            f'<b>{html.escape(kullanici["ad"])}</b><br>'
            f'Rol: {html.escape(rol)}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Kullanici rolune uygun sayfalar
        for sira, (yol, etiket, roller) in enumerate(MENU):

            if kullanici["rol"] not in roller:
                continue

            anahtar = (
                "nav_aktif"
                if _aktif_mi(yol)
                else f"nav_{sira}"
            )

            with st.container(key=anahtar):

                try:
                    st.page_link(
                        yol,
                        label=etiket,
                        use_container_width=True
                    )

                except Exception:
                    st.caption(f"{etiket} (yakında)")

        # Cikis dugmesi
        if st.button("Çıkış", key="cikis_dugmesi", icon=":material/logout:"):

            st.session_state.pop("kullanici", None)

            st.switch_page("app.py")
