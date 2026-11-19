// Usar un objeto sobre otro (cursor del cliente): la piedra de refuerzo 強化道具 (modo 14), la gema 寶石 (modo 12) y el
// Gem Remover (使用公式 39, modo 35). Clic en el objeto y despues en el equipo (de la mochila o puesto):
//   refuerzo: pide la tasa (C->S 0x151 -> S->C 401) y confirma en 23600 (736 / 3814) -> C->S 0x2E;
//   gema: confirma en 23600 con 735 (la probabilidad de la tabla del cliente) -> C->S 0x2E;
//   quitar gema: la ventana 59801 para elegir la gema (◀ ▶) -> C->S 0x2E con el indice.
// Ver game/server/refuerzo.py y game/server/gemas.py.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem } from './ui.js';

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
  quitar_verde: 'Click the equipment to remove a green attribute from', manteca: 'Click the pet item to separate a fused pet from', mender: 'Click the equipment to repair' };
export function empezarCursor(k, tipo) { E.objCursor = { k, tipo }; aviso(`${TEXTO[tipo] || 'Click the target'} (right click to cancel).`, 'sistema'); avisar(); }
export const empezarRefuerzo = (k) => empezarCursor(k, 'refuerzo');
export function cancelarRefuerzo() { if (E.objCursor) { E.objCursor = null; avisar(); } }
export const cursorActivo = () => !!E.objCursor;
// el clic sobre un objeto mientras hay cursor: true si lo tomo
export function clicRefuerzo(destino) {
  const c = E.objCursor;
  if (!c) return false;
  if (destino.cont === 'bolsa' && destino.k === c.k) return true;
  mandar({ t: { refuerzo: 'refuerzo_tasa', gema: 'gema_tasa', quitar_gema: 'gema_lista', recast: 'recast_conf', quitar_verde: 'verde_lista', manteca: 'manteca_lista', mender: 'mender' }[c.tipo],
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

export function RefuerzoWnd() {
  if (!UI.listo) return null;
  return html`<${Confirma} /><${QuitarGema} /><${Recast} /><${QuitarVerde} />`;
}
