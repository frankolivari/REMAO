// El gremio (guild.l). La ventana 572 "Guild" con cuatro pestanas (576 Bulletin -> 579, 577 Members -> 581, 578 Rep -> 693,
// 692 Skills -> 51500), la de crear 674 (con el selector de emblemas 799), la invitacion 650, invitar por nombre 632 y
// las confirmaciones 637 (echar, 644), 641 (traspasar, 645), 647 (salir 647 / disolver 648) y 703 (donar).
// "Guild [Alt+W]" (123): sin gremio, 665. Los permisos los decide isallowguild con lo que manda el servidor (yo.perm).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { iconoUI, iconoItem, iconoSkill } from './graphics.js';
import { tip } from './ui.js';
import { esModerno } from './moderno.js';
import { GremioM } from './gremioM.js';

const html = htm.bind(h);
// permisos (guild.txt)
export const P = { INVITE: 0x10000, KICK: 0x20000, PROMOTE: 0x40000, DEMOTE: 0x80000, ABDICATE: 0x100000, DISMISS: 0x200000,
  SET_RANK_NAME: 0x400000, CHANGE_PERM: 0x800000, UPDATE_BULLETIN: 0x1000000, UPDATE_LOGO: 0x2000000 };
const PANEL = [[576, 579], [577, 581], [578, 693], [692, 51500]];
export const llenar = (t, ...a) => { let s = String(t || ''); for (const x of a) s = s.replace(/%\s?[sd]/, x); return s.replace(/\\n/g, '\n'); };

E.gremio = null;
al('gremio', (m) => {
  if (!m.id) { E.gremio = null; E.gremioMiembros = []; if (E.gremioWnd) E.gremioWnd = null; return; }
  E.gremio = m;
});
al('gremio_miembros', (m) => { E.gremioMiembros = m.lista; });
E.territorios = null;           // territorios.vista (S->C 0x13F / 0x140 / 0x141 juntos)
al('territorios', (m) => { E.territorios = m; });
al('gremio_presi_cd', (m) => { if (E.gremio) E.gremio.presi_cd = m.cd; });
al('gremio_donaciones', (m) => { E.gremioDon = m.lista; });
al('gremio_crear', (m) => { E.gremioCrear = { fundador: m.fundador, nombre: '', logo: 1 }; });
al('gremio_creado', (m) => { if (m.codigo === 0) E.gremioCrear = null; });
al('gremio_invitacion', (m) => {
  if ((E.ajustes || {}).noGremio) { mandar({ t: 'gremio', ev: 1, b: 0 }); return; }   // la opcion NoGuild: no, solo
  E.gremioInv = { texto: m.texto, t0: Date.now() };
  setTimeout(() => { if (E.gremioInv && Date.now() - E.gremioInv.t0 >= 30000) { E.gremioInv = null; avisar(); } }, 30500);
});
al('gremio_cartel', (m) => { const e = E.ents.get(m.id); if (e) e.liga = m.gremio; });

export const yo = () => (E.gremio && E.gremio.yo) || { perm: 0, rango: 3 };
// isallowguild: el bit en mis permisos y las reglas sobre el miembro elegido
export function permite(p, m) {
  const y = yo();
  if (!(y.perm & p)) return false;
  if (!m) return p === P.INVITE || p === P.DISMISS || p === P.UPDATE_BULLETIN || p === P.UPDATE_LOGO || p === P.SET_RANK_NAME || p === P.CHANGE_PERM;
  if (p === P.KICK) return m.id !== y.id && m.rango > y.rango;
  if (p === P.PROMOTE) return m.rango >= 2 && m.rango > y.rango && m.id !== y.id;
  if (p === P.DEMOTE) return m.rango !== 0 && m.rango !== 3 && m.rango > y.rango;
  if (p === P.ABDICATE) return m.rango !== 0;
  return true;
}

