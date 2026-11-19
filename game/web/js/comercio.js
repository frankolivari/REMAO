// Comercio entre jugadores (trade.l): la ventana 51001 "Trade", la invitacion 3074 y la plata 3131.
// Arriba lo del otro (51350.., plata 51010), abajo lo propio (51300.., plata 51009 / boton 51008); 51005
// confirma, 51007 sella (apagado hasta que los dos confirmaron), 51006 cancela. Con la ventana abierta, un clic
// en la mochila (o arrastrar a 51300..) pone el objeto; un clic en el propio lo saca.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, abrir } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { tip, tipItem, IconoWnd, Ventana } from './ui.js';
import { esModerno } from './moderno.js';
import { iconoItem } from './graphics.js';
import { useState } from 'preact/hooks';

const html = htm.bind(h);
const OTRO = Array.from({ length: 10 }, (_, i) => 51350 + i);
const MIOS = Array.from({ length: 10 }, (_, i) => 51300 + i);

E.comercio = null;          // {yo: {nombre, items, oro, listo, sellado}, otro: {...}}
E.comercioPedido = null;    // {nombre, texto}
al('comercio', (m) => { E.comercio = m; E.comercioPedido = null; const v = (E.ventanas.comercio ||= {}); v.abierta = true; abrir('bolsa', true); });
al('comercio_fin', () => { E.comercio = null; E.comercioOro = null; });
al('comercio_pedido', (m) => {
  if (esModerno()) {             // la interfaz moderna lo pregunta con su dialogo
    E.confirmar = { titulo: 'Trade request', texto: m.texto || `${m.nombre} wants to trade with you.`, si: 'Trade',
      hacer: () => mandar({ t: 'comercio_responder', ok: true }), no: () => mandar({ t: 'comercio_responder', ok: false }) };
    return;
  }
  E.comercioPedido = m;
});
al('mapa', () => { E.comercio = null; E.comercioPedido = null; });

export const comerciando = () => !!E.comercio;
export function invitarComercio() {
  const e = E.objetivo && E.ents.get(E.objetivo);
  if (e && e.tipo === 'jugador' && e.id !== E.yo) mandar({ t: 'comercio_invitar', id: e.id });
  else mandar({ t: 'comercio_invitar' });
}
export const ponerEnComercio = (k) => mandar({ t: 'comercio', accion: 'poner', k });

