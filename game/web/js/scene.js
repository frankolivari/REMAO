// La escena: mapa, entidades, animaciones, numeros flotantes y el mouse.
// Las posiciones del servidor vienen en casillas; aca se dibuja a 32 px.
import { E, avisar, aviso } from './state.js';
import { postproceso } from './hd2d.js';
import { mandar, al } from './network.js';
import { CASILLA, BLOQUE, cargarMapa, soltarMapa, bloque, dibujarCapas, objeto, dibujarObjeto, musica, animEfecto, efectoFallo, dibujarEfecto, spriteFallo, acciones, capaId, VER, sprite, msCuadroCorrer, esperarCarga } from './graphics.js';

// Los efectos de magic.so / effect.so (castNNN / magicNNN con el 特效編號 de magic.xml) los corre la
// maquina de script_fx.js, la de AO (r41dv ya tiene las nativas de MAO). Dia y noche, vitrina y apuntar
// hechizos de AO todavia no estan: quedan los lugares.
import { FX, sonar } from './script_fx.js';
// los emblemas de gremio de las placas: 1..12 = icono 800 + n; 'gid:v' = el PNG propio (gremio.logo_de)
const LOGOS = new Map();
function imgLogo(l) {
  let im = LOGOS.get(l);
  if (!im) {
    im = new Image();
    im.src = typeof l === 'number' ? `/api/ui/icono/${800 + l}/normal.png` : `/api/gremio/logo/${String(l).split(':')[0]}.png?v=${String(l).split(':')[1] || 0}`;
    LOGOS.set(l, im);
  }
  return im;
}
const tinteHz = () => '';
const pintarAmbiente = () => {}, pintarClima = () => {};
// globos: lo que dicen los monstruos (simpleai.xml 說話, msg.xml) y el chat general de los jugadores
const GLOBO_MS = 4000;
al('habla', (m) => { const e = E.ents.get(m.id); if (e) e.dice = { texto: m.texto, t0: performance.now() }; });
const sinEnlaces = (t) => String(t || '').replace(/\{i:\d+:\d+:([^}]*)\}/g, '[$1]');   // los enlaces de objetos del chat (enlaces.js)
al('chat', (m) => { const e = m.id && E.ents.get(m.id); if (e && m.canal === 'general') e.dice = { texto: sinEnlaces(m.texto), t0: performance.now() }; });
function partirLineas(ctx, txt, ancho) {
  const out = [];
  for (const parrafo of String(txt).split('\n')) {
    let linea = '';
    for (const w of parrafo.split(' ')) {
      const prueba = linea ? linea + ' ' + w : w;
      if (linea && ctx.measureText(prueba).width > ancho) { out.push(linea); linea = w; } else linea = prueba;
    }
    out.push(linea);
  }
  return out.slice(0, 4);
}
function dibujarBurbujas(ctx, carteles, ahora) {
  ctx.save();
  ctx.font = '12px "Segoe UI", system-ui, sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  for (const e of carteles) {
    const d = e.dice;
    if (!d) continue;
    const t = ahora - d.t0;
    if (t > GLOBO_MS || (e.muerto && t > 1500)) { e.dice = null; continue; }
    const lineas = partirLineas(ctx, d.texto, 170);
    const w = Math.min(190, Math.max(...lineas.map((l) => ctx.measureText(l).width)) + 14), hL = 15, h = lineas.length * hL + 8;
    const px = Math.round(e.x * CASILLA), base = (e.techoEmote != null ? Math.min(e.techoEmote, e.techoGlobo ?? 1e9) : (e.techoGlobo ?? e.y * CASILLA - 70)) - 6;
    const x0 = px - w / 2, y0 = base - h;
    ctx.globalAlpha = t > GLOBO_MS - 400 ? (GLOBO_MS - t) / 400 : 1;
    ctx.fillStyle = 'rgba(255,255,250,.94)'; ctx.strokeStyle = 'rgba(60,40,20,.85)'; ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x0, y0, w, h, 6); else ctx.rect(x0, y0, w, h);
    ctx.moveTo(px - 5, base); ctx.lineTo(px, base + 6); ctx.lineTo(px + 5, base);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = esMonstruo(e) ? '#7a1b10' : '#222';
    lineas.forEach((l, i) => ctx.fillText(l, px, y0 + 4 + (i + 1) * hL - 3));
  }
  ctx.restore();
}
const VITRINA = { mapa: null, ents: new Map() }, camaraVitrina = () => {};
const mostrarRegen = () => true;
const claseObjetivo = () => 'enemigo', alClicApuntando = () => null, contexto = () => ({}), textoInvalido = () => '';
const imagenNombre = () => {};
function conCarga(nombre, promesa, opc) {
  E.cargando = nombre; avisar();
  promesa.then(() => esperarCarga({ maxMs: 15000 })).then(() => { E.cargando = null; avisar(); });
}
function musicaMapa(m) {
  if (m.musica) musica(m.musica, E.ajustes.musica ?? 0.35);
}
// las capas que se dibujan (el cliente original deja apagar el muneco: aca siempre)
const capasVista = (e) => e.capas || [];
function sombra(ctx, e, px, py) {
  if (e.tipo !== 'jugador') return;
  ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.beginPath(); ctx.ellipse(px, py, 14, 5, 0, 0, 7); ctx.fill();
}
// La accion del sprite de un personaje de MAO (wait / hwait montado, run1 / hrun1 montado, att1_l1..4,
// att1_m*, att2_h*, sht1, hurt, dead, sit, rage). e.arma la manda el servidor:
// '' sin arma, 'l' liviana, 'm' media, 'h' pesada, 'b' arco.
// transformado (變身型: Killing Wolf): un solo sprite de monstruo, con sus acciones
const transformado = (e) => e.tipo === 'jugador' && e.capas && e.capas.length === 1 && typeof e.capas[0] === 'number';
function accionVista(e) {
  if (e.tipo !== 'jugador' || transformado(e)) return e.accion === 'sit' ? 'wait' : e.accion;
  const a = e.arma || '';
  // hwait / hrun1 son la pose de montado (piernas abiertas, cuerpo mas alto: hwa1013 de
  // 62x68 con el ancla en 99), no "con arma": de pie, con o sin arma, es wait / run1
  const montado = (e.capas || []).some((c) => typeof c === 'object' && c.m);
  switch (e.accion) {
    case 'wait': return montado ? 'hwait' : 'wait';
    case 'run': return montado ? 'hrun1' : 'run1';
    case 'att': {
      const k = ((e.golpeN || 0) % 4) + 1;
      if (a === 'b') return k % 2 ? 'sht1' : 'sht2';
      if (a === 'h') return `att2_h${k}`;
      if (a === 'm') return `att1_m${k}`;
      return `att1_l${k}`;
    }
    case 'cast': return 'rage';
    default: return e.accion;
  }
}

const lienzo = document.getElementById('lienzo');
const ctx = lienzo.getContext('2d');
const cam = { x: 0, y: 0 };
const textos = [];             // numeros flotantes
const efectos = [];            // brillos de hechizos, subir de nivel
const anims = [];              // animaciones de shape/magic (特效編號)
const proyectiles = [];        // 射出型: un brillo que viaja hasta el objetivo
function dibujarAnims(ahora, debajo) {
  for (let i = anims.length - 1; i >= 0; i--) {
    const a = anims[i];
    if (!!a.debajo !== debajo) continue;
    const o = animEfecto(a.n, a.tinte);
    if (!o) { if (ahora - a.c0 > 3000 || efectoFallo(a.n, a.tinte)) anims.splice(i, 1); else a.t0 = ahora; continue; }  // espera a que cargue
    if (a.hasta && ahora > a.hasta) { anims.splice(i, 1); continue; }
    const ent = a.id && E.ents.get(a.id);
    const x = (ent ? ent.x : a.x) * CASILLA, y = (ent ? ent.y : a.y) * CASILLA;
    let t = ahora - a.t0;
    if (a.bucle) t %= o.dur;
    if (!dibujarEfecto(ctx, o, t, x, y) && !a.bucle) anims.splice(i, 1);
    if (ent && ent.muerto) anims.splice(i, 1);
  }
}
// ------------------------------------------------------------------ emotes
// shape/emot/emNNN_k sobre la cabeza: los del jugador (ventana N, em012..),
// el del oficio mientras recolecta o fabrica (em001..011), el '!' del
// monstruo que te vio (em047) y los de estado mientras dura (em046..056).
let emotInfo = null;
fetch(`/api/emotes.json?v=${VER}`).then((r) => r.json()).then((d) => { emotInfo = d; }).catch(() => {});
export const emotesInfo = () => emotInfo;
const EMOT = new Map();
function emotCuadro(nombre) {
  let o = EMOT.get(nombre);
  if (o) return o.listo ? o : null;
  o = { listo: false }; EMOT.set(nombre, o);
  const img = new Image();
  const url = nombre.startsWith('phiz:') ? `/api/emotphiz/${nombre.slice(5)}` : `/api/emot/${nombre}`;
  Promise.all([fetch(`${url}.json?v=${VER}`).then((r) => (r.ok ? r.json() : Promise.reject(r.status))),
    new Promise((ok, mal) => { img.onload = ok; img.onerror = mal; img.src = `${url}.png?v=${VER}`; })])
    .then(([meta]) => Object.assign(o, { listo: true, img, meta })).catch(() => {});
  return null;
}
// 暈眩 estrellas, 麻痺 rayo, 沉默 boca vendada, 封招 cruz, 恐懼 nube, 媚惑 sudor,
// 挑釁 diablito rojo, 捆綁 lineas
export const ESTADO_EMOTE = { aturdido: 48, paralizado: 52, silencio: 51, sellado: 53, miedo: 56, encanto: 46, provocado: 49, atado: 55 };
al('emote', (m) => {
  const e = E.ents.get(m.id);
  if (e) e.emote = { n: m.n || 0, ph: m.ph || 0, t0: performance.now() };
  // g/b NNN.ogg de los emotes del jugador (S->C 26), con la opcion EmotSound
  if (e && m.sonido && (E.ajustes || {}).sonidoEmotes !== false) sonar(`${m.genero === 'g' ? 'g' : 'b'}${String(m.sonido).padStart(3, '0')}`);
});
// cuanto dura sobre la cabeza: el '!' 1,5 s; los del jugador 360 ticks (6 s a 60 ticks); el resto 3 s
const durEmote = (x) => (x.n === 47 ? 1500 : x.ph || (x.n >= 12 && x.n <= 45) ? 6000 : 3000);
function dibujarEmote(e, px, y, ahora) {
  e.techoEmote = null;                              // r41o: el globo de chat va encima del emote (bubbles.js)
  if (!emotInfo || e.muerto) return false;
  let n = 0, t0 = 0, ph = 0;
  if (e.emote && ahora - e.emote.t0 < durEmote(e.emote)) ({ n, t0, ph } = e.emote);
  else {
    e.emote = null;
    if (e.oficio && (e.accionHasta || 0) > ahora) n = e.oficio;
    else for (const x of e.efectos || []) if (ESTADO_EMOTE[x.estado]) { n = ESTADO_EMOTE[x.estado]; break; }
  }
  // las de Mao Gu (tarjetas, dibujo 549..) van en shape/emot/phiz/NNN_k
  const k = ph ? (emotInfo.phiz || {})[ph] : n && emotInfo.cuadros[n];
  if (!k) return false;
  const cuadro = (Math.floor((ahora - t0) / 260) % k) + 1;
  const c = emotCuadro(ph ? `phiz:${String(ph).padStart(3, '0')}_${cuadro}` : `em${String(n).padStart(3, '0')}_${cuadro}`);
  if (!c) return false;
  ctx.drawImage(c.img, Math.round(px - c.meta.ancla_x), Math.round(y - c.meta.ancla_y));
  e.techoEmote = Math.round(y - c.meta.ancla_y) - 2;   // r41o
  return true;
}

function animar(n, ent, x, y, tinte = '') {
  if (typeof n !== 'number' || n <= 0) return false;
  animEfecto(n, tinte);          // empieza a cargar
  if (efectoFallo(n, tinte)) return false;
  const t = performance.now();
  anims.push({ n, id: ent && ent.id, x, y, t0: t, c0: t, tinte });
  return true;
}
// los efectos de los hechizos que tienen script (magic.so) los dibuja script_fx.js
FX.iniciar();
// r41: efectos de la biblioteca (MAO: 10.000.000 + n) no tienen magicNNN: van por la tira
const esVirtual = (n) => typeof n === 'number' && n >= 10000000;
const porScript = (n) => FX.listo && n > 0 && FX.tiene('magic' + String(n).padStart(3, '0'));
let raton = { x: 0, y: 0, sobre: null };
export const escena = { cam };
// Fable (casas, ui/house.js): clic en el mapa antes que lo demas y dibujo encima
// de todo (el mueble que se esta poniendo); devuelven true si se ocuparon.
export const ganchosEscena = { clic: [], arriba: [], derecho: [],   // r39h: derecho = clic derecho (la granja)
  // r41a: carteles = se dibujan encima de los nombres y barras de todos (los carteles de
  // puesto, ui/stalls_r40.js): f(ctx, ahora, wx, wy) con el raton en coordenadas del mundo;
  // encima = f(wx, wy) -> true si en ese punto hay algo de esa capa (no se camina ni se
  // marca al personaje de abajo)
  carteles: [], encima: [] };
