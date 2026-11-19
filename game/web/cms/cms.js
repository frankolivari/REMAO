// El CMS de REMAO (cms.py / rutas_web.py del lado del servidor). Una sola pagina; la seccion va en el hash:
//   #resumen            el estado del servidor
//   #jugadores          cuentas y personajes: AG / bonus, GM, editar, dar objetos, desconectar
//   #en-linea           quien esta jugando, y el anuncio a todos
//   #campos             los campos de batalla: forzar la fase, quien tiene cada ciudad
//   #contenido          las tablas de content.db (items, monstruos, mapas, quests, mall, tiendas, botin...)
//   #contenido/<tabla>  una tabla; #fila/<tabla>/<clave> una fila
//   #reglas             las REGLAS (lo que el juego decide por hipotesis (h), precios, tasas...)
//   #noticias           las noticias del sitio
//   #registro / #auditoria
import { api, esc, fmt, fecha, markdown, ponerToken, token, ALAS } from '/site/site.js';

const app = document.getElementById('app');
const $ = (s) => app.querySelector(s);
const $$ = (s) => [...app.querySelectorAll(s)];
let yo = null, tablas = null;

function aviso(t, malo = false) {
  const d = document.createElement('div');
  d.className = 'aviso-cms' + (malo ? ' malo' : '');
  d.textContent = t;
  document.body.append(d);
  setTimeout(() => d.remove(), 3200);
}
async function hacer(f, ok) {
  try { const r = await f(); if (ok) aviso(ok); return r; } catch (e) { aviso(e.message, true); throw e; }
}
const horaLarga = (t) => new Date(t * 1000).toLocaleString('en-US', { dateStyle: 'medium', timeStyle: 'short' });

// ------------------------------------------------------------------ entrar
function login(msg = '') {
  app.innerHTML = `<div class="login-cms"><form class="caja-form" id="f">
    <a class="marca" href="/" style="margin-bottom:16px">${ALAS}<span>REMAO</span></a>
    <h2>Game Master sign in</h2><p class="tenue chico">The CMS needs an account with Game Master rights
      (<code>python3 game/server/cms.py gm &lt;account&gt;</code>).</p>
    <label for="u">Account</label><input id="u" autocomplete="username" required>
    <label for="c">Password</label><input id="c" type="password" autocomplete="current-password" required>
    ${msg ? `<div class="error">${esc(msg)}</div>` : ''}
    <button class="boton primario" type="submit">Sign in</button></form></div>`;
  $('#f').onsubmit = async (ev) => {
    ev.preventDefault();
    try {
      const r = await api('/api/auth/entrar', { usuario: $('#u').value.trim(), clave: $('#c').value });
      ponerToken(r.token);
      if (!r.gm) return login('This account is not a Game Master.');
      iniciar();
    } catch (e) { login(e.message); }
  };
}

// ------------------------------------------------------------------ armazon
const MENU = [
  ['General', [['resumen', 'Overview'], ['en-linea', 'Online & announce'], ['campos', 'Battlefields']]],
  ['Players', [['jugadores', 'Accounts & characters']]],
  ['Game content', [['contenido', 'All tables'], ['contenido/items', 'Items'], ['contenido/monstruos', 'Monsters'], ['contenido/mall', 'Item Mall'],
    ['contenido/quests', 'Quests'], ['contenido/npcs', 'NPCs'], ['contenido/mapas', 'Maps'], ['contenido/tiendas', 'NPC shops'],
    ['contenido/botin', 'Drop tables'], ['contenido/hechizos', 'Skills & spells'], ['contenido/textos', 'Texts (raw table)'], ['reglas', 'Rules']]],
  ['Translation', [['textos/item', 'Item texts'], ['textos/hechizo', 'Skill texts'], ['textos/msg', 'Dialogs & messages'],
    ['textos/string', 'System strings'], ['textos/wnd', 'Window texts'], ['textos/mapa', 'Map names'], ['textos/quest', 'Quest names'], ['textos/monstruo', 'Monster names'], ['textos/npc', 'NPC names']]],
  ['Website', [['noticias', 'News']]],
  ['Records', [['registro', 'Server log'], ['auditoria', 'Audit trail']]],
];
function armazon(actual, titulo, cuerpo, acciones = '') {
  app.innerHTML = `<div class="cms-app">
    <aside class="cms-lado"><a class="marca" href="/">${ALAS}<span>REMAO</span></a>
      ${MENU.map(([g, l]) => `<div class="grupo">${g}</div>${l.map(([h, n]) => `<a href="#${h}"${h === actual ? ' aria-current="page"' : ''}>${n}</a>`).join('')}`).join('')}
      <div class="pie-lado">Signed in as <b>${esc(yo.usuario)}</b><br><a href="/account">Account</a> · <a href="/play">Play</a> · <a href="#" id="salir">Sign out</a></div>
    </aside>
    <main class="cms-main"><div class="cms-cab"><h1>${titulo}</h1><span class="esp"></span>${acciones}</div><div id="cuerpo">${cuerpo}</div></main></div>`;
  $('#salir').onclick = async (ev) => { ev.preventDefault(); try { await api('/api/auth/salir', {}); } catch (e) { /* igual */ } ponerToken(null); login(); };
}

