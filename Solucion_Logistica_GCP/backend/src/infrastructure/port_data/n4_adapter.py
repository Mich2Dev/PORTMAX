# ==============================================================================
# ARCHIVO: n4_adapter.py — ADAPTADOR NAVIS N4 TOS PORT-MAS v3.0
# CONTIENE: PARSERS XML COPRAR/CUSCAR, MODELOS DE CONTENEDOR Y MUELLE,
# DATOS DEMO Y ADAPTADOR PRINCIPAL PARA INTEGRACIÓN CON EL SISTEMA N4
# SIRVE PARA: CONECTAR EL PIPELINE ARHIA CON EL SISTEMA OPERATIVO DE TERMINAL N4
# ==============================================================================
"""
PORT-MAS — Navis N4 TOS Adapter
Barranquilla (SPRBAQ) / Cartagena (SPRC) / Buenaventura (SPRBUN)

Navis N4 exporta datos en XML/EDI estándar marítimo:
  - COPRAR: lista de contenedores a descargar
  - COARRI: confirmación de descarga real
  - CUSCAR: manifiesto de carga (HS Code, peso, descripción)
  - BAPLIE: plan de estiba del buque

Flujo:
  N4 XML → parse_n4_xml() → dict JSON interno → Agentes ARHIA

En producción: N4 envía XML via webhook o SFTP.
En demo: retorna datos simulados con la misma estructura.
"""
import xml.etree.ElementTree as ET
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from pydantic import BaseModel

logger = logging.getLogger("port-mas.n4")


# ── Modelos de datos N4 (JSON interno) ──────────────────────────

class N4Container(BaseModel):
    """Contenedor tal como lo reporta Navis N4"""
    container_id: str           # MSKU1234567
    vessel_name: str
    vessel_mmsi: Optional[str] = None
    voyage_number: str
    hs_code: Optional[str] = None       # Del manifiesto CUSCAR
    cargo_description: Optional[str] = None
    weight_kg: float = 0.0
    container_type: str = "20GP"        # 20GP, 40GP, 40HC, 45HC, REEF
    is_hazmat: bool = False
    is_reefer: bool = False
    discharge_port: str = ""
    load_port: str = ""
    consignee: Optional[str] = None
    edi_status: str = "IN"              # IN, CR, CP, OUT (ciclo EDI colombiano)
    free_time_hours: float = 72.0
    arrival_time: Optional[datetime] = None
    customs_release_time: Optional[datetime] = None
    gate_out_time: Optional[datetime] = None
    source: str = "N4_DEMO"            # N4_LIVE o N4_DEMO


class N4BerthStatus(BaseModel):
    """Estado de muelles según N4"""
    berth_id: str
    berth_name: str
    vessel_name: Optional[str] = None
    vessel_mmsi: Optional[str] = None
    eta: Optional[datetime] = None
    etd: Optional[datetime] = None
    is_occupied: bool = False
    occupancy_pct: float = 0.0          # Resolución 1059: alerta > 70%


# ── Parser XML N4 ────────────────────────────────────────────────

def parse_coprar_xml(xml_str: str) -> list[N4Container]:
    """
    Parsea mensaje COPRAR de N4 (lista de contenedores a descargar).
    Formato: XML con namespace urn:un:unece:uncefact
    """
    containers = []
    try:
        root = ET.fromstring(xml_str)
        ns = {'n4': 'urn:un:unece:uncefact:data:standard:UniversalBusinessLanguage:2'}

        for item in root.findall('.//ContainerItem', ns) or root.findall('.//container'):
            cid = (item.findtext('ContainerNumber') or
                   item.findtext('container_number') or
                   item.get('id', 'UNKNOWN'))

            containers.append(N4Container(
                container_id=cid,
                vessel_name=item.findtext('VesselName') or item.findtext('vessel') or '',
                voyage_number=item.findtext('VoyageNumber') or item.findtext('voyage') or '',
                hs_code=item.findtext('HSCode') or item.findtext('hs_code'),
                cargo_description=item.findtext('CargoDescription') or item.findtext('description'),
                weight_kg=float(item.findtext('GrossWeight') or item.findtext('weight') or 0),
                container_type=item.findtext('ContainerType') or '20GP',
                is_hazmat=(item.findtext('HazmatFlag') or '').upper() == 'Y',
                is_reefer=(item.findtext('ReeferFlag') or '').upper() == 'Y',
                discharge_port=item.findtext('DischargePort') or '',
                load_port=item.findtext('LoadPort') or '',
                edi_status='IN',
                source='N4_LIVE',
            ))
    except ET.ParseError as e:
        logger.error(f"N4 COPRAR parse error: {e}")

    logger.info(f"N4 COPRAR: {len(containers)} contenedores parseados")
    return containers