const tapaCartel = (sx, sy) => ganchosEscena.encima.some((f) => f(sx + cam.x, sy + cam.y));
export const bajoRaton = () => raton.sobre;
// la casilla bajo el raton (los hechizos de suelo: Rush, Swiftness)
export const casillaRaton = () => ({ x: (raton.x + cam.x) / CASILLA, y: (raton.y + cam.y) / CASILLA });

// ------------------------------------------------------------------ entidades
function nueva(v) {
  const e = Object.assign(E.ents.get(v.id) || {}, v);
  e.capas = v.capas || e.capas || (v.sprite ? [v.sprite] : []);
  e.accion ||= 'wait';
  e.fase ??= Math.random() * 10;
  e.ruta ||= [];
  if (v.espiritu) { e.muerto = true; e.espiritu = true; accion(e, 'wait'); }
  else if (v.muerto) { e.muerto = true; accion(e, 'dead', Infinity); }
  else if (v.sentado) { e.sentado = true; accion(e, 'sit', Infinity); }
  E.ents.set(e.id, e);
  if (v.efectos) visBuffs(e);
  return e;
}
function accion(e, a, hasta) {
  if (e.accion !== a) e.tAccion = performance.now();
  e.accion = a;
  if (hasta !== undefined) e.accionHasta = hasta;
}
// El golpe normal usa la accion que trae el .spr del arma: el baston (杖,
// 20019) solo tiene att2, el arco y la gomera sht, el sable att. Con 'att' para
// todos, el baston de los magos y el arco no se veian al pegar.
function accionGolpe(e) { return 'att'; }
export function dirHacia(dx, dy) {
  if (!dx && !dy) return null;
  const idx = ((Math.round(Math.atan2(-dy, dx) / (Math.PI / 4)) % 8) + 8) % 8;
  return (idx + 1) % 8;
}
// un soldado / unidad del propio lado (campos de batalla, guerra de ciudades, DotA): no se le pega
const esAliado = (e) => e && e.tipo === 'monstruo' && e.bando != null && E.pvp && E.pvp.bando != null && e.bando === E.pvp.bando;
const esMonstruo = (e) => e && e.tipo === 'monstruo' && !esAliado(e);
// r38f: PvP (pvp.py). En zona de faccion se pega a los de otra faccion; en 'libre'
// a todos; en 'liga' (League War) a los de otra liga. El servidor lo vuelve a controlar.
al('pvp', (m) => { E.pvp = m; avisar(); });
al('jugador_bando', (m) => { const e = E.ents.get(m.id); if (e) e.bando = m.bando; });
const esEnemigo = (e) => {
  const z = E.pvp && E.pvp.zona;
  if (!z || !e || e.tipo !== 'jugador' || e.id === E.yo || e.muerto) return false;
  if (z === 'libre') return true;
  if (z === 'asedio') return [3, 4, 999].includes(e.bando) && [3, 4, 999].includes(E.pvp.bando) && e.bando !== E.pvp.bando;   // guerra de ciudades
  if (z === 'campo') return (e.bando === 1 || e.bando === 2) && (E.pvp.bando === 1 || E.pvp.bando === 2) && e.bando !== E.pvp.bando;   // Holy Battlefield
  if (z === 'dota') return (e.bando === 1 || e.bando === 2) && e.bando !== E.pvp.bando;                        // DotA: el otro equipo
  if (z === 'liga') return !!(e.liga_id && E.pvp.liga && e.liga_id !== E.pvp.liga);
  return e.nacion >= 1 && e.nacion <= 4 && E.pvp.nacion >= 1 && E.pvp.nacion <= 4 && e.nacion !== E.pvp.nacion;
};
// el tornado de los portales: 測試STATIC de server.obd (shape/stage/27/27-042-1U1..8)
const TORNADO = 0;   // MAO: el piso de salida (地板點 60037) es un objeto del servidor; se dibuja el brillo

let turnoMapa = 0;
al('mapa', async (m) => {
  E.ents.clear();
  E.objetivo = null;
  E.dialogo = null; E.tienda = null;
  E.yo = m.yo;
  E.cargando = true; avisar();
  // r37: pantalla de carga hasta que esten el suelo, los objetos y los
  // personajes que se ven (la escena los va pidiendo detras de la pantalla)
  let listo;
  conCarga(m.nombre || 'Loading…', new Promise((ok) => { listo = ok; }), { texto: 'Loading map…', precargar: precargarVista });
  // r41f: dos 'mapa' seguidos (teleports, portal y vuelta): si el primero termina de
  // cargar despues que el segundo, no pisa al mapa nuevo (se descarta y se suelta)
  const turno = ++turnoMapa;
  const info = await cargarMapa(m.id);
  listo();
  if (turno !== turnoMapa) { soltarMapa(info); return; }
  const previo = E.mapa;
  E.mapa = Object.assign(info, { id: m.id, nombre: m.nombre, portales: m.portales || [], musicaRuta: m.musica,
    estaticos: { ...(m.estaticos || {}) }, bloqueadas: new Set((m.barreras || []).map(([x, y]) => x + ',' + y)) });
  if (previo && previo !== info) soltarMapa(previo);   // r41f: corta sus reintentos y libera sus bloques
  prepararCasas(E.mapa, m.casas || []);
  E.mapa.ancho = info.ancho || m.ancho; E.mapa.alto = info.alto || m.alto;
  E.cargando = false;
  musicaMapa(m);                  // r40 audio: de noche la 2 en las capitales; music\39 si falta
  avisar();
});
al('entidades', (m) => { for (const v of m.lista) nueva(v); });
al('hechizos', (m) => { for (const h of m.lista || []) if (h.efecto > 0) animEfecto(h.efecto); });  // precarga
al('aparece', (m) => nueva(m.e));
al('desaparece', (m) => { E.ents.delete(m.id); FX.estados(m.id, []); if (E.objetivo === m.id) E.objetivo = null; });
al('apariencia', (m) => { const e = E.ents.get(m.id); if (e) { e.capas = m.capas; if (m.arma != null) e.arma = m.arma; if (m.snd !== undefined) e.snd = m.snd;
  e.escala = m.escala; e.pr = m.pr; e.pra = m.pra; } });
