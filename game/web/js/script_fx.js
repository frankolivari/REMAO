// Efectos de magia corridos con los scripts originales del cliente.
//
// script/magic.so y script/effect.so son bytecode "Smart Script" (ver
// docs/09_NEW_GAME.md, "magic.so"). El cliente original llama castNNN al
// empezar a castear y magicNNN al soltar el hechizo (NNN = 特效編號 de
// magic.xml); esas funciones crean objetos por su Sequence de los .obd de
// magia y los animan cuadro a cuadro (60 por segundo). Aca hay una maquina
// virtual que corre ese bytecode y las funciones nativas que usa, sobre la
// escena del juego. Los objetos se dibujan con /api/fx (server/fx.py).
//
// Coordenadas: el motor original tiene la y hacia ARRIBA (como el servidor);
// la escena, hacia abajo. Los angulos van de 0 a 255 en sentido antihorario
// desde el este (192 = de frente). La altura z sube el dibujo.
import { E, MUNDO, mundoListo } from './state.js';
import { CASILLA, volumenEfectos, dibujarCapas } from './graphics.js';

const VER = 1;
const K = 0.5;                  // perspectiva: lo que avanza en y vale la mitad
const TICK = 1000 / 60;

// ------------------------------------------------------------------ bytecode
const f32 = new Float32Array(1), i32 = new Int32Array(f32.buffer);
const aF = (w) => { i32[0] = w | 0; return f32[0]; };
const deF = (x) => { f32[0] = x; return i32[0]; };

const SCRIPTS = {};
async function bajarScript(nombre) {           // r41bq: reintenta (503 / la red); un 404 no
  await mundoListo;
  if (MUNDO.propio) throw 404;                 // el mundo propio no tiene magic.so / effect.so
  for (let n = 0; ; n++) {
    try {
      const r = await fetch(`/api/script/${nombre}.so?v=${VER}`);
      if (r.ok) return await r.arrayBuffer();
      if (r.status === 404 || n >= 4) throw r.status;
    } catch (e) { if (e === 404 || n >= 4) throw e; }
    await new Promise((ok) => setTimeout(ok, 700 * 2 ** n));
  }
}
async function cargar(nombre) {
  if (SCRIPTS[nombre]) return SCRIPTS[nombre];
  const buf = await bajarScript(nombre);
  const dv = new DataView(buf), b = new Uint8Array(buf);
  const u = (o) => dv.getUint32(o, true);
  const dec = new TextDecoder('latin1');
  const cstr = (o) => { let e = o; while (b[e]) e++; return dec.decode(b.subarray(o, e)); };
  const ftab = u(24), nf = u(28), stab = u(32), ns = u(36);
  const funcs = new Map(), porDir = new Map();
  for (let i = 0; i < nf; i++) {
    const f = { addr: u(ftab + 16 * i), nargs: u(ftab + 16 * i + 4), nombre: cstr(u(ftab + 16 * i + 8)) };
    funcs.set(f.nombre, f); porDir.set(f.addr, f);
  }
  const strs = [];
  for (let i = 0; i < ns; i++) strs.push(cstr(u(stab + 4 * i)));
  const s = { nombre, dv, funcs, porDir, strs, glob: new Array(256).fill(0) };
  SCRIPTS[nombre] = s;
  return s;
}
// Las que llevan un operando de 32 bits (las demas no llevan; 5 y 0x40 llevan dos).
const OP1 = new Set([1, 2, 3, 4, 6, 7, 8, 9, 0xb, 0xc, 0x1d, 0x1e, 0x20, 0x21, 0x3b, 0x3c, 0x3d, 0x4e, 0x51, 0x54]);

// Tipos de los argumentos de cada nativa (f = float) y de lo que devuelve
// (1 entero, 2 float), sacados del uso en magic.so y effect.so.
const SIG = {
  0x2: 'ii', 0x4: 'f', 0x5: 'f', 0x21: 'ifff', 0x22: 'iifff', 0x23: 'iifff', 0x51: 'iff', 0x52: 'if', 0x53: 'if',
  0x54: 'iff', 0x56: 'if', 0x57: 'if', 0x5b: 'iiff', 0x5c: 'iiff', 0x71: 'ifff', 0x72: 'ifff', 0x73: 'iff',
  0x74: 'iffff', 0x75: 'ifff', 0x79: 'iffffii', 0x7b: 'ifff', 0x7c: 'ifff', 0x82: 'iff',
  // r41dv: las de MAO (magic.so / effect.so de 天使之戀2)
  0x5d: 'iiffff', 0x101: 'iiffi', 0x102: 'iiffifi', 0x11d: 'ffiii', 0x19a: 'ffii', 0x1c6: 'iffii',
  0x210: 'iiiif', 0x211: 'iiiif', 0x212: 'iiiiiif',
};

let hilos = [], tick = 0, vistos = new Set();
class Hilo {
  constructor(s, f, args, raiz) {
    this.s = s; this.pc = f.addr; this.st = []; this.espera = 0; this.vivo = true; this.raiz = raiz; this.nombre = f.nombre;
    this.fr = [{ args: ajustar(args, f.nargs), loc: [], ret: -1 }];
  }
}
const ajustar = (args, n) => { const a = args.slice(0, n); while (a.length < n) a.push(0); return a; };

function llamar(s, nombre, args, raiz, yo = 0) {
  const f = s.funcs.get(nombre);
  if (!f) return null;
  const h = new Hilo(s, f, args, raiz);
  h.yo = yo;
  hilos.push(h);
  correr(h);                    // arranca en el mismo tick, como el original
  return h;
}