// ------------------------------------------------------------------ secciones
async function resumen() {
  const [r, aud, onl] = await Promise.all([api('/api/cms/resumen'), api('/api/cms/auditoria'), api('/api/cms/en_linea')]);
  const atajo = (h, t, x) => `<a class="atajo" href="#${h}"><b>${t}</b><span>${x}</span></a>`;
  armazon('resumen', 'Overview', `<div class="kpis">
      <div class="kpi"><b>${fmt(r.en_linea)}</b><span>players online</span></div>
      <div class="kpi"><b>${fmt(r.cuentas)}</b><span>accounts</span></div>
      <div class="kpi"><b>${fmt(r.personajes)}</b><span>characters</span></div>
      <div class="kpi"><b>${fmt(r.mapas_despiertos)}</b><span>maps with players</span></div>
      <div class="kpi"><b>${fmt(r.ediciones)}</b><span>content edits</span></div>
      <div class="kpi"><b>${fmt(r.noticias)}</b><span>news posts</span></div></div>
    <div class="atajos">
      ${atajo('en-linea', 'Announce', 'A banner for everyone online')}
      ${atajo('jugadores', 'Players', 'Angel Gold, items, GM, levels')}
      ${atajo('contenido/mall', 'Item Mall', 'Prices, pages, offers')}
      ${atajo('contenido/items', 'Items', 'Every item of the game')}
      ${atajo('reglas', 'Rules', 'Rates, limits, hypotheses')}
      ${atajo('noticia/nueva', 'Write news', 'Shown on the website')}
    </div>
    <div class="dos">
      <div class="panel"><h2>Playing now</h2>${onl.length ? `<table class="grilla"><tbody>${onl.slice(0, 12).map((x) =>
        `<tr data-pj="${x.id}"><td><b>${esc(x.nombre)}</b></td><td class="tenue">Lv ${x.nivel}</td><td class="tenue">${esc(x.mapa_nombre)}</td></tr>`).join('')}</tbody></table>`
        : '<p class="tenue chico" style="margin:0">Nobody is online.</p>'}</div>
      <div class="panel"><h2>Recent changes</h2>${aud.length ? `<table class="grilla"><tbody>${aud.slice(0, 10).map((x) =>
        `<tr><td class="tenue" style="white-space:nowrap">${horaLarga(x.fecha)}</td><td>${esc(x.autor)}</td><td><span class="pildora">${esc(x.accion)}</span></td></tr>`).join('')}</tbody></table>`
        : '<p class="tenue chico" style="margin:0">No changes yet.</p>'}</div>
    </div>
    <div class="panel"><h2>Server</h2><p class="chico">Up since <b>${horaLarga(r.arriba_desde)}</b>.
      ${r.debug ? '<span class="pildora cambiada">debug mode: every account is a GM</span>' : ''}</p>
      <p class="chico tenue" style="margin:0">Content edits are stored in <code>data/cms.db</code> and re-applied on start, so they survive re-importing the client.
      Rule changes go to <code>data/reglas.json</code>.</p></div>`);
  $$('[data-pj]').forEach((r2) => (r2.onclick = () => (location.hash = 'personaje/' + r2.dataset.pj)));
}

async function enLinea() {
  const l = await api('/api/cms/en_linea');
  armazon('en-linea', 'Online & announce', `
    <div class="panel"><h2>Announce to everyone</h2>
      <textarea class="prosa" id="anuncio" style="min-height:80px" maxlength="300" placeholder="Shown as a broadcast banner to every player online"></textarea>
      <div class="botonera"><button class="boton primario chico" id="enviar">Send announcement</button></div></div>
    <div class="panel"><h2>Players online (${l.length})</h2>
      ${l.length ? `<table class="grilla"><thead><tr><th>Character</th><th>Account</th><th>Level</th><th>Map</th><th>IP</th><th></th></tr></thead><tbody>
        ${l.map((x) => `<tr><td><b>${esc(x.nombre)}</b></td><td>${esc(x.usuario)}</td><td>${x.nivel}</td><td>${esc(x.mapa_nombre)} <span class="tenue">#${x.mapa}</span></td>
          <td class="tenue">${esc(x.ip)}</td><td><button class="boton chico secundario" data-ver="${x.id}">Open</button>
          <button class="boton chico peligro" data-echar="${x.id}">Kick</button></td></tr>`).join('')}</tbody></table>` : '<p class="tenue">Nobody is online.</p>'}</div>`);
  $('#enviar').onclick = () => hacer(() => api('/api/cms/anuncio', { texto: $('#anuncio').value }), 'Announcement sent.').then(() => ($('#anuncio').value = ''));
  $$('[data-echar]').forEach((b) => (b.onclick = () => confirm('Disconnect this player?') && hacer(() => api('/api/cms/expulsar', { pid: +b.dataset.echar }), 'Disconnected.').then(enLinea)));
  $$('[data-ver]').forEach((b) => (b.onclick = () => (location.hash = 'personaje/' + b.dataset.ver)));
}

