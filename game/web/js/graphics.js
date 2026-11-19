// Graficos del cliente de MAO, decodificados por el servidor (server/assets.py del
// juego de AO en modo 'mao'): sprites con sus animaciones, suelo por pinceles,
// objetos y radar. Tomado de AngelsOnlinePreservation/game/web/js/graphics.js;
// lo propio de MAO: el muneco de 14 capas ordenado por accion (doll.json) y las
// acciones de los personajes (wait, hwait montado, run1, hrun1 montado, att1_l1..4, sht1, ...).
import { E } from './state.js';
export const CASILLA = 32;
export const VER = 3;  // MAO: subir cuando cambie como se decodifica algo (2: el cliente en _MAO_Original_Client; 3: el portal arriba del suelo)

// ------------------------------------------------------------------ carga (r37)
// Todo lo que se baja (sprites, objetos, efectos, pinceles) pasa por aca: se
// cuenta para la pantalla de carga y, si falla por algo que no sea un 404 (el
// servidor ocupado decodificando, la conexion), se reintenta hasta 3 veces en
// vez de quedar invisible hasta recargar la pagina.
export const CARGA = { pend: 0, hechos: 0, fallos: 0, ultimo: 0 };
const INTENTOS = new Map();
// r41f: el 4.o fallo cuenta para la pantalla de carga (CARGA.fallos) pero no se
// rinde ahi: sigue probando (cada 30 s como mucho, hasta 12 intentos ~ 5 min) en vez
// de dejar el objeto o el sprite invisible hasta recargar. Un 404 es definitivo.
function bajar(tabla, clave, entrada, jsonUrl, pngUrl, listo) {
  CARGA.pend++;
  const img = new Image();
  let st = 0;
  Promise.all([
    fetch(jsonUrl).then((r) => (r.ok ? r.json() : Promise.reject((st = r.status)))),
    new Promise((ok, mal) => { img.onload = ok; img.onerror = mal; img.src = pngUrl; }),
  ]).then(([meta]) => { listo(entrada, img, meta); CARGA.hechos++; INTENTOS.delete(clave); })
    .catch(() => {
      const n = (INTENTOS.get(clave) || 0) + 1;
      INTENTOS.set(clave, n);
      entrada.error = true;
      if (n === 4 || st === 404) CARGA.fallos++;
      if (st !== 404 && n < 12) setTimeout(() => { if (tabla.get(clave) === entrada) tabla.delete(clave); }, Math.min(30000, 800 * 2 ** n));
    })
    .finally(() => { CARGA.pend--; CARGA.ultimo = performance.now(); });
}
// espera a que no quede nada bajando (al menos `quieto` ms seguidos) o `maxMs`
export function esperarCarga({ quieto = 400, maxMs = 20000 } = {}) {
  const t0 = performance.now();
  return new Promise((ok) => {
    const ver = () => {
      const t = performance.now();
      if (t - t0 > maxMs || (CARGA.pend === 0 && t - Math.max(CARGA.ultimo, t0) >= quieto)) return ok();
      setTimeout(ver, 100);
    };
    setTimeout(ver, 150);
  });
}

// ------------------------------------------------------------------ sprites
// Una capa es un numero (sprite con el tinte de su .obd) o {id, t}.
const SPR = new Map();
export const capaId = (c) => (typeof c === 'object' ? c.id : c);
const capaT = (c) => (typeof c === 'object' && c.t ? c.t : '');

// r39p: 發光外觀 (capa con b): el brillo del arma viene sobre negro. Se pasa a
// alfa = el canal mas alto (el negro queda transparente) y se dibuja sumando
// ('lighter'), encima del arma: asi tambien sale bien en un lienzo vacio
// (retratos), donde sumar el negro opaco dejaba un ovalo negro.
function aLuz(img) {
  const c = document.createElement('canvas');
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height), px = d.data;
  for (let i = 0; i < px.length; i += 4) {
    const a = px[i + 3] / 255;
    const r = px[i] * a, v = px[i + 1] * a, b = px[i + 2] * a, m = Math.max(r, v, b);
    if (m < 1) { px[i + 3] = 0; continue; }
    px[i] = (r * 255) / m; px[i + 1] = (v * 255) / m; px[i + 2] = (b * 255) / m; px[i + 3] = m;
  }
  g.putImageData(d, 0, 0);
  c.naturalWidth = c.width; c.naturalHeight = c.height;
  return c;
}
const esLuz = (c) => typeof c === 'object' && !!c.b;
export function sprite(capa, accion) {
  const id = capaId(capa), t = capaT(capa), luz = esLuz(capa);
  const k = id + '/' + accion + '/' + t + (luz ? '/b' : '');
  let s = SPR.get(k);
  if (s) return s.listo ? s : null;
  s = { listo: false }; SPR.set(k, s);
  const q = `?v=${VER}` + (t ? `&t=${encodeURIComponent(t)}` : '');
  bajar(SPR, k, s, `/api/sprite/${id}/${accion}.json${q}`, `/api/sprite/${id}/${accion}.png${q}`, (s, img, meta) => {
    const porDir = {}, porClave = {};
    for (const c of meta.cuadros) {
      (porDir[c.dir] ||= []).push(c);
      (porClave[c.dir] ||= {})[c.clave] = c;
    }
    for (const d in porDir) porDir[d].sort((a, b) => a.cuadro - b.cuadro);
    const sec = meta.secuencia || [];
    const total = sec.reduce((a, [, ms]) => a + ms, 0);
    let lienzo = img;
    // r41ax: tambien las piezas que SON luz en su .obd (SP_ATTRIB_WHITELIGHT / DARKLIGHT: armas de
    // pura energia, auras): el negro no se dibuja (sprite_blend_r41ax.py manda meta.mezcla)
    const mz = meta.mezcla;
    if (luz || mz) { try { lienzo = aLuz(img); } catch { /* sin getImageData: queda el png */ } }
    Object.assign(s, { listo: true, img: lienzo, meta, porDir, porClave, sec, total, luz: luz || mz === 'luz', oscura: !luz && mz === 'oscura' });
  });
  return null;
}