def parse_cuscar_xml(xml_str: str) -> list[N4Container]:
    """
    Parsea mensaje CUSCAR de N4 (manifiesto de carga con HS Code).
    Este es el mensaje más importante para el Cargo Standardization Layer.
    """
    containers = []
    try:
        root = ET.fromstring(xml_str)
        for item in root.findall('.//GoodsItem') or root.findall('.//goods_item'):
            containers.append(N4Container(
                container_id=item.findtext('EquipmentNumber') or item.findtext('container') or 'UNKNOWN',
                vessel_name=item.findtext('VesselName') or '',
                voyage_number=item.findtext('VoyageNumber') or '',
                hs_code=item.findtext('CommodityCode') or item.findtext('hs_code'),
                cargo_description=item.findtext('GoodsDescription') or item.findtext('description'),
                weight_kg=float(item.findtext('GrossWeight') or 0),
                consignee=item.findtext('ConsigneeName'),
                edi_status='IN',
                source='N4_LIVE',
            ))
    except ET.ParseError as e:
        logger.error(f"N4 CUSCAR parse error: {e}")

    logger.info(f"N4 CUSCAR: {len(containers)} items de manifiesto parseados")
    return containers


def container_to_json(container: N4Container) -> dict:
    """
    Convierte N4Container al formato JSON interno que usan los agentes ARHIA.
    Este es el puente entre N4 y el pipeline PORT-MAS.
    """
    elapsed = 0.0
    if container.arrival_time:
        elapsed = (datetime.now(timezone.utc) - container.arrival_time).total_seconds() / 3600

    return {
        "container_id":      container.container_id,
        "vessel_name":       container.vessel_name,
        "vessel_mmsi":       container.vessel_mmsi or "",
        "raw_description":   container.cargo_description or "General containerized cargo",
        "hs_code":           container.hs_code or "000000",
        "container_type":    container.container_type,
        "weight_kg":         container.weight_kg,
        "is_hazmat":         container.is_hazmat,
        "is_reefer":         container.is_reefer,
        "edi_status":        container.edi_status,
        "free_time_hours":   container.free_time_hours,
        "elapsed_hours":     round(elapsed, 2),
        "dnd_risk":          "HIGH" if elapsed > container.free_time_hours else "LOW",
        "source":            container.source,
        "discharge_port":    container.discharge_port,
        "consignee":         container.consignee or "",
    }


# ── Demo data (misma estructura que N4 real) ─────────────────────

