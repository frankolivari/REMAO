// La ficha del personaje y la tienda de NPC en la interfaz moderna. Mismos datos y mensajes que la 33800 y la 13401
// (ui.js PersonajeWnd / TiendaWnd); pensadas de nuevo:
//   Character: el muñeco animado en el medio con las casillas de equipo alrededor (Equipment / Fashion), arriba nombre,
//     clase, nivel, gremio y titulo, y a la derecha los atributos agrupados (Offense / Defense / Resistances) con lo
//     que significa cada uno. Arrastrar de la mochila a una casilla equipa; clic (o clic derecho) la saca.
//   Shop: Buy / Sell, busqueda, tarjetas con icono y precio (en rojo si no alcanza), el elegido con cantidad, total y
//     el oro que queda. Doble clic compra / vende de una.
import { h } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { iconoItem, animarRetrato } from './graphics.js';
import { tip, tipItem, tinteDur, Ventana, NOMBRE_RANURA } from './ui.js';
import { clicRefuerzo } from './refuerzo.js';
import { abrirTitulos } from './logros.js';

const html = htm.bind(h);
const fmt = (n) => Math.round(n ?? 0).toLocaleString('en-US');

// [ranura, columna, fila] alrededor del muñeco (3 columnas: izquierda, -, derecha)
const EQUIPO = [['cabeza', 0, 0], ['accesorio1', 2, 0], ['cuerpo', 0, 1], ['accesorio2', 2, 1], ['mano_der', 0, 2], ['mano_izq', 2, 2],
  ['manos', 0, 3], ['espalda', 2, 3], ['pies', 0, 4], ['montura', 2, 4]];
const MODA = [['moda_cabeza', 0, 0], ['moda_cuerpo', 0, 1], ['moda_der', 0, 2], ['moda_izq', 2, 2], ['moda_pies', 0, 3], ['moda_espalda', 2, 3]];

function Casilla({ r }) {
  const it = ((E.bolsa && E.bolsa.equipo) || {})[r];
  const [sobre, setSobre] = useState(false);
  const soltar = (ev) => {
    ev.preventDefault(); setSobre(false);
    const k = ev.dataTransfer.getData('text/x-slot');
    if (k !== '') mandar({ t: 'equipar', k: +k });
  };
  const sacar = () => it && !clicRefuerzo({ cont: 'equipo', r }) && mandar({ t: 'desequipar', r });
  return html`<div class=${'fm-casilla' + (it ? '' : ' vacia') + (sobre ? ' sobre' : '')}
      onDragOver=${(ev) => { ev.preventDefault(); setSobre(true); }} onDragLeave=${() => setSobre(false)} onDrop=${soltar}
      onClick=${sacar} onContextMenu=${(ev) => { ev.preventDefault(); sacar(); }}
      onMouseMove=${(ev) => tip(ev, it ? html`<div>${tipItem(it)}<div class="tip-desc tenue">Click to take it off</div></div>` : html`<div><b>${NOMBRE_RANURA[r]}</b><div class="tenue">Empty · drag an item here</div></div>`)}
      onMouseLeave=${() => tip(null)}>
    ${it ? html`<img src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      ${it.mas ? html`<span class="fm-mas">+${it.mas}</span>` : ''}
      ${tinteDur(it) ? html`<i class="fm-dur" style=${`background:${tinteDur(it)}`}></i>` : ''}`
      : html`<span class="fm-ranura">${NOMBRE_RANURA[r].replace('Fashion ', '')}</span>`}
  </div>`;
}

function Muneco({ dir }) {
  const ref = useRef();
  useEffect(() => animarRetrato(ref.current, () => ({ capas: (E.ents.get(E.yo) || {}).capas, dir: dir.current, escala: 2, ajustar: true }), { cada: 100 }), []);
  return html`<canvas ref=${ref} width="170" height="230" class="fm-muneco"></canvas>`;
}

