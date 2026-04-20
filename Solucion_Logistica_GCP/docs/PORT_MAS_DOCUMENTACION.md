# PORT-MAS v4.0 — Documentación Completa
**ARHIA Governed Edition** | Estándar ARHIA v11.1 | Abril 2026

---

## 1. QUÉ ES EL SISTEMA

PORT-MAS es un dashboard de gobernanza portuaria con IA que:

- Recibe posiciones de barcos en tiempo real vía satélite AIS (aisstream.io)
- Detecta barcos en riesgo de multa DnD (Detention & Demurrage)
- Ejecuta un pipeline de 6 agentes de IA gobernados por 9 políticas ARHIA
- Persiste cada decisión con firma criptográfica ECDSA P-256
- Cumple con el Decreto 659/2024, UNCTAD Artículo 7.2 y estándares COPAL

**DnD (Detention & Demurrage):** multas que se cobran cuando un contenedor permanece en el puerto más tiempo del permitido (demurrage) o no se devuelve a la naviera a tiempo (detention). Tarifa base: $205 USD/día ($130 demurrage + $75 detention).

---

## 2. ARQUITECTURA

```
┌─────────────────────────────────────────────────────────┐
│              FRONTEND  http://localhost:3000             │
│  HTML5 + CSS3 + JavaScript Vanilla + MapLibre GL JS     │
└─────────────────────────────────────────────────────────┘
                         ↓ HTTP/REST
┌─────────────────────────────────────────────────────────┐
│              BACKEND   http://localhost:8080             │
│  Python 3.11 · FastAPI · Uvicorn · SQLAlchemy           │
│  Cryptography ECDSA P-256 · LangGraph                   │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                  SERVICIOS EXTERNOS                      │
│  AISStream.io (WebSocket) — posiciones satelitales      │
│  SQLite (local) o MySQL 8.0 — persistencia              │
│  Gemini AI — clasificación HS-6 (futuro)                │
└─────────────────────────────────────────────────────────┘
```

### Estructura de directorios

```
Solucion_Logistica_GCP/
├── backend/
│   ├── Dockerfile
│   ├── src/
│   │   ├── main.py                          ← Punto de entrada FastAPI
│   │   ├── application/
│   │   │   ├── agents/
│   │   │   │   ├── port_mas_graph.py        ← SAE + RAD (LangGraph)
│   │   │   │   ├── hil_agent.py             ← Human-in-the-Loop
│   │   │   │   ├── ban_agent.py             ← Berth Negotiator
│   │   │   │   ├── cfo_agent.py             ← Cost & Financial Officer
│   │   │   │   ├── gov_agent.py             ← Governance + ECDSA
│   │   │   │   ├── predictive_analysis.py   ← Pipeline completo
│   │   │   │   ├── explainability.py        ← Explicabilidad de decisiones
│   │   │   │   └── schemas.py               ← ContainerState TypedDict
│   │   │   ├── validation/
│   │   │   │   ├── coherence_validator.py   ← Validador lógico
│   │   │   │   └── validation_logger.py     ← Logger de validaciones
│   │   │   ├── config_service.py            ← Lee/escribe config.json
│   │   │   └── arhia_config_service.py      ← Config ARHIA por jurisdicción
│   │   ├── infrastructure/
│   │   │   ├── ais/
│   │   │   │   └── ais_service.py           ← WebSocket AISStream.io
│   │   │   ├── database/
│   │   │   │   └── models.py                ← SQLAlchemy ORM (9 tablas)
│   │   │   ├── external/
│   │   │   │   ├── arhia_policy_engine.py   ← 9 políticas OPA/Rego
│   │   │   │   ├── jurisdiction_service.py  ← Marco regulatorio por puerto
│   │   │   │   ├── pdf_generator.py         ← Certificados PDF (reportlab)
│   │   │   │   ├── real_regulations.py      ← Decreto 659, UNCTAD, COPAL
│   │   │   │   ├── standardization.py       ← Clasificación HS-6
│   │   │   │   └── vigia_exporter.py        ← Reportes VIGÍA
│   │   │   └── port_data/
│   │   │       ├── demo_vessels.py          ← 53 barcos de demostración
│   │   │       ├── n4_adapter.py            ← Adaptador N4 Navis TOS
│   │   │       └── vessel_simulator.py      ← Simulador de movimiento
│   │   └── presentation/
│   │       └── api/
│   │           ├── vessels.py               ← GET /api/vessels
│   │           ├── audit.py                 ← POST /api/audit-vessel/port
│   │           ├── auth.py                  ← Autenticación X-API-Key
│   │           ├── config.py                ← GET/POST /api/config
│   │           ├── explainability.py        ← GET /api/explainability
│   │           ├── history.py               ← GET /api/history
│   │           ├── n4.py                    ← GET /api/n4
│   │           ├── validation.py            ← GET /api/validation/status
│   │           └── version.py               ← GET /api/version
│   └── scripts/
│       ├── diagnostics/                     ← Scripts de diagnóstico AIS/BD
│       ├── migrations/                      ← Migraciones de esquema
│       └── test_validation_system.py        ← Pruebas del validador
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── index.html                           ← Dashboard principal
│   ├── agents.html                          ← Vista de agentes
│   ├── history.html / history_v2.html       ← Historial de auditorías
│   ├── atk_gauge.html                       ← Tacómetro ATK
│   └── src/
│       ├── js/
│       │   ├── dashboard.js                 ← Lógica del mapa + filtros
│       │   ├── agents-panel.js              ← Agentic Hub
│       │   ├── atk-panel.js                 ← ATK Tower
│       │   ├── arhia_hfl.js                 ← ARHIA HFL panel
│       │   └── ports-data.js                ← 30+ puertos globales
│       ├── css/
│       │   ├── dashboard.css
│       │   ├── agents-panel.css
│       │   ├── atk-panel.css
│       │   └── arhia_hfl.css
│       └── img/
│           └── Buque.png
├── docs/
│   └── PORT_MAS_DOCUMENTACION.md           ← Este archivo
├── config.json                              ← Configuración global
├── .arhia_key.pem                           ← Clave privada ECDSA (auto-generada)
├── .env                                     ← Variables para Docker Compose
├── .dockerignore
├── docker-compose.yml
└── requirements.txt
```

