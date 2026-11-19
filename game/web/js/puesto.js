// El puesto personal (sale.l): la ventana 3081 "Set up a stall" (boton 50026 de la mochila), sus ventanitas de precio
// 3711 / 3721 (vender) y 3771 / 3773 (pedir), el mensaje 3091 / 3785 (Hawk), las confirmaciones 13755 / 3751, el cartel
// sobre la cabeza (3648 / 3776 / 3779 / 3782 segun la tarjeta) y la tienda de otro 13551 "Personal store" con sus
// confirmaciones 13591 / 13601. Ver game/server/puesto.py y docs/re/notas_tienda.md.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem, iconoUI, CASILLA } from './graphics.js';
import { ganchosEscena, irA } from './scene.js';
import { tip, tipItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const TOPE = 2000000000;
const n = (v) => Math.max(0, parseInt(String(v || '').replace(/\D/g, ''), 10) || 0);
const plata = (v) => Number(v || 0).toLocaleString('en-US');

E.puesto = null;          // mi puesto (S->C 'puesto')
E.puestoWnd = null;       // la 3081: {pag: 'venta'|'compra', sel, precio: {...}, hawk, conf}
E.puestoVer = null;       // la 13551: el puesto de otro
al('puesto', (m) => { E.puesto = m; });
al('puesto_cartel', (m) => { const e = E.ents.get(m.id); if (e) e.puesto = m.cartel; });
al('puesto_ver', (m) => {
  if (m.cerrado) { E.puestoVer = null; return; }
  E.puestoVer = { ...m, pag: m.venta.length ? 'venta' : 'compra', cant: {}, sel: null, conf: null };
});

export function abrirPuesto() {
  if (E.puestoWnd) { E.puestoWnd = null; avisar(); return; }
  E.puestoWnd = { pag: 'venta', sel: null, precio: null, hawk: null, conf: null };
  mandar({ t: 'puesto' });
  avisar();
}
const P = (accion, extra = {}) => mandar({ t: 'puesto', accion, ...extra });

// una fila de las listas (CWndSaleList): icono, nombre (nombre(N) en los 武器精靈), cantidad, "Price:" y "Qty:"
function fila(x, i, sel, { clic, doble, qty }) {
  const lote = x.categoria === '武器精靈';
  return html`<div class=${'puesto-fila' + (sel ? ' sel' : '')} onClick=${clic} onDblClick=${doble}
      onMouseMove=${(ev) => tip(ev, tipItem(x))} onMouseLeave=${() => tip(null)}>
    <div class="puesto-icono"><img src=${iconoItem(x.icono)} draggable="false" />${x.cant > 1 && !lote ? html`<span class="cant">${x.cant}</span>` : ''}</div>
    <div class="puesto-txt"><div>${x.nombre}${lote ? `(${x.cant})` : ''}</div>
      <div>Price: <b>${plata(x.precio)}</b>${qty != null ? html` <span class="tenue">Qty: ${qty}</span>` : ''}</div></div>
  </div>`;
}
const lista = (filas) => html`<div class="puesto-lista">${filas}</div>`;

// ------------------------------------------------------------------ 3081 (preparar)
function PrecioWnd({ w, v }) {
  const pr = w.precio;
  const multiple = pr.apilable;
  const id = pr.lista === 'venta' ? (multiple ? 3721 : 3711) : (multiple ? 3773 : 3771);
  const ok = () => {
    const precio = Math.min(TOPE, n(pr.precio)), cant = multiple ? n(pr.cant) : 1;
    P(pr.lista, { k: pr.k, cant, precio });
    w.precio = null; avisar();
  };
  const cancelar = () => { w.precio = null; avisar(); };
  const maxQ = pr.lista === 'venta' ? pr.max : 200;
  const b = multiple ? {
    3723: { valorEdit: pr.precio, onInput: (ev) => { pr.precio = String(Math.min(TOPE, n(ev.target.value)) || ''); avisar(); } },
    3726: { valorEdit: pr.cant, onInput: (ev) => { pr.cant = String(Math.min(maxQ, n(ev.target.value)) || ''); avisar(); } },
    3729: { texto: plata(n(pr.precio) * n(pr.cant)) }, 3724: { oculto: true }, 3727: { oculto: true },
    3730: { clic: ok }, 3774: { clic: ok }, 3731: { clic: cancelar },
    ...(pr.lote ? { 3728: { oculto: true }, 3729: { oculto: true } } : {}),
  } : {
    3713: { valorEdit: pr.precio, onInput: (ev) => { pr.precio = String(Math.min(TOPE, n(ev.target.value)) || ''); avisar(); } },
    3714: { oculto: true }, 3715: { clic: ok }, 3772: { clic: ok }, 3716: { clic: cancelar },
  };
  return html`<${Wnd} id=${id} clave="puesto_precio" x=${(v.x ?? 200) + 66} y=${(v.y ?? 100) + 200} z=${(v.z ?? 10) + 4} b=${b} />`;
}

function HawkWnd({ w, v, p }) {
  const oro = p.renglones === 3;
  const id = oro ? 3785 : 3091;
  const ok = () => { P('mensaje', { texto: w.hawk.texto }); w.hawk = null; avisar(); };
  const b = {
    [oro ? 3786 : 3093]: { html: html`<textarea class="puesto-hawk" rows=${p.renglones} maxlength="47" value=${w.hawk.texto}
        onInput=${(ev) => { w.hawk.texto = ev.target.value.split('\n').slice(0, p.renglones).join('\n'); avisar(); }}></textarea>` },
    [oro ? 3787 : 3094]: { clic: ok }, [oro ? 3788 : 3095]: { clic: () => { w.hawk = null; avisar(); } },
  };
  return html`<${Wnd} id=${id} clave="puesto_hawk" x=${(v.x ?? 200) + 66} y=${(v.y ?? 100) + 200} z=${(v.z ?? 10) + 4} b=${b} />`;
}

export function PuestoWnd() {
  const w = E.puestoWnd, p = E.puesto;
  if (w && p && esModerno()) return html`<${PuestoM} />`;
  if (!UI.listo || !w || !p) return null;
  const v = E.ventanas.puesto || {};
  const venta = w.pag === 'venta';
  const cerrar = () => { E.puestoWnd = null; tip(null); avisar(); };
  const soltar = (destino) => (ev) => {
    ev.preventDefault();
    const k = ev.dataTransfer.getData('text/x-slot');
    if (k === '' || p.abierto) return;
    const it = (E.bolsa.bolsa || [])[+k];
    if (!it) return;
    const lote = it.categoria === '武器精靈';
    w.precio = { lista: destino, k: +k, apilable: (it.apilable || 1) > 1 && !lote, lote, max: it.cant, precio: '', cant: String(destino === 'venta' ? it.cant : 1) };
    avisar();
  };
  const filasDe = (l, nombre) => l.map((x, i) => fila(x, i, w.sel === `${nombre}:${i}`, {
    clic: () => { w.sel = `${nombre}:${i}`; avisar(); },
    doble: () => { if (!p.abierto) P('quitar', { lista: nombre, i }); },
  }));
  const borrar = (nombre) => () => {
    const [l, i] = String(w.sel || '').split(':');
    if (l === nombre && !p.abierto) { P('quitar', { lista: nombre, i: +i }); w.sel = null; }
  };
  const hay = p.venta.length || p.compra.length;
  const b = {
    3084: { icono: venta ? 3085 : 3084, clic: () => { w.pag = 'venta'; avisar(); } },
    3085: { icono: venta ? 3084 : 3085, clic: () => { w.pag = 'compra'; avisar(); } },
    3082: venta ? { mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar('venta')}>
      ${lista(filasDe(p.venta, 'venta'))}</div>` } : { oculto: true },
    3089: !venta ? { mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar('compra')}>
      ${lista(filasDe(p.compra, 'compra'))}</div>` } : { oculto: true },
    3083: { oculto: true }, 3090: { oculto: true },
    3100: venta ? { mostrar: true, apagado: p.abierto || !p.venta.length, clic: borrar('venta') } : { oculto: true },
    3775: !venta ? { mostrar: true, apagado: p.abierto || !p.compra.length, clic: borrar('compra') } : { oculto: true },
    3086: { apagado: p.abierto, clic: () => { w.hawk = { texto: p.mensaje || '' }; avisar(); } },
    3087: { apagado: p.abierto || !hay, clic: () => { w.conf = 'abrir'; avisar(); } },
    3088: { apagado: !p.abierto, clic: () => { w.conf = 'cerrar'; avisar(); } },
    3096: { texto: p.tarjeta_texto || '', w: 120, h: 14 },
  };
  for (let i = 0; i < 4; i++) b[56900 + i] = p.tarjeta == null ? { icono: 50007 } : { oculto: true };
  const conf = w.conf === 'abrir'
    ? html`<${Wnd} id=${13755} clave="puesto_conf" x=${(v.x ?? 200) + 66} y=${(v.y ?? 100) + 220} z=${(v.z ?? 10) + 4} b=${{
      13757: { clic: () => { P('abrir'); w.conf = null; avisar(); } }, 13758: { clic: () => { w.conf = null; avisar(); } } }} />`
    : w.conf === 'cerrar'
      ? html`<${Wnd} id=${3751} clave="puesto_conf" x=${(v.x ?? 200) + 66} y=${(v.y ?? 100) + 220} z=${(v.z ?? 10) + 4} b=${{
        3753: { clic: () => { P('cerrar'); w.conf = null; avisar(); } }, 3754: { clic: () => { w.conf = null; avisar(); } } }} />` : '';
  return html`<${Wnd} id=${3081} clave="puesto" x=${200} y=${100} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.precio ? html`<${PrecioWnd} w=${w} v=${v} />` : ''}${w.hawk ? html`<${HawkWnd} w=${w} v=${v} p=${p} />` : ''}${conf}`;
}

