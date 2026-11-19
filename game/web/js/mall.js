// El Item Mall: la ventana 12400 de wnd05.xml tal cual (mall.lua + lo que dibuja el exe).
//   arriba las pestanas 12411..12420 (MallChangeMainPage: appdata 0..5, 8 favoritos, 9 ayuda, 10 vidriera 12417)
//   y las subpaginas 12431..12436 con los titulos que manda el servidor (FUN_005d3f20)
//   la lista 12404 (CWndMallList: 2 columnas x 8 filas, celdas de 264x40) o, en Fashion y la vidriera, el
//   probador 12601 (lista 12602 de una columna, el muneco 12610, Try / Default / girar)
//   a la derecha "Your items" (12501: la mochila de a 25, la barra 56702 baja de a fila) y el "Mall Inventory"
//   (12541: 10 casillas; doble clic o arrastrar a una casilla vacia de la mochila la saca)
//   abajo Buy (59901: cantidad), Gift (59911: nombre y cantidad), Make favorite, Recharge y los saldos AG /
//   Bonus (12451 / 12454, 56703 / 56704: sin __DREAM_VIP no estan los de 56705..56713)
import { h } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir, aviso, alFrente } from './state.js';
import { mandar } from './network.js';
import { Wnd, UI, color } from './wnd.js';
import { iconoItem, animarRetrato } from './graphics.js';
import { tip, tipItem, IconoWnd } from './ui.js';

const html = htm.bind(h);
const PESTANAS = { 12411: 0, 12412: 1, 12413: 2, 12414: 3, 12415: 4, 12416: 5, 12419: 8, 12420: 9, 12417: 10 };
const SUBS = [12431, 12432, 12433, 12434, 12435, 12436];
const BOLSA = Array.from({ length: 25 }, (_, i) => 12502 + i);
const MALLBOLSA = Array.from({ length: 10 }, (_, i) => 12542 + i);
const BONUS = 60, VIDRIERA = 100;

const T = (k, ...a) => {
  let t = ((E.mall && E.mall.textos) || {})[k] || '';
  for (const x of a) t = t.replace(/%[sd]/, String(x));
  return t;
};
// FUN_00697fa0: los minutos como "%d days%d hours%d minutes" (629..631), tal cual los pega el cliente
function minutos(n) {
  if (n < 1) return T(631, n);
  const d = Math.floor(n / 1440), hh = Math.floor((n % 1440) / 60), m = n % 60;
  return (d ? T(629, d) : '') + (hh ? T(630, hh) : '') + (m ? T(631, m) : '');
}
const fecha = (s) => (s && s.length === 10 ? `20${s.slice(0, 2)}/${s.slice(2, 4)}/${s.slice(4, 6)} ${s.slice(6, 8)}:${s.slice(8, 10)}` : s);
export const precioMall = (e) => e.especial || e.precio;

function estado() {
  return (E.mallUI ||= { pag: 0, sub: 0, sel: null, desde: 0, prob: [], dir: 7, dlg: null, n: 1, nombre: '' });
}

// el tooltip de una entrada: el del objeto + lo del mall (precio, oferta, vencimiento, fecha limite)
function tipEntrada(e) {
  const it = e.info || {};
  return html`<div>${tipItem({ ...it, venta: 0 })}
    <div class="tip-desc">
      ${e.cod === VIDRIERA ? html`<div class="tenue">${T(3070)}</div>` : html`<div class="oro">${e.cod === BONUS ? 'Bonus' : 'AG'}: ${e.precio.toLocaleString('en-US')}</div>`}
      ${e.especial ? html`<div style="color:rgb(255,223,0)">${T(842)} ${e.especial.toLocaleString('en-US')}</div>` : ''}
      ${e.minutos ? html`<div>${T(843)} ${minutos(e.minutos)}</div>` : ''}
      ${e.hasta ? html`<div style="color:rgb(255,255,100)">${T(1943, fecha(e.hasta))}</div>` : ''}
    </div></div>`;
}

