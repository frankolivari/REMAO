// Etapas (關卡) y las cifras del juego.
//  - Cifras: los numeros en imagen de shape/font. MAO trae otros juegos que AO:
//    a00..a99 = diez colores de a diez cifras (common.obd 數字6 = a00 naranja, 7 = a10
//    verde, 8 = a20 blanco, 10 = a30 azul, 11 = a40 violeta, 12 = a80 rojo; a90 = arcoiris),
//    c048..c057 grandes blancas, d/e/f/g/h048..057 chicas (blanco, verde, azul, amarillo,
//    rosa, con la coma en 044) e i048..i058 las del reloj (ventana 58700: icono 52030 =
//    i048, 52040 = i058 ':'). Las de shape/combo/dead_0..9 son las del contador de muertes.
//  - El reloj de la etapa (ventana 58700, HH:MM:SS), el contador de muertes (la calavera
//    死亡骷髏 w058 + dead_N), el cartel (EVENT_ACT_SHOW_PIC_SP: 771 新GO) y la ventana de
//    resultados (32000 "Instance Run Results" de wnd06.xml).
import { h } from 'preact';
import htm from 'htm';
import { sonar } from './script_fx.js';
import { useState } from 'preact/hooks';
import { E, avisar } from './state.js';
import { al, mandar } from './network.js';

const html = htm.bind(h);

