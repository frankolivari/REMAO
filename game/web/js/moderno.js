// La interfaz moderna (estilo RE:AO): HUD de HTML con paneles del color del tema, la mochila nueva, el menu del
// objeto (clic derecho), confirmar, opciones (interfaz Modern / Classic, tema). Lo de MAO que se conserva: los iconos
// de los objetos, de las habilidades y de los menus (116), los sprites, la cara animada y que hace cada cosa.
// Con Classic (E.ajustes.estilo = 'clasico') no se usa nada de esto: quedan las ventanas del cliente (hud.js).
import { h } from 'preact';
import { useEffect, useRef, useState, useLayoutEffect } from 'preact/hooks';
import htm from 'htm';
import { MUNDO, E, avisar, abrir, aviso, guardarAjustes, alFrente } from './state.js';
import { mandar, al } from './network.js';
import { iconoItem, iconoUI } from './graphics.js';
import { irA } from './scene.js';
import { UI, def, textoTip } from './wnd.js';
import { infoGrupo, lanzar, tipHab, iconoHab } from './skills.js';
import { Texto, tip, tipItem, usarItem, Ventana, tinteDur } from './ui.js';
import { Cara, accionesMenu, pocionSlot, enBolsa } from './hud.js';
import { invitarComercio, ponerEnComercio } from './comercio.js';
import { ponerEnDescomp } from './descomp.js';
import { registrarChat, conEnlaces, enlazarItem, ConEnlaces } from './enlaces.js';
import { ponerEnPuesto } from './puesto.js';
import { ponerEnMascotasAv } from './mascotas2.js';
import { abrirRunas } from './runas.js';
import { abrirPase } from './pase.js';
import { plataBanco, guardarEnBanco } from './banco.js';
import { abrirPuesto } from './puesto.js';
import { clicRefuerzo, empezarRefuerzo, empezarCursor, cancelarRefuerzo } from './refuerzo.js';
import { abrirMall } from './mall.js';
import { PrimerosPasos } from './guia.js';
import { ACCIONES, GRUPOS_TECLAS, PRESETS, preset, tecla, tecla as tecla_, ponerTecla, ponerPreset, comboDe, nombreTecla, choques } from './teclas.js';

const html = htm.bind(h);

// ------------------------------------------------------------------ estilo y tema
export const TEMAS = [
  ['oceano', 'Ocean', '12,58,70', '24,92,106', '#86d6e0', '#f7a531'],
  ['medianoche', 'Midnight', '18,30,66', '34,52,104', '#8caaff', '#ffb84d'],
  ['bosque', 'Forest', '20,62,38', '36,96,58', '#96e0a0', '#f2c14e'],
  ['realeza', 'Royal', '48,26,72', '76,44,110', '#c8a0ff', '#ffc35c'],
  ['rosa', 'Rose', '74,24,52', '112,40,80', '#ffaad2', '#ffd166'],
  ['brasa', 'Ember', '72,24,16', '108,40,24', '#ffaa78', '#ffd23f'],
  ['arena', 'Sand', '70,52,30', '104,80,48', '#ecce8c', '#ff9f43'],
  ['pizarra', 'Slate', '40,44,50', '62,68,76', '#bec8d4', '#4fc3f7'],
];
export const esModerno = () => (E.ajustes.estilo || 'moderno') === 'moderno';
let aplicado = '';
export function aplicarTema() {
  const r = document.documentElement;
  const k = `${esModerno()}|${E.ajustes.tema || 'oceano'}|${!!E.ajustes.vidrio}`;
  if (k === aplicado) return;
  aplicado = k;
  r.classList.toggle('moderno', esModerno());
  r.classList.toggle('vidrio', esModerno() && !!E.ajustes.vidrio);
  if (esModerno() && E.ajustes.tema && E.ajustes.tema !== 'oceano') r.dataset.tema = E.ajustes.tema;
  else delete r.dataset.tema;
}
aplicarTema();

// ------------------------------------------------------------------ donde va cada cosa (de arranque)
// chat abajo a la izquierda, la barra de atajos abajo al centro (sin pisar el chat), las pociones y los emotes
// arriba de la barra, el dock en columna a la derecha (como la columna 116 del original), el mapa y las misiones
// arriba a la derecha.
export function disposicion() {
  const W = innerWidth, H = innerHeight;
  const chatW = 400, atW = ANCHO_ACCION, atH = 80;
  const dockX = W - 64;
  const atX = Math.max(chatW + 22, Math.min(Math.round(W / 2 - atW / 2), dockX - 12 - atW));
  const atY = H - atH - 12;
  const dockH = 5 * 50 + 16;
  return { chatW, atX, atY, atW, emoX: atX + 172, emoY: atY - 44, dockX, dockY: Math.max(340, H - dockH - 14) };
}

// ------------------------------------------------------------------ paneles que se mueven
// usarMovil('mapa', () => [x, y]): la posicion guardada (E.ventanas['m_mapa'], guardarAjustes) o la de arranque,
// siempre adentro de la pantalla. arrastrar(ev) va en el mousedown de lo que lo mueve; con 4 px de margen un clic
// sigue siendo clic. Doble clic en la cabecera: vuelve a su lugar.
function usarMovil(clave, inicial, tam = [200, 60]) {
  const k = 'm_' + clave;
  const st = E.ventanas[k] || (E.ventanas[k] = {});
  const [x0, y0] = inicial();
  let x = st.x ?? x0, y = st.y ?? y0;
  x = Math.max(0, Math.min(innerWidth - Math.min(tam[0], 80), x));
  y = Math.max(0, Math.min(innerHeight - Math.min(tam[1], 30), y));
  const arrastrar = (ev) => {
    if (ev.button !== 0 || (ev.target.closest && ev.target.closest('button, input, canvas, [draggable="true"], .m-atajo, .m-pocion, .icono'))) return;
    const sx = ev.clientX, sy = ev.clientY, dx = sx - x, dy = sy - y;
    let movio = false;
    const mover = (e) => {
      if (!movio && Math.abs(e.clientX - sx) + Math.abs(e.clientY - sy) < 4) return;
      movio = true;
      st.x = Math.max(0, Math.min(innerWidth - 40, e.clientX - dx));
      st.y = Math.max(0, Math.min(innerHeight - 20, e.clientY - dy));
      avisar();
    };
    const soltar = () => {
      removeEventListener('mousemove', mover); removeEventListener('mouseup', soltar);
      if (movio) guardarAjustes();
    };
    addEventListener('mousemove', mover); addEventListener('mouseup', soltar);
  };
  const reponer = () => { st.x = undefined; st.y = undefined; guardarAjustes(); avisar(); };
  return { x, y, arrastrar, reponer, estilo: `left:${Math.round(x)}px;top:${Math.round(y)}px` };
}

// una barra con el "fantasma" que baja despacio (el daño recibido se ve un momento)
function BarraM({ v, max, clase, izq, der, chica }) {
  const p = Math.max(0, Math.min(100, (100 * (v || 0)) / Math.max(1, max || 1)));
  return html`<div class=${'m-barra ' + clase + (chica ? ' chica' : '')}>
    <i class="fantasma" style=${`width:${p}%`}></i><i style=${`width:${p}%`}></i>
    <span><b>${izq}</b><b>${der}</b></span></div>`;
}
const num = (n) => Math.round(n || 0).toLocaleString('en-US');

// ------------------------------------------------------------------ la ficha
function FichaM() {
  const b = E.barras, f = E.ficha || {};
  const yo = E.ents.get(E.yo);
  const m = usarMovil('ficha', () => [10, 10], [310, 90]);
  const n = b.lamparas || 0, k = b.sp_lampara || 1, sp = b.sp || 0;
  return html`<div class="m-panel m-ficha m-movil" style=${m.estilo} onMouseDown=${m.arrastrar} onDblClick=${m.reponer}>
    <div class="m-retrato" title="Character [C]" onClick=${() => abrir('ficha', 'alternar')}>
      <${Cara} capas=${yo && yo.capas} w=${64} hh=${64} pies=${120} escala=${1.3} /></div>
    <span class="m-nivel" style="left:48px;top:50px">${b.nivel || 1}</span>
    <div class="m-datos">
      <div class="m-nombre">${f.nombre || ''}<small>${f.clase_nombre || ''}</small></div>
      <${BarraM} v=${b.hp} max=${b.hp_max} clase="hp" izq="HP" der=${`${num(b.hp)} / ${num(b.hp_max)}`} />
      <${BarraM} v=${b.mp} max=${b.mp_max} clase="mp" izq="MP" der=${`${num(b.mp)} / ${num(b.mp_max)}`} />
      ${n ? html`<div class="m-lamparas" title=${`SP ${sp} / ${n * k}`}>${Array.from({ length: n }, (_, i) => {
        const p = Math.max(0, Math.min(1, (sp - i * k) / k));
        return html`<span class=${'m-lampara' + (p >= 1 ? ' llena' : '')}><i style=${`height:${Math.round(p * 100)}%`}></i></span>`;
      })}</div>` : ''}
      ${b.bp_max ? html`<${BarraM} v=${b.bp || 0} max=${b.bp_max} clase="bp" chica izq="BP" der=${`${b.bp || 0} / ${b.bp_max}`} />` : ''}
    </div>
  </div>`;
}
function ObjetivoM() {
  const e = E.objetivo && E.ents.get(E.objetivo);
  if (!e || e.id === E.yo) return null;
  const tipo = e.tipo === 'monstruo' ? 'tipo-monstruo' : e.tipo === 'npc' ? 'tipo-npc' : 'tipo-jugador';
  return html`<div class="m-panel m-objetivo">
    <b class=${tipo}>${e.nombre}</b>${e.nivel ? html` <span class="tenue">Lv ${e.nivel}</span>` : ''}
    ${e.tipo === 'jugador' && e.liga ? html`<div class="m-obj-gremio">${e.glogo ? html`<img src=${typeof e.glogo === 'number' ? iconoUI(800 + e.glogo)
      : `/api/gremio/logo/${String(e.glogo).split(':')[0]}.png?v=${String(e.glogo).split(':')[1] || 0}`} onError=${(ev) => { ev.target.style.display = 'none'; }} />` : ''}<span>${e.liga}</span></div>` : ''}
    ${e.tipo === 'monstruo' || e.tipo === 'jugador' ? html`<${BarraM} v=${e.hp ?? 100} max=${100} clase="hp" izq="" der=${`${e.hp ?? 100}%`} />` : ''}
  </div>`;
}