// Sin .spr (montones de tierra, cofres, cristales: el .obd solo trae un .shp
// estatico) el sprite da 404; la escena los dibuja como objeto del mapa.
export const spriteFallo = (capa) => { const s = SPR.get(capaId(capa) + '/wait/' + capaT(capa) + (esLuz(capa) ? '/b' : '')); return !!(s && s.error); };

// r40l: Angel.exe 0x4b3aa0 (y 0x4b3860 para la montura): al caminar, cada cuadro
// de 'Run' dura TABLA_CORRER[speed x 4 / 100] ticks (tabla de 0x913528, sin el #N
// del .obd) para todos los cuadros. A 100..124 da 7, el #7 de los .obd de
// personaje; con montura o buffs las piernas van mas rapido. El tick es el mismo
// que server/assets.py usa para los #N (1/60 s).
const TABLA_CORRER = [10, 10, 9, 8, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1];
export const TICK_MS = 1000 / 60;
export function msCuadroCorrer(vp) {
  const i = Math.max(0, Math.min(TABLA_CORRER.length - 1, Math.floor((+vp || 0) * 4 / 100)));
  return TABLA_CORRER[i] * TICK_MS;
}

function cuadroDe(s, dir, ms, unaVez, durFija) {
  let d = dir, espejo = false;
  if (d <= 2) { d = 6 - d; espejo = true; }
  if (!s.porDir[d]) { const ks = Object.keys(s.porDir); if (!ks.length) return null; d = ks[0]; }
  if (durFija && s.sec && s.sec.length && s.porClave[d] && (!s.meta || !s.meta.accion || s.meta.accion === 'run')) {   // r40l: 'Run' a ritmo de speed
    const c = s.porClave[d][s.sec[Math.floor(ms / durFija) % s.sec.length][0]];
    if (c) return { c, espejo };
  }
  if (s.total) {
    let t = unaVez ? Math.min(ms, s.total - 1) : ms % s.total;
    for (const [clave, dur] of s.sec) {
      if (t < dur) { const c = s.porClave[d][clave]; if (c) return { c, espejo }; break; }
      t -= dur;
    }
  }
  const lista = s.porDir[d];
  const i = Math.floor(ms / 120);
  return { c: lista[unaVez ? Math.min(i, lista.length - 1) : i % lista.length], espejo };
}

// Acciones que tiene cada sprite (wait, run, att, cast, sit, sht, dead...). Las
// capas que no tienen la accion no se dibujan: es lo que hace el cliente original
// con el arma al castear, sentarse o morir (el .spr del arma no trae esas).
const ACC = new Map();
export function acciones(id) {
  let a = ACC.get(id);
  if (a === undefined) {
    ACC.set(id, null);
    fetch(`/api/sprite_acciones/${id}.json?v=${VER}`).then((r) => (r.ok ? r.json() : [])).then((l) => ACC.set(id, new Set(l))).catch(() => {});
    return null;
  }
  return a;
}

// Medidas de cada cuadro de una hoja, leyendo los pixeles del png una vez:
//  borde  alto sobre el ancla de la primera fila opaca en una franja de 12 px
//         alrededor del ancla (el aro del barril, el lomo del chanchito). Si un
//         cuadro tiene algo que sobresale (un brazo) se usa la mediana de su
//         direccion;
//  boca   centro (x desde el ancla) del tramo opaco que cruza el ancla 4 px
//         debajo del borde: el medio de la boca del barril;
//  cuerpo centro (x desde el ancla) de la mitad de arriba del dibujo: donde
//         estan la cabeza y el torso del jinete.
const MEDIDAS = new Map();
let lienzoMedir = null;
function medirHoja(s) {
  let mm = MEDIDAS.get(s);
  if (mm) return mm;
  mm = new Map();
  try {
    lienzoMedir ||= document.createElement('canvas');
    const cv = lienzoMedir, W = s.img.naturalWidth, H = s.img.naturalHeight;
    cv.width = W; cv.height = H;
    const g = cv.getContext('2d', { willReadFrequently: true });
    g.clearRect(0, 0, W, H); g.drawImage(s.img, 0, 0);
    const px = g.getImageData(0, 0, W, H).data;
    const a = (x, y) => px[(y * W + x) * 4 + 3];
    const porDir = {};
    for (const c of s.meta.cuadros) {
      const x0 = Math.max(c.x, c.x + c.ancla_x - 6), x1 = Math.min(c.x + c.ancho, c.x + c.ancla_x + 6);
      let fila = 0;
      buscar: for (let y = 0; y < c.alto; y++) for (let x = x0; x < x1; x++) if (a(x, y)) { fila = y; break buscar; }
      let sx = 0, n = 0, tope = -1, hx = 0, hn = 0;
      for (let y = 0; y < c.alto >> 1; y++) for (let x = c.x; x < c.x + c.ancho; x++) if (a(x, y)) {
        sx += x - c.x; n++;
        if (tope < 0) tope = y;
        if (y < tope + 16) { hx += x - c.x; hn++; }
      }
      mm.set(c, { borde: c.ancla_y - fila, fila, cuerpo: n ? sx / n - c.ancla_x : 0,
        tope: Math.max(0, tope), cabeza: hn ? hx / hn - c.ancla_x : 0 });
      (porDir[c.dir] ||= []).push(c.ancla_y - fila);
    }
    const med = {};
    for (const d in porDir) { const v = porDir[d].sort((p, q) => p - q); med[d] = v[v.length >> 1]; }
    for (const [c, m] of mm) {
      if (Math.abs(m.borde - med[c.dir]) > 8) { m.borde = med[c.dir]; m.fila = c.ancla_y - m.borde; }
      // la boca: el tramo opaco de la fila (borde + 4) mas cercano al ancla
      const y = Math.min(c.alto - 1, m.fila + 4);
      let mejor = null;
      for (let x = c.x; x < c.x + c.ancho; x++) {
        if (!a(x, y)) continue;
        let x2 = x; while (x2 + 1 < c.x + c.ancho && a(x2 + 1, y)) x2++;
        const centro = (x + x2) / 2 - c.x, dist = Math.abs(centro - c.ancla_x);
        if (x2 - x > 6 && (!mejor || dist < mejor.dist)) mejor = { centro, dist };
        x = x2;
      }
      m.boca = mejor ? mejor.centro - c.ancla_x : 0;
    }
  } catch { /* sin medidas: el jinete queda en el ancla */ }
  MEDIDAS.set(s, mm);
  return mm;
}
// medida de un cuadro tal como se dibuja (espejado: x al reves)
function medida(s, q) {
  const m = s && q && medirHoja(s).get(q.c);
  if (!m) return null;
  return q.espejo ? { ...m, boca: -m.boca, cuerpo: -m.cuerpo, cabeza: -m.cabeza } : m;
}