al('mueve', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  const ruta = m.ruta.map((p) => [p[0], p[1]]);
  // r40l: como el 0x0005 de Angel.exe (0x5ec88a..0x5eca2a): factor = lo que le
  // falta al cliente / lo que le falta al servidor. Mas de 2: salta; si no,
  // camina a speed x factor (0x4b18e0) y llega junto con el servidor, sin
  // tirones (el propio, que ya salio caminando al hacer clic, afloja un poco).
  // El exe salta al destino (tramo unico); con rutas de varios tramos se salta
  // a la posicion del servidor.
  const falta = (x, y) => { let d = 0; for (const [a, b] of ruta) { d += Math.hypot(a - x, b - y); x = a; y = b; } return d; };
  const ls = falta(m.x, m.y), lc = falta(e.x, e.y);
  let f = ls > 0.01 ? lc / ls : 1;
  if (f > 2) { e.x = m.x; e.y = m.y; f = 1; }
  e.mult = f;
  e.ruta = ruta;
  e.vel = m.vel;
  if (m.vp != null) e.vp = m.vp;
  if (!e.muerto || e.espiritu) accion(e, 'run');
});
al('vel', (m) => { const e = E.ents.get(m.id); if (e) { e.vel = m.vel; if (m.vp != null) e.vp = m.vp; } });   // r38f, r40l: vp
al('pos', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  e.ruta = []; e.mult = 1;
  if (Math.hypot(e.x - m.x, e.y - m.y) > 0.6) { e.x = m.x; e.y = m.y; }
  if ((!e.muerto || e.espiritu) && e.accion === 'run') accion(e, 'wait');
});
al('vida', (m) => { const e = E.ents.get(m.id); if (e) e.hp = m.hp; });
al('golpe', (m) => {
  const a = E.ents.get(m.src), b = E.ents.get(m.tgt);
  const ahora = performance.now();
  if (a && b && a !== b) {
    const d = dirHacia(b.x - a.x, b.y - a.y); if (d != null) a.dir = d;
    if (!a.ruta.length) { a.golpeN = (a.golpeN || 0) + 1; accion(a, 'att', ahora + 500); }
    // los sonidos del golpe normal (FUN_0043b510: chardef 攻擊音效1 / 擊中音效1; monster.xml snd_atk)
    if (!m.hz) {
      const dos = Math.random() < 0.5;
      if (a.tipo === 'jugador' && a.snd && a.snd[0]) sonar(`${a.snd[0]}_attack${dos ? '2' : ''}`);
      else if (a.tipo === 'monstruo' && a.snd && a.snd[0]) sonar(a.snd[0]);
      if (m.fallo) sonar('miss');
      else if (a.tipo === 'jugador' && a.snd && a.snd[1]) sonar(m.crit ? `${a.snd[1]}_critical` : `${a.snd[1]}_hit${dos ? '2' : ''}`);
    }
    // ataque de lejos de un monstruo: su proyectil del .obd
    if (!m.hz && a.pr && Math.hypot(b.x - a.x, b.y - a.y) > 1.5) FX.proyectil(a.pr, a.id, b.id, a.pra);
  }
  if (b) {
    if (m.hp != null) b.hp = m.hp;
    const mio = m.tgt === E.yo;
    textos.push({ x: b.x, y: b.y, t0: ahora, txt: m.fallo ? 'Miss' : String(m.dano),
      color: m.fallo ? '#d0d7e2' : mio ? '#ff6b6b' : m.crit ? '#ffb02e' : '#ffe680', grande: !!m.crit,
      fuente: m.fallo ? 'miss' : mio ? 'roja' : m.crit ? 'naranja' : 'blanca', estallido: !!m.crit && !m.fallo });
    if (!m.fallo && !b.muerto && b.id !== E.yo && !b.ruta.length) accion(b, 'hurt', ahora + 300);
    // el quejido del personaje que recibe (g001..g004 / b001..b004 por genero)
    if (!m.fallo && m.dano > 0 && b.tipo === 'jugador') sonar(`${b.genero === 'g' ? 'g' : 'b'}00${1 + Math.floor(Math.random() * 4)}`);
    // r40f: con script, magicNNN (si no lo corrio ya su 'lanza': FX.impacto); sin script, la tira
    // (magic000 esta vacio: sin 特效編號 o sin magicNNN el original no dibuja nada)
    if (m.hz && m.efecto && !m.periodico && !(porScript(m.efecto) ? FX.impacto(m.efecto, m.src, b.id, b.x, b.y, tinteHz(m.hz)) : (FX.listo && !esVirtual(m.efecto)) || animar(m.efecto, b, b.x, b.y, tinteHz(m.hz)))) efectos.push({ x: b.x, y: b.y, t0: ahora, tipo: 'golpe' });
  }
});
// el monstruo no toma el estado (los jefes: 免疫暈...)
al('inmune', (m) => {
  const b = E.ents.get(m.id); if (!b) return;
  textos.push({ x: b.x, y: b.y, t0: performance.now(), txt: 'Immune', color: '#d0d7e2', dy: 18 });
});
al('cura', (m) => {
  const b = E.ents.get(m.tgt); if (!b) return;
  if (m.hp != null) b.hp = m.hp;
  if (m.regen && !mostrarRegen()) return;      // r40 audio: regla regen_numeros del CMS
  // toda recuperacion se ve: HP con las cifras verdes, MP con las azules
  const t0 = performance.now();
  if (m.valor > 0) textos.push({ x: b.x, y: b.y, t0, txt: '+' + m.valor, color: '#7dffa1', fuente: 'verde' });
  if (m.mp > 0) textos.push({ x: b.x, y: b.y, t0, txt: '+' + m.mp, color: '#7dc8ff', fuente: 'azul', dy: m.valor > 0 ? 22 : 0 });
  if (m.regen || m.solo_mp) return;            // descanso o MP de un hechizo: solo los numeros
  if (!m.item && !verHechizo(m.src, m.tgt)) return;      // r40i: Options -> Display "Skill"
  // una pocion o comida (m.item): no hubo 'lanza', asi que su efecto (el 特效編號
  // del 常駐法術) se corre aca, con script (magic.so) o como animacion
  if (m.item && porScript(m.efecto) && FX.lanzar(m.efecto, b.id, b.id, b.x, b.y, 0)) return;
  if (m.item ? !animar(m.efecto, b, b.x, b.y) : !(porScript(m.efecto) ? FX.impacto(m.efecto, m.src, b.id, b.x, b.y, tinteHz(m.hz)) : (FX.listo && !esVirtual(m.efecto)) || animar(m.efecto, b, b.x, b.y, tinteHz(m.hz))))   // r40f
    efectos.push({ x: b.x, y: b.y, t0: performance.now(), tipo: 'cura' });
});
// r40i: Options -> Display "Skill" (wnd05 12051: 12052 Display All / 12053 Display
// oneself / 12054 Close All, sys.lua SkillEffect): los efectos de los hechizos
export function verHechizo(src, tgt) {
  const k = +((E.ajustes && E.ajustes.fxHechizos) || 0);
  return k === 0 || (k === 1 && (src === E.yo || tgt === E.yo));
}
al('lanza', (m) => {
  const a = E.ents.get(m.id), b = E.ents.get(m.tgt);
  if (!a) return;
  const ahora = performance.now();
  if (b && b !== a) { const d = dirHacia(b.x - a.x, b.y - a.y); if (d != null) a.dir = d; }
  else if (m.x != null) { const d = dirHacia(m.x - a.x, m.y - a.y); if (d != null) a.dir = d; }
  a.sentado = false;
  // 施法動作 -> 'cast' (el arma se guarda sola: su .spr no tiene cast); 攻擊動作 -> 'att'
  const acc = m.accion === 'att' ? accionGolpe(a) : m.accion === 'shoot' ? 'sht' : m.accion === 'cast' ? 'cast' : null;
  if (acc) accion(a, acc, ahora + Math.max(acc === 'cast' ? 300 : 600, m.ms || 0));
  // con script: castNNN (circulo y casteo de la rama) y magicNNN al soltar
  const tx = b ? b.x : m.x != null ? m.x : a.x, ty = b ? b.y : m.y != null ? m.y : a.y;
  if (!verHechizo(m.id, m.tgt)) {      // r40i: Skill = Display oneself / Close All
    if (m.id === E.yo && m.ms >= 300) { const h = (E.hechizos || []).find((x) => x.id === m.hechizo); E.casteo = { t0: ahora, ms: m.ms, nombre: h ? h.nombre : '' }; }
    return;
  }
  if (FX.lanzar(m.efecto, a.id, b ? b.id : 0, tx, ty, m.ms || 0, tinteHz(m.hz))) {
    if (m.id === E.yo && m.ms >= 300) { const h = (E.hechizos || []).find((x) => x.id === m.hechizo); E.casteo = { t0: ahora, ms: m.ms, nombre: h ? h.nombre : '' }; }
    return;
  }
  if (!FX.listo && m.circulo && m.ms) anims.push({ n: 'circulo', id: a.id, x: a.x, y: a.y, t0: ahora, c0: ahora, hasta: ahora + m.ms, bucle: true, debajo: true });
  if (m.id === E.yo && m.ms >= 300) { const h = (E.hechizos || []).find((x) => x.id === m.hechizo); E.casteo = { t0: ahora, ms: m.ms, nombre: h ? h.nombre : '' }; }
  // proyectil (射出型): viaja del lanzador al objetivo durante el 命中時間
  if (!FX.listo && m.proyectil && (b || m.x != null)) {     // r40f: sin script el original no dibuja nada (magic000 vacio)
    proyectiles.push({ de: a.id, a: b ? b.id : null, x: m.x, y: m.y, t0: ahora + (m.ms || 0), dur: Math.max(250, m.impacto_ms || 400) });
  }
});
// casteo cortado (el jugador hizo clic para moverse): se apagan el circulo, la
// barra y el proyectil que todavia no salio
al('cancela', (m) => {
  const a = E.ents.get(m.id); if (!a) return;
  const ahora = performance.now();
  FX.cancelar(a.id);
  for (let i = anims.length - 1; i >= 0; i--) if (anims[i].id === a.id && anims[i].n === 'circulo') anims.splice(i, 1);
  for (let i = proyectiles.length - 1; i >= 0; i--) if (proyectiles[i].de === a.id && proyectiles[i].t0 > ahora) proyectiles.splice(i, 1);
  if (a.accion === 'cast' || a.accion === 'att' || a.accion === 'sht') { a.accionHasta = 0; accion(a, a.ruta.length ? 'run' : 'wait'); }
  if (m.id === E.yo) { E.casteo = null; avisar(); }
});
al('efecto_suelo', (m) => { if (m.hz && !verHechizo(m.src, 0)) return; if (porScript(m.efecto) ? !FX.impacto(m.efecto, m.src || 0, 0, m.x, m.y, tinteHz(m.hz)) : (!FX.listo || esVirtual(m.efecto))) animar(m.efecto, null, m.x, m.y, tinteHz(m.hz)); });   // r40f
// recolectar o fabricar: golpea hacia el recurso o la estacion mientras dura
al('trabaja', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  const ahora = performance.now();
  if (m.dir != null) e.dir = m.dir;
  e.sentado = false;
  e.oficio = m.emote || 0;
  // montado, el robot golpea una y otra vez con su 'att' (su 'work' es un solo
  // cuadro, el brazo estirado: se quedaba trabado ahi); sin 'att', 'work'
  accion(e, 'att', ahora + m.ms);
  if (m.id === E.yo) E.casteo = { t0: ahora, ms: m.ms, nombre: m.nombre };
});
al('trabaja_fin', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  e.accionHasta = 0; e.oficio = 0; accion(e, e.ruta.length ? 'run' : 'wait');
  if (m.id === E.yo) { E.casteo = null; avisar(); }
});
al('sentado', (m) => { const e = E.ents.get(m.id); if (!e) return; e.sentado = m.si; accion(e, m.si ? 'sit' : 'wait', m.si ? Infinity : 0); if (!m.si) e.accionHasta = 0; });
al('efectos', (m) => { const e = E.ents.get(m.id); if (e) { e.efectos = m.lista; visBuffs(e); } if (m.id === E.yo) { E.efectos = m.lista.map((x) => ({ ...x, fin: performance.now() + x.resta * 1000 })); } });
// 顯示效果 de los buffs (bao.dat UpdateCharMagic 0x43c750): 1 status%03d (script) mientras dure, 2 un sprite sobre la
// cabeza, 3 / 4 el personaje parpadea / queda teñido del color RRGGBB (% decimal: 990000 = rojo); gana el primero.
// Options -> Display "Skill" (SkillEffect): 0 todos, 1 uno mismo y el equipo, 2 nadie (solo para los de script).
function visBuffs(e) {
  const l = (e.efectos || []).filter((b) => b.vis).sort((a, b) => a.hz - b.hz);
  const k = +((E.ajustes && E.ajustes.fxHechizos) || 0);
  const delEquipo = E.equipo && E.equipo.miembros && E.equipo.miembros.some((x) => x.id === e.id);
  const scripts = k === 0 || (k === 1 && (e.id === E.yo || delEquipo)) ? l.filter((b) => b.vis[0] === 1).map((b) => b.vis[1]) : [];
  FX.estados(e.id, scripts, l.filter((b) => b.vis[0] === 2).map((b) => b.vis[1]));
  const c = l.find((b) => b.vis[0] === 3 || b.vis[0] === 4);
  e.tinteVis = c ? { modo: c.vis[0], color: `rgb(${[10000, 100, 1].map((d) => Math.round((Math.floor(c.vis[1] / d) % 100) * 2.55)).join(',')})` } : null;
}
al('efecto', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  if (m.efecto === 'nivel' && FX.efecto('effect001', e.id)) return;     // effect.so: angeles y bandera
  // una habilidad sube de nivel: la misma animacion con la bandera azul (effect002,
  // common.obd 70 "LEVEL UP旗幟(技能)"); effect003 es la de rango (71, 階級)
  if (m.efecto === 'nivel_habilidad' && FX.efecto('effect002', e.id)) return;
  if (m.efecto === 'pocion') return;
  // los objetos (item.xml 特效編號: revivir 4, teleportar 5, Marker Stone 6, los tubos de amor 21...): effect.so
  if (typeof m.efecto === 'string' && /^effect\d+$/.test(m.efecto)) { FX.efecto(m.efecto, e.id); return; }          // el servidor manda 'cura' con el efecto de la pocion (hooks.py)
  if (m.hz && !verHechizo(m.src, m.id)) return;          // r40i: Options -> Display "Skill"
  if (typeof m.efecto === 'string' && m.efecto.startsWith('granja_')) {     // r39h: regar / abonar (shape/effect/crops)
    animEfecto(m.efecto); const t = performance.now(); anims.push({ n: m.efecto, id: e.id, x: e.x, y: e.y, t0: t, c0: t }); return;
  }
  if (porScript(m.efecto) && FX.impacto(m.efecto, m.src || e.id, e.id, e.x, e.y, tinteHz(m.hz))) return;   // r40f: magicNNN, no la tira
  if (m.hz && FX.listo && typeof m.efecto !== 'string' && !esVirtual(m.efecto)) return;      // r40f: hechizo sin script: el original nada (r41: salvo los de la biblioteca)
  if (animar(m.efecto, e, e.x, e.y, tinteHz(m.hz))) return;
  efectos.push({ x: e.x, y: e.y, t0: performance.now(), tipo: m.efecto === 'nivel' || m.efecto === 'nivel_habilidad' ? 'nivel' : m.efecto === 'pocion' ? 'cura' : 'apoyo', id: e.id });
});
al('muere', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  e.muerto = true; e.espiritu = false; e.ruta = []; accion(e, 'dead', Infinity);
  if (e.tipo === 'monstruo' && e.snd && e.snd[1]) sonar(e.snd[1]);       // monster.xml snd_die
  if (E.objetivo === m.id) E.objetivo = null;
  if (m.id === E.yo) { E.muerto = true; avisar(); }
});
// se levanta como espiritu (bata blanca, alas y halo: las capas las manda el
// servidor) y camina hasta Cupid o un totem
al('espiritu', (m) => {
  const e = E.ents.get(m.id); if (!e) return;
  e.espiritu = true; e.accionHasta = 0; accion(e, 'wait');
  if (m.capas) e.capas = m.capas;
});
al('muerte', (m) => { E.muerte = m.cuenta ? { ...m, hasta: Date.now() + m.cuenta * 1000 } : m; });
al('revivir_pedido', (m) => { E.revivirPedido = m; });

