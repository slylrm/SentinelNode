# SentinelNode - Teknik Mimarı ve Algılama Motoru

## 📐 Mimari Genel Bakış

```
┌─────────────────────────────────────────────────────────────┐
│                    SentinelNode Engine                       │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────┐  │
│  │ Collector    │─────▶│  Baseline    │─────▶│ Analyzer │  │
│  │ (Toplama)    │      │ (Öğrenme)    │      │ (Merkez) │  │
│  └──────────────┘      └──────────────┘      └─────┬────┘  │
│                                                      │       │
│                                                      ▼       │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────┐  │
│  │ BeaconDetect │      │ RiskScorer   │      │ Storage  │  │
│  │ (C2 Tespit)  │─────▶│ (Puanlama)   │─────▶│(Veri TB) │  │
│  └──────────────┘      └──────────────┘      └──────────┘  │
│                                                               │
│              CLI Terminal Arayüzü (Türkçe)                  │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Veri Akışı

```
Network
  │
  ▼
┌────────────────────────┐
│ ConnectionCollector    │  psutil.net_connections() → Process bilgisi
│ (Her 5 saniye)         │  PID → Process Name, Path, Parent
└────────┬───────────────┘
         │
         ├─▶ Öğrenme Modunda? ─ Yes ─▶ BaselineManager (30 dk)
         │       │                       Normal davranış öğren
         │       No
         │       │
         ▼       ▼
    ┌────────────────────┐
    │ NetworkAnalyzer    │  1. Baseline kontrol
    │ (Merkez)           │  2. Beacon analizi
    └────┬───────────────┘  3. Risk skorlama
         │
         ├─ is_baseline_deviation?
         │  ├─ Yeni process
         │  ├─ Bilinmeyen IP
         │  └─ Standart dışı port
         │
         ├─ is_beacon?
         │  ├─ Interval analizi
         │  └─ Periyodiklik
         │
         ├─ Risk Faktörleri? ─▶ RiskScorer
         │                      ├─ Unknown IP (+10)
         │                      ├─ Non-std Port (+15)
         │                      ├─ Baseline Dev (+25)
         │                      ├─ Beacon (+30)
         │                      ├─ New Process (+20)
         │                      └─ Bad Rep (+40)
         │
         ▼
    ┌────────────────────┐
    │ StorageManager     │  Veritabanı kayıt
    │ (Sürüklü)          │  connections
    └────────────────────┘  risk_events
                           anomalies
                           statistics
         │
         ▼
    ┌────────────────────┐
    │ CLI Output (Renkli)│  Terminal görüntüsü
    └────────────────────┘
```

---

## 📚 Baseline Öğrenme Mekanizması

### Faz 1: İlk 30 Dakika (Öğrenme)

```
Time ────────────────────────────────────────────── (1800s)
      ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
Learning Mode: Aktif
      
Toплanan Veriler:
├─ IP Addresses    → Set'e eklenir
├─ Ports           → Set'e eklenir  
├─ (Process, IP, Port) → Tuple set'e
└─ Connection History → Timeline kaydı

Örnek:
  Process: chrome.exe
  ├─ 142.250.80.14:443  (Google)
  ├─ 142.251.41.14:443  (YouTube)
  ├─ 8.8.8.8:53         (DNS)
  └─ 1.1.1.1:53         (DNS)
  
  → Baseline: chrome'un NORMAL bağlantıları
```

### Faz 2: Sonrası (Kontrol Modu)

```
Time ────────────────────────────────────────────── (∞)
      ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
Baseline Yüklü: Sabit
      
Yeni Bağlantı Kontrolü:
├─ Process baseline'de var mı?      NO  → +20 (new process)
├─ IP baseline'de var mı?            NO  → +10 (unknown IP)
├─ Port baseline'de var mı?          NO  → +15 (nonstandard)
└─ (Process,IP,Port) eşi var mı?    NO  → +25 (deviation)

