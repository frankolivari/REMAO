// El ranking dentro del juego (EVENT_ACT_HITPARADE 59: los NPC del frente de batalla "開啟排行榜"): las mismas tablas
// que el sitio web (/api/site/ranking): nivel, riqueza, logros y gremios; la fila propia resaltada.
import { h } from 'preact';
import { useEffect, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { al } from './network.js';
import { Ventana } from './ui.js';

const html = htm.bind(h);
const TIPOS = [['nivel', 'Level'], ['riqueza', 'Wealth'], ['logros', 'Achievements'], ['gremios', 'Guilds'], ['dota', 'DotA']];
const fmt = (n) => Number(n || 0).toLocaleString('en-US');
E.rankingAbierto = false;
al('ranking_abrir', () => { E.rankingAbierto = true; });
export function abrirRanking() { E.rankingAbierto = !E.rankingAbierto; avisar(); }

export function RankingWnd() {
  const [tipo, setTipo] = useState('nivel');
  const [filas, setFilas] = useState(null);
  useEffect(() => {
    if (!E.rankingAbierto) return;
    setFilas(null);
    fetch(`/api/site/ranking?tipo=${tipo}`).then((r) => r.json()).then(setFilas).catch(() => setFilas([]));
  }, [tipo, E.rankingAbierto]);
  if (!E.rankingAbierto) return null;
  const yo = (E.ents.get(E.yo) || {}).nombre;
  const g = tipo === 'gremios';
  return html`<${Ventana} id="ranking" clase="ranking" titulo="Hall of Fame" ancho=${460} x0=${Math.max(10, innerWidth / 2 - 230)} y0=${100}
      cerrar=${() => { E.rankingAbierto = false; avisar(); }}>
    <div class="rk">
      <div class="m-pestanas">${TIPOS.map(([k, n]) => html`<button class=${tipo === k ? 'activa' : ''} onClick=${() => setTipo(k)}>${n}</button>`)}</div>
      <div class="rk-lista">${filas == null ? html`<div class="tenue pm-vacio">Loading…</div>` : filas.map((f, i) => html`<div
          class=${'rk-fila' + (!g && f.nombre === yo ? ' yo' : '') + (i < 3 ? ` top${i + 1}` : '')}>
        <span class="rk-pos">${i < 3 ? ['🥇', '🥈', '🥉'][i] : i + 1}</span>
        <span class="rk-nom">${f.nombre}${g ? html`<small> · ${f.lider}</small>` : html`<small> · ${f.clase_nombre || ''}</small>`}</span>
        <b title=${tipo === 'dota' ? `${f.dota_v} wins in ${f.dota_p} matches · ${f.dota_k} hero kills` : ''}>${g ? `Lv ${f.nivel} · ${f.miembros}` : tipo === 'riqueza' ? fmt(f.oro) : tipo === 'logros' ? fmt(f.logros)
          : tipo === 'dota' ? `${f.dota_v} W · ${Math.round((100 * f.dota_v) / Math.max(1, f.dota_p))}% · ${f.dota_k} K` : `Lv ${f.nivel}`}</b></div>`)}
        ${filas && !filas.length ? html`<div class="tenue pm-vacio">Nobody here yet.</div>` : ''}</div>
    </div>
  </${Ventana}>`;
}
