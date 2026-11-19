// Las habilidades: elegir clase al crear, la ventana (K), la barra rapida
// (1..0), los buffs y la barra de casteo. Los datos los arma el servidor
// (habilidades.py): mensaje 'habilidades' y 'cd'.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, abrir, aviso } from './state.js';
import { mandar, al } from './network.js';
import { VER } from './graphics.js';
import { casillaRaton, bajoRaton } from './scene.js';
import { Ventana, Texto, tip } from './ui.js';

const html = htm.bind(h);
export const iconoHab = (id) => `/api/icono_skill/${id}.png?v=${VER}`;
// si un icono no carga se reintenta una vez (en la Mac el servidor lo arma la primera vez que se
// pide y puede tardar); si vuelve a fallar se esconde y queda la sigla
const ocultarRoto = (ev) => {
  const img = ev.target;
  if (!img.dataset.reintento) {
    img.dataset.reintento = '1';
    const src = img.src;
    setTimeout(() => { img.src = src + (src.includes('?') ? '&' : '?') + 'r=1'; }, 1500);
    return;
  }
  img.style.visibility = 'hidden';
};
// si el icono no carga (copia sin los paks) queda la sigla debajo
const sigla = (n) => String(n || '').split(/\s+/).map((w) => w[0]).join('').slice(0, 3).toUpperCase();

E.hab = null;            // el ultimo 'habilidades'
E.cds = {};              // grupo -> { fin, ms }
// todas las casillas del mensaje, por grupo
function todas(m) {
  const out = [];
  const a = m.activa || {}, p = m.pasiva || {}, s = m.segunda || {}, sec = m.secretos || {};
  for (const l of [a.universal, a.clase, a.misterios, p.universal, p.rama1, p.rama2, p.misterios, s.activas, s.pasivas, sec.activos, sec.pasivos])
    for (const x of l || []) if (x) out.push(x);
  return out;
}
let porGrupo = new Map();
al('habilidades', (m) => {
  E.hab = m;
  porGrupo = new Map(todas(m).map((x) => [x.grupo, x]));
  E.hechizos = [...porGrupo.values()].map((x) => ({ id: x.hz, nombre: x.nombre }));   // la barra de casteo (scene.js)
  avisar();
});
al('cd', (m) => { E.cds[m.grupo] = { fin: performance.now() + m.ms, ms: m.ms }; avisar(); });
// un objeto que se usa sobre una habilidad (使用目標 技能): se elige en la ventana
al('elegir_habilidad', (m) => { E.eligiendoItem = m; abrir('habilidades', true); aviso(m.texto || 'Choose a skill.', 'sistema'); avisar(); });
al('gasolinera', () => { abrir('habilidades', true); E.gasolinera = { puntos: 0 }; avisar(); });

// el grupo aprendido cuyo hechizo actual es hz (Auto-PB)
export function grupoDeHechizo(hz) {
  for (const [g, x] of porGrupo) if (x.hz === hz && x.nivel) return g;
  return null;
}
export function infoGrupo(g) {
  return g == null ? null : porGrupo.get(g) || null;
}

