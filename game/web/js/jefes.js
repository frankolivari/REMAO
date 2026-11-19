// El libro de BOSS (bosskill.l): la ventana 44000 "BOSS illustrated book" ("Monster Manual [Alt+L]", 45003) y la de
// botin 47000. La lista son todos los jefes (王 de monster.xml, por id); el servidor manda las muertes (S->C 322: Normal /
// Advanced / Excellent, string 2443). Filas 44050..44059 (celdas 44100 Level "%d", 44101 nombre o "????" con 2505,
// 44102 una X por modo con muertes, 44103 total con 2443, 44104..44106 el premio a 9 / 99 / 999: icono 42040 si
// llego, 42041 si no, con 2455), blanco (30012) si lo mato y gris (30024) si no. 44003 la barra de jefes matados,
// 44002 el dibujo del elegido (sin matarlo, la silueta), 44001 "LV%03d %s". 44005 cambia el orden: 2963 "Ranking"
// (matados por nivel de mayor a menor, despues los otros de menor a mayor) / 2964 "Kill order" (por muertes; empate,
// menor nivel). Elegir una fila abre 47000: Easy (47050.., 20) 一般掉寶, Medium (47100.., 15) 特殊掉寶1, Hard (47200.., 10)
// 特殊掉寶2.
import { h } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { iconoUI, iconoItem, sprite } from './graphics.js';
import { tip, tipItem } from './ui.js';

const html = htm.bind(h);
const llenar = (t, ...a) => { let s = String(t || ''); for (const x of a) s = s.replace(/%(\d*)[sd]/, String(x)); return s.replace(/\\n/g, '\n'); };

E.jefes = { muertes: {}, cat: null, textos: {} };
al('jefes', (m) => {
  if (m.todo) E.jefes.muertes = { ...m.muertes };
  else Object.assign(E.jefes.muertes, m.muertes);
});
al('jefes_catalogo', (m) => { E.jefes.cat = m.lista; E.jefes.textos = m.textos || {}; });

export function abrirJefes() {
  if (E.jefesWnd) { E.jefesWnd = null; avisar(); return; }
  E.jefesWnd = { orden: 0, desde: 0, sel: null, botin: false };
  if (!E.jefes.cat) mandar({ t: 'jefes' });
  avisar();
}
const muertes = (id) => E.jefes.muertes[id] || [0, 0, 0];
const total = (id) => muertes(id).reduce((a, b) => a + b, 0);

function ordenar(lista, modo) {
  const l = lista.slice();
  if (modo === 0) {
    l.sort((a, b) => {
      const ka = total(a.id) > 0, kb = total(b.id) > 0;
      if (ka !== kb) return ka ? -1 : 1;
      return ka ? b.nivel - a.nivel : a.nivel - b.nivel;
    });
  } else l.sort((a, b) => total(b.id) - total(a.id) || a.nivel - b.nivel);
  return l;
}

// 44002: el dibujo del jefe (wait, de frente) achicado para entrar; sin matarlo, la silueta quieta
function Dibujo({ jefe, matado }) {
  const ref = useRef();
  useEffect(() => {
    let vivo = true;
    const t0 = performance.now();
    const pintar = () => {
      if (!vivo) return;
      const cv = ref.current;
      const s = jefe && sprite(jefe.sprite, 'wait');
      if (cv) {
        const g = cv.getContext('2d');
        g.clearRect(0, 0, cv.width, cv.height);
        if (s) {
          const lista = s.porDir[4] || s.porDir[Object.keys(s.porDir)[0]] || [];
          const c = lista.length ? lista[matado ? Math.floor((performance.now() - t0) / 150) % lista.length : 0] : null;
          if (c) {
            const k = Math.min(1, (cv.width - 8) / c.ancho, (cv.height - 8) / c.alto);
            const w = c.ancho * k, hh = c.alto * k;
            g.drawImage(s.img, c.x, 0, c.ancho, c.alto, (cv.width - w) / 2, cv.height - hh - 4, w, hh);
            if (!matado) { g.globalCompositeOperation = 'source-in'; g.fillStyle = '#111'; g.fillRect(0, 0, cv.width, cv.height); g.globalCompositeOperation = 'source-over'; }
          }
        }
      }
      requestAnimationFrame(pintar);
    };
    pintar();
    return () => { vivo = false; };
  }, [jefe && jefe.id, matado]);
  return html`<canvas ref=${ref} width="180" height="131" style="position:absolute;left:0;top:0"></canvas>`;
}

function Celda({ x, w, t, col, tipText, al: alin = 'center' }) {
  return html`<div style=${`position:absolute;left:${x}px;top:0`} onMouseMove=${tipText ? (ev) => tip(ev, html`<div style="white-space:pre-wrap">${tipText}</div>`) : null}
    onMouseLeave=${tipText ? () => tip(null) : null}><${Letras} t=${String(t)} col=${col} tam=${12} alinear=${alin} w=${w} hh=${15} /></div>`;
}

