// Cherubian Academy (q_and_a.l): el menu 61398 (Alt+J, la bombilla 61396), la opcion multiple (61406 -> 61230, salir
// 61282, premios 61341, ayuda 61429) y el Verdadero / Falso (aviso 61352, 61355, funciones 61361, gente 61419,
// liquidacion 61370). Ver game/server/preguntas.py y docs/re/notas_preguntas.md.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI } from './wnd.js';
import { abrirMall } from './mall.js';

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

export function AcademiaWnds() {
  if (!UI.listo) return null;
  return html`<${MenuWnd} /><${EntrarWnd} /><${QaWnd} /><${PremiosWnd} /><${TfWnds} />`;
}
