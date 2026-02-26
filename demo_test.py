#!/usr/bin/env python3
"""
SentinelNode - Hızlı Demo Scripti
10 saniye süreyle izleme yapar ve örnek rapor çıktısı verir
"""

import sys
import time
import json
from pathlib import Path
from engine.collector import ConnectionCollector
from engine.baseline import BaselineManager
from engine.beacon import BeaconDetector
from engine.scorer import RiskScorer
from engine.analyzer import NetworkAnalyzer

print("\n" + "="*70)
print("🚀 SentinelNode - DEMO TEST (10 Saniye)")
print("="*70 + "\n")

# Config yükle
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# Modülleri başlat
print("[INIT] Modüller başlatılıyor...")
collector = ConnectionCollector()
baseline = BaselineManager(duration_seconds=30)  # Demo için kısa süreli
beacon_detector = BeaconDetector()
risk_scorer = RiskScorer(config)
analyzer = NetworkAnalyzer(baseline, beacon_detector, risk_scorer)

print("✅ Modüller hazır\n")

# Demo döngüsü (10 saniye)
print("[DEMO] 10 saniye boyunca izleme yapılıyor...\n")

for iteration in range(2):  # 2x5 = 10 saniye
    print(f"[{iteration+1}/2] Bağlantılar toplanıyor...")
    
    # Bağlantıları topla
    connections = collector.get_active_connections()
    print(f"  └─ {len(connections)} aktif bağlantı tespit edildi")
    
    # Analiz et
    for conn in connections[:5]:  # İlk 5'ini analiz et
        baseline.add_connection(conn)
        analyzer.analyze_connection(conn)
    
    if iteration < 1:
        print(f"  └─ {analyzer.analyzed_connections.__len__()} bağlantı analiz edildi")
        time.sleep(5)

# Rapor oluştur
print("\n" + "="*70)
print("📊 DEMO RAPORU")
print("="*70 + "\n")

summary = analyzer.get_summary_report()
beacon_report = beacon_detector.get_beacon_report()

print("✓ Temel İstatistikler:")
print(f"  - Analiz edilen toplam bağlantı: {summary['total_analyzed']}")
print(f"  - Benzersiz işlemler: {summary['unique_processes']}")
print(f"  - Benzersiz IP'ler: {summary['unique_ips']}")
print(f"  - Ortalama risk puanı: {summary['average_risk_score']:.1f}")
print(f"  - Maksimum risk puanı: {summary['max_risk_score']:.1f}")

print("\n✓ Risk Dağılımı:")
for level, count in summary['risk_distribution'].items():
    print(f"  - {level}: {count}")

print(f"\n✓ Beacon Analizi:")
print(f"  - Toplam araştırılan: {beacon_report['total_suspects']}")
print(f"  - Beacon bulundu: {beacon_report['beacon_count']}")
print(f"  - Şüpheli: {beacon_report['suspicious_count']}")

if beacon_report['beacons']:
    print("\n  Beacon Adayları:")
    for beacon in beacon_report['beacons'][:3]:
        print(f"    • {beacon['process']} → {beacon['target_ip']} (Güven: {beacon['confidence']:.0f}%)")

print("\n✓ Öğrenme Durumu:")
progress = baseline.get_learning_progress()
print(f"  - Öğrenme modu: {'Aktif' if progress['is_learning'] else 'Kapandı'}")
print(f"  - İlerleme: {progress['progress_percent']:.1f}%")
print(f"  - Öğrenilen IP'ler: {progress['learned_ips']}")
print(f"  - Öğrenilen Portlar: {progress['learned_ports']}")

high_risks = analyzer.get_high_risk_events()
if high_risks:
    print(f"\n✓ Yüksek Risk Olayları ({len(high_risks)}):")
    for event in high_risks[:3]:
        if 'risk_data' in event and event['risk_data']:
            conn = event.get('connection', {})
            risk = event['risk_data']
            print(f"  • {conn.get('process_name', 'unknown')} → {conn.get('remote_ip')}:{conn.get('remote_port')}")
            print(f"    Risk: {risk['risk_score']:.0f} | Düzey: {risk['risk_level']}")

print("\n" + "="*70)
print("✅ DEMO TAMAMLANDI")
print("="*70 + "\n")

print("💡 Tam izleme için çalıştırın:")
print("   python main.py\n")
