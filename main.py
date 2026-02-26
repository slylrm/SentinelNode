#!/usr/bin/env python3
"""
SentinelNode - Host-Based Network Monitoring Agent
Ana program ve CLI arayüzü
Türkçe arayüz ile savunma amaçlı ağ izleme
"""

import sys
import os
import json
import logging
import time
import signal
from pathlib import Path
from datetime import datetime
from typing import Optional

# Renk desteği
try:
    from colorama import Fore, Back, Style, init
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class Fore:
        RED = GREEN = YELLOW = CYAN = WHITE = BLUE = ""
    class Back:
        RED = GREEN = BLACK = ""
    class Style:
        BRIGHT = DIM = RESET_ALL = ""

# İç modüller
from engine.collector import ConnectionCollector
from engine.baseline import BaselineManager
from engine.beacon import BeaconDetector
from engine.scorer import RiskScorer
from engine.analyzer import NetworkAnalyzer
from engine.storage import StorageManager


# Logging yapılandırması
def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """Logging sistemini konfigure et"""
    Path(log_dir).mkdir(exist_ok=True)
    
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    
    # File handler (JSON format)
    fh = logging.FileHandler(
        os.path.join(log_dir, f"sentinel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
        encoding='utf-8'
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}'
    ))
    logger.addHandler(fh)
    
    return logger


