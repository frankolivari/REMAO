// La ventana de las runas (62000 "Runestone System", script/rune.l; runas.py): sacrificar un equipo reforzado +3 o
// mas para sacar una runa, sacrificar trajes para la energia runica (el cupo de runas puestas), las 13 paginas
// (Lv20 .. Lv260) de 5 x 5 tipos, poner y sacar con clic, y lo que suman las puestas.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Ventana, tip } from './ui.js';
import { iconoItem } from './graphics.js';

const html = htm.bind(h);
const confirmar = (titulo, texto, si, hacer) => { E.confirmar = { titulo, texto, si, hacer: () => hacer() }; avisar(); };
E.runas = null;
E.runasPag = 0;
E.runasPest = 'runas';
al('runas', (m) => { E.runas = m; });

export const abrirRunas = () => {
  if (E.runas) { E.runas = null; avisar(); return; }
  mandar({ t: 'runas', a: 'ver' });
};
const CAL = ['Normal', 'Refined', 'Perfect'];
const COLOR = { blanco: '#e8e8e8', azul: '#6fb8ff', amarillo: '#ffd23f' };

function tipRuna(ev, r, tipo) {
  tip(ev, html`<div><b class=${'rn-cal' + (r ? r.calidad : '')}>${r ? r.nombre : `Lv${(E.runasPag + 1) * 20} ${tipo.nombre}`}</b>
    ${(r ? r.habs : tipo.habs.map((n) => [n, null])).map(([n, v]) => html`<div>${n}${v != null ? html` <b>+${v.toLocaleString('en-US')}</b>` : ''}</div>`)}
    <div class="tenue">${r ? (r.puesta ? 'Equipped · click to remove' : 'Click to equip') : tipo.id === E.runas.destino
      ? 'Unlocks by itself once you own the other 24 runestones of this page' : 'Not owned yet'}</div></div>`);
}

function Paginas({ w }) {
  const tengo = new Map(w.tengo.map((r) => [r.clave, r]));
  const nv = (E.runasPag + 1) * 20;
  const cuenta = (p) => w.tengo.filter((r) => r.nivel === (p + 1) * 20).length;
  return html`<div class="rn-pag">
    <div class="rn-niveles">${Array.from({ length: w.paginas }, (_, p) => html`<button class=${'chico' + (p === E.runasPag ? '' : ' secundario')}
      title=${`${cuenta(p)} / 25 runestones`} onClick=${() => { E.runasPag = p; avisar(); }}>Lv${(p + 1) * 20}${cuenta(p) ? html`<small>${cuenta(p)}</small>` : ''}</button>`)}</div>
    <div class="rn-rejilla">${w.tipos.map((t) => {
      const r = tengo.get(`${nv}:${t.id}`);
      return html`<div class=${'rn-casilla' + (r ? ' tiene rn-cal' + r.calidad : '') + (r && r.puesta ? ' puesta' : '')}
        onMouseMove=${(ev) => tipRuna(ev, r, t)} onMouseLeave=${() => tip(null)}
        onClick=${() => { if (r) { tip(null); mandar({ t: 'runas', a: 'poner', clave: r.clave }); } }}>
        <img src=${iconoItem(t.icono)} draggable="false" />${r && r.puesta ? html`<i>✓</i>` : ''}</div>`;
    })}</div>
  </div>`;
}