---

## 3. CÓMO CORRER EL SISTEMA

### Con Docker (recomendado)

```bash
# Desde la raíz del proyecto
docker compose up

# Rebuild si cambiaste código
docker compose build && docker compose up
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8080
- Swagger UI: http://localhost:8080/docs

### Sin Docker (desarrollo local)

```bash
# Terminal 1 — Backend
cd backend/src
python -m uvicorn main:app --host 0.0.0.0 --port 8080 --reload

# Terminal 2 — Frontend
cd frontend
python -m http.server 3000
```

Requiere Python 3.11+ y `pip install -r requirements.txt` desde la raíz.

---

## 4. CONFIGURACIÓN

### config.json (raíz del proyecto)

```json
{
  "AIS_MODE": "demo",          // "live" = satélite real | "demo" = 53 barcos simulados
  "AIS_API_KEY": "...",        // Clave aisstream.io — https://aisstream.io/account
  "AUTONOMY_LEVEL": 2,         // 1=Monitor | 2=Recommend | 3=Delegate | 4=Autonomous
  "OPERATOR_API_KEY": "...",   // Clave para endpoints protegidos — NO compartir
  "DND_RATE": {
    "demurrage_per_day_usd": 130,
    "detention_per_day_usd": 75
  },
  "DEMO_VESSELS": {
    "enable_movement_simulation": true,
    "speed_multiplier": 4.0,
    "update_interval_seconds": 2
  }
}
```

### .env (para Docker Compose)

```
GEMINI_API_KEY=tu_clave_gemini
```

### Base de datos

Por defecto usa SQLite (`port_mas_local.db`). Para MySQL:
```
DATABASE_URL=mysql+pymysql://usuario:password@host:3306/portmas_db
```

---

## 5. PIPELINE DE 6 AGENTES ARHIA

Flujo secuencial: **SAE → RAD → HIL → BAN → CFO → GOV**

| Agente | Nombre | Función |
|--------|--------|---------|
| **SAE** | Standardization Engine | Clasifica carga en código HS-6 desde descripción del Bill of Lading |
| **RAD** | Risk & Anomaly Detector | Detecta holding patterns (SOG < 0.5 kn), calcula risk_score 0-1 |
| **HIL** | Human-in-the-Loop | Pausa el pipeline según nivel de autonomía configurado |
| **BAN** | Berth Negotiator | Verifica cumplimiento Decreto 659/2024, alerta si ocupación > 70% |
| **CFO** | Cost & Financial Officer | Calcula DnD proyectado y ahorro por intervención ARHIA (25%) |
| **GOV** | Governance Node | Firma ECDSA P-256, hash SHA-256, persiste en BD, emite reporte VIGÍA |

### Lógica de riesgo RAD

```
SOG < 0.5 kn  → risk += 0.55  (holding pattern — acumulando multa)
SOG < 2.0 kn  → risk += 0.30  (movimiento muy lento)
SOG < 5.0 kn  → risk += 0.10  (maniobra o fondeo)
SOG ≥ 5.0 kn  → risk += 0.05  (tránsito normal)
Puerto CO     → risk += 0.20  (mayor exposición DnD)
Sin nombre    → risk += 0.10  (anomalía AIS)
```

### Niveles de autonomía HIL

| Nivel | Nombre | Comportamiento |
|-------|--------|----------------|
| L1 | MONITOR | Siempre pausa — solo alerta, humano decide todo |
| L2 | RECOMMEND | Pausa si riesgo > 0.3 — sistema propone, humano aprueba |
| L3 | DELEGATE | Pausa si riesgo > 0.7 — sistema actúa, humano puede revertir |
| L4 | AUTONOMOUS | Pausa si riesgo > 0.9 — sistema actúa solo en riesgo extremo |

---

## 6. 9 POLÍTICAS ARHIA

| Política | Qué gobierna |
|----------|-------------|
| POL-1 | Cache freshness — predicciones válidas máx 15 min |
| POL-2 | Autonomy governance — nivel = f(VaR, confiabilidad, jurisdicción) |
| POL-3 | Event retention — retención mínima 365 días, solo append |
| POL-4 | VaR confidence — nivel de confianza por jurisdicción y tipo de carga |
| POL-5 | Decommitment auth — autorización solo si micro_penalty < var_delta |
| POL-M1 | Decreto 659/2024 — tiempos máximos de permanencia |
| POL-M2 | Carrier standards — calificación de transportistas |
| POL-M3 | Gain-share audit — trazabilidad de cálculos gain-share |
| POL-M4 | Jurisdictional ceiling — techo de autonomía por terminal |

### Jurisdicciones configuradas

| Código | Puerto | Autonomía máx | Fase |
|--------|--------|---------------|------|
| SPRBAQ | Sociedad Portuaria Regional Barranquilla | L2 | Pilot |
| SPRC | Sociedad Portuaria Regional Cartagena | L3 | Production |
| SPRBUN | Sociedad Portuaria Regional Buenaventura | L2 | Pilot |
| SPSM | Sociedad Portuaria Santa Marta | L2 | Pilot |
| TCBUEN | Terminal Contenedores Buenaventura | L2 | Pilot |

---

## 7. APIs Y ENDPOINTS

### Públicos (sin autenticación)

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/` | Info del sistema |
| GET | `/api/vessels` | Lista de barcos (`?port_filter=BAQ`) |
| GET | `/api/vessels/trails` | Trayectorias GeoJSON (`?port_node=BAQ`) |
| GET | `/api/vessels/status` | Estado del stream AIS |
| GET | `/api/mode` | Modo actual live/demo |
| GET | `/api/config` | Configuración pública |
| GET | `/api/validation/status` | Estado de coherencia y calidad |
| GET | `/api/history` | Historial de auditorías |
| GET | `/api/version` | Versión y estado ARHIA |

