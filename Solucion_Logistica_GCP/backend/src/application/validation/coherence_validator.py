# ==============================================================================
# ARCHIVO: coherence_validator.py — VALIDADOR DE COHERENCIA LÓGICA PORT-MAS v3.0
# CONTIENE: SISTEMA DE VALIDACIÓN Y VERIFICACIÓN DE CONSISTENCIA DE DATOS
# SIRVE PARA: PREVENIR ERRORES LÓGICOS ANTES DE QUE LOS AGENTES PROCESEN DATOS INCOHERENTES
# ==============================================================================
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import math


class ValidationLevel(Enum):
    """Niveles de severidad de validación"""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class ValidationResult:
    """Resultado de una validación específica"""
    field: str
    level: ValidationLevel
    message: str
    expected: Any = None
    actual: Any = None
    corrected_value: Any = None


@dataclass
class CoherenceReport:
    """Reporte completo de coherencia de datos"""
    is_valid: bool
    total_checks: int
    errors: int
    warnings: int
    results: List[ValidationResult]
    corrected_data: Dict[str, Any]
    
    def get_critical_errors(self) -> List[ValidationResult]:
        return [r for r in self.results if r.level == ValidationLevel.CRITICAL]
    
    def get_errors(self) -> List[ValidationResult]:
        return [r for r in self.results if r.level == ValidationLevel.ERROR]
    
    def get_warnings(self) -> List[ValidationResult]:
        return [r for r in self.results if r.level == ValidationLevel.WARNING]


