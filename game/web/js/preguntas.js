// Cherubian Academy (q_and_a.l): el menu 61398 (Alt+J, la bombilla 61396), la opcion multiple (61406 -> 61230, salir
// 61282, premios 61341, ayuda 61429) y el Verdadero / Falso (aviso 61352, 61355, funciones 61361, gente 61419,
// liquidacion 61370). Ver game/server/preguntas.py y docs/re/notas_preguntas.md.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { abrirMall } from './mall.js';
import { Ventana } from './ui.js';
import { iconoItem } from './graphics.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const QA = (accion, extra = {}) => mandar({ t: 'qa', accion, ...extra });
const TF = (a) => mandar({ t: 'tf', a });
const num = (v) => Number(v || 0).toLocaleString('en-US');
const T = (id) => (UI.t[String(id)] || {}).title || '';

E.qa = null;          // el estado de la ventana 61230
E.tf = null;          // {fase, pregunta, sel, fin, gente, aviso}
E.academia = false;   // el menu 61398
let reloj = null;
function tictac() {
  clearInterval(reloj);
  reloj = setInterval(() => {
    const q = E.qa && E.qa.pregunta, t = E.tf && E.tf.pregunta;
    if (!q && !t) { clearInterval(reloj); reloj = null; }
    avisar();
  }, 500);
}
const resta = (p) => (p ? Math.max(0, Math.ceil(p.segs - (performance.now() - p.t0) / 1000)) : 0);

al('qa', (m) => {
  if (m.abrir) E.qa = { ...m, pregunta: null, resultado: null, ruleta: 0, giro: null, salir: false, premios: null, ayuda: false };
  else if (E.qa) Object.assign(E.qa, m);
});
al('qa_cerrar', () => { E.qa = null; });
al('qa_ronda', (m) => {
  if (!E.qa) return;
  // la ruleta (FUN_00412390): 32 pasos + la distancia, desacelerando, hasta la casilla del servidor
  const pasos = 32 + ((m.hasta - m.desde + 16) % 16);
  E.qa.giro = { desde: m.desde, pasos, t0: performance.now() };
  E.qa.mundo = m.mundo;
  E.qa.casilla = m.hasta;
});
al('qa_pregunta', (m) => {
  if (!E.qa) return;
  E.qa.pregunta = { ...m, t0: performance.now(), elegida: null, quitar: [], pct: null, todas: false };
  E.qa.resultado = null;
  tictac();
});
al('qa_funcion', (m) => {
  const p = E.qa && E.qa.pregunta;
  if (!p) return;
  if (m.f === 1) p.todas = true;
  if (m.f === 2) p.quitar = m.quitar || [];
  if (m.f === 3) p.pct = m.pct;
});
al('qa_resultado', (m) => {
  if (!E.qa) return;
  E.qa.resultado = m;
  if (E.qa.pregunta) E.qa.pregunta.cerrada = true;
  Object.assign(E.qa, { racha: m.racha, hoy: m.hoy, puntos: m.puntos, puntos_hoy: m.puntos_hoy, sin_cobrar: m.sin_cobrar, mundo: m.mundo, oro: m.oro });
});
al('qa_premios', (m) => { E.qaPremios = m; });
al('qa_premios_fin', () => { E.qaPremios = null; });

al('tf_aviso', (m) => {
  E.tf = E.tf || {};
  if (m.a === 1 || m.a === 3) { E.tf.inscripcion = true; E.tf.hasta = performance.now() + m.min * 60000; if (m.a === 1) E.tf.aviso = true; }
  if (m.a === 2) E.tf.aviso = false;
  if (m.a === 4 || m.a === 5) { E.tf.inscripcion = false; E.tf.aviso = false; }
  if (m.a === 5) { E.tf.pregunta = null; E.tf.gente = null; }
});
al('tf_gente', (m) => { E.tf = E.tf || {}; E.tf.gente = m; });
al('tf_pregunta', (m) => {
  E.tf = E.tf || {};
  E.tf.gente = null;
  E.tf.pregunta = { ...m, t0: performance.now() };
  E.tf.sel = null; E.tf.respondida = false;
  tictac();
});
al('tf_elegida', (m) => { if (E.tf) { E.tf.sel = m.sel; E.tf.respondida = true; } });
al('tf_resultado', (m) => { if (E.tf) E.tf.ultimo = m; });
al('tf_fin', (m) => { E.tf = E.tf || {}; E.tf.fin = m; E.tf.pregunta = null; });
al('tf_cerrar', () => { if (E.tf) { E.tf.fin = null; E.tf.pregunta = null; E.tf.gente = null; } });