// ------------------------------------------------------------------ 13551 (la tienda de otro)
function maximo(m, x) {
  if (m.pag === 'venta') return x.categoria === '武器精靈' ? 1 : x.cant;
  return x.categoria === '武器精靈' ? (x.tengo >= x.cant ? 1 : 0) : Math.min(x.cant, x.tengo || 0);
}
const totalDe = (m) => (m.pag === 'venta' ? m.venta : m.compra).reduce((t, x, i) => {
  const q = m.cant[`${m.pag}:${i}`] || 0;
  return t + (x.categoria === '武器精靈' ? (q ? x.precio : 0) : q * x.precio);
}, 0);

export function PuestoVerWnd() {
  const m = E.puestoVer;
  if (m && esModerno()) return html`<${PuestoVerM} />`;
  if (!UI.listo || !m) return null;
  const v = E.ventanas.puesto_ver || {};
  const cerrar = () => { E.puestoVer = null; P('dejar'); tip(null); avisar(); };
  const l = m.pag === 'venta' ? m.venta : m.compra;
  const total = totalDe(m);
  const filas = l.map((x, i) => {
    const kk = `${m.pag}:${i}`;
    return fila(x, i, m.sel === i, {
      clic: () => {                      // dosaleautoadd: el clic alterna la cantidad 0 <-> 1 y elige la fila
        m.sel = i;
        m.cant[kk] = m.cant[kk] ? 0 : Math.min(1, maximo(m, x));
        avisar();
      },
      qty: m.cant[kk] || 0,
    });
  });
  const x = m.sel != null ? l[m.sel] : null;
  const elegidas = () => l.map((y, i) => ({ y, q: m.cant[`${m.pag}:${i}`] || 0 })).filter((r) => r.q > 0);
  const b = {
    13552: { icono: m.pag === 'venta' ? 50131 : 50130, apagado: !m.venta.length, clic: () => { m.pag = 'venta'; m.sel = null; avisar(); } },
    13553: { icono: m.pag === 'venta' ? 50130 : 50131, apagado: !m.compra.length, clic: () => { m.pag = 'compra'; m.sel = null; avisar(); } },
    13554: m.pag === 'venta' ? { mostrar: true } : { oculto: true },
    13555: m.pag === 'compra' ? { mostrar: true } : { oculto: true },
    13561: { html: lista(m.pag === 'venta' ? filas : []) }, 13571: { html: lista(m.pag === 'compra' ? filas : []) },
    13562: { oculto: true }, 13572: { oculto: true }, 13565: { oculto: true },
    13564: { valorEdit: x ? String(m.cant[`${m.pag}:${m.sel}`] || 0) : '', onInput: (ev) => {
      if (!x) return;
      m.cant[`${m.pag}:${m.sel}`] = Math.min(maximo(m, x), n(ev.target.value)); avisar();
    } },
    13566: { texto: plata(m.oro), col: total > m.oro && m.pag === 'venta' ? '#ff5050' : undefined },
    13569: { texto: plata(total) }, 13570: { texto: '' }, 13567: { oculto: true },
    13580: { texto: `${String(l.length).padStart(2, '0')} products` },
    13568: { apagado: !elegidas().length, clic: () => {
      if (total > TOPE) return aviso('The transaction amount is too large and cannot be purchased.', 'malo');
      if (total > m.oro) return aviso('Not enough money to buy.', 'malo');
      m.conf = 'comprar'; avisar();
    } },
    13579: { apagado: !elegidas().length, clic: () => { m.conf = 'vender'; avisar(); } },
    57500: { apagado: m.pag !== 'venta' || m.sel == null, clic: () => agregarCarrito(m) },
  };
  let conf = '';
  if (m.conf) {
    const compra = m.conf === 'comprar';
    const id = compra ? 13591 : 13601;
    const rows = elegidas().map(({ y, q }) => html`<div class="puesto-conf-fila"><span>${y.nombre}</span><span>${plata(y.precio)}</span><span>${q}</span></div>`);
    const enviar = () => {
      if (compra) P('comprar', { id: m.id, filas: elegidas().map(({ y, q }) => ({ uid: y.uid, cant: q, precio: y.precio })) });
      else P('vender', { id: m.id, filas: elegidas().map(({ y, q }) => ({ item: y.id, cant: q, precio: y.precio })) });
      E.puestoVer = null; avisar();              // el visor se cierra (hay que volver a hacer clic en el cartel)
    };
    conf = html`<${Wnd} id=${id} clave="puesto_ver_conf" x=${(v.x ?? 300) + 2} y=${(v.y ?? 100) + 90} z=${(v.z ?? 10) + 4} b=${{
      [compra ? 13592 : 13602]: { html: html`<div class="puesto-conf">${rows}</div>` }, [compra ? 13593 : 13603]: { oculto: true },
      [compra ? 13594 : 13604]: { texto: plata(total) }, [compra ? 13595 : 13605]: { texto: '' },
      [compra ? 13596 : 13606]: { clic: enviar }, [compra ? 13597 : 13607]: { clic: () => { m.conf = null; avisar(); } },
    }} cerrar=${() => { m.conf = null; avisar(); }} />`;
  }
  return html`<${Wnd} id=${13551} clave="puesto_ver" x=${300} y=${100} arrastrable=${true} cerrar=${cerrar} b=${b} />${conf}`;
}

