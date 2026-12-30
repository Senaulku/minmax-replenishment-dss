# Martaş İkmal KDS — Depo İçi Dinamik Min-Max İkmal Karar Destek Sistemi

> **EN:** A PostgreSQL + Streamlit decision support system that computes dynamic Min-Max thresholds from recent sales
> and generates replenishment orders from the B2B reserve area to the Mezzanine picking area of an automotive
> spare-parts warehouse. Built as the term project of the Database Management Systems course (ESOGÜ, 2026-27 Fall).

Otomotiv yedek parça deposunda Mezanin (toplama) alanındaki stok, son satışlardan hesaplanan dinamik bir minimumun
altına düştüğünde sistem B2B (yedek) alanından ikmal önerisi üretir. Yönetici öneriyi onaylar, depo personeli
transferi yapar; her adım stok hareketi ve denetim kaydı olarak saklanır.

Eskişehir Osmangazi Üniversitesi · Bilgisayar Mühendisliği · Veri Tabanı Yönetim Sistemleri dersi dönem projesi
(A Şubesi, Grup 9). Proje, Martaş Otomotiv'in depo ikmal senaryosuna göre geliştirilmiştir.
Repodaki veriler gerçek firma verisi değildir; demo için üretilmiş simülasyon verisidir (`erp/`, 100 ve 2.000 ürün).

---

## Ekran görüntüleri · Screenshots

**Stok Durumu** · Stock status with dynamic Min-Max thresholds

![Stok Durumu ekranı](assets/screenshots/stok-durumu.png)

**İkmal Önerileri** · Replenishment proposals with bulk approval

![İkmal Önerileri ekranı](assets/screenshots/ikmal-onerileri.png)

**Analiz ve Raporlar** · Urgency ranking and reports

![Analiz ve Raporlar ekranı](assets/screenshots/analiz.png)

---

## English summary

When stock in the Mezzanine picking area falls below a minimum calculated from recent sales, the system proposes a
transfer from the B2B reserve area. A manager approves the proposal, warehouse staff complete the transfer, and every
step is stored as a stock movement and an audit record.

**Features**

- Dynamic Min-Max thresholds per product, based on average daily sales (last 30 days by default)
- Replenishment proposals with bulk approve / reject, and alerts when the reserve area cannot cover the need
- Data import from an ERP database (`postgres_fdw`, can be scheduled) or from Excel/CSV files, with row-by-row validation
- Separate manager and warehouse staff roles, enforced with database permissions
- Audit log that cannot be updated or deleted, analytics page, optional e-mail notifications
- 39 automated SQL tests

**Tech stack:** PostgreSQL 16 (PL/pgSQL, postgres_fdw) · Python 3.11+ · Streamlit · psycopg 3 · pandas

**Setup:** Follow [KURULUM.md](KURULUM.md) (in Turkish; the commands can be copied as they are). In short: install
`requirements.txt`, copy `.streamlit/secrets.example.toml` to `secrets.toml`, run the six SQL files listed in section 4,
load the ERP simulation from `erp/` (section 7), then run `python -m streamlit run app.py`.

The user interface is in Turkish. All data in this repository is simulated, not real company data.

---

## Nasıl çalışır?

