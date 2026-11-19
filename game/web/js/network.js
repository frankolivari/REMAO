// Conexion con el servidor propio: JSON por WebSocket en /ws.
import { E, avisar } from './state.js';

let ws = null;
const manejadores = new Map();
export function al(t, f) { (manejadores.get(t) || manejadores.set(t, []).get(t)).push(f); }

// Despacha uno o varios mensajes como si vinieran del servidor (lo usan las pruebas).
export function recibir(lote) {
  for (const m of (Array.isArray(lote) ? lote : [lote])) {
    for (const f of manejadores.get(m.t) || []) {
      try { f(m); } catch (e) { console.error('evento', m, e); }
    }
  }
  avisar();
}

export function mandar(obj) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(obj)); }

export function conectar() {
  ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
  ws.onopen = () => {
    E.conectado = true; avisar();
    // con la sesion del sitio (cms.py) se entra directo a elegir personaje
    let tok = null;
    try { tok = localStorage.getItem('remao_token'); } catch (e) { /* sin almacenamiento */ }
    if (tok && !E.usuario) mandar({ t: 'entrar', token: tok });
  };
  ws.onclose = () => {
    E.conectado = false;
    if (E.pantalla === 'juego') E.error = 'Lost connection to the server.';
    E.pantalla = 'login';
    avisar();
    setTimeout(conectar, 2000);
  };
  ws.onmessage = (ev) => {
    let lote;
    try { lote = JSON.parse(ev.data); } catch { return; }
    recibir(lote);
  };
}
