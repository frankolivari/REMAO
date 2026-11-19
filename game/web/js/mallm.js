// El Item Mall de la interfaz moderna. Los mismos datos y mensajes que la 12400 (mall.js / mall.py), pensado de
// nuevo para encontrar y comprar rapido:
//   a la izquierda las paginas y subpaginas del original (con cuantos hay), Favorites y la vidriera
//   arriba la busqueda (en todo el mall), el orden y los saldos AG / Bonus
//   al medio las tarjetas: icono, nombre, precio (tachado si hay precio especial), New / Hot / Sale / Limited,
//   lo que dura
//   a la derecha el elegido: su tooltip, que trae si es una caja o un lucky bag (con la probabilidad de cada cosa),
//   el probador si es ropa, la cantidad, Buy y Gift
//   abajo el Mall Inventory: doble clic o arrastrar a la mochila; "Take all"
import { h } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir, aviso } from './state.js';
import { mandar, al } from './network.js';
import { iconoItem, animarRetrato } from './graphics.js';
import { tip, tipItem, Ventana } from './ui.js';

const html = htm.bind(h);
const BONUS = 60, VIDRIERA = 100;
const PAGINAS = [[0, 'Recommended', '★'], [1, 'Special', '✦'], [2, 'Lucky bags', '🎁'], [3, 'Pets & mounts', '🐾'],
  [4, 'Fashion', '👗'], [5, 'Bonus shop', '◆'], [10, 'Showcase', '🖼']];
const ORDEN = { def: 'Featured', barato: 'Price: low to high', caro: 'Price: high to low', nombre: 'Name' };

const T = (k, ...a) => {
  let t = ((E.mall && E.mall.textos) || {})[k] || '';
  for (const x of a) t = t.replace(/%[sd]/, String(x));
  return t;
};
const precio = (e) => e.especial || e.precio;
const fmt = (n) => (n ?? 0).toLocaleString('en-US');
function duracion(n) {
  if (!n) return '';
  const d = Math.floor(n / 1440), hh = Math.floor((n % 1440) / 60), m = n % 60;
  return d ? `${d} day${d > 1 ? 's' : ''}${hh ? ` ${hh} h` : ''}` : hh ? `${hh} h${m ? ` ${m} min` : ''}` : `${m} min`;
}

function u() {
  return (E.mallM ||= { pag: 0, sub: 0, sel: null, q: '', orden: 'def', n: 1, regalo: false, nombre: '', prob: [], dir: 7 });
}

// el contenido de las cajas: se pide una vez por entrada
al('mall_contenido', (m) => { (E.mallCont ||= {})[m.id] = m.caja || false; });

// las entradas iguales (mismo objeto, cantidad, precio y duracion) se muestran una vez
function sinRepetir(lista) {
  const ya = new Set();
  return lista.filter((e) => {
    const k = `${e.item}|${e.cant}|${e.precio}|${e.especial}|${e.minutos}|${e.cod === BONUS}`;
    if (ya.has(k)) return false;
    ya.add(k); return true;
  });
}

function visibles() {
  const m = E.mall, s = u();
  if (!m) return [];
  let l;
  const q = s.q.trim().toLowerCase();
  if (q) l = Object.values(m.entradas).filter((e) => (e.info?.nombre || '').toLowerCase().includes(q) && e.cod !== VIDRIERA);
  else if (s.pag === 'fav') l = (E.mallFav || []).map((i) => m.entradas[i]).filter(Boolean);
  else {
    const subs = m.paginas[s.pag] || [];
    l = ((subs[s.sub] || subs[0] || {}).ids || []).map((i) => m.entradas[i]).filter(Boolean);
  }
  l = sinRepetir(l);
  if (s.orden === 'barato') l = [...l].sort((a, b) => precio(a) - precio(b));
  else if (s.orden === 'caro') l = [...l].sort((a, b) => precio(b) - precio(a));
  else if (s.orden === 'nombre') l = [...l].sort((a, b) => (a.info?.nombre || '').localeCompare(b.info?.nombre || ''));
  return l;
}

function Marca({ e }) {
  if (e.marcas & 0x40) return html`<span class="mm-marca oferta">Sale</span>`;
  if (e.marcas & 0x80) return html`<span class="mm-marca limitado">Limited</span>`;
  if (e.marcas & 1) return html`<span class="mm-marca nuevo">New</span>`;
  if (e.marcas & 2) return html`<span class="mm-marca hot">Hot</span>`;
  return '';
}

