// Descomponer (57700 "Decomposition and fusion", pestana Break down 57750; Alt+X / 45001): se arrastra el equipo azul o
// amarillo a la casilla 57754, Break down (57752) confirma en 57730 y los resultados quedan en 57755..57759 hasta "Get them
// all" (57751). Pestana Fusion (57703): principal 57713, secundario 57714, producto 57715; Fusion (57710) confirma en
// 57720 con 2522 y 2523 / 2524 segun la vista previa del cliente (FUN_00518710); con dos mascotas, 2792 y los 融合* de la
// secundaria. El catalizador 57712 solo admite 6839 / 7098 / 9972 (el Pet Juice duplica lo que pasa la secundaria).
// Ver game/server/descomponer.py.
import { h } from 'preact';
import { useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
E.descomp = null;
E.fusion = null;
al('descomp', (m) => { if (E.descompWnd) E.descomp = m; });
al('fusion', (m) => { if (E.descompWnd) E.fusion = m; });

// Lo que muestra la confirmacion de la fusion (FUN_00518710): n = verdes del principal; mejoras = los del secundario que
// superan al del principal del mismo tipo, mas (si n < 5) los tipos nuevos del secundario. 0 -> 2524; n >= 5 -> 2523.
const valorDe = (vs, t) => { const x = vs.find((v) => v.tipo === t); return x ? x.valor : 0; };
// dos mascotas: 2792 "Are you sure you want to fuse pets?" + "Secundaria (HP +x, MP +y, ...)" con sus 融合* != 0
const ETIQ = { hp_max: 'HP', mp_max: 'MP', atk: 'Attack', directo: 'Direct damage', def: 'Defense', matk: 'Magic attack', mdef: 'Magic defense',
  precision: 'Accuracy', agilidad: 'Agility', bloqueo: 'Block', critico: 'Critical', res_fuego: 'Fire resistance', res_hielo: 'Ice resistance',
  res_rayo: 'Lightning resistance', res_corrosion: 'Corrosion resistance', estamina: 'Body resistance', alma: 'Mind resistance' };
function textoFusion(prin, sec) {
  if (prin && prin.mascota && sec && sec.mascota) {
    const l = Object.entries(sec.mascota.fusion || {}).map(([k, v]) => `${ETIQ[k] || k} +${v}`).join(', ');
    return `Are you sure you want to fuse pets?\n${sec.mascota.nombre}${l ? ` (${l})` : ''}`;
  }
  const a = (prin && prin.verdes) || [], b = (sec && sec.verdes) || [];
  let mejoras = 0;
  for (const v of a) if (valorDe(b, v.tipo) > valorDe(a, v.tipo)) mejoras++;
  if (a.length < 5) for (const v of b) if (!valorDe(a, v.tipo)) mejoras++;
  let s = 'Are you sure you want to fuse items?';
  if (!mejoras) s += '\n(The main equipment will not have any strengthening effect.)';
  else if (a.length >= 5) s += '\n(The main equipment can be enhanced, but new attributes will not be added.)';
  return s;
}
export function abrirDescomp() {
  if (E.descompWnd) { E.descompWnd = null; avisar(); return; }
  E.descompWnd = { confirma: false, tab: 'romper', fusionConf: false };
  mandar({ t: 'descomp', accion: 'abrir' });
  avisar();
}
const icono = (x, extra = {}) => (x ? html`<img src=${iconoItem(x.icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px"
  onMouseMove=${(ev) => tip(ev, tipItem(x))} onMouseLeave=${() => tip(null)} ...${extra} />` : '');

// ------------------------------------------------------------------ la interfaz moderna
// Una ventana "Workshop" con las dos pestañas. Ademas de arrastrar, un clic en la mochila pone el objeto: en Break down
// en la casilla; en Fusion el catalizador va a su casilla y lo demas llena principal y despues secundario.
const CATALIZ = [6839, 7098, 9972];
export function ponerEnDescomp(k) {
  const w = E.descompWnd;
  if (!w) return false;
  const it = (E.bolsa.bolsa || [])[k];
  if (!it) return true;
  if (w.tab !== 'fusion') mandar({ t: 'descomp', accion: 'poner', k });
  else {
    const f = E.fusion || {};
    const casilla = CATALIZ.includes(it.id) ? 'cat' : !f.prin ? 'prin' : 'sec';
    mandar({ t: 'descomp', accion: 'poner_f', k, casilla });
  }
  return true;
}
function Ranura({ x, vacio, grande, soltar, sacar, etiqueta }) {
  const [sobre, setSobre] = useState(false);
  return html`<div class="dc-ranura-c"><div class=${'dc-ranura' + (grande ? ' grande' : '') + (sobre ? ' sobre' : '') + (x ? '' : ' vacia')}
      onDragOver=${soltar ? (ev) => { ev.preventDefault(); setSobre(true); } : null} onDragLeave=${() => setSobre(false)}
      onDrop=${soltar ? (ev) => { ev.preventDefault(); setSobre(false); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') soltar(+k); } : null}
      onContextMenu=${(ev) => { ev.preventDefault(); if (x && sacar) sacar(); }} onClick=${() => { if (x && sacar) sacar(); }}
      onMouseMove=${x ? (ev) => tip(ev, html`<div>${tipItem(x)}${sacar ? html`<div class="tenue">Click to take it back.</div>` : ''}</div>`) : null} onMouseLeave=${() => tip(null)}>
    ${x ? html`<img src=${iconoItem(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${x.cant > 1 ? html`<span class="cant">${x.cant}</span>` : ''}` : html`<span class="dc-vacio">${vacio || ''}</span>`}
  </div>${etiqueta ? html`<div class="dc-etiq">${etiqueta}</div>` : ''}</div>`;
}
function DescompM() {
  const w = E.descompWnd, d = E.descomp, f = E.fusion || {};
  const cerrar = () => { E.descompWnd = null; avisar(); };
  const fus = w.tab === 'fusion';
  const tab = (t) => () => { w.tab = t; w.confirma = false; w.fusionConf = false; avisar(); };
  const res = (d && d.res || []).filter(Boolean);
  return html`<${Ventana} id="descomp_m" clase="workshop" titulo="Workshop" ancho=${440} x0=${40} y0=${120} cerrar=${cerrar}>
    <div class="m-pestanas"><button class=${!fus ? 'activa' : ''} onClick=${tab('romper')}>Break down</button>
      <button class=${fus ? 'activa' : ''} onClick=${tab('fusion')}>Fusion</button></div>
    ${!fus ? html`<div class="dc">
      <p class="tenue chico-txt">Break blue or yellow equipment into materials. Click it in your backpack or drag it here.</p>
      <div class="dc-centro"><${Ranura} x=${d && d.obj} grande=${true} vacio="Equipment"
          soltar=${(k) => mandar({ t: 'descomp', accion: 'poner', k })} sacar=${() => mandar({ t: 'descomp', accion: 'sacar' })} />
        <span class="rf-flecha">→</span>
        <div class="dc-res">${[0, 1, 2, 3, 4].map((i) => html`<${Ranura} x=${d && d.res[i]} />`)}</div></div>
      ${w.confirma ? html`<div class="dc-conf"><span>Dismantle <b>${d && d.obj ? d.obj.nombre : 'this item'}</b>? It is used up.</span>
          <button class="secundario chico" onClick=${() => { w.confirma = false; avisar(); }}>No</button>
          <button class="peligro chico" onClick=${() => { mandar({ t: 'descomp', accion: 'romper' }); w.confirma = false; avisar(); }}>Break it</button></div>`
        : html`<div class="sm-pie"><span class="espacio"></span>
          ${res.length ? html`<button class="principal" onClick=${() => mandar({ t: 'descomp', accion: 'tomar' })}>Take all (${res.length})</button>` : ''}
          <button class=${res.length ? 'secundario' : 'principal'} disabled=${!(d && d.obj)} onClick=${() => { w.confirma = true; avisar(); }}>Break down</button></div>`}
    </div>` : html`<div class="dc">
      <p class="tenue chico-txt">Fuse the secondary item (or pet) into the main one: its green attributes improve the main item's.
        A catalyst is optional; Pet Juice doubles what a pet passes on.</p>
      <div class="dc-centro">
        <${Ranura} x=${f.prin} vacio="" etiqueta="Main" soltar=${(k) => mandar({ t: 'descomp', accion: 'poner_f', k, casilla: 'prin' })} sacar=${() => mandar({ t: 'descomp', accion: 'sacar_f', casilla: 'prin' })} />
        <span class="rf-flecha">+</span>
        <${Ranura} x=${f.sec} vacio="" etiqueta="Secondary" soltar=${(k) => mandar({ t: 'descomp', accion: 'poner_f', k, casilla: 'sec' })} sacar=${() => mandar({ t: 'descomp', accion: 'sacar_f', casilla: 'sec' })} />
        <span class="rf-flecha">+</span>
        <${Ranura} x=${f.cat} vacio="" etiqueta="Catalyst" soltar=${(k) => mandar({ t: 'descomp', accion: 'poner_f', k, casilla: 'cat' })} sacar=${() => mandar({ t: 'descomp', accion: 'sacar_f', casilla: 'cat' })} />
        <span class="rf-flecha">⇒</span>
        <${Ranura} x=${f.prod} grande=${true} vacio="?" etiqueta="Result" />
      </div>
      ${w.fusionConf ? html`<div class="dc-conf"><span style="white-space:pre-line">${textoFusion(f.prin, f.sec)}</span>
          <button class="secundario chico" onClick=${() => { w.fusionConf = false; avisar(); }}>No</button>
          <button class="principal chico" onClick=${() => { mandar({ t: 'descomp', accion: 'fundir' }); w.fusionConf = false; avisar(); }}>Fuse</button></div>`
        : html`<div class="sm-pie"><span class="espacio"></span>
          <button class="principal" disabled=${!(f.prin && f.sec)} onClick=${() => { w.fusionConf = true; avisar(); }}>Fuse</button></div>`}
    </div>`}
  </${Ventana}>`;
}

export function DescompWnd() {
  const w = E.descompWnd, d = E.descomp;
  if (w && esModerno()) return html`<${DescompM} />`;
  if (!UI.listo || !w) return null;
  const cerrar = () => { E.descompWnd = null; avisar(); };
  const f = E.fusion;
  const fus = w.tab === 'fusion';
  const tab = (t) => () => { w.tab = t; avisar(); };
  const casilla = (cual) => ({ mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '' && cual !== 'prod') mandar({ t: 'descomp', accion: 'poner_f', k: +k, casilla: cual }); }}
      onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'descomp', accion: 'sacar_f', casilla: cual }); }}
      onDblClick=${() => mandar({ t: 'descomp', accion: 'sacar_f', casilla: cual })}>
    ${f && f[cual] ? icono(f[cual]) : ''}</div>` });
  const b = {
    57701: { check: !fus, clic: tab('romper') }, 57702: { check: fus, clic: tab('fusion') },
    57703: { oculto: !fus, mostrar: fus }, 57750: { oculto: fus, mostrar: !fus },
    57754: { mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') mandar({ t: 'descomp', accion: 'poner', k: +k }); }}
        onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'descomp', accion: 'sacar' }); }}>
      ${d && d.obj ? icono(d.obj) : ''}</div>` },
    57752: { clic: () => { w.confirma = true; avisar(); } },
    57753: { clic: cerrar },
    57751: { clic: () => mandar({ t: 'descomp', accion: 'tomar' }) },
    57712: casilla('cat'),                         // 0x1f7: Fusion Catalyst 6839 / Pet Juice 7098, 9972
    57713: casilla('prin'), 57714: casilla('sec'), 57715: casilla('prod'),
    57710: { clic: () => { w.fusionConf = true; avisar(); } },
    57711: { clic: cerrar },
    57725: { mostrar: true },                      // "Pet fusion: Pets can be placed in the main and secondary..." (__PET_FUSE)
  };
  for (let i = 0; i < 5; i++) b[57755 + i] = { mostrar: true, html: d && d.res[i] ? html`<div style="position:absolute;inset:0">${icono(d.res[i])}
    ${d.res[i].cant > 1 ? html`<span class="cant">${d.res[i].cant}</span>` : ''}</div>` : '' };
  const v = E.ventanas.descomp || {};
  return html`<${Wnd} id=${57700} clave="descomp" x=${10} y=${10} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.confirma ? html`<${Wnd} id=${57730} clave="descomp_conf" x=${(v.x ?? 10) + 60} y=${(v.y ?? 10) + 200} z=${(v.z ?? 10) + 3} b=${{
      57731: { texto: 'Dismantle this item?' },
      57732: { clic: () => { mandar({ t: 'descomp', accion: 'romper' }); w.confirma = false; avisar(); } },
      57733: { clic: () => { w.confirma = false; avisar(); } } }} />` : ''}
    ${w.fusionConf ? html`<${Wnd} id=${57720} clave="fusion_conf" x=${(v.x ?? 10) + 50} y=${(v.y ?? 10) + 200} z=${(v.z ?? 10) + 3} b=${{
      57721: { texto: textoFusion(f && f.prin, f && f.sec) },
      57722: { clic: () => { mandar({ t: 'descomp', accion: 'fundir' }); w.fusionConf = false; avisar(); } },
      57723: { clic: () => { w.fusionConf = false; avisar(); } } }} />` : ''}`;
}
