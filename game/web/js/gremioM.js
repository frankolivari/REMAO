// El gremio en la interfaz moderna: los mismos datos y mensajes que la 572 (gremio.js), en cuatro pestañas:
//   Overview: emblema, nombre, fundador, nivel con la barra de reputacion, miembros, territorios, el boletin (editable
//     con el permiso) y los rangos con sus permisos (Bank / Silver / Invite, los mismos bits de la 579)
//   Members: la lista ordenable (nivel, nombre, clase, rango, contribucion, ratio, ultima conexion) con las acciones
//     sobre el elegido (Promote, Demote, Kick, Hand over) e invitar por nombre
//   Donate: lo que se puede donar por reputacion (guild_contrib), con la cantidad de cada cosa
//   Skills: las tres columnas (Community / Member / President) con sus niveles, y subir con los SP del gremio
import { h } from 'preact';
import { useState, useEffect } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar } from './network.js';
import { iconoItem, iconoSkill, iconoUI } from './graphics.js';
import { tip, Ventana } from './ui.js';
import { abrirAsedio } from './asedio.js';
import { P, yo, permite, haceCuanto, ratio, llenar, bajarSkill, logoGremio, subirLogo } from './gremio.js';

const html = htm.bind(h);
const fmt = (n) => (n ?? 0).toLocaleString('en-US');
const COLS = ['Community', 'Member', 'President'];
const limpiar = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').replace(/\\n/g, '\n');

function confirmar(titulo, texto, si, hacer) {
  E.confirmar = { titulo, texto, si, hacer: () => hacer() };
  avisar();
}

function General({ g, w }) {
  const editable = permite(P.UPDATE_BULLETIN);
  const txt = w.boletin ?? g.boletin ?? '';
  const pct = Math.min(100, (100 * (g.rep || 0)) / Math.max(1, g.rep_sig || 1));
  const bits = [[1, 'Bank', 'Take items out of the guild warehouse'], [2, 'Silver', 'Take silver out of the guild warehouse'], [4, 'Invite', 'Invite new members']];
  return html`<div class="gm-general">
    <div class="gm-ficha">
      <button class="gm-emblema" title=${permite(P.UPDATE_LOGO) ? 'Change the emblem' : ''} disabled=${!permite(P.UPDATE_LOGO)}
        onClick=${() => { w.logos = !w.logos; avisar(); }}><img src=${logoGremio(g)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></button>
      <div class="gm-datos"><div class="gm-nombre">${g.nombre}</div>
        <div class="tenue chico-txt">Founded by ${g.fundador || '—'}</div>
        <div class="gm-nivel"><span class="fm-chip">Lv ${g.nivel}</span>
          <div class="gm-barra" title=${`${fmt(g.rep)} / ${fmt(g.rep_sig)} reputation`}><i style=${`width:${pct}%`}></i></div>
          <small class="tenue">${fmt(g.rep)} / ${fmt(g.rep_sig)}</small></div>
        <div class="gm-cifras"><span><b>${g.n}</b> / ${g.max} members</span><span><b>${g.territorios || 0}</b> / 3 territories</span><span><b>${g.sp || 0}</b> skill points</span></div>
      </div>
    </div>
    ${w.logos ? html`<div class="gm-logos">${[...Array(12)].map((_, i) => html`<button class=${(g.logo || 1) === i + 1 ? 'activo' : 'secundario'}
        onClick=${() => { mandar({ t: 'gremio', ev: 17, b: i + 1 }); w.logos = false; avisar(); }}><img src=${iconoUI(801 + i)} /></button>`)}
        <button class=${g.logo ? 'secundario' : 'activo'} title="Upload your own PNG (up to 64 × 64 pixels, 24 KB)" onClick=${() => { subirLogo(); w.logos = false; avisar(); }}>Upload…</button></div>` : ''}
    <h5>Bulletin</h5>
    <textarea class="gm-boletin" maxLength="511" readOnly=${!editable} value=${txt} placeholder=${editable ? 'Write something for your guild…' : 'No bulletin yet.'}
      onInput=${(ev) => { w.boletin = ev.target.value; avisar(); }} onKeyDown=${(ev) => ev.stopPropagation()}></textarea>
    ${editable && w.boletin != null && w.boletin !== g.boletin ? html`<div class="sm-pie"><span class="espacio"></span>
      <button class="secundario chico" onClick=${() => { w.boletin = null; avisar(); }}>Discard</button>
      <button class="chico" onClick=${() => { mandar({ t: 'gremio', ev: 10, texto: w.boletin }); w.boletin = null; }}>Save bulletin</button></div>` : ''}
    <h5>Ranks and permissions</h5>
    <div class="gm-rangos">
      <div class="gm-rango cab"><span>Rank</span>${bits.map(([, n, t]) => html`<span title=${t}>${n}</span>`)}</div>
      ${[0, 1, 2, 3].map((r) => html`<div class="gm-rango">
        ${permite(P.SET_RANK_NAME) ? html`<input value=${(w.rangos && w.rangos[r]) ?? g.rangos[r]} maxLength="12"
            onInput=${(ev) => { (w.rangos ||= [])[r] = ev.target.value; }} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') { mandar({ t: 'gremio', ev: 9, a: r, texto: ev.target.value.slice(0, 12) }); ev.target.blur(); } }}
            onBlur=${(ev) => { if (ev.target.value !== g.rangos[r]) mandar({ t: 'gremio', ev: 9, a: r, texto: ev.target.value.slice(0, 12) }); }} />`
          : html`<b>${g.rangos[r]}</b>`}
        ${bits.map(([bit]) => {
          const on = !!(g.perm[r] & bit), puede = permite(P.CHANGE_PERM) && r > 0;
          return html`<span><input type="checkbox" checked=${on || r === 0} disabled=${!puede}
            onChange=${() => mandar({ t: 'gremio', ev: 8, a: r, b: on ? g.perm[r] & ~bit : g.perm[r] | bit })} /></span>`;
        })}</div>`)}
    </div>
  </div>`;
}