function correr(h) {
  const { s } = h, dv = s.dv;
  let pasos = 0;
  const pop = () => h.st.pop() ?? 0;
  while (h.vivo && h.espera <= 0) {
    if (++pasos > 20000) { h.vivo = false; break; }      // bucle sin espera
    const fr = h.fr[h.fr.length - 1];
    const lv = (i) => (i < 0 ? fr.args[i + fr.args.length + 1] : fr.loc[i]) ?? 0;
    const sv = (i, v) => { if (i < 0) fr.args[i + fr.args.length + 1] = v; else fr.loc[i] = v; };
    const op = dv.getUint32(h.pc, true);
    let a = 0, b2 = 0;
    if (op === 5 || op === 0x40) { a = dv.getInt32(h.pc + 4, true); b2 = dv.getUint32(h.pc + 8, true); h.pc += 12; }
    else if (OP1.has(op)) { a = dv.getInt32(h.pc + 4, true); h.pc += 8; }
    else h.pc += 4;
    let x, y;
    switch (op) {
      case 0: break;
      case 1: case 2: {
        const v = op === 1 ? pop() : undefined;
        const ret = h.fr.pop().ret;
        if (!h.fr.length) { h.vivo = false; break; }
        h.pc = ret; if (op === 1) h.st.push(v);
        break;
      }
      case 3: fr.loc = new Array(a + 1).fill(0); break;
      case 4: {
        const f = s.porDir.get(a); const n = f ? f.nargs : 0;
        const args = []; for (let i = 0; i < n; i++) args.unshift(pop());
        h.fr.push({ args, loc: [], ret: h.pc }); h.pc = a;
        break;
      }
      case 5: {
        const n = b2 & 0xffff, r = b2 >>> 16;
        const args = []; for (let i = 0; i < n; i++) args.unshift(pop());
        const sig = SIG[a] || '';
        for (let i = 0; i < n; i++) if (sig[i] === 'f') args[i] = aF(args[i]);
        const fn = NAT[a];
        if (!fn && !vistos.has(a)) { vistos.add(a); console.debug('[fx] nativa sin hacer', a.toString(16)); }
        let v = fn ? fn(h, ...args) : 0;
        if (r === 2) h.st.push(deF(v || 0)); else if (r) h.st.push(typeof v === 'string' ? v : (v | 0));
        break;
      }
      case 6: h.st.push(a); break;
      case 7: h.st.push(s.strs[a] ?? ''); break;
      case 8: h.st.push(lv(a)); break;
      case 9: h.st.push(s.glob[a] ?? 0); break;
      case 0xb: sv(a, pop()); break;
      case 0xc: s.glob[a] = pop(); break;
      case 0xe: pop(); break;                                  // fin del switch sin caso
      case 0xf: y = pop(); x = pop(); h.st.push((x + y) | 0); break;
      case 0x10: y = pop(); x = pop(); h.st.push(deF(aF(x) + aF(y))); break;
      case 0x11: y = pop(); x = pop(); h.st.push(String(x) + String(y)); break;
      case 0x12: y = pop(); x = pop(); h.st.push((x - y) | 0); break;
      case 0x13: y = pop(); x = pop(); h.st.push(deF(aF(x) - aF(y))); break;
      case 0x14: y = pop(); x = pop(); h.st.push(Math.imul(x, y)); break;
      case 0x15: y = pop(); x = pop(); h.st.push(deF(aF(x) * aF(y))); break;
      case 0x16: y = pop(); x = pop(); h.st.push(y ? (x / y) | 0 : 0); break;
      case 0x17: y = pop(); x = pop(); h.st.push(deF(aF(y) ? aF(x) / aF(y) : 0)); break;
      case 0x18: y = pop(); x = pop(); h.st.push(y ? x % y : 0); break;
      case 0x19: y = pop(); x = pop(); h.st.push(deF(aF(y) ? aF(x) % aF(y) : 0)); break;
      case 0x1a: h.st.push(-pop() | 0); break;
      case 0x1b: h.st.push(deF(-aF(pop()))); break;
      case 0x1d: sv(a, (lv(a) + 1) | 0); break;
      case 0x1e: s.glob[a] = (s.glob[a] + 1) | 0; break;
      case 0x20: sv(a, (lv(a) - 1) | 0); break;
      case 0x21: s.glob[a] = (s.glob[a] - 1) | 0; break;
      case 0x23: y = pop(); x = pop(); h.st.push(x & y); break;
      case 0x24: y = pop(); x = pop(); h.st.push(x | y); break;
      case 0x25: y = pop(); x = pop(); h.st.push(x ^ y); break;
      case 0x26: y = pop(); x = pop(); h.st.push(x === y ? 1 : 0); break;
      case 0x27: y = pop(); x = pop(); h.st.push(aF(x) === aF(y) ? 1 : 0); break;
      case 0x28: y = pop(); x = pop(); h.st.push(String(x) === String(y) ? 1 : 0); break;
      case 0x29: y = pop(); x = pop(); h.st.push(x !== y ? 1 : 0); break;
      case 0x2a: y = pop(); x = pop(); h.st.push(aF(x) !== aF(y) ? 1 : 0); break;
      case 0x2b: y = pop(); x = pop(); h.st.push(String(x) !== String(y) ? 1 : 0); break;
      case 0x2c: y = pop(); x = pop(); h.st.push(x > y ? 1 : 0); break;
      case 0x2d: y = pop(); x = pop(); h.st.push(aF(x) > aF(y) ? 1 : 0); break;
      case 0x2f: y = pop(); x = pop(); h.st.push(x >= y ? 1 : 0); break;
      case 0x30: y = pop(); x = pop(); h.st.push(aF(x) >= aF(y) ? 1 : 0); break;
      case 0x32: y = pop(); x = pop(); h.st.push(x < y ? 1 : 0); break;
      case 0x33: y = pop(); x = pop(); h.st.push(aF(x) < aF(y) ? 1 : 0); break;
      case 0x35: y = pop(); x = pop(); h.st.push(x <= y ? 1 : 0); break;
      case 0x36: y = pop(); x = pop(); h.st.push(aF(x) <= aF(y) ? 1 : 0); break;
      case 0x38: h.st.push(pop() ? 0 : 1); break;
      case 0x39: y = pop(); x = pop(); h.st.push(x && y ? 1 : 0); break;
      case 0x3a: y = pop(); x = pop(); h.st.push(x || y ? 1 : 0); break;
      case 0x3b: h.pc = a; break;
      case 0x3c: if (pop()) h.pc = a; break;
      case 0x3d: if (!pop()) h.pc = a; break;
      case 0x40: if (h.st[h.st.length - 1] === a) { pop(); h.pc = b2; } break;   // case
      case 0x42: h.espera = pop(); break;                                         // wait (cuadros)
      case 0x47: {                                                                // hilo nuevo por nombre
        const args = []; for (let i = 0; i < 4; i++) args.unshift(pop());
        const nombre = String(pop());
        // REMAO: effect.so arranca funciones de magic.so (effect005: 'Magic000_Light', 'Magic126_Circle')
        if (!llamar(s, nombre, args, h.raiz)) {
          const otro = s === SCRIPTS.magic ? SCRIPTS.effect : SCRIPTS.magic;
          if (otro) llamar(otro, nombre, args, h.raiz);
        }
        break;
      }
      // REMAO (MAO effect024): esperar a que terminen los hilos de ese nombre (los corazones antes de apagar el aro)
      case 0x45: {
        const nombre = String(pop());
        if (hilos.some((o) => o !== h && o.vivo && o.raiz === h.raiz && o.nombre === nombre)) { h.st.push(nombre); h.pc -= 4; h.espera = 1; }
        break;
      }
      // REMAO (MAO effect025): corrimientos (desarma un valor empaquetado: alto = v >> 16, bajo = (v << 16) >> 16)
      case 0x3e: y = pop(); x = pop(); h.st.push((x << y) | 0); break;
      case 0x3f: y = pop(); x = pop(); h.st.push(x >> y); break;
      case 0x48: h.st.push(deF(pop())); break;
      case 0x49: h.st.push(String(pop())); break;
      case 0x4b: h.st.push(String(aF(pop()))); break;
      case 0x4a: h.st.push(Math.trunc(aF(pop())) | 0); break;
      // r41dv: texto -> entero (MAO: N59(o, 'ROOF_PLANE'), la capa de arriba como 3850)
      case 0x4c: { const v = pop(); h.st.push(typeof v === 'string' ? (CONST_SO[v] ?? (parseInt(v, 10) | 0)) : (v | 0)); break; }
      case 0x4e: { const i = pop(); h.st.push(fr.loc[a + i] ?? 0); break; }
      case 0x51: { const i = pop(); const v = pop(); fr.loc[a + i] = v; break; }
      // REMAO (MAO magic666 / magic680): el ++ de un elemento de un arreglo local (como 0x1d con loc[a + i])
      case 0x54: { const i = pop(); fr.loc[a + i] = ((fr.loc[a + i] ?? 0) + 1) | 0; break; }
      default:
        if (!vistos.has('op' + op)) { vistos.add('op' + op); console.debug('[fx] op sin hacer', op.toString(16)); }
    }
  }
}