export function abrirGremio() {
  if (E.gremioWnd) { E.gremioWnd = null; avisar(); return; }
  if (!E.gremio) { aviso((E.gremioTextos && E.gremioTextos[665]) || 'Not currently a member of a guild.', 'malo'); return; }
  E.gremioWnd = { pag: 0, vista: 0, orden: 0, sel: null, don: {}, soloDonables: false, boletin: null, confirma: null };
  mandar({ t: 'gremio', ev: 12 });
  avisar();
}
al('mapa', () => { E.gremioInv = null; });
// Wash Some Crystals (使用公式 20, 使用目標 技能): se abre la pestaña Skills para elegir la habilidad que baja
E.gremioBajar = null;
// Remove Crystal del gremio (6830): se elige la casilla de Mysteries en la pestaña Skills
E.gremioMistQuitar = null;
al('gremio_mist_quitar', (m) => {
  if (!E.gremio) { aviso('Not currently a member of a guild.', 'malo'); return; }
  E.gremioMistQuitar = m.k;
  if (!E.gremioWnd) abrirGremio();
  E.gremioWnd.pag = 3;
  aviso('Pick the guild Mystery to remove.', 'sistema');
  avisar();
});
al('gremio_bajar', (m) => {
  if (!E.gremio) { aviso('Not currently a member of a guild.', 'malo'); return; }
  E.gremioBajar = m.k;
  if (!E.gremioWnd) abrirGremio();
  E.gremioWnd.pag = 3;
  aviso('Pick the guild skill to lower (right click: cancel).', 'sistema');
  avisar();
});
// el emblema del gremio: 1..12 = icono 800 + logo; 0 = el PNG propio (gremio.subir_logo)
export const logoGremio = (g) => (g && !g.logo && g.id ? `/api/gremio/logo/${g.id}.png?v=${g.logo_v || 0}` : iconoUI(800 + ((g && g.logo) || 1)));
export function subirLogo() {
  const inp = Object.assign(document.createElement('input'), { type: 'file', accept: 'image/png' });
  inp.onchange = () => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    if (f.size > 24 * 1024) { aviso('The logo must be a PNG of at most 24 KB.', 'malo'); return; }
    const rd = new FileReader();
    rd.onload = () => mandar({ t: 'gremio_logo', png: rd.result });
    rd.readAsDataURL(f);
  };
  inp.click();
}
export const bajarSkill = (base) => { mandar({ t: 'gremio_bajar', k: E.gremioBajar, id: base }); E.gremioBajar = null; avisar(); };

// ------------------------------------------------------------------ crear (674) + emblemas (799)
function Emblemas({ x, y, elegir, cerrar }) {
  const b = {};
  for (let i = 0; i < 12; i++) b[801 + i] = { clic: () => { elegir(i + 1); cerrar(); } };
  return html`<${Wnd} id=${799} clave="gremio_logos" x=${x} y=${y} z=${60} b=${b} />`;
}
function CrearWnd() {
  const c = E.gremioCrear;
  if (!c) return null;
  const cerrar = () => { E.gremioCrear = null; avisar(); };
  const v = E.ventanas.gremio_crear || {};
  const b = {
    674: { texto: 'Create a guild' },
    676: { texto: c.fundador },
    678: { valorEdit: c.nombre, placeholder: 'max. 12', onInput: (ev) => { c.nombre = ev.target.value.slice(0, 12); } },
    680: { clic: () => { c.logos = !c.logos; avisar(); } },
    681: { icono: 800 + c.logo },
    682: { clic: () => mandar({ t: 'gremio_crear', nombre: c.nombre.trim(), logo: c.logo }) },
    683: { clic: cerrar },
  };
  return html`<${Wnd} id=${674} clave="gremio_crear" arrastrable=${true} cerrar=${cerrar} z=${50} b=${b} />
    ${c.logos ? html`<${Emblemas} x=${(v.x ?? 320) + 30} y=${(v.y ?? 240) + 130} elegir=${(n) => { c.logo = n; }} cerrar=${() => { c.logos = false; avisar(); }} />` : ''}`;
}

// ------------------------------------------------------------------ invitacion (650) e invitar (632)
function InvitacionWnd() {
  const i = E.gremioInv;
  if (!i) return null;
  const responder = (si) => { mandar({ t: 'gremio', ev: 1, b: si ? 1 : 0 }); E.gremioInv = null; avisar(); };
  return html`<${Wnd} id=${650} clave="gremio_inv" x=${Math.round(innerWidth / 2 - 75)} y=${Math.round(innerHeight / 2 - 120)} z=${70}
    b=${{ 651: { texto: i.texto }, 652: { clic: () => responder(true) }, 653: { clic: () => responder(false) } }} />`;
}

