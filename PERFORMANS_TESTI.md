# Performans testi (IKM-FOG-1.1)

Amaç: Satış hızı sorgusunun büyük veride indeksi kullandığını ve hızlı kaldığını `EXPLAIN ANALYZE` ile kanıtlamak.
İki bölüm var: A demo veritabanında 2 dakikalık hızlı kontrol, B ayrı veritabanında 1 milyon satırlık tam test.
Süreler bilgisayara göre değişir; değerlendirilen şey **plan satırları** ve indeksli / indekssiz farktır.

Tüm komutlar `ikmal_app` klasöründe, PowerShell'de:

```
$env:Path += ";C:\Program Files\PostgreSQL\16\bin"
$env:PGCLIENTENCODING = "UTF8"
```

## A) Demo veritabanında hızlı kontrol (büyük veri paketi yüklüyken)

```
psql -U postgres -d martas_ikmal -P pager=off -c "EXPLAIN (ANALYZE, BUFFERS, COSTS OFF) SELECT * FROM vw_StokDurumu;"
```

Beklenen (2.000 ürün, 48.217 satış):

| Plan satırı | Anlamı |
|---|---|
| `Index Only Scan using ix_satis_tarih on satis sa (... rows=8177 ...)` | Yalnızca son 30 günün ~8.177 satışı, tabloya gitmeden indeksten okundu |
| `Execution Time: 5-20 ms` civarı | 2.000 ürünün stok durumu |

`rows=` değeri, satışlar `tarih_kaydir.py` ile dünü bitirecek şekilde yüklendiyse 8.177'dir (ERP yolunda 8.0xx civarı).

## B) 1 milyon satırlık tam test (ayrı veritabanı, ~5 dakika)

Otomatik: `.\performans_testi.ps1` (postgres şifresini bir kez sorar). Elle yapmak için:

```
createdb -U postgres martas_perf
psql -U postgres -d martas_perf -q -f sql\grp_A_9_PostgreSQL_Tasarim.sql
psql -U postgres -d martas_perf -q -f sql\grp_A_9_PostgreSQL_Roller.sql
psql -U postgres -d martas_perf -q -f sql\Ikmalonerisiekle.sql
psql -U postgres -d martas_perf -q -f sql\kullanici_ekle.sql
psql -U postgres -d martas_perf -P pager=off -f sql\grp_A_9_PostgreSQL_Performans.sql > performans_sonuc.txt
```

Betik 5.000 ürün ve ~1.003.000 satış satırı üretir, aynı sorguları önce indeksli, sonra `ix_satis_tarih`
geçici olarak kaldırılmış hâlde çalıştırır (işlem sonunda ROLLBACK ile indeks geri gelir).

`performans_sonuc.txt` içinde aranacaklar:

| Ölçüm | İndeksli plan satırı | İndekssiz plan satırı |
|---|---|---|
| Tek ürünün stok durumu | `Index Only Scan using ix_satis_tarih` | `Seq Scan on satis` |
| Tüm ürünlerin stok durumu | `Index Only Scan using ix_satis_tarih` | `Seq Scan on satis` |
| `sp_IkmalOnerisiUret` | `Time:` satırı | `Time:` satırı |

Referans ölçüm (geliştirme ortamı, 1.003.429 satış):

| Sorgu | Eski görünüm, indekssiz | Final (indeksli) |
|---|---|---|
| Tek ürünün stok durumu | 199 ms | 26 ms |
| Stok Durumu (5.000 ürün) | 217 ms | 40 ms |
| sp_IkmalOnerisiUret | 382 ms | 127 ms |

Kendi bilgisayarınızın sonuçlarını rapora bu tablonun yanına yazın. Test bitince isteğe bağlı:
`dropdb -U postgres martas_perf`

## C) Eşzamanlılık (çift transfer) – iki PowerShell penceresi

Onaylanmış bir emir numarası seçin (İkmal Önerileri ekranında Durum = Onaylandı), örnek: 5.

Pencere 1:
```
psql -U postgres -d martas_ikmal
BEGIN;
CALL sp_TransferYap(5, 2);
-- COMMIT yazmadan bekleyin
```
Pencere 2 (Pencere 1 beklerken):
```
psql -U postgres -d martas_ikmal -c "CALL sp_TransferYap(5, 2);"
```
Pencere 2 bekler (satır kilidi). Pencere 1'de `COMMIT;` yazınca Pencere 2
"Yalnızca onaylanmış emirler transfer edilebilir" hatasıyla reddedilir; stok yalnızca bir kez düşer.
(2 = depo personeli kullanıcısının KullaniciID'si; farklıysa `SELECT KullaniciID, Rol FROM Kullanici;` ile bakın.)
