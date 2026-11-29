// Las ventanas del cliente de MAO tal cual: wnd01..08.xml (posiciones, clases, iconos de
// setting/big5) + wndtext01..08.xml (los textos en ingles), servidos en /api/ui.json.
//
//   <${Wnd} id=${33000} x=${0} y=${0} b=${{ 33051: { texto: 'Karma' }, 33001: { valor: 50, max: 100 } }} />
//
// Clases (wnddef.xml): BASE (fondo = icon, o 9 piezas puzzle1..9), DLG_1 (el marco de las
// ventanas: piezas 30011..30019, alas arriba, titulo y la X 30033), BUTTON (icon con normal /
// focus / down / disable; check = el icono marcado), STATIC / MSTATIC / CHATSTATIC (texto con
// fcolor y el borde fbcolor1), PROGRESS (picon recortado: psHorizontal / psVertical,
// psShowPosOverMax "v / max", psShowPercent), EDIT (un input). Lo que no se puede dibujar de
// la definicion (listas, el radar, iconos de objetos) lo pone quien la usa con `b[id].html`.
//
// b[id]: { texto, html, valor, max, icono, oculto, mostrar, clic, tip, check, apagado, estado,
//          x, y, w, h, clase, estilo, onInput, valorEdit, onKeyDown, ref }
import { h } from 'preact';
import { useState, useRef, useEffect } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, alFrente, guardarAjustes, CERRABLES, MUNDO, mundoListo } from './state.js';
import { iconoUI } from './graphics.js';
import { conTeclas } from './teclas.js';

const html = htm.bind(h);

export const UI = { listo: false, v: {}, i: {}, c: {}, t: {}, p: {}, tam: {} };
// el mundo propio no tiene las ventanas del cliente: ni se piden
mundoListo.then(() => (MUNDO.propio ? null : fetch('/api/ui.json').then((r) => (r.ok ? r.json() : null)))).then((d) => {
  if (!d) return;
  UI.v = d.ventanas || {}; UI.i = d.iconos || {}; UI.c = d.colores || {}; UI.t = d.textos || {}; UI.p = d.plantillas || {};
  UI.listo = true; avisar();
}).catch(() => {});

// el tamaño natural de un icono (para las 9 piezas y las ventanas de rango 1,1)
const cargando = new Set();
export function tam(n) {
  if (!n) return null;
  if (UI.tam[n]) return UI.tam[n];
  if (!cargando.has(n)) {
    cargando.add(n);
    const im = new Image();
    im.onload = () => { UI.tam[n] = [im.naturalWidth, im.naturalHeight]; avisar(); };
    im.onerror = () => { UI.tam[n] = [0, 0]; };
    im.src = iconoUI(n);
  }
  return null;
}