class CoherenceValidator:
    """
    Validador de coherencia lógica para datos portuarios.
    Verifica que los datos sean lógicamente consistentes antes del procesamiento por agentes.
    """
    
    def __init__(self):
        self.validation_rules = {
            'port_occupancy': self._validate_port_occupancy,
            'vessel_counts': self._validate_vessel_counts,
            'dnd_calculations': self._validate_dnd_calculations,
            'risk_scores': self._validate_risk_scores,
            'speed_consistency': self._validate_speed_consistency,
            'temporal_consistency': self._validate_temporal_consistency,
        }
    
    def validate_port_data(self, port_data: Dict[str, Any]) -> CoherenceReport:
        """
        Valida la coherencia de datos de un puerto completo.
        
        Args:
            port_data: Diccionario con datos del puerto incluyendo:
                - total_vessels: int
                - holding_vessels: int
                - high_risk_vessels: int
                - occupancy_pct: float
                - dnd_total_daily: float
                - vessels_in_zone: List[Dict]
        
        Returns:
            CoherenceReport con resultados de validación y datos corregidos
        """
        results = []
        corrected_data = port_data.copy()
        
        # Ejecutar todas las reglas de validación
        for rule_name, rule_func in self.validation_rules.items():
            try:
                rule_results, corrections = rule_func(port_data)
                results.extend(rule_results)
                corrected_data.update(corrections)
            except Exception as e:
                results.append(ValidationResult(
                    field=rule_name,
                    level=ValidationLevel.CRITICAL,
                    message=f"Error ejecutando regla {rule_name}: {str(e)}"
                ))
        
        # Contar errores y warnings
        errors = len([r for r in results if r.level in [ValidationLevel.ERROR, ValidationLevel.CRITICAL]])
        warnings = len([r for r in results if r.level == ValidationLevel.WARNING])
        
        return CoherenceReport(
            is_valid=errors == 0,
            total_checks=len(results),
            errors=errors,
            warnings=warnings,
            results=results,
            corrected_data=corrected_data
        )
    
    def validate_vessel_data(self, vessel_data: Dict[str, Any]) -> CoherenceReport:
        """
        Valida la coherencia de datos de un barco individual.
        
        Args:
            vessel_data: Diccionario con datos del barco
        
        Returns:
            CoherenceReport con resultados de validación
        """
        results = []
        corrected_data = vessel_data.copy()
        
        # Validaciones específicas para barcos individuales
        vessel_results, vessel_corrections = self._validate_individual_vessel(vessel_data)
        results.extend(vessel_results)
        corrected_data.update(vessel_corrections)
        
        errors = len([r for r in results if r.level in [ValidationLevel.ERROR, ValidationLevel.CRITICAL]])
        warnings = len([r for r in results if r.level == ValidationLevel.WARNING])
        
        return CoherenceReport(
            is_valid=errors == 0,
            total_checks=len(results),
            errors=errors,
            warnings=warnings,
            results=results,
            corrected_data=corrected_data
        )
    
    def _validate_port_occupancy(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida que la ocupación portuaria sea lógicamente consistente con el número de barcos"""
        results = []
        corrections = {}
        
        total_vessels = data.get('total_vessels', 0)
        occupancy_pct = data.get('occupancy_pct', 0)
        vessels_in_zone = data.get('vessels_in_zone', [])
        
        # REGLA CRÍTICA: Si no hay barcos, ocupación debe ser 0%
        if total_vessels == 0 and occupancy_pct > 0:
            results.append(ValidationResult(
                field='occupancy_pct',
                level=ValidationLevel.CRITICAL,
                message=f"INCOHERENCIA CRÍTICA: Ocupación {occupancy_pct}% con 0 barcos es imposible",
                expected=0.0,
                actual=occupancy_pct,
                corrected_value=0.0
            ))
            corrections['occupancy_pct'] = 0.0
        
        # REGLA: Ocupación mínima realista basada en número de barcos
        if total_vessels > 0:
            # Ocupación mínima: cada barco ocupa al menos 0.5% del puerto
            min_occupancy = total_vessels * 0.5
            # Ocupación máxima realista: 95% (siempre debe quedar espacio de maniobra)
            max_occupancy = 95.0
            
            if occupancy_pct < min_occupancy:
                corrected_occupancy = min(min_occupancy, max_occupancy)
                results.append(ValidationResult(
                    field='occupancy_pct',
                    level=ValidationLevel.WARNING,
                    message=f"Ocupación {occupancy_pct}% muy baja para {total_vessels} barcos",
                    expected=f">= {min_occupancy}%",
                    actual=occupancy_pct,
                    corrected_value=corrected_occupancy
                ))
                corrections['occupancy_pct'] = corrected_occupancy
            
            if occupancy_pct > max_occupancy:
                results.append(ValidationResult(
                    field='occupancy_pct',
                    level=ValidationLevel.ERROR,
                    message=f"Ocupación {occupancy_pct}% excede límite físico del puerto",
                    expected=f"<= {max_occupancy}%",
                    actual=occupancy_pct,
                    corrected_value=max_occupancy
                ))
                corrections['occupancy_pct'] = max_occupancy
        
        # REGLA: Verificar consistencia con lista real de barcos
        if vessels_in_zone is not None:
            actual_vessel_count = len(vessels_in_zone)
            if actual_vessel_count != total_vessels:
                results.append(ValidationResult(
                    field='total_vessels',
                    level=ValidationLevel.ERROR,
                    message=f"Conteo inconsistente: total_vessels={total_vessels} pero vessels_in_zone tiene {actual_vessel_count} barcos",
                    expected=actual_vessel_count,
                    actual=total_vessels,
                    corrected_value=actual_vessel_count
                ))
                corrections['total_vessels'] = actual_vessel_count
        
        return results, corrections
    
    def _validate_vessel_counts(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida que los conteos de barcos sean matemáticamente consistentes"""
        results = []
        corrections = {}
        
        total_vessels = data.get('total_vessels', 0)
        holding_vessels = data.get('holding_vessels', 0)
        high_risk_vessels = data.get('high_risk_vessels', 0)
        vessels_in_zone = data.get('vessels_in_zone', [])
        
        # REGLA: holding_vessels no puede ser mayor que total_vessels
        if holding_vessels > total_vessels:
            results.append(ValidationResult(
                field='holding_vessels',
                level=ValidationLevel.CRITICAL,
                message=f"Barcos en holding ({holding_vessels}) no puede exceder total ({total_vessels})",
                expected=f"<= {total_vessels}",
                actual=holding_vessels,
                corrected_value=total_vessels
            ))
            corrections['holding_vessels'] = total_vessels
        
        # REGLA: high_risk_vessels no puede ser mayor que total_vessels
        if high_risk_vessels > total_vessels:
            results.append(ValidationResult(
                field='high_risk_vessels',
                level=ValidationLevel.CRITICAL,
                message=f"Barcos de alto riesgo ({high_risk_vessels}) no puede exceder total ({total_vessels})",
                expected=f"<= {total_vessels}",
                actual=high_risk_vessels,
                corrected_value=total_vessels
            ))
            corrections['high_risk_vessels'] = total_vessels
        
        # REGLA: Verificar conteos reales si tenemos la lista de barcos
        if vessels_in_zone is not None:
            actual_holding = sum(1 for v in vessels_in_zone if v.get('speed', 1) < 0.5)
            actual_high_risk = sum(1 for v in vessels_in_zone if v.get('status') == 'RED')
            
            if actual_holding != holding_vessels:
                results.append(ValidationResult(
                    field='holding_vessels',
                    level=ValidationLevel.ERROR,
                    message=f"Conteo de holding inconsistente: reportado {holding_vessels}, real {actual_holding}",
                    expected=actual_holding,
                    actual=holding_vessels,
                    corrected_value=actual_holding
                ))
                corrections['holding_vessels'] = actual_holding
            
            if actual_high_risk != high_risk_vessels:
                results.append(ValidationResult(
                    field='high_risk_vessels',
                    level=ValidationLevel.WARNING,
                    message=f"Conteo de alto riesgo inconsistente: reportado {high_risk_vessels}, real {actual_high_risk}",
                    expected=actual_high_risk,
                    actual=high_risk_vessels,
                    corrected_value=actual_high_risk
                ))
                corrections['high_risk_vessels'] = actual_high_risk
        
        return results, corrections
    
    def _validate_dnd_calculations(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida que los cálculos de DnD sean coherentes"""
        results = []
        corrections = {}
        
        total_vessels = data.get('total_vessels', 0)
        dnd_total_daily = data.get('dnd_total_daily', 0)
        vessels_in_zone = data.get('vessels_in_zone', [])
        
        # REGLA CRÍTICA: Si no hay barcos, DnD debe ser 0
        if total_vessels == 0 and dnd_total_daily > 0:
            results.append(ValidationResult(
                field='dnd_total_daily',
                level=ValidationLevel.CRITICAL,
                message=f"INCOHERENCIA CRÍTICA: DnD ${dnd_total_daily:,.2f}/día con 0 barcos es imposible",
                expected=0.0,
                actual=dnd_total_daily,
                corrected_value=0.0
            ))
            corrections['dnd_total_daily'] = 0.0
        
        # REGLA: DnD negativo es imposible
        if dnd_total_daily < 0:
            results.append(ValidationResult(
                field='dnd_total_daily',
                level=ValidationLevel.CRITICAL,
                message=f"DnD negativo (${dnd_total_daily:,.2f}) es imposible",
                expected=">= 0",
                actual=dnd_total_daily,
                corrected_value=0.0
            ))
            corrections['dnd_total_daily'] = 0.0
        
        # REGLA: Verificar cálculo real si tenemos lista de barcos
        if vessels_in_zone is not None and len(vessels_in_zone) > 0:
            calculated_dnd = sum(v.get('dnd_daily_potential', 0) for v in vessels_in_zone)
            tolerance = max(1.0, calculated_dnd * 0.05)  # 5% de tolerancia
            
            if abs(calculated_dnd - dnd_total_daily) > tolerance:
                results.append(ValidationResult(
                    field='dnd_total_daily',
                    level=ValidationLevel.ERROR,
                    message=f"DnD calculado inconsistente: reportado ${dnd_total_daily:,.2f}, calculado ${calculated_dnd:,.2f}",
                    expected=calculated_dnd,
                    actual=dnd_total_daily,
                    corrected_value=calculated_dnd
                ))
                corrections['dnd_total_daily'] = calculated_dnd
        
        return results, corrections
    
    def _validate_risk_scores(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida que los scores de riesgo estén en rangos válidos"""
        results = []
        corrections = {}
        
        risk_score = data.get('risk_score', 0)
        
        # REGLA: Risk score debe estar entre 0 y 1
        if not (0 <= risk_score <= 1):
            corrected_score = max(0, min(1, risk_score))
            results.append(ValidationResult(
                field='risk_score',
                level=ValidationLevel.ERROR,
                message=f"Risk score {risk_score} fuera del rango válido [0, 1]",
                expected="0 <= score <= 1",
                actual=risk_score,
                corrected_value=corrected_score
            ))
            corrections['risk_score'] = corrected_score
        
        return results, corrections
    
    def _validate_speed_consistency(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida consistencia de velocidades de barcos"""
        results = []
        corrections = {}
        
        vessels_in_zone = data.get('vessels_in_zone', [])
        
        for i, vessel in enumerate(vessels_in_zone):
            speed = vessel.get('speed', 0)
            status = vessel.get('status', 'GREEN')
            
            # REGLA: Velocidad negativa es imposible
            if speed < 0:
                results.append(ValidationResult(
                    field=f'vessel[{i}].speed',
                    level=ValidationLevel.ERROR,
                    message=f"Velocidad negativa ({speed} kn) en barco {vessel.get('name', 'Unknown')}",
                    expected=">= 0",
                    actual=speed,
                    corrected_value=0.0
                ))
            
            # REGLA: Consistencia entre velocidad y status
            if speed < 0.5 and status != 'RED':
                results.append(ValidationResult(
                    field=f'vessel[{i}].status',
                    level=ValidationLevel.WARNING,
                    message=f"Barco {vessel.get('name', 'Unknown')} con velocidad {speed} kn debería tener status RED (holding)",
                    expected="RED",
                    actual=status,
                    corrected_value="RED"
                ))
            
            # REGLA: Velocidad extremadamente alta (> 30 kn) es sospechosa para barcos comerciales
            if speed > 30:
                results.append(ValidationResult(
                    field=f'vessel[{i}].speed',
                    level=ValidationLevel.WARNING,
                    message=f"Velocidad muy alta ({speed} kn) en barco {vessel.get('name', 'Unknown')} - verificar datos AIS",
                    expected="< 30 kn para barcos comerciales",
                    actual=speed
                ))
        
        return results, corrections
    
    def _validate_temporal_consistency(self, data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida consistencia temporal de los datos"""
        results = []
        corrections = {}
        
        # Aquí se pueden agregar validaciones temporales como:
        # - Timestamps coherentes
        # - Secuencia lógica de eventos
        # - Datos no obsoletos
        
        return results, corrections
    
    def _validate_individual_vessel(self, vessel_data: Dict[str, Any]) -> Tuple[List[ValidationResult], Dict[str, Any]]:
        """Valida coherencia de datos de un barco individual"""
        results = []
        corrections = {}
        
        speed = vessel_data.get('speed', 0)
        dnd_daily = vessel_data.get('dnd_daily_potential', 0)
        risk_score = vessel_data.get('risk_score', 0)
        status = vessel_data.get('status', 'GREEN')
        
        # REGLA CRÍTICA: Velocidad negativa es imposible
        if speed < 0:
            results.append(ValidationResult(
                field='speed',
                level=ValidationLevel.CRITICAL,
                message=f"Velocidad negativa ({speed} kn) es físicamente imposible",
                expected=">= 0",
                actual=speed,
                corrected_value=0.0
            ))
            corrections['speed'] = 0.0
        
        # REGLA: DnD debe ser 0 si el barco está navegando normalmente (> 5 kn)
        if speed > 5 and dnd_daily > 100:
            results.append(ValidationResult(
                field='dnd_daily_potential',
                level=ValidationLevel.WARNING,
                message=f"DnD alto (${dnd_daily}/día) para barco navegando a {speed} kn - revisar cálculo",
                expected="< $100/día para barcos en tránsito",
                actual=dnd_daily
            ))
        
        # REGLA: Barcos parados (< 0.5 kn) deberían tener DnD significativo
        corrected_speed = corrections.get('speed', speed)
        if corrected_speed < 0.5 and dnd_daily < 50:
            corrected_dnd = max(200, dnd_daily)  # Mínimo realista para holding
            results.append(ValidationResult(
                field='dnd_daily_potential',
                level=ValidationLevel.WARNING,
                message=f"DnD muy bajo (${dnd_daily}/día) para barco en holding ({corrected_speed} kn)",
                expected=">= $200/día para holding pattern",
                actual=dnd_daily,
                corrected_value=corrected_dnd
            ))
            corrections['dnd_daily_potential'] = corrected_dnd
        
        return results, corrections


# Instancia global del validador
coherence_validator = CoherenceValidator()


def validate_before_agent_processing(data: Dict[str, Any], data_type: str = "port") -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Función helper para validar datos antes del procesamiento por agentes.
    
    Args:
        data: Datos a validar
        data_type: Tipo de datos ("port" o "vessel")
    
    Returns:
        Tuple de (es_válido, datos_corregidos, mensajes_de_error)
    """
    from .validation_logger import log_validation_applied, log_critical_error
    
    if data_type == "port":
        report = coherence_validator.validate_port_data(data)
        context = {"type": "port", "port_code": data.get("port_code", "unknown")}
    else:
        report = coherence_validator.validate_vessel_data(data)
        context = {"type": "vessel", "vessel_name": data.get("vessel_name", "unknown")}
    
    # Registrar el reporte de validación
    log_validation_applied(report, context)
    
    # Registrar errores críticos por separado
    for critical_error in report.get_critical_errors():
        log_critical_error(
            description=critical_error.message,
            data={critical_error.field: critical_error.actual},
            impact="Datos incoherentes podrían generar decisiones erróneas de agentes",
            context=context
        )
    
    error_messages = []
    for result in report.get_critical_errors() + report.get_errors():
        error_messages.append(f"[{result.level.value}] {result.field}: {result.message}")
    
    return report.is_valid, report.corrected_data, error_messages