// ------------------------------------------------------------------ objetos
const OBJ = new Map();          // handle -> objeto de efecto
let proximo = 1000000;
const TGT = new Map();          // lanzador -> blanco (N110)
let ultimaLista = [];         // r40f: la ultima de N115 (los que hay en un area)
const ULT = new Map();          // ultima posicion de entidades que ya no estan
let temblor = { x: 0, y: 0 };

const ent = (hd) => (hd < 1000000 ? E.ents.get(hd) : null);
function pos(hd) {
  const o = OBJ.get(hd);
  if (o) return o;
  const e = ent(hd);
  if (e) { const p = { x: e.x * CASILLA, y: e.y * CASILLA, z: 0 }; ULT.set(hd, p); return p; }
  return ULT.get(hd) || { x: 0, y: 0, z: 0 };
}
function angulo(hd) {
  const o = OBJ.get(hd);
  if (o) return o.ang;
  const e = ent(hd);
  return e ? (((e.dir ?? 7) + 7) % 8) * 32 : 192;
}
function altura(hd) {
  const o = OBJ.get(hd);
  if (o && o.clon) return altura(o.clon);
  if (o) return (INFO.get(o.seq) || {}).space?.[1] || 0;
  const e = ent(hd);
  return e && e.caja ? Math.max(30, Math.round(e.caja.y1 - e.caja.y0)) : 70;
}
const rad = (a) => (a * Math.PI) / 128;
const MAX_OBJ = 1500;
function crear(h, seq, x, y, z) {
  if (OBJ.size >= MAX_OBJ) OBJ.delete(OBJ.keys().next().value);     // tope: se va el mas viejo
  const o = {
    h: proximo++, seq, anim: 'wait', x, y, z, vx: 0, vy: 0, vz: 0, grav: 0, ang: 192, sx: 1, sy: 1, alfa: 32,
    tw: [], vida: null, dueno: 0, sigue: false, off: null, capa: 'normal', mov: null, choque: null, t: 0, ev: -1,
    raiz: h && h.raiz,
  };
  OBJ.set(o.h, o);
  if (seq) info(seq);
  return o.h;
}
// la luz de un personaje (N10a..N10f sobre alguien: Magic000_Light del escudo de luz, subir de nivel): un objeto sin
// dibujo atado a el que lleva la luz
const LUZ = new Map();
function luzDe(d, crearla = true) {
  const e = ent(d);
  if (!e) return null;
  const v = OBJ.get(LUZ.get(d));
  if (v || !crearla) return v || null;
  const p = pos(d), hd = crear(null, 0, p.x, p.y, Math.round(altura(d) / 2)), o = OBJ.get(hd);
  atar(o, d, 3);
  LUZ.set(d, hd);
  return o;
}
function borrar(hd) { const o = OBJ.get(hd); if (o) ULT.set(hd, { x: o.x, y: o.y, z: o.z }); OBJ.delete(hd); }
// flags: 1 lo sigue, 2 muere con el (las estelas del Fire Bird)
function atar(o, dueno, flags) {
  o.dueno = dueno; o.conDueno = !!(flags & 2);
  if (flags & 1) {
    const p = pos(dueno);
    o.sigue = true; o.off = { x: o.x - p.x, y: o.y - p.y, z: o.z - p.z };
  }
}
function desvanecer(o, desde, dur, retraso = 0, borrarAl = true) {
  o.tw = o.tw.filter((t) => t.k !== 'alfa');
  o.tw.push({ k: 'alfa', de: desde, a: 0, dur: Math.max(1, dur), t: -retraso, fin: borrarAl });
}