function Precio({ e, n = 1 }) {
  if (e.cod === VIDRIERA) return html`<span class="mm-precio tenue">For display</span>`;
  const mon = e.cod === BONUS ? 'Bonus' : 'AG';
  return html`<span class="mm-precio">
    ${e.especial ? html`<s>${fmt(e.precio * n)}</s>` : ''}
    <b class=${e.especial ? 'especial' : ''}>${fmt(precio(e) * n)}</b><i class=${'mm-mon ' + (e.cod === BONUS ? 'bonus' : 'ag')}>${mon}</i></span>`;
}

function Tarjeta({ e, sel }) {
  const it = e.info || {};
  const fav = (E.mallFav || []).includes(e.id);
  return html`<div class=${'mm-tarjeta' + (sel ? ' sel' : '')} onClick=${() => elegir(e.id)}
      onDblClick=${() => { elegir(e.id); setTimeout(() => document.querySelector('.mm-cant input')?.select(), 30); }}
      title=${it.nombre}>
    <div class="mm-ico"><img src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      ${e.cant > 1 ? html`<span class="cant">${e.cant}</span>` : ''}</div>
    <div class="mm-txt">
      <div class="mm-nombre">${it.nombre}</div>
      <div class="mm-linea"><${Precio} e=${e} />${e.minutos ? html`<span class="mm-dura">⏱ ${duracion(e.minutos)}</span>` : ''}</div>
    </div>
    <${Marca} e=${e} />
    ${fav ? html`<span class="mm-fav-dot" title="Favorite">★</span>` : ''}
  </div>`;
}

function elegir(id) {
  const s = u();
  if (s.sel !== id) { s.sel = id; s.n = 1; s.regalo = false; }
  const m = E.mall;
  const e = m && m.entradas[id];
  if (e && E.mallCont?.[id] === undefined) { (E.mallCont ||= {})[id] = null; mandar({ t: 'mall_contenido', id }); }
  avisar();
}

const puedeProbar = (e) => {
  const it = e && e.info;
  if (!it || !it.ranura) return false;
  const g = it.genero || '', yo = E.mall && E.mall.genero;
  return !(g.includes('男') && yo !== 'b') && !(g.includes('女') && yo !== 'g');
};

function Probador() {
  const ref = useRef();
  useEffect(() => animarRetrato(ref.current, () => ({ capas: E.mallProbador || (E.ents.get(E.yo) || {}).capas,
    dir: u().dir, escala: 2, ajustar: true }), { cada: 100 }), []);
  return html`<canvas ref=${ref} width="210" height="200" class="mm-muneco"></canvas>`;
}

