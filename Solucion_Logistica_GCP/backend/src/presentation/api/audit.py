# ==============================================================================
# ARCHIVO: audit.py — API ENDPOINT DE AUDITORÍA ARHIA PORT-MAS v3.0
# CONTIENE: ROUTER FASTAPI /api/audit-vessel QUE DISPARA EL PIPELINE DE 6 AGENTES
# SIRVE PARA: RECIBIR SOLICITUDES DEL FRONTEND Y EJECUTAR LA AUDITORÍA COMPLETA ARHIA
# ==============================================================================
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import pytz
import io
from application.agents.port_mas_graph import port_mas_ai_brain
from application.agents.schemas import ContainerState
from infrastructure.port_data.n4_adapter import n4_adapter
from presentation.api.auth import require_operator

router = APIRouter(prefix="/api", tags=["audit"])

# Zona horaria de Colombia
COLOMBIA_TZ = pytz.timezone('America/Bogota')


class AuditRequest(BaseModel):
    vessel_id: str
    vessel_name: str
    dnd_current: float
    vessel_speed: Optional[float] = 1.0
    port_node: Optional[str] = None      # Código del puerto donde opera el barco


@router.post("/audit-vessel", response_model=ContainerState)
async def audit_vessel(request: AuditRequest, _: str = Depends(require_operator)):
    from application.validation.coherence_validator import validate_before_agent_processing
    
    n4_containers = n4_adapter.get_containers()
    n4_match = next(
        (c for c in n4_containers
         if c.get("vessel_name", "").upper() == request.vessel_name.upper()),
        None
    )

    if n4_match:
        raw_desc   = n4_match.get("raw_description", "General containerized cargo")
        hs_code    = n4_match.get("hs_code", "000000")
        edi_status = n4_match.get("edi_status", "IN")
        elapsed    = n4_match.get("elapsed_hours", 0.0)
    else:
        raw_desc   = "General containerized cargo"
        hs_code    = "000000"
        edi_status = "IN"
        elapsed    = 0.0

    # ── VALIDACIÓN DE COHERENCIA DE DATOS DE ENTRADA ──
    vessel_data_for_validation = {
        'speed': request.vessel_speed,
        'dnd_daily_potential': request.dnd_current,
        'risk_score': 0.0,  # Se calculará después
        'status': 'RED' if request.vessel_speed < 0.5 else 'GREEN'
    }
    
    is_valid, corrected_data, validation_errors = validate_before_agent_processing(
        vessel_data_for_validation, "vessel"
    )
    
    # Usar datos corregidos si hubo errores
    corrected_speed = corrected_data.get('speed', request.vessel_speed)
    corrected_dnd = corrected_data.get('dnd_daily_potential', request.dnd_current)

    initial_state: ContainerState = {
        "container_id":          f"CONT-{request.vessel_id}",
        "vessel_name":           request.vessel_name,
        "port_node":             request.port_node or "SPRBAQ",
        "raw_description":       raw_desc,
        "hs_code":               hs_code,
        "ciiu_code":             None,
        "risk_score":            0.0,
        "anomaly_details":       None,
        "current_agent":         "START",
        "dnd_daily_potential":   corrected_dnd,
        "dnd_monthly_potential": corrected_dnd * 30,
        "financial_savings":     0.0,
        "is_human_verified":     False,
        "vessel_speed":          corrected_speed,
        "is_holding":            False,
        "berth_assignment":      None,
        "berth_eta_hours":       None,
        "audit_trail": [
            f"Inicio de auditoría ARHIA para {request.vessel_name}.",
            f"Puerto: {request.port_node or 'SPRBAQ'}.",
            f"Fuente de datos: {'N4 REAL' if n4_match else 'FALLBACK'}.",
            f"Estado EDI: {edi_status} | Horas en puerto: {elapsed:.1f}h.",
        ],
        "is_complete": False,
    }
    
    # Agregar mensajes de validación si hubo correcciones
    if not is_valid:
        initial_state["audit_trail"].append("VALIDATOR: Datos de entrada corregidos por inconsistencias:")
        for error in validation_errors[:2]:  # Solo mostrar primeros 2 errores
            initial_state["audit_trail"].append(f"  → {error}")

    try:
        final_state = await port_mas_ai_brain.ainvoke(initial_state)

        # ── Guardar en AuditLog para trazabilidad ──
        from presentation.api.history import _save_audit_log, _risk_level_from_score
        from infrastructure.port_data.vessel_simulator import vessel_simulator
        
        gov_snap  = next((s for s in reversed(final_state.get('step_snapshots', []))
                          if s.get('agent') == 'GOV'), {})
        signature = gov_snap.get('output', {}).get('signature')
        
        _save_audit_log(
            audit_type='VESSEL',
            subject_id=request.vessel_id,
            subject_name=request.vessel_name,
            port_node=final_state.get('port_node'),
            risk_score=float(final_state.get('risk_score', 0)),
            risk_level=_risk_level_from_score(float(final_state.get('risk_score', 0))),
            dnd_daily=float(final_state.get('dnd_daily_potential', 0)),
            dnd_monthly=float(final_state.get('dnd_monthly_potential', 0)),
            savings=float(final_state.get('financial_savings', 0)),
            audit_trail=final_state.get('audit_trail', []),
            full_result={
                **dict(final_state),
                "validation_applied": not is_valid,
                "validation_errors": validation_errors if not is_valid else []
            },
            signature=signature,
            is_human_verified=bool(final_state.get('is_human_verified', False)),
            autonomy_level=2,
            berth_assignment=final_state.get('berth_assignment'),
        )

        return final_state
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class PortAuditRequest(BaseModel):
    port_code:    str
    port_name:    str
    country_code: Optional[str] = ""   # CO, PA, US, BR, etc.
    vessels_in_zone: Optional[list] = None


