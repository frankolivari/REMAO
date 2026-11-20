// Lo comun del sitio: la cabecera y el pie (se arman aca para no repetirlos en cada pagina), el tema claro / oscuro,
// el parallax del cielo (data-prof = cuanto se mueve cada capa), el cielo de las paginas interiores con su personaje,
// la sesion (token en localStorage, el mismo que usa el juego para entrar directo) y un markdown chiquito para las
// noticias. El arte (personajes, mascotas, islas) esta en arte.js.
import { angel, mascota, MAR_NUBES } from './arte.js';
document.documentElement.classList.add('js');

export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fmt = (n) => (n ?? 0).toLocaleString('en-US');
export function fecha(t) { return new Date(t * 1000).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' }); }

// ------------------------------------------------------------------ sesion
const guardar = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) { /* sin almacenamiento */ } };
const leer = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
export const token = () => leer('remao_token');
export function ponerToken(t) { guardar('remao_token', t); }

export async function api(ruta, cuerpo) {
  const op = { headers: {} };
  const t = token();
  if (t) op.headers.Authorization = 'Bearer ' + t;
  if (cuerpo !== undefined) { op.method = 'POST'; op.body = JSON.stringify(cuerpo); op.headers['Content-Type'] = 'application/json'; }
  const r = await fetch(ruta, op);
  let d = null;
  try { d = await r.json(); } catch (e) { d = null; }
  if (!r.ok) { const e = new Error((d && d.error) || `Error ${r.status}`); e.codigo = r.status; throw e; }
  return d;
}
let yoPromesa = null;
export function yo() {
  if (!token()) return Promise.resolve(null);
  return (yoPromesa ||= api('/api/auth/yo').catch((e) => { if (e.codigo === 401) ponerToken(null); return null; }));
}

// ------------------------------------------------------------------ tema
function temaActual() { return leer('remao_tema') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'oscuro' : 'claro'); }
function aplicarTema(t) { document.documentElement.dataset.tema = t; }
if (leer('remao_tema')) aplicarTema(leer('remao_tema'));

// ------------------------------------------------------------------ arte (SVG propio)
export const ALAS = `<svg viewBox="0 0 68 48" aria-hidden="true"><g fill="currentColor" stroke="#2f2a55" stroke-width="2.2" stroke-linejoin="round">
  <path d="M33 30c-6-12-17-20-31-22 4 5 6 9 6 13-3 0-5 0-7-1 4 6 10 9 17 10-3 1-6 1-9 0 6 5 14 6 24 0z"/>
  <path d="M35 30c6-12 17-20 31-22-4 5-6 9-6 13 3 0 5 0 7-1-4 6-10 9-17 10 3 1 6 1 9 0-6 5-14 6-24 0z"/>
  <circle cx="34" cy="34" r="5"/></g></svg>`;
export const NUBE = (w, extra = '') => `<svg class="nube-svg ${extra}" viewBox="0 0 220 110" style="width:${w}px" aria-hidden="true">
  <path d="M40 92c-20 0-34-12-34-28 0-15 13-27 30-27 3-18 20-31 40-31 16 0 30 8 37 21 5-3 11-4 17-4 21 0 37 15 38 34 13 2 22 12 22 22 0 9-9 13-20 13z"/></svg>`;
const TABLA_NUBE = `<svg viewBox="0 0 150 72" aria-hidden="true">
  <path class="relleno" d="M22 66c-12 0-19-8-19-17 0-8 6-15 15-16 1-12 11-21 24-21 6 0 11 2 15 5 5-8 13-13 23-13 13 0 24 9 26 21 2-1 5-1 7-1 13 0 23 9 23 21 0 12-9 21-21 21z"/>
  <ellipse class="brillo" cx="52" cy="22" rx="12" ry="4"/></svg>`;
export function cartel(texto, href, largo) {
  return `<a class="cartel" href="${href}" style="--largo:${largo}px">
    <svg class="sogas" viewBox="0 0 90 ${largo}" preserveAspectRatio="none" aria-hidden="true"><line x1="25" y1="0" x2="25" y2="${largo}"/><line x1="65" y1="0" x2="65" y2="${largo}"/></svg>
    <span class="tablon">${TABLA_NUBE}<span>${esc(texto)}</span></span></a>`;
}