### Protegidos (requieren `X-API-Key: <OPERATOR_API_KEY>`)

| Método | Endpoint | Body |
|--------|----------|------|
| POST | `/api/audit-vessel` | `{vessel_id, vessel_name, dnd_current, vessel_speed}` |
| POST | `/api/audit-port` | `{port_code, port_name, country_code, vessels_in_zone}` |
| POST | `/api/audit-vessel/pdf` | Mismo que audit-vessel |
| POST | `/api/audit-port/pdf` | Mismo que audit-port |
| POST | `/api/mode` | `{mode: "live" | "demo"}` |
| POST | `/api/autonomy` | `{level: 1|2|3|4}` |
| POST | `/api/validation/test-port` | Probar validación de datos de puerto |
| POST | `/api/validation/test-vessel` | Probar validación de datos de barco |

### Ejemplo de auditoría

```bash
curl -X POST http://localhost:8080/api/audit-vessel \
  -H "Content-Type: application/json" \
  -H "X-API-Key: 7c7a7880bdaac88980eb8b1ede62b6d083c0ecb86e13336ce395ecc903b3e5a4" \
  -d '{"vessel_id": "258528210", "vessel_name": "MARIA", "dnd_current": 112.75, "vessel_speed": 0.0}'
```

---

## 8. BASE DE DATOS (9 tablas)

Creadas automáticamente al arrancar el backend vía SQLAlchemy.

| Tabla | Contenido |
|-------|-----------|
| `container_records` | Auditorías completas de barcos con firma ECDSA |
| `vessels` | Barcos activos en el sistema |
| `edi_events` | Ciclo aduanero (IN→CR→CP→OUT) |
| `agent_executions` | I/O de cada agente por auditoría |
| `hil_triggers` | Pausas humanas con decisión y analista |
| `port_status` | Estado de puertos (ocupación, capacidad) |
| `vigia_reports` | Reportes VIGÍA (Res. 1059) |
| `standardization_cache` | Cache de clasificaciones HS-6 |
| `audit_log` | Ledger unificado de todas las auditorías |

