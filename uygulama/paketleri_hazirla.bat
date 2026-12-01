@echo off
rem Internet baglantisi OLAN bir bilgisayarda calistirilir. Gerekli paketleri "paketler"
rem klasorune indirir. Bu klasorle birlikte kopyalanan program, internet baglantisi
rem OLMAYAN bilgisayarda kurulum.bat ile kurulabilir.
rem Not: Iki bilgisayarda Python surumu (or. 3.14) ve Windows mimarisi (64 bit) ayni olmalidir.
cd /d "%~dp0"
rem -c requirements-kilit.txt: en guncel surumler degil, programin test edildigi surumler indirilir
python -m pip download -r requirements.txt -c requirements-kilit.txt -d paketler
pause
