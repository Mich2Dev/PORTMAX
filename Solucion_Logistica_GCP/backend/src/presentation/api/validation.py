# ==============================================================================
# ARCHIVO: validation.py — API ENDPOINT DE VALIDACIÓN Y COHERENCIA
# CONTIENE: ENDPOINTS PARA MONITOREAR LA CALIDAD DE DATOS Y COHERENCIA DEL SISTEMA
# SIRVE PARA: ADMINISTRADORES Y OPERADORES PARA VERIFICAR INTEGRIDAD DE DATOS
# ==============================================================================
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
from pathlib import Path
from presentation.api.auth import require_operator
from application.validation.coherence_validator import coherence_validator, CoherenceReport

router = APIRouter(prefix="/api", tags=["validation"])


class ValidationSummary(BaseModel):
    """Resumen de validaciones del sistema"""
    period: str
    total_validations: int
    total_corrections: int
    error_rate: float
    critical_errors: int
    warnings: int
    system_health: str  # EXCELLENT, GOOD, NEEDS_ATTENTION, CRITICAL
    last_updated: datetime


class ValidationDetail(BaseModel):
    """Detalle de una validación específica"""
    timestamp: datetime
    validation_type: str  # port, vessel
    subject_id: str
    subject_name: str
    status: str  # PASSED, WARNINGS, ERRORS, CRITICAL
    total_checks: int
    errors_found: int
    warnings_found: int
    corrections_applied: List[str]


class SystemCoherenceStatus(BaseModel):
    """Estado general de coherencia del sistema"""
    overall_health: str
    data_quality_score: float  # 0-1
    recent_validations: List[ValidationDetail]
    summary_24h: ValidationSummary
    summary_7d: ValidationSummary
    critical_issues: List[str]
    recommendations: List[str]


