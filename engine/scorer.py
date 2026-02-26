"""
Scorer Modülü - Risk Skorlama Motoru
Ağırlıklı model ile risk puanı hesaplar
"""

import logging
from typing import Dict, Any, List
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class RiskScorer:
    """Risk skorlama motoru"""
    
    # Risk düzeyleri ve eşikler
    RISK_LEVELS = {
        'Normal': (0, 30),
        'Şüpheli': (30, 60),
        'Yüksek Risk': (60, 100),
        'Kritik': (100, float('inf'))
    }
    
    # Risk puanları (varsayılan)
    DEFAULT_SCORES = {
        'unknown_ip': 10,
        'nonstandard_port': 15,
        'baseline_deviation': 25,
        'beacon_behavior': 30,
        'new_outbound_process': 20,
        'reputation_risk': 40
    }
    
    # Standart portlar
    STANDARD_PORTS = {
        80, 443, 22, 21, 25, 53, 110, 143, 465, 587,
        993, 995, 3306, 5432, 6379, 8080, 8443, 27017
    }
    
    # Güvenilir IP'ler (DNS, NTP, vb.)
    TRUSTED_IPS = {
        '1.1.1.1',      # Cloudflare DNS
        '8.8.8.8',      # Google DNS
        '8.8.4.4',      # Google DNS
        '208.67.222.222',  # OpenDNS
        '208.67.220.220',  # OpenDNS
        '9.9.9.9',      # Quad9 DNS
    }
    
    def __init__(self, config: Dict[str, Any] = None):
        if config:
            self.scores = config.get('risk_scoring', self.DEFAULT_SCORES)
            self.thresholds = config.get('thresholds', {})
            self.standard_ports = set(config.get('common_ports', self.STANDARD_PORTS))
            self.trusted_ips = set(config.get('common_ips', self.TRUSTED_IPS))
        else:
            self.scores = self.DEFAULT_SCORES
            self.thresholds = {}
            self.standard_ports = self.STANDARD_PORTS.copy()
            self.trusted_ips = self.TRUSTED_IPS.copy()
    
    def calculate_risk_score(self, connection_data: Dict[str, Any], 
                            analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Bağlantı için risk puanını hesapla"""
        risk_score = 0
        risk_factors = []
        
        try:
            remote_ip = connection_data.get('remote_ip')
            remote_port = connection_data.get('remote_port')
            
            # 1. Bilinmeyen IP kontrolü
            if not self._is_trusted_ip(remote_ip):
                risk_score += self.scores['unknown_ip']
                risk_factors.append({
                    'factor': 'Bilinmeyen IP',
                    'value': remote_ip,
                    'score': self.scores['unknown_ip']
                })
            
            # 2. Standart dışı port kontrolü
            if not self._is_standard_port(remote_port):
                risk_score += self.scores['nonstandard_port']
                risk_factors.append({
                    'factor': 'Standart dışı port',
                    'value': remote_port,
                    'score': self.scores['nonstandard_port']
                })
            
            # 3. Baseline sapması kontrolü
            if analysis_data.get('is_baseline_deviation'):
                risk_score += self.scores['baseline_deviation']
                risk_factors.append({
                    'factor': 'Baseline sapması',
                    'value': analysis_data.get('baseline_deviations', []),
                    'score': self.scores['baseline_deviation']
                })
            
            # 4. Beacon davranışı kontrolü
            if analysis_data.get('is_beacon'):
                risk_score += self.scores['beacon_behavior']
                risk_factors.append({
                    'factor': 'Beacon davranışı',
                    'value': f"Güven: {analysis_data.get('beacon_confidence', 0):.0f}%",
                    'score': self.scores['beacon_behavior']
                })
            
            # 5. Yeni process kontrolü
            if analysis_data.get('is_new_outbound_process'):
                risk_score += self.scores['new_outbound_process']
                risk_factors.append({
                    'factor': 'Yeni outbound process',
                    'value': connection_data.get('process_name'),
                    'score': self.scores['new_outbound_process']
                })
            
            # 6. Reputation riski (opsiyonel)
            if analysis_data.get('reputation_risk'):
                risk_score += self.scores['reputation_risk']
                risk_factors.append({
                    'factor': 'Kötü itibarı IP',
                    'value': remote_ip,
                    'score': self.scores['reputation_risk']
                })
            
            # Risk düzeyini belirle
            risk_level = self._get_risk_level(risk_score)
            
            return {
                'timestamp': datetime.now().isoformat(),
                'risk_score': risk_score,
                'risk_level': risk_level,
                'risk_factors': risk_factors,
                'factor_count': len(risk_factors),
                'connection': {
                    'process': connection_data.get('process_name'),
                    'remote_ip': remote_ip,
                    'remote_port': remote_port
                }
            }
        
        except Exception as e:
            logger.error(f"Risk skoru hesaplama hatası: {e}")
            return {
                'risk_score': 0,
                'risk_level': 'Normal',
                'risk_factors': [],
                'error': str(e)
            }
    
    def _is_trusted_ip(self, ip: str) -> bool:
        """IP adresi güvenilir mi?"""
        if not ip:
            return False
        
        # Loopback ve private range'ler
        if ip.startswith(('127.', '192.168.', '10.', '172.')):
            return True
        
        # Güvenilir IP'ler listesi
        if ip in self.trusted_ips:
            return True
        
        return False
    
    def _is_standard_port(self, port: int) -> bool:
        """Port standart mı?"""
        if not port:
            return False
        
        return port in self.standard_ports
    
    def _get_risk_level(self, score: float) -> str:
        """Risk puanından risk düzeyini belirle"""
        for level, (min_val, max_val) in self.RISK_LEVELS.items():
            if min_val <= score < max_val:
                return level
        
        return 'Kritik'
    
    def get_risk_summary(self, risk_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Risk özeti"""
        if not risk_results:
            return {
                'total_analyzed': 0,
                'by_level': {
                    'Normal': 0,
                    'Şüpheli': 0,
                    'Yüksek Risk': 0,
                    'Kritik': 0
                },
                'average_score': 0,
                'highest_risk': None
            }
        
        by_level = {level: 0 for level in self.RISK_LEVELS.keys()}
        
        for result in risk_results:
            level = result.get('risk_level', 'Normal')
            if level in by_level:
                by_level[level] += 1
        
        scores = [r.get('risk_score', 0) for r in risk_results]
        
        return {
            'total_analyzed': len(risk_results),
            'by_level': by_level,
            'average_score': sum(scores) / len(scores) if scores else 0,
            'highest_risk': max(risk_results, key=lambda x: x.get('risk_score', 0), default=None)
        }
    
    def format_risk_for_display(self, risk_data: Dict[str, Any]) -> str:
        """Risk verilerini görüntüleme için biçimle"""
        try:
            output = []
            output.append(f"Risk Puanı: {risk_data['risk_score']:.0f}")
            output.append(f"Risk Düzeyi: {risk_data['risk_level']}")
            output.append(f"Faktör Sayısı: {risk_data['factor_count']}")
            
            if risk_data['risk_factors']:
                output.append("\nRisk Faktörleri:")
                for factor in risk_data['risk_factors']:
                    output.append(f"  • {factor['factor']}: +{factor['score']} (Değer: {factor['value']})")
            
            return '\n'.join(output)
        
        except Exception as e:
            logger.error(f"Risk biçimleme hatası: {e}")
            return str(risk_data)
    
    def add_custom_score(self, factor_name: str, score: int):
        """Özel risk faktörü ekle"""
        try:
            self.scores[factor_name] = score
            logger.info(f"Özel risk faktörü eklendi: {factor_name} = +{score}")
        except Exception as e:
            logger.error(f"Özel faktör ekleme hatası: {e}")
    
    def add_trusted_ip(self, ip: str):
        """Güvenilir IP ekle"""
        try:
            self.trusted_ips.add(ip)
            logger.info(f"Güvenilir IP eklendi: {ip}")
        except Exception as e:
            logger.error(f"IP ekleme hatası: {e}")
    
    def add_standard_port(self, port: int):
        """Standart port ekle"""
        try:
            self.standard_ports.add(port)
            logger.info(f"Standart port eklendi: {port}")
        except Exception as e:
            logger.error(f"Port ekleme hatası: {e}")
