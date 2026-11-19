// La ventana de la guerra de ciudades (46000 "City battle", WND_BATTLE_CASTAL_MAIN; asedio.py): la formacion defensiva
// y los muros de la ciudad, con su nivel, su vida y la energia para mejorarlos, repararlos o volver a levantarlos
// (netcommand2 70-74; se paga con insignias). La ve cualquiera; solo el gremio que tiene la ciudad puede trabajar.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Ventana } from './ui.js';
import { iconoItem } from './graphics.js';

const html = htm.bind(h);
E.asedio = null;            // el ultimo 'asedio_info' (null = cerrada)
E.asedioN = 10;             // cuantas insignias se entregan por clic

al('asedio_info', (m) => { E.asedio = m; });
// el marcador trae la vida de las fortificaciones: con la ventana abierta se refresca sola
al('campo_marcador', (m) => {
  if (E.asedio && m.tipo === 'asedio' && m.mapa === E.asedio.mapa && m.fort) {
    E.asedio = { ...E.asedio, ...m.fort, puntos: m.puntos, caidas: m.caidas, limite: m.limite, fase: m.fase, dueno: m.dueno };
  }
});

export function abrirAsedio(mapa) {
  mandar({ t: 'asedio', a: 'ver', mapa: mapa || (E.campo && E.campo.tipo === 'asedio' ? E.campo.mapa : undefined) });
}
setInterval(() => { if (E.asedio && E.asedio.limite) avisar(); }, 1000);

const fmt = (n) => (n || 0).toLocaleString('en-US');
const reloj = (hasta) => {
  const s = Math.max(0, Math.round(hasta - Date.now() / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};

function Barra({ v, max, cls, txt }) {
  const pct = max ? Math.max(0, Math.min(100, (100 * v) / max)) : 0;
  return html`<div class=${'as-barra ' + (cls || '')} title=${txt}><i style=${`width:${pct}%`}></i><span>${txt}</span></div>`;
}

function Fila({ d, w, esF }) {
  const n = E.asedioN;
  const hacer = (a) => mandar({ t: 'asedio', a, que: esF ? 'f' : d.que, n, mapa: w.mapa });
  const tope = d.nivel >= d.max;
  const puedo = w.mio;
  const pts = n * w.material.pts;
  const tipMejora = tope ? 'Highest level' : `${n} × ${w.material.nombre} = ${pts} upgrade energy · ${fmt(d.energia)} / ${fmt(d.costo)} to reach Lv${d.nivel + 1}`;
  return html`<div class=${'as-fila' + (esF ? ' formacion' : '') + (d.roto ? ' roto' : '')}>
    <div class="as-cab"><b>${d.nombre}</b><span class="as-nv">Lv ${d.nivel}</span>
      ${d.roto ? html`<span class="as-roto">${esF ? 'Fallen' : 'Destroyed'}</span>` : ''}</div>
    <${Barra} cls="vida" v=${d.hp} max=${d.hp_max} txt=${d.roto ? 'Destroyed' : `HP ${fmt(d.hp)} / ${fmt(d.hp_max)}`} />
    <${Barra} cls="mejora" v=${d.energia} max=${d.costo || 1} txt=${tope ? 'Max level' : `Upgrade ${fmt(d.energia)} / ${fmt(d.costo)}`} />
    ${w.batalla && !d.roto && d.repara != null ? html`<${Barra} cls="repara" v=${d.repara} max=${w.repara_costo} txt=${`Repair ${d.repara} / ${w.repara_costo} (+${w.repara_pct}% HP)`} />` : ''}
    ${w.batalla && d.roto && !esF ? html`<${Barra} cls="construye" v=${d.construye || 0} max=${w.construir_costo} txt=${`Rebuild ${d.construye || 0} / ${w.construir_costo}`} />` : ''}
    ${puedo ? html`<div class="as-botones">
      ${!d.roto ? html`<button class="chico" disabled=${tope} title=${tipMejora} onClick=${() => hacer('mejorar')}>Upgrade</button>` : ''}
      ${w.batalla && !d.roto ? html`<button class="chico secundario" disabled=${d.hp >= d.hp_max} title=${d.hp >= d.hp_max ? 'Not damaged' : `${n} × ${w.material.nombre} = ${pts} repair energy`} onClick=${() => hacer('reparar')}>Repair</button>` : ''}
      ${w.batalla && d.roto && !esF ? html`<button class="chico" title=${`${n} × ${w.material.nombre} = ${pts} build energy`} onClick=${() => hacer('construir')}>Rebuild</button>` : ''}
    </div>` : ''}
  </div>`;
}

export function AsedioWnd() {
  const w = E.asedio;
  if (!w || E.pantalla !== 'juego') return null;
  const cerrar = () => { E.asedio = null; avisar(); };
  const p = w.puntos || {};
  const tengo = w.material.tengo;
  return html`<${Ventana} id="asedio" clase="asedio" titulo=${`City battle · ${w.ciudad}`} ancho=${340} x0=${Math.max(10, innerWidth - 380)} y0=${120} cerrar=${cerrar}>
    <div class="as">
      <div class="as-resumen">
        <div>${w.dueno ? html`<b>${w.dueno}</b> holds the city${w.defensas ? ` · ${w.defensas} defense${w.defensas > 1 ? 's' : ''} in a row` : ''}` : html`<span class="tenue">Nobody holds the city</span>`}</div>
        ${w.batalla ? html`<div class="as-batalla">
          <span title="The holder wins when the timer runs out">⏳ ${w.limite ? reloj(w.limite) : '–'}</span>
          <span title="Times the defensive formation fell">⚔ ${w.caidas || 0}</span>
          <span title="Points: defender vs attacker">${p['3'] || 0} : ${p['4'] || 0}</span></div>`
          : html`<div class="tenue chico-txt">Wed & Sat 20:00–22:00. Break the formation to take the city; hold it to keep it.</div>`}
      </div>
      <${Fila} d=${w.formacion} w=${w} esF=${true} />
      <div class="as-sub">City walls <span class="tenue chico-txt">· each standing wall cuts the damage to the formation</span></div>
      ${w.muros.map((d) => html`<${Fila} key=${d.que} d=${d} w=${w} />`)}
      ${w.mio ? html`<div class="as-pie">
        <img src=${iconoItem(w.material.id)} draggable="false" onError=${(ev) => { ev.target.style.display = 'none'; }} />
        <span>${w.material.nombre}: <b>${fmt(tengo)}</b> · ${w.material.pts} energy each</span>
        <span class="as-n">${[1, 10, 50].map((k) => html`<button class=${'chico' + (E.asedioN === k ? '' : ' secundario')} onClick=${() => { E.asedioN = k; avisar(); }}>×${k}</button>`)}</span>
      </div>` : html`<div class="tenue chico-txt as-pie">Only the guild that holds the city can upgrade, repair or rebuild its fortifications.</div>`}
    </div>
  </${Ventana}>`;
}