// ------------------------------------------------------------------ lanzar
function monstruoCercano(r) {
  const yo = E.ents.get(E.yo); if (!yo) return null;
  let mejor = null, dm = r;
  for (const e of E.ents.values()) {
    if (e.tipo !== 'monstruo' || e.muerto) continue;
    const d = Math.hypot(e.x - yo.x, e.y - yo.y);
    if (d <= dm) { mejor = e; dm = d; }
  }
  return mejor;
}
export function lanzar(g, destino) {
  const x = infoGrupo(g);
  if (!x || !x.nivel) return;
  if (x.pasiva) return;
  const cd = E.cds[g];
  if (cd && cd.fin > performance.now()) { aviso('That skill is not ready yet.', 'malo'); return; }
  const m = { t: 'lanzar', grupo: g };
  if (x.suelo) {
    const c = casillaRaton(); m.x = Math.round(c.x * 10) / 10; m.y = Math.round(c.y * 10) / 10;
  } else if (x.objetivo === '角色') {
    const sobre = bajoRaton();
    const o = E.objetivo && E.ents.get(E.objetivo);
    if (x.ataque) {
      let t = o && o.tipo === 'monstruo' && !o.muerto ? o : sobre && sobre.tipo === 'monstruo' && !sobre.muerto ? sobre : null;
      if (!t) t = monstruoCercano(Math.max(8, (x.rango || 1) + 4));   // (nuestro) sin objetivo: el mas cercano a tiro
      if (t) { m.id = t.id; E.objetivo = t.id; }
    } else if (sobre && sobre.tipo === 'jugador') m.id = sobre.id;
    else if (o && o.tipo === 'jugador' && !o.muerto) m.id = o.id;     // el companero elegido en su marco
  } else if (x.objetivo === '只有寵物') {     // Pet Breeding: la mascota propia (la del Auto-PB o la elegida)
    const yo = E.mascotas && E.mascotas.lista;
    const t = destino ?? (yo && (yo.find((p) => p.uid === E.mascotaSel) || yo[0] || {}).id);
    if (t) m.id = t;
  } else if (x.objetivo === '屍體') {         // Revival: el jugador caido bajo el raton o el elegido
    const sobre = bajoRaton();
    const o = E.objetivo && E.ents.get(E.objetivo);
    const t = sobre && sobre.tipo === 'jugador' && sobre.muerto ? sobre : o && o.tipo === 'jugador' && o.muerto ? o : null;
    if (t) m.id = t.id;
  }
  mandar(m);
}

// ------------------------------------------------------------------ elegir clase
export function ElegirClase({ clase, setClase }) {
  const lista = E.iniciales || [];
  const sel = lista.find((c) => c.id === clase);
  return html`<div class="clases">
    <div class="clases-botones">${lista.map((c) => html`<button class=${c.id === clase ? '' : 'secundario'} onClick=${() => setClase(c.id)}>${c.nombre}</button>`)}</div>
    ${sel ? html`<div class="clase-info">
      <div class="clase-desc"><${Texto} t=${sel.descripcion} /></div>
      <div class="tenue">Starts with: ${sel.arma.join(', ')}${sel.arma.length ? ' · ' : ''}${sel.habilidades.join(', ')}</div>
    </div>` : html`<div class="tenue">Choose a class.</div>`}
  </div>`;
}

// ------------------------------------------------------------------ ventana
// Como la del cliente (wnd06.xml, ventana 36000): pestanas Active / Passive
// (+ 2nd Job con clase avanzada); Active = Universal | la clase (8 + 1 + 8) |
// Mysteries; Passive = Universal | rama 1 | rama 2 | Mysteries. Cada casilla:
// icono, nivel y el boton + (OnClickMagicLevelUp).
const OBJETIVO = { 角色: 'Target', 自己: 'Self', 地面: 'Ground', 地面順發: 'Ground', 隊伍: 'Party' };
export function tipHab(x) {
  const s = x.sig;
  return html`<div class="tip-hab">
    <b class="tip-nombre">${x.nombre}</b> <span class="tenue">${x.nivel ? `Lv ${x.nivel} / ${x.max}` : 'Not learned'}</span>
    <div class="tenue">${x.secreta ? 'Secret · ' : ''}${x.pasiva ? 'Passive' : `${OBJETIVO[x.objetivo] || 'Active'}${x.rango ? ` · range ${x.rango}` : ''}${x.area ? ` · area ${x.area}` : ''}`}</div>
    ${!x.pasiva && x.mp ? html`<div>MP <b>${x.mp}${x.mp_pct ? '%' : ''}</b>${x.cd ? html` · cooldown <b>${(x.cd / 1000).toFixed(1)} s</b>` : ''}${x.cast ? html` · cast <b>${(x.cast / 1000).toFixed(1)} s</b>` : ''}</div>` : ''}
    ${x.duracion > 0 ? html`<div>Lasts <b>${x.duracion >= 60 ? `${Math.round(x.duracion / 60)} min` : `${x.duracion} s`}</b></div>` : ''}
    ${x.arma && x.arma.length ? html`<div class="tenue">Needs ${x.arma.join(' or ')}</div>` : ''}
    ${x.desc ? html`<div class="tip-desc"><${Texto} t=${x.desc} /></div>` : ''}
    ${s ? html`<div class="tip-sig">Next: <b>${s.nombre}</b> · Lv ${s.req}
      ${s.tipo === 'exp' ? html` · ${s.costo.toLocaleString()} Skill EXP` : s.tipo === 'pts' ? html` · ${s.costo} Skill Point${s.costo > 1 ? 's' : ''}`
        : s.tipo === 'libro' ? ' · from a skill book' : s.tipo === 'clase' ? ' · comes with your class' : ''}</div>` : ''}
  </div>`;
}