// una celda de CWndMallList (FUN_00697450): icono en 2,2; nombre en 44,7; precio en 202,7; en la segunda linea
// (y 21) el tiempo en 44, la etiqueta en 129 y el precio especial en 202; la cantidad abajo del icono
function Celda({ e, w, sel, onClick, onDblClick }) {
  const [foco, setFoco] = useState(false);
  const it = e.info || {};
  const apila = (it.apilable || 1) > 1;
  const nombre = apila ? `${it.nombre}(${e.cant})` : it.nombre;
  const cuenta = apila ? 1 : e.cant;
  const st = sel ? 'down' : foco ? 'focus' : 'normal';
  const fondo = String((UI.c[30023] || {})[st] || '').split(',').map((x) => parseInt(x, 10));
  const bg = fondo.length >= 4 && fondo[3] ? `background:rgb(${fondo[0]},${fondo[1]},${fondo[2]});` : '';
  const col = color(512, st);
  const marca = e.marcas & 1 ? [T(873), 'rgb(255,103,99)'] : e.marcas & 2 ? [T(874), 'rgb(255,103,99)']
    : e.marcas & 0x40 ? [T(1949), 'rgb(255,255,99)'] : e.marcas & 0x80 ? [T(1950), 'rgb(99,255,99)'] : null;
  const L = (x, y, t, c = col, ancho) => html`<span class="mall-celda-t" style=${`left:${x}px;top:${y}px;color:${c};${ancho ? `max-width:${ancho}px;overflow:hidden;` : ''}`}>${t}</span>`;
  return html`<div class="mall-celda" style=${`width:${w}px;height:40px;${bg}`}
      onMouseEnter=${() => setFoco(true)} onMouseLeave=${() => { setFoco(false); tip(null); }}
      onMouseMove=${(ev) => tip(ev, tipEntrada(e))} onClick=${onClick} onDblClick=${onDblClick}>
    <img class="mall-celda-icono" src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    <span class="mall-celda-cant">${cuenta}</span>
    ${L(44, 7, nombre, col, 155)}
    ${e.cod === VIDRIERA ? L(209, 7, T(3070)) : L(202, 7, `${e.cod === BONUS ? T(3321) : T(841)}${e.precio}`)}
    ${e.especial && e.cod !== VIDRIERA ? L(202, 21, `${T(842)}${e.especial}`, 'rgb(255,223,0)') : ''}
    ${e.minutos ? L(44, 21, `${T(843)}${minutos(e.minutos)}`) : ''}
    ${marca ? L(129, 21, marca[0], marca[1]) : ''}
  </div>`;
}

function Lista({ ids, w, cols }) {
  const m = E.mall, u = estado();
  return html`<div class="mall-lista-wnd" style=${`width:${cols === 2 ? 530 : 265}px;height:341px`}>
    <div class="mall-lista-grilla" style=${`grid-template-columns:repeat(${cols},${w}px)`}>
      ${ids.map((i) => m.entradas[i]).filter(Boolean).map((e) => html`<${Celda} e=${e} w=${w} sel=${u.sel === e.id}
        onClick=${() => { u.sel = e.id; avisar(); }}
        onDblClick=${() => { u.sel = e.id; abrirDlg('comprar'); }} />`)}
    </div>
  </div>`;
}

// el muneco del probador (12610, WND_CLASS_CUSTOM 263x289)
function Probador() {
  const ref = useRef();
  const u = estado();
  useEffect(() => animarRetrato(ref.current, () => ({ capas: E.mallProbador || (E.ents.get(E.yo) || {}).capas,
    dir: estado().dir, escala: 2, ajustar: true }), { cada: 100 }), []);
  return html`<canvas ref=${ref} width="263" height="250" class="mall-probador"></canvas>`;
}

function entradaSel() {
  const m = E.mall, u = estado();
  return m && u.sel != null ? m.entradas[u.sel] : null;
}
const puedeProbar = (e) => {
  const it = e && e.info;
  if (!it || !it.ranura) return false;
  // mallfittingchecksex: el sexo del objeto tiene que ser el del personaje
  const g = it.genero || '', yo = E.mall && E.mall.genero;
  return !(g.includes('男') && yo !== 'b') && !(g.includes('女') && yo !== 'g');
};
function abrirDlg(tipo) {
  const u = estado();
  const e = entradaSel();
  if (u.pag === 10 || !e || e.cod === VIDRIERA) return;     // MallBuyCheck: en la vidriera no hace nada
  u.dlg = tipo; u.n = 1; u.nombre = '';
  avisar();
}