function dibujarCuadro(g, s, q, x, y) {
  if (s.luz) {
    g.save(); g.globalCompositeOperation = 'lighter';
    const r = dibujarCuadro(g, { img: s.img }, q, x, y);
    g.restore();
    return null;                 // el brillo no cuenta para la caja (nombre, retrato)
  }
  const { c, espejo } = q;
  if (!c) return null;                         // cuadro fuera de rango (accion mas corta que su tiempo)
  const dx = Math.round(espejo ? x - (c.ancho - c.ancla_x) : x - c.ancla_x);
  const dy = Math.round(y - c.ancla_y);
  if (espejo) {
    g.save(); g.translate(dx + c.ancho, dy); g.scale(-1, 1);
    g.drawImage(s.img, c.x, 0, c.ancho, c.alto, 0, 0, c.ancho, c.alto); g.restore();
  } else g.drawImage(s.img, c.x, 0, c.ancho, c.alto, dx, dy, c.ancho, c.alto);
  return { x0: dx, y0: dy, x1: dx + c.ancho, y1: dy + c.alto };
}
// la cabeza del cuerpo dibujado en (x, y): centro de las 16 filas de arriba
// (para centrar el retrato aunque este montado)
function cabezaDe(s, q, x, y) {
  const m = medida(s, q); if (!m) return null;
  return { x: x + m.cabeza, y: y - q.c.ancla_y + m.tope + 12 };
}
const unir = (a, b) => (!b ? a : a ? { x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) } : b);

// chardef.xml de MAO: <站立背面_1 動作="act_wait" 第一層=.. 第十四層=..> por accion y
// direccion (背面 背左 正左 側左 正面). El servidor manda en cada capa 'e' = el
// nombre de su capa (裸體, 頭部, 右手, 左手, 衣褲, ...). Sin la tabla queda el orden
// del servidor.
let ORDEN = null;
export const DOLL = { d: null };
fetch(`/api/doll.json?v=${VER}`).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d && d.orden) { ORDEN = d.orden; DOLL.d = d; } }).catch(() => {});
// direccion del cliente (0..7, 0-2 espejadas de 6-4) -> fila de la tabla:
// 0 背面 (3), 1 背左 (4 y 2), 2 正左 (5 y 1), 3 側左 (6 y 0), 4 正面 (7)
const filaDir = (dir) => (dir <= 2 ? 6 - dir : dir) - 3;
// accion del sprite -> act_* de chardef.xml
export function actDe(accion) {
  if (!accion) return 'act_wait';
  if (accion.startsWith('att1') || accion === 'att') return 'act_att1';
  if (accion.startsWith('att2')) return 'act_att2';
  if (accion.startsWith('att3')) return 'act_att3';
  if (accion.startsWith('sht')) return 'act_sht';
  if (accion.includes('run')) return 'act_run1';
  return { dead: 'act_dead', sit: 'act_sit', hurt: 'act_hurt', rage: 'act_cast', cast: 'act_cast' }[accion] || 'act_wait';
}
function ordenar(capas, accion, dir) {
  const tab = ORDEN && (ORDEN[actDe(accion)] || ORDEN.act_wait);
  const t = tab && tab[filaDir(dir)];
  if (!t || !t.length || capas.some((c) => typeof c !== 'object' || c.e === undefined || !t.includes(c.e))) return capas;
  return capas.slice().sort((a, b) => t.indexOf(a.e) - t.indexOf(b.e));
}
// Acciones parecidas: si una capa no tiene la accion pedida usa la mas cercana de su
// familia; si no tiene ninguna, el cuerpo cae a 'wait' y las demas no se dibujan (el
// arma no se sienta ni muere, como en el original).
const FAMILIA = {
  // (hwait / hrun1 = montado: no reemplazan a estar de pie)
  wait: ['wait', 'wait2'], hwait: ['hwait', 'wait'], wait2: ['wait2', 'wait'],
  run1: ['run1', 'run', 'run2'], hrun1: ['hrun1', 'run1', 'run'], run: ['run', 'run1'],
  sht1: ['sht1', 'sht2', 'att1_l1', 'att'], sht2: ['sht2', 'sht1', 'att1_l2', 'att'],
  att: ['att', 'att1_l1', 'att1_m1'], cast: ['cast', 'rage', 'att'], rage: ['rage', 'cast'],
  dead: ['dead', 'dead2'], sit: ['sit'], hurt: ['hurt'],
};
function familia(accion) {
  if (FAMILIA[accion]) return FAMILIA[accion];
  const m = /^att(\d)_([lmh])(\d)$/.exec(accion || '');
  if (m) {
    const k = m[3];
    return [accion, `att${m[1]}_${m[2]}1`, `att1_${m[2]}${k}`, `att1_l${k}`, `att1_m${k}`, `att2_h${k}`, 'att1_l1', 'att'];
  }
  return [accion];
}
export function accionCapa(capa, accion, esCuerpo) {
  const a = acciones(capaId(capa));
  const fam = familia(accion);
  if (!a) return esCuerpo || accion.includes('wait') || accion.includes('run') ? fam[0] : null;
  for (const x of fam) if (a.has(x)) return x;
  if (esCuerpo || accion.includes('wait') || accion.includes('run')) return a.has('wait') ? 'wait' : [...a][0] || 'wait';
  return null;
}

