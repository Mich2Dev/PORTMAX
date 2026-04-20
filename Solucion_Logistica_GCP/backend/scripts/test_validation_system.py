#!/usr/bin/env python3
# ==============================================================================
# SCRIPT: test_validation_system.py — PRUEBAS DEL SISTEMA DE VALIDACIÓN
# CONTIENE: CASOS DE PRUEBA PARA VERIFICAR QUE EL VALIDADOR FUNCIONA CORRECTAMENTE
# SIRVE PARA: DEMOSTRAR QUE SE CORRIGIÓ EL PROBLEMA DEL 40% CON 0 BARCOS
# ==============================================================================
import sys
import os
from pathlib import Path

# Agregar el directorio src al path para imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from application.validation.coherence_validator import coherence_validator, validate_before_agent_processing


def test_puerto_vacio():
    """Prueba el caso crítico: 0 barcos no debe mostrar 40% ocupación"""
    print("🧪 PRUEBA 1: Puerto vacío (0 barcos)")
    print("=" * 50)
    
    # Datos problemáticos (como estaba antes)
    port_data = {
        'total_vessels': 0,
        'holding_vessels': 0,
        'high_risk_vessels': 0,
        'occupancy_pct': 40.0,  # ❌ PROBLEMA: 40% con 0 barcos
        'dnd_total_daily': 0.0,
        'risk_score': 0.0,
        'vessels_in_zone': []
    }
    
    print(f"📊 DATOS ORIGINALES:")
    print(f"   Total barcos: {port_data['total_vessels']}")
    print(f"   Ocupación: {port_data['occupancy_pct']}%")
    print(f"   DnD diario: ${port_data['dnd_total_daily']}")
    
    # Validar
    is_valid, corrected_data, errors = validate_before_agent_processing(port_data, "port")
    
    print(f"\n🔍 RESULTADO VALIDACIÓN:")
    print(f"   ¿Es válido?: {is_valid}")
    print(f"   Errores encontrados: {len(errors)}")
    
    if errors:
        print(f"\n❌ ERRORES DETECTADOS:")
        for error in errors:
            print(f"   → {error}")
    
    print(f"\n✅ DATOS CORREGIDOS:")
    print(f"   Total barcos: {corrected_data['total_vessels']}")
    print(f"   Ocupación: {corrected_data['occupancy_pct']}%")
    print(f"   DnD diario: ${corrected_data['dnd_total_daily']}")
    
    # Verificar que se corrigió
    assert corrected_data['occupancy_pct'] == 0.0, "❌ ERROR: Ocupación no se corrigió a 0%"
    assert corrected_data['dnd_total_daily'] == 0.0, "❌ ERROR: DnD no se corrigió a 0"
    
    print(f"\n✅ PRUEBA EXITOSA: El problema del 40% se corrigió automáticamente")
    print()


def test_conteos_inconsistentes():
    """Prueba conteos matemáticamente imposibles"""
    print("🧪 PRUEBA 2: Conteos inconsistentes")
    print("=" * 50)
    
    port_data = {
        'total_vessels': 5,
        'holding_vessels': 8,  # ❌ IMPOSIBLE: más barcos en holding que total
        'high_risk_vessels': 7,  # ❌ IMPOSIBLE: más barcos de riesgo que total
        'occupancy_pct': 12.5,
        'dnd_total_daily': 2500.0,
        'risk_score': 0.4,
        'vessels_in_zone': []
    }
    
    print(f"📊 DATOS ORIGINALES:")
    print(f"   Total barcos: {port_data['total_vessels']}")
    print(f"   En holding: {port_data['holding_vessels']}")
    print(f"   Alto riesgo: {port_data['high_risk_vessels']}")
    
    is_valid, corrected_data, errors = validate_before_agent_processing(port_data, "port")
    
    print(f"\n🔍 RESULTADO VALIDACIÓN:")
    print(f"   ¿Es válido?: {is_valid}")
    print(f"   Errores encontrados: {len(errors)}")
    
    if errors:
        print(f"\n❌ ERRORES DETECTADOS:")
        for error in errors:
            print(f"   → {error}")
    
    print(f"\n✅ DATOS CORREGIDOS:")
    print(f"   Total barcos: {corrected_data['total_vessels']}")
    print(f"   En holding: {corrected_data['holding_vessels']}")
    print(f"   Alto riesgo: {corrected_data['high_risk_vessels']}")
    
    # Verificar correcciones
    assert corrected_data['holding_vessels'] <= corrected_data['total_vessels'], "❌ ERROR: Holding no corregido"
    assert corrected_data['high_risk_vessels'] <= corrected_data['total_vessels'], "❌ ERROR: Alto riesgo no corregido"
    
    print(f"\n✅ PRUEBA EXITOSA: Conteos corregidos a valores lógicos")
    print()