// ------------------------------------------------------------------ caminos (cliente)
const BLOQUEA = 1 | 2;   // el bit 16 no bloquea (ver el inspector del CMS)
export function libre(tx, ty) {
  const m = E.mapa;
  if (!m || tx < 0 || ty < 0 || tx >= m.ancho || ty >= m.alto) return false;
  if (m.bloqueadas && m.bloqueadas.has(tx + ',' + ty)) return false;   // columnas de luz de la etapa, cerradas
  return !m.paso || !(m.paso[ty * m.ancho + tx] & BLOQUEA);
}
// EVENT_ACT_CHANGE_STATICOBJ: el TAG pasa a ser otro objeto; 61000 (NULLSHP) = desaparece
// (las columnas de luz 光柱閘門 se apagan y la casilla queda libre)
const NULLSHP = 61000;
al('estatico', (m) => {
  if (!E.mapa) return;
  (E.mapa.estaticos || (E.mapa.estaticos = {}))[m.tag] = m.obj;
  for (const [x, y] of m.libres || []) E.mapa.bloqueadas && E.mapa.bloqueadas.delete(x + ',' + y);
  if (!E.mapa.bloqueadas) E.mapa.bloqueadas = new Set();
  for (const [x, y] of m.tapadas || []) E.mapa.bloqueadas.add(x + ',' + y);
});
function libreCercano(tx, ty, radio = 8) {
  if (libre(tx, ty)) return [tx, ty];
  for (let r = 1; r <= radio; r++) {
    let mejor = null, md = 1e9;
    for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
      if (Math.max(Math.abs(dx), Math.abs(dy)) !== r || !libre(tx + dx, ty + dy)) continue;
      const d = dx * dx + dy * dy; if (d < md) { md = d; mejor = [tx + dx, ty + dy]; }
    }
    if (mejor) return mejor;
  }
  return null;
}
// igual que world.linea_libre del servidor (si no, el servidor corta la ruta en validar_ruta y el personaje se queda
// a mitad de camino): round de Python (al par en .5), sin cortar esquinas en diagonal
const redondeo = (x) => { const r = Math.round(x); return Math.abs(x - Math.trunc(x)) === 0.5 ? 2 * Math.round(x / 2) : r; };
function lineaLibre(a, b) {
  const n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) * 2;
  let ant = [redondeo(a[0]), redondeo(a[1])];
  for (let k = 1; k <= n; k++) {
    const q = [redondeo(a[0] + (b[0] - a[0]) * k / n), redondeo(a[1] + (b[1] - a[1]) * k / n)];
    if (q[0] === ant[0] && q[1] === ant[1]) continue;
    if (!libre(q[0], q[1])) return false;
    if (q[0] !== ant[0] && q[1] !== ant[1] && (!libre(q[0], ant[1]) || !libre(ant[0], q[1]))) return false;
    ant = q;
  }
  return true;
}
function camino(a, b) {
  const m = E.mapa, W = m.ancho, N = W * m.alto, inicio = a[1] * W + a[0], fin = b[1] * W + b[0];
  const g = new Float32Array(N).fill(Infinity), de = new Int32Array(N).fill(-1), cerrado = new Uint8Array(N);
  const heap = [[0, inicio]]; g[inicio] = 0;
  const h = (i) => { const dx = Math.abs(i % W - b[0]), dy = Math.abs((i / W | 0) - b[1]); return Math.max(dx, dy) + 0.414 * Math.min(dx, dy); };
  const push = (x) => { heap.push(x); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
  const pop = () => { const r = heap[0], u = heap.pop(); if (heap.length) { heap[0] = u; let i = 0; for (;;) { const l = 2 * i + 1, d = l + 1; let k = i;
    if (l < heap.length && heap[l][0] < heap[k][0]) k = l; if (d < heap.length && heap[d][0] < heap[k][0]) k = d; if (k === i) break; [heap[k], heap[i]] = [heap[i], heap[k]]; i = k; } } return r; };
  // sin tope chico (antes 80000: en los mapas grandes un clic lejos no encontraba camino e iba en linea recta contra la
  // pared). Si no se llega (el clic cayo en una zona cerrada), se va a la casilla alcanzable mas cercana al destino.
  let pasos = 0, mejor = inicio, mh = h(inicio);
  while (heap.length && pasos++ < N) {
    const [, i] = pop();
    if (i === fin) break;
    if (cerrado[i]) continue; cerrado[i] = 1;
    const hi = h(i); if (hi < mh) { mh = hi; mejor = i; }
    const x = i % W, y = i / W | 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue;
      const nx = x + dx, ny = y + dy;
      if (!libre(nx, ny) || (dx && dy && (!libre(x + dx, y) || !libre(x, y + dy)))) continue;
      const j = ny * W + nx, ng = g[i] + (dx && dy ? 1.414 : 1);
      if (ng < g[j]) { g[j] = ng; de[j] = i; push([ng + h(j), j]); }
    }
  }
  let hasta = fin;
  if (de[fin] < 0 && fin !== inicio) { if (mejor === inicio) return null; hasta = mejor; }
  const out = [];
  for (let i = hasta; i !== inicio && i >= 0; i = de[i]) out.push([i % W, i / W | 0]);
  out.reverse();
  const tr = []; let ant = a, i = 0;
  while (i < out.length) {
    let j = out.length - 1;
    while (j > i && !lineaLibre(ant, out[j])) j--;
    tr.push(out[j]); ant = out[j]; i = j + 1;
  }
  return tr;
}
let esperaCasteo = 0;   // r41m
export function irA(tx, ty, sinMarca) {
  const yo = E.ents.get(E.yo); if (!yo || !E.mapa || (yo.muerto && !yo.espiritu)) return;
  // r41m: como Angel.exe 0x5b614d, casteando el clic para caminar espera al fin del
  // casteo (no lo corta); el servidor hace lo mismo (regla tiempo_mover_espera_casteo)
  const finCasteo = E.casteo ? E.casteo.t0 + (E.casteo.ms || 0) : 0;
  if (finCasteo > performance.now()) {
    clearTimeout(esperaCasteo);
    esperaCasteo = setTimeout(() => irA(tx, ty, sinMarca), finCasteo - performance.now() + 30);
    return;
  }
  let desde = [Math.round(yo.x), Math.round(yo.y)];
  const meta = libreCercano(Math.round(tx), Math.round(ty)); if (!meta) return;
  // parado en una casilla marcada (borde de una escalera, recien llegado): se
  // busca desde la libre mas cercana, y ese primer paso va al principio
  const inicio = libre(...desde) ? desde : libreCercano(...desde, 3);
  let ruta = E.mapa.paso && inicio ? camino(inicio, meta) : null;
  if (ruta && inicio !== desde) ruta.unshift(inicio);
  if (!ruta) ruta = [meta];
  if (!ruta.length) return;
  // la ruta entera (las vueltas alrededor de setos y paredes son muchos tramos;
  // con 12 se cortaba y el autowalk de las misiones se quedaba frenado)
  mandar({ t: 'mover', ruta: ruta.slice(0, 64) });
  // r38f: como Angel.exe, el personaje arranca en el acto (el 0x0004 lleva la
  // posicion del cliente); el 'mueve' del servidor despues confirma o corrige
  if (yo.vel > 0 && !yo.sentado) {
    yo.ruta = ruta.slice(0, 64).map((p) => [p[0], p[1]]); yo.mult = 1;
    if (!(yo.accionHasta && (yo.accion === 'cast' || yo.accion === 'att' || yo.accion === 'sht'))) accion(yo, 'run');
  }
  if (!sinMarca) marca = { x: meta[0], y: meta[1], t0: performance.now() };
  if (!destino || destino.x !== meta[0] || destino.y !== meta[1]) destino = { x: meta[0], y: meta[1], n: 0, mapa: E.mapa };
  return true;
}
// Si la caminata termina antes de llegar (el servidor recorto la ruta, un monstruo en el medio, la ruta de mas de 64
// tramos), se vuelve a pedir desde donde quedo: hasta 6 veces por destino.
let destino = null;
setInterval(() => {
  const yo = E.ents.get(E.yo);
  if (!destino || !yo || E.mapa !== destino.mapa || E.pantalla !== 'juego') { destino = null; return; }
  if (yo.ruta && yo.ruta.length) return;
  if (Math.hypot(yo.x - destino.x, yo.y - destino.y) <= 1.5 || destino.n >= 6 || yo.muerto || yo.sentado || E.objetivo) { destino = null; return; }
  destino.n++;
  const d = destino;
  irA(d.x, d.y, true);
  destino = d;
}, 450);
let marca = null;
const MARCA = ['c06_1', 'c06_2'].map((n) => {      // 6 定位圖示 (common.obd de MAO)
  const c = { img: new Image(), meta: null };
  c.img.src = `/api/cursor/${n}.png?v=3`;
  fetch(`/api/cursor/${n}.json?v=3`).then((r) => (r.ok ? r.json() : null)).then((m) => { c.meta = m; }).catch(() => {});
  return c;
});

// ------------------------------------------------------------------ mouse
const esCartelSalida = (e) => e.tipo === 'npc' && e.capas && e.capas.length === 1 && capaId(e.capas[0]) === 40099;
function entidadEn(px, py, opc = {}) {     // r40l: opc.yo / opc.muertos (apuntar hechizos de apoyo / revivir)
  const wx = px + cam.x, wy = py + cam.y;
  // los recursos (minerales, arboles, algas) tambien se cliquean para recolectar;
  // antes quedaban afuera y los artesanos no podian recolectar nada
  if (opc.muertos) {
    const t = [...E.ents.values()].filter((e) => e.caja && e.muerto && e.tipo === 'jugador' && e.id !== E.yo)
      .filter((e) => Math.hypot(wx - e.x * CASILLA, (wy - (e.y * CASILLA - 16)) * 1.4) < 40)
      .sort((a, b) => Math.hypot(wx - a.x * CASILLA, wy - a.y * CASILLA) - Math.hypot(wx - b.x * CASILLA, wy - b.y * CASILLA));
    return t[0] || null;
  }
  // los carteles de las salidas (40099 場景名稱指示) no se cliquean: estan encima del portal y se quedaban con el clic
  const lista = [...E.ents.values()].filter((e) => e.caja && (e.id !== E.yo || opc.yo) && !(e.muerto && e.tipo !== 'monstruo') && !esCartelSalida(e));
  const toca = (e) => {
    const c = e.caja, m = 10;
    if (wx >= c.x0 - m && wx <= c.x1 + m && wy >= c.y0 - m && wy <= c.y1 + m) return true;
    return Math.hypot(wx - e.x * CASILLA, (wy - (e.y * CASILLA - 16)) * 1.4) < 36;
  };
  const t = lista.filter(toca).filter((e) => !e.muerto);
  t.sort((a, b) => (a.tipo === 'recurso') - (b.tipo === 'recurso')
    || Math.hypot(wx - a.x * CASILLA, wy - a.y * CASILLA) - Math.hypot(wx - b.x * CASILLA, wy - b.y * CASILLA));
  return t[0] || null;
}
// el portal bajo el raton: la base (como el clic) o el tornado que se dibuja encima
function portalEn(sx, sy) {
  if (!E.mapa) return null;
  const tx = (sx + cam.x) / CASILLA, ty = (sy + cam.y) / CASILLA;
  return (E.mapa.portales || []).find((q) => Math.abs(q.x - tx) < 1.5 && ty > q.y - 3.5 && ty < q.y + 1.5) || null;
}
lienzo.addEventListener('mousemove', (ev) => {
  if (tapaCartel(ev.clientX, ev.clientY)) {          // r41a: sobre un cartel de puesto
    raton = { x: ev.clientX, y: ev.clientY, sobre: null };
    lienzo.style.cursor = `${CURSORES.comun}, pointer`;
    return;
  }
  raton = { x: ev.clientX, y: ev.clientY, sobre: entidadEn(ev.clientX, ev.clientY) };
  if (cursorContinuo()) return;                      // r41ax: 連續移動游標 (c19) mientras dura
  lienzo.style.cursor = !raton.sobre && !E.apuntando && portalEn(ev.clientX, ev.clientY)
    ? `${CURSORES.portal}, pointer` : cursorDe(raton.sobre);
});
lienzo.addEventListener('click', (ev) => {
  if (performance.now() < tragarHasta) { tragarHasta = 0; return; }   // r41ax: el clic que arranca / corta la caminata fija
  if (E.pantalla !== 'juego' || !E.mapa) return;
  if (E.rastreo) { E.rastreo = null; avisar(); }            // un clic propio corta el auto-tracking (moderno.js)
  const tx = (ev.clientX + cam.x) / CASILLA, ty = (ev.clientY + cam.y) / CASILLA;
  if (ganchosEscena.clic.some((f) => f(ev, ev.clientX + cam.x, ev.clientY + cam.y, entidadEn(ev.clientX, ev.clientY)))) return;
  if (E.apuntando) {
    // apuntando un hechizo: el clic sobre un monstruo (o un jugador, si es de
    // apoyo) lo deja como objetivo y lanza sobre el; en el suelo, los de area
    const h = E.apuntando;
    if (h.usar != null) {                     // un objeto que se usa sobre un monstruo (Poke Egg: item_use.py)
      const e = entidadEn(ev.clientX, ev.clientY);
      const vale = e && !e.muerto && (h.ataque ? esMonstruo(e) || esEnemigo(e) : e.tipo === 'jugador');
      if (vale) { E.apuntando = null; mandar({ t: 'usar_en', ranura: h.usar, objetivo: e.id }); } else aviso(h.ataque ? 'Click a monster.' : 'Click a player.', 'malo');
      return;
    }
    // r40l: modos 17..20 del original (ui/objective_r40.js): de apoyo se toca a un
    // jugador (uno mismo incluido) o una mascota; de revivir, a un jugador caido
    const k = claseObjetivo(h);
    const e = entidadEn(ev.clientX, ev.clientY, { yo: k === 'aliado', muertos: k === 'cadaver' });
    const m = alClicApuntando(h, e, tx, ty, contexto(E));
    if (m) {
      E.apuntando = null;
      if (e && m.objetivo != null) E.objetivo = e.id;
      avisar(); mandar(m);
      return;
    }
    // r40n (Franco): con un hechizo de objetivo listo, el clic en el suelo
    // camina (el cursor de apuntar sigue); solo una entidad que no sirve avisa
    if (!e) {
      const p = (E.mapa.portales || []).find((q) => Math.abs(q.x - tx) < 1.5 && Math.abs(q.y - ty) < 1.5);
      irA(p ? p.x : tx, p ? p.y : ty);
      return;
    }
    aviso(textoInvalido(h), 'malo');
    return;
  }
  const e = entidadEn(ev.clientX, ev.clientY);
  if (e) {
    E.objetivo = e.id;
    if (esMonstruo(e) || esEnemigo(e)) mandar({ t: 'atacar', id: e.id });
    else if (e.tipo === 'npc') mandar({ t: 'hablar', id: e.id });
    else if (e.tipo === 'recurso') mandar({ t: 'recolectar', id: e.id });
    avisar();
    return;
  }
  // r41ax (Franco): el clic en el suelo tambien suelta el objetivo (el servidor ya lo suelta al caminar)
  if (E.objetivo) { E.objetivo = null; avisar(); }
  const p = (E.mapa.portales || []).find((q) => Math.abs(q.x - tx) < 1.5 && Math.abs(q.y - ty) < 1.5);
  irA(p ? p.x : tx, p ? p.y : ty);
});
lienzo.addEventListener('contextmenu', (ev) => {
  ev.preventDefault();
  if (E.pantalla === 'juego' && ganchosEscena.derecho.some((f) => f(ev, entidadEn(ev.clientX, ev.clientY)))) return;
  E.apuntando = null; mandar({ t: 'parar' });
});