// Montura o robot (chardef <騎乘 號碼 高度 層級 種類>), como Angel.exe 0x4afb80:
// el 騎乘 se dibuja en (x, y); todas las demas capas en (x, y - 高度), siempre
// (no sube ni baja con los cuadros de la montura). En modo robot (層級
// DOLL_LAYER_ROBOT): 種類 3 no dibuja al jinete, 種類 1 no lo dibuja de espaldas
// (背面 y 背左) y si no, el jinete se recorta: solo se ve lo que queda por encima
// de y - 47 - 高度 (y - H/2 + ((H - 600)/2 + 173) + 80 - 高度). El jinete del robot
// queda en 'Wait' (0x4b3aa0: corre el robot, el jinete espera).
const CORTE_ROBOT = 47;
// r40j: Stature (salon.lua 12940). Angel.exe 0x4ad188: escala vertical del muneco
// (tabla 0x91c5e0: 1.0 / 1.046875 / 0.953125) desde los pies; el servidor la manda
// en capas[0].est (hair_salon_r40j.py). La caja y la cabeza quedan escaladas.
export function dibujarCapas(g, capas, accion, dir, ms, x, y, unaVez, durRun) {   // r40l: durRun (ms por cuadro de 'run')
  const est = capas && capas[0] && typeof capas[0] === 'object' ? capas[0].est : null;
  if (!est || est === 1) return dibujarCapas0(g, capas, accion, dir, ms, x, y, unaVez, durRun);
  g.save(); g.translate(x, y); g.scale(1, est); g.translate(-x, -y);
  const caja = dibujarCapas0(g, capas, accion, dir, ms, x, y, unaVez, durRun);
  g.restore();
  if (caja) {
    const f = (v) => y + (v - y) * est;
    caja.y0 = f(caja.y0); caja.y1 = f(caja.y1);
    if (caja.cabeza) caja.cabeza = { ...caja.cabeza, y: f(caja.cabeza.y) };
  }
  return caja;
}
function dibujarCapas0(g, capas, accion, dir, ms, x, y, unaVez, durRun) {   // r40j: el de antes
  let caja = null;
  const monta = capas.find((c) => typeof c === 'object' && c.m);
  if (monta) {
    const modo = monta.l ?? (monta.ride ? 1 : 2);
    const a = acciones(capaId(monta));
    const am = a && a.has(accion) ? accion : accion === 'att' && a && a.has('work') ? 'work' : accion === 'run' ? 'run' : 'wait';
    let sm = sprite(monta, am);
    if (!sm && am !== 'wait') sm = sprite(monta, 'wait');
    const qm = sm && cuadroDe(sm, dir, ms, false, am === 'run' ? durRun : null);
    const fila = filaDir(dir), sube = monta.h || 0;
    const robot = modo === 2;
    const sinJinete = robot && (monta.k === 3 || (monta.k === 1 && (fila === 0 || fila === 1)));
    const corte = robot ? Math.round(y - CORTE_ROBOT - sube) : null;
    const ride = modo === 1;
    const cuerpo = capas.find((c) => c !== monta && (c.e === '裸體' || c.e === 0 || c.e === undefined));
    let cabeza = null;
    for (const capa of ordenar(capas, accion, dir)) {
      if (capa === monta) {
        if (qm) caja = unir(caja, dibujarCuadro(g, sm, qm, x, y));
        continue;
      }
      if (sinJinete) continue;
      // en una montura (座騎, 'ride') el jinete pelea, castea y se mueve con su
      // animacion (cuerpo montado 1050/1150) y lleva sus armas; en el robot espera
      let acc = 'wait';
      if (ride) {
        acc = accion === 'sit' || accion === 'dead' ? 'wait' : accion;
        if (capa !== cuerpo && acc !== 'wait' && acc !== 'run') {
          const ac = acciones(capaId(capa));
          if (!ac || !ac.has(acc)) continue;          // el arma no castea
        }
      }
      // MAO: montado, el cuerpo, el pelo y el arma tienen sus acciones propias (hwait / hrun1, como 1050 y i0001)
      if (ride && (acc === 'wait' || acc === 'run')) {
        const h = acc === 'run' ? 'hrun1' : 'hwait';
        const ac = acciones(capaId(capa));
        if (ac && ac.has(h)) acc = h;
      }
      let s = sprite(capa, acc);
      if (!s && acc !== 'wait') s = sprite(capa, 'wait');
      if (!s) continue;
      const q = cuadroDe(s, dir, ms, false, acc === 'run' || acc === 'hrun1' ? durRun : null); if (!q) continue;
      if (corte !== null) { g.save(); g.beginPath(); g.rect(x - 400, corte - 800, 800, 800); g.clip(); }
      const r = dibujarCuadro(g, s, q, x, y - sube);
      if (corte !== null) { g.restore(); if (r && r.y0 < corte) caja = unir(caja, { ...r, y1: Math.min(r.y1, corte) }); }
      else caja = unir(caja, r);
      if (!cabeza && capa === cuerpo) cabeza = cabezaDe(s, q, x, y - sube);
    }
    if (caja && cabeza) caja.cabeza = cabeza;
    return caja;
  }
  capas = ordenar(capas, accion, dir);
  const cuerpo0 = capas.find((c) => typeof c !== 'object' || c.e === '裸體' || c.e === 0 || c.e === undefined);
  // la primera vez que se ve una animacion (el primer ataque) el cuerpo bajaba antes que la ropa, el pelo y el arma
  // y por un momento el personaje se veia desnudo: mientras alguna capa de esa animacion sigue bajando, todas se
  // dibujan quietas ('wait') y la animacion arranca entera cuando esta lista
  if (capas.length > 1 && accion !== 'wait') {
    const bajando = capas.some((capa) => {
      const acc = accionCapa(capa, accion, capa === cuerpo0);
      if (!acc || acc === 'wait') return false;
      if (sprite(capa, acc)) return false;
      const st = SPR.get(capaId(capa) + '/' + acc + '/' + capaT(capa) + (esLuz(capa) ? '/b' : ''));
      return !(st && st.error);
    });
    if (bajando) { accion = 'wait'; unaVez = false; }
  }
  for (let i = 0; i < capas.length; i++) {
    const capa = capas[i];
    const acc = capas.length === 1 ? accion : accionCapa(capa, accion, capa === cuerpo0);
    if (!acc) continue;                        // el arma no castea ni se sienta
    let s = sprite(capa, acc);
    if (!s && acc !== 'wait' && (capa === cuerpo0 || capas.length === 1)) s = sprite(capa, 'wait');
    if (!s) continue;
    const q = cuadroDe(s, dir, ms, unaVez, acc === 'run' ? durRun : null); if (!q) continue;
    caja = unir(caja, dibujarCuadro(g, s, q, x, y));
    if (capa === cuerpo0 && caja) caja.cabeza = cabezaDe(s, q, x, y);
  }
  return caja;
}

