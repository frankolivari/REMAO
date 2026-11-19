// El cambio de monedas de oro (Gold coin exchange, mall.l CreateGoldExchangeWnd): la ventana 59020 con cuatro paginas
// (pestanas 59021 Buy -> 59026, 59022 Sell -> 59027, 59023 Notes -> 59028, 59024 Safe -> 59029). Se abre en Notes.
// Cada cambio de pagina pide el saldo de AG (C->S 22 sub 0x15) y la lista de la pagina (C->S 84 sub 0x4F):
//   Buy: 10 filas visibles de las 20 de la pagina (59043.., celdas 59032 plata | 59033 AG | 59034 "%0.2f:1" | 59035
//        Buy, que aparece al elegir la fila), cabeceras 59040-42 que ordenan en el servidor, 59053 / 59054 paginas.
//   Sell: mis ventas (7 filas 59068.., 59036-38 + Cancel 59039, cabeceras que ordenan aca), 59078 plata y 59081 AG
//         con la relacion 59083, Sure 59084 (100.000..100.000.000 de plata, 50..10.000 AG) y Reset 59085.
//   Safe: 10 filas (59089.., 59102 cantidad | 59103 3117 / 3118 / 3119 | 59104 Take out).
// Abajo: 59061 la plata y 59063 el AG. Confirmaciones 59107 (vender), 59111 (comprar, 3184) y 59121 (retirar).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { tip, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const FILAS = { 1: [59043, 59044, 59045, 59046, 59047, 59048, 59049, 59050, 59051, 59052],
  2: [59068, 59069, 59070, 59071, 59072, 59073, 59074], 4: [59089, 59090, 59091, 59092, 59093, 59094, 59095, 59096, 59097, 59098] };
const PANEL = { 1: 59026, 2: 59027, 3: 59028, 4: 59029 };
const FONDO = { 1: 50156, 2: 50157, 3: 50158, 4: 50156 };       // (h) el icono de la ventana por pagina
const CAJA = 'background:rgba(0,0,0,.35);border:1px solid rgba(255,220,150,.35)';   // (h) los EDIT no traen fondo
const fmt = (n) => Number(n || 0).toLocaleString('en-US');
const relacion = (pl, ag) => (ag > 0 ? `${(pl / ag).toFixed(2)}:1` : '----');
const llenar = (t, ...a) => { let s = String(t || ''); for (const x of a) s = s.replace(/%[sd]/, x); return s; };

E.oro = null;
const st = () => E.oro;
al('oro_lista', (m) => {
  const o = st();
  if (!o) return;
  o.textos = m.textos || o.textos || {};
  o.libres = m.libres;
  if (m.tipo === 1) {
    if (!m.lista.length && o.mercado && o.pedido && o.pedido.p !== 0) { o.pedido = null; return; }   // vacio: queda la anterior
    o.mercado = m; o.desde = 0; o.elegida = null;
  } else if (m.tipo === 2) o.boveda = m.lista;
  else o.mias = m.lista;
});
al('oro_hecho', (m) => { const o = st(); if (o && m.a === 10) pedirMercado(o); });

function pedirMercado(o, pagina = o.pagina) {
  const a = { 1: 4, 2: 6, 3: 8 }[o.orden] + (o.asc ? 1 : 0);
  o.pagina = pagina; o.pedido = { p: pagina };
  mandar({ t: 'oro', a, b: pagina });
}
function pagina(o, n) {
  o.pag = n; o.elegida = null; o.confirma = null;
  mandar({ t: 'oro', a: 0 });
  if (n === 1) pedirMercado(o, 0);
  else if (n === 2) mandar({ t: 'oro', a: 2 });
  else if (n === 4) mandar({ t: 'oro', a: 3, b: 0 });
  avisar();
}
export function abrirOro() {
  if (E.oro) { E.oro = null; avisar(); return; }          // es un interruptor
  E.oro = { pag: 3, orden: 3, asc: false, pagina: 0, desde: 0, plata: '', ag: '', ordenMias: null, textos: {} };
  pagina(E.oro, 3);
}
al('mapa', () => { E.oro = null; });

