// El asistente automatico "Angel Baby" (__ROBOT / __ROBOT2; ventana 14200, Alt+R; Alt+D pausa / reanuda). Ver
// docs/re/notas_minijuegos_robot.md parte B. En MAO es un bot que corre entero en el cliente (script\game.so y
// autosupply.so): maneja al propio personaje con las acciones normales, sin nada propio del servidor (los avisos
// C->S 0x16 [30] y 0x51 no hacen falta y aca no se mandan). Los ajustes son locales (RobotData_..._perfil.data, 3 perfiles).
// Pestañas: Combat 959, Aid 24600, Supply 10054, Course 14300 (Mall 10096 oculta: __ROBOT_MALL no esta definido).
//  Combat: 960 Autoattack (fija el centro), 962 radio (20), 966 / 967 la magia de apertura y la normal, 970 + 972 no gastar
//   MP por debajo del %, 973 mantener distancia, 10050 la de SP, 10053 + 10052 la de area con >= n enemigos, 14100 revivir
//   en la ciudad, 997 no atacar jefes. Aid: 14051 los auxiliares de la lista (14060 / 14126, objetivo 14075 propio),
//   59789 + 59790 seguir, 2455 + 2456 + 2459 curar compañeros, 24608 recoger la mascota (HP / saciedad / intimidad).
//  Supply: volver a la ciudad (el objeto de 10070) sin pociones del auto-beber (10063), con el equipo roto (10065) o con
//   pocos huecos (10071 + 10068). En la ciudad (runInTownBehavior): pide los NPC que sirven (robot_servicios, del guion
//   de cada NPC: OPEN_SHOP / OPEN_REPAIR / OPEN_BANK), camina hasta cada uno y repara lo puesto (10072), vende o guarda
//   lo de la lista de botin (10080: 10089 Sell / 10087 Store), compra hasta tener N de cada objeto de la lista (10075 +
//   10079) y, con 10073, vuelve a la marca con un Mark Teleport Scroll y sigue cazando (h: si no, se queda).
//  Course: el historial 14301 (1961 / 1962), 14304 lo borra.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, usarItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';
import { infoGrupo, lanzar, iconoHab } from './skills.js';
import { irA } from './scene.js';

const html = htm.bind(h);
const DEF = { autoataque: false, area: 20, s1: null, s2: null, mp: 20, mpOn: false, distancia: false, ssp: null, sarea: null, nArea: 3,
  revivir: false, jefes: false, auxOn: false, aux: [], seguir: false, seguirA: '', curar: false, curarPct: 50, curarHab: null,
  soloSeguido: false, recoger: false, rHp: 40, rSac: 20, rIni: 20, volverPots: false, volverRoto: false, volverHuecos: false,
  huecos: 0, tp: null, reparar: true, botinOn: false, botin: [], comprarOn: false, compras: [], cantCompra: 200,
  volverMarca: false };
// botin: [{id?, nombre, modo: 'vender' | 'guardar'}] (10081, 10089 Sell / 10087 Store, 10092 por nombre)
// compras: [{id, nombre, on}] (10076 con casillas; 10079 la cantidad a tener de cada uno)
const MARCA = [5404, 6525, 20342];          // Mark Teleport Scroll (使用公式 9: vuelve a la posicion de la Marker Stone)
E.robot = { abierta: false, tab: 959, perfil: 1, corre: false, log: [], centro: null };

const clave = () => `mao_robot_${(E.ficha && E.ficha.nombre) || 'pj'}_${E.robot.perfil}`;
let A = { ...DEF };
function cargar() { try { A = { ...DEF, ...JSON.parse(localStorage.getItem(clave()) || '{}'), autoataque: false }; } catch { A = { ...DEF }; } }
function guardar() { try { localStorage.setItem(clave(), JSON.stringify(A)); } catch { /* */ } }
const poner = (k, v) => { A[k] = v; guardar(); avisar(); };
function log(t) { E.robot.log = [`${new Date().toLocaleTimeString()} ${t}`, ...E.robot.log].slice(0, 200); aviso(t, 'sistema'); }

export function abrirRobot() { if (!E.robot.abierta) cargar(); E.robot.abierta = !E.robot.abierta; avisar(); }
export function alternarRobot() {
  if (!E.robot.corre) cargar();
  E.robot.corre = !E.robot.corre;
  if (E.robot.corre && A.autoataque) fijarCentro();
  log(E.robot.corre ? 'Start hunting elves.' : 'The hunt for elves is suspended.');
}
function fijarCentro() { const yo = E.ents.get(E.yo); if (yo) E.robot.centro = { x: yo.x, y: yo.y, mapa: E.mapa && E.mapa.id }; }