function Contenido({ e }) {
  const c = E.mallCont?.[e.id];
  if (c === null || c === undefined) return html`<div class="mm-caja tenue">Checking the contents…</div>`;
  if (!c) return '';
  const l = [...c.items].sort((a, b) => b.pct - a.pct);
  const [t0, t1] = c.tiradas;
  return html`<div class="mm-caja">
    <h5>${c.todo ? 'Contains all of these' : t1 > 1 ? `Gives ${t0 === t1 ? t0 : `${t0}–${t1}`} of these` : 'Gives one of these'}</h5>
    <div class="mm-caja-lista">${l.map((x) => html`<div class="mm-caja-fila" onMouseMove=${(ev) => tip(ev, tipItem({ ...x.info, venta: 0 }))}
        onMouseLeave=${() => tip(null)}>
      <img src=${iconoItem(x.info.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      <span class="n">${x.info.nombre}${x.cant > 1 ? html` <b>×${x.cant}</b>` : ''}</span>
      ${c.todo ? '' : html`<span class=${'pct' + (x.pct < 1 ? ' raro' : '')}>${x.pct < 0.1 ? '<0.1' : x.pct}%</span>`}</div>`)}</div>
  </div>`;
}

function Detalle({ e }) {
  const s = u();
  if (!e) return html`<aside class="mm-det vacio"><div class="mm-det-vacio">🛍️<p>Pick an item to see what it is, what it contains and to buy it.</p></div></aside>`;
  const it = e.info || {};
  const fav = (E.mallFav || []).includes(e.id);
  const vidriera = e.cod === VIDRIERA;
  const mon = e.cod === BONUS ? (E.bonus ?? 0) : (E.ag ?? 0);
  const alcanza = mon >= precio(e) * s.n;
  const poner = (n) => { s.n = Math.max(1, Math.min(99, n | 0 || 1)); avisar(); };
  const comprar = () => {
    if (s.regalo) {
      if (!s.nombre.trim()) return aviso('Write the name of the character who gets the gift.', 'malo');
      mandar({ t: 'mall_regalar', id: e.id, n: s.n, nombre: s.nombre.trim() });
      s.regalo = false;
    } else mandar({ t: 'mall_comprar', id: e.id, n: s.n });
    avisar();
  };
  const probar = puedeProbar(e);
  return html`<aside class="mm-det">
    <div class="mm-det-cab">
      <div class="mm-ico grande"><img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
        ${e.cant > 1 ? html`<span class="cant">${e.cant}</span>` : ''}</div>
      <div><div class="mm-det-nombre">${it.nombre}</div>
        <div class="mm-linea"><${Precio} e=${e} /><${Marca} e=${e} /></div>
        ${e.minutos ? html`<div class="tenue chico-txt">Lasts ${duracion(e.minutos)}${e.ya ? ' (from purchase)' : ''}</div>` : ''}</div>
      <button class=${'mm-estrella' + (fav ? ' on' : '')} title=${fav ? 'Remove from favorites' : 'Add to favorites'} disabled=${vidriera}
        onClick=${() => mandar({ t: 'mall_fav', id: e.id, quitar: fav })}>${fav ? '★' : '☆'}</button>
    </div>
    <div class="mm-det-cuerpo">
      ${probar ? html`<div class="mm-probador"><${Probador} />
        <div class="seg">
          <button class="secundario chico" onClick=${() => { s.dir = (s.dir + 7) % 8; avisar(); }}>⟲</button>
          <button class="chico" onClick=${() => { s.prob = [...s.prob.filter((i) => i !== e.item), e.item]; mandar({ t: 'mall_probar', items: s.prob }); }}>Try on</button>
          <button class="secundario chico" onClick=${() => { s.prob = []; E.mallProbador = null; avisar(); }}>Reset</button>
          <button class="secundario chico" onClick=${() => { s.dir = (s.dir + 1) % 8; avisar(); }}>⟳</button></div></div>` : ''}
      <${Contenido} e=${e} />
      <div class="mm-tip">${tipItem({ ...it, venta: 0 })}</div>
      ${e.hasta ? html`<div class="chico-txt" style="color:#ffe680">${T(1943, e.hasta)}</div>` : ''}
    </div>
    ${vidriera ? html`<div class="mm-comprar"><span class="tenue">This item is on display only.</span></div>` : html`<div class="mm-comprar">
      ${s.regalo ? html`<input class="mm-regalo" placeholder="Character name" value=${s.nombre} autofocus
        onInput=${(ev) => { s.nombre = ev.target.value; }} onKeyDown=${(ev) => { if (ev.key === 'Enter') comprar(); ev.stopPropagation(); }} />` : ''}
      <div class="mm-fila-compra">
        <div class="mm-cant"><button class="secundario" onClick=${() => poner(s.n - 1)}>−</button>
          <input value=${s.n} onInput=${(ev) => poner(+ev.target.value)} onKeyDown=${(ev) => { if (ev.key === 'Enter') comprar(); ev.stopPropagation(); }} />
          <button class="secundario" onClick=${() => poner(s.n + 1)}>+</button></div>
        <div class="mm-total"><span class="tenue">Total</span><${Precio} e=${e} n=${s.n} /></div>
      </div>
      ${!alcanza ? html`<div class="mm-falta">Not enough ${e.cod === BONUS ? 'Bonus points' : 'Angel Gold'}.</div>` : ''}
      <div class="seg">
        <button class="principal" disabled=${!alcanza} onClick=${comprar}>${s.regalo ? 'Send gift' : 'Buy'}</button>
        <button class="secundario" onClick=${() => { s.regalo = !s.regalo; avisar(); }}>${s.regalo ? 'Cancel' : 'Gift…'}</button>
      </div>
    </div>`}
  </aside>`;
}

function Inventario() {
  const mb = E.mallBolsa || [];
  return html`<footer class="mm-inv">
    <div class="mm-inv-cab"><b>Mall Inventory</b><span class="tenue">${mb.length ? 'Double click or drag to your backpack' : 'What you buy arrives here.'}</span>
      ${mb.length ? html`<button class="chico" onClick=${() => mandar({ t: 'mall_sacar', todo: true })}>Take all (${mb.length})</button>` : ''}</div>
    <div class="mm-inv-fila">${mb.map((it, k) => html`<div class="m-casilla" key=${k}>
      <div class="m-item" draggable="true" onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-mall', String(k)); tip(null); }}
        onDblClick=${() => mandar({ t: 'mall_sacar', k })}
        onMouseMove=${(ev) => tip(ev, html`<div>${tipItem({ ...it, venta: 0 })}${it.de ? html`<div class="tip-desc" style="color:#ffff66">${T(928, it.de)}</div>` : ''}</div>`)}
        onMouseLeave=${() => tip(null)}>
        <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
        ${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}
        ${it.de ? html`<span class="mm-regalo-ico" title=${'Gift from ' + it.de}>🎁</span>` : ''}</div></div>`)}
      ${!mb.length ? Array.from({ length: 8 }, () => html`<div class="m-casilla"></div>`) : ''}</div>
  </footer>`;
}

export function MallM() {
  const m = E.mall, s = u();
  const cerrar = () => { abrir('mall', false); tip(null); };
  const ancho = Math.min(980, innerWidth - 20);
  if (!m) return html`<${Ventana} id="mall" titulo="Item Mall" ancho=${ancho} cerrar=${cerrar}><div class="tenue" style="padding:30px">Loading…</div></${Ventana}>`;
  const lista = visibles();
  const sel = s.sel != null ? m.entradas[s.sel] : null;
  const ir = (pag, sub = 0) => { s.pag = pag; s.sub = sub; s.q = ''; avisar(); };
  const cuantos = (ids) => sinRepetir(ids.map((i) => m.entradas[i]).filter(Boolean)).length;
  return html`<${Ventana} id="mall" titulo="Item Mall" ancho=${ancho} cerrar=${cerrar}>
    <div class="mm">
      <header class="mm-cab">
        <label class="mm-buscar"><span>⌕</span><input placeholder="Search the whole mall…" value=${s.q}
          onInput=${(ev) => { s.q = ev.target.value; avisar(); }} onKeyDown=${(ev) => { if (ev.key === 'Escape') { s.q = ''; avisar(); } ev.stopPropagation(); }} /></label>
        <select value=${s.orden} onChange=${(ev) => { s.orden = ev.target.value; avisar(); }}>
          ${Object.entries(ORDEN).map(([k, n]) => html`<option value=${k}>${n}</option>`)}</select>
        <span class="espacio"></span>
        <span class="mm-saldo ag" title="Angel Gold"><i>AG</i>${fmt(E.ag)}</span>
        <span class="mm-saldo bonus" title="Bonus points (1 for every 100 AG spent)"><i>Bonus</i>${fmt(E.bonus)}</span>
        <button class="secundario chico" onClick=${() => aviso('Recharging Angel Gold is not available on this server.', 'sistema')}>Recharge</button>
      </header>
      <div class="mm-cuerpo">
        <nav class="mm-nav">
          ${PAGINAS.map(([p, n, ic]) => {
            const subs = m.paginas[p] || [];
            const abierta = !s.q && s.pag === p;
            const con = subs.filter((x) => x.ids.length);
            return html`<div class=${'mm-pag' + (abierta ? ' abierta' : '')}>
              <button class="mm-pag-b" onClick=${() => ir(p, con.length ? subs.indexOf(con[0]) : 0)}><span class="ic">${ic}</span>${n}</button>
              ${abierta && con.length > 1 ? html`<div class="mm-subs">${subs.map((x, k) => x.ids.length ? html`<button class=${s.sub === k ? 'activa' : ''}
                onClick=${() => ir(p, k)}>${x.nombre || n}<span>${cuantos(x.ids)}</span></button>` : '')}</div>` : ''}</div>`;
          })}
          <div class=${'mm-pag' + (!s.q && s.pag === 'fav' ? ' abierta' : '')}>
            <button class="mm-pag-b" onClick=${() => ir('fav')}><span class="ic">♥</span>Favorites<span class="tenue">${(E.mallFav || []).length || ''}</span></button></div>
        </nav>
        <section class="mm-lista">
          <div class="mm-lista-cab">${s.q ? html`<b>${lista.length}</b> results for “${s.q}”` : html`<b>${lista.length}</b> items`}</div>
          <div class="mm-grilla">${lista.map((e) => html`<${Tarjeta} key=${e.id} e=${e} sel=${sel && sel.id === e.id} />`)}</div>
          ${!lista.length ? html`<div class="mm-nada">${s.pag === 'fav' && !s.q ? 'No favorites yet: select an item and click ☆.' : 'Nothing found.'}</div>` : ''}
        </section>
        <${Detalle} e=${sel} />
      </div>
      <${Inventario} />
    </div>
  </${Ventana}>`;
}
