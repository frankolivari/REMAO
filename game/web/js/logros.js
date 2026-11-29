// Logros (achievement.l; lo que hace el exe en re/notas_logros.md):
//   el aviso de logro cumplido (CreateAchFinishWnd: 60100 / 60102 / 60104 / 60106, uno arriba del otro; el nombre en
//   60101+2s, la medalla llena 60034+5*dificultad en 60112+s y, en los ocultos, "Achieve hidden achievements!" 2974)
//   la ventana 60001 (Alt+H / boton 60189): 18 botones de categoria (60014..60031 = 次類別), la cabecera 60009, 6 filas
//   (60032..: nombre 60040+4i, descripcion 60041+4i, premio 60042+4i, medalla 60039+4i = 60030 + 5*dif + prog/25,
//   "Progress: %d%%" 60063+i), "Statistics" (60010: el panel 60128) y ocultar los cumplidos (60011: 2976 / 2977)
//   el menu de titulos 60122 (los 稱號 de los cumplidos; Sure 60126 -> el titulo bajo el nombre).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { useState } from 'preact/hooks';
import { iconoUI } from './graphics.js';
import { Ventana } from './ui.js';
import { esModerno } from './moderno.js';
import { al } from './network.js';
import { Wnd, UI, texto } from './wnd.js';
import { mandar } from './network.js';

const html = htm.bind(h);
const VENTANAS = [60100, 60102, 60104, 60106];
E.logrosAviso = [];
E.logros = null;
al('logros', (m) => { E.logros = m; });
al('titulo', (m) => { const e = E.ents.get(m.id); if (e) e.titulo = m.titulo; });
al('logro', (m) => {
  if (E.logros) { E.logros.prog[m.id] = 100; }
  // una rafaga (subir varios niveles de golpe): las 3 ultimas y "+N more" en la mas vieja que queda
  const tapadas = E.logrosAviso.length >= 3 ? E.logrosAviso.length - 2 + (E.logrosAviso[0].mas || 0) : 0;
  E.logrosAviso = [...E.logrosAviso.slice(-2), { ...m, t: Date.now() }];
  if (tapadas) E.logrosAviso[0] = { ...E.logrosAviso[0], mas: tapadas };
  setTimeout(() => { E.logrosAviso = E.logrosAviso.filter((x) => Date.now() - x.t < 6000); avisar(); }, 6100);   // (h) cuanto queda
});

// en la interfaz moderna: tarjetas que bajan arriba a la derecha (abajo del mapa), una debajo de otra; clic abre la ventana
function LogrosAvisoM() {
  const DIF = ['Easy', 'Normal', 'Hard', 'Legendary'];
  return html`<div class="lg-toasts">${E.logrosAviso.map((x) => html`<div class=${'lg-toast d' + (x.dif || 0)} key=${x.t}
      onClick=${() => abrirLogros()}>
    <img src=${iconoUI(60034 + 5 * (x.dif || 0))} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    <div><small>${x.oculto ? 'Hidden achievement unlocked' : 'Achievement unlocked'} · ${DIF[x.dif || 0] || ''}</small>
      <b>${x.nombre}</b>${x.desc ? html`<span>${limpiar(x.desc)}</span>` : ''}${x.mas ? html`<em class="lg-mas">+${x.mas} more · click to see all</em>` : ''}</div>
  </div>`)}</div>`;
}
export function LogrosAviso() {
  if (!E.logrosAviso.length) return null;
  if (esModerno()) return html`<${LogrosAvisoM} />`;
  if (!UI.listo) return null;
  const cx = innerWidth / 2, cy = innerHeight / 2;
  return html`<div>${E.logrosAviso.map((x, k) => {
    const id = VENTANAS[k];
    return html`<${Wnd} id=${id} clave=${'logro' + k} x=${cx - 152} y=${cy - 144 - 70 * k} z=${55} b=${{
      [id + 1]: { texto: x.nombre }, [60108 + k]: { mostrar: true, ...(x.oculto ? { texto: 'Hidden achievement' } : {}) },
      [60112 + k]: { icono: 60034 + 5 * (x.dif || 0) },
    }} />`;
  })}</div>`;
}