DEMO_N4_CONTAINERS = [
    N4Container(
        container_id="MSKU4821000", vessel_name="CAP SILVA",
        voyage_number="SPRBAQ-2026-041", hs_code="0803901000",
        cargo_description="Bananas fresh, Cavendish variety",
        weight_kg=18500, container_type="REEF", is_reefer=True,
        discharge_port="SPRBAQ", load_port="GTM",  # Barranquilla real
        edi_status="CR", free_time_hours=48,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=52),
        source="N4_DEMO"
    ),
    N4Container(
        container_id="MSCU9912000", vessel_name="INDUSTRIAL ACE",
        voyage_number="SPRC-2026-038", hs_code="2710199900",
        cargo_description="Petroleum oils, lubricating",
        weight_kg=24000, container_type="20GP", is_hazmat=True,
        discharge_port="SPRC", load_port="HOU",  # Cartagena real
        edi_status="IN", free_time_hours=72,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=80),
        source="N4_DEMO"
    ),
    N4Container(
        container_id="CMAU1054000", vessel_name="LIBRA COFFEE",
        voyage_number="SPRC-2026-039", hs_code="0901110000",
        cargo_description="Coffee, not roasted, not decaffeinated",
        weight_kg=21000, container_type="20GP",
        discharge_port="SPRC", load_port="SPSM",  # Cartagena a Santa Marta
        edi_status="CP", free_time_hours=72,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=70),
        source="N4_DEMO"
    ),
    N4Container(
        container_id="HLXU2287000", vessel_name="MARITTIMO III",
        voyage_number="SPRBAQ-2026-042", hs_code="8471300000",
        cargo_description="Portable automatic data processing machines",
        weight_kg=8500, container_type="40HC",
        discharge_port="SPRBAQ", load_port="SHA",  # Barranquilla real
        edi_status="IN", free_time_hours=120,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=30),
        source="N4_DEMO"
    ),
    N4Container(
        container_id="TCKU6634000", vessel_name="SANTA MARTA EXPRESS",
        voyage_number="SPSM-2026-021", hs_code="0306170000",
        cargo_description="Shrimps and prawns, frozen",
        weight_kg=16000, container_type="REEF", is_reefer=True,
        discharge_port="SPSM", load_port="ECU",  # Santa Marta real
        edi_status="CR", free_time_hours=48,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=55),
        source="N4_DEMO"
    ),
    N4Container(
        container_id="SUDU7712000", vessel_name="BUENAVENTURA STAR",
        voyage_number="SPRBUN-2026-015", hs_code="7208510000",
        cargo_description="Flat-rolled products of iron, hot-rolled",
        weight_kg=28000, container_type="20GP",
        discharge_port="SPRBUN", load_port="KOR",  # Buenaventura real
        edi_status="IN", free_time_hours=120,
        arrival_time=datetime.now(timezone.utc) - timedelta(hours=20),
        source="N4_DEMO"
    ),
]


class N4Adapter:
    """
    Adaptador principal para Navis N4.
    Modo demo: retorna DEMO_N4_CONTAINERS.
    Modo live: parsea XML recibido via webhook/SFTP.
    """

    def __init__(self, mode: str = "demo"):
        self.mode = mode

    def get_containers(self, xml_payload: Optional[str] = None) -> list[dict]:
        """
        Retorna contenedores en formato JSON interno para los agentes.
        """
        if self.mode == "live" and xml_payload:
            # Intentar parsear como CUSCAR primero (tiene HS Code)
            containers = parse_cuscar_xml(xml_payload)
            if not containers:
                containers = parse_coprar_xml(xml_payload)
        else:
            containers = DEMO_N4_CONTAINERS

        return [container_to_json(c) for c in containers]

    def get_berth_status(self) -> list[N4BerthStatus]:
        """Estado de muelles — demo hardcodeado, live desde N4 API"""
        return [
            N4BerthStatus(berth_id="SPRBAQ-01", berth_name="Muelle 1 Contenedores Barranquilla",
                          vessel_name="CAP SILVA", is_occupied=True, occupancy_pct=0.82),
            N4BerthStatus(berth_id="SPRBAQ-02", berth_name="Muelle 2 Multipropósito Barranquilla",
                          is_occupied=False, occupancy_pct=0.45),
            N4BerthStatus(berth_id="SPRC-01", berth_name="Muelle Contecar Cartagena",
                          vessel_name="INDUSTRIAL ACE", is_occupied=True, occupancy_pct=0.91),
            N4BerthStatus(berth_id="SPRC-02", berth_name="Muelle SPRC Cartagena",
                          is_occupied=False, occupancy_pct=0.38),
            N4BerthStatus(berth_id="SPRBUN-01", berth_name="Terminal Buenaventura",
                          vessel_name="BUENAVENTURA STAR", is_occupied=True, occupancy_pct=0.75),
            N4BerthStatus(berth_id="SPSM-01", berth_name="Puerto Santa Marta",
                          vessel_name="SANTA MARTA EXPRESS", is_occupied=True, occupancy_pct=0.68),
        ]


# Instancia global
n4_adapter = N4Adapter()