// una casilla con su habilidad (x) o vacia
function Casilla({ x, mist, bloqueo }) {
  const elegible = x && !x.pasiva && x.nivel > 0 && (!x.secreta || mist);
  const soltar = mist ? (ev) => {
    ev.preventDefault();
    const g = +ev.dataTransfer.getData('text/x-secreto');
    if (g) mandar({ t: 'misterio', pasivo: mist.pasivo, k: mist.k, grupo: g });
  } : null;
  const clic = () => {
    if (E.eligiendoItem && x) {          // Wash Some Crystals: la pasiva que se baja
      mandar({ t: 'usar', k: E.eligiendoItem.k, grupo: x.grupo }); E.eligiendoItem = null; avisar(); return;
    }
    if (mist && E.eligiendoSecreto != null) {
      mandar({ t: 'misterio', pasivo: mist.pasivo, k: mist.k, grupo: E.eligiendoSecreto }); E.eligiendoSecreto = null; avisar(); return;
    }
    if (elegible) { E.eligiendo = E.eligiendo === x.grupo ? null : x.grupo; avisar(); }
  };
  return html`<div class="hab-casilla">
    <div class=${'ranura chica' + (x && !x.nivel ? ' sin' : '') + (x && E.eligiendo === x.grupo ? ' elegida' : '') + (mist ? ' mist' : '') + (bloqueo ? ' bloq' : '')}
      draggable=${!!elegible}
      onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-grupo', String(x.grupo)); tip(null); }}
      onDragOver=${soltar ? (ev) => ev.preventDefault() : null} onDrop=${soltar}
      onClick=${clic} onDblClick=${() => elegible && lanzar(x.grupo)}
      onContextMenu=${(ev) => { ev.preventDefault(); if (mist && x) mandar({ t: 'misterio', pasivo: mist.pasivo, k: mist.k, grupo: null }); }}
      onMouseMove=${(ev) => tip(ev, x ? tipHab(x) : bloqueo ? html`<div>Opens at character level ${bloqueo}</div>` : mist ? html`<div class="tenue">Empty Mysteries slot: put a secret skill here.</div>` : null)}
      onMouseLeave=${() => tip(null)}>
      ${x ? html`<span class="abbr">${sigla(x.nombre)}</span><img src=${iconoHab(x.icono)} onError=${ocultarRoto} />` : bloqueo ? html`<span class="abbr">${bloqueo}</span>` : ''}
      ${x && x.nivel ? html`<span class="nv">${x.nivel}</span>` : ''}
    </div>
    ${x && x.sig && x.sig.puede ? html`<button class="mas" title=${`Upgrade: ${x.sig.tipo === 'exp' ? `${x.sig.costo.toLocaleString()} Skill EXP` : `${x.sig.costo} Skill Point`}`}
      onClick=${() => mandar({ t: 'subir_hab', grupo: x.grupo })}>+</button>` : ''}
  </div>`;
}
const Columna = ({ lista, mist, niveles }) => html`<div class="hab-col">${(lista || []).map((x, k) =>
  html`<${Casilla} x=${x} mist=${mist ? { pasivo: mist === 'p', k } : null}
    bloqueo=${niveles && (E.barras.nivel || 1) < niveles[k] ? niveles[k] : 0} />`)}</div>`;

