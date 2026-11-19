// Amigos, lista negra y correo: la ventana 2301 "Friends" (friend.l / mail.l) con sus pestanas Friends (2302),
// Blacklist (2303), Mail (3201: recibir 3205, escribir 3206, copias guardadas 3207) y Love diary (59825 -> 59839: hasta 5
// amantes en 59840..59844, con la plantilla 59826; la invitacion 59821, romper 59857, casarse 59850 y la propuesta 59870).
//   Friends: el arbol 2330 con Online(N) / Offline(N) y "Titulo(Nombre)(estado)"; 2304 agrega por nombre (2351),
//   2308 con el cursor sobre un jugador, 2309 borra (2372), 2311 susurra; 2314 el estado propio (lista 2334).
//   Blacklist: 2336 los ultimos con quien se susurro (del cliente) y 2337 la lista negra; 2322 / 2323 (2379 / 2381).
//   Mail: la lista 3214 (remitente, asunto, MM/DD) ordenable (3211..3213), el detalle (3217 / 3219 / 3220),
//   responder "RE: " (3221), reenviar "FW: " (3222), guardar en el navegador (3223), "Black name" (3224 -> 3291),
//   borrar (3225 -> 3281); escribir: destinatario 3232, copias 3234 (100 cada una, 3238), asunto 3236, cuerpo 3241,
//   "Keep a copy" 3240, enviar 3242, limpiar 3243. El icono 3351 avisa los no leidos.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, abrir, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, color } from './wnd.js';
import { tip } from './ui.js';
import { iconoUI } from './graphics.js';
import { ganchosEscena } from './scene.js';
import { esModerno } from './moderno.js';
import { SocialM } from './socialM.js';

const html = htm.bind(h);
E.amigos = null;
E.correos = [];
E.noLeidos = 0;
const st = () => (E.amigosUI ||= { tab: 2302, sel: null, negraSel: null, susSel: null, pag: 3205, mail: null, orden: [3213, -1],
  para: '', cc: '', asunto: '', cuerpo: '', guardar: false, dlg: null, nombre: '' });
const T = (k) => ((E.amigos && E.amigos.textos) || {})[k] || '';
const fmt = (s, ...a) => { for (const x of a) s = s.replace('%s', x); return s.replace(/\\n/g, '\n'); };

al('amigos', (m) => { E.amigos = m; });
al('amigo_pedido', (m) => { st().dlg = { tipo: 'pedido', texto: m.texto }; });
al('amor', (m) => { E.amor = m; });
al('amor_pedido', (m) => { st().dlg = { tipo: 'amor_pedido', texto: m.texto }; });
al('amor_propuesta', (m) => { st().dlg = { tipo: 'amor_propuesta', texto: m.texto }; });
al('amor_llamada', (m) => { st().dlg = { tipo: 'amor_llamada', texto: m.texto }; });     // Love Call (24250 / 948)
al('grabar_texto', (m) => { st().dlg = { tipo: 'grabar', k: m.k, destino: m.destino, max: m.max || 48 }; st().grabado = ''; });
const mandarGrabado = (d) => { const t = (st().grabado || '').trim(); if (t) mandar({ t: 'grabar', k: d.k, destino: d.destino, texto: t }); };
al('amor_casar', (m) => { st().dlg = { tipo: 'amor_casar', lista: m.lista, i: 0 }; });
al('pareja', (m) => { if (E.amor) E.amor.pareja = m.id; });
al('correos', (m) => { E.correos = m.lista; E.noLeidos = m.lista.filter((x) => !x.leido).length; });
al('correo', (m) => { const u = st(); u.mail = m; const c = E.correos.find((x) => x.id === m.id); if (c && !c.leido) { c.leido = true; E.noLeidos = Math.max(0, E.noLeidos - 1); } });
al('correo_nuevo', (m) => { E.noLeidos = m.no_leidos; E.correoPedir = true; });
al('correo_borrado', (m) => { if (m.ok) { E.correos = E.correos.filter((x) => x.id !== m.id); const u = st(); if (u.mail && u.mail.id === m.id) u.mail = null; } });
al('chat', (m) => {           // 2336: con quien se susurro (del cliente, hasta 100)
  if (m.canal !== 'susurro') return;
  const n = m.yo ? m.a : m.de; if (!n) return;
  E.susurros = [n, ...(E.susurros || []).filter((x) => x !== n)].slice(0, 100);
});