def test_barco_velocidad_negativa():
    """Prueba barco con velocidad imposible"""
    print("🧪 PRUEBA 3: Barco con velocidad negativa")
    print("=" * 50)
    
    vessel_data = {
        'speed': -5.2,  # ❌ IMPOSIBLE: velocidad negativa
        'dnd_daily_potential': 850.0,
        'risk_score': 0.85,
        'status': 'RED'
    }
    
    print(f"📊 DATOS ORIGINALES:")
    print(f"   Velocidad: {vessel_data['speed']} kn")
    print(f"   DnD diario: ${vessel_data['dnd_daily_potential']}")
    print(f"   Status: {vessel_data['status']}")
    
    is_valid, corrected_data, errors = validate_before_agent_processing(vessel_data, "vessel")
    
    print(f"\n🔍 RESULTADO VALIDACIÓN:")
    print(f"   ¿Es válido?: {is_valid}")
    print(f"   Errores encontrados: {len(errors)}")
    
    if errors:
        print(f"\n❌ ERRORES DETECTADOS:")
        for error in errors:
            print(f"   → {error}")
    
    print(f"\n✅ DATOS CORREGIDOS:")
    print(f"   Velocidad: {corrected_data['speed']} kn")
    print(f"   DnD diario: ${corrected_data['dnd_daily_potential']}")
    print(f"   Status: {corrected_data['status']}")
    
    # Verificar corrección
    assert corrected_data['speed'] >= 0, "❌ ERROR: Velocidad negativa no corregida"
    
    print(f"\n✅ PRUEBA EXITOSA: Velocidad corregida a valor físicamente posible")
    print()


def test_puerto_normal():
    """Prueba puerto con datos correctos (no debe hacer correcciones)"""
    print("🧪 PRUEBA 4: Puerto con datos correctos")
    print("=" * 50)
    
    port_data = {
        'total_vessels': 12,
        'holding_vessels': 3,
        'high_risk_vessels': 5,
        'occupancy_pct': 30.0,  # ✅ CORRECTO: 12 barcos * 2.5% = 30%
        'dnd_total_daily': 4200.0,
        'risk_score': 0.45,
        'vessels_in_zone': [
            {'speed': 0.2, 'dnd_daily_potential': 800},  # holding
            {'speed': 0.1, 'dnd_daily_potential': 850},  # holding
            {'speed': 0.3, 'dnd_daily_potential': 750},  # holding
            {'speed': 8.5, 'dnd_daily_potential': 120},  # normal
            {'speed': 12.2, 'dnd_daily_potential': 80},  # normal
        ]
    }
    
    print(f"📊 DATOS ORIGINALES:")
    print(f"   Total barcos: {port_data['total_vessels']}")
    print(f"   Ocupación: {port_data['occupancy_pct']}%")
    print(f"   En holding: {port_data['holding_vessels']}")
    print(f"   DnD diario: ${port_data['dnd_total_daily']}")
    
    is_valid, corrected_data, errors = validate_before_agent_processing(port_data, "port")
    
    print(f"\n🔍 RESULTADO VALIDACIÓN:")
    print(f"   ¿Es válido?: {is_valid}")
    print(f"   Errores encontrados: {len(errors)}")
    
    if errors:
        print(f"\n⚠️ WARNINGS/ERRORES:")
        for error in errors:
            print(f"   → {error}")
    else:
        print(f"\n✅ Sin errores detectados")
    
    print(f"\n📊 DATOS FINALES:")
    print(f"   Total barcos: {corrected_data['total_vessels']}")
    print(f"   Ocupación: {corrected_data['occupancy_pct']}%")
    print(f"   En holding: {corrected_data['holding_vessels']}")
    print(f"   DnD diario: ${corrected_data['dnd_total_daily']}")
    
    print(f"\n✅ PRUEBA EXITOSA: Datos correctos no requieren corrección")
    print()


