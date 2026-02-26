"""
Analyzer Modülü - Merkezi Analizi Motoru
Tüm verileri toplar, baseline ile karşılaştırır ve risk puanı hesaplar
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class NetworkAnalyzer:
    """Ağ trafiği analiz motoru"""
    
    def __init__(self, baseline_manager, beacon_detector, risk_scorer):
        self.baseline = baseline_manager
        self.beacon_detector = beacon_detector
        self.scorer = risk_scorer
        self.analyzed_connections = []
        self.process_history = defaultdict(list)
        self.ip_history = defaultdict(list)
    
    def analyze_connection(self, connection_data: Dict[str, Any]) -> Dict[str, Any]:
        """Tek bir bağlantı analiz et"""
        try:
            analysis_result = {
                'timestamp': datetime.now().isoformat(),
                'connection': connection_data,
                'is_baseline_deviation': False,
                'baseline_deviations': [],
                'is_beacon': False,
                'beacon_confidence': 0,
                'is_new_outbound_process': False,
                'risk_data': None
            }
            
            # 1. Baseline kontrol
            if not self.baseline.is_learning:
                deviations = self.baseline.get_deviations(connection_data)
                if deviations:
                    analysis_result['is_baseline_deviation'] = True
                    analysis_result['baseline_deviations'] = deviations
            
            # 2. Beacon kontrol
            self.beacon_detector.add_connection(connection_data)
            beacons = self.beacon_detector.detect_beacons()
            process_name = connection_data.get('process_name')
            remote_ip = connection_data.get('remote_ip')
            
            for beacon in beacons:
                if beacon['process'] == process_name and beacon['target_ip'] == remote_ip:
                    analysis_result['is_beacon'] = True
                    analysis_result['beacon_confidence'] = beacon['confidence']
                    break
            
            # 3. Yeni process kontrolü
            if process_name not in self.process_history:
                analysis_result['is_new_outbound_process'] = True
            
            # 4. Risk skoru hesapla
            analysis_result['risk_data'] = self.scorer.calculate_risk_score(
                connection_data,
                analysis_result
            )
            
            # Geçmişe ekle
            self.analyzed_connections.append(analysis_result)
            self.process_history[process_name].append(connection_data)
            self.ip_history[remote_ip].append(connection_data)
            
            return analysis_result
        
        except Exception as e:
            logger.error(f"Bağlantı analizi hatası: {e}")
            return {
                'error': str(e),
                'connection': connection_data
            }
    
    def analyze_batch(self, connections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Bağlantı grubunu analiz et"""
        results = []
        
        for connection in connections:
            result = self.analyze_connection(connection)
            results.append(result)
        
        return results
    
    def get_high_risk_events(self, threshold: int = 60) -> List[Dict[str, Any]]:
        """Yüksek riskli olayları getir"""
        high_risk = []
        
        for analysis in self.analyzed_connections:
            if 'risk_data' in analysis and analysis['risk_data']:
                if analysis['risk_data'].get('risk_score', 0) >= threshold:
                    high_risk.append(analysis)
        
        return high_risk
    
    def get_process_analysis(self, process_name: str) -> Dict[str, Any]:
        """Process için analiz getir"""
        connections = self.process_history.get(process_name, [])
        
        if not connections:
            return {'process': process_name, 'analysis': 'Veri bulunamadı'}
        
        unique_ips = set(c.get('remote_ip') for c in connections if c.get('remote_ip'))
        unique_ports = set(c.get('remote_port') for c in connections if c.get('remote_port'))
        
        # Risk ortalama
        risks = [
            a.get('risk_data', {}).get('risk_score', 0)
            for a in self.analyzed_connections
            if a.get('connection', {}).get('process_name') == process_name
        ]
        
        avg_risk = sum(risks) / len(risks) if risks else 0
        
        return {
            'process': process_name,
            'total_connections': len(connections),
            'unique_ips': len(unique_ips),
            'unique_ports': len(unique_ports),
            'ips': sorted(list(unique_ips)),
            'ports': sorted(list(unique_ports)),
            'average_risk_score': avg_risk,
            'high_risk_count': len([r for r in risks if r >= 60])
        }
    
    def get_ip_analysis(self, remote_ip: str) -> Dict[str, Any]:
        """IP adresi için analiz getir"""
        connections = self.ip_history.get(remote_ip, [])
        
        if not connections:
            return {'ip': remote_ip, 'analysis': 'Veri bulunamadı'}
        
        unique_processes = set(c.get('process_name') for c in connections if c.get('process_name'))
        unique_ports = set(c.get('remote_port') for c in connections if c.get('remote_port'))
        
        # Risk ortalama
        risks = [
            a.get('risk_data', {}).get('risk_score', 0)
            for a in self.analyzed_connections
            if a.get('connection', {}).get('remote_ip') == remote_ip
        ]
        
        avg_risk = sum(risks) / len(risks) if risks else 0
        
        # Beacon kontrolü
        beacon_results = self.beacon_detector.get_beacon_for_ip(remote_ip)
        
        return {
            'ip': remote_ip,
            'total_connections': len(connections),
            'unique_processes': len(unique_processes),
            'unique_ports': len(unique_ports),
            'processes': sorted(list(unique_processes)),
            'ports': sorted(list(unique_ports)),
            'average_risk_score': avg_risk,
            'high_risk_count': len([r for r in risks if r >= 60]),
            'beacon_candidates': len(beacon_results)
        }
    
    def get_summary_report(self) -> Dict[str, Any]:
        """Genel özet raporu"""
        try:
            all_risks = [
                a.get('risk_data', {}).get('risk_score', 0)
                for a in self.analyzed_connections
                if a.get('risk_data')
            ]
            
            risk_levels = {
                'Normal': 0,
                'Şüpheli': 0,
                'Yüksek Risk': 0,
                'Kritik': 0
            }
            
            for analysis in self.analyzed_connections:
                if 'risk_data' in analysis and analysis['risk_data']:
                    level = analysis['risk_data'].get('risk_level', 'Normal')
                    if level in risk_levels:
                        risk_levels[level] += 1
            
            return {
                'timestamp': datetime.now().isoformat(),
                'total_analyzed': len(self.analyzed_connections),
                'unique_processes': len(self.process_history),
                'unique_ips': len(self.ip_history),
                'average_risk_score': sum(all_risks) / len(all_risks) if all_risks else 0,
                'max_risk_score': max(all_risks) if all_risks else 0,
                'risk_distribution': risk_levels,
                'baseline_learning': self.baseline.is_learning,
                'learning_progress': self.baseline.get_learning_progress(),
                'beacon_count': len(self.beacon_detector.detect_beacons())
            }
        
        except Exception as e:
            logger.error(f"Özet rapor oluşturma hatası: {e}")
            return {}
    
    def get_threat_intel(self) -> Dict[str, Any]:
        """Tehdit istihbarı özeti"""
        return {
            'timestamp': datetime.now().isoformat(),
            'high_risk_connections': len(self.get_high_risk_events()),
            'beacon_detected': len(self.beacon_detector.detect_beacons()),
            'new_processes': sum(1 for a in self.analyzed_connections if a.get('is_new_outbound_process')),
            'baseline_deviations': sum(1 for a in self.analyzed_connections if a.get('is_baseline_deviation')),
            'top_risky_ips': self._get_top_risky_ips(5),
            'top_risky_processes': self._get_top_risky_processes(5)
        }
    
    def _get_top_risky_ips(self, limit: int = 5) -> List[Dict[str, Any]]:
        """En riskli IP'leri getir"""
        ip_risks = {}
        
        for ip, connections in self.ip_history.items():
            risks = [
                a.get('risk_data', {}).get('risk_score', 0)
                for a in self.analyzed_connections
                if a.get('connection', {}).get('remote_ip') == ip
            ]
            if risks:
                ip_risks[ip] = sum(risks) / len(risks)
        
        sorted_ips = sorted(ip_risks.items(), key=lambda x: x[1], reverse=True)
        return [{'ip': ip, 'avg_risk': risk} for ip, risk in sorted_ips[:limit]]
    
    def _get_top_risky_processes(self, limit: int = 5) -> List[Dict[str, Any]]:
        """En riskli process'leri getir"""
        process_risks = {}
        
        for process, connections in self.process_history.items():
            risks = [
                a.get('risk_data', {}).get('risk_score', 0)
                for a in self.analyzed_connections
                if a.get('connection', {}).get('process_name') == process
            ]
            if risks:
                process_risks[process] = sum(risks) / len(risks)
        
        sorted_processes = sorted(process_risks.items(), key=lambda x: x[1], reverse=True)
        return [{'process': p, 'avg_risk': risk} for p, risk in sorted_processes[:limit]]
    
    def reset_analysis(self):
        """Analiz verilerini sıfırla"""
        try:
            self.analyzed_connections = []
            self.process_history = defaultdict(list)
            self.ip_history = defaultdict(list)
            logger.info("Analiz veriler sıfırlandı")
        except Exception as e:
            logger.error(f"Sıfırlama hatası: {e}")