Örnek - Anomali:
  Process: unknown_process.exe
  Target: 192.168.1.100:8888
  
  Risk: +20 +10 +15 +25 = 70 → YÜKSEK RİSK ⚠️
```

---

## 🚀 Beacon (C2) Tespiti

### Algoritma

```python
"""
Beacon Detection Logic (Simplified)
"""

# 1. Process-IP ikilisi için bağlantıları topla
key = (process_name, remote_ip)
timestamps = [10.1, 20.2, 30.1, 39.8, 50.0]  # saniye

# 2. Zaman aralıklarını hesapla
intervals = np.diff(np.array(timestamps))
# intervals = [10.1, 10.0, 9.7, 10.2]

# 3. İstatistikleri hesapla
mean    = np.mean(intervals)     # 10.0
std_dev = np.std(intervals)      # 0.21
cv      = std_dev / mean         # 0.021 (çok düşük!)

# 4. Beacon puanı
score = 0
if std_dev <= 2.0:               # Periyodik mi?
    score += 40
if 10 <= mean <= 3600:           # Makul aralık mı?
    score += 30  
if (max - min) / mean < 1.5:    # Düşük varyasyon mu?
    score += 20
if cv < 0.5:                     # Düşük CV mi?
    score += 10

# 5. Sonuç
if score >= 70:
    beacon_detected = True       # ⚠️ BEACON!
else:
    beacon_detected = False      # Normal
```

### Periyodiklik Örnekleri

```
🟢 NORMAL (Düşük periyodiklik)
Timestamps: [1.0, 2.5, 5.1, 11.3, 17.8, 45.2, ...]
Intervals:  [1.5, 2.6, 6.2, 6.5, 27.4, ...]
σ = 10.5 (yüksek) → Normal davranış

🔴 BEACON (Yüksek periyodiklik)  
Timestamps: [0.0, 60.0, 120.2, 180.1, 240.0, ...]
Intervals:  [60.0, 60.2, 60.1, 60.0, ...]
σ = 0.1 (çok düşük) → C2 beacon!

⚠️  SVŞ (Şüpheli Periyodik)
Timestamps: [5.0, 15.1, 25.2, 35.1, 45.0, ...]
Intervals:  [10.1, 10.1, 9.9, 10.0, ...]
σ = 0.09 (düşük) → Beacon adayı
```

### Beacon Puanı Formülü

```
┌─────────────────────────────────────────────┐
│ Beacon Score = Σ Factor Contributions       │
├─────────────────────────────────────────────┤
│                                             │
│ 1. Periodicity (σ <= 2.0)     → +40 puan   │
│    How regular the intervals are            │
│                                             │
│ 2. Mean Interval (10-3600s)   → +30 puan   │
│    Normal C2 check-in periods               │
│                                             │
│ 3. Min-Max Ratio (<1.5)       → +20 puan   │
│    Tight range between intervals            │
│                                             │
│ 4. Low CV (< 0.5)             → +10 puan   │
│    Coefficient of Variation                 │
│                                             │
├─────────────────────────────────────────────┤
│ Total Score:                                │
│  0-50:   Normal (Düşük ihtimal)            │
│  50-70:  Suspicious (Şüpheli)              │
│  70-100: High Confidence (Yüksek)          │
│  100+:   Definite Beacon (Kesin)           │
└─────────────────────────────────────────────┘
```

---

## 🎯 Risk Skorlama Sistemi

### Risk Faktörleri ve Ağırlıkları

```
Risk Score = f(Factors)

Faktör 1: Bilinmeyen IP
├─ Tanım: Baseline'de olmayan IP
├─ Ağırlık: +10
├─ Kontrol: if remote_ip NOT IN baseline_ips
└─ Örnek: 192.168.1.200 (private, unknown)

Faktör 2: Standart Dışı Port
├─ Tanım: Standart portlar dışında
├─ Ağırlık: +15
├─ Kontrol: if remote_port NOT IN [80, 443, 22, 53, ...]
└─ Örnek: Port 8888 (non-standard)

