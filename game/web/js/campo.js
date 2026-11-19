// Los campos de batalla (campo.py / rojoblanco.py): el marcador de arriba del Holy Battlefield (los cristales de cada
// legion hasta 20, el reloj, quien lleva un cristal, las seis puertas de cada lado con lo que les falta) y la tabla del
// final (quien gano, los puntos personales, la EXP y los creditos de guerra). Es lo que hacian las ventanas 45301
// (WND_CRYSTAL_SCORE_BOARD), 45311 (WND_RESOURCE_SCORE_BOARD) y 45400 (el ranking de la batalla).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { al } from './network.js';
import { Ventana } from './ui.js';
import { seguirNpc } from './moderno.js';
import { abrirAsedio } from './asedio.js';

const html = htm.bind(h);
E.campo = null;
E.campoFin = null;
al('campo_marcador', (m) => { E.campo = m.nada ? null : m; });
al('campo_fin', (m) => { E.campoFin = m; });
E.camposEv = {};
al('campo_evento', (m) => { if (m.fase) E.camposEv[m.mapa] = { ...m, visto: false }; else delete E.camposEv[m.mapa]; });
setInterval(() => { if (E.campo && E.campo.hasta) avisar(); }, 1000);

const reloj = (hasta) => {
  const s = Math.max(0, Math.round(hasta - Date.now() / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};

function Puertas({ m, t }) {
  return html`<div class=${'cb-puertas e' + t}>${[1, 2, 3, 4, 5, 6].map((n) => {
    const d = m.puertas[`${t}:${n}`] || {};
    const pct = d.costo ? Math.round((100 * (d.costo - d.falta)) / d.costo) : 0;
    return html`<span class=${'cb-puerta' + (d.viva ? ' viva' : '')} title=${d.viva ? `Gate #${n}: standing` : `Gate #${n}: ${d.falta} / ${d.costo} building materials missing`}
      style=${d.viva ? '' : `--p:${pct}%`}>${n}</span>`;
  })}</div>`;
}

// la formacion y los muros en el marcador: la vida de cada uno y un clic abre la ventana 46000
function Fortif({ f, m }) {
  const pc = (d) => (d.hp_max ? Math.round((100 * d.hp) / d.hp_max) : 0);
  return html`<div class="cb-fort" title="Fortifications (click for details)" onClick=${() => abrirAsedio(m.mapa)}>
    <span class=${'cb-f' + (f.formacion.roto ? ' roto' : '')} title=${`${f.formacion.nombre} Lv${f.formacion.nivel}: ${pc(f.formacion)}%`}>
      <i style=${`width:${pc(f.formacion)}%`}></i><em>⛨ ${pc(f.formacion)}%</em></span>
    ${f.muros.map((d) => html`<span class=${'cb-m' + (d.roto ? ' roto' : '')} title=${`${d.nombre} Lv${d.nivel}: ${d.roto ? 'destroyed' : pc(d) + '%'}`}><i style=${`height:${pc(d)}%`}></i></span>`)}
    ${m.limite && (!m.hasta || m.limite < m.hasta) ? html`<span class="cb-lim" title="Whoever holds the formation when this runs out takes the city">🏰 ${reloj(m.limite)}</span>` : ''}
  </div>`;
}

// la guerra de ciudades (asedio.py): los puntos del defensor y del atacante, el reloj, quien tiene la ciudad
function MarcadorAsedio({ m }) {
  const p = m.puntos || {};
  const lado = (k, cls) => html`<div class=${'cb-lado ' + cls + (m.lado === +k ? ' mio' : '')}>
    <div class="cb-nom">${m.lados[k]}${m.lado === +k ? html` <em>you</em>` : ''}</div>
    <div class="cb-cuenta"><b>${p[k] || 0}</b><span>pts</span></div></div>`;
  return html`<div class="cb">
    ${lado('3', 'e1')}
    <div class="cb-centro"><div class="cb-fase">${m.ciudad} · ${m.fase === 'combate' ? 'Siege' : m.fase === 'inscripcion' ? 'Sign-up' : 'Over'}</div>
      ${m.hasta && m.fase !== 'fin' ? html`<div class="cb-reloj">${reloj(m.hasta)}</div>` : ''}
      <div class="tenue chico-txt">${m.dueno ? `${m.dueno} holds the city (${m.defensas}×)` : 'Nobody holds the city'}</div>
      ${m.lado === 999 ? html`<div class="tenue chico-txt">${m.lados['999']}: ${p['999'] || 0} pts</div>` : ''}
      ${m.fort && m.fort.batalla ? html`<${Fortif} f=${m.fort} m=${m} />` : ''}</div>
    ${lado('4', 'e2')}
  </div>`;
}

export function MarcadorCampo() {
  const m = E.campo;
  if (!m || E.pantalla !== 'juego') return null;
  if (m.tipo === 'asedio') return html`<${MarcadorAsedio} m=${m} />`;
  const mio = m.equipo;
  const lado = (t) => html`<div class=${'cb-lado e' + t + (mio === t ? ' mio' : '')}>
    <div class="cb-nom">${m.equipos[t]}${mio === t ? html` <em>you</em>` : ''}</div>
    <div class="cb-cuenta"><b>${m.cristales[t]}</b><span>/ ${m.meta}</span></div>
    <div class="cb-barra"><i style=${`width:${Math.min(100, (100 * m.cristales[t]) / m.meta)}%`}></i></div>
    <${Puertas} m=${m} t=${+t} /></div>`;
  return html`<div class="cb">
    ${lado('1')}
    <div class="cb-centro"><div class="cb-fase">${m.fase === 'combate' ? 'Battle' : m.fase === 'inscripcion' ? 'Starting soon' : 'Over'}</div>
      ${m.hasta && m.fase !== 'fin' ? html`<div class="cb-reloj">${reloj(m.hasta)}</div>` : ''}
      ${mio === 0 ? html`<div class="tenue chico-txt">Spectator</div>` : html`<div class="tenue chico-txt">${m.puntos || 0} pts</div>`}</div>
    ${lado('2')}
    ${m.portadores && m.portadores.length ? html`<div class="cb-portadores">${m.portadores.map(([n, t]) => html`<span class=${'e' + t}>💎 ${n}</span>`)}</div>` : ''}
  </div>`;
}

export function FinCampo() {
  const f = E.campoFin;
  if (!f) return null;
  const cerrar = () => { E.campoFin = null; avisar(); };
  const yo = (E.ents.get(E.yo) || {}).nombre;
  return html`<${Ventana} id="campo_fin" clase="bfresult" titulo="Holy Battlefield · results" ancho=${440} x0=${Math.max(10, innerWidth / 2 - 220)} y0=${110} cerrar=${cerrar}>
    <div class="dc">
      <div class="cbf-gana">${f.ganador ? html`<span class=${'e' + f.ganador}>${f.equipos[f.ganador]}</span> wins!` : 'Draw'}</div>
      <div class="cbf-marcador"><span class="e1">${f.equipos['1']} <b>${f.cristales['1']}</b></span><span class="e2"><b>${f.cristales['2']}</b> ${f.equipos['2']}</span></div>
      <div class="rk-lista">${f.ranking.map((r, i) => html`<div class=${'rk-fila' + (r.nombre === yo ? ' yo' : '')}>
        <span class="rk-pos">${i < 3 ? ['🥇', '🥈', '🥉'][i] : i + 1}</span>
        <span class="rk-nom"><i class=${'cbf-punto e' + r.equipo}></i>${r.nombre}<small> · Lv ${r.nivel}</small></span>
        <b>${r.puntos} pts · +${r.creditos} credits</b></div>`)}
        ${!f.ranking.length ? html`<div class="tenue pm-vacio">Nobody fought this time.</div>` : ''}</div>
      <div class="tenue chico-txt">Credits are spent at Quartermaster Val in the Battlefront Area.</div>
    </div>
  </${Ventana}>`;
}

// el aviso arriba a la derecha: que campo de batalla esta abierto, cuanto falta y "Go" (camina hasta Lady Justice)
export function EventosCampo() {
  const l = Object.values(E.camposEv || {}).filter((e) => !e.oculto && !(E.campo && E.campo.mapa === e.mapa));
  if (!l.length || E.pantalla !== 'juego') return null;
  return html`<div class="ce-lista">${l.map((e) => html`<div class=${'ce ' + e.fase} key=${e.mapa}>
    <div class="ce-txt"><b>${e.nombre}</b><span>${e.fase === 'combate' ? 'Battle on' : 'Sign-up open'} · ${reloj(e.hasta)}</span></div>
    <button class="chico" title=${`Walk to ${e.npc} in ${e.lugar}`} onClick=${() => seguirNpc(e.npc, e.lugar)}>Go</button>
    <button class="secundario chico ce-x" title="Hide" onClick=${() => { e.oculto = true; avisar(); }}>×</button></div>`)}</div>`;
}
setInterval(() => { if (Object.keys(E.camposEv || {}).length) avisar(); }, 1000);
