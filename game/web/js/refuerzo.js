// Usar un objeto sobre otro (cursor del cliente): la piedra de refuerzo 強化道具 (modo 14), la gema 寶石 (modo 12) y el
// Gem Remover (使用公式 39, modo 35). Clic en el objeto y despues en el equipo (de la mochila o puesto):
//   refuerzo: pide la tasa (C->S 0x151 -> S->C 401) y confirma en 23600 (736 / 3814) -> C->S 0x2E;
//   gema: confirma en 23600 con 735 (la probabilidad de la tabla del cliente) -> C->S 0x2E;
//   quitar gema: la ventana 59801 para elegir la gema (◀ ▶) -> C->S 0x2E con el indice.
// Ver game/server/refuerzo.py y game/server/gemas.py.
import { h } from 'preact';
import { useEffect } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
E.objCursor = null;           // {k, tipo: 'refuerzo' | 'gema' | 'quitar_gema'}
E.objConf = null;
E.gemasQuitar = null;
al('refuerzo_tasa', (m) => { E.objConf = m.mostrar ? { ...m, tipo: 'refuerzo' } : null; });
al('objeto_conf', (m) => { E.objConf = m; });
al('gemas_quitar', (m) => { E.gemasQuitar = { ...m, i: 0 }; });
al('recast_conf', (m) => { E.recastConf = m; });
al('verdes_quitar', (m) => { E.verdesQuitar = m; });
al('mapa', () => { E.objCursor = null; E.objConf = null; E.gemasQuitar = null; E.recastConf = null; E.verdesQuitar = null; });

const TEXTO = { refuerzo: 'Click the equipment you want to enhance', gema: 'Click the equipment to set the gem in',
  quitar_gema: 'Click the equipment to remove a gem from', recast: 'Click the equipment to recast its green attributes',
  quitar_verde: 'Click the equipment to remove a green attribute from', manteca: 'Click the pet item to separate a fused pet from', mender: 'Click the equipment to repair',
  grabar: 'Click the Diamond you want to engrave', evo_sec: 'Click the main pet whose fused secondary pet you want to evolve' };
export function empezarCursor(k, tipo) { E.objCursor = { k, tipo }; aviso(`${TEXTO[tipo] || 'Click the target'} (right click to cancel).`, 'sistema'); avisar(); }
export const empezarRefuerzo = (k) => empezarCursor(k, 'refuerzo');
export function cancelarRefuerzo() { if (E.objCursor) { E.objCursor = null; avisar(); } }
export const cursorActivo = () => !!E.objCursor;
// el clic sobre un objeto mientras hay cursor: true si lo tomo
export function clicRefuerzo(destino) {
  const c = E.objCursor;
  if (!c) return false;
  if (destino.cont === 'bolsa' && destino.k === c.k) return true;
  mandar({ t: { refuerzo: 'refuerzo_tasa', gema: 'gema_tasa', quitar_gema: 'gema_lista', recast: 'recast_conf', quitar_verde: 'verde_lista', manteca: 'manteca_lista', mender: 'mender', grabar: 'grabar', evo_sec: 'evo_sec' }[c.tipo],
    k: c.k, destino });
  E.objCursor = null;
  avisar();
  return true;
}