// los campos de batalla con horario: la fase de cada uno (abrir la inscripcion, empezar, terminar) y quien tiene cada
// ciudad de la guerra de ciudades
const DIAS_CMS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
async function campos() {
  const r = await api('/api/cms/campos');
  const fase = (e) => (e.fase === 'combate' ? '<span class="pildora cambiada">battle</span>' : e.fase === 'inscripcion' ? '<span class="pildora">sign-up</span>'
    : e.fase === 'fin' ? '<span class="pildora">over</span>' : '<span class="tenue">closed</span>');
  const filas = r.eventos.filter((e) => e.mapa).map((e) => `<tr>
    <td><b>${esc(e.tipo === 'asedio' ? `City war · ${e.ciudad}` : e.nombre)}</b><div class="tenue chico">#${e.mapa} · ${e.horario.map((h) => `${DIAS_CMS[h.dia]} ${h.empieza}–${h.termina}`).join(', ')}</div></td>
    <td>${fase(e)}${e.hasta && e.fase ? `<div class="tenue chico">until ${horaLarga(e.hasta)}</div>` : ''}</td>
    <td>${e.tipo === 'asedio' ? (e.dueno ? `<b>${esc(e.dueno)}</b> <span class="tenue">(${e.defensas}×)</span>` : '<span class="tenue">nobody</span>')
      + ` <button class="boton chico secundario" data-ciudad="${e.mapa}">Change…</button>` : '<span class="tenue">—</span>'}</td>
    <td class="botonera" style="margin:0"><button class="boton chico secundario" data-fase="inscripcion" data-m="${e.mapa}">Open sign-up</button>
      <button class="boton chico primario" data-fase="combate" data-m="${e.mapa}">Start battle</button>
      <button class="boton chico peligro" data-fase="fin" data-m="${e.mapa}">End</button></td></tr>`).join('');
  armazon('campos', 'Battlefields', `<div class="panel"><p class="chico tenue" style="margin-top:0">The schedule runs by itself (rule <code>campo_horarios</code>).
      Starting a phase by hand keeps it for the minutes you choose, then the schedule takes over again.</p>
    <table class="grilla"><thead><tr><th>Battlefield</th><th>Now</th><th>City held by</th><th></th></tr></thead><tbody>${filas}</tbody></table></div>`);
  $$('[data-fase]').forEach((b) => (b.onclick = () => {
    const f = b.dataset.fase;
    const mins = f === 'fin' ? 0 : prompt('For how many minutes?', f === 'inscripcion' ? '10' : '60');
    if (f !== 'fin' && !mins) return;
    if (f === 'fin' && !confirm('End it now? Rewards are given and everyone is sent out.')) return;
    hacer(() => api('/api/cms/campo', { mapa: +b.dataset.m, fase: f, minutos: +mins || 0 }), 'Done.').then(campos);
  }));
  $$('[data-ciudad]').forEach((b) => (b.onclick = () => {
    const n = prompt('Guild that holds this city (empty: nobody):', '');
    if (n === null) return;
    hacer(() => api('/api/cms/ciudad', { mapa: +b.dataset.ciudad, gremio: n }), 'Saved.').then(campos);
  }));
}