// ------------------------------------------------------------------ el bucle (AutoFight / AutoAssist / AutoPet / AutoSupply)
const d2 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const listo = (g) => { const x = infoGrupo(g); if (!x || !x.nivel) return false; const cd = E.cds[g]; return !(cd && cd.fin > performance.now()); };
const conBuff = (g) => { const x = infoGrupo(g); return x && (E.efectos || []).some((e) => e.hz === x.hz && e.fin > performance.now()); };
let blanco = null, abierto = null, proxAccion = 0, volviendo = false;
function bolsa() { return (E.bolsa && E.bolsa.bolsa) || []; }
function tick() {
  if (!E.robot.corre || E.pantalla !== 'juego') return;
  const yo = E.ents.get(E.yo);
  if (!yo) return;
  const ahora = performance.now();
  if (ahora < proxAccion) return;
  if (yo.muerto) {
    if (A.revivir) { mandar({ t: 'revivir' }); log('Auto revive in town.'); proxAccion = ahora + 5000; }
    return;
  }
  // AutoSupply: volver a la ciudad
  const huecos = bolsa().filter((x) => !x).length;
  const roto = Object.values((E.bolsa && E.bolsa.equipo) || {}).filter((x) => x && x.dur && x.dur.base && x.dur.act <= 0);
  const sinPots = (E.ajustes.pociones || []).some((p) => p && p.id && !bolsa().some((x) => x && x.id === p.id));
  const motivo = A.volverPots && sinPots ? 'out of potions' : A.volverRoto && (roto.some((x) => x.ranura === 'mano_der') || roto.length >= 2) ? 'equipment broken'
    : A.volverHuecos && huecos < A.huecos ? 'bag is full' : null;
  if (ciudad) return enCiudad(yo, ahora);
  if (motivo && !volviendo) {
    volviendo = true;
    const k = A.tp ? bolsa().findIndex((x) => x && x.id === A.tp) : -1;
    if (k >= 0) {
      usarItem(k); log(`Returning to the city (${motivo}).`);
      ciudad = { fase: 'viaje', desde: E.mapa && E.mapa.id, hasta: ahora + 20000 };
      proxAccion = ahora + 1500;
      return;
    }
    log(`Should return to the city (${motivo}) but there is no teleport item.`);
    E.robot.corre = false; log('The hunt for elves is suspended.');
    return;
  }
  if (!motivo) volviendo = false;
  // AutoPet: recoger la mascota
  if (A.recoger) {
    for (const p of (E.mascotas && E.mascotas.lista) || []) {
      if ((100 * p.hp) / Math.max(1, p.hp_max) < A.rHp || p.sac < A.rSac || p.ini < A.rIni) {
        mandar({ t: 'mascota', uid: p.uid, cmd: 7 }); log(`Took back ${p.nombre}.`); proxAccion = ahora + 800; return;
      }
    }
  }
  // AutoAssist: los auxiliares propios, curar compañeros, seguir
  if (A.auxOn) {
    for (const g of A.aux) if (listo(g) && !conBuff(g)) { lanzar(g); proxAccion = ahora + 1200; return; }
  }
  if (A.curar && A.curarHab != null && listo(A.curarHab) && E.equipo) {
    const m = E.equipo.miembros.find((x) => !x.yo && !x.muerto && x.conectado && x.id && (100 * x.hp) / Math.max(1, x.hp_max) < A.curarPct
      && (!A.soloSeguido || x.nombre === A.seguirA));
    if (m && E.ents.get(m.id)) { const antes = E.objetivo; E.objetivo = m.id; lanzar(A.curarHab); E.objetivo = antes; proxAccion = ahora + 1200; return; }
  }
  if (A.seguir && A.seguirA) {
    const o = [...E.ents.values()].find((e) => e.tipo === 'jugador' && e.nombre === A.seguirA);
    if (o && d2(o, yo) > 3) { irA(Math.round(o.x), Math.round(o.y), true); proxAccion = ahora + 700; return; }
  }
  // AutoFight
  if (!A.autoataque) return;
  if (E.robot.centro && E.mapa && E.robot.centro.mapa != null && E.robot.centro.mapa !== E.mapa.id) fijarCentro();   // (h) volvio por la marca
  const c = E.robot.centro || { x: yo.x, y: yo.y };
  const vale = (e) => e && e.tipo === 'monstruo' && !e.muerto && !(A.jefes && e.jefe) && d2(e, c) <= A.area;
  if (!vale(blanco && E.ents.get(blanco.id))) {
    blanco = null;
    let dm = Infinity;
    for (const e of E.ents.values()) if (vale(e) && d2(e, yo) < dm) { dm = d2(e, yo); blanco = e; }
    if (!blanco) {
      if (d2(yo, c) > 2) irA(Math.round(c.x), Math.round(c.y), true);
      proxAccion = ahora + 800;
      return;
    }
    abierto = null;
  }
  E.objetivo = blanco.id;
  const mpOk = !A.mpOn || (E.barras.mp_max ? (100 * E.barras.mp) / E.barras.mp_max >= A.mp : true);
  const cerca = [...E.ents.values()].filter((e) => e.tipo === 'monstruo' && !e.muerto && d2(e, yo) <= 3).length;
  const spLleno = (E.barras.lamparas || 0) && E.barras.sp >= (E.barras.lamparas * (E.barras.sp_lampara || 0));
  const usar = (g) => { lanzar(g); proxAccion = ahora + 900; };
  if (A.sarea != null && cerca >= A.nArea && listo(A.sarea) && mpOk) return usar(A.sarea);
  if (A.ssp != null && spLleno && listo(A.ssp)) return usar(A.ssp);
  if (A.s1 != null && abierto !== blanco.id && listo(A.s1) && mpOk) { abierto = blanco.id; return usar(A.s1); }
  if (A.s2 != null && listo(A.s2) && mpOk) return usar(A.s2);
  mandar({ t: 'atacar', id: blanco.id });
  proxAccion = ahora + 1000;
}
setInterval(tick, 300);

