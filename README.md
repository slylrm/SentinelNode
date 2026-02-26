# SentinelNode - Host-Based Network Monitoring Agent

## 📋 Proje Açıklaması

SentinelNode, Windows 10/11 sistemlerde çalışan profesyonel seviyede bir **Host-Based Network Monitoring Agent**'tir. Sadece yerel makinedeki ağ trafiğini izleyen ve savunma amaçlı tehdit tespiti yapan bir araçtır.

### 🎯 Temel Özellikler

- ✅ **Sürekli İzleme**: Her 5 saniyede aktif bağlantıları analiz
- ✅ **Öğrenme Modu**: İlk 30 dakikada baseline oluşturma
- ✅ **Beacon Tespiti**: C2 command & control davranışı tespit
- ✅ **Risk Skorlama**: Ağırlıklı model ile tehdit puanı
- ✅ **SQLite Veritabanı**: Tüm olayları kaydetme
- ✅ **JSON Loglama**: Structured logging formatı
- ✅ **Türkçe Arayüz**: Tamamen Türkçe kullanıcı deneyimi
- ✅ **Renkli Terminal**: Görsel tehdit gösterimi

---

## 🔧 Teknik Gereksinimler

### Sistem
- Windows 10/11
- Python 3.11 veya üstü
- Administrator/Yükseltilmiş izinler

### Python Bağımlılıkları
```
psutil>=5.9.0
numpy>=1.24.0
colorama>=0.4.6
```

---

## 📦 Kurulum

### Adım 1: Python Ortamını Hazırla

```powershell
# PowerShell'de çalıştırın
cd c:\Users\slnyl\Desktop\ag\sentinelnode

# Virtual Environment oluştur
python -m venv venv

# Aktif et
.\venv\Scripts\Activate.ps1

# Eğer script hatası alırsan:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Adım 2: Bağımlılıkları Kur

```powershell
pip install --upgrade pip
pip install psutil numpy colorama
```

### Adım 3: İzinleri Kontrol Et

SentinelNode network bağlantılarını okumak için yükseltilmiş izinlere ihtiyaç duyar.

```powershell
# Administrator olarak PowerShell başlat ve çalıştır:
python main.py
```

---

## 🚀 Kullanım

### Temel Çalıştırma

```powershell
# Virtual environment aktif iken
python main.py
```

### OutputÖrneği

```
╔════════════════════════════════════════════════════════════╗
║            SentinelNode - Network Monitoring Agent        ║
║         Host-Based Savunma Amaçlı İzleme Sistemi         ║
╚════════════════════════════════════════════════════════════╝

📚 ÖĞRENME MODU AKTIF
  İlerleme: [██████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░] 25.5%
  Kalan zaman: 1350 saniye
  Öğrenilen IP'ler: 34
  Öğrenilen Portlar: 28
  Öğrenilen Process'ler: 12

============================================================
📊 ÖZET Rapor - 2026-02-25T14:30:45.123456
============================================================

Toplam Analiz Edilen Bağlantı: 1240
Benzersiz İşlem: 45
Benzersiz IP: 89
Ortalama Risk Puanı: 22.5
Maksimum Risk Puanı: 95.0

Risk Dağılımı:
  ● Normal: 1150
  ● Şüpheli: 65
  ● Yüksek Risk: 20
  ● Kritik: 5
```

### Durdurma

```powershell
# CTRL+C tuşlarına bas
```

---

## 📊 Veri Tabanı Yapısı

### `sentinel.db` Tabloları

#### `connections` - Ağ Bağlantıları
```
id, timestamp, local_pid, process_name, executable_path, 
parent_pid, remote_ip, remote_port, status, is_baseline
```

#### `baseline` - Öğrenme Verileri
```
id, created_at, process_name, remote_ip, remote_port, frequency
```

#### `risk_events` - Tehdit Olayları
```
id, timestamp, connection_id, risk_score, risk_level, 
detection_type, details
```

#### `anomalies` - Anomaliler
```
id, timestamp, anomaly_type, description, severity, details
```

---

## ⚙️ Konfigürasyon

### `config.json` Parametreleri

```json
{
  "monitoring": {
    "check_interval": 5,              # Her N saniyede kontrol
    "baseline_duration": 1800,        # 30 dakika öğrenme süresi
    "window_size": 20                 # Beacon detection window
  },
  "risk_scoring": {
    "unknown_ip": 10,
    "nonstandard_port": 15,
    "baseline_deviation": 25,
    "beacon_behavior": 30,
    "new_outbound_process": 20,
    "reputation_risk": 40
  },
  "thresholds": {
    "suspicious": 30,                 # Şüpheli eşik
    "high_risk": 60,                  # Yüksek risk eşik
    "critical": 100                   # Kritik eşik
  },
  "beacon_detection": {
    "min_interval": 10,               # Minimum aralık (s)
    "max_std_dev": 2.0,               # Max standart sapma
    "min_connections": 3              # Min bağlantı sayısı
  }
}
```

---

## 🔍 Teknik Detaylar

### 1. Öğrenme Modu (Baseline Learning)

İlk 30 dakikada normal davranışları tanımlar:

```
[0 min]          ----------- [30 min]
Toplama        Öğrenme Süresi       Kontrol Modu
Başlan                                Başla
```

Raporlanan veriler:
- Normal IP adresleri
- Standart portlar  
- Process → IP eşleştirmeleri

### 2. Risk Skorlama Modeli

```
Risk Puanı = Σ (Faktör × Ağırlık)

