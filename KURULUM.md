# SentinelNode - Kurulum ve Başlatma Kılavuzu

## 🚀 Hızlı Başlangıç (5 Dakika)

### Windows PowerShell'de:

```powershell
# 1. Proje klasörüne git
cd c:\Users\slnyl\Desktop\ag\sentinelnode

# 2. Virtual Environment oluştur
python -m venv venv

# 3. Aktif et
.\venv\Scripts\Activate.ps1

# 4. Bağımlılıkları kur
pip install -r requirements.txt

# 5. Administrator olarak çalıştır
python main.py
```

---

## 📋 Adım Adım Kurulum

### Ön Gereksinimler

- ✅ Python 3.11+ (kontrol: `python --version`)
- ✅ Windows 10/11
- ✅ Administrator erişimi
- ✅ İnternet bağlantısı (ilk kurulum için)

### 1. Python Kurulumu

Windows mağazası veya python.org'dan:

```powershell
# Kontrol
python --version
pip --version
```

### 2. Proje Klonlama/Hazırlanması

```powershell
cd c:\Users\slnyl\Desktop\ag
# Klasör zaten var: sentinelnode
cd sentinelnode
```

### 3. Virtual Environment

Virtual environment, sistem Python'unuzu etkilemeden
bağımlılıkları yönetir.

```powershell
# Oluştur
python -m venv venv

# Veya conda kullanıyorsan
conda create -n sentinelnode python=3.11

# Windows PowerShell aktivasyonu
.\venv\Scripts\Activate.ps1

# Windows CMD aktivasyonu
venv\Scripts\activate.bat

# Mac/Linux
source venv/bin/activate
```

Script hatasıysa:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

### 4. Bağımlılıklar

```powershell
# En güvenli yol
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Veya manuel
pip install psutil==5.9.0
pip install numpy==1.24.0
pip install colorama==0.4.6

# Kontrol
pip list
```

### 5. Konfigürasyon

`config.json` dosyasını ihtiyaçlarına göre düzenle:

```json
{
  "monitoring": {
    "check_interval": 5        // Her N saniyede kontrol
  },
  "risk_scoring": {
    "unknown_ip": 10          // Risk faktörleri
  }
}
```

---

## ▶️ Çalıştırma

### Temel Çalıştırma

```powershell
# Venv aktif iken
python main.py
```

### Administrator Ayrıcalığı

Network bağlantılarını okumak için Admin gereklidir.

**Seçenek 1: CMD'deki Admin olarak**

```powershell
# Windows'ta powershell veya cmd'yi Admin olarak aç
# Sağ tıkla → "Run as Administrator"
# Sonra:
cd c:\Users\slnyl\Desktop\ag\sentinelnode
.\venv\Scripts\Activate.ps1
python main.py
```

**Seçenek 2: Batch Script**

`run_sentinel.bat` oluştur:

```batch
@echo off
cd /d c:\Users\slnyl\Desktop\ag\sentinelnode
venv\Scripts\activate.bat
python main.py
pause
```

Sağ tıkla → "Run as Administrator"

### Arka Planda Çalıştırma

```powershell
# Output dosyasına yönlendir
python main.py > sentinel_output.log 2>&1

# Veya Windows Task Scheduler'a ekle
```

---

## 🎯 İlk Çalıştırma Nedir?

**30 Dakikalık Öğrenme Modu**

Başladığında, program normal davranışı tanır:

```
ÖĞRENME MODU AKTIF
  İlerleme: [.........................] 50.0%
  Kalan: 900 saniye
  IP'ler: 45
  Portlar: 32
  Process'ler: 18
```

Bu sürede:
- ✅ Normal IP'ler kaydedilir
- ✅ Standart portlar öğrenilir
- ✅ Process → IP eşleştirmeleri bulunur
- ✅ Baseline snapshot oluşturulur

**Sonra:**
- Kontrol modu başlar
- Anomaliler tespit edilir
- Risk puanları hesaplanır

---

## 📊 Çıktı Örnekleri

### Terminal Çıktısı

```
╔════════════════════════════════════════════════════════════╗
║            SentinelNode - Network Monitoring Agent        ║
║         Host-Based Savunma Amaçlı İzleme Sistemi         ║
╚════════════════════════════════════════════════════════════╝

📚 ÖĞRENME MODU AKTIF
  İlerleme: [████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░] 20.0%
  Kalan zaman: 1440 saniye
  Öğrenilen IP'ler: 25
  Öğrenilen Portlar: 18
  Öğrenilen İşlemler: 12
```

### Dosya Çıktıları

