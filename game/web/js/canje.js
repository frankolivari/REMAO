// Canje de fichas / medallas (word.l): la lista de premios 2484 (2485: icono, nombre, cuantos da y "Qty:"),
// la cantidad 2487 / 2488 del elegido, "Show only exchangeable prizes" (2494), Exchange (2491) y la
// confirmacion 2495 (2496 la lista; 2461 confirma: op 308 por cada premio con cantidad, 2462 cancela).
// Un clic en un premio lo pone en 1 (o 0); la cantidad no pasa de las veces que se puede canjear.
import { h } from 'preact';
import { useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, color } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem, Texto, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
E.canje = null;
al('canje', (m) => {
  const viejo = E.canje;
  E.canje = m;
  if (!viejo || viejo.grupo !== m.grupo) { E.canjeUI = { cant: {}, sel: null, solo: false, confirma: false }; (E.ventanas.canje ||= {}).abierta = true; }
  else for (const f of m.filas) if ((E.canjeUI.cant[f.id] || 0) > f.max) E.canjeUI.cant[f.id] = f.max;
});
al('mapa', () => { E.canje = null; });
const cerrar = () => { mandar({ t: 'canje', cerrar: true }); E.canje = null; tip(null); avisar(); };

function tipFila(f) {
  const p = f.pide || {};
  return html`<div>${tipItem({ ...f.premio, venta: 0 })}
    <div class="tip-desc">${p.fichas ? html`<div>${p.titulo} ${p.fichas.map((x, i) => html`${i ? '、' : ''}<span style=${`color:${x.tiene ? '#fff' : '#f00'}`}>「${x.nombre}」</span>`)}</div>`
      : html`<div style=${`color:${p.alcanza ? '#fff' : '#f00'}`}><${Texto} t=${p.texto || ''} /></div>`}</div></div>`;
}

function Fila({ f, sel, w, onClick, cant }) {
  const [foco, setFoco] = useState(false);
  const st = sel ? 'down' : foco ? 'focus' : 'normal';
  const fondo = String((UI.c[30023] || {})[st] || '').split(',').map((x) => parseInt(x, 10));
  const bg = fondo.length >= 4 && fondo[3] ? `background:rgb(${fondo[0]},${fondo[1]},${fondo[2]});` : '';
  const col = f.max > 0 ? color(103) : 'rgb(160,160,160)';
  return html`<div class="mall-celda" style=${`width:${w}px;height:40px;${bg}`} onClick=${onClick}
      onMouseEnter=${() => setFoco(true)} onMouseLeave=${() => { setFoco(false); tip(null); }} onMouseMove=${(ev) => tip(ev, tipFila(f))}>
    <img class="mall-celda-icono" src=${iconoItem(f.premio.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    ${f.cant > 1 ? html`<span class="mall-celda-cant">${f.cant}</span>` : ''}
    <span class="mall-celda-t" style=${`left:44px;top:6px;color:${col};max-width:${w - 48}px;overflow:hidden`}>${f.premio.nombre}</span>
    <span class="mall-celda-t" style=${`left:44px;top:22px;color:${col}`}>${(E.canje.textos || {})[712] || 'Qty:'} ${cant}</span>
  </div>`;
}