Faktörler:
├─ Bilinmeyen IP         (+10)
├─ Standart dışı Port    (+15)
├─ Baseline Sapması      (+25)
├─ Beacon Davranışı      (+30)
├─ Yeni Process          (+20)
└─ Kötü İti Barı IP      (+40)

Sonuç:
├─ 0-30:  Normal
├─ 30-60: Şüpheli
├─ 60-100: Yüksek Risk
└─ 100+:  Kritik
```

### 3. Beacon (C2) Tespiti

Periyodik davranış analizi:

```python
# Zaman aralıkları: [10s, 11s, 9s, 12s, 10s]
mean = 10.4s
std_dev = 1.02s   ← Düşük varyasyon

# Beacon Puanı Hesaplama:
├─ Low σ         → +40 puan
├─ Normal interval → +30 puan
├─ Min-max range → +20 puan
└─ CV < 0.5      → +10 puan
                    = 100 puan → İdeal beacon
```

### 4. Process-IP Eşleme

```
Process: chrome.exe
├─ google.com (142.250.80.14:443)
├─ youtube.com (142.251.41.14:443)
└─ facebook.com (31.13.64.36:443)

Baseline Dışı:
├─ Unknown IP    (192.168.1.200:8080)
└─ Anomaly       ⚠️ Alert
```

---

## 📉 Log Yapısı

### JSON Log Örneği

```json
{
  "timestamp": "2026-02-25T14:30:45.123456",
  "level": "INFO",
  "message": "Bağlantı kaydı oluşturuldu",
  "connection": {
    "pid": 1234,
    "process": "chrome.exe",
    "remote_ip": "142.250.80.14",
    "remote_port": 443
  },
  "risk_score": 15,
  "risk_level": "Şüpheli"
}
```

---

## 🛡️ Güvenlik Notları

### ✅ Güvenli İşlemler

1. **Sadece İzleme**: Hiçbir paket değiştirilmez
2. **Lokal Analiz**: Tüm veriler yerel makinede işlenir
3. **Yükseltilmiş İzinler**: Ağ görünürlüğü için gerekli
4. **Sınırlı Kapsam**: Sadece outbound bağlantılar

### ⚠️ Sınırlamalar

- Encrypted traffic içeriği göremez (TLS/HTTPS)
- DNS over HTTPS (DoH) tam olarak görülemez
- Root cause analizi network seviyesinde yapılamaz
- Single machine scoped (LAN cihazları görülemez)

---

## 🔧 Sorun Giderme

### Hata: "Permission Denied"

```powershell
# Administrator misiniz? Kontrol edin:
# PowerShell → Home'de sağ tıkla → "Run as Administrator"
```

### Hata: "Module not found: psutil"

```powershell
# Bağımlılıkları yeniden kur:
pip install -r requirements.txt
# Veya
pip install psutil numpy colorama
```

### İzleme Çok Yavaş

```powershell
# check_interval'ı artır (config.json)
"check_interval": 10  # 5s'den 10s'e çıkar
```

---

## 🚀 Gelecek Geliştirmeler

### Planlanan Özellikler

1. **IP Reputation API Entegrasyonu**
   - VirusTotal API
   - AbuseIPDB
   - AlienVault OTX

2. **Gelişmiş Analitik**
   - Machine Learning modelleri
   - Anomaly detection (Isolation Forest)
   - Clustering analizi

3. **Görsel Dashboard**
   - Web GUI
   - Real-time grafikleri
   - İstatistik paneli

4. **Event Response**
   - Process sonlandırma
   - Connection blocking
   - Alert sistemi

5. **Dağıtılmış Izleme**
   - Multi-machine monitoring
   - Centralized logging
   - Network topology

---

## 📝 Proje Yapısı

```
sentinelnode/
├── main.py                # Ana program ve CLI
├── config.json           # Konfigürasyon dosyası
├── requirements.txt      # Python bağımlılıkları
├── sentinel.db          # SQLite veritabanı
├── current_baseline.json # Baseline snapshot
│
├── engine/
│   ├── __init__.py
│   ├── collector.py     # Bağlantı toplama
│   ├── baseline.py      # Öğrenme modu
│   ├── beacon.py        # C2 tespiti
│   ├── analyzer.py      # Merkezi analiz
│   ├── scorer.py        # Risk skorlama
│   └── storage.py       # Veri tabanı
│
├── logs/
│   └── sentinel_*.log   # JSON log dosyaları
│
├── reports/
│   └── daily_*.json     # Günlük raporlar
│
└── README.md            # Bu dosya
```

---

## 📚 Referanslar ve Kaynaklar

### Teknik Kaynaklar

- [psutil Documentation](https://psutil.readthedocs.io/)
- [Python Logging](https://docs.python.org/3/library/logging.html)
- [NumPy Statistical Functions](https://numpy.org/doc/stable/reference/statistics.html)

### Siber Güvenlik Kaynakları

- MITRE ATT&CK Framework
- NIST Cybersecurity Framework
- CIS Controls

---

## 📄 Lisans

This project is for defensive and monitoring purposes only.
Proactive security and educational use.

---

## 👤 Geliştirici

instagram\@selohex

---

## 📞 Destek

Sorunlar için:
1. Logs klasöründeki JSON loglarını kontrol et
2. sentinel.db veritabanını sorgula
3. `config.json` ayarlarını gözden geçir

---

**Sürüm**: 1.0.0  
**Son Güncellenme**: 25 Şubat 2026  
**Durum**: Production Ready
