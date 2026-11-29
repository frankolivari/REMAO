// Equipos (party): los marcos de los companeros (ventana 35200 de wnd06.xml), la ventana "Team"
// (59680 de wnd07.xml), invitar por nombre (310), la invitacion recibida (304), el menu del
// companero (282) y el menu de un jugador (clic derecho: "Invite to team", nuestro).
// Lo que manda el servidor: {t:'equipo', miembros:[...], lider, soy_lider, modo, ajustes} e
// {t:'invitacion_equipo', de, modo, texto}. Ver game/server/equipo.py.
import { h } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir, aviso, MUNDO, mundoListo } from './state.js';
import { al, mandar } from './network.js';
import { animarRetrato, iconoUI, CASILLA } from './graphics.js';
import { ganchosEscena, irA } from './scene.js';

const html = htm.bind(h);

// string 1959 / 1960 / 3344 / 3345 (el servidor manda el nombre del modo del equipo armado)
export const MODOS = ['Equal Split', 'Solo Mode', 'EXP Share (Loot Solo)', 'Loot Share (EXP Solo)'];
const DIFS = ['Easy', 'Medium', 'Hard'];

E.equipo = null;              // el equipo (o null)
E.invitacionEquipo = null;    // la invitacion recibida (ventana 304)
E.modoEquipo = 1;             // group.lua GROUP_DROPITEM_TYPE = 1 (Solo Mode) para invitar sin equipo
E.cursorEquipo = null;        // 'invitar' | 'ascender' | 'echar' (CURSOR_MODE_GROUPINVITE / PROMOTE / KICK)
E.menuEquipo = null;          // {x, y, nombre, i} menu 282 de un companero
E.menuJugador = null;         // {x, y, id, nombre} clic derecho sobre otro jugador
E.reclutando = false;         // mi cartel puesto (Recruit / Stop recruiting)
E.pedidoEquipo = null;        // alguien pide entrar (ventana 59655)
E.claveRecluta = null;        // {id} pidiendo la clave del cartel de otro (ventana 59669)

al('equipo', (m) => {
  E.equipo = m.miembros && m.miembros.length ? m : null;
  if (!E.equipo) { E.cursorEquipo = null; E.menuEquipo = null; }
});
al('invitacion_equipo', (m) => {
  E.invitacionEquipo = { ...m, hasta: performance.now() + 60000 };
});
al('mapa', () => { E.menuJugador = null; E.menuEquipo = null; E.claveRecluta = null; });
al('reclutar', (m) => { const e = E.ents.get(m.id); if (e) e.reclutando = m.cartel; });
al('reclutando', (m) => { E.reclutando = !!m.si; });
al('pedido_equipo', (m) => { E.pedidoEquipo = { ...m, hasta: performance.now() + 60000 }; });

