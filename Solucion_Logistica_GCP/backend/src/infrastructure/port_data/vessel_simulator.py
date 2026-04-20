# ==============================================================================
# ARCHIVO: vessel_simulator.py — SIMULADOR DE MOVIMIENTO DE BARCOS
# CONTIENE: LÓGICA PARA MOVER BARCOS EN TIEMPO REAL EN MODO DEMO
# SIRVE PARA: SIMULAR BARCOS ACERCÁNDOSE A PUERTOS DESDE AFUERA
# ==============================================================================
import math
import time
from typing import Dict, List, Tuple, Callable, Optional
from datetime import datetime
import pytz
import threading
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).parent.parent.parent.parent.parent / "config.json"

# Zona horaria de Colombia
COLOMBIA_TZ = pytz.timezone('America/Bogota')

class VesselSimulator:
    """Simula movimiento de barcos en tiempo real para modo DEMO."""
    
    def __init__(self):
        self.vessels: Dict[str, dict] = {}
        self.vessels_in_port: Dict[str, set] = {}  # Tracking de barcos por puerto
        self.is_running = False
        self._thread = None
        self.speed_multiplier = 1.0
        self.update_interval = 2  # segundos entre actualizaciones
        self.on_vessel_enters_port: Optional[Callable] = None  # Callback para auditoría
        
        # Puertos con sus coordenadas centrales
        self.port_centers = {
            "BAQ": (11.106, -74.851),
            "CTG": (10.318, -75.538),
            "SMR": (11.238, -74.208),
            "BUN": (3.872, -77.068),
            "MIA": (25.775, -80.165),
            "RTM": (51.905, 4.485),
            "SHA": (31.235, 121.505),
            "SIN": (1.265, 103.825),
        }
        
        # Inicializar tracking de barcos en puerto
        for port in self.port_centers.keys():
            self.vessels_in_port[port] = set()
        
        self._load_config()
    
    def _load_config(self):
        """Carga configuración desde config.json."""
        try:
            with open(CONFIG_PATH) as f:
                config = json.load(f)
                demo_config = config.get("DEMO_VESSELS", {})
                self.speed_multiplier = demo_config.get("speed_multiplier", 1.0)
                self.update_interval = demo_config.get("update_interval_seconds", 2)
        except Exception as e:
            print(f"[SIMULATOR] Error cargando config: {e}")
    
    def load_vessels(self, vessels_data: List[dict]):
        """Carga los barcos iniciales y configura sus trayectorias."""
        for vessel in vessels_data:
            vessel_id = vessel["id"]
            
            # Clonar el barco
            self.vessels[vessel_id] = vessel.copy()
            
            # TODOS los barcos vienen desde afuera hacia el puerto
            port_node = vessel.get("port_node", "")
            if port_node in self.port_centers:
                center_lat, center_lon = self.port_centers[port_node]
                course = vessel["course"]
                
                # Guardar la velocidad objetivo (la que tendrá cuando llegue al puerto)
                target_speed = vessel["speed"]
                self.vessels[vessel_id]["target_speed"] = target_speed
                
                # TODOS los barcos empiezan navegando a velocidad alta (en tránsito)
                # Simula que vienen navegando normalmente hacia el puerto
                transit_speed = max(12.0, target_speed)  # Mínimo 12 kn en tránsito
                self.vessels[vessel_id]["speed"] = transit_speed
                
                # Calcular posición inicial AFUERA del puerto
                # Distancia según velocidad objetivo (no la de tránsito)
                if target_speed > 10.0:
                    distance_deg = 1.2  # ~120km (barcos rápidos)
                elif target_speed > 5.0:
                    distance_deg = 0.8  # ~80km (barcos normales)
                elif target_speed > 0.5:
                    distance_deg = 0.4  # ~40km (barcos lentos)
                else:
                    distance_deg = 0.2  # ~20km (barcos que se detendrán)
                
                rad_course = math.radians(course)
                
                # Posición inicial (opuesta al rumbo para que venga hacia el puerto)
                start_lat = center_lat - (distance_deg * math.cos(rad_course))
                start_lon = center_lon - (distance_deg * math.sin(rad_course))
                
                self.vessels[vessel_id]["lat"] = start_lat
                self.vessels[vessel_id]["lon"] = start_lon
                self.vessels[vessel_id]["target_lat"] = center_lat
                self.vessels[vessel_id]["target_lon"] = center_lon
                self.vessels[vessel_id]["is_approaching"] = True
                self.vessels[vessel_id]["original_speed"] = target_speed
                self.vessels[vessel_id]["in_port_ticks"]  = 0
                self.vessels[vessel_id]["port_wait_ticks"] = 20
                
                print(f"[SIMULATOR] {vessel['name'][:20]:20s} | Tránsito: {transit_speed:5.1f} kn → Puerto: {target_speed:5.1f} kn | Distancia: {distance_deg*111:.0f}km")
            else:
                # Barcos sin puerto asignado (no deberían existir en DEMO)
                self.vessels[vessel_id]["target_lat"] = vessel["lat"]
                self.vessels[vessel_id]["target_lon"] = vessel["lon"]
                self.vessels[vessel_id]["is_approaching"] = False
                self.vessels[vessel_id]["original_speed"] = vessel["speed"]
                self.vessels[vessel_id]["target_speed"] = vessel["speed"]
    
    def _reset_vessel_to_transit(self, vessel_id: str):
        """Reinicia un barco desde fuera del puerto para que vuelva a acercarse."""
        vessel = self.vessels.get(vessel_id)
        if not vessel:
            return
        port_node = vessel.get("port_node", "")
        if port_node not in self.port_centers:
            return

        center_lat, center_lon = self.port_centers[port_node]
        target_speed = vessel.get("original_speed", vessel.get("target_speed", 5.0))

        # Ángulo de entrada aleatorio para que no vengan todos del mismo lado
        import random
        angle_offset = random.uniform(-60, 60)
        base_course = vessel.get("course", 0)
        new_course = (base_course + angle_offset) % 360

        if target_speed > 10.0:
            distance_deg = 1.2
        elif target_speed > 5.0:
            distance_deg = 0.8
        elif target_speed > 0.5:
            distance_deg = 0.4
        else:
            distance_deg = 0.2

        rad_course = math.radians(new_course)
        start_lat = center_lat - (distance_deg * math.cos(rad_course))
        start_lon = center_lon - (distance_deg * math.sin(rad_course))

        vessel["lat"]           = start_lat
        vessel["lon"]           = start_lon
        vessel["course"]        = new_course
        vessel["speed"]         = max(12.0, target_speed)
        vessel["target_speed"]  = target_speed
        vessel["target_lat"]    = center_lat
        vessel["target_lon"]    = center_lon
        vessel["is_approaching"]= True
        vessel["in_port_ticks"] = 0

    def _calculate_new_position(self, vessel: dict) -> Tuple[float, float]:
        """Calcula la nueva posición del barco basado en velocidad y rumbo."""
        lat = vessel["lat"]
        lon = vessel["lon"]
        speed_kn = vessel["speed"] * self.speed_multiplier
        course = vessel["course"]
        
        # Si el barco está parado, no mover
        if speed_kn < 0.1:
            return lat, lon
        
        # Convertir velocidad de nudos a grados por segundo
        # 1 nudo = 1.852 km/h
        # 1 grado lat = ~111 km
        # speed_deg_per_sec = (speed_kn * 1.852) / (111 * 3600)
        speed_deg_per_sec = (speed_kn * 1.852) / (111 * 3600)
        
        # Distancia recorrida en este intervalo
        distance = speed_deg_per_sec * self.update_interval
        
        # Si está acercándose a un puerto, calcular dirección hacia el target
        if vessel.get("is_approaching", False):
            target_lat = vessel.get("target_lat", lat)
            target_lon = vessel.get("target_lon", lon)
            
            # Calcular distancia al target
            dist_to_target = math.sqrt(
                (target_lat - lat)**2 + (target_lon - lon)**2
            )
            
            # Si ya llegó al puerto, esperar unos ticks y luego reiniciar
            if dist_to_target < 0.01:  # ~1km
                vessel["is_approaching"] = False
                target_speed = vessel.get("target_speed", 0.3)
                vessel["speed"] = target_speed
                vessel["in_port_ticks"] = vessel.get("in_port_ticks", 0)
                print(f"[SIMULATOR] ⚓ {vessel.get('name', 'Unknown')[:20]:20s} LLEGÓ AL PUERTO | Velocidad: {vessel['speed']:.1f} kn")
                return lat, lon
            
            # Calcular dirección hacia el target
            angle = math.atan2(target_lon - lon, target_lat - lat)
            new_lat = lat + (distance * math.cos(angle))
            new_lon = lon + (distance * math.sin(angle))
        else:
            # Movimiento normal según rumbo
            rad_course = math.radians(course)
            new_lat = lat + (distance * math.cos(rad_course))
            new_lon = lon + (distance * math.sin(rad_course))
        
        return new_lat, new_lon
    
    def _update_positions(self):
        """Actualiza las posiciones de todos los barcos y detecta entradas a puerto."""
        for vessel_id, vessel in self.vessels.items():
            was_approaching = vessel.get("is_approaching", False)

            # Si el barco ya está en puerto, contar ticks y reiniciar después de un tiempo
            if not was_approaching:
                ticks = vessel.get("in_port_ticks", 0) + 1
                vessel["in_port_ticks"] = ticks
                # Esperar entre 15 y 40 ticks (30-80 segundos) antes de salir
                wait_ticks = vessel.get("port_wait_ticks", 20)
                if ticks >= wait_ticks:
                    import random
                    vessel["port_wait_ticks"] = random.randint(15, 40)
                    self._reset_vessel_to_transit(vessel_id)
                continue

            new_lat, new_lon = self._calculate_new_position(vessel)
            vessel["lat"] = new_lat
            vessel["lon"] = new_lon
            vessel["last_updated"] = datetime.now(COLOMBIA_TZ)

            # Detectar si el barco acaba de entrar al puerto
            is_now_in_port = not vessel.get("is_approaching", False)
            port_node = vessel.get("port_node", "")

            if was_approaching and is_now_in_port and port_node:
                if vessel_id not in self.vessels_in_port.get(port_node, set()):
                    self.vessels_in_port[port_node].add(vessel_id)
                    print(f"[SIMULATOR] ⚓ {vessel['name']} ENTRÓ AL PUERTO {port_node}")
                    if self.on_vessel_enters_port:
                        try:
                            self.on_vessel_enters_port(port_node, vessel)
                        except Exception as e:
                            print(f"[SIMULATOR] Error en callback de auditoría: {e}")
    
    def _simulation_loop(self):
        """Loop principal de simulación."""
        print(f"[SIMULATOR] Iniciado - {len(self.vessels)} barcos | Intervalo: {self.update_interval}s | Multiplicador: {self.speed_multiplier}x")
        
        while self.is_running:
            self._update_positions()
            time.sleep(self.update_interval)
    
    def set_port_entry_callback(self, callback: Callable):
        """
        Configura el callback que se ejecuta cuando un barco entra al puerto.
        callback(port_code: str, vessel: dict) -> None
        """
        self.on_vessel_enters_port = callback
        print(f"[SIMULATOR] Callback de auditoría automática configurado")
    
    def start(self):
        """Inicia la simulación de movimiento."""
        if not self.is_running:
            self.is_running = True
            self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
            self._thread.start()
            print(f"[SIMULATOR] Simulación de movimiento activada")
    
    def stop(self):
        """Detiene la simulación."""
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=2)
        print(f"[SIMULATOR] Simulación detenida")
    
    def get_vessels(self) -> List[dict]:
        """
        Retorna la lista actual de barcos con posiciones actualizadas.
        Usa análisis simple de riesgo basado en velocidad objetivo.
        """
        vessels_list = []
        
        for vessel in self.vessels.values():
            vessel_copy = vessel.copy()
            
            # Si el barco está en tránsito, calcular distancia y riesgo
            if vessel.get("is_approaching", False):
                # Calcular distancia al puerto
                target_lat = vessel.get("target_lat", vessel["lat"])
                target_lon = vessel.get("target_lon", vessel["lon"])
                dist_to_port = math.sqrt(
                    (target_lat - vessel["lat"])**2 + 
                    (target_lon - vessel["lon"])**2
                ) * 111  # Convertir a km
                
                vessel_copy["distance_to_port"] = dist_to_port
                
                # Análisis de riesgo basado en velocidad objetivo
                vessel_copy = self._calculate_simple_risk(vessel_copy)
            else:
                # Barco ya en puerto, usar velocidad actual
                vessel_copy = self._calculate_simple_risk(vessel_copy)
            
            vessels_list.append(vessel_copy)
        
        return vessels_list
    
    def _calculate_simple_risk(self, vessel: dict) -> dict:
        """
        Cálculo de riesgo basado en velocidad objetivo (predictivo).
        Para barcos en tránsito, usa target_speed (velocidad que tendrán al llegar).
        Para barcos en puerto, usa speed actual.
        """
        # Determinar qué velocidad usar
        is_approaching = vessel.get("is_approaching", False)
        if is_approaching:
            # Barco en tránsito: usar velocidad objetivo (predictivo)
            speed_to_analyze = vessel.get("target_speed", vessel["speed"])
        else:
            # Barco en puerto: usar velocidad actual
            speed_to_analyze = vessel["speed"]
        
        # Clasificación de riesgo basada en velocidad
        if speed_to_analyze < 0.5:
            # HOLDING PATTERN - Alto riesgo de acumulación DnD
            vessel["status"] = "RED"
            vessel["dnd_risk_score"] = 0.85
            base_dnd = 850.0  # USD/día base para holding
        elif speed_to_analyze < 2.0:
            # VELOCIDAD BAJA - Riesgo medio
            vessel["status"] = "YELLOW"
            vessel["dnd_risk_score"] = 0.50
            base_dnd = 450.0
        elif speed_to_analyze < 5.0:
            # VELOCIDAD MODERADA - Riesgo bajo-medio
            vessel["status"] = "YELLOW"
            vessel["dnd_risk_score"] = 0.35
            base_dnd = 250.0
        else:
            # VELOCIDAD NORMAL - Bajo riesgo
            vessel["status"] = "GREEN"
            vessel["dnd_risk_score"] = 0.15
            base_dnd = 80.0
        
        # Ajustar DnD según distancia (si está en tránsito)
        if is_approaching:
            dist_to_port = vessel.get("distance_to_port", 100)
            # Mientras más cerca, mayor el riesgo
            distance_factor = max(0.3, 1.0 - (dist_to_port / 120.0))
            vessel["dnd_daily_potential"] = base_dnd * distance_factor
        else:
            # Barco en puerto: DnD completo
            vessel["dnd_daily_potential"] = base_dnd
        
        vessel["dnd_monthly_potential"] = vessel["dnd_daily_potential"] * 30
        vessel["active_agent"] = "RAD" if vessel["status"] == "RED" else "SAE"
        vessel["anomaly_details"] = f"Velocidad: {speed_to_analyze:.1f} kn"
        vessel["is_human_verified"] = False
        
        return vessel
    
    @property
    def status(self) -> dict:
        """Estado del simulador."""
        return {
            "running": self.is_running,
            "vessels": len(self.vessels),
            "speed_multiplier": self.speed_multiplier,
            "update_interval": self.update_interval
        }


# Instancia global del simulador
vessel_simulator = VesselSimulator()
