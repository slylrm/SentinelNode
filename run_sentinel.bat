@echo off
REM SentinelNode - Başlatma Scripti (Windows)
REM Administrator olarak çalıştırılmalıdır

setlocal enabledelayedexpansion

color 0B
cls

echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║           SentinelNode - Network Monitoring Agent         ║
echo ║        Host-Based Savunsa Amacli Izleme Sistemi          ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

REM Admin izni kontrolü
openfiles.exe 1>nul 2>nul
if errorlevel 1 (
    color 0C
    echo [HATA] Bu program Administrator izinleriyle çalıştırılmal
    echo        Lütfen cmd.exe'yi sağ tıklayıp "Yönetici olarak çalıştır" seçin
    echo.
    pause
    exit /b 1
)

color 0B

REM Python kontrolü
python --version >nul 2>nul
if errorlevel 1 (
    color 0C
    echo [HATA] Python kurulu değil!
    echo        https://www.python.org/'den Python 3.11+ yükleyin
    echo.
    pause
    exit /b 1
)

REM Virtual Environment kontrolü
if not exist "venv\" (
    color 0E
    echo [HAZIRLIK] Virtual Environment oluşturuluyor...
    python -m venv venv
    echo.
)

REM venv aktif et
call venv\Scripts\activate.bat

REM Bağımlılıklar kontrolü
echo [HAZIRLIK] Bağımlılıklar kontrol ediliyor...
pip show psutil >nul 2>nul
if errorlevel 1 (
    color 0E
    echo [KURULUM] Eksik bağımlılıklar yükleniyor...
    pip install -r requirements.txt
    echo.
)

REM config.json kontrolü
if not exist "config.json" (
    color 0C
    echo [HATA] config.json dosyası bulunamadı!
    echo.
    pause
    exit /b 1
)

REM Programı çalıştır
color 0B
echo.
echo [BAŞLATMA] SentinelNode başlatılıyor...
echo             Çıkmak için: CTRL+C
echo.

python main.py

REM Temizleme
deactivate
endlocal