// ------------------------------------------------------------------ el cartel de reclutamiento (59651)
// el dibujo w091_03 (icono 50143, 131x37) sobre la cabeza y el texto en dos renglones (59652:
// workrange 2,2,96,33); encima, la informacion (string 2923)
const FONDO = new Image();
mundoListo.then(() => { if (!MUNDO.propio) FONDO.src = iconoUI(50143); });
let cajas = [];                       // [{x0, y0, x1, y1, e}] de este cuadro
function renglones(t, n = 16) {
  const out = [];
  let linea = '';
  for (const w of String(t || '').split(/\s+/)) {
    if ((linea + ' ' + w).trim().length > n && linea) { out.push(linea); linea = w; } else linea = (linea + ' ' + w).trim();
    if (out.length === 2) break;
  }
  if (linea && out.length < 2) out.push(linea);
  return out.slice(0, 2);
}
ganchosEscena.carteles.push((ctx, ahora, wx, wy, lista) => {
  cajas = [];
  let sobre = null;
  for (const e of lista) {
    const c = e.tipo === 'jugador' && e.reclutando;
    if (!c) continue;
    const px = Math.round(e.x * CASILLA), y1 = (e.techoEtiquetas ?? (e.y * CASILLA - 80)) - 2;
    const x0 = px - 65, y0 = y1 - 37;
    if (FONDO.complete && FONDO.naturalWidth) ctx.drawImage(FONDO, x0, y0);
    else { ctx.fillStyle = 'rgba(74,47,23,.92)'; ctx.fillRect(x0, y0, 131, 37); ctx.strokeStyle = '#d9a441'; ctx.strokeRect(x0 + .5, y0 + .5, 130, 36); }
    ctx.save();
    ctx.textAlign = 'center'; ctx.font = '600 11px "Segoe UI", system-ui, sans-serif';
    const ls = renglones(c.texto);
    ls.forEach((l, i) => {
      const yy = y0 + (ls.length === 1 ? 22 : 15 + i * 13);
      ctx.lineWidth = 3; ctx.strokeStyle = '#1b0d00'; ctx.strokeText(l, x0 + 51, yy);
      ctx.fillStyle = '#ffe9a8'; ctx.fillText(l, x0 + 51, yy);
    });
    if (c.clave) { ctx.font = '9px sans-serif'; ctx.fillText('🔒', x0 + 92, y0 + 12); }      // con clave (59669)
    ctx.restore();
    const caja = { x0, y0, x1: x0 + 131, y1, e };
    cajas.push(caja);
    if (wx >= x0 && wx <= caja.x1 && wy >= y0 && wy <= y1) sobre = caja;
  }
  if (sobre) {                                      // la informacion del cartel (2923)
    const c = sobre.e.reclutando;
    const ls = sobre.e.id === E.yo ? ['Click to stop recruiting']
      : String(c.info || '').replace(/\\n/g, '\n').split('\n').concat([`${c.gente}/${c.personas} · Click to ask to join`]);
    ctx.save();
    ctx.font = '12px "Segoe UI", system-ui, sans-serif'; ctx.textAlign = 'left';
    const w = Math.max(...ls.map((l) => ctx.measureText(l).width)) + 14, h = ls.length * 16 + 8;
    const tx = sobre.x1 + 6, ty = sobre.y0;
    ctx.fillStyle = 'rgba(20,12,5,.92)'; ctx.fillRect(tx, ty, w, h);
    ctx.strokeStyle = '#d9a441'; ctx.strokeRect(tx + .5, ty + .5, w - 1, h - 1);
    ctx.fillStyle = '#ffe9a8';
    ls.forEach((l, i) => ctx.fillText(l, tx + 7, ty + 17 + i * 16));
    ctx.restore();
  }
});
const cajaEn = (wx, wy) => cajas.find((k) => wx >= k.x0 && wx <= k.x1 && wy >= k.y0 && wy <= k.y1) || null;
ganchosEscena.encima.push((wx, wy) => !!cajaEn(wx, wy));
ganchosEscena.clic.push((ev, wx, wy) => {
  const k = cajaEn(wx, wy);
  if (!k) return false;
  if (k.e.id === E.yo) mandar({ t: 'reclutar', si: false });
  else if (enEquipo()) aviso("You're already on the team.", 'malo');
  else if (k.e.reclutando.clave) E.claveRecluta = { id: k.e.id, nombre: k.e.nombre };
  else mandar({ t: 'reclutar_pedir', id: k.e.id });
  avisar();
  return true;
});

export const enEquipo = () => !!(E.equipo && E.equipo.miembros && E.equipo.miembros.length);
export const soyLider = () => !!(E.equipo && E.equipo.soy_lider);
const yo = () => (E.equipo ? E.equipo.miembros.find((x) => x.yo) : null);
export const companero = (id) => !!(E.equipo && id && E.equipo.miembros.some((x) => !x.yo && x.id === id && x.aqui));

