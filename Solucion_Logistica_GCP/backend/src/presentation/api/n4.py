# ==============================================================================
# ARCHIVO: n4.py — API ENDPOINT NAVIS N4 TOS PORT-MAS v3.0
# CONTIENE: ROUTERS FASTAPI PARA CONSULTA E INGESTA DE DATOS DEL SISTEMA N4
# SIRVE PARA: EXPONER CONTENEDORES, MUELLES Y PARSEO DE XML EDI DESDE NAVIS N4
# ==============================================================================
from fastapi import APIRouter, HTTPException, Request
from infrastructure.port_data.n4_adapter import n4_adapter

router = APIRouter(prefix="/api/n4", tags=["n4"])


@router.get("/containers")
async def get_containers():
    return {"containers": n4_adapter.get_containers(), "source": n4_adapter.mode}


@router.post("/ingest")
async def ingest_xml(body: dict):
    xml = body.get("xml", "")
    if not xml:
        raise HTTPException(status_code=400, detail="Campo 'xml' requerido")
    containers = n4_adapter.get_containers(xml_payload=xml)
    return {"parsed": len(containers), "containers": containers}


@router.post("/upload-file")
async def upload_file(request: Request):
    body_bytes = await request.body()
    xml = body_bytes.decode("utf-8", errors="ignore")
    if not xml.strip():
        raise HTTPException(status_code=400, detail="Body XML vacío")
    containers = n4_adapter.get_containers(xml_payload=xml)
    return {"status": "ok", "parsed": len(containers), "containers": containers}


@router.get("/berths")
async def get_berths():
    return {"berths": [b.model_dump() for b in n4_adapter.get_berth_status()]}