// r38 (Franco): mantener apretado el boton sobre el suelo sigue mandando la
// orden de moverse hacia donde esta el raton.
let sostenido = null;
// r41ax (Franco, "es parte del juego original"): sostener el clic mas de 3 s y soltar deja al
// personaje caminando hacia el raton (sin apretar) hasta el proximo clic, que solo la corta.
const CAMINATA_FIJA_MS = 3000;
let caminataFija = null, tragarHasta = 0;
export function cortarCaminataFija() {
  caminataFija = null;
  lienzo.classList.remove('caminata-fija-r41ax');
  if (raton && !sostenido) lienzo.style.cursor = cursorDe(raton.sobre);
}
// r41ax: common.obd 19 連續移動游標 ("cursor de movimiento continuo", c19_1 / c19_2, #14): sale
// cuando el clic sostenido pasa los 3 s y queda mientras dura la caminata fija
const listoParaFijar = () => !!(sostenido && performance.now() - sostenido.t0 >= CAMINATA_FIJA_MS);
let cuadroC19 = 0;
function cursorContinuo(avanzar = false) {
  if (!caminataFija && !listoParaFijar()) return false;
  if (avanzar) cuadroC19 = (cuadroC19 + 1) % 2;
  lienzo.style.cursor = `${cuadroC19 ? CURSORES.continuo2 : CURSORES.continuo}, move`;
  return true;
}
lienzo.addEventListener('mousedown', (ev) => {
  if (caminataFija) { cortarCaminataFija(); tragarHasta = performance.now() + 2000; ev.preventDefault(); return; }
  if (ev.button !== 0 || E.pantalla !== 'juego' || !E.mapa || entidadEn(ev.clientX, ev.clientY)) return;
  if (tapaCartel(ev.clientX, ev.clientY)) return;      // r41a: apretar un cartel de puesto no camina
  if (E.apuntando && (E.apuntando.usar != null || claseObjetivo(E.apuntando) === 'suelo')) return;   // r40n: con hechizo de objetivo tambien se camina sosteniendo
  sostenido = { t0: performance.now(), ultimo: null };
});
addEventListener('mouseup', () => {
  const eraSostenido = !!sostenido;
  if (sostenido && performance.now() - sostenido.t0 >= CAMINATA_FIJA_MS && E.pantalla === 'juego') {
    caminataFija = { ultimo: sostenido.ultimo, mapa: E.mapa };
    lienzo.classList.add('caminata-fija-r41ax');
    tragarHasta = performance.now() + 300;           // el clic de este soltar no hace nada mas
  }
  sostenido = null;
  if (eraSostenido && !caminataFija && raton) lienzo.style.cursor = cursorDe(raton.sobre);
});
setInterval(() => cursorContinuo(true), 233);       // los dos cuadros del c19 (#14 = 14/60 s)
addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && caminataFija) cortarCaminataFija(); });
setInterval(() => {
  if (caminataFija && (E.pantalla !== 'juego' || E.muerto || E.mapa !== caminataFija.mapa)) cortarCaminataFija();
  const seguir = sostenido || caminataFija;
  if (!seguir || !raton || (sostenido && performance.now() - sostenido.t0 < 300) || !E.mapa) return;
  const tx = Math.round((raton.x + cam.x) / CASILLA), ty = Math.round((raton.y + cam.y) / CASILLA);
  if (seguir.ultimo && seguir.ultimo[0] === tx && seguir.ultimo[1] === ty) return;
  seguir.ultimo = [tx, ty];
  irA(tx, ty);
}, 200);