// ------------------------------------------------------------------ en la ciudad (runInTownBehavior)
let ciudad = null;     // {fase: viaje | pedir | tareas, tareas: [{que, npc, nombre, hecho}], t0}
const tengo = (id) => bolsa().reduce((n, x) => n + (x && x.id === id ? x.cant || 1 : 0), 0);
const gastado = () => Object.values((E.bolsa && E.bolsa.equipo) || {}).some((x) => x && x.dur && x.dur.max && x.dur.act < x.dur.max);
al('robot_servicios', (m) => {
  if (!ciudad || ciudad.fase !== 'pedir') return;
  const yo = E.ents.get(E.yo) || { x: 0, y: 0 };
  const cerca = (l) => l.sort((a, b) => d2(a, yo) - d2(b, yo))[0];
  const t = [];
  if (A.reparar && gastado()) {
    const n = cerca(m.lista.filter((x) => x.reparar));
    if (n) t.push({ que: 'reparar', npc: n, hecho: () => mandar({ t: 'reparar', todo: true, robot: true }) });
    else log('No repairer in this town.');
  }
  if (A.botinOn && A.botin.length) {
    for (const guardar of [false, true]) {
      const ks = bolsa().map((x, k) => (x && A.botin.some((e) => (e.modo === 'guardar') === guardar && (e.id ? e.id === x.id : e.nombre === x.nombre)) ? k : -1))
        .filter((k) => k >= 0);
      if (!ks.length) continue;
      const n = cerca(m.lista.filter((x) => (guardar ? x.banco : x.tienda)));
      if (n) t.push({ que: guardar ? 'banco' : 'tienda', npc: n,
        hecho: () => ks.forEach((k) => mandar(guardar ? { t: 'banco', accion: 'guardar', k } : { t: 'vender', k })) });
      else log(guardar ? 'No storehouse keeper in this town.' : 'No merchant in this town.');
    }
  }
  if (A.comprarOn) {
    for (const c of A.compras.filter((x) => x.on)) {
      if (tengo(c.id) >= A.cantCompra) continue;
      const n = cerca(m.lista.filter((x) => (x.items || []).includes(c.id)));
      if (n) t.push({ que: 'tienda', npc: n, hecho: () => { const falta = A.cantCompra - tengo(c.id); if (falta > 0) mandar({ t: 'comprar', item: c.id, cant: Math.min(999, falta) }); } });
      else log(`Nobody in this town sells ${c.nombre || c.id}.`);
    }
  }
  ciudad = { fase: 'tareas', tareas: t, t0: performance.now() };
  if (!t.length) log('Nothing to do in town.');
});
al('robot_npc', (m) => {
  const x = ciudad && ciudad.tareas && ciudad.tareas[0];
  if (!x || !x.esperando || m.que !== x.que) return;
  if (m.ok) { x.hecho(); log(`${x.que === 'reparar' ? 'Repaired at' : x.que === 'banco' ? 'Stored items with' : 'Traded with'} ${x.npc.nombre}.`); }
  else log(`${x.npc.nombre} could not help.`);
  ciudad.tareas.shift(); ciudad.t0 = performance.now(); proxAccion = performance.now() + 900;
});
function enCiudad(yo, ahora) {
  const c = ciudad;
  if (c.fase === 'viaje') {
    if (E.mapa && E.mapa.id !== c.desde) { c.fase = 'pedir'; mandar({ t: 'robot_servicios' }); proxAccion = ahora + 1000; return; }
    if (ahora > c.hasta) { ciudad = null; E.robot.corre = false; log('The teleport did not work; the hunt is suspended.'); }
    return;
  }
  if (c.fase !== 'tareas') return;
  const x = c.tareas[0];
  if (!x) return terminarCiudad();
  if (ahora - c.t0 > 45000) { log(`Could not reach ${x.npc.nombre}.`); c.tareas.shift(); c.t0 = ahora; return; }
  if (x.esperando) return;
  const n = E.ents.get(x.npc.id) || x.npc;
  if (d2(n, yo) > 2.5) { irA(Math.round(n.x), Math.round(n.y), true); proxAccion = ahora + 1200; return; }
  x.esperando = true;
  mandar({ t: 'robot_npc', npc: x.npc.id, que: x.que });
  proxAccion = ahora + 600;
}
function terminarCiudad() {
  ciudad = null; volviendo = false;
  const k = A.volverMarca ? bolsa().findIndex((x) => x && MARCA.includes(x.id)) : -1;
  if (k >= 0) { log('Supplies done. Back to the marked spot.'); usarItem(k); proxAccion = performance.now() + 3000; return; }
  E.robot.corre = false;
  log(A.volverMarca ? 'Supplies done, but there is no Mark Teleport Scroll. The hunt is suspended.' : 'Supplies done. The hunt is suspended.');
}
addEventListener('keydown', (ev) => {
  if (!ev.altKey || E.pantalla !== 'juego' || ev.target.tagName === 'INPUT' || ev.target.tagName === 'TEXTAREA') return;
  const k = ev.key.toLowerCase();
  if (k === 'r') { abrirRobot(); ev.preventDefault(); }          // "Angel Baby [Alt+R]" (45004)
  else if (k === 'd') { alternarRobot(); ev.preventDefault(); }  // 14219 "Start hunting mode" [Alt+D]
  else if (k === 'c' && A.autoataque) { fijarCentro(); log('The center point of the search has been set.'); ev.preventDefault(); }   // 10047 [Alt+C]
});

