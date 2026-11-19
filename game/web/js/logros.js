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
  E.logrosAviso = [...E.logrosAviso.slice(-3), { ...m, t: Date.now() }];
  setTimeout(() => { E.logrosAviso = E.logrosAviso.filter((x) => Date.now() - x.t < 6000); avisar(); }, 6100);   // (h) cuanto queda
});

export function LogrosAviso() {
  if (!UI.listo || !E.logrosAviso.length) return null;
  const cx = innerWidth / 2, cy = innerHeight / 2;
  return html`<div>${E.logrosAviso.map((x, k) => {
    const id = VENTANAS[k];
    return html`<${Wnd} id=${id} clave=${'logro' + k} x=${cx - 152} y=${cy - 144 - 70 * k} z=${55} b=${{
      [id + 1]: { texto: x.nombre }, [60108 + k]: { mostrar: true, ...(x.oculto ? { texto: 'Achieve hidden achievements!' } : {}) },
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
  if (!UI.listo || !(E.ventanas.logros && E.ventanas.logros.abierta)) return null;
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
