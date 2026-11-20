// La portada: el cielo con la isla y tres personajes, la presentacion de las clases (pestanas con retratos), el
// mundo, la semana de eventos (/api/site/eventos) con los duenos de las ciudades, el salon de la fama
// (/api/site/ranking) y las ultimas noticias. Todo el arte sale de arte.js.
import { $, $$, api, fmt, esc, NUBE, cartel, resumenMd, yo, busto } from './site.js';
import { angel, mascota, isla, MAR_NUBES } from './arte.js';

// ------------------------------------------------------------------ el cielo
const LEJOS = [[-4, 16, 240, 'flota lenta'], [30, 8, 160, 'flota'], [62, 22, 200, 'flota lenta'], [88, 12, 170, 'flota']];
const CERCA = [[48, 80, 300, 'flota lenta'], [86, 60, 260, 'flota']];
const pos = ([x, y, w, k]) => `<div style="position:absolute;left:${x}%;top:${y}%">${NUBE(w, k)}</div>`;
$('#nubes-lejos').innerHTML = LEJOS.map(pos).join('') + `<div class="deriva" style="position:absolute;top:34%;left:0">${NUBE(120, 'flota')}</div>`;
$('#nubes-cerca').innerHTML = CERCA.map(pos).join('');
$('#carteles').innerHTML = [['News', '/news', 34], ['Rankings', '/rankings', 62], ['Database', '/database', 44]].map(([t, h, l]) => cartel(t, h, l)).join('');
$('#mar-portada').innerHTML = MAR_NUBES;
$('#escena').innerHTML = isla()
  + angel('warrior', { clase: 'e-warrior', etiqueta: '' }) + angel('mage', { clase: 'e-mage', etiqueta: '' }) + angel('priest', { clase: 'e-priest', etiqueta: '' })
  + mascota('pompon', { clase: 'm-1' }) + mascota('estrella', { clase: 'm-2' }) + mascota('dragon', { clase: 'm-3' });

yo().then((u) => { if (u) { const a = $('#cta-cuenta'); a.textContent = 'My account'; a.href = '/account'; } });
addEventListener('estado', (ev) => {
  const e = ev.detail;
  $('#estado-hero').innerHTML = `<span class="punto"></span><span>Servers online: ${fmt(e.en_linea)} playing now, ${fmt(e.personajes)} characters created</span>`;
});
setTimeout(() => { if ($('#estado-hero .punto.off')) $('#estado-hero').innerHTML = '<span class="punto off"></span><span>The servers are offline right now.</span>'; }, 5000);

// ------------------------------------------------------------------ las clases (descripciones de class.xml, reescritas)
const CLASES = [
  ['warrior', 'Warrior', 'The front line, in attack and in defence', 'Heavy armour and great stamina let the Warrior take a beating. Raise a shield to hold the line, or swing a two-handed weapon for crushing blows.',
    [['Armour', 'Heavy'], ['Weapons', 'One-handed with a shield, or two-handed'], ['Role', 'Takes the hits and leads the charge']], '#7c9fe0', '#e3ebff'],
  ['hunter', 'Hunter', 'Damage at any distance', 'Light armour and agile footwork. Strike fast up close, or support the team from behind with ranged weapons.',
    [['Armour', 'Light'], ['Weapons', 'Fast melee or long range'], ['Role', 'Steady damage, near and far']], '#8cc56a', '#e6f6dc'],
  ['mage', 'Mage', 'Master of the four elements', 'A robed scholar who commands thunder, ice, fire and darkness. Spells reach further as the Mage grows, perfect for clearing whole packs of monsters.',
    [['Armour', 'Cloth robe'], ['Magic', 'Thunder, ice, fire and dark'], ['Role', 'Area damage']], '#9b8cf0', '#ece8ff'],
  ['priest', 'Priest', 'The heart of every team', 'Devout and robed, the Priest prays for the grace of angels and gods and turns it into healing and support skills that keep the team on its feet.',
    [['Armour', 'Cloth robe'], ['Magic', 'Healing and blessings'], ['Role', 'Keeps the team alive']], '#f6d47a', '#fff4d6'],
  ['spellsword', 'Spellsword', 'Ready for any battle', 'Light armour and a single weapon: a sword of magic crystal. The Spellsword handles the four elements even better than a Mage and adds supporting magic.',
    [['Armour', 'Light'], ['Weapon', 'Magic crystal sword'], ['Role', 'Elemental damage and support']], '#6b4fa8', '#ebe4fb'],
  ['fighter', 'Fighter', 'Change stance, change the fight', 'Light armour, fist blades and spears. The Fighter switches stances at will, changing moves and their extra effects. A class for skilled hands.',
    [['Armour', 'Light'], ['Weapons', 'Fist blades and spears'], ['Role', 'Versatile, technical combos']], '#f28aa9', '#ffe6ee'],
];
function verClase(k, foco) {
  const [, nombre, lema, texto, datos, c, suave] = CLASES.find((x) => x[0] === k);
  const sec = $('.clases');
  sec.style.setProperty('--c', c); sec.style.setProperty('--c-suave', suave);
  $('#pedestal').innerHTML = angel(k, { clase: 'entra' });
  $('#ficha-clase').innerHTML = `<h3>${nombre}</h3><p class="lema">${lema}</p><p>${texto}</p>
    <dl class="datos-clase">${datos.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>`;
  $$('.retrato').forEach((b) => { const si = b.dataset.k === k; b.setAttribute('aria-selected', si); b.tabIndex = si ? 0 : -1; if (si && foco) b.focus(); });
}
$('#retratos').innerHTML = CLASES.map(([k, n]) => `<button class="retrato" role="tab" data-k="${k}" aria-controls="escenario">
  <span class="marco">${angel(k, { recorte: 'cara', etiqueta: '' })}</span>${n}</button>`).join('');