// ------------------------------------------------------------------ las listas de Supply (10076 compras, 10081 botin)
const nombreDe = (id) => { const x = bolsa().find((y) => y && y.id === id); return x ? x.nombre : `Item ${id}`; };
function listaCompras() {          // lo elegido + las pociones del auto-beber (58500) como sugerencia
  const sug = (E.ajustes.pociones || []).filter((p) => p && p.id && !A.compras.some((c) => c.id === p.id))
    .map((p) => ({ id: p.id, nombre: nombreDe(p.id), on: false }));
  return [...A.compras, ...sug];
}
function marcarCompra(c) {
  const ya = A.compras.find((x) => x.id === c.id);
  poner('compras', ya ? A.compras.map((x) => (x.id === c.id ? { ...x, on: !x.on } : x)) : [...A.compras, { id: c.id, nombre: c.nombre, on: true }]);
}
function soltarCompra(ev) {
  ev.preventDefault();
  const id = +ev.dataTransfer.getData('text/x-item');
  if (id && !A.compras.some((x) => x.id === id)) poner('compras', [...A.compras, { id, nombre: nombreDe(id), on: true }]);
}
function soltarBotin(ev, modo = 'vender') {
  ev.preventDefault();
  const id = +ev.dataTransfer.getData('text/x-item');
  if (id && !A.botin.some((x) => x.id === id)) poner('botin', [...A.botin, { id, nombre: nombreDe(id), modo }]);
}
function botinPorNombre(nombre, modo = 'vender') {
  const n = String(nombre || '').trim();
  if (n && !A.botin.some((x) => x.nombre === n)) poner('botin', [...A.botin, { nombre: n, modo }]);
}
const modoBotin = (i, modo) => poner('botin', modo ? A.botin.map((x, j) => (j === i ? { ...x, modo } : x)) : A.botin.filter((_, j) => j !== i));

