#!/usr/bin/env python3
"""
SentinelNode - Veritabanı Test Scripti
Veritabanı işlevlerini test eder
"""

import sqlite3
import json
from engine.storage import StorageManager

print("\n" + "="*70)
print("🗄️ SentinelNode - VERİTABANI TEST")
print("="*70 + "\n")

# Veritabanı oluştur
print("[1] Veritabanı başlatılıyor...")
storage = StorageManager('test_db.db')
print("✅ Veritabanı oluşturuldu: test_db.db\n")

# Test verileri ekle
print("[2] Test verileri ekleniyor...")

test_connections = [
    {
        'pid': 1234,
        'process_name': 'chrome.exe',
        'executable_path': 'C:\\Program Files\\Google\\Chrome\\chrome.exe',
        'parent_pid': 5432,
        'remote_ip': '142.250.80.14',
        'remote_port': 443,
        'status': 'ESTABLISHED'
    },
    {
        'pid': 2345,
        'process_name': 'firefox.exe',
        'executable_path': 'C:\\Program Files\\Mozilla Firefox\\firefox.exe',
        'parent_pid': 6543,
        'remote_ip': '8.8.8.8',
        'remote_port': 53,
        'status': 'ESTABLISHED'
    },
    {
        'pid': 3456,
        'process_name': 'explorer.exe',
        'executable_path': 'C:\\Windows\\Explorer.exe',
        'parent_pid': 0,
        'remote_ip': '192.168.1.1',
        'remote_port': 445,
        'status': 'ESTABLISHED'
    }
]

connection_ids = []
for conn in test_connections:
    conn_id = storage.record_connection(conn)
    connection_ids.append(conn_id)
    print(f"✅ Kaydedilen: {conn['process_name']} → {conn['remote_ip']}:{conn['remote_port']} (ID: {conn_id})")

print(f"\n✅ {len(connection_ids)} bağlantı kaydedildi\n")

# Risk event'leri ekle
print("[3] Risk event'leri ekleniyor...")

risk_events = [
    {
        'score': 75,
        'level': 'Yüksek Risk',
        'type': 'Baseline Deviation',
        'details': {'reason': 'Bilinmeyen IP ve standart dışı port'}
    },
    {
        'score': 25,
        'level': 'Normal',
        'type': 'Standard Connection',
        'details': {'reason': 'Baseline içerisinde'}
    },
    {
        'score': 95,
        'level': 'Kritik',
        'type': 'Beacon Detected',
        'details': {'reason': 'C2 baseline davranışı tespit edildi'}
    }
]

for i, (conn_id, risk) in enumerate(zip(connection_ids, risk_events)):
    storage.record_risk_event(conn_id, risk)
    print(f"✅ Risk kaydedildi: {risk['level']} ({risk['score']})")

print()

# Anomali ekle
print("[4] Anomaliler ekleniyor...")

anomalies = [
    {
        'type': 'New Process',
        'description': 'unknown.exe process ilk kez outbound bağlantı yaptı',
        'severity': 'High',
        'details': {'process': 'unknown.exe', 'ip': '192.168.1.200'}
    },
    {
        'type': 'Beacon Pattern',
        'description': '60 saniye düzenli aralıklarla C2 bağlantısı',
        'severity': 'Critical',
        'details': {'interval': 60, 'variance': 0.1}
    }
]

for anomaly in anomalies:
    storage.record_anomaly(anomaly)
    print(f"✅ Anomali kaydedildi: {anomaly['type']} ({anomaly['severity']})")

print()

# Veritabanı sorgula
print("[5] Veritabanı sorgulanıyor...")

conn = sqlite3.connect('test_db.db')
cursor = conn.cursor()

# Tablo sayılı
cursor.execute("SELECT COUNT(*) FROM connections")
conn_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM risk_events")
risk_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM anomalies")
anom_count = cursor.fetchone()[0]

print(f"✅ Bağlantılar: {conn_count}")
print(f"✅ Risk olayları: {risk_count}")
print(f"✅ Anomaliler: {anom_count}")

print("\n[6] Risk event'leri listeleniyor...")

cursor.execute("""
    SELECT c.process_name, c.remote_ip, c.remote_port, r.risk_score, r.risk_level
    FROM connections c
    LEFT JOIN risk_events r ON c.id = r.connection_id
""")

results = cursor.fetchall()
for row in results:
    process, ip, port, score, level = row
    print(f"  • {process} → {ip}:{port} | Risk: {score} | Level: {level}")

print("\n[7] Günlük özet oluşturuluyor...")
daily_summary = storage.get_daily_summary()
print(f"✅ Günlük Özet:")
print(f"  - Tarih: {daily_summary.get('date')}")
print(f"  - Toplam bağlantı: {daily_summary.get('total_connections')}")
print(f"  - Benzersiz IP'ler: {daily_summary.get('unique_ips')}")
print(f"  - Benzersiz işlemler: {daily_summary.get('unique_processes')}")
print(f"  - Risk olayları: {daily_summary.get('risk_events')}")

conn.close()
storage.close()

print("\n" + "="*70)
print("✅ VERİTABANI TEST TAMAMLANDI")
print("="*70 + "\n")

# Dosya boyutunu kontrol et
import os
db_size = os.path.getsize('test_db.db')
print(f"Veritabanı boyutu: {db_size} bytes\n")

# Test DB'sini sil
os.remove('test_db.db')
print("Test veritabanı temizlendi.\n")