// ------------------------------------------------------------------ confirmaciones sobre la ventana
function Confirma({ w }) {
  const c = w.confirma;
  if (!c) return null;
  const v = E.ventanas.gremio || {};
  const cerrar = () => { w.confirma = null; avisar(); };
  const x = (v.x ?? 500) + 70, y = (v.y ?? 100) + 200, z = (v.z ?? 10) + 4;
  if (c.tipo === 'invitar') {
    return html`<${Wnd} id=${632} clave="gremio_c" x=${x} y=${y} z=${z} b=${{
      634: { valorEdit: c.nombre || '', onInput: (ev) => { c.nombre = ev.target.value; },
        onKeyDown: (ev) => { if (ev.key === 'Enter') { mandar({ t: 'gremio_invitar', nombre: c.nombre }); cerrar(); } } },
      635: { clic: () => { if (c.nombre) mandar({ t: 'gremio_invitar', nombre: c.nombre }); cerrar(); } }, 636: { clic: cerrar } }} />`;
  }
  const [id, txt, si] = { echar: [637, 638, 639], traspasar: [641, 642, 643], salir: [647, 648, 649], donar: [703, 704, 705] }[c.tipo];
  const no = c.tipo === 'donar' ? 706 : 640;
  return html`<${Wnd} id=${id} clave="gremio_c" x=${x} y=${y} z=${z} b=${{
    [txt]: c.texto != null ? { texto: c.texto } : {}, [si]: { clic: () => { c.si(); cerrar(); } }, [no]: { clic: cerrar } }} />`;
}

// ------------------------------------------------------------------ la ventana 572
export function haceCuanto(tx, m) {
  if (m.en_linea) return tx[2472];
  const d = Date.now() / 1000 - (m.ultima || 0);
  if (d < 3600) return tx[2473];
  if (d < 86400) return llenar(tx[2474], Math.floor(d / 3600));
  if (d < 30 * 86400) return llenar(tx[2475], Math.floor(d / 86400));
  if (d < 360 * 86400) return llenar(tx[2476], Math.floor(d / 1036800 * 12));
  return tx[2477];
}
// el ratio de recompensa: base por rango (40/30/20/10) + 6..60 segun el percentil de contribucion
export function ratio(m, lista) {
  const mas = lista.filter((x) => (x.contrib || 0) > (m.contrib || 0)).length + 1;
  const p = mas / Math.max(1, lista.length);
  return [40, 30, 20, 10][m.rango] + Math.max(6, 60 - Math.max(0, Math.ceil(p * 10) - 1) * 6);
}

function Boletin(g, w, b) {
  const editable = permite(P.UPDATE_BULLETIN);
  const txt = w.boletin ?? g.boletin ?? '';
  b[583] = { html: html`<textarea class="gremio-boletin" maxlength="511" readOnly=${!editable} value=${txt}
    onInput=${(ev) => { w.boletin = ev.target.value; }} />` };
  b[584] = editable ? { clic: () => { mandar({ t: 'gremio', ev: 10, texto: w.boletin ?? g.boletin ?? '' }); w.boletin = null; } } : { apagado: true };
  b[586] = permite(P.UPDATE_LOGO) ? { clic: () => { w.logos = !w.logos; avisar(); } } : { apagado: true };
  b[587] = permite(P.UPDATE_LOGO) ? { clic: subirLogo, tip: 'Upload your own PNG (up to 64 × 64 pixels, 24 KB)' } : { apagado: true };   // uploadguildlogo
  b[610] = g.logo ? { icono: 800 + g.logo, texto: '' }
    : { texto: '', html: html`<img src=${logoGremio(g)} style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain" />` };
  b[654] = { texto: g.nombre }; b[655] = { texto: g.fundador };
  b[656] = { texto: String(g.nivel) };
  b[657] = { valor: g.rep, max: Math.max(1, g.rep_sig || 1), tip: `${(g.rep || 0).toLocaleString('en-US')} / ${(g.rep_sig || 0).toLocaleString('en-US')}` };
  b[658] = { texto: `${g.n} / ${g.max}` };
  b[659] = { texto: `${g.territorios || 0} / 3` };
  [598, 599, 600, 601].forEach((id, r) => {
    b[id] = permite(P.SET_RANK_NAME) ? { valorEdit: (w.rangos && w.rangos[r]) ?? g.rangos[r],
      onInput: (ev) => { (w.rangos ||= [])[r] = ev.target.value.slice(0, 12); },
      onKeyDown: (ev) => { if (ev.key === 'Enter') { mandar({ t: 'gremio', ev: 9, a: r, texto: ev.target.value.slice(0, 12) }); ev.target.blur(); } } }
      : { html: html`<${Letras} t=${g.rangos[r]} w=${85} hh=${14} />`, clase: 'WND_CLASS_BASE' };
  });
  // casillas: appdata = rango x 10 + k (1 banco = bit 1, 2 plata = bit 2, 3 invitar = bit 4)
  // (el icono 1120 es nullshp: la casilla vacia la pone el fondo; marcada, el check 3240)
  const casilla = (r, k) => {
    const bit = [0, 1, 2, 4][k], on = !!(g.perm[r] & bit);
    const marca = on ? html`<img src=${iconoUI(3240)} draggable="false" style="position:absolute;left:0;top:0;pointer-events:none" />` : '';
    return permite(P.CHANGE_PERM) && r > 0 ? { icono: 0, html: marca, clic: () => mandar({ t: 'gremio', ev: 8, a: r, b: on ? g.perm[r] & ~bit : g.perm[r] | bit }) }
      : { icono: 0, html: marca };
  };
  [[602, 0, 1], [603, 0, 2], [604, 1, 1], [605, 1, 2], [606, 2, 1], [607, 2, 2], [608, 3, 1], [609, 3, 2],
    [56011, 0, 3], [56012, 1, 3], [56013, 2, 3], [56014, 3, 3]].forEach(([id, r, k]) => { b[id] = casilla(r, k); });
}

