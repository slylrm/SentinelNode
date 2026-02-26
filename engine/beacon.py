"""
Beacon Detection Modülü - C2 Davranış Tespiti
Command & Control beacon aktivitelerini tespit eder
"""

import logging
import numpy as np
from typing import Dict, List, Set, Any, Optional
from collections import defaultdict, deque
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class BeaconDetector:
    """Beacon (C2) davranışını tespit eder"""
    
    def __init__(self, window_size: int = 20, min_connections: int = 3, max_std_dev: float = 2.0):
        self.window_size = window_size
        self.min_connections = min_connections
        self.max_std_dev = max_std_dev
        
        # (process, ip) -> [timestamps]
        self.connection_timestamps = defaultdict(lambda: deque(maxlen=window_size + 10))
        self.beacon_candidates = set()
        self.confirmed_beacons = set()
    
    def add_connection(self, connection_data: Dict[str, Any]):
        """Yeni bağlantı ekle"""
        try:
            process_name = connection_data.get('process_name', 'unknown')
            remote_ip = connection_data.get('remote_ip')
            timestamp = datetime.fromisoformat(connection_data.get('timestamp', datetime.now().isoformat()))
            
            if remote_ip:
                key = (process_name, remote_ip)
                self.connection_timestamps[key].append(timestamp.timestamp())
        
        except Exception as e:
            logger.error(f"Beacon zaman kaydı hatası: {e}")
    
    def detect_beacons(self) -> List[Dict[str, Any]]:
        """Beacon davranış tespiti yap"""
        detected_beacons = []
        
        for (process_name, remote_ip), timestamps in self.connection_timestamps.items():
            if len(timestamps) < self.min_connections:
                continue
            
            # İstatistik hesapla
            stats = self._calculate_interval_statistics(list(timestamps))
            
            if stats is None:
                continue
            
            is_beacon, confidence = self._is_beacon_behavior(stats)
            
            if is_beacon:
                beacon_info = {
                    'process': process_name,
                    'target_ip': remote_ip,
                    'connection_count': len(timestamps),
                    'mean_interval': stats['mean'],
                    'std_dev': stats['std_dev'],
                    'confidence': confidence,
                    'last_seen': datetime.fromtimestamp(timestamps[-1]).isoformat(),
                    'intervals': stats['intervals']
                }
                
                detected_beacons.append(beacon_info)
                self.beacon_candidates.add((process_name, remote_ip))
        
        return detected_beacons
    
    def _calculate_interval_statistics(self, timestamps: List[float]) -> Optional[Dict[str, Any]]:
        """Zaman aralıkları istatistiklerini hesapla"""
        try:
            if len(timestamps) < 2:
                return None
            
            # Zaman aralıklarını hesapla
            sorted_times = sorted(timestamps)
            intervals = np.diff(sorted_times)
            
            if len(intervals) == 0:
                return None
            
            return {
                'mean': float(np.mean(intervals)),
                'std_dev': float(np.std(intervals)),
                'median': float(np.median(intervals)),
                'min': float(np.min(intervals)),
                'max': float(np.max(intervals)),
                'intervals': intervals.tolist()
            }
        
        except Exception as e:
            logger.error(f"İstatistik hesaplama hatası: {e}")
            return None
    
    def _is_beacon_behavior(self, stats: Dict[str, Any]) -> tuple:
        """Beacon davranış özellikleri kontrol et"""
        confidence = 0.0
        
        try:
            # Düşük standart sapma -> periyodik davranış
            if stats['std_dev'] <= self.max_std_dev:
                confidence += 40
            
            # Mean interval 10-3600 saniye arasında?
            if 10 <= stats['mean'] <= 3600:
                confidence += 30
            
            # Min-max range az mı?
            range_ratio = (stats['max'] - stats['min']) / max(stats['mean'], 1)
            if range_ratio < 1.5:
                confidence += 20
            
            # Düşük varyasyon (CV)
            cv = stats['std_dev'] / max(stats['mean'], 1)
            if cv < 0.5:
                confidence += 10
            
            is_beacon = confidence >= 70
            
            return is_beacon, confidence
        
        except Exception as e:
            logger.error(f"Beacon davranış analizi hatası: {e}")
            return False, 0.0
    
    def get_beacon_report(self) -> Dict[str, Any]:
        """Beacon detection raporu"""
        detected = self.detect_beacons()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_suspects': len(self.connection_timestamps),
            'beacon_count': len([b for b in detected if b['confidence'] >= 70]),
            'suspicious_count': len([b for b in detected if 50 <= b['confidence'] < 70]),
            'beacons': sorted(
                detected,
                key=lambda x: x['confidence'],
                reverse=True
            )
        }
        
        return report
    
    def is_beacon_candidate(self, process_name: str, remote_ip: str) -> bool:
        """Process-IP ikilisi beacon adayı mı?"""
        return (process_name, remote_ip) in self.beacon_candidates
    
    def get_beacon_for_ip(self, remote_ip: str) -> List[Dict[str, Any]]:
        """IP adresi için beacon adaylarını getir"""
        beacons = self.detect_beacons()
        return [b for b in beacons if b['target_ip'] == remote_ip]
    
    def get_beacon_for_process(self, process_name: str) -> List[Dict[str, Any]]:
        """Process için beacon adaylarını getir"""
        beacons = self.detect_beacons()
        return [b for b in beacons if b['process'] == process_name]
    
    def clear_old_data(self, older_than_seconds: int = 3600):
        """Eski verileri sil"""
        now = datetime.now().timestamp()
        cutoff = now - older_than_seconds
        
        for key in list(self.connection_timestamps.keys()):
            timestamps = self.connection_timestamps[key]
            # Tüm timestamplar eski ise sil
            if all(ts < cutoff for ts in timestamps):
                del self.connection_timestamps[key]
                self.beacon_candidates.discard(key)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Beacon detector istatistikleri"""
        beacons = self.detect_beacons()
        
        return {
            'total_tracked_pairs': len(self.connection_timestamps),
            'beacon_candidates': len([b for b in beacons if b['confidence'] >= 70]),
            'suspicious': len([b for b in beacons if 50 <= b['confidence'] < 70]),
            'mean_intervals': {
                'total': sum(len(ts) for ts in self.connection_timestamps.values()),
                'tracked': len(self.connection_timestamps)
            }
        }