// Retrato animado en un canvas (seleccion de personaje, creacion, ficha).
const MEDIDOR = (() => { const c = document.createElement('canvas'); c.width = c.height = 1; return c.getContext('2d'); })();
export function animarRetrato(c, obtener, opciones = {}) {
  const g = c.getContext('2d');
  const caja = {};
  let vivo = true, ult = 0;
  const paso = (t) => {
    if (!vivo) return;
    requestAnimationFrame(paso);
    if (t - ult < (opciones.cada || 33)) return; ult = t;
    const { capas, dir = 7, escala = 1, piesY, ajustar } = obtener() || {};
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, c.width, c.height);
    if (!capas || !capas.length) return;
    if (ajustar) {
      // r39a (Claude): que entre entero (robots y monturas grandes en el Fitting Room):
      // se mide donde cae y se achica y centra con la caja mas grande vista
      const clave = JSON.stringify(capas) + dir;
      if (caja.clave !== clave) { caja.clave = clave; caja.r = null; }
      const r = dibujarCapas(MEDIDOR, capas, 'wait', dir, t, 0, 0);
      if (r) caja.r = caja.r ? unir(caja.r, r) : r;
      if (caja.r) {
        const w = Math.max(1, caja.r.x1 - caja.r.x0), h = Math.max(1, caja.r.y1 - caja.r.y0);
        const s = Math.min(escala, (c.width - 12) / w, (c.height - 12) / h);
        g.setTransform(s, 0, 0, s, 0, 0); g.imageSmoothingEnabled = false;
        dibujarCapas(g, capas, 'wait', dir, t, c.width / 2 / s - (caja.r.x0 + caja.r.x1) / 2,
          c.height / 2 / s - (caja.r.y0 + caja.r.y1) / 2);
        return;
      }
    }
    g.setTransform(escala, 0, 0, escala, 0, 0); g.imageSmoothingEnabled = false;
    dibujarCapas(g, capas, 'wait', dir, t, c.width / 2 / escala, (piesY ?? c.height - 8) / escala);
  };
  requestAnimationFrame(paso);
  return () => { vivo = false; };
}

// ------------------------------------------------------------------ objetos del mapa
const OBJ = new Map();
export function objeto(seq) {
  let o = OBJ.get(seq);
  if (o) return o.listo ? o : null;
  o = { listo: false }; OBJ.set(seq, o);
  bajar(OBJ, seq, o, `/api/objeto/${seq}.json?v=${VER}`, `/api/objeto/${seq}.png?v=${VER}`,
    (o, img, meta) => Object.assign(o, { listo: true, img, meta }));
  return null;
}
// Fable (casas): un objeto dibujado en el cliente (las paredes lisas del cuarto
// sin empapelar), con la misma forma que los del .obd.
export function objetoPropio(seq, img, meta) { OBJ.set(seq, { listo: true, img, meta }); }
// v: {o, ox, y, espejo, alto, alfa}. ox/y es el ancla en el mapa (la y de
// orden); `alto` lo sube sin cambiar el orden y `espejo` lo da vuelta (u16[2]
// bit 2 del .mpc).
export function dibujarObjeto(g, v, ahora) {
  const m = v.o.meta;
  let c = null;
  if (m.cuadros) {
    let t = (ahora + (v.ox * 7 + v.y * 13)) % m.total; c = m.cuadros[0];
    for (const k of m.cuadros) { if (t < k.ms) { c = k; break; } t -= k.ms; }
  }
  // ZoomX/ZoomY del .obd (el fuego azul grande del Training Palace: 2 x 1.5)
  const [zx, zy] = m.zoom || [1, 1];
  const w = c ? c.ancho : m.ancho, h = c ? c.alto : m.alto;
  const ax = (c ? c.ancla_x : m.ancla_x) * zx, ay = (c ? c.ancla_y : m.ancla_y) * zy, dw = w * zx, dh = h * zy;
  const sx = c ? c.x : 0, y0 = v.y - (v.alto || 0) - ay, alfa = v.alfa ?? 1;
  if (!v.espejo && alfa >= 1 && !v.luz && !v.tira) { g.drawImage(v.o.img, sx, 0, w, h, v.ox - ax, y0, dw, dh); return; }
  g.save();
  if (v.tira) { g.beginPath(); g.rect(v.tira[0], y0 - 4, v.tira[1] - v.tira[0], dh + 8); g.clip(); }
  g.globalAlpha = alfa;
  if (v.luz) g.globalCompositeOperation = 'lighter';   // SP_ATTRIB_WHITELIGHT: se suma (brillos del agua)
  if (v.espejo) { g.translate(v.ox + ax, 0); g.scale(-1, 1); g.drawImage(v.o.img, sx, 0, w, h, 0, y0, dw, dh); }
  else g.drawImage(v.o.img, sx, 0, w, h, v.ox - ax, y0, dw, dh);
  g.restore();
}

