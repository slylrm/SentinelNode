#!/usr/bin/env python3
"""
SentinelNode - Test Scripti
Temel modüllerin işlevini test eder
"""

import sys
import json
from pathlib import Path

print("\n" + "="*60)
print("SentinelNode - Modül Test Scripti")
print("="*60 + "\n")

tests_passed = 0
tests_failed = 0

# Test 1: Config dosyasını kontrol et
print("[TEST 1] Config dosyası yükleniyor...")
try:
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    print(f"✅ Config başarıyla yüklendi ({len(config)} ana seçenek)")
    print(f"   - Monitoring interval: {config['monitoring']['check_interval']}s")
    print(f"   - Baseline duration: {config['monitoring']['baseline_duration']}s")
    print(f"   - Database: {config['database']['path']}")
    tests_passed += 1
except Exception as e:
    print(f"❌ Config hatası: {e}")
    tests_failed += 1

# Test 2: Collector modülünü test et
print("\n[TEST 2] ConnectionCollector modülü test ediliyor...")
try:
    from engine.collector import ConnectionCollector
    collector = ConnectionCollector()
    connections = collector.get_active_connections()
    print(f"✅ Collector çalışıyor ({len(connections)} bağlantı tespit edilen)")
    if connections:
        sample = connections[0]
        print(f"   - Örnek: {sample['process_name']} → {sample['remote_ip']}:{sample['remote_port']}")
    tests_passed += 1
except Exception as e:
    print(f"❌ Collector hatası: {e}")
    tests_failed += 1

# Test 3: Baseline modülünü test et
print("\n[TEST 3] BaselineManager modülü test ediliyor...")
try:
    from engine.baseline import BaselineManager
    baseline = BaselineManager(duration_seconds=1800)
    progress = baseline.get_learning_progress()
    print(f"✅ Baseline modülü çalışıyor")
    print(f"   - Learning status: {baseline.is_learning}")
    print(f"   - Duration: {baseline.get_learning_progress()['elapsed_seconds']:.1f}s / 1800s")
    tests_passed += 1
except Exception as e:
    print(f"❌ Baseline hatası: {e}")
    tests_failed += 1

# Test 4: Beacon modülünü test et
print("\n[TEST 4] BeaconDetector modülü test ediliyor...")
try:
    from engine.beacon import BeaconDetector
    import numpy as np
    
    beacon = BeaconDetector()
    # Simüle edilmiş periyodik bağlantılar
    for i in range(5):
        beacon.add_connection({
            'process_name': 'test.exe',
            'remote_ip': '192.168.1.100',
            'timestamp': f"2026-02-25T14:{30+i:02d}:00"
        })
    
    beacons = beacon.detect_beacons()
    print(f"✅ BeaconDetector çalışıyor ({len(beacons)} beacon adayı)")
    tests_passed += 1
except Exception as e:
    print(f"❌ Beacon hatası: {e}")
    tests_failed += 1

# Test 5: Scorer modülünü test et
print("\n[TEST 5] RiskScorer modülü test ediliyor...")
try:
    from engine.scorer import RiskScorer
    
    scorer = RiskScorer(config)
    
    # Test bağlantısı
    test_connection = {
        'process_name': 'unknown.exe',
        'remote_ip': '192.168.1.200',
        'remote_port': 9999
    }
    
    test_analysis = {
        'is_baseline_deviation': True,
        'baseline_deviations': ['Bilinmeyen IP'],
        'is_beacon': False,
        'is_new_outbound_process': True
    }
    
    risk_result = scorer.calculate_risk_score(test_connection, test_analysis)
    print(f"✅ RiskScorer çalışıyor")
    print(f"   - Test Risk: {risk_result['risk_score']:.0f}")
    print(f"   - Level: {risk_result['risk_level']}")
    print(f"   - Factors: {risk_result['factor_count']}")
    tests_passed += 1
except Exception as e:
    print(f"❌ Scorer hatası: {e}")
    tests_failed += 1

# Test 6: Storage modülünü test et
print("\n[TEST 6] StorageManager modülü test ediliyor...")
try:
    from engine.storage import StorageManager
    
    # Test DB'si oluştur
    storage = StorageManager('test_sentinel.db')
    
    # Test kaydı ekle
    test_connection = {
        'pid': 1234,
        'process_name': 'test.exe',
        'executable_path': 'C:\\test\\test.exe',
        'parent_pid': 4321,
        'remote_ip': '192.168.1.100',
        'remote_port': 443,
        'status': 'ESTABLISHED'
    }
    
    conn_id = storage.record_connection(test_connection)
    print(f"✅ StorageManager çalışıyor")
    print(f"   - Test kaydı ID: {conn_id}")
    print(f"   - Database: test_sentinel.db oluşturuldu")
    
    storage.close()
    tests_passed += 1
    
    # Test DB'sini sil
    Path('test_sentinel.db').unlink(missing_ok=True)
except Exception as e:
    print(f"❌ Storage hatası: {e}")
    tests_failed += 1

# Test 7: Analyzer modülünü test et
print("\n[TEST 7] NetworkAnalyzer modülü test ediliyor...")
try:
    from engine.analyzer import NetworkAnalyzer
    from engine.baseline import BaselineManager
    from engine.beacon import BeaconDetector
    from engine.scorer import RiskScorer
    
    baseline = BaselineManager()
    beacon = BeaconDetector()
    scorer = RiskScorer(config)
    analyzer = NetworkAnalyzer(baseline, beacon, scorer)
    
    summary = analyzer.get_summary_report()
    print(f"✅ NetworkAnalyzer çalışıyor")
    print(f"   - Analyzed: {summary['total_analyzed']}")
    print(f"   - Unique processes: {summary['unique_processes']}")
    print(f"   - Unique IPs: {summary['unique_ips']}")
    tests_passed += 1
except Exception as e:
    print(f"❌ Analyzer hatası: {e}")
    tests_failed += 1

# Test 8: CLI renkli çıktı kontrolü
print("\n[TEST 8] Renkli terminal (colorama) test ediliyor...")
try:
    from colorama import Fore, Back, Style
    
    test_output = f"{Fore.GREEN}✅ Yeşil{Style.RESET_ALL} "
    test_output += f"{Fore.YELLOW}⚠️ Sarı{Style.RESET_ALL} "
    test_output += f"{Fore.RED}❌ Kırmızı{Style.RESET_ALL}"
    
    print(test_output)
    print("✅ Renkli terminal desteği çalışıyor")
    tests_passed += 1
except Exception as e:
    print(f"❌ Colorama hatası: {e}")
    tests_failed += 1

# Sonuç
print("\n" + "="*60)
print(f"TEST SONUÇLARI")
print("="*60)
print(f"✅ Geçen: {tests_passed}")
print(f"❌ Başarısız: {tests_failed}")
print(f"\nDurum: {'🎉 TÜM TESTLER GEÇTI!' if tests_failed == 0 else f'⚠️ {tests_failed} test başarısız'}")
print("="*60 + "\n")

sys.exit(0 if tests_failed == 0 else 1)