// ------------------------------------------------------------------ escena: clics
// con un cursor de equipo, el clic sobre un jugador invita; clic derecho sobre un jugador: su menu
ganchosEscena.clic.push((ev, wx, wy, e) => {
  if (!E.cursorEquipo) return false;
  const modo = E.cursorEquipo;
  E.cursorEquipo = null;
  if (modo === 'invitar' && e && e.tipo === 'jugador' && e.id !== E.yo) {
    mandar({ t: 'equipo_invitar', id: e.id, modo: E.modoEquipo });
  } else if (modo === 'invitar') aviso('Click a player to invite.', 'malo');
  avisar();
  return true;
});
ganchosEscena.derecho.push((ev, e) => {
  if (!e || e.tipo !== 'jugador' || e.id === E.yo) return false;
  E.menuJugador = { x: ev.clientX, y: ev.clientY, id: e.id, nombre: e.nombre };
  avisar();
  return true;
});

// ------------------------------------------------------------------ marcos (35200)
function Retratito({ capas }) {
  const ref = useRef();
  const capasRef = useRef(capas);
  capasRef.current = capas;
  // la cabeza: el muñeco entero con los pies bien abajo del recuadro de 37x37 (35305)
  useEffect(() => animarRetrato(ref.current, () => ({ capas: capasRef.current, dir: 7, escala: 1, piesY: 82 }), { cada: 120 }), []);
  return html`<canvas ref=${ref} width="37" height="37" class="eq-retrato"></canvas>`;
}
function Barrita({ v, max, clase }) {
  const p = Math.max(0, Math.min(100, (100 * (v || 0)) / Math.max(1, max || 1)));
  return html`<div class=${'eq-barra ' + clase}><div style=${`width:${p}%`}></div></div>`;
}
export function MarcosEquipo() {
  if (!enEquipo()) return null;
  const otros = E.equipo.miembros.map((x, i) => ({ ...x, i })).filter((x) => !x.yo);
  const clic = (x) => {
    if (E.cursorEquipo === 'ascender' || E.cursorEquipo === 'echar') {
      mandar({ t: E.cursorEquipo === 'ascender' ? 'equipo_lider' : 'equipo_echar', nombre: x.nombre });
      E.cursorEquipo = null; avisar(); return;
    }
    if (x.aqui && x.id) { E.objetivo = x.id; avisar(); }          // para lanzarle habilidades de apoyo
  };
  const doble = (x) => { if (x.aqui) irA(x.x, x.y); };             // game.autowalktopartner
  const menu = (ev, x) => { ev.preventDefault(); E.menuEquipo = { x: ev.clientX, y: ev.clientY, nombre: x.nombre, i: x.i }; avisar(); };
  return html`<div class="eq-marcos">${otros.map((x) => html`
    <div class=${'eq-marco' + (x.aqui ? '' : ' lejos') + (x.muerto ? ' caido' : '') + (E.objetivo && E.objetivo === x.id ? ' elegido' : '')}
        onClick=${() => clic(x)} onDblClick=${() => doble(x)} onContextMenu=${(ev) => menu(ev, x)}
        title=${x.conectado ? (x.aqui ? x.nombre : `${x.nombre} · ${x.mapa_nombre}`) : `${x.nombre} (offline)`}>
      ${x.nombre === E.equipo.lider ? html`<span class="eq-capitan" title="Captain">♛</span>` : ''}
      <${Retratito} capas=${x.capas} />
      <div class="eq-datos">
        <div class="eq-nombre">${x.nombre}</div>
        <div class="eq-nivel">Lv ${x.nivel}${x.conectado ? '' : ' · offline'}</div>
        <${Barrita} v=${x.hp} max=${x.hp_max} clase="hp" />
        <${Barrita} v=${x.mp} max=${x.mp_max} clase="mp" />
      </div>
    </div>`)}</div>`;
}