// ------------------------------------------------------------------ la ventana
const num = (k, max) => ({ valorEdit: String(A[k]), onInput: (ev) => { const v = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); A[k] = v; guardar(); } });
const chk = (k, extra) => ({ check: !!A[k], clic: () => { poner(k, !A[k]); if (extra) extra(); } });
function casillaHab(k) {
  const x = A[k] != null ? infoGrupo(A[k]) : null;
  return { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const g = ev.dataTransfer.getData('text/x-grupo'); if (g !== '') poner(k, +g); }}
      onContextMenu=${(ev) => { ev.preventDefault(); poner(k, null); }}
      onMouseMove=${(ev) => tip(ev, x ? `${x.nombre} (right click: clear)` : 'Drag a skill here from the skill window.')} onMouseLeave=${() => tip(null)}>
    ${x ? html`<img src=${iconoHab(x.icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px" />` : ''}</div>` };
}
function RobotWnd() {
  const R = E.robot;
  if (R.abierta && esModerno()) return html`<${RobotM} />`;
  if (!UI.listo || !R.abierta) return null;
  const tab = (t) => ({ check: R.tab === t, clic: () => { R.tab = t; avisar(); } });
  const pag = (t) => (R.tab === t ? { mostrar: true } : { oculto: true });
  const tp = A.tp ? bolsa().find((x) => x && x.id === A.tp) : null;
  const b = {
    14210: tab(959), 14212: tab(24600), 14214: tab(10054), 14218: tab(14300), 14216: { oculto: true },
    959: pag(959), 24600: pag(24600), 10054: pag(10054), 14300: pag(14300), 10096: { oculto: true },
    14219: { check: R.corre, clic: alternarRobot },
    59766: { texto: `Profile ${R.perfil}` },
    59767: { clic: () => { guardar(); R.perfil = R.perfil === 1 ? 3 : R.perfil - 1; cargar(); avisar(); } },
    59768: { clic: () => { guardar(); R.perfil = R.perfil === 3 ? 1 : R.perfil + 1; cargar(); avisar(); } },
    // Combat
    960: chk('autoataque', () => { if (A.autoataque) fijarCentro(); }), 962: num('area', 99),
    10047: { clic: () => { fijarCentro(); log('The center point of the search has been set.'); } },
    10048: { clic: () => { const c = R.centro; aviso(c ? `Search center: ${Math.round(c.x)}, ${Math.round(c.y)} · range ${A.area}` : 'No center point set.', 'sistema'); } },
    966: casillaHab('s1'), 967: casillaHab('s2'), 10050: casillaHab('ssp'), 10053: casillaHab('sarea'),
    970: num('mp', 100), 972: chk('mpOn'), 973: chk('distancia'), 10052: num('nArea', 20),
    14100: chk('revivir'), 997: chk('jefes'),
    59761: { apagado: true, tip: 'Not available.' }, 14116: { apagado: true, tip: 'Not available.' }, 59778: { apagado: true, tip: 'Not available.' },
    // Aid
    14051: chk('auxOn'),
    14060: { html: html`<div class="mascota-lista" style="height:40px;overflow:auto">${A.aux.map((g) => { const x = infoGrupo(g);
      return html`<div class=${'mascota-fila' + (R.auxSel === g ? ' sel' : '')} style="height:14px" onClick=${() => { R.auxSel = g; avisar(); }}>${x ? x.nombre : g} · Own</div>`; })}</div>` },
    14126: { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const g = ev.dataTransfer.getData('text/x-grupo'); if (g !== '') { R.auxNuevo = +g; avisar(); } }}>
      ${R.auxNuevo != null && infoGrupo(R.auxNuevo) ? html`<img src=${iconoHab(infoGrupo(R.auxNuevo).icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px" />` : ''}</div>` },
    14072: { clic: () => { if (R.auxNuevo != null && !A.aux.includes(R.auxNuevo)) poner('aux', [...A.aux, R.auxNuevo]); } },
    14073: { clic: () => { if (R.auxSel != null) poner('aux', A.aux.filter((g) => g !== R.auxSel)); } },
    14075: { check: true }, 14076: { apagado: true }, 14077: { apagado: true }, 14078: { apagado: true },
    59789: chk('seguir'), 59790: { valorEdit: A.seguirA, onInput: (ev) => { A.seguirA = ev.target.value.slice(0, 12); guardar(); } },
    14110: { apagado: true, tip: 'Not available.' },
    2455: chk('curar'), 2456: num('curarPct', 100), 2457: chk('soloSeguido'), 2459: casillaHab('curarHab'),
    24608: chk('recoger'), 24610: num('rHp', 100), 24613: num('rSac', 100), 24616: num('rIni', 100),
    // Supply
    10063: chk('volverPots'), 10065: chk('volverRoto'), 10071: chk('volverHuecos'), 10068: num('huecos', 50),
    10067: { apagado: true, tip: 'Not available.' }, 10055: { oculto: true },
    10070: { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const it = +ev.dataTransfer.getData('text/x-item'); if (it) poner('tp', it); }}
        onContextMenu=${(ev) => { ev.preventDefault(); poner('tp', null); }} title="Teleport item (right click: clear)">
      ${tp ? html`<img src=${iconoItem(tp.icono)} draggable="false" style="position:absolute;left:0;top:0" />` : ''}</div>` },
    10072: chk('reparar'), 10073: chk('volverMarca'), 10075: chk('comprarOn'), 10080: chk('botinOn'), 10079: num('cantCompra', 9999),
    10076: { html: html`<div class="mascota-lista" style="height:60px;overflow:auto" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltarCompra}
        title="Drag an item here from a shop or your backpack">${listaCompras().map((c) => html`<div class="mascota-fila" style="height:14px;cursor:pointer"
        onClick=${() => marcarCompra(c)}>${c.on ? '☑' : '☐'} ${c.nombre}</div>`)}</div>` },
    10081: { html: html`<div class="mascota-lista" style="height:60px;overflow:auto" onDragOver=${(ev) => ev.preventDefault()} onDrop=${(ev) => soltarBotin(ev)}>
        ${A.botin.map((x, i) => html`<div class=${'mascota-fila' + (R.botinSel === i ? ' sel' : '')} style="height:14px;cursor:pointer"
          onClick=${() => { R.botinSel = i; avisar(); }}>${x.nombre} · ${x.modo === 'guardar' ? 'Store' : 'Sell'}</div>`)}</div>` },
    10087: { clic: () => { if (R.botinSel != null) modoBotin(R.botinSel, 'guardar'); } },
    10089: { clic: () => { if (R.botinSel != null) modoBotin(R.botinSel, 'vender'); } },
    10093: { clic: () => { if (R.botinSel != null) { modoBotin(R.botinSel, null); R.botinSel = null; } } },
    10091: { valorEdit: R.botinTxt || '', onInput: (ev) => { R.botinTxt = ev.target.value.slice(0, 30); } },
    10092: { clic: () => { botinPorNombre(R.botinTxt); R.botinTxt = ''; avisar(); } },
    10058: { apagado: true, tip: 'Not available.' }, 59763: { texto: 'Do not use' }, 59764: { apagado: true }, 59765: { apagado: true },
    // Course
    14301: { html: html`<div class="mascota-lista" style="height:350px;overflow:auto">${R.log.map((t) => html`<div style="height:14px">${t}</div>`)}</div>` },
    14302: { oculto: true },
    14304: { clic: () => { R.log = []; avisar(); } },
    59777: { clic: () => { const f = E.ficha || {}; log(`${f.nombre || ''} Lv ${E.barras.nivel || 1} · HP ${E.barras.hp}/${E.barras.hp_max} · MP ${E.barras.mp}/${E.barras.mp_max}`); } },
  };
  return html`<${Wnd} id=${14200} clave="robot" x=${200} y=${100} arrastrable=${true} cerrar=${() => { guardar(); R.abierta = false; avisar(); }} b=${b} />`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Las mismas opciones (el mismo A, guardado por perfil) como interruptores y numeros, con las casillas de habilidad
// donde se suelta una habilidad de la ventana de habilidades o de la barra; arriba Start / Stop y el perfil.
function Interruptor({ k, children, extra }) {
  return html`<label class="rb-op"><input type="checkbox" checked=${!!A[k]} onChange=${() => { poner(k, !A[k]); if (extra) extra(); }} /><span>${children}</span></label>`;
}
function Num({ k, max, suf }) {
  return html`<input class="rb-num" value=${A[k]} onKeyDown=${(ev) => ev.stopPropagation()}
    onInput=${(ev) => { A[k] = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); guardar(); }} />${suf ? html`<span class="tenue">${suf}</span>` : ''}`;
}
function Hab({ k, titulo }) {
  const x = A[k] != null ? infoGrupo(A[k]) : null;
  return html`<div class="rb-hab"><div class=${'sc-casilla' + (x ? '' : ' vacia')} onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const g = ev.dataTransfer.getData('text/x-grupo'); if (g !== '') poner(k, +g); }}
      onContextMenu=${(ev) => { ev.preventDefault(); poner(k, null); }}
      onMouseMove=${(ev) => tip(ev, x ? `${x.nombre} (right click: clear)` : 'Drag a skill here from the skill window or the hotbar.')} onMouseLeave=${() => tip(null)}>
    ${x ? html`<img src=${iconoHab(x.icono)} draggable="false" />` : html`<span class="dc-vacio">+</span>`}</div><span>${titulo}</span></div>`;
}
const PEST_R = [[959, 'Combat'], [24600, 'Support'], [10054, 'Supply'], [14300, 'Log']];
function RobotM() {
  const R = E.robot;
  const tp = A.tp ? bolsa().find((x) => x && x.id === A.tp) : null;
  const cerrar = () => { guardar(); R.abierta = false; avisar(); };
  let cuerpo;
  if (R.tab === 959) cuerpo = html`<div class="rb-sec">
      <${Interruptor} k="autoataque" extra=${() => { if (A.autoataque) fijarCentro(); }}>Hunt around a center point, within <${Num} k="area" max=${99} suf="tiles" /></${Interruptor}>
      <div class="fila"><button class="secundario chico" onClick=${() => { fijarCentro(); log('The center point of the search has been set.'); }}>Set center here (Alt+C)</button>
        <span class="tenue chico-txt">${R.centro ? `Center: ${Math.round(R.centro.x)}, ${Math.round(R.centro.y)}` : 'No center set'}</span></div>
      <div class="rb-habs"><${Hab} k="s1" titulo="Opening skill" /><${Hab} k="s2" titulo="Main skill" /><${Hab} k="ssp" titulo="SP skill" /><${Hab} k="sarea" titulo="Area skill" /></div>
      <div class="rb-linea">Use the area skill with at least <${Num} k="nArea" max=${20} suf="enemies" /></div>
      <${Interruptor} k="mpOn">Keep MP above <${Num} k="mp" max=${100} suf="%" /> (basic attacks below it)</${Interruptor}>
      <${Interruptor} k="distancia">Keep distance (ranged classes)</${Interruptor}>
      <${Interruptor} k="jefes">Don't attack bosses</${Interruptor}>
      <${Interruptor} k="revivir">Revive in town when I die</${Interruptor}></div>`;
  else if (R.tab === 24600) cuerpo = html`<div class="rb-sec">
      <${Interruptor} k="auxOn">Keep my buffs up</${Interruptor}>
      <div class="rb-aux">${A.aux.map((g) => { const x = infoGrupo(g);
        return html`<div class="rb-auxi" title=${(x ? x.nombre : g) + ' (click: remove)'} onClick=${() => poner('aux', A.aux.filter((y) => y !== g))}>
          ${x ? html`<img src=${iconoHab(x.icono)} />` : g}</div>`; })}
        <div class="sc-casilla chico vacia" title="Drop a buff skill here" onDragOver=${(ev) => ev.preventDefault()}
          onDrop=${(ev) => { ev.preventDefault(); const g = +ev.dataTransfer.getData('text/x-grupo'); if (g && !A.aux.includes(g)) poner('aux', [...A.aux, g]); }}><span class="dc-vacio">+</span></div></div>
      <${Interruptor} k="seguir">Follow <input class="rb-txt" value=${A.seguirA} placeholder="player name" onKeyDown=${(ev) => ev.stopPropagation()}
        onInput=${(ev) => { A.seguirA = ev.target.value.slice(0, 12); guardar(); }} /></${Interruptor}>
      <${Interruptor} k="curar">Heal teammates under <${Num} k="curarPct" max=${100} suf="% HP" /></${Interruptor}>
      <div class="rb-habs"><${Hab} k="curarHab" titulo="Healing skill" /></div>
      <${Interruptor} k="soloSeguido">Only heal the player I follow</${Interruptor}>
      <${Interruptor} k="recoger">Recall my pet when HP <${Num} k="rHp" max=${100} suf="%" />, satiety <${Num} k="rSac" max=${100} /> or closeness <${Num} k="rIni" max=${100} /></${Interruptor}></div>`;
  else if (R.tab === 10054) cuerpo = html`<div class="rb-sec">
      <p class="tenue chico-txt">Go back to town with a teleport item when:</p>
      <${Interruptor} k="volverPots">I run out of the potions I auto-drink</${Interruptor}>
      <${Interruptor} k="volverRoto">My equipment is broken</${Interruptor}>
      <${Interruptor} k="volverHuecos">My backpack has <${Num} k="huecos" max=${50} suf="free slots or fewer" /></${Interruptor}>
      <div class="rb-habs"><div class="rb-hab"><div class=${'sc-casilla' + (tp ? '' : ' vacia')} onDragOver=${(ev) => ev.preventDefault()}
          onDrop=${(ev) => { ev.preventDefault(); const it = +ev.dataTransfer.getData('text/x-item'); if (it) poner('tp', it); }}
          onContextMenu=${(ev) => { ev.preventDefault(); poner('tp', null); }} title="Drag a teleport item from your backpack (right click: clear)">
        ${tp ? html`<img src=${iconoItem(tp.icono)} />` : html`<span class="dc-vacio">+</span>`}</div><span>Teleport item</span></div></div>
      <p class="tenue chico-txt">In town, before going back:</p>
      <${Interruptor} k="reparar">Repair my equipment</${Interruptor}>
      <${Interruptor} k="comprarOn">Buy until I have <${Num} k="cantCompra" max=${9999} /> of each ticked item</${Interruptor}>
      <div class="rb-lista" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltarCompra}>
        ${listaCompras().map((c) => html`<label class="rb-li"><input type="checkbox" checked=${c.on} onChange=${() => marcarCompra(c)} /><span>${c.nombre}</span>
          ${A.compras.some((x) => x.id === c.id) ? html`<button class="chico secundario" title="Remove" onClick=${(ev) => { ev.preventDefault(); poner('compras', A.compras.filter((x) => x.id !== c.id)); }}>×</button>` : ''}</label>`)}
        <div class="tenue chico-txt">Drag items here (your auto-drink potions are suggested).</div></div>
      <${Interruptor} k="botinOn">Process loot</${Interruptor}>
      <div class="rb-lista" onDragOver=${(ev) => ev.preventDefault()} onDrop=${(ev) => soltarBotin(ev)}>
        ${A.botin.map((x, i) => html`<div class="rb-li"><span>${x.nombre}${x.id ? '' : html` <i class="tenue">(by name)</i>`}</span>
          <div class="seg"><button class=${x.modo !== 'guardar' ? 'activo' : 'secundario'} onClick=${() => modoBotin(i, 'vender')}>Sell</button>
            <button class=${x.modo === 'guardar' ? 'activo' : 'secundario'} onClick=${() => modoBotin(i, 'guardar')}>Store</button></div>
          <button class="chico secundario" title="Remove" onClick=${() => modoBotin(i, null)}>×</button></div>`)}
        <div class="fila"><input class="rb-txt" placeholder="Item name…" value=${E.robot.botinTxt || ''} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') { botinPorNombre(ev.target.value); E.robot.botinTxt = ''; avisar(); } }}
          onInput=${(ev) => { E.robot.botinTxt = ev.target.value.slice(0, 30); }} />
          <button class="chico secundario" onClick=${() => { botinPorNombre(E.robot.botinTxt); E.robot.botinTxt = ''; avisar(); }}>Add</button>
          <span class="tenue chico-txt">or drag items here</span></div></div>
      <${Interruptor} k="volverMarca">Then go back to the marked spot with a Mark Teleport Scroll and keep hunting</${Interruptor}></div>`;
  else cuerpo = html`<div class="rb-sec"><div class="rb-log">${R.log.map((t) => html`<div>${t}</div>`)}${!R.log.length ? html`<div class="tenue">Nothing yet.</div>` : ''}</div>
      <div class="fila"><button class="secundario chico" onClick=${() => { const f = E.ficha || {}; log(`${f.nombre || ''} Lv ${E.barras.nivel || 1} · HP ${E.barras.hp}/${E.barras.hp_max} · MP ${E.barras.mp}/${E.barras.mp_max}`); }}>Note my status</button>
        <button class="secundario chico" onClick=${() => { R.log = []; avisar(); }}>Clear</button></div></div>`;
  return html`<${Ventana} id="robot_m" clase="robot" titulo="Angel Baby" ancho=${440} x0=${200} y0=${100} cerrar=${cerrar}>
    <div class="rb">
      <div class="rb-cab"><button class=${R.corre ? 'peligro' : 'principal'} onClick=${alternarRobot}>${R.corre ? '■ Stop (Alt+D)' : '▶ Start (Alt+D)'}</button>
        <span class=${'rb-estado' + (R.corre ? ' on' : '')}>${R.corre ? 'Running' : 'Idle'}</span><span class="espacio"></span>
        <div class="seg">${[1, 2, 3].map((n) => html`<button class=${R.perfil === n ? 'activo' : 'secundario'} onClick=${() => { guardar(); R.perfil = n; cargar(); avisar(); }}>Profile ${n}</button>`)}</div></div>
      <div class="m-pestanas">${PEST_R.map(([t, n]) => html`<button class=${R.tab === t ? 'activa' : ''} onClick=${() => { R.tab = t; avisar(); }}>${n}</button>`)}</div>
      ${cuerpo}
    </div>
  </${Ventana}>`;
}
export { RobotWnd };
