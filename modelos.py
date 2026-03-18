import heapq
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

class Paciente(BaseModel):
    id: str
    nombre: str
    llegada: datetime
    prioridad: int  # 1: Emergencia, 2: Urgencia, 3: Prioritario, 4: Normal, 5: No urgente
    departamento: str
    atendido: bool = False
    hora_atencion: Optional[datetime] = None
    notificado: bool = False

    def __lt__(self, other):
        # Primero compara prioridad (menor número = mayor prioridad)
        if self.prioridad != other.prioridad:
            return self.prioridad < other.prioridad
        # Luego compara tiempo de llegada (FIFO)
        return self.llegada < other.llegada

class Reserva(BaseModel):
    id: str
    nombre: str
    fecha_cita: datetime
    departamento: str
    prioridad: int = 4 # Por defecto normal para citas
    confirmada: bool = False

    def __lt__(self, other):
        # Para que heapq funcione correctamente:
        # Primero compara prioridad, luego hora de llegada (FIFO en caso de misma prioridad)
        if self.prioridad != other.prioridad:
            return self.prioridad < other.prioridad
        return self.llegada < other.llegada

class ColaMedica:
    def __init__(self, nombre_dep: str = "General"):
        self.cola = []  # Heap para prioridad
        self.historial = []
        self.nombre_dep = nombre_dep
        # Tiempos base por departamento (segundos)
        self.tiempos_base = {
            "Urgencias": 900,    # 15 min
            "Pediatría": 720,   # 12 min
            "Cardiología": 1200, # 20 min
            "General": 600      # 10 min
        }
        self.tiempo_base = self.tiempos_base.get(nombre_dep, 600)

    def registrar_paciente(self, paciente: Paciente):
        heapq.heappush(self.cola, paciente)

    def atender_proximo(self) -> Optional[Paciente]:
        if not self.cola:
            return None
        paciente = heapq.heappop(self.cola)
        paciente.atendido = True
        paciente.hora_atencion = datetime.now()
        self.historial.append(paciente)
        return paciente

    def ver_proximo(self) -> Optional[Paciente]:
        if not self.cola:
            return None
        return self.cola[0]

    def obtener_estadisticas(self):
        total_atendidos = len(self.historial)
        en_espera = len(self.cola)
        
        # Multiplicadores por prioridad (1: Emergencia toma más tiempo)
        multiplicadores = {1: 2.5, 2: 1.8, 3: 1.3, 4: 1.0, 5: 0.7}
        
        # Tiempo promedio de servicio real (historial)
        if total_atendidos == 0:
            avg_servicio = self.tiempo_base
        else:
            tiempos = [(p.hora_atencion - p.llegada).total_seconds() for p in self.historial]
            avg_servicio = sum(tiempos) / total_atendidos
        
        # Cálculo ponderado por la urgencia de los que están en la cola
        espera_estimada_total = 0
        for p in self.cola:
            mult = multiplicadores.get(p.prioridad, 1.0)
            espera_estimada_total += (avg_servicio * mult)
        
        return {
            "tiempo_promedio_servicio_segundos": round(avg_servicio, 2),
            "tiempo_estimado_cola_segundos": round(espera_estimada_total, 2),
            "total_atendidos": total_atendidos,
            "en_espera": en_espera,
            "eficiencia": "Excelente" if avg_servicio < self.tiempo_base * 1.2 else "Regular" if avg_servicio < self.tiempo_base * 1.8 else "Baja"
        }

class GestorHospital:
    def __init__(self):
        self.departamentos = {
            "General": ColaMedica("General"),
            "Pediatría": ColaMedica("Pediatría"),
            "Urgencias": ColaMedica("Urgencias"),
            "Cardiología": ColaMedica("Cardiología")
        }
        self.reservas: List[Reserva] = []

    def obtener_cola(self, departamento: str) -> ColaMedica:
        if departamento not in self.departamentos:
            self.departamentos[departamento] = ColaMedica(departamento)
        return self.departamentos[departamento]

    def agregar_reserva(self, reserva: Reserva):
        self.reservas.append(reserva)

    def obtener_reservas_hoy(self) -> List[Reserva]:
        hoy = datetime.now().date()
        return [r for r in self.reservas if r.fecha_cita.date() == hoy and not r.confirmada]
