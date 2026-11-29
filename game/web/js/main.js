// Punto de entrada: arma la interfaz, conecta con el servidor y reparte los
// mensajes al estado.
import './cursor.js';
import './fuegos.js';
import { render } from 'preact';
import { E, avisar, aviso, abrir, reiniciarPersonaje, cerrarDeArriba } from './state.js';
import { dotaTecla } from './dota.js';
import { conectar, al, mandar, recibir } from './network.js';
import { escena } from './scene.js';
import { html, App } from './ui.js';
import { usarCasilla } from './skills.js';
import { accionDe } from './teclas.js';
import { abrirEquipo } from './equipo.js';
import { FX } from './script_fx.js';
import { invitarComercio } from './comercio.js';
import { abrirAmigos } from './amigos.js';
import { abrirFabricar } from './fabricar.js';
import { alternarEmotes, teclaEmote } from './emotes.js';
import { abrirOro } from './oro.js';
import { abrirGremio } from './gremio.js';
import { abrirFormacion } from './mascotas.js';
import { abrirJefes } from './jefes.js';
import { abrirEstrellas } from './estrellas.js';
import { abrirAcademia } from './preguntas.js';
import { abrirDescomp } from './descomp.js';
import { abrirLogros } from './logros.js';
import { abrirMall } from './mall.js';
import { abrirRobot, alternarRobot, centroRobot } from './robot.js';
import { abrirRanking } from './ranking.js';

al('login', (m) => {
  if (m.token === false) { try { localStorage.removeItem('remao_token'); } catch (e) { /* sin almacenamiento */ } }
  if (!m.ok) { E.error = m.texto; } else { E.usuario = m.usuario; E.error = ''; }
});
al('personajes', (m) => {
  E.personajes = m.lista; E.maxPj = m.max; E.clases = m.clases || E.clases; E.iniciales = m.iniciales || E.iniciales;
  if (E.pantalla !== 'personajes') { E.pantalla = 'personajes'; reiniciarPersonaje(); }
});
al('mapa', () => { E.pantalla = 'juego'; E.muerte = null; E.muerto = false; E.dialogo = null; E.tienda = null; E.mapsel = null; });
al('ficha', (m) => { E.ficha = m; Object.assign(E.barras, { nivel: m.nivel, exp: m.exp, exp_nivel: m.exp_nivel, exp_sig: m.exp_sig, oro: m.oro }); });
al('yo', (m) => { Object.assign(E.barras, m); const e = E.ents.get(E.yo); if (e && m.hp_max) e.hp = Math.round(100 * m.hp / m.hp_max); });
al('bolsa', (m) => { E.bolsa = m; if (m.oro != null) E.barras.oro = m.oro; });
al('quests', (m) => { E.quests = m.lista; E.questsDisp = m.disponibles || []; });
al('mall', (m) => { E.mall = m; });
al('ag', (m) => { E.ag = m.ag; if (m.bonus != null) E.bonus = m.bonus; });
al('mall_bolsa', (m) => { E.mallBolsa = m.bolsa; E.mallFav = m.fav; });
al('mall_probador', (m) => { E.mallProbador = m.capas; });
al('aviso', (m) => {
  if (E.pantalla === 'personajes' && m.tipo === 'malo') E.errorCrear = m.texto;     // (en la pantalla de personajes no hay HUD)
  aviso(m.texto, m.tipo);
});
al('chat', (m) => { if (m.canal !== 'susurro' && m.de && E.amigos && (E.amigos.negra || []).some((n) => n.toLowerCase() === String(m.de).toLowerCase())) return; E.chat.push({ canal: m.canal, de: m.de, a: m.a, mio: !!m.yo, texto: m.texto, t: Date.now() }); if (E.chat.length > 200) E.chat.shift(); });
al('dialogo', (m) => { E.dialogo = m; E.tienda = null; const v = E.ventanas.dialogo || (E.ventanas.dialogo = {}); v.abierta = true; v.z = ++E.zTop; });
al('dialogo_fin', () => { E.dialogo = null; });
al('tienda', (m) => { E.tienda = m; abrir('bolsa', true); const v = E.ventanas.tienda || (E.ventanas.tienda = {}); v.z = ++E.zTop; });
al('mapselect', (m) => { E.mapsel = m; if (!E.territorios) mandar({ t: 'territorios' }); E.mapselK = null; const v = E.ventanas.mapsel || (E.ventanas.mapsel = {}); v.z = ++E.zTop; });
al('muerte', (m) => { E.muerte = m.cuenta ? { ...m, hasta: Date.now() + m.cuenta * 1000 } : m; E.muerto = true; });
al('revivio', () => { E.muerte = null; E.muerto = false; });
al('expulsado', (m) => { E.error = m.texto; });