**`logs/sentinel_20260225_143045.log`** (JSON):
```json
{"timestamp": "2026-02-25T14:30:45.123", "level": "INFO", "message": "İzleme başladı"}
{"timestamp": "2026-02-25T14:30:50.456", "level": "DEBUG", "message": "Bağlantı toplama"}
{"timestamp": "2026-02-25T14:31:00.789", "level": "WARNING", "message": "Yüksek risk tespit"}
```

**`current_baseline.json`**:
```json
{
  "generated_at": "2026-02-25T14:00:00",
  "total_learned_ips": 45,
  "total_processes": 18,
  "ips": ["142.250.80.14", "8.8.8.8", ...],
  "processes": {
    "chrome.exe": {
      "connection_count": 5,
      "connections": [
        {"ip": "142.250.80.14", "port": 443},
        {"ip": "142.251.41.14", "port": 443}
      ]
    }
  }
}
```

**`sentinel.db`** (SQLite):
```sql
SELECT * FROM risk_events 
WHERE risk_level = 'Yüksek Risk'
LIMIT 5;
```

---

## 🔧 Sorun Giderme

| Hata | Çözüm |
|------|-------|
| "Permission Denied" | Admin olarak çalıştır |
| "Module psutil not found" | `pip install -r requirements.txt` |
| "No connections found" | Kullanıcının aktivitesi yok mu? (Öğrenme modu) |
| "Database locked" | Başka instance çalışıyor mu? (Tek çalıştırma) |

### Log Kontrolü

```powershell
# Son log satırlarını görünt
Get-Content logs\* -Tail 20

# Hata ara
Select-String "ERROR" logs\*

# JSON formatı kontrol
(Get-Content logs\sentinel_*.log -First 1) | ConvertFrom-Json
```

---

## 📈 İzleme Ayarları

`config.json` kullan:

```json
{
  "monitoring": {
    "check_interval": 5,       // 5s'de bir kontrol
                              // Düş = daha hassas, daha CPU
                              // Yüks = daha hafif, daha gecikme
    "baseline_duration": 1800  // 30 dakika (30*60 saniye)
                              // Kısalt ve kontrol moduna hızlı geç
    
  }
}
```

---

## 💾 Veri Yönetimi

### Veritabanı Konumu

```
c:\Users\slnyl\Desktop\ag\sentinelnode\sentinel.db
```

### Veritabanını Sorgula

```powershell
# Python REPL'de
python

>>> import sqlite3
>>> conn = sqlite3.connect('sentinel.db')
>>> cursor = conn.cursor()
>>> cursor.execute('SELECT COUNT(*) FROM connections')
>>> print(cursor.fetchone())
(1250,)
>>> conn.close()
```

### Logları Dışa Aktar

```powershell
# JSON loglarını birleştir
Get-Content logs\sentinel_*.log | Out-File all_logs.jsonl

# Risk olaylarını filtrele
Select-String "risk_level.*Kritik" logs\*
```

---

## 🛒 Sistem Kaynakları

Tipik ölçüler (30 Mbps hızında):

| Metrik | Ortalama | Peak |
|--------|----------|------|
| CPU | 2-5% | 10% |
| Bellek | 50-80 MB | 120 MB |
| Disk (log) | 10 MB/saat | 50 MB/saat |

Optimize etmek:

```json
{
  "monitoring": {
    "check_interval": 10  // 5s'den 10s'e (CPU -50%)
  },
  "database": {
    "retention_days": 7   // 30'dan 7'ye (Disk -75%)
  }
}
```

---

## 🔐 Güvenlik İpuçları

1. **Yalnızca yerel makineyi izle**
   - Ağ trafiğini sniff etmez
   - MITM/ARP spoofing yapamaz
   
2. **Hassas verileri sakla**
   - `sentinel.db` şifreli klasöre koy
   - Logları düzenli yedekle
   
3. **Haklar sınırla**
   - Standart kullanıcı olarak çalıştırma (kısıtlı görünürlük)
   - Admin sadece gerektiğinde

---

## ❓ SSS

**S: Hız nedir?**
A: 5 saniyede 1 analiz. Konfigürasyonla değişebilir.

**S: Arka planda çalışabilir mi?**
A: Evet! Windows Scheduler veya batch script ile.

**S: Ne kadar veri saklanır?**
A: Default 30 gün. `retention_days` ile ayarla.

**S: Diğer makineleri izleyebilir mi?**
A: Hayır, sadece lokal (host-based).

**S: HTTPS trafiğini görebilir mi?**
A: Sadece meta veri (IP, port, process). İçerik şifreli.

---

## 📞 Destek ve İletişim

Problems?

1. `logs/` klasöründe hataları ara
2. `sentinel.db` sorgularını çalıştır
3. `config.json` parametrelerini kontrol et

---

**Sürüm**: 1.0.0  
**Güncelleme**: 2026-02-25  
**Hazır**: Üretim Kullanımı ✅
