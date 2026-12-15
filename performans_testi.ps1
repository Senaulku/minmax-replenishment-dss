# Performans testi (IKM-FOG-1.1): ayrı martas_perf veritabanında 1 milyon satış satırıyla EXPLAIN ANALYZE.
# Kullanım (ikmal_app klasöründe):  powershell -ExecutionPolicy Bypass -File .\performans_testi.ps1
$ErrorActionPreference = "Continue"
$env:Path += ";C:\Program Files\PostgreSQL\16\bin"
$env:PGCLIENTENCODING = "UTF8"
if (-not $env:PGPASSWORD) {
    $sifre = Read-Host "postgres sifresi" -AsSecureString
    $env:PGPASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sifre))
}
Set-Location $PSScriptRoot

Write-Host "1/3 martas_perf veritabani kuruluyor..."
dropdb -U postgres --if-exists martas_perf
createdb -U postgres martas_perf
foreach ($f in "grp_A_9_PostgreSQL_Tasarim.sql", "grp_A_9_PostgreSQL_Roller.sql", "Ikmalonerisiekle.sql", "kullanici_ekle.sql") {
    psql -U postgres -d martas_perf -q -v ON_ERROR_STOP=1 -f "sql\$f" 2>$null | Out-Null
}

Write-Host "2/3 1 milyon satis uretiliyor ve olculuyor (birkac dakika)..."
psql -U postgres -d martas_perf -P pager=off -f sql\grp_A_9_PostgreSQL_Performans.sql > performans_sonuc.txt 2>&1

Write-Host "3/3 Ozet (tam cikti: performans_sonuc.txt)"
Select-String -Path performans_sonuc.txt -Pattern "satis_satiri|^ +[0-9]{6,}|Index Only Scan using ix_satis_tarih|Seq Scan on satis|Execution Time|Time: [0-9]+" |
    ForEach-Object { $_.Line.Trim() }

Remove-Item Env:PGPASSWORD
