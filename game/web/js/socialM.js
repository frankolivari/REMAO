// Amigos, correo, Love diary y bloqueados en la interfaz moderna: los mismos mensajes que la 2301 (amigos.js), en una
// ventana pensada para usarse rapido:
//   Friends: tu estado arriba; los amigos agrupados (en linea primero) con nivel, clase y mapa; al pasar el mouse,
//     Whisper / Mail / Remove; abajo agregar por nombre o eligiendo a alguien en el mapa
//   Mail: la bandeja a la izquierda (no leidos en negrita), la carta a la derecha con Reply / Forward / Block / Delete,
//     y Compose (para, copias a 100 de plata cada una, asunto, texto, guardar una copia en el navegador)
//   Love diary: hasta 5 amantes con el favor, los corazones, "Let the love heat up!" y despedirse
//   Blocked: con quien susurraste ultimamente (para bloquearlo) y la lista negra
import { h } from 'preact';
import { useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar } from './network.js';
import { iconoUI } from './graphics.js';
import { tip, Ventana } from './ui.js';
import { susurrarM } from './moderno.js';

const html = htm.bind(h);
const st = () => (E.amigosUI ||= { tab: 2302, sel: null, negraSel: null, susSel: null, pag: 3205, mail: null, orden: [3213, -1],
  para: '', cc: '', asunto: '', cuerpo: '', guardar: false, dlg: null, nombre: '' });
const T = (k) => ((E.amigos && E.amigos.textos) || {})[k] || '';
const fmt = (s, ...a) => { for (const x of a) s = s.replace('%s', x); return s.replace(/\\n/g, '\n'); };
const ESTADO = (k) => T(301 + Math.min(10, k)).replace(/[()]/g, '') || (k < 10 ? 'Online' : 'Offline');
const guardados = (k) => { try { return JSON.parse(localStorage.getItem('mao_correo_' + k) || '[]'); } catch { return []; } };
const guardar = (k, x) => { try { localStorage.setItem('mao_correo_' + k, JSON.stringify([...guardados(k), x].slice(-100))); } catch { /* */ } };
const fecha = (t) => new Date(t * 1000).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });

function confirmar(titulo, texto, si, hacer) {
  E.confirmar = { titulo, texto, si, hacer: () => hacer() };
  avisar();
}

function Amigos() {
  const u = st(), a = E.amigos || { lista: [] };
  const [q, setQ] = useState('');
  const [nuevo, setNuevo] = useState('');
  const busca = q.trim().toLowerCase();
  const filtro = (x) => !busca || x.nombre.toLowerCase().includes(busca);
  const on = a.lista.filter((x) => x.estado < 10 && filtro(x)), off = a.lista.filter((x) => x.estado >= 10 && filtro(x));
  const fila = (x) => html`<div class=${'sm-fila' + (x.estado < 10 ? '' : ' off') + (u.sel === x.id ? ' sel' : '')} key=${x.id}
      onClick=${() => { u.sel = x.id; avisar(); }}>
    <i class=${'sm-punto' + (x.estado < 10 ? ' on' : '')}></i>
    <div class="sm-quien"><b>${x.nombre}</b>${x.titulo ? html`<span class="sm-tit">${x.titulo}</span>` : ''}
      <small>${x.estado < 10 ? [`Lv ${x.nivel}`, (E.clases || {})[x.clase], x.mapa, x.estado ? ESTADO(x.estado) : ''].filter(Boolean).join(' · ') : 'Offline'}</small></div>
    <div class="sm-acc">
      ${x.estado < 10 ? html`<button class="secundario chico" title="Whisper" onClick=${(ev) => { ev.stopPropagation(); susurrarM(x.nombre); }}>💬</button>` : ''}
      <button class="secundario chico" title="Send mail" onClick=${(ev) => { ev.stopPropagation(); u.para = x.nombre; u.tab = 3201; u.pag = 3206; avisar(); }}>✉</button>
      <button class="secundario chico peligro" title="Remove friend" onClick=${(ev) => { ev.stopPropagation();
        confirmar('Remove friend', fmt(T(200) || 'Remove %s from your friends?', x.nombre), 'Remove', () => mandar({ t: 'amigo_borrar', id: x.id })); }}>✕</button>
    </div>
  </div>`;
  const agregar = () => { const n = nuevo.trim(); if (n) { mandar({ t: 'amigo_invitar', nombre: n }); setNuevo(''); } };
  return html`<div class="sm-cuerpo">
    <label class="mm-buscar"><span>⌕</span><input placeholder="Find a friend…" value=${q} onInput=${(ev) => setQ(ev.target.value)} onKeyDown=${(ev) => ev.stopPropagation()} /></label>
    <div class="sm-lista">
      ${on.length ? html`<h6>Online · ${on.length}</h6>${on.map(fila)}` : ''}
      ${off.length ? html`<h6>Offline · ${off.length}</h6>${off.map(fila)}` : ''}
      ${!a.lista.length ? html`<div class="mm-nada">No friends yet. Add someone by name below, or right click a name in the chat.</div>` : ''}
    </div>
    <div class="sm-pie">
      <input placeholder="Character name" value=${nuevo} onInput=${(ev) => setNuevo(ev.target.value)} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') agregar(); }} />
      <button class="chico" onClick=${agregar}>Add friend</button>
      <button class="secundario chico" title="Then click a player on the map" onClick=${() => { E.cursorAmigo = true; aviso('Click a player to add as a friend.', 'sistema'); }}>Pick on map</button>
    </div>
  </div>`;
}

