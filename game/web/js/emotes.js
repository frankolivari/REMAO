// Los emotes (emotion.l): la ventana 3001 (chica: solo la barra de 10 casillas 57101..57110) o 3011 (grande: la
// barra mas la lista 3017 de 10 x 2 con los 12 gratis y los comprados), sobre la barra de atajos
// (WND_QUICK_COMMAND + 28, -50). 3002 / 3012 cambian de tamaño. Clic en la lista o en una casilla -> el emote
// (C->S 22 sub 1); arrastrar de la lista a una casilla la pone (sub 6), de casilla a casilla la mueve y soltarla
// afuera la borra; Alt+1..Alt+0 usan las casillas (el fondo lo dice). Se abre al entrar (main.lua) y con
// "Expression [Alt+N]" (121).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { iconoUI } from './graphics.js';
import { tip } from './ui.js';
import { disposicion } from './moderno.js';

const html = htm.bind(h);
const CASILLAS = Array.from({ length: 10 }, (_, i) => 57101 + i);

E.emotes = null;
al('emotes', (m) => { E.emotes = m; });

const st = () => (E.ventanas.emotes ||= { abierta: true, grande: false });
const moderno = () => (E.ajustes.estilo || 'moderno') === 'moderno';
// interfaz moderna: la barra de emotes no queda abierta de arranque (N la abre y la cierra)
export function alternarEmotes() { const v = st(); if (moderno()) v.abiertaM = !v.abiertaM; else v.abierta = !v.abierta; avisar(); }
export const usarEmote = (e) => { if (e != null && e >= 0) mandar({ t: 'emote', e }); };
const poner = (k, e) => mandar({ t: 'emote_barra', k, e });

// los iconos (emot/emNNN, phiz/NNN) son de 24 x 24: centrados en la casilla de 29 y en la celda de 25 x 29
function Icono({ x, drag, clic, fin, dx = 2 }) {
  if (!x) return null;
  return html`<img src=${iconoUI(x.icono)} draggable="true" style=${`position:absolute;left:${dx}px;top:2px;cursor:pointer`}
    onDragStart=${(ev) => { drag(ev); tip(null); }} onDragEnd=${fin} onClick=${clic}
    onMouseMove=${(ev) => tip(ev, x.nombre)} onMouseLeave=${() => tip(null)}
    onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />`;
}

// interfaz moderna: un panel propio (la barra de 10 casillas con Alt+1..0 y la lista entera), arriba de la barra de atajos
function EmotesM({ d, v }) {
  const por = new Map(d.lista.map((x) => [x.e, x]));
  const dd = disposicion();
  const soltar = (k) => (ev) => {
    ev.preventDefault();
    const de = ev.dataTransfer.getData('text/x-emote'), dk = ev.dataTransfer.getData('text/x-emote-k');
    if (de === '' || (dk !== '' && +dk === k)) return;
    poner(k, +de);
    if (dk !== '') { poner(+dk, -1); E.emoteMovido = true; }
  };
  return html`<div class="m-panel em-panel" style=${`left:${Math.max(8, dd.emoX)}px;top:${Math.max(8, dd.emoY - (v.grande ? 150 : 40))}px`}>
    <header><b>Emotes</b><span class="tenue">Alt + 1…0</span><span class="espacio"></span>
      <button class="secundario chico" title=${v.grande ? 'Hide the list' : 'Show all emotes'} onClick=${() => { v.grande = !v.grande; avisar(); }}>${v.grande ? '▾' : '▴'}</button>
      <button class="secundario chico" title="Close (N)" onClick=${() => { v.abiertaM = false; tip(null); avisar(); }}>×</button></header>
    ${v.grande ? html`<div class="em-lista">${d.lista.map((x) => html`<div class="em-celda" key=${x.e}><${Icono} x=${x} dx=${0} clic=${() => usarEmote(x.e)}
      drag=${(ev) => ev.dataTransfer.setData('text/x-emote', String(x.e))} /></div>`)}</div>
      <div class="tenue chico-txt">Click to use · drag one onto the bar below</div>` : ''}
    <div class="em-barra">${CASILLAS.map((w, k) => {
      const e = d.barra[k], x = e >= 0 ? por.get(e) : null;
      return html`<div class="em-casilla" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar(k)}>
        <span class="tecla">${(k + 1) % 10}</span>
        <${Icono} x=${x} clic=${() => usarEmote(e)}
          drag=${(ev) => { E.emoteMovido = false; ev.dataTransfer.setData('text/x-emote', String(e)); ev.dataTransfer.setData('text/x-emote-k', String(k)); }}
          fin=${(ev) => { if (ev.dataTransfer.dropEffect === 'none' && !E.emoteMovido) poner(k, -1); }} /></div>`;
    })}</div>
  </div>`;
}