// 59901 / 59911: ventanas sueltas (window.create) en su range de pantalla
function Dialogo() {
  const u = estado();
  const e = entradaSel();
  if (!u.dlg || !e) return null;
  const cerrar = () => { u.dlg = null; avisar(); };
  const total = (precioMall(e) * u.n).toLocaleString('en-US');
  const mas = (d) => { u.n = Math.max(1, Math.min(99, u.n + d)); avisar(); };
  if (u.dlg === 'comprar') {
    return html`<${Wnd} id=${59901} clave="mall_dlg" z=${(E.ventanas.mall?.z ?? 10) + 1} b=${{
      59908: { texto: total }, 59905: { texto: String(u.n) }, 59906: { clic: () => mas(-1) }, 59907: { clic: () => mas(1) },
      59903: { clic: () => { mandar({ t: 'mall_comprar', id: e.id, n: u.n }); cerrar(); } }, 59904: { clic: cerrar },
    }} />`;
  }
  return html`<${Wnd} id=${59911} clave="mall_dlg2" z=${(E.ventanas.mall?.z ?? 10) + 1} b=${{
    59913: { valorEdit: u.nombre, onInput: (ev) => { u.nombre = ev.target.value; } },
    59921: { texto: total }, 59917: { texto: String(u.n) }, 59918: { clic: () => mas(-1) }, 59919: { clic: () => mas(1) },
    59914: { clic: () => { if (!u.nombre.trim()) return; mandar({ t: 'mall_regalar', id: e.id, n: u.n, nombre: u.nombre.trim() }); cerrar(); } },
    59915: { clic: cerrar },
  }} />`;
}