function Miembros(g, w, b) {
  const tx = g.textos || {};
  const lista = (E.gremioMiembros || []).slice();
  const col2 = (m) => (w.vista === 0 ? m.clase_nombre : w.vista === 1 ? (m.contrib || 0).toLocaleString('en-US') : '');
  const col3 = (m) => (w.vista === 0 ? g.rangos[m.rango] : w.vista === 1 ? `${ratio(m, lista)}%` : haceCuanto(tx, m));
  const clave = [(m) => m.nivel, (m) => m.nombre.toLowerCase(), (m) => String(col2(m)), (m) => (w.vista === 2 ? -(m.en_linea ? 1e12 : m.ultima) : m.rango)][w.orden];
  lista.sort((p, q) => { const a = clave(p), c = clave(q); return (a < c ? -1 : a > c ? 1 : 0) * (w.asc ? 1 : -1) || p.rango - q.rango; });
  const sel = lista.find((m) => m.id === w.sel);
  b[613] = { clic: () => ordenar(w, 0) }; b[614] = { clic: () => ordenar(w, 1) };
  b[615] = { texto: [tx[2159] || 'Class', tx[2161] || 'Contribute', ''][w.vista], clic: () => ordenar(w, 2) };
  b[616] = { texto: [tx[2160] || 'Class', tx[2162] || 'Reward ratio', tx[2471] || 'Last online'][w.vista], clic: () => ordenar(w, 3) };
  [617, 618, 619, 620].forEach((id, i) => { b[id] = w.orden === i ? { html: html`<img src=${iconoUI(w.asc ? 3272 : 3271)} draggable="false" style="position:absolute;left:0;top:0" />` } : { oculto: true }; });
  b[56003] = { texto: [tx[2479] || 'Show rep', tx[2480] || 'Show online', tx[2478] || 'Show class'][w.vista], clic: () => { w.vista = (w.vista + 1) % 3; avisar(); } };
  const cel = (x, ancho, t, col, al = 'left') => html`<div style=${`position:absolute;left:${x}px;top:0`}><${Letras} t=${String(t ?? '')} col=${col} tam=${12} alinear=${al} w=${ancho} hh=${18} /></div>`;
  b[621] = { html: html`<div class="gremio-lista">${lista.map((m) => {
    const col = m.en_linea ? color(30012) : '#9a9a9a';
    return html`<div class=${'gremio-fila' + (m.id === w.sel ? ' sel' : '')} onClick=${() => { w.sel = m.id; avisar(); }}>
      ${cel(0, 26, m.nivel, col, 'center')}${cel(29, 76, m.nombre, col)}${cel(108, 66, col2(m), col)}${cel(177, 74, col3(m), col)}</div>`;
  })}</div>` };
  b[622] = { oculto: true }; b[623] = { oculto: true };
  b[624] = permite(P.INVITE) ? { clic: () => { w.confirma = { tipo: 'invitar', nombre: '' }; avisar(); } } : { apagado: true };
  b[631] = { apagado: true, tip: 'Type the name with Invite members' };
  const confirmar = (tipo, texto, si) => () => { w.confirma = { tipo, texto, si }; avisar(); };
  b[625] = sel && permite(P.KICK, sel) ? { clic: confirmar('echar', llenar(tx[644], sel.nombre), () => mandar({ t: 'gremio', ev: 2, a: sel.id })) } : { apagado: true };
  b[626] = sel && permite(P.PROMOTE, sel) ? { clic: () => mandar({ t: 'gremio', ev: 4, a: sel.id }) } : { apagado: true };
  b[627] = sel && permite(P.DEMOTE, sel) ? { clic: () => mandar({ t: 'gremio', ev: 5, a: sel.id }) } : { apagado: true };
  b[628] = sel && permite(P.ABDICATE, sel) && sel.id !== yo().id ? { clic: confirmar('traspasar', llenar(tx[645], sel.nombre), () => mandar({ t: 'gremio', ev: 6, a: sel.id })) } : { apagado: true };
  b[629] = permite(P.DISMISS) && g.territorios ? { clic: () => { w.renuncia = { sel: null }; mandar({ t: 'territorios' }); avisar(); } } : { apagado: true };
  const disolver = permite(P.DISMISS);
  b[630] = { tip: disolver ? tx[671] : tx[670],
    clic: confirmar('salir', disolver ? tx[648] : tx[647], () => mandar({ t: 'gremio', ev: disolver ? 7 : 3 })) };
  b[56015] = { apagado: true };
}
function ordenar(w, k) { if (w.orden === k) w.asc = !w.asc; else { w.orden = k; w.asc = k === 1; } avisar(); }

