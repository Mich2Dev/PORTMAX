# ==============================================================================
# ARCHIVO: arhia_config_service.py — SERVICIO DE CONFIGURACIÓN ARHIA
# CONTIENE: GESTIÓN CENTRALIZADA DE CONFIGURACIÓN ARHIA Y POLÍTICAS
# SIRVE PARA: INTEGRAR CONFIGURACIÓN ARHIA CON PORT-MAS v3.0
# ==============================================================================
"""
Servicio de Configuración ARHIA
Gestiona la configuración centralizada de políticas y jurisdicciones ARHIA.
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional

CONFIG_PATH = Path(__file__).parent.parent.parent.parent / "config.json"

class ARHIAConfigService:
    """Servicio centralizado de configuración ARHIA."""
    
    def __init__(self):
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Carga la configuración desde config.json."""
        try:
            with open(CONFIG_PATH) as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return {}
    
    def get_port_jurisdiction(self, port_node: str) -> str:
        """Obtiene la jurisdicción del puerto usando códigos reales."""
        mapping = self._config.get("PORT_CONFIG", {}).get("jurisdiction_mapping", {})
        return mapping.get(port_node, "")
    
    def get_max_autonomy_level(self, port_node: str) -> int:
        """Obtiene el nivel máximo de autonomía para la jurisdicción."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        jurisdiction_autonomy = arhia_config.get("jurisdiction_autonomy", {})
        port_config = jurisdiction_autonomy.get(port_node, {})
        return port_config.get("max_autonomy", 2)
    
    def get_port_phase(self, port_node: str) -> str:
        """Obtiene la fase del puerto (pilot/production)."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        jurisdiction_autonomy = arhia_config.get("jurisdiction_autonomy", {})
        port_config = jurisdiction_autonomy.get(port_node, {})
        return port_config.get("phase", "pilot")
    
    def is_arhia_policies_enabled(self) -> bool:
        """Verifica si las políticas ARHIA están habilitadas."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        return arhia_config.get("enabled", False)
    
    def get_policy_engine_type(self) -> str:
        """Obtiene el tipo de motor de políticas."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        return arhia_config.get("policy_engine", "opa_rego")
    
    def get_default_port(self) -> str:
        """Obtiene el puerto por defecto."""
        port_config = self._config.get("PORT_CONFIG", {})
        return port_config.get("default_port", "SPRBAQ")
    
    def get_all_ports(self) -> Dict[str, str]:
        """Obtiene todos los puertos y sus jurisdicciones."""
        mapping = self._config.get("PORT_CONFIG", {}).get("jurisdiction_mapping", {})
        return mapping
    
    def validate_port_node(self, port_node: str) -> bool:
        """Valida si el código de puerto es válido."""
        mapping = self._config.get("PORT_CONFIG", {}).get("jurisdiction_mapping", {})
        return port_node in mapping
    
    def get_arhia_summary(self) -> Dict[str, Any]:
        """Obtiene un resumen de la configuración ARHIA."""
        return {
            "policies_enabled": self.is_arhia_policies_enabled(),
            "policy_engine": self.get_policy_engine_type(),
            "default_port": self.get_default_port(),
            "total_ports": len(self.get_all_ports()),
            "ports_by_phase": self._get_ports_by_phase(),
            "autonomy_levels": self._get_autonomy_distribution()
        }
    
    def _get_ports_by_phase(self) -> Dict[str, int]:
        """Obtiene distribución de puertos por fase."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        jurisdiction_autonomy = arhia_config.get("jurisdiction_autonomy", {})
        
        phases = {"pilot": 0, "production": 0}
        for port_config in jurisdiction_autonomy.values():
            phase = port_config.get("phase", "pilot")
            if phase in phases:
                phases[phase] += 1
        
        return phases
    
    def _get_autonomy_distribution(self) -> Dict[str, int]:
        """Obtiene distribución de niveles de autonomía."""
        arhia_config = self._config.get("ARHIA_POLICIES", {})
        jurisdiction_autonomy = arhia_config.get("jurisdiction_autonomy", {})
        
        levels = {"L1": 0, "L2": 0, "L3": 0, "L4": 0}
        for port_config in jurisdiction_autonomy.values():
            max_autonomy = port_config.get("max_autonomy", 2)
            level_key = f"L{max_autonomy}"
            if level_key in levels:
                levels[level_key] += 1
        
        return levels


# Instancia global
arhia_config_service = ARHIAConfigService()


def get_port_jurisdiction(port_node: str) -> str:
    """Función de conveniencia para obtener jurisdicción."""
    return arhia_config_service.get_port_jurisdiction(port_node)


def get_max_autonomy_level(port_node: str) -> int:
    """Función de conveniencia para obtener nivel máximo de autonomía."""
    return arhia_config_service.get_max_autonomy_level(port_node)


def is_arhia_enabled() -> bool:
    """Función de conveniencia para verificar si ARHIA está habilitado."""
    return arhia_config_service.is_arhia_policies_enabled()