Faktör 3: Baseline Sapması
├─ Tanım: Process bu hedefe hiç gitmedi
├─ Ağırlık: +25
├─ Kontrol: if (process, ip, port) NOT IN baseline
└─ Örnek: chrome.exe → 192.168.1.1:9999

Faktör 4: Beacon Davranışı
├─ Tanım: Periyodik C2 pattern
├─ Ağırlık: +30
├─ Kontrol: if beacon_confidence >= 70
└─ Örnek: Process 60s düzenli aralıklarla bağlanıyor

Faktör 5: Yeni Outbound Process
├─ Tanım: Daha önce dış bağlantı yapmayan process
├─ Ağırlık: +20
├─ Kontrol: if process_name NOT IN process_history
└─ Örnek: random.exe suddenly connecting out

Faktör 6: Reputation Risk
├─ Tanım: IP'nin kötü itibarı (opsiyonel)
├─ Ağırlık: +40
├─ Kontrol: if ip_address IN reputation_list
└─ Örnek: Malware C2 server (API bazlı)
```

### Risk Seviyeleri

```
Risk Scale:
│
100├────────────────────────────────────── KRITIK 🔴🔴🔴
   │                                       Immediate Action
   │
  80├─────────────────────────────────── YÜKSEK RİSK 🔴
   │                                     Alert + Investigate
   │
  60├─────────────────────────────────── ŞÜPHELİ ⚠️
   │                                     Monitor closely
   │
  30├─────────────────────────────────── NORMAL ✅
   │                                     No action
   │
   0└─────────────────────────────────────
     └─ Risk increases →

Mapping:
┌──────────────┬──────────────┬──────────────┐
│ Score Range  │ Risk Level   │ Action       │
├──────────────┼──────────────┼──────────────┤
│ 0-30         │ Normal ✅    │ None         │
│ 30-60        │ Suspicious ⚠️│ Monitor      │
│ 60-100       │ High Risk 🔴 │ Alert        │
│ 100+         │ Critical 🔴🔴│Investigate   │
└──────────────┴──────────────┴──────────────┘
```

### Risk Puanı Hesaplama (Örnek)

```
Senaryo: unknown_process.exe → 192.168.1.100:8888

Baseline'de var mı?
├─ Process 'unknown_process.exe' → NO (-20)
├─ IP '192.168.1.100' → NO (-10)
├─ Port 8888 → NO (-15)
└─ Tuple (process, ip, port) → NO (-25)

Beacon davranışı?
├─ Connection interval variance → σ = 0.5
├─ Mean interval = 60 seconds
├─ Deemed: BEACON behavior (+30)

Totals:
┌──────────────────────┐
│ +20 = New process    │
│ +10 = Unknown IP     │
│ +15 = Non-std port   │
│ +25 = Baseline dev   │
│ +30 = Beacon         │
├──────────────────────┤
│ TOTAL RISK = 100     │ ← KRİTİK!
│ LEVEL = CRITICAL     │
└──────────────────────┘

Action: 🚨 CRIT Alert, Full investigation
```

---

## 🔐 Güvenlik Analizi Detayları

### 1. Baseline Sapması (Deviation Analysis)

```
Baseline Oluşturma:
  Time: [0s ─────────────────────── 30min]
         Learning Mode

  Learned:
  ├─ IPs: {8.8.8.8, 142.250.80.14, 1.1.1.1, ...}
  ├─ Ports: {53, 443, 80, 123, ...}
  └─ (Process, IP, Port):
     ├─ (chrome, 8.8.8.8, 53)
     ├─ (firefox, 142.250.80.14, 443)
     └─ (system, 1.1.1.1, 53)

Kontrol Modu:
  Process: explorer.exe
  Target: 192.168.1.200:9999

  Deviations:
  ├─ NEW PROCESS? explorer not in baseline_processes
  ├─ UNKNOWN IP? 192.168.1.200 not in learned_ips
  ├─ UNKNOWN PORT? 9999 not in learned_ports
  └─ NEVER CONNECTED? (explorer, 192.168.1.200, 9999) missing

  Result: 4/4 deviations → Multiple risk factors