function Correo() {
  const u = st();
  const local = u.pag === 3207;
  const m = u.mail;
  const filas = [...(local ? guardados('send') : E.correos || [])].sort((a, b) => b.fecha - a.fecha);
  const nCc = u.cc.split(';').filter((x) => x.trim()).length;
  if (u.pag === 3206) {
    const enviar = () => {
      const cc = u.cc.split(';').map((x) => x.trim()).filter(Boolean);
      if (!u.para.trim() || !u.asunto.trim()) return aviso('Write a recipient and a subject.', 'malo');
      mandar({ t: 'correo', accion: 'enviar', para: u.para.trim(), asunto: u.asunto, cuerpo: u.cuerpo, cc });
      if (u.guardar && u.cuerpo.trim()) guardar('send', { id: Date.now(), para: u.para.trim(), de: u.para.trim(), asunto: u.asunto, cuerpo: u.cuerpo, fecha: Date.now() / 1000 });
      u.pag = 3205; u.cuerpo = ''; u.asunto = ''; u.cc = ''; avisar();
    };
    const parar = (ev) => ev.stopPropagation();
    return html`<div class="sm-cuerpo sm-escribir">
      <div class="sm-campo"><span>To</span><input value=${u.para} onInput=${(ev) => { u.para = ev.target.value; }} onKeyDown=${parar} list="sm-amigos" />
        <datalist id="sm-amigos">${((E.amigos && E.amigos.lista) || []).map((x) => html`<option value=${x.nombre} />`)}</datalist></div>
      <div class="sm-campo"><span>Copies</span><input placeholder="name; name (100 silver each)" value=${u.cc} onInput=${(ev) => { u.cc = ev.target.value; avisar(); }} onKeyDown=${parar} />
        ${nCc ? html`<small class=${100 * nCc > (E.barras.oro || 0) ? 'falta' : 'tenue'}>${100 * nCc} silver</small>` : ''}</div>
      <div class="sm-campo"><span>Subject</span><input maxLength="32" value=${u.asunto} onInput=${(ev) => { u.asunto = ev.target.value.slice(0, 32); }} onKeyDown=${parar} /></div>
      <textarea maxLength="560" placeholder="Write your letter…" value=${u.cuerpo} onInput=${(ev) => { u.cuerpo = ev.target.value; }} onKeyDown=${parar}></textarea>
      <div class="sm-pie"><label class="sm-check"><input type="checkbox" checked=${u.guardar} onChange=${(ev) => { u.guardar = ev.currentTarget.checked; avisar(); }} /> Keep a copy</label>
        <span class="espacio"></span>
        <button class="secundario chico" onClick=${() => { u.pag = 3205; avisar(); }}>Cancel</button>
        <button class="principal" onClick=${enviar}>Send</button></div>
    </div>`;
  }
  return html`<div class="sm-cuerpo">
    <div class="sm-correo-cab">
      <div class="seg"><button class=${!local ? 'activo' : 'secundario'} onClick=${() => { u.pag = 3205; u.mail = null; mandar({ t: 'correo', accion: 'lista' }); avisar(); }}>Inbox${E.noLeidos ? ` (${E.noLeidos})` : ''}</button>
        <button class=${local ? 'activo' : 'secundario'} onClick=${() => { u.pag = 3207; u.mail = null; avisar(); }}>Sent copies</button></div>
      <span class="espacio"></span>
      <button class="chico" onClick=${() => { u.pag = 3206; u.para = u.para || ''; avisar(); }}>✎ Compose</button>
    </div>
    <div class="sm-correo">
      <div class="sm-bandeja">${filas.map((x) => html`<div class=${'sm-carta' + (m && m.id === x.id ? ' sel' : '') + (x.leido || local ? '' : ' nueva')} key=${x.id}
          onClick=${() => { if (local) { u.mail = x; avisar(); } else mandar({ t: 'correo', accion: 'leer', id: x.id }); }}>
        <div><b>${local ? x.para : x.de}</b><span>${fecha(x.fecha)}</span></div><small>${x.asunto}</small></div>`)}
        ${!filas.length ? html`<div class="mm-nada">${local ? 'No saved copies.' : 'No mail.'}</div>` : ''}</div>
      <div class="sm-lectura">${m ? html`
        <div class="sm-lectura-cab"><b>${m.asunto}</b><small>${local ? `To ${m.para}` : `From ${m.de}`} · ${new Date(m.fecha * 1000).toLocaleString('en-GB')}</small></div>
        <div class="sm-texto">${m.cuerpo || ''}</div>
        <div class="sm-pie">
          ${!local ? html`<button class="chico" onClick=${() => { u.para = m.de; u.asunto = `RE: ${m.asunto}`.slice(0, 32); u.cuerpo = `\n\n> ${(m.cuerpo || '').split('\n').join('\n> ')}`; u.pag = 3206; avisar(); }}>Reply</button>` : ''}
          <button class="secundario chico" onClick=${() => { u.para = ''; u.asunto = `FW: ${m.asunto}`.slice(0, 32); u.cuerpo = m.cuerpo || ''; u.pag = 3206; avisar(); }}>Forward</button>
          ${!local ? html`<button class="secundario chico" title="Add the sender to your blacklist" onClick=${() => confirmar('Block sender', fmt(T(205) || 'Block %s?', m.de), 'Block', () => mandar({ t: 'negra', nombre: m.de }))}>Block</button>` : ''}
          <span class="espacio"></span>
          <button class="secundario chico peligro" onClick=${() => {
            if (local) { try { localStorage.setItem('mao_correo_send', JSON.stringify(guardados('send').filter((x) => x.id !== m.id))); } catch { /* */ } u.mail = null; avisar(); return; }
            confirmar('Delete mail', 'Delete this letter?', 'Delete', () => mandar({ t: 'correo', accion: 'borrar', id: m.id }));
          }}>Delete</button></div>` : html`<div class="mm-nada">Select a letter to read it.</div>`}</div>
    </div>
  </div>`;
}

