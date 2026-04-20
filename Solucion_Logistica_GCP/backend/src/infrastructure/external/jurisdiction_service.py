# ==============================================================================
# ARCHIVO: jurisdiction_service.py — SERVICIO DE JURISDICCIÓN PORTUARIA
# CONTIENE: DETECCIÓN Y APLICACIÓN DE MARCOS REGULATORIOS POR PUERTO
# SIRVE PARA: GARANTIZAR COHERENCIA REGULATORIA EN TODO EL PIPELINE
# ==============================================================================
"""
Servicio de Jurisdicción Portuaria
Detecta la jurisdicción de un puerto y aplica el marco regulatorio correcto
"""
from enum import Enum
from typing import Dict, Any, Optional
from dataclasses import dataclass

class JurisdictionType(Enum):
    """Tipos de jurisdicción portuaria"""
    COLOMBIA = "COLOMBIA"
    USA = "USA"
    INTERNATIONAL = "INTERNATIONAL"

@dataclass
class RegulatoryFramework:
    """Marco regulatorio de una jurisdicción"""
    jurisdiction: JurisdictionType
    country: str
    authority: str
    regulations: list
    max_occupancy_threshold: float
    dwell_time_limits: Dict[str, int]  # cargo_type -> max_hours
    compliance_alert_threshold: float
    
class JurisdictionService:
    """Servicio centralizado de jurisdicción portuaria"""
    
    # Mapeo de puertos a jurisdicción
    PORT_JURISDICTION_MAP = {
        # Puertos colombianos
        "SPRBAQ": JurisdictionType.COLOMBIA,
        "SPRC": JurisdictionType.COLOMBIA,
        "SPRBUN": JurisdictionType.COLOMBIA,
        "SPSM": JurisdictionType.COLOMBIA,
        "TCBUEN": JurisdictionType.COLOMBIA,
        "BAQ": JurisdictionType.COLOMBIA,
        "CTG": JurisdictionType.COLOMBIA,
        "BUN": JurisdictionType.COLOMBIA,
        "SMR": JurisdictionType.COLOMBIA,
        
        # Puertos estadounidenses
        "MIA": JurisdictionType.USA,
        "NYC": JurisdictionType.USA,
        "LAX": JurisdictionType.USA,
        "SFO": JurisdictionType.USA,
        "HOU": JurisdictionType.USA,
        "SAV": JurisdictionType.USA,
        "CHS": JurisdictionType.USA,
        "NOR": JurisdictionType.USA,
        "LGB": JurisdictionType.USA,
        "OAK": JurisdictionType.USA,
    }
    
    # Marcos regulatorios por jurisdicción
    REGULATORY_FRAMEWORKS = {
        JurisdictionType.COLOMBIA: RegulatoryFramework(
            jurisdiction=JurisdictionType.COLOMBIA,
            country="Colombia",
            authority="Ministerio de Transporte / COPAL / Supertransporte",
            regulations=[
                "Decreto 659/2024 — Tiempos máximos de permanencia",
                "UNCTAD Artículo 7.2 — Trazabilidad y no discriminación",
                "COPAL — Estándares Autoridad Portuaria Colombiana",
                "Resolución 1059/2026 — Ocupación máxima de terminales"
            ],
            max_occupancy_threshold=0.70,  # 70%
            dwell_time_limits={
                "general": 120,
                "perishable": 48,
                "hazardous": 72,
                "flowers": 24
            },
            compliance_alert_threshold=0.70
        ),
        JurisdictionType.USA: RegulatoryFramework(
            jurisdiction=JurisdictionType.USA,
            country="United States",
            authority="U.S. Coast Guard / Federal Maritime Commission",
            regulations=[
                "MTSA 2002 — Maritime Transportation Security Act",
                "46 CFR — Code of Federal Regulations (U.S. Coast Guard)",
                "FMC — Federal Maritime Commission regulations",
                "Port Authority local regulations"
            ],
            max_occupancy_threshold=0.85,  # 85% para USA
            dwell_time_limits={
                "general": 168,  # 7 días
                "perishable": 72,
                "hazardous": 96,
                "containers": 120
            },
            compliance_alert_threshold=0.85  # 85% para USA
        ),
        JurisdictionType.INTERNATIONAL: RegulatoryFramework(
            jurisdiction=JurisdictionType.INTERNATIONAL,
            country="International Waters",
            authority="IMO / UNCTAD / Port Authority",
            regulations=[
                "UNCTAD — United Nations Conference on Trade and Development",
                "IMO — International Maritime Organization",
                "Port Authority local regulations"
            ],
            max_occupancy_threshold=0.80,
            dwell_time_limits={
                "general": 144,
                "perishable": 72,
                "hazardous": 96,
                "containers": 120
            },
            compliance_alert_threshold=0.80
        )
    }
    
    @classmethod
    def get_jurisdiction(cls, port_code: str) -> JurisdictionType:
        """Obtiene la jurisdicción de un puerto"""
        return cls.PORT_JURISDICTION_MAP.get(port_code, JurisdictionType.INTERNATIONAL)
    
    @classmethod
    def get_framework(cls, port_code: str) -> RegulatoryFramework:
        """Obtiene el marco regulatorio de un puerto"""
        jurisdiction = cls.get_jurisdiction(port_code)
        return cls.REGULATORY_FRAMEWORKS[jurisdiction]
    
    @classmethod
    def get_max_occupancy_threshold(cls, port_code: str) -> float:
        """Obtiene el umbral máximo de ocupación para un puerto"""
        framework = cls.get_framework(port_code)
        return framework.max_occupancy_threshold
    
    @classmethod
    def get_max_dwell_hours(cls, port_code: str, cargo_type: str) -> int:
        """Obtiene el tiempo máximo de permanencia para un tipo de carga"""
        framework = cls.get_framework(port_code)
        return framework.dwell_time_limits.get(cargo_type, framework.dwell_time_limits["general"])
    
    @classmethod
    def get_compliance_alert_threshold(cls, port_code: str) -> float:
        """Obtiene el umbral de alerta de cumplimiento"""
        framework = cls.get_framework(port_code)
        return framework.compliance_alert_threshold
    
    @classmethod
    def is_occupancy_critical(cls, port_code: str, occupancy: float) -> bool:
        """Verifica si la ocupación es crítica según la jurisdicción"""
        threshold = cls.get_compliance_alert_threshold(port_code)
        return occupancy >= threshold
    
    @classmethod
    def get_regulatory_summary(cls, port_code: str) -> Dict[str, Any]:
        """Obtiene un resumen del marco regulatorio"""
        framework = cls.get_framework(port_code)
        return {
            "jurisdiction": framework.jurisdiction.value,
            "country": framework.country,
            "authority": framework.authority,
            "regulations": framework.regulations,
            "max_occupancy_threshold": framework.max_occupancy_threshold,
            "dwell_time_limits": framework.dwell_time_limits,
            "compliance_alert_threshold": framework.compliance_alert_threshold
        }

# Instancia global
jurisdiction_service = JurisdictionService()
