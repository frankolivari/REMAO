// Los nucleos estelares (starcard.lua): la ventana 70010 "Star core system" (Alt+Y, boton 70001 del menu de la derecha).
// Pestanas 70002 Astrolabe (70012 astrolabio 70021..70028 con candados 70036.., 70013 almacen 70101..70110, 70014 mejora
// 70071), 70003 Divination (70016: romanos 70501..70505, AG Draw 70509, auto 70520, convertir 70510, resultados
// 70601..70620; 70013; 70017 bingo 70201..70209), 70004 Exchange (70230: 70232 / 70233, filas 70401+5k, Get 70301..) y
// 70006 Illustrate (70018). El estado lo manda el servidor (S->C 395); arrastrar entre casillas = C->S 0x14D, los botones
// = 0x16 [109][b], el canje = 0x14E y la confirmacion 70066. Iconos: 100300 + carta (bingo cerrado 100200 + carta),
// marco 100025 (Good) / 100026 (Rare). Ver game/server/estrellas.py.
import { h } from 'preact';
import { useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoUI } from './graphics.js';
import { tip, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const FRAG = 99901;
const rango = (x) => Math.floor(x / 10000), carta = (x) => Math.floor(x / 100) % 100, nivel = (x) => x % 100;
const llenar = (t, ...a) => { let s = String(t || ''); for (const x of a) s = s.replace(/%(\d*)[sd]/, String(x)); return s.replace(/\\n/g, '\n'); };

E.est = null;
E.estCat = null;
al('estrellas', (m) => {
  E.est = m;
  if (m.aviso && !E.estWnd) E.estAviso = true;           // 70005: una casilla nueva del astrolabio
  if (m.canje && m.canje_texto && E.estWnd) E.estWnd.conf = m.canje_texto;
  if (!m.canje && E.estWnd) E.estWnd.conf = null;
});
al('estrellas_cat', (m) => { E.estCat = m; });

export function abrirEstrellas() {
  if (E.estWnd) { E.estWnd = null; avisar(); return; }
  E.estWnd = { pag: 1, grupo: 1, sub: 1, conf: null };
  E.estAviso = false;
  mandar({ t: 'estrellas', cat: E.estCat ? 0 : 1 });
  avisar();
}
const cmd = (b) => mandar({ t: 'estrellas', b });
const T = (i) => (E.estCat && E.estCat.textos && E.estCat.textos[i]) || '';

function tipCarta(x) {
  const c = E.estCat && E.estCat.cartas[x];
  if (!c) return '';
  if (x === FRAG) return `${c.nombre}\n${llenar(T(3953))}`;
  return [c.nombre, llenar(T(3937), c.nivel).trim(), llenar(T(3939)).trim(), ...c.props.map(([n, v]) => `${n} +${v}`),
    llenar(T(3954), c.turn)].join('\n');
}

// una casilla con su nucleo: icono, marco por rango y el nivel; arrastrable (tipo 1 temp, 2 almacen, 3 astrolabio, 4 mejora)
const MOV = { '1>2': 1, '2>1': 2, '2>3': 3, '2>4': 4, '3>4': 5, '3>2': 6, '4>3': 7, '4>2': 8, '1>1': 9, '2>2': 10, '3>3': 11 };
function casilla(tipo, i, x, extra = {}) {
  const soltar = (ev) => {
    ev.preventDefault();
    const d = ev.dataTransfer.getData('text/x-estrella');
    if (!d) return;
    const [t0, i0] = d.split(':').map(Number);
    const ac = MOV[`${t0}>${tipo}`];
    if (ac && !(t0 === tipo && i0 === i)) mandar({ t: 'estrellas', mover: [ac, i0, i] });
  };
  const marco = rango(x) === 3 ? 100025 : rango(x) === 5 ? 100026 : 0;
  return {
    icono: 0, texto: extra.texto ?? '', tip: null,
    html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar}
        onContextMenu=${(ev) => { ev.preventDefault(); if (x && extra.derecho) extra.derecho(); }}>
      ${x ? html`<img src=${iconoUI(100300 + carta(x))} draggable="true" style="position:absolute;left:0;top:0;cursor:grab"
          onDragStart=${(ev) => ev.dataTransfer.setData('text/x-estrella', `${tipo}:${i}`)}
          onMouseMove=${(ev) => tip(ev, tipCarta(x))} onMouseLeave=${() => tip(null)} />
        ${marco ? html`<img src=${iconoUI(marco)} draggable="false" style="position:absolute;left:0;top:0;pointer-events:none" />` : ''}
        ${x !== FRAG ? html`<span class="estrella-nivel">${nivel(x)}</span>` : ''}` : ''}</div>`,
  };
}

function suficiente(rec, e) {
  const usados = new Set();
  for (const [m, n] of rec.materiales) {
    if (m === FRAG) { if (e.frag < n) return false; continue; }
    let k = 0;
    e.alm.forEach((x, i) => { if (k < n && x && !usados.has(i) && Math.floor(x / 100) === Math.floor(m / 100) && nivel(x) >= nivel(m)) { usados.add(i); k++; } });
    if (k < n) return false;
  }
  return true;
}

export function EstrellasWnd() {
  const w = E.estWnd, e = E.est;
  if (w && e && esModerno()) return html`<${EstrellasM} />`;
  if (!UI.listo || !w || !e) return null;
  const cat = E.estCat;
  const cerrar = () => { if (w.conf) cmd(21); E.estWnd = null; tip(null); avisar(); };
  const pag = (n) => () => { w.pag = n; avisar(); };
  const P = w.pag;
  const ver = (id, si) => ({ oculto: !si, mostrar: si });
  const b = {
    70002: { check: P === 1, clic: pag(1) }, 70003: { check: P === 2, clic: pag(2) }, 70004: { check: P === 3, clic: pag(3) },
    70006: { check: P === 4, clic: pag(4) },
    70012: ver(70012, P === 1), 70013: ver(70013, P === 1 || P === 2), 70014: ver(70014, P === 1), 70016: ver(70016, P === 2),
    70017: ver(70017, P === 2), 70230: ver(70230, P === 3), 70018: ver(70018, P === 4),
    70052: { texto: String(e.frag) },
    70050: { texto: String(e.poder) }, 70051: { texto: String(e.poder) },
  };
  // astrolabio y candados
  for (let i = 0; i < 8; i++) {
    const abierta = i < e.abiertas;
    b[70021 + i] = abierta ? { ...casilla(3, i + 1, e.astro[i], { derecho: () => mandar({ t: 'estrellas', mover: [6, i + 1, -1] }) }), mostrar: true,
      texto: undefined } : { oculto: true };
    b[70036 + i] = abierta ? { oculto: true } : { mostrar: true };
    b[70921 + i] = { oculto: true };
  }
  for (let i = 0; i < 10; i++) {
    b[70101 + i] = { ...casilla(2, i + 1, e.alm[i]), mostrar: true };
    b[70801 + i] = { oculto: true };
  }
  for (let i = 0; i < 20; i++) {
    b[70601 + i] = { ...casilla(1, i + 1, e.temp[i], { derecho: () => mandar({ t: 'estrellas', mover: [1, i + 1, -1] }) }), mostrar: true };
    b[70901 + i] = { oculto: true };
  }
  // mejora
  const m = e.mejora, cm = cat && m ? cat.cartas[m] : null;
  b[70071] = { ...casilla(4, 1, m, { derecho: () => mandar({ t: 'estrellas', mover: [8, 1, -1] }) }), mostrar: true };
  b[70971] = { oculto: true };
  b[70075] = { texto: cm ? cm.nombre : '' };
  b[70073] = { texto: cm ? [llenar(T(3937), cm.nivel).trim(), llenar(T(3939)).trim(), ...cm.props.map(([n, v]) => `${n} +${v}`),
    cm.nivel >= 10 ? 'MAX' : llenar(T(3940), cm.sube).trim()].join('\n') : '' };
  b[70072] = { clic: () => cmd(12), apagado: !m || !cm || cm.nivel >= 10 };
  // adivinacion
  for (let k = 1; k <= 5; k++) {
    const activo = !e.auto && (k === e.nivel || e.extras[k - 1] > 0);
    const lot = cat && cat.loterias[k];
    b[70500 + k] = { apagado: !activo, clic: activo ? () => cmd(k) : null,
      tip: lot ? `${lot.costo.toLocaleString()} ${lot.moneda === 9 ? 'AG' : 'silver'}` : null };
    if (k <= 4) b[70530 + k] = { icono: k === e.nivel ? 100023 : 100022 };
  }
  b[70514] = { texto: String(e.extras[3] || 0) };
  b[70515] = { texto: String(e.extras[4] || 0) };
  b[70509] = { apagado: !!e.auto, clic: () => cmd(101) };
  b[70520] = { clic: () => cmd(13) };
  b[70510] = { clic: () => cmd(15) };
  b[70055] = { texto: (e.ag || 0).toLocaleString() };
  b[70057] = { texto: (e.oro || 0).toLocaleString() };
  // bingo
  const bg = e.bingo;
  for (let i = 0; i < 9; i++) {
    const v = bg.cartas[i];
    b[70201 + i] = { icono: (bg.abiertas[i] ? 100300 : 100200) + v, tip: cat && cat.cartas[10001 + v * 100] ? cat.cartas[10001 + v * 100].nombre.replace(/^\S+ /, '') : null };
  }
  b[70213] = { html: html`<div style="white-space:pre-line">${(cat ? cat.bingo : []).map(([n, t, c]) => {
    const s = `${n}+${(cat.premios && cat.premios[t]) || t}*${c}`;
    return html`<div style=${bg.lineas >= n ? 'color:#888' : ''}>${bg.cobradas.includes(n) ? `-${s}` : s}</div>`;
  })}</div>` };
  b[70210] = { clic: () => cmd(18) };
  b[70211] = { clic: () => cmd(17) };
  b[70212] = { clic: () => cmd(16) };
  // canje
  const lista = (cat && cat.canje[w.grupo]) || [];
  const paginas = Math.max(1, Math.ceil(lista.length / 10));
  w.sub = Math.min(w.sub, paginas);
  b[70232] = { check: w.grupo === 1, clic: () => { w.grupo = 1; w.sub = 1; avisar(); } };
  b[70233] = { check: w.grupo === 2, clic: () => { w.grupo = 2; w.sub = 1; avisar(); } };
  for (let r = 0; r < 10; r++) {
    const rec = lista[(w.sub - 1) * 10 + r];
    const iconos = rec ? [[rec.producto, 1], ...rec.materiales] : [];
    for (let k = 0; k < 5; k++) {
      const [x, n] = iconos[k] || [0, 0];
      b[70401 + r * 5 + k] = x ? { mostrar: true, icono: 0, texto: k ? `x${n}` : '',
        html: html`<div style="position:absolute;inset:0"><img src=${iconoUI(100300 + carta(x))} draggable="false" style="position:absolute;left:0;top:0"
          onMouseMove=${(ev) => tip(ev, tipCarta(x) + (x !== FRAG ? `\n${llenar(T(3955), nivel(x))}` : ''))} onMouseLeave=${() => tip(null)} />
          ${rango(x) === 3 || rango(x) === 5 ? html`<img src=${iconoUI(rango(x) === 3 ? 100025 : 100026)} style="position:absolute;left:0;top:0;pointer-events:none" />` : ''}</div>` }
        : { oculto: true };
    }
    const ok = rec && suficiente(rec, e);
    b[70301 + r] = rec ? { mostrar: true, clic: () => { if (!w.conf) mandar({ t: 'estrellas', canje: [w.grupo, (w.sub - 1) * 10 + r + 1] }); } } : { oculto: true };
    b[70321 + r] = rec && !ok ? { mostrar: true } : { oculto: true };
  }
  b[70074] = { texto: `${w.sub} / ${paginas}` };
  const ir = (s) => () => { w.sub = Math.max(1, Math.min(paginas, s)); avisar(); };
  b[70234] = { clic: ir(1) }; b[70235] = { clic: ir(w.sub - 1) }; b[70236] = { clic: ir(w.sub + 1) }; b[70237] = { clic: ir(paginas) };
  const v = E.ventanas.estrellas || {};
  return html`<${Wnd} id=${70010} clave="estrellas" x=${100} y=${100} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.conf ? html`<${Wnd} id=${70066} clave="estrellas_conf" x=${(v.x ?? 100) + 282} y=${(v.y ?? 100) + 152} z=${(v.z ?? 10) + 3} b=${{
      70067: { texto: w.conf },
      70068: { clic: () => { cmd(20); w.conf = null; avisar(); } },
      70069: { clic: () => { cmd(21); w.conf = null; avisar(); } } }} />` : ''}`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Tres pestañas: Astrolabe (las 8 casillas en anillo alrededor del poder estelar, el almacen y la mesa de mejora),
// Divination (los cinco romanos con su precio, la tirada dorada, auto y convertir; la zona temporal, el almacen y el
// bingo) y Exchange (las recetas con sus materiales; las que no alcanzan, apagadas). Se arrastra entre casillas igual
// que en la clasica (los mismos movimientos 0x14D) y el clic derecho devuelve el nucleo.
const ROMANO = ['I', 'II', 'III', 'IV', 'V'];
function Nucleo({ tipo, i, x, derecho, bloqueada, chico }) {
  const [sobre, setSobre] = useState(false);
  const soltar = (ev) => {
    ev.preventDefault(); setSobre(false);
    const d = ev.dataTransfer.getData('text/x-estrella');
    if (!d) return;
    const [t0, i0] = d.split(':').map(Number);
    const ac = MOV[`${t0}>${tipo}`];
    if (ac && !(t0 === tipo && i0 === i)) mandar({ t: 'estrellas', mover: [ac, i0, i] });
  };
  if (bloqueada) return html`<div class=${'sc-casilla bloqueada' + (chico ? ' chico' : '')} title="The level is not high enough and cannot be opened.">🔒</div>`;
  const r = x ? rango(x) : 0;
  return html`<div class=${'sc-casilla' + (chico ? ' chico' : '') + (sobre ? ' sobre' : '') + (r >= 5 ? ' rara' : r >= 3 ? ' buena' : '')}
      onDragOver=${(ev) => { ev.preventDefault(); setSobre(true); }} onDragLeave=${() => setSobre(false)} onDrop=${soltar}
      onContextMenu=${(ev) => { ev.preventDefault(); if (x && derecho) derecho(); }}>
    ${x ? html`<img src=${iconoUI(100300 + carta(x))} draggable="true" onDragStart=${(ev) => { tip(null); ev.dataTransfer.setData('text/x-estrella', `${tipo}:${i}`); }}
        onMouseMove=${(ev) => tip(ev, html`<div style="white-space:pre-line">${tipCarta(x)}${derecho ? html`<div class="tenue">Right click: back to storage</div>` : ''}</div>`)}
        onMouseLeave=${() => tip(null)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      ${x !== FRAG ? html`<span class="sc-nv">${nivel(x)}</span>` : ''}` : ''}</div>`;
}
const Almacen = ({ e }) => html`<section><h5>Storage</h5><div class="sc-grilla g5">${Array.from({ length: 10 }, (_, i) =>
  html`<${Nucleo} tipo=${2} i=${i + 1} x=${e.alm[i]} />`)}</div></section>`;

function Astrolabio({ e }) {
  const cat = E.estCat, m = e.mejora, cm = cat && m ? cat.cartas[m] : null;
  return html`<div class="sc-astro">
    <div class="sc-anillo">${Array.from({ length: 8 }, (_, i) => {
      const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
      return html`<div class="sc-pos" style=${`left:${50 + 40 * Math.cos(a)}%;top:${50 + 40 * Math.sin(a)}%`}>
        <${Nucleo} tipo=${3} i=${i + 1} x=${e.astro[i]} bloqueada=${i >= e.abiertas}
          derecho=${() => mandar({ t: 'estrellas', mover: [6, i + 1, -1] })} /></div>`; })}
      <div class="sc-centro"><span class="tenue">Star power</span><b>${(e.poder || 0).toLocaleString('en-US')}</b>
        <span class="tenue chico-txt">${e.abiertas} / 8 open</span></div></div>
    <div class="sc-lado"><${Almacen} e=${e} />
      <section><h5>Upgrade</h5><div class="sc-mejora"><${Nucleo} tipo=${4} i=${1} x=${m} derecho=${() => mandar({ t: 'estrellas', mover: [8, 1, -1] })} />
        <div class="sc-mejora-txt">${cm ? html`<b>${cm.nombre}</b><span>Lv ${cm.nivel}${cm.nivel >= 10 ? ' (max)' : ''}</span>
            ${cm.props.map(([n, v]) => html`<span class="verde">${n} +${v}</span>`)}
            ${cm.nivel < 10 ? html`<span class="tenue">${llenar(T(3940), cm.sube).trim()}</span>` : ''}`
          : html`<span class="tenue">Drag a core here to level it up with star power.</span>`}</div></div>
        <button class="principal" disabled=${!m || !cm || cm.nivel >= 10} onClick=${() => cmd(12)}>Upgrade</button></section>
      <p class="tenue chico-txt">Cores on the astrolabe add their stats to yours. More slots open as you level up.</p>
    </div></div>`;
}

function Adivinar({ e }) {
  const cat = E.estCat, bg = e.bingo;
  return html`<div class="sc-adiv">
    <div class="sc-romanos">${ROMANO.map((r, j) => {
      const k = j + 1, activo = !e.auto && (k === e.nivel || e.extras[k - 1] > 0), lot = cat && cat.loterias[k];
      return html`<button class=${'sc-romano' + (k === e.nivel ? ' actual' : '')} disabled=${!activo} onClick=${() => cmd(k)}>
        <b>${r}</b><span>${lot ? `${lot.costo.toLocaleString('en-US')} ${lot.moneda === 9 ? 'AG' : ''}` : ''}</span>
        ${e.extras[k - 1] > 0 ? html`<em>+${e.extras[k - 1]}</em>` : ''}</button>`; })}
      <button class="sc-romano dorada" disabled=${!!e.auto} onClick=${() => cmd(101)} title="A golden draw: a chance to jump to V"><b>★</b><span>25 AG</span></button></div>
    <div class="fila sc-acciones"><span class="tenue chico-txt">Each draw may raise the numeral; a miss sends it back to I.</span><span class="espacio"></span>
      <button class=${e.auto ? 'activo' : 'secundario'} onClick=${() => cmd(13)}>${e.auto ? 'Stop auto' : 'Auto'}</button>
      <button class="secundario" onClick=${() => cmd(15)} title="Turn every core in the results into star power">Convert all</button></div>
    <div class="sc-dos">
      <section><h5>Results</h5><div class="sc-grilla g10">${Array.from({ length: 20 }, (_, i) =>
        html`<${Nucleo} chico=${true} tipo=${1} i=${i + 1} x=${e.temp[i]} derecho=${() => mandar({ t: 'estrellas', mover: [1, i + 1, -1] })} />`)}</div>
        <${Almacen} e=${e} /></section>
      <section class="sc-bingo"><h5>Bingo</h5>
        <div class="sc-tablero">${Array.from({ length: 9 }, (_, i) => { const v = bg.cartas[i];
          return html`<div class=${'sc-carta' + (bg.abiertas[i] ? ' abierta' : '')} title=${cat && cat.cartas[10001 + v * 100] ? cat.cartas[10001 + v * 100].nombre.replace(/^\S+ /, '') : ''}>
            <img src=${iconoUI((bg.abiertas[i] ? 100300 : 100200) + v)} /></div>`; })}</div>
        <div class="sc-lineas">${(cat ? cat.bingo : []).map(([n, t, c]) => html`<div class=${bg.cobradas.includes(n) ? 'cobrada' : bg.lineas >= n ? 'lista' : ''}>
          <b>${n}</b> line${n > 1 ? 's' : ''}: ${(cat.premios && cat.premios[t]) || t} ×${c}</div>`)}</div>
        <div class="fila"><button class="principal chico" onClick=${() => cmd(16)}>Receive</button>
          <button class="secundario chico" onClick=${() => cmd(17)} title="Open a random card for 3 AG">Open one (3 AG)</button>
          <button class="secundario chico" onClick=${() => cmd(18)}>New board</button></div></section>
    </div></div>`;
}

function Canje({ e, w }) {
  const cat = E.estCat;
  const grupos = [1, 2].filter((g) => cat && cat.canje[g] && cat.canje[g].length);
  const lista = (cat && cat.canje[w.grupo]) || [];
  const nombreGrupo = (g) => { const p = cat.canje[g][0]; const c = p && cat.cartas[p.producto]; return c ? `${c.nombre.split(' ')[0]} cores` : `Set ${g}`; };
  const icono = (x, n, prod) => html`<div class="sc-mini" onMouseMove=${(ev) => tip(ev, html`<div style="white-space:pre-line">${tipCarta(x)}</div>`)} onMouseLeave=${() => tip(null)}>
    <img src=${iconoUI(100300 + carta(x))} />${n > 1 ? html`<span>×${n}</span>` : ''}${x !== FRAG && !prod ? html`<em>${nivel(x)}+</em>` : ''}</div>`;
  return html`<div class="sc-canje">
    <div class="seg">${grupos.map((g) => html`<button class=${w.grupo === g ? 'activo' : 'secundario'} onClick=${() => { w.grupo = g; avisar(); }}>${nombreGrupo(g)}</button>`)}</div>
    <div class="sc-recetas">${lista.map((rec, r) => { const ok = suficiente(rec, e);
      return html`<div class=${'sc-receta' + (ok ? '' : ' falta')}>${icono(rec.producto, 1, true)}
        <span class="sc-prod">${(cat.cartas[rec.producto] || {}).nombre || ''}</span><span class="rf-flecha">⇐</span>
        <div class="sc-mats">${rec.materiales.map(([x, n]) => icono(x, n))}</div><span class="espacio"></span>
        <button class=${ok ? 'principal chico' : 'secundario chico'} disabled=${!ok || !!w.conf} onClick=${() => mandar({ t: 'estrellas', canje: [w.grupo, r + 1] })}>Get</button></div>`; })}</div>
  </div>`;
}

function EstrellasM() {
  const w = E.estWnd, e = E.est;
  const cerrar = () => { if (w.conf) cmd(21); E.estWnd = null; tip(null); avisar(); };
  const P = w.pag === 4 ? 1 : w.pag;
  const ir = (n) => () => { w.pag = n; avisar(); };
  return html`<${Ventana} id="estrellas_m" clase="stars" titulo="Star Cores" ancho=${700} x0=${Math.max(10, innerWidth / 2 - 350)} y0=${90} cerrar=${cerrar}>
    <div class="sc">
      <div class="sc-cab"><div class="m-pestanas">${[[1, 'Astrolabe'], [2, 'Divination'], [3, 'Exchange']].map(([n, t]) => html`<button class=${P === n ? 'activa' : ''} onClick=${ir(n)}>${t}</button>`)}</div>
        <div class="sc-saldos"><span title="Star power"><i class="sc-i poder"></i>${(e.poder || 0).toLocaleString('en-US')}</span>
          <span title="Star fragments"><i class="sc-i frag"></i>${e.frag}</span>
          <span class="tm-oro chico"><i></i>${(e.oro || 0).toLocaleString('en-US')}</span><span class="ox-ag"><i></i>${(e.ag || 0).toLocaleString('en-US')}</span></div></div>
      ${P === 1 ? html`<${Astrolabio} e=${e} />` : P === 2 ? html`<${Adivinar} e=${e} />` : html`<${Canje} e=${e} w=${w} />`}
      ${w.conf ? html`<div class="dc-conf"><span style="white-space:pre-line">${w.conf}</span>
        <button class="secundario chico" onClick=${() => { cmd(21); w.conf = null; avisar(); }}>No</button>
        <button class="principal chico" onClick=${() => { cmd(20); w.conf = null; avisar(); }}>Exchange</button></div>` : ''}
    </div>
  </${Ventana}>`;
}