function desciende(id, de, prof = 0) {
  const hs = ((UI.v[String(de)] || {}).hijos || []).map(Number);
  return hs.includes(Number(id)) || (prof < 6 && hs.some((h) => desciende(id, h, prof + 1)));
}
export function def(id, prof = 0) {
  const v = UI.v[String(id)];
  if (!v) return null;
  const pl = v.derive != null ? UI.p[String(v.derive)] : null;
  if (pl) {
    // derive de una <template> (su propio espacio de ids: 50101 es plantilla y tambien la casilla 1 de la mochila).
    // Se heredan el aspecto y los eventos; no la clase ni los textos ("1", "Test\nTest": los pone el codigo, y las
    // casillas sin clase siguen siendo huecos que llena cada ventana), ni los hijos. Se ven como antes: sin estilo propio
    // eran visibles (visible() con estilo vacio), asi que se suma wsVisible al de la plantilla
    const out = { ...pl };
    delete out.class; delete out.title; delete out.tooltext;
    for (const [k, x] of Object.entries(v)) if (x !== '' && x != null) out[k] = x;
    out.hijos = v.hijos && v.hijos.length ? v.hijos : [];
    out.estilo = v.estilo && v.estilo.length ? v.estilo : [...(pl.estilo || []).filter((e) => e !== 'wsVisible'), 'wsVisible'];
    return out;
  }
  if (v.derive && String(v.derive) !== String(id) && prof < 6) {
    // las casillas sin clase que derivan de la ventana que las contiene (57700...) son huecos que llena el
    // codigo: no heredan nada (si no, sacan el titulo y el marco de la ventana)
    if (!v.class && desciende(id, v.derive)) return { ...v, hijos: [] };
    const base = def(v.derive, prof + 1) || {};
    const out = { ...base };
    for (const [k, x] of Object.entries(v)) if (x !== '' && x != null) out[k] = x;
    // (los botones de categoria de 60001 derivan de la ventana que los contiene: sus hijos no se heredan, si no se
    // dibujaria la ventana adentro de si misma)
    out.hijos = v.hijos && v.hijos.length ? v.hijos : desciende(id, v.derive) ? [] : base.hijos || [];
    out.estilo = v.estilo && v.estilo.length ? v.estilo : base.estilo || [];
    return out;
  }
  return v;
}
export function rango(v) {
  const r = String((v && v.range) || '0,0,0,0').split(',').map((x) => parseInt(x, 10) || 0);
  while (r.length < 4) r.push(0);
  return r;
}
export const texto = (id) => conTeclas((UI.t[String(id)] || {}).title ?? (def(id) || {}).title ?? '');
export const textoTip = (id) => conTeclas((UI.t[String(id)] || {}).tooltext ?? (def(id) || {}).tooltext ?? '');
export function color(cid, estado = 'normal') {
  const c = UI.c[String(cid)];
  if (!c) return '#fff';
  const t = String(c[estado] || c.normal || '255,255,255').match(/\d+/g) || ['255', '255', '255'];
  return `rgb(${t[0]},${t[1] ?? 255},${t[2] ?? 255})`;
}
// el desplazamiento del dibujo (pos="x,y" del icono en setting): el w006_07 de la barra de atajos va a -35,-141
export function desp(n) {
  const i = UI.i[String(n)];
  if (!i || !i.pos) return [0, 0];
  const t = String(i.pos).split(',').map((x) => parseInt(x, 10) || 0);
  return [t[0] || 0, t[1] || 0];
}
const posIcono = (n) => { const [dx, dy] = desp(n); return dx || dy ? `left:${dx}px;top:${dy}px;` : ''; };
// la interfaz moderna (moderno.js; aca sin importarlo: moderno.js importa este modulo)
const moderno = () => (E.ajustes.estilo || 'moderno') === 'moderno';
const visible = (v) => !v.estilo || !v.estilo.length || v.estilo.includes('wsVisible');
const FUENTE = { 1: 12, 3: 11, 20: 12 };