async function jugadores(q = '') {
  const l = await api('/api/cms/jugadores?q=' + encodeURIComponent(q));
  armazon('jugadores', 'Accounts & characters', `<div class="cuentas">${l.map((c) => `<div class="cuenta-cms">
      <div class="cab"><b>${esc(c.usuario)}</b>${c.gm ? '<span class="pildora gm">GM</span>' : ''}
        <span class="tenue chico">since ${fecha(c.creada)}</span><span class="esp" style="flex:1"></span>
        <span class="chico">AG <b>${fmt(c.ag)}</b> · Bonus <b>${fmt(c.bonus)}</b></span>
        <button class="boton chico secundario" data-saldo="${esc(c.usuario)}">AG / bonus…</button>
        <button class="boton chico secundario" data-gm="${esc(c.usuario)}" data-v="${c.gm ? 0 : 1}">${c.gm ? 'Remove GM' : 'Make GM'}</button></div>
      <div class="pjs-cms">${c.pjs.map((p) => `<button data-pj="${p.id}">${p.en_linea ? '<span class="en-linea"></span>' : ''}<b>${esc(p.nombre)}</b>
        <span class="tenue">Lv ${p.nivel} · ${fmt(p.oro)} silver</span></button>`).join('') || '<span class="tenue chico">No characters.</span>'}</div></div>`).join('')
      || '<p class="tenue">No accounts match.</p>'}</div>`,
  `<form class="buscar-cms" id="fb"><input id="q" placeholder="Account or character name" value="${esc(q)}"><button class="boton chico secundario">Search</button></form>`);
  $('#fb').onsubmit = (ev) => { ev.preventDefault(); jugadores($('#q').value); };
  $$('[data-pj]').forEach((b) => (b.onclick = () => (location.hash = 'personaje/' + b.dataset.pj)));
  $$('[data-gm]').forEach((b) => (b.onclick = () => hacer(() => api('/api/cms/gm', { usuario: b.dataset.gm, gm: b.dataset.v === '1' }), 'Saved.').then(() => jugadores(q))));
  $$('[data-saldo]').forEach((b) => (b.onclick = () => {
    const n = prompt(`Angel Gold to add to ${b.dataset.saldo} (negative to remove). Prefix with b for bonus points, e.g. b100:`, '1000');
    if (!n) return;
    const bonus = /^b/i.test(n.trim());
    hacer(() => api('/api/cms/saldo', { usuario: b.dataset.saldo, n: parseInt(n.replace(/^b/i, ''), 10), col: bonus ? 'bonus' : 'ag' }), 'Balance updated.').then(() => jugadores(q));
  }));
}

async function personaje(pid) {
  const r = await api('/api/cms/personaje/' + pid);
  const p = r.p;
  const campos = [['nivel', 'Level'], ['exp', 'Experience'], ['oro', 'Silver'], ['puntos', 'Attribute points'], ['mapa', 'Map id'], ['x', 'X'], ['y', 'Y']];
  armazon('jugadores', esc(p.nombre), `<div class="dos">
    <div class="panel"><h2>Character ${r.en_linea ? '<span class="pildora si">online</span>' : ''}</h2>
      ${campos.map(([k, n]) => `<div class="form-fila"><label for="c-${k}">${n}</label><input id="c-${k}" value="${esc(p[k] ?? '')}"></div>`).join('')}
      <div class="botonera"><button class="boton primario chico" id="guardar">Save</button>
        ${r.en_linea ? '<button class="boton chico peligro" id="echar">Kick</button>' : ''}</div></div>
    <div class="panel"><h2>Give an item</h2>
      <div style="position:relative"><input id="buscar-item" placeholder="Search an item by name or id" style="width:100%" autocomplete="off"><div id="sug"></div></div>
      <div class="form-fila"><label>Item</label><span id="item-elegido" class="chico tenue" style="padding-top:8px">none</span></div>
      <div class="form-fila"><label for="cant">Amount</label><input id="cant" value="1"></div>
      <div class="botonera"><button class="boton primario chico" id="dar">Give</button></div>
      <h2 style="margin-top:24px">Backpack (${r.bolsa.length})</h2>
      <div class="chico">${r.bolsa.map((x) => `<span class="pildora" style="margin:2px">${esc(x.nombre)} ×${x.cant}</span>`).join('') || '<span class="tenue">Empty.</span>'}</div></div></div>`,
  '<a class="boton chico secundario" href="#jugadores">← Accounts</a>');
  $('#guardar').onclick = () => {
    const cambios = {};
    for (const [k] of campos) { const v = $('#c-' + k).value.trim(); if (v !== '' && String(p[k] ?? '') !== v) cambios[k] = +v; }
    hacer(() => api('/api/cms/personaje/' + pid, { cambios }), 'Character saved.').then(() => personaje(pid));
  };
  if ($('#echar')) $('#echar').onclick = () => hacer(() => api('/api/cms/expulsar', { pid: +pid }), 'Disconnected.').then(() => personaje(pid));
  let elegido = null, t = null;
  $('#buscar-item').oninput = (ev) => {
    clearTimeout(t);
    t = setTimeout(async () => {
      const l = await api('/api/cms/buscar_item?q=' + encodeURIComponent(ev.target.value));
      $('#sug').innerHTML = l.length ? `<div class="sugerencias">${l.slice(0, 30).map((x) => `<button data-id="${x.id}" data-n="${esc(x.nombre)}">
        <img src="/api/icono/${x.icono}.png" alt="">${esc(x.nombre)} <span class="tenue">#${x.id}</span></button>`).join('')}</div>` : '';
      $$('#sug button').forEach((b) => (b.onclick = () => { elegido = +b.dataset.id; $('#item-elegido').textContent = `${b.dataset.n} (#${elegido})`; $('#sug').innerHTML = ''; }));
    }, 200);
  };
  $('#dar').onclick = () => {
    if (!elegido) return aviso('Choose an item first.', true);
    hacer(() => api('/api/cms/dar', { pid: +pid, item: elegido, cant: +$('#cant').value || 1 }), 'Item given.').then(() => personaje(pid));
  };
}