// una fila: celdas de 152 px alineadas a la derecha (las de 59032.. tienen ssRight) y el boton de la derecha
function Fila({ celdas, propio, boton, clic, sel, tipText }) {
  const col = color(propio ? 30024 : 30012);
  return html`<div style=${`position:absolute;left:0;top:0;width:506px;height:25px;cursor:pointer;${sel ? 'background:rgba(0,0,0,.25)' : ''}`}
      onClick=${clic} onMouseMove=${tipText ? (ev) => tip(ev, tipText) : null} onMouseLeave=${tipText ? () => tip(null) : null}>
    ${celdas.map((t, i) => html`<div style=${`position:absolute;left:${i * 152}px;top:0`}>
      <${Letras} t=${String(t)} col=${col} borde=${color(30011)} alinear=${t && t.centro ? 'center' : 'right'} w=${148} hh=${25} /></div>`)}
    ${boton || ''}
  </div>`;
}
function BotonFila({ x, icono, titulo, clic }) {
  return html`<img src=${`/api/ui/icono/${icono}/normal.png?v=3`} title=${titulo} draggable="false"
    style=${`position:absolute;left:${x}px;top:0;cursor:pointer`}
    onClick=${(ev) => { ev.stopPropagation(); clic(); }} />`;
}
// la flecha de la columna que ordena (3271 desc / 3272 asc; las STATIC 59115.. tienen el icono)
const flecha = (asc) => html`<img src=${`/api/ui/icono/${asc ? 3272 : 3271}/normal.png?v=3`} draggable="false" style="position:absolute;left:0;top:0;pointer-events:none" />`;
function quedan(o, vence) {
  const s = Math.max(0, vence - Date.now() / 1000);
  if (s >= 86400) return llenar(o.textos[3127], Math.floor(s / 86400));
  if (s >= 3600) return llenar(o.textos[3128], Math.floor(s / 3600));
  return llenar(o.textos[3129], Math.max(1, Math.floor(s / 60)));
}

function Confirma({ o }) {
  const c = o.confirma;
  if (!c) return null;
  const cerrar = () => { o.confirma = null; avisar(); };
  const ids = { vender: [59107, 59109, 59110], comprar: [59111, 59113, 59114], retirar: [59121, 59123, 59124] }[c.tipo];
  const b = { [ids[1]]: { clic: () => { c.si(); cerrar(); } }, [ids[2]]: { clic: cerrar } };
  if (c.tipo === 'comprar') b[59112] = { texto: llenar(o.textos[3184], fmt(c.ag), fmt(c.plata)) };
  const v = E.ventanas.oro || {};
  return html`<${Wnd} id=${ids[0]} clave="oro_confirma" x=${(v.x ?? 100) + 200} y=${(v.y ?? 50) + 160} z=${(v.z ?? 10) + 3} arrastrable=${true} b=${b} />`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Las mismas cuatro paginas en una ventana con pestañas: Market (las ofertas de plata, ordenables, con paginas; Buy en
// cada fila), Sell (poner plata a la venta por AG y mis ofertas con Cancel), Safe (lo que espera para sacar) y How it
// works. Abajo, la plata y el AG. Las confirmaciones son una barra en la misma ventana.
const PEST = [[1, 'Market'], [2, 'Sell silver'], [4, 'Safe'], [3, 'How it works']];
function Saldo() {
  return html`<div class="ox-saldo"><span class="tm-oro"><i></i>${fmt(E.barras.oro ?? (E.bolsa && E.bolsa.oro))}</span>
    <span class="ox-ag"><i></i>${fmt(E.ag)} AG</span></div>`;
}
function Cab({ o, cols, orden, alClic }) {
  return html`<div class="ox-fila cab">${cols.map((c, i) => html`<button class=${'ox-col' + (orden && orden[0] === i + 1 ? ' activa' : '')}
    onClick=${alClic ? () => alClic(i + 1) : null}>${c}${orden && orden[0] === i + 1 ? (orden[1] ? ' ▲' : ' ▼') : ''}</button>`)}<span></span></div>`;
}
function ConfirmaM({ o }) {
  const c = o.confirma;
  if (!c) return null;
  const cerrar = () => { o.confirma = null; avisar(); };
  const txt = c.tipo === 'comprar' ? llenar(o.textos[3184] || 'Use %s Angel Gold to buy %s silver?', fmt(c.ag), fmt(c.plata))
    : c.tipo === 'vender' ? `Put ${fmt(c.plata)} silver up for ${fmt(c.ag)} AG? The silver leaves your backpack until it sells or you cancel.`
    : 'Cancel this offer? The silver goes to your Safe.';
  return html`<div class="dc-conf"><span>${txt}</span><button class="secundario chico" onClick=${cerrar}>No</button>
    <button class="principal chico" onClick=${() => { c.si(); cerrar(); }}>Yes</button></div>`;
}
function OroM() {
  const o = st(), tx = o.textos;
  const cerrar = () => { E.oro = null; avisar(); };
  let cuerpo;
  if (o.pag === 1) {
    const m = o.mercado || { lista: [], total: 0, pagina: 0 };
    const pags = Math.max(1, Math.min(20, Math.ceil((m.total || 0) / 20)));
    cuerpo = html`<div class="ox-tabla"><${Cab} o=${o} cols=${['Silver', 'Angel Gold', 'Silver per AG']} orden=${[o.orden, o.asc]}
        alClic=${(i) => { if (o.orden === i) o.asc = !o.asc; else { o.orden = i; o.asc = false; } pedirMercado(o, 0); }} />
      <div class="ox-filas">${m.lista.map((x) => html`<div key=${x.id} class=${'ox-fila' + (x.mio ? ' mia' : '') + (o.elegida === x.id ? ' sel' : '')}
          onClick=${() => { o.elegida = x.id; avisar(); }}>
        <span>${fmt(x.plata)}</span><span>${fmt(x.ag)}</span><span>${relacion(x.plata, x.ag)}</span>
        <span>${x.mio ? html`<em class="tenue">yours</em>` : html`<button class="chico" onClick=${(ev) => { ev.stopPropagation();
          o.confirma = { tipo: 'comprar', ag: x.ag, plata: x.plata, si: () => mandar({ t: 'oro', a: 10, b: x.id }) }; avisar(); }}>Buy</button>`}</span></div>`)}
        ${!m.lista.length ? html`<div class="tenue pm-vacio">Nobody is selling silver right now.</div>` : ''}</div>
      <div class="ox-pie"><button class="secundario chico" disabled=${o.pagina <= 0} onClick=${() => pedirMercado(o, o.pagina - 1)}>‹</button>
        <span>${(m.pagina || 0) + 1} / ${pags}</span>
        <button class="secundario chico" disabled=${o.pagina + 1 >= pags} onClick=${() => pedirMercado(o, o.pagina + 1)}>›</button>
        <button class="secundario chico" onClick=${() => pedirMercado(o)} title="Reload">⟳</button>
        <span class="espacio"></span><span class="tenue chico-txt">You can make ${o.libres ?? 0} more purchases</span></div></div>`;
  } else if (o.pag === 2) {
    let mias = (o.mias || []).slice();
    if (o.ordenMias) {
      const [k, asc] = o.ordenMias;
      const val = (x) => (k === 1 ? x.plata : k === 2 ? x.ag : x.plata / Math.max(1, x.ag));
      mias.sort((p, q) => (asc ? val(p) - val(q) : val(q) - val(p)));
    }
    const num = (v, max) => String(Math.min(max, parseInt(String(v).replace(/\D/g, '').slice(0, 9), 10) || 0) || '');
    const pl = +o.plata || 0, ag = +o.ag || 0;
    const bien = pl >= 100000 && pl <= 100000000 && ag >= 50 && ag <= 10000;
    cuerpo = html`<div class="ox-vender">
        <label><span>Silver to sell</span><input value=${o.plata} placeholder="100,000 – 100,000,000"
          onInput=${(ev) => { o.plata = num(ev.target.value, 100000000); avisar(); }} onKeyDown=${(ev) => ev.stopPropagation()} /></label>
        <label><span>Price in Angel Gold</span><input value=${o.ag} placeholder="50 – 10,000"
          onInput=${(ev) => { o.ag = num(ev.target.value, 10000); avisar(); }} onKeyDown=${(ev) => ev.stopPropagation()} /></label>
        <div class="ox-rel"><span class="tenue">Rate</span><b>${relacion(pl, ag)}</b></div>
        <button class="principal" disabled=${!pl || !ag} onClick=${() => {
          if (!bien) { mandar({ t: 'oro', a: 1, b: pl, c: ag }); return; }      // fuera de rango: el servidor dice 3110 / 3111
          o.confirma = { tipo: 'vender', plata: pl, ag, si: () => { mandar({ t: 'oro', a: 1, b: pl, c: ag }); o.plata = ''; o.ag = ''; } }; avisar(); }}>Put on sale</button>
      </div>
      <div class="ox-tabla"><${Cab} o=${o} cols=${['Silver', 'Angel Gold', 'Silver per AG']} orden=${o.ordenMias}
          alClic=${(k) => { o.ordenMias = o.ordenMias && o.ordenMias[0] === k ? [k, !o.ordenMias[1]] : [k, false]; avisar(); }} />
        <div class="ox-filas corta">${mias.map((x) => html`<div key=${x.id} class="ox-fila mia" onMouseMove=${(ev) => tip(ev, quedan(o, x.vence))} onMouseLeave=${() => tip(null)}>
          <span>${fmt(x.plata)}</span><span>${fmt(x.ag)}</span><span>${relacion(x.plata, x.ag)}</span>
          <span><button class="secundario chico" onClick=${() => { o.confirma = { tipo: 'retirar', si: () => mandar({ t: 'oro', a: 11, b: x.id }) }; avisar(); }}>Cancel</button></span></div>`)}
          ${!mias.length ? html`<div class="tenue pm-vacio">You have no silver on sale.</div>` : ''}</div>
        <div class="ox-pie"><span class="tenue chico-txt">You can list ${o.libres ?? 0} more offers</span></div></div>`;
  } else if (o.pag === 4) {
    const bov = o.boveda || [];
    cuerpo = html`<div class="ox-tabla"><div class="ox-filas">${bov.map((x) => {
      const [cant, que, ag] = x.tipo === 1 ? [x.plata, 'Silver from a cancelled offer', false] : x.mio ? [x.ag, 'Angel Gold from a sale', true] : [x.plata, 'Silver you bought', false];
      return html`<div key=${x.id} class="ox-fila safe"><span>${ag ? html`<span class="ox-ag"><i></i>${fmt(cant)} AG</span>` : html`<span class="tm-oro"><i></i>${fmt(cant)}</span>`}</span>
        <span class="tenue">${que}</span><span><button class="chico" onClick=${() => mandar({ t: 'oro', a: 12, b: x.id })}>Take out</button></span></div>`;
    })}${!bov.length ? html`<div class="tenue pm-vacio">Your Safe is empty. Sold and bought coins wait here until you take them out.</div>` : ''}</div></div>`;
  } else {
    cuerpo = html`<div class="ox-notas">
      <p><b>Players trade silver for Angel Gold here.</b> Nothing is sold by the game: every offer comes from another player.</p>
      <ul><li><b>Sell silver</b>: choose how much silver (100,000 to 100,000,000) and its price in Angel Gold (50 to 10,000). The silver
        leaves your backpack while it is on sale.</li>
        <li><b>Market</b>: buy any offer with your Angel Gold. Sort by the rate to find the cheapest silver.</li>
        <li><b>Safe</b>: the Angel Gold from your sales, the silver you bought and the silver of cancelled or expired offers wait
        there until you take them out.</li></ul>
      <p class="tenue">Offers are removed from the market when they expire.</p></div>`;
  }
  return html`<${Ventana} id="oro_m" clase="gold" titulo="Gold Exchange" ancho=${560} x0=${Math.max(10, innerWidth / 2 - 280)} y0=${110} cerrar=${cerrar}>
    <div class="m-pestanas">${PEST.map(([n, t]) => html`<button class=${o.pag === n ? 'activa' : ''} onClick=${() => pagina(o, n)}>${t}</button>`)}</div>
    <div class="ox">${cuerpo}<${ConfirmaM} o=${o} /><${Saldo} /></div>
  </${Ventana}>`;
}

export function OroWnd() {
  const o = st();
  if (o && esModerno()) return html`<${OroM} />`;
  if (!UI.listo || !o) return null;
  const tx = o.textos;
  const b = {
    59020: { icono: FONDO[o.pag] },
    59021: { check: o.pag === 1, clic: () => pagina(o, 1) },
    59022: { check: o.pag === 2, clic: () => pagina(o, 2) },
    59023: { check: o.pag === 3, clic: () => pagina(o, 3) },
    59024: { check: o.pag === 4, clic: () => pagina(o, 4) },
    59061: { texto: fmt(E.barras.oro ?? (E.bolsa && E.bolsa.oro)) },
    59063: { texto: fmt(E.ag) },
  };
  for (const [n, id] of Object.entries(PANEL)) b[id] = +n === o.pag ? { mostrar: true } : { oculto: true };
  const rueda = (max) => (ev) => { ev.preventDefault(); o.desde = Math.max(0, Math.min(max, (o.desde || 0) + (ev.deltaY > 0 ? 1 : -1))); avisar(); };
  if (o.pag === 1) {
    const m = o.mercado || { lista: [], total: 0, pagina: 0 };
    const desde = Math.max(0, Math.min(o.desde || 0, m.lista.length - 10));
    [59040, 59041, 59042].forEach((id, i) => {
      b[id] = { clic: () => { if (o.orden === i + 1) o.asc = !o.asc; else { o.orden = i + 1; o.asc = false; } pedirMercado(o, 0); } };
      b[59115 + i] = o.orden === i + 1 ? { html: flecha(o.asc) } : { oculto: true };
    });
    FILAS[1].forEach((id, k) => {
      const x = m.lista[desde + k];
      b[id] = x ? { html: html`<div onWheel=${rueda(Math.max(0, m.lista.length - 10))}><${Fila} celdas=${[fmt(x.plata), fmt(x.ag), relacion(x.plata, x.ag)]}
        propio=${x.mio} sel=${o.elegida === x.id} clic=${() => { o.elegida = x.id; avisar(); }}
        boton=${o.elegida === x.id ? html`<${BotonFila} x=${464} icono=${50003} titulo="Buy"
          clic=${() => { o.confirma = { tipo: 'comprar', ag: x.ag, plata: x.plata, si: () => mandar({ t: 'oro', a: 10, b: x.id }) }; avisar(); }} />` : ''} /></div>` } : {};
    });
    const pags = Math.max(1, Math.min(20, Math.ceil((m.total || 0) / 20)));
    b[59053] = { clic: () => { if (o.pagina > 0) pedirMercado(o, o.pagina - 1); } };
    b[59054] = { clic: () => { if (o.pagina + 1 < pags) pedirMercado(o, o.pagina + 1); } };
    b[59055] = { texto: `${(m.pagina || 0) + 1}/${pags}` };
    b[59056] = { oculto: true };
    b[59125] = { texto: llenar(tx[3123], o.libres ?? 0) };
    b[59128] = { clic: () => pedirMercado(o), tip: 'Reorganize' };
  } else if (o.pag === 2) {
    let mias = (o.mias || []).slice();
    if (o.ordenMias) {
      const [k, asc] = o.ordenMias;
      const val = (x) => (k === 1 ? x.plata : k === 2 ? x.ag : Math.round((x.plata / Math.max(1, x.ag)) * 100));
      mias.sort((p, q) => (asc ? val(p) - val(q) : val(q) - val(p)));
    }
    const desde = Math.max(0, Math.min(o.desde || 0, mias.length - 7));
    [59065, 59066, 59067].forEach((id, i) => {
      b[id] = { clic: () => { const k = i + 1; o.ordenMias = o.ordenMias && o.ordenMias[0] === k ? [k, !o.ordenMias[1]] : [k, false]; avisar(); } };
      b[59118 + i] = o.ordenMias && o.ordenMias[0] === i + 1 ? { html: flecha(o.ordenMias[1]) } : { oculto: true };
    });
    FILAS[2].forEach((id, k) => {
      const x = mias[desde + k];
      b[id] = x ? { html: html`<div onWheel=${rueda(Math.max(0, mias.length - 7))}><${Fila} celdas=${[fmt(x.plata), fmt(x.ag), relacion(x.plata, x.ag)]}
        propio=${true} tipText=${quedan(o, x.vence)}
        boton=${html`<${BotonFila} x=${464} icono=${30024} titulo="Cancel"
          clic=${() => { o.confirma = { tipo: 'retirar', si: () => mandar({ t: 'oro', a: 11, b: x.id }) }; avisar(); }} />`} /></div>` } : {};
    });
    const num = (s, max) => String(Math.min(max, parseInt(String(s).replace(/\D/g, '').slice(0, 9), 10) || 0) || '');
    b[59078] = { estilo: CAJA, valorEdit: o.plata, onInput: (ev) => { o.plata = num(ev.target.value, 100000000); ev.target.value = o.plata; avisar(); } };
    b[59081] = { estilo: CAJA, valorEdit: o.ag, onInput: (ev) => { o.ag = num(ev.target.value, 10000); ev.target.value = o.ag; avisar(); } };
    b[59083] = { texto: relacion(+o.plata || 0, +o.ag || 0) };
    b[59084] = { clic: () => {
      const pl = +o.plata || 0, ag = +o.ag || 0;
      // fuera de rango: el servidor contesta 3110 / 3111 (el cliente original lo chequea antes, con los mismos textos)
      if (pl < 100000 || pl > 100000000 || ag < 50 || ag > 10000) { mandar({ t: 'oro', a: 1, b: pl, c: ag }); return; }
      o.confirma = { tipo: 'vender', si: () => { mandar({ t: 'oro', a: 1, b: pl, c: ag }); o.plata = ''; o.ag = ''; } }; avisar();
    } };
    b[59085] = { clic: () => { o.plata = ''; o.ag = ''; avisar(); } };
    b[59086] = { oculto: true };
    b[59126] = { texto: llenar(tx[3122], o.libres ?? 0), x: 300, w: 220 };   // (h) el texto ingles no entra en 120 px
  } else if (o.pag === 3) {
    b[59127] = { oculto: true };
  } else {
    const bov = o.boveda || [];
    FILAS[4].forEach((id, k) => {
      const x = bov[k];
      if (!x) { b[id] = {}; return; }
      const [cant, cat] = x.tipo === 1 ? [x.plata, tx[3117]] : x.mio ? [x.ag, tx[3118]] : [x.plata, tx[3119]];
      b[id] = { html: html`<${Fila} celdas=${[fmt(cant), Object.assign(new String(cat || ''), { centro: true })]}
        boton=${html`<${BotonFila} x=${312} icono=${50003} titulo="Take out" clic=${() => mandar({ t: 'oro', a: 12, b: x.id })} />`} />` };
    });
    b[59106] = { oculto: true };
  }
  return html`<${Wnd} id=${59020} clave="oro" x=${100} y=${50} arrastrable=${true} cerrar=${() => { E.oro = null; avisar(); }} b=${b} />
    <${Confirma} o=${o} />`;
}
