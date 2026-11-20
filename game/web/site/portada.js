// La portada: el arte de pantalla completa con tres personajes y petalos que caen, la presentacion de las clases
// (figura grande + retratos), el mundo (rasgos alrededor de un personaje), la semana de eventos (/api/site/eventos)
// con los duenos de las ciudades, el salon de la fama (/api/site/ranking) y las ultimas noticias.
// Las imagenes salen de img/*.webp (tools/arte_render.py las pinta desde arte/*.js).
import { $, $$, api, fmt, esc, resumenMd, yo, busto, figura, retrato, ALAS } from './site.js';

// ------------------------------------------------------------------ el hero
$('#lema-logo').innerHTML = ALAS;
const petalos = $('#petalos');
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  petalos.innerHTML = Array.from({ length: 22 }, (_, i) => {
    const izq = (i * 37) % 100, dur = 9 + ((i * 7) % 9), ret = -((i * 13) % 17), esc_ = 0.6 + ((i * 5) % 7) / 10;
    return `<i style="left:${izq}%;animation-duration:${dur}s;animation-delay:${ret}s;scale:${esc_}"></i>`;
  }).join('');
}
yo().then((u) => { if (u) { const a = $('#cta-cuenta'); a.textContent = 'My account'; a.href = '/account'; } });
addEventListener('estado', (ev) => {
  const e = ev.detail;
  $('#estado-hero').innerHTML = `<span class="punto"></span><span>Servers online: ${fmt(e.en_linea)} playing now, ${fmt(e.personajes)} characters created</span>`;
});
setTimeout(() => { if ($('#estado-hero .punto.off')) $('#estado-hero').innerHTML = '<span class="punto off"></span><span>The servers are offline right now.</span>'; }, 5000);

// ------------------------------------------------------------------ las clases (descripciones de class.xml, reescritas)
// [clave, nombre, lema, texto, datos, color, color del lema]
const CLASES = [
  ['warrior', 'Warrior', 'The front line, in attack and in defence', 'Heavy armour and great stamina let the Warrior take a beating. Raise a shield to hold the line, or swing a two-handed weapon for crushing blows.',
    [['Armour', 'Heavy'], ['Weapons', 'One-handed with a shield, or two-handed'], ['Role', 'Takes the hits and leads the charge']], '#7aa6e0', '#2f6fc0'],
  ['hunter', 'Hunter', 'Damage at any distance', 'Light armour and agile footwork. Strike fast up close, or support the team from behind with ranged weapons.',
    [['Armour', 'Light'], ['Weapons', 'Fast melee or long range'], ['Role', 'Steady damage, near and far']], '#7cc98a', '#2f8a4a'],
  ['mage', 'Mage', 'Master of the four elements', 'A robed scholar who commands thunder, ice, fire and darkness. Spells reach further as the Mage grows, perfect for clearing whole packs of monsters.',
    [['Armour', 'Cloth robe'], ['Magic', 'Thunder, ice, fire and dark'], ['Role', 'Area damage']], '#a28cf0', '#6a4ac8'],
  ['priest', 'Priest', 'The heart of every team', 'Devout and robed, the Priest prays for the grace of angels and gods and turns it into healing and support skills that keep the team on its feet.',
    [['Armour', 'Cloth robe'], ['Magic', 'Healing and blessings'], ['Role', 'Keeps the team alive']], '#f2c86a', '#b07a14'],
  ['spellsword', 'Spellsword', 'Ready for any battle', 'Light armour and a single weapon: a sword of magic crystal. The Spellsword handles the four elements even better than a Mage and adds supporting magic.',
    [['Armour', 'Light'], ['Weapon', 'Magic crystal sword'], ['Role', 'Elemental damage and support']], '#4fd6c8', '#14857c'],
  ['fighter', 'Fighter', 'Change stance, change the fight', 'Light armour, fist blades and spears. The Fighter switches stances at will, changing moves and their extra effects. A class for skilled hands.',
    [['Armour', 'Light'], ['Weapons', 'Fist blades and spears'], ['Role', 'Versatile, technical combos']], '#f27aa6', '#c23a6e'],
];
function verClase(k, foco) {
  const [, nombre, lema, texto, datos, c, ct] = CLASES.find((x) => x[0] === k);
  const panel = $('#clases-panel');
  panel.style.setProperty('--c', c); panel.style.setProperty('--c-texto', ct);
  $('#escenario').innerHTML = `<img class="entra" src="${figura(k)}" alt="The ${nombre}, with full armour and weapon" width="900" height="1440">`;
  $('#ficha-clase').innerHTML = `<h3>${nombre}</h3><p class="lema">${lema}</p><p>${texto}</p>
    <dl class="datos-clase">${datos.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>`;
  $$('.retrato').forEach((b) => { const si = b.dataset.k === k; b.setAttribute('aria-selected', si); b.tabIndex = si ? 0 : -1; if (si && foco) b.focus(); });
}
$('#retratos').innerHTML = CLASES.map(([k, n]) => `<button class="retrato" role="tab" data-k="${k}" aria-controls="clases-panel">
  <span class="marco"><img src="${retrato(k)}" alt="" width="92" height="92"></span>${n}</button>`).join('');