function BotinWnd({ jefe }) {
  const w = E.jefesWnd;
  if (!jefe || !w.botin) return null;
  const matado = total(jefe.id) > 0;
  const b = { 47001: { texto: matado ? `LV${String(jefe.nivel).padStart(3, '0')} ${jefe.nombre}` : '????', col: matado ? undefined : color(30024) } };
  [[47050, 20], [47100, 15], [47200, 10]].forEach(([base, n], t) => {
    const l = (jefe.botin && jefe.botin[t]) || [];
    for (let i = 0; i < n; i++) {
      const it = l[i];
      b[base + i] = it ? { html: html`<img src=${iconoItem(it.icono)} draggable="false" style="position:absolute;left:0;top:0;width:36px;height:36px"
        onMouseMove=${(ev) => tip(ev, tipItem({ ...it, cant: it.cant }))} onMouseLeave=${() => tip(null)}
        onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` } : { oculto: true };
    }
  });
  const v = E.ventanas.jefes || {};
  return html`<${Wnd} id=${47000} clave="jefes_botin" x=${(v.x ?? 500) + 290} y=${v.y ?? 18} arrastrable=${true}
    cerrar=${() => { w.botin = false; avisar(); }} b=${b} />`;
}

export function JefesWnd() {
  const w = E.jefesWnd;
  if (!UI.listo || !w) return null;
  const tx = E.jefes.textos;
  const lista = ordenar(E.jefes.cat || [], w.orden);
  const desde = Math.max(0, Math.min(w.desde, lista.length - 10));
  const jefe = lista.find((j) => j.id === w.sel) || null;
  const matados = lista.filter((j) => total(j.id) > 0).length;
  const blanco = color(30012), gris = color(30024);
  const b = {
    44001: { texto: jefe ? (total(jefe.id) > 0 ? `LV${String(jefe.nivel).padStart(3, '0')} ${jefe.nombre}` : '????') : '' },
    44002: { html: html`<${Dibujo} jefe=${jefe} matado=${jefe && total(jefe.id) > 0} />` },
    44003: { valor: matados, max: Math.max(1, lista.length), texto: `${matados} / ${lista.length}` },
    44005: { texto: w.orden === 0 ? tx[2963] || 'Ranking' : tx[2964] || 'Kill order', clic: () => { w.orden = 1 - w.orden; avisar(); } },
    44011: { oculto: true },
  };
  for (let i = 0; i < 10; i++) {
    const j = lista[desde + i];
    if (!j) { b[44050 + i] = { oculto: true }; continue; }
    const m = muertes(j.id), t = total(j.id), col = t > 0 ? blanco : gris;
    const premio = (k, n, pct) => html`<img src=${iconoUI(t >= n ? 42040 : 42041)} draggable="false" style=${`position:absolute;left:${212 + k * 15}px;top:0`}
      onMouseMove=${(ev) => tip(ev, html`<div style=${`white-space:pre-wrap;color:${t >= n ? '#ffe36a' : '#9a9a9a'}`}>${llenar(String(tx[2455] || '').replace(/^\/c#%s\s*/, ''), j.nombre, n, pct, pct)}</div>`)}
      onMouseLeave=${() => tip(null)} />`;
    b[44050 + i] = { mostrar: true, w: 260, h: 14, html: html`<div class=${'jefe-fila' + (j.id === w.sel ? ' sel' : '')} onClick=${() => { w.sel = j.id; w.botin = true; avisar(); }}
        onWheel=${(ev) => { ev.preventDefault(); w.desde = Math.max(0, Math.min(lista.length - 10, desde + (ev.deltaY > 0 ? 1 : -1))); avisar(); }}>
      <${Celda} x=${5} w=${38} t=${j.nivel} col=${col} />
      <${Celda} x=${44} w=${98} t=${t > 0 ? j.nombre : '????'} col=${col} tipText=${j.mapa ? llenar(tx[2505], j.mapa, '') : ''} />
      <${Celda} x=${143} w=${26} t=${m.map((n) => (n > 0 ? 'X' : '')).join('')} col=${col} />
      <${Celda} x=${170} w=${38} t=${t} col=${col} tipText=${llenar(tx[2443], m[0], m[1], m[2])} />
      ${premio(0, 9, 5)}${premio(1, 99, 10)}${premio(2, 999, 15)}</div>` };
  }
  return html`<${Wnd} id=${44000} clave="jefes" x=${500} y=${18} arrastrable=${true} cerrar=${() => { E.jefesWnd = null; avisar(); }} b=${b} />
    <${BotinWnd} jefe=${jefe} />`;
}