// ------------------------------------------------------------------ 9 piezas
// 1 arriba-izq, 2 arriba, 3 arriba-der, 4 izq, 5 der, 6 abajo-izq, 7 abajo, 8 abajo-der, 9 fondo
export function Piezas({ ids, w, h, arriba = 0 }) {
  const t = ids.map((n) => tam(n));
  if (t.slice(0, 8).some((x) => !x)) return null;
  const [tl, tp, tr, l, r, bl, b, br] = t;
  // cada pieza va en su esquina / borde mas el pos="x,y" del icono (el marco DLG_1 tiene alas que salen
  // del rango: 30011 en -41,-34, 30013 en w-20,-34, 30016 en -41,h-22...)
  const p = ids.map((n) => desp(n));
  const conPos = p.slice(0, 8).some(([x, y]) => x || y);
  const u = (n) => `url(${iconoUI(n)})`;
  const caja = (x, y, ww, hh, n, rep) => html`<div class="wnd-pz" style=${`left:${x}px;top:${y}px;width:${Math.max(0, ww)}px;height:${Math.max(0, hh)}px;background-image:${u(n)};background-repeat:${rep}`}></div>`;
  // sin pos (las 9 piezas de siempre) las esquinas quedan adentro del rango
  // arriba: el DLG_1 deja la franja del titulo (17 px) dentro del rango, el marco empieza debajo (h)
  const k = conPos ? 0 : 1, a = arriba;
  const xTL = p[0][0], yTL = a + p[0][1], xTR = w + p[2][0] - k * tr[0], yTR = a + p[2][1];
  const xBL = p[5][0], yBL = h + p[5][1] - k * bl[1], xBR = w + p[7][0] - k * br[0], yBR = h + p[7][1] - k * br[1];
  return html`<div class="wnd-piezas" style=${`width:${w}px;height:${h}px`}>
    ${ids[8] ? (conPos ? caja(0, a, w, h - a, ids[8], 'repeat') : caja(8, tl[1] / 2, w - 16, h - tl[1] / 2 - bl[1] / 2, ids[8], 'repeat')) : ''}
    ${caja(xTL + tl[0], a + p[1][1], xTR - xTL - tl[0], tp[1], ids[1], 'repeat-x')}
    ${caja(xBL + bl[0], h + p[6][1] - k * b[1], xBR - xBL - bl[0], b[1], ids[6], 'repeat-x')}
    ${caja(p[3][0], yTL + tl[1], l[0], yBL - yTL - tl[1], ids[3], 'repeat-y')}
    ${caja(w + p[4][0] - k * r[0], yTR + tr[1], r[0], yBR - yTR - tr[1], ids[4], 'repeat-y')}
    ${caja(xTL, yTL, tl[0], tl[1], ids[0], 'no-repeat')}
    ${caja(xTR, yTR, tr[0], tr[1], ids[2], 'no-repeat')}
    ${caja(xBL, yBL, bl[0], bl[1], ids[5], 'no-repeat')}
    ${caja(xBR, yBR, br[0], br[1], ids[7], 'no-repeat')}
  </div>`;
}
export const DLG1 = [30011, 30012, 30013, 30014, 30015, 30016, 30017, 30018, 30019];
export const DLG1_AREA = [4, 20];          // (h) donde empiezan los hijos de un DLG_1 (borde y titulo)
export const DLG1_ARRIBA = 17;             // (h) la franja del titulo: la barra de 30012 (filas 17..34, pos -34) queda en 0..17

// ------------------------------------------------------------------ texto con el borde negro
// /c$N ... /c* (color N de la paleta del cliente) y /c#rrggbb en los textos de las ventanas (51360 "When the
// /c$7 green light/c* lights up..."). La paleta exacta no se midio: es aproximada.
export const PALETA = { 1: '#ffffff', 2: '#ffd84a', 3: '#7de0ff', 4: '#9eff7a', 5: '#ff8a8a', 6: '#d79bff', 7: '#ffb057',
  8: '#c0c0c0', 9: '#ffb24a', a: '#7ab8ff', b: '#ff7ad1', c: '#b0ffb0' };