// ------------------------------------------------------------------ el minimapa
// centrado en el jugador, pero sin mostrar lo de afuera del mapa (cerca del borde se queda quieto, como la camara)
function vistaMapa(mm, y0) {
  const k = Math.max(210 / mm.ancho, 160 / mm.alto) * (E.ajustes.mapaZoom || 1.6);
  const cx = y0 ? y0.x : mm.ancho / 2, cy = y0 ? y0.y : mm.alto / 2;
  const lim = (o, vista, total) => (total <= vista ? (vista - total) / 2 : Math.min(0, Math.max(vista - total, o)));
  return { k, ox: lim(105 - cx * k, 210, mm.ancho * k), oy: lim(80 - cy * k, 160, mm.alto * k) };
}
function MapaM() {
  const ref = useRef();
  const zoom = E.ajustes.mapaZoom || 1.6;
  const m = usarMovil('mapa', () => [innerWidth - 222, 10], [212, 220]);
  useEffect(() => {
    const c = ref.current; if (!c) return;
    let vivo = true;
    const dpr = Math.min(2, devicePixelRatio || 1);
    c.width = 210 * dpr; c.height = 160 * dpr;
    const paso = () => {
      if (!vivo) return; requestAnimationFrame(paso);
      const g = c.getContext('2d'), mm = E.mapa, y0 = E.ents.get(E.yo);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.fillStyle = 'rgba(0,0,0,.45)'; g.fillRect(0, 0, 210, 160);
      if (!mm || !mm.ancho) return;
      const { k, ox, oy } = vistaMapa(mm, y0);
      if (mm.radar && mm.radar.complete && mm.radar.naturalWidth) g.drawImage(mm.radar, ox, oy, mm.ancho * k, mm.alto * k);
      const punto = (x, y, r, col, borde) => { g.beginPath(); g.arc(ox + x * k, oy + y * k, r, 0, 7); g.fillStyle = col; g.fill(); if (borde) { g.strokeStyle = borde; g.lineWidth = 1; g.stroke(); } };
      for (const p of mm.portales || []) punto(p.x, p.y, 3.2, '#7de0ff', '#003040');
      for (const e of E.ents.values()) {
        if (e.tipo === 'npc' && !e.oculto) punto(e.x, e.y, 2.4, '#ffd84a', '#3a2a00');
        else if (e.tipo === 'monstruo' && !e.muerto) punto(e.x, e.y, 1.8, '#ff5a5a');
        else if (e.tipo === 'jugador' && e.id !== E.yo) punto(e.x, e.y, 2.2, '#9eff7a', '#103010');
      }
      if (y0) {
        // el jugador: una flecha hacia donde mira
        const ang = [Math.PI / 2, Math.PI * 3 / 4, Math.PI, -Math.PI * 3 / 4, -Math.PI / 2, -Math.PI / 4, 0, Math.PI / 4][(y0.dir ?? 7) % 8] ?? 0;
        g.save(); g.translate(ox + y0.x * k, oy + y0.y * k); g.rotate(ang);
        g.beginPath(); g.moveTo(6, 0); g.lineTo(-4, 4); g.lineTo(-2, 0); g.lineTo(-4, -4); g.closePath();
        g.fillStyle = '#fff'; g.fill(); g.strokeStyle = '#000'; g.lineWidth = 1; g.stroke(); g.restore();
      }
    };
    paso();
    return () => { vivo = false; };
  }, []);
  const clic = (ev) => {
    const mm = E.mapa, y0 = E.ents.get(E.yo); if (!mm || !mm.ancho) return;
    const r = ev.currentTarget.getBoundingClientRect();
    const { k, ox, oy } = vistaMapa(mm, y0);
    const tx = (ev.clientX - r.left - ox) / k, ty = (ev.clientY - r.top - oy) / k;
    if (tx >= 0 && ty >= 0 && tx < mm.ancho && ty < mm.alto) { E.objetivo = null; irA(tx, ty); }
  };
  const z = (d) => { E.ajustes.mapaZoom = Math.max(1, Math.min(4, +(zoom + d).toFixed(1))); guardarAjustes(); avisar(); };
  const yo = E.ents.get(E.yo);
  return html`<div class="m-panel m-mapa m-movil" style=${m.estilo}>
    <header onMouseDown=${m.arrastrar} onDblClick=${m.reponer}><b title=${E.mapa ? E.mapa.nombre : ''}>${E.mapa ? E.mapa.nombre : ''}</b>
      <button title="Zoom out" onClick=${() => z(-0.4)}>−</button><button title="Zoom in" onClick=${() => z(0.4)}>+</button></header>
    <canvas ref=${ref} title="Click to walk there" onClick=${clic}></canvas>
    <footer><span>${yo ? `${Math.round(yo.x)}, ${Math.round(yo.y)}` : ''}</span></footer>
  </div>`;
}

// ------------------------------------------------------------------ misiones seguidas
function SeguirM() {
  const st = E.ventanas.seguimiento || (E.ventanas.seguimiento = {});
  if (st.oculto) return null;
  const qs = (E.quests || []).slice(0, 5);
  const m = usarMovil('seguir', () => [innerWidth - 262, 248], [250, 60]);
  const min = !!st.min;
  return html`<div class=${'m-panel m-seguir m-movil' + (min ? ' min' : '')} style=${m.estilo}>
    <header onMouseDown=${m.arrastrar} onDblClick=${m.reponer}><b>Quests ${qs.length ? html`<span class="tenue">(${qs.length})</span>` : ''}</b>
      <button class="secundario" title=${min ? 'Expand' : 'Collapse'} onClick=${() => { st.min = !min; guardarAjustes(); avisar(); }}>${min ? '▾' : '▴'}</button>
      <button class="secundario" title="Hide (Angel Diary: tracking button)" onClick=${() => { st.oculto = true; avisar(); }}>×</button></header>
    ${min ? '' : !qs.length ? html`<div class="vacio">No active quests. Talk to the NPCs in town to find one.</div>`
      : qs.map((q) => {
        const pasos = q.pasos || [];
        const k = Math.max(0, pasos.findIndex((p) => p.actual));
        const p = pasos[k];
        return html`<div class="q">
          <div class="n" title=${`Open in the ${MUNDO.diario}`} onClick=${() => { E.questSel = q.id; E.questPag = 0; abrir('quests', true); }}>${q.nivel ? `[Lv.${q.nivel}] ` : ''}<${Texto} t=${q.nombre} /></div>
          ${p ? html`<div class="p" title=${p.npc ? `Click to walk to ${p.npc}${p.lugar ? ` (${p.lugar})` : ''}` : ''}
            onClick=${() => p.npc && seguirNpc(p.npc, p.lugar)}>${/^\s*\d+\s*[.、]/.test(p.texto) ? '' : `${k + 1}. `}<${Texto} t=${p.texto} />${p.npc ? html` <span class="ir">➜</span>` : ''}</div>` : ''}</div>`;
      })}
    ${min ? '' : html`<${PrimerosPasos} />`}
  </div>`;
}