function Plata() {
  const st = E.comercioOro;
  if (st == null) return null;
  const max = (E.barras.oro ?? (E.bolsa && E.bolsa.oro)) || 0;
  const cerrar = () => { E.comercioOro = null; avisar(); };
  return html`<${Wnd} id=${3131} clave="comercio_oro" x=${(E.ventanas.comercio?.x ?? 300) + 60} y=${(E.ventanas.comercio?.y ?? 80) + 180}
    z=${(E.ventanas.comercio?.z ?? 10) + 1} b=${{
      3133: { valorEdit: String(st), onInput: (ev) => { E.comercioOro = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); } },
      3134: { oculto: true },
      3135: { clic: () => { mandar({ t: 'comercio', accion: 'oro', n: E.comercioOro || 0 }); cerrar(); } },
      3136: { clic: cerrar },
    }} />`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Una ventana con las dos ofertas lado a lado: lo del otro (solo mirar) y lo propio (arrastrar desde la mochila o clic en
// la mochila; clic en una casilla propia la saca), la plata de cada uno, y los dos pasos del original: Confirm (los dos)
// y despues Trade (sellar). Un cartel dice en que paso esta cada uno.
function Oferta({ lado, mia }) {
  const [oro, setOro] = useState('');
  const fmt = (n) => (n || 0).toLocaleString('en-US');
  return html`<div class=${'tc-lado' + (lado.listo ? ' listo' : '')}>
    <div class="tc-cab"><b>${mia ? 'You' : lado.nombre}</b>
      <span class=${'tc-estado' + (lado.sellado ? ' sellado' : lado.listo ? ' ok' : '')}>${lado.sellado ? 'Sealed' : lado.listo ? 'Confirmed' : 'Choosing…'}</span></div>
    <div class="tc-casillas">${Array.from({ length: 10 }, (_, i) => {
      const it = lado.items[i];
      return html`<div class="bm-casilla" key=${i} onDragOver=${mia ? (ev) => ev.preventDefault() : null}
          onDrop=${mia ? (ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') ponerEnComercio(+k); } : null}>
        ${it ? html`<div class="m-item" onClick=${mia ? () => mandar({ t: 'comercio', accion: 'quitar', pos: i }) : null}
            onMouseMove=${(ev) => tip(ev, html`<div>${tipItem({ ...it, venta: 0 })}${mia ? html`<div class="tenue">Click to take it back.</div>` : ''}</div>`)} onMouseLeave=${() => tip(null)}>
          <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}</div>` : ''}</div>`;
    })}</div>
    <div class="tc-oro"><span class="tm-oro"><i></i>${fmt(lado.oro)}</span>
      ${mia && !lado.listo ? html`<input placeholder="Silver" value=${oro} onInput=${(ev) => setOro(ev.target.value.replace(/\D/g, ''))} onKeyDown=${(ev) => { ev.stopPropagation();
          if (ev.key === 'Enter') { mandar({ t: 'comercio', accion: 'oro', n: Math.min(+oro || 0, E.barras.oro || 0) }); setOro(''); } }} />
        <button class="secundario chico" disabled=${oro === ''} onClick=${() => { mandar({ t: 'comercio', accion: 'oro', n: Math.min(+oro || 0, E.barras.oro || 0) }); setOro(''); }}>Set</button>` : ''}</div>
  </div>`;
}
function ComercioM() {
  const c = E.comercio;
  const ambos = c.yo.listo && c.otro.listo;
  return html`<${Ventana} id="comercio" clase="trade" titulo=${`Trade with ${c.otro.nombre}`} ancho=${560} x0=${Math.max(10, innerWidth / 2 - 420)} y0=${110}
      cerrar=${() => mandar({ t: 'comercio', accion: 'cerrar' })}>
    <div class="tc">
      <div class="tc-ofertas"><${Oferta} lado=${c.otro} /><${Oferta} lado=${c.yo} mia=${true} /></div>
      <div class="tc-pasos"><span class=${c.yo.listo ? 'hecho' : 'ahora'}>1 · Put items and silver, then Confirm</span><span class=${ambos ? (c.yo.sellado ? 'hecho' : 'ahora') : ''}>2 · Both confirmed: Trade</span></div>
      <div class="sm-pie"><span class="tenue chico-txt">Drag items from your backpack, or click them while trading.</span><span class="espacio"></span>
        <button class="secundario" onClick=${() => mandar({ t: 'comercio', accion: 'cerrar' })}>Cancel</button>
        ${!c.yo.listo ? html`<button class="chico" onClick=${() => mandar({ t: 'comercio', accion: 'listo' })}>Confirm</button>`
          : html`<button class="principal" disabled=${!ambos || c.yo.sellado} onClick=${() => mandar({ t: 'comercio', accion: 'sellar' })}>${c.yo.sellado ? 'Waiting…' : 'Trade'}</button>`}</div>
    </div>
  </${Ventana}>`;
}

export function ComercioWnd() {
  if (esModerno()) {
    return E.comercio ? html`<${ComercioM} />` : null;
  }
  if (!UI.listo) return null;
  const c = E.comercio;
  const p = E.comercioPedido;
  const out = [];
  if (p) {
    out.push(html`<${Wnd} id=${3074} clave="comercio_pedido" x=${innerWidth / 2 - 75} y=${innerHeight / 2 - 120} z=${60} b=${{
      3075: { texto: p.texto },
      3076: { clic: () => { mandar({ t: 'comercio_responder', ok: true }); E.comercioPedido = null; avisar(); } },
      3077: { clic: () => { mandar({ t: 'comercio_responder', ok: false }); E.comercioPedido = null; avisar(); } },
    }} />`);
  }
  if (c) {
    const b = {
      51100: { texto: c.otro.nombre }, 51200: { texto: c.yo.nombre },
      51010: { texto: c.otro.oro.toLocaleString('en-US') }, 51009: { texto: c.yo.oro.toLocaleString('en-US') },
      51008: { clic: () => { E.comercioOro = c.yo.oro || 0; avisar(); } },
      51011: { oculto: true }, 51012: { oculto: true }, 51013: { oculto: true }, 51014: { oculto: true },   // sin __DREAM_VIP
      51015: { oculto: true }, 51016: { oculto: true },        // la estrella 梦 (3078): Dream VIP, no esta
      // la luz de abajo (51002): 50009 apagada, 50010 (w028_01) prendida cuando los dos confirmaron (h)
      51002: { icono: c.yo.listo && c.otro.listo ? 50010 : 50009 },
      51005: { check: c.yo.listo, clic: () => mandar({ t: 'comercio', accion: 'listo' }) },
      51007: { apagado: !(c.yo.listo && c.otro.listo) || c.yo.sellado, check: c.yo.sellado, clic: () => mandar({ t: 'comercio', accion: 'sellar' }) },
      51006: { clic: () => mandar({ t: 'comercio', accion: 'cerrar' }) },
    };
    OTRO.forEach((id, i) => { const it = c.otro.items[i]; b[id] = { html: it ? html`<${IconoWnd} it=${it} />` : '' }; });
    MIOS.forEach((id, i) => {
      const it = c.yo.items[i];
      b[id] = { html: html`<div style="width:36px;height:36px" onDragOver=${(ev) => ev.preventDefault()}
          onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') ponerEnComercio(+k); }}>
        ${it ? html`<${IconoWnd} it=${it} onClick=${() => mandar({ t: 'comercio', accion: 'quitar', pos: i })} />` : ''}</div>` };
    });
    out.push(html`<${Wnd} id=${51001} clave="comercio" x=${innerWidth - 650} y=${120} arrastrable=${true}
      cerrar=${() => mandar({ t: 'comercio', accion: 'cerrar' })} b=${b} />`);
    out.push(html`<${Plata} />`);
  }
  return out.length ? html`<div>${out}</div>` : null;
}