// ------------------------------------------------------------------ la ventana 60001
const PRINCIPAL = [60002, 60003, 60004, 60005, 60006, 60007];
const st = () => (E.logrosUI ||= { sub: 0, desde: 0, ocultar: false, stats: false, titulos: false, tituloSel: null });
export function abrirLogros() {
  const v = (E.ventanas.logros ||= {});
  v.abierta = !v.abierta;
  if (v.abierta) mandar({ t: 'logros' });
  avisar();
}
const hecho = (id) => (E.logros && E.logros.prog[id] >= 100);
function visibles(cat, sub, ocultar) {
  // FUN_005b1240: del id mas alto al mas bajo; 顯示 是 si su 完成成就編號顯示 esta cumplido (y los 關閉此成就 solo
  // cumplidos), 完成後顯示 solo cumplidos, 否 nunca
  return cat.filter((d) => d.sub === sub && d.vis > 0
    && (d.vis === 2 ? hecho(d.id) : (!d.antes || hecho(d.antes)) && (!d.cerrado || hecho(d.id)))
    && !(ocultar && hecho(d.id))).sort((a, b) => b.id - a.id);
}

export function LogrosWnd() {
  if (!(E.ventanas.logros && E.ventanas.logros.abierta)) return null;
  if (esModerno() || !UI.listo) return html`<${LogrosM} />`;
  const u = st(), L = E.logros;
  const T = (k) => ((L && L.textos) || {})[k] || '';
  const cat = (L && L.catalogo) || [];
  const lista = visibles(cat, u.sub, u.ocultar);
  const desde = Math.max(0, Math.min(Math.max(0, lista.length - 6), u.desde));
  const b = {
    60009: { texto: `${texto(PRINCIPAL[Math.floor(u.sub / 3)])} - ${texto(60014 + u.sub)}` },
    60010: { clic: () => { u.stats = !u.stats; avisar(); } },
    60011: { texto: u.ocultar ? T(2976) : T(2977), clic: () => { if (!u.stats) { u.ocultar = !u.ocultar; u.desde = 0; avisar(); } } },
    60128: { oculto: !u.stats, mostrar: u.stats },
    60038: { oculto: u.stats || lista.length <= 6 },
  };
  for (let k = 0; k < 18; k++) b[60014 + k] = { check: u.sub === k, clic: () => { u.sub = k; u.desde = 0; u.stats = false; avisar(); } };
  for (let i = 0; i < 6; i++) {
    const d = !u.stats && lista[desde + i];
    if (!d) { b[60032 + i] = { oculto: true }; continue; }
    const p = (L.prog[d.id] || 0), ok = p >= 100;
    const premio = [...d.bonos.filter(([t]) => t >= 0).map(([t, v]) => `${T([561, 2129, 2114, 2117, 2125, 2126, 594, 2122, 2121, 2266, 562, 2115, 2116, 2118, 2119, 2120, 2128, 2123, 2124][t])}+${v} `),
      d.premio, d.titulo ? `${T(2960)}:${d.titulo.replace(/^\/c[$#][0-9a-fA-F]+/, '').replace('/c*', '')}` : ''].filter(Boolean).join(' ');
    const cobrado = (L.cobrados || []).includes(d.id);
    b[60032 + i] = { mostrar: true };
    b[60040 + 4 * i] = { texto: d.nombre };
    b[60041 + 4 * i] = { texto: d.desc };
    b[60042 + 4 * i] = { texto: premio, col: !ok ? 'rgb(160,160,160)' : (!d.premio || cobrado) ? 'rgb(120,255,120)' : 'rgb(255,0,0)' };
    b[60039 + 4 * i] = { icono: 60030 + 5 * d.dif + Math.floor(Math.min(100, p) / 25) };
    b[60063 + i] = { texto: T(3024).replace('%d%%', `${p}%`).replace('%d', p) };
  }
  if (u.stats) {                    // el panel de estadisticas (FUN_0051df40)
    for (let m = 0; m < 6; m++) {
      const de = cat.filter((d) => Math.floor(d.sub / 3) === m && d.vis > 0);
      const h = de.filter((d) => hecho(d.id)).length;
      b[60139 + m] = { texto: `${de.length ? Math.round(100 * h / de.length) : 0}%` };
    }
    for (let dd = 0; dd < 4; dd++) b[60145 + dd] = { texto: String(cat.filter((d) => d.dif === dd && d.vis > 0 && hecho(d.id)).length) };
    const tot = new Array(19).fill(0);
    for (const d of cat) if (hecho(d.id)) for (const [t, v] of d.bonos) if (t >= 0) tot[t] += v;
    tot.forEach((v, t) => { b[60170 + t] = { texto: String(v) }; });
  }
  const conTitulo = cat.filter((d) => d.titulo && hecho(d.id)).sort((a, b) => a.id - b.id);
  return html`<div onWheel=${(ev) => { u.desde = Math.max(0, Math.min(Math.max(0, lista.length - 6), desde + Math.sign(ev.deltaY))); avisar(); }}>
    <${Wnd} id=${60001} clave="logros" x=${50} y=${50} arrastrable=${true} cerrar=${() => { E.ventanas.logros.abierta = false; avisar(); }} b=${b} />
    ${u.titulos ? html`<${Wnd} id=${60122} clave="logros_titulo" x=${innerWidth / 2 - 117} y=${innerHeight / 2 - 72} z=${60} b=${{
      60124: { html: html`<div class="amigos-arbol" style="width:200px;height:80px">${conTitulo.map((d) => html`<div
        class=${'lista-fila' + (u.tituloSel === d.id ? ' sel' : '')} onClick=${() => { u.tituloSel = d.id; avisar(); }}>${d.titulo.replace(/^\/c[$#][0-9a-fA-F]+/, '').replace('/c*', '')}</div>`)}</div>` },
      60125: { oculto: true },
      60126: { clic: () => { if (u.tituloSel) mandar({ t: 'logro_titulo', id: u.tituloSel }); u.titulos = false; avisar(); } },
      60127: { clic: () => { u.titulos = false; avisar(); } } }} />` : ''}
  </div>`;
}
export function abrirTitulos() { if (!E.logros) mandar({ t: 'logros' }); st().titulos = true; avisar(); }

// ------------------------------------------------------------------ la version de la interfaz moderna
// Lo mismo que la 60001 (las 6 categorias x 3 subcategorias, los mismos filtros de visibilidad, el premio, los titulos y
// las estadisticas) en HTML: todas las de la subcategoria en una lista con su barra de progreso, una busqueda en todas,
// el % de cada categoria y el resumen arriba.
// sin los textos del cliente (el mundo propio): los nombres de las categorias, subcategorias y bonos
const CAT_EN = ['General', 'Instances', 'Quests', 'Systems', 'Luck', 'Other'];
const SUB_EN = ['General', 'Character', 'Skills', 'Normal', 'Extra', 'Special', 'Main story', 'Side quests', 'Other', 'Combat',
  'Happiness', 'Events', 'Treasure', 'Equipment', 'Mystery', 'Pets', 'Mounts', 'Exploration'];
const BONO_EN = ['Max HP', 'Attack', 'Defense', 'Accuracy', 'Block', 'Critical', 'Attack speed', 'Fire resistance', 'Lightning resistance',
  'Direct damage', 'Max MP', 'Magic attack', 'Magic defense', 'Agility', 'Constitution', 'Spirit', 'Move speed', 'Ice resistance', 'Shadow resistance'];
const BONO_T = [561, 2129, 2114, 2117, 2125, 2126, 594, 2122, 2121, 2266, 562, 2115, 2116, 2118, 2119, 2120, 2128, 2123, 2124];
const limpiar = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').trim();
function LogrosM() {
  const u = st(), L = E.logros;
  const [q, setQ] = useState('');
  const T = (k) => ((L && L.textos) || {})[k] || '';
  const cerrar = () => { E.ventanas.logros.abierta = false; avisar(); };
  if (!L) return html`<${Ventana} id="logros" titulo="Achievements" ancho=${860} cerrar=${cerrar}><div class="tenue" style="padding:30px">Loading…</div></${Ventana}>`;
  const cat = L.catalogo || [];
  const vis = cat.filter((d) => d.vis > 0);
  const hechos = vis.filter((d) => hecho(d.id));
  const nombreSub = (k) => texto(60014 + k) || SUB_EN[k] || `#${k + 1}`;
  const nombreCat = (m) => texto(PRINCIPAL[m]) || CAT_EN[m] || `#${m + 1}`;
  // las subcategorias sin logros no se muestran (el mundo propio tiene pocas); si la elegida quedo vacia, la primera con algo
  const conLogros = new Set(vis.map((d) => d.sub));
  if (conLogros.size && !conLogros.has(u.sub)) u.sub = Math.min(...conLogros);
  const pct = (l) => (l.length ? Math.round(100 * l.filter((d) => hecho(d.id)).length / l.length) : 0);
  const busca = q.trim().toLowerCase();
  const lista = busca ? vis.filter((d) => (d.nombre + ' ' + d.desc).toLowerCase().includes(busca) && (!d.antes || hecho(d.antes) || hecho(d.id)) && !(u.ocultar && hecho(d.id)))
    .sort((a, b) => b.id - a.id).slice(0, 120) : visibles(cat, u.sub, u.ocultar);
  const medallas = [0, 1, 2, 3].map((dd) => vis.filter((d) => d.dif === dd && hecho(d.id)).length);
  const conTitulo = cat.filter((d) => d.titulo && hecho(d.id)).sort((a, b) => a.id - b.id);
  const premio = (d) => {
    const bonos = d.bonos.filter(([t]) => t >= 0).map(([t, v]) => `${T(BONO_T[t]) || BONO_EN[t]} +${v}`);
    return { bonos, item: d.premio, titulo: d.titulo ? limpiar(d.titulo) : '' };
  };
  const tarjeta = (d) => {
    const p = Math.min(100, L.prog[d.id] || 0), ok = p >= 100, pr = premio(d);
    const cobrado = (L.cobrados || []).includes(d.id);
    return html`<div class=${'lg-tarjeta' + (ok ? ' hecho' : '')} key=${d.id}>
      <img class="lg-medalla" src=${iconoUI(60030 + 5 * (d.dif || 0) + Math.floor(p / 25))} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      <div class="lg-txt">
        <div class="lg-nombre">${d.nombre}${ok ? html`<span class="lg-ok">✓</span>` : ''}</div>
        <div class="lg-desc">${d.desc}</div>
        <div class="lg-barra"><i style=${`width:${p}%`}></i><span>${p}%</span></div>
        ${pr.bonos.length || pr.item || pr.titulo ? html`<div class="lg-premio">
          ${pr.bonos.map((x) => html`<span class="bono">${x}</span>`)}
          ${pr.item ? html`<span class=${'item' + (ok && !cobrado ? ' pendiente' : '')} title=${ok && !cobrado ? 'Claim it from the achievement appraiser' : ''}>🎁 ${pr.item}</span>` : ''}
          ${pr.titulo ? html`<span class="titulo">${T(2960) || 'Title'}: ${pr.titulo}</span>` : ''}
        </div>` : ''}
      </div></div>`;
  };
  return html`<${Ventana} id="logros" titulo="Achievements" ancho=${Math.min(900, innerWidth - 30)} cerrar=${cerrar}>
    <div class="lg">
      <header class="lg-cab">
        <div class="lg-total"><b>${hechos.length}</b><span>of ${vis.length} achievements</span>
          <div class="lg-barra grande"><i style=${`width:${pct(vis)}%`}></i><span>${pct(vis)}%</span></div></div>
        <div class="lg-medallas">${medallas.map((n, dd) => html`<span title="Completed at this difficulty"><img src=${iconoUI(60034 + 5 * dd)} />${n}</span>`)}</div>
        <span class="espacio"></span>
        <label class="mm-buscar"><span>⌕</span><input placeholder="Search achievements…" value=${q} onInput=${(ev) => setQ(ev.target.value)}
          onKeyDown=${(ev) => ev.stopPropagation()} /></label>
        <label class="fila chico-txt"><input type="checkbox" checked=${u.ocultar} onChange=${(ev) => { u.ocultar = ev.target.checked; avisar(); }} /> Hide completed</label>
        <button class="secundario chico" disabled=${!conTitulo.length} onClick=${() => { u.titulos = !u.titulos; avisar(); }}>Titles (${conTitulo.length})</button>
      </header>
      <div class="lg-cuerpo">
        <nav class="lg-nav">${[0, 1, 2, 3, 4, 5].map((m) => {
          const deCat = vis.filter((d) => Math.floor(d.sub / 3) === m);
          if (!deCat.length) return null;
          return html`<div class="lg-cat"><div class="lg-cat-n"><span>${nombreCat(m)}</span><small>${pct(deCat)}%</small></div>
            ${[0, 1, 2].filter((j) => conLogros.has(m * 3 + j)).map((j) => { const k = m * 3 + j, deSub = vis.filter((d) => d.sub === k);
              return html`<button class=${!busca && u.sub === k ? 'activa' : ''} onClick=${() => { u.sub = k; setQ(''); avisar(); }}>
                ${nombreSub(k)}<span>${deSub.filter((d) => hecho(d.id)).length}/${deSub.length}</span></button>`; })}</div>`;
        })}</nav>
        <section class="lg-lista">
          ${u.titulos ? html`<div class="lg-titulos"><b>Choose the title shown under your name</b>
            <div>${conTitulo.map((d) => html`<button class=${L.titulo === d.id ? 'activa' : ''} onClick=${() => { mandar({ t: 'logro_titulo', id: d.id }); L.titulo = d.id; u.titulos = false; avisar(); }}>${limpiar(d.titulo)}</button>`)}</div></div>` : ''}
          <div class="lg-sub">${busca ? `${lista.length} results` : `${nombreCat(Math.floor(u.sub / 3))} · ${nombreSub(u.sub)}`}</div>
          ${lista.map(tarjeta)}
          ${!lista.length ? html`<div class="tenue" style="padding:30px;text-align:center">${u.ocultar ? 'Everything here is completed.' : 'Nothing here yet.'}</div>` : ''}
        </section>
      </div>
    </div>
  </${Ventana}>`;
}