// ------------------------------------------------------------------ nativas
const R = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const NAT = {
  0x1: (h, txt) => console.debug('[fx]', txt),
  0x2: (h, a, b) => R(Math.min(a, b), Math.max(a, b)),
  0x3: (h) => h.yo || 0,                        // el objeto que disparo el evento (!Funcion del .obd)
  0x4: (h, a) => Math.cos(rad(a)),
  0x5: (h, a) => Math.sin(rad(a)),
  0xd: (h, snd) => sonar(String(snd)),          // sonido propio (subir de nivel: 'lvup')
  0xe: (h, dx, dy) => { temblor = { x: dx, y: dy }; },
  0x28: () => E.yo || 0,                          // el personaje de este jugador
  // r40f: N27(alguien) = su sombra, un clon del personaje que el script mueve,
  // gira (N81) y hace pegar (N113); N11b(clon, 1) la marca como sombra
  // (Assassination magic263_ShadowAttack, Shadow Clone magic315, Flash Shadow
  // magic629, Illusion Strength magic326). Antes devolvia 0 y todo lo que se
  // pegaba al clon salia en (0,0).
  0x27: (h, d) => {
    const p = pos(d), e = ent(d);
    const hd = crear(h, 0, p.x, p.y, p.z), o = OBJ.get(hd);
    Object.assign(o, { clon: d, ang: angulo(d), capas: e && e.capas ? e.capas.slice() : [], accionClon: 'wait', t0Clon: tick });
    return hd;
  },
  0x113: (h, o) => { const v = OBJ.get(o); if (v && v.clon) { v.accionClon = 'att'; v.t0Clon = tick; } },
  // N11b: en AO (2 argumentos) marca la sombra; en MAO (5: x, y, radio, modo, excluir; bao.dat 0x4dec30) busca un
  // jugador vivo cuya casilla este a <= radio (Chebyshev) de la de (x, y): modo 0 el primero a <= 1 o el mas cercano,
  // si no uno al azar (los cojines de pareja: status102..113 miran la casilla de al lado)
  0x11b: (h, ...a) => {
    if (a.length < 5) { const v = OBJ.get(a[0]); if (v) v.sombra = !!a[1]; return 0; }
    const [x, y, radio, modo, excluir] = a;
    const tx = Math.floor(x / CASILLA), ty = Math.floor(-y / CASILLA);
    const l = [...E.ents.values()].filter((e) => e.tipo === 'jugador' && !e.muerto && e.id !== excluir
      && Math.max(Math.abs(Math.floor(e.x) - tx), Math.abs(Math.floor(e.y) - ty)) <= radio);
    if (!l.length) return 0;
    if (modo) return l[Math.floor(Math.random() * Math.min(64, l.length))].id;
    const d = (e) => Math.max(Math.abs(Math.floor(e.x) - tx), Math.abs(Math.floor(e.y) - ty));
    return (l.find((e) => d(e) <= 1) || l.sort((p, q) => d(p) - d(q))[0]).id;
  },
  0x11: (h, n, ...args) => llamar(h.s, String(n), args, h.raiz) && 0,
  0x12: (h, n, ...args) => llamar(h.s, String(n), args, h.raiz) && 0,
  0x13: (h, n, ...args) => llamar(h.s, String(n), args, h.raiz) && 0,
  // crear: en un punto / pegado a alguien con desplazamiento / a una distancia y angulo
  0x21: (h, seq, x, y, z) => crear(h, seq, x, -y, z),
  0x22: (h, seq, d, dx, dy, dz) => { const p = pos(d); return crear(h, seq, p.x + dx, p.y - dy, p.z + dz); },
  0x23: (h, seq, d, r, ang, dz) => {
    const p = pos(d);
    return crear(h, seq, p.x + r * Math.cos(rad(ang)), p.y - r * Math.sin(rad(ang)) * K, p.z + dz);
  },
  0x24: (h, o) => { borrar(o); },
  0x25: (h, o) => (OBJ.has(o) || (ent(o) && !ent(o).muerto) ? 1 : 0),
  0x26: (h, o, d, flags) => { const x = OBJ.get(o); if (x) atar(x, d, flags); },
  0x31: (h, o) => pos(o).x,
  0x32: (h, o) => -pos(o).y,
  0x33: (h, o) => pos(o).z,
  0x34: (h, o) => angulo(o),
  0x35: (h, o) => altura(o),
  0x37: (h, o) => (OBJ.get(o) || { sx: 1 }).sx,
  0x38: (h, o) => (OBJ.get(o) || { sy: 1 }).sy,
  0x39: (h, o) => (OBJ.get(o) || { vx: 0 }).vx,
  0x3a: (h, o) => -(OBJ.get(o) || { vy: 0 }).vy,
  0x3b: (h, o) => (OBJ.get(o) || { vz: 0 }).vz,
  0x3d: (h, o) => { const e = ent(o); return e && e.accion === 'cast' && performance.now() < (e.accionHasta || 0) ? 1 : 0; },
  0x3e: (h, o) => angulo(o),
  0x3f: (h, o, d) => { const x = OBJ.get(o); if (x) x.dueno = d; },
  0x51: (h, o, x, y) => { const v = OBJ.get(o); if (v) { v.x = x; v.y = -y; if (v.sigue) { const p = pos(v.dueno); v.off.x = v.x - p.x; v.off.y = v.y - p.y; } } },
  0x52: (h, o, z) => { const v = OBJ.get(o); if (v) { v.z = z; if (v.sigue) v.off.z = z - pos(v.dueno).z; } },
  0x53: (h, o, a) => { const v = OBJ.get(o); if (v) v.ang = ((a % 256) + 256) % 256; },
  0x54: (h, o, sx, sy) => { const v = OBJ.get(o); if (v) { v.sx = sx; v.sy = sy; } },
  0x55: (h, o, a) => { const v = OBJ.get(o); if (v) v.alfa = a; },
  0x56: (h, o, g) => { const v = OBJ.get(o); if (v) v.grav = g; },
  // atributo SP_ATTRIB_*: 0x800000 = espejo (el angel derecho del subir de nivel)
  0x58: (h, o, attr) => { ATTR.set(o, attr); const v = OBJ.get(o); if (v && (attr & 0x800000)) v.espejo = true; },
  0x59: (h, o, c) => { const v = OBJ.get(o); if (v) v.capa = c === 361 || (c > 300 && c < 400) ? 'suelo' : c >= 3000 ? 'arriba' : 'normal'; },
  // en orbita alrededor de alguien
  0x5b: (h, o, d, r, ang) => orbita(o, d, r, ang),
  0x5c: (h, o, d, r, ang) => orbita(o, d, r, ang),
  // movimiento
  0x71: (h, o, vx, vy, vz) => { const v = OBJ.get(o); if (v) { v.vx = vx; v.vy = -vy; v.vz = vz; v.mov = null; } },
  0x72: (h, o, x, y, vel) => irA(o, x, -y, null, vel),
  0x73: (h, o, ang, vel) => { const v = OBJ.get(o); if (v) { v.vx = vel * Math.cos(rad(ang)); v.vy = -vel * Math.sin(rad(ang)) * K; v.mov = null; v.sigue = false; } },
  0x74: (h, o, x, y, z, vel) => irA(o, x, -y, z, vel),
  0x75: (h, o, ah, av, vel) => lanzarEn(o, ah, av, vel),
  0x7b: (h, o, x, y, vel) => irA(o, x, -y, null, vel),
  0x7c: (h, o, ah, av, vel) => lanzarEn(o, ah, av, vel),
  // transparencia (0..32) y escala en el tiempo, vida
  // r39p: el 5o argumento es la espera (magic245: 32 -> 0 en 20 tras 20)
  0x76: (h, o, de, a, dur, ret) => { const v = OBJ.get(o); if (v) { v.tw = v.tw.filter((t) => t.k !== 'alfa'); v.tw.push({ k: 'alfa', de, a, dur: Math.max(1, dur), t: -Math.max(0, ret | 0) }); v.alfa = de; } },
  0x77: (h, o, de, dur) => { const v = OBJ.get(o); if (v) desvanecer(v, de, dur); },
  0x78: (h, o, de, dur, ret) => { const v = OBJ.get(o); if (v) desvanecer(v, de, dur, ret); },
  0x79: (h, o, sx0, sy0, sx1, sy1, dur) => { const v = OBJ.get(o); if (v) { v.sx = sx0; v.sy = sy0; v.tw.push({ k: 'escala', de: [sx0, sy0], a: [sx1, sy1], dur: Math.max(1, dur), t: 0 }); } },
  0x7a: (h, o, n) => { const v = OBJ.get(o); if (v) v.vida = n; },
  0x81: (h, a, b) => mirar(a, pos(b)),
  0x82: (h, a, x, y) => mirar(a, { x, y: -y }),
  0x84: (h, o, nombre) => sonar(String(nombre)),
  0x86: (h, o, anim) => { const v = OBJ.get(o); if (v) { v.anim = String(anim).toLowerCase(); v.t = 0; v.ev = -1; } },
  0x103: (h, o, seq, d, cb) => { const v = OBJ.get(o); if (v) v.choque = { seq, d, cb: String(cb), s: h.s }; },
  0x110: (h, a, b) => { TGT.set(a, b); },
  // luz: un brillo alrededor del objeto (tamano N10e, intensidad 0..32 con N10a)
  0x10a: (h, o, de, a, dur) => { const v = OBJ.get(o) || luzDe(o); if (v) { v.luz = de; v.tw = v.tw.filter((t) => t.k !== 'luz'); v.tw.push({ k: 'luz', de, a, dur: Math.max(1, dur), t: 0 }); } },
  0x10d: (h, o, si) => { const v = OBJ.get(o) || luzDe(o); if (v) v.luzSi = si; },
  0x10e: (h, o, n) => { const v = OBJ.get(o) || luzDe(o); if (v) v.luzR = n; },
  0x10f: (h, o, n) => { const v = OBJ.get(o) || luzDe(o); if (v) v.luz = n; },
  0x114: () => 96,
  // r40f: N115 devuelve CUANTOS hay en el area y N116(i) el i-esimo (magic026,
  // magic177, magic243: `n = N115(...); for (i = 0; i < n; i++) b = N116(i)`).
  // Antes N115 devolvia un id de lista (~1000000): el for corria hasta el tope
  // de pasos, mataba el hilo del hechizo a la mitad y creaba miles de objetos
  // en (0,0) que, por el tope de MAX_OBJ, se llevaban los del hechizo.
  0x115: (h, d, r, x, y) => {
    const p = { x, y: -y };
    const l = [...E.ents.values()].filter((e) => e.id !== d && !e.muerto && (e.tipo === 'monstruo' || e.tipo === 'jugador')
      && Math.hypot(e.x * CASILLA - p.x, e.y * CASILLA - p.y) <= r).map((e) => e.id);
    h.lista = l; ultimaLista = l;
    return l.length;
  },
  0x116: (h, i) => (h.lista || ultimaLista)[i | 0] || 0,
  0x161: () => 20,
  0x20d: () => 0,               // 0x20d("__KOREA"): si es el cliente coreano (effect002/003); no
  // sin efecto visible aca (estado del personaje, linea de vista, objetos del juego)
  0x57: () => 0, 0x107: () => 0, 0x117: () => 0, 0x118: () => 0,
  // ---------------------------------------------------------------- r41dv: las nativas que usan los efectos de MAO
  // (Franco: "hay muchos skills en el CMS que no tienen un preview ... Podes arreglar los skills que faltan?").
  // Las que tambien estan en Angel.exe de AO salen de su tabla (registro 0x78bd70: N10b / N10c leen los campos que
  // escriben N10e / N10f); las demas, del uso en magic.so / effect.so de MAO (el exe de MAO no esta en el cliente).
  // luz: tamano (N10e) e intensidad (N10f) actuales (Magic000_Light, el brillo de casi todos los de MAO)
  0x10b: (h, o) => (OBJ.get(o) || luzDe(o, false) || {}).luzR || 0,
  0x10c: (h, o) => (OBJ.get(o) || luzDe(o, false) || {}).luz || 0,
  0x36: (h, o) => { const v = OBJ.get(o); return v ? Math.round(v.alfa) : 32; },   // transparencia actual (de de N76)
  0x3c: (h, o) => ATTR.get(o) || 0,                                                 // atributo SP_ATTRIB_* (N58)
  // sonido con volumen en % (N84 con un tercer argumento)
  0x85: (h, o, nombre, vol) => sonar(String(nombre), vol > 0 ? Math.min(1, vol / 100) : 1),
  // cuadros de la animacion: N89 = ticks por cuadro (magic655 lo guarda con N90, pone 8 y lo devuelve;
  // magic744 espera N90 x 4 = cuatro cuadros), N93 = salta al cuadro n (magic774: 'Dead' y N93 2, 3, 4)
  0x89: (h, o, n) => { const v = OBJ.get(o); if (v) v.tpf = Math.max(1, n | 0); else TPF.set(o, Math.max(1, n | 0)); },
  0x90: (h, o) => { const v = OBJ.get(o); if (v) return v.tpf || ticksCuadro(v); return TPF.get(o) || 6; },
  0x93: (h, o, n) => { const v = OBJ.get(o); if (v) v.irCuadro = Math.max(0, n | 0); },
  // direccion en 8 (0 = este, en sentido antihorario como los angulos): magic587 hace un switch 0..7 y
  // magic607 / 608 preguntan 2..6 (mirando al oeste)
  0x91: (h, o) => (Math.round(angulo(o) / 32) & 7),
  0x83: (h, o, seq) => {                       // cambia el grafico (Magic679_Eagle: el halcon que baja en picada)
    const v = OBJ.get(o); if (!v) return;
    v.seq = seq; v.t = 0; v.ev = -1; v.esperaHoja = 0; if (seq) info(seq);
  },
  // (hipotesis) espera n ticks antes de aparecer: los que se crean juntos salen escalonados
  // (magic711: 5 + i x 3; las hojas de los mapas: 0..300)
  0x11a: (h, o, n) => { const v = OBJ.get(o); if (v && n > 0) v.retraso = n | 0; },
  0x109: (h, o) => TGT.get(o) || 0,           // el blanco que puso N110 (Magic655_HeavyHit)
  0x112: (h, o) => Math.round(altura(o) * 0.6),   // (hipotesis) altura de la mano / el arma al disparar
  // en orbita como N5b pero con altura (Magic1130)
  0x5d: (h, o, d, r, ang, dz) => { orbita(o, d, r, ang); const v = OBJ.get(o); if (v) { v.z = pos(d).z + dz; if (v.sigue) v.off.z = dz; } },
  // (hipotesis) estela: n copias que siguen al objeto (el martillo de Magic655, la bola de Magic754)
  0x101: (h, o, n) => { const v = OBJ.get(o); if (v) { v.estela = Math.max(1, Math.min(8, n | 0)); v.hist = []; } },
  0x199: (h, o) => {                           // nombre de la accion actual ('Wait', 'Run', ...: Magic830)
    const v = OBJ.get(o);
    const a = v ? v.anim : (ent(o) || {}).accion || 'wait';
    return ACCION_SO[a] || (a.charAt(0).toUpperCase() + a.slice(1));
  },
  // los que hay alrededor de un punto (status101 / magic780): como N115, radio en casillas
  0x11d: (h, x, y, r) => {
    const l = [...E.ents.values()].filter((e) => !e.muerto && (e.tipo === 'monstruo' || e.tipo === 'jugador')
      && Math.hypot(e.x * CASILLA - x, e.y * CASILLA + y) <= r * CASILLA).map((e) => e.id);
    h.lista2 = l;
    return l.length;
  },
  0x11e: (h, i) => (h.lista2 || [])[i | 0] || 0,
  0x15: (h, n, ...args) => llamar(h.s, String(n), args, h.raiz) && 0,   // hilo con mas argumentos (Magic717)
  0x204: () => 0,               // calidad de los efectos del mapa: 0 = todos (2 = ninguno, 1 = solo los que se ven)
  0x205: () => 1,               // ... y si ese objeto se ve
  0x215: () => 10,              // densidad de efectos 0..10 (N215 x 3 particulas, 6 + N215 piedras): la maxima
  0x20b: () => 800,             // (hipotesis) ancho de la pantalla (stg001: <= 800)
  // la camara a una casilla fija del mapa original (N211 x, y, ticks, modo, velocidad; N212 de una a otra; N210):
  // solo tiene sentido en su mapa de MAO, aca no se mueve
  0x210: () => 0, 0x211: () => 0, 0x212: () => 0,
  // estado del juego que la vista no tiene: estados del personaje (N1c1), listas de la IA, el emisor de particulas
  // de las armas de MAO (N306 = no hay: Magic904..906 se saltean esa parte), N11c (luz), N102
  // N1c1(personaje, magia): si tiene ese buff (los efectos que manda el servidor)
  0x1c1: (h, o, m) => { const e = ent(o); const l = e ? (o === E.yo && E.efectos ? E.efectos : e.efectos || []) : []; return l.some((b) => b.hz === m) ? 1 : 0; },
  0x19a: () => 0, 0x1ab: () => 0, 0x1bc: () => 0, 0x1c6: () => 0, 0x1c7: () => 0, 0x1c8: () => 0,
  0x18b: () => 0, 0x306: () => 0, 0x11c: () => 0, 0x102: () => 0,
  // el resto de ese emisor (Magic904_Partical) solo corre si N306 dice que hay: no se llega
  0x300: () => 0, 0x302: () => 0, 0x303: () => 0, 0x304: () => 0, 0x305: () => 0, 0x307: () => 0, 0x308: () => 0,
  0x309: () => 0, 0x310: () => 0, 0x311: () => 0, 0x312: () => 0, 0x313: () => 0,
  0x164: () => 0, 0x1a3: () => 0,
  // N1ac / N1ad: la diferencia de casillas en x / en y (bao.dat 0x4e5a10 / 0x4e5aa0)
  0x1ac: (h, a, b) => Math.floor(pos(a).x / CASILLA) - Math.floor(pos(b).x / CASILLA),
  0x1ad: (h, a, b) => Math.floor(pos(a).y / CASILLA) - Math.floor(pos(b).y / CASILLA), 0x1bf: () => 0, 0x260: () => 0,
  0x167: (h, v) => Math.abs(v),
};
const CONST_SO = { ROOF_PLANE: 3850 };   // r41dv: (hipotesis) el nombre de la capa de arriba
const ATTR = new Map();          // r41dv: atributos de N58 (N3c los lee)
const TPF = new Map();           // r41dv: ticks por cuadro (N89) de personajes
const ACCION_SO = { wait: 'Wait', run: 'Run', walk: 'Run', att: 'Att', cast: 'Cast', sht: 'Sht', dead: 'Dead', sit: 'Sit' };
function ticksCuadro(o) {
  const h = hoja(o);
  return h && h.meta.cuadros.length ? Math.max(1, Math.min(h.meta.cuadros[0].ticks, 600)) : 6;
}
function orbita(o, d, r, ang) {
  const v = OBJ.get(o); if (!v) return;
  const p = pos(d);
  v.x = p.x + r * Math.cos(rad(ang)); v.y = p.y - r * Math.sin(rad(ang)) * K;
  if (v.sigue) { v.off.x = v.x - p.x; v.off.y = v.y - p.y; }
}
function irA(o, x, y, z, vel) {
  const v = OBJ.get(o); if (!v) return;
  v.sigue = false;
  // r39p: velocidad 0 = se frena donde esta (Magic349_Collide: N74(o, 0, 0, 0, 0);
  // magic245_Collide_SwordMove). Antes se arrastraba a 0.1 hacia el punto.
  if (!(vel > 0)) { v.mov = null; v.vx = v.vy = v.vz = 0; return; }
  v.mov = { x, y, z, vel };
}
function lanzarEn(o, ah, av, vel) {
  const v = OBJ.get(o); if (!v) return;
  const c = Math.cos(rad(av));
  v.vx = c * Math.cos(rad(ah)) * vel; v.vy = -c * Math.sin(rad(ah)) * vel * K; v.vz = Math.sin(rad(av)) * vel;
  v.mov = null; v.sigue = false;
}
function mirar(a, p) {
  const o = OBJ.get(a);
  if (o) {                      // r40f: un objeto (el clon de N27) tambien gira
    const dx = p.x - o.x, dy = p.y - o.y;
    if (dx || dy) o.ang = ((Math.round(Math.atan2(-dy, dx) * 128 / Math.PI) % 256) + 256) % 256;
    return;
  }
  const e = ent(a); if (!e) return;
  const dx = p.x - e.x * CASILLA, dy = p.y - e.y * CASILLA;
  if (!dx && !dy) return;
  const idx = ((Math.round(Math.atan2(-dy, dx) / (Math.PI / 4)) % 8) + 8) % 8;
  e.dir = (idx + 1) % 8;
}
const SONIDOS = new Map();
export function sonar(nombre, vol = 1) {             // r41dv: vol 0..1 (N85); MAO trae el nombre con '.wav'
  nombre = String(nombre || '').replace(/\.wav$/i, '');
  if (!E.ajustes || E.ajustes.sonido === false || !nombre) return;
  let a = SONIDOS.get(nombre);
  if (a === null) return;
  if (!a) { a = new Audio(`/api/sonido/${encodeURIComponent(nombre)}.wav`); a.onerror = () => SONIDOS.set(nombre, null); SONIDOS.set(nombre, a); }
  const v = volumenEfectos(0.5) * vol;
  if (!v) return;
  try { const b = a.cloneNode(); b.volume = Math.min(1, v); b.play().catch(() => {}); } catch { /* sin audio */ }
}