export function abrirAcademia() { E.academia = !E.academia; avisar(); }

// ------------------------------------------------------------------ 61398 + 61406
function MenuWnd() {
  if (!E.academia) return null;
  const tfAbierto = !!(E.tf && E.tf.inscripcion);
  const cerrar = () => { E.academia = false; avisar(); };
  return html`<${Wnd} id=${61398} clave="academia" x=${100} y=${16} arrastrable=${true} cerrar=${cerrar} b=${{
    61417: { oculto: true }, 61400: { apagado: true },
    61402: { apagado: !tfAbierto, clic: () => { TF(0); cerrar(); }, tip: tfAbierto ? null : T(3526) || 'Every evening at 19:00 and every Saturday and Sunday at 10:00' },
    61404: { clic: () => { if (E.qa) return aviso('Please close the multiple-choice game interface or the prize-receiving interface first', 'malo'); E.qaEntrar = true; cerrar(); } },
  }} />`;
}
function EntrarWnd() {
  if (!E.qaEntrar) return null;
  const cerrar = () => { E.qaEntrar = false; avisar(); };
  return html`<${Wnd} id=${61406} clave="qa_entrar" x=${innerWidth / 2 - 148} y=${innerHeight / 2 - 80} arrastrable=${true} cerrar=${cerrar} b=${{
    61409: { clic: () => { QA('unirse'); cerrar(); } },
  }} />`;
}

// ------------------------------------------------------------------ 61230
const CASILLA0 = 61244;
function QaWnd() {
  const q = E.qa;
  if (!q) return null;
  const p = q.pregunta;
  const ahora = performance.now();
  let lit = q.casilla ?? -1;
  if (q.giro) {                                   // la ruleta: 4 s desacelerando
    const f = Math.min(1, (ahora - q.giro.t0) / 4000);
    const paso = Math.round(q.giro.pasos * (1 - (1 - f) * (1 - f)));
    lit = (q.giro.desde + paso) % 16;
    if (f < 1) setTimeout(avisar, 60);
  }
  const vivo = p && !p.cerrada && !(q.resultado);
  const b = {
    61324: { texto: T(3561) || 'Normal mode' },
    61231: p && vivo ? { mostrar: true, texto: `Countdown ${resta(p)} seconds` } : { oculto: true },
    61235: { texto: p ? p.texto : 'Loading...' },
    61327: { texto: num(q.mundo) }, 61326: { texto: String(q.racha || 0) },
    61268: { texto: num(q.hoy) }, 61269: { texto: num(q.ag) }, 61270: { texto: num(q.oro) },
    61271: { texto: num(q.puntos) }, 61272: { texto: num(q.puntos_hoy) }, 61273: { texto: num(q.sin_cobrar) },
    61274: { check: true }, 61275: { apagado: true }, 61276: { oculto: true },
    61320: { clic: () => { q.ayuda = !q.ayuda; avisar(); } },
    61321: { clic: () => abrirMall() },
    61322: { clic: () => QA('premios') },
    61323: { clic: () => { q.salir = true; avisar(); } },
    61328: { clic: () => aviso('Practice mode service is not provided', 'malo') },
    61340: q.resultado ? { mostrar: true, icono: q.resultado.bien ? 60082 : 60083 } : { oculto: true },
  };
  for (let i = 0; i < 4; i++) {
    const k = i + 1;
    const quitada = p && p.quitar.includes(k);
    const marcada = p && (p.elegida === k || p.todas || (q.resultado && q.resultado.correcta === k));
    b[61236 + i] = p && !quitada ? {
      mostrar: true, texto: p.op[i], check: !!marcada,
      icono: p.elegida === k ? 60074 : undefined, apagado: !vivo,
      clic: vivo ? () => { p.elegida = k; QA('responder', { qid: p.qid, b: k }); avisar(); } : null,
    } : { oculto: true };
    b[61333 + i] = p && p.pct ? { mostrar: true, texto: `${p.pct[i]}%` } : { oculto: true };
  }
  [61240, 61241, 61242].forEach((id, i) => { b[id] = { apagado: !vivo, clic: vivo ? () => QA('funcion', { f: i + 1 }) : null }; });
  for (let i = 0; i < 16; i++) b[CASILLA0 + i] = { check: i === lit };
  const jug = q.jugadores || [];
  for (let i = 0; i < 14; i++) b[61286 + i] = { mostrar: true, texto: jug[i] || '' };
  const rk = q.ranking || [];
  for (let i = 0; i < 10; i++) {
    b[61300 + i] = { mostrar: true, texto: rk[i] ? rk[i][0] : '' };
    b[61310 + i] = { mostrar: true, texto: rk[i] ? num(rk[i][1]) : '' };
  }
  const v = E.ventanas.qa || {};
  const z = (v.z ?? 10) + 3;
  return html`<${Wnd} id=${61230} clave="qa" x=${Math.max(10, innerWidth / 2 - 282)} y=${80} arrastrable=${true} cerrar=${() => { q.salir = true; avisar(); }} b=${b} />
    ${q.salir ? html`<${Wnd} id=${61282} clave="qa_salir" x=${(v.x ?? 300) + 150} y=${(v.y ?? 80) + 150} z=${z} b=${{
      61284: { clic: () => { QA('salir'); E.qa = null; avisar(); } }, 61285: { clic: () => { q.salir = false; avisar(); } } }} />` : ''}
    ${q.ayuda ? html`<${Wnd} id=${61429} clave="qa_ayuda" x=${(v.x ?? 300) + 60} y=${(v.y ?? 80) + 10} z=${z} arrastrable=${true}
      cerrar=${() => { q.ayuda = false; avisar(); }} b=${{ 61430: { estilo: 'overflow-y:auto' } }} />` : ''}`;
}