const GRUPOS = [
  ['Offense', [['atk', 'Attack', 'Physical damage before defense'], ['matk', 'Magic attack', 'Damage of spells'],
    ['precision', 'Accuracy', 'Chance to hit'], ['critico', 'Critical', 'Chance of a critical hit'],
    ['intervalo', 'Attack every', 'Time between basic attacks'], ['rango', 'Range', 'Basic attack reach, in tiles'],
    ['ofensa', 'Offense', 'Total weapon level (x2 for two-handed weapons)']]],
  ['Defense', [['def', 'Defense', 'Reduces physical damage'], ['mdef', 'Magic defense', 'Reduces magic damage'],
    ['bloqueo', 'Block', 'Chance to block a hit'], ['agilidad', 'Agility', 'Chance to dodge'],
    ['guardia', 'Guard', 'Total armor level']]],
  ['Resistances', [['res_rayo', 'Thunder', ''], ['res_fuego', 'Fire', ''], ['res_hielo', 'Ice', ''], ['res_corrosion', 'Corrosion', ''],
    ['res_cuerpo', 'Body', 'Resists physical states (stun, slow…)'], ['res_mente', 'Mind', 'Resists mental states (sleep, confusion…)']]],
];

export function PersonajeM() {
  const f = E.ficha;
  const [moda, setModa] = useState(false);
  const dir = useRef(4);
  if (!f) return null;
  const s = f.stats || {};
  const val = (k) => k === 'intervalo' ? `${((f.intervalo_ms || 0) / 1000).toFixed(2)} s`
    : k === 'atk' && s.atk_var ? `${fmt(s.atk)}–${fmt(s.atk + s.atk_var)}`
    : fmt(s[k] ?? f[k] ?? 0);
  const g = E.gremio, yo = E.ents.get(E.yo) || {};
  const titulo = yo.titulo ? String(yo.titulo).replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '') : '';
  const b = E.barras;
  const pct = b.exp_sig > b.exp_nivel ? Math.max(0, Math.min(100, (100 * (b.exp - b.exp_nivel)) / (b.exp_sig - b.exp_nivel))) : 0;
  const lado = (lista, col) => lista.filter((x) => x[1] === col).sort((a, c) => a[2] - c[2]).map(([r]) => html`<${Casilla} r=${r} key=${r} />`);
  const lista = moda ? MODA : EQUIPO;
  return html`<${Ventana} id="ficha" clase="personaje" titulo="Character" ancho=${640} x0=${20} y0=${110}>
    <div class="fm">
      <div class="fm-cab">
        <div><div class="fm-nombre">${f.nombre}</div>
          <div class="fm-sub"><span class="fm-chip">Lv ${f.nivel}</span><span>${f.clase_nombre}</span>
            ${g && g.nombre ? html`<span class="tenue">· ${g.nombre}${g.rangos && g.yo ? ` (${g.rangos[g.yo.rango] || ''})` : ''}</span>` : ''}</div>
          ${titulo ? html`<div class="fm-titulo">❝ ${titulo} ❞</div>` : ''}</div>
        <div class="fm-exp"><div class="fm-exp-barra"><i style=${`width:${pct}%`}></i></div>
          <span>${pct.toFixed(2)}% to Lv ${f.nivel + 1}</span></div>
      </div>
      <div class="fm-cuerpo">
        <div class="fm-doll">
          <div class="seg fm-pest"><button class=${moda ? 'secundario' : 'activo'} onClick=${() => setModa(false)}>Equipment</button>
            <button class=${moda ? 'activo' : 'secundario'} onClick=${() => setModa(true)}>Fashion</button></div>
          <div class="fm-doll-fila">
            <div class="fm-col">${lado(lista, 0)}</div>
            <div class="fm-centro"><${Muneco} dir=${dir} />
              <div class="fm-girar"><button class="secundario chico" onClick=${() => { dir.current = (dir.current + 7) % 8; }}>⟲</button>
                <button class="secundario chico" onClick=${() => { dir.current = (dir.current + 1) % 8; }}>⟳</button></div></div>
            <div class="fm-col">${lado(lista, 2)}</div>
          </div>
          <div class="fm-vida"><span><b class="hp">HP</b> ${fmt(b.hp)} / ${fmt(s.hp_max ?? b.hp_max)}</span>
            <span><b class="mp">MP</b> ${fmt(b.mp)} / ${fmt(s.mp_max ?? b.mp_max)}</span></div>
        </div>
        <div class="fm-stats">${GRUPOS.map(([n, l]) => html`<section><h5>${n}</h5>${l.map(([k, nom, ayuda]) => html`<div class="fm-stat"
            onMouseMove=${ayuda ? (ev) => tip(ev, html`<div><b>${nom}</b><div class="tenue">${ayuda}</div></div>`) : null} onMouseLeave=${() => tip(null)}>
          <span>${nom}</span><b>${val(k)}</b></div>`)}</section>`)}
          <div class="fm-pie"><button class="secundario chico" onClick=${abrirTitulos}>Titles…</button>
            <span class="tenue">Drag gear from your backpack onto a slot.</span></div>
        </div>
      </div>
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ ver el equipo de otro (clic derecho -> View equipment)
E.inspeccion = null;
al('inspeccion', (m) => { E.inspeccion = m; avisar(); });
function CasillaAjena({ it, r }) {
  return html`<div class=${'fm-casilla' + (it ? '' : ' vacia')}
      onMouseMove=${(ev) => tip(ev, it ? tipItem(it) : html`<div><b>${NOMBRE_RANURA[r]}</b><div class="tenue">Empty</div></div>`)}
      onMouseLeave=${() => tip(null)}>
    ${it ? html`<img src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      ${it.ref ? html`<span class="fm-mas">+${it.ref}</span>` : ''}` : html`<span class="fm-ranura">${NOMBRE_RANURA[r].replace('Fashion ', '')}</span>`}
  </div>`;
}
function MunecoAjeno({ capas }) {
  const ref = useRef();
  useEffect(() => animarRetrato(ref.current, () => ({ capas: (E.inspeccion || {}).capas || capas, dir: 4, escala: 2, ajustar: true }), { cada: 100 }), []);
  return html`<canvas ref=${ref} width="170" height="230" class="fm-muneco"></canvas>`;
}
export function InspeccionWnd() {
  const x = E.inspeccion;
  const [moda, setModa] = useState(false);
  if (!x || E.pantalla !== 'juego') return null;
  const cerrar = () => { E.inspeccion = null; tip(null); avisar(); };
  const lista = moda ? MODA : EQUIPO;
  const lado = (col) => lista.filter((y) => y[1] === col).sort((a, c) => a[2] - c[2]).map(([r]) => html`<${CasillaAjena} r=${r} it=${x.equipo[r]} key=${r} />`);
  const titulo = x.titulo ? String(x.titulo).replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '') : '';
  return html`<${Ventana} id="inspeccion" clase="personaje" titulo=${`${x.nombre}'s equipment`} ancho=${380} cerrar=${cerrar}>
    <div class="fm">
      <div class="fm-cab"><div><div class="fm-nombre">${x.nombre}</div>
        <div class="fm-sub"><span class="fm-chip">Lv ${x.nivel}</span><span>${x.clase_nombre}</span>${x.gremio ? html`<span class="tenue">· ${x.gremio}</span>` : ''}</div>
        ${titulo ? html`<div class="fm-titulo">❝ ${titulo} ❞</div>` : ''}</div></div>
      <div class="fm-doll">
        <div class="seg fm-pest"><button class=${moda ? 'secundario' : 'activo'} onClick=${() => setModa(false)}>Equipment</button>
          <button class=${moda ? 'activo' : 'secundario'} onClick=${() => setModa(true)}>Fashion</button></div>
        <div class="fm-doll-fila"><div class="fm-col">${lado(0)}</div><div class="fm-centro"><${MunecoAjeno} capas=${x.capas} /></div><div class="fm-col">${lado(2)}</div></div>
      </div>
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ la tienda
export function TiendaM() {
  const t = E.tienda;
  const [pag, setPag] = useState(0);
  const [q, setQ] = useState('');
  const [sel, setSel] = useState(null);
  const [n, setN] = useState(1);
  if (!t) return null;
  const cerrar = () => { E.tienda = null; avisar(); tip(null); };
  const oro = E.barras.oro ?? 0;
  const bolsa = ((E.bolsa && E.bolsa.bolsa) || []).map((it, k) => it && { ...it, k }).filter((it) => it && it.venta && !it.intransferible);
  const busca = q.trim().toLowerCase();
  const lista = (pag === 0 ? t.items : bolsa).filter((x) => !busca || (x.nombre || '').toLowerCase().includes(busca));
  const clave = (x) => (pag === 0 ? x.id : x.k);
  const elegido = lista.find((x) => clave(x) === sel) || null;
  const precio = (x) => (pag === 0 ? x.precio : x.venta);
  const max = elegido ? (pag === 0 ? (elegido.apilable > 1 ? 999 : 1) : elegido.cant || 1) : 1;
  const cant = Math.max(1, Math.min(max, n | 0 || 1));
  const total = elegido ? precio(elegido) * cant : 0;
  const falta = pag === 0 && total > oro;
  const hacer = (x = elegido, c = cant) => {
    if (!x) return;
    if (pag === 0) mandar({ t: 'comprar', item: x.id, cant: x.apilable > 1 ? c : 1 });
    else mandar({ t: 'vender', k: x.k, cant: Math.min(c, x.cant || 1) });
  };
  const cambiar = (p) => { setPag(p); setSel(null); setN(1); setQ(''); };
  return html`<${Ventana} id="tienda" titulo=${t.nombre ? `${t.nombre}` : 'Shop'} ancho=${560} x0=${Math.max(10, innerWidth / 2 - 380)} y0=${100} cerrar=${cerrar}>
    <div class="tm">
      <div class="tm-cab">
        <div class="seg"><button class=${pag === 0 ? 'activo' : 'secundario'} onClick=${() => cambiar(0)}>Buy</button>
          <button class=${pag === 1 ? 'activo' : 'secundario'} onClick=${() => cambiar(1)}>Sell${bolsa.length ? ` (${bolsa.length})` : ''}</button></div>
        <label class="mm-buscar"><span>⌕</span><input placeholder="Search…" value=${q} onInput=${(ev) => setQ(ev.target.value)}
          onKeyDown=${(ev) => ev.stopPropagation()} /></label>
        <span class="tm-oro" title="Your silver"><i></i>${fmt(oro)}</span>
      </div>
      <div class="tm-lista">${lista.map((x) => {
        const p = precio(x);
        return html`<div class=${'tm-fila' + (elegido === x ? ' sel' : '') + (pag === 0 && p > oro ? ' caro' : '')} key=${clave(x)}
            onClick=${() => { setSel(clave(x)); setN(pag === 0 ? 1 : x.cant || 1); }} onDblClick=${() => hacer(x, pag === 0 ? 1 : x.cant || 1)}
            onMouseMove=${(ev) => tip(ev, tipItem(x, p))} onMouseLeave=${() => tip(null)}>
          <div class="mm-ico"><img src=${iconoItem(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
            ${x.cant > 1 ? html`<span class="cant">${x.cant}</span>` : ''}</div>
          <div class="tm-txt"><div class="tm-nombre">${x.nombre}</div>
            <div class="tm-precio"><i></i>${fmt(p)}${pag === 1 && x.cant > 1 ? html`<span class="tenue"> each</span>` : ''}</div></div>
        </div>`;
      })}
        ${!lista.length ? html`<div class="mm-nada">${busca ? 'Nothing found.' : pag === 0 ? 'Nothing for sale.' : 'Nothing in your backpack can be sold here.'}</div>` : ''}</div>
      <div class="tm-pie">
        ${elegido ? html`<div class="tm-elegido"><b>${elegido.nombre}</b>
          <div class="mm-cant"><button class="secundario" onClick=${() => setN(cant - 1)}>−</button>
            <input value=${cant} onInput=${(ev) => setN(+ev.target.value.replace(/\D/g, ''))} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') hacer(); }} />
            <button class="secundario" onClick=${() => setN(cant + 1)}>+</button>
            ${max > 1 ? html`<button class="secundario chico tm-max" onClick=${() => setN(pag === 0 ? Math.max(1, Math.min(max, Math.floor(oro / Math.max(1, precio(elegido))))) : max)}>Max</button>` : ''}</div>
          <div class="tm-total"><span class="tenue">${pag === 0 ? 'Total' : 'You get'}</span><b class=${falta ? 'falta' : ''}><i></i>${fmt(total)}</b>
            ${pag === 0 ? html`<small class="tenue">${falta ? 'Not enough silver' : `${fmt(oro - total)} left`}</small>` : ''}</div>
          <button class="principal" disabled=${falta} onClick=${() => hacer()}>${pag === 0 ? 'Buy' : 'Sell'}</button></div>`
          : html`<span class="tenue">${pag === 0 ? 'Pick an item to buy · double click buys one' : 'Pick an item to sell · double click sells the stack'}</span>`}
      </div>
    </div>
  </${Ventana}>`;
}