| Adım | Ne olur |
|---|---|
| 1. Veri aktarımı | ERP ve depo stok sisteminin veritabanından doğrudan (`postgres_fdw`, zamanlanmış görevle her gece) ya da Excel/CSV dosyasıyla gelen veri önce ara tablolara (staging) alınır, satır satır doğrulanır; yalnızca hatasız satırlar ana tablolara aktarılır, hatalı satırlar nedenleriyle raporlanır. |
| 2. Satış hızı | Her ürün için bugün hariç son *N* günün (varsayılan 30) ortalama günlük satışı hesaplanır. |
| 3. Dinamik eşikler | `Minimum stok = ⌈hız × MinGün⌉`, `Hedef stok = ⌈hız × HedefGün⌉` (hız = dönem satışı / N, yuvarlanmamış). Gün değerleri genel ya da ürüne özel olarak ayarlanabilir. |
| 4. İkmal önerisi | Mezanin stoğu minimumun altına düşen ürün için `MIN(Hedef − Mezanin, B2B)` adet önerilir. B2B yetmezse öneri "kısmi" olur ve alarm açılır. |
| 5. Onay ve transfer | Yönetici öneriyi onaylar ya da reddeder; depo personeli onaylanan görevi tamamlar, stok tek bir işlemde (transaction) güncellenir. |
| 6. İzlenebilirlik | Her stok değişikliği ve emir durumu değişikliği değiştirilemez denetim günlüğüne yazılır. |

## Ekranlar

| Rol | Ekran | İşlev |
|---|---|---|
| Yönetici | Stok Durumu | Ürün bazında stok, satış hızı, stoğun kaç gün yeteceği, Min/Hedef stok ve ikmal ihtiyacı; kritik ürünler en üstte ve vurgulu; Tümü / İkmal gereken / Kritik filtresi, arama, Excel'e aktarma |
| Yönetici | Veri Yükleme | ERP veritabanından tek tıkla veri alma; dış sistem dosyalarını yükleme, doğrulama özeti, hatalı satırlar ve Excel çıktısı |
| Yönetici | Parametre ve Kod Eşleme | Genel / ürüne özel Min-Max gün değerleri, dış sistem ürün kodu eşlemeleri (tek tek ya da Excel ile toplu) |
| Yönetici | İkmal Önerileri | Öneri üretme; en acil emir en üstte; sayfalar arası seçim ve "tümünü seç" ile toplu onay / red; durum filtresi, kod veya adla arama |
| Yönetici | Kritik Stok Alarmları | B2B stoğu yetersiz ürünler; kritik / uyarı ayrımı ve filtresi, alarm kapatma ve geçmiş |
| Yönetici | Hareket ve Denetim | Stok hareketleri ve denetim günlüğü (salt okunur); Excel ve JSON çıktısı |
| Yönetici | Analiz ve Raporlar | Aciliyet sırası, stok mutabakatı, kaynak bazında aktarım hataları, kronik alarmlar, emir süreleri |
| Depo Personeli | Transfer Görevlerim | Onaylanmış görevleri arama ve onay adımıyla tamamlama |

## Veritabanı tasarımı (öne çıkanlar)

- **16 tablo**: ürün, stok, satış, ikmal emri, alarm, stok hareketi, denetim günlüğü, parametre, kod eşleme, kullanıcı, staging tabloları ve aktarım kayıtları
- **Görünümler**: `vw_GunlukSatisHizi`, `vw_AylikSatisHizi`, `vw_StokDurumu` (eşikler yuvarlanmış günlük hızdan değil ham satış toplamından hesaplanır, yalnızca sonuç yukarı yuvarlanır; kayıt tutulmaz, her sorguda günceldir) ve 5 analitik görünüm (aciliyet sırası, stok mutabakatı, aktarım hataları, kronik alarmlar, emir süreleri)
- **Saklı yordamlar**: `sp_ExcelVeriDogrula` (doğrulama ve aktarım), `sp_IkmalOnerisiUret` (küme tabanlı öneri üretimi), `sp_EmirKararVer` (onay / red), `sp_TransferYap` (tek transaction içinde transfer), `sp_ErpSenkronize` (ERP veritabanından artımlı veri alma)
- **Tetikleyiciler**: emir durum geçişleri ve rol kontrolü, stok ve emir denetimi, `Satis` / `StokHareketi` / `DenetimLog` tablolarının değiştirilemezliği (UPDATE, DELETE ve TRUNCATE engeli), genel parametrenin korunması
- **Performans**: `ix_satis_tarih` kapsayan indeksiyle satış hızı dönemi Index Only Scan ile okunur; 1 milyon satış satırında Stok Durumu sorgusu ~40 ms (`EXPLAIN ANALYZE`, `sql/grp_A_9_PostgreSQL_Performans.sql`)
- **Bütünlük**: ürün başına tek açık emir ve tek açık alarm (kısmi benzersiz indeksler), ürün-gün başına tek satış kaydı
- **Güvenlik**: üç ayrı veritabanı rolü (`ikmal_auth`, `rol_yonetici`, `rol_depo_personeli`), sütun düzeyinde yetkiler, `SECURITY DEFINER` + sabit `search_path`, PBKDF2 ile saklanan uygulama şifreleri