const ORDEN = [['Lv', (m) => m.nivel], ['Name', (m) => m.nombre.toLowerCase()], ['Rank', (m) => m.rango], ['Contribution', (m) => m.contrib || 0],
  ['Last online', (m) => (m.en_linea ? 1e12 : m.ultima || 0)]];
function Miembros({ g, w }) {
  const tx = g.textos || {};
  const [inv, setInv] = useState('');
  const lista = (E.gremioMiembros || []).slice();
  const [k, asc] = [w.ordenM ?? 2, w.ascM ?? true];
  lista.sort((p, q) => { const a = ORDEN[k][1](p), b = ORDEN[k][1](q); return (a < b ? -1 : a > b ? 1 : 0) * (asc ? 1 : -1) || p.rango - q.rango; });
  const sel = lista.find((m) => m.id === w.sel);
  const ordenar = (i) => { if ((w.ordenM ?? 2) === i) w.ascM = !(w.ascM ?? true); else { w.ordenM = i; w.ascM = i !== 3 && i !== 4; } avisar(); };
  const disolver = permite(P.DISMISS);
  const invitar = () => { const n = inv.trim(); if (n) { mandar({ t: 'gremio_invitar', nombre: n }); setInv(''); } };
  return html`<div class="sm-cuerpo">
    <div class="gm-tabla">
      <div class="gm-fila cab">${ORDEN.map(([n], i) => html`<button onClick=${() => ordenar(i)}>${n}${k === i ? (asc ? ' ▲' : ' ▼') : ''}</button>`)}<span>Ratio</span></div>
      <div class="gm-cuerpo-t">${lista.map((m) => html`<div class=${'gm-fila' + (m.id === w.sel ? ' sel' : '') + (m.en_linea ? '' : ' off')} key=${m.id}
          onClick=${() => { w.sel = m.id; avisar(); }}>
        <span>${m.nivel}</span><span class="nom"><i class=${'sm-punto' + (m.en_linea ? ' on' : '')}></i>${m.nombre}<small>${m.clase_nombre || ''}</small></span>
        <span class=${'gm-r r' + m.rango}>${g.rangos[m.rango]}</span><span>${fmt(m.contrib)}</span><span class="tenue">${haceCuanto(tx, m)}</span>
        <span>${ratio(m, lista)}%</span></div>`)}</div>
    </div>
    <div class="sm-pie gm-acciones">
      ${sel ? html`<b>${sel.nombre}</b>
        <button class="secundario chico" disabled=${!permite(P.PROMOTE, sel)} onClick=${() => mandar({ t: 'gremio', ev: 4, a: sel.id })}>Promote</button>
        <button class="secundario chico" disabled=${!permite(P.DEMOTE, sel)} onClick=${() => mandar({ t: 'gremio', ev: 5, a: sel.id })}>Demote</button>
        <button class="secundario chico" disabled=${!(permite(P.ABDICATE, sel) && sel.id !== yo().id)}
          onClick=${() => confirmar('Hand over the guild', limpiar(llenar(tx[645], sel.nombre)) || `Make ${sel.nombre} the new president?`, 'Hand over', () => mandar({ t: 'gremio', ev: 6, a: sel.id }))}>Make president</button>
        <button class="secundario chico peligro" disabled=${!permite(P.KICK, sel)}
          onClick=${() => confirmar('Kick member', limpiar(llenar(tx[644], sel.nombre)) || `Kick ${sel.nombre}?`, 'Kick', () => mandar({ t: 'gremio', ev: 2, a: sel.id }))}>Kick</button>`
        : html`<span class="tenue">Select a member.</span>`}
      <span class="espacio"></span>
      <button class="secundario chico peligro" onClick=${() => confirmar(disolver ? 'Dissolve the guild' : 'Leave the guild', limpiar(disolver ? tx[648] : tx[647]) || 'Are you sure?',
        disolver ? 'Dissolve' : 'Leave', () => mandar({ t: 'gremio', ev: disolver ? 7 : 3 }))}>${disolver ? 'Dissolve guild' : 'Leave guild'}</button>
    </div>
    ${permite(P.INVITE) ? html`<div class="sm-pie"><input placeholder="Invite a character by name" value=${inv} onInput=${(ev) => setInv(ev.target.value)}
      onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') invitar(); }} /><button class="chico" onClick=${invitar}>Invite</button></div>` : ''}
  </div>`;
}

function Donar({ w }) {
  const don = E.gremioDon;
  if (!don) { mandar({ t: 'gremio_donar' }); E.gremioDon = []; }
  const tengo = (id) => ((E.bolsa && E.bolsa.bolsa) || []).reduce((s, x) => s + (x && x.id === id ? x.cant : 0), 0);
  const filas = (don || []).filter((d) => !w.soloDonables || tengo(d.item) >= d.cant);
  const total = filas.reduce((s, d) => s + (w.don[d.id] || 0) * d.fama, 0);
  return html`<div class="sm-cuerpo">
    <div class="sm-pie"><label class="sm-check"><input type="checkbox" checked=${w.soloDonables} onChange=${(ev) => { w.soloDonables = ev.currentTarget.checked; avisar(); }} /> Only what I can donate</label>
      <span class="espacio"></span><span class="tenue chico-txt">Your contribution: <b>${fmt(yo().contrib)}</b></span></div>
    <div class="sm-lista">${filas.map((d) => {
      const max = Math.floor(tengo(d.item) / Math.max(1, d.cant)), n = w.don[d.id] || 0;
      const poner = (v) => { w.don[d.id] = Math.max(0, Math.min(max, v | 0)); avisar(); };
      return html`<div class=${'sm-fila' + (max ? '' : ' off')} key=${d.id}>
        <div class="mm-ico"><img src=${iconoItem(d.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></div>
        <div class="sm-quien"><b>${d.nombre || `Item ${d.item}`} ×${d.cant}</b><small>+${fmt(d.fama)} reputation each · you have ${tengo(d.item)}</small></div>
        <div class="mm-cant"><button class="secundario" disabled=${!n} onClick=${() => poner(n - 1)}>−</button>
          <input value=${n} onInput=${(ev) => poner(+ev.target.value)} onKeyDown=${(ev) => ev.stopPropagation()} />
          <button class="secundario" disabled=${n >= max} onClick=${() => poner(n + 1)}>+</button></div></div>`;
    })}${!filas.length ? html`<div class="mm-nada">Nothing to donate.</div>` : ''}</div>
    <div class="sm-pie"><span>Reputation to add: <b>${fmt(total)}</b></span><span class="espacio"></span>
      <button class="principal" disabled=${!total} onClick=${() => confirmar('Donate', `Donate these items for ${fmt(total)} reputation?`, 'Donate', () => {
        mandar({ t: 'gremio_donar', lista: Object.entries(w.don).filter(([, n]) => n > 0).map(([id, n]) => ({ id: +id, n })) }); w.don = {}; })}>Donate</button></div>
  </div>`;
}

// las del presidente: se usan (los miembros del mapa reciben el buff); el boton muestra lo que falta para volver a usarla
function UsarPresi({ g, base }) {
  const hasta = +((g.presi_cd || {})[base] || 0), falta = Math.max(0, Math.ceil(hasta - Date.now() / 1000));
  const [, tic] = useState(0);
  useEffect(() => { if (!falta) return undefined; const t = setTimeout(() => tic((x) => x + 1), 1000); return () => clearTimeout(t); });
  return html`<button class="chico principal" disabled=${falta > 0} title="Bless the guild members on this map"
    onClick=${() => mandar({ t: 'gremio_presi', id: base })}>${falta ? `${Math.floor(falta / 60)}:${String(falta % 60).padStart(2, '0')}` : 'Use'}</button>`;
}

function Habilidades({ g }) {
  const inf = g.skills_info || {};
  const puedo = yo().rango === 0 && (g.sp || 0) > 0;
  return html`<div class="sm-cuerpo">
    ${E.gremioBajar != null ? html`<div class="sm-pie"><b>Wash Some Crystals:</b><span>pick the skill to lower.</span><span class="espacio"></span>
      <button class="chico secundario" onClick=${() => { E.gremioBajar = null; avisar(); }}>Cancel</button></div>` : ''}
    <div class="sm-pie"><span>Guild skill points: <b>${g.sp || 0}</b> · orbs ${g.orbes || 0}/${Math.floor((g.nivel + 1) / 2)}</span><span class="espacio"></span>
      <span class="tenue chico-txt">${yo().rango === 0 ? 'Each level costs 1 point; each skill needs the one above it.' : 'Only the president can learn guild skills.'}</span></div>
    <div class="gm-skills">${(g.columnas || []).map((col, c) => html`<div class="gm-col"><h5>${COLS[c]}</h5>${col.map((base, k) => {
      const nv = +(g.skills[base] || 0), id = nv ? base + nv - 1 : base, x = inf[id] || {}, sig = inf[base + nv];
      const previo = k ? +(g.skills[col[k - 1]] || 0) : 1;
      return html`<div class=${'gm-skill' + (nv ? '' : ' no')} key=${base}
          onMouseMove=${(ev) => tip(ev, html`<div style="max-width:300px"><b>${limpiar(x.nombre)}</b> (${nv}/2)<div style="white-space:pre-wrap">${limpiar(x.texto)}</div>
            ${sig && nv < 2 ? html`<div class="tenue">Next: ${limpiar(sig.nombre)}</div>` : ''}</div>`)} onMouseLeave=${() => tip(null)}>
        <img src=${iconoSkill(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
        <div class="sm-quien"><b>${limpiar(x.nombre).replace(/^\[[^\]]+\]\s*/, '')}</b><small>${['Not learned', 'Level I', 'Level II'][nv]}</small></div>
        ${puedo && nv < 2 && previo ? html`<button class="chico" onClick=${() => mandar({ t: 'gremio_skill', id: base })}>+</button>` : ''}
        ${c === 2 && nv && yo().rango === 0 && E.gremioBajar == null ? html`<${UsarPresi} g=${g} base=${base} />` : ''}
        ${E.gremioBajar != null && nv ? html`<button class="chico peligro" title="Lower one level and refund 1 point" onClick=${() => bajarSkill(base)}>−1</button>` : ''}
      </div>`;
    })}</div>`)}<${Misterios} g=${g} /></div>
  </div>`;
}

// la columna Mysteries (51571..51578): 8 casillas que se abren con "Guild secrets: Level N Slot"; el presidente pone
// una de las magias que habilito un GM (lista 57900) y la saca con el Remove Crystal; suman a todos los miembros
function Misterios({ g }) {
  const presi = yo().rango === 0, w = E.gremioWnd;
  const lista = g.mist_lista || [];
  const quitar = E.gremioMistQuitar;
  return html`<div class="gm-col"><h5>Mysteries</h5>${(g.misterios || []).map((m, i) => {
    const abierta = (g.mist_abiertas || [])[i];
    const t = m ? html`<div style="max-width:300px"><b>${limpiar(m.nombre)}</b><div style="white-space:pre-wrap">${limpiar(m.texto)}</div>
        <div class="tenue">Every guild member gets its passive effect.</div></div>`
      : abierta ? 'Empty slot.' : `Locked: open it with the item "Guild secrets: Level ${i + 1} Slot".`;
    return html`<div class=${'gm-skill' + (m ? '' : ' no')} key=${i} onMouseMove=${(ev) => tip(ev, t)} onMouseLeave=${() => tip(null)}>
      ${m ? html`<img src=${iconoSkill(m.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` : html`<span class="gm-candado">${abierta ? '+' : '🔒'}</span>`}
      <div class="sm-quien"><b>${m ? limpiar(m.nombre).replace(/^\[[^\]]+\]\s*/, '') : abierta ? 'Empty' : 'Locked'}</b><small>Slot ${i + 1}</small></div>
      ${presi && abierta && !m && lista.length ? html`<button class="chico" onClick=${() => { w.mistSel = w.mistSel === i ? null : i; avisar(); }}>Set</button>` : ''}
      ${m && quitar != null ? html`<button class="chico peligro" onClick=${() => { mandar({ t: 'gremio_mist', slot: i, k: quitar }); E.gremioMistQuitar = null; avisar(); }}>Remove</button>` : ''}
    </div>`;
  })}
  ${w && w.mistSel != null ? html`<div class="gm-mist-lista">${lista.filter((x) => !(g.misterios || []).some((m) => m && m.hz === x.hz)).map((x) => html`
    <button class="secundario" onMouseMove=${(ev) => tip(ev, html`<div style="max-width:300px"><b>${limpiar(x.nombre)}</b><div style="white-space:pre-wrap">${limpiar(x.texto)}</div></div>`)}
      onMouseLeave=${() => tip(null)} onClick=${() => { mandar({ t: 'gremio_mist', slot: w.mistSel, hz: x.hz }); w.mistSel = null; tip(null); avisar(); }}>
      <img src=${iconoSkill(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${limpiar(x.nombre)}</button>`)}</div>` : ''}
  ${!lista.length ? html`<small class="tenue">No guild Mysteries have been enabled on this server yet.</small>` : ''}
  </div>`;
}

// los territorios (S->C 0x13F / 0x140 / 0x141): cada mapa de etapa con minimo de captura, agrupados por ciudad; el
// dueno, el top 3 de la semana, los puntos propios, "To Capture" / "To Maintain" y renunciar (evento 33, 57800)
const emblema = (l) => (typeof l === 'number' ? iconoUI(800 + l) : `/api/gremio/logo/${String(l).split(':')[0]}.png?v=${String(l).split(':')[1] || 0}`);
function Territorios({ g, w }) {
  const T = E.territorios;
  if (!T) return html`<div class="sm-cuerpo"><div class="mm-nada">Loading…</div></div>`;
  const q = (w.terrQ || '').toLowerCase();
  const propios = T.lista.filter((x) => x.dueno && x.dueno.id === g.id);
  const filas = T.lista.filter((x) => (!w.terrMios || x.mios || (x.dueno && x.dueno.id === g.id)) && (!q || x.nombre.toLowerCase().includes(q) || x.ciudad_nombre.toLowerCase().includes(q)));
  const ciudades = [...new Set(filas.map((x) => x.ciudad_nombre))];
  const falta = Math.max(0, T.prox - Date.now() / 1000), dias = Math.floor(falta / 86400), hs = Math.floor((falta % 86400) / 3600);
  const ok = permite(P.DISMISS);
  return html`<div class="sm-cuerpo">
    <div class="sm-pie"><span><b>${propios.length}</b> / ${T.max} territories${propios.length ? html` · <span class="tenue">+${T.bono_pct * propios.length}% EXP and drops in them</span>` : ''}</span>
      <span class="espacio"></span><span class="tenue chico-txt">Next settlement in ${dias ? `${dias}d ` : ''}${hs}h</span></div>
    ${g.nivel < T.nivel ? html`<div class="rf-aviso">Guilds can occupy territories from level ${T.nivel}.</div>` : ''}
    <p class="tenue chico-txt" style="margin:0">Clear the stages of a territory with your guild to earn points. At the weekly settlement the guild with the
      most points that reached <b>To Capture</b> takes it; the owner keeps it if it earned at least <b>To Maintain</b>.</p>
    <div class="fila tr-asedio"><span class="tenue chico-txt">City battles (Wed & Sat 20:00):</span>
      ${[[66, 'Athens'], [67, 'Glory City'], [68, 'Moonlit Land'], [69, 'Dark Palace']].map(([m, n]) => html`<button class="chico secundario" title=${`Defensive formation and walls of ${n}`} onClick=${() => abrirAsedio(m)}>${n}</button>`)}</div>
    <div class="fila"><input class="rb-txt" style="flex:1" placeholder="Search a map or city…" value=${w.terrQ || ''} onKeyDown=${(ev) => ev.stopPropagation()}
      onInput=${(ev) => { w.terrQ = ev.target.value; avisar(); }} />
      <label class="sm-check"><input type="checkbox" checked=${!!w.terrMios} onChange=${(ev) => { w.terrMios = ev.currentTarget.checked; avisar(); }} /> Only ours</label></div>
    <div class="tr-lista">${ciudades.map((cn) => html`<div class="tr-ciudad"><h5>${cn}</h5>
      ${filas.filter((x) => x.ciudad_nombre === cn).map((x) => { const mio = x.dueno && x.dueno.id === g.id;
        return html`<div class=${'tr-fila' + (mio ? ' mio' : '')} key=${x.mapa}>
          <div class="tr-mapa"><b>${x.nombre}</b><small>To Capture ${fmt(x.minimo)} · To Maintain ${fmt(x.mantener)}</small></div>
          <div class="tr-dueno">${x.dueno ? html`<img src=${emblema(x.dueno.logo)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /><span>${x.dueno.nombre}</span>` : html`<span class="tenue">No guild</span>`}</div>
          <div class="tr-top">${x.top.length ? x.top.map((t, i) => html`<span class=${t.id === g.id ? 'yo' : ''} title=${t.nombre}>${i + 1}. ${t.nombre} <b>${fmt(t.pts)}</b></span>`) : html`<span class="tenue">No points this week</span>`}</div>
          <div class="tr-mios"><small>Ours</small><b>${fmt(x.mios)}</b></div>
          ${mio && ok ? html`<button class="chico peligro" onClick=${() => confirmar('Give up territory', `Give up ${x.nombre}? Your guild loses it right away.`, 'Give up',
            () => mandar({ t: 'territorios', renunciar: x.mapa }))}>Give up</button>` : ''}
        </div>`; })}</div>`)}
      ${!filas.length ? html`<div class="mm-nada">No territories match.</div>` : ''}</div>
  </div>`;
}

export function GremioM() {
  const g = E.gremio, w = E.gremioWnd;
  if (!g || !w) return null;
  const cerrar = () => { E.gremioWnd = null; avisar(); tip(null); };
  const ir = (i) => () => { w.pag = i; if (i === 1) mandar({ t: 'gremio', ev: 13 }); if (i === 4) mandar({ t: 'territorios' }); avisar(); };
  return html`<${Ventana} id="gremio" clase="guild" titulo=${`Guild · ${g.nombre}`} ancho=${780} x0=${Math.max(10, innerWidth / 2 - 390)} y0=${80} cerrar=${cerrar}>
    <div class="sm">
      <div class="m-pestanas">${['Overview', `Members · ${g.n}`, 'Donate', `Skills${g.sp ? ` · ${g.sp}` : ''}`, `Territories · ${g.territorios || 0}/3`].map((n, i) => html`<button class=${w.pag === i ? 'activa' : ''} onClick=${ir(i)}>${n}</button>`)}</div>
      ${w.pag === 0 ? html`<${General} g=${g} w=${w} />` : w.pag === 1 ? html`<${Miembros} g=${g} w=${w} />` : w.pag === 2 ? html`<${Donar} w=${w} />` : w.pag === 3 ? html`<${Habilidades} g=${g} />` : html`<${Territorios} g=${g} w=${w} />`}
    </div>
  </${Ventana}>`;
}
