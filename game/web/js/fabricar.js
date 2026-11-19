// Fabricacion (make.l): 57000 "Crafting - List of Recipes" (el arbol 2814: una carpeta por 分類 y las recetas
// aprendidas) y 2800 "Production - Recipe Information" (lo que da 57001.., lo que pide 2824.. en rojo si falta, la
// cantidad 2819, Maximum 2843, Add 2822, la cola 2831 con Delete 2809, el tiempo 2835, las barras 57010 / 57011,
// Start 2807, Stop 2808 -> 2836). Alt+O o el boton 45000. La cola es del cliente: un 'empezar' (0x36) por unidad.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';
import { useState } from 'preact/hooks';

const html = htm.bind(h);
E.recetas = [];
E.recetasIds = new Set();
const st = () => (E.fabUI ||= { sel: null, n: 1, cola: [], abiertas: {}, colaSel: null, haciendo: null, dlg: false });
al('recetas', (m) => { E.recetas = m.lista; E.recetasIds = new Set(m.lista.map((x) => x.id)); E.recetasTextos = m.textos || {}; });
al('fabricando', (m) => { const u = st(); u.haciendo = { id: m.id, ms: m.ms, t0: performance.now() }; animar(); });
al('fabricado', (m) => {
  const u = st();
  u.haciendo = null;
  if (m.parar) { u.corriendo = false; return; }
  const c = u.cola[0];
  if (c && c.id === m.id) { c.n -= 1; if (c.n <= 0) u.cola.shift(); }
  if (u.corriendo && u.cola.length) setTimeout(() => mandar({ t: 'fabricar', accion: 'empezar', id: u.cola[0].id }), 50);
  else u.corriendo = false;
});
function animar() { const u = st(); if (!u.haciendo) return; avisar(); requestAnimationFrame(animar); }

export function abrirFabricar() {
  const v = (E.ventanas.fabricar ||= {});
  v.abierta = !v.abierta;
  if (v.abierta) mandar({ t: 'fabricar', accion: 'recetas' });
  avisar();
}

const cuantos = (id) => ((E.bolsa && E.bolsa.bolsa) || []).reduce((s, x) => s + (x && x.id === id ? x.cant : 0), 0);
function reservado(id) {     // lo que ya pide la cola (FUN_0055cec0)
  let n = 0;
  for (const c of st().cola) { const r = E.recetas.find((x) => x.id === c.id); for (const p of (r ? r.pide : [])) if (p.id === id) n += p.cant * c.n; }
  return n;
}
function maximo(r) {
  if (!r || !r.pide.length) return 0;
  return Math.min(10000, ...r.pide.map((p) => Math.floor(Math.max(0, cuantos(p.id) - reservado(p.id)) / p.cant)));
}
const fmtSeg = (s) => {
  const T = E.recetasTextos || {};
  const hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = Math.floor(s % 60);
  const f = (t, ...a) => { let x = t || ''; for (const v of a) x = x.replace(/%02d/, String(v).padStart(2, '0')); return x; };
  return hh ? f(T[385], hh, mm, ss) : mm ? f(T[384], mm, ss) : f(T[383], ss);
};

function Arbol() {
  const u = st();
  const grupos = {};
  for (const r of E.recetas) (grupos[r.tipo] ||= []).push(r);
  return html`<div class="amigos-arbol" style="width:237px;height:420px">${Object.keys(grupos).sort().map((g) => html`
    <div class="amigos-grupo" style="cursor:pointer" onClick=${() => { u.abiertas[g] = !u.abiertas[g]; avisar(); }}>${u.abiertas[g] ? '−' : '+'} ${g}</div>
    ${u.abiertas[g] ? grupos[g].map((r) => html`<div class=${'lista-fila' + (u.sel === r.id ? ' sel' : '')} style="padding-left:16px"
      onClick=${() => { u.sel = r.id; u.n = Math.min(1, maximo(r)) || 1; avisar(); }}>${r.nombre}</div>`) : ''}`)}
    ${!E.recetas.length ? html`<div class="tenue" style="padding:4px">No recipes learned yet. Right click a recipe to learn it.</div>` : ''}</div>`;
}

