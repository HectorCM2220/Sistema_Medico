from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from modelos import Paciente, GestorHospital, Reserva
from datetime import datetime
import uuid

app = FastAPI(title="Sistema de Gestión Médica")

gestor = GestorHospital()

# Servir archivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def leer_index():
    return FileResponse("static/index.html")

@app.post("/registrar")
async def registrar_paciente(nombre: str, prioridad: int, departamento: str):
    nuevo_paciente = Paciente(
        id=str(uuid.uuid4()),
        nombre=nombre,
        llegada=datetime.now(),
        prioridad=prioridad,
        departamento=departamento
    )
    gestor.obtener_cola(departamento).registrar_paciente(nuevo_paciente)
    return {"status": "success", "paciente": nuevo_paciente}

@app.post("/reservar")
async def crear_reserva(nombre: str, fecha: str, departamento: str):
    try:
        fecha_dt = datetime.fromisoformat(fecha)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Use ISO format.")
    
    nueva_reserva = Reserva(
        id=str(uuid.uuid4()),
        nombre=nombre,
        fecha_cita=fecha_dt,
        departamento=departamento
    )
    gestor.agregar_reserva(nueva_reserva)
    return {"status": "success", "reserva": nueva_reserva}

@app.get("/reservas")
async def listar_reservas():
    return gestor.reservas

@app.post("/confirmar-reserva/{reserva_id}")
async def confirmar_reserva(reserva_id: str):
    for r in gestor.reservas:
        if r.id == reserva_id:
            r.confirmada = True
            # Al confirmar se convierte en paciente en espera
            nuevo_paciente = Paciente(
                id=str(uuid.uuid4()),
                nombre=r.nombre,
                llegada=datetime.now(),
                prioridad=r.prioridad,
                departamento=r.departamento
            )
            gestor.obtener_cola(r.departamento).registrar_paciente(nuevo_paciente)
            return {"status": "confirmada", "paciente": nuevo_paciente}
    raise HTTPException(status_code=404, detail="Reserva no encontrada")

@app.get("/proximo/{departamento}")
async def ver_proximo(departamento: str):
    paciente = gestor.obtener_cola(departamento).ver_proximo()
    if not paciente:
        raise HTTPException(status_code=404, detail="No hay pacientes en espera")
    return paciente

@app.post("/atender/{departamento}")
async def atender_paciente(departamento: str):
    paciente = gestor.obtener_cola(departamento).atender_proximo()
    if not paciente:
        raise HTTPException(status_code=404, detail="No hay pacientes para atender")
    return {"status": "atendido", "paciente": paciente}

@app.get("/estadisticas")
async def obtener_estadisticas():
    stats = {}
    for dep, cola in gestor.departamentos.items():
        stats[dep] = cola.obtener_estadisticas()
    return stats

@app.get("/colas")
async def obtener_todas_las_colas():
    resultado = {}
    for dep, cola in gestor.departamentos.items():
        # Retornamos objetos completos para que el front tenga la prioridad
        resultado[dep] = [p.dict() for p in sorted(cola.cola)]
    return resultado

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