// ------------------------------------------------------------------ efectos de hechizos
// /api/efecto/<n>: tira de cuadros de shape/magic/<n>/ con su ancla (pies del objetivo).
const EF = new Map();
export function animEfecto(n, t = '') {   // r41: t = tinte del hechizo (CMS)
  const k = t ? `${n}|${t}` : n;
  let o = EF.get(k);
  if (o) return o.listo ? o : null;
  o = { listo: false }; EF.set(k, o);
  const q = t ? `&t=${encodeURIComponent(t)}` : '';
  bajar(EF, k, o, `/api/efecto/${n}.json?v=${VER}${q}`, `/api/efecto/${n}.png?v=${VER}${q}`,
    (o, img, meta) => Object.assign(o, { listo: true, img, meta, dur: meta.cuadros.length * (meta.ms || 70) }));
  return null;
}
export const efectoFallo = (n, t = '') => !!(EF.get(t ? `${n}|${t}` : n) || {}).error;
// Devuelve false cuando la animacion termino.
export function dibujarEfecto(g, o, t, x, y) {
  const ms = o.meta.ms || 70, i = Math.floor(t / ms);
  if (i >= o.meta.cuadros.length) return false;
  if (i < 0) return true;                      // todavia no empieza (proyectil con demora)
  const c = o.meta.cuadros[i];
  if (!c) return false;
  g.save(); g.globalCompositeOperation = 'lighter';
  if (i === o.meta.cuadros.length - 1) g.globalAlpha = Math.max(0, 1 - (t - i * ms) / ms);
  g.drawImage(o.img, c.x, 0, c.ancho, c.alto, Math.round(x - c.ancla_x), Math.round(y - c.ancla_y), c.ancho, c.alto);
  g.restore();
  return true;
}

// ------------------------------------------------------------------ mapa
export const BLOQUE = 16;
export async function cargarMapa(id) {
  let info;
  for (let n = 0; n < 4 && !info; n++) {
    try { info = await fetch(`/api/mapa/${id}.json`).then((r) => (r.ok ? r.json() : Promise.reject(r.status))); }
    catch { if (n < 3) await new Promise((ok) => setTimeout(ok, 700 * 2 ** n)); }
  }
  if (!info) info = { stage: id, nombre: `Mapa ${id}`, ancho: 0, alto: 0 };
  info.bloques = new Map(); info.pinceles = new Map(); info.version = 0;
  const bin = async (url) => {
    for (let n = 0; n < 4; n++) {
      try { const r = await fetch(url); if (r.ok) return r.arrayBuffer(); if (r.status === 404) return null; } catch { /* reintenta */ }
      await new Promise((ok) => setTimeout(ok, 700 * 2 ** n));
    }
    return null;
  };
  const rv = info.v ? `&r=${info.v}` : '';   // r41: mapas hechos en el CMS: cambia al publicar (el cache del navegador dura 24 h)
  const [suelo, paso, ob] = await Promise.all([
    bin(`/api/mapa/${id}/suelo.bin?v=${VER}${rv}`), bin(`/api/mapa/${id}/paso.bin?v=${VER}${rv}`),
    fetch(`/api/mapa/${id}/objetos.json?v=${VER}${rv}`).then((r) => (r.ok ? r.json() : null)).catch(() => null),
  ]);
  if (suelo) info.suelo = new Uint16Array(suelo);
  if (paso) info.paso = new Uint8Array(paso);
  info.objetos = (ob ? ob.objetos : []).map(([seq, x, y, plano, espejo, alto, capa, nube, luz, pisa, tag, oculto]) => ({ seq, x, y, plano, espejo, alto, capa, nube, luz, pisa, tag: tag || 0, oculto: !!oculto }));
  if (info.suelo) for (const n of new Set(info.suelo)) bajarPincel(info, n);
  if (info.fondo) {
    info.radar = new Image();
    info.radar.onload = () => {
      // el radar del Guide Palace (051m) es UNA sala (1005x729) y el mapa son
      // diez (371x156 casillas): estirado no coincidia con nada. Si la forma no
      // se parece a la del mapa, el minimapa se arma con las casillas caminables.
      const r = info.radar.naturalWidth / info.radar.naturalHeight, k = info.ancho / info.alto;
      if (info.paso && Math.abs(Math.log(r / k)) > 0.25) info.radar = esquema(info);
    };
    info.radar.src = `/api/mapa/${id}/fondo.png?v=${VER}`;
  } else if (info.paso) info.radar = esquema(info);
  return info;
}