// ------------------------------------------------------------------ cabecera y pie
const PAGINAS = [['/', 'Home'], ['/news', 'News'], ['/rankings', 'Rankings'], ['/database', 'Database']];
async function cabecera() {
  const c = $('#cabecera');
  if (!c) return;
  const aqui = location.pathname.replace(/\/$/, '') || '/';
  c.innerHTML = `<div class="contenedor cabecera-fila">
    <a class="marca" href="/" aria-label="REMAO home">${ALAS}<span>REMAO</span></a>
    <nav class="nav" id="nav">${PAGINAS.map(([h, n]) => `<a href="${h}"${h === aqui ? ' aria-current="page"' : ''}>${n}</a>`).join('')}</nav>
    <div class="acciones-cab">
      <span class="chip" id="chip-estado" title="Players online"><span class="punto off"></span><span>…</span></span>
      <a class="cuenta" id="enlace-cuenta" href="/account">Sign in</a>
      <a class="boton primario" href="/play"><svg class="play" viewBox="0 0 24 24"><path d="M8 5.2v13.6a.8.8 0 0 0 1.2.7l10.6-6.8a.8.8 0 0 0 0-1.4L9.2 4.5A.8.8 0 0 0 8 5.2z"/></svg>Play</a>
      <button class="boton-icono" id="tema" title="Light / dark" aria-label="Switch light or dark theme">
        <svg class="i" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
      <button class="boton-icono menu-movil" id="menu" aria-label="Menu" aria-expanded="false">
        <svg class="i" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
    </div></div>`;
  $('#tema').onclick = () => { const t = temaActual() === 'oscuro' ? 'claro' : 'oscuro'; guardar('remao_tema', t); aplicarTema(t); };
  $('#menu').onclick = (ev) => { const n = $('#nav'); n.classList.toggle('abierta'); ev.currentTarget.setAttribute('aria-expanded', n.classList.contains('abierta')); };
  const u = await yo();
  if (u) { const a = $('#enlace-cuenta'); a.textContent = u.usuario; if (aqui === '/account') a.setAttribute('aria-current', 'page'); }
  try {
    const e = await api('/api/site/estado');
    $('#chip-estado').innerHTML = `<span class="punto"></span><span class="num">${fmt(e.en_linea)} online</span>`;
    window.dispatchEvent(new CustomEvent('estado', { detail: e }));
  } catch (e) {
    $('#chip-estado').innerHTML = '<span class="punto off"></span><span>Offline</span>';
  }
  // la cabecera es transparente sobre el cielo y se vuelve solida al bajar
  const bajo = () => c.classList.toggle('bajo', scrollY > 40);
  addEventListener('scroll', bajo, { passive: true }); bajo();
}
function pie() {
  const p = $('#pie');
  if (!p) return;
  p.innerHTML = `${mascota('pompon')}<div class="contenedor">
    <div class="pie-fila">
      <a class="marca" href="/">${ALAS}<span>REMAO</span></a>
      <nav>${PAGINAS.map(([h, n]) => `<a href="${h}">${n}</a>`).join('')}<a href="/account">Account</a><a href="/play">Play</a></nav>
    </div>
    <p class="legal">REMAO is a non-commercial fan preservation project of Myth Angels Online (天使之戀2 Online). Myth Angels Online, Angels Online
      and all related names, graphics and data are property of their respective owners. This site ships no original game assets.</p>
  </div>`;
}

// ------------------------------------------------------------------ personajes
// la clase base de cada clase (las avanzadas se dibujan como su clase de origen) y su dibujo
const BASE = { 1: 1, 2: 2, 3: 3, 4: 4, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3, 10: 3, 11: 4, 12: 4, 13: 13, 14: 13, 15: 13, 16: 16, 17: 16, 18: 16 };
const DIBUJO = { 1: 'warrior', 2: 'hunter', 3: 'mage', 4: 'priest', 13: 'spellsword', 16: 'fighter' };
export const dibujoDeClase = (id) => DIBUJO[BASE[id]] || 'warrior';
export const busto = (id) => `<span class="busto">${angel(dibujoDeClase(id), { recorte: 'cara', etiqueta: '' })}</span>`;