function ListaSecretos({ pasivos }) {
  const d = E.hab;
  const lista = ((d.secretos || {})[pasivos ? 'pasivos' : 'activos']) || [];
  return html`<div class="hab-secretos">
    <div class="tenue">${pasivos ? 'Passive' : 'Active'} secret skills you know — drag one to a Mysteries slot (or click it, then a slot).</div>
    ${lista.length ? '' : html`<div class="tenue">None yet. Secret skills come from secret scrolls.</div>`}
    <div class="hab-grilla">${lista.map((x) => html`<div class="hab-casilla">
      <div class=${'ranura chica' + (E.eligiendoSecreto === x.grupo ? ' elegida' : '')} draggable="true"
        onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-secreto', String(x.grupo)); tip(null); }}
        onClick=${() => { E.eligiendoSecreto = E.eligiendoSecreto === x.grupo ? null : x.grupo; avisar(); }}
        onMouseMove=${(ev) => tip(ev, tipHab(x))} onMouseLeave=${() => tip(null)}>
        <span class="abbr">${sigla(x.nombre)}</span><img src=${iconoHab(x.icono)} onError=${ocultarRoto} /><span class="nv">${x.nivel}</span></div>
      ${x.sig && x.sig.puede ? html`<button class="mas" onClick=${() => mandar({ t: 'subir_hab', grupo: x.grupo })}>+</button>` : ''}
    </div>`)}</div>
  </div>`;
}

function Gasolinera() {
  const d = E.hab, g = E.gasolinera;
  const max = Math.max(0, (d.gasolinera.max || 0) - d.exp);
  const n = Math.min(g.puntos, max);
  return html`<div class="hab-gasolinera">
    <b>Skill experience station</b>
    <div class="tenue">Every ${d.gasolinera.precio} coins add 1 skill experience point, up to 70% of your limit (${d.gasolinera.max.toLocaleString()}).</div>
    <input type="range" min="0" max=${max} value=${n} onInput=${(ev) => { g.puntos = +ev.target.value; avisar(); }} />
    <div class="fila entre"><span>+${n.toLocaleString()} EXP</span><span class="oro">${(n * d.gasolinera.precio).toLocaleString()} coins</span></div>
    <div class="fila"><button class="chico" disabled=${!n} onClick=${() => { mandar({ t: 'gasolinera', puntos: n }); E.gasolinera = null; avisar(); }}>Add</button>
      <button class="chico secundario" onClick=${() => { E.gasolinera = null; avisar(); }}>Close</button></div>
  </div>`;
}

