// La reparacion (ventana 2900, CWndRepairList 2901; accion de NPC 28). La lista son las piezas puestas y de la mochila
// con durabilidad < maximo, con el coste de cada una (398 "Repair fee: %d"); 2903 la plata, 2904 el total, 2905 repara
// la elegida (C->S 0x3B) y 2906 todo lo puesto (C->S 0x3C). Los cupones de descuento (59000..59003) no estan.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { iconoItem } from './graphics.js';
import { Ventana, tip, tipItem } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const fmt = (n) => Number(n || 0).toLocaleString('en-US');

al('reparar', (m) => { E.reparar = { ...m, sel: E.reparar && m.lista.some((f) => clave(f) === E.reparar.sel) ? E.reparar.sel : null }; });
al('mapa', () => { E.reparar = null; });
const clave = (f) => `${f.donde}:${f.k}`;

// la interfaz moderna: cada pieza con su barra de durabilidad y su costo; Repair (la elegida) y Repair equipped
function RepararM() {
  const w = E.reparar;
  const cerrar = () => { E.reparar = null; mandar({ t: 'reparar', cerrar: true }); avisar(); };
  const elegida = w.lista.find((f) => clave(f) === w.sel);
  const puestas = w.lista.filter((f) => f.donde === 'equipo');
  const tot = puestas.reduce((s, f) => s + f.coste, 0);
  return html`<${Ventana} id="reparar_m" clase="repair" titulo="Repair" ancho=${400} x0=${Math.round(innerWidth / 2 - 200)} y0=${100} cerrar=${cerrar}>
    <div class="cj">
      <div class="cj-lista">${w.lista.map((f) => { const p = Math.max(0, Math.min(100, (100 * f.act) / Math.max(1, f.max)));
        return html`<div key=${clave(f)} class=${'cj-fila' + (clave(f) === w.sel ? ' sel' : '')} onClick=${() => { w.sel = clave(f); avisar(); }}>
          <div class="st-icono"><img src=${iconoItem(f.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></div>
          <div class="cj-txt"><b>${f.nombre}</b>${f.donde === 'equipo' ? html` <span class="fm-chip" style="font-size:9px;padding:2px 5px">worn</span>` : ''}
            <div class="rp-dur"><div class="rf-tasa-barra"><i style=${`width:${p}%;background:${p > 50 ? '#4ade80' : p > 20 ? '#facc15' : '#f87171'}`}></i></div>
              <span class=${f.act <= 0 ? 'cj-falta' : 'tenue'}>${f.act} / ${f.max}</span></div></div>
          <span class="tm-oro chico"><i></i>${fmt(f.coste)}</span></div>`; })}
        ${!w.lista.length ? html`<div class="pm-nada" style="padding:30px"><div>🛠️</div><div>Nothing needs repairing.</div></div>` : ''}</div>
      <div class="sm-pie"><span class="tenue chico-txt">You have</span><span class="tm-oro chico"><i></i>${fmt(w.oro)}</span><span class="espacio"></span>
        <button class="secundario" disabled=${!elegida} onClick=${() => mandar({ t: 'reparar', donde: elegida.donde, k: elegida.k })}>Repair${elegida ? ` (${fmt(elegida.coste)})` : ''}</button>
        <button class="principal" disabled=${!puestas.length} onClick=${() => mandar({ t: 'reparar', todo: true })}>Repair worn${puestas.length ? ` (${fmt(tot)})` : ''}</button></div>
    </div>
  </${Ventana}>`;
}

export function RepararWnd() {
  const w = E.reparar;
  if (w && esModerno()) return html`<${RepararM} />`;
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
