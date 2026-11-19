// El deposito (Storehouse, bank.l): la ventana 52000 con 150 casillas de a 50 (52101..52150, la barra 52004 baja
// de a fila), las cerradas con el icono 50070 + tramo, la plata 52002 con "Take out warehouse" (52003 -> 2880) y
// el tacho 52001. Arrastrar de la mochila a una casilla guarda (op 56), del deposito a la mochila saca (op 57),
// dentro del deposito mueve (op 47 sub 14); clic derecho en la mochila guarda rapido (sub 17) y en el deposito
// saca (sub 16). La mochila (50000) gana "Store in warehouse" (50021 -> 2880).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, abrir } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem, iconoUI } from './graphics.js';
import { tip, tipItem } from './ui.js';

const html = htm.bind(h);
const CASILLAS = Array.from({ length: 50 }, (_, i) => 52101 + i);

E.banco = null;
al('banco', (m) => {
  const nuevo = !E.banco;
  E.banco = m;
  if (nuevo) { const v = (E.ventanas.banco ||= {}); v.abierta = true; E.bancoDesde = 0; abrir('bolsa', true); }
});
al('mapa', () => { E.banco = null; E.bancoPlata = null; });

export const bancoAbierto = () => !!E.banco;
export const guardarEnBanco = (k, a) => mandar({ t: 'banco', accion: 'guardar', k, ...(a != null ? { a } : {}) });
export function cerrarBanco() { if (!E.banco) return; mandar({ t: 'banco', accion: 'cerrar' }); E.banco = null; E.bancoPlata = null; avisar(); }
// la ventana 2880 "Amount of money": modo 'guardar' (desde la mochila) o 'sacar' (desde el deposito)
export function plataBanco(modo) { E.bancoPlata = { modo, n: 0 }; avisar(); }

function Plata() {
  const st = E.bancoPlata;
  if (!st) return null;
  const max = st.modo === 'guardar' ? ((E.barras.oro ?? (E.bolsa && E.bolsa.oro)) || 0) : (E.banco ? E.banco.oro : 0);
  const cerrar = () => { E.bancoPlata = null; avisar(); };
  const v = E.ventanas[st.modo === 'guardar' ? 'bolsa' : 'banco'] || {};
  return html`<${Wnd} id=${2880} clave="banco_plata" x=${(v.x ?? 400) + 20} y=${(v.y ?? 100) + 380} z=${(v.z ?? 10) + 2} b=${{
    2882: { valorEdit: String(st.n || ''), placeholder: String(max), onInput: (ev) => { st.n = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); } },
    2883: { oculto: true },
    2884: { clic: () => { if (st.n > 0) mandar({ t: 'banco', accion: 'oro', n: st.modo === 'guardar' ? st.n : -st.n }); cerrar(); } },
    2885: { clic: cerrar },
  }} />`;
}

function Casilla({ x, k }) {
  if (x && x.cerrada) {
    return html`<img src=${iconoUI(50069 + x.cerrada)} draggable="false" style="position:absolute;left:0;top:0"
      title="Use a Warehouse Expander to open this slot" />`;
  }
  return html`<div style="width:36px;height:36px" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => {
        ev.preventDefault();
        const s = ev.dataTransfer.getData('text/x-slot'), bk = ev.dataTransfer.getData('text/x-banco');
        if (s !== '') guardarEnBanco(+s, k);
        else if (bk !== '' && +bk !== k) mandar({ t: 'banco', accion: 'mover', de: +bk, a: k });
      }}>
    ${x ? html`<div class="icono-wnd" style="width:36px;height:36px" draggable="true"
        onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-banco', String(k)); tip(null); }}
        onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'banco', accion: 'sacar', b: k }); }}
        onMouseMove=${(ev) => tip(ev, html`<div>${tipItem({ ...x, venta: 0 })}<div class="tenue">Right click: take it out.</div></div>`)}
        onMouseLeave=${() => tip(null)}>
      <img src=${iconoItem(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      ${x.cant > 1 ? html`<span class="cant">${x.cant}</span>` : ''}</div>` : ''}
  </div>`;
}

export function BancoWnd() {
  if (!UI.listo || !E.banco) return null;
  const bk = E.banco;
  const desde = Math.max(0, Math.min(20, E.bancoDesde || 0));
  const b = {
    52000: { texto: bk.titulo },
    52002: { texto: (bk.oro || 0).toLocaleString('en-US') },
    52003: { clic: () => plataBanco('sacar') },
    52001: { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-banco');
        if (k !== '' && bk.items[+k] && confirm(`Destroy ${bk.items[+k].nombre}?`)) mandar({ t: 'banco', accion: 'tirar', b: +k }); }}></div>` },
    52005: { apagado: true },
    52004: { html: html`<div class="mall-scroll" title="Scroll"
      onClick=${(ev) => { const r = ev.currentTarget.getBoundingClientRect(); E.bancoDesde = Math.round(((ev.clientY - r.top) / r.height) * 20); avisar(); }}></div>` },
  };
  CASILLAS.forEach((id, i) => { const k = desde * 5 + i; b[id] = { html: html`<${Casilla} x=${bk.items[k]} k=${k} />` }; });
  return html`<div onWheel=${(ev) => { E.bancoDesde = Math.max(0, Math.min(20, desde + Math.sign(ev.deltaY))); avisar(); }}>
    <${Wnd} id=${52000} clave="banco" x=${30} y=${11} arrastrable=${true} cerrar=${cerrarBanco} b=${b} />
    <${Plata} />
  </div>`;
}