```

### 2. Process Intelligence

```
Process Kimliklendirme:
┌─────────────────────────────────┐
│ PID Analysis                    │
├─────────────────────────────────┤
│ Process Image: chrome.exe       │
│ Full Path: C:\...\chrome.exe    │
│ Parent Process: explorer.exe    │
│ User: SYSTEM                    │
│ Creation Time: 2026-02-25 14:00 │
│ Handle Count: 523               │
│ Command Line: [captured]        │
└─────────────────────────────────┘

İşlem Bağlamı:
├─ Sistem Process (system.exe)?
├─ Kullanıcı Uygulaması?
├─ Yaşlı Process (Sistem başlangıç)?
└─ Yeni Process (Runtime başlatılan)?

Risk Değerlendirmesi:
├─ Sıradışı parent process? → Risk
├─ Sıradışı execution path? → Risk
└─ Sıradışı özellikler? → Risk
```

### 3. Network Context

```
Connection Context Analysis:

Remote IP Characteristics:
├─ Category:
│  ├─ Public IP
│  ├─ Private (RFC1918)
│  ├─ Reserved Range
│  └─ Unknown
├─ Geographic: [GeoIP API]
├─ ASN/ISP: [Database]
└─ Reputation: [Threat Intel]

Port Analysis:
├─ Well-Known (0-1023)
│  ├─ Standard (80, 443, 22, 53...)
│  └─ Unusual (1, 666, 1337...)
├─ Registered (1024-49151)
│  └─ Common apps
└─ Dynamic (49152-65535)
   └─ Ephemeral connections

Pattern Recognition:
├─ HTTP/HTTPS traffic? (443, 80)
├─ DNS queries? (53)
├─ SSH/RDP? (22, 3389)
├─ Database? (3306, 5432, 27017)
└─ Unknown service? (custom port)
```

---

## 🗄️ Veri Yapıları

### SQL Schema

```sql
-- Connections Table
CREATE TABLE connections (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME,
    local_pid INTEGER,
    process_name TEXT,
    executable_path TEXT,
    parent_pid INTEGER,
    remote_ip TEXT,
    remote_port INTEGER,
    status TEXT,
    is_baseline INTEGER
);
-- İndeksler: timestamp, remote_ip, process_name

-- Risk Events Table
CREATE TABLE risk_events (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME,
    connection_id INTEGER FOREIGN KEY,
    risk_score REAL,
    risk_level TEXT,
    detection_type TEXT,
    details TEXT (JSON)
);
-- İndeksler: timestamp, risk_level

-- Baseline Table  
CREATE TABLE baseline (
    id INTEGER PRIMARY KEY,
    created_at DATETIME,
    process_name TEXT,
    remote_ip TEXT,
    remote_port INTEGER,
    frequency INTEGER
);

-- Anomalies Table
CREATE TABLE anomalies (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME,
    anomaly_type TEXT,
    description TEXT,
    severity TEXT,
    details TEXT (JSON)
);
```

---

## 🧮 İstatistiksel Hesaplamalar

### NumPy Kullanılan Fonksiyonlar

```python
import numpy as np

# Beacon Detection (interval analysis)
timestamps = np.array([60, 120, 180, 240, 300, 360])  # seconds
intervals = np.diff(timestamps)  # [60, 60, 60, 60, 60]

mean_interval = np.mean(intervals)      # 60.0
std_deviation = np.std(intervals)       # 0.0 (perfectly periodic!)
median_interval = np.median(intervals)  # 60.0
percentiles = np.percentile(intervals, [25, 50, 75])

# Statistical Analysis
cv = std_deviation / mean_interval      # Coeff. of Variation
cv_threshold = 0.5
is_periodic = cv < cv_threshold         # True = Beacon!