# Ana sınıf
class SentinelNode:
    """SentinelNode Ana Motoru"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.logger = setup_logging(self.config['logging']['log_dir'])
        
        # Modülleri başlat
        self.collector = ConnectionCollector()
        self.baseline = BaselineManager(self.config['monitoring']['baseline_duration'])
        self.beacon_detector = BeaconDetector(
            window_size=self.config['monitoring']['window_size'],
            min_connections=self.config['beacon_detection']['min_connections'],
            max_std_dev=self.config['beacon_detection']['max_std_dev']
        )
        self.scorer = RiskScorer(self.config)
        self.analyzer = NetworkAnalyzer(self.baseline, self.beacon_detector, self.scorer)
        self.storage = StorageManager(self.config['database']['path'])
        
        # Durum
        self.running = False
        self.iteration_count = 0
        self.high_risk_events = []
        
        self.logger.info("SentinelNode başlatıldı")
    
    def _load_config(self, config_path: str) -> dict:
        """Konfigürasyonu yükle"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Konfigürasyon yükleme hatası: {e}")
            sys.exit(1)
    
    def print_header(self):
        """Başlık yazdır"""
        if HAS_COLOR:
            print(f"\n{Fore.CYAN}{Style.BRIGHT}")
            print("╔════════════════════════════════════════════════════════════╗")
            print("║            SentinelNode - Network Monitoring Agent        ║")
            print("║         Host-Based Savunma Amaçlı İzleme Sistemi         ║")
            print("╚════════════════════════════════════════════════════════════╝")
            print(Style.RESET_ALL)
        else:
            print("\n=== SentinelNode - Network Monitoring Agent ===\n")
    
    def print_learning_status(self):
        """Öğrenme modu durumunu yazdır"""
        if not self.baseline.is_learning:
            return
        
        progress = self.baseline.get_learning_progress()
        bar_length = 40
        filled = int(bar_length * progress['progress_percent'] / 100)
        bar = '█' * filled + '░' * (bar_length - filled)
        
        if HAS_COLOR:
            print(f"\n{Fore.YELLOW}{Style.BRIGHT}📚 ÖĞRENME MODU AKTIF{Style.RESET_ALL}")
            print(f"  İlerleme: [{bar}] {progress['progress_percent']:.1f}%")
            print(f"  Kalan zaman: {progress['remaining_seconds']:.0f} saniye")
            print(f"  Öğrenilen IP'ler: {progress['learned_ips']}")
            print(f"  Öğrenilen Portlar: {progress['learned_ports']}")
            print(f"  Öğrenilen Process'ler: {progress['learned_processes']}")
        else:
            print(f"\n** ÖĞRENME MODU AKTIF ({progress['progress_percent']:.1f}%) **")
    
    def print_summary(self, summary: dict, beacon_report: dict):
        """Özet raporu yazdır"""
        if HAS_COLOR:
            print(f"\n{Fore.CYAN}{Style.BRIGHT}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{Style.BRIGHT}📊 ÖZETRapor{Style.RESET_ALL} - {summary['timestamp']}")
            print(f"{Fore.CYAN}{Style.BRIGHT}{'='*60}{Style.RESET_ALL}\n")
            
            # Temel istatistikler
            print(f"{Fore.WHITE}Toplam Analiz Edilen Bağlantı: {summary['total_analyzed']}")
            print(f"Benzersiz İşlem: {summary['unique_processes']}")
            print(f"Benzersiz IP: {summary['unique_ips']}")
            print(f"Ortalama Risk Puanı: {summary['average_risk_score']:.1f}")
            print(f"Maksimum Risk Puanı: {summary['max_risk_score']:.1f}\n")
            
            # Risk dağılımı
            print(f"{Fore.WHITE}Risk Dağılımı:")
            print(f"  {Fore.GREEN}● Normal: {summary['risk_distribution']['Normal']}")
            print(f"  {Fore.YELLOW}● Şüpheli: {summary['risk_distribution']['Şüpheli']}")
            print(f"  {Fore.RED}● Yüksek Risk: {summary['risk_distribution']['Yüksek Risk']}")
            print(f"  {Fore.RED}{Back.BLACK}● Kritik: {summary['risk_distribution']['Kritik']}{Style.RESET_ALL}")
            
            # Beacon durumu
            if beacon_report['beacon_count'] > 0:
                print(f"\n{Fore.RED}{Style.BRIGHT}🚨 BEACON DAVRANIŞI TESPİT EDİLDİ!{Style.RESET_ALL}")
                print(f"  {Fore.RED}Tespit Edilen Beacon'lar: {beacon_report['beacon_count']}")
                for beacon in beacon_report['beacons'][:3]:
                    print(f"    • {beacon['process']} → {beacon['target_ip']}:{beacon['connection_count']} (Güven: {beacon['confidence']:.0f}%)")
                print()
            
            # Yüksek riskli olaylar
            high_risks = self.analyzer.get_high_risk_events()
            if high_risks:
                print(f"{Fore.RED}{Style.BRIGHT}⚠️ YÜKSEK RİSK OLAYLARI ({len(high_risks)}){Style.RESET_ALL}")
                for event in high_risks[:5]:
                    if 'risk_data' in event and event['risk_data']:
                        conn = event['connection']
                        print(f"    • {conn.get('process_name')} → {conn.get('remote_ip')}:{conn.get('remote_port')} ({event['risk_data']['risk_score']:.0f})")
                print()
        else:
            print(f"\n{'='*60}")
            print(f"ÖZETRapor - {summary['timestamp']}")
            print(f"{'='*60}\n")
            print(f"Toplam Analiz: {summary['total_analyzed']}")
            print(f"Benzersiz İşlem: {summary['unique_processes']}")
            print(f"Benzersiz IP: {summary['unique_ips']}")
            print(f"Ort. Risk: {summary['average_risk_score']:.1f}")
    
    def print_detailed_risks(self):
        """Detaylı risk bilgilerini yazdır"""
        high_risks = self.analyzer.get_high_risk_events(threshold=60)
        
        if not high_risks:
            if HAS_COLOR:
                print(f"{Fore.GREEN}✓ Yüksek Risk Olayı Yok{Style.RESET_ALL}\n")
            else:
                print("✓ Yüksek Risk Olayı Yok\n")
            return
        
        if HAS_COLOR:
            print(f"{Fore.RED}{Style.BRIGHT}{'─'*60}{Style.RESET_ALL}")
            print(f"{Fore.RED}{Style.BRIGHT}🔍 DETAYLI YÜKSEK RİSK ANALİZİ{Style.RESET_ALL}")
            print(f"{Fore.RED}{Style.BRIGHT}{'─'*60}{Style.RESET_ALL}\n")
        else:
            print(f"{'─'*60}")
            print("DETAYLI YÜKSEK RİSK ANALİZİ")
            print(f"{'─'*60}\n")
        
        for i, event in enumerate(high_risks[:10], 1):
            if 'risk_data' not in event or not event['risk_data']:
                continue
            
            conn = event['connection']
            risk = event['risk_data']
            
            risk_color = Fore.RED if risk['risk_level'] == 'Kritik' else Fore.YELLOW
            
            if HAS_COLOR:
                print(f"{Fore.CYAN}[{i}] {conn.get('process_name')} → {conn.get('remote_ip')}:{conn.get('remote_port')}{Style.RESET_ALL}")
                print(f"    Risk Puanı: {risk_color}{risk['risk_score']:.0f}{Style.RESET_ALL} | Düzey: {risk_color}{risk['risk_level']}{Style.RESET_ALL}")
                
                if risk['risk_factors']:
                    print(f"    Risk Faktörleri:")
                    for factor in risk['risk_factors']:
                        print(f"      • {factor['factor']}: +{factor['score']}")
                print()
            else:
                print(f"[{i}] {conn.get('process_name')} → {conn.get('remote_ip')}:{conn.get('remote_port')}")
                print(f"    Risk: {risk['risk_score']:.0f} | Düzey: {risk['risk_level']}")
                if risk['risk_factors']:
                    for factor in risk['risk_factors']:
                        print(f"      • {factor['factor']}: +{factor['score']}")
    
    def handle_signal(self, signum, frame):
        """Sinyal işleyicisi (Ctrl+C)"""
        print(f"\n\n{Fore.YELLOW}Kapatılıyor...{Style.RESET_ALL}")
        self.running = False
    
    def run_monitoring_cycle(self):
        """Bir izleme döngüsünü çalıştır"""
        try:
            # Bağlantıları topla
            connections = self.collector.get_active_connections()
            
            # Baseline'a ekle (öğrenme modunda)
            if self.baseline.is_learning:
                for conn in connections:
                    self.baseline.add_connection(conn)
            
            # Veritabanına kaydet ve analiz et
            for conn in connections:
                conn_id = self.storage.record_connection(conn)
                analysis = self.analyzer.analyze_connection(conn)
                
                if 'risk_data' in analysis and analysis['risk_data']:
                    risk_score = analysis['risk_data'].get('risk_score', 0)
                    if risk_score >= 60:
                        self.storage.record_risk_event(conn_id, analysis['risk_data'])
                        self.high_risk_events.append(analysis)
            
            # Öğrenme süresi kontrol et
            if not self.baseline.update_learning_status() and self.baseline.is_learning:
                self.logger.info("Kontrol modu etkinleştirildi")
            
            self.iteration_count += 1
            
        except Exception as e:
            self.logger.error(f"Döngü hatası: {e}")
    
    def run(self, check_interval: int = 5):
        """Sürekli izlemeyi başlat"""
        self.running = True
        
        # Sinyal işleyiciyi konfigure et
        signal.signal(signal.SIGINT, self.handle_signal)
        
        self.print_header()
        self.logger.info("İzleme başladı")
        
        last_summary_time = time.time()
        summary_interval = 60  # 60 saniyede bir özet
        
        try:
            while self.running:
                # İzleme döngüsü
                self.run_monitoring_cycle()
                
                # Öğrenme modu durumu
                if self.baseline.is_learning:
                    self.print_learning_status()
                
                # Dönemsel özet
                current_time = time.time()
                if current_time - last_summary_time >= summary_interval:
                    summary = self.analyzer.get_summary_report()
                    beacon_report = self.beacon_detector.get_beacon_report()
                    
                    self.print_summary(summary, beacon_report)
                    self.print_detailed_risks()
                    
                    last_summary_time = current_time
                
                # Bekleme
                time.sleep(check_interval)
        
        except KeyboardInterrupt:
            pass
        finally:
            self.shutdown()
    
    def shutdown(self):
        """Programı kapat"""
        if HAS_COLOR:
            print(f"\n{Fore.YELLOW}{Style.BRIGHT}Kapatılıyor...{Style.RESET_ALL}")
        else:
            print("\nKapatılıyor...")
        
        # Baseline kaydet
        self.baseline.save_baseline("current_baseline.json")
        
        # Veri tabanını kapat
        self.storage.close()
        
        self.logger.info("SentinelNode kapatıldı")
        
        if HAS_COLOR:
            print(f"{Fore.GREEN}{Style.BRIGHT}Başarıyla kapatıldı.{Style.RESET_ALL}")
        else:
            print("Başarıyla kapatıldı.")


def main():
    """Ana giriş noktası"""
    # Konfigürasyon dosyası kontrolü
    if not os.path.exists('config.json'):
        print("Hata: config.json dosyası bulunamadı!")
        sys.exit(1)
    
    # SentinelNode başlat
    sentinel = SentinelNode('config.json')
    
    # İzlemeyi başlat
    check_interval = sentinel.config['monitoring']['check_interval']
    sentinel.run(check_interval=check_interval)


if __name__ == '__main__':
    main()
