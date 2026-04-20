# ==============================================================================
# ARCHIVO: models.py — MODELOS DE BASE DE DATOS SQLALCHEMY PORT-MAS v3.0
# COMPATIBLE CON MySQL (XAMPP) Y SQLite
# ==============================================================================
from sqlalchemy import create_engine, Column, String, Float, DateTime, Boolean, ForeignKey, Integer, Text, Date, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./port_mas_local.db")

# Para MySQL: deshabilitar pool_pre_ping en SQLite
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Longitudes estándar para MySQL
ID   = 64    # IDs y hashes
S    = 128   # Strings cortos (nombres, códigos)
M    = 255   # Strings medios (paths, labels)


class ContainerRecord(Base):
    __tablename__ = "container_records"

    id              = Column(String(ID),  primary_key=True, index=True)
    vessel_name     = Column(String(S),   index=True)
    mmsi            = Column(String(20),  index=True, nullable=True)
    port_node       = Column(String(20),  index=True)
    raw_description = Column(Text)
    hs_code         = Column(String(20),  index=True)
    ciiu_code       = Column(String(20),  nullable=True)
    validation_check= Column(String(20),  nullable=True)
    evidence_tokens = Column(JSON,        nullable=True)
    reason          = Column(Text,        nullable=True)
    risk_score      = Column(Float,       index=True)
    vessel_speed    = Column(Float)
    is_holding      = Column(Boolean,     default=False, index=True)
    eta             = Column(DateTime,    nullable=True)
    eta_deviation   = Column(Float,       nullable=True)
    dnd_daily_potential  = Column(Float)
    dnd_monthly_potential= Column(Float)
    financial_savings    = Column(Float,  default=0.0)
    owner_size      = Column(String(20),  nullable=True)
    dwell_class     = Column(String(20),  nullable=True)
    is_human_verified= Column(Boolean,   default=False)
    current_agent   = Column(String(20))
    is_complete     = Column(Boolean,     default=False)
    status          = Column(String(20),  index=True)
    anomaly_details = Column(Text,        nullable=True)
    audit_trail     = Column(JSON)
    step_snapshots  = Column(JSON,        nullable=True)
    signature_ecdsa = Column(Text,        nullable=True)
    created_at      = Column(DateTime,    default=datetime.datetime.utcnow, index=True)
    updated_at      = Column(DateTime,    default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    edi_events       = relationship("EDIEvent",       back_populates="container", cascade="all, delete-orphan")
    agent_executions = relationship("AgentExecution", back_populates="container", cascade="all, delete-orphan")
    hil_triggers     = relationship("HILTrigger",     back_populates="container", cascade="all, delete-orphan")


class Vessel(Base):
    __tablename__ = "vessels"

    mmsi        = Column(String(20),  primary_key=True)
    name        = Column(String(S),   index=True)
    imo         = Column(String(20),  nullable=True, index=True)
    vessel_type = Column(String(S),   nullable=True)
    flag        = Column(String(10),  nullable=True)
    last_lat    = Column(Float)
    last_lon    = Column(Float)
    last_sog    = Column(Float)
    last_cog    = Column(Float)
    port_node   = Column(String(20),  index=True)
    eta         = Column(DateTime,    nullable=True)
    last_seen   = Column(DateTime,    default=datetime.datetime.utcnow, index=True)
    total_visits    = Column(Integer, default=1)
    avg_dwell_time  = Column(Float,   nullable=True)


class EDIEvent(Base):
    __tablename__ = "edi_events"

    id           = Column(String(ID), primary_key=True)
    container_id = Column(String(ID), ForeignKey('container_records.id'), index=True)
    event_type   = Column(String(10), index=True)
    event_timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    mae_prediction  = Column(Float)
    dnd_projection  = Column(Float)
    confidence      = Column(Float)
    source          = Column(String(S))
    notes           = Column(Text, nullable=True)
    container       = relationship("ContainerRecord", back_populates="edi_events")


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id           = Column(String(ID), primary_key=True)
    container_id = Column(String(ID), ForeignKey('container_records.id'), index=True)
    agent_name   = Column(String(20), index=True)
    input_state  = Column(JSON)
    output_state = Column(JSON)
    execution_time_ms = Column(Float)
    success      = Column(Boolean, default=True)
    error_message= Column(Text,    nullable=True)
    timestamp    = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    signature_ecdsa = Column(Text, nullable=True)
    container    = relationship("ContainerRecord", back_populates="agent_executions")


class HILTrigger(Base):
    __tablename__ = "hil_triggers"

    id           = Column(String(ID), primary_key=True)
    container_id = Column(String(ID), ForeignKey('container_records.id'), index=True)
    trigger_type = Column(String(S),  index=True)
    trigger_reason = Column(Text)
    severity     = Column(String(20))
    is_resolved  = Column(Boolean, default=False, index=True)
    resolved_by  = Column(String(S),  nullable=True)
    resolved_at  = Column(DateTime,   nullable=True)
    resolution_notes = Column(Text,   nullable=True)
    created_at   = Column(DateTime,   default=datetime.datetime.utcnow, index=True)
    container    = relationship("ContainerRecord", back_populates="hil_triggers")


class PortNodeStatus(Base):
    __tablename__ = "port_status"

    port_id      = Column(String(10), primary_key=True)
    teus_capacity= Column(Integer)
    teus_current = Column(Integer)
    teus_available = Column(Integer)
    occupancy_percent = Column(Float, index=True)
    alert_threshold_70pct  = Column(Boolean, default=False, index=True)
    evacuation_plan_active = Column(Boolean, default=False)
    containers_in_today    = Column(Integer, default=0)
    containers_out_today   = Column(Integer, default=0)
    avg_dwell_time = Column(Float, nullable=True)
    last_update  = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class VigiaReport(Base):
    __tablename__ = "vigia_reports"

    id          = Column(String(ID), primary_key=True)
    report_date = Column(Date,       index=True)
    port_id     = Column(String(10), index=True)
    containers_in  = Column(Integer)
    containers_out = Column(Integer)
    occupancy_percent = Column(Float)
    compliance_status = Column(String(20))
    report_json = Column(JSON)
    report_pdf_path = Column(String(M), nullable=True)
    signature_ecdsa = Column(Text)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)
    submitted_by = Column(String(S), nullable=True)


