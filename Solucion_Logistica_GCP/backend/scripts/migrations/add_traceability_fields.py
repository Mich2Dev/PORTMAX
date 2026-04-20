#!/usr/bin/env python3
"""
Script de migración: Agregar campos de trazabilidad a AuditLog
Ejecutar: python backend/scripts/migrations/add_traceability_fields.py
"""
import sys
from pathlib import Path

# Agregar el directorio src al path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from infrastructure.database.models import engine
from sqlalchemy import text

def migrate():
    """Agrega campos de trazabilidad a la tabla audit_log."""
    print("🔄 Iniciando migración: Agregar campos de trazabilidad...")
    
    with engine.connect() as conn:
        # Verificar si las columnas ya existen
        try:
            result = conn.execute(text("SELECT data_mode FROM audit_log LIMIT 1"))
            print("✅ Las columnas de trazabilidad ya existen. No se requiere migración.")
            return
        except Exception:
            print("📝 Las columnas no existen. Procediendo con la migración...")
        
        # Agregar nuevas columnas
        migrations = [
            "ALTER TABLE audit_log ADD COLUMN data_mode VARCHAR(10) DEFAULT 'unknown'",
            "ALTER TABLE audit_log ADD COLUMN data_source VARCHAR(100)",
            "ALTER TABLE audit_log ADD COLUMN calculation_method TEXT",
            "ALTER TABLE audit_log ADD COLUMN timestamp_utc DATETIME",
            "ALTER TABLE audit_log ADD COLUMN timestamp_local VARCHAR(50)",
        ]
        
        for migration_sql in migrations:
            try:
                conn.execute(text(migration_sql))
                print(f"✅ Ejecutado: {migration_sql[:60]}...")
            except Exception as e:
                if "duplicate column name" in str(e).lower() or "already exists" in str(e).lower():
                    print(f"⚠️  Columna ya existe, saltando...")
                else:
                    print(f"❌ Error: {e}")
                    raise
        
        conn.commit()
        print("✅ Migración completada exitosamente!")
        print("\n📊 Nuevos campos agregados:")
        print("   - data_mode: Modo de operación (demo/live)")
        print("   - data_source: Fuente de datos AIS")
        print("   - calculation_method: Fórmulas y algoritmos usados")
        print("   - timestamp_utc: Timestamp UTC del análisis")
        print("   - timestamp_local: Timestamp en zona horaria local (COT)")

if __name__ == "__main__":
    migrate()