export function EmotesWnd() {
  const d = E.emotes;
  if (!d || E.pantalla !== 'juego') return null;
  const v = st();
  if (moderno() ? !v.abiertaM : !v.abierta) return null;
  if (moderno()) return html`<${EmotesM} d=${d} v=${v} />`;
  if (!UI.listo) return null;
  const id = v.grande ? 3011 : 3001;
  const por = new Map(d.lista.map((x) => [x.e, x]));
  // el fondo (w057_08 / w057_07, 342 x 110) trae su ancla en y 70: la fila "Alt+ 1..0" queda en el rango (0..40) y
  // el resto (la lista de la grande) arriba; las casillas se usan con Alt+1..Alt+0
  const b = {
    [id]: { icono: 0, html: html`<img class="wnd-fondo" src=${iconoUI(id)} style="left:0;top:-70px" draggable="false" />` },
    [v.grande ? 3012 : 3002]: { clic: () => { v.grande = !v.grande; avisar(); } },
  };
  CASILLAS.forEach((w, k) => {
    const e = d.barra[k], x = e >= 0 ? por.get(e) : null;
    b[w] = { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => {
          ev.preventDefault();
          const de = ev.dataTransfer.getData('text/x-emote'), dk = ev.dataTransfer.getData('text/x-emote-k');
          if (de === '') return;
          if (dk !== '' && +dk === k) return;
          poner(k, +de);
          if (dk !== '') { poner(+dk, -1); E.emoteMovido = true; }
        }}>
      <${Icono} x=${x} clic=${() => usarEmote(e)}
        drag=${(ev) => { E.emoteMovido = false; ev.dataTransfer.setData('text/x-emote', String(e)); ev.dataTransfer.setData('text/x-emote-k', String(k)); }}
        fin=${(ev) => { if (ev.dataTransfer.dropEffect === 'none' && !E.emoteMovido) poner(k, -1); }} />
      </div>` };
  });
  if (v.grande) {
    // WND_CLASS_LIST 3017: 10 columnas x 2 filas, separadas 6 px, con la barra 3018
    b[3017] = { html: html`<div class="emotes-lista">
      ${d.lista.map((x) => html`<div class="emotes-celda"><${Icono} x=${x} dx=${0} clic=${() => usarEmote(x.e)}
        drag=${(ev) => ev.dataTransfer.setData('text/x-emote', String(x.e))} /></div>`)}</div>` };
    b[3018] = { oculto: true };
  }
  if ((E.ajustes.estilo || 'moderno') === 'moderno') {        // interfaz moderna: arriba de la barra de atajos
    const d = disposicion();
    return html`<${Wnd} id=${id} clave="emotes_pos_m" x=${d.emoX} y=${d.emoY} z=${6} arrastrable=${true} b=${b} />`;
  }
  const bx = Math.max(520, Math.round(innerWidth / 2 - 40)), by = innerHeight - 36;
  return html`<${Wnd} id=${id} clave="emotes_pos" x=${bx + 28} y=${by - 50} z=${6} arrastrable=${true} b=${b} />`;
}

// Alt+1..Alt+0: las casillas de la barra (quickemot 0..9)
export function teclaEmote(ev) {
  if (!ev.altKey || !E.emotes) return false;
  const m = /^Digit(\d)$/.exec(ev.code || '');      // (con Option en la Mac ev.key no es el numero)
  if (!m) return false;
  const i = (+m[1] + 9) % 10;
  usarEmote(E.emotes.barra[i]);
  return true;
}
