# ==============================================================================
# ARCHIVO: validation_logger.py — LOGGER DE VALIDACIONES Y CORRECCIONES
# CONTIENE: SISTEMA DE LOGGING PARA ERRORES DE COHERENCIA Y CORRECCIONES AUTOMÁTICAS
# SIRVE PARA: AUDITAR Y MONITOREAR LA CALIDAD DE DATOS EN EL SISTEMA
# ==============================================================================
import logging
import json
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from .coherence_validator import CoherenceReport, ValidationLevel

# Configurar logger específico para validaciones
validation_logger = logging.getLogger('port_mas.validation')
validation_logger.setLevel(logging.INFO)

# Crear handler para archivo de log si no existe
log_dir = Path(__file__).parent.parent.parent.parent.parent / "logs"
log_dir.mkdir(exist_ok=True)
log_file = log_dir / "validation_coherence.log"

if not validation_logger.handlers:
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    validation_logger.addHandler(file_handler)


class ValidationLogger:
    """Logger especializado para validaciones de coherencia"""
    
    @staticmethod
    def log_validation_report(report: CoherenceReport, context: Dict[str, Any] = None):
        """
        Registra un reporte completo de validación
        
        Args:
            report: Reporte de coherencia generado por el validador
            context: Contexto adicional (puerto, barco, etc.)
        """
        context = context or {}
        
        # Determinar nivel de log según severidad
        if report.get_critical_errors():
            log_level = logging.CRITICAL
            status = "CRITICAL_ERRORS"
        elif report.get_errors():
            log_level = logging.ERROR
            status = "ERRORS_FOUND"
        elif report.get_warnings():
            log_level = logging.WARNING
            status = "WARNINGS_FOUND"
        else:
            log_level = logging.INFO
            status = "VALIDATION_PASSED"
        
        # Construir mensaje principal
        message_parts = [
            f"VALIDATION_REPORT | Status: {status}",
            f"Checks: {report.total_checks}",
            f"Errors: {report.errors}",
            f"Warnings: {report.warnings}",
        ]
        
        if context:
            context_str = " | ".join([f"{k}: {v}" for k, v in context.items()])
            message_parts.insert(1, context_str)
        
        main_message = " | ".join(message_parts)
        validation_logger.log(log_level, main_message)
        
        # Registrar detalles de cada error/warning
        for result in report.results:
            if result.level in [ValidationLevel.CRITICAL, ValidationLevel.ERROR, ValidationLevel.WARNING]:
                detail_message = (
                    f"VALIDATION_DETAIL | Level: {result.level.value} | "
                    f"Field: {result.field} | Message: {result.message}"
                )
                if result.expected is not None:
                    detail_message += f" | Expected: {result.expected}"
                if result.actual is not None:
                    detail_message += f" | Actual: {result.actual}"
                if result.corrected_value is not None:
                    detail_message += f" | Corrected: {result.corrected_value}"
                
                validation_logger.log(
                    logging.ERROR if result.level in [ValidationLevel.CRITICAL, ValidationLevel.ERROR] else logging.WARNING,
                    detail_message
                )
    
    @staticmethod
    def log_data_correction(field: str, original_value: Any, corrected_value: Any, 
                          reason: str, context: Dict[str, Any] = None):
        """
        Registra una corrección específica de datos
        
        Args:
            field: Campo que fue corregido
            original_value: Valor original incorrecto
            corrected_value: Valor corregido
            reason: Razón de la corrección
            context: Contexto adicional
        """
        context = context or {}
        
        message_parts = [
            f"DATA_CORRECTION | Field: {field}",
            f"Original: {original_value}",
            f"Corrected: {corrected_value}",
            f"Reason: {reason}"
        ]
        
        if context:
            context_str = " | ".join([f"{k}: {v}" for k, v in context.items()])
            message_parts.insert(1, context_str)
        
        message = " | ".join(message_parts)
        validation_logger.warning(message)
    
    @staticmethod
    def log_agent_data_quality(agent_name: str, input_data: Dict[str, Any], 
                             output_data: Dict[str, Any], quality_score: float):
        """
        Registra la calidad de datos procesados por un agente
        
        Args:
            agent_name: Nombre del agente (SAE, RAD, etc.)
            input_data: Datos de entrada al agente
            output_data: Datos de salida del agente
            quality_score: Score de calidad (0-1)
        """
        status = "HIGH_QUALITY" if quality_score > 0.8 else "MEDIUM_QUALITY" if quality_score > 0.6 else "LOW_QUALITY"
        
        message = (
            f"AGENT_DATA_QUALITY | Agent: {agent_name} | "
            f"Quality: {quality_score:.2f} | Status: {status}"
        )
        
        log_level = logging.INFO if quality_score > 0.8 else logging.WARNING if quality_score > 0.6 else logging.ERROR
        validation_logger.log(log_level, message)
    
    @staticmethod
    def log_system_coherence_summary(total_validations: int, total_corrections: int, 
                                   error_rate: float, period: str = "daily"):
        """
        Registra un resumen de coherencia del sistema
        
        Args:
            total_validations: Total de validaciones realizadas
            total_corrections: Total de correcciones aplicadas
            error_rate: Tasa de error (0-1)
            period: Período del resumen (daily, hourly, etc.)
        """
        status = "EXCELLENT" if error_rate < 0.01 else "GOOD" if error_rate < 0.05 else "NEEDS_ATTENTION"
        
        message = (
            f"SYSTEM_COHERENCE_SUMMARY | Period: {period} | "
            f"Validations: {total_validations} | "
            f"Corrections: {total_corrections} | "
            f"Error_Rate: {error_rate:.3f} | "
            f"Status: {status}"
        )
        
        log_level = logging.INFO if error_rate < 0.05 else logging.WARNING
        validation_logger.log(log_level, message)
    
    @staticmethod
    def log_critical_incoherence(description: str, data_snapshot: Dict[str, Any], 
                               impact: str, context: Dict[str, Any] = None):
        """
        Registra una incoherencia crítica que requiere atención inmediata
        
        Args:
            description: Descripción de la incoherencia
            data_snapshot: Snapshot de los datos problemáticos
            impact: Impacto en el sistema
            context: Contexto adicional
        """
        context = context or {}
        
        message_parts = [
            f"CRITICAL_INCOHERENCE | Description: {description}",
            f"Impact: {impact}",
            f"Data: {json.dumps(data_snapshot, default=str)[:200]}..."
        ]
        
        if context:
            context_str = " | ".join([f"{k}: {v}" for k, v in context.items()])
            message_parts.insert(1, context_str)
        
        message = " | ".join(message_parts)
        validation_logger.critical(message)


# Instancia global del logger
validation_logger_instance = ValidationLogger()


def log_validation_applied(report: CoherenceReport, context: Dict[str, Any] = None):
    """Función helper para registrar validaciones aplicadas"""
    validation_logger_instance.log_validation_report(report, context)


def log_data_corrected(field: str, original: Any, corrected: Any, reason: str, context: Dict[str, Any] = None):
    """Función helper para registrar correcciones de datos"""
    validation_logger_instance.log_data_correction(field, original, corrected, reason, context)


def log_critical_error(description: str, data: Dict[str, Any], impact: str, context: Dict[str, Any] = None):
    """Función helper para registrar errores críticos"""
    validation_logger_instance.log_critical_incoherence(description, data, impact, context)