// ------------------------------------------------------------------ menus
function Menu({ x, y, cerrar, children }) {
  useEffect(() => {
    const f = () => cerrar();
    const t = setTimeout(() => addEventListener('click', f), 0);
    return () => { clearTimeout(t); removeEventListener('click', f); };
  }, []);
  return html`<div class="eq-menu" style=${`left:${Math.min(x, innerWidth - 170)}px;top:${Math.min(y, innerHeight - 120)}px`}
    onClick=${(ev) => ev.stopPropagation()}>${children}</div>`;
}
export function MenusEquipo() {
  const mj = E.menuJugador, me = E.menuEquipo;
  const c1 = () => { E.menuJugador = null; avisar(); };
  const c2 = () => { E.menuEquipo = null; avisar(); };
  const puedeInvitar = !enEquipo() || soyLider();
  return html`
    ${mj ? html`<${Menu} x=${mj.x} y=${mj.y} cerrar=${c1}>
      <div class="eq-menu-titulo">${mj.nombre}</div>
      <button disabled=${!puedeInvitar || companero(mj.id)} onClick=${() => { mandar({ t: 'equipo_invitar', id: mj.id, modo: E.modoEquipo }); c1(); }}>Invite to team</button>
      <button onClick=${() => { mandar({ t: 'comercio_invitar', id: mj.id }); c1(); }}>Trade</button>
      <button onClick=${() => { mandar({ t: 'inspeccionar', id: mj.id }); c1(); }}>View equipment</button>
      <button onClick=${() => { mandar({ t: 'amigo_invitar', id: mj.id }); c1(); }}>Add friend</button>
      <button onClick=${() => { mandar({ t: 'negra', nombre: mj.nombre }); c1(); }}>Blacklist</button>
    </${Menu}>` : ''}
    ${me ? html`<${Menu} x=${me.x} y=${me.y} cerrar=${c2}>
      <div class="eq-menu-titulo">${me.nombre}</div>
      <button onClick=${() => { mandar({ t: 'equipo_salir' }); c2(); }}>Leave the team</button>
      <button disabled=${!soyLider()} onClick=${() => { mandar({ t: 'equipo_lider', nombre: me.nombre }); c2(); }}>Make team leader</button>
      <button disabled=${!soyLider()} onClick=${() => { mandar({ t: 'equipo_echar', nombre: me.nombre }); c2(); }}>Kicked off the team</button>
    </${Menu}>` : ''}`;
}

// ------------------------------------------------------------------ la invitacion (304)
export function InvitacionEquipo() {
  const iv = E.invitacionEquipo;
  if (!iv) return null;
  const responder = (si) => { mandar({ t: 'equipo_responder', de: iv.de, si }); E.invitacionEquipo = null; avisar(); };
  if (performance.now() > iv.hasta) { E.invitacionEquipo = null; return null; }
  const lineas = String(iv.texto || '').replace(/\\n/g, '\n').split('\n');
  return html`<div class="eq-invitacion ventana">
    <div class="ventana-cuerpo">
      ${lineas.map((l) => html`<div>${l}</div>`)}
      <div class="eq-botones"><button onClick=${() => responder(true)}>Accept</button>
        <button class="secundario" onClick=${() => responder(false)}>Decline</button></div>
    </div>
  </div>`;
}

// ------------------------------------------------------------------ pedir entrar (59655) y la clave (59669)
export function PedidosEquipo() {
  const pd = E.pedidoEquipo, cl = E.claveRecluta;
  const [clave, setClave] = useState('');
  if (pd && performance.now() > pd.hasta) E.pedidoEquipo = null;
  const responder = (si) => { mandar({ t: 'reclutar_responder', de: pd.de, si }); E.pedidoEquipo = null; avisar(); };
  const mandarClave = () => { mandar({ t: 'reclutar_pedir', id: cl.id, clave }); setClave(''); E.claveRecluta = null; avisar(); };
  return html`
    ${E.pedidoEquipo ? html`<div class="eq-invitacion ventana"><div class="ventana-cuerpo">
      <div>${pd.texto}</div><div class="tenue">Lv ${pd.nivel}</div>
      <div class="eq-botones"><button onClick=${() => responder(true)}>Accept</button>
        <button class="secundario" onClick=${() => responder(false)}>Decline</button></div></div></div>` : ''}
    ${cl ? html`<div class="eq-invitacion ventana eq-clave"><div class="ventana-cuerpo">
      <div>This team has a password. Enter it to join:</div>
      <input maxLength="8" value=${clave} onInput=${(ev) => setClave(ev.target.value)} onKeyDown=${(ev) => { if (ev.key === 'Enter') mandarClave(); }} />
      <div class="eq-botones"><button onClick=${mandarClave}>OK</button>
        <button class="secundario" onClick=${() => { E.claveRecluta = null; avisar(); }}>Cancel</button></div></div></div>` : ''}`;
}