# Anomaly Detection (z-score)
risk_scores = np.array([15, 20, 18, 95, 22, 19])  # outlier at 95
z_scores = np.abs((risk_scores - np.mean(risk_scores)) / np.std(risk_scores))
# [0.45, 0.22, 0.33, 2.8, 0.33, 0.28]
anomalies = risk_scores[z_scores > 2.0]  # [95]
```

---

## 📊 Loglama Format

### JSON Log Structure

```json
{
  "timestamp": "2026-02-25T14:30:45.123456Z",
  "level": "INFO|DEBUG|WARNING|ERROR|CRITICAL",
  "module": "analyzer|scorer|beacon|collector|storage",
  "event_type": "connection|analysis|anomaly|alert",
  "message": "Descriptive message",
  
  "connection": {
    "pid": 4521,
    "process_name": "chrome.exe",
    "executable_path": "C:\\Program Files\\Google\\Chrome\\chrome.exe",
    "parent_pid": 2840,
    "local_ip": "192.168.1.100",
    "local_port": 52341,
    "remote_ip": "142.250.80.14",
    "remote_port": 443,
    "protocol": "TCP"
  },
  
  "risk_analysis": {
    "risk_score": 75,
    "risk_level": "Yüksek Risk",
    "factors": [
      {"name": "Beacon Behavior", "value": 30},
      {"name": "Unknown IP", "value": 10},
      {"name": "Baseline Deviation", "value": 25},
      {"name": "New Process", "value": 10}
    ]
  },
  
  "beacon_data": {
    "is_beacon": true,
    "confidence": 85.5,
    "mean_interval": 60.1,
    "std_deviation": 0.95,
    "connection_count": 12
  },
  
  "baseline_analysis": {
    "is_learning": false,
    "is_deviation": true,
    "deviations": [
      "Process not in baseline",
      "IP not in learned list"
    ]
  }
}
```

---

## 🚨 Alert Types

```
ALERT TYPES:
├─ High Risk Connection (Risk >= 60)
├─ Beacon Detected (Confidence >= 70%)
├─ Baseline Deviation (New process/IP)
├─ Anomaly Detected (Z-score > 2.0)
├─ Suspicious Port (Non-standard)
└─ Rate Anomaly (Unusual frequency)

Criclassification:
┌──────────────────┬────────────┬────────────┐
│ Alert Type       │ Severity   │ Action     │
├──────────────────┼────────────┼────────────┤
│ Beacon Detected  │ CRITICAL   │ Immediate  │
│ High Risk Conn   │ HIGH       │ Immediate  │
│ Baseline Dev     │ MEDIUM     │ Review     │
│ Anomaly          │ MEDIUM     │ Investigate│
│ Suspicious Port  │ LOW        │ Monitor    │
└──────────────────┴────────────┴────────────┘
```

---

## 🔬 Araştırma ve Geliştirme

### Gelecek Algoritma Geliştirmeleri

1. **Machine Learning Anomaly Detection**
   ```python
   from sklearn.ensemble import IsolationForest
   
   # Train on baseline data
   X = [[intervals, variance, duration, ...]
        ...
       ]
   clf = IsolationForest(contamination=0.05)
   outliers = clf.fit_predict(X)  # -1 = anomaly
   ```

2. **DBSCAN Clustering**
   ```python
   from sklearn.cluster import DBSCAN
   
   # Group similar connections
   clustering = DBSCAN(eps=0.5, min_samples=5)
   labels = clustering.fit_predict(connection_data)
   ```

3. **Hidden Markov Models**
   ```python
   from hmmlearn import hmm
   
   # Model normal behavior patterns
   model = hmm.GaussianHMM(n_components=3)
   model.fit(training_data)
   
   # Detect anomalies
   new_likelihood = model.score(new_connection)
   ```

---

## 📖 Referans Dokümantasyon

- **psutil**: https://psutil.readthedocs.io/
- **NumPy**: https://numpy.org/doc/
- **SQLite**: https://www.sqlite.org/docs.html

---

**Son Güncelleme**: 2026-02-25  
**Versiyon**: 1.0.0  
**Durum**: Production Ready ✅
