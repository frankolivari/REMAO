// La reparacion (ventana 2900, CWndRepairList 2901; accion de NPC 28). La lista son las piezas puestas y de la mochila
// con durabilidad < maximo, con el coste de cada una (398 "Repair fee: %d"); 2903 la plata, 2904 el total, 2905 repara
// la elegida (C->S 0x3B) y 2906 todo lo puesto (C->S 0x3C). Los cupones de descuento (59000..59003) no estan.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { iconoItem } from './graphics.js';

const html = htm.bind(h);
const fmt = (n) => Number(n || 0).toLocaleString('en-US');

al('reparar', (m) => { E.reparar = { ...m, sel: E.reparar && m.lista.some((f) => clave(f) === E.reparar.sel) ? E.reparar.sel : null }; });
al('mapa', () => { E.reparar = null; });
const clave = (f) => `${f.donde}:${f.k}`;

export function RepararWnd() {
  const w = E.reparar;
  if (!UI.listo || !w) return null;
  const cerrar = () => { E.reparar = null; mandar({ t: 'reparar', cerrar: true }); avisar(); };
  const elegida = w.lista.find((f) => clave(f) === w.sel);
  const puestas = w.lista.filter((f) => f.donde === 'equipo');
  const total = elegida ? elegida.coste : puestas.reduce((s, f) => s + f.coste, 0);
  const b = {
    2901: { html: html`<div class="mascota-lista">${w.lista.map((f) => html`<div class=${'mascota-fila' + (clave(f) === w.sel ? ' sel' : '')}
        title=${`Repair fee: ${f.coste}`} onClick=${() => { w.sel = clave(f); avisar(); }}>
      <img src=${iconoItem(f.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
      <div><${Letras} t=${f.nombre} w=${150} hh=${16} /><${Letras} t=${`Durability ${f.act} / ${f.max}${f.donde === 'equipo' ? '  (equipped)' : ''}`}
        col=${f.act <= 0 ? '#ff0000' : color(103)} w=${180} hh=${16} /></div></div>`)}
      ${!w.lista.length ? html`<div class="tenue" style="padding:6px">Nothing needs repairing.</div>` : ''}</div>` },
    2902: { oculto: true },
    2903: { texto: `Have money ${fmt(w.oro)}` },
    2904: { texto: `Repair cost ${fmt(total)}` },
    2905: elegida ? { clic: () => mandar({ t: 'reparar', donde: elegida.donde, k: elegida.k }) } : { apagado: true },
    2906: puestas.length ? { clic: () => mandar({ t: 'reparar', todo: true }) } : { apagado: true },
  };
  for (const id of [59000, 59001, 59002, 59003]) b[id] = { apagado: true, tip: 'No discount coupons.' };
  return html`<${Wnd} id=${2900} clave="reparar" x=${Math.round(innerWidth / 2 - 150)} y=${80} arrastrable=${true} cerrar=${cerrar} b=${b} />`;
}