function Sacrificar({ w }) {
  if (E.runasPest === 'energia') {
    return html`<div class="rn-lista">
      ${!w.trajes.length ? html`<div class="mm-nada">No permanent costumes in your bag.</div>` : ''}
      ${w.trajes.map((x) => html`<div class="rn-fila" key=${x.k}>
        <img src=${iconoItem(x.icono)} draggable="false" /><span>${x.nombre}</span><small>+${x.pts} energy</small>
        <button class="chico" onClick=${() => confirmar('Increase rune power', `Sacrifice ${x.nombre} for ${x.pts} rune energy? It will be destroyed.`, 'Sacrifice',
          () => mandar({ t: 'runas', a: 'energia', k: x.k }))}>Sacrifice</button></div>`)}</div>`;
  }
  return html`<div class="rn-lista">
    ${!w.equipos.length ? html`<div class="mm-nada">No equipment in your bag can become a runestone.</div>` : ''}
    ${w.equipos.map((x) => html`<div class=${'rn-fila' + (x.ok ? '' : ' no')} key=${x.k} title=${x.motivo}>
      <img src=${iconoItem(x.icono)} draggable="false" /><span style=${`color:${COLOR[x.calidad]}`}>${x.nombre}${x.ref ? ` +${x.ref}` : ''}</span>
      <small>${x.ok ? `Lv${x.nivel} ${(w.tipos.find((t) => t.id === x.tipo) || {}).nombre || ''} · ${CAL[x.ref >= 9 ? 2 : x.ref >= 6 ? 1 : 0]}` : x.motivo}</small>
      <button class="chico" disabled=${!x.ok} onClick=${() => confirmar('Craft runestone', `Sacrifice ${x.nombre}${x.ref ? ` +${x.ref}` : ''}? It is destroyed even if crafting fails.`, 'Sacrifice',
        () => mandar({ t: 'runas', a: 'crear', k: x.k }))}>Craft</button></div>`)}</div>`;
}

export function RunasWnd() {
  const w = E.runas;
  if (!w || E.pantalla !== 'juego') return null;
  const cerrar = () => { E.runas = null; tip(null); avisar(); };
  const puestas = w.tengo.filter((r) => r.puesta);
  return html`<${Ventana} id="runas" clase="runas" titulo="Runestone System" ancho=${720} cerrar=${cerrar}>
    <div class="rn">
      <div class="rn-izq">
        <div class="rn-pest">
          <button class=${'chico' + (E.runasPest === 'runas' ? '' : ' secundario')} onClick=${() => { E.runasPest = 'runas'; avisar(); }}>Craft runestone</button>
          <button class=${'chico' + (E.runasPest === 'energia' ? '' : ' secundario')} onClick=${() => { E.runasPest = 'energia'; avisar(); }}>Increase rune power</button>
        </div>
        <p class="tenue chico-txt">${E.runasPest === 'energia'
          ? 'Costumes add rune energy (body 3, feet 1, weapon 7, back 10, others 2). More energy, more runestones equipped.'
          : 'Sacrifice equipment enhanced +3 or more. Level: the item\'s, rounded up to 20. Quality: +3–5 Normal, +6–8 Refined, +9–10 Perfect. Blue items succeed more often than white; yellow (set) items always succeed and may give a rare runestone.'}</p>
        <${Sacrificar} w=${w} />
        <div class="rn-energia"><span>Rune energy <b>${w.energia}</b></span>
          <div class="as-barra mejora"><i style=${`width:${Math.min(100, (100 * w.exp) / Math.max(1, w.exp_max))}%`}></i><span>${w.exp} / ${w.exp_max}</span></div></div>
        <div class="rn-total"><h5>Ability stats</h5>${Object.keys(w.total).length ? Object.entries(w.total).map(([k, v]) => html`<div><span>${k}</span><b>+${v.toLocaleString('en-US')}</b></div>`)
          : html`<div class="tenue chico-txt">Equip runestones to gain their abilities.</div>`}</div>
      </div>
      <div class="rn-der">
        <${Paginas} w=${w} />
        <div class="rn-puestas"><h5>Runestones in equipment <b>${puestas.length} / ${w.cupo}</b>
          ${puestas.length ? html`<button class="chico secundario" onClick=${() => mandar({ t: 'runas', a: 'quitar' })}>Remove all</button>` : ''}</h5>
          ${puestas.map((r) => html`<div class=${'rn-fila rn-cal' + r.calidad} key=${r.clave}>
            <img src=${iconoItem((w.tipos.find((t) => t.id === r.tipo) || {}).icono)} draggable="false" /><span>${r.nombre}</span>
            <small>${r.habs.map(([n, v]) => `${n} +${v}`).join(' · ')}</small>
            <button class="chico secundario" title="Remove" onClick=${() => mandar({ t: 'runas', a: 'quitar', clave: r.clave })}>×</button></div>`)}
          ${!puestas.length ? html`<div class="tenue chico-txt">Click an owned runestone to equip it.</div>` : ''}</div>
      </div>
    </div>
  </${Ventana}>`;
}