// r38 (Franco): caminar con las flechas, en las ocho direcciones (dos flechas
// juntas = diagonal). Se pide un paso corto y se renueva mientras se apretan.
const FLECHAS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
const apretadas = new Set();
const escribiendo = () => { const a = document.activeElement; return a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA' || a.isContentEditable); };
addEventListener('keydown', (ev) => {
  if (!FLECHAS[ev.key] || escribiendo() || E.pantalla !== 'juego') return;
  ev.preventDefault();
  if (!apretadas.has(ev.key)) { apretadas.add(ev.key); pasoFlechas(); }
});
addEventListener('keyup', (ev) => { if (FLECHAS[ev.key]) apretadas.delete(ev.key); });
addEventListener('blur', () => apretadas.clear());
function pasoFlechas() {
  const yo = E.ents.get(E.yo);
  if (!apretadas.size || !yo || !E.mapa) return;
  let dx = 0, dy = 0;
  for (const k of apretadas) { dx += FLECHAS[k][0]; dy += FLECHAS[k][1]; }
  if (!dx && !dy) return;
  const n = 2;
  irA(Math.round(yo.x) + Math.sign(dx) * n, Math.round(yo.y) + Math.sign(dy) * n, true);
}
setInterval(pasoFlechas, 180);

// ------------------------------------------------------------------ dibujo
// ------------------------------------------------------------------ numeros y cursores del cliente
// shape/font/w016_01..10: '1'..'9','0' naranjas (critico, daño recibido),
// _11..20 blancos (daño hecho), _21 MISS, _22 el estallido del critico;
// e048..e057: la cifra verde chica (curaciones, se dibuja al doble).
const FUENTE = new Map();
function glifo(nombre) {
  let g = FUENTE.get(nombre);
  if (!g) { g = new Image(); g.src = `/api/font/${nombre}.png?v=3`; FUENTE.set(nombre, g); }
  return g.complete && g.naturalWidth ? g : null;
}
const W016 = (base, d) => `w016_${String(base + (d === '0' ? 9 : +d - 1)).padStart(2, '0')}`;
// las curaciones: las mismas cifras blancas del daño, pintadas de verde
// (Franco, 2026-10-04). Se multiplica el blanco por el color y el borde
// oscuro queda oscuro.
const TENIDOS = new Map();
function glifoTenido(nombre, color) {
  const k = nombre + color;
  let c = TENIDOS.get(k);
  if (c) return c;
  const i = glifo(nombre);
  if (!i) return null;
  c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight;
  const g = c.getContext('2d');
  g.drawImage(i, 0, 0);
  g.globalCompositeOperation = 'multiply'; g.fillStyle = color; g.fillRect(0, 0, c.width, c.height);
  g.globalCompositeOperation = 'destination-in'; g.drawImage(i, 0, 0);
  c.naturalWidth = c.width; c.naturalHeight = c.height;
  TENIDOS.set(k, c);
  return c;
}
const VERDE_CURA = '#5dff6e';
const AZUL_MP = '#5cb8ff';
// MAO: las cifras de daño son los juegos a00..a99 de shape/font (common.obd 數字6..12): a0x
// naranja, a1x verde, a2x blanco, a3x azul, a4x violeta, a8x rojo. Cual usa el cliente para que
// no se leyo de bao.dat (h): el daño hecho en blanco, el critico en naranja con la explosion
// (CriticalBao, w043_01), el recibido en rojo, la cura en verde y el MP en azul.
const SERIE = { blanca: 2, naranja: 0, roja: 8, verde: 1, azul: 3, violeta: 4 };
const CIFRA_MAO = (serie, d) => `a${serie}${d}`;
function numeroSprite(g, x, cx, cy) {
  let partes;
  if (x.fuente === 'miss') partes = [['w016_21', 1]];
  else partes = [...x.txt.replace('+', '')].filter((d) => d >= '0' && d <= '9')
    .map((d) => [CIFRA_MAO(SERIE[x.fuente] ?? 2, d), x.grande ? 1.25 : 1]);
  if (!partes.length) return false;
  const imgs = partes.map(([n, e]) => [glifo(n), e]);
  if (imgs.some(([i]) => !i)) return false;
  const total = imgs.reduce((a, [i, e]) => a + i.naturalWidth * e - e, 0);
  if (x.estallido) { const b = glifo('w043_01'); if (b) g.drawImage(b, cx - b.naturalWidth / 2, cy - b.naturalHeight / 2 - 8); }
  let px = cx - total / 2;
  for (const [i, e] of imgs) { g.drawImage(i, px, cy - i.naturalHeight * e, i.naturalWidth * e, i.naturalHeight * e); px += i.naturalWidth * e - e; }
  return true;
}
// cursores de shape/cursor (common.obd de MAO, dos cifras): c01 el comun, c14 sobre un monstruo, c12 hablar,
// c16 picar, c15 talar, c17 recolectar, c18 pescar, c30 apuntar un hechizo, c03 portal (傳送游標), c05 comercio,
// c13 usar / levantar, c19 caminata fija. Los animados los dibuja cursor.js.
const CURSOR = (n, x = 0, y = 0) => `url("/api/cursor/${n}.png?v=3") ${x} ${y}`;
const CURSORES = { comun: CURSOR('c01_1'), ataque: CURSOR('c14_1'), hablar: CURSOR('c12_1'), picar: CURSOR('c16_1'),
  talar: CURSOR('c15_1'), recolectar: CURSOR('c17_1'), pescar: CURSOR('c18_1'), apuntar: CURSOR('c30_1'),
  usar: CURSOR('c13_1'), portal: CURSOR('c03_1'),
  granja: CURSOR('c17_1'), granjaUsar: CURSOR('c13_1'), comercio: CURSOR('c05_1'),
  atrapar: CURSOR('c30_1'), noAtrapar: CURSOR('c11_1'),
  continuo: CURSOR('c19_1'), continuo2: CURSOR('c19_2') };
function cursorDe(e) {
  if (E.apuntando && E.apuntando.usar != null) {    // r40f: 抓寵游標 746/747 (c31, ancla 16,16): se puede o no atrapar
    const ok = e && !e.muerto && esMonstruo(e);
    return `${ok ? CURSORES.atrapar : CURSORES.noAtrapar}, crosshair`;
  }
  if (E.apuntando) return `${CURSORES.apuntar}, crosshair`;
  if (E.granjaUso) return `${CURSORES.granjaUsar}, crosshair`;
  if (E.comercioApunta) return `${CURSORES.comercio}, pointer`;   // r39i: Alt+T (common.obd 5 交易游標)
  if (e && e.tipo === 'parcela') return `${CURSORES.granja}, pointer`;
  if (!e) return `${CURSORES.comun}, default`;
  if (esMonstruo(e) || esEnemigo(e)) return `${CURSORES.ataque}, pointer`;
  if (e.clase === 'estacion') return `${CURSORES.usar}, pointer`;
  if (e.tipo === 'npc') return `${CURSORES.hablar}, pointer`;
  if (e.tipo === 'recurso') {
    const n = e.nombre || '';
    const c = /Mine|Ore|Rock|Crystal|Stone/i.test(n) ? 'picar' : /Poplar|Teak|Wood|Tree|Pine|Oak/i.test(n) ? 'talar'
      : /Fish|Alga|Shell|Shrimp/i.test(n) ? 'pescar' : 'recolectar';
    return `${CURSORES[c]}, pointer`;
  }
  return `${CURSORES.comun}, pointer`;
}

// La resolucion del lienzo: 1 pixel por pixel de pantalla CSS (el arte de MAO es de 1x y el navegador lo agranda sin
// suavizar: image-rendering pixelated) salvo con Options > HiDPI, que dibuja a devicePixelRatio (letras mas finas en
// pantallas Retina, 4 veces mas pixeles por cuadro).
export const factorLienzo = () => (E.ajustes.hidpi ? window.devicePixelRatio || 1 : 1);
function redimensionar() {
  const r = factorLienzo();
  lienzo.width = Math.round(innerWidth * r); lienzo.height = Math.round(innerHeight * r);
}
addEventListener('resize', redimensionar); redimensionar();

// SP_ATTRIB_ZBUFFER2 (setos en diagonal, escaleras): el objeto va en tiras de
// 32 px y cada una se ordena con la y de su linea de base (meta.zlinea); asi
// un personaje queda delante o detras segun de que lado de la diagonal esta.
function tiras(v) {
  const z = v.o.meta.zlinea;
  if (!z) return [{ objeto: v, yy: v.y }];
  const m = v.o.meta, ax = v.espejo ? m.ancho - m.ancla_x : m.ancla_x;
  const dx = v.ox - ax, y0 = v.y - (v.alto || 0) - m.ancla_y, out = [];
  for (let x = 0; x < m.ancho; x += CASILLA) {
    const x1 = Math.min(m.ancho, x + CASILLA), cx = (x + x1) / 2;
    const ix = v.espejo ? m.ancho - cx : cx;
    // base real de la tira (meta.zbase: el pixel opaco mas bajo cada 4
    // columnas); la recta zlinea queda para los objetos viejos en cache
    let base = -1;
    if (m.zbase) {
      const a = v.espejo ? m.ancho - x1 : x, b = v.espejo ? m.ancho - x : x1;
      for (let k = Math.floor(a / 4); k < Math.ceil(b / 4) && k < m.zbase.length; k++) base = Math.max(base, m.zbase[k]);
    }
    if (m.zbase && base < 0) continue;              // tira vacia
    out.push({ objeto: Object.assign({}, v, { tira: [dx + x, dx + x1] }), yy: y0 + (base >= 0 ? base : z[0] + z[1] * ix),
      pisa: v.pisa ? { x0: dx + x, x1: dx + x1, y0 } : null });
  }
  return out;
}

// Escaleras, puentes y pisos (pisa): ordenados en tiras con los otros objetos,
// pero un personaje parado sobre el dibujo (entre su borde de arriba y su
// linea de base) va despues de esa tira: no lo tapa el escalon en el que esta.
function sobreEscalera(orden) {
  const tiras = orden.filter((e) => e.pisa);
  if (!tiras.length) return;
  for (const e of orden) {
    if (e.objeto || e.fx || e.pisa) continue;
    const px = e.x * CASILLA, py = e.y * CASILLA;
    for (const t of tiras) {
      if (px >= t.pisa.x0 && px < t.pisa.x1 && py >= t.pisa.y0 && py < t.yy && t.yy + 0.5 > e.yy) e.yy = t.yy + 0.5;
    }
  }
}

// r37: pide de antemano lo que se va a ver alrededor del jugador (o de la
// camara de la vitrina): los objetos del mapa y los sprites de las entidades.
// La pantalla de carga lo llama seguido hasta que no quede nada bajando (asi
// no depende de que se dibujen cuadros: con la pestaña oculta no se dibuja).
export function precargarVista() {
  const juego = E.pantalla === 'juego';
  const m = juego ? E.mapa : VITRINA.mapa;
  if (!m) return;
  let cx, cy;
  const yo = juego && E.ents.get(E.yo);
  if (yo) { cx = yo.x * CASILLA; cy = yo.y * CASILLA; }
  else if (!juego && VITRINA.puntos && VITRINA.puntos.length) {
    const [px, py] = VITRINA.puntos[VITRINA.p] || VITRINA.puntos[0]; cx = px * CASILLA; cy = py * CASILLA;
  } else { cx = cam.x + innerWidth / 2; cy = cam.y + innerHeight / 2; }
  const x0 = cx - innerWidth / 2 - 1800, x1 = cx + innerWidth / 2 + 1800, y0 = cy - innerHeight / 2 - 1100, y1 = cy + innerHeight / 2 + 1700;
  for (const ob of m.objetos || []) if (ob.x >= x0 && ob.x <= x1 && ob.y >= y0 && ob.y <= y1) objeto(ob.seq);
  const ents = juego ? E.ents : VITRINA.ents;
  for (const e of ents.values()) {
    const px = e.x * CASILLA, py = e.y * CASILLA;
    if (px < x0 + 1400 || px > x1 - 1400 || py < y0 + 800 || py > y1 - 1400) continue;
    const forma = e.efectos && e.efectos.find((x) => x.forma);
    for (const c of forma ? [forma.forma] : e.capas || []) sprite(c, 'wait');
  }
}

function objetosVisibles(W, H, plano, solo) {
  const m = E.mapa, out = [];
  if (!m.objetos) return out;
  // margen grande: las casas miden 1800 px y su ancla puede quedar 1000 px por
  // debajo del techo o 650 por encima del frente (el recorte fino va abajo)
  const x0 = cam.x - 1800, x1 = cam.x + W + 1800, y0 = cam.y - 1100, y1 = cam.y + H + 1700;
  for (const ob of solo || m.objetos) {
    if ((!solo && ob.plano !== plano) || ob.x < x0 || ob.x > x1 || ob.y < y0 || ob.y > y1) continue;
    // casas: el interior se dibuja aparte (debajo de todos) y solo con el jugador adentro;
    // el exterior (con el techo) se desvanece mientras esta adentro
    const casa = !solo && m.casaDe && m.casaDe.get(ob);
    if (casa && (casa.tipo === 'adentro' || casa.casa.alfa <= 0.02)) continue;
    const cambio = ob.tag && m.estaticos ? m.estaticos[ob.tag] : undefined;
    if (cambio === NULLSHP || (ob.oculto && !cambio)) continue;     // las marcas ocultas solo se ven si un evento las cambia
    const o = objeto(cambio || ob.seq); if (!o) continue;
    const ax = ob.espejo ? o.meta.ancho - o.meta.ancla_x : o.meta.ancla_x;
    const dx = ob.x - ax, dy = ob.y - (ob.alto || 0) - o.meta.ancla_y;
    if (dx > cam.x + W || dx + o.meta.ancho < cam.x || dy > cam.y + H || dy + o.meta.alto < cam.y) continue;
    out.push({ o, dx, dy, y: ob.y, ox: ob.x, espejo: ob.espejo, alto: ob.alto, nube: ob.nube, luz: ob.luz, pisa: ob.pisa,
      alfa: casa ? casa.casa.alfa : undefined });
  }
  return out;
}

// ------------------------------------------------------------------ casas
// house.obd: cada casa son dos objetos, el de afuera (con el techo) y el de
// adentro. El servidor manda los pares (contenido.casas); aca se busca cada uno
// en los objetos del mapa y se mira si el jugador esta parado sobre el interior.
function prepararCasas(m, casas) {
  m.casas = casas.map((c) => ({ ...c, alfa: 1 }));
  m.casaDe = new Map();
  for (const c of m.casas) {
    for (const tipo of ['afuera', 'adentro']) {
      const [seq, x, y] = c[tipo];
      const ob = (m.objetos || []).find((o) => o.seq === seq && Math.abs(Math.floor(o.x / CASILLA) - x) <= 1
        && Math.abs(Math.floor(o.y / CASILLA) - y) <= 1);
      if (ob) { c['ob_' + tipo] = ob; m.casaDe.set(ob, { tipo, casa: c }); }
    }
  }
}
const MASCARAS = new Map();
function opacoEn(ob, px, py) {
  const o = objeto(ob.seq); if (!o) return false;
  let mk = MASCARAS.get(ob.seq);
  if (!mk) {
    const c = document.createElement('canvas'); c.width = o.meta.ancho; c.height = o.meta.alto;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(o.img, 0, 0);
    mk = { w: c.width, h: c.height, a: g.getImageData(0, 0, c.width, c.height).data };
    MASCARAS.set(ob.seq, mk);
  }
  const ax = o.meta.ancla_x, ay = o.meta.ancla_y;
  const u = Math.round(ob.espejo ? ob.x + (o.meta.ancho - ax) - px : px - (ob.x - ax));
  const v = Math.round(py - (ob.y - (ob.alto || 0) - ay));
  if (u < 0 || v < 0 || u >= mk.w || v >= mk.h) return false;
  return mk.a[(v * mk.w + u) * 4 + 3] > 20;
}
function actualizarCasas(dt) {
  const m = E.mapa, yo = E.ents.get(E.yo);
  if (!m || !m.casas || !yo) return;
  for (const c of m.casas) {
    const dentro = c.ob_adentro && c.ob_afuera && opacoEn(c.ob_adentro, yo.x * CASILLA, yo.y * CASILLA - 6);
    c.dentro = dentro;
    c.alfa = Math.max(0, Math.min(1, c.alfa + (dentro ? -dt : dt) * 4));
  }
}
// r37: lo que se ve mientras dura un efecto (magic.xml 魔法狀態): 閃X色 = el
// personaje titila de ese color; 暗灰色 (Tendril Entangle) se oscurece y
// 冰凍 queda celeste. Se redibuja la figura en un lienzo aparte, se pinta
// encima del color (solo donde hay figura) y se superpone.
const TINTE = { rojo: '#ff3b3b', amarillo: '#ffe14a', verde: '#55e05a', violeta: '#b45cff', blanco: '#ffffff',
  azul: '#4aa8ff', negro: '#000000', gris: '#2c2c2c', hielo: '#a8e6ff' };
const FIJO = { gris: 0.45, hielo: 0.45 };
let lienzoTinte = null;
function teñir(capas, e, ms, px, py, unaVez, tinte, ahora) {
  const c = e.caja, w = Math.ceil(c.x1 - c.x0), h = Math.ceil(c.y1 - c.y0);
  if (w <= 0 || h <= 0 || w > 1024 || h > 1024) return;
  if (!lienzoTinte) lienzoTinte = document.createElement('canvas');
  if (lienzoTinte.width < w) lienzoTinte.width = w;
  if (lienzoTinte.height < h) lienzoTinte.height = h;
  const g = lienzoTinte.getContext('2d');
  g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, lienzoTinte.width, lienzoTinte.height);
  g.imageSmoothingEnabled = false;
  g.translate(-c.x0, -c.y0);
  dibujarCapas(g, capas, accionVista(e), e.dir ?? 7, ms, px, py, unaVez, e.durRun);
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalCompositeOperation = 'source-atop';
  g.fillStyle = typeof tinte === 'object' ? tinte.color : TINTE[tinte] || '#ffffff'; g.fillRect(0, 0, w, h);
  g.globalCompositeOperation = 'source-over';
  const a = typeof tinte === 'object' ? tinte.alfa : FIJO[tinte] ?? (0.12 + 0.38 * (0.5 + 0.5 * Math.sin(ahora / 110)));
  ctx.save(); ctx.globalAlpha = a; ctx.drawImage(lienzoTinte, 0, 0, w, h, c.x0, c.y0, w, h); ctx.restore();
}
// r41a (Franco: "the stall signs should remain quiet, even if the character moves. Same
// with character name and life bar"): el nombre, la barra de vida, el cartel del puesto y
// el globo iban pegados a e.caja.y0, el borde de arriba del CUADRO de animacion que toca
// (cambia de alto de un cuadro a otro al caminar, respirar o sentarse), y a una x con
// decimales (el muneco se dibuja en Math.round). Ahora van a una altura fija por personaje
// sobre su posicion interpolada redondeada (e.techo): la de un cuadro fijo, medido aparte,
// de frente (dir 7): el primero de 'wait', o el ultimo de 'sit' / 'dead' si esta sentado o
// caido. Se vuelve a medir si cambian las capas, la forma, si se sienta o muere.
let MEDIDA = null;
function anclar(e, capas, py, forma) {
  if (!e.caja) return;
  const clave = `${e.sentado ? 1 : 0}${e.muerto ? 1 : 0}|${forma ? forma.forma : ''}|${JSON.stringify(capas)}`;
  if (e._altoClave !== clave || e._altoProv) {
    if (!MEDIDA) { const c = document.createElement('canvas'); c.width = c.height = 1; MEDIDA = c.getContext('2d'); }
    const acc = e.muerto && !e.espiritu ? 'dead' : e.sentado ? 'sit' : 'wait';
    // sin la hoja de 'sit' / 'dead' cargada, dibujarCapas cae a 'wait' (parado): esa medida
    // es provisoria y se rehace en cada cuadro hasta que llegue la hoja (un solo salto)
    // (lo mismo con cada capa: el pelo sin su 'sit' se dibuja parado y estira la caja; si
    // una hoja no existe, se sigue midiendo en cada cuadro: igual da siempre lo mismo)
    const cuerpo = capas.find((c) => typeof c !== 'object' || c.e === '裸體' || c.e === 0 || c.e === undefined);
    const falta = capas.some((c) => {
      if (c !== cuerpo && acc !== 'wait') {
        const a = acciones(capaId(c));
        if (!a) return true;
        if (!a.has(acc)) return false;              // esa capa no se sienta: dibujarCapas la saltea
      }
      return !sprite(c, acc);
    });
    const r = dibujarCapas(MEDIDA, capas, acc, 7, acc === 'wait' ? 0 : 1e9, 0, 0, acc !== 'wait', null);
    if (!r) { e.techo = null; return; }               // sin cargar todavia: se mide el cuadro siguiente
    e._altoClave = clave; e.alto = -r.y0; e._altoProv = falta;
    // r41ax (Migue: "my hp bar is so up" en la Kitsune): en una montura (座騎, no robot) el nombre y la
    // barra van sobre el JINETE (sus capas suben monta.h), no sobre la punta de la cola de la montura
    const monta = capas.find((c) => typeof c === 'object' && c.m);
    if (monta && (monta.l ?? (monta.ride ? 1 : 2)) === 1 && !forma) {
      const jinete = dibujarCapas(MEDIDA, capas.filter((c) => c !== monta), acc, 7, acc === 'wait' ? 0 : 1e9, 0, 0, acc !== 'wait', null);
      if (jinete) e.alto = Math.min(e.alto, -jinete.y0 + (monta.h || 0));
    }
  }
  e.techo = Math.round(py) - e.alto;
}
// el rectangulo del objeto cubre al personaje parado en (px, py)
const tapa = (v, px, py) => px > v.dx && px < v.dx + v.o.meta.ancho && py - 70 < v.dy + v.o.meta.alto && py > v.dy;
function avanzar(e, dt) {
  if (!e.ruta.length) return;
  let resto = (e.vel ?? 3) * (e.mult ?? 1) * dt;       // r40l: vel 0 = atado (antes 0 caia en 3); mult: el factor del 'mueve'
  while (e.ruta.length && resto > 0) {
    const [tx, ty] = e.ruta[0];
    const dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy);
    if (d > 0.01) { const nd = dirHacia(dx, dy); if (nd != null) e.dir = nd; }
    if (d <= resto) { e.x = tx; e.y = ty; resto -= d; e.ruta.shift(); } else { e.x += dx / d * resto; e.y += dy / d * resto; resto = 0; }
  }
  if (!e.ruta.length) { e.mult = 1; if (e.accion === 'run') accion(e, 'wait'); }
}
function suelo(W, H) {
  const m = E.mapa;
  ctx.fillStyle = '#0d1420'; ctx.fillRect(0, 0, W, H);
  if (!m.suelo) return;
  const t = BLOQUE * CASILLA;
  const bx0 = Math.max(0, Math.floor(cam.x / t)), by0 = Math.max(0, Math.floor(cam.y / t));
  const bx1 = Math.min(Math.ceil(m.ancho / BLOQUE) - 1, Math.floor((cam.x + W) / t));
  const by1 = Math.min(Math.ceil(m.alto / BLOQUE) - 1, Math.floor((cam.y + H) / t));
  for (let by = by0; by <= by1; by++) for (let bx = bx0; bx <= bx1; bx++) {
    ctx.drawImage(bloque(m, bx, by).c, Math.round(bx * t - cam.x), Math.round(by * t - cam.y));
  }
}
const COLOR_EFECTO = { golpe: '255,210,120', cura: '120,255,170', lanza: '140,200,255', apoyo: '255,240,150', nivel: '255,220,90' };