export function VentanaHabilidades() {
  const d = E.hab;
  const v = E.ventanas.habilidades || {};
  if (!d || !d.activa) return html`<${Ventana} id="habilidades" titulo="Skill" ancho=${330}><div class="tenue">Loading…</div></${Ventana}>`;
  const pest = v.pestana === 'p' ? 'p' : v.pestana === 's' && d.segunda ? 's' : 'a';
  const pct = Math.min(100, (100 * d.exp) / Math.max(1, d.tope));
  const cambiar = (x) => { v.pestana = x; v.lista = null; avisar(); };
  const xp = html`<div class="hab-cab"><span>Skill XP</span>
    <div class="barra exp hab-exp" title="Skill experience: you get it by defeating monsters, up to the limit of your level.">
      <div style=${`width:${pct}%`}></div><span>${d.exp.toLocaleString()} / ${d.tope.toLocaleString()}</span></div></div>`;
  const a = d.activa, p = d.pasiva;
  let cuerpo;
  if (pest === 'a') {
    const cl = a.clase || [];
    cuerpo = html`${xp}
      <div class="hab-tabla">
        <div class="hab-tit"><span>Universal</span><span class="doble">${d.nombre_clase}</span><span>Mysteries</span></div>
        <div class="hab-cols"><${Columna} lista=${a.universal} /><${Columna} lista=${cl.slice(0, 8)} /><${Columna} lista=${cl.slice(9, 17)} />
          <${Columna} lista=${a.misterios} mist="a" /></div>
        ${cl[8] ? html`<div class="hab-abajo"><${Casilla} x=${cl[8]} /></div>` : ''}
      </div>`;
  } else if (pest === 'p') {
    cuerpo = html`<div class="hab-cab"><span>Skill points</span><b class="oro">${d.puntos}</b></div>
      <div class="hab-tabla">
        <div class="hab-tit">${p.titulos.map((t) => html`<span>${t}</span>`)}<span>Mysteries</span></div>
        <div class="hab-cols"><${Columna} lista=${p.universal} /><${Columna} lista=${p.rama1} /><${Columna} lista=${p.rama2} />
          <${Columna} lista=${p.misterios} mist="p" niveles=${p.misterios_nivel} /></div>
      </div>`;
  } else {
    const s = d.segunda;
    cuerpo = html`${xp}
      <div class="hab-tit"><span class="todo">${s.nombre}</span></div>
      <div class="hab-segunda">${s.activas.map((x) => html`<${Casilla} x=${x} />`)}</div>`;
  }
  const lista = v.lista;
  return html`<${Ventana} id="habilidades" titulo="Skill" ancho=${lista ? 560 : 330} x0=${innerWidth / 2 - 165} y0=${60}>
    <div class="pestanas">
      <button class=${'pestana' + (pest === 'a' ? ' activa' : '')} onClick=${() => cambiar('a')}>Active</button>
      <button class=${'pestana' + (pest === 'p' ? ' activa' : '')} onClick=${() => cambiar('p')}>Passive</button>
      ${d.segunda ? html`<button class=${'pestana' + (pest === 's' ? ' activa' : '')} onClick=${() => cambiar('s')}>2nd Job</button>` : ''}
    </div>
    <div class="hab-cuerpo"><div class="hab-principal">${cuerpo}
      <div class="fila hab-botones">
        ${pest !== 's' ? html`<button class="chico secundario" onClick=${() => { v.lista = v.lista ? null : 'secretos'; avisar(); }}>List of mysteries</button>` : ''}
        ${pest === 's' || (pest === 'p' && d.segunda) ? html`<button class="chico secundario" onClick=${() => { v.lista = v.lista === 'segunda' ? null : 'segunda'; avisar(); }}>2nd Job passives</button>` : ''}
        <button class="chico secundario" title="Skill experience station" onClick=${() => { E.gasolinera = E.gasolinera ? null : { puntos: 0 }; avisar(); }}>Add skill XP</button>
      </div>
      ${E.gasolinera ? html`<${Gasolinera} />` : ''}
    </div>
    ${lista === 'secretos' ? html`<div class="hab-lateral"><b>${pest === 'p' ? 'Passive' : 'Active'} secret skills</b><${ListaSecretos} pasivos=${pest === 'p'} /></div>` : ''}
    ${lista === 'segunda' && d.segunda ? html`<div class="hab-lateral"><b>Second Job Passives</b>
      <div class="hab-grilla">${d.segunda.pasivas.map((x) => html`<${Casilla} x=${x} />`)}</div></div>` : ''}
    </div>
    <div class="tenue chico-txt">${pest === 'p' ? 'Passive skills work once learned; secrets only in a Mysteries slot.' : 'Drag a skill to the bar (or click it, then a slot). F1–F12 and the bar keys (Options → Controls) use it.'}</div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ barra rapida
// las 12 casillas de la barra (quickcmd.lua): F1..F12, y tambien 1..0, - y = (nuestro)
const TECLA = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '='];
const TECLA_F = ['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12'];
export function BarraRapida() {
  const d = E.hab;
  if (!d) return null;
  const ahora = performance.now();
  const poner = (k, g) => { mandar({ t: 'barra', k, grupo: g }); E.eligiendo = null; avisar(); };
  const pag = (E.paginaBarra || 0) * 12;
  return html`<div class="barra-rapida">${(d.barra || []).slice(pag, pag + 12).map((g, j) => {
    const k = pag + j;
    const x = infoGrupo(g);
    const cd = g != null && E.cds[g];
    const resta = cd ? Math.max(0, cd.fin - ahora) : 0;
    return html`<div class=${'ranura chica atajo' + (E.eligiendo != null ? ' destino' : '')}
      onClick=${() => (E.eligiendo != null ? poner(k, E.eligiendo) : g != null && lanzar(g))}
      onContextMenu=${(ev) => { ev.preventDefault(); if (g != null) poner(k, null); }}
      onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const gg = +ev.dataTransfer.getData('text/x-grupo'); if (gg) poner(k, gg); }}
      onMouseMove=${(ev) => x && tip(ev, tipHab(x))} onMouseLeave=${() => tip(null)}>
      ${x ? html`<span class="abbr">${sigla(x.nombre)}</span><img src=${iconoHab(x.icono)} onError=${ocultarRoto} />` : ''}
      ${resta > 0 ? html`<div class="cd" style=${`--p:${(100 * resta) / cd.ms}%`}><span>${resta >= 1000 ? Math.ceil(resta / 1000) : ''}</span></div>` : ''}
      <span class="tecla">${TECLA[j]}</span>
    </div>`;
  })}</div>`;
}
// la barra se redibuja sola mientras haya algo enfriandose
setInterval(() => { const a = performance.now(); if (Object.values(E.cds).some((c) => c.fin > a - 200)) avisar(); }, 150);

export function usarCasilla(j) {
  if (!E.hab) return false;
  const g = E.hab.barra[(E.paginaBarra || 0) * 12 + j];
  if (g != null) lanzar(g);
  return true;
}

// ------------------------------------------------------------------ buffs y casteo
export function Buffs() {
  const lista = (E.efectos || []).filter((b) => b.fin > performance.now());
  if (!lista.length) return null;
  return html`<div class="hud-buffs">${lista.map((b) => {
    const s = Math.max(0, Math.round((b.fin - performance.now()) / 1000));
    const fijo = s > 86400;            // las posturas y lo que no se va al morir (死亡不消失): sin tiempo
    const resta = fijo ? '' : s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s left` : `${s} s left`;
    return html`<div class="buff" onMouseMove=${(ev) => tip(ev, html`<div><b>${b.nombre}</b>${b.escudo != null ? html`<div style="color:#8fd3ff">Shield: ${b.escudo} damage left</div>` : ''}<div class="tenue">${resta}</div></div>`)}
      onMouseLeave=${() => tip(null)}><img src=${iconoHab(b.icono)} onError=${ocultarRoto} /><span>${fijo ? '' : s >= 60 ? `${Math.floor(s / 60)}m` : s}</span></div>`;
  })}</div>`;
}

export function Casteo() {
  const c = E.casteo;
  if (!c) return null;
  const p = (performance.now() - c.t0) / c.ms;
  if (p >= 1) { E.casteo = null; return null; }
  requestAnimationFrame(avisar);
  return html`<div class="casteo"><div class="barra mp"><div style=${`width:${p * 100}%`}></div><span>${c.nombre || 'Casting'}</span></div></div>`;
}