// el cursor de 2308: clic sobre un jugador lo invita
ganchosEscena.clic.push((ev, wx, wy, e) => {
  if (!E.cursorAmigo) return false;
  E.cursorAmigo = false;
  if (e && e.tipo === 'jugador' && e.id !== E.yo) mandar({ t: 'amigo_invitar', id: e.id });
  else aviso('Click a player to add as a friend.', 'malo');
  avisar();
  return true;
});

export function abrirAmigos(tab = 2302) {
  const v = (E.ventanas.amigos ||= {});
  v.abierta = !(v.abierta && st().tab === tab);
  st().tab = tab;
  if (v.abierta) { mandar({ t: 'amigos' }); if (tab === 3201) mandar({ t: 'correo', accion: 'lista' }); }
  avisar();
}

// ------------------------------------------------------------------ las ventanitas de confirmar
// En la interfaz moderna: el mismo pedido como una tarjeta (titulo, texto, botones; elegir pareja con flechas).
function DialogoM() {
  const u = st();
  const d = u.dlg;
  if (!d) return null;
  const cerrar = () => { u.dlg = null; avisar(); };
  const hacer = (f) => () => { f(); cerrar(); };
  const limpio = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').replace(/\\n/g, '\n');
  let titulo = '', cuerpo = '', bot = [];
  if (d.tipo === 'pedido') { titulo = 'Friend request'; cuerpo = limpio(d.texto);
    bot = [['Decline', () => mandar({ t: 'amigo_responder', ok: false })], ['Accept', () => mandar({ t: 'amigo_responder', ok: true }), 'principal']]; }
  else if (d.tipo === 'amor_pedido') { titulo = 'Love diary'; cuerpo = limpio(d.texto);
    bot = [['Decline', () => mandar({ t: 'amor', cod: 3 })], ['Accept', () => mandar({ t: 'amor', cod: 2 }), 'principal']]; }
  else if (d.tipo === 'amor_romper') { titulo = 'Say goodbye'; cuerpo = 'Are you sure you want to say goodbye?';
    bot = [['Cancel', () => {}], ['Say goodbye', () => mandar({ t: 'amor', cod: 6, arg: d.id }), 'peligro']]; }
  else if (d.tipo === 'amor_propuesta') { titulo = 'A proposal'; cuerpo = limpio(d.texto);
    bot = [['Not now', () => mandar({ t: 'amor', cod: 10 })], ['Yes, I do', () => mandar({ t: 'amor', cod: 9 }), 'principal']]; }
  else if (d.tipo === 'amor_llamada') { titulo = 'Love Call'; cuerpo = limpio(d.texto);
    bot = [['Stay here', () => mandar({ t: 'amor', cod: 24, arg: 0 })], ['Go to them', () => mandar({ t: 'amor', cod: 24, arg: 1 }), 'principal']]; }
  else if (d.tipo === 'grabar') {
    titulo = 'Engrave the Diamond';
    cuerpo = html`<div class="tenue" style="margin-bottom:6px">The words you want to engrave (your partner's ring will carry them after the wedding):</div>
      <input autofocus maxLength=${d.max} value=${u.grabado || ''} style="width:100%" placeholder="Up to ${d.max} characters"
      onInput=${(ev) => { u.grabado = ev.target.value; }} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') { mandarGrabado(d); cerrar(); } }} />`;
    bot = [['Cancel', () => {}], ['Engrave', () => mandarGrabado(d), 'principal']];
  }
  else if (d.tipo === 'amor_casar') {
    const n = d.lista.length, sel = d.lista[((d.i % n) + n) % n];
    titulo = 'Propose to…';
    cuerpo = html`<div class="tq-aj"><div class="tq-flechas"><button class="secundario" onClick=${() => { d.i -= 1; avisar(); }}>‹</button>
      <span><b>${sel ? sel.nombre : '—'}</b></span><button class="secundario" onClick=${() => { d.i += 1; avisar(); }}>›</button></div></div>`;
    bot = [['Cancel', () => mandar({ t: 'amor', cod: 11 })], ['Propose', () => { if (sel) mandar({ t: 'amor', cod: 8, nombre: sel.nombre }); }, 'principal']];
  } else if (d.tipo === 'agregar') {
    titulo = 'Add a friend';
    cuerpo = html`<input autofocus maxLength="12" placeholder="Player name" value=${u.nombre || ''} style="width:100%"
      onInput=${(ev) => { u.nombre = ev.target.value; }} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') { if (u.nombre.trim()) mandar({ t: 'amigo_invitar', nombre: u.nombre.trim() }); cerrar(); } }} />`;
    bot = [['Cancel', () => {}], ['Add', () => { if ((u.nombre || '').trim()) mandar({ t: 'amigo_invitar', nombre: u.nombre.trim() }); }, 'principal']];
  } else if (d.tipo === 'borrar') { titulo = 'Remove friend'; cuerpo = limpio(d.texto); bot = [['Cancel', () => {}], ['Remove', () => mandar({ t: 'amigo_borrar', id: d.id }), 'peligro']]; }
  else if (d.tipo === 'negra') { titulo = 'Block'; cuerpo = limpio(d.texto); bot = [['Cancel', () => {}], ['Block', () => mandar({ t: 'negra', nombre: d.nombre }), 'peligro']]; }
  else if (d.tipo === 'quitar') { titulo = 'Unblock'; cuerpo = limpio(d.texto); bot = [['Cancel', () => {}], ['Unblock', () => mandar({ t: 'negra', nombre: d.nombre, quitar: true }), 'principal']]; }
  else if (d.tipo === 'borrar_correo') { titulo = 'Delete mail'; cuerpo = 'Delete this mail?'; bot = [['Cancel', () => {}], ['Delete', () => mandar({ t: 'correo', accion: 'borrar', id: d.id }), 'peligro']]; }
  else if (d.tipo === 'mib') { titulo = 'Block sender'; cuerpo = limpio(d.texto); bot = [['Cancel', () => {}], ['Block', () => mandar({ t: 'negra', nombre: d.nombre }), 'peligro']]; }
  else if (d.tipo === 'estado') {
    titulo = 'Your status';
    cuerpo = html`<div class="tq-botones">${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => html`<button class="secundario chico" onClick=${() => { mandar({ t: 'amigo_estado', estado: k }); cerrar(); }}>${T(301 + k) || k}</button>`)}</div>`;
    bot = [['Close', () => {}]];
  } else return null;
  return html`<div class="m-velo" onMouseDown=${cerrar}></div>
    <div class="m-confirmar" style=${`left:${innerWidth / 2 - 160}px;top:${innerHeight / 2 - 100}px;width:320px`}>
      <div class="t">${titulo}</div><div style="margin:6px 0 10px;white-space:pre-line">${cuerpo}</div>
      <div class="botones">${bot.map(([t, f, cl]) => html`<button class=${cl || 'secundario'} onClick=${hacer(f)}>${t}</button>`)}</div>
    </div>`;
}
function Dialogo() {
  const u = st();
  const d = u.dlg;
  if (!d) return null;
  const cerrar = () => { u.dlg = null; avisar(); };
  const x = innerWidth / 2 - 75, y = innerHeight / 2 - 60, z = 60;
  if (d.tipo === 'pedido') {
    return html`<${Wnd} id=${2356} clave="amigo_pedido" x=${x} y=${y} z=${z} b=${{ 2357: { texto: d.texto },
      2358: { clic: () => { mandar({ t: 'amigo_responder', ok: true }); cerrar(); } },
      2359: { clic: () => { mandar({ t: 'amigo_responder', ok: false }); cerrar(); } } }} />`;
  }
  if (d.tipo === 'amor_pedido') {          // 59821: 2984 "%s invites you to add each other to your love diary."
    return html`<${Wnd} id=${59821} clave="amor_pedido" x=${x} y=${y} z=${z} b=${{ 59822: { texto: d.texto },
      59823: { clic: () => { mandar({ t: 'amor', cod: 2 }); cerrar(); } }, 59824: { clic: () => { mandar({ t: 'amor', cod: 3 }); cerrar(); } } }} />`;
  }
  if (d.tipo === 'amor_romper') {          // 59857: "Are you sure you want to say goodbye?" -> lovecommand('', 6, charId)
    return html`<${Wnd} id=${59857} clave="amor_romper" x=${x} y=${y} z=${z} b=${{
      59859: { clic: () => { mandar({ t: 'amor', cod: 6, arg: d.id }); cerrar(); } }, 59860: { clic: cerrar } }} />`;
  }
  if (d.tipo === 'amor_llamada') {         // 24250: 948 "Do you want to accept %s's summons and teleport to him?" -> netcommand(24, 1|0)
    return html`<${Wnd} id=${24250} clave="amor_llamada" x=${x} y=${y} z=${z} b=${{ 24251: { texto: d.texto },
      24252: { clic: () => { mandar({ t: 'amor', cod: 24, arg: 1 }); cerrar(); } }, 24253: { clic: () => { mandar({ t: 'amor', cod: 24, arg: 0 }); cerrar(); } } }} />`;
  }
  if (d.tipo === 'grabar') {               // 58851: "Please enter the words you want to engrave:" (58853, 48) -> C->S 0x53
    return html`<${Wnd} id=${58851} clave="grabar" x=${innerWidth / 2 - 200} y=${y} z=${z} b=${{
      58853: { valorEdit: u.grabado || '', onInput: (ev) => { u.grabado = ev.target.value.slice(0, d.max); } },
      58854: { clic: () => { mandarGrabado(d); cerrar(); } }, 58855: { clic: cerrar } }} />`;
  }
  if (d.tipo === 'amor_casar') {           // 59850: elegir con quien (3 < nivel < 100) -> 8 [nombre]; 11 cancela
    const n = d.lista.length, sel = d.lista[((d.i % n) + n) % n];
    return html`<${Wnd} id=${59850} clave="amor_casar" x=${x} y=${y} z=${z} b=${{ 59852: { texto: sel ? sel.nombre : '' },
      59853: { clic: () => { d.i -= 1; avisar(); } }, 59854: { clic: () => { d.i += 1; avisar(); } },
      59855: { clic: () => { if (sel) mandar({ t: 'amor', cod: 8, nombre: sel.nombre }); cerrar(); } },
      59856: { clic: () => { mandar({ t: 'amor', cod: 11 }); cerrar(); } } }} />`;
  }
  if (d.tipo === 'amor_propuesta') {       // 59870: "nombre:Are you willing to join hands with me for a lifetime?"
    return html`<${Wnd} id=${59870} clave="amor_propuesta" x=${x} y=${y} z=${z} b=${{ 59871: { texto: d.texto },
      59872: { clic: () => { mandar({ t: 'amor', cod: 9 }); cerrar(); } }, 59873: { clic: () => { mandar({ t: 'amor', cod: 10 }); cerrar(); } } }} />`;
  }
  if (d.tipo === 'agregar') {
    return html`<${Wnd} id=${2351} clave="amigo_agregar" x=${x} y=${y} z=${z} b=${{
      2353: { valorEdit: u.nombre, onInput: (ev) => { u.nombre = ev.target.value; } },
      2354: { clic: () => { if (u.nombre.trim()) mandar({ t: 'amigo_invitar', nombre: u.nombre.trim() }); cerrar(); } },
      2355: { clic: cerrar } }} />`;
  }
  const simple = { borrar: [2372, 2374, () => mandar({ t: 'amigo_borrar', id: d.id })],
    negra: [2379, 2380, () => mandar({ t: 'negra', nombre: d.nombre })],
    quitar: [2381, 2382, () => mandar({ t: 'negra', nombre: d.nombre, quitar: true })] }[d.tipo];
  if (simple) {
    return html`<${Wnd} id=${simple[0]} clave=${'amigo_' + d.tipo} x=${x} y=${y} z=${z} b=${{ 2373: { texto: d.texto },
      [simple[1]]: { clic: () => { simple[2](); cerrar(); } }, 2375: { clic: cerrar } }} />`;
  }
  if (d.tipo === 'borrar_correo') {
    return html`<${Wnd} id=${3281} clave="correo_borrar" x=${x} y=${y} z=${z} b=${{
      3283: { clic: () => { mandar({ t: 'correo', accion: 'borrar', id: d.id }); cerrar(); } }, 3284: { clic: cerrar } }} />`;
  }
  if (d.tipo === 'mib') {
    return html`<${Wnd} id=${3291} clave="correo_mib" x=${x} y=${y} z=${z} b=${{ 3292: { texto: d.texto },
      3293: { clic: () => { mandar({ t: 'negra', nombre: d.nombre }); cerrar(); } }, 3294: { clic: cerrar } }} />`;
  }
  if (d.tipo === 'estado') {
    return html`<${Wnd} id=${2334} clave="amigo_estado" x=${(E.ventanas.amigos?.x ?? 500) + 116} y=${(E.ventanas.amigos?.y ?? 20) + 60} z=${z} b=${{
      2335: { html: html`<div style="width:60px">${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => html`<div class="lista-fila" style="height:12px;cursor:pointer"
        onClick=${() => { mandar({ t: 'amigo_estado', estado: k }); cerrar(); }}>${T(301 + k)}</div>`)}</div>` } }} />`;
  }
  return null;
}

