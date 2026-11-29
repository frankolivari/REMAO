// Corre los efectos de magic.so con la maquina de game/web/js/script_fx.js (la del juego) en node,
// contra un servidor del juego, sin navegador. Adaptado de sim_library_f3.mjs de AO.
// Escribe por efecto: si hay script (castNNN / magicNNN), cuantos objetos crea, cuantos a la vez,
// los graficos que no cargaron y las nativas u ops de la maquina que faltan.
//   node game/tests/sim_fx.mjs <base http> <efectos.json> <salida.json>
import fs from 'fs';
import path from 'path';
import os from 'os';

const [base, efF, outF] = process.argv.slice(2);
const RAIZ = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
const EFS = JSON.parse(fs.readFileSync(efF, 'utf8'));
const ctx = { E: { ents: new Map(), ajustes: { sonido: false }, yo: 1 }, faltan: new Set() };
ctx.debug = (...x) => { if (String(x[0]).includes('sin hacer')) ctx.faltan.add(`${String(x[0]).includes('op') ? 'op' : 'N'}${x[x.length - 1]}`); };
globalThis.__simfx = ctx;
let s = fs.readFileSync(path.join(RAIZ, 'game/web/js/script_fx.js'), 'utf8')
  .replace("import { E, MUNDO, mundoListo } from './state.js';",
    'const E = globalThis.__simfx.E; const MUNDO = { propio: false }; const mundoListo = Promise.resolve();')
  .replace(/import \{ CASILLA[^}]*\} from '\.\/graphics\.js';/,
    'const CASILLA = 32; const volumenEfectos = () => 0; const dibujarCapas = () => null;');
s = s.split('console.debug(').join('globalThis.__simfx.debug(')
  .replace('OBJ.set(o.h, o);', 'OBJ.set(o.h, o); o._seq0 = o.seq; globalThis.__creados && globalThis.__creados.push(o);')
  .split('performance.now()').join('globalThis.__ahora()');
if (/from\s+'\.\//.test(s)) { console.error('script_fx.js cambio sus imports'); process.exit(2); }
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'simfx-'));
fs.writeFileSync(path.join(tmp, 'fx.mjs'), s);
const fetch0 = globalThis.fetch;
let pend = 0;
globalThis.fetch = (u, o) => { pend++; return fetch0(String(u).startsWith('/') ? base + u : u, o).finally(() => { pend--; }); };
const malas = new Set(), pedidas = new Set();
globalThis.Image = class {
  set src(v) {
    pend++; pedidas.add(v.split('?')[0]);
    fetch0(base + v).then((r) => { if (!r.ok) malas.add(v.split('?')[0]); return r.arrayBuffer(); })
      .then(() => this.onload && this.onload(), () => { malas.add(v); this.onerror && this.onerror(); }).finally(() => { pend--; });
  }
};
globalThis.Audio = class { cloneNode() { return this; } play() { return Promise.resolve(); } };
let t = 0;
globalThis.__ahora = () => t;
const { FX } = await import(path.join(tmp, 'fx.mjs'));
await FX.iniciar();
const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
const out = { listo: FX.listo, efectos: {} };
// 'effect.so': las funciones effectNNN (subir de nivel, los objetos) que existan
if (EFS.includes('effect.so')) {
  EFS.splice(EFS.indexOf('effect.so'), 1);
  for (let i = 0; i < 400; i++) { const n = 'effect' + String(i).padStart(3, '0'); if (FX.tiene(n, 'effect')) EFS.push(n); }
}
for (const ef of EFS) {
  FX.reiniciar(); malas.clear(); pedidas.clear(); ctx.faltan.clear();
  ctx.E.ents.clear();
  ctx.E.ents.set(1, { id: 1, x: 4, y: 5, dir: 1, tipo: 'jugador', accion: 'cast', accionHasta: 1e12, caja: { y0: -80, y1: 0 } });
  ctx.E.ents.set(2, { id: 2, x: 9, y: 5, dir: 5, tipo: 'monstruo', caja: { y0: -80, y1: 0 } });
  globalThis.__creados = [];
  const esEffect = typeof ef === 'string';
  const n = String(ef).padStart(3, '0');
  const script = esEffect ? FX.tiene(ef, 'effect') : FX.tiene('cast' + n) || FX.tiene('magic' + n);
  let err = '';
  let hay = false;
  try { hay = esEffect ? FX.efecto(ef, 1, 2) : FX.lanzar(ef, 1, 2, 9, 5, 600); } catch (e) { err = String(e && e.stack || e).slice(0, 300); }
  let max = 0;
  for (let i = 0; i < 360 && !err; i++) {        // 6 s de juego
    t += 1000 / 60;
    try { FX.avanzar(t); } catch (e) { err = String(e && e.stack || e).slice(0, 300); break; }
    max = Math.max(max, FX.cuantos().objetos);
    if (i % 6 === 0) await espera(1);
    while (pend > 0 && i % 30 === 0) await espera(5);
  }
  while (pend > 0) await espera(5);
  out.efectos[ef] = { script, hay, creados: globalThis.__creados.length, max, pedidas: pedidas.size,
    malas: [...malas].slice(0, 8), n_malas: malas.size, faltan: [...ctx.faltan], err };
}
fs.writeFileSync(outF, JSON.stringify(out));
console.log(`sim_fx: ${EFS.length} efectos`);
process.exit(0);
