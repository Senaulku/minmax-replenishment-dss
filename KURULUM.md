# Martaş İkmal KDS — Kurulum ve Çalıştırma (Windows)

VTYS A Şubesi · Grup 9 · Depo İçi Dinamik Min-Max İkmal Karar Destek Sistemi

## 1. Gereksinimler
- PostgreSQL 16 (servis çalışır durumda)
- Python 3.11 veya üstü

## 2. Python paketleri
`ikmal_app` klasöründe PowerShell açın:
```
python -m pip install -r requirements.txt
```

## 3. Ayar dosyası
`.streamlit\secrets.example.toml` dosyasını aynı klasöre `secrets.toml` adıyla kopyalayın.
Veritabanı rol şifreleri `sql\grp_A_9_PostgreSQL_Roller.sql` ile aynıdır; değiştirmeniz gerekmez.

## 4. Veritabanı
PowerShell'de sırayla (PostgreSQL farklı bir klasördeyse yolu ona göre düzeltin):
```
$env:Path += ";C:\Program Files\PostgreSQL\16\bin"
$env:PGCLIENTENCODING = "UTF8"
createdb -U postgres -E UTF8 -T template0 martas_ikmal
```
SQL dosyalarını **bu sırayla** çalıştırın:

| Sıra | Komut |
|---|---|
| 1 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_Tasarim.sql` |
| 2 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_Roller.sql` |
| 3 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\Ikmalonerisiekle.sql` |
| 4 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\Grp_A_9_PostgreSQL_Dogrulama.sql` |
| 5 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_Analitik.sql` |
| 6 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\kullanici_ekle.sql` |

"NOTICE: ... does not exist, skipping" satırları normaldir.

**Daha önce kurulmuş, verisi yüklü bir veritabanını güncellemek için** (veri silinmez):
```
psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_Guncelleme.sql
psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_Analitik.sql
```
(Satış hızı görünümünün hızlı sürümü ve `ix_satis_tarih` indeksi; Analiz ekranı için analitik görünümler.)

## 5. Çalıştırma
```
python -m streamlit run app.py
```
Tarayıcıda `http://localhost:8501` açılır.

| Rol | E-posta | Şifre |
|---|---|---|
| Yönetici | admin@martas.com.tr | Admin123! |
| Depo Personeli | depo@martas.com.tr | Depo123! |

E-posta bildirimi için `secrets.toml` içinde `SMTP_USER`, `SMTP_PASSWORD` (Gmail **uygulama şifresi**, 16 hane)
ve `BILDIRIM_ALICI` doldurulur. `BILDIRIM_ALICI` boşsa bildirim Kullanici tablosundaki yönetici adreslerine gider.

Sayfalar arasında soldaki menüyle gezin; tarayıcıyı yenilemek (F5) oturumu kapatır.

## 6. Demo verisi (`veri` klasörü)
**Önce satış tarihlerini kaydırın.** Satış hızı "bugün hariç son 30 gün" üzerinden hesaplanır;
dosyalardaki satışlar 15.10–13.11.2026 arasındadır. `veri` klasöründe:
```
python tarih_kaydir.py
```
Kaydırılmış 03 ve 13 dosyaları `demo_<tarih>` klasörüne yazılır; satış yüklemesinde bunları kullanın.

Yükleme sırası (Yönetici):

| Sıra | Ekran | Dosya | Kaynak / Tür |
|---|---|---|---|
| 1 | Veri Yükleme | 01_ERP_Urun.xlsx | ERP / Ürün |
| 2 | Veri Yükleme | 02_DEPO_STOK_Stok.xlsx | DEPO_STOK / Stok |
| 3 | Veri Yükleme | demo_<tarih>\03_ERP_Satis.xlsx | ERP / Satış |
| 4 | Parametre ve Kod Eşleme | 05_SLIMSTOCK_UrunKodEsleme.xlsx | Excel'den toplu yükle |
| 5 | Veri Yükleme | 04_SLIMSTOCK_Stok.xlsx | SLIMSTOCK / Stok |

Ardından İkmal Önerileri → "İkmal Önerilerini Üret" → onay → Depo Personeli ile transfer.
Kirli dosyalar (11–14) ayrı, boş bir veritabanında test edilmelidir (ayrıntı: `veri\README_ADIM3_FINAL.txt`).