@router.get("/validation/status", response_model=SystemCoherenceStatus)
async def get_validation_status(_: str = Depends(require_operator)):
    """
    Obtiene el estado actual de coherencia y validación del sistema.
    Analiza logs de validación para generar métricas de calidad de datos.
    """
    try:
        # Leer logs de validación
        log_file = Path(__file__).parent.parent.parent.parent.parent / "logs" / "validation_coherence.log"
        
        if not log_file.exists():
            # Sistema nuevo sin logs aún
            return SystemCoherenceStatus(
                overall_health="EXCELLENT",
                data_quality_score=1.0,
                recent_validations=[],
                summary_24h=ValidationSummary(
                    period="24h",
                    total_validations=0,
                    total_corrections=0,
                    error_rate=0.0,
                    critical_errors=0,
                    warnings=0,
                    system_health="EXCELLENT",
                    last_updated=datetime.now()
                ),
                summary_7d=ValidationSummary(
                    period="7d",
                    total_validations=0,
                    total_corrections=0,
                    error_rate=0.0,
                    critical_errors=0,
                    warnings=0,
                    system_health="EXCELLENT",
                    last_updated=datetime.now()
                ),
                critical_issues=[],
                recommendations=["Sistema recién inicializado - sin datos de validación aún"]
            )
        
        # Analizar logs de las últimas 24 horas y 7 días
        now = datetime.now()
        cutoff_24h = now - timedelta(hours=24)
        cutoff_7d = now - timedelta(days=7)
        
        validations_24h = []
        validations_7d = []
        recent_validations = []
        critical_issues = []
        
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    # Parsear línea de log
                    parts = line.strip().split(' | ')
                    if len(parts) < 3:
                        continue
                    
                    timestamp_str = parts[0]
                    level = parts[1]
                    message = parts[2]
                    
                    # Parsear timestamp
                    log_time = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                    
                    # Filtrar por período
                    if log_time >= cutoff_24h:
                        validations_24h.append((log_time, level, message))
                    if log_time >= cutoff_7d:
                        validations_7d.append((log_time, level, message))
                    
                    # Recopilar validaciones recientes (últimas 10)
                    if len(recent_validations) < 10 and "VALIDATION_REPORT" in message:
                        recent_validations.append(_parse_validation_log(log_time, level, message))
                    
                    # Recopilar issues críticos
                    if level == "CRITICAL" and len(critical_issues) < 5:
                        critical_issues.append(message.split(" | ")[0])
                        
                except Exception:
                    continue  # Ignorar líneas malformadas
        
        # Calcular métricas
        summary_24h = _calculate_summary(validations_24h, "24h")
        summary_7d = _calculate_summary(validations_7d, "7d")
        
        # Determinar salud general del sistema
        overall_health = _determine_overall_health(summary_24h, summary_7d, critical_issues)
        
        # Calcular score de calidad de datos
        data_quality_score = _calculate_data_quality_score(summary_24h, summary_7d)
        
        # Generar recomendaciones
        recommendations = _generate_recommendations(summary_24h, summary_7d, critical_issues)
        
        return SystemCoherenceStatus(
            overall_health=overall_health,
            data_quality_score=data_quality_score,
            recent_validations=recent_validations[-10:],  # Últimas 10
            summary_24h=summary_24h,
            summary_7d=summary_7d,
            critical_issues=critical_issues,
            recommendations=recommendations
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analizando logs de validación: {str(e)}")


@router.post("/validation/test-port")
async def test_port_validation(port_data: Dict[str, Any], _: str = Depends(require_operator)):
    """
    Endpoint de prueba para validar datos de puerto sin ejecutar auditoría completa.
    Útil para testing y debugging del sistema de validación.
    """
    try:
        report = coherence_validator.validate_port_data(port_data)
        
        return {
            "is_valid": report.is_valid,
            "total_checks": report.total_checks,
            "errors": report.errors,
            "warnings": report.warnings,
            "results": [
                {
                    "field": r.field,
                    "level": r.level.value,
                    "message": r.message,
                    "expected": r.expected,
                    "actual": r.actual,
                    "corrected_value": r.corrected_value
                }
                for r in report.results
            ],
            "corrected_data": report.corrected_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en validación: {str(e)}")


@router.post("/validation/test-vessel")
async def test_vessel_validation(vessel_data: Dict[str, Any], _: str = Depends(require_operator)):
    """
    Endpoint de prueba para validar datos de barco sin ejecutar auditoría completa.
    """
    try:
        report = coherence_validator.validate_vessel_data(vessel_data)
        
        return {
            "is_valid": report.is_valid,
            "total_checks": report.total_checks,
            "errors": report.errors,
            "warnings": report.warnings,
            "results": [
                {
                    "field": r.field,
                    "level": r.level.value,
                    "message": r.message,
                    "expected": r.expected,
                    "actual": r.actual,
                    "corrected_value": r.corrected_value
                }
                for r in report.results
            ],
            "corrected_data": report.corrected_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en validación: {str(e)}")


def _parse_validation_log(timestamp: datetime, level: str, message: str) -> ValidationDetail:
    """Parsea una línea de log de validación para extraer detalles"""
    try:
        # Ejemplo: "VALIDATION_REPORT | Status: ERRORS_FOUND | Checks: 5 | Errors: 2 | Warnings: 1"
        parts = message.split(" | ")
        
        status = "PASSED"
        checks = 0
        errors = 0
        warnings = 0
        subject_id = "unknown"
        subject_name = "unknown"
        validation_type = "unknown"
        
        for part in parts:
            if "Status:" in part:
                status = part.split(": ")[1]
            elif "Checks:" in part:
                checks = int(part.split(": ")[1])
            elif "Errors:" in part:
                errors = int(part.split(": ")[1])
            elif "Warnings:" in part:
                warnings = int(part.split(": ")[1])
            elif "type:" in part:
                validation_type = part.split(": ")[1]
            elif "port_code:" in part or "vessel_name:" in part:
                subject_id = part.split(": ")[1]
                subject_name = subject_id
        
        return ValidationDetail(
            timestamp=timestamp,
            validation_type=validation_type,
            subject_id=subject_id,
            subject_name=subject_name,
            status=status,
            total_checks=checks,
            errors_found=errors,
            warnings_found=warnings,
            corrections_applied=[]
        )
    except Exception:
        return ValidationDetail(
            timestamp=timestamp,
            validation_type="unknown",
            subject_id="unknown",
            subject_name="unknown",
            status="UNKNOWN",
            total_checks=0,
            errors_found=0,
            warnings_found=0,
            corrections_applied=[]
        )


def _calculate_summary(validations: List, period: str) -> ValidationSummary:
    """Calcula resumen de validaciones para un período"""
    total_validations = len([v for v in validations if "VALIDATION_REPORT" in v[2]])
    total_corrections = len([v for v in validations if "DATA_CORRECTION" in v[2]])
    critical_errors = len([v for v in validations if v[1] == "CRITICAL"])
    warnings = len([v for v in validations if v[1] == "WARNING"])
    
    error_rate = critical_errors / max(total_validations, 1)
    
    if error_rate == 0:
        system_health = "EXCELLENT"
    elif error_rate < 0.01:
        system_health = "GOOD"
    elif error_rate < 0.05:
        system_health = "NEEDS_ATTENTION"
    else:
        system_health = "CRITICAL"
    
    return ValidationSummary(
        period=period,
        total_validations=total_validations,
        total_corrections=total_corrections,
        error_rate=error_rate,
        critical_errors=critical_errors,
        warnings=warnings,
        system_health=system_health,
        last_updated=datetime.now()
    )


def _determine_overall_health(summary_24h: ValidationSummary, summary_7d: ValidationSummary, 
                            critical_issues: List[str]) -> str:
    """Determina la salud general del sistema"""
    if len(critical_issues) > 0:
        return "CRITICAL"
    elif summary_24h.system_health == "CRITICAL" or summary_7d.system_health == "CRITICAL":
        return "CRITICAL"
    elif summary_24h.system_health == "NEEDS_ATTENTION":
        return "NEEDS_ATTENTION"
    elif summary_24h.system_health == "GOOD" and summary_7d.system_health in ["GOOD", "EXCELLENT"]:
        return "GOOD"
    else:
        return "EXCELLENT"


def _calculate_data_quality_score(summary_24h: ValidationSummary, summary_7d: ValidationSummary) -> float:
    """Calcula score de calidad de datos (0-1)"""
    # Combinar métricas de 24h y 7d con más peso en 24h
    score_24h = 1.0 - summary_24h.error_rate
    score_7d = 1.0 - summary_7d.error_rate
    
    # Peso: 70% últimas 24h, 30% últimos 7 días
    combined_score = (score_24h * 0.7) + (score_7d * 0.3)
    
    return max(0.0, min(1.0, combined_score))


def _generate_recommendations(summary_24h: ValidationSummary, summary_7d: ValidationSummary, 
                            critical_issues: List[str]) -> List[str]:
    """Genera recomendaciones basadas en el estado del sistema"""
    recommendations = []
    
    if len(critical_issues) > 0:
        recommendations.append("⚠ CRÍTICO: Resolver issues críticos inmediatamente")
    
    if summary_24h.error_rate > 0.05:
        recommendations.append("📊 Alta tasa de errores en 24h - revisar fuentes de datos")
    
    if summary_24h.total_corrections > summary_24h.total_validations * 0.3:
        recommendations.append("🔧 Muchas correcciones automáticas - verificar calidad de datos de entrada")
    
    if summary_7d.error_rate > summary_24h.error_rate * 2:
        recommendations.append("📈 Mejora en calidad de datos detectada - mantener tendencia")
    
    if summary_24h.total_validations == 0:
        recommendations.append("📋 Sin validaciones recientes - verificar que el sistema esté procesando datos")
    
    if not recommendations:
        recommendations.append("✅ Sistema operando con excelente calidad de datos")
    
    return recommendations