class PortAuditResult(BaseModel):
    port_code:          str
    port_name:          str
    country_code:       str = ""
    total_vessels:      int
    holding_vessels:    int
    high_risk_vessels:  int
    occupancy_pct:      float
    res1059_alert:      bool
    dnd_total_daily:    float
    dnd_total_monthly:  float
    top_risk_vessel:    Optional[str]
    risk_level:         str          # LOW / MEDIUM / HIGH / CRITICAL
    risk_score:         float
    narrative:          str
    recommendations:    list
    audit_trail:        list
    # Campos de integridad criptográfica
    integrity_hash:     Optional[str] = None
    ecdsa_signature:    Optional[str] = None
    pubkey_hex:         Optional[str] = None
    algorithm:          Optional[str] = "ECDSA-P256-SHA256"


@router.post("/audit-port", response_model=PortAuditResult)
async def audit_port(request: PortAuditRequest, _: str = Depends(require_operator)):
    """
    Auditoría de un nodo portuario completo.
    Analiza todos los barcos en la zona, calcula riesgo agregado y
    verifica cumplimiento según el marco regulatorio de la jurisdicción.
    """
    from infrastructure.ais.ais_service import ais_service
    from infrastructure.external.jurisdiction_service import jurisdiction_service
    from application.config_service import get_dnd_config
    from application.validation.coherence_validator import validate_before_agent_processing

    cfg       = get_dnd_config()
    base_rate = cfg.get("demurrage_per_day_usd", 130) + cfg.get("detention_per_day_usd", 75)
    
    # Obtener framework de jurisdicción
    framework = jurisdiction_service.get_framework(request.port_code)
    occupancy_threshold = framework.max_occupancy_threshold

    # Usar barcos del frontend si se enviaron (más preciso — ya filtrados por pentágono)
    if request.vessels_in_zone is not None:
        frontend_vessels = request.vessels_in_zone
        total     = len(frontend_vessels)
        holding   = sum(1 for v in frontend_vessels if float(v.get("speed", 1)) < 0.5)
        high_risk = sum(1 for v in frontend_vessels if float(v.get("speed", 1)) < 2.0)
        dnd_daily = sum(float(v.get("dnd_daily_potential", 0)) for v in frontend_vessels)
        top_vessel = None
        if frontend_vessels:
            worst = min(frontend_vessels, key=lambda v: float(v.get("speed", 99)))
            top_vessel = worst.get("name", "N/A")
    else:
        # Fallback: buscar en el stream AIS interno
        vessels = ais_service.get_active_vessels()
        in_zone = [v for v in vessels if v.port_node == request.port_code]
        if not in_zone:
            nearby = {"BAQ": "CARIBE_CO", "CTG": "CARIBE_CO", "SMR": "CARIBE_CO", "BUN": "PACIFICO_CO"}
            region = nearby.get(request.port_code)
            if region:
                in_zone = [v for v in vessels if v.port_node == region]
        total     = len(in_zone)
        holding   = sum(1 for v in in_zone if v.sog < 0.5)
        high_risk = sum(1 for v in in_zone if v.sog < 2.0)
        dnd_daily = sum(base_rate * (0.85 if v.sog < 0.5 else 0.30 if v.sog < 2.0 else 0.10) for v in in_zone)
        top_vessel = None
        if in_zone:
            worst = min(in_zone, key=lambda v: v.sog)
            top_vessel = worst.name

    # Ocupación y cumplimiento según umbral de jurisdicción
    # COHERENCIA CRÍTICA: 0 barcos = 0% ocupación (validación obligatoria)
    if total == 0:
        occupancy = 0.0
    else:
        # Cálculo realista: cada barco ocupa entre 1-4% según tamaño del puerto
        base_occupancy_per_vessel = 2.5  # Promedio 2.5% por barco
        occupancy = min(95.0, max(5.0, total * base_occupancy_per_vessel))  # Mínimo 5% si hay barcos
    
    compliance_alert = occupancy > (occupancy_threshold * 100)

    # Nivel de riesgo del puerto
    risk_score = 0.0
    if holding > 0:           risk_score += 0.3
    if high_risk > 2:         risk_score += 0.2
    if compliance_alert:      risk_score += 0.3
    if total > 10:            risk_score += 0.1
    if total > 0 and holding > total * 0.3: risk_score += 0.1
    risk_score = min(risk_score, 1.0)

    if risk_score > 0.7:   risk_level = "CRITICAL"
    elif risk_score > 0.5: risk_level = "HIGH"
    elif risk_score > 0.3: risk_level = "MEDIUM"
    else:                  risk_level = "LOW"

    # ── VALIDACIÓN DE COHERENCIA ANTES DE CONTINUAR ──
    port_data_for_validation = {
        'total_vessels': total,
        'holding_vessels': holding,
        'high_risk_vessels': high_risk,
        'occupancy_pct': occupancy,
        'dnd_total_daily': dnd_daily,
        'risk_score': risk_score,
        'vessels_in_zone': request.vessels_in_zone or []
    }
    
    is_valid, corrected_data, validation_errors = validate_before_agent_processing(
        port_data_for_validation, "port"
    )
    
    # Si hay errores críticos, usar datos corregidos
    if not is_valid:
        total = corrected_data.get('total_vessels', total)
        holding = corrected_data.get('holding_vessels', holding)
        high_risk = corrected_data.get('high_risk_vessels', high_risk)
        occupancy = corrected_data.get('occupancy_pct', occupancy)
        dnd_daily = corrected_data.get('dnd_total_daily', dnd_daily)
        risk_score = corrected_data.get('risk_score', risk_score)
        
        # Recalcular risk_level con datos corregidos
        if risk_score > 0.7:   risk_level = "CRITICAL"
        elif risk_score > 0.5: risk_level = "HIGH"
        elif risk_score > 0.3: risk_level = "MEDIUM"
        else:                  risk_level = "LOW"

    # Narrativa adaptada a la jurisdicción
    threshold_pct = int(occupancy_threshold * 100)
    narrative = (
        f"Puerto {request.port_name} — {total} barcos en zona. "
        f"{holding} en holding pattern (SOG < 0.5kn). "
        f"Ocupación estimada: {occupancy:.1f}%. "
        f"{'⚠ ALERTA: ocupación > ' + str(threshold_pct) + '%.' if compliance_alert else f'Cumplimiento: ocupación ≤ {threshold_pct}%.'}"
    )

    # Recomendaciones adaptadas a la jurisdicción
    recs = []
    if holding > 0:
        recs.append(f"Priorizar despacho de {holding} barco(s) en holding — acumulando DnD.")
    if compliance_alert:
        if framework.jurisdiction.value == 'COLOMBIA':
            recs.append(f"Activar plan de desalojo Decreto 659/2024 — ocupación supera {threshold_pct}%.")
        elif framework.jurisdiction.value == 'USA':
            recs.append(f"Activar plan de desalojo MTSA 2002 / 46 CFR — ocupación supera {threshold_pct}%.")
        else:
            recs.append(f"Activar plan de desalojo ARHIA — ocupación supera {threshold_pct}%.")
    if high_risk > 3:
        recs.append(f"Auditar individualmente los {high_risk} barcos con velocidad < 2kn.")
    if not recs:
        recs.append("Puerto operando dentro de parámetros normales.")

    trail = [
        f"PORT-AUDIT iniciado para {request.port_code} — {request.port_name}.",
        f"RAD: {total} barcos detectados | {holding} holding | {high_risk} riesgo alto.",
        f"BAN: Ocupación estimada {occupancy:.1f}% — {'ALERTA' if compliance_alert else 'OK'} (umbral: {threshold_pct}%).",
        f"CFO: DnD acumulado zona = ${dnd_daily:,.0f} USD/día.",
        f"GOV: Nivel de riesgo del puerto = {risk_level} ({risk_score:.2f}).",
    ]
    
    # Agregar mensajes de validación al audit trail si hubo correcciones
    if not is_valid:
        trail.append("VALIDATOR: Datos corregidos por inconsistencias lógicas:")
        for error in validation_errors[:3]:  # Solo mostrar primeros 3 errores
            trail.append(f"  → {error}")

    # ── Generar hash y firma ECDSA para el puerto ──
    import hashlib
    import json
    from application.agents.gov_agent import _sign_ecdsa, _get_pubkey_hex
    from infrastructure.port_data.vessel_simulator import vessel_simulator
    
    data_to_seal = {
        "port_code":        request.port_code,
        "port_name":        request.port_name,
        "total_vessels":    total,
        "holding_vessels":  holding,
        "risk_score":       round(risk_score, 2),
        "risk_level":       risk_level,
        "dnd_total_daily":  round(dnd_daily, 2),
        "occupancy_pct":    round(occupancy, 1),
        "audit_trail":      trail,
    }
    seal_payload = json.dumps(data_to_seal, sort_keys=True)
    integrity_hash = hashlib.sha256(seal_payload.encode()).hexdigest()
    
    try:
        ecdsa_signature = _sign_ecdsa(seal_payload)
        pubkey_hex = _get_pubkey_hex()
        sig_short = ecdsa_signature[:24] + "..."
        trail.append(
            f"GOV: Firma ECDSA P-256 generada. Hash={integrity_hash[:12]}... "
            f"Sig={sig_short} PubKey={pubkey_hex[:16]}..."
        )
    except Exception as e:
        ecdsa_signature = None
        pubkey_hex = None
        trail.append(f"GOV: Sello SHA-256 (fallback ECDSA): {integrity_hash[:16]}... Error: {e}")

    port_result = PortAuditResult(
        port_code=request.port_code,
        port_name=request.port_name,
        total_vessels=total,
        holding_vessels=holding,
        high_risk_vessels=high_risk,
        occupancy_pct=round(occupancy, 1),
        res1059_alert=compliance_alert,
        dnd_total_daily=round(dnd_daily, 2),
        dnd_total_monthly=round(dnd_daily * 30, 2),
        top_risk_vessel=top_vessel,
        risk_level=risk_level,
        risk_score=round(risk_score, 2),
        narrative=narrative,
        recommendations=recs,
        audit_trail=trail,
        country_code=request.country_code or "",
        integrity_hash=integrity_hash,
        ecdsa_signature=ecdsa_signature,
        pubkey_hex=pubkey_hex,
        algorithm="ECDSA-P256-SHA256"
    )

    # ── Guardar en AuditLog para trazabilidad con firma ──
    from presentation.api.history import _save_audit_log
    
    _save_audit_log(
        audit_type='PORT',
        subject_id=request.port_code,
        subject_name=request.port_name,
        port_node=request.port_code,
        risk_score=round(risk_score, 2),
        risk_level=risk_level,
        dnd_daily=round(dnd_daily, 2),
        dnd_monthly=round(dnd_daily * 30, 2),
        savings=round(dnd_daily * 30 * 0.25, 2),
        audit_trail=trail,
        full_result={
            **port_result.model_dump(),
            "integrity_hash": integrity_hash,
            "ecdsa_signature": ecdsa_signature,
            "pubkey_hex": pubkey_hex,
            "algorithm": "ECDSA-P256-SHA256",
            "validation_applied": not is_valid,
            "validation_errors": validation_errors if not is_valid else [],
            # Guardar barcos para regenerar PDF desde historial
            "vessels_in_zone": request.vessels_in_zone or [],
        },
        signature=ecdsa_signature,
        is_human_verified=False,
        autonomy_level=2,
    )

    return port_result