// el cielo bajito de las paginas interiores: nubes, un personaje (data-angel) y una mascota (data-mascota)
function cieloChico() {
  const c = $('.cielo-chico');
  if (!c) return;
  if (c.dataset.angel) c.insertAdjacentHTML('beforeend', angel(c.dataset.angel, { etiqueta: '' }));
  if (c.dataset.mascota) c.insertAdjacentHTML('beforeend', mascota(c.dataset.mascota, { clase: 'flota' }));
  c.insertAdjacentHTML('beforeend', `<div class="mar-nubes">${MAR_NUBES}</div>`);
}

// parallax: cada .capa[data-prof] se corre con el scroll (y un poco con el mouse) segun su profundidad
function parallax() {
  const capas = $$('[data-prof]');
  if (!capas.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  let mx = 0, my = 0, pend = false;
  const pintar = () => {
    pend = false;
    const y = scrollY;
    for (const c of capas) {
      const k = +c.dataset.prof;
      c.style.transform = `translate3d(${(mx * k * 30).toFixed(1)}px, ${(y * k + my * k * 18).toFixed(1)}px, 0)`;
    }
  };
  const pedir = () => { if (!pend) { pend = true; requestAnimationFrame(pintar); } };
  addEventListener('scroll', pedir, { passive: true });
  addEventListener('pointermove', (ev) => { mx = ev.clientX / innerWidth - 0.5; my = ev.clientY / innerHeight - 0.5; pedir(); }, { passive: true });
  pintar();
}

// ------------------------------------------------------------------ markdown (lo justo para las noticias)
export function markdown(md) {
  const lineas = String(md || '').replace(/\r/g, '').split('\n');
  let out = '', lista = false;
  const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>').replace(/!\[(.*?)\]\((https?:\/\/[^\s)]+|\/[^\s)]*)\)/g, '<img alt="$1" src="$2">')
    .replace(/\[(.+?)\]\((https?:\/\/[^\s)]+|\/[^\s)]*)\)/g, '<a href="$2">$1</a>');
  for (const l of lineas) {
    const li = /^\s*[-*] (.*)/.exec(l);
    if (li) { if (!lista) { out += '<ul>'; lista = true; } out += `<li>${inline(li[1])}</li>`; continue; }
    if (lista) { out += '</ul>'; lista = false; }
    const h = /^(#{1,3}) (.*)/.exec(l);
    if (h) out += `<h${h[1].length + 1}>${inline(h[2])}</h${h[1].length + 1}>`;
    else if (l.trim()) out += `<p>${inline(l)}</p>`;
  }
  if (lista) out += '</ul>';
  return out;
}
// el texto de una noticia en Markdown, plano y corto: los enlaces quedan con su texto, las listas separadas con " · "
export const resumenMd = (md, n = 220) => {
  let t = String(md || '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')                 // imagenes
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')                // [texto](url) -> texto
    .replace(/^\s{0,3}#{1,6}\s*/gm, '')                     // titulos
    .replace(/^\s*(?:[-*+]|\d+\.)\s+(.*)$/gm, '$1 ·')       // listas
    .replace(/^\s*>\s?/gm, '')                              // citas
    .replace(/[*_`~]/g, '')
    .replace(/([^.!?·:\s])\s*\n+(?=\S)/g, '$1. ')           // renglones sueltos: oraciones
    .replace(/\s+/g, ' ').replace(/\s*·\s*$/g, '').replace(/·\s*\./g, '·').replace(/\s*·\s*/g, ' · ').trim();
  if (t.length > n) t = t.slice(0, n).replace(/\s+\S*$/, '') + '…';
  return esc(t);
};

// los modulos corren con el documento ya armado
cabecera(); pie(); cieloChico(); parallax();