// ------------------------------------------------------------------ el cartel sobre la cabeza
// tipo 0 3648 (fondo 3648, boton 3650 25x25, texto en 27,4), 1 Puka 3776 (3649, 3778 32x32, 33,5), 2 plata 3779
// (3779, 3781 36x36, 40,6), 3 oro 3782 (3782, 3784, 40,3, tres renglones); el propio sin boton
const CARTEL = [
  { fondo: 3648, boton: 3650, w: 119, h: 28, bx: 1, by: 3, bw: 25, tx: 27, ty: 4, col: '#fff' },
  { fondo: 3649, boton: 3778, w: 119, h: 28, bx: 0, by: 1, bw: 32, tx: 33, ty: 5, col: '#fff' },
  { fondo: 3779, boton: 3781, w: 120, h: 30, bx: 0, by: 0, bw: 36, tx: 40, ty: 6, col: '#ffe9a8' },
  { fondo: 3782, boton: 3784, w: 120, h: 42, bx: 0, by: 3, bw: 36, tx: 40, ty: 3, col: '#ffe9a8' },
];
const IMG = {};
const img = (n) => IMG[n] || (IMG[n] = Object.assign(new Image(), { src: iconoUI(n) }));
let cajas = [];
function renglones(t, max) {
  const out = [];
  for (const parte of String(t || '').split('\n')) {
    let linea = '';
    for (const ch of parte) { if (linea.length >= 16) { out.push(linea); linea = ''; } linea += ch; }
    out.push(linea);
  }
  return out.slice(0, max);
}
ganchosEscena.carteles.push((ctx, ahora, wx, wy, ents) => {
  cajas = [];
  for (const e of ents) {
    const c = e.tipo === 'jugador' && e.puesto;
    if (!c) continue;
    const k = CARTEL[c.tipo] || CARTEL[0];
    const px = Math.round(e.x * CASILLA), y1 = (e.techoEtiquetas ?? (e.y * CASILLA - 80)) - (e.reclutando ? 42 : 2);
    const x0 = px - Math.round(k.w / 2), y0 = y1 - k.h;
    const f = img(k.fondo);
    if (f.complete && f.naturalWidth) ctx.drawImage(f, x0, y0);
    else { ctx.fillStyle = 'rgba(74,47,23,.92)'; ctx.fillRect(x0, y0, k.w, k.h); }
    if (e.id !== E.yo) { const bt = img(k.boton); if (bt.complete && bt.naturalWidth) ctx.drawImage(bt, x0 + k.bx, y0 + k.by); }
    ctx.save();
    ctx.font = '600 11px "Segoe UI", system-ui, sans-serif'; ctx.textAlign = 'left';
    renglones(c.texto, c.tipo === 3 ? 3 : 2).forEach((l, i) => {
      const yy = y0 + k.ty + 10 + i * 12;
      ctx.lineWidth = 3; ctx.strokeStyle = '#1b0d00'; ctx.strokeText(l, x0 + k.tx, yy);
      ctx.fillStyle = k.col; ctx.fillText(l, x0 + k.tx, yy);
    });
    ctx.restore();
    if (e.id !== E.yo) cajas.push({ x0: x0 + k.bx, y0: y0 + k.by, x1: x0 + k.bx + k.bw, y1: y0 + k.by + k.bw, e });
  }
});
const cajaEn = (wx, wy) => cajas.find((k) => wx >= k.x0 && wx <= k.x1 && wy >= k.y0 && wy <= k.y1) || null;
ganchosEscena.encima.push((wx, wy) => !!cajaEn(wx, wy));
ganchosEscena.clic.push((ev, wx, wy) => {
  const k = cajaEn(wx, wy);
  if (!k) return false;
  if (E.puesto && E.puesto.abierto) return true;            // OnSaleTrade: con el puesto propio no hace nada
  if (E.puestoVer) { aviso('You are already trading. ． ．', 'malo'); return true; }
  P('ver', { id: k.e.id });
  return true;
});