$$('.retrato').forEach((b, i, l) => {
  b.onclick = () => verClase(b.dataset.k);
  b.onkeydown = (ev) => {
    const d = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
    if (d) { ev.preventDefault(); verClase(l[(i + d + l.length) % l.length].dataset.k, true); }
  };
});
verClase('warrior');

// ------------------------------------------------------------------ el mundo
$('#mundo-arte').innerHTML = `<div style="position:absolute;left:2%;top:4%">${NUBE(150, 'flota lenta')}</div>
  <div style="position:absolute;right:0;top:20%">${NUBE(110, 'flota')}</div>
  <div style="position:absolute;right:-4%;top:12%;width:42%;opacity:.9" class="flota lenta">${isla()}</div>
  ${isla()}
  ${mascota('dragon', { clase: 'flota' }).replace('<svg ', '<svg style="left:6%;bottom:36%;width:22%" ')}
  ${mascota('pompon', { clase: 'flota lenta' }).replace('<svg ', '<svg style="right:8%;top:6%;width:20%" ')}
  ${mascota('estrella').replace('<svg ', '<svg style="right:14%;bottom:40%;width:16%" ')}`;
const G = (d) => `<svg class="i" viewBox="0 0 24 24">${d}</svg>`;
const RASGOS = [
  ['#cfe9ff', G('<path d="M3 7l9-4 9 4-9 4-9-4z"/><path d="M3 12l9 4 9-4M3 17l9 4 9-4"/>'), 'The whole world', '393 maps, 152 instances and more than two thousand quests, with every NPC, monster, portal and secret.'],
  ['#ffe0ea', G('<path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z"/>'), 'Pets that grow with you', 'Formations, evolution, fusion, rebirth and breeding, with every pet of the original.'],
  ['#ece8ff', G('<rect x="3" y="4" width="18" height="14" rx="3"/><path d="M8 21h8M7 9h4M7 13h7"/>'), 'Modern or classic interface', 'Movable panels, auto-tracking to any NPC, rebindable keys, or the original windows one click away.'],
  ['#fff1c9', G('<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>'), 'A complete Item Mall', 'Every page and lucky bag, with what each box holds and its odds, a fitting room and gifts.'],
  ['#dff5e9', G('<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M15 20c0-2.5 1.5-4.5 4-4.5"/>'), 'Guilds, teams and love', 'Guilds with ranks and skills, teams, friends, mail, world broadcasts and marriage.'],
  ['#ffe6cf', G('<path d="M14 4l6 6-9 9H5v-6z"/><path d="M12 6l6 6"/>'), 'Crafting and enhancement', 'Gathering, recipes, gems, green attributes, sets and +N enhancement.'],
  ['#e9e4ff', G('<path d="M10 38 30 18M14 42l-6-6M30 18l8-10-10 8M38 38 18 18M34 42l6-6M18 18 8 8l2 10" transform="scale(.5)" stroke-width="4"/>'), 'Battles on a schedule', 'The Holy Battlefield, city wars for four cities, DotA and the True or False contest.'],
  ['#ffe0ea', G('<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M17 5h3a3 3 0 0 1-3 4M7 5H4a3 3 0 0 0 3 4"/>'), 'Bosses and achievements', 'The monster manual, star cores and thousands of achievements to chase.'],
];
$('#rasgos').innerHTML = RASGOS.map(([g, ico, t, d]) => `<li><span class="glifo" style="--g:${g}">${ico}</span><div><h3>${t}</h3><p>${d}</p></div></li>`).join('');

