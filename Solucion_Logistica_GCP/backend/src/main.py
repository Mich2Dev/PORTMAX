# ==============================================================================
# ARCHIVO: main.py — PUNTO DE ENTRADA PRINCIPAL PORT-MAS v4.0
# ==============================================================================
import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from infrastructure.database.models import init_db
from infrastructure.ais.ais_service import ais_service
from infrastructure.external.standardization import StandardizationService
from application.config_service import get_ais_mode, _load as load_config
from infrastructure.port_data.vessel_simulator import vessel_simulator
from infrastructure.port_data.demo_vessels import DEMO_VESSELS_DATA

from presentation.api.vessels       import router as vessels_router
from presentation.api.audit         import router as audit_router
from presentation.api.n4            import router as n4_router
from presentation.api.config        import router as config_router
from presentation.api.history       import router as history_router
from presentation.api.explainability import router as explainability_router
from presentation.api.validation    import router as validation_router

app = FastAPI(
    title="PORT-MAS v4.0 - ARHIA Governed Edition",
    version="4.0.0",
    description="Port Multi-Agent System governed by ARHIA v11.1",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vessels_router)
app.include_router(audit_router)
app.include_router(n4_router)
app.include_router(config_router)
app.include_router(history_router)
app.include_router(explainability_router)
app.include_router(validation_router)

init_db()
StandardizationService()


@app.on_event("startup")
async def startup_event():
    ais_service.start()
    mode = get_ais_mode()
    print(f"--- [SISTEMA] --- Modo: {mode.upper()}")

    if mode == "demo":
        try:
            config      = load_config()
            demo_config = config.get("DEMO_VESSELS", {})

            if demo_config.get("enable_movement_simulation", False):

                def on_vessel_enters_port(port_code: str, vessel: dict):
                    """Auditoría automática cuando un barco entra al puerto."""
                    import asyncio
                    from presentation.api.audit import audit_port, audit_vessel, PortAuditRequest, AuditRequest

                    port_names = {
                        "BAQ": "Barranquilla", "CTG": "Cartagena",
                        "SMR": "Santa Marta",  "BUN": "Buenaventura",
                        "MIA": "Miami",        "RTM": "Rotterdam",
                        "SHA": "Shanghai",     "SIN": "Singapore",
                    }
                    port_name    = port_names.get(port_code, port_code)
                    country_code = "CO" if port_code in ["BAQ", "CTG", "SMR", "BUN"] else ""

                    async def run_audit():
                        try:
                            vessels_in_zone = [
                                v for v in vessel_simulator.get_vessels()
                                if v.get("port_node") == port_code
                            ]
                            await audit_vessel(AuditRequest(
                                vessel_id=vessel["id"],
                                vessel_name=vessel["name"],
                                dnd_current=vessel.get("dnd_daily_potential", 0.0),
                                vessel_speed=vessel.get("speed", 0.0),
                                port_node=port_code,
                            ), _=None)
                            await audit_port(PortAuditRequest(
                                port_code=port_code,
                                port_name=port_name,
                                country_code=country_code,
                                vessels_in_zone=vessels_in_zone,
                            ), _=None)
                            print(f"[AUTO-AUDIT] {vessel['name']} → {port_code} OK")
                        except Exception as e:
                            print(f"[AUTO-AUDIT] Error: {e}")

                    try:
                        asyncio.get_event_loop().create_task(run_audit())
                    except Exception:
                        pass

                vessel_simulator.set_port_entry_callback(on_vessel_enters_port)
                vessel_simulator.load_vessels(DEMO_VESSELS_DATA)
                vessel_simulator.start()
                print(f"--- [SISTEMA] --- Simulador activado: {len(DEMO_VESSELS_DATA)} barcos")
            else:
                print("--- [SISTEMA] --- Simulación desactivada (enable_movement_simulation=false)")
        except Exception as e:
            print(f"--- [SISTEMA] --- Error iniciando simulador: {e}")
            import traceback; traceback.print_exc()


@app.on_event("shutdown")
def shutdown_event():
    ais_service.stop()
    vessel_simulator.stop()


@app.get("/health")
async def health():
    return {"status": "ok", "version": "v4.0"}


@app.get("/")
async def root():
    return {
        "status":   "online",
        "version":  "v4.0",
        "edition":  "ARHIA Governed Edition",
        "ais_mode": get_ais_mode(),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