function PremiosWnd() {
  const m = E.qaPremios;
  if (!m) return null;
  const b = {
    61227: { texto: num(m.previo) }, 61228: { texto: num(m.aciertos) }, 61229: { texto: num(m.puntos) },
    61342: { texto: m.sumado ? num(m.bono) : '0' }, 61343: { texto: num(m.total) }, 61344: { texto: num(m.racha_max) },
    61345: { texto: num(m.exp) }, 61346: { texto: num(m.exp_hab) },
    61331: m.sumado ? { mostrar: true, texto: '+20%' } : { oculto: true }, 61332: m.sumado ? { mostrar: true, texto: '+20%' } : { oculto: true },
    61347: m.sumado ? { mostrar: true, texto: '+20%' } : { oculto: true },
    61224: { apagado: m.sumado, clic: () => QA('sumar') },
    61232: { clic: () => QA('cobrar', { cual: 1 }) }, 61233: { clic: () => QA('cobrar', { cual: 2 }) },
    61350: { mostrar: true, clic: () => { E.qaPremios = null; avisar(); } },
  };
  return html`<${Wnd} id=${61341} clave="qa_premios" x=${innerWidth / 2 - 230} y=${innerHeight / 2 - 100} z=${60} arrastrable=${true}
    cerrar=${() => { E.qaPremios = null; avisar(); }} b=${b} />`;
}

