// La portada: arma el cielo (nubes en tres profundidades, islas flotantes, los carteles colgantes y las alas del
// logo), los numeros en vivo y las tres ultimas noticias.
import { $, api, fmt, fecha, esc, NUBE, ALAS, cartel, resumenMd, yo, revelarNuevos } from './site.js';

// las nubes: [izquierda %, arriba %, ancho px, clase]
const LEJOS = [[-4, 14, 260, 'flota lenta'], [22, 6, 180, 'flota'], [58, 10, 220, 'flota lenta'], [84, 24, 200, 'flota']];
const CERCA = [[-8, 62, 420, 'flota'], [70, 66, 460, 'flota lenta'], [30, 78, 380, 'flota']];
const pos = ([x, y, w, k]) => `<div style="position:absolute;left:${x}%;top:${y}%">${NUBE(w, k)}</div>`;
$('#nubes-lejos').innerHTML = LEJOS.map(pos).join('') + `<div class="deriva" style="position:absolute;top:30%;left:0">${NUBE(140, 'flota')}</div>`;
$('#nubes-cerca').innerHTML = CERCA.map(pos).join('');

// una isla flotante con pasto, tierra y un par de arbolitos
const isla = (w, arboles) => `<svg class="isla flota lenta" viewBox="0 0 200 120" style="width:${w}px" aria-hidden="true">
  <path class="tierra" d="M20 50h160c-10 30-40 62-80 66-40-4-70-36-80-66z"/>
  <path class="sombra" d="M60 80c14 18 26 28 40 32 14-4 26-14 40-32-14 8-26 12-40 12s-26-4-40-12z"/>
  <path class="pasto" d="M14 52c0-10 12-16 30-16 6-8 20-12 34-8 10-8 30-8 42 0 16-6 36-2 44 8 14 0 22 6 22 16z"/>
  ${arboles.map(([x, h]) => `<g transform="translate(${x} ${40 - h})"><rect x="-2" y="${h - 8}" width="4" height="10" class="tierra"/>
    <circle class="arbol" cx="0" cy="${h - 14}" r="${8 + h / 6}"/></g>`).join('')}
</svg>`;
$('#islas').innerHTML = `<div style="position:absolute;left:6%;top:34%">${isla(210, [[60, 26], [84, 18]])}</div>
  <div style="position:absolute;right:7%;top:46%">${isla(150, [[120, 22]])}</div>
  <div style="position:absolute;left:24%;top:84%;opacity:.8">${isla(90, [])}</div>`;

// los carteles: una nube colgada de sogas por cada seccion
$('#carteles').innerHTML = [['News', '/news', 70], ['Rankings', '/rankings', 120], ['Database', '/database', 104], ['Account', '/account', 58]]
  .map(([t, h, l]) => cartel(t, h, l)).join('');

// las alas arriba del nombre
$('#logo-hero').insertAdjacentHTML('afterbegin', ALAS);

// la cuenta: si ya hay sesion, el boton lleva a la cuenta
yo().then((u) => { if (u) { const a = $('#cta-cuenta'); a.textContent = 'My account'; } });

// los numeros (el evento lo manda site.js cuando lee el estado)
addEventListener('estado', (ev) => {
  const e = ev.detail;
  $('#n-online').textContent = fmt(e.en_linea);
  $('#n-cuentas').textContent = fmt(e.cuentas);
  $('#n-pjs').textContent = fmt(e.personajes);
  $('#estado-hero').innerHTML = `<span class="punto"></span><span>Servers online · ${fmt(e.en_linea)} playing now</span>`;
});
setTimeout(() => { if ($('#estado-hero .punto.off')) $('#estado-hero').innerHTML = '<span class="punto off"></span><span>The servers are offline right now.</span>'; }, 5000);

// las noticias
(async () => {
  const caja = $('#lista-noticias');
  try {
    const l = (await api('/api/site/noticias?n=3'));
    caja.innerHTML = l.length ? l.map((n) => `<a class="noticia rev" href="/news#n${n.id}">
      <div class="meta"><span class="etiqueta">${esc(n.etiqueta || 'News')}</span><span>${fecha(n.fecha)}</span></div>
      <h3>${esc(n.titulo)}</h3><p>${resumenMd(n.cuerpo)}</p></a>`).join('')
      : '<div class="vacio-caja" style="grid-column:1/-1">No news yet. Game Masters post them from the CMS.</div>';
  } catch (e) {
    caja.innerHTML = '<div class="vacio-caja" style="grid-column:1/-1">The news could not be loaded.</div>';
  }
  revelarNuevos(caja);
})();