// ------------------------------------------------------------------ graficos
const INFO = new Map(), HOJAS = new Map();
const ESPERA_HOJA = 90;          // r41bq: ~1,5 s a 60 ticks
// r41bq (paquete C): lo que falla por algo que no es un 404 se vuelve a pedir (hasta 4 veces); antes una hoja que
// fallo una vez quedaba sin dibujar hasta recargar la pagina
const REINT = new Map();
function reintentar(mapa, clave, status, cuenta = clave) {
  if (status === 404) return;
  const n = (REINT.get(cuenta) || 0) + 1;
  REINT.set(cuenta, n);
  if (n <= 4) setTimeout(() => mapa.delete(clave), 600 * 2 ** n);
}
function info(seq) {
  let i = INFO.get(seq);
  if (i === undefined) {
    INFO.set(seq, null);
    fetch(`/api/fx/${seq}.json?v=${VER}`).then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((d) => INFO.set(seq, d || false))
      .catch((st) => { INFO.set(seq, false); reintentar(INFO, seq, st, `i${seq}`); });
    return null;
  }
  return i;
}
function hoja(o) {
  if (!o.seq) return null;     // r40f: el clon de N27 no tiene hoja
  const i = info(o.seq);
  if (!i) return null;
  const a16 = i.direccional.includes(o.anim) ? Math.round(o.ang / 16) & 15 : 0;
  const k = `${o.seq}/${o.anim}/${a16}`;
  const tinte = (o.raiz && o.raiz.tinte) || '';                       // r41: el tinte del hechizo
  const q = tinte ? `&t=${encodeURIComponent(tinte)}` : '';
  let h = HOJAS.get(tinte ? `${k}|${tinte}` : k);
  if (!h) {
    h = { listo: false }; HOJAS.set(tinte ? `${k}|${tinte}` : k, h);
    const img = new Image();
    Promise.all([
      fetch(`/api/fx/${k}.json?v=${VER}${q}`).then((r) => (r.ok ? r.json() : Promise.reject(r.status))),
      new Promise((ok, mal) => { img.onload = ok; img.onerror = mal; img.src = `/api/fx/${k}.png?v=${VER}${q}`; }),
    ]).then(([meta]) => {
      const total = meta.cuadros.reduce((s, c) => s + Math.max(1, Math.min(c.ticks, 600)), 0);
      Object.assign(h, { listo: true, img, meta, total });
    }).catch((st) => { h.error = true; reintentar(HOJAS, tinte ? `${k}|${tinte}` : k, typeof st === 'number' ? st : 0); });
  }
  return h.listo ? h : null;
}
function cuadroDe(o, h) {
  const cs = h.meta.cuadros;
  if (o.tpf > 0) return Math.floor(o.t / o.tpf) % cs.length;      // r41dv: N89 (ticks por cuadro)
  let t = o.t % h.total, i = 0;
  for (; i < cs.length; i++) { const d = Math.max(1, Math.min(cs[i].ticks, 600)); if (t < d) break; t -= d; }
  return Math.min(i, cs.length - 1);
}