async function listaTablas() {
  tablas = await api('/api/cms/tablas');
  armazon('contenido', 'Game content', `<p class="tenue chico" style="margin-top:-8px">Every table of the game's content database. Edits are kept in
    <code>data/cms.db</code> and survive re-importing the client.</p>
    <div class="marco-grilla"><table class="grilla"><thead><tr><th>Table</th><th>Rows</th><th>Edited</th><th>Key</th><th>Columns</th></tr></thead><tbody>
    ${tablas.map((t) => `<tr data-t="${t.nombre}"><td><b>${t.nombre}</b></td><td class="num">${fmt(t.filas)}</td>
      <td>${t.editadas ? `<span class="pildora cambiada">${t.editadas}</span>` : ''}</td><td class="tenue">${t.clave.join(', ')}</td>
      <td class="tenue">${esc(t.columnas.join(', '))}</td></tr>`).join('')}</tbody></table></div>`);
  $$('[data-t]').forEach((r) => (r.onclick = () => (location.hash = 'contenido/' + r.dataset.t)));
}

async function tabla(nombre, q = '', pag = 0) {
  const d = await api(`/api/cms/tabla/${nombre}?q=${encodeURIComponent(q)}&pag=${pag}`);
  const cols = d.columnas.slice(0, 9);
  const paginas = Math.max(1, Math.ceil(d.total / d.por_pagina));
  armazon('contenido/' + nombre, `<span class="tenue">Content /</span> ${esc(nombre)}`, `
    <div class="marco-grilla"><table class="grilla"><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>
    ${d.filas.map((f) => `<tr class="${f._editada ? 'editada' : ''}" data-c="${esc(f._clave)}">${cols.map((c) => `<td title="${esc(f[c])}">${esc(f[c])}</td>`).join('')}</tr>`).join('')}
    </tbody></table></div>
    <div class="paginador"><button class="boton chico secundario" id="ant" ${pag <= 0 ? 'disabled' : ''}>←</button>
      Page ${pag + 1} of ${paginas} · ${fmt(d.total)} rows<button class="boton chico secundario" id="sig" ${pag + 1 >= paginas ? 'disabled' : ''}>→</button></div>`,
  `<form class="buscar-cms" id="fb"><input id="q" placeholder="Search text, or an id" value="${esc(q)}"><button class="boton chico secundario">Search</button></form>
   ${d.clave[0] !== 'rowid' ? `<a class="boton chico primario" href="#fila/${nombre}/nueva">New row</a>` : ''}`);
  $('#fb').onsubmit = (ev) => { ev.preventDefault(); tabla(nombre, $('#q').value, 0); };
  $('#ant').onclick = () => tabla(nombre, q, pag - 1);
  $('#sig').onclick = () => tabla(nombre, q, pag + 1);
  $$('[data-c]').forEach((r) => (r.onclick = () => (location.hash = `fila/${nombre}/${encodeURIComponent(r.dataset.c)}`)));
}