// ------------------------------------------------------------------ la barra de acciones
// Una sola pieza abajo al centro: la experiencia arriba (con el nivel), las 4 pociones automaticas (58500) a la
// izquierda, las 12 casillas de la barra de atajos (33500, teclas 1..0 - =, o F1..F12) y la pagina / sentarse.
const teclaBarra = (j) => nombreTecla(tecla(`barra${j + 1}`));   // (F1..F12 siempre funcionan tambien)
const sigla = (n) => String(n || '').split(/\s+/).map((w) => w[0]).join('').slice(0, 3);
const listos = new Set();
const ANCHO_ACCION = 4 * 40 + 12 + 12 * 44 + 2 * 6 + 46 + 24;
function AccionesM() {
  const d = E.hab, b = E.barras;
  const ahora = performance.now();
  const m = usarMovil('acciones', () => { const dd = disposicion(); return [dd.atX, dd.atY]; }, [ANCHO_ACCION, 74]);
  const poner = (k, g) => { mandar({ t: 'barra', k, grupo: g }); E.eligiendo = null; avisar(); };
  const barra = (d && d.barra) || [];
  const pag = E.paginaBarra || 0;
  const casillas = [];
  for (let j = 0; j < 12; j++) {
    if (j === 4 || j === 8) casillas.push(html`<span class="sep"></span>`);
    const i = pag * 12 + j;
    const g = barra[i];
    const x = g != null ? infoGrupo(g) : null;
    const cd = g != null && E.cds[g];
    const resta = cd ? Math.max(0, cd.fin - ahora) : 0;
    let listo = false;
    if (cd && resta > 0) listos.add(g);
    else if (g != null && listos.has(g)) { listos.delete(g); listo = true; }
    casillas.push(html`<div class=${'m-atajo' + (x ? '' : ' vacio') + (E.eligiendo != null ? ' destino' : '') + (listo ? ' listo' : '')}
      onClick=${() => (E.eligiendo != null ? poner(i, E.eligiendo) : g != null && lanzar(g))}
      onContextMenu=${(ev) => { ev.preventDefault(); if (g != null) poner(i, null); }}
      onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const gg = +ev.dataTransfer.getData('text/x-grupo'); if (gg) poner(i, gg); }}
      onMouseMove=${(ev) => tip(ev, x ? html`<div>${tipHab(x)}<div class="tenue" style="margin-top:4px">Key ${teclaBarra(j)} · right click: remove</div></div>`
        : html`<div class="tenue">Drag a skill here (Skills: S / K)</div>`)} onMouseLeave=${() => tip(null)}>
      <span class="tecla">${teclaBarra(j)}</span>
      ${x ? html`<span class="abbr">${sigla(x.nombre)}</span><img src=${iconoHab(x.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` : ''}
      ${resta > 0 ? html`<div class="cd" style=${`--p:${(100 * resta) / cd.ms}%`}><span>${resta >= 1000 ? Math.ceil(resta / 1000) : (resta / 1000).toFixed(1)}</span></div>` : ''}
    </div>`);
  }
  const ponerP = (i, v) => { E.ajustes.pociones[i] = { ...pocionSlot(i), ...v }; guardarAjustes(); avisar(); };
  const pociones = [0, 1, 2, 3].map((i) => {
    const s2 = pocionSlot(i);
    const x = s2.id ? enBolsa(s2.id) : null;
    return html`<div class="m-pocion"
      onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const it = +ev.dataTransfer.getData('text/x-item'); if (it) ponerP(i, { id: it }); }}
      onClick=${() => { if (x && x.k >= 0) usarItem(x.k); }}
      onContextMenu=${(ev) => { ev.preventDefault(); ponerP(i, { id: null }); }}
      onWheel=${(ev) => { ev.preventDefault(); ponerP(i, { pct: Math.max(5, Math.min(95, s2.pct + (ev.deltaY < 0 ? 5 : -5))) }); }}
      onMouseMove=${(ev) => tip(ev, html`<div>${x && x.it ? tipItem(x.it) : html`<b>Auto potion</b>`}<div class="tenue" style="margin-top:4px">Used by itself when ${i < 2 ? 'HP' : 'MP'} falls below ${s2.pct}%.
        Drag a potion or crystal here · wheel or arrows: change % · right click: empty</div></div>`)}
      onMouseLeave=${() => tip(null)}>
      ${x && x.it ? html`<img src=${iconoItem(x.it.icono)} draggable="false" />` : html`<span class="tipo">${i < 2 ? 'HP' : 'MP'}</span>`}
      ${s2.id ? html`<span class="n">${x ? x.n : 0}</span>` : ''}
      <span class=${'pct ' + (i < 2 ? 'hp' : 'mp')}>${s2.pct}%</span>
      <span class="flechas"><i title="+5%" onClick=${(ev) => { ev.stopPropagation(); ponerP(i, { pct: Math.min(95, s2.pct + 5) }); }}>▲</i>
        <i title="-5%" onClick=${(ev) => { ev.stopPropagation(); ponerP(i, { pct: Math.max(5, s2.pct - 5) }); }}>▼</i></span>
    </div>`;
  });
  const exp = Math.max(0, b.exp - b.exp_nivel), tot = Math.max(1, b.exp_sig - b.exp_nivel);
  const p = Math.max(0, Math.min(100, (100 * exp) / tot));
  return html`<div class="m-panel m-acciones m-movil" style=${m.estilo} onMouseDown=${m.arrastrar} onDblClick=${(ev) => { if (!ev.target.closest('.m-atajo, .m-pocion, button')) m.reponer(); }}>
    <div class="m-exp2" title=${`EXP ${num(exp)} / ${num(tot)}`}><i style=${`width:${p}%`}></i><div class="marcas"></div>
      <span><b>Lv ${b.nivel || 1}</b>${p.toFixed(2)}%</span></div>
    <div class="fila-acc">
      <div class="m-pociones2">${pociones}</div>
      <div class="m-atajos">${casillas}</div>
      <div class="m-lado">
        <button class="secundario" title=${`Bar page ${pag + 1} of 2`} onClick=${() => { E.paginaBarra = pag ? 0 : 1; avisar(); }}>${pag + 1}<small>/2</small></button>
        <button class=${E.ents.get(E.yo) && E.ents.get(E.yo).sentado ? 'activo' : 'secundario'} title="Sit / stand [Z]" onClick=${() => mandar({ t: 'sentarse' })}>Sit</button>
      </div>
    </div>
  </div>`;
}

// ------------------------------------------------------------------ el dock de los menus (los iconos de 116)
// Como la columna del original (command.lua): cinco iconos y, al pasar el raton, los de su grupo salen hacia la
// izquierda (Item Mall: Gold Exchange; Equipment: Backpack, Skills, Crafting, Decompose, Star System; Team: Friends,
// Guild, Pets, Expression; Angel Journal: Map, Monster Manual, Achievements, Academy; System: Angel Baby + Options).
const GRUPOS = [
  [12600, [59105]],
  [124, [117, 118, 45000, 45001, 70001, 'runas']],
  [122, [120, 123, 45002, 121]],
  [119, [55902, 125, 45003, 60189, 61396]],
  [126, [45004, 'pase']],
];
// el mundo propio no tiene las ventanas del cliente ni el mall, las estrellas, el robot, la academia ni las runas
const GRUPOS_PROPIO = [
  [124, [117, 118]],
  [122, [120, 123, 45002, 121]],
  [119, [55902, 125, 45003, 60189]],
  [126, []],
];
const gruposDock = () => (MUNDO.propio ? GRUPOS_PROPIO : GRUPOS);
// iconos propios del dock (cuando no estan los del cliente): trazos de 24 x 24
const SVG = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const ICONO_DOCK = {
  124: SVG('<circle cx="12" cy="7.5" r="3.5"/><path d="M5 20c.8-4 3.6-6 7-6s6.2 2 7 6"/>'),
  117: SVG('<path d="M6 8h12l-1 12H7z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/><path d="M9 12h6"/>'),
  118: SVG('<path d="M12 3l2.4 5 5.4.6-4 3.7 1.1 5.4L12 15l-4.9 2.7 1.1-5.4-4-3.7 5.4-.6z"/>'),
  122: SVG('<circle cx="8.5" cy="8" r="3"/><circle cx="16" cy="9" r="2.5"/><path d="M3 19c.6-3.3 2.8-5 5.5-5s4.9 1.7 5.5 5"/><path d="M14 14.5c2.6-.6 5.4.8 6 4.5"/>'),
  120: SVG('<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>'),
  123: SVG('<path d="M6 21V4"/><path d="M6 4h11l-2.5 4L17 12H6"/>'),
  45002: SVG('<circle cx="7" cy="10" r="1.8"/><circle cx="12" cy="7" r="1.8"/><circle cx="17" cy="10" r="1.8"/><path d="M8 17c0-2.6 1.8-4.5 4-4.5s4 1.9 4 4.5c0 1.6-1.4 2.5-4 2.5s-4-.9-4-2.5z"/>'),
  121: SVG('<circle cx="12" cy="12" r="8.5"/><path d="M8.5 14.5c1 1.4 2.1 2 3.5 2s2.5-.6 3.5-2"/><path d="M9 9.5h.01M15 9.5h.01"/>'),
  119: SVG('<path d="M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h10"/><path d="M9 8h5"/>'),
  55902: SVG('<path d="M7 3h10v18l-5-3-5 3z"/><path d="M10 8h4M10 11h4"/>'),
  125: SVG('<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>'),
  45003: SVG('<path d="M12 3c-4.4 0-7 2.8-7 6.6 0 2.4 1.2 4 2.8 4.9V18h8.4v-3.5c1.6-.9 2.8-2.5 2.8-4.9C19 5.8 16.4 3 12 3z"/><path d="M9.5 10h.01M14.5 10h.01M10 18v3M14 18v3"/>'),
  60189: SVG('<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4"/><path d="M12 13v4M9 21h6M10 17h4"/>'),
  126: SVG('<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>'),
};

// nombres cortos para el rotulo del grupo (el tooltip del cliente es largo: "Item decomposition and fusion")
const CORTO = { 126: 'Options', 55902: 'Quests', 125: 'World map', 45001: 'Decompose & Fuse', 45002: 'Pets', 45003: 'Monster Manual',
  60189: 'Achievements', 61396: 'Academy', 59105: 'Gold Exchange', 70001: 'Star System', 45004: 'Angel Baby', 12600: 'Item Mall',
  get 119() { return MUNDO.diario; }, 124: 'Character', 117: 'Backpack', 118: 'Skills', 45000: 'Crafting', 122: 'Team', 120: 'Friends', 123: 'Guild',
  121: 'Emotes', runas: 'Runestones', pase: 'Season Pass' };
const DOCK_ACC = { 122: 'equipo', 117: 'bolsa', 118: 'habilidades', 124: 'ficha', 55902: 'quests', 119: 'quests', 125: 'mapa', 120: 'amigos', 123: 'gremio',
  45002: 'mascotas', 121: 'emotes', 12600: 'mall', 59105: 'oro', 45003: 'jefes', 60189: 'logros', 45000: 'fabricar', 45001: 'descomp',
  70001: 'estrellas', 61396: 'academia', 45004: 'robot' };
function IconoMenu({ id, accion, activo, parpadea, rotulo, sinTip }) {
  const v = (typeof id === 'number' && def(id)) || {};
  const ic = v.icon;
  const icItem = id === 'runas' ? 71035 : id === 'pase' ? 33448 : null;   // sin icono de menu en el cliente: el de un objeto
  const t = (typeof id === 'number' && textoTip(id)) || '';
  const nombre = CORTO[id] || t.replace(/\s*\[.+?\]/, '') || 'Menu';
  const acc = DOCK_ACC[id];                         // la tecla que tiene ahora (Options > Controls)
  const tecla = id === 126 ? 'Esc' : acc ? (tecla_(acc) ? nombreTecla(tecla_(acc)) : '') : ((t.match(/\[(.+?)\]/) || [])[1] || '').replace(/^Alt\+/, '');
  return html`<div class=${'icono' + (activo ? ' activo' : '') + (parpadea ? ' parpadea' : '') + (accion ? '' : ' apagado')}
      onClick=${(ev) => { ev.stopPropagation(); tip(null); if (accion) accion(); else aviso('That is not available yet.', 'malo'); }}
      onMouseMove=${rotulo || sinTip ? null : (ev) => tip(ev, html`<div><b>${nombre}</b>${tecla ? html` <span class="tenue">${tecla}</span>` : ''}</div>`)}
      onMouseLeave=${() => tip(null)}>
    ${ic ? html`<img src=${iconoUI(ic)} draggable="false" />` : ICONO_DOCK[id] && (MUNDO.propio || !UI.listo)
      ? html`<span class="ic-svg" dangerouslySetInnerHTML=${{ __html: ICONO_DOCK[id] }}></span>`
      : icItem ? html`<img src=${iconoItem(icItem)} draggable="false" />` : ''}
    ${rotulo ? html`<span class="rotulo">${nombre}${tecla ? html`<small>${tecla}</small>` : ''}</span>` : ''}
  </div>`;
}
const abiertaV = (id) => !!(E.ventanas[id] && E.ventanas[id].abierta);
let cierreDock = 0;
// el mapa grande (Map [Alt+M], 125): el radar del mapa entero con las salidas (y adonde llevan), los NPC con su
// nombre y el jugador; clic en el dibujo o en un nombre de la lista: camina hasta ahi
export function MapaGrande() {
  const ref = useRef();
  const mm = E.mapa;
  const [filtro, setFiltro] = useState('');
  const W = Math.min(620, innerWidth - 300), H = mm && mm.ancho ? Math.round(W * mm.alto / mm.ancho) : 400;
  const Hc = Math.min(H, innerHeight - 160), Wc = mm && mm.ancho ? Math.round(Hc * mm.ancho / mm.alto) : W;
  useEffect(() => {
    const c = ref.current; if (!c) return undefined;
    let vivo = true;
    const dpr = Math.min(2, devicePixelRatio || 1);
    const paso = () => {
      if (!vivo) return; requestAnimationFrame(paso);
      const m = E.mapa; if (!m || !m.ancho) return;
      const w = c.clientWidth, h = c.clientHeight;
      if (c.width !== Math.round(w * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
      const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.fillStyle = 'rgba(0,0,0,.5)'; g.fillRect(0, 0, w, h);
      const k = w / m.ancho;
      if (m.radar && m.radar.complete && m.radar.naturalWidth) g.drawImage(m.radar, 0, 0, w, h);
      const punto = (x, y, r, col) => { g.beginPath(); g.arc(x * k, y * k, r, 0, 7); g.fillStyle = col; g.fill(); g.strokeStyle = 'rgba(0,0,0,.7)'; g.lineWidth = 1; g.stroke(); };
      g.font = '600 11px system-ui, sans-serif'; g.textAlign = 'center';
      const rotulo = (t, x, y, col) => { g.lineWidth = 3; g.strokeStyle = 'rgba(0,0,0,.85)'; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y); };
      for (const e of E.ents.values()) if (e.tipo === 'monstruo' && !e.muerto) punto(e.x, e.y, 2, '#ff5a5a');
      for (const e of E.ents.values()) {
        if (e.tipo === 'npc' && !e.oculto) { punto(e.x, e.y, 3, '#ffd84a'); if (E.ajustes.mapaNombres !== false) rotulo(e.nombre, e.x * k, e.y * k - 6, '#ffe9a0'); }
        else if (e.tipo === 'jugador' && e.id !== E.yo) punto(e.x, e.y, 3, '#9eff7a');
      }
      for (const p of m.portales || []) { punto(p.x, p.y, 5, '#7de0ff'); rotulo(`→ ${p.nombre || ''}`, p.x * k, p.y * k - 8, '#aef0ff'); }
      const y0 = E.ents.get(E.yo);
      if (y0) {
        const ang = [Math.PI / 2, Math.PI * 3 / 4, Math.PI, -Math.PI * 3 / 4, -Math.PI / 2, -Math.PI / 4, 0, Math.PI / 4][(y0.dir ?? 7) % 8] ?? 0;
        g.save(); g.translate(y0.x * k, y0.y * k); g.rotate(ang);
        g.beginPath(); g.moveTo(9, 0); g.lineTo(-6, 6); g.lineTo(-3, 0); g.lineTo(-6, -6); g.closePath();
        g.fillStyle = '#fff'; g.fill(); g.strokeStyle = '#000'; g.lineWidth = 1.5; g.stroke(); g.restore();
      }
    };
    paso();
    return () => { vivo = false; };
  }, []);
  if (!mm) return null;
  const clic = (ev) => {
    const r = ev.currentTarget.getBoundingClientRect();
    const tx = (ev.clientX - r.left) / r.width * mm.ancho, ty = (ev.clientY - r.top) / r.height * mm.alto;
    E.objetivo = null; irA(tx, ty);
  };
  const npcs = [...E.ents.values()].filter((e) => e.tipo === 'npc' && !e.oculto && e.nombre && (!filtro || e.nombre.toLowerCase().includes(filtro.toLowerCase())))
    .sort((a, b) => a.nombre.localeCompare(b.nombre));
  const salidas = (mm.portales || []).filter((p) => !filtro || String(p.nombre || '').toLowerCase().includes(filtro.toLowerCase()));
  return html`<${Ventana} id="mapa" titulo=${`Map · ${mm.nombre || ''}`} ancho=${Wc + 230} x0=${Math.max(10, innerWidth / 2 - (Wc + 230) / 2)} y0=${60}>
    <div class="m-mapa-grande">
      <canvas ref=${ref} style=${`width:${Wc}px;height:${Hc}px`} onClick=${clic} title="Click to walk there"></canvas>
      <div class="m-mapa-lista">
        <input placeholder="Search…" value=${filtro} onInput=${(e) => setFiltro(e.target.value)} />
        <div class="lista">
          ${salidas.length ? html`<div class="sec">Exits</div>` : ''}
          ${salidas.map((p) => html`<div class="fila salida" onClick=${() => irA(p.x, p.y)}>→ ${p.nombre || 'Exit'}</div>`)}
          <div class="sec">NPCs</div>
          ${npcs.map((e) => html`<div class="fila" title="Walk there and talk" onClick=${() => { E.objetivo = e.id; mandar({ t: 'hablar', id: e.id }); avisar(); }}>${e.nombre}</div>`)}
        </div>
        <label class="fila-op"><input type="checkbox" checked=${E.ajustes.mapaNombres !== false}
          onChange=${(e) => { E.ajustes.mapaNombres = e.target.checked; guardarAjustes(); avisar(); }} /> Names</label>
      </div>
    </div>
  </${Ventana}>`;
}
function DockM() {
  const acc = accionesMenu();
  acc[126] = () => abrir('opciones', 'alternar');
  acc[12600] = abrirMall;
  acc[125] = () => abrir('mapa', 'alternar');
  acc.runas = abrirRunas;
  if (E.paseHay) acc.pase = abrirPase;
  const m = usarMovil('dock', () => { const d = disposicion(); return [d.dockX, d.dockY]; }, [60, 280]);
  const g = E.dockGrupo;
  const activo = { 117: abiertaV('bolsa'), 118: abiertaV('habilidades'), 124: abiertaV('ficha'), 119: abiertaV('quests'), 55902: abiertaV('quests'),
    122: abiertaV('equipo'), 12600: abiertaV('mall'), 126: abiertaV('opciones'), runas: !!E.runas, pase: !!E.pase };
  const aviso2 = { 70001: !!E.estAviso, 61396: !!(E.tf && E.tf.inscripcion), 120: E.noLeidos > 0 };
  const abrirG = (id) => { clearTimeout(cierreDock); if (E.dockGrupo !== id) { E.dockGrupo = id; tip(null); avisar(); } };
  const cerrarG = () => { clearTimeout(cierreDock); cierreDock = setTimeout(() => { E.dockGrupo = null; avisar(); }, 350); };
  return html`<div class="m-panel m-dock m-movil" style=${m.estilo} onMouseDown=${m.arrastrar} onDblClick=${m.reponer} onMouseLeave=${cerrarG}>
    ${gruposDock().map(([cab, hijos]) => {
      const abierto = g === cab;
      const algun = hijos.some((h) => aviso2[h]) || hijos.some((h) => activo[h]);
      return html`<div class=${'m-grupo' + (abierto ? ' abierto' : '')} onMouseEnter=${() => abrirG(cab)}>
        <${IconoMenu} id=${cab} accion=${acc[cab]} activo=${activo[cab] || algun} parpadea=${hijos.some((h) => aviso2[h])} sinTip=${abierto} />
        ${abierto ? html`<div class="m-panel m-salida" onMouseEnter=${() => abrirG(cab)}>
          ${(cab === 126 ? [126, ...hijos] : [cab, ...hijos]).map((id) => html`<${IconoMenu} id=${id} accion=${acc[id]} activo=${activo[id]} parpadea=${aviso2[id]} rotulo />`)}
        </div>` : ''}
      </div>`;
    })}
  </div>`;
}

// ------------------------------------------------------------------ el chat
// Como el de RE:AO (ui/chat.js): pestañas con nombre que eligen tambien el canal en el que se habla (Normal -> General,
// Party -> Team, Guild, Lover si esta casado; Log no tiene cuadro), el cuadro "Whisper to…" al lado del texto (con un
// nombre ahi lo que se escribe va por susurro; clic en un nombre del chat lo pone), la lista de susurros, filtros por
// pestaña (⚙), plegar (▾), cuatro altos (⇕), un puntito en las pestañas con mensajes sin leer y la cabecera para moverlo.
const FILTROS_CHAT = [['general', 'General'], ['publico', 'World'], ['equipo', 'Team'], ['gremio', 'Guild'], ['pareja', 'Lover'], ['susurro', 'Whisper'],
  ['sistema', 'System'], ['item', 'Items'], ['exp', 'Experience'], ['combate', 'Combat']];
const LOG_CHAT = ['item', 'exp', 'combate'];
const PEST_CHAT = [
  { n: 'General', canal: 'general', f: ['general', 'publico', 'difusion', 'amor', 'equipo', 'gremio', 'pareja', 'susurro', 'sistema'] },
  { n: 'World', canal: 'publico', f: ['publico', 'difusion', 'amor', 'susurro'] },
  { n: 'Team', canal: 'equipo', f: ['equipo', 'susurro', 'sistema'] },
  { n: 'Guild', canal: 'gremio', f: ['gremio', 'susurro', 'sistema'] },
  { n: 'Lover', canal: 'pareja', f: ['pareja', 'susurro'], ver: () => !!(E.amor && E.amor.pareja) },
  { n: 'Log', canal: null, f: LOG_CHAT },
];
const ALTOS_CHAT = [110, 170, 250, 360];
function tipoChat(m) {
  if (m.canal && m.canal !== 'sistema') return m.canal;
  const t = String(m.texto || '');
  if (/^(Obtain|Gain|Gained|Lose|Lost) [\d,]+ (Exp|EXP|Gold|Silver|skill)|experience|Exp\.?$/i.test(t)) return /Gold|Silver/i.test(t) ? 'item' : 'exp';
  if (/^(Obtain|You (?:have )?obtained|Your (?:bag|backpack) is full|You bought|Sold for)/.test(t)) return 'item';
  if (m.tipo === 'malo' && /target|MP|range|cannot|cooldown/i.test(t)) return 'combate';
  return 'sistema';
}
const confChat = () => {
  const a = E.ajustes;
  if (!a.chatM || !Array.isArray(a.chatM.f) || a.chatM.f.length !== PEST_CHAT.length) a.chatM = { ...(a.chatM || {}), pest: 0, alto: a.chatM?.alto ?? 1, f: PEST_CHAT.map((p) => [...p.f]) };
  return a.chatM;
};
const vistoChat = {};
const inicioChat = Date.now();
function sinLeerChat(C, k) {
  const desde = vistoChat[k] || inicioChat, f = new Set(C.f[k]), yo = (E.ficha || {}).nombre;
  for (let i = E.chat.length - 1; i >= 0; i--) {
    const m = E.chat[i];
    if ((m.t || 0) <= desde) break;
    if (m.mio || (m.de && m.de === yo)) continue;
    if (f.has(tipoChat(m)) && m.canal !== 'sistema') return true;
  }
  return false;
}
let ponerSusurroM = null;
export function susurrarM(n) { if (ponerSusurroM && n) { ponerSusurroM(n); setTimeout(() => document.getElementById('m-chat-txt')?.focus(), 0); } }
function ChatM() {
  const C = confChat();
  const [t, setT] = useState('');
  const [aQuien, setAQuien] = useState('');
  const [popup, setPopup] = useState(null);      // 'filtro' | 'susurros' | {nombre, x, y}
  const [quieto, setQuieto] = useState(false);
  ponerSusurroM = setAQuien;
  registrarChat(setT);
  const ref = useRef(), lista = useRef();
  const visibles = PEST_CHAT.map((p, k) => (!p.ver || p.ver() ? k : -1)).filter((k) => k >= 0);
  if (!visibles.includes(C.pest)) C.pest = 0;
  const pest = PEST_CHAT[C.pest];
  const f = new Set(C.f[C.pest]);
  const msgs = E.chat.filter((m) => f.has(tipoChat(m))).slice(-150);
  if (!C.plegado) vistoChat[C.pest] = Date.now();
  const alto = C.plegado ? 0 : ALTOS_CHAT[C.alto] ?? 170;
  const m = usarMovil('chat', () => [10, innerHeight - alto - 98], [400, alto + 70]);
  const n = E.chat.length;
  useEffect(() => { if (lista.current) lista.current.scrollTop = 1e9; }, [n, C.pest, C.alto, C.plegado]);
  useEffect(() => { setQuieto(false); const id = setTimeout(() => setQuieto(true), 10000); return () => clearTimeout(id); }, [n]);
  useEffect(() => {
    const k = (ev) => {
      if (ev.key === 'Enter' && E.pantalla === 'juego' && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
        ev.preventDefault(); if (C.plegado) { C.plegado = false; avisar(); } setTimeout(() => ref.current && ref.current.focus(), 0);
      }
    };
    addEventListener('keydown', k); return () => removeEventListener('keydown', k);
  }, []);
  const guardar = () => { guardarAjustes(); avisar(); };
  const susurros = [...new Set(E.chat.filter((x) => x.canal === 'susurro').map((x) => (x.mio ? x.a : x.de)).filter(Boolean).reverse())].slice(0, 10);
  const enviar = (ev) => {
    ev.preventDefault();
    const txt = t.trim();
    if (!txt) { ref.current && ref.current.blur(); return; }
    if (/^\/(sit|rest)$/i.test(txt)) mandar({ t: 'sentarse' });
    else if (aQuien && !txt.startsWith('/')) mandar({ t: 'chat', texto: conEnlaces(txt), canal: 'susurro', a: aQuien });
    else mandar({ t: 'chat', texto: conEnlaces(txt), canal: pest.canal || 'general' });
    setT('');
  };
  const yo = (E.ficha || {}).nombre;
  const nombreDe = (x) => (x.canal === 'susurro' && x.mio ? x.a : x.de);
  const clicNombre = (ev, x) => { const nn = nombreDe(x); if (!nn || nn === yo) return; ev.stopPropagation(); setAQuien(nn); setTimeout(() => ref.current && ref.current.focus(), 0); };
  const menuNombre = (ev, x) => { const nn = nombreDe(x); if (!nn || nn === yo) return; ev.preventDefault(); ev.stopPropagation(); setPopup({ nombre: nn, x: ev.clientX, y: ev.clientY }); };
  const prefijo = (x) => (x.canal === 'equipo' ? html`<span class="c-equipo">[Team] </span>` : x.canal === 'gremio' ? html`<span class="c-gremio">[Guild] </span>`
    : x.canal === 'publico' ? html`<span class="c-publico">[World] </span>` : x.canal === 'difusion' ? html`<span class="c-difusion">📢 </span>`
    : x.canal === 'amor' ? html`<span class="c-amor">💗 </span>`
    : x.canal === 'pareja' ? html`<span class="c-pareja">[Lover] </span>` : x.canal === 'susurro' ? html`<span class="c-susurro">${x.mio ? 'To ' : 'From '}</span>` : '');
  return html`<div class=${'m-panel m-chat m-movil' + (C.plegado ? ' plegado' : '') + (quieto && !popup ? ' quieto' : '')} style=${m.estilo}>
    <header onMouseDown=${m.arrastrar} onDblClick=${(ev) => { if (!ev.target.closest('button')) m.reponer(); }} title="Drag to move · double-click: back to its place">
      ${visibles.map((k) => { const nuevo = (k !== C.pest || C.plegado) && sinLeerChat(C, k);
        return html`<button class=${'pest' + (k === C.pest ? ' activa' : '') + (nuevo ? ' nuevo' : '')} title=${nuevo ? `${PEST_CHAT[k].n} · new messages` : PEST_CHAT[k].n}
          onClick=${() => { C.pest = k; C.plegado = false; setPopup(null); guardar(); }}>${PEST_CHAT[k].n}</button>`; })}
      <span class="esp"></span>
      <button class="chico" title="Filters" onClick=${() => setPopup(popup === 'filtro' ? null : 'filtro')}>⚙</button>
      <button class="chico" title=${C.plegado ? 'Show messages' : 'Hide messages'} onClick=${() => { C.plegado = !C.plegado; setPopup(null); guardar(); }}>${C.plegado ? '▴' : '▾'}</button>
      <button class="chico" title="Window size" onClick=${() => { C.plegado = false; C.alto = ((C.alto ?? 1) + 1) % ALTOS_CHAT.length; guardar(); }}>⇕</button>
    </header>
    ${C.plegado ? '' : html`<div class="lineas" ref=${lista} style=${`height:${alto}px`} onClick=${() => setPopup(null)}>${msgs.map((x) => html`
      <div class=${'linea chat-' + (x.tipo || x.canal || 'sistema')} onContextMenu=${(ev) => menuNombre(ev, x)}>${prefijo(x)}${nombreDe(x)
        ? html`<span class="de" title="Click: whisper · right click: more" onClick=${(ev) => clicNombre(ev, x)}>${nombreDe(x)}</span>: ` : ''}<${ConEnlaces} t=${x.texto} Texto=${Texto} /></div>`)}
      ${!msgs.length ? html`<div class="vacio">${pest.canal ? `Nothing in ${pest.n} yet.` : 'Experience, loot and combat messages show up here.'}</div>` : ''}</div>`}
    ${pest.canal || aQuien ? html`<form onSubmit=${enviar}>
      <span class=${'susurro' + (aQuien ? ' lleno' : '')}>
        <input value=${aQuien} placeholder="Whisper" maxLength="20" title="Whisper to this name (empty: talk in the tab's channel)"
          onInput=${(e) => setAQuien(e.currentTarget.value.trim())} onKeyDown=${(e) => { if (e.key === 'Enter') { e.preventDefault(); ref.current && ref.current.focus(); } }} />
        ${aQuien ? html`<button type="button" class="x" title="Stop whispering" onClick=${() => setAQuien('')}>×</button>` : ''}
      </span>
      <input id="m-chat-txt" ref=${ref} value=${t} maxLength="150" onInput=${(e) => setT(e.target.value)}
        onKeyDown=${(e) => { if (e.key === 'Escape') ref.current.blur(); else if (e.key === 'Enter') enviar(e); }}
        placeholder=${aQuien ? `Whisper to ${aQuien}` : pest.canal === 'publico' ? 'Talk to the whole world (uses 1 Broadcasting)…' : `Say something in ${pest.n}…`}
        title="Enter: send · Shift+click an item: link it · /w name text: whisper · /t team · /g guild · /world (Broadcasting) · /shout (Super Broadcasting) · /love (Love Broadcaster)" autocomplete="off" />
      <button type="button" class=${'lista-sus' + (popup === 'susurros' ? ' activo' : '')} title="Whisper list" onClick=${() => setPopup(popup === 'susurros' ? null : 'susurros')}>✉</button>
    </form>` : ''}
    ${popup === 'filtro' ? html`<div class="m-panel m-chat-pop"><div class="sub">${pest.n}: show</div>${FILTROS_CHAT.map(([k, nom]) => html`<label>
      <input type="checkbox" checked=${f.has(k)} onChange=${(e) => { const s2 = new Set(C.f[C.pest]); if (e.currentTarget.checked) s2.add(k); else s2.delete(k); C.f[C.pest] = [...s2]; guardar(); }} /> ${nom}</label>`)}</div>` : ''}
    ${popup === 'susurros' ? html`<div class="m-panel m-chat-pop">${susurros.length ? susurros.map((nn) => html`<button class="secundario" onClick=${() => { setAQuien(nn); setPopup(null); }}>${nn}</button>`)
      : html`<span class="tenue">Nobody whispered yet.</span>`}</div>` : ''}
    ${popup && popup.nombre ? html`<div class="m-menu" style=${`left:${Math.min(popup.x, innerWidth - 170)}px;top:${popup.y - 110}px`}>
      <div class="cab">${popup.nombre}</div>
      <button onClick=${() => { setAQuien(popup.nombre); setPopup(null); }}>Whisper</button>
      <button onClick=${() => { mandar({ t: 'equipo_invitar', nombre: popup.nombre }); setPopup(null); }}>Invite to team</button>
      <button onClick=${() => { mandar({ t: 'amigo_invitar', nombre: popup.nombre }); setPopup(null); }}>Add friend</button>
    </div>` : ''}
  </div>`;
}

// ------------------------------------------------------------------ auto-tracking de NPC
// seguirNpc('Angel Teacher', 'Celestial Athens'): el servidor dice donde esta (buscar_npc -> ruta_npc). En este mapa
// se camina hasta el y se le habla (o, si es un monstruo de un paso "Defeat", hasta el); en otro mapa se camina a la
// salida que lleva hacia alla y al entrar al mapa siguiente se sigue. Un clic en el suelo o Esc lo corta.
export function seguirNpc(nombre, lugar) {
  if (!nombre) return;
  E.rastreo = { nombre, lugar, t0: performance.now() };
  mandar({ t: 'buscar_npc', nombre, lugar });
  avisar();
}
al('ruta_npc', (m) => {
  const r = E.rastreo;
  if (!r) return;
  if (m.falta) { aviso(`Could not find ${m.nombre}.`, 'malo'); E.rastreo = null; return; }
  if (E.mapa && m.mapa === E.mapa.id) {
    E.rastreo = null;
    if (m.id != null && m.npc) { E.objetivo = m.id; mandar({ t: 'hablar', id: m.id }); }
    else if (m.id != null) { E.objetivo = m.id; irA(m.x, m.y); }
    else irA(m.x, m.y);
    aviso(`Walking to ${m.nombre}.`, 'sistema');
    return;
  }
  if (m.salida) {
    r.destino = m.mapa_nombre; r.saltos = m.salida.pasos;
    aviso(`${m.nombre} is in ${m.mapa_nombre}${m.salida.pasos > 1 ? ` (${m.salida.pasos} maps away)` : ''}: heading there.`, 'sistema');
    irA(m.salida.x, m.salida.y);
    return;
  }
  E.rastreo = null;
  aviso(`${m.nombre} is in ${m.mapa_nombre || 'another map'}: use the world map (Portal) to get there.`, 'malo');
});
al('mapa', () => {
  const r = E.rastreo;
  if (!r) return;
  if (performance.now() - r.t0 > 10 * 60000) { E.rastreo = null; return; }
  const seguir = () => { if (E.rastreo !== r) return; if (E.cargando) { setTimeout(seguir, 400); return; } mandar({ t: 'buscar_npc', nombre: r.nombre, lugar: r.lugar }); };
  setTimeout(seguir, 900);
});
function Rastreo() {
  const r = E.rastreo;
  if (!r) return null;
  return html`<div class="m-panel m-rastreo">
    <span class="punto"></span>Tracking <b>${r.nombre}</b>${r.destino ? html` <span class="tenue">→ ${r.destino}</span>` : ''}
    <button class="secundario chico" onClick=${() => { E.rastreo = null; mandar({ t: 'parar' }); avisar(); }}>Stop</button>
  </div>`;
}

// ------------------------------------------------------------------ el HUD
// las difusiones (Super Broadcasting / Love Broadcaster): un cartel arriba al centro, 9 s cada una, en fila
function Difusion() {
  const [ahora, setAhora] = useState(Date.now());
  const l = E.chat.filter((m) => (m.canal === 'difusion' || m.canal === 'amor') && ahora - (m.t || 0) < 9000);
  useEffect(() => { if (!l.length) return; const id = setTimeout(() => setAhora(Date.now()), 1000); return () => clearTimeout(id); });
  useEffect(() => { setAhora(Date.now()); }, [E.chat.length]);
  const x = l[0];
  if (!x) return '';
  return html`<div class=${'m-difusion ' + x.canal} key=${x.t}><span class="ic">${x.canal === 'amor' ? '💗' : '📢'}</span>
    <b>${x.de}</b><span class="txt"><${Texto} t=${x.texto} /></span></div>`;
}
// lo que se gana (S->C 'ganancia' de world.cobrar): una columna de avisos con el icono de cada cosa, arriba de la
// barra de acciones a la derecha; y el cartel de "Level up" al subir de nivel
const FEED = [];
al('ganancia', (m) => {
  const t = Date.now();
  if (m.exp || m.oro) FEED.push({ t, k: 'g' + t, exp: m.exp, oro: m.oro });
  for (const x of m.items || []) {
    const ya = FEED.find((f) => f.id === x.id && t - f.t < 2500);
    if (ya) { ya.cant += x.cant; ya.t = t; ya.pulso = (ya.pulso || 0) + 1; } else FEED.push({ ...x, t, k: 'i' + t + x.id });
  }
  while (FEED.length > 7) FEED.shift();
});
al('aviso', (m) => { if (m.tipo === 'nivel') { const n = /level (\d+)/i.exec(m.texto || ''); E.subioNivel = { n: n ? +n[1] : null, t: Date.now() }; } });
function Ganancias() {
  const [, setT] = useState(0);
  const ahora = Date.now();
  const vivos = FEED.filter((f) => ahora - f.t < 5000);
  useEffect(() => { if (!vivos.length) return; const id = setTimeout(() => setT(Date.now()), 500); return () => clearTimeout(id); });
  if (!vivos.length) return '';
  return html`<div class="m-ganancias">${vivos.map((f) => html`<div key=${f.k + (f.pulso || '')} class=${'m-gana' + (ahora - f.t > 4200 ? ' sale' : '') + (f.verde ? ' verde' : '')}>
    ${f.id ? html`<span class="ico"><img src=${iconoItem(f.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></span>
      <span class="n">${f.nombre}</span>${f.cant > 1 ? html`<b>×${f.cant}</b>` : ''}`
      : html`${f.exp ? html`<span class="exp">+${f.exp.toLocaleString('en-US')} EXP</span>` : ''}${f.oro ? html`<span class="oro">+${f.oro.toLocaleString('en-US')} silver</span>` : ''}`}
  </div>`)}</div>`;
}
function SubioNivel() {
  const s = E.subioNivel;
  const [, setT] = useState(0);
  useEffect(() => { if (!s) return; const id = setTimeout(() => setT(Date.now()), 3200); return () => clearTimeout(id); }, [s && s.t]);
  if (!s || Date.now() - s.t > 3000) return '';
  return html`<div class="m-subio" key=${s.t}><span class="rayos"></span><small>Level up</small><b>${s.n ?? ''}</b></div>`;
}
export function HudModerno() {
  aplicarTema();
  return html`<div class="m-hud">
    <${FichaM} /><${MapaM} />${E.dotaEst ? '' : html`<${SeguirM} />`}<${ObjetivoM} />
    <${ChatM} />${E.dotaEst ? '' : html`<${AccionesM} />`}<${DockM} /><${Rastreo} /><${Difusion} /><${Ganancias} /><${SubioNivel} />
  </div>`;
}
// van afuera del HUD (que es position:fixed y arma su propio z-index): arriba de todas las ventanas
export function EmergentesModernos() {
  return html`<${MenuItem} /><${Confirmar} />`;
}

// ------------------------------------------------------------------ el menu del objeto y confirmar
// item.lua CreateItemCommandWnd (49600): Use / Move / Divide into piles / Throw away; Throw away abre 50010
// "Are you sure?" (OnCreateDestroyItem). Lo armamos en HTML: Use, Equip, Split (si es una pila), Store (con el
// deposito abierto), Sell (con una tienda), Trade (con un comercio) y Throw away.
export function menuItem(ev, k, cont = 'bolsa') {
  ev.preventDefault();
  const lista = cont === 'bolsa' ? (E.bolsa.bolsa || []) : (E.bolsa[cont] || []);
  const it = lista[k];
  if (!it) return;
  tip(null);
  E.menuItem = { x: ev.clientX, y: ev.clientY, k, cont, it };
  avisar();
}
export function tirarItem(k, cont = 'bolsa') {
  const lista = cont === 'bolsa' ? (E.bolsa.bolsa || []) : (E.bolsa[cont] || []);
  const it = lista[k];
  if (!it) return;
  E.confirmar = {
    titulo: 'Throw away', it,
    texto: html`Are you sure you want to throw away <b>${it.nombre}</b>${it.cant > 1 ? ` x${it.cant}` : ''}? It will be destroyed.`,
    si: 'Throw away', peligro: true,
    hacer: () => mandar({ t: 'tirar', k, cont }),
  };
  avisar();
}
function MenuItem() {
  const mi = E.menuItem;
  const ref = useRef();
  useLayoutEffect(() => {
    const el = ref.current; if (!el || !mi) return;
    const r = el.getBoundingClientRect();
    el.style.left = `${Math.max(4, Math.min(innerWidth - r.width - 4, mi.x))}px`;
    el.style.top = `${Math.max(4, Math.min(innerHeight - r.height - 4, mi.y))}px`;
  });
  useEffect(() => {
    if (!mi) return undefined;
    const fuera = (ev) => { if (ref.current && !ref.current.contains(ev.target)) { E.menuItem = null; avisar(); } };
    const t = setTimeout(() => addEventListener('mousedown', fuera), 0);
    return () => { clearTimeout(t); removeEventListener('mousedown', fuera); };
  }, [mi]);
  if (!mi) return null;
  const { k, cont, it } = mi;
  const cerrar = (f) => () => { E.menuItem = null; f && f(); avisar(); };
  const enBolsa = cont === 'bolsa';
  const ops = [];
  if (enBolsa && E.tienda) ops.push(['Sell', () => mandar({ t: 'vender', k })]);
  else if (enBolsa && E.comercio) ops.push(['Put in trade', () => ponerEnComercio(k)]);
  else if (enBolsa && E.banco) ops.push(['Store in bank', () => guardarEnBanco(k)]);
  ops.push([it.ranura ? 'Equip' : 'Use', () => (enBolsa ? usarDeBolsa(k) : mandar({ t: 'usar', k, cont }))]);
  if (enBolsa && (it.cant || 1) > 1) ops.push(['Split stack…', () => partir(k, it)]);
  if (enBolsa && it.ranura === undefined && !E.tienda && E.ajustes.pociones) {
    // nada: las pociones se arrastran a la barra
  }
  return html`<div class="m-menu" ref=${ref} style=${`left:${mi.x}px;top:${mi.y}px`} onContextMenu=${(ev) => ev.preventDefault()}>
    <div class="cab">${it.nombre}${it.cant > 1 ? html` <span class="tenue">x${it.cant}</span>` : ''}</div>
    ${ops.map(([t, f]) => html`<button onClick=${cerrar(f)}>${t}</button>`)}
    <button class="peligro" onClick=${cerrar(() => tirarItem(k, cont))}>Throw away</button>
  </div>`;
}
// Split: la ventana 3701 (CreateSplitItemWnd) pide cuantos y el exe pone la pila nueva en una casilla vacia
function partir(k, it) {
  const libre = (E.bolsa.bolsa || []).findIndex((x) => !x);
  if (libre < 0) return aviso('Your backpack is full.', 'malo');
  E.confirmar = {
    titulo: 'Split stack', it, numero: Math.floor((it.cant || 2) / 2), max: (it.cant || 2) - 1,
    texto: 'How many do you want to move to a new slot?', si: 'Split',
    hacer: (n) => mandar({ t: 'mover_item', de: k, a: libre, cde: 'bolsa', ca: 'bolsa', n }),
  };
  avisar();
}
function Confirmar() {
  const c = E.confirmar;
  const [n, setN] = useState(1);
  const [txt, setTxt] = useState('');
  useEffect(() => { if (c && c.numero != null) setN(c.numero); if (c && c.texto0 != null) setTxt(c.texto0); }, [c]);
  useEffect(() => {
    if (!c) return undefined;
    const k = (ev) => { if (ev.key === 'Escape') no(); else if (ev.key === 'Enter') si(); };
    addEventListener('keydown', k); return () => removeEventListener('keydown', k);
  });
  if (!c) return null;
  function no() { E.confirmar = null; if (c.no) c.no(); avisar(); }
  function si() { E.confirmar = null; c.hacer(c.numero != null ? Math.max(1, Math.min(c.max, +n || 1)) : c.texto0 != null ? txt.trim() : undefined); avisar(); }
  return html`<div class="m-velo" onMouseDown=${no}></div>
    <div class="m-confirmar" style=${`left:${innerWidth / 2 - 150}px;top:${innerHeight / 2 - 90}px`}>
      <div class="t">${c.titulo}</div>
      ${c.it ? html`<div class="item"><div class="ranura" style="width:44px;height:44px"><img src=${iconoItem(c.it.icono)} /></div>
        <div>${c.texto}</div></div>` : html`<div style="margin:6px 0 10px">${c.texto}</div>`}
      ${c.numero != null ? html`<div class="fila"><input type="range" min="1" max=${c.max} value=${n} onInput=${(e) => setN(+e.target.value)} style="flex:1" />
        <input type="number" min="1" max=${c.max} value=${n} onInput=${(e) => setN(+e.target.value)} /></div>` : ''}
      ${c.texto0 != null ? html`<div class="fila"><input style="flex:1" autofocus maxLength=${c.maxLargo || 16} placeholder=${c.ayuda || ''} value=${txt}
        onInput=${(e) => setTxt(e.target.value)} onKeyDown=${(e) => { e.stopPropagation(); if (e.key === 'Enter') si(); else if (e.key === 'Escape') no(); }} /></div>` : ''}
      <div class="botones"><button class="secundario" onClick=${no}>Cancel</button>
        <button class=${c.peligro ? 'peligro' : 'principal'} onClick=${si}>${c.si || 'OK'}</button></div>
    </div>`;
}

// ------------------------------------------------------------------ la mochila
function usarDeBolsa(k) {
  if (clicRefuerzo({ cont: 'bolsa', k })) return;
  const it = (E.bolsa.bolsa || [])[k];
  if (it && (it.refuerzo || it.cursor) && !E.comercio && !E.tienda) return it.refuerzo ? empezarRefuerzo(k) : empezarCursor(k, it.cursor);
  if (E.descompWnd && ponerEnDescomp(k)) return undefined;
  if (E.puestoWnd && ponerEnPuesto(k)) return undefined;
  if ((E.renacer || E.crianza) && ponerEnMascotasAv(k)) return undefined;
  return E.comercio ? ponerEnComercio(k) : E.tienda ? mandar({ t: 'vender', k }) : usarItem(k);
}
const PEST = [['bolsa', 'Bag', 'Backpack'], ['pd', 'PD', 'Dress up (fashion only)'], ['pd2', 'PD 2', 'Dress up 2 (fashion only)']];
export function BolsaM() {
  const b = E.bolsa;
  const pest = E.bolsaPest || 0;
  const cont = PEST[pest][0];
  const lista = (cont === 'bolsa' ? b.bolsa : b[cont]) || [];
  const [sobre, setSobre] = useState(-1);
  const [tacho, setTacho] = useState(false);
  const soltar = (k) => (ev) => {
    ev.preventDefault(); setSobre(-1);
    const s = ev.dataTransfer.getData('text/x-slot'), bk = ev.dataTransfer.getData('text/x-banco'), ml = ev.dataTransfer.getData('text/x-mall'),
      pd = ev.dataTransfer.getData('text/x-pd');
    if (cont === 'bolsa' && bk !== '') mandar({ t: 'banco', accion: 'sacar', b: +bk, a: k });
    else if (cont === 'bolsa' && ml !== '') mandar({ t: 'mall_sacar', k: +ml, a: k });
    else if (s !== '') { if (cont !== 'bolsa' || +s !== k) mandar({ t: 'mover_item', de: +s, a: k, cde: 'bolsa', ca: cont }); }
    else if (pd !== '') { const [c0, k0] = pd.split(':'); if (c0 !== cont || +k0 !== k) mandar({ t: 'mover_item', de: +k0, a: k, cde: c0, ca: cont }); }
  };
  const alTacho = (ev) => {
    ev.preventDefault(); setTacho(false);
    const s = ev.dataTransfer.getData('text/x-slot'), pd = ev.dataTransfer.getData('text/x-pd');
    if (s !== '') tirarItem(+s, 'bolsa');
    else if (pd !== '') { const [c0, k0] = pd.split(':'); tirarItem(+k0, c0); }
  };
  const abiertas = b.pd2_abiertas || [0, 0, 0, 0];
  const peso = b.peso;
  const lleno = peso && peso[0] >= peso[1];
  const usadas = lista.filter(Boolean).length;
  return html`<${Ventana} id="bolsa" titulo=${`Backpack  ·  ${usadas} / ${lista.length}`} ancho=${290} x0=${innerWidth - 320} y0=${140}>
    <div class="m-pestanas">${PEST.map(([, n, t], i) => html`<button class=${pest === i ? 'activa' : ''} title=${t}
      onClick=${() => { E.bolsaPest = i; avisar(); }}>${n}</button>`)}</div>
    <div class="m-grilla">${lista.map((it, k) => {
      const cerrada = cont === 'pd2' && k % 25 >= abiertas[Math.floor(k / 25)];
      if (cerrada) return html`<div class="m-casilla cerrada" title="Use a PD Expansion key to open this slot"></div>`;
      const dur = tinteDur(it);
      return html`<div class=${'m-casilla' + (sobre === k ? ' sobre' : '')}
          onDragOver=${(ev) => { ev.preventDefault(); if (sobre !== k) setSobre(k); }} onDragLeave=${() => setSobre(-1)} onDrop=${soltar(k)}>
        ${it ? html`<div class="m-item" draggable="true"
          onContextMenu=${(ev) => { if (E.objCursor) { ev.preventDefault(); return cancelarRefuerzo(); } menuItem(ev, k, cont); }}
          onClick=${(ev) => (ev.shiftKey && enlazarItem(it) ? null : cont === 'bolsa' ? usarDeBolsa(k) : mandar({ t: 'usar', k, cont }))}
          onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-item', String(it.id));
            ev.dataTransfer.setData(cont === 'bolsa' ? 'text/x-slot' : 'text/x-pd', cont === 'bolsa' ? String(k) : `${cont}:${k}`);
            const img = ev.currentTarget.querySelector('img'); if (img) ev.dataTransfer.setDragImage(img, 18, 18); tip(null); }}
          onMouseMove=${(ev) => tip(ev, tipItem(it))} onMouseLeave=${() => tip(null)}>
          <img src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
          ${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}</div>` : ''}
        ${dur ? html`<div class="dur" style=${`background:${dur}`}></div>` : ''}
      </div>`;
    })}</div>
    <div class="m-bolsa-pie">
      <span class="m-plata" title="Silver"><i></i>${(E.barras.oro ?? b.oro ?? 0).toLocaleString('en-US')}</span>
      ${peso ? html`<div class=${'m-peso' + (lleno ? ' lleno' : '')} title=${`Weight: ${peso[0].toLocaleString('en-US')} / ${peso[1].toLocaleString('en-US')}`}>
        <${BarraM} v=${peso[0]} max=${Math.max(1, peso[1])} clase="peso" chica izq="Weight" der=${`${Math.round((100 * peso[0]) / Math.max(1, peso[1]))}%`} /></div>` : html`<span style="flex:1"></span>`}
    </div>
    <div class="m-bolsa-botones">
      <button class=${'secundario m-tacho' + (tacho ? ' sobre' : '')} title="Drag an item here to throw it away"
        onDragOver=${(ev) => { ev.preventDefault(); setTacho(true); }} onDragLeave=${() => setTacho(false)} onDrop=${alTacho}
        onClick=${() => aviso('Drag an item onto the bin (or right click it) to throw it away.', 'sistema')}>🗑</button>
      <button class="secundario" title=${`Trade with a player (${nombreTecla(tecla('comercio'))})`} onClick=${invitarComercio}>Trade</button>
      <button class="secundario" title="Set up a stall" onClick=${abrirPuesto}>Stall</button>
      ${E.banco ? html`<button class="secundario" title="Store silver in the bank" onClick=${() => plataBanco('guardar')}>Deposit</button>` : ''}
    </div>
    <div class="m-ayuda-bolsa">Click: use / equip · Right click: options · Drag to the bin: throw away</div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ opciones
export function OpcionesM() {
  const a = E.ajustes;
  const poner = (k, v) => { a[k] = v; guardarAjustes(); aplicarTema(); avisar(); };
  const pag = E.opcionesPag || 0, setPag = (i) => { E.opcionesPag = i; avisar(); };
  return html`<${Ventana} id="opciones" titulo="Options" ancho=${pag ? 440 : 360}>
    <div class="m-pestanas">${['General', 'Controls'].map((n, i) => html`<button class=${pag === i ? 'activa' : ''} onClick=${() => setPag(i)}>${n}</button>`)}</div>
    ${pag ? html`<${Controles} />` : html`<div class="m-opciones">
      ${MUNDO.propio ? '' : html`<h4>Interface</h4>
      <div class="seg"><button class=${esModerno() ? 'activo' : 'secundario'} onClick=${() => poner('estilo', 'moderno')}>Modern</button>
        <button class=${!esModerno() ? 'activo' : 'secundario'} onClick=${() => poner('estilo', 'clasico')}>Classic (original windows)</button></div>`}
      ${esModerno() ? html`<h4>Window color</h4>
      <div class="m-temas">${TEMAS.map(([id, n, p, c, borde, acento]) => html`<button class=${'m-tema' + ((a.tema || 'oceano') === id ? ' elegido' : '')}
          onClick=${() => poner('tema', id)}>
        <span class="muestra" style=${`background:linear-gradient(rgb(${c}),rgb(${p}));border-color:${borde}`}><i style=${`background:${acento}`}></i></span>${n}</button>`)}</div>
      <label class="fila" title="Blurs the map behind the panels (costs some frames per second)"><input type="checkbox" checked=${!!a.vidrio}
        onChange=${(e) => poner('vidrio', e.target.checked)} /> Glass effect (blur behind panels)</label>
      <button class="secundario chico" onClick=${() => { for (const k of Object.keys(E.ventanas)) if (k.startsWith('m_')) { E.ventanas[k].x = undefined; E.ventanas[k].y = undefined; } guardarAjustes(); avisar(); }}>Reset HUD positions</button>` : ''}
      <h4>Sound</h4>
      <label class="fila">Music <input type="range" min="0" max="1" step="0.05" value=${a.musica ?? 0.35} style="flex:1"
        onInput=${(e) => poner('musica', +e.target.value)} /></label>
      <label class="fila"><input type="checkbox" checked=${a.sonido !== false} onChange=${(e) => poner('sonido', e.target.checked)} /> Sound effects</label>
      <h4>Game</h4>
      <label class="fila"><input type="checkbox" checked=${a.nombres !== false} onChange=${(e) => poner('nombres', e.target.checked)} /> Show names</label>
      <h4>Graphics</h4>
      <label class="fila" title="Soft depth of field at the top and bottom of the screen, bloom on lights, richer colors and a vignette">
        <input type="checkbox" checked=${a.hd2d !== false} onChange=${(e) => poner('hd2d', e.target.checked)} /> HD-2D filter</label>
      ${a.hd2d !== false ? html`<label class="fila">Strength <input type="range" min="0.3" max="1.5" step="0.1" value=${a.hd2dFuerza ?? 1} style="flex:1"
        onInput=${(e) => poner('hd2dFuerza', +e.target.value)} /></label>
      <label class="fila"><input type="checkbox" checked=${a.hd2dDof !== false} onChange=${(e) => poner('hd2dDof', e.target.checked)} /> Depth of field (blur top and bottom)</label>` : ''}
      <label class="fila" title="Draws the game at the full resolution of Retina / HiDPI screens: sharper names, but 4x the pixels per frame">
        <input type="checkbox" checked=${!!a.hidpi} onChange=${(e) => poner('hidpi', e.target.checked)} /> HiDPI rendering (sharper, slower)</label>
      <div class="fila"><button class="secundario chico" onClick=${() => abrir('ayuda', true)}>Game Guide</button></div>
    </div>`}
  </${Ventana}>`;
}

// Options > Controls: presets y reasignar cada accion (clic en la tecla, despues apretar la nueva; Esc cancela,
// Backspace la deja sin tecla). Las que comparten tecla se marcan en rojo: gana la primera de la lista.
function Controles() {
  const [esperando, setEsperando] = useState(null);
  useEffect(() => {
    if (!esperando) return;
    E.capturandoTecla = true;
    const k = (ev) => {
      ev.preventDefault(); ev.stopPropagation();
      if (ev.code === 'Escape') { setEsperando(null); return; }
      if (ev.code === 'Backspace') { ponerTecla(esperando, ''); setEsperando(null); return; }
      const c = comboDe(ev);
      if (!c) return;                                     // solo Alt / Shift: esperar la tecla
      ponerTecla(esperando, c); setEsperando(null);
    };
    addEventListener('keydown', k, true);
    return () => { removeEventListener('keydown', k, true); E.capturandoTecla = false; };
  }, [esperando]);
  const ch = choques();
  const fila = ([id, nombre]) => html`<div class=${'m-tecla-fila' + (ch.has(id) ? ' choque' : '')}>
    <span>${nombre}</span>
    <button class=${'m-tecla' + (esperando === id ? ' esperando' : '')} title="Click, then press the new key (Esc cancels, Backspace clears)"
      onClick=${() => setEsperando(esperando === id ? null : id)}>${esperando === id ? 'Press a key…' : nombreTecla(tecla(id))}</button></div>`;
  return html`<div class="m-opciones m-controles">
    <h4>Preset</h4>
    <div class="seg">${Object.entries(PRESETS).map(([p, n]) => html`<button class=${preset() === p && !Object.keys(E.ajustes.teclas || {}).length ? 'activo' : 'secundario'}
      onClick=${() => ponerPreset(p)}>${n}</button>`)}</div>
    <p class="tenue">Letters: a single key opens each window (B, S, C…). Original: Alt + letter, like the original game.
      F1–F12 always use the skill bar and Alt + 1…0 plays an emote. Click a key below, then press the new one
      (Esc cancels, Backspace clears it).</p>
    ${ch.size ? html`<p class="m-aviso-choque">Some actions share a key (in red): only the first one will work.</p>` : ''}
    ${GRUPOS_TECLAS.map((g) => html`<h4>${g === 'Character' || g === 'World' || g === 'Social' || g === 'Items' ? `Windows · ${g}` : g}</h4>
      <div class="m-teclas">${ACCIONES.filter((x) => x[4] === g).map(fila)}</div>`)}
    <div class="fila"><button class="secundario chico" onClick=${() => ponerPreset(preset())}>Reset to preset</button></div>
  </div>`;
}

// Angel Name Change Book (usar.py -> 'renombrar'): pide el nombre nuevo
al('renombrar', (m) => {
  const it = (E.bolsa.bolsa || [])[m.k];
  E.confirmar = { titulo: 'Change your name', it, texto: 'Your character will be known by this new name. The book is used up.',
    texto0: '', ayuda: '3-16 letters, numbers or _', si: 'Rename', hacer: (nombre) => { if (nombre) mandar({ t: 'renombrar', k: m.k, nombre }); } };
});
al('renombrado', (m) => { const e = E.ents.get(m.id); if (e) e.nombre = m.nombre; if (m.id === E.yo && E.ficha) E.ficha.nombre = m.nombre; });