// ------------------------------------------------------------------ cada tick
function paso() {
  tick++;
  temblor = { x: 0, y: 0 };
  for (const h of hilos) {
    if (!h.vivo) continue;
    if (h.espera > 0 && --h.espera > 0) continue;
    correr(h);
  }
  hilos = hilos.filter((h) => h.vivo);
  for (const o of [...OBJ.values()]) {
    if (!OBJ.has(o.h)) continue;
    if (o.retraso > 0) { o.retraso--; continue; }                  // r41dv: N11a, todavia no aparece
    if (o.estela) { o.hist.unshift({ x: o.x, y: o.y, z: o.z }); o.hist.length = Math.min(o.hist.length, o.estela * 3 + 1); }
    if (o.conDueno && o.dueno && !OBJ.has(o.dueno) && !(ent(o.dueno) && !ent(o.dueno).muerto)) { borrar(o.h); continue; }
    if (o.sigue && o.dueno) {
      const p = pos(o.dueno);
      // atado y con velocidad: se mueve respecto del dueño (los angeles del subir de nivel)
      o.off.x += o.vx; o.off.y += o.vy; o.off.z += o.vz; o.vz -= o.grav;
      o.x = p.x + o.off.x; o.y = p.y + o.off.y; o.z = p.z + o.off.z;
      if (!OBJ.has(o.dueno) && !ent(o.dueno)) o.sigue = false;
    } else if (o.mov) {
      const m = o.mov, dx = m.x - o.x, dy = m.y - o.y, dz = m.z == null ? 0 : m.z - o.z;
      const d = Math.hypot(dx, dy, dz);
      if (d <= m.vel) { o.x = m.x; o.y = m.y; if (m.z != null) o.z = m.z; o.mov = null; o.vx = o.vy = o.vz = 0; if (o.alLlegar) { borrar(o.h); continue; } }
      else { o.x += (dx / d) * m.vel; o.y += (dy / d) * m.vel; if (m.z != null) o.z += (dz / d) * m.vel; }
    } else {
      o.x += o.vx; o.y += o.vy; o.z += o.vz; o.vz -= o.grav;
    }
    for (const t of o.tw) {
      t.t++;
      if (t.t < 0) continue;
      const k = Math.min(1, t.t / t.dur);
      if (t.k === 'alfa') o.alfa = t.de + (t.a - t.de) * k;
      else if (t.k === 'luz') o.luz = t.de + (t.a - t.de) * k;
      else { o.sx = t.de[0] + (t.a[0] - t.de[0]) * k; o.sy = t.de[1] + (t.a[1] - t.de[1]) * k; }
      if (k >= 1) { t.listo = true; if (t.fin) { borrar(o.h); break; } }
    }
    if (!OBJ.has(o.h)) continue;
    o.tw = o.tw.filter((t) => !t.listo);
    if (o.vida != null && !(!hoja(o) && o.seq && (o.esperaHoja || 0) <= ESPERA_HOJA) && --o.vida <= 0) { borrar(o.h); continue; }
    // choque con el blanco del lanzador (N103)
    if (o.choque) {
      const b = TGT.get(o.choque.d);
      if (!b || (!OBJ.has(b) && !ent(b))) o.choque = null;
      else {
        // pega al llegar o al pasar de largo (el original vuela en una de 8/16 direcciones)
        const p = pos(b), d = Math.hypot(p.x - o.x, p.y - o.y);
        const paso = o.choque.dmin != null && o.choque.dmin < 96 && d > o.choque.dmin;
        o.choque.dmin = Math.min(o.choque.dmin ?? 1e9, d);
        if (d < 28 || paso) {
          const c = o.choque; o.choque = null;
          // r39p: la funcion recibe (objeto, dueño, blanco): Magic218_BackStars
          // vuelve al dueño, magic245_Collide_SwordMove gira alrededor del dueño
          llamar(c.s, c.cb, [o.h, c.d, b], o.raiz);
        }
      }
    }
    // animacion y sus eventos (@FADEOUT, @REMOVE, !Funcion)
    const h = hoja(o);
    if (h && o.irCuadro != null) {                                 // r41dv: N93, salta a ese cuadro
      const cs = h.meta.cuadros, k = Math.min(o.irCuadro, cs.length - 1);
      o.t = o.tpf > 0 ? k * o.tpf : cs.slice(0, k).reduce((s, c) => s + Math.max(1, Math.min(c.ticks, 600)), 0);
      o.irCuadro = null; o.ev = -1;
    }
    // r41bq (paquete C): el reloj de la animacion espera a su hoja (hasta ESPERA_HOJA ticks, despues sigue como
    // antes): un hechizo que se lanzaba con la hoja todavia bajando arrancaba por la mitad o no se veia
    const esperando = !h && o.seq && (o.esperaHoja = (o.esperaHoja || 0) + 1) <= ESPERA_HOJA;
    if (!esperando) o.t++;
    if (h && h.meta.eventos.length) {
      const i = cuadroDe(o, h);
      if (i !== o.ev) {
        for (const e of h.meta.eventos) {
          if (e.tras !== o.ev) continue;
          if (e.tipo === 'remove') borrar(o.h);
          else if (e.tipo === 'fadeout') desvanecer(o, o.alfa, 15);
          else if (e.tipo === 'llamar' && SCRIPTS.magic) {
            const hh = llamar(SCRIPTS.magic, e.valor, [o.h, 0, 0, 0], o.raiz, o.h);
            if (!hh) borrar(o.h);
          }
        }
        o.ev = i;
      }
    }
  }
}