// ------------------------------------------------------------------ cifras
function nombreCifra(serie, ch) {
  if (serie === 'dead') return /[0-9]/.test(ch) ? `/api/combo/dead_${ch}.png` : null;
  if (/^a\d$/.test(serie)) return /[0-9]/.test(ch) ? `/api/font/${serie}${ch}.png` : null;   // a2 + '5' = a25
  const cod = ch === ',' ? 44 : ch === ':' ? 58 : /[0-9]/.test(ch) ? 48 + +ch : 0;
  if (!cod || (cod === 58 && serie !== 'i')) return null;
  return `/api/font/${serie}${String(cod).padStart(3, '0')}.png`;
}
// una cifra: la imagen o, si no esta (copia sin los paks), la cifra como texto
function Cifra({ src, ch, alto }) {
  const [mal, setMal] = useState(false);
  if (!src || mal) return html`<span class="cifra-txt">${ch}</span>`;
  return html`<img src=${src} style=${alto ? `height:${alto}px` : ''} alt=${ch} draggable="false" onError=${() => setMal(true)} />`;
}
// <Cifras txt="12:05" serie="i" /> : las cifras en imagen; lo que no tiene imagen va como texto
export function Cifras({ txt, serie = 'd', alto, clase = '' }) {
  // las chicas (d/e/f/g/h: 6x9 px) se ven al doble, con pixel duro, como el resto del HUD
  if (!alto && /^[defgh]$/.test(serie)) alto = 16;
  return html`<span class=${'cifras ' + clase}>${[...String(txt)].map((ch) => html`<${Cifra} src=${nombreCifra(serie, ch)} ch=${ch} alto=${alto} />`)}</span>`;
}
export const miles = (n) => Math.round(n || 0).toLocaleString('en-US');
export const reloj = (s) => {
  s = Math.max(0, Math.floor(s));
  return [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map((v) => String(v).padStart(2, '0')).join(':');
};

// ------------------------------------------------------------------ estado
al('etapa', (m) => {
  if (m.nada) { E.etapa = null; E.etapaFin = null; return; }
  E.etapa = { ...m, t0: performance.now() - (m.transcurrido || 0) * 1000 };
  if (!m.terminada) E.etapaFin = null;
});
al('etapa_fin', (m) => { E.etapaFin = m; E.etapaSig = false; });
al('cartel', (m) => {
  E.cartel = { obj: m.obj, tipo: m.tipo, t0: performance.now() };
  // FUN de SHOW_PIC_SP: tipo 4 (mision) quest1 / quest2, tipo 7 (GO) go1 / go2, al azar
  const otro = Math.random() < 0.5;
  if (m.tipo === 4) sonar(otro ? 'quest2' : 'quest1');
  else if (m.tipo === 7) sonar(otro ? 'go2' : 'go1');
});
al('mapa', () => { E.etapaFin = null; });

// ------------------------------------------------------------------ HUD
export function HudEtapa() {
  const et = E.etapa;
  if (!et) return null;
  const t = et.terminada && E.etapaFin ? E.etapaFin.tiempo_s : (performance.now() - et.t0) / 1000;
  const pasado = et.base_s && t > et.base_s;
  return html`<div class="hud-etapa">
    <div class=${'etapa-reloj' + (pasado ? ' pasado' : '')} title=${et.base_s ? `Base time ${reloj(et.base_s)}` : ''}>
      <${Cifras} txt=${reloj(t)} serie="i" /></div>
    ${et.dificultad ? html`<div class=${'etapa-dif dif-' + et.dificultad}>${et.dificultad_nombre}</div>` : ''}
    <div class="etapa-muertes" title="Kills">
      <span class="calavera"><img src="/api/combo/w058_01.png" draggable="false" /><img class="ojos" src="/api/combo/w058_05.png" draggable="false" /></span>
      <${Cifras} txt=${et.muertes || 0} serie="dead" alto=${30} />
    </div>
    ${et.combo > 1 && !et.terminada ? html`<div class="etapa-combo"><span>COMBO</span><${Cifras} txt=${et.combo} serie="a9" /></div>` : ''}
  </div>`;
}

// EVENT_ACT_SHOW_PIC_SP [objeto, tipo]: el cartel en el medio de la pantalla. 771 新GO: primero el
// "GO!!" corrido (w056_01) y despues el nitido (w056_03), y se va.
const CARTEL_MS = 1900;
export function Cartel() {
  const c = E.cartel;
  if (!c) return null;
  const t = performance.now() - c.t0;
  if (t > CARTEL_MS) { E.cartel = null; return null; }
  requestAnimationFrame(avisar);
  const go = c.obj === 771 || c.obj === 772 || c.obj === 773;
  const src = go ? `/api/comm/w056_0${t < 180 ? 1 : 3}.png` : `/api/objeto/${c.obj}.png`;
  const esc = t < 180 ? 1.6 - t / 180 * 0.6 : 1;
  const alfa = t > CARTEL_MS - 400 ? (CARTEL_MS - t) / 400 : 1;
  return html`<div class="cartel"><img src=${src} style=${`transform:scale(${esc});opacity:${alfa}`} draggable="false" /></div>`;
}

// ------------------------------------------------------------------ resultados
export function ResultadoEtapa() {
  const r = E.etapaFin;
  if (!r) return null;
  const pr = r.premio || {};
  const cerrar = () => { E.etapaFin = null; avisar(); };
  return html`<div class="ventana etapa-fin" style="z-index:${(E.zTop || 10) + 5}">
    <div class="ventana-titulo"><span>Instance Run Results</span><button class="cerrar" onClick=${cerrar}>×</button></div>
    <div class="ventana-cuerpo">
      <table class="etapa-tabla">
        <tr><th>Player</th><th>Kills</th><th>Boss KOs</th><th>Deaths</th><th>Combos</th><th>Score</th><th>Rank</th></tr>
        ${(r.filas || []).map((f) => html`<tr>
          <td class="izq">${f.nombre}</td><td><${Cifras} txt=${f.muertes} serie="d" /></td><td><${Cifras} txt=${f.jefes} serie="d" /></td>
          <td><${Cifras} txt=${f.caidas} serie="d" /></td><td><${Cifras} txt=${f.combo} serie="d" /></td>
          <td><${Cifras} txt=${miles(f.puntaje)} serie="g" /></td><td class=${'nota nota-' + f.nota}>${f.nota}</td></tr>`)}
      </table>
      <div class="etapa-tiempo">${r.dificultad_nombre ? html`<span class="tenue">${r.dificultad_nombre} · </span>` : ''}<span class="tenue">Clear Time</span> <${Cifras} txt=${reloj(r.tiempo_s)} serie="i" alto=${18} />
        ${r.base_s ? html`<span class="tenue"> / ${reloj(r.base_s)}</span>` : ''}</div>
      <div class="etapa-pie">
        <div class="etapa-nota"><div class="tenue">Rating</div><div class=${'nota-grande nota-' + r.nota}>${r.nota}</div></div>
        <div class="etapa-premio"><div class="tenue">Final Rewards</div>
          <div class="fila"><span class="etq">Experience</span><${Cifras} txt=${miles(pr.exp)} serie="e" /></div>
          <div class="fila"><span class="etq">Skill XP</span><${Cifras} txt=${miles(pr.exp_hab)} serie="f" /></div>
          <div class="fila"><span class="etq">Silver</span><${Cifras} txt=${miles(pr.oro)} serie="g" /></div>
          <div class="etapa-objetos">${(r.premio_items || []).map((it) => html`<div class="ranura chica" title=${it.nombre}>
            <img src=${`/api/icono/${it.icono}.png`} draggable="false" onError=${(ev) => { ev.target.style.visibility = "hidden"; }} />${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}</div>`)}
          ${!(r.premio_items || []).length ? html`<span class="tenue">—</span>` : ''}</div>
        </div>
        <div class="etapa-botones">
          ${r.siguiente ? html`<button onClick=${() => { E.etapaSig = !E.etapaSig; avisar(); }} title="Go to next level">Next</button>` : ''}
          <button onClick=${() => { mandar({ t: 'etapa_salir' }); cerrar(); }} title="Return to the entrance.">Castle</button>
        </div>
      </div>
      ${E.etapaSig ? html`<div class="etapa-siguiente">
        <div>Do you want to go to the next level?</div>
        <div class="tenue">The next level is:</div><b>${r.siguiente_nombre}</b>
        <div class="fila"><button onClick=${() => { mandar({ t: 'etapa_siguiente' }); cerrar(); }}>Go</button>
          <button class="secundario" onClick=${() => { E.etapaSig = false; avisar(); }}>Cancel</button></div>
      </div>` : ''}
    </div>
  </div>`;
}
