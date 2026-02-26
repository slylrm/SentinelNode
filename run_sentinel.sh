#!/bin/bash
# SentinelNode - Başlatma Scripti (Linux/Mac)

# Renkler
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # Reset

clear

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════╗"
echo "║           SentinelNode - Network Monitoring Agent         ║"
echo "║        Host-Based Savunsa Amacli Izleme Sistemi          ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Python kontrolü
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[HATA] Python3 kurulu değil!${NC}"
    exit 1
fi

# Virtual Environment kontrolü
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}[HAZIRLIK] Virtual Environment oluşturuluyor...${NC}"
    python3 -m venv venv
    echo
fi

# venv aktif et
source venv/bin/activate

# Bağımlılıklar kontrolü
echo -e "${YELLOW}[HAZIRLIK] Bağımlılıklar kontrol ediliyor...${NC}"
if ! python -c "import psutil; import numpy; import colorama" 2>/dev/null; then
    echo -e "${YELLOW}[KURULUM] Eksik bağımlılıklar yükleniyor...${NC}"
    pip install -r requirements.txt
    echo
fi

# config.json kontrolü
if [ ! -f "config.json" ]; then
    echo -e "${RED}[HATA] config.json dosyası bulunamadı!${NC}"
    exit 1
fi

# Programı çalıştır
echo -e "${BLUE}[BAŞLATMA] SentinelNode başlatılıyor...${NC}"
echo -e "${BLUE}           Çıkmak için: CTRL+C${NC}"
echo

python main.py

# Deactivate
deactivate
