// Estado global del cliente. La UI (Preact) se suscribe con usarEstado();
// la escena (canvas) lee directo de E.
import { useEffect, useState } from 'preact/hooks';
import { conTeclas } from './teclas.js';

function inicialPersonaje() {
  return {
    mapa: null, yo: null, ents: new Map(),
    ficha: null,
    barras: { hp: 0, hp_max: 1, mp: 0, mp_max: 1, nivel: 1, exp: 0, exp_nivel: 0, exp_sig: 1, oro: 0 },
    bolsa: { bolsa: [], equipo: {}, oro: 0 },
    objetivo: null, chat: [], avisos: [], quests: [],
    dialogo: null, tienda: null, mapsel: null, muerte: null, muerto: false,
  };
}
export const E = {
  conectado: false,
  pantalla: 'login',            // login | personajes | juego
  usuario: '', personajes: [], maxPj: 3, clases: {}, error: '',
  ...inicialPersonaje(),
  ventanas: {}, zTop: 10,
  ajustes: { musica: 0.35, sonido: true, nombres: true },
};

// El mundo que sirve el servidor (/api/mundo.json): el de MAO (con el cliente original) o el mundo propio de REMAO.
// Los textos de la interfaz que nombran lugares o personajes salen de aca.
export const MUNDO = { propio: false, titulo: 'Myth Angels', nombre: 'Myth Angels Online', ciudad: 'Celestial Athens',
  guia: 'Beginner Guide', diario: 'Angel Diary', avanzada: true,
  pie: 'A private, non-commercial recreation of Myth Angels Online. Graphics and game data are read from the game client installed on this machine.' };
// se resuelve cuando ya se sabe que mundo es (lo que solo existe con el cliente de MAO espera a esto)
export const mundoListo = fetch('/api/mundo.json').then((r) => (r.ok ? r.json() : null)).then((d) => {
  if (!d) return;
  Object.assign(MUNDO, d);
  document.title = `${MUNDO.titulo} — ${MUNDO.nombre}`;
  avisar();
}).catch(() => {});

export function reiniciarPersonaje() {
  Object.assign(E, inicialPersonaje());
  for (const v of Object.values(E.ventanas)) v.abierta = false;
  avisar();
}

const subs = new Set();
let pendiente = false;
export function avisar() {
  if (pendiente) return;
  pendiente = true;
  requestAnimationFrame(() => { pendiente = false; for (const f of subs) f(); });
}
export function usarEstado() {
  const [, set] = useState(0);
  useEffect(() => { const f = () => set((n) => n + 1); subs.add(f); return () => subs.delete(f); }, []);
  return E;
}

export function abrir(id, si = true) {
  const v = E.ventanas[id] || (E.ventanas[id] = { abierta: false });
  v.abierta = si === 'alternar' ? !v.abierta : si;
  if (v.abierta) v.z = ++E.zTop;
  guardarAjustes();
  avisar();
}
// las ventanas abiertas que se pueden cerrar (Wnd y Ventana se anotan al dibujarse): Escape cierra la de arriba
export const CERRABLES = new Map();
export function cerrarDeArriba() {
  let mejor = null, z = -1;
  for (const [k, f] of CERRABLES) { const zz = (E.ventanas[k] && E.ventanas[k].z) || 0; if (zz >= z) { z = zz; mejor = f; } }
  if (!mejor) return false;
  mejor();
  return true;
}
export function alFrente(id) { const v = E.ventanas[id]; if (v) { v.z = ++E.zTop; avisar(); } }

export function guardarAjustes() {
  try {
    const pos = {};
    for (const [k, v] of Object.entries(E.ventanas)) if (v.x != null) pos[k] = { x: v.x, y: v.y };
    localStorage.setItem('mao_ui', JSON.stringify({ pos, ajustes: E.ajustes }));
  } catch { /* sin almacenamiento */ }
}
try {
  const g = JSON.parse(localStorage.getItem('mao_ui') || '{}');
  for (const [k, v] of Object.entries(g.pos || {})) E.ventanas[k] = { abierta: false, ...v };
  Object.assign(E.ajustes, g.ajustes || {});
} catch { /* nada guardado */ }

export function aviso(texto, tipo = 'sistema') {
  texto = conTeclas(texto);
  E.avisos.push({ texto, tipo, t: performance.now() });
  if (E.avisos.length > 40) E.avisos.shift();
  E.chat.push({ canal: 'sistema', de: '', texto, tipo, t: Date.now() });
  if (E.chat.length > 200) E.chat.shift();
  avisar();
}