export function MallWnd() {
  const m = E.mall, u = estado();
  const cerrar = () => { abrir('mall', false); u.dlg = null; tip(null); };
  const b = {};
  const pag = u.pag;
  const subs = (m && m.paginas && m.paginas[pag]) || [];
  // pestanas
  for (const [id, a] of Object.entries(PESTANAS)) {
    b[id] = { check: pag === a, mostrar: true, clic: () => { u.pag = a; u.sub = 0; u.sel = null; u.dlg = null; avisar(); } };
  }
  if (m && m.textos && m.textos[3040]) b[12416].texto = m.textos[3040];       // __BONUS_MALL: settitle(getstring(3040))
  // subpaginas: las que tienen titulo (MallHideSubBtn + FUN_005d3f20)
  SUBS.forEach((id, k) => {
    const s = subs[k];
    b[id] = s && s.nombre ? { texto: s.nombre, check: u.sub === k, clic: () => { u.sub = k; u.sel = null; avisar(); } } : { oculto: true };
  });
  b[12437] = pag === 8 ? { clic: () => { const e = entradaSel(); if (e) mandar({ t: 'mall_fav', id: e.id, quitar: true }); } } : { oculto: true };
  // el fondo de la pagina: 12402 lista, 12403 ayuda, 12601 probador (MallChangeBKPage)
  const bk = pag === 9 ? 2 : pag === 4 || pag === 10 ? 3 : 1;
  b[12402] = bk === 1 ? {} : { oculto: true };
  b[12403] = bk === 2 ? {} : { oculto: true };
  b[12601] = bk === 3 ? {} : { oculto: true };
  let ids = [];
  if (m) {
    if (pag === 8) ids = (E.mallFav || []).filter((i) => m.entradas[i]);
    else if (subs[u.sub]) ids = subs[u.sub].ids;
  }
  b[12404] = { html: m ? html`<${Lista} ids=${ids} w=${264} cols=${2} />` : html`<div class="tenue" style="padding:8px">Loading…</div>` };
  b[12602] = { html: m ? html`<${Lista} ids=${ids} w=${265} cols=${1} />` : '' };
  const sel = entradaSel();
  b[12610] = { html: bk === 3 ? html`<${Probador} />` : '' };
  b[12605] = { apagado: !puedeProbar(sel), clic: () => {
    if (!puedeProbar(sel)) return;
    u.prob = [...u.prob.filter((i) => i !== sel.item), sel.item];
    mandar({ t: 'mall_probar', items: u.prob });
  } };
  b[12606] = { clic: () => { u.prob = []; E.mallProbador = null; avisar(); } };
  b[12607] = { clic: () => { u.dir = (u.dir + 7) % 8; avisar(); } };
  b[12608] = { clic: () => { u.dir = (u.dir + 1) % 8; avisar(); } };
  // la mochila ("Your items"): de a 25, la barra baja de a fila (setrange 0..15)
  const bol = (E.bolsa && E.bolsa.bolsa) || [];
  const filas = Math.max(0, Math.ceil(bol.length / 5) - 5);
  u.desde = Math.min(u.desde, filas);
  BOLSA.forEach((id, k) => {
    const i = u.desde * 5 + k;
    b[id] = i < bol.length ? {
      html: html`<div class="mall-casilla" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const kk = ev.dataTransfer.getData('text/x-mall'); if (kk !== '') mandar({ t: 'mall_sacar', k: +kk, a: i }); }}>
        <${IconoWnd} it=${bol[i]} /></div>`,
    } : { oculto: true };
  });
  const usadas = bol.filter(Boolean).length;
  b[12527] = { valor: usadas, max: bol.length || 1, texto: `${usadas} / ${bol.length}` };
  b[56714] = { oculto: true };
  b[12501] = { mover: null };
  b[56702] = { html: filas ? html`<div class="mall-scroll" title="Scroll"
      onClick=${(ev) => { const r = ev.currentTarget.getBoundingClientRect(); u.desde = Math.round(((ev.clientY - r.top) / r.height) * filas); avisar(); }}></div>` : '' };
  // el Mall Inventory
  const mb = E.mallBolsa || [];
  MALLBOLSA.forEach((id, k) => {
    const it = mb[k];
    b[id] = { html: it ? html`<div class="icono-wnd" style="width:36px;height:36px" draggable="true"
        onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-mall', String(k)); tip(null); }}
        onDblClick=${() => mandar({ t: 'mall_sacar', k })}
        onMouseMove=${(ev) => tip(ev, html`<div>${tipItem({ ...it, venta: 0 })}
          ${it.vence ? html`<div class="tip-desc">${T(633, minutos(Math.max(0, Math.round((it.vence * 1000 - Date.now()) / 60000))))}</div>` : ''}
          ${it.de ? html`<div class="tip-desc" style="color:#ffff66">${T(928, it.de)}</div>` : ''}
          <div class="tenue">Double click or drag to your items to take it out.</div></div>`)}
        onMouseLeave=${() => tip(null)}>
        <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
        ${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}</div>` : '' };
  });
  // botones de abajo
  b[12441] = { clic: () => abrirDlg('comprar') };
  b[12442] = { clic: () => abrirDlg('regalar') };
  b[12443] = { clic: () => { const e = entradaSel(); if (e && u.pag !== 10) mandar({ t: 'mall_fav', id: e.id }); } };
  b[56700] = { clic: () => aviso('Recharging Angel Gold is not available on this server.', 'sistema') };
  b[12454] = { texto: (E.ag ?? 0).toLocaleString('en-US') };
  b[56704] = { texto: (E.bonus ?? 0).toLocaleString('en-US') };
  for (const id of [56705, 56706, 56707, 56708, 56709, 56710, 56711, 56712, 56713]) b[id] = { oculto: true };
  // 12422 / 12423: la pagina de ayuda de __MALLHELPWND + __CHINA (mall.lua MallHelpWnd). No tienen wsVisible y el
  // cliente solo las muestra en esa version: aca tapaban la lista y no dejaban elegir ni comprar
  b[12422] = { oculto: true }; b[12423] = { oculto: true };
  b[59604] = { oculto: true };                 // el aviso de la promocion (solo con un evento)
  b[12611] = { oculto: true };                 // "Item Mall purchases will give you:" (los premios de un evento)
  return html`<div onWheel=${(ev) => {
      const r = document.querySelector('[data-wnd="12501"]');
      if (r && r.contains(ev.target) && filas) { u.desde = Math.max(0, Math.min(filas, u.desde + Math.sign(ev.deltaY))); avisar(); }
    }}>
    <${Wnd} id=${12400} clave="mall" x=${50} y=${50} arrastrable=${true} cerrar=${cerrar} b=${b} />
    <${Dialogo} />
  </div>`;
}

export function abrirMall() {
  const ab = !(E.ventanas.mall && E.ventanas.mall.abierta);
  abrir('mall', 'alternar');
  if (ab) { mandar({ t: 'mall' }); alFrente('mall'); }
}
