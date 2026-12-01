# Programin calismasi icin gerekenleri kontrol eder: Python, sanal ortam (.venv), paketler ve OCR dil dosyalari.
# Sonucu gereksinim_durumu.js dosyasina yazar; gereksinimler.html bu dosyayi okuyup durumu ve indirme
# baglantilarini gosterir. Eksik varsa cikis kodu 1, her sey hazirsa 0 olur.
# BASLAT.bat ve KURULUM.bat tarafindan cagrilir. (Turkce karakter kullanilmadi: Windows PowerShell 5.1
# dosyayi kodlamasina gore yanlis okuyabiliyor; Turkce metinler HTML sayfasinda.)
param([switch]$Ac, [switch]$Sessiz)   # -Ac: sayfayi her durumda ac, -Sessiz: hic acma (testler icin)

$uyg = $PSScriptRoot
$durum = [ordered]@{
    tarih        = (Get-Date -Format "dd.MM.yyyy HH:mm")
    python       = $null      # bulunan Python surumu
    python_tamam = $false     # 3.11 veya ustu mu
    sanal_ortam  = $false     # KURULUM.bat calistirilmis mi
    paketler     = @()
    ocr          = @()
    tamam        = $false
}

function Python-Surumu($komut, $ekArgumanlar) {
    if (-not (Get-Command $komut -ErrorAction SilentlyContinue)) { return $null }
    try {
        $s = & $komut @ekArgumanlar -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $s) { return "$s".Trim() }
    } catch {}
    return $null      # Windows'un "Microsoft Store'dan yukle" kisayolu da buraya duser
}

# 1) Sanal ortam: once programin kendi klasorunde, sonra gelistirme bilgisayarindaki yerde aranir
$venv = $null
foreach ($aday in @("$uyg\.venv\Scripts\python.exe", "$uyg\..\..\.venv\Scripts\python.exe")) {
    if (Test-Path $aday) { $venv = $aday; break }
}

if ($venv) {
    $durum.sanal_ortam = $true
    try {
        $cikti = & $venv "$uyg\gereksinim_kontrol.py" 2>$null | Out-String
        $k = $cikti | ConvertFrom-Json
        $durum.python = $k.python
        $durum.paketler = @($k.paketler)
    } catch {}
}

# Sanal ortam yoksa (veya kontrol calismadiysa) gereken surumler requirements.txt dosyasindan okunur
if ($durum.paketler.Count -eq 0 -and (Test-Path "$uyg\requirements.txt")) {
    foreach ($satir in Get-Content "$uyg\requirements.txt") {
        if ($satir -match '^\s*([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.]+)') {
            $durum.paketler += [ordered]@{ ad = $Matches[1]; gereken = $Matches[2]; kurulu = $null; durum = "eksik" }
        }
    }
}

# 2) Sanal ortam yoksa bilgisayardaki Python aranir (KURULUM.bat bunu kullanacak)
if (-not $durum.python) { $durum.python = Python-Surumu "py" @("-3") }
if (-not $durum.python) { $durum.python = Python-Surumu "python" @() }

if ($durum.python) {
    $p = $durum.python.Split(".")
    $durum.python_tamam = ([int]$p[0] -gt 3) -or ([int]$p[0] -eq 3 -and [int]$p[1] -ge 11)
}

# 3) OCR dil dosyalari (eksikse program calisir ama taranmis sayfalari okuyamaz)
foreach ($dil in @("tur", "eng")) {
    $durum.ocr += [ordered]@{ ad = $dil; var = (Test-Path "$uyg\tessdata\$dil.traineddata") }
}

$paketlerTamam = $durum.sanal_ortam -and $durum.paketler.Count -gt 0 -and
                 -not ($durum.paketler | Where-Object { $_.durum -eq "eksik" })
$durum.tamam = $durum.python_tamam -and $paketlerTamam

$json = $durum | ConvertTo-Json -Depth 5
[System.IO.File]::WriteAllText("$uyg\gereksinim_durumu.js", "window.DURUM = $json;", [System.Text.UTF8Encoding]::new($false))

if (-not $Sessiz -and ($Ac -or -not $durum.tamam)) { Start-Process "$uyg\gereksinimler.html" }
if ($durum.tamam) { exit 0 } else { exit 1 }