function Icono({ it, rojo }) {
  if (!it) return '';
  return html`<div class="icono-wnd" style="width:36px;height:36px" onMouseMove=${(ev) => tip(ev, tipItem({ ...it, venta: 0 }))} onMouseLeave=${() => tip(null)}>
    <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    <span class="cant" style=${rojo ? 'color:#f44' : ''}>${it.cant}</span></div>`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Una sola ventana: a la izquierda las recetas por 分類 con busqueda (en gris las que todavia no da el nivel, con un
// punto las que se pueden hacer ya), a la derecha la elegida (lo que da, lo que pide con lo que tenes, la chance, el
// tiempo), la cantidad con Max y la cola con Start / Stop y las dos barras.
function FabricarM() {
  const u = st();
  const [q, setQ] = useState('');
  const r = E.recetas.find((x) => x.id === u.sel);
  const nivel = E.barras.nivel || 1;
  const max = maximo(r);
  const cerrar = () => { E.ventanas.fabricar.abierta = false; avisar(); tip(null); };
  const total = u.cola.reduce((s, c) => { const x = E.recetas.find((y) => y.id === c.id); return s + (x ? x.tiempo * c.n : 0); }, 0);
  const prog = u.haciendo ? Math.min(1, (performance.now() - u.haciendo.t0) / u.haciendo.ms) : 0;
  const busca = q.trim().toLowerCase();
  const grupos = {};
  for (const x of E.recetas) if (!busca || x.nombre.toLowerCase().includes(busca)) (grupos[x.tipo] ||= []).push(x);
  const T = E.recetasTextos || {};
  const agregar = () => {
    if (!r) return;
    if (u.cola.some((c) => c.id === r.id)) return aviso('This item is already in the production list.', 'malo');
    u.cola.push({ id: r.id, n: Math.min(u.n || 1, max) }); u.n = 1; avisar();
  };
  const item = (it, rojo) => html`<div class="fb-item" onMouseMove=${(ev) => tip(ev, tipItem({ ...it, venta: 0 }))} onMouseLeave=${() => tip(null)}>
    <div class="mm-ico"><img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></div>
    <div class="sm-quien"><b>${it.nombre || `Item ${it.id}`}</b><small class=${rojo ? 'falta' : ''}>${rojo != null ? `${cuantos(it.id)} / ${it.cant}` : `×${it.cant}`}</small></div></div>`;
  return html`<${Ventana} id="fabricar" clase="crafting" titulo="Crafting" ancho=${680} x0=${Math.max(10, innerWidth / 2 - 340)} y0=${80} cerrar=${cerrar}>
    <div class="fb">
      <div class="fb-recetas">
        <label class="mm-buscar"><span>⌕</span><input placeholder="Find a recipe…" value=${q} onInput=${(ev) => setQ(ev.target.value)} onKeyDown=${(ev) => ev.stopPropagation()} /></label>
        <div class="sm-lista">${Object.keys(grupos).sort().map((g) => html`
          <button class="fb-grupo" onClick=${() => { u.abiertas[g] = !u.abiertas[g]; avisar(); }}>${u.abiertas[g] || busca ? '▾' : '▸'} ${g}<span>${grupos[g].length}</span></button>
          ${u.abiertas[g] || busca ? grupos[g].map((x) => html`<button class=${'fb-receta' + (u.sel === x.id ? ' sel' : '') + (nivel < x.nivel ? ' bajo' : '')}
            onClick=${() => { u.sel = x.id; u.n = 1; avisar(); }}>${maximo(x) && nivel >= x.nivel ? html`<i class="sm-punto on"></i>` : html`<i class="sm-punto"></i>`}${x.nombre}</button>`) : ''}`)}
          ${!E.recetas.length ? html`<div class="mm-nada">No recipes learned yet. Use a recipe item from your backpack to learn it.</div>` : ''}</div>
      </div>
      <div class="fb-detalle">${r ? html`
        <div class="fb-cab"><b>${r.nombre}</b><span class="tenue">${r.tipo} · Lv ${r.nivel}${nivel < r.nivel ? ' (too low)' : ''} · ${(T[382] || 'Chance: %2d%').replace('%2d', r.prob)} · ${fmtSeg(r.tiempo)}</span></div>
        <h5>You get</h5><div class="fb-items">${r.da.map((it) => item(it))}</div>
        <h5>Materials</h5><div class="fb-items">${r.pide.map((it) => item(it, cuantos(it.id) < it.cant))}</div>
        <div class="sm-pie"><div class="mm-cant"><button class="secundario" onClick=${() => { u.n = Math.max(1, (u.n || 1) - 1); avisar(); }}>−</button>
            <input value=${u.n} onInput=${(ev) => { u.n = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); avisar(); }} onKeyDown=${(ev) => ev.stopPropagation()} />
            <button class="secundario" onClick=${() => { u.n = Math.min(max, (u.n || 0) + 1); avisar(); }}>+</button>
            <button class="secundario chico tm-max" onClick=${() => { u.n = max; avisar(); }}>Max ${max}</button></div>
          <span class="espacio"></span>
          <button class="principal" disabled=${nivel < r.nivel || !max || !u.n} onClick=${agregar}>Add to queue</button></div>`
        : html`<div class="mm-nada">Choose a recipe.</div>`}
        <h5>Queue</h5>
        <div class="fb-cola">${u.cola.map((c, i) => {
          const x = E.recetas.find((y) => y.id === c.id);
          return html`<div class=${'sm-fila' + (u.colaSel === c.id ? ' sel' : '')} onClick=${() => { u.colaSel = c.id; avisar(); }}>
            <b>${x ? x.nombre : c.id}</b><span class="tenue">× ${c.n}</span><span class="espacio"></span>
            ${i === 0 && u.haciendo ? html`<div class="fb-barra"><i style=${`width:${prog * 100}%`}></i></div>` : ''}
            ${!u.corriendo ? html`<button class="secundario chico peligro" onClick=${(ev) => { ev.stopPropagation(); u.cola = u.cola.filter((y) => y.id !== c.id); avisar(); }}>✕</button>` : ''}</div>`;
        })}${!u.cola.length ? html`<div class="tenue chico-txt">Nothing queued.</div>` : ''}</div>
        <div class="sm-pie"><span class="tenue">${u.cola.length ? `Time left ${fmtSeg(Math.max(0, total - prog * (u.haciendo ? u.haciendo.ms / 1000 : 0)))}` : ''}</span><span class="espacio"></span>
          ${u.corriendo ? html`<button class="secundario" onClick=${() => { mandar({ t: 'fabricar', accion: 'parar' }); u.corriendo = false; avisar(); }}>Stop</button>`
            : html`<button class="principal" disabled=${!u.cola.length} onClick=${() => { u.corriendo = true; u.totalIni = total; mandar({ t: 'fabricar', accion: 'empezar', id: u.cola[0].id }); avisar(); }}>Start</button>`}</div>
      </div>
    </div>
  </${Ventana}>`;
}

export function FabricarWnd() {
  if (!(E.ventanas.fabricar && E.ventanas.fabricar.abierta)) return null;
  if (esModerno()) return html`<${FabricarM} />`;
  if (!UI.listo) return null;
  const u = st();
  const r = E.recetas.find((x) => x.id === u.sel);
  const nivel = E.barras.nivel || 1;
  const max = maximo(r);
  const cerrar = () => { E.ventanas.fabricar.abierta = false; avisar(); };
  const total = u.cola.reduce((s, c) => { const x = E.recetas.find((y) => y.id === c.id); return s + (x ? x.tiempo * c.n : 0); }, 0);
  const prog = u.haciendo ? Math.min(1, (performance.now() - u.haciendo.t0) / u.haciendo.ms) : 0;
  const b = {
    2801: {}, 2834: { texto: r ? ((E.recetasTextos || {})[382] || 'Chance: %2d%').replace('%2d', r.prob) : '' },
    2819: { valorEdit: String(u.n), onInput: (ev) => { u.n = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); }, apagado: !r },
    2820: { oculto: true },
    2843: { clic: () => { u.n = max; avisar(); } },
    2822: { apagado: !r || nivel < r.nivel || !max || !u.n, clic: () => {
      if (u.cola.some((c) => c.id === r.id)) return aviso('This item is already in the production list.', 'malo');
      u.cola.push({ id: r.id, n: Math.min(u.n, max) }); u.n = 1; avisar();
    } },
    2809: { apagado: u.colaSel == null || u.corriendo, clic: () => { u.cola = u.cola.filter((c) => c.id !== u.colaSel); u.colaSel = null; avisar(); } },
    2831: { html: html`<div class="amigos-arbol" style="width:240px;height:210px">${u.cola.map((c) => {
      const x = E.recetas.find((y) => y.id === c.id);
      return html`<div class=${'lista-fila' + (u.colaSel === c.id ? ' sel' : '')} onClick=${() => { u.colaSel = c.id; avisar(); }}>${x ? x.nombre : c.id} x ${c.n}</div>`;
    })}</div>` },
    2835: { texto: u.cola.length ? fmtSeg(Math.max(0, total - prog * (u.haciendo ? u.haciendo.ms / 1000 : 0))) : '' },
    57010: { valor: prog * 100, max: 100 },
    57011: { valor: u.cola.length ? (1 - total / Math.max(1, u.totalIni || total)) * 100 : 0, max: 100 },
    2807: { apagado: !u.cola.length || u.corriendo, clic: () => { u.corriendo = true; u.totalIni = total; mandar({ t: 'fabricar', accion: 'empezar', id: u.cola[0].id }); avisar(); } },
    2808: { apagado: !u.corriendo, clic: () => { u.dlg = true; avisar(); } },
  };
  for (let i = 0; i < 5; i++) {
    b[57001 + i] = { html: r && r.da[i] ? html`<${Icono} it=${r.da[i]} />` : '' };
    b[2824 + i] = { html: r && r.pide[i] ? html`<${Icono} it=${r.pide[i]} rojo=${cuantos(r.pide[i].id) < r.pide[i].cant} />` : '' };
  }
  const v = E.ventanas.fabricar;
  const x = v.x ?? 200, y = v.y ?? 60;
  return html`<div>
    <${Wnd} id=${57000} clave="fabricar57000" x=${x} y=${y} arrastrable=${true} cerrar=${cerrar} b=${{ 2814: { html: html`<${Arbol} />` }, 2815: { oculto: true } }} />
    <${Wnd} id=${2800} clave="fabricar2800" x=${x + 290} y=${y} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${u.dlg ? html`<${Wnd} id=${2836} clave="fabricar_parar" x=${x + 360} y=${y + 200} z=${60} b=${{
      2838: { clic: () => { mandar({ t: 'fabricar', accion: 'parar' }); u.corriendo = false; u.dlg = false; avisar(); } },
      2839: { clic: () => { u.dlg = false; avisar(); } } }} />` : ''}
  </div>`;
}
