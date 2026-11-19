// La herencia de refuerzo (herencia.py): la ventana 71830 "Equipment enhancement inheritance" con sus cuatro casillas
// (la carta, el equipo destino, el auxiliar y el equipo original). En HTML para las dos interfaces: cada casilla se
// llena arrastrando desde la mochila o con un clic, que muestra lo que sirve para esa casilla. "Inherit" pide la
// confirmacion al servidor (3986-3988) y despues hereda.
import { h } from 'preact';
import { useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir } from './state.js';
import { mandar, al } from './network.js';
import { iconoItem } from './graphics.js';
import { tip, tipItem, Ventana, Texto } from './ui.js';

const html = htm.bind(h);
const CASILLAS = [
  ['libro', 'Inheritance letter', (it) => it.categoria === '強化繼承書'],
  ['destino', 'Target equipment', (it) => it.reforzable],
  ['aux', 'Auxiliary props (optional)', (it) => it.categoria === '強化繼承輔助道具'],
  ['origen', 'Original equipment', (it) => it.reforzable && (it.ref || 0) >= 3],
];
const estado = () => (E.herencia ||= { libro: null, destino: null, aux: null, origen: null, conf: null, elegir: null });

al('herencia', (m) => {
  const s = estado();
  if (m.abrir) { abrir('herencia', true); if (m.k != null) s.libro = m.k; }
  if (m.conf !== undefined) s.conf = m.conf ? { texto: m.texto, pct: m.pct } : null;
  if (m.hecho) { s.origen = null; s.conf = null; }
});
al('bolsa', () => {                       // si algo se gasto o se movio, la casilla se vacia
  const s = E.herencia; if (!s) return;
  const b = (E.bolsa && E.bolsa.bolsa) || [];
  for (const [k, , ok] of CASILLAS) if (s[k] != null && (!b[s[k]] || !ok(b[s[k]]))) s[k] = null;
});

const pedido = (s) => {
  const d = (k) => (s[k] == null ? null : { cont: 'bolsa', k: s[k] });
  return { libro: d('libro'), aux: d('aux'), origen: d('origen'), destino: d('destino') };
};

export function HerenciaWnd() {
  const s = estado();
  const [sobre, setSobre] = useState(null);
  const b = (E.bolsa && E.bolsa.bolsa) || [];
  const cerrar = () => { abrir('herencia', false); s.conf = null; s.elegir = null; tip(null); };
  const poner = (k, slot) => { s[k] = slot; s.conf = null; s.elegir = null; avisar(); };
  const casilla = ([k, nombre, ok]) => {
    const it = s[k] != null ? b[s[k]] : null;
    const opciones = b.map((x, i) => [x, i]).filter(([x, i]) => x && ok(x) && !CASILLAS.some(([o]) => o !== k && s[o] === i));
    return html`<div class="hz-casilla-caja">
      <span class="hz-nombre">${nombre}</span>
      <div class=${'m-casilla hz-casilla' + (sobre === k ? ' sobre' : '') + (it ? ' llena' : '')}
        onDragOver=${(ev) => { ev.preventDefault(); setSobre(k); }} onDragLeave=${() => setSobre(null)}
        onDrop=${(ev) => { ev.preventDefault(); setSobre(null); const x = ev.dataTransfer.getData('text/x-slot'); if (x !== '' && b[+x] && ok(b[+x])) poner(k, +x); }}
        onClick=${() => { s.elegir = s.elegir === k ? null : k; avisar(); }}
        onContextMenu=${(ev) => { ev.preventDefault(); poner(k, null); }}
        onMouseMove=${(ev) => it && tip(ev, tipItem(it))} onMouseLeave=${() => tip(null)}>
        ${it ? html`<div class="m-item"><img src=${iconoItem(it.icono)} />${it.ref ? html`<span class="hz-ref">+${it.ref}</span>` : ''}</div>`
          : html`<span class="hz-mas">+</span>`}
      </div>
      ${s.elegir === k ? html`<div class="m-panel hz-elegir">${opciones.length ? opciones.map(([x, i]) => html`<button onClick=${() => poner(k, i)}>
          <img src=${iconoItem(x.icono)} /><span>${x.nombre}</span></button>`) : html`<div class="tenue">Nothing in your backpack fits here.</div>`}</div>` : ''}
    </div>`;
  };
  const listo = s.libro != null && s.origen != null && s.destino != null;
  const ori = s.origen != null ? b[s.origen] : null;
  return html`<${Ventana} id="herencia" titulo="Equipment enhancement inheritance" ancho=${330} cerrar=${cerrar}>
    <div class="hz">
      <div class="hz-grilla">${CASILLAS.map(casilla)}</div>
      <div class="hz-flecha">${ori && ori.ref ? html`<b>+${ori.ref}</b> moves from the original to the target` : 'Only the enhancement level moves; green attributes and gems stay.'}</div>
      ${s.conf ? html`<div class="hz-conf"><${Texto} t=${s.conf.texto} /></div>` : ''}
      <p class="tenue hz-ayuda">The item level of both pieces cannot differ by more than 20. The original needs +3 or more and goes back to +0 whatever happens.
        Right click a square to empty it.</p>
      <div class="seg">
        ${s.conf ? html`<button class="principal" onClick=${() => { mandar({ t: 'herencia', ...pedido(s) }); s.conf = null; avisar(); }}>Inherit (${s.conf.pct}%)</button>
          <button class="secundario" onClick=${() => { s.conf = null; avisar(); }}>Back</button>`
          : html`<button class="principal" disabled=${!listo} onClick=${() => mandar({ t: 'herencia_ver', ...pedido(s) })}>Inherit…</button>
          <button class="secundario" onClick=${cerrar}>Close</button>`}
      </div>
    </div>
  </${Ventana}>`;
}