let ultimo = performance.now();
function cuadro(ahora) {
  requestAnimationFrame(cuadro);
  const dt = Math.min(0.1, (ahora - ultimo) / 1000); ultimo = ahora;
  const r = factorLienzo();
  if (lienzo.width !== Math.round(innerWidth * r)) redimensionar();
  const W = innerWidth, H = innerHeight;
  ctx.setTransform(r, 0, 0, r, 0, 0);
  // afuera del juego (entrar, elegir personaje): la vitrina, un mapa en vivo (showcase.js)
  const vit = E.pantalla !== 'juego' && VITRINA.mapa ? VITRINA : null;
  if (!vit && (E.pantalla !== 'juego' || !E.mapa)) { ctx.fillStyle = '#0d1420'; ctx.fillRect(0, 0, W, H); postproceso(lienzo); return; }
  const real = [E.mapa, E.ents];
  if (vit) { E.mapa = vit.mapa; E.ents = vit.ents; camaraVitrina(cam, dt, W, H, ahora); }
  try {
    pintar(ahora, dt, W, H);
  } finally {
    if (vit) { E.mapa = real[0]; E.ents = real[1]; }
  }
  if (vit && vit.velo > 0) {
    ctx.setTransform(r, 0, 0, r, 0, 0);
    ctx.fillStyle = `rgba(5,10,16,${vit.velo})`; ctx.fillRect(0, 0, W, H);
  }
  postproceso(lienzo);                 // Options > HD-2D (hd2d.js)
}
function pintar(ahora, dt, W, H) {
  const yo = E.ents.get(E.yo);
  for (const e of E.ents.values()) {
    avanzar(e, dt);
    if (e.accionHasta && ahora > e.accionHasta && !e.muerto) { e.accionHasta = 0; accion(e, e.ruta.length ? 'run' : e.sentado ? 'sit' : 'wait'); }
  }
  const mw = E.mapa.ancho * CASILLA, mh = E.mapa.alto * CASILLA;
  if (yo) {
    cam.x = Math.max(0, Math.min(mw - W, yo.x * CASILLA - W / 2));
    cam.y = Math.max(0, Math.min(mh - H, yo.y * CASILLA - H / 2));
    if (mw < W) cam.x = (mw - W) / 2; if (mh < H) cam.y = (mh - H) / 2;
  }
  actualizarCasas(dt);
  let tiembla = FX.avanzar(ahora);
  if (E.ajustes.terremoto === false) tiembla = { x: 0, y: 0 };      // r40i: Options -> Display "Earthquake" (12055)
  suelo(W, H);
  ctx.save(); ctx.translate(-Math.round(cam.x) + tiembla.x, -Math.round(cam.y) - tiembla.y);
  for (const v of objetosVisibles(W, H, 0)) dibujarObjeto(ctx, v, ahora);
  // el interior de la casa donde esta el jugador, debajo de los personajes
  for (const c of E.mapa.casas || []) {
    if (c.alfa < 1 && c.ob_adentro) for (const v of objetosVisibles(W, H, 1, [c.ob_adentro])) dibujarObjeto(ctx, v, ahora);
  }
  for (const o of FX.objetos('suelo')) FX.dibujar(ctx, o);
  dibujarAnims(ahora, true);
  // portales: el tornado del servidor (obd 60001, ocho cuadros); mientras carga, un remolino de luz
  // MAO: el portal se ve con el objeto del mapa que esta en esa casilla (地板點 60037, alas y
  // remolino); el anillo azul de AO que se dibujaba aca encima no va
  const tornado = TORNADO ? objeto(TORNADO) : null;
  if (marca) {
    // r38: la marca del original al hacer click en el suelo (wnd04 23052-23054:
    // "按左鍵點選你要移動的地方，就會出現右邊的圖樣" = shape/cursor/c6_1, c6_2).
    // Queda mientras se camina hasta ahi (tope 4 s).
    const yo = E.ents.get(E.yo);
    const llego = yo && Math.abs(yo.x - marca.x) < 0.6 && Math.abs(yo.y - marca.y) < 0.6;
    if ((llego && ahora - marca.t0 > 300) || ahora - marca.t0 > 4000) marca = null;
    else {
      // r40g: el ahora del cuadro puede ser anterior al t0 del clic (performance.now()): indice -1 -> c undefined
      const c = MARCA[Math.floor(Math.max(0, ahora - marca.t0) / 160) % MARCA.length];
      if (c.img.complete && c.img.naturalWidth) {
        const m = c.meta || { ancla_x: c.img.naturalWidth / 2, ancla_y: c.img.naturalHeight / 2 };
        ctx.drawImage(c.img, Math.round(marca.x * CASILLA - m.ancla_x), Math.round(marca.y * CASILLA - m.ancla_y));
      }
    }
  }
  const portales = tornado ? (E.mapa.portales || []).filter((p) => p.x * CASILLA > cam.x - 120 && p.x * CASILLA < cam.x + W + 120
    && p.y * CASILLA > cam.y - 60 && p.y * CASILLA < cam.y + H + 160)
    .map((p) => ({ objeto: { o: tornado, ox: p.x * CASILLA, y: p.y * CASILLA, alfa: 0.9 }, yy: p.y * CASILLA })) : [];
  const orden = [...E.ents.values(), ...portales, ...objetosVisibles(W, H, 1).flatMap(tiras),
    ...FX.objetos('normal').map((o) => ({ fx: o, yy: o.y }))]
    .map((e) => (e.objeto || e.fx ? e : Object.assign(e, { yy: (e.y + (e.agua ? 4 : 0)) * CASILLA })));
  sobreEscalera(orden);
  orden.sort((a, b) => a.yy - b.yy);
  const carteles = [];
  // lo que se dibujo despues de cada personaje: si lo tapa, al final se lo
  // vuelve a dibujar translucido encima (se ve a traves de arboles y paredes)
  const tapas = [], dibujados = [];
  let n = 0;
  for (const e of orden) {
    n++;
    if (e.fx) { FX.dibujar(ctx, e.fx); continue; }
    if (e.objeto) {
      const v = e.objeto;
      // nubes: translucidas, y casi transparentes si tapan al jugador
      if (v.nube) v.alfa = yo && tapa(v, yo.x * CASILLA, yo.y * CASILLA) ? 0.35 : 1;   // opacas, como en el radar
      dibujarObjeto(ctx, v, ahora);
      if (!v.nube && !v.luz && v.o && v.o.meta) {
        const m = v.o.meta, [zx, zy] = m.zoom || [1, 1];
        const ax = (v.espejo ? m.ancho - m.ancla_x : m.ancla_x) * zx, y0 = v.y - (v.alto || 0) - m.ancla_y * zy;
        let x0 = v.ox - ax, x1 = x0 + m.ancho * zx;
        if (v.tira) { x0 = Math.max(x0, v.tira[0]); x1 = Math.min(x1, v.tira[1]); }
        tapas.push({ n, x0, x1, y0, y1: y0 + m.alto * zy });
      }
      continue;
    }
    const px = e.x * CASILLA, py = e.y * CASILLA;
    if (px < cam.x - 200 || px > cam.x + W + 200 || py < cam.y - 100 || py > cam.y + H + 250) { e.caja = null; continue; }
    e.techo = null;                                   // r41a: la altura fija (anclar) solo para los munecos
    // r40n: los jugadores llevan UNA sombra, la del exe (shadow00, vista_r40j.sombra); este
    // ovalo (nuestro, no del original) queda para el resto y para el transformado
    if (e.tipo !== 'recurso' && !e.oculto && (e.tipo !== 'jugador' || (e.efectos && e.efectos.some((x) => x.forma)))) {
      ctx.fillStyle = 'rgba(0,0,0,.22)'; ctx.beginPath(); ctx.ellipse(px, py, 15, 6, 0, 0, 7); ctx.fill();
    }
    if (E.objetivo === e.id) {
      ctx.strokeStyle = esMonstruo(e) ? '#ff5d5d' : '#f2c14e'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.ellipse(px, py, 22, 9, 0, 0, 7); ctx.stroke();
    }
    if (e.tipo === 'parcela') {   // r39h: la granja de la liga (farm.py): la planta; la tierra va en el suelo
      const o = e.dibujo && objeto(e.dibujo);
      if (o) {
        const dx = px - o.meta.ancla_x, dy = py - o.meta.ancla_y;
        dibujarObjeto(ctx, { o, dx, dy, ox: px, y: py }, ahora);
        e.caja = { x0: dx, y0: dy, x1: dx + o.meta.ancho, y1: dy + o.meta.alto };
      } else e.caja = { x0: px - 14, y0: py - 10, x1: px + 14, y1: py + 10 };
      if (e.nombre) carteles.push(e);
      continue;
    }
    if (e.tipo === 'casa') {      // Fable: la casa puesta en el campo (su objeto del .obd)
      const o = objeto(e.modelo);
      if (o) {
        const dx = px - o.meta.ancla_x, dy = py - o.meta.ancla_y;
        dibujarObjeto(ctx, { o, dx, dy, ox: px, y: py }, ahora);
        e.caja = { x0: dx, y0: dy, x1: dx + o.meta.ancho, y1: dy + o.meta.alto };
      } else e.caja = { x0: px - 40, y0: py - 90, x1: px + 40, y1: py };
      carteles.push(e);
      continue;
    }
    if (e.dibujo) {               // r38f: el totem de la Totem War (objeto del .obd segun la faccion de la liga)
      const o = objeto(e.dibujo);
      if (o) {
        const dx = px - o.meta.ancla_x, dy = py - o.meta.ancla_y;
        dibujarObjeto(ctx, { o, dx, dy, ox: px, y: py }, ahora);
        e.caja = { x0: dx, y0: dy, x1: dx + o.meta.ancho, y1: dy + o.meta.alto };
      } else e.caja = { x0: px - 20, y0: py - 80, x1: px + 20, y1: py };
      carteles.push(e);
      continue;
    }
    if (e.grafico) {              // los totems: el dibujo ya es la estatua del mapa
      // (光明雕像... de server.obd, la misma imagen): aca solo la caja para el
      // clic y el nombre. Dibujarlo tambien lo duplicaba corrido unos pixeles.
      const o = objeto(e.grafico);
      if (o) {
        e.caja = { x0: px - o.meta.ancla_x, y0: py - o.meta.ancla_y, x1: px - o.meta.ancla_x + o.meta.ancho, y1: py - o.meta.ancla_y + o.meta.alto };
      } else e.caja = { x0: px - 16, y0: py - 56, x1: px + 16, y1: py };
      carteles.push(e);
      continue;
    }
    if (e.oculto) {               // SP_ATTRIB_HIDE: totems, carteles de casas, marcadores
      e.caja = e.tipo === 'npc' ? { x0: px - 16, y0: py - 56, x1: px + 16, y1: py } : null;
      if (e.caja) carteles.push(e);
      continue;
    }
    const unaVez = e.accion === 'dead';
    const ms = (e.accion === 'wait' || e.accion === 'run') ? ahora + e.fase * 1000 : ahora - (e.tAccion || ahora);
    // r37: 變身型 (Wolf Shift, muñecos de transformacion): se dibuja el sprite de la forma
    const forma = e.efectos && e.efectos.find((x) => x.forma);
    const capas = forma ? [forma.forma] : capasVista(e);                // r40j: Paper Doll / No Headgear
    if (!forma) sombra(ctx, e, px, py);                                   // r40j: Options -> Shadow
    // r40l: los personajes caminan con el ritmo de su speed (Angel.exe 0x4b3aa0, cuerpo y montura)
    e.durRun = e.tipo === 'jugador' && e.accion === 'run' ? msCuadroCorrer(e.vp ?? Math.round((e.vel ?? 4.0625) * 32))   /* r40n: 130 px/s */ : null;
    // r41ax: en sigilo (Sneak 潛行 / Stealth 隱身: estado 'invisible') se ve translucido
    const sigilo = e.efectos && e.efectos.some((x) => x.estado === 'invisible');
    if (sigilo) { ctx.save(); ctx.globalAlpha = e.id === E.yo ? 0.45 : 0.25; }
    const k = e.escala && e.escala !== 1 ? e.escala : 0;             // el heroe del DotA (比例 de hero.xml)
    if (k) { ctx.save(); ctx.translate(px, py); ctx.scale(k, k); ctx.translate(-px, -py); }
    e.caja = capas.length ? dibujarCapas(ctx, capas, accionVista(e), e.dir ?? 7, ms, px, py, unaVez, e.durRun) : null;
    if (k) {
      ctx.restore();
      if (e.caja) e.caja = { x0: px + (e.caja.x0 - px) * k, y0: py + (e.caja.y0 - py) * k, x1: px + (e.caja.x1 - px) * k, y1: py + (e.caja.y1 - py) * k };
    }
    if (sigilo) ctx.restore();
    const tinte = e.caja && e.efectos && (e.efectos.find((x) => x.tinte) || {}).tinte;
    if (tinte) teñir(capas, e, ms, px, py, unaVez, tinte, ahora);
    else if (e.caja && e.tinteVis) {
      // 自體變色: tinte fijo; 自體閃爍: dos destellos de 25 cuadros cada 100 (60 por segundo; bao.dat 0x432e83)
      const f = Math.floor(ahora / (1000 / 60)) % 100;
      if (e.tinteVis.modo === 4 || (f >= 25 && f < 50) || f >= 75) teñir(capas, e, ms, px, py, unaVez, { color: e.tinteVis.color, alfa: 0.45 }, ahora);
    }
    anclar(e, capas, py, forma);                      // r41a: nombre, barra, cartel y globo quietos
    if (e.caja) dibujados.push({ e, n, ms, px, py, unaVez, capas });
    if (!e.caja && e.capas.length === 1 && spriteFallo(e.capas[0])) {
      // sin .spr (solo el .shp del .obd): se dibuja como objeto. El 場景名稱指示 (40099, la bolita de luz con el
      // nombre de cada salida: "Market", "Portal") viene con b (SP_ATTRIB_WHITELIGHT): sumando
      const o = objeto(capaId(e.capas[0]));
      if (o) {
        const dx = px - (e.espejo ? o.meta.ancho - o.meta.ancla_x : o.meta.ancla_x), dy = py - o.meta.ancla_y;
        dibujarObjeto(ctx, { o, dx, dy, ox: px, y: py, espejo: !!e.espejo, luz: typeof e.capas[0] === 'object' && e.capas[0].b ? 1 : 0 }, ahora);
        e.caja = { x0: dx, y0: dy, x1: dx + o.meta.ancho, y1: dy + o.meta.alto };
      }
    }
    if (!e.caja && e.tipo !== 'recurso') {
      // mientras el sprite baja (el servidor lo arma del cliente la primera vez) no se dibuja nada: antes salia un
      // recuadro de color por cada monstruo / NPC / portal. El recuadro queda solo si el sprite no existe.
      if (e.capas.length && e.capas.every((c) => spriteFallo(c))) {
        ctx.fillStyle = esMonstruo(e) ? '#e0464e' : '#5ccf8b'; ctx.fillRect(px - 8, py - 40, 16, 40);
      }
      e.caja = { x0: px - 12, y0: py - 44, x1: px + 12, y1: py };
    }
    if (e.caja) carteles.push(e);
  }
  // personajes tapados por un objeto dibujado despues: translucidos encima
  for (const d of dibujados) {
    const c = d.e.caja;
    if (!c || !tapas.some((t) => t.n > d.n && t.x0 < c.x1 && t.x1 > c.x0 && t.y0 < c.y1 && t.y1 > c.y0)) continue;
    ctx.save(); ctx.globalAlpha = 0.45;
    dibujarCapas(ctx, d.capas || d.e.capas, accionVista(d.e), d.e.dir ?? 7, d.ms, d.px, d.py, d.unaVez, d.e.durRun);
    ctx.restore();
  }
  // efectos
  for (let i = efectos.length - 1; i >= 0; i--) {
    const f = efectos[i], dur = f.dur || (f.tipo === 'nivel' ? 1600 : 700), k = (ahora - f.t0) / dur;
    if (k >= 1) { efectos.splice(i, 1); continue; }
    const ent = f.id && E.ents.get(f.id);
    const x = (ent ? ent.x : f.x) * CASILLA, y = (ent ? ent.y : f.y) * CASILLA;
    const col = COLOR_EFECTO[f.tipo] || COLOR_EFECTO.apoyo;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(x, y - 30, 2, x, y - 30, 40 + k * 30);
    g.addColorStop(0, `rgba(${col},${0.55 * (1 - k)})`); g.addColorStop(1, `rgba(${col},0)`);
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y - 30, 70, 0, 7); ctx.fill();
    ctx.strokeStyle = `rgba(${col},${1 - k})`; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.ellipse(x, y, 10 + k * 34, 4 + k * 13, 0, 0, 7); ctx.stroke();
    ctx.restore();
  }
  dibujarAnims(ahora, false);
  for (const o of FX.objetos('arriba')) FX.dibujar(ctx, o);
  for (const f of ganchosEscena.arriba) f(ctx, ahora, raton);
  for (let i = proyectiles.length - 1; i >= 0; i--) {
    const p = proyectiles[i], k = (ahora - p.t0) / p.dur;
    if (k < 0) continue;
    if (k >= 1) { proyectiles.splice(i, 1); continue; }
    const a = E.ents.get(p.de), b = p.a && E.ents.get(p.a); if (!a) { proyectiles.splice(i, 1); continue; }
    const tx = b ? b.x : p.x, ty = b ? b.y : p.y;
    const x = (a.x + (tx - a.x) * k) * CASILLA, y = (a.y + (ty - a.y) * k) * CASILLA - 40;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const gr = ctx.createRadialGradient(x, y, 1, x, y, 16);
    gr.addColorStop(0, 'rgba(255,255,255,.95)'); gr.addColorStop(0.4, 'rgba(140,200,255,.7)'); gr.addColorStop(1, 'rgba(80,140,255,0)');
    ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(x, y, 16, 0, 7); ctx.fill(); ctx.restore();
  }
  pintarAmbiente(ctx, cam, W, H, ahora);          // dia y noche (ambience.js)
  if (E.ajustes.clima !== false) pintarClima(ctx, cam, W, H, ahora);   // lluvia, nieve, petalos (stage.xml 天氣); r40i: Weather Open/Close (12037)
  // nombres y barras
  ctx.textAlign = 'center';
  for (const e of carteles) {
    // r41a: x redondeada como el muneco y la altura fija de anclar() (no el cuadro que toca)
    const px = Math.round(e.x * CASILLA), top = e.techo != null ? e.techo : Math.round(e.caja.y0);
    e.techoEtiquetas = top - 6;                      // r41a: lo mas alto que se escribe (cartel y globo van encima)
    const marcado = E.objetivo === e.id || (raton.sobre && raton.sobre.id === e.id);
    const mostrar = e.tipo === 'npc' || e.tipo === 'jugador' || e.tipo === 'invocacion' || e.tipo === 'casa' || marcado || (esMonstruo(e) && e.hp < 100 && !e.muerto);
    const conNombre = !!(e.nombre && mostrar && E.ajustes.nombres !== false && E.pantalla === 'juego');   // en la vitrina, sin nombres
    // r41h: el emote va encima de la placa entera (titulo, liga y 封號 incluidos)
    const modoR41h = +(E.ajustes.nombreModo || 0);
    const extraR41h = conNombre && e.tipo === 'jugador' ? (modoR41h >= 1 && e.titulo ? 1 : 0) + (modoR41h >= 2 && e.liga ? 1 : 0) + (e.corona ? 1 : 0) : 0;
    dibujarEmote(e, px, top - (conNombre ? 24 : 8) - extraR41h * 14 - (e.insigniaAlto || 0), ahora);   // r41au: + el Badge (ui/badge_head_r41au.js)
    if (conNombre) {
      ctx.font = '600 12px "Segoe UI", system-ui, sans-serif';
      const companero = e.tipo === 'jugador' && E.equipo && E.equipo.miembros && E.equipo.miembros.some((x) => !x.yo && x.id === e.id && x.aqui);
      const color = e.id === E.yo ? '#ffffff' : companero ? '#ffb057' : esMonstruo(e) || esEnemigo(e) ? '#ffc0c0' : e.tipo === 'npc' ? '#a8f3ff' : e.tipo === 'invocacion' ? '#e0b8ff' : e.tipo === 'casa' ? '#ffe9a0' : '#d8ffd8';
      const etiqueta = esMonstruo(e) && e.nivel ? `${e.nombre}  Lv${e.nivel}` : e.tipo === 'casa' ? `Lv${e.nivel}  ${e.titulo || e.nombre}` : e.nombre;
      // r41h: la placa del original (wnd04 13004/13005/13006, 玩家資訊): una, dos o tres lineas de
      // arriba abajo 13007 Name / 13008 Title (玩家稱號, el que se escribe en la ficha) / 13009 Guild,
      // segun Set ITF "Word Info" (12089 Name / 12090 Name+Title / 12091 Name+Title+League; sys.lua
      // ShowCharWords, por defecto 0), todas del mismo color (fcolor 512). El 封號 de los logros
      // (crown.xml) va encima en su propia ventana (13015/13016 WND_CLASS_CROWN) y se oculta aparte
      // (game.noeqcrown = Set ITF, ocultar_titulo: el servidor ya no manda e.corona).
      // La linea de abajo queda donde iba el nombre (top - 8): anclaje fijo de r41a.
      const palabras = +(E.ajustes.nombreModo || 0), jug = e.tipo === 'jugador';
      const lineas = [[etiqueta, color]];
      if (jug && palabras >= 1 && e.titulo) lineas.push([e.titulo, color]);
      if (jug && palabras >= 2 && e.liga) lineas.push([`<${e.liga}>`, '#ffd77a', e.glogo]);   // r38e: el color de la liga
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,.75)';
      const yNombre = top - 8 - (lineas.length - 1) * 14;
      lineas.forEach(([t, col, logo], i) => {
        const yl = yNombre + i * 14;
        ctx.strokeText(t, px, yl); ctx.fillStyle = col; ctx.fillText(t, px, yl);
        const im = logo ? imgLogo(logo) : null;            // el emblema del gremio a la izquierda de la linea (S->C 4 +0x300)
        if (im && im.complete && im.naturalWidth) ctx.drawImage(im, px - ctx.measureText(t).width / 2 - 16, yl - 11, 14, 14);
      });
      imagenNombre(ctx, e, px, yNombre, ctx.measureText(etiqueta).width);   // r40j: Set ITF -> Image Info (12084)
      e.techoEtiquetas = yNombre - 12;
      if (jug && e.corona) {                           // r39d: el titulo (crown.xml) arriba de todo
        const yt = yNombre - 14;
        ctx.strokeText(e.corona.t, px, yt);
        ctx.fillStyle = { 1: '#f0f0f0', 2: '#7dd3ff', 3: '#c58cff', 4: '#ffb347', 5: '#ff6b6b' }[e.corona.v] || '#fff';
        ctx.fillText(e.corona.t, px, yt);
        e.techoEtiquetas = yt - 12;
      }
    }
    if ((esMonstruo(e) || e.tipo === 'jugador' || e.tipo === 'invocacion') && e.hp != null && !e.muerto && (marcado || e.hp < 100 || e.id === E.yo)) {
      ctx.fillStyle = 'rgba(0,0,0,.6)'; ctx.fillRect(px - 21, top - 4, 42, 5);
      ctx.fillStyle = e.id === E.yo ? '#5be37d' : '#ff4d4d'; ctx.fillRect(px - 20, top - 3, 40 * e.hp / 100, 3);
    }
  }
  for (let i = textos.length - 1; i >= 0; i--) {
    const x = textos[i], k = (ahora - x.t0) / 1000;
    if (k >= 1) { textos.splice(i, 1); continue; }
    ctx.globalAlpha = 1 - k * k;
    const yy = x.y * CASILLA - 70 - k * 46 + (x.dy || 0);
    if (x.fuente && numeroSprite(ctx, x, x.x * CASILLA, yy)) continue;
    ctx.font = `800 ${x.grande ? 22 : 17}px "Segoe UI", system-ui, sans-serif`;
    ctx.lineWidth = 4; ctx.strokeStyle = '#1b0d00'; ctx.strokeText(x.txt, x.x * CASILLA, yy);
    ctx.fillStyle = x.color; ctx.fillText(x.txt, x.x * CASILLA, yy);
  }
  ctx.globalAlpha = 1;
  // r41a: los carteles de los puestos, encima de todos los personajes, nombres y barras
  // (ui/stalls_r40.js); cada uno puede subir e.techoGlobo para que el globo vaya arriba
  for (const e of carteles) e.techoGlobo = e.techoEtiquetas;
  for (const f of ganchosEscena.carteles) f(ctx, ahora, raton.x + cam.x, raton.y + cam.y, carteles);
  dibujarBurbujas(ctx, carteles, ahora);           // globos de chat (bubbles.js)
  ctx.restore();
}
requestAnimationFrame(cuadro);
export { accion };

