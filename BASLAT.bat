@echo off
title Ders Kitabi Denetleyici
rem Programin arayuzunu baslatir; tarayici kendiliginden acilir.
cd /d "%~dp0uygulama"

rem Streamlit ilk calistirmada e-posta adresi soruyor. Bos bir kimlik dosyasi
rem olusturarak bu soruyu atliyoruz (Streamlit'in kendisi de cevap verilince ayni dosyayi yazar).
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
    if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
    > "%USERPROFILE%\.streamlit\credentials.toml" (
        echo [general]
        echo email = ""
    )
)

rem Gereksinim kontrolu: Python, sanal ortam, paketler ve OCR dosyalari. Eksik varsa tarayicida
rem eksikleri ve resmi indirme baglantilarini gosteren gereksinimler.html sayfasi acilir.
echo Gereksinimler kontrol ediliyor...
powershell -NoProfile -ExecutionPolicy Bypass -File "gereksinimler.ps1"
if errorlevel 1 (
    echo.
    echo [HATA] Programin calismasi icin gereken bilesenler eksik.
    echo Tarayicida acilan "Gereksinimler" sayfasindaki adimlari uygulayin.
    pause
    exit /b 1
)

rem Gelistirme bilgisayarinda proje klasorunun disindaki sanal ortam da kullanilabilir
if exist ".venv\Scripts\python.exe" (
    set PYTHON=".venv\Scripts\python.exe"
) else (
    set PYTHON="..\..\.venv\Scripts\python.exe"
)

echo ============================================================
echo   Ders Kitabi Denetleyici calisiyor.
echo   Tarayicida once acilis ekrani, sonra http://localhost:8501 acilacak.
echo   Program kullanildigi surece bu pencereyi KAPATMAYIN.
echo   Kapatmak icin bu pencereyi kapatin.
echo   Teknik hata kayitlari: uygulama\hata_gunlugu.txt
echo ============================================================

rem Acilis (yukleme) ekrani: program hazir olunca kendiliginden uygulamaya gecer
start "" "%~dp0uygulama\acilis.html"

rem headless: tarayiciyi Streamlit degil acilis ekrani acar (iki sekme acilmasin)
%PYTHON% -m streamlit run arayuz.py --server.headless true 2> hata_gunlugu.txt
pause