---

## 9. SISTEMA DE VALIDACIÓN DE COHERENCIA

Resuelve el bug crítico donde el sistema mostraba 40% de ocupación con 0 barcos.

### Reglas implementadas

```python
# 0 barcos = 0% ocupación (siempre)
if total_vessels == 0 and occupancy_pct > 0:
    corrections['occupancy_pct'] = 0.0

# 0 barcos = 0 DnD
if total_vessels == 0 and dnd_total_daily > 0:
    corrections['dnd_total_daily'] = 0.0

# Conteos consistentes
if holding_vessels > total_vessels:
    corrections['holding_vessels'] = total_vessels

# Velocidades físicamente posibles
if speed < 0:
    corrections['speed'] = 0.0

# risk_score en rango válido
if risk_score > 1.0:
    corrections['risk_score'] = 1.0
```

### Monitoreo

```bash
# Estado en tiempo real
curl http://localhost:8080/api/validation/status

# Log de validaciones
tail -f logs/validation_coherence.log

# Pruebas automatizadas
python backend/scripts/test_validation_system.py
```

---

## 10. SEGURIDAD

- Endpoints de lectura son públicos
- Endpoints de escritura requieren `X-API-Key` en el header
- Clave privada ECDSA en `.arhia_key.pem` — auto-generada, NO subir a git
- En producción: usar GCP Secret Manager para las API keys
- CORS configurado con `allow_origins=["*"]` — restringir en producción

---

## 11. DESPLIEGUE DOCKER

```bash
# Levantar todo (backend + frontend + SQLite)
docker compose up -d

# Ver logs
docker compose logs -f backend

# Parar
docker compose down

# Rebuild completo
docker compose build --no-cache && docker compose up -d
```

El `config.json` se monta en `/config.json` dentro del contenedor (escribible — el sistema lo modifica al cambiar modo/autonomía).

La clave ECDSA se monta en `/.arhia_key.pem` para persistir entre reinicios.

---

## 12. FUENTES DE DATOS

| Dato | Fuente actual | Fuente en producción |
|------|--------------|---------------------|
| Posición de barcos | AISStream.io WebSocket (real) | Mismo |
| Descripción de carga | Hardcodeado en `audit.py` | N4 Navis TOS vía XML EDI |
| Ocupación del puerto | Calculada desde barcos activos | N4 Navis TOS |
| Tarifas DnD | `config.json` — Maersk Colombia 2026 | Mismo, actualizar periódicamente |
| Ciclo aduanero EDI | Simulado | Webhook DIAN MUISCA (IN→CR→CP→OUT) |

---

## 13. PENDIENTE PARA PRODUCCIÓN

**Crítico:**
- Deploy a Cloud Run (GCP) — actualmente depende de máquina local
- HIL con pantalla real de aprobación para el analista en L2
- Conectar N4 Navis para datos de carga reales
- Webhook EDI DIAN MUISCA para ciclo aduanero real
- Restringir CORS a dominio de producción

**Importante:**
- Tests unitarios (actualmente solo `test_validation_system.py`)
- Logging estructurado (actualmente `print()` + validation logs)
- Secret Manager GCP para API keys
- Reportes VIGÍA en PDF completos

**Nice to have:**
- Notificaciones push cuando barco entra en zona de riesgo
- ETA calculado para barcos entrantes
- Más variables de riesgo en RAD (tipo de carga, historial, clima)

---

## 14. GLOSARIO

| Término | Definición |
|---------|-----------|
| AIS | Automatic Identification System — sistema satelital de identificación de barcos |
| ARHIA | Autonomous Risk & Harbor Intelligence Architecture — estándar de gobernanza |
| COG | Course Over Ground — rumbo del barco en grados |
| DnD | Detention & Demurrage — multas por demora portuaria |
| ECDSA | Elliptic Curve Digital Signature Algorithm — firma criptográfica P-256 |
| Holding Pattern | Barco con SOG < 0.5 kn — estático, acumulando multa |
| HS Code | Harmonized System Code — código de clasificación de mercancías (6 dígitos) |
| MMSI | Maritime Mobile Service Identity — identificador único del barco |
| SOG | Speed Over Ground — velocidad del barco en nudos |
| TOS | Terminal Operating System — software de gestión del terminal (Navis N4) |
| VIGÍA | Sistema de reporte de Supertransporte — reporte diario obligatorio |
| VaR | Value at Risk — exposición financiera máxima proyectada |