// los eventos con horario (/api/site/eventos): el Holy Battlefield, las guerras de ciudades y el True or False
const DIAS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const ICONO = {
  campo: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M10 38 30 18M14 42l-6-6M30 18l8-10-10 8M38 38 18 18M34 42l6-6M18 18 8 8l2 10" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  asedio: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 42V18h6v5h5v-5h10v5h5v-5h6v24zM20 42v-9a4 4 0 0 1 8 0v9M24 6v10M24 6l8 3-8 3" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/></svg>',
  academia: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="17" fill="none" stroke="currentColor" stroke-width="3"/><path d="M18.5 19a5.5 5.5 0 1 1 8 4.9c-1.7.9-2.5 2-2.5 3.6V29" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/><circle cx="24" cy="35" r="2.2" fill="currentColor"/></svg>',
};
const cuando = (t, ahora) => {
  const s = Math.max(0, t - ahora), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `in ${d}d ${h}h` : h ? `in ${h}h ${m}m` : `in ${m}m`;
};
(async () => {
  const caja = $('#lista-eventos');
  try {
    const r = await api('/api/site/eventos');
    const ahora = r.ahora;
    const filas = r.eventos.filter((e) => e.tipo !== 'asedio' || e.nombre).map((e) => {
      const ds = [...new Set(e.horario.map((x) => x.dia))];
      const dias = ds.length >= 7 ? 'Every day' : ds.map((d) => DIAS[d]).join(' & ');
      const h = e.horario[0] || {};
      const horas = e.tipo === 'academia' ? `sign-up ${h.inscripcion}` : `${h.empieza}–${h.termina}`;
      const vivo = e.fase === 'combate' ? '<span class="estado-ev vivo">Live now</span>' : e.fase === 'inscripcion' ? '<span class="estado-ev abierto">Sign-up open</span>'
        : e.proxima ? `<span class="estado-ev">${cuando(e.proxima, ahora)}</span>` : '';
      const extra = e.tipo === 'asedio' ? `<p class="dueno">${e.dueno ? `🏰 Held by <b>${esc(e.dueno)}</b>${e.defensas > 1 ? ` · ${e.defensas} defences` : ''}` : '🏳️ Nobody holds ' + esc(e.ciudad || 'this city')}</p>`
        : e.tipo === 'campo' ? '<p class="dueno">Steal the enemy crystal: first legion to 20 wins.</p>'
        : '<p class="dueno">Thirty questions, one answer each: true or false.</p>';
      const nombre = e.tipo === 'asedio' ? `City war · ${esc(e.ciudad || e.nombre)}` : esc(e.nombre);
      return `<div class="evento rev t-${e.tipo}"><div class="ev-icono">${ICONO[e.tipo] || ''}</div>
        <div class="ev-cuerpo"><div class="ev-cab"><h3>${nombre}</h3>${vivo}</div>
        <p class="ev-cuando">${dias} · ${horas}</p>${extra}</div></div>`;
    });
    caja.innerHTML = filas.join('') || '<div class="vacio-caja">No scheduled events.</div>';
  } catch (e) {
    caja.innerHTML = '<div class="vacio-caja">The calendar could not be loaded.</div>';
  }
  revelarNuevos(caja);
})();

// una nube en la banda final
$('#banda').insertAdjacentHTML('beforeend', `<div style="position:absolute;right:-40px;bottom:-30px;pointer-events:none">${NUBE(260, 'flota')}</div>`);

// el borde de nubes de la banda gris y nubecitas en las tarjetas grandes
const MAR = `<svg viewBox="0 0 1440 60" preserveAspectRatio="none"><path d="M0 60V38c40-22 80-22 110-6 20-26 70-34 100-10 30-22 80-20 104 2 24-30 86-30 112 0 34-24 84-22 110 4 26-26 90-26 110 2 36-20 80-18 104 6 30-28 86-28 110 0 26-22 74-22 100-2 30-24 82-22 106 4 26-20 72-20 98 0 30-26 80-24 106 0 22-14 50-14 70 2 30-24 74-22 100 0V60z"/></svg>`;
document.querySelectorAll('.seccion.gris').forEach((x) => x.insertAdjacentHTML('afterbegin', `<div class="mar-nubes arriba">${MAR}</div><div class="mar-nubes abajo">${MAR}</div>`));
document.querySelectorAll('.card.grande').forEach((x, i) => x.insertAdjacentHTML('beforeend', `<div class="deco">${NUBE(i ? 150 : 190)}</div>`));
