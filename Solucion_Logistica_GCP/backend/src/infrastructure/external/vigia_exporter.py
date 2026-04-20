# ==============================================================================
# ARCHIVO: vigia_exporter.py — EXPORTADOR VIGÍA PARA SUPERTRANSPORTE PORT-MAS v3.0
# CONTIENE: GENERACIÓN DE REPORTES JSON RESOLUCIÓN 1059 Y PERSISTENCIA EN LEDGER ARHIA
# SIRVE PARA: CUMPLIMIENTO REGULATORIO Y REGISTRO INMUTABLE DE AUDITORÍAS EN CLOUD SQL
# ==============================================================================
# Servicio VIGÍA Exporter (PORT-MAS v3.0)
import json
import datetime
from application.agents.schemas import ContainerState
from infrastructure.database.models import SessionLocal, ContainerRecord

class VigiaExporter:
    """Exportador de cumplimento regulatorio para Supertransporte (Res. 1059)."""
    
    @staticmethod
    def generate_json_report(state: ContainerState) -> str:
        """Genera el reporte VIGÍA en formato JSON estándar."""
        report = {
            "metadata": {
                "system": "PORT-MAS v3.0",
                "protocol": "ARHIA",
                "export_date": datetime.datetime.now().isoformat()
            },
            "container_data": {
                "id": state['container_id'],
                "vessel": state['vessel_name'],
                "hs_code": state['hs_code'],
                "risk_score": state['risk_score'],
                "anomaly_alert": state['anomaly_details']
            },
            "regulatory_status": "COMPLIANT" if state['risk_score'] < 0.8 else "ACTION_REQUIRED"
        }
        return json.dumps(report, indent=4)

    @staticmethod
    def save_to_ledger(state: ContainerState):
        """Persistencia final en el Ledger ARHIA (Cloud SQL) con modelo completo."""
        db = SessionLocal()
        try:
            record = ContainerRecord(
                # Identificación
                id=state['container_id'],
                vessel_name=state['vessel_name'],
                mmsi=state.get('mmsi'),
                port_node=state.get('port_node', 'UNKNOWN'),
                
                # Datos de Carga (SAE)
                raw_description=state['raw_description'],
                hs_code=state['hs_code'],
                ciiu_code=state['ciiu_code'],
                validation_check=state.get('validation_check', 'Type-1'),
                evidence_tokens=state.get('evidence_tokens'),
                reason=state.get('reason'),
                
                # Análisis de Riesgo (RAD)
                risk_score=state['risk_score'],
                vessel_speed=state.get('vessel_speed', 0.0),
                is_holding=state.get('is_holding', False),
                eta=state.get('eta'),
                eta_deviation=state.get('eta_deviation'),
                
                # Proyección Financiera (CFO)
                dnd_daily_potential=state['dnd_daily_potential'],
                dnd_monthly_potential=state['dnd_monthly_potential'],
                financial_savings=state.get('financial_savings', 0.0),
                owner_size=state.get('owner_size'),
                dwell_class=state.get('dwell_class'),
                
                # Gobernanza (HIL/GOV)
                is_human_verified=state.get('is_human_verified', False),
                current_agent=state.get('current_agent', 'GOV'),
                is_complete=state.get('is_complete', True),
                status="PROCESSED",
                anomaly_details=state.get('anomaly_details'),
                
                # Auditoría ARHIA
                audit_trail=state.get('audit_trail', []),
                step_snapshots=state.get('step_snapshots', []),
                signature_ecdsa=state.get('signature_ecdsa')
            )
            db.merge(record)
            db.commit()
            print(f"--- [LEDGER ARHIA] --- Contenedor {state['container_id']} persistido con modelo completo.")
        except Exception as e:
            db.rollback()
            print(f"Error en persistencia de Ledger: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            db.close()