function Rep(g, w, b) {
  const don = E.gremioDon;
  if (!don) { mandar({ t: 'gremio_donar' }); E.gremioDon = []; }
  const tengo = (id) => ((E.bolsa && E.bolsa.bolsa) || []).reduce((s, x) => s + (x && x.id === id ? x.cant : 0), 0);
  const filas = (don || []).filter((d) => !w.soloDonables || tengo(d.item) >= d.cant);
  const disp = filas.reduce((s, d) => s + (w.don[d.id] || 0) * d.fama, 0);
  const sel = filas.find((d) => d.id === w.donSel);
  b[695] = { html: html`<div class="gremio-don">${filas.map((d) => {
    const it = (E.itemsInfo && E.itemsInfo[d.item]) || null;
    const max = Math.floor(tengo(d.item) / Math.max(1, d.cant));
    return html`<div class=${'gremio-don-fila' + (d.id === w.donSel ? ' sel' : '')} onClick=${() => { w.donSel = d.id; avisar(); }}
        onMouseMove=${(ev) => tip(ev, `${d.cant} per unit: +${d.fama} rep. You can donate ${max}.`)} onMouseLeave=${() => tip(null)}>
      <img src=${iconoItem(d.icono || (it && it.icono))} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      <${Letras} t=${`${d.nombre || `Item ${d.item}`} x${d.cant}`} w=${150} hh=${16} />
      <span class="gremio-don-n">${w.don[d.id] || 0} / ${max}</span></div>`;
  })}</div>` };
  b[696] = { oculto: true };
  b[697] = { check: w.soloDonables, estado: w.soloDonables ? 'down' : undefined, clic: () => { w.soloDonables = !w.soloDonables; avisar(); } };
  const max = sel ? Math.floor(tengo(sel.item) / Math.max(1, sel.cant)) : 0;
  b[698] = sel ? { valorEdit: String(w.don[sel.id] || 0), onInput: (ev) => { w.don[sel.id] = Math.max(0, Math.min(max, parseInt(ev.target.value, 10) || 0)); avisar(); } } : { valorEdit: '0' };
  b[699] = { oculto: true };
  b[701] = { texto: disp.toLocaleString('en-US') };
  b[702] = disp > 0 ? { clic: () => { w.confirma = { tipo: 'donar', si: () => {
    mandar({ t: 'gremio_donar', lista: Object.entries(w.don).filter(([, n]) => n > 0).map(([id, n]) => ({ id: +id, n })) }); w.don = {}; } }; avisar(); } } : { apagado: true };
  b[708] = { texto: (yo().contrib || 0).toLocaleString('en-US') };
  b[56007] = { texto: '0' }; b[56008] = { texto: '0' }; b[56009] = { texto: '0' };
}