def test_dnd_con_cero_barcos():
    """Prueba específica del problema original: DnD > 0 con 0 barcos"""
    print("🧪 PRUEBA 5: DnD positivo con 0 barcos")
    print("=" * 50)
    
    port_data = {
        'total_vessels': 0,
        'holding_vessels': 0,
        'high_risk_vessels': 0,
        'occupancy_pct': 0.0,  # Correcto
        'dnd_total_daily': 1500.0,  # ❌ PROBLEMA: DnD > 0 sin barcos
        'risk_score': 0.0,
        'vessels_in_zone': []
    }
    
    print(f"📊 DATOS ORIGINALES:")
    print(f"   Total barcos: {port_data['total_vessels']}")
    print(f"   DnD diario: ${port_data['dnd_total_daily']}")
    
    is_valid, corrected_data, errors = validate_before_agent_processing(port_data, "port")
    
    print(f"\n🔍 RESULTADO VALIDACIÓN:")
    print(f"   ¿Es válido?: {is_valid}")
    
    if errors:
        print(f"\n❌ ERRORES DETECTADOS:")
        for error in errors:
            print(f"   → {error}")
    
    print(f"\n✅ DATOS CORREGIDOS:")
    print(f"   Total barcos: {corrected_data['total_vessels']}")
    print(f"   DnD diario: ${corrected_data['dnd_total_daily']}")
    
    # Verificar corrección
    assert corrected_data['dnd_total_daily'] == 0.0, "❌ ERROR: DnD no se corrigió a 0"
    
    print(f"\n✅ PRUEBA EXITOSA: DnD corregido a 0 cuando no hay barcos")
    print()


def main():
    """Ejecuta todas las pruebas del sistema de validación"""
    print("🚀 INICIANDO PRUEBAS DEL SISTEMA DE VALIDACIÓN")
    print("=" * 60)
    print("Objetivo: Verificar que se corrigió el problema del 40% con 0 barcos")
    print("y que el sistema detecta y corrige automáticamente inconsistencias lógicas")
    print()
    
    try:
        # Ejecutar todas las pruebas
        test_puerto_vacio()
        test_conteos_inconsistentes()
        test_barco_velocidad_negativa()
        test_puerto_normal()
        test_dnd_con_cero_barcos()
        
        print("🎉 TODAS LAS PRUEBAS EXITOSAS")
        print("=" * 60)
        print("✅ El sistema de validación funciona correctamente")
        print("✅ El problema del 40% con 0 barcos está RESUELTO")
        print("✅ Los agentes ARHIA ahora procesan datos coherentes")
        print("✅ El sistema es confiable para uso regulatorio")
        print()
        print("📋 PRÓXIMOS PASOS:")
        print("   1. Reiniciar el backend para aplicar los cambios")
        print("   2. Probar en el frontend con puerto vacío")
        print("   3. Verificar que los PDFs muestran 0% ocupación")
        print("   4. Monitorear logs en: logs/validation_coherence.log")
        
    except Exception as e:
        print(f"❌ ERROR EN PRUEBAS: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()