// ------------------------------------------------------------------ Verdadero / Falso
function TfWnds() {
  const t = E.tf;
  if (!t) return null;
  const out = [];
  if (t.aviso) {
    out.push(html`<${Wnd} id=${61352} clave="tf_aviso" x=${innerWidth / 2 - 240} y=${120} z=${55} arrastrable=${true}
      cerrar=${() => { t.aviso = false; avisar(); }} b=${{ 61354: { clic: () => TF(0) } }} />`);
  }
  if (t.gente) {
    out.push(html`<${Wnd} id=${61419} clave="tf_gente" x=${innerWidth - 270} y=${200} z=${50} arrastrable=${true}
      cerrar=${() => { t.gente = null; avisar(); }} b=${{ 61422: { texto: String(t.gente.gente) }, 61424: { texto: `${t.gente.pct}%` },
      61426: { texto: '-' }, 61428: { texto: '-' } }} />`);
  }
  if (t.pregunta) {
    const p = t.pregunta;
    const vivo = resta(p) > 0;
    const pedir = (a) => { t.conf = a; avisar(); };
    out.push(html`<${Wnd} id=${61355} clave="tf" x=${innerWidth / 2 - 220} y=${90} z=${50} arrastrable=${true} b=${{
      61356: { texto: `${p.n}.${p.texto}` },
      61365: { texto: `Countdown ${resta(p)} seconds` },
      61357: t.respondida ? { oculto: true } : { apagado: !vivo, clic: () => TF(1) },
      61358: t.respondida ? { oculto: true } : { apagado: !vivo, clic: () => TF(2) },
      61359: t.respondida ? { oculto: true } : { mostrar: true, apagado: !vivo, clic: () => pedir(4) },
      61360: t.respondida ? { mostrar: true, apagado: !vivo, clic: () => pedir(3) } : { oculto: true },
      61416: t.sel != null ? { mostrar: true } : { oculto: true },
      61431: t.sel != null ? { mostrar: true, icono: t.sel === 0 ? 60111 : 60110 } : { oculto: true },
    }} />`);
    if (t.conf) {
      out.push(html`<${Wnd} id=${61361} clave="tf_conf" x=${innerWidth / 2 - 90} y=${150} z=${56} b=${{
        61362: { texto: t.conf === 4 ? 'Use the [Must Win Answer] function to be directly sent to the correct answer (5 Angel Gold).'
          : 'Use the [Change Choice] function to change the answer to the opposite of the current choice (5 Angel Gold).' },
        61363: { clic: () => { TF(t.conf); t.conf = null; avisar(); } }, 61364: { clic: () => { t.conf = null; avisar(); } },
      }} />`);
    }
  }
  if (t.fin) {
    const f = t.fin;
    out.push(html`<${Wnd} id=${61370} clave="tf_fin" x=${innerWidth / 2 - 230} y=${80} z=${52} arrastrable=${true}
      cerrar=${() => { t.fin = null; avisar(); }} b=${{
      61381: { texto: String(f.aciertos) }, 61382: { texto: String(f.racha_max) }, 61383: { texto: `${f.racha_pct}%` },
      61384: { texto: `${f.gente_pct}%` }, 61385: { texto: `${f.funcion_pct}%` }, 61386: { icono: 60104 - f.nota },
      61387: { texto: num(f.exp) }, 61389: { texto: num(f.exp_hab) }, 61388: { texto: '' }, 61390: { texto: '' },
      61410: { valor: f.bloques[0], max: 100 }, 61411: { valor: f.bloques[1], max: 100 }, 61412: { valor: f.bloques[2], max: 100 },
      61434: { texto: `${f.bloques[0]}%` }, 61435: { texto: `${f.bloques[1]}%` }, 61436: { texto: `${f.bloques[2]}%` },
      61394: { apagado: f.cobrado, clic: () => TF(6) }, 61395: { apagado: f.funcion_pct > 0, clic: () => TF(5) },
    }} />`);
  }
  return html`${out}`;
}

// ------------------------------------------------------------------ la interfaz moderna
// El menu (dos tarjetas: opcion multiple a cualquier hora y el Verdadero / Falso con horario), la ventana de preguntas
// (la ruleta de 16 casillas con lo que hace cada una, la pregunta con su reloj, las cuatro respuestas, las tres ayudas
// con su precio, los puntos, los jugadores y el ranking), los premios y el T/F (aviso, pregunta, gente y liquidacion).
const RULETA = { 0: ['×2', 'Double points'], 2: ['+10', '+10 points'], 3: ['+1', '+1 point'], 5: ['×3', 'Triple, or lose them'],
  8: ['Share', 'Everyone who answers shares the World points'], 10: ['W÷2', 'World points halved'], 11: ['W×2', 'World points doubled'],
  13: ['Share ✓', 'Those who answer right share the World points'] };