function Confirma() {
  const m = E.objConf;
  if (!m) return null;
  const cerrar = () => { E.objConf = null; avisar(); };
  return html`<${Wnd} id=${23600} clave="refuerzo_conf" x=${Math.round(innerWidth / 2 - 142)} y=${Math.round(innerHeight / 2 - 120)} z=${70} b=${{
    23601: { texto: String(m.texto || '').replace(/\\n/g, '\n') },
    23602: { clic: () => { mandar({ t: m.tipo === 'gema' ? 'gema' : 'refuerzo', k: m.k, destino: m.destino }); cerrar(); } },
    23603: { clic: cerrar },
  }} />`;
}
function QuitarGema() {
  const q = E.gemasQuitar;
  if (!q || !q.gemas.length) return null;
  const g = q.gemas[q.i % q.gemas.length];
  const cerrar = () => { E.gemasQuitar = null; avisar(); };
  return html`<${Wnd} id=${59801} clave="gema_quitar" x=${Math.round(innerWidth / 2 - 100)} y=${Math.round(innerHeight / 2 - 80)} z=${70} b=${{
    59803: { clic: () => { mandar({ t: 'gema_quitar', k: q.k, destino: q.destino, i: q.i % q.gemas.length }); cerrar(); } },
    59804: { clic: cerrar },
    59805: { html: html`<img src=${iconoItem(g.icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px"
      onMouseMove=${(ev) => tip(ev, tipItem(g))} onMouseLeave=${() => tip(null)} />` },
    59806: { clic: () => { q.i = (q.i + 1) % q.gemas.length; avisar(); } },
    59807: { clic: () => { q.i = (q.i + q.gemas.length - 1) % q.gemas.length; avisar(); } },
  }} />`;
}

// 57600 "Use hammer on this item?": el atributo, el valor actual (verde si lo tiene) y "Current bonus change range" 0 - 上限;
// OK ("OK/Tap again") martilla y la ventana sigue abierta
function Recast() {
  const m = E.recastConf;
  if (!m) return null;
  const cerrar = () => { E.recastConf = null; avisar(); };
  const col = (f) => m.filas.map(f).join('\n');
  return html`<${Wnd} id=${57600} clave="recast_conf" x=${40} y=${40} z=${70} arrastrable=${true} b=${{
    57602: { texto: col((x) => x.nombre) },
    57603: { texto: col((x) => (x.actual ? `/c#00FF00${x.actual}/c*` : '0')) },
    57604: { texto: col((x) => `/c#00FF00 0 - ${x.max}/c*`) },
    57605: { clic: () => { mandar({ t: 'recast', k: m.k, destino: m.destino }); setTimeout(() => mandar({ t: 'recast_conf', k: m.k, destino: m.destino }), 400); } },
    57606: { clic: cerrar },
  }} />`;
}
// 57650 "Select attribute": los verdes del objeto ("%s /c#00FF00+%d/c*"); el elegido se saca
function QuitarVerde() {
  const m = E.verdesQuitar;
  if (!m) return null;
  const cerrar = () => { E.verdesQuitar = null; avisar(); };
  const b = {};
  for (let i = 0; i < 5; i++) {
    const v = m.verdes[i];
    b[57652 + i] = v ? { mostrar: true, w: 110, html: html`<div class="verde-opcion" onClick=${() => { mandar({ t: 'verde_quitar', k: m.k, destino: m.destino, i }); cerrar(); }}>
      ${v.nombre} <span style="color:#00ff00">+${v.valor}</span></div>` } : { oculto: true };
  }
  return html`<${Wnd} id=${57650} clave="verde_quitar" x=${Math.round(innerWidth / 2 - 65)} y=${Math.round(innerHeight / 2 - 85)} z=${70} b=${b} />
    <div style="position:fixed;inset:0;z-index:69" onClick=${cerrar}></div>`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Los mismos cuatro dialogos como tarjetas: la piedra (o gema) y el objeto, el +N que sigue, la probabilidad en una barra
// y el costo; quitar una gema es elegirla de una fila; el martillo muestra la tabla de rangos; quitar un verde, la lista.
const limpio = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').replace(/\\n/g, '\n');
const objeto = (d) => (!d ? null : d.cont === 'equipo' ? (E.bolsa.equipo || {})[d.r] : (E.bolsa.bolsa || [])[d.k]);
const fmt = (n) => Math.round(Number(n || 0)).toLocaleString('en-US');
function Icono({ it, extra }) {
  if (!it) return html`<div class="rf-icono vacio"></div>`;
  return html`<div class="rf-icono" onMouseMove=${(ev) => tip(ev, tipItem(it))} onMouseLeave=${() => tip(null)}>
    <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${extra ? html`<span>${extra}</span>` : ''}</div>`;
}
function Modal({ titulo, children, cerrar, ancho = 340 }) {
  useEffect(() => {
    const k = (ev) => { if (ev.key === 'Escape') { ev.stopPropagation(); cerrar(); } };
    addEventListener('keydown', k, true); return () => removeEventListener('keydown', k, true);
  });
  return html`<div class="m-velo" onMouseDown=${cerrar}></div>
    <div class="m-confirmar rf" style=${`width:${ancho}px;left:${innerWidth / 2 - ancho / 2}px;top:${Math.max(20, innerHeight / 2 - 170)}px`}>
      <div class="t">${titulo}</div>${children}</div>`;
}
function ConfirmaM() {
  const m = E.objConf;
  if (!m) return null;
  const cerrar = () => { E.objConf = null; avisar(); };
  const ok = () => { mandar({ t: m.tipo === 'gema' ? 'gema' : 'refuerzo', k: m.k, destino: m.destino }); cerrar(); };
  const piedra = (E.bolsa.bolsa || [])[m.k], obj = objeto(m.destino);
  const ref = m.tipo === 'refuerzo';
  // la probabilidad: la del refuerzo viene sola; la de la gema esta en el texto 735 ("... %d%%")
  const pct = ref ? m.tasa : +((limpio(m.texto).match(/(\d+)\s*%/) || [])[1] ?? NaN);
  const col = pct >= 70 ? '#4ade80' : pct >= 40 ? '#facc15' : '#f87171';
  return html`<${Modal} titulo=${ref ? 'Enhance' : 'Set gem'} cerrar=${cerrar}>
    <div class="rf-fila"><${Icono} it=${piedra} /><span class="rf-flecha">→</span><${Icono} it=${obj} extra=${obj && obj.ref ? `+${obj.ref}` : ''} />
      ${ref ? html`<span class="rf-flecha">⇒</span><div class="rf-nivel">+${m.nivel}</div>` : ''}</div>
    <div class="rf-nombre">${obj ? obj.nombre : ''}</div>
    ${!Number.isNaN(pct) ? html`<div class="rf-tasa"><div class="rf-tasa-barra"><i style=${`width:${pct}%;background:${col}`}></i></div>
      <b style=${`color:${col}`}>${pct}%</b><span class="tenue">chance</span></div>` : ''}
    ${ref && m.costo ? html`<div class="rf-costo"><span class="tm-oro"><i></i>${fmt(m.costo)}</span><span class="tenue">silver</span></div>` : ''}
    ${ref ? (pct < 100 ? html`<div class="rf-aviso">⚠ If it fails, the item is destroyed.</div>` : html`<div class="tenue chico-txt" style="text-align:center">This step cannot fail.</div>`) : html`<div class="rf-texto">${limpio(m.texto)}</div>`}
    <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button>
      <button class=${ref ? 'peligro' : 'principal'} autofocus onClick=${ok}>${ref ? `Enhance to +${m.nivel}` : 'Set it'}</button></div>
  </${Modal}>`;
}
function QuitarGemaM() {
  const q = E.gemasQuitar;
  if (!q || !q.gemas.length) return null;
  const cerrar = () => { E.gemasQuitar = null; avisar(); };
  return html`<${Modal} titulo="Remove a gem" cerrar=${cerrar}>
    <div class="tenue">Pick the gem to take out of ${(objeto(q.destino) || {}).nombre || 'the item'}.</div>
    <div class="rf-gemas">${q.gemas.map((g, i) => html`<button class=${'rf-gema' + (i === q.i ? ' sel' : '')} onClick=${() => { q.i = i; avisar(); }}
        onMouseMove=${(ev) => tip(ev, tipItem(g))} onMouseLeave=${() => tip(null)}><img src=${iconoItem(g.icono)} /><span>${g.nombre}</span></button>`)}</div>
    <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button>
      <button class="principal" onClick=${() => { mandar({ t: 'gema_quitar', k: q.k, destino: q.destino, i: q.i % q.gemas.length }); cerrar(); }}>Remove</button></div>
  </${Modal}>`;
}
function RecastM() {
  const m = E.recastConf;
  if (!m) return null;
  const cerrar = () => { E.recastConf = null; avisar(); };
  return html`<${Modal} titulo="Recast green attributes" cerrar=${cerrar} ancho=${380}>
    <div class="rf-fila"><${Icono} it=${(E.bolsa.bolsa || [])[m.k]} /><span class="rf-flecha">→</span><${Icono} it=${objeto(m.destino)} /></div>
    <table class="rf-tabla"><thead><tr><th>Attribute</th><th>Now</th><th>Range</th></tr></thead>
      <tbody>${m.filas.map((x) => html`<tr><td>${x.nombre}</td><td class=${x.actual ? 'verde' : 'tenue'}>${x.actual || 0}</td><td class="verde">0 – ${x.max}</td></tr>`)}</tbody></table>
    <div class="tenue chico-txt">Each hammer rolls the values again. The window stays open so you can keep hammering.</div>
    <div class="botones"><button class="secundario" onClick=${cerrar}>Close</button>
      <button class="principal" onClick=${() => { mandar({ t: 'recast', k: m.k, destino: m.destino }); setTimeout(() => mandar({ t: 'recast_conf', k: m.k, destino: m.destino }), 400); }}>Hammer</button></div>
  </${Modal}>`;
}
function QuitarVerdeM() {
  const m = E.verdesQuitar;
  if (!m) return null;
  const cerrar = () => { E.verdesQuitar = null; avisar(); };
  return html`<${Modal} titulo="Remove a green attribute" cerrar=${cerrar}>
    <div class="rf-verdes">${m.verdes.map((v, i) => html`<button class="secundario" onClick=${() => { mandar({ t: 'verde_quitar', k: m.k, destino: m.destino, i }); cerrar(); }}>
      ${v.nombre} <b class="verde">+${v.valor}</b></button>`)}</div>
    <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button></div>
  </${Modal}>`;
}

export function RefuerzoWnd() {
  if (esModerno()) return html`<${ConfirmaM} /><${QuitarGemaM} /><${RecastM} /><${QuitarVerdeM} />`;
  if (!UI.listo) return null;
  return html`<${Confirma} /><${QuitarGema} /><${Recast} /><${QuitarVerde} />`;
}