// ------------------------------------------------------------------ la ventana "Team" (59680)
function Flechas({ etiqueta, valor, menos, mas, activo = true }) {
  return html`<div class="eq-fila"><span class="eq-etq">${etiqueta}</span>
    <button class="eq-flecha" disabled=${!activo} onClick=${menos}>◀</button>
    <span class="eq-valor">${valor}</span>
    <button class="eq-flecha" disabled=${!activo} onClick=${mas}>▶</button></div>`;
}
export function VentanaEquipo({ Ventana }) {
  const [nombre, setNombre] = useState('');
  const [porNombre, setPorNombre] = useState(false);
  const eq = E.equipo, lider = soyLider(), hay = enEquipo();
  const a = (eq && eq.ajustes) || E.ajustesEquipo || (E.ajustesEquipo = { dificultad: 0, nivel: 1, personas: 2, clave: '', mensaje: '' });
  const modo = hay ? eq.modo : E.modoEquipo;
  const editable = !hay || lider;
  const ajustar = (k, v) => {
    if (hay) mandar({ t: 'equipo_ajustes', [k]: v });
    else { a[k] = v; avisar(); }
  };
  const nivel = (d) => {                                     // OnGroupChangeLevel: 1, 5, 10 ... 110
    let n = a.nivel;
    if (d < 0) n = n === 5 ? 1 : n - 5; else n = n === 1 ? 5 : n + 5;
    if (n > 110) n = 1; if (n < 1) n = 110;
    ajustar('nivel', n);
  };
  const personas = (d) => { let n = a.personas + d; if (n < 2) n = 5; if (n > 5) n = 2; ajustar('personas', n); };
  const cambiarModo = (d) => {
    const n = (modo + d + 4) % 4;
    if (hay) mandar({ t: 'equipo_modo', modo: n }); else { E.modoEquipo = n; avisar(); }
  };
  const invitarNombre = () => {
    if (nombre.trim()) mandar({ t: 'equipo_invitar', nombre: nombre.trim(), modo: E.modoEquipo });
    setNombre(''); setPorNombre(false);
  };
  const lleno = hay && eq.miembros.length >= (eq.max || 5);
  if (document.documentElement.classList.contains('moderno')) {
    const fl = (etq, valor, menos, mas) => html`<div class="tq-aj"><span>${etq}</span><div class="tq-flechas">
      <button class="secundario" disabled=${!editable} onClick=${menos}>‹</button><span>${valor}</span>
      <button class="secundario" disabled=${!editable} onClick=${mas}>›</button></div></div>`;
    const pct = (v, m) => Math.max(0, Math.min(100, (100 * (v || 0)) / Math.max(1, m || 1)));
    return html`<${Ventana} id="equipo" titulo=${hay ? `Team · ${eq.miembros.length} / ${eq.max || 5}` : 'Team'} ancho=${420}>
      <div class="tq">
        ${hay ? html`<div class="tq-miembros">${eq.miembros.map((x) => html`<div class=${'tq-m' + (x.aqui || x.yo ? '' : ' lejos')}>
            <span class="tq-cap">${x.nombre === eq.lider ? '♛' : ''}</span>
            <div><b>${x.nombre}${x.yo ? ' (you)' : ''}</b><small>Lv ${x.nivel}${x.conectado ? (x.aqui || x.yo ? '' : ` · ${x.mapa_nombre}`) : ' · offline'}</small></div>
            <div class="tq-barras"><div class="eq-barra hp"><div style=${`width:${pct(x.hp, x.hp_max)}%`}></div></div>
              <div class="eq-barra mp"><div style=${`width:${pct(x.mp, x.mp_max)}%`}></div></div></div>
            <div class="tq-acc">${lider && !x.yo ? html`<button class="secundario" title="Make captain" onClick=${() => mandar({ t: 'equipo_lider', nombre: x.nombre })}>♛</button>
              <button class="secundario" title="Kick out" onClick=${() => mandar({ t: 'equipo_echar', nombre: x.nombre })}>✕</button>` : ''}</div></div>`)}</div>`
          : html`<div class="tenue chico-txt">You are not in a team. Invite players by name, click them in the world, or put up a recruiting sign.</div>`}
        <h5>Settings${editable ? '' : ' (captain only)'}</h5>
        <div class="tq-ajustes">
          ${fl('Loot and EXP', MODOS[modo], () => cambiarModo(-1), () => cambiarModo(1))}
          ${fl('Difficulty', DIFS[a.dificultad] || DIFS[0], () => ajustar('dificultad', (a.dificultad + 2) % 3), () => ajustar('dificultad', (a.dificultad + 1) % 3))}
          ${fl('Min. level', a.nivel, () => nivel(-1), () => nivel(1))}
          ${fl('Team size', a.personas, () => personas(-1), () => personas(1))}
          <label class="tq-aj"><span>Password</span><input maxLength="8" value=${a.clave || ''} disabled=${!editable} onKeyDown=${(ev) => ev.stopPropagation()} onChange=${(ev) => ajustar('clave', ev.target.value)} /></label>
          <label class="tq-aj"><span>Sign message</span><input maxLength="16" value=${a.mensaje || ''} disabled=${!editable} onKeyDown=${(ev) => ev.stopPropagation()} onChange=${(ev) => ajustar('mensaje', ev.target.value)} /></label>
        </div>
        <div class="tq-invitar"><input maxLength="12" placeholder="Player name" value=${nombre} disabled=${hay && (!lider || lleno)}
            onInput=${(ev) => setNombre(ev.target.value)} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') invitarNombre(); }} />
          <button class="principal" disabled=${(hay && (!lider || lleno)) || !nombre.trim()} onClick=${invitarNombre}>Invite</button>
          <button class=${E.cursorEquipo === 'invitar' ? 'activo' : 'secundario'} disabled=${hay && (!lider || lleno)} title="Then click a player in the world"
            onClick=${() => { E.cursorEquipo = E.cursorEquipo === 'invitar' ? null : 'invitar'; if (E.cursorEquipo) aviso('Click the player you want to invite.', 'sistema'); avisar(); }}>Pick…</button></div>
        <div class="tq-botones">
          <button class=${E.reclutando ? 'activo' : 'secundario'} disabled=${hay && (!lider || lleno)}
            onClick=${() => mandar(E.reclutando ? { t: 'reclutar', si: false }
              : { t: 'reclutar', si: true, modo, dificultad: a.dificultad, nivel: a.nivel, personas: a.personas, clave: a.clave || '', mensaje: a.mensaje || '' })}>
            ${E.reclutando ? 'Stop recruiting' : 'Recruit'}</button>
          <button class="secundario" onClick=${() => mandar({ t: 'reiniciar_copias' })} title="Close your instances that have nobody inside">Reset instances</button>
          <span class="espacio" style="flex:1"></span>
          ${hay ? html`<button class="secundario" onClick=${() => mandar({ t: 'equipo_salir' })}>Leave</button>` : ''}
          ${hay && lider ? html`<button class="peligro" onClick=${() => mandar({ t: 'equipo_disolver' })}>Disband</button>` : ''}
        </div>
      </div>
    </${Ventana}>`;
  }
  return html`<${Ventana} id="equipo" titulo="Team" ancho=${300}>
    <div class="eq-ventana">
      <div class="eq-sub">Team settings</div>
      <div class="eq-fila"><span class="eq-etq">Type</span><span class="eq-valor tenue">----</span></div>
      <div class="eq-fila"><span class="eq-etq">Instance</span><span class="eq-valor tenue">----</span></div>
      <${Flechas} etiqueta="Difficulty" valor=${DIFS[a.dificultad] || DIFS[0]} activo=${editable}
        menos=${() => ajustar('dificultad', (a.dificultad + 2) % 3)} mas=${() => ajustar('dificultad', (a.dificultad + 1) % 3)} />
      <${Flechas} etiqueta="Level" valor=${a.nivel} activo=${editable} menos=${() => nivel(-1)} mas=${() => nivel(1)} />
      <${Flechas} etiqueta="Team Size" valor=${a.personas} activo=${editable} menos=${() => personas(-1)} mas=${() => personas(1)} />
      <${Flechas} etiqueta="Team Mode" valor=${MODOS[modo]} activo=${editable} menos=${() => cambiarModo(-1)} mas=${() => cambiarModo(1)} />
      <div class="eq-fila"><span class="eq-etq">Password</span>
        <input maxLength="8" value=${a.clave || ''} disabled=${!editable} onChange=${(ev) => ajustar('clave', ev.target.value)} /></div>
      <div class="eq-fila"><span class="eq-etq">Message</span>
        <input maxLength="16" value=${a.mensaje || ''} disabled=${!editable} onChange=${(ev) => ajustar('mensaje', ev.target.value)} /></div>
      ${hay ? html`<div class="eq-lista">${eq.miembros.map((x) => html`<div class=${x.aqui || x.yo ? '' : 'tenue'}>
          ${x.nombre === eq.lider ? '♛ ' : ''}${x.nombre} <span class="tenue">Lv ${x.nivel}${x.conectado ? (x.aqui || x.yo ? '' : ` · ${x.mapa_nombre}`) : ' · offline'}</span></div>`)}</div>` : ''}
      ${porNombre ? html`<div class="eq-fila eq-nombre-inv"><span class="eq-etq">Enter name:</span>
          <input maxLength="12" value=${nombre} onInput=${(ev) => setNombre(ev.target.value)}
            onKeyDown=${(ev) => { if (ev.key === 'Enter') invitarNombre(); if (ev.key === 'Escape') setPorNombre(false); }} />
          <button onClick=${invitarNombre}>OK</button></div>` : ''}
      <div class="eq-botonera">
        <button disabled=${hay && (!lider || lleno)} class=${E.reclutando ? 'activo' : ''}
          title=${E.reclutando ? 'Stop recruiting' : 'Put up a recruiting sign over your head'}
          onClick=${() => mandar(E.reclutando ? { t: 'reclutar', si: false }
            : { t: 'reclutar', si: true, modo, dificultad: a.dificultad, nivel: a.nivel, personas: a.personas, clave: a.clave || '', mensaje: a.mensaje || '' })}>
          ${E.reclutando ? 'Stop recruiting' : 'Recruit'}</button>
        <button disabled=${hay && (!lider || lleno)} onClick=${() => setPorNombre(!porNombre)}>Send invitation</button>
        <button disabled=${hay && (!lider || lleno)} class=${E.cursorEquipo === 'invitar' ? 'activo' : ''}
          onClick=${() => { E.cursorEquipo = E.cursorEquipo === 'invitar' ? null : 'invitar'; if (E.cursorEquipo) aviso('Click the player you want to invite.', 'sistema'); avisar(); }}>Invite team</button>
        <button disabled=${!hay || !lider} class=${E.cursorEquipo === 'ascender' ? 'activo' : ''}
          onClick=${() => { E.cursorEquipo = 'ascender'; aviso('Click a teammate\'s frame to make them captain.', 'sistema'); avisar(); }}>Make team leader</button>
        <button disabled=${!hay || !lider} class=${E.cursorEquipo === 'echar' ? 'activo' : ''}
          onClick=${() => { E.cursorEquipo = 'echar'; aviso('Click a teammate\'s frame to kick them out.', 'sistema'); avisar(); }}>Kick out a player</button>
        <button disabled=${!hay} onClick=${() => mandar({ t: 'equipo_salir' })}>Leave the team</button>
        <button disabled=${!hay || !lider} onClick=${() => mandar({ t: 'equipo_disolver' })}>Disband the team</button>
        <button onClick=${() => mandar({ t: 'reiniciar_copias' })} title="Close your instances that have nobody inside">Level reset</button>
      </div>
    </div>
  </${Ventana}>`;
}
export function abrirEquipo() {
  const ab = !(E.ventanas.equipo && E.ventanas.equipo.abierta);
  abrir('equipo', 'alternar');
  if (ab) mandar({ t: 'equipo' });
}