// ------------------------------------------------------------------ API para la escena
let reloj = 0, pendientes = [];
const ESTADOS = new Map();      // personaje -> 's'+status / 'c'+seq -> raiz de sus hilos y objetos
// r40f: `${lanzador}:${efecto}` (y `:${blanco}`) -> hasta que tick lo que llega ya esta dibujado
const RECIENTE = new Map();
const VUELO = 240;              // (hipotesis) 4 s despues de soltar: 命中時間 + combos
function correrMagia(efecto, de, a, x, y, ms, tinte = '') {   // r41: tinte del hechizo
  if (!FX.listo || !efecto) return false;
  const n = String(efecto).padStart(3, '0');
  const X = x * CASILLA, Y = -y * CASILLA;
  if (a) TGT.set(de, a);
  let hay = false;
  if (ms > 0 && FX.tiene('cast' + n)) { llamar(SCRIPTS.magic, 'cast' + n, [de, a || 0, X, Y, Math.round(ms / TICK)], { de, casteo: true, tinte }); hay = true; }
  if (FX.tiene('magic' + n)) {
    pendientes.push({ t: tick + Math.round((ms || 0) / TICK), de, f: () => { if (a) TGT.set(de, a); llamar(SCRIPTS.magic, 'magic' + n, [de, a || 0, X, Y], { de, tinte }); } });
    hay = true;
  }
  return hay;
}
export const FX = {
  listo: false,
  async iniciar() {
    try { await cargar('magic'); FX.listo = true; } catch { FX.listo = false; }
    try { await cargar('effect'); } catch { /* sin effect.so */ }
  },
  tiene: (nombre, s = 'magic') => !!(SCRIPTS[s] && SCRIPTS[s].funcs.has(nombre)),
  // castNNN al empezar el casteo y magicNNN al soltar (despues de `ms`)
  lanzar(efecto, de, a, x, y, ms, tinte = '') {
    const hay = correrMagia(efecto, de, a, x, y, ms, tinte);
    // r40f: lo que llegue de este lanzamiento (golpe, cura, efecto, efecto_suelo
    // con el mismo 特效編號) ya lo dibuja este magicNNN: FX.impacto no lo repite
    if (hay) RECIENTE.set(`${de}:${efecto}`, tick + Math.round((ms || 0) / TICK) + VUELO);
    return hay;
  },
  // r40f: un hechizo que llega SIN su 'lanza' (轉嫁法術 de otro 特效編號, los
  // rebotes de Chain Lightning, Divine Prayer, Steel Rain, los disparos de
  // triggers.py, buffs de objetos, totems): el original corre su magicNNN
  // al aplicarse. Antes el golpe con script no dibujaba nada y 'efecto' pintaba
  // la tira de shape/magic/NNN (otra animacion). Devuelve false si no hay script.
  impacto(efecto, de, a, x, y, tinte = '') {
    if (!FX.listo || !efecto || !FX.tiene('magic' + String(efecto).padStart(3, '0'))) return false;
    const k = `${de}:${efecto}`, kb = `${k}:${a}`;
    if ((RECIENTE.get(k) || -1) >= tick) { RECIENTE.set(k, Math.max(RECIENTE.get(k), tick + 60)); return true; }
    if ((RECIENTE.get(kb) || -1) >= tick) return true;            // el golpe y el efecto del mismo
    RECIENTE.set(kb, tick + 60);
    if (RECIENTE.size > 400) for (const [c, t] of RECIENTE) if (t < tick) RECIENTE.delete(c);
    const src = de && (ent(de) || OBJ.has(de)) ? de : a;        // sin lanzador a la vista: sale del blanco
    if (!src && !a) return true;
    correrMagia(efecto, src, a, x, y, 0, tinte);
    return true;
  },
  efecto(nombre, de, a = 0) {
    if (!FX.tiene(nombre, 'effect')) return false;
    llamar(SCRIPTS.effect, nombre, [de, a, 0, 0], { de });
    return true;
  },
  // 顯示效果 de los buffs (bao.dat UpdateCharMagic 0x43c750): tipo 1 script特效 -> status%03d de magic.so con
  // (personaje, 0, 0, 0) mientras el buff siga (hasta 10, sin repetir el numero); se mata al irse el buff.
  // Tipo 2 頭上顯示OBD: el sprite `show` sobre la cabeza.
  estados(de, nums, cabeza = []) {
    const vivos = ESTADOS.get(de) || new Map();
    const quiero = new Set([...new Set(nums)].filter((n) => n > 0).slice(0, 10).map((n) => 's' + n)
      .concat([...new Set(cabeza)].filter((n) => n > 0).map((n) => 'c' + n)));
    for (const [k, r] of vivos) {
      if (quiero.has(k)) continue;
      r.muerto = true;
      for (const h of hilos) if (h.raiz === r) h.vivo = false;
      for (const o of OBJ.values()) if (o.raiz === r) desvanecer(o, o.alfa, 8);
      vivos.delete(k);
    }
    for (const k of quiero) {
      if (vivos.has(k)) continue;
      const r = { de, estado: k };
      const n = +k.slice(1);
      if (k[0] === 's') {
        if (!FX.listo || !FX.tiene('status' + String(n).padStart(3, '0'))) continue;
        llamar(SCRIPTS.magic, 'status' + String(n).padStart(3, '0'), [de, 0, 0, 0], r, de);
      } else {
        const p = pos(de);
        const o = OBJ.get(crear({ raiz: r }, n, p.x, p.y, p.z + altura(de) + 8));
        if (o) { atar(o, de, 3); o.alfa = 0; o.tw.push({ k: 'alfa', de: 0, a: 32, dur: 8, t: 0 }); }
      }
      vivos.set(k, r);
    }
    if (vivos.size) ESTADOS.set(de, vivos); else ESTADOS.delete(de);
  },
  // casteo cortado: se apagan los hilos del casteo y lo que crearon
  cancelar(de) {
    pendientes = pendientes.filter((p) => !(p.de === de));
    for (const h of hilos) if (h.raiz && h.raiz.de === de && h.raiz.casteo) h.vivo = false;
    for (const o of OBJ.values()) if (o.raiz && o.raiz.de === de && o.raiz.casteo) desvanecer(o, o.alfa, 6);
  },
  avanzar(ahora) {
    if (!reloj) reloj = ahora;
    let n = 0;
    while (ahora - reloj >= TICK && n < 6) {
      reloj += TICK; n++;
      for (const p of pendientes.filter((p) => p.t <= tick)) p.f();
      pendientes = pendientes.filter((p) => p.t > tick);
      paso();
    }
    if (ahora - reloj > 200) reloj = ahora;
    return temblor;
  },
  // lo que tira un monstruo al pegar de lejos (monster.xml 投射特效 / 投射身高)
  proyectil(seq, de, a, alto = 40) {
    const p = pos(de), q = pos(a);
    if (!seq || (!p.x && !p.y)) return;
    const h = crear(null, seq, p.x, p.y, alto);
    const o = OBJ.get(h);
    const dx = q.x - p.x, dy = q.y - p.y;
    o.ang = ((Math.round(Math.atan2(-dy, dx) * 128 / Math.PI) % 256) + 256) % 256;
    o.mov = { x: q.x, y: q.y, z: alto * 0.6, vel: 14 };
    o.alLlegar = true; o.vida = 120;
  },
  // pruebas: vacia todo
  reiniciar() { hilos = []; OBJ.clear(); ESTADOS.clear(); LUZ.clear(); pendientes = []; TGT.clear(); RECIENTE.clear(); ultimaLista = []; ATTR.clear(); TPF.clear(); },
  cuantos: () => ({ hilos: hilos.length, objetos: OBJ.size }),
  // objetos para ordenar con las entidades (capa 'normal'); 'suelo' y 'arriba' aparte
  objetos(capa) { return [...OBJ.values()].filter((o) => o.capa === capa); },
  dibujar(g, o) {
    if (o.luz > 0 && (o.luzSi || o.luzR)) {
      const r = (o.luzR || 4) * 14, x = o.x, y = o.y - o.z, k = Math.min(1, o.luz / 32);
      g.save(); g.globalCompositeOperation = 'lighter';
      const gr = g.createRadialGradient(x, y, 1, x, y, r);
      gr.addColorStop(0, `rgba(255,245,220,${0.45 * k})`); gr.addColorStop(1, 'rgba(255,240,200,0)');
      g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.restore();
    }
    if (o.clon) {               // r40f: la sombra de N27 = el personaje dibujado otra vez
      if (o.alfa <= 0 || !o.capas || !o.capas.length) return;
      g.save();
      // (hipotesis) la sombra (N11b) se ve a media transparencia
      g.globalAlpha = Math.max(0, Math.min(1, o.alfa / 32)) * (o.sombra ? 0.55 : 1);
      const dir = (Math.round(o.ang / 32) + 1) % 8;          // inverso de angulo()
      dibujarCapas(g, o.capas, o.accionClon, dir, (tick - o.t0Clon) * TICK, Math.round(o.x), Math.round(o.y - o.z), o.accionClon !== 'wait');
      g.restore();
      return;
    }
    const h = hoja(o);
    if (!h || o.alfa <= 0 || o.retraso > 0) return;
    const c = h.meta.cuadros[cuadroDe(o, h)];
    if (c.vacio) return;
    if (o.estela && o.hist && o.hist.length > 3) {                // r41dv: N101 (hipotesis), copias detras
      for (let k = o.estela; k >= 1; k--) {
        const p = o.hist[Math.min(o.hist.length - 1, k * 3)];
        g.save();
        g.globalAlpha = Math.max(0, Math.min(1, o.alfa / 32)) * 0.5 * (1 - k / (o.estela + 1));
        g.globalCompositeOperation = h.meta.mezcla || 'source-over';
        g.translate(Math.round(p.x), Math.round(p.y - p.z));
        g.scale((!!h.meta.espejo !== !!o.espejo ? -1 : 1) * o.sx, o.sy);
        g.drawImage(h.img, c.x, 0, c.ancho, c.alto, -c.ancla_x, -c.ancla_y, c.ancho, c.alto);
        g.restore();
      }
    }
    g.save();
    g.globalAlpha = Math.max(0, Math.min(1, o.alfa / 32));
    g.globalCompositeOperation = h.meta.mezcla || 'source-over';
    g.translate(Math.round(o.x), Math.round(o.y - o.z));
    g.scale((!!h.meta.espejo !== !!o.espejo ? -1 : 1) * o.sx, o.sy);
    g.drawImage(h.img, c.x, 0, c.ancho, c.alto, -c.ancla_x, -c.ancla_y, c.ancho, c.alto);
    g.restore();
  },
};