// ---- la vitrina (showcase.js): el mapa y sus cosas, sin servidor de por medio
export async function mapaVitrina(id, d) {
  const info = await cargarMapa(id);
  const mapa = Object.assign(info, { id, nombre: d.nombre, portales: d.portales || [] });
  prepararCasas(mapa, []);
  mapa.ancho = info.ancho || d.ancho; mapa.alto = info.alto || d.alto;
  return mapa;
}
export function entsVitrina(lista) {
  const real = E.ents, m = new Map();
  E.ents = m;
  try { for (const v of lista || []) nueva(v); } finally { E.ents = real; }
  return m;
}
// lo que se movio desde el ultimo pedido: caminan hasta ahi (llegan en 2 s)
export function moverVitrina(ents, lista) {
  const real = E.ents;
  E.ents = ents;
  try {
    const vistos = new Set();
    for (const v of lista || []) {
      vistos.add(v.id);
      const e = ents.get(v.id);
      if (!e) { nueva(v); continue; }
      const d = Math.hypot(e.x - v.x, e.y - v.y);
      if (d > 8) { e.x = v.x; e.y = v.y; e.ruta = []; continue; }
      if (d > 0.05) { e.ruta = [[v.x, v.y]]; e.vel = Math.max(1, d / 2); accion(e, 'run'); }
      if (v.muerto && !e.muerto) { e.muerto = true; accion(e, 'dead', Infinity); }
    }
    for (const id of [...ents.keys()]) if (!vistos.has(id)) ents.delete(id);
  } finally { E.ents = real; }
}