class StandardizationCache(Base):
    __tablename__ = "standardization_cache"

    id            = Column(String(ID), primary_key=True)
    raw_text_hash = Column(String(ID), unique=True, index=True)
    raw_text      = Column(Text)
    hs_code       = Column(String(20), index=True)
    ciiu_code     = Column(String(20), nullable=True)
    validation_check = Column(String(20))
    evidence_tokens  = Column(JSON,   nullable=True)
    reason           = Column(Text,   nullable=True)
    confidence_score = Column(Float)
    created_at  = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    last_used   = Column(DateTime, default=datetime.datetime.utcnow)
    use_count   = Column(Integer,  default=1)
    expires_at  = Column(DateTime, index=True)


# ============================================================================
# TABLA 9: AUDIT LOG — REGISTRO UNIFICADO DE TODAS LAS AUDITORÍAS ARHIA
# Garantiza trazabilidad completa: cada auditoría (barco o puerto) queda
# registrada con su resultado, firma y PDF para consulta histórica.
# ============================================================================
class AuditLog(Base):
    """Ledger unificado de auditorías ARHIA — barcos y puertos."""
    __tablename__ = "audit_log"

    id           = Column(String(ID),  primary_key=True, index=True)  # AUDIT-{uuid}
    audit_type   = Column(String(10),  index=True)   # 'VESSEL' | 'PORT'
    subject_id   = Column(String(S),   index=True)   # vessel_id o port_code
    subject_name = Column(String(S),   index=True)   # nombre del barco o puerto
    port_node    = Column(String(20),  index=True, nullable=True)

    # Resultado del pipeline
    risk_score   = Column(Float,       index=True)
    risk_level   = Column(String(20))               # LOW/MEDIUM/HIGH/CRITICAL
    dnd_daily    = Column(Float)
    dnd_monthly  = Column(Float)
    savings      = Column(Float,       default=0.0)

    # Trazabilidad de datos (NUEVO)
    data_mode    = Column(String(10),  default='unknown')  # 'demo' | 'live'
    data_source  = Column(String(100), nullable=True)      # 'AISStream.io' | 'Simulador PORT-MAS'
    calculation_method = Column(Text,  nullable=True)      # Fórmulas y algoritmos usados
    timestamp_utc = Column(DateTime,   nullable=True)      # Timestamp UTC del análisis
    timestamp_local = Column(String(50), nullable=True)    # Timestamp local (COT)
    
    # Trazabilidad
    audit_trail  = Column(JSON)                     # lista de eventos
    full_result  = Column(JSON)                     # resultado completo del pipeline
    signature    = Column(Text,        nullable=True)  # firma ECDSA del GOV
    hash_sha256  = Column(String(M),   nullable=True)  # hash de integridad

    # Estado
    is_human_verified = Column(Boolean, default=False)
    autonomy_level    = Column(Integer, default=2)
    status       = Column(String(20),  index=True, default='COMPLETED')
    berth_assignment  = Column(String(50), nullable=True)   # Muelle asignado por BAN

    # Timestamps
    created_at   = Column(DateTime, default=datetime.datetime.utcnow, index=True)


def init_db():
    Base.metadata.create_all(bind=engine)
    # Migraciones automáticas — agregar columnas nuevas si no existen
    _run_migrations()
    db_type = "MySQL" if "mysql" in DATABASE_URL else "SQLite"
    print(f"✅ Base de datos inicializada ({db_type}) con 9 tablas:")
    for i, t in enumerate(["container_records","vessels","edi_events","agent_executions",
                            "hil_triggers","port_status","vigia_reports","standardization_cache",
                            "audit_log"], 1):
        print(f"   {i}. {t}")


def _run_migrations():
    """Aplica migraciones incrementales — agrega columnas nuevas sin perder datos."""
    migrations = [
        ("audit_log",  "berth_assignment",     "VARCHAR(50)"),
        ("audit_log",  "data_mode",            "VARCHAR(10)"),
        ("audit_log",  "data_source",          "VARCHAR(100)"),
        ("audit_log",  "calculation_method",   "TEXT"),
        ("audit_log",  "timestamp_utc",        "DATETIME"),
        ("audit_log",  "timestamp_local",      "VARCHAR(50)"),
    ]
    from sqlalchemy import text
    with engine.connect() as conn:
        for table, column, col_type in migrations:
            try:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                conn.commit()
                print(f"   ✚ Migración: {table}.{column} agregada")
            except Exception:
                pass  # Columna ya existe — ignorar