// r41f (bug de Franco en Angel Lyceum: "a big dark rectangle where the floor should
// be ... after resetting, this gets fixed"): Chrome da naturalWidth apenas llega la
// cabecera del png, segundos antes de onload, y mientras tanto drawImage no pinta
// nada (medido con /api/pincel/59.png a 40 KB/s: naturalWidth 512, complete false y
// alfa 0 durante 7 s). bloque() contaba esa casilla como pintada y, si todas lo
// estaban, marcaba el bloque `completo`, que ya nunca se repinta: quedaba un cuadrado
// de 512 px con el fondo del lienzo (#0d1420) hasta recargar (al recargar el png ya
// esta en la cache y llega entero). Ahora un pincel cuenta solo con complete y
// naturalWidth (pincelListo); la version del mapa sube cuando llega cada uno.
export const pincelListo = (img) => !!(img && img.complete && img.naturalWidth > 0);
function bajarPincel(info, n) {
  const img = new Image();
  let intento = 0, cuenta = true;
  CARGA.pend++;
  const soltar = (fallo) => {        // una sola vez para la pantalla de carga
    if (!cuenta) return;
    cuenta = false; CARGA.pend--; if (fallo) CARGA.fallos++; else CARGA.hechos++; CARGA.ultimo = performance.now();
  };
  img.onload = () => { info.version++; soltar(false); };
  img.onerror = () => {
    // r39p: el suelo no se rinde (servidor ocupado: sigue cada 15 s como mucho);
    // r41f: salvo que ya se haya dejado el mapa (soltarMapa)
    intento++;
    if (intento === 4 || info.cerrado) soltar(true);
    if (info.cerrado) return;
    setTimeout(() => { if (!info.cerrado && info.pinceles.get(n) === img) img.src = `/api/pincel/${n}.png?v=${VER}&r=${intento}`; },
      Math.min(15000, 800 * 2 ** intento));
  };
  img.src = `/api/pincel/${n}.png?v=${VER}`;
  info.pinceles.set(n, img);
}
// r41f: al dejar un mapa (scene.js) se cortan sus reintentos y se sueltan sus bloques
export function soltarMapa(info) {
  if (!info || info.cerrado) return;
  info.cerrado = true;
  if (info.bloques) { for (const b of info.bloques.values()) if (b.c) b.c.width = 0; info.bloques.clear(); }
}

// Transiciones del suelo (ver server/assets.py "transiciones del suelo"): el
// pincel de mas prioridad (orden de brush.gic) avanza media casilla sobre el
// otro con una mascara de brush.p00 elegida por sus cuatro esquinas.
const TRANS = { img: null, casos: null, prio: null, cols: 16 };
// r41f: si las mascaras fallan se reintenta (sin ellas ningun bloque queda completo)
(async function mascaras(n = 0) {
  try {
    const meta = await fetch(`/api/pincel/mascaras.json?v=${VER}`).then((r) => (r.ok ? r.json() : Promise.reject(r.status)));
    const img = new Image();
    img.onload = () => {
      TRANS.casos = meta.casos; TRANS.cols = meta.columnas;
      TRANS.prio = new Map(meta.orden.map((b, i) => [b, i]));
      TRANS.img = img;
    };
    img.onerror = () => { if (n < 6) setTimeout(() => mascaras(n + 1), Math.min(15000, 800 * 2 ** (n + 1))); };
    img.src = `/api/pincel/mascaras.png?v=${VER}` + (n ? `&r=${n}` : '');
  } catch (st) {
    if (st !== 404 && n < 6) setTimeout(() => mascaras(n + 1), Math.min(15000, 800 * 2 ** (n + 1)));
    /* sin mascaras: suelo con escalones */
  }
})();
const tmp = document.createElement('canvas'); tmp.width = tmp.height = CASILLA;
const tg = tmp.getContext('2d');

function casillaPincel(img, tx, ty) {
  // los pinceles se repiten "en ladrillo": cada repeticion horizontal baja
  // media textura (medido: el borde derecho empalma con el izquierdo
  // corrido filas/2). Sin esto quedaban cortes verticales cada 16 casillas.
  const cols = img.naturalWidth / CASILLA, filas = img.naturalHeight / CASILLA;
  const fila = (ty + Math.floor(tx / cols) * (filas >> 1)) % filas;
  return [(tx % cols) * CASILLA, fila * CASILLA];
}

function transiciones(m, g, tx, ty, ox, oy) {
  const W = m.ancho, H = m.alto, a = m.suelo[ty * W + tx];
  const pr = (b) => TRANS.prio.get(b) ?? -1, pa = pr(a);
  const v = (dx, dy) => { const x = tx + dx, y = ty + dy; return x < 0 || y < 0 || x >= W || y >= H ? -1 : m.suelo[y * W + x]; };
  const vec = [v(-1, -1), v(0, -1), v(1, -1), v(-1, 0), v(1, 0), v(-1, 1), v(0, 1), v(1, 1)];
  const cands = [...new Set(vec)].filter((b) => b >= 0 && pr(b) > pa).sort((x, y) => pr(x) - pr(y));
  for (const b of cands) {
    const img = m.pinceles.get(b);
    if (!pincelListo(img)) return false;          // r41f: entero, no solo la cabecera
    const [no, n, ne, o, e, so, s, se] = vec.map((x) => x === b);
    const bits = ((o || no || n) ? 8 : 0) | ((n || ne || e) ? 4 : 0) | ((o || so || s) ? 2 : 0) | ((e || se || s) ? 1 : 0);
    const partes = TRANS.casos[bits] ? [bits] : [8, 4, 2, 1].filter((k) => bits & k);
    for (const p of partes) {
      const lista = TRANS.casos[p]; const t = lista[(tx * 7 + ty * 13) % lista.length];
      const [sx, sy] = casillaPincel(img, tx, ty);
      tg.globalCompositeOperation = 'source-over'; tg.clearRect(0, 0, CASILLA, CASILLA);
      tg.drawImage(img, sx, sy, CASILLA, CASILLA, 0, 0, CASILLA, CASILLA);
      tg.globalCompositeOperation = 'destination-in';
      tg.drawImage(TRANS.img, (t % TRANS.cols) * CASILLA, Math.floor(t / TRANS.cols) * CASILLA, CASILLA, CASILLA, 0, 0, CASILLA, CASILLA);
      g.drawImage(tmp, ox, oy);
    }
  }
  return true;
}