const AYUDAS = [['Must win', 5, 'Marks the right answer'], ['One of two', 3, 'Removes two wrong answers'], ['Audience', 1, 'Shows what other players answered']];
const LETRA = ['A', 'B', 'C', 'D'];
// "/i#" + 6 cifras de icono + ancho y alto (2 + 2) + ceros: un icono de objeto dentro del texto (las preguntas de "cual de
// estos objetos..."; el 原型介面 de item.xml)
function ConIconos({ t, nombres = {} }) {
  const partes = String(t || '').split(/(\/i#\d{16})/);
  return html`${partes.map((p) => {
    const m = /^\/i#(\d{6})(\d\d)(\d\d)/.exec(p);
    const n = m && nombres[+m[1]];
    return m ? html`<img class="ac-icono" src=${iconoItem(+m[1])} title=${n || ''} style=${`width:${+m[2] || 30}px;height:${+m[3] || 30}px`}
      onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />${n ? html`<span class="ac-icono-n">${n}</span>` : ''}` : p;
  })}`;
}
function Reloj({ p, total = 10 }) {
  const r = resta(p);
  return html`<div class="ac-reloj"><div class="rf-tasa-barra"><i style=${`width:${(100 * r) / total}%;background:${r > 5 ? '#4ade80' : r > 2 ? '#facc15' : '#f87171'}`}></i></div><b>${r}s</b></div>`;
}
function MenuM() {
  if (!E.academia) return null;
  const tfAbierto = !!(E.tf && E.tf.inscripcion);
  const cerrar = () => { E.academia = false; avisar(); };
  return html`<${Ventana} id="academia_m" clase="academy" titulo="Cherubian Academy" ancho=${420} x0=${100} y0=${110} cerrar=${cerrar}>
    <div class="ac-menu">
      <div class="ac-tarjeta"><div class="ac-ico">❓</div><div><b>Multiple choice</b><p class="tenue chico-txt">Any time. Four answers, ten seconds,
        a roulette that changes the points. Each answer costs a little silver.</p></div>
        <button class="principal" onClick=${() => { if (E.qa) return aviso('Close the multiple-choice game first.', 'malo'); QA('unirse'); cerrar(); }}>Join</button></div>
      <div class="ac-tarjeta"><div class="ac-ico">⚖️</div><div><b>True or False</b><p class="tenue chico-txt">${T(3526) || 'Every evening at 19:00 and every Saturday and Sunday at 10:00'}.
        Level 20–150, 10,000 silver, 30 questions.</p></div>
        <button class="principal" disabled=${!tfAbierto} onClick=${() => { TF(0); cerrar(); }}>${tfAbierto ? 'Sign up' : 'Closed'}</button></div>
    </div>
  </${Ventana}>`;
}
function QaM() {
  const q = E.qa;
  if (!q) return null;
  const p = q.pregunta;
  let lit = q.casilla ?? -1;
  if (q.giro) {
    const f = Math.min(1, (performance.now() - q.giro.t0) / 4000);
    lit = (q.giro.desde + Math.round(q.giro.pasos * (1 - (1 - f) * (1 - f)))) % 16;
    if (f < 1) setTimeout(avisar, 60);
  }
  const vivo = p && !p.cerrada && !q.resultado;
  const stat = (n, v) => html`<div class="ac-stat"><span class="tenue">${n}</span><b>${v}</b></div>`;
  return html`<${Ventana} id="qa_m" clase="quiz" titulo="Cherubian Academy · Multiple choice" ancho=${720} x0=${Math.max(10, innerWidth / 2 - 360)} y0=${80}
      cerrar=${() => { q.salir = true; avisar(); }}>
    <div class="ac">
      <div class="ac-ruleta">${Array.from({ length: 16 }, (_, i) => { const r = RULETA[i];
        return html`<div class=${'ac-casilla' + (i === lit ? ' lit' : '') + (r ? ' efecto' : '')} title=${r ? r[1] : 'Nothing special'}>${r ? r[0] : '·'}</div>`; })}</div>
      <div class="ac-cuerpo">
        <div class="ac-preg">
          ${p && vivo ? html`<${Reloj} p=${p} />` : ''}
          <div class="ac-texto">${p ? html`<${ConIconos} t=${p.texto} nombres=${p.iconos} />` : 'Waiting for the next question…'}</div>
          <div class="ac-resps">${[0, 1, 2, 3].map((i) => { const k = i + 1;
            if (!p || p.quitar.includes(k)) return html`<div class="ac-resp vacia"></div>`;
            const bien = q.resultado && q.resultado.correcta === k, mia = p.elegida === k;
            return html`<button class=${'ac-resp' + (mia ? ' mia' : '') + (bien ? ' bien' : '') + (q.resultado && mia && !bien ? ' mal' : '') + (p.todas && !q.resultado ? ' pista' : '')}
                disabled=${!vivo} onClick=${() => { p.elegida = k; QA('responder', { qid: p.qid, b: k }); avisar(); }}>
              <b>${LETRA[i]}</b><span><${ConIconos} t=${p.op[i]} nombres=${p.iconos} /></span>${p.pct ? html`<em>${p.pct[i]}%</em>` : ''}</button>`; })}</div>
          ${q.resultado ? html`<div class=${'ac-veredicto ' + (q.resultado.bien ? 'bien' : 'mal')}>${q.resultado.bien ? 'Correct!' : 'Wrong answer'}</div>` : ''}
          <div class="ac-ayudas">${AYUDAS.map(([n, ag, d], i) => html`<button class="secundario chico" title=${d} disabled=${!vivo}
            onClick=${() => QA('funcion', { f: i + 1 })}>${n} <span class="ox-ag"><i></i>${ag}</span></button>`)}</div>
        </div>
        <div class="ac-lado">
          <div class="ac-stats">${stat('Streak', q.racha || 0)}${stat('Today', num(q.hoy))}${stat('Points', num(q.puntos))}${stat('Today pts', num(q.puntos_hoy))}
            ${stat('Unclaimed', num(q.sin_cobrar))}${stat('World pts', num(q.mundo))}</div>
          <h5>Ranking</h5><div class="ac-rank">${(q.ranking || []).slice(0, 10).map((r, i) => html`<div><span>${i + 1}. ${r[0]}</span><b>${num(r[1])}</b></div>`)}</div>
          <h5>Players (${(q.jugadores || []).filter(Boolean).length})</h5><div class="ac-jug">${(q.jugadores || []).filter(Boolean).join(' · ')}</div>
        </div>
      </div>
      ${q.salir ? html`<div class="dc-conf"><span>Leave the multiple-choice game?</span>
          <button class="secundario chico" onClick=${() => { q.salir = false; avisar(); }}>No</button>
          <button class="principal chico" onClick=${() => { QA('salir'); E.qa = null; avisar(); }}>Leave</button></div>`
        : html`<div class="sm-pie"><span class="tm-oro chico"><i></i>${num(q.oro)}</span><span class="ox-ag"><i></i>${num(q.ag)}</span><span class="espacio"></span>
          <button class="secundario chico" onClick=${() => abrirMall()}>Mall</button>
          <button class="principal chico" onClick=${() => QA('premios')}>Prizes</button></div>`}
    </div>
  </${Ventana}>`;
}
function PremiosM() {
  const m = E.qaPremios;
  if (!m) return null;
  const cerrar = () => { E.qaPremios = null; avisar(); };
  const fila = (n, v, extra) => html`<div class="ac-fila"><span>${n}</span><b>${v}</b>${extra ? html`<em class="verde">${extra}</em>` : ''}</div>`;
  return html`<${Ventana} id="qa_premios_m" clase="quizprize" titulo="Academy prizes" ancho=${360} x0=${innerWidth / 2 - 180} y0=${140} cerrar=${cerrar}>
    <div class="dc">
      ${fila('Previous points', num(m.previo))}${fila('Right answers', num(m.aciertos))}${fila('Points', num(m.puntos), m.sumado ? '+20%' : '')}
      ${fila('Bonus', m.sumado ? num(m.bono) : '0')}${fila('Total', num(m.total))}${fila('Best streak', num(m.racha_max))}
      <div class="ac-cobrar"><div><span class="tenue">EXP</span><b>${num(m.exp)}</b><button class="principal chico" onClick=${() => QA('cobrar', { cual: 1 })}>Claim EXP</button></div>
        <div><span class="tenue">Skill EXP</span><b>${num(m.exp_hab)}</b><button class="principal chico" onClick=${() => QA('cobrar', { cual: 2 })}>Claim skill EXP</button></div></div>
      <div class="sm-pie"><span class="espacio"></span><button class="secundario chico" disabled=${m.sumado} onClick=${() => QA('sumar')}>
        Add points +20% <span class="ox-ag"><i></i>100</span></button></div>
    </div>
  </${Ventana}>`;
}
function TfM() {
  const t = E.tf;
  if (!t) return null;
  const out = [];
  if (t.aviso) out.push(html`<div class="ac-banner"><span>⚖️ <b>True or False</b> is open for sign-ups!</span>
    <button class="principal chico" onClick=${() => TF(0)}>Sign up</button><button class="secundario chico" onClick=${() => { t.aviso = false; avisar(); }}>Later</button></div>`);
  if (t.pregunta) {
    const p = t.pregunta, vivo = resta(p) > 0;
    out.push(html`<${Ventana} id="tf_m" clase="truefalse" titulo=${`True or False · question ${p.n}`} ancho=${460} x0=${innerWidth / 2 - 230} y0=${90}>
      <div class="ac-preg">
        ${vivo ? html`<${Reloj} p=${p} />` : ''}
        <div class="ac-texto"><${ConIconos} t=${p.texto} nombres=${p.iconos} /></div>
        <div class="ac-vf"><button class=${'ac-v' + (t.sel === 0 ? ' mia' : '')} disabled=${!vivo || t.respondida} onClick=${() => TF(1)}>✓ True</button>
          <button class=${'ac-f' + (t.sel === 1 ? ' mia' : '')} disabled=${!vivo || t.respondida} onClick=${() => TF(2)}>✗ False</button></div>
        ${t.gente ? html`<div class="tenue chico-txt" style="text-align:center">${t.gente.gente} players · ${t.gente.pct}% bonus for the crowd</div>` : ''}
        ${t.conf ? html`<div class="dc-conf"><span>${t.conf === 4 ? 'Go straight to the right answer for 5 Angel Gold?' : 'Switch to the other answer for 5 Angel Gold?'}</span>
            <button class="secundario chico" onClick=${() => { t.conf = null; avisar(); }}>No</button>
            <button class="principal chico" onClick=${() => { TF(t.conf); t.conf = null; avisar(); }}>Yes</button></div>`
          : html`<div class="ac-ayudas">${!t.respondida ? html`<button class="secundario chico" disabled=${!vivo} onClick=${() => { t.conf = 4; avisar(); }}>Must win <span class="ox-ag"><i></i>5</span></button>`
            : html`<button class="secundario chico" disabled=${!vivo} onClick=${() => { t.conf = 3; avisar(); }}>Change answer <span class="ox-ag"><i></i>5</span></button>`}</div>`}
      </div></${Ventana}>`);
  }
  if (t.fin) {
    const f = t.fin;
    out.push(html`<${Ventana} id="tf_fin_m" clase="tfresult" titulo="True or False · results" ancho=${380} x0=${innerWidth / 2 - 190} y0=${100} cerrar=${() => { t.fin = null; avisar(); }}>
      <div class="dc">
        <div class="ac-nota">${['D', 'C', 'B', 'A', 'S'][f.nota] || '–'}</div>
        <div class="ac-stats">${[['Right', f.aciertos], ['Best streak', f.racha_max], ['Streak bonus', `${f.racha_pct}%`], ['Crowd bonus', `${f.gente_pct}%`],
          ['Extra bonus', `${f.funcion_pct}%`]].map(([n, v]) => html`<div class="ac-stat"><span class="tenue">${n}</span><b>${v}</b></div>`)}</div>
        <div class="ac-cobrar"><div><span class="tenue">EXP</span><b>${num(f.exp)}</b></div><div><span class="tenue">Skill EXP</span><b>${num(f.exp_hab)}</b></div></div>
        <div class="sm-pie"><button class="secundario chico" disabled=${f.funcion_pct > 0} onClick=${() => TF(5)}>Add points +20% <span class="ox-ag"><i></i>50</span></button>
          <span class="espacio"></span><button class="principal" disabled=${f.cobrado} onClick=${() => TF(6)}>${f.cobrado ? 'Claimed' : 'Claim'}</button></div>
      </div></${Ventana}>`);
  }
  return html`${out}`;
}

export function AcademiaWnds() {
  if (esModerno()) return html`<${MenuM} /><${QaM} /><${PremiosM} /><${TfM} />`;
  if (!UI.listo) return null;
  return html`<${MenuWnd} /><${EntrarWnd} /><${QaWnd} /><${PremiosWnd} /><${TfWnds} />`;
}
