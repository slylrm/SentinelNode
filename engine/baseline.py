"""
Baseline Modülü - Öğrenme Modu
İlk 30 dakikada normal ağ davranışını tanımlar ve baseline oluşturur
"""

import logging
from typing import Dict, List, Set, Tuple, Any
from datetime import datetime, timedelta
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class BaselineManager:
    """Baseline öğrenme ve yönetimi"""
    
    def __init__(self, duration_seconds: int = 1800):  # 30 dakika
        self.duration_seconds = duration_seconds
        self.start_time = datetime.now()
        self.is_learning = True
        self.learned_ips = set()
        self.learned_ports = set()
        self.learned_connections = defaultdict(set)  # process -> {(ip, port)}
        self.connection_history = defaultdict(list)  # process -> [(ip, port, timestamp)]
    
    def add_connection(self, connection_data: Dict[str, Any]):
        """Bağlantı verilerini baseline'a ekle"""
        if not self.is_learning:
            return
        
        try:
            remote_ip = connection_data.get('remote_ip')
            remote_port = connection_data.get('remote_port')
            process_name = connection_data.get('process_name', 'unknown')
            timestamp = datetime.fromisoformat(connection_data.get('timestamp', datetime.now().isoformat()))
            
            if remote_ip and remote_port:
                self.learned_ips.add(remote_ip)
                self.learned_ports.add(remote_port)
                self.learned_connections[process_name].add((remote_ip, remote_port))
                self.connection_history[process_name].append({
                    'ip': remote_ip,
                    'port': remote_port,
                    'timestamp': timestamp
                })
        
        except Exception as e:
            logger.error(f"Baseline'a bağlantı ekleme hatası: {e}")
    
    def update_learning_status(self) -> bool:
        """Öğrenme süresi bitip bitmediğini kontrol et"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if elapsed >= self.duration_seconds and self.is_learning:
            self.is_learning = False
            logger.info(f"Öğrenme modu tamamlandı ({elapsed:.0f}s). Kontrol modu etkinleştirildi.")
            return False
        
        return self.is_learning
    
    def get_learning_progress(self) -> Dict[str, Any]:
        """Öğrenme ilerleme bilgisi"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        progress = min(100, (elapsed / self.duration_seconds) * 100)
        remaining = max(0, self.duration_seconds - elapsed)
        
        return {
            'is_learning': self.is_learning,
            'elapsed_seconds': elapsed,
            'remaining_seconds': remaining,
            'progress_percent': progress,
            'learned_ips': len(self.learned_ips),
            'learned_ports': len(self.learned_ports),
            'learned_processes': len(self.learned_connections)
        }
    
    def is_connection_baseline(self, connection_data: Dict[str, Any]) -> bool:
        """Bağlantı baseline'ın parçası mı kontrol et"""
        if self.is_learning:
            return True
        
        remote_ip = connection_data.get('remote_ip')
        remote_port = connection_data.get('remote_port')
        process_name = connection_data.get('process_name', 'unknown')
        
        # Process'in hiç baseline'de olmadığı
        if process_name not in self.learned_connections:
            return False
        
        # Process'in bilinen bağlantılarında var mı?
        return (remote_ip, remote_port) in self.learned_connections[process_name]
    
    def get_baseline_report(self) -> Dict[str, Any]:
        """Baseline raporu"""
        report = {
            'generated_at': datetime.now().isoformat(),
            'learning_duration': self.duration_seconds,
            'total_learned_ips': len(self.learned_ips),
            'total_learned_ports': len(self.learned_ports),
            'total_processes': len(self.learned_connections),
            'ips': sorted(list(self.learned_ips)),
            'ports': sorted(list(self.learned_ports)),
            'processes': {}
        }
        
        # Her process için detay
        for process_name, connections in self.learned_connections.items():
            report['processes'][process_name] = {
                'connection_count': len(connections),
                'connections': [
                    {'ip': ip, 'port': port} 
                    for ip, port in sorted(list(connections))
                ]
            }
        
        return report
    
    def save_baseline(self, filepath: str):
        """Baseline'ı dosyaya kaydet"""
        try:
            report = self.get_baseline_report()
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            logger.info(f"Baseline '{filepath}' dosyasına kaydedildi")
        except Exception as e:
            logger.error(f"Baseline kaydetme hatası: {e}")
    
    def load_baseline(self, filepath: str) -> bool:
        """Baseline'ı dosyadan yükle"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Verileri yükle
            self.learned_ips = set(data.get('ips', []))
            self.learned_ports = set(data.get('ports', []))
            
            for process_name, proc_data in data.get('processes', {}).items():
                for conn in proc_data.get('connections', []):
                    self.learned_connections[process_name].add(
                        (conn['ip'], conn['port'])
                    )
            
            logger.info(f"Baseline '{filepath}' dosyasından yüklendi")
            return True
        except Exception as e:
            logger.error(f"Baseline yükleme hatası: {e}")
            return False
    
    def get_process_connections(self, process_name: str) -> Set[Tuple[str, int]]:
        """Process'in bilinen bağlantılarını getir"""
        return self.learned_connections.get(process_name, set())
    
    def get_process_connection_history(self, process_name: str) -> List[Dict[str, Any]]:
        """Process'in bağlantı geçmişini getir"""
        return self.connection_history.get(process_name, [])
    
    def get_deviations(self, new_connection: Dict[str, Any]) -> List[str]:
        """Baseline sapmasını analiz et"""
        deviations = []
        
        remote_ip = new_connection.get('remote_ip')
        remote_port = new_connection.get('remote_port')
        process_name = new_connection.get('process_name', 'unknown')
        
        if self.is_learning:
            return deviations
        
        # Process'i hiç görmemişiz
        if process_name not in self.learned_connections:
            deviations.append(f"Yeni process: {process_name}")
        
        # IP baseline'de yok
        if remote_ip not in self.learned_ips:
            deviations.append(f"Bilinmeyen IP: {remote_ip}")
        
        # Port baseline'de yok
        if remote_port not in self.learned_ports:
            deviations.append(f"Standart dışı port: {remote_port}")
        
        # Process'in hedefi değil
        if (remote_ip, remote_port) not in self.learned_connections.get(process_name, set()):
            deviations.append(f"Process={process_name} bu hedefe ({remote_ip}:{remote_port}) hiç bağlanmamıştı")
        
        return deviations
