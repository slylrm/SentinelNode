"""
Storage Modülü - SQLite Veri Tabanı Yönetimi
Tüm network eventlerini ve risk skorlarını kaydeder
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class StorageManager:
    """SQLite veri tabanı yöneticisi"""
    
    def __init__(self, db_path: str = "sentinel.db"):
        self.db_path = db_path
        self.connection = None
        self.initialize_database()
    
    def initialize_database(self):
        """Veri tabanı tablolarını oluştur"""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            cursor = self.connection.cursor()
            
            # Bağlantı tablosu
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS connections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    local_pid INTEGER,
                    process_name TEXT,
                    executable_path TEXT,
                    parent_pid INTEGER,
                    remote_ip TEXT,
                    remote_port INTEGER,
                    status TEXT,
                    is_baseline INTEGER DEFAULT 0
                )
            """)
            
            # Baseline tablosu
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS baseline (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    process_name TEXT,
                    remote_ip TEXT,
                    remote_port INTEGER,
                    frequency INTEGER DEFAULT 1
                )
            """)
            
            # Risk olayları tablosu
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS risk_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    connection_id INTEGER,
                    risk_score REAL,
                    risk_level TEXT,
                    detection_type TEXT,
                    details TEXT,
                    FOREIGN KEY (connection_id) REFERENCES connections(id)
                )
            """)
            
            # Anomali tablosu
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS anomalies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    anomaly_type TEXT,
                    description TEXT,
                    severity TEXT,
                    details TEXT
                )
            """)
            
            # İstatistik tablosu
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metric_name TEXT,
                    metric_value REAL,
                    details TEXT
                )
            """)
            
            # İndeksler
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON connections(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_remote_ip ON connections(remote_ip)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_process ON connections(process_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_risk_timestamp ON risk_events(timestamp)")
            
            self.connection.commit()
            logger.info("Veri tabanı başarıyla başlatıldı")
            
        except Exception as e:
            logger.error(f"Veri tabanı başlatma hatası: {e}")
            raise
    
    def record_connection(self, connection_data: Dict[str, Any]) -> int:
        """Yeni bağlantı kaydı ekle"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO connections 
                (local_pid, process_name, executable_path, parent_pid, remote_ip, remote_port, status, is_baseline)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                connection_data.get('pid'),
                connection_data.get('process_name'),
                connection_data.get('executable_path'),
                connection_data.get('parent_pid'),
                connection_data.get('remote_ip'),
                connection_data.get('remote_port'),
                connection_data.get('status', 'ESTABLISHED'),
                connection_data.get('is_baseline', 0)
            ))
            self.connection.commit()
            return cursor.lastrowid
            
        except Exception as e:
            logger.error(f"Bağlantı kaydı hatası: {e}")
            return -1
    
    def record_risk_event(self, connection_id: int, risk_data: Dict[str, Any]) -> int:
        """Risk olayı kaydı ekle"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO risk_events 
                (connection_id, risk_score, risk_level, detection_type, details)
                VALUES (?, ?, ?, ?, ?)
            """, (
                connection_id,
                risk_data.get('score', 0),
                risk_data.get('level', 'Normal'),
                risk_data.get('type', 'Unknown'),
                json.dumps(risk_data.get('details', {}))
            ))
            self.connection.commit()
            return cursor.lastrowid
            
        except Exception as e:
            logger.error(f"Risk olayı kaydı hatası: {e}")
            return -1
    
    def record_anomaly(self, anomaly_data: Dict[str, Any]) -> int:
        """Anomali kaydı ekle"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO anomalies 
                (anomaly_type, description, severity, details)
                VALUES (?, ?, ?, ?)
            """, (
                anomaly_data.get('type'),
                anomaly_data.get('description'),
                anomaly_data.get('severity', 'Medium'),
                json.dumps(anomaly_data.get('details', {}))
            ))
            self.connection.commit()
            return cursor.lastrowid
            
        except Exception as e:
            logger.error(f"Anomali kaydı hatası: {e}")
            return -1
    
    def add_baseline_entry(self, entry: Dict[str, Any]):
        """Baseline girdisi ekle"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO baseline 
                (process_name, remote_ip, remote_port)
                VALUES (?, ?, ?)
            """, (
                entry.get('process_name'),
                entry.get('remote_ip'),
                entry.get('remote_port')
            ))
            self.connection.commit()
            
        except Exception as e:
            logger.error(f"Baseline girdisi ekleme hatası: {e}")
    
    def get_baseline(self) -> List[Dict[str, Any]]:
        """Baseline verilerini getir"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM baseline")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Baseline okuma hatası: {e}")
            return []
    
    def get_recent_connections(self, minutes: int = 30) -> List[Dict[str, Any]]:
        """Son N dakikadaki bağlantıları getir"""
        try:
            cursor = self.connection.cursor()
            since = datetime.now() - timedelta(minutes=minutes)
            cursor.execute("""
                SELECT * FROM connections 
                WHERE timestamp >= ? 
                ORDER BY timestamp DESC
            """, (since,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Son bağlantılar okuma hatası: {e}")
            return []
    
    def get_high_risk_events(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Yüksek riskli olayları getir"""
        try:
            cursor = self.connection.cursor()
            since = datetime.now() - timedelta(hours=hours)
            cursor.execute("""
                SELECT * FROM risk_events 
                WHERE timestamp >= ? AND risk_level IN ('Yüksek Risk', 'Kritik')
                ORDER BY timestamp DESC
            """, (since,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Yüksek risk olayları okuma hatası: {e}")
            return []
    
    def cleanup_old_data(self, days: int = 30):
        """Eski verileri sil"""
        try:
            cursor = self.connection.cursor()
            cutoff_date = datetime.now() - timedelta(days=days)
            
            cursor.execute("DELETE FROM connections WHERE timestamp < ?", (cutoff_date,))
            cursor.execute("DELETE FROM risk_events WHERE timestamp < ?", (cutoff_date,))
            cursor.execute("DELETE FROM anomalies WHERE timestamp < ?", (cutoff_date,))
            cursor.execute("DELETE FROM statistics WHERE timestamp < ?", (cutoff_date,))
            
            self.connection.commit()
            logger.info(f"{days} gün öncesinden veri temizlendi")
            
        except Exception as e:
            logger.error(f"Veri temizleme hatası: {e}")
    
    def get_daily_summary(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Günlük özet raporu getir"""
        if date is None:
            date = datetime.now()
        
        try:
            cursor = self.connection.cursor()
            day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            # Toplam bağlantı
            cursor.execute("""
                SELECT COUNT(*) as count FROM connections 
                WHERE timestamp >= ? AND timestamp < ?
            """, (day_start, day_end))
            total_connections = cursor.fetchone()['count']
            
            # Risk olayları
            cursor.execute("""
                SELECT risk_level, COUNT(*) as count FROM risk_events 
                WHERE timestamp >= ? AND timestamp < ?
                GROUP BY risk_level
            """, (day_start, day_end))
            risk_events = {row['risk_level']: row['count'] for row in cursor.fetchall()}
            
            # Benzersiz IP'ler
            cursor.execute("""
                SELECT COUNT(DISTINCT remote_ip) as count FROM connections 
                WHERE timestamp >= ? AND timestamp < ?
            """, (day_start, day_end))
            unique_ips = cursor.fetchone()['count']
            
            # Benzersiz işlemler
            cursor.execute("""
                SELECT COUNT(DISTINCT process_name) as count FROM connections 
                WHERE timestamp >= ? AND timestamp < ?
            """, (day_start, day_end))
            unique_processes = cursor.fetchone()['count']
            
            return {
                'date': date.strftime('%Y-%m-%d'),
                'total_connections': total_connections,
                'unique_ips': unique_ips,
                'unique_processes': unique_processes,
                'risk_events': risk_events
            }
            
        except Exception as e:
            logger.error(f"Günlük özet hatası: {e}")
            return {}
    
    def close(self):
        """Veri tabanı bağlantısını kapat"""
        if self.connection:
            self.connection.close()
            logger.info("Veri tabanı bağlantısı kapatıldı")