function Amor() {
  const a = E.amor || { lista: [] };
  const [n, setN] = useState('');
  const unir = () => { const x = n.trim(); if (x) { mandar({ t: 'amor', cod: 1, nombre: x }); setN(''); } };
  return html`<div class="sm-cuerpo">
    <div class="sm-lista">${a.lista.map((x) => {
      const nv = x.nivel % 100, casados = x.nivel >= 101;
      return html`<div class="sm-amor" key=${x.id}>
        <div class="sm-amor-cab"><i class=${'sm-punto' + (x.en_linea ? ' on' : '')}></i><b>${x.nombre}</b>${casados ? html`<span class="sm-chip">Companion</span>` : ''}
          <span class="espacio"></span><span class="sm-corazones" title=${`Level ${nv} ${x.nivel_nombre || ''}`}>${[...Array(9)].map((_, k) => html`<i class=${k < Math.floor(nv / 2) ? 'lleno' : k === Math.floor(nv / 2) && nv % 2 ? 'medio' : ''}>♥</i>`)}</span></div>
        <div class="sm-favor" onMouseMove=${(ev) => tip(ev, html`<div>Likeability ${x.pts} / ${x.umbral}${x.ult ? html`<div class="tenue">Last added ${new Date(x.ult * 1000).toLocaleString()}</div>` : ''}
            <div class="tenue" style="max-width:240px">Not caring about each other for more than two days lowers the favorability by 20.</div></div>`)} onMouseLeave=${() => tip(null)}>
          <i style=${`width:${Math.min(100, (100 * x.pts) / Math.max(1, x.umbral))}%`}></i></div>
        <div class="sm-pie"><button class="chico" disabled=${nv >= 9} title=${nv >= 9 ? 'Reached the highest level' : `Needs ${x.objeto_nombre || 'the item'} x1`}
            onClick=${() => mandar({ t: 'amor', cod: 5, arg: x.id })}>♥ Let the love heat up!</button>
          <span class="espacio"></span>
          <button class="secundario chico peligro" onClick=${() => confirmar('Say goodbye', 'Are you sure you want to say goodbye?', 'Goodbye', () => mandar({ t: 'amor', cod: 6, arg: x.id }))}>Say goodbye</button></div>
      </div>`;
    })}
      ${!a.lista.length ? html`<div class="mm-nada">Your love diary is empty. Invite someone special below (up to 5).</div>` : ''}</div>
    <div class="sm-pie"><input placeholder="Character name" value=${n} onInput=${(ev) => setN(ev.target.value)} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') unir(); }} />
      <button class="chico" onClick=${unir}>Invite to love diary</button></div>
  </div>`;
}

