// Los enlaces de objetos en el chat: Shift+clic en un objeto de la mochila (o del equipo) pone "[Nombre]" en el cuadro
// del chat; al mandar, cada "[Nombre]" enlazado va como {i:id:ref} y el servidor lo deja como {i:id:ref:Nombre} si el
// que habla tiene ese objeto. Las lineas los muestran como [Nombre] de color, con el tooltip del objeto (pedido al
// servidor la primera vez: 'item_info').
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { tip, tipItem } from './ui.js';

const html = htm.bind(h);
export const RE_ENLACE = /\{i:(\d+):(\d+):([^}]*)\}/g;
const cache = new Map();                        // "id:ref" -> info | 'pidiendo'
al('item_info', (m) => { cache.set(`${m.id}:${m.ref}`, m.info); });

let enlazados = [];                              // [{nombre, token}] de lo que se esta escribiendo
let ponerTexto = null;                           // el setter del cuadro del chat (moderno.js)
export function registrarChat(f) { ponerTexto = f; }
export function enlazarItem(it) {
  if (!it || !ponerTexto) return false;
  const nombre = `[${it.nombre}]`;
  enlazados.push({ nombre, token: `{i:${it.id}:${it.ref || 0}}` });
  ponerTexto((t) => `${t}${t && !t.endsWith(' ') ? ' ' : ''}${nombre} `);
  setTimeout(() => document.getElementById('m-chat-txt')?.focus(), 0);
  return true;
}
// al mandar: los [Nombre] que se enlazaron pasan a {i:id:ref} (cada uno una vez, en orden)
export function conEnlaces(t) {
  let out = t;
  for (const e of enlazados) {
    const i = out.indexOf(e.nombre);
    if (i >= 0) out = out.slice(0, i) + e.token + out.slice(i + e.nombre.length);
  }
  enlazados = [];
  return out;
}
export const sinEnlaces = (t) => String(t || '').replace(RE_ENLACE, (_, _i, _r, n) => `[${n}]`);

function Enlace({ id, r: ref, nombre }) {
  const k = `${id}:${ref}`;
  const ver = (ev) => {
    const info = cache.get(k);
    if (!info) { if (!cache.has(k)) { cache.set(k, null); mandar({ t: 'item_info', id: +id, ref: +ref }); } tip(ev, html`<div><b>${nombre}</b><div class="tenue">…</div></div>`); return; }
    tip(ev, html`<div>${tipItem({ ...info, venta: 0 })}</div>`);
  };
  return html`<span class="c-enlace" onMouseMove=${ver} onMouseLeave=${() => tip(null)}>[${nombre}]</span>`;
}
// parte el texto en pedazos: los textos van a `Texto` (los colores /c) y los enlaces como chips
export function ConEnlaces({ t, Texto }) {
  const s = String(t || '');
  if (!s.includes('{i:')) return html`<${Texto} t=${s} />`;
  const out = [];
  let i = 0;
  for (const m of s.matchAll(RE_ENLACE)) {
    if (m.index > i) out.push(html`<${Texto} t=${s.slice(i, m.index)} />`);
    out.push(html`<${Enlace} id=${m[1]} r=${m[2]} nombre=${m[3]} />`);
    i = m.index + m[0].length;
  }
  if (i < s.length) out.push(html`<${Texto} t=${s.slice(i)} />`);
  return html`${out}`;
}
setInterval(() => { if (cache.size > 300) cache.clear(); }, 60000);
export { avisar as _avisar };
