# ==============================================================================
# ARCHIVO: version.py — ENDPOINT DE INFORMACIÓN DE VERSIÓN PORT-MAS v4.0
# CONTIENE: INFORMACIÓN DETALLADA DE LA VERSIÓN Y CAMBIOS IMPLEMENTADOS
# SIRVE PARA: DOCUMENTAR LA EVOLUCIÓN DEL SISTEMA Y NUEVAS CARACTERÍSTICAS
# ==============================================================================
"""
API de Información de Versión PORT-MAS v4.0
"""
from fastapi import APIRouter
from application.arhia_config_service import arhia_config_service

router = APIRouter(prefix="/api/version", tags=["version"])

@router.get("/info")
async def get_version_info():
    """Información detallada de PORT-MAS v4.0."""
    return {
        "version": "4.0.0",
        "codename": "ARHIA Governed Edition",
        "release_date": "2026-04-14",
        "major_changes": [
            "Motor de políticas ARHIA con 9 políticas OPA/Rego",
            "Normativas reales: Decreto 659/2024, UNCTAD 7.2, COPAL",
            "Jurisdicciones verificables: SPRBAQ, SPRC, SPRBUN, SPSM, TCBUEN",
            "Autonomía adaptativa por jurisdicción y fase",
            "Gobernanza completa de agentes por políticas"
        ],
        "breaking_changes": [
            "Códigos de puerto cambiados de genéricos (BAQ, CTG) a reales (SPRBAQ, SPRC)",
            "Resolución 1059/2026 (ficticia) reemplazada por Decreto 659/2024 (real)",
            "Lógica hardcodeada reemplazada por motor de políticas ARHIA"
        ],
        "arhia_integration": arhia_config_service.get_arhia_summary(),
        "regulatory_compliance": {
            "decreto_659_2024": {
                "description": "Tiempos máximos de permanencia por tipo de carga",
                "authority": "Ministerio de Transporte Colombia",
                "max_dwell_hours": {
                    "general": 120,
                    "perishable": 48,
                    "hazardous": 72,
                    "flowers": 24
                }
            },
            "unctad_article_7_2": {
                "description": "Trazabilidad y no discriminación en asignación portuaria",
                "requirements": ["trace_id", "case_id", "allocation_rationale", "cnp_protocol_evidence"]
            },
            "copal_standards": {
                "description": "Estándares Autoridad Portuaria Colombiana",
                "requirements": ["vessel_imo", "dnd_assessment", "atk_evidence_trail"]
            }
        },
        "policies": {
            "total": 9,
            "base_policies": ["POL-1", "POL-2", "POL-3", "POL-4", "POL-5"],
            "maritime_policies": ["POL-M1", "POL-M2", "POL-M3", "POL-M4"],
            "engine": "OPA/Rego"
        }
    }

@router.get("/changelog")
async def get_changelog():
    """Changelog detallado de PORT-MAS v4.0."""
    return {
        "v4.0.0": {
            "release_date": "2026-04-14",
            "type": "major",
            "summary": "ARHIA Governed Edition - Integración completa con políticas ARHIA y normativas reales",
            "added": [
                "Motor de políticas ARHIA con 9 políticas OPA/Rego",
                "Servicio de configuración ARHIA centralizado",
                "Adaptador de normativas reales",
                "Validación UNCTAD Artículo 7.2",
                "Validación estándares COPAL",
                "Autonomía adaptativa por jurisdicción",
                "Códigos portuarios verificables"
            ],
            "changed": [
                "Agente CFO ahora gobernado por políticas ARHIA",
                "Agente BAN usa Decreto 659/2024 en lugar de Resolución ficticia",
                "Generador de PDFs usa normativas reales",
                "Configuración actualizada con jurisdicciones reales"
            ],
            "removed": [
                "Referencias a Resolución 1059/2026 (ficticia)",
                "Códigos de puerto genéricos (BAQ, CTG, SMR, BUN)",
                "Lógica hardcodeada en agentes"
            ],
            "fixed": [
                "Coherencia normativa con regulaciones verificables",
                "Mapeo correcto de jurisdicciones portuarias",
                "Integración completa con marco ARHIA"
            ]
        },
        "v3.0.0": {
            "release_date": "2026-03-15",
            "type": "major", 
            "summary": "Sistema inicial con 6 agentes y lógica hardcodeada",
            "note": "Versión con normativas ficticias - reemplazada por v4.0"
        }
    }

@router.get("/migration-guide")
async def get_migration_guide():
    """Guía de migración de v3.0 a v4.0."""
    return {
        "migration_required": True,
        "difficulty": "medium",
        "estimated_time": "2-4 hours",
        "steps": [
            {
                "step": 1,
                "title": "Actualizar códigos de puerto",
                "description": "Cambiar códigos genéricos por códigos reales",
                "changes": {
                    "BAQ": "SPRBAQ",
                    "CTG": "SPRC", 
                    "SMR": "SPSM",
                    "BUN": "SPRBUN"
                }
            },
            {
                "step": 2,
                "title": "Actualizar referencias normativas",
                "description": "Reemplazar Resolución 1059/2026 por Decreto 659/2024",
                "impact": "Documentación, PDFs, mensajes de sistema"
            },
            {
                "step": 3,
                "title": "Configurar políticas ARHIA",
                "description": "Habilitar motor de políticas en config.json",
                "config": {
                    "ARHIA_POLICIES": {
                        "enabled": True,
                        "policy_engine": "opa_rego"
                    }
                }
            },
            {
                "step": 4,
                "title": "Validar funcionamiento",
                "description": "Probar pipeline completo con nuevas políticas",
                "endpoints": ["/api/audit-vessel", "/api/audit-port", "/api/version/info"]
            }
        ],
        "breaking_changes_impact": {
            "high": ["Códigos de puerto en APIs", "Referencias normativas en PDFs"],
            "medium": ["Configuración de autonomía", "Mensajes de auditoría"],
            "low": ["Interfaz de usuario", "Logs del sistema"]
        },
        "rollback_possible": False,
        "rollback_reason": "Cambios arquitectónicos fundamentales en motor de políticas"
    }