// ------------------------------------------------------------------ 57501 "Parity" (el comparador, solo del cliente)
// "Join price comparison" (57500) copia la fila elegida del puesto con el vendedor y donde esta (op 0x33); Sort
// (57512) rota 2280 Selling price / 2281 Quantity / 2282 Seller / 2283 Category; Go to (57513) camina hasta el
// vendedor si esta en este mapa (2284, si no 2270). No compra ni se guarda.
E.carrito = null;
const ORDEN = ['Selling price', 'Quantity', 'Seller', 'Category'];
function agregarCarrito(m) {
  const x = m.venta[m.sel];
  if (!x) return;
  const c = E.carrito || (E.carrito = { filas: [], sel: null, orden: 0, cant: {} });
  if (!c.filas.some((f) => f.uid === x.uid)) c.filas.push({ ...x, vendedor: m.nombre, vx: m.x, vy: m.y, mapa: E.mapa && E.mapa.id });
  E.carritoAbierto = true;
  avisar();
}
export function CarritoWnd() {
  const c = E.carrito;
  if (!UI.listo || !c || !E.carritoAbierto) return null;
  const clave = [(f) => f.precio, (f) => f.cant, (f) => f.vendedor, (f) => f.categoria || ''][c.orden];
  const filas = c.filas.slice().sort((a, b) => (clave(a) < clave(b) ? -1 : clave(a) > clave(b) ? 1 : 0));
  const sel = filas.find((f) => f.uid === c.sel);
  const total = filas.reduce((t, f) => t + (c.cant[f.uid] || 0) * f.precio, 0);
  const b = {
    57514: { html: html`<div class="puesto-lista carrito">${filas.map((f) => html`<div class=${'puesto-fila' + (f.uid === c.sel ? ' sel' : '')}
        onClick=${() => { c.sel = f.uid; avisar(); }} onMouseMove=${(ev) => tip(ev, tipItem(f))} onMouseLeave=${() => tip(null)}>
      <div class="puesto-icono"><img src=${iconoItem(f.icono)} draggable="false" />${f.cant > 1 ? html`<span class="cant">${f.cant}</span>` : ''}</div>
      <div class="puesto-txt"><div>${f.nombre}</div><div>Price: <b>${plata(f.precio)}</b></div>
        <div class="tenue">${f.vendedor} (${f.vx},${f.vy})</div></div></div>`)}</div>` },
    57515: { oculto: true }, 57505: { oculto: true }, 57507: { oculto: true },
    57502: { texto: ORDEN[c.orden] },
    57504: { valorEdit: sel ? String(c.cant[sel.uid] || 0) : '', onInput: (ev) => { if (sel) { c.cant[sel.uid] = Math.min(sel.cant, n(ev.target.value)); avisar(); } } },
    57508: { texto: plata(total) }, 57506: { texto: plata(E.barras.oro ?? (E.bolsa && E.bolsa.oro) ?? 0) }, 57509: { texto: '' },
    57511: { clic: () => { c.filas = c.filas.filter((f) => f.uid !== c.sel); c.sel = null; avisar(); } },
    57512: { clic: () => { c.orden = (c.orden + 1) % 4; avisar(); } },
    57513: { apagado: !sel, clic: () => {
      if (!sel) return;
      if (!E.mapa || sel.mapa !== E.mapa.id) return aviso(`Can't reach (${sel.vx},${sel.vy})`, 'malo');
      aviso(`Automatically go to seller ${sel.vendedor} (${sel.vx},${sel.vy})`, 'sistema');
      irA(sel.vx, sel.vy);
    } },
  };
  return html`<${Wnd} id=${57501} clave="carrito" x=${Math.round(innerWidth * 0.7 - 152)} y=${100} arrastrable=${true}
    cerrar=${() => { E.carritoAbierto = false; avisar(); }} b=${b} />`;
}