// ------------------------------------------------------------------ la semana
const DIAS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const ORDEN = [1, 2, 3, 4, 5, 6, 0];
const CASTILLO = `<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 42V18h6v5h5v-5h10v5h5v-5h6v24z" fill="var(--g)" stroke="#2f2a55" stroke-width="2.6" stroke-linejoin="round"/>
  <path d="M20 42v-8a4 4 0 0 1 8 0v8" fill="#2f2a55"/><path d="M24 6v12M24 6l9 3-9 3" fill="#f4c24e" stroke="#2f2a55" stroke-width="2.4" stroke-linejoin="round"/></svg>`;
(async () => {
  const caja = $('#semana');
  try {
    const r = await api('/api/site/eventos');
    const hoy = new Date(r.ahora * 1000).getDay();
    const porDia = Object.fromEntries(ORDEN.map((d) => [d, []]));
    const asedios = r.eventos.filter((e) => e.tipo === 'asedio');
    for (const e of r.eventos) {
      if (e.tipo === 'asedio') continue;
      for (const h of e.horario) porDia[h.dia]?.push({ e, h, hora: h.empieza || h.inscripcion });
    }
    // las guerras de ciudades van juntas: mismo horario para todas
    if (asedios.length) for (const h of asedios[0].horario) porDia[h.dia]?.push({ e: { tipo: 'asedio', nombre: 'City wars', fase: asedios.some((a) => a.fase === 'combate') ? 'combate' : null }, h, hora: h.empieza });
    caja.innerHTML = ORDEN.map((d) => {
      const l = porDia[d].sort((a, b) => a.hora.localeCompare(b.hora));
      return `<div class="dia${d === hoy ? ' hoy' : ''}${l.length ? '' : ' vacio'}"><h3>${DIAS[d]}${d === hoy ? '<span>Today</span>' : ''}</h3>
        <ol>${l.map(({ e, h }) => `<li class="cita t-${e.tipo}${e.fase === 'combate' && d === hoy ? ' vivo' : ''}">
          <time>${e.tipo === 'academia' ? h.inscripcion : `${h.empieza}–${h.termina}`}</time><b>${esc(e.nombre)}</b>${e.tipo === 'academia' ? 'sign-up opens' : e.tipo === 'asedio' ? `sign-up from ${h.inscripcion}` : `sign-up ${h.inscripcion}`}</li>`).join('')}</ol></div>`;
    }).join('');
    $('#ciudades').innerHTML = asedios.map((a) => `<div class="ciudad t-asedio">${CASTILLO}<div><b>${esc(a.ciudad || a.nombre)}</b>
      <span>${a.dueno ? `Held by ${esc(a.dueno)}${a.defensas > 1 ? `, ${a.defensas} defences` : ''}` : 'Unclaimed: no guild holds it yet'}</span></div></div>`).join('');
  } catch (e) {
    caja.outerHTML = '<div class="vacio-caja">The calendar could not be loaded.</div>';
  }
})();

// ------------------------------------------------------------------ salon de la fama y noticias
(async () => {
  const caja = $('#fama');
  try {
    const l = (await api('/api/site/ranking?tipo=nivel')).slice(0, 5);
    caja.innerHTML = l.length ? l.map((x, i) => `<li><span class="pos">${i + 1}</span>${busto(x.clase)}
      <span><b>${esc(x.nombre)}</b><small>${esc(x.clase_nombre || '')}</small></span><span class="nivel">${x.nivel}<small>level</small></span></li>`).join('')
      : '<li class="vacio-caja" style="display:block">Nobody has climbed the ranks yet. Be the first.</li>';
  } catch (e) { caja.innerHTML = '<li class="vacio-caja" style="display:block">The rankings could not be loaded.</li>'; }
})();
(async () => {
  const caja = $('#lista-noticias');
  const MES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  try {
    const l = await api('/api/site/noticias?n=3');
    caja.innerHTML = l.length ? l.map((n) => {
      const f = new Date(n.fecha * 1000);
      return `<li><a href="/news#n${n.id}"><span class="fecha"><b>${f.getDate()}</b><span>${MES[f.getMonth()]} ${f.getFullYear()}</span></span>
        <span><span class="etiqueta">${esc(n.etiqueta || 'News')}</span><h3>${esc(n.titulo)}</h3><p>${resumenMd(n.cuerpo)}</p></span></a></li>`;
    }).join('') : '<li class="vacio-caja">No news yet. Game Masters post them from the CMS.</li>';
  } catch (e) { caja.innerHTML = '<li class="vacio-caja">The news could not be loaded.</li>'; }
})();

// ------------------------------------------------------------------ la banda final
$('#trio').innerHTML = angel('hunter', { etiqueta: '' }) + angel('fighter', { etiqueta: '' }) + angel('spellsword', { etiqueta: '' });
$('#banda').insertAdjacentHTML('afterbegin', `<div style="position:absolute;left:38%;top:18px;pointer-events:none">${NUBE(150, 'flota')}</div>
  <div style="position:absolute;left:-30px;bottom:-40px;pointer-events:none">${NUBE(240, 'flota lenta')}</div>`);
