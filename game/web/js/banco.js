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
import { tip, tipItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';
import { useState } from 'preact/hooks';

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

// ------------------------------------------------------------------ el deposito en la interfaz moderna
// Las pestañas Private warehouse (684) / Guild Warehouse (685, almacen_gremio.py) / History (el registro 2691 / 2692),
// 10 columnas con todas las casillas a la vista (las cerradas con candado), la plata con guardar / sacar en el lugar
// y la busqueda. Arrastrar desde la mochila guarda; clic derecho (o arrastrar a la mochila) saca.
const ACCION_LOG = { guardo: 'deposited', saco: 'took out', tiro: 'destroyed', oro_mas: 'deposited', oro_menos: 'took out' };
function BancoM() {
  const bk = E.banco;
  const [q, setQ] = useState('');
  const [plata, setPlata] = useState('');
  const [hist, setHist] = useState(false);
  const gremio = bk.modo === 'gremio';
  const busca = q.trim().toLowerCase();
  const usadas = bk.items.filter((x) => x && !x.cerrada).length;
  const oroMochila = E.barras.oro ?? 0;
  const mover = (n) => { const v = Math.max(0, Math.min(n > 0 ? oroMochila : bk.oro || 0, Math.abs(n))); if (v) mandar({ t: 'banco', accion: 'oro', n: n > 0 ? v : -v }); setPlata(''); };
  const casilla = (x, k) => {
    if (x && x.cerrada) return html`<div class="bm-casilla cerrada" key=${k} title=${gremio ? 'Learn the guild skill Bank Expansion to open more slots' : 'Use a Warehouse Expander to open this slot'}>🔒</div>`;
    const apaga = busca && (!x || !(x.nombre || '').toLowerCase().includes(busca));
    return html`<div class=${'bm-casilla' + (apaga ? ' apagada' : '')} key=${k} onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => {
          ev.preventDefault();
          const s = ev.dataTransfer.getData('text/x-slot'), b2 = ev.dataTransfer.getData('text/x-banco');
          if (s !== '') guardarEnBanco(+s, k);
          else if (b2 !== '' && +b2 !== k) mandar({ t: 'banco', accion: 'mover', de: +b2, a: k });
        }}>
      ${x ? html`<div class="m-item" draggable="true" onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-banco', String(k)); tip(null); }}
          onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'banco', accion: 'sacar', b: k }); }}
          onDblClick=${() => mandar({ t: 'banco', accion: 'sacar', b: k })}
          onMouseMove=${(ev) => tip(ev, html`<div>${tipItem({ ...x, venta: 0 })}<div class="tenue">Double or right click: take it out.</div></div>`)}
          onMouseLeave=${() => tip(null)}>
        <img src=${iconoItem(x.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
        ${x.cant > 1 ? html`<span class="cant">${x.cant}</span>` : ''}</div>` : ''}
    </div>`;
  };
  const fecha = (t) => new Date(t * 1000).toLocaleString('en-GB', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  return html`<${Ventana} id="banco" clase="deposito" titulo=${gremio ? `${bk.titulo} · ${bk.gremio_nombre || ''}` : bk.titulo} ancho=${500} x0=${30} y0=${90} cerrar=${cerrarBanco}>
    <div class="bm">
      ${bk.pestanas || gremio ? html`<div class="seg bm-pest">
        <button class=${!gremio ? 'activo' : 'secundario'} onClick=${() => { setHist(false); if (gremio) mandar({ t: 'banco', accion: 'pestana', gremio: false }); }}>Private</button>
        <button class=${gremio && !hist ? 'activo' : 'secundario'} onClick=${() => { setHist(false); if (!gremio) mandar({ t: 'banco', accion: 'pestana', gremio: true }); }}>Guild</button>
        ${gremio ? html`<button class=${hist ? 'activo' : 'secundario'} onClick=${() => setHist(true)}>History</button>` : ''}</div>` : ''}
      ${hist && gremio ? html`<div class="bm-log">${(bk.log || []).slice().reverse().map((x) => html`<div class="bm-log-fila">
          <span class="tenue">${fecha(x.t)}</span><span><b>${x.quien}</b> ${ACCION_LOG[x.accion] || x.accion}
          ${x.item ? html` <b>${x.item}</b> ×${x.cant}` : html` <b>${(x.cant || 0).toLocaleString('en-US')}</b> silver`}</span></div>`)}
          ${!(bk.log || []).length ? html`<div class="mm-nada">Nothing has been stored yet.</div>` : ''}</div>`
      : html`<div class="bm-cab"><label class="mm-buscar"><span>⌕</span><input placeholder="Find an item…" value=${q} onInput=${(ev) => setQ(ev.target.value)}
          onKeyDown=${(ev) => ev.stopPropagation()} /></label><span class="tenue">${usadas} / ${bk.abiertas}</span></div>
        <div class="bm-grilla">${bk.items.slice(0, Math.min(bk.items.length, Math.ceil(bk.abiertas / 10) * 10 + 10)).map(casilla)}</div>
        <div class="bm-plata">
          <span class="tm-oro" title="Silver in the warehouse"><i></i>${(bk.oro || 0).toLocaleString('en-US')}</span>
          <input placeholder="Amount" value=${plata} onInput=${(ev) => setPlata(ev.target.value.replace(/\D/g, ''))} onKeyDown=${(ev) => ev.stopPropagation()} />
          <button class="secundario chico" disabled=${!+plata} onClick=${() => mover(+plata)}>Deposit</button>
          <button class="secundario chico" disabled=${!+plata || (gremio && !bk.puede_oro)} onClick=${() => mover(-plata)}>Withdraw</button>
        </div>
        ${gremio && !bk.puede_items ? html`<div class="tenue chico-txt">Your rank can store items but not take them out.</div>` : ''}`}
    </div>
  </${Ventana}>`;
}

export function BancoWnd() {
  if (!E.banco) return null;
  if (esModerno()) return html`<${BancoM} />`;
  if (!UI.listo) return null;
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
