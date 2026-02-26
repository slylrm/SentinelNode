"""
Collector Modülü - Network Bağlantı Toplama
Aktif bağlantıları analiz eder ve detaylı bilgi toplar
"""

import psutil
import logging
from typing import List, Dict, Any
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ConnectionCollector:
    """Ağ bağlantılarını toplar ve işler"""
    
    def __init__(self):
        self.last_collected = None
        self.collection_count = 0
    
    def get_active_connections(self) -> List[Dict[str, Any]]:
        """Tüm aktif bağlantıları topla"""
        connections = []
        
        try:
            # Tüm ağ bağlantılarını al
            for conn in psutil.net_connections(kind='inet'):
                try:
                    # Filtreleme: sadece outbound bağlantılar (ESTABLISHED, CONNECTING)
                    if conn.status not in ('ESTABLISHED', 'TIME_WAIT', 'SYN_SENT', 'CONNECTING'):
                        continue
                    
                    # Loopback ve local bağlantıları atla
                    if conn.raddr is None or conn.raddr[0] in ('127.0.0.1', '::1', 'localhost'):
                        continue
                    
                    # Process bilgisini al
                    process_info = self._get_process_info(conn.pid)
                    
                    connection_data = {
                        'timestamp': datetime.now().isoformat(),
                        'pid': conn.pid,
                        'process_name': process_info.get('name', 'unknown'),
                        'executable_path': process_info.get('path', 'unknown'),
                        'parent_pid': process_info.get('parent_pid', -1),
                        'local_ip': conn.laddr[0],
                        'local_port': conn.laddr[1],
                        'remote_ip': conn.raddr[0],
                        'remote_port': conn.raddr[1],
                        'status': conn.status,
                        'protocol': 'TCP' if conn.type == 1 else 'UDP'
                    }
                    
                    if connection_data['remote_ip']:  # Geçerli IP ise ekle
                        connections.append(connection_data)
                
                except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError) as e:
                    logger.debug(f"Process bilgisi alınamadı (PID: {conn.pid}): {e}")
                    continue
            
            self.last_collected = datetime.now()
            self.collection_count += 1
            logger.info(f"Toplam {len(connections)} bağlantı toplandı")
            
        except Exception as e:
            logger.error(f"Bağlantı toplama hatası: {e}")
        
        return connections
    
    def _get_process_info(self, pid: int) -> Dict[str, Any]:
        """Process bilgilerini al"""
        try:
            process = psutil.Process(pid)
            return {
                'name': process.name(),
                'path': process.exe(),
                'parent_pid': process.ppid(),
                'username': process.username() if hasattr(process, 'username') else 'unknown',
                'create_time': process.create_time()
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return {
                'name': 'unknown',
                'path': 'unknown',
                'parent_pid': -1,
                'username': 'unknown',
                'create_time': None
            }
    
    def get_process_by_pid(self, pid: int) -> Dict[str, Any]:
        """PID'den process bilgisini al"""
        return self._get_process_info(pid)
    
    def get_connections_by_process(self, process_name: str) -> List[Dict[str, Any]]:
        """Process ismine göre bağlantıları filtrele"""
        try:
            filtered = []
            for conn in psutil.net_connections(kind='inet'):
                try:
                    if conn.pid and psutil.Process(conn.pid).name().lower() == process_name.lower():
                        if conn.raddr:
                            filtered.append({
                                'remote_ip': conn.raddr[0],
                                'remote_port': conn.raddr[1],
                                'status': conn.status
                            })
                except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                    continue
            
            return filtered
        except Exception as e:
            logger.error(f"Process filtreleme hatası: {e}")
            return []
    
    def get_connections_by_ip(self, remote_ip: str) -> List[Dict[str, Any]]:
        """IP'ye göre bağlantıları filtrele"""
        try:
            filtered = []
            for conn in psutil.net_connections(kind='inet'):
                try:
                    if conn.raddr and conn.raddr[0] == remote_ip:
                        process_info = self._get_process_info(conn.pid)
                        filtered.append({
                            'pid': conn.pid,
                            'process_name': process_info.get('name'),
                            'remote_port': conn.raddr[1],
                            'status': conn.status
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                    continue
            
            return filtered
        except Exception as e:
            logger.error(f"IP filtreleme hatası: {e}")
            return []
    
    def identify_listening_processes(self) -> List[Dict[str, Any]]:
        """Dinleme modundaki (listening) process'leri tanımla"""
        listening = []
        
        try:
            for conn in psutil.net_connections(kind='inet'):
                if conn.status == 'LISTEN':
                    try:
                        process_info = self._get_process_info(conn.pid)
                        listening.append({
                            'pid': conn.pid,
                            'process_name': process_info.get('name'),
                            'local_port': conn.laddr[1],
                            'protocol': 'TCP' if conn.type == 1 else 'UDP'
                        })
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
        except Exception as e:
            logger.error(f"Listening process tanımlama hatası: {e}")
        
        return listening
    
    def get_statistics(self) -> Dict[str, Any]:
        """Collector istatistikleri"""
        try:
            io_counters = psutil.net_io_counters()
            return {
                'bytes_sent': io_counters.bytes_sent,
                'bytes_recv': io_counters.bytes_recv,
                'packets_sent': io_counters.packets_sent,
                'packets_recv': io_counters.packets_recv,
                'collection_count': self.collection_count,
                'last_collection': self.last_collected.isoformat() if self.last_collected else None
            }
        except Exception as e:
            logger.error(f"İstatistik toplama hatası: {e}")
            return {}