## Teknolojiler

PostgreSQL 16 (PL/pgSQL, postgres_fdw) · Python 3.11+ · Streamlit · psycopg 3 · pandas · openpyxl

## Klasör yapısı

```
├── app.py                    Giriş ekranı ve rol bazlı yönlendirme
├── db.py                     Veritabanı bağlantısı, oturum ve yardımcılar
├── ui.py                     Ortak kenar çubuğu ve stil
├── email_notifications.py    Alarm ve hatalı aktarım e-posta bildirimleri
├── make_user.py              Kullanıcı ekleme betiği (PBKDF2)
├── erp_senkron.py            ERP veritabanından otomatik alma (zamanlanmış görev)
├── PERFORMANS_TESTI.md       EXPLAIN ANALYZE ve eşzamanlılık testi rehberi (performans_testi.ps1)
├── pages/                    8 ekran
├── assets/                   Sekme simgesi (favicon) ve ekran görüntüleri
├── sql/                      Şema, roller, yordamlar, doğrulama, analitik görünümler, ERP bağlantısı, performans ve testler
├── erp/                      Demo için ERP simülasyon veritabanı (martas_erp; 100 ve 2.000 ürünlük sürüm)
├── .streamlit/               config.toml, secrets.example.toml
├── requirements.txt
└── KURULUM.md                Adım adım kurulum (Windows)
```

## Kurulum

Ayrıntılı adımlar **[KURULUM.md](KURULUM.md)** dosyasındadır. Kısaca:

```
python -m pip install -r requirements.txt
copy .streamlit\secrets.example.toml .streamlit\secrets.toml
# sql/ klasöründeki dosyalar KURULUM.md'deki sırayla çalıştırılır
python -m streamlit run app.py
```

> `secrets.toml` gerçek şifreler içerir ve `.gitignore` ile repoya alınmaz. Örnek ayarlar `secrets.example.toml` dosyasındadır.

## Testler

`sql/grp_A_9_PostgreSQL_Test.sql`: ayrı ve boş bir veritabanında çalıştırılan **39 otomatik test**. Eşik hesapları,
öneri üretimi, durum geçişleri, rol yetkileri, değiştirilemezlik kuralları, veri doğrulama ve stok mutabakatını kapsar.

## Ekip

| Üye | Görev |
|---|---|
| Sena Ülkü | Veritabanı Mimarı ve Sistem Analisti |
| Mariam Saied Abdelhammed Mahmoud İbrahim | Veri Entegrasyonu ve Test |
| Nazanin Safari | Grup Koordinatörü – Veri Bütünlüğü ve Dokümantasyon |

Ders: Veri Tabanı Yönetim Sistemleri · Prof. Dr. Ahmet Yazıcı · ESOGÜ Bilgisayar Mühendisliği · 2026-27 Güz

## My role (Sena Ülkü)

**Database architect, system analyst and final application developer**

- Designed the PostgreSQL schema and wrote the test scripts
- Built the 2,000-product, 180-day ERP simulation database
- Connected the app to the ERP database with `postgres_fdw` and a scheduled sync
- Finalized the Streamlit app: analytics page, bulk approval, critical-stock alerts, detailed e-mail notifications
- Tuned and tested query performance
