// El pase de temporada de AL2 TW (script/battlepass.l, la ventana del pase; pase.py): niveles con su premio libre y
// el pago, las tareas del dia y de la semana, desbloquear el pase pago y subir niveles con la piedra. Solo con la capa
// AL2 TW encendida (el servidor manda 'pase_hay' al entrar).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar } from './state.js';
import { mandar, al } from './network.js';
import { Ventana, tip } from './ui.js';
import { iconoItem } from './graphics.js';

const html = htm.bind(h);
E.pase = null;
E.paseHay = null;
E.pasePest = 'premios';
al('pase', (m) => { E.pase = m.nada ? null : m; if (m.nada) E.paseHay = null; });
al('pase_hay', (m) => { E.paseHay = m; });
al('pase_aviso', () => { if (E.pase) mandar({ t: 'pase', a: 'ver' }); });

export const abrirPase = () => {
  if (E.pase) { E.pase = null; avisar(); return; }
  mandar({ t: 'pase', a: 'ver' });
};
const fmt = (n) => (n || 0).toLocaleString('en-US');
const restan = (t) => {
  const s = Math.max(0, Math.round(t - Date.now() / 1000));
  const d = Math.floor(s / 86400), hh = Math.floor((s % 86400) / 3600);
  return d ? `${d}d ${hh}h` : `${hh}h ${Math.floor((s % 3600) / 60)}m`;
};

function Premio({ x, ok, ya, cerrado, reclamar }) {
  if (!x.length) return html`<div class="ps-premio vacio"></div>`;
  return html`<div class=${'ps-premio' + (ya ? ' ya' : '') + (ok && !ya && !cerrado ? ' listo' : '') + (cerrado ? ' cerrado' : '')}
    onClick=${() => { if (ok && !ya && !cerrado) reclamar(); }}>
    ${x.map((r) => html`<span onMouseMove=${(ev) => tip(ev, html`<div><b>${r.nombre}</b>${r.n > 1 ? ` x${fmt(r.n)}` : ''}</div>`)} onMouseLeave=${() => tip(null)}>
      <img src=${iconoItem(r.icono)} draggable="false" />${r.n > 1 ? html`<b>${fmt(r.n)}</b>` : ''}</span>`)}
    ${ya ? html`<i class="ps-ok">✓</i>` : cerrado ? html`<i class="ps-lock">🔒</i>` : ''}</div>`;
}

function Premios({ w }) {
  return html`<div class="ps-niveles">
    ${w.niveles.map((n) => html`<div class=${'ps-col' + (n.nivel <= w.nivel ? ' alcanzado' : '') + (n.grande ? ' grande' : '')} key=${n.nivel}>
      <div class="ps-nv">${n.nivel}</div>
      <${Premio} x=${n.libre} ok=${n.nivel <= w.nivel} ya=${n.ya_libre} reclamar=${() => mandar({ t: 'pase', a: 'reclamar', nivel: n.nivel })} />
      <${Premio} x=${n.pago} ok=${n.nivel <= w.nivel} ya=${n.ya_pago} cerrado=${!w.premium} reclamar=${() => mandar({ t: 'pase', a: 'reclamar', nivel: n.nivel, pago: 1 })} />
    </div>`)}
  </div>`;
}

function Tareas({ titulo, l, hasta }) {
  return html`<div class="ps-tareas"><h5>${titulo}${hasta ? html`<span class="tenue chico-txt">resets in ${restan(hasta)}</span>` : ''}</h5>
    ${l.map((t) => html`<div class=${'ps-tarea' + (t.hecha ? ' hecha' : '')} key=${t.id}>
      <span>${t.texto}</span>
      <div class="as-barra mejora"><i style=${`width:${Math.min(100, (100 * t.prog) / t.meta)}%`}></i><span>${t.prog} / ${t.meta}</span></div>
      <b>+${t.exp}</b></div>`)}</div>`;
}

export function PaseWnd() {
  const w = E.pase;
  if (!w || E.pantalla !== 'juego') return null;
  const cerrar = () => { E.pase = null; tip(null); avisar(); };
  const pest = (k, t) => html`<button class=${'chico' + (E.pasePest === k ? '' : ' secundario')} onClick=${() => { E.pasePest = k; avisar(); }}>${t}</button>`;
  return html`<${Ventana} id="pase" clase="pase" titulo=${`Pass · ${w.nombre}`} ancho=${760} cerrar=${cerrar}>
    <div class="ps">
      <div class="ps-cab">
        <div class="ps-lv"><small>Pass level</small><b>${w.nivel}</b></div>
        <div class="ps-exp">${w.pide ? html`<div class="as-barra mejora"><i style=${`width:${(100 * w.exp) / w.pide}%`}></i><span>${w.exp} / ${w.pide} pass EXP</span></div>`
          : html`<div class="tenue">Highest level reached</div>`}
          <div class="tenue chico-txt">Season ends in ${restan(w.hasta)}</div></div>
        <div class="ps-botones">
          ${w.premium ? html`<span class="ps-premium-si">★ Premium</span>`
            : html`<button class="chico" title=${w.tengo_premium ? 'Use your Premium Pass' : `No Premium Pass in your bag: ${fmt(w.precio_premium)} Angel Gold`}
              onClick=${() => mandar({ t: 'pase', a: 'premium' })}>${w.tengo_premium ? 'Unlock premium' : `Unlock premium · ${fmt(w.precio_premium)} AG`}</button>`}
          ${w.pide ? html`<button class="chico secundario" title=${`Uses a ${w.piedra} (Item Mall)`} disabled=${!w.tengo_piedras}
            onClick=${() => mandar({ t: 'pase', a: 'nivel' })}>Level up (${w.tengo_piedras})</button>` : ''}
        </div>
      </div>
      <div class="ps-pest">${pest('premios', 'Rewards')}${pest('tareas', 'Tasks')}${pest('ayuda', 'Help')}</div>
      ${E.pasePest === 'premios' ? html`<div class="ps-filas"><div class="ps-rot"><span></span><span>Free</span><span>Premium</span></div><${Premios} w=${w} /></div>`
        : E.pasePest === 'tareas' ? html`<div class="ps-dos"><${Tareas} titulo="Daily tasks" l=${w.diarias} /><${Tareas} titulo="Weekly tasks" l=${w.semanales} /></div>`
          : html`<div class="ps-ayuda">
            <p>Complete daily and weekly tasks to earn pass EXP and raise your pass level. Every level has a free reward; the
              premium track unlocks with a <b>Premium Pass</b>. Daily tasks change every day at 12:00 and weekly tasks every
              Thursday at 12:00. A <b>${w.piedra}</b> from the Item Mall raises the pass one level.</p>
            <p class="tenue">Rewards you don't claim stay available until the season ends.</p></div>`}
    </div>
  </${Ventana}>`;
}