// ------------------------------------------------------------------ Love diary (59839)
// cada fila (plantilla 59826): 59827 retrato, 59833 el nombre (en linea / no), 59830 + 59831 el favor (contra 愛情 de
// level.xml), 59832 "Let the love heat up!" (3046 el objeto del nivel), 59834 romper, 59828 + 59861..59865 los corazones
// (nivel / 2 llenos 0xc36b y uno medio 0xc36c si es impar), 59829 "Companion" si estan casados (nivel >= 101)
function filaAmor(a, x) {
  const nv = x.nivel % 100, casados = x.nivel >= 101;
  const llenos = Math.floor(nv / 2), medio = nv % 2;
  return html`<div style="position:absolute;inset:0">
    <div style="position:absolute;left:66px;top:2px;width:108px;height:16px;cursor:pointer;color:${x.en_linea ? '#fff' : '#9a9a9a'}"
      onClick=${() => { st().amorSel = x.id; avisar(); }}>${x.nombre}</div>
    ${casados ? html`<div style="position:absolute;left:174px;top:2px;color:#ffccdd">Companion</div>` : ''}
    <div style="position:absolute;left:66px;top:21px;color:#ddd">Favorability</div>
    <div style="position:absolute;left:126px;top:23px;width:66px;height:12px;background:#311;border:1px solid #633"
      onMouseMove=${(ev) => tip(ev, html`<div>${casados && a.boda ? html`<div>Wedding anniversary: ${new Date(a.boda * 1000).toLocaleDateString()}</div>` : ''}
        <div>Likeability: ${x.pts}/${x.umbral}</div>${x.ult ? html`<div class="tenue">Last added time: ${new Date(x.ult * 1000).toLocaleString()}</div>` : ''}
        <div class="tenue" style="max-width:240px">When you don't care about the other person for more than two days, the favorability level will be reduced by 20.</div></div>`)}
      onMouseLeave=${() => tip(null)}>
      <div style=${`height:100%;width:${Math.min(100, (100 * x.pts) / Math.max(1, x.umbral))}%;background:#e06c8c`}></div></div>
    <img src=${iconoUI(50026)} style="position:absolute;left:218px;top:21px;width:16px;height:16px;cursor:pointer" draggable="false"
      onClick=${() => mandar({ t: 'amor', cod: 5, arg: x.id })}
      onMouseMove=${(ev) => tip(ev, nv >= 9 ? 'Reached the highest level' : `Let the love heat up!\nUpgrade conditions: ${x.objeto_nombre} x1`)} onMouseLeave=${() => tip(null)} />
    <img src=${iconoUI(50121)} style="position:absolute;left:218px;top:5px;width:16px;height:16px;cursor:pointer" draggable="false"
      onClick=${() => { st().dlg = { tipo: 'amor_romper', id: x.id }; avisar(); }} title="Return to the dead group" />
    <div style="position:absolute;left:66px;top:40px;color:#ddd">Love index:</div>
    <div style="position:absolute;left:148px;top:42px" title=${`Level ${nv} ${x.nivel_nombre}`}>${[...Array(llenos)].map((_, k) => html`<img src=${iconoUI(50027)} style=${`position:absolute;left:${k * 13}px;top:0;width:12px;height:12px`} draggable="false" />`)}
      ${medio ? html`<img src=${iconoUI(50028)} style=${`position:absolute;left:${llenos * 13}px;top:0;width:12px;height:12px`} draggable="false" />` : ''}</div>
  </div>`;
}
function diarioB() {
  const a = E.amor || { lista: [] };
  const b = {};
  for (let i = 0; i < 5; i++) {
    const x = a.lista[i];
    b[59840 + i] = x ? { mostrar: true, html: filaAmor(a, x) } : { mostrar: true };
  }
  // (nuestro) "Join love diary" del menu 2389 (OnClickChatOptionLove): por nombre, abajo de la pagina
  b[59845] = { mostrar: true, html: html`<div style="position:absolute;left:20px;top:452px;width:235px;display:flex;gap:4px">
    <input class="wnd-edit" style="flex:1;height:16px;color:#fff" placeholder="Name" value=${st().amorNombre || ''} onInput=${(ev) => { st().amorNombre = ev.target.value; }} />
    <button class="boton-chico" onClick=${() => { const n = (st().amorNombre || '').trim(); if (n) mandar({ t: 'amor', cod: 1, nombre: n }); }}>Join love diary</button></div>` };
  return b;
}

// ------------------------------------------------------------------ Friends (2302)
function Arbol() {
  const u = st(), a = E.amigos || { lista: [] };
  const on = a.lista.filter((x) => x.estado < 10), off = a.lista.filter((x) => x.estado >= 10);
  const fila = (x) => html`<div class=${'lista-fila' + (u.sel === x.id ? ' sel' : '')} style=${`color:${x.estado < 10 ? '#fff' : '#9a9a9a'}`}
      onClick=${() => { u.sel = x.id; avisar(); }}
      onDblClick=${() => { u.para = x.nombre; u.tab = 3201; u.pag = 3206; mandar({ t: 'correo', accion: 'lista' }); avisar(); }}
      onMouseMove=${x.estado < 10 ? (ev) => tip(ev, html`<div><b>${x.nombre}</b><div>${x.genero === 'g' ? 'Female' : 'Male'} · Level ${x.nivel}</div>
        <div class="tenue">${(E.clases || {})[x.clase] || ''}</div>${x.mapa ? html`<div class="tenue">${x.mapa}</div>` : ''}</div>`) : null}
      onMouseLeave=${() => tip(null)}>
    ${x.titulo ? `${x.titulo}(${x.nombre})` : x.nombre}${T(301 + Math.min(10, x.estado))}</div>`;
  return html`<div class="amigos-arbol" style="width:247px;height:363px">
    <div class="amigos-grupo">${T(226)}(${on.length})</div>${on.map(fila)}
    <div class="amigos-grupo">${T(227)}(${off.length})</div>${off.map(fila)}</div>`;
}

function Lista({ nombres, sel, onSel }) {
  return html`<div class="amigos-arbol" style="width:93px;height:420px">${nombres.map((n) => html`<div class=${'lista-fila' + (sel === n ? ' sel' : '')}
    onClick=${() => onSel(n)}>${n}</div>`)}</div>`;
}

// ------------------------------------------------------------------ Mail (3205 / 3206 / 3207)
const guardados = (k) => { try { return JSON.parse(localStorage.getItem('mao_correo_' + k) || '[]'); } catch { return []; } };
const guardar = (k, x) => { try { localStorage.setItem('mao_correo_' + k, JSON.stringify([...guardados(k), x].slice(-100))); } catch { /* sin almacenamiento */ } };
const mmdd = (t) => { const d = new Date(t * 1000); return `${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}`; };

function ListaCorreo({ filas, local }) {
  const u = st();
  const [col, dir] = u.orden;
  const k = { 3211: 'de', 3212: 'asunto', 3213: 'fecha' }[col];
  const orden = [...filas].sort((a, b) => (a[k] > b[k] ? 1 : a[k] < b[k] ? -1 : 0) * dir);
  return html`<div class="amigos-arbol" style="width:243px;height:132px">${orden.map((x) => html`<div
      class=${'lista-fila correo-fila' + (u.mail && u.mail.id === x.id ? ' sel' : '')} style=${x.leido || local ? '' : 'color:#ffe36a'}
      onClick=${() => { if (local) { u.mail = x; avisar(); } else mandar({ t: 'correo', accion: 'leer', id: x.id }); }}>
    <span style="width:77px">${local ? x.para || x.de : x.de}</span><span style="width:120px">${x.asunto}</span><span style="width:40px">${mmdd(x.fecha)}</span></div>`)}</div>`;
}

export function AmigosWnd() {
  const u = st();
  if (esModerno()) {
    if (u.tab === 3201 && E.correoPedir) { E.correoPedir = false; mandar({ t: 'correo', accion: 'lista' }); }
    return html`<div><${DialogoM} />${E.ventanas.amigos && E.ventanas.amigos.abierta ? html`<${SocialM} />` : ''}</div>`;
  }
  if (!UI.listo) return null;
  const out = [html`<${Dialogo} />`];
  if (E.noLeidos > 0) {
    out.push(html`<${Wnd} id=${3351} clave="correo_icono" x=${70} y=${0} z=${7} b=${{ 3352: { clic: () => abrirAmigos(3201), tip: 'You have unread mail' } }} />`);
  }
  if (!(E.ventanas.amigos && E.ventanas.amigos.abierta)) return html`<div>${out}</div>`;
  if (u.tab === 3201 && E.correoPedir) { E.correoPedir = false; mandar({ t: 'correo', accion: 'lista' }); }
  const a = E.amigos || { lista: [], negra: [], estado: 0 };
  const selA = a.lista.find((x) => x.id === u.sel);
  const tab = (id) => () => { u.tab = id; if (id === 3201) mandar({ t: 'correo', accion: 'lista' }); avisar(); };
  const b = {
    2319: { check: u.tab === 2302, clic: tab(2302) }, 2320: { check: u.tab === 2303, clic: tab(2303) },
    2321: { check: u.tab === 3201, clic: tab(3201) }, 59825: { check: u.tab === 59839, clic: () => { u.tab = 59839; mandar({ t: 'amor', cod: 0 }); avisar(); } },
    2302: { mostrar: u.tab === 2302, oculto: u.tab !== 2302 }, 2303: { mostrar: u.tab === 2303, oculto: u.tab !== 2303 },
    3201: { mostrar: u.tab === 3201, oculto: u.tab !== 3201 }, 59839: u.tab === 59839 ? { mostrar: true } : { oculto: true }, ...(u.tab === 59839 ? diarioB() : {}),
    1202: { oculto: true }, 12232: { oculto: true },
    // Friends
    2330: { html: html`<${Arbol} />` },
    2304: { clic: () => { u.dlg = { tipo: 'agregar' }; u.nombre = ''; avisar(); } },
    2308: { clic: () => { E.cursorAmigo = true; aviso('Click a player to add as a friend.', 'sistema'); } },
    2309: { clic: () => { if (!selA) return aviso('Please choose your friends correctly.', 'malo'); u.dlg = { tipo: 'borrar', id: selA.id, texto: fmt(T(200), selA.nombre) }; avisar(); } },
    2311: { clic: () => { if (selA) { E.susurroA = selA.nombre; E.chatTexto = `/w ${selA.nombre} `; aviso(`Whisper to ${selA.nombre}: type /w ${selA.nombre} message`, 'sistema'); } } },
    2314: { clic: () => { u.dlg = { tipo: 'estado' }; avisar(); } },
    2332: { html: html`<span style=${`color:${a.estado < 10 ? '#7f7' : '#aaa'}`}>●</span>` },
    2333: { texto: T(301 + a.estado).replace(/[()]/g, '') }, 2388: { texto: a.titulo || '' },
    // Blacklist
    2336: { html: html`<${Lista} nombres=${E.susurros || []} sel=${u.susSel} onSel=${(n) => { u.susSel = n; avisar(); }} />` },
    2337: { html: html`<${Lista} nombres=${a.negra || []} sel=${u.negraSel} onSel=${(n) => { u.negraSel = n; avisar(); }} />` },
    2340: { oculto: true },
    2322: { clic: () => { if (u.susSel) { u.dlg = { tipo: 'negra', nombre: u.susSel, texto: fmt(T(202), u.susSel) }; avisar(); } } },
    2323: { clic: () => { if (u.negraSel) { u.dlg = { tipo: 'quitar', nombre: u.negraSel, texto: fmt(T(203), u.negraSel) }; avisar(); } } },
    // Mail
    3205: { oculto: !(u.pag === 3205 || u.pag === 3207), mostrar: u.pag === 3205 || u.pag === 3207 },
    3206: { oculto: u.pag !== 3206, mostrar: u.pag === 3206 }, 3207: { oculto: true },
  };
  const pagina = (p) => () => { u.pag = p; u.mail = null; if (p === 3205) mandar({ t: 'correo', accion: 'lista' }); avisar(); };
  for (const id of [3226, 3227, 3228]) b[id] = { clic: pagina({ 3226: 3205, 3227: 3206, 3228: 3207 }[id]) };
  for (const id of [3211, 3212, 3213]) b[id] = { clic: () => { u.orden = [id, u.orden[0] === id ? -u.orden[1] : 1]; avisar(); } };
  const local = u.pag === 3207;
  const m = u.mail;
  Object.assign(b, {
    3214: { html: html`<${ListaCorreo} filas=${local ? guardados('send') : E.correos} local=${local} />` }, 3215: { oculto: true },
    3216: { texto: local ? 'Recipient' : 'Sender' }, 3211: { ...b[3211], texto: local ? 'Recipient' : 'Sender' },
    3217: { texto: m ? (local ? m.para : m.de) : '' }, 3219: { texto: m ? m.asunto : '' },
    3220: { html: html`<div class="correo-cuerpo">${m ? m.cuerpo || '' : ''}</div>` }, 3229: { oculto: true },
    3221: { apagado: !m || local, clic: () => { u.para = m.de; u.asunto = `RE: ${m.asunto}`.slice(0, 32); u.cuerpo = `\n\n> ${(m.cuerpo || '').split('\n').join('\n> ')}`; u.pag = 3206; avisar(); } },
    3222: { apagado: !m, clic: () => { u.para = ''; u.asunto = `FW: ${m.asunto}`.slice(0, 32); u.cuerpo = m.cuerpo || ''; u.pag = 3206; avisar(); } },
    3223: { apagado: !m || local, clic: () => { guardar('inbox', m); aviso('Letters are stored in your browser.', 'sistema'); } },
    3224: { apagado: !m || local, clic: () => { u.dlg = { tipo: 'mib', nombre: m.de, texto: fmt(T(205), m.de) }; avisar(); } },
    3225: { apagado: !m, clic: () => {
      if (local) { try { localStorage.setItem('mao_correo_send', JSON.stringify(guardados('send').filter((x) => x.id !== m.id))); } catch { /* */ } u.mail = null; avisar(); return; }
      u.dlg = { tipo: 'borrar_correo', id: m.id }; avisar();
    } },
    // escribir
    3231: { clic: () => { if (selA) { u.para = selA.nombre; avisar(); } } },
    3232: { valorEdit: u.para, onInput: (ev) => { u.para = ev.target.value; avisar(); } },
    3233: { tip: 'Names separated by ;' },
    3234: { html: html`<input class="wnd-edit" style="width:192px;height:16px;color:#fff" value=${u.cc} placeholder="name; name"
      onInput=${(ev) => { u.cc = ev.target.value; avisar(); }} />` },
    3236: { valorEdit: u.asunto, onInput: (ev) => { u.asunto = ev.target.value.slice(0, 32); } },
    3238: { texto: String(100 * u.cc.split(';').filter((x) => x.trim()).length),
      col: 100 * u.cc.split(';').filter((x) => x.trim()).length > (E.barras.oro || 0) ? '#f44' : undefined },
    3240: { check: u.guardar, clic: () => { u.guardar = !u.guardar; avisar(); } },
    3241: { html: html`<textarea class="correo-texto" maxlength="560" style="width:236px;height:262px" value=${u.cuerpo}
      onInput=${(ev) => { u.cuerpo = ev.target.value; }}></textarea>` }, 3244: { oculto: true },
    3242: { clic: () => {
      const cc = u.cc.split(';').map((x) => x.trim()).filter(Boolean);
      mandar({ t: 'correo', accion: 'enviar', para: u.para.trim(), asunto: u.asunto, cuerpo: u.cuerpo, cc });
      if (u.guardar && u.para.trim() && u.asunto && u.cuerpo.trim()) guardar('send', { id: Date.now(), para: u.para.trim(), de: u.para.trim(), asunto: u.asunto, cuerpo: u.cuerpo, fecha: Date.now() / 1000 });
    } },
    3243: { clic: () => { u.cuerpo = ''; avisar(); } },
  });
  out.push(html`<${Wnd} id=${2301} clave="amigos" x=${500} y=${20} arrastrable=${true} cerrar=${() => { E.ventanas.amigos.abierta = false; avisar(); }} b=${b} />`);
  return html`<div>${out}</div>`;
}