**Büyük veri seti (`veri_buyuk` klasörü, 2.000 ürün / 180 gün):** aynı dosya adları ve aynı yükleme sırası.
Tarih kaydırma ve beklenen sonuçlar: `veri_buyuk\README.txt` ve `00_Veri_Seti_Aciklama.xlsx` (Beklenen_Sonuclar sayfası).

## 7. ERP veritabanı bağlantısı (dosyasız veri alma)
Ürün, satış ve stok verisi Excel yerine doğrudan kaynak sistemin veritabanından okunabilir
(PostgreSQL `postgres_fdw`). Demo için firmanın ERP'sini temsil eden ayrı bir `martas_erp` veritabanı kurulur:

| Sıra | Komut |
|---|---|
| 1 | `psql -U postgres -P pager=off -f erp\grp_A_9_ERP_Simulasyon_Buyuk.sql` (2.000 ürün, 180 gün; demo için önerilen) — ya da küçük sürüm `erp\grp_A_9_ERP_Simulasyon.sql` (100 ürün) |
| 2 | `psql -U postgres -d martas_ikmal -P pager=off -f sql\grp_A_9_PostgreSQL_ErpBaglanti.sql` |

- 1\. adım ERP veritabanını her çalıştırıldığında baştan kurar; satış tarihleri o güne göre üretilir
  (son satış günü = 2 gün önce), tarih kaydırma gerekmez.
- 2\. adımın sonunda ERP'deki kayıt sayıları listelenir (büyük: 2000 / 2000 / 48217, küçük: 100 / 100 / 376);
  bağlantı çalışıyor demektir. ERP veritabanı değiştirildiğinde 2. adım tekrar çalıştırılmaz.
- Uygulamada **Veri Yükleme → "Kaynak sistem veritabanından al"**. Stok tablosu boşken (ilk alım)
  Ürünler, Satışlar ve Stok bakiyeleri üçü de işaretli gelir; sonraki alımlarda Stok bakiyeleri işaretsiz gelir. Sonraki alımlarda satışların yalnızca yeni günleri okunur.
- ERP'de yeni bir iş günü oluşturmak (demo): `psql -U postgres -d martas_erp -c "CALL sim_yeni_gun();"`
  → uygulamada tekrar "ERP'den şimdi al" → yalnızca dünün satışları gelir.
- Excel yüklemesi yedek yol olarak çalışmaya devam eder. Aynı veritabanında hem Excel'le hem ERP'den satış
  yüklenirse, zaten yüklenmiş günler reddedilir (mükerrer satış oluşmaz).

**Zamanlanmış görev (her gece otomatik alma + öneri üretme):**
```
python erp_senkron.py           (ürün + satış, ardından İkmal Önerilerini Üret)
python erp_senkron.py --stok    (depo stok bakiyelerini de alır)
```
Windows Görev Zamanlayıcı → Temel Görev Oluştur → Günlük 02:00 → Program: `python`,
Bağımsız değişken: `erp_senkron.py`, Başlangıç konumu: `ikmal_app` klasörü.

**Gerçek ERP'ye geçiş:** `grp_A_9_PostgreSQL_ErpBaglanti.sql` başındaki sunucu adresi, veritabanı adı ve
okuma kullanıcısı değiştirilir. ERP MS SQL Server ise `tds_fdw`, Oracle ise `oracle_fdw` kullanılır; yordam aynı kalır.

## 8. Performans testi
Ayrıntılı rehber: `PERFORMANS_TESTI.md`. Tek komutla: `powershell -ExecutionPolicy Bypass -File .\performans_testi.ps1`
(ayrı `martas_perf` veritabanında ~1 milyon satış satırı; sonuç `performans_sonuc.txt`).

## 9. Otomatik testler
`sql\grp_A_9_PostgreSQL_Test.sql` yalnızca **ayrı, boş** bir veritabanında, 4. adımdaki 6 dosyadan sonra çalıştırılır
(39 test). Aynı veritabanında ikinci kez çalıştırılırsa açılış hareketleri çoğalır ve T38 başarısız görünür.

## 10. Kullanıcı ekleme / şifre değiştirme
`make_user.py` içindeki listeyi düzenleyip `python make_user.py` çalıştırın; oluşan `kullanici_ekle.sql`'i veritabanına uygulayın.