async function fila(nombre, clave) {
  const nueva = clave === 'nueva';
  let d;
  if (nueva) {
    const t = (tablas ||= await api('/api/cms/tablas')).find((x) => x.nombre === nombre);
    d = { clave: t.clave, fila: {}, columnas: t.columnas.map((c) => ({ name: c, type: '' })), historial: [] };
  } else d = await api(`/api/cms/fila/${nombre}?clave=${encodeURIComponent(clave)}`);
  const largo = (v) => typeof v === 'string' && (v.length > 60 || /^[[{]/.test(v.trim()));
  armazon('contenido/' + nombre, `<span class="tenue">${esc(nombre)} /</span> ${nueva ? 'New row' : esc(d.fila.nombre || JSON.parse(clave).join(', '))}`, `
    <div class="panel">
      ${d.columnas.map((c) => {
        const v = d.fila[c.name];
        const k = d.clave.includes(c.name);
        const campo = largo(v) ? `<textarea data-col="${c.name}" rows="${Math.min(14, 2 + Math.ceil(String(v).length / 90))}">${esc(fmtJson(v))}</textarea>`
          : `<input data-col="${c.name}" value="${esc(v ?? '')}" ${k && !nueva ? 'readonly' : ''}>`;
        return `<div class="form-fila"><label>${esc(c.name)}<small>${esc(c.type || '')}${k ? ' · key' : ''}</small></label>${campo}</div>`;
      }).join('')}
      <div class="botonera"><button class="boton primario chico" id="guardar">Save</button>
        ${nueva ? '' : '<button class="boton chico peligro" id="borrar">Delete row</button>'}
        <a class="boton chico secundario" href="#contenido/${nombre}">Back</a></div>
      ${d.historial.length ? `<p class="tenue chico" style="margin-top:16px">Edited ${d.historial.map((h) => `${horaLarga(h.fecha)} by ${esc(h.autor)}`).join(' · ')}</p>` : ''}
    </div>`);
  $('#guardar').onclick = () => {
    const f = {};
    for (const el of $$('[data-col]')) {
      let v = el.value;
      if (el.tagName === 'TEXTAREA' && /^[[{]/.test(v.trim())) {
        try { v = JSON.stringify(JSON.parse(v)); } catch (e) { return aviso(`${el.dataset.col}: invalid JSON (${e.message})`, true); }
      }
      f[el.dataset.col] = v === '' && d.fila[el.dataset.col] == null && !nueva ? null : v;    // vacio: como estaba (null o '')
    }
    hacer(() => api(`/api/cms/fila/${nombre}`, { fila: f }), 'Saved. The game uses it right away.').then((r) => { location.hash = `fila/${nombre}/${encodeURIComponent(r.clave)}`; });
  };
  if ($('#borrar')) $('#borrar').onclick = () => confirm('Delete this row from the game?') &&
    hacer(() => api(`/api/cms/borrar/${nombre}`, { clave }), 'Deleted.').then(() => { location.hash = 'contenido/' + nombre; });
}
function fmtJson(v) {
  if (typeof v === 'string' && /^[[{]/.test(v.trim())) { try { return JSON.stringify(JSON.parse(v), null, 1); } catch (e) { return v; } }
  return v ?? '';
}

async function reglas(q = '') {
  const l = await api('/api/cms/reglas');
  const vis = l.filter((r) => !q || r.k.includes(q));
  armazon('reglas', 'Rules', `<p class="tenue chico" style="margin-top:-8px">The values the server uses where the original client has no data
    (marked <code>(h)</code> in the code: rates, prices, limits). Saved to <code>data/reglas.json</code> and applied immediately.</p>
    <div class="panel">${vis.map((r) => {
      const obj = typeof r.v === 'object' && r.v !== null;
      const campo = obj ? `<textarea data-k="${r.k}" rows="${Math.min(12, 2 + JSON.stringify(r.v).length / 80)}">${esc(JSON.stringify(r.v, null, 1))}</textarea>`
        : typeof r.v === 'boolean' ? `<select data-k="${r.k}"><option value="true"${r.v ? ' selected' : ''}>true</option><option value="false"${r.v ? '' : ' selected'}>false</option></select>`
          : `<input data-k="${r.k}" value="${esc(r.v)}">`;
      return `<div class="form-fila"><label>${esc(r.k)}${r.cambiada ? ' <span class="pildora cambiada">changed</span>' : ''}<small>${r.nota ? esc(r.nota) + '<br>' : ''}default ${esc(JSON.stringify(r.defecto).slice(0, 60))}</small></label>
        <div style="display:flex;gap:8px;align-items:start">${campo}<button class="boton chico secundario" data-g="${r.k}">Save</button>
        ${r.cambiada ? `<button class="boton chico secundario" data-r="${r.k}">Reset</button>` : ''}</div></div>`;
    }).join('')}</div>`,
  `<form class="buscar-cms" id="fb"><input id="q" placeholder="Filter rules" value="${esc(q)}"></form>`);
  $('#q').oninput = (ev) => { const v = ev.target.value; clearTimeout(reglas.t); reglas.t = setTimeout(() => reglas(v).then(() => { $('#q').focus(); $('#q').setSelectionRange(v.length, v.length); }), 300); };
  $('#fb').onsubmit = (ev) => ev.preventDefault();
  $$('[data-g]').forEach((b) => (b.onclick = () => {
    const el = app.querySelector(`[data-k="${b.dataset.g}"]`);
    let v = el.value;
    if (el.tagName === 'TEXTAREA') { try { v = JSON.parse(v); } catch (e) { return aviso('Invalid JSON: ' + e.message, true); } }
    else if (el.tagName === 'SELECT') v = v === 'true';
    hacer(() => api('/api/cms/regla', { k: b.dataset.g, v }), 'Rule saved.').then(() => reglas(q));
  }));
  $$('[data-r]').forEach((b) => (b.onclick = () => hacer(() => api('/api/cms/regla', { k: b.dataset.r, quitar: true }), 'Back to the default.').then(() => reglas(q))));
}

async function noticias(editar = null) {
  const l = await api('/api/cms/noticias');
  const n = editar === 'nueva' ? { titulo: '', cuerpo: '', etiqueta: 'News', publicada: true } : l.find((x) => String(x.id) === String(editar));
  armazon('noticias', 'News', n ? `<div class="dos">
      <div class="panel"><h2>${n.id ? 'Edit post' : 'New post'}</h2>
        <div class="form-fila"><label for="ti">Title</label><input id="ti" value="${esc(n.titulo)}"></div>
        <div class="form-fila"><label for="et">Tag</label><input id="et" value="${esc(n.etiqueta || 'News')}" placeholder="News, Update, Event…"></div>
        <div class="form-fila"><label for="pu">Published</label><select id="pu"><option value="1"${n.publicada ? ' selected' : ''}>yes</option><option value="0"${n.publicada ? '' : ' selected'}>draft</option></select></div>
        <p class="chico tenue" style="margin:12px 0 6px">Markdown: # title, **bold**, *italic*, - lists, [links](/play), ![images](https://…)</p>
        <textarea class="prosa" id="cu">${esc(n.cuerpo)}</textarea>
        <div class="botonera"><button class="boton primario chico" id="guardar">Save</button><a class="boton chico secundario" href="#noticias">Cancel</a>
          ${n.id ? '<button class="boton chico peligro" id="borrar">Delete</button>' : ''}</div></div>
      <div class="panel"><h2>Preview</h2><div class="vista-md md" id="vista"></div></div></div>`
    : `<div class="panel">${l.length ? `<table class="grilla"><thead><tr><th>Title</th><th>Tag</th><th>Date</th><th>Author</th><th>Status</th></tr></thead><tbody>
      ${l.map((x) => `<tr data-n="${x.id}"><td><b>${esc(x.titulo)}</b></td><td>${esc(x.etiqueta)}</td><td>${fecha(x.fecha)}</td><td>${esc(x.autor)}</td>
        <td>${x.publicada ? '<span class="pildora si">published</span>' : '<span class="pildora">draft</span>'}</td></tr>`).join('')}</tbody></table>`
      : '<p class="tenue">No posts yet.</p>'}</div>`,
  n ? '' : '<a class="boton chico primario" href="#noticia/nueva">New post</a>');
  if (n) {
    const vista = () => ($('#vista').innerHTML = `<h2 style="margin-top:0">${esc($('#ti').value)}</h2>` + markdown($('#cu').value));
    $('#cu').oninput = vista; $('#ti').oninput = vista; vista();
    $('#guardar').onclick = () => hacer(() => api('/api/cms/noticia', { id: n.id, titulo: $('#ti').value, etiqueta: $('#et').value, cuerpo: $('#cu').value,
      publicada: $('#pu').value === '1' }), 'Post saved.').then(() => { location.hash = 'noticias'; });
    if ($('#borrar')) $('#borrar').onclick = () => confirm('Delete this post?') && hacer(() => api('/api/cms/noticia_borrar', { id: n.id }), 'Deleted.').then(() => { location.hash = 'noticias'; });
  } else $$('[data-n]').forEach((r) => (r.onclick = () => (location.hash = 'noticia/' + r.dataset.n)));
}

// la capa de textos (game/server/traducciones.py): el original del cliente, lo que se ve en el juego (limpieza +
// glosario + traducciones.json) y la correccion propia del CMS, que pisa todo
const TIPOS_TX = { item: 'Item texts', hechizo: 'Skill texts', msg: 'Dialogs & messages', string: 'System strings', wnd: 'Window texts', mapa: 'Map names', quest: 'Quest names', monstruo: 'Monster names', npc: 'NPC names' };
async function textosCms(tipo, q = '', pag = 0, solo = false) {
  const r = await api(`/api/cms/textos?tipo=${tipo}&q=${encodeURIComponent(q)}&pag=${pag}${solo ? '&solo=editados' : ''}`);
  const paginas = Math.ceil(r.total / 50);
  armazon('textos/' + tipo, TIPOS_TX[tipo] || 'Texts', `<div class="panel"><p class="chico tenue" style="margin-top:0">What players see is the client's text
      cleaned up and run through the glossary (<code>game/content/traducciones.json</code>). Write a correction to replace it; leave it empty to go back.
      Keys like <code>Alt+M</code> are shown as each player's own key.</p>
    <table class="grilla textos-cms"><thead><tr><th style="width:90px">Id</th><th>Original (client)</th><th>In game</th><th style="width:34%">Correction</th></tr></thead>
    <tbody>${r.filas.map((f, k) => `<tr><td><b>${esc(f.id)}</b><div class="tenue chico">${esc(f.campo)}</div></td>
      <td class="chico tenue" style="white-space:pre-wrap">${esc(f.original)}</td>
      <td class="chico" style="white-space:pre-wrap">${esc(f.visto)}</td>
      <td><textarea rows="3" data-k="${k}" placeholder="(use the text in game)">${esc(f.cms ?? '')}</textarea>
        <div class="botonera" style="margin:4px 0 0"><button class="boton chico primario" data-g="${k}">Save</button>
        ${f.cms != null ? `<button class="boton chico secundario" data-x="${k}">Reset</button>` : ''}</div></td></tr>`).join('')
      || '<tr><td colspan="4" class="tenue">Nothing matches.</td></tr>'}</tbody></table>
    <div class="botonera">${pag ? '<button class="boton chico secundario" id="ant">‹ Previous</button>' : ''}
      <span class="tenue chico">${r.total} texts · page ${pag + 1} / ${Math.max(1, paginas)}</span>
      ${pag + 1 < paginas ? '<button class="boton chico secundario" id="sig">Next ›</button>' : ''}</div></div>`,
  `<form class="buscar-cms" id="fb"><input id="q" placeholder="Search text or id" value="${esc(q)}">
    <label class="chico"><input type="checkbox" id="solo" ${solo ? 'checked' : ''}> Only corrected</label><button class="boton chico secundario">Search</button></form>`);
  $('#fb').onsubmit = (ev) => { ev.preventDefault(); textosCms(tipo, $('#q').value, 0, $('#solo').checked); };
  if ($('#ant')) $('#ant').onclick = () => textosCms(tipo, q, pag - 1, solo);
  if ($('#sig')) $('#sig').onclick = () => textosCms(tipo, q, pag + 1, solo);
  const guardar = (k, texto) => { const f = r.filas[k];
    return hacer(() => api('/api/cms/texto', { tipo, id: f.id, campo: f.campo, texto }), texto ? 'Saved.' : 'Back to the default text.').then(() => textosCms(tipo, q, pag, solo)); };
  $$('[data-g]').forEach((b) => (b.onclick = () => guardar(+b.dataset.g, $(`textarea[data-k="${b.dataset.g}"]`).value)));
  $$('[data-x]').forEach((b) => (b.onclick = () => guardar(+b.dataset.x, null)));
}

async function registro() {
  const l = await api('/api/cms/logs');
  armazon('registro', 'Server log', `<div class="panel lista-log">${l.slice().reverse().map((x) =>
    `<div class="${x.nivel}"><span class="tenue">${new Date(x.t * 1000).toLocaleTimeString()} ${esc(x.de)}</span> ${esc(x.msg)}</div>`).join('') || '<p class="tenue">Empty.</p>'}</div>`,
  '<button class="boton chico secundario" id="re">Refresh</button>');
  $('#re').onclick = registro;
}
async function auditoria() {
  const l = await api('/api/cms/auditoria');
  armazon('auditoria', 'Audit trail', `<div class="panel">${l.length ? `<table class="grilla"><thead><tr><th>When</th><th>Who</th><th>What</th><th>Details</th></tr></thead><tbody>
    ${l.map((x) => `<tr><td>${horaLarga(x.fecha)}</td><td>${esc(x.autor)}</td><td><span class="pildora">${esc(x.accion)}</span></td><td class="tenue">${esc(x.detalle)}</td></tr>`).join('')}
    </tbody></table>` : '<p class="tenue">Nothing yet.</p>'}</div>`);
}

// ------------------------------------------------------------------ rutas
async function ruta() {
  const h = decodeURIComponent(location.hash.slice(1)) || 'resumen';
  const [a, b, ...c] = h.split('/');
  try {
    if (a === 'resumen') await resumen();
    else if (a === 'en-linea') await enLinea();
    else if (a === 'campos') await campos();
    else if (a === 'jugadores') await jugadores();
    else if (a === 'personaje') await personaje(b);
    else if (a === 'contenido' && b) await tabla(b);
    else if (a === 'contenido') await listaTablas();
    else if (a === 'fila') await fila(b, c.join('/'));
    else if (a === 'reglas') await reglas();
    else if (a === 'noticias') await noticias();
    else if (a === 'noticia') await noticias(b);
    else if (a === 'textos') await textosCms(b || 'item');
    else if (a === 'registro') await registro();
    else if (a === 'auditoria') await auditoria();
    else await resumen();
    scrollTo(0, 0);
  } catch (e) {
    if (e.codigo === 401 || e.codigo === 403) return login(e.message);
    aviso(e.message, true);
  }
}
async function iniciar() {
  if (!token()) return login();
  try { yo = await api('/api/auth/yo'); } catch (e) { return login(); }
  if (!yo.gm) return login('This account is not a Game Master.');
  if (!iniciar.ya) { iniciar.ya = true; addEventListener('hashchange', ruta); }
  ruta();
}
iniciar();