// teclas. Los atajos del original son Alt+letra (los tooltips de 116: "Achievements [Alt+H]"...); en la Mac Option+letra
// escribe otro caracter (˙, ∂...) y no andaban: aca va la letra sola (por ev.code: tambien con otro teclado), con o
// sin Alt. Lo que no dice el original (h): C ficha, K habilidades (ademas de S), Z / Insert sentarse, Tab / Espacio.
// lo que hace cada accion de teclas.js (Options > Controls)
const HACER = {
  bolsa: () => abrir('bolsa', 'alternar'), habilidades: () => abrir('habilidades', 'alternar'), ficha: () => abrir('ficha', 'alternar'),
  quests: () => abrir('quests', 'alternar'), mapa: () => abrir('mapa', 'alternar'), equipo: () => abrirEquipo(), amigos: () => abrirAmigos(2302),
  gremio: () => abrirGremio(), mascotas: () => abrirFormacion(), emotes: () => alternarEmotes(), mall: () => abrirMall(), oro: () => abrirOro(),
  jefes: () => abrirJefes(), logros: () => abrirLogros(), fabricar: () => abrirFabricar(), descomp: () => abrirDescomp(),
  estrellas: () => abrirEstrellas(), academia: () => abrirAcademia(), robot: () => abrirRobot(), robotMarcha: () => alternarRobot(), robotCentro: () => centroRobot(), comercio: () => invitarComercio(), ranking: () => abrirRanking(),
  sentarse: () => mandar({ t: 'sentarse' }), objetivo: () => elegirMonstruo(), atacar: () => atacarObjetivo(),
};
addEventListener('keydown', (ev) => {
  if (E.pantalla !== 'juego') return;
  const a = document.activeElement;
  if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA' || a.isContentEditable)) return;
  if (ev.ctrlKey || ev.metaKey) return;                        // Cmd+R, Ctrl+C... son del navegador
  if (E.capturandoTecla) return;                               // Options > Controls esperando una tecla
  if (dotaTecla(ev)) return;                                   // en una partida de DotA: Q W E R / F1-F4 y 1-6
  const acc = accionDe(ev);
  if (acc && acc.startsWith('barra')) { ev.preventDefault(); if (!ev.repeat || true) usarCasilla(+acc.slice(5) - 1); return; }
  if (acc && HACER[acc]) { ev.preventDefault(); if (!ev.repeat || acc === 'atacar') { HACER[acc](); avisar(); } return; }
  if (teclaEmote(ev)) { ev.preventDefault(); return; }         // Alt+1..Alt+0: la barra de emotes
  if (ev.key === 'Insert') mandar({ t: 'sentarse' });
  else if (ev.key === 'Escape') {
    if (E.dialogo) { mandar({ t: 'dialogo', npc: E.dialogo.npc, opcion: 'cerrar' }); E.dialogo = null; }
    else if (E.tienda) E.tienda = null;
    else if (E.mapsel) E.mapsel = null;
    else if (E.eligiendo != null) E.eligiendo = null;
    else if (E.cursorEquipo || E.menuJugador || E.menuEquipo) { E.cursorEquipo = null; E.menuJugador = null; E.menuEquipo = null; }
    else if (E.menuItem || E.confirmar) { E.menuItem = null; E.confirmar = null; }
    else if (cerrarDeArriba()) { /* la ventana de arriba */ }
    else if (!Object.entries(E.ventanas).some(([k, v]) => v.abierta && k !== 'emotes' && k !== 'seguimiento' && !k.startsWith('m_'))) abrir('opciones', true);
    else for (const [k, v] of Object.entries(E.ventanas)) if (k !== 'emotes' && k !== 'seguimiento' && !k.startsWith('m_')) v.abierta = false;
    E.objetivo = null;
    avisar();
  }
});
setInterval(() => mandar({ t: 'ping', n: Date.now() }), 30000);

// Tab: elige el monstruo vivo mas cercano (otra vez Tab, el siguiente); Espacio:
// ataca al elegido o, si no hay, al mas cercano. Atajos nuestros, no del original.
function monstruosCerca() {
  const yo = E.ents.get(E.yo); if (!yo) return [];
  return [...E.ents.values()].filter((e) => e.tipo === 'monstruo' && !e.muerto && Math.hypot(e.x - yo.x, e.y - yo.y) < 22)
    .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y));
}
function elegirMonstruo() {
  const l = monstruosCerca(); if (!l.length) return;
  const i = l.findIndex((e) => e.id === E.objetivo);
  E.objetivo = l[(i + 1) % Math.min(l.length, 6)].id;
  avisar();
}
function atacarObjetivo() {
  let e = E.objetivo && E.ents.get(E.objetivo);
  if (!e || e.muerto || e.tipo !== 'monstruo') { e = monstruosCerca()[0]; if (e) E.objetivo = e.id; }
  if (e) { mandar({ t: 'atacar', id: e.id }); avisar(); }
}

render(html`<${App} />`, document.getElementById('ui'));
conectar();
window.E = E;
window.__mandar = mandar;
window.__recibir = recibir;  // para las pruebas: simular mensajes del servidor
window.__escena = escena;      // para las pruebas con navegador (la camara)
window.__abrir = abrir;      // idem (abrir ventanas desde la prueba)
window.__fx = FX;           // idem (los efectos de magic.so)
window.__descomp = abrirDescomp;
window.__oro = abrirOro;
window.__jefes = abrirJefes;
window.__estrellas = abrirEstrellas;
window.__robot = abrirRobot;
window.__robotAlternar = alternarRobot;