// Cada bloque es un canvas de 512x512 (1 MB). Un mapa grande tiene cientos: si
// se guardan todos, el navegador descarta canvases y quedan cuadrados negros.
// Se guardan los MAX_BLOQUES usados mas recientemente y se reciclan los viejos.
// r41f: un bloque queda `completo` solo si TODAS sus casillas y transiciones se
// pintaron con pinceles enteros; si no, se repinta (desde cero) cada vez que
// llega un pincel (m.version) o las mascaras. Si el navegador pierde el lienzo
// (contextlost: GPU reiniciada, memoria) el bloque vuelve a pintarse.
const MAX_BLOQUES = 48;
function lienzoBloque() {
  const c = document.createElement('canvas'); c.width = c.height = BLOQUE * CASILLA;
  const perder = () => { if (c._b) { c._b.completo = false; c._b.version = -1; } };
  c.addEventListener('contextlost', perder);
  c.addEventListener('contextrestored', perder);
  return c;
}
export function bloque(m, bx, by) {
  const k = bx + ',' + by;
  let b = m.bloques.get(k);
  if (b) { m.bloques.delete(k); m.bloques.set(k, b); }          // al final: el mas reciente
  const ver = m.version + (TRANS.img ? ':t' : '');
  if (b && (b.completo || b.version === ver)) return b;
  if (!b) {
    let c = null;
    if (m.bloques.size >= MAX_BLOQUES) {
      const [k0, viejo] = m.bloques.entries().next().value;
      m.bloques.delete(k0); c = viejo.c;
    }
    if (!c || !c.width) c = lienzoBloque();
    b = { c, completo: false, version: -1 }; m.bloques.set(k, b);
  }
  b.c._b = b;
  const g = b.c.getContext('2d'); let faltan = 0;
  g.clearRect(0, 0, b.c.width, b.c.height);                     // r41f: siempre desde cero
  for (let ty = by * BLOQUE; ty < Math.min(m.alto, (by + 1) * BLOQUE); ty++) {
    for (let tx = bx * BLOQUE; tx < Math.min(m.ancho, (bx + 1) * BLOQUE); tx++) {
      const img = m.pinceles.get(m.suelo[ty * m.ancho + tx]);
      if (!pincelListo(img)) { faltan++; continue; }             // r41f: antes bastaba naturalWidth
      const [sx, sy] = casillaPincel(img, tx, ty);
      const ox = (tx - bx * BLOQUE) * CASILLA, oy = (ty - by * BLOQUE) * CASILLA;
      g.drawImage(img, sx, sy, CASILLA, CASILLA, ox, oy, CASILLA, CASILLA);
      if (!TRANS.img) faltan++;
      else if (!transiciones(m, g, tx, ty, ox, oy)) faltan++;
    }
  }
  const perdido = typeof g.isContextLost === 'function' && g.isContextLost();
  b.completo = faltan === 0 && !perdido; b.version = perdido ? -1 : ver;
  return b;
}

// ------------------------------------------------------------------ iconos
export const iconoItem = (n) => (n ? `/api/icono/${n}.png?v=${VER}` : '');
export const iconoSkill = (n) => (n ? `/api/icono_skill/${n}.png?v=${VER}` : '');
export const iconoUI = (n, estado = 'normal') => `/api/ui/icono/${n}/${estado}.png?v=3`;

// ------------------------------------------------------------------ musica
export const audio = new Audio();
audio.loop = true;
// "Mute all" de Options (ui/options.js): una funcion que dice si esta todo callado
let silenciado = () => false;
export function ponerSilencio(f) { silenciado = f; }
export function musica(ruta, volumen) {
  if (silenciado()) volumen = 0;
  audio.volume = volumen;
  if (!ruta) { audio.pause(); return; }
  const n = ruta.split('/').pop().replace('.ogg', '');
  const src = `/api/musica/${n}.ogg`;
  if (!audio.src.endsWith(src)) audio.src = src;
  if (volumen > 0) audio.play().catch(() => {}); else audio.pause();
}
// volumen de los efectos de sonido (0..1) segun Options; 0 = no sonar
export function volumenEfectos(base = 1) {
  if (silenciado()) return 0;
  const a = E.ajustes || {};
  if (a.sonido === false) return 0;
  return Math.max(0, Math.min(1, base * (a.efectos ?? 0.6) / 0.6));
}

// Minimapa hecho con la grilla de paso (mapas sin radar o con un radar que no
// corresponde al mapa entero): caminable claro, bloqueado oscuro.
function esquema(info) {
  const W = info.ancho, H = info.alto, c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d'), d = g.createImageData(W, H);
  for (let i = 0; i < W * H; i++) {
    const v = info.paso[i], fuera = v & 2, bloq = v & 1;
    const col = fuera ? [12, 30, 52] : bloq ? [70, 92, 104] : [196, 214, 220];
    d.data.set([...col, 255], i * 4);
  }
  g.putImageData(d, 0, 0);
  const img = new Image();
  img.src = c.toDataURL();
  return img;
}