function colorear(s) {
  if (typeof s !== 'string' || !s.includes('/c')) return s;
  const out = [], re = /\/c(\$[0-9a-fA-F]|#[0-9a-fA-F]{6}|\*)/g;
  let col = null, i = 0, m;
  while ((m = re.exec(s))) {
    if (m.index > i) out.push(col ? html`<span style=${`color:${col}`}>${s.slice(i, m.index)}</span>` : s.slice(i, m.index));
    col = m[1] === '*' ? null : m[1][0] === '$' ? PALETA[m[1][1].toLowerCase()] || null : m[1];
    i = re.lastIndex;
  }
  if (i < s.length) out.push(col ? html`<span style=${`color:${col}`}>${s.slice(i)}</span>` : s.slice(i));
  return html`<span>${out}</span>`;
}
export function Letras({ t, col = '#fff', borde = '#000', tam: fs = 12, alinear = 'left', w, hh, multi, clase = '' }) {
  t = conTeclas(t);
  // una linea que no entra en su ancho (los anchos del xml son para la fuente del cliente: "Hit the treasure" en un
  // boton de 50 px): se achica la letra hasta ~8 px y lo que sobre se corta, en vez de salirse del control
  if (!multi && w > 8 && typeof t === 'string') {
    const largo = t.replace(/\/c(\$[0-9a-fA-F]|#[0-9a-fA-F]{6}|\*)/g, '').length;
    const ancho = largo * fs * 0.56;
    if (ancho > w - 2) fs = Math.max(8, Math.floor(((w - 2) / (largo * 0.56)) * 10) / 10);
  }
  const sombra = borde ? `text-shadow:-1px 0 ${borde},1px 0 ${borde},0 -1px ${borde},0 1px ${borde}` : '';
  const just = alinear === 'center' ? 'center' : alinear === 'right' ? 'flex-end' : 'flex-start';
  return html`<div class=${'wnd-letras ' + clase} style=${`color:${col};${sombra};font-size:${fs}px;${!multi && w ? 'overflow:hidden;' : ''}${w ? `width:${w}px;` : ''}${hh ? `height:${hh}px;` : ''}justify-content:${just};text-align:${alinear};${multi ? 'white-space:pre-wrap;align-items:flex-start' : ''}`}>${colorear(t)}</div>`;
}

// ------------------------------------------------------------------ boton (normal / focus / down / disable)
function Boton({ v, id, bi, w, hh }) {
  const [est, setEst] = useState('normal');
  const apagado = bi.apagado ?? (v.estilo || []).includes('wsDisable');
  const marcado = bi.check;
  const ic = bi.icono ?? (marcado && v.check ? v.check : v.icon);
  const e = apagado ? 'disable' : bi.estado || est;
  const tt = bi.texto ?? texto(id);
  const tip = bi.tip ?? textoTip(id);
  const tpos = String(v.tpos || '').split(',').map((x) => parseInt(x, 10) || 0);
  const t0 = ic ? tam(ic) : null;
  const ww = w > 1 ? w : t0 ? t0[0] : 0, hhh = hh > 1 ? hh : t0 ? t0[1] : 0;
  return html`<div class=${'wnd-boton' + (apagado ? ' apagado' : '')} title=${tip ? String(tip).replace(/\\n/g, '\n') : null}
      style=${`width:${ww}px;height:${hhh}px`}
      onMouseEnter=${() => setEst('focus')} onMouseLeave=${() => setEst('normal')}
      onMouseDown=${(ev) => { if (ev.button === 0) setEst('down'); }} onMouseUp=${() => setEst('focus')}
      onClick=${(ev) => { if (!apagado && bi.clic) { ev.stopPropagation(); bi.clic(ev); } }}
      onContextMenu=${bi.derecho ? (ev) => { ev.preventDefault(); bi.derecho(ev); } : null}>
    ${ic ? html`<img src=${iconoUI(ic, e)} style=${posIcono(ic)} draggable="false" onError=${(ev) => { if (e !== 'normal') ev.target.src = iconoUI(ic); }} />` : ''}
    ${bi.html || ''}
    ${tt ? html`<div class="wnd-boton-txt" style=${`padding:${tpos[1] || 0}px 0 0 ${tpos[0] || 0}px`}>
      <${Letras} t=${tt} col=${color(v.fcolor || 30012, marcado ? 'focus' : e)} borde=${v.fbcolor1 ? color(v.fbcolor1) : '#000'} tam=${FUENTE[v.font] || 12} alinear="center" w=${ww} hh=${hhh} /></div>` : ''}
  </div>`;
}

export function Cerrar({ x, y, clic }) {
  const [e, setE] = useState('normal');
  const [dx, dy] = desp(30033);
  return html`<div class="wnd-dlg-x" style=${`left:${x + dx + 8}px;top:${y + dy + 8}px`} title="Close"
      onMouseEnter=${() => setE('focus')} onMouseLeave=${() => setE('normal')} onMouseDown=${() => setE('down')}
      onClick=${(ev) => { ev.stopPropagation(); clic(ev); }}>
    <img src=${iconoUI(30033, e)} draggable="false" style="left:-8px;top:-8px" />
  </div>`;
}

// ------------------------------------------------------------------ barra (PROGRESS)
function Progreso({ v, bi, w, hh }) {
  const est = v.estilo || [];
  const max = bi.max ?? 100, val = Math.max(0, Math.min(bi.valor ?? 0, max));
  const p = max > 0 ? val / max : 0;
  const vert = est.includes('psVertical');
  const recorte = vert ? `inset(${(1 - p) * 100}% 0 0 0)` : `inset(0 ${(1 - p) * 100}% 0 0)`;
  let txt = bi.texto;
  if (txt == null && est.includes('psShowPosOverMax')) txt = `${Math.round(bi.valor ?? 0)} / ${Math.round(max)}`;
  if (txt == null && est.includes('psShowPercent')) txt = `${(p * 100).toFixed(2)} %`;
  const t0 = v.picon ? tam(v.picon) : null;
  const ww = t0 ? t0[0] : w, hhh = t0 ? t0[1] : hh;
  return html`<div class="wnd-barra" style=${`width:${ww}px;height:${hhh}px`} title=${bi.tip ?? null}>
    ${v.picon ? html`<img src=${iconoUI(v.picon)} draggable="false" style=${`${posIcono(v.picon)}clip-path:${recorte}`} />` : ''}
    ${txt != null && txt !== '' ? html`<div class="wnd-barra-txt"><${Letras} t=${txt} col=${color(v.fcolor || 103)} tam=${FUENTE[v.font] || 11} alinear="center" w=${ww} hh=${hhh} /></div>` : ''}
  </div>`;
}

// ------------------------------------------------------------------ la ventana y sus hijos
function Nodo({ id, b, ox = 0, oy = 0, prof = 0 }) {
  const v = def(id);
  if (!v || prof > 14) return null;
  const bi = b[id] || {};
  if (bi.oculto || (!visible(v) && !bi.mostrar)) return null;
  const r = rango(v);
  const x = (bi.x ?? r[0]) + ox, y = (bi.y ?? r[1]) + oy;
  let w = bi.w ?? r[2], hh = bi.h ?? r[3];
  const cl = bi.clase || v.class || 'WND_CLASS_BASE';
  const est = v.estilo || [];
  let cuerpo = null, area = [0, 0];
  if (cl === 'WND_CLASS_DLG_1' || cl === 'WND_CLASS_DLG_2' || cl === 'WND_CLASS_DIALOG') {
    // el boton de cerrar: la bola roja con el ala (btn024, icono 30033, pos 0,-17) tapando el caracol de la
    // esquina 30013; donde lo pone el cliente lo decide el codigo (h): la bola queda sobre el caracol
    // interfaz moderna: el marco DLG_1 es un panel del tema (titulo arriba, la X redonda); el contenido sigue igual
    cuerpo = moderno() ? html`<div class="m-marco" style=${`width:${w}px;height:${hh}px`}></div>
      <div class="m-marco-titulo" style=${`width:${w}px`} onMouseDown=${bi.arrastrar}>${colorear(bi.texto ?? texto(id))}</div>
      ${bi.cerrar ? html`<button class="m-cerrar m-marco-x" title="Close" onClick=${(ev) => { ev.stopPropagation(); bi.cerrar(ev); }}>×</button>` : ''}`
      : html`<${Piezas} ids=${DLG1} w=${w} h=${hh} arriba=${DLG1_ARRIBA} />
      <div class="wnd-dlg-titulo" style=${`width:${w}px`} onMouseDown=${bi.arrastrar}><${Letras} t=${bi.texto ?? texto(id)} alinear="center" w=${w} hh=${DLG1_ARRIBA} /></div>
      ${bi.cerrar ? html`<${Cerrar} x=${w - 3} y=${0} clic=${bi.cerrar} />` : ''}`;
    cuerpo = html`${cuerpo}
      ${v.icon && !bi.sinFondo ? html`<img class="wnd-fondo" src=${iconoUI(v.icon)} style=${`left:${DLG1_AREA[0]}px;top:${DLG1_AREA[1]}px`} draggable="false" />` : ''}`;
    area = DLG1_AREA;
  } else if (cl === 'WND_CLASS_BUTTON') {
    cuerpo = html`<${Boton} v=${v} id=${id} bi=${bi} w=${w} hh=${hh} />`;
  } else if (cl === 'WND_CLASS_PROGRESS') {
    cuerpo = html`<${Progreso} v=${v} bi=${bi} w=${w} hh=${hh} />`;
  } else if (cl === 'WND_CLASS_EDIT') {
    // el fondo del campo (icon: la cajita 2353 del nombre en 59913)
    cuerpo = html`${v.icon ? html`<img class="wnd-fondo" src=${iconoUI(v.icon)} style=${posIcono(v.icon)} draggable="false" />` : ''}<input class="wnd-edit" style=${`width:${w}px;height:${hh}px;color:${color(v.fcolor || 103)};font-size:${FUENTE[v.font] || 12}px`}
      maxLength=${v.limit || 80} type=${est.includes('esPassword') ? 'password' : 'text'} value=${bi.valorEdit ?? ''} ref=${bi.ref}
      onInput=${bi.onInput} onKeyDown=${bi.onKeyDown} placeholder=${bi.placeholder || ''} />`;
  } else if (cl === 'WND_CLASS_STATIC' || cl === 'WND_CLASS_MSTATIC' || cl === 'WND_CLASS_CHATSTATIC' || cl === 'WND_CLASS_MSTATIC_EX') {
    const t = bi.texto ?? texto(id);
    const al = est.includes('ssHCenter') ? 'center' : est.includes('ssRight') ? 'right' : 'left';
    cuerpo = bi.html || (t !== '' && t != null ? html`<${Letras} t=${String(t).replace(/\\n/g, '\n')} col=${bi.col || color(v.fcolor || 103)}
      borde=${v.fbcolor1 ? color(v.fbcolor1) : '#000'} tam=${FUENTE[v.font] || 12} alinear=${al} w=${w} hh=${hh} multi=${cl !== 'WND_CLASS_STATIC'} />` : '');
  } else {
    const piezas = v.puzzle1 ? [1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => v['puzzle' + k]) : null;
    const ic = bi.icono ?? v.icon;
    const t0 = ic ? tam(ic) : null;
    if ((w <= 1 || hh <= 1) && t0) { w = t0[0]; hh = t0[1]; }
    cuerpo = html`${piezas ? html`<${Piezas} ids=${piezas} w=${w} h=${hh} />` : ''}
      ${ic ? html`<img class="wnd-fondo" src=${iconoUI(ic)} style=${posIcono(ic)} draggable="false" />` : ''}${bi.html || ''}`;
  }
  return html`<div class=${'wnd' + (bi.clic && cl !== 'WND_CLASS_BUTTON' ? ' wnd-clic' : '')} data-wnd=${id}
      style=${`left:${x}px;top:${y}px;${w > 1 ? `width:${w}px;` : ''}${hh > 1 ? `height:${hh}px;` : ''}${bi.estilo || ''}`}
      onClick=${bi.clic && cl !== 'WND_CLASS_BUTTON' ? bi.clic : null}
      onMouseMove=${bi.mover || null} onMouseLeave=${bi.salir || null}>
    ${cuerpo}
    ${(bi.hijos ?? v.hijos ?? []).slice().reverse().map((hj) => html`<${Nodo} id=${hj} b=${b} ox=${area[0]} oy=${area[1]} prof=${prof + 1} />`)}
    ${bi.extra || ''}
  </div>`;
}

// La ventana `id` en (x, y) de la pantalla (si no, la de su range). arrastrable: la mueve el
// titulo (DLG_1) o cualquier parte (las de la pantalla de juego), y recuerda la posicion en E.ventanas[clave].
export function Wnd({ id, b = {}, x, y, clave, arrastrable, cerrar, z }) {
  if (!UI.listo) return null;
  const v = def(id);
  if (!v) return null;
  const r = rango(v);
  const k = clave || `wnd${id}`;
  const st = E.ventanas[k] || (E.ventanas[k] = { abierta: true });
  const px = st.x ?? x ?? r[0], py = st.y ?? y ?? r[1];
  const ref = useRef();
  const cierre = useRef(cerrar);
  cierre.current = cerrar;
  useEffect(() => {
    if (!cerrar || (z ?? st.z) === 6) return undefined;
    CERRABLES.set(k, () => cierre.current && cierre.current());
    return () => CERRABLES.delete(k);
  }, [k, !!cerrar]);
  const arrastrar = (ev) => {
    if (ev.button !== 0) return;
    ev.preventDefault();
    alFrente(k);
    const dx = ev.clientX - px, dy = ev.clientY - py;
    const mover = (e) => {
      st.x = Math.max(-r[2] + 60, Math.min(innerWidth - 40, e.clientX - dx));
      st.y = Math.max(0, Math.min(innerHeight - 20, e.clientY - dy));
      avisar();
    };
    const soltar = () => { removeEventListener('mousemove', mover); removeEventListener('mouseup', soltar); guardarAjustes(); };
    addEventListener('mousemove', mover); addEventListener('mouseup', soltar);
  };
  const raiz = { ...(b[id] || {}), x: 0, y: 0 };
  if (cerrar) raiz.cerrar = cerrar;
  if (arrastrable) raiz.arrastrar = arrastrar;
  // las del HUD (z 6, sin barra de titulo: ficha 33000, radar 269, barra 33500, chat, botones 116, pociones
  // 58500, marcos...) se mueven arrastrandolas de cualquier lado que no sea arrastrable ni un campo de texto;
  // un clic sin mover pasa igual. La posicion queda en E.ventanas (guardarAjustes). Doble clic con Alt: a su lugar.
  const moverCuerpo = (ev) => {
    if (arrastrable || (z ?? st.z) !== 6 || ev.button !== 0 || !ev.target.closest || ev.target.closest('[draggable="true"], input, textarea, select')) return;
    const x0 = ev.clientX, y0 = ev.clientY, dx = x0 - px, dy = y0 - py;
    let movio = false;
    const mover = (e) => {
      if (!movio && Math.abs(e.clientX - x0) + Math.abs(e.clientY - y0) < 5) return;
      movio = true;
      st.x = Math.max(-r[2] + 40, Math.min(innerWidth - 30, e.clientX - dx));
      st.y = Math.max(-r[3] + 20, Math.min(innerHeight - 20, e.clientY - dy));
      avisar();
    };
    const soltar = () => {
      removeEventListener('mousemove', mover); removeEventListener('mouseup', soltar, true);
      if (movio) {
        guardarAjustes();
        const tragar = (e) => { e.stopPropagation(); e.preventDefault(); };
        addEventListener('click', tragar, { capture: true, once: true });
        setTimeout(() => removeEventListener('click', tragar, { capture: true }), 50);
      }
    };
    addEventListener('mousemove', mover); addEventListener('mouseup', soltar, true);
  };
  const reponer = (ev) => { if (!arrastrable && (z ?? st.z) === 6 && ev.altKey) { st.x = undefined; st.y = undefined; guardarAjustes(); avisar(); } };
  return html`<div class="wnd-raiz" ref=${ref} style=${`left:${px}px;top:${py}px;z-index:${z ?? st.z ?? 10}`}
      onMouseDown=${(ev) => { if (arrastrable) alFrente(k); else moverCuerpo(ev); }} onDblClick=${reponer}>
    <${Nodo} id=${id} b=${{ ...b, [id]: raiz }} />
  </div>`;
}