$$('.retrato').forEach((b, i, l) => {
  b.onclick = () => verClase(b.dataset.k);
  b.onkeydown = (ev) => {
    const d = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
    if (d) { ev.preventDefault(); verClase(l[(i + d + l.length) % l.length].dataset.k, true); }
  };
});
verClase('warrior');
// las figuras de las demas clases se bajan en segundo plano para que el cambio sea instantaneo
addEventListener('load', () => CLASES.forEach(([k]) => { const im = new Image(); im.src = figura(k); }));

// ------------------------------------------------------------------ el mundo
const G = (d) => `<svg class="i" viewBox="0 0 24 24">${d}</svg>`;
const RASGOS = [
  [G('<path d="M3 7l9-4 9 4-9 4-9-4z"/><path d="M3 12l9 4 9-4M3 17l9 4 9-4"/>'), 'The whole world', '393 maps, 152 instances and more than two thousand quests, with every NPC, monster, portal and secret.'],
  [G('<path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z"/>'), 'Pets that grow with you', 'Formations, evolution, fusion, rebirth and breeding, with every pet of the original.'],
  [G('<rect x="3" y="4" width="18" height="14" rx="3"/><path d="M8 21h8M7 9h4M7 13h7"/>'), 'Modern or classic interface', 'Movable panels, auto-tracking to any NPC, rebindable keys, or the original windows one click away.'],
  [G('<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>'), 'A complete Item Mall', 'Every page and lucky bag, with what each box holds and its odds, a fitting room and gifts.'],
  [G('<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M15 20c0-2.5 1.5-4.5 4-4.5"/>'), 'Guilds, teams and love', 'Guilds with ranks and skills, teams, friends, mail, world broadcasts and marriage.'],
  [G('<path d="M14 4l6 6-9 9H5v-6z"/><path d="M12 6l6 6"/>'), 'Crafting and enhancement', 'Gathering, recipes, gems, green attributes, sets and +N enhancement.'],
  [G('<path d="M5 19L19 5M15 5h4v4M9 19H5v-4M5 5l5 5M19 19l-5-5"/>'), 'Battles on a schedule', 'The Holy Battlefield, city wars for four cities, DotA and the True or False contest.'],
  [G('<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M17 5h3a3 3 0 0 1-3 4M7 5H4a3 3 0 0 0 3 4"/>'), 'Bosses and achievements', 'The monster manual, star cores and thousands of achievements to chase.'],
];
const rasgo = ([ico, t, d]) => `<li><span class="glifo">${ico}</span><div><h3>${t}</h3><p>${d}</p></div></li>`;
$('#rasgos-izq').innerHTML = RASGOS.slice(0, 4).map(rasgo).join('');
$('#rasgos-der').innerHTML = RASGOS.slice(4).map(rasgo).join('');

// ------------------------------------------------------------------ la semana
const DIAS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const ORDEN = [1, 2, 3, 4, 5, 6, 0];
const CASTILLO = '<svg class="i" viewBox="0 0 24 24"><path d="M4 21V10h3v2h2v-2h6v2h2v-2h3v11z"/><path d="M10 21v-4a2 2 0 0 1 4 0v4M12 3v6M12 3l4 1.5L12 6"/></svg>';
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
          <time>${e.tipo === 'academia' ? h.inscripcion : `${h.empieza}–${h.termina}`}</time><b>${esc(e.nombre)}</b>${e.tipo === 'academia' ? 'Sign-up opens' : e.tipo === 'asedio' ? `Sign-up from ${h.inscripcion}` : `Sign-up ${h.inscripcion}`}</li>`).join('')}</ol></div>`;
    }).join('');
    $('#ciudades').innerHTML = asedios.map((a) => `<div class="ciudad"><span class="escudo">${CASTILLO}</span><div><b>${esc(a.ciudad || a.nombre)}</b>
      <span>${a.dueno ? `Held by ${esc(a.dueno)}${a.defensas > 1 ? `, ${a.defensas} defences` : ''}` : 'No guild holds it yet'}</span></div></div>`).join('');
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

// ------------------------------------------------------------------ la banda final: los seis juntos
const ELENCO = [['hunter', 0, 1], ['fighter', 15, 2], ['warrior', 30, 4], ['priest', 46, 3], ['mage', 61, 2], ['spellsword', 76, 1]];
$('#elenco').innerHTML = ELENCO.map(([k, x, z]) => `<img src="${figura(k)}" alt="" width="900" height="1440" loading="lazy" style="left:${x}%;z-index:${z}">`).join('');