// ------------------------------------------------------------------ la interfaz moderna
// Mi puesto: dos pestañas (lo que vendo / lo que compro) con filas que se quitan con ×; un objeto se agrega con un clic
// en la mochila o arrastrandolo, y el precio (y la cantidad) se pone en una barra arriba de la lista; el mensaje del
// cartel, la tarjeta y Open / Close con su confirmacion en la misma ventana.
// El puesto de otro: las filas con un selector de cantidad, el subtotal, el total contra mi plata y Buy / Sell.
export function ponerEnPuesto(k, destino) {
  const w = E.puestoWnd, p = E.puesto;
  if (!w || !p) return false;
  if (p.abierto) { aviso('Close the stall to change what it offers.', 'malo'); return true; }
  const it = (E.bolsa.bolsa || [])[k];
  if (!it) return true;
  const lista = destino || w.pag;
  const lote = it.categoria === '武器精靈';
  w.precio = { lista, k, apilable: (it.apilable || 1) > 1 && !lote, lote, max: it.cant, precio: '', cant: String(lista === 'venta' ? it.cant : 1), it };
  avisar();
  return true;
}
function FilaM({ x, der, children, clic, sel }) {
  const lote = x.categoria === '武器精靈';
  return html`<div class=${'st-fila' + (sel ? ' sel' : '')} onClick=${clic}>
    <div class="st-icono" onMouseMove=${(ev) => tip(ev, tipItem(x))} onMouseLeave=${() => tip(null)}>
      <img src=${iconoItem(x.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${x.cant > 1 && !lote ? html`<span class="cant">${x.cant}</span>` : ''}</div>
    <div class="st-txt"><b>${x.nombre}${lote ? ` (${x.cant})` : ''}</b><span class="tm-oro chico"><i></i>${plata(x.precio)}<em class="tenue">${x.cant > 1 && !lote ? ' each' : ''}</em></span></div>
    ${children}${der || ''}</div>`;
}
function PrecioBarra({ w }) {
  const pr = w.precio;
  const maxQ = pr.lista === 'venta' ? pr.max : 200;
  const ok = () => {
    const precio = Math.min(TOPE, n(pr.precio)), cant = pr.apilable ? Math.max(1, Math.min(maxQ, n(pr.cant))) : 1;
    if (!precio) return;
    P(pr.lista, { k: pr.k, cant, precio });
    w.precio = null; avisar();
  };
  const it = pr.it || (E.bolsa.bolsa || [])[pr.k] || {};
  return html`<div class="st-precio">
    <div class="st-icono"><img src=${iconoItem(it.icono)} /></div>
    <div class="st-precio-campos"><b>${pr.lista === 'venta' ? 'Sell' : 'Buy'} ${it.nombre || ''}</b>
      <div class="fila"><label>Price each<input autofocus value=${pr.precio} placeholder="0"
          onInput=${(ev) => { pr.precio = String(Math.min(TOPE, n(ev.target.value)) || ''); avisar(); }}
          onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') ok(); if (ev.key === 'Escape') { w.precio = null; avisar(); } }} /></label>
        ${pr.apilable ? html`<label>Quantity<input value=${pr.cant} onInput=${(ev) => { pr.cant = String(Math.min(maxQ, n(ev.target.value)) || ''); avisar(); }}
          onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') ok(); }} /></label>` : ''}
        ${pr.apilable && !pr.lote ? html`<span class="st-total">= <span class="tm-oro chico"><i></i>${plata(n(pr.precio) * n(pr.cant))}</span></span>` : ''}</div></div>
    <div class="st-precio-bot"><button class="principal chico" disabled=${!n(pr.precio)} onClick=${ok}>Add</button>
      <button class="secundario chico" onClick=${() => { w.precio = null; avisar(); }}>Cancel</button></div>
  </div>`;
}
function PuestoM() {
  const w = E.puestoWnd, p = E.puesto;
  const venta = w.pag === 'venta';
  const cerrar = () => { E.puestoWnd = null; tip(null); avisar(); };
  const l = venta ? p.venta : p.compra;
  const hay = p.venta.length || p.compra.length;
  const soltar = (ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') ponerEnPuesto(+k); };
  const ir = (pag) => () => { w.pag = pag; w.precio = null; avisar(); };
  const total = p.venta.reduce((t, x) => t + (x.categoria === '武器精靈' ? x.precio : x.precio * x.cant), 0);
  return html`<${Ventana} id="puesto_m" clase="stall" titulo="My stall" ancho=${460} x0=${Math.max(10, innerWidth / 2 - 380)} y0=${110} cerrar=${cerrar}>
    <div class="st">
      <div class=${'st-estado' + (p.abierto ? ' abierto' : '')}><span class="st-luz"></span>
        <b>${p.abierto ? 'Open for business' : 'Closed'}</b><span class="tenue">${p.tarjeta_texto || ''}</span></div>
      <div class="m-pestanas"><button class=${venta ? 'activa' : ''} onClick=${ir('venta')}>Selling (${p.venta.length})</button>
        <button class=${!venta ? 'activa' : ''} onClick=${ir('compra')}>Buying (${p.compra.length})</button></div>
      ${w.precio ? html`<${PrecioBarra} w=${w} />` : ''}
      <div class=${'st-lista' + (p.abierto ? '' : ' soltable')} onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar}>
        ${l.map((x, i) => html`<${FilaM} x=${x} key=${i} der=${!p.abierto ? html`<button class="st-quitar" title="Take it off the stall"
            onClick=${(ev) => { ev.stopPropagation(); P('quitar', { lista: w.pag, i }); }}>×</button>` : ''} />`)}
        ${!l.length ? html`<div class="st-vacio">${p.abierto ? 'Nothing here.' : venta ? 'Click items in your backpack (or drag them here) to put them on sale.'
          : 'Click an item in your backpack to post that you buy it; other players sell it to you here.'}</div>` : ''}
      </div>
      <div class="st-pie tenue chico-txt"><span>${l.length} / ${p.ranuras || '–'} slots</span><span class="espacio"></span>
        ${venta && p.venta.length ? html`<span>Worth <span class="tm-oro chico"><i></i>${plata(total)}</span></span>` : ''}</div>
      <label class="st-cartel"><span>Sign</span>
        <textarea rows=${p.renglones} maxlength="47" disabled=${p.abierto} value=${w.hawk ? w.hawk.texto : (p.mensaje || '')} placeholder="What your sign says"
          onInput=${(ev) => { w.hawk = { texto: ev.target.value.split('\n').slice(0, p.renglones).join('\n') }; avisar(); }}
          onKeyDown=${(ev) => ev.stopPropagation()}
          onBlur=${() => { if (w.hawk && w.hawk.texto !== p.mensaje) P('mensaje', { texto: w.hawk.texto }); w.hawk = null; }}></textarea></label>
      ${w.conf ? html`<div class="dc-conf"><span>${w.conf === 'abrir' ? 'Open your stall? You cannot move while it is open.' : 'Close your stall?'}</span>
          <button class="secundario chico" onClick=${() => { w.conf = null; avisar(); }}>No</button>
          <button class="principal chico" onClick=${() => { P(w.conf); w.conf = null; avisar(); }}>Yes</button></div>`
        : html`<div class="sm-pie"><span class="espacio"></span>
          ${p.abierto ? html`<button class="peligro" onClick=${() => { w.conf = 'cerrar'; avisar(); }}>Close stall</button>`
            : html`<button class="principal" disabled=${!hay} onClick=${() => { w.conf = 'abrir'; avisar(); }}>Open stall</button>`}</div>`}
    </div>
  </${Ventana}>`;
}

function PuestoVerM() {
  const m = E.puestoVer;
  const cerrar = () => { E.puestoVer = null; P('dejar'); tip(null); avisar(); };
  const l = m.pag === 'venta' ? m.venta : m.compra;
  const total = totalDe(m);
  const elegidas = () => l.map((y, i) => ({ y, q: m.cant[`${m.pag}:${i}`] || 0 })).filter((r) => r.q > 0);
  const poner = (i, q) => { const x = l[i]; m.cant[`${m.pag}:${i}`] = Math.max(0, Math.min(maximo(m, x), q)); m.sel = i; avisar(); };
  const compra = m.pag === 'venta';
  const ir = (pag) => () => { m.pag = pag; m.sel = null; m.conf = null; avisar(); };
  const falta = compra && total > m.oro;
  const enviar = () => {
    if (compra) P('comprar', { id: m.id, filas: elegidas().map(({ y, q }) => ({ uid: y.uid, cant: q, precio: y.precio })) });
    else P('vender', { id: m.id, filas: elegidas().map(({ y, q }) => ({ item: y.id, cant: q, precio: y.precio })) });
    E.puestoVer = null; avisar();
  };
  return html`<${Ventana} id="puesto_ver_m" clase="stall" titulo=${`${m.nombre}'s stall`} ancho=${460} x0=${Math.max(10, innerWidth / 2 - 230)} y0=${110} cerrar=${cerrar}>
    <div class="st">
      <div class="m-pestanas"><button class=${compra ? 'activa' : ''} disabled=${!m.venta.length} onClick=${ir('venta')}>For sale (${m.venta.length})</button>
        <button class=${!compra ? 'activa' : ''} disabled=${!m.compra.length} onClick=${ir('compra')}>Wanted (${m.compra.length})</button></div>
      <div class="st-lista">${l.map((x, i) => {
        const q = m.cant[`${m.pag}:${i}`] || 0, mx = maximo(m, x);
        return html`<${FilaM} x=${x} key=${i} sel=${m.sel === i} clic=${() => { m.sel = i; avisar(); }}
          der=${html`<div class="st-cant">
            ${!compra ? html`<span class="tenue chico-txt">you have ${x.tengo || 0}</span>` : ''}
            <button class="secundario chico" disabled=${!q} onClick=${(ev) => { ev.stopPropagation(); poner(i, q - 1); }}>−</button>
            <input value=${q} onClick=${(ev) => ev.stopPropagation()} onInput=${(ev) => poner(i, n(ev.target.value))} onKeyDown=${(ev) => ev.stopPropagation()} />
            <button class="secundario chico" disabled=${q >= mx} onClick=${(ev) => { ev.stopPropagation(); poner(i, q + 1); }}>+</button>
            ${mx > 1 ? html`<button class="secundario chico" disabled=${q >= mx} onClick=${(ev) => { ev.stopPropagation(); poner(i, mx); }}>Max</button>` : ''}</div>`} />`;
      })}</div>
      <div class="tm-totales"><span class="tenue">You ${compra ? 'pay' : 'receive'}</span>
        <span class=${'tm-oro' + (falta ? ' falta' : '')}><i></i>${plata(total)}</span><span class="espacio"></span>
        <span class="tenue">You have</span><span class="tm-oro"><i></i>${plata(m.oro)}</span></div>
      ${m.conf ? html`<div class="dc-conf"><span>${compra ? 'Buy' : 'Sell'} ${elegidas().map(({ y, q }) => `${q} × ${y.nombre}`).join(', ')} for ${plata(total)} silver?</span>
          <button class="secundario chico" onClick=${() => { m.conf = null; avisar(); }}>No</button>
          <button class="principal chico" onClick=${enviar}>Yes</button></div>`
        : html`<div class="sm-pie">
          ${compra ? html`<button class="secundario chico" disabled=${m.sel == null} title="Keep this offer to compare prices"
            onClick=${() => agregarCarrito(m)}>Compare</button>` : ''}
          <span class="espacio"></span>
          <button class="principal" disabled=${!elegidas().length || falta || total > TOPE}
            onClick=${() => { m.conf = compra ? 'comprar' : 'vender'; avisar(); }}>${falta ? 'Not enough silver' : compra ? 'Buy' : 'Sell'}</button></div>`}
    </div>
  </${Ventana}>`;
}
