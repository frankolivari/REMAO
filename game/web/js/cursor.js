// Cursor por software (portado de RE:AO cursor_r40o.js). Los cursores de common.obd (setting/common.obd, Directory
// \cursor\) se animan ("Sprite = Wait, c12_1, #14, c12_2, c12_3": cuadros de 14 ticks) y el cursor de CSS
// (cursor: url()) es una imagen quieta. Mientras haga falta uno animado se esconde el del sistema (cursor: none)
// y se dibujan los cuadros en un <div> fijo que sigue al raton, con su ancla (el .json del .shp o el "x y" de la
// regla de CSS), arriba de toda la interfaz y sin recibir clics. Sobre la interfaz va el comun (c01_1).
// MAO nombra los cuadros con dos cifras (c01_1 .. c30_3), no como AO (c6_1).
import { TICK_MS } from './graphics.js';

// common.obd de MAO: [OBJECT] Sequence / Sprite (los de mas de un cuadro)
const SEC = {
  c02: [['c02_1', 14], ['c02_2', 14], ['c02_3', 14], ['c02_4', 14]],      // 2 製造合成
  c03: [['c03_1', 14], ['c03_2', 14]],                                    // 3 傳送游標
  c04: [['c04_1', 8], ['c04_2', 8], ['c04_3', 8]],                        // 4 錢幣游標
  c05: [['c05_1', 14], ['c05_2', 14], ['c05_3', 14]],                     // 5 交易游標
  c06: [['c06_1', 14], ['c06_2', 14]],                                    // 6 定位圖示
  c07: [['c07_1', 7], ['c07_2', 7], ['c07_3', 7]],                        // 7 法術範圍圖示
  c12: [['c12_1', 14], ['c12_2', 14], ['c12_3', 14]],                     // 12 對話游標
  c13: [['c13_1', 14], ['c13_2', 14]],                                    // 13 撿游標
  c15: [['c15_1', 14], ['c15_2', 14]], c16: [['c16_1', 14], ['c16_2', 14]],   // 物產: 伐木 / 挖礦
  c17: [['c17_1', 14], ['c17_2', 14]], c18: [['c18_1', 14], ['c18_2', 14]],   // 割草 / 釣魚
  c19: [['c19_1', 14], ['c19_2', 14]],                                    // 19 連續移動游標
  c21: [['c21_1', 14], ['c21_2', 14]], c22: [['c22_1', 14], ['c22_2', 14]], c23: [['c23_1', 14], ['c23_2', 14]],
  c24: [['c24_1', 14], ['c24_2', 14], ['c24_3', 14], ['c24_4', 14]],     // 24 好友邀請游標
  c27: [['c27_1', 14], ['c27_2', 14], ['c27_3', 14]], c28: [['c28_1', 14], ['c28_2', 14]], c29: [['c29_1', 14], ['c29_2', 14]],
  c30: [['c30_1', 18], ['c30_2', 6], ['c30_3', 6]],                       // 83 施法游標: #18, c30_2, #6, c30_3
};
function grupoDe(cuadro) {
  const m = /^(c\d\d)_\d+$/.exec(cuadro || '');
  return m && SEC[m[1]] ? m[1] : null;
}
const V = 3;
const url = (n) => `/api/cursor/${n}.png?v=${V}`;
const IMG = new Map();
function imagen(n) {
  let x = IMG.get(n);
  if (!x) {
    x = { img: new Image(), ok: null, meta: null };
    x.img.onload = () => { x.ok = true; };
    x.img.onerror = () => { x.ok = false; };
    x.img.src = url(n);
    fetch(`/api/cursor/${n}.json?v=${V}`).then((r) => (r.ok ? r.json() : null)).then((m) => { x.meta = m; }).catch(() => {});
    IMG.set(n, x);
  }
  return x;
}