function Skills(g, w, b) {
  const inf = g.skills_info || {};
  b[51506] = { texto: String(g.sp || 0) };
  const orbes = Math.floor((g.nivel + 1) / 2);
  for (let i = 0; i < 10; i++) b[51800 + i] = i < orbes ? { mostrar: true, estado: i < (g.orbes || 0) ? 'down' : 'normal' } : { oculto: true };
  (g.columnas || []).forEach((col, c) => col.forEach((base, k) => {
    const nv = +(g.skills[base] || 0), id = nv ? base + nv - 1 : base, x = inf[id] || {};
    const sig = inf[base + nv];
    b[51511 + c * 20 + k] = { mostrar: true, html: html`<img src=${iconoSkill(x.icono)} draggable="false"
        style=${`position:absolute;left:0;top:0;width:36px;height:36px;${nv ? '' : 'filter:grayscale(1) brightness(.6)'}`}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${x.nombre}</b> (${nv}/2)<div style="white-space:pre-wrap">${x.texto}</div>
          ${sig && nv < 2 ? html`<div class="tenue">Next: ${sig.nombre}</div>` : ''}
          ${c === 2 && nv && yo().rango === 0 ? html`<div style="color:#5dff5d">Double-click to use it on the guild members on this map.</div>` : ''}</div>`)} onMouseLeave=${() => tip(null)}
        onDblClick=${c === 2 && nv && yo().rango === 0 ? () => mandar({ t: 'gremio_presi', id: base }) : undefined}
        onClick=${E.gremioBajar != null && nv ? () => bajarSkill(base) : undefined}
        onContextMenu=${E.gremioBajar != null ? (ev) => { ev.preventDefault(); E.gremioBajar = null; avisar(); } : undefined}
        onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` };
    b[51601 + c * 20 + k] = { mostrar: true, texto: `${nv}` };
    b[51701 + c * 20 + k] = yo().rango === 0 && nv < 2 && (g.sp || 0) > 0 ? { mostrar: true, clic: () => mandar({ t: 'gremio_skill', id: base }) } : { oculto: true };
  }));
  // la columna Mysteries (51571..51578): lo puesto, candado si la casilla esta cerrada (en la interfaz moderna se ponen)
  (g.misterios || []).forEach((m, i) => {
    const abierta = (g.mist_abiertas || [])[i];
    b[51571 + i] = { mostrar: true, html: m ? html`<img src=${iconoSkill(m.icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px"
        onMouseMove=${(ev) => tip(ev, html`<div><b>${m.nombre}</b><div style="white-space:pre-wrap">${m.texto}</div></div>`)} onMouseLeave=${() => tip(null)} />`
      : html`<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:.7"
        onMouseMove=${(ev) => tip(ev, abierta ? 'Empty guild Mystery slot (set it from the modern interface).' : `Locked: open it with "Guild secrets: Level ${i + 1} Slot".`)}
        onMouseLeave=${() => tip(null)}>${abierta ? '' : '🔒'}</div>` };
  });
  b[51508] = { apagado: true, tip: 'Guild Mysteries are set from the modern interface.' };
}

// 57800: renunciar a un territorio (57803 el desplegable, 57801 Give up -> evento 33 [mapa], 57802 Cancel)
function Renuncia({ w, g, x, y }) {
  const propios = ((E.territorios && E.territorios.lista) || []).filter((t) => t.dueno && t.dueno.id === g.id);
  const sel = propios.find((t) => t.mapa === w.renuncia.sel);
  const cerrar = () => { w.renuncia = null; avisar(); };
  return html`<${Wnd} id=${57800} clave="gremio_renuncia" x=${x} y=${y} z=${60} b=${{
    57805: { texto: 'Please select the territory you want to give up:' },
    57803: { html: html`<select style="position:absolute;inset:0;width:100%;font-size:11px" value=${w.renuncia.sel || ''}
        onChange=${(ev) => { w.renuncia.sel = +ev.target.value || null; avisar(); }}>
      <option value="">Please select territory</option>${propios.map((t) => html`<option value=${t.mapa}>${t.nombre}</option>`)}</select>` },
    57801: sel ? { clic: () => { mandar({ t: 'gremio', ev: 33, a: 0, b: sel.mapa }); cerrar(); } } : { apagado: true },
    57802: { clic: cerrar } }} />`;
}
function GremioWnd() {
  const g = E.gremio, w = E.gremioWnd;
  if (g && w && esModerno()) return html`<${GremioM} />`;
  if (!UI.listo || !g || !w) return null;
  const b = {};
  PANEL.forEach(([t, p], i) => {
    b[t] = { check: w.pag === i, clic: () => { w.pag = i; w.confirma = null; if (i === 1) mandar({ t: 'gremio', ev: 13 }); avisar(); } };
    b[p] = w.pag === i ? { mostrar: true } : { oculto: true };
  });
  b[580] = { oculto: true };
  if (w.pag === 0) Boletin(g, w, b);
  else if (w.pag === 1) Miembros(g, w, b);
  else if (w.pag === 2) Rep(g, w, b);
  else Skills(g, w, b);
  const v = E.ventanas.gremio || {};
  return html`<${Wnd} id=${572} clave="gremio" x=${500} y=${100} arrastrable=${true} cerrar=${() => { E.gremioWnd = null; avisar(); }} b=${b} />
    <${Confirma} w=${w} />
    ${w.renuncia ? html`<${Renuncia} w=${w} g=${g} x=${(v.x ?? 500) + 60} y=${(v.y ?? 100) + 120} />` : ''}
    ${w.logos ? html`<${Emblemas} x=${(v.x ?? 500) + 30} y=${(v.y ?? 100) + 150}
      elegir=${(n) => mandar({ t: 'gremio', ev: 17, b: n })} cerrar=${() => { w.logos = false; avisar(); }} />` : ''}`;
}

// la interfaz moderna: crear un gremio (nombre + uno de los 12 emblemas a la vista) y la invitacion como tarjeta
function CrearM() {
  const c = E.gremioCrear;
  if (!c) return null;
  const cerrar = () => { E.gremioCrear = null; avisar(); };
  const crear = () => { if (c.nombre.trim()) mandar({ t: 'gremio_crear', nombre: c.nombre.trim(), logo: c.logo }); };
  return html`<div class="m-velo" onMouseDown=${cerrar}></div>
    <div class="m-confirmar" style=${`left:${innerWidth / 2 - 180}px;top:${innerHeight / 2 - 170}px;width:360px`}>
      <div class="t">Create a guild</div>
      <div class="tenue chico-txt" style="margin:4px 0 8px">Founder: <b>${c.fundador}</b></div>
      <input autofocus maxLength="12" placeholder="Guild name (max. 12)" value=${c.nombre} style="width:100%"
        onInput=${(ev) => { c.nombre = ev.target.value.slice(0, 12); avisar(); }} onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') crear(); }} />
      <div class="gc-emblemas">${Array.from({ length: 12 }, (_, i) => html`<button class=${'gc-emb' + (c.logo === i + 1 ? ' sel' : '')}
        onClick=${() => { c.logo = i + 1; avisar(); }}><img src=${iconoUI(800 + i + 1)} /></button>`)}</div>
      <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button>
        <button class="principal" disabled=${!c.nombre.trim()} onClick=${crear}>Create</button></div>
    </div>`;
}
function InvitacionM() {
  const i = E.gremioInv;
  if (!i) return null;
  const responder = (si) => { mandar({ t: 'gremio', ev: 1, b: si ? 1 : 0 }); E.gremioInv = null; avisar(); };
  return html`<div class="m-confirmar" style=${`left:${innerWidth / 2 - 160}px;top:${innerHeight / 2 - 110}px;width:320px`}>
    <div class="t">Guild invitation</div><div style="margin:6px 0 10px;white-space:pre-line">${String(i.texto || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '')}</div>
    <div class="botones"><button class="secundario" onClick=${() => responder(false)}>Decline</button>
      <button class="principal" onClick=${() => responder(true)}>Join</button></div></div>`;
}

export function GremioWnds() {
  if (esModerno()) return html`<${CrearM} /><${InvitacionM} /><${GremioWnd} />`;
  return html`<${CrearWnd} /><${InvitacionWnd} /><${GremioWnd} />`;
}
