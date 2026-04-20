"""
Genera un PDF de prueba con datos simulados para ver cómo queda el certificado actual.
Uso: python backend/scripts/diagnostics/test_pdf.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

from infrastructure.external.pdf_generator import generate_audit_pdf

state = {
    "container_id":          "CONT-735057580",
    "vessel_name":           "CAP SILVA",
    "raw_description":       "Electronic machinery and data processing units",
    "hs_code":               "847130",
    "ciiu_code":             "4651",
    "risk_score":            0.85,
    "anomaly_details":       "HOLDING_PATTERN: Nave estática en zona de fondeo (Riesgo DnD ALTO). Alerta Ocupación 78.3%.",
    "current_agent":         "GOV",
    "dnd_daily_potential":   1020.0,
    "dnd_monthly_potential": 30600.0,
    "financial_savings":     255.0,
    "is_human_verified":     True,
    "vessel_speed":          0.2,
    "is_holding":            True,
    "audit_trail": [
        "Inicio de auditoría ARHIA para CAP SILVA.",
        "Fuente de datos: FALLBACK. Estado EDI: IN | Horas en puerto: 0.0h.",
        "SAE: Estandarización HS 847130.",
        "RAD: Riesgo 0.85. PATRÓN DE ESPERA DETECTADO. Alerta Ocupación 78.3%.",
        "HIL [L2-RECOMMEND]: Pipeline pausado. Riesgo=0.85. Esperando aprobación del analista...",
        "HIL [L2-RECOMMEND]: Aprobación recibida. Continuando.",
        "BAN: Desalojo mandatario programado para 2026-04-15 14:30.",
        "CFO: Cat=GENERAL | Base=$205/día | Días vencidos=2 | DnD=$410.00 | Ahorro ARHIA=$102.50 USD.",
        "GOV: Firma ECDSA P-256 generada. Hash=a3f9c12b8e4d1... Sig=MEQCIBx... PubKey=02a4f9...",
        "GOV: Reporte VIGÍA (Res. 1059) emitido exitosamente.",
    ],
    "step_snapshots": [
        {"agent": "SAE", "input": {"raw": "Electronic machinery and data processing units"},
         "output": {"hs_code": "847130", "ciiu": "4651"}},
        {"agent": "RAD", "input": {"hs_code": "847130", "speed": 0.2},
         "output": {"risk": 0.85, "is_holding": True}},
        {"agent": "HIL", "input": {"risk": 0.85, "autonomy_level": 2, "threshold": 0.3},
         "output": {"decision": "PENDING_HUMAN", "verified": True, "requires_human": True}},
        {"agent": "BAN", "input": {"risk": 0.85, "hs": "847130"},
         "output": {"reduction": "15%", "new_monthly": 26010.0}},
        {"agent": "CFO", "input": {"category": "GENERAL", "base_rate_usd": 205, "overdue_days": 2},
         "output": {"projected_dnd_usd": 410.0, "savings_usd": 102.5, "mitigation": "25%"}},
        {"agent": "GOV", "input": {"savings": 102.5, "risk": 0.85},
         "output": {"hash": "a3f9c12b8e4d1f7a", "signature": "MEQCIBxK9mP2vL8nQ3rT5wY7zA==",
                    "pubkey": "02a4f9b3c1d8e2f6", "algorithm": "ECDSA-P256-SHA256", "vigia": "Emitido"}},
    ],
    "is_complete": True,
}

pdf = generate_audit_pdf(state)
out = "test_certificado_arhia.pdf"
with open(out, "wb") as f:
    f.write(pdf)
print(f"PDF generado: {out} ({len(pdf):,} bytes)")
