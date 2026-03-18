const API_URL = '';

const registroForm = document.getElementById('registro-form');
const reservaForm = document.getElementById('reserva-form');
const listaPacientes = document.getElementById('lista-pacientes');
const listaReservas = document.getElementById('lista-reservas');
const filtroDep = document.getElementById('filtro-dep');
const proximoSeccion = document.getElementById('proximo-atender');
const proximoNombre = document.getElementById('proximo-nombre');

// Escuchar cambios en el filtro de departamento
filtroDep.addEventListener('change', () => {
    actualizarUI();
});

// Reloj
setInterval(() => {
    const reloj = document.getElementById('reloj');
    if (reloj) reloj.innerText = new Date().toLocaleTimeString('es-MX', { hour12: false });
}, 1000);

// Tabs logic
function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.getElementById(`tab-${tabId}`).classList.add('active');
    document.querySelector(`[onclick="switchTab('${tabId}')"]`).classList.add('active');
    actualizarUI();
}

// Form logic
registroForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const nombre = document.getElementById('nombre').value;
    const prioridad = document.getElementById('prioridad').value;
    const departamento = document.getElementById('departamento').value;

    await fetch(`${API_URL}/registrar?nombre=${encodeURIComponent(nombre)}&prioridad=${prioridad}&departamento=${encodeURIComponent(departamento)}`, { method: 'POST' });
    showToast(`Paciente ${nombre} registrado`);
    registroForm.reset();
    actualizarUI();
});

reservaForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const nombre = document.getElementById('res-nombre').value;
    const fecha = document.getElementById('res-fecha').value;
    const dep = document.getElementById('res-dep').value;

    await fetch(`${API_URL}/reservar?nombre=${encodeURIComponent(nombre)}&fecha=${fecha}&departamento=${encodeURIComponent(dep)}`, { method: 'POST' });
    showToast(`Cita agendada para ${nombre}`);
    reservaForm.reset();
    actualizarUI();
});

async function actualizarUI() {
    const dep = filtroDep.value;
    try {
        const colasRes = await fetch(`${API_URL}/colas`);
        const colas = await colasRes.json();
        const pacientes = colas[dep] || [];

        // Lista de pacientes con prioridad real
        listaPacientes.innerHTML = pacientes.map(p => `
            <div class="queue-item">
                <div class="patient-info">
                    <span class="patient-name">${p.nombre}</span>
                    <span class="patient-meta">Llegada: ${new Date(p.llegada).toLocaleTimeString()}</span>
                </div>
                <span class="priority-badge p${p.prioridad}">Prioridad ${p.prioridad}</span>
            </div>
        `).join('') || '<p class="empty-msg">No hay pacientes en espera</p>';

        // Próximo
        const proxRes = await fetch(`${API_URL}/proximo/${dep}`);
        if (proxRes.ok) {
            const prox = await proxRes.json();
            proximoSeccion.style.display = 'block';
            proximoNombre.innerText = prox.nombre;
            document.getElementById('public-current').innerText = prox.nombre;
            document.getElementById('public-dep').innerText = dep;
        } else {
            proximoSeccion.style.display = 'none';
        }

        // Reservas
        const resRes = await fetch(`${API_URL}/reservas`);
        const reservas = await resRes.json();
        listaReservas.innerHTML = reservas.map(r => `
            <div class="queue-item ${r.confirmada ? 'disabled' : ''}">
                <div class="patient-info">
                    <span class="patient-name">${r.nombre}</span>
                    <span class="patient-meta">${r.departamento} - ${new Date(r.fecha_cita).toLocaleString()}</span>
                </div>
                ${!r.confirmada ? `<button class="btn-sm" onclick="confirmarReserva('${r.id}')">Confirmar Llegada</button>` : '<span class="confirmed-badge">Confirmada</span>'}
            </div>
        `).join('') || '<p class="empty-msg">No hay reservas programadas</p>';

        // Estadísticas (Ahora específicas por departamento seleccionado)
        const statsRes = await fetch(`${API_URL}/estadisticas`);
        const stats = await statsRes.json();
        const s = stats[dep] || { en_espera: 0, total_atendidos: 0, tiempo_estimado_cola_segundos: 0 };
        
        document.getElementById('espera-total').innerText = s.en_espera;
        document.getElementById('atendidos-total').innerText = s.total_atendidos;
        document.getElementById('espera-promedio').innerText = Math.round(s.tiempo_estimado_cola_segundos / 60) + 'm';
        document.getElementById('stat-dep-name').innerText = `(${dep})`;

        // Actualizar Lista Pública (Próximos Turnos)
        const publicList = document.getElementById('public-list');
        publicList.innerHTML = pacientes.slice(0, 5).map(p => `
            <div class="queue-item" style="border: none; background: rgba(255,255,255,0.05);">
                <span class="patient-name" style="font-size: 1.2rem;">${p.nombre}</span>
                <span class="priority-badge p${p.prioridad}">${p.departamento}</span>
            </div>
        `).join('') || '<p style="opacity:0.5">Esperando pacientes...</p>';

    } catch (e) { console.error(e); }
}

async function atenderPaciente() {
    const dep = filtroDep.value;
    const res = await fetch(`${API_URL}/atender/${dep}`, { method: 'POST' });
    if(res.ok) {
        const data = await res.json();
        showToast(`Atendiendo a ${data.paciente.nombre}`);
        actualizarUI();
    }
}

async function confirmarReserva(id) {
    await fetch(`${API_URL}/confirmar-reserva/${id}`, { method: 'POST' });
    showToast('Reserva confirmada');
    actualizarUI();
}

function showToast(m) {
    const t = document.createElement('div');
    t.className = 'toast';
    t.innerText = m;
    document.getElementById('toast-container').appendChild(t);
    setTimeout(() => t.remove(), 3000);
}

actualizarUI();
setInterval(actualizarUI, 5000);