from fastapi.responses import StreamingResponse
import io

@router.post("/audit-vessel/pdf")
async def audit_vessel_pdf(request: AuditRequest, _: str = Depends(require_operator)):
    """
    Ejecuta el pipeline ARHIA y devuelve el Certificado de Auditoría en PDF.
    """
    from infrastructure.external.pdf_generator import generate_audit_pdf

    # Reusar la lógica de audit_vessel
    n4_containers = n4_adapter.get_containers()
    n4_match = next(
        (c for c in n4_containers
         if c.get("vessel_name", "").upper() == request.vessel_name.upper()),
        None
    )
    raw_desc   = n4_match.get("raw_description", "General containerized cargo") if n4_match else "General containerized cargo"
    hs_code    = n4_match.get("hs_code", "000000") if n4_match else "000000"
    edi_status = n4_match.get("edi_status", "IN") if n4_match else "IN"
    elapsed    = n4_match.get("elapsed_hours", 0.0) if n4_match else 0.0

    initial_state: ContainerState = {
        "container_id":          f"CONT-{request.vessel_id}",
        "vessel_name":           request.vessel_name,
        "raw_description":       raw_desc,
        "hs_code":               hs_code,
        "ciiu_code":             None,
        "risk_score":            0.0,
        "anomaly_details":       None,
        "current_agent":         "START",
        "dnd_daily_potential":   request.dnd_current,
        "dnd_monthly_potential": request.dnd_current * 30,
        "financial_savings":     0.0,
        "is_human_verified":     False,
        "vessel_speed":          request.vessel_speed,
        "is_holding":            False,
        "audit_trail": [
            f"Inicio de auditoría ARHIA para {request.vessel_name}.",
            f"Fuente: {'N4 REAL' if n4_match else 'FALLBACK'} | EDI: {edi_status} | Horas: {elapsed:.1f}h.",
        ],
        "is_complete": False,
    }

    try:
        final_state = await port_mas_ai_brain.ainvoke(initial_state)
        pdf_bytes   = generate_audit_pdf(dict(final_state))
        filename    = f"ARHIA_Audit_{request.vessel_name.replace(' ', '_')}_{request.vessel_id}.pdf"
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/audit-port/pdf")
async def audit_port_pdf(request: PortAuditRequest, _: str = Depends(require_operator)):
    """
    Ejecuta la auditoría de puerto y devuelve el Informe en PDF.
    """
    from infrastructure.external.pdf_generator import generate_port_audit_pdf

    # Reusar la lógica de audit_port
    port_result = await audit_port(request, _)
    pdf_bytes   = generate_port_audit_pdf(port_result.model_dump())
    filename    = f"ARHIA_Port_Audit_{request.port_code}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