let el = null, pic = null;
function crear() {
  if (el) return;
  const st = document.createElement('style');
  st.textContent = `html body, html body * { cursor: url("${url('c01_1')}") 0 0, default; }
html body input, html body textarea, html body [contenteditable] { cursor: text; }
html body.cursor-sw, html body.cursor-sw *, html body.cursor-sw #lienzo { cursor: none !important; }
#cursor-sw { position: fixed; left: 0; top: 0; z-index: 2147483647; pointer-events: none; display: none; will-change: transform; }
#cursor-sw img { display: block; image-rendering: pixelated; }`;
  document.head.append(st);
  el = document.createElement('div');
  el.id = 'cursor-sw';
  pic = document.createElement('img');
  pic.alt = '';
  pic.draggable = false;
  el.append(pic);
  document.body.append(el);
}
let deLienzo = null, sobreLienzo = false;
let x = -100, y = -100, dentro = false;
let activo = null, t0 = 0, raf = 0;

// "url("/api/cursor/c12_1.png?v=3") 0 0, pointer" -> {grupo, hx, hy}
function deCss(css) {
  const m = /\/api\/cursor\/([a-z0-9_]+)\.png[^)]*\)\s*(-?\d+)?\s*(-?\d+)?/.exec(css || '');
  if (!m) return null;
  const g = grupoDe(m[1]);
  return g ? { grupo: g, hx: +(m[2] || 0), hy: +(m[3] || 0) } : null;
}
function listo(g) {
  const fr = SEC[g].map(([n]) => imagen(n));
  if (fr.some((f) => f.ok === false)) return false;
  return fr.every((f) => f.ok);
}
function elegir() {
  crear();
  const q = sobreLienzo ? deLienzo : null;
  const usar = q && dentro && listo(q.grupo) ? q : null;
  if (usar && activo && usar.grupo === activo.grupo && usar.hx === activo.hx && usar.hy === activo.hy) return;
  activo = usar;
  document.body.classList.toggle('cursor-sw', !!activo);
  el.style.display = activo ? 'block' : 'none';
  if (activo) { t0 = performance.now(); if (!raf) raf = requestAnimationFrame(cuadro); }
  if (q && !usar && dentro && SEC[q.grupo].every((n) => imagen(n[0]).ok !== false)) setTimeout(elegir, 80);
}
function cuadro(ahora) {
  raf = 0;
  if (!activo) return;
  const sec = SEC[activo.grupo];
  const total = sec.reduce((a, [, k]) => a + k, 0) * TICK_MS;
  let t = (ahora - t0) % total, i = 0;
  while (i < sec.length - 1 && t >= sec[i][1] * TICK_MS) { t -= sec[i][1] * TICK_MS; i++; }
  const f = imagen(sec[i][0]);
  if (pic.src !== f.img.src) pic.src = f.img.src;
  const w = f.img.naturalWidth, h = f.img.naturalHeight;
  if (w && pic.width !== w) { pic.width = w; pic.height = h; }
  const hx = activo.hx || (f.meta && f.meta.ancla_x) || 0, hy = activo.hy || (f.meta && f.meta.ancla_y) || 0;
  const r = window.devicePixelRatio || 1;
  el.style.transform = `translate(${Math.round((x - hx) * r) / r}px, ${Math.round((y - hy) * r) / r}px)`;
  raf = requestAnimationFrame(cuadro);
}
function mover(ev) {
  x = ev.clientX; y = ev.clientY; dentro = true;
  const lz = document.getElementById('lienzo');
  sobreLienzo = !!lz && ev.target === lz;
  if (sobreLienzo) {
    deLienzo = deCss(lz.style.cursor);
    setTimeout(() => { if (sobreLienzo) { deLienzo = deCss(lz.style.cursor); elegir(); } }, 0);
  }
  elegir();
}
addEventListener('mousemove', mover, { capture: true, passive: true });
addEventListener('pointerdown', mover, { capture: true, passive: true });
document.addEventListener('mouseleave', () => { dentro = false; elegir(); });
addEventListener('blur', () => { dentro = false; elegir(); });
function observar() {
  const lz = document.getElementById('lienzo');
  if (!lz) return setTimeout(observar, 500);
  new MutationObserver(() => {
    const n = deCss(lz.style.cursor);
    if ((n && n.grupo) !== (deLienzo && deLienzo.grupo)) { deLienzo = n; elegir(); }
  }).observe(lz, { attributes: true, attributeFilter: ['style'] });
}
observar();
window.MAO_CURSOR = () => ({ activo, deLienzo, dentro, x, y });