// ------------------------------------------------------------------ la interfaz moderna
// La lista de premios con lo que pide cada uno (las fichas que faltan en rojo), cuantas veces se puede, un selector de
// cantidad, buscar y "solo los que puedo"; Exchange confirma en la misma ventana con el resumen.
function CanjeM() {
  const m = E.canje, u = E.canjeUI;
  const [busca, setBusca] = useState('');
  const q = busca.trim().toLowerCase();
  const filas = m.filas.filter((f) => (!u.solo || f.max > 0) && (!q || f.premio.nombre.toLowerCase().includes(q)));
  const elegidas = m.filas.filter((f) => (u.cant[f.id] || 0) > 0);
  const poner = (f, n) => { u.cant[f.id] = Math.max(0, Math.min(f.max, n)); avisar(); };
  const pide = (f) => { const p = f.pide || {};
    return p.fichas ? html`<span class="tenue">${p.titulo}</span> ${p.fichas.map((x) => html`<span class=${'cj-ficha' + (x.tiene ? '' : ' falta')}>${x.nombre}</span>`)}`
      : html`<span class=${p.alcanza ? 'tenue' : 'cj-falta'}><${Texto} t=${p.texto || ''} /></span>`; };
  return html`<${Ventana} id="canje_m" clase="exchange" titulo="Exchange" ancho=${520} x0=${120} y0=${100} cerrar=${cerrar}>
    <div class="cj">
      <div class="fila cj-filtros"><input class="mm-buscar" placeholder="Search prizes" value=${busca} onInput=${(ev) => setBusca(ev.target.value)} onKeyDown=${(ev) => ev.stopPropagation()} />
        <label class="cj-solo"><input type="checkbox" checked=${u.solo} onChange=${() => { u.solo = !u.solo; avisar(); }} /> Only what I can get</label></div>
      <div class="cj-lista">${filas.map((f) => { const n = u.cant[f.id] || 0;
        return html`<div key=${f.id} class=${'cj-fila' + (f.max > 0 ? '' : ' no') + (n ? ' sel' : '')}>
          <div class="st-icono" onMouseMove=${(ev) => tip(ev, tipFila(f))} onMouseLeave=${() => tip(null)}>
            <img src=${iconoItem(f.premio.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${f.cant > 1 ? html`<span class="cant">${f.cant}</span>` : ''}</div>
          <div class="cj-txt"><b>${f.premio.nombre}</b><div class="cj-pide">${pide(f)}</div></div>
          ${f.max > 0 ? html`<div class="st-cant"><button class="secundario chico" disabled=${!n} onClick=${() => poner(f, n - 1)}>−</button>
              <input value=${n} onInput=${(ev) => poner(f, parseInt(ev.target.value, 10) || 0)} onKeyDown=${(ev) => ev.stopPropagation()} />
              <button class="secundario chico" disabled=${n >= f.max} onClick=${() => poner(f, n + 1)}>+</button>
              <span class="tenue chico-txt">/ ${f.max}</span></div>` : html`<span class="tenue chico-txt">not yet</span>`}</div>`; })}
        ${!filas.length ? html`<div class="tenue pm-vacio">Nothing to show.</div>` : ''}</div>
      ${u.confirma ? html`<div class="dc-conf"><span>Exchange for ${elegidas.map((f) => `${u.cant[f.id]} × ${f.premio.nombre}`).join(', ')}?</span>
          <button class="secundario chico" onClick=${() => { u.confirma = false; avisar(); }}>No</button>
          <button class="principal chico" onClick=${() => { mandar({ t: 'canje', filas: elegidas.map((f) => ({ id: f.id, n: u.cant[f.id] })) }); cerrar(); }}>Exchange</button></div>`
        : html`<div class="sm-pie"><span class="tm-oro chico"><i></i>${(E.barras.oro ?? m.oro ?? 0).toLocaleString('en-US')}</span><span class="espacio"></span>
          <button class="principal" disabled=${!elegidas.length} onClick=${() => { u.confirma = true; avisar(); }}>Exchange${elegidas.length ? ` (${elegidas.length})` : ''}</button></div>`}
    </div>
  </${Ventana}>`;
}

export function CanjeWnd() {
  const m = E.canje;
  if (m && esModerno()) return html`<${CanjeM} />`;
  if (!UI.listo || !m) return null;
  const u = E.canjeUI;
  const filas = m.filas.filter((f) => !u.solo || f.max > 0);
  const sel = m.filas.find((f) => f.id === u.sel);
  const elegidas = m.filas.filter((f) => (u.cant[f.id] || 0) > 0);
  const bol = (E.bolsa && E.bolsa.bolsa) || [];
  const b = {
    2485: { html: html`<div class="mall-lista-wnd" style="width:237px;height:341px"><div class="mall-lista-grilla" style="grid-template-columns:237px">
      ${filas.map((f) => html`<${Fila} f=${f} w=${237} sel=${u.sel === f.id} cant=${u.cant[f.id] || 0}
        onClick=${() => { u.sel = f.id; u.cant[f.id] = (u.cant[f.id] || 0) > 0 ? 0 : Math.min(1, f.max); avisar(); }} />`)}</div></div>` },
    2486: { oculto: true },
    2487: { valorEdit: sel ? String(u.cant[sel.id] || 0) : '0',
      onInput: (ev) => { if (sel) { u.cant[sel.id] = Math.max(0, Math.min(sel.max, parseInt(ev.target.value, 10) || 0)); avisar(); } } },
    2488: { oculto: true },
    2489: { texto: `Have money ${(E.barras.oro ?? m.oro ?? 0).toLocaleString('en-US')}` },
    // (h) sin peso: la barra cuenta las casillas usadas de la mochila
    2490: { valor: bol.filter(Boolean).length, max: bol.length || 1, texto: `${bol.filter(Boolean).length} / ${bol.length}` },
    2493: { texto: '' },
    2494: { check: u.solo, clic: () => { u.solo = !u.solo; avisar(); } },
    2491: { clic: () => {
      if (!elegidas.length) { aviso((m.textos || {})[421] || 'Please enter the item quantity.', 'malo'); return; }
      u.confirma = true; avisar();
    } },
  };
  const out = [html`<${Wnd} id=${2484} clave="canje" x=${120} y=${100} arrastrable=${true} cerrar=${cerrar} b=${b} />`];
  if (u.confirma) {
    const v = E.ventanas.canje || {};
    out.push(html`<${Wnd} id=${2495} clave="canje_ok" x=${(v.x ?? 120) + 4} y=${(v.y ?? 100) + 120} z=${(v.z ?? 10) + 1} b=${{
      2496: { html: html`<div class="mall-lista-wnd" style="width:258px;height:210px">${elegidas.map((f) => html`<div class="mall-celda" style="width:240px;height:42px">
        <img class="mall-celda-icono" src=${iconoItem(f.premio.icono)} draggable="false" />
        ${f.cant > 1 ? html`<span class="mall-celda-cant">${f.cant}</span>` : ''}
        <span class="mall-celda-t" style="left:44px;top:6px;color:#fff;max-width:190px;overflow:hidden">${f.premio.nombre}</span>
        <span class="mall-celda-t" style="left:44px;top:22px;color:#fff">x ${u.cant[f.id]}</span></div>`)}</div>` },
      2497: { oculto: true }, 2498: { texto: '' }, 2499: { texto: '' },
      // wordbuyconfirm: un op 308 por premio y cierra la ventana de premios
      2461: { clic: () => { mandar({ t: 'canje', filas: elegidas.map((f) => ({ id: f.id, n: u.cant[f.id] })) }); cerrar(); } },
      2462: { clic: () => { u.confirma = false; avisar(); } },
    }} />`);
  }
  return html`<div>${out}</div>`;
}