function Bloqueados() {
  const u = st(), a = E.amigos || { negra: [] };
  const recientes = (E.susurros || []).filter((n) => !(a.negra || []).includes(n));
  return html`<div class="sm-cuerpo sm-dos">
    <div><h6>Recent whispers</h6><div class="sm-lista">${recientes.map((n) => html`<div class="sm-fila" key=${n}><b>${n}</b><span class="espacio"></span>
        <button class="secundario chico peligro" onClick=${() => confirmar('Block', fmt(T(202) || 'Block %s?', n), 'Block', () => mandar({ t: 'negra', nombre: n }))}>Block</button></div>`)}
      ${!recientes.length ? html`<div class="mm-nada">Nobody yet.</div>` : ''}</div></div>
    <div><h6>Blacklist · ${(a.negra || []).length}</h6><div class="sm-lista">${(a.negra || []).map((n) => html`<div class="sm-fila" key=${n}><b>${n}</b><span class="espacio"></span>
        <button class="secundario chico" onClick=${() => confirmar('Unblock', fmt(T(203) || 'Unblock %s?', n), 'Unblock', () => mandar({ t: 'negra', nombre: n, quitar: true }))}>Unblock</button></div>`)}
      ${!(a.negra || []).length ? html`<div class="mm-nada">Nobody is blocked.</div>` : ''}</div></div>
  </div>`;
}

export function SocialM() {
  const u = st(), a = E.amigos || { lista: [], estado: 0 };
  const [menu, setMenu] = useState(false);
  const cerrar = () => { E.ventanas.amigos.abierta = false; avisar(); tip(null); };
  const tab = (id) => () => { u.tab = id; if (id === 3201) mandar({ t: 'correo', accion: 'lista' }); if (id === 59839) mandar({ t: 'amor', cod: 0 }); avisar(); };
  const on = a.lista.filter((x) => x.estado < 10).length;
  const T2 = [[2302, `Friends${on ? ` · ${on}` : ''}`], [3201, `Mail${E.noLeidos ? ` · ${E.noLeidos}` : ''}`], [59839, 'Love diary'], [2303, 'Blocked']];
  return html`<${Ventana} id="amigos" clase="social" titulo="Social" ancho=${560} x0=${Math.max(10, innerWidth / 2 - 280)} y0=${80} cerrar=${cerrar}>
    <div class="sm">
      <div class="sm-cab">
        <div class="sm-yo"><button class="secundario chico" onClick=${() => setMenu(!menu)}><i class=${'sm-punto' + (a.estado < 10 ? ' on' : '')}></i>${ESTADO(a.estado)} ▾</button>
          ${menu ? html`<div class="m-panel sm-menu">${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => html`<button class="secundario" onClick=${() => { mandar({ t: 'amigo_estado', estado: k }); setMenu(false); }}>${ESTADO(k)}</button>`)}</div>` : ''}</div>
        <div class="m-pestanas sm-pest">${T2.map(([id, n]) => html`<button class=${u.tab === id ? 'activa' : ''} onClick=${tab(id)}>${n}</button>`)}</div>
      </div>
      ${u.tab === 2302 ? html`<${Amigos} />` : u.tab === 3201 ? html`<${Correo} />` : u.tab === 59839 ? html`<${Amor} />` : html`<${Bloqueados} />`}
    </div>
  </${Ventana}>`;
}
