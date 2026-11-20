// El arte del sitio: los personajes (un angel por clase), las mascotas, las islas y los adornos. Todo dibujado aca,
// en SVG, para no publicar nada del cliente. Cada personaje se arma por capas (alas, pelo de atras, capa, piernas,
// ropa, brazos, arma, manos, cabeza, cara, flequillo, accesorios) sobre la misma base chibi de 320 x 420; las clases
// cambian colores, peinado, ropa y arma. Los ids de los degradados llevan un sufijo para poder repetir personajes.
const TINTA = '#2f2a55';
const PIEL = '#ffe5d6', PIEL_S = '#f5c2ad';
const T = `stroke="${TINTA}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"`;
let serie = 0;

// un trazo con borde: primero la tinta mas ancha, despues el color (brazos, piernas, sogas)
const miembro = (d, color, w = 16) =>
  `<path d="${d}" fill="none" stroke="${TINTA}" stroke-width="${w + 6}" stroke-linecap="round" stroke-linejoin="round"/>
   <path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const espejo = (s) => `<g transform="translate(320 0) scale(-1 1)">${s}</g>`;

// ------------------------------------------------------------------ partes
function alas(c, id) {
  const una = `<g class="ala"><path d="M168 236C196 186 246 160 302 168c-8 14-4 24-16 34 10 8 6 22-10 28 6 12-4 24-20 22-8 14-28 14-44 6-14 6-34 2-52-12z"
      fill="url(#ala${id})" ${T}/>
    <path d="M196 214c26-14 52-20 80-20M204 230c20-6 42-8 62-4M206 244c16 0 30 2 42 6" fill="none" stroke="${c.alaLinea}" stroke-width="2.4" stroke-linecap="round"/></g>`;
  return `<g class="alas">${una}${espejo(una)}</g>`;
}
const PELO_ATRAS = {
  corto: 'M78 140C70 90 110 38 160 38s90 52 82 102c4 30-6 56-18 66H96c-12-10-22-36-18-66z',
  largo: 'M76 130C66 80 110 36 160 36s94 44 84 94c6 70 10 140-8 186-16 14-36 6-40-16h-72c-4 22-24 30-40 16-18-46-14-116-8-186z',
  media: 'M76 132C66 82 110 36 160 36s94 46 84 96c4 40 2 76-10 100-14 8-28 4-34-8H120c-6 12-20 16-34 8-12-24-14-60-10-100z',
};
const FLEQUILLO = {
  punta: 'M80 136C74 72 116 40 160 40s86 32 80 96l-10-24-8 20-10-36-14 26-12-36-14 34-12-36-14 34-14-30-10 36-14-28-10 38-8-24z',
  suave: 'M80 142C72 70 116 38 162 38s86 34 78 104c-8-20-14-32-26-42-4 18-14 26-28 30 4-16 2-28-4-36-14 20-42 32-70 34 6-12 8-22 6-30-14 12-26 28-38 44z',
  raya: 'M80 140C72 72 114 38 160 38c48 0 88 34 80 102-10-22-20-36-34-46 0 14-6 26-16 34 2-14-2-28-10-38-20 14-48 26-82 28 10-10 16-22 16-34-14 14-24 32-34 56z',
};

function cara(c, id) {
  const ojo = (x) => `<g>
    <ellipse cx="${x}" cy="146" rx="13.5" ry="18" fill="url(#iris${id})" stroke="${TINTA}" stroke-width="2.6"/>
    <ellipse cx="${x}" cy="150" rx="6.5" ry="8.5" fill="${c.pupila || TINTA}"/>
    <circle cx="${x - 5}" cy="139" r="5.2" fill="#fff"/><circle cx="${x + 5}" cy="155" r="2.4" fill="#fff"/>
    <path d="M${x - 17} 133q17-14 34-1" fill="none" stroke="${TINTA}" stroke-width="5" stroke-linecap="round"/>
    <path d="M${x - 12} ${c.cejas || 112}q12-6 24-1" fill="none" stroke="${c.peloSombra}" stroke-width="3.4" stroke-linecap="round"/></g>`;
  const boca = c.boca === 'grito' ? `<path d="M151 176q9 12 18 0z" fill="#c8506a" ${T} stroke-width="2.4"/>`
    : c.boca === 'serena' ? `<path d="M154 180q6 3 12 0" fill="none" stroke="${TINTA}" stroke-width="2.6" stroke-linecap="round"/>`
      : `<path d="M151 177q9 9 18 0" fill="none" stroke="${TINTA}" stroke-width="2.6" stroke-linecap="round"/>`;
  return `${ojo(127)}${ojo(193)}
    <ellipse cx="110" cy="172" rx="12" ry="6" fill="#ff8fa6" opacity=".42"/><ellipse cx="210" cy="172" rx="12" ry="6" fill="#ff8fa6" opacity=".42"/>
    ${boca}`;
}

const CABEZA = 'M86 130C86 82 120 58 160 58s74 24 74 72c0 40-28 68-74 70-46-2-74-30-74-70z';

// ------------------------------------------------------------------ las clases
// pose: donde quedan las manos (los brazos se doblan hacia ellas)
const CLASES = {
  warrior: {
    nombre: 'Warrior', pelo: '#e0703f', peloSombra: '#a9462a', iris: ['#2f6fd6', '#8fd0ff'], peloAtras: 'corto', flequillo: 'punta',
    ropa: '#7c9fe0', ropaSombra: '#5a78bd', adorno: '#f4c24e', piernas: '#4a4f7a', botas: '#7a4b35',
    ala: ['#ffffff', '#dfe6ff'], alaLinea: '#bcc6ef', manoI: [108, 282], manoD: [214, 268], boca: 'grito',
  },
  hunter: {
    nombre: 'Hunter', pelo: '#3fae8a', peloSombra: '#23775d', iris: ['#8a5a1c', '#f2c063'], peloAtras: 'corto', flequillo: 'raya', cola: true,
    ropa: '#8cc56a', ropaSombra: '#5f9a45', adorno: '#c8874a', piernas: '#5a4636', botas: '#6d4a33',
    ala: ['#ffffff', '#e0f3e6'], alaLinea: '#b9dcc6', manoI: [74, 262], manoD: [214, 274],
  },
  mage: {
    nombre: 'Mage', pelo: '#9b8cf0', peloSombra: '#6a5bc4', iris: ['#7a3fc8', '#f0a8ff'], peloAtras: 'largo', flequillo: 'suave',
    ropa: '#3d3f8f', ropaSombra: '#2a2b6a', adorno: '#f4c24e', piernas: '#2a2b6a', botas: '#2a2b6a', tunicaLarga: true,
    ala: ['#ffffff', '#e8e2ff'], alaLinea: '#c8bff2', manoI: [108, 280], manoD: [242, 256], boca: 'serena',
  },
  priest: {
    nombre: 'Priest', pelo: '#f6d47a', peloSombra: '#d19f3c', iris: ['#2a8bb0', '#9ff0ff'], peloAtras: 'largo', flequillo: 'suave', aureola: true,
    ropa: '#fbfbff', ropaSombra: '#d7ddf5', adorno: '#5aa6e6', piernas: '#fbfbff', botas: '#d7ddf5', tunicaLarga: true,
    ala: ['#ffffff', '#fff2cf'], alaLinea: '#ecd59a', manoI: [104, 276], manoD: [244, 262], boca: 'serena',
  },
  spellsword: {
    nombre: 'Spellsword', pelo: '#c2cdea', peloSombra: '#8391bd', iris: ['#1a8a9a', '#7ff5e8'], peloAtras: 'media', flequillo: 'raya',
    ropa: '#6b4fa8', ropaSombra: '#4c3584', adorno: '#5fe0d0', piernas: '#33305a', botas: '#33305a',
    ala: ['#ffffff', '#ddf6f6'], alaLinea: '#a9dcdc', manoI: [106, 282], manoD: [226, 266],
  },
  fighter: {
    nombre: 'Fighter', pelo: '#f28aa9', peloSombra: '#c4587a', iris: ['#c2402c', '#ffc27a'], peloAtras: 'corto', flequillo: 'punta', rodetes: true,
    ropa: '#f2f2f8', ropaSombra: '#d5d7ea', adorno: '#e2475e', piernas: '#3b3f6e', botas: '#e2475e',
    ala: ['#ffffff', '#ffe3ea'], alaLinea: '#f0bccb', manoI: [96, 236], manoD: [222, 270], boca: 'grito',
  },
};
export const CLASES_ARTE = CLASES;

function degradados(c, id) {
  return `<defs>
    <linearGradient id="iris${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c.iris[0]}"/><stop offset="1" stop-color="${c.iris[1]}"/></linearGradient>
    <linearGradient id="ala${id}" x1="0" y1="0" x2="1" y2="1"><stop offset=".2" stop-color="${c.ala[0]}"/><stop offset="1" stop-color="${c.ala[1]}"/></linearGradient>
    <linearGradient id="hoja${id}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#dfe8f7"/><stop offset="1" stop-color="#a9b8d6"/></linearGradient>
    <linearGradient id="cristal${id}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#3cc9c0"/><stop offset=".6" stop-color="#9ff7ef"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
    <radialGradient id="brillo${id}"><stop offset="0" stop-color="#fff7c2" stop-opacity=".95"/><stop offset="1" stop-color="#fff7c2" stop-opacity="0"/></radialGradient>
  </defs>`;
}

// la ropa: torso, falda (corta o tunica larga) y lo propio de cada clase
function ropa(k, c) {
  const torso = `<path d="M124 210c14-8 58-8 72 0l6 56c-20 10-64 10-84 0z" fill="${c.ropa}" ${T}/>
    <path d="M178 212l10 54c-10 4-22 6-30 6l2-62z" fill="${c.ropaSombra}" opacity=".55"/>`;
  const falda = c.tunicaLarga
    ? `<path d="M120 262c20 10 60 10 80 0l34 92c-40 18-108 18-148 0z" fill="${c.ropa}" ${T}/>
       <path d="M176 270l26-8 32 92c-16 7-34 10-52 12z" fill="${c.ropaSombra}" opacity=".55"/>
       <path d="M90 346c40 16 100 16 140 0" fill="none" stroke="${c.adorno}" stroke-width="5"/>`
    : `<path d="M120 262c20 10 60 10 80 0l22 52c-34 14-90 14-124 0z" fill="${c.ropa}" ${T}/>
       <path d="M176 270l24-8 22 52c-14 6-30 8-44 9z" fill="${c.ropaSombra}" opacity=".55"/>`;
  const cinto = `<path d="M120 262c20 10 60 10 80 0" fill="none" stroke="${TINTA}" stroke-width="12" stroke-linecap="round"/>
    <path d="M120 262c20 10 60 10 80 0" fill="none" stroke="${c.adorno}" stroke-width="7" stroke-linecap="round"/>
    <rect x="152" y="262" width="16" height="13" rx="3" fill="${c.adorno}" ${T} stroke-width="2.4"/>`;
  const extra = {
    warrior: `<path d="M126 214l34 22 34-22" fill="none" stroke="${c.adorno}" stroke-width="5" stroke-linejoin="round"/>
      <circle cx="160" cy="246" r="8" fill="${c.adorno}" ${T} stroke-width="2.4"/>`,
    hunter: `<path d="M190 210L128 266" stroke="${TINTA}" stroke-width="11" stroke-linecap="round"/><path d="M190 210L128 266" stroke="${c.adorno}" stroke-width="6" stroke-linecap="round"/>
      <path d="M124 212l36 20 36-20" fill="none" stroke="#f7f1de" stroke-width="5" stroke-linejoin="round"/>`,
    mage: `<path d="M136 208l24 40 24-40" fill="#f6f3ff" ${T} stroke-width="2.4"/><path d="M160 248v20" stroke="${c.adorno}" stroke-width="4"/>
      <path d="M118 318l3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1zM196 300l2 5 5 1-4 3 1 5-4-2-4 2 1-5-4-3 5-1z" fill="${c.adorno}"/>`,
    priest: `<path d="M140 210c4 24 36 24 40 0" fill="none" stroke="${c.adorno}" stroke-width="5"/>
      <path d="M160 226v40M150 240h20" stroke="${c.adorno}" stroke-width="5" stroke-linecap="round"/>
      <path d="M150 276v74M170 276v74" stroke="${c.adorno}" stroke-width="4" opacity=".7"/>`,
    spellsword: `<path d="M124 212l36 30 36-30" fill="#efeaff" ${T} stroke-width="2.4"/>
      <path d="M150 262l-14 66 24-30 24 30-14-66" fill="${c.ropaSombra}" ${T} stroke-width="2.4"/>
      <circle cx="160" cy="232" r="6" fill="${c.adorno}" ${T} stroke-width="2.2"/>`,
    fighter: `<path d="M136 210c8 14 40 14 48 0" fill="none" stroke="${c.adorno}" stroke-width="5"/>
      <path d="M160 214v48" stroke="${c.adorno}" stroke-width="4"/><circle cx="160" cy="232" r="3" fill="${c.adorno}"/><circle cx="160" cy="248" r="3" fill="${c.adorno}"/>
      <path d="M148 272l-6 40h36l-6-40" fill="${c.adorno}" ${T} stroke-width="2.4"/>`,
  }[k];
  return torso + (k === 'spellsword' ? '' : '') + falda + cinto + extra;
}

// lo que va detras del cuerpo (capa, carcaj, cola de caballo)
function atras(k, c) {
  if (k === 'warrior') return `<path d="M128 212c-24 40-40 100-42 140 30 12 50 8 74 0 24 8 44 12 74 0-2-40-18-100-42-140z" fill="#d8424f" ${T}/>
    <path d="M160 224l2 128c18 6 36 6 58 0-4-44-16-96-30-128z" fill="#a52a3a" opacity=".6"/>`;
  if (k === 'hunter') return `<g transform="rotate(-24 220 210)"><rect x="210" y="150" width="26" height="86" rx="8" fill="#b47a45" ${T}/>
    <path d="M214 150l-4-22M223 150l0-26M232 150l4-22" stroke="${TINTA}" stroke-width="3"/>
    <path d="M206 128l8-10 6 10zM218 124l5-12 5 12zM230 128l6-10 8 10z" fill="#fff" ${T} stroke-width="2"/></g>`;
  if (k === 'spellsword') return `<circle cx="160" cy="236" r="128" fill="none" stroke="${c.adorno}" stroke-width="2" opacity=".55" stroke-dasharray="2 10"/>
    <circle cx="160" cy="236" r="112" fill="none" stroke="${c.adorno}" stroke-width="1.5" opacity=".4"/>`;
  return '';
}

function arma(k, c, id) {
  const [dx, dy] = c.manoD, [ix, iy] = c.manoI;
  if (k === 'warrior') return `<g transform="rotate(18 ${dx} ${dy})">
      <path d="M${dx - 9} ${dy - 24}L${dx - 7} ${dy - 176}L${dx} ${dy - 198}L${dx + 7} ${dy - 176}L${dx + 9} ${dy - 24}z" fill="url(#hoja${id})" ${T}/>
      <path d="M${dx} ${dy - 186}V${dy - 30}" stroke="#ffffff" stroke-width="2" opacity=".8"/>
      <rect x="${dx - 26}" y="${dy - 30}" width="52" height="11" rx="5" fill="${c.adorno}" ${T}/>
      <rect x="${dx - 5}" y="${dy - 20}" width="10" height="30" rx="4" fill="#7a4b35" ${T}/>
      <circle cx="${dx}" cy="${dy + 14}" r="7" fill="${c.adorno}" ${T}/></g>`;
  if (k === 'hunter') return `<g>
      <path d="M${ix + 8} ${iy - 104}C${ix - 34} ${iy - 60} ${ix - 34} ${iy + 60} ${ix + 8} ${iy + 104}" fill="none" stroke="${TINTA}" stroke-width="13" stroke-linecap="round"/>
      <path d="M${ix + 8} ${iy - 104}C${ix - 34} ${iy - 60} ${ix - 34} ${iy + 60} ${ix + 8} ${iy + 104}" fill="none" stroke="#c8874a" stroke-width="7" stroke-linecap="round"/>
      <path d="M${ix + 8} ${iy - 104}L${ix + 8} ${iy + 104}" stroke="#f7f1de" stroke-width="2"/>
</g>`;
  if (k === 'mage') return `<g>
      ${miembro(`M${dx} ${dy - 120}L${dx + 4} ${dy + 100}`, '#8a5a34', 8)}
      <circle cx="${dx - 2}" cy="${dy - 132}" r="34" fill="url(#brillo${id})"/>
      <path d="M${dx + 14} ${dy - 158}a26 26 0 1 0 6 40 20 20 0 1 1-6-40z" fill="${c.adorno}" ${T}/>
      <circle cx="${dx - 4}" cy="${dy - 132}" r="9" fill="#f0a8ff" ${T} stroke-width="2.4"/></g>`;
  if (k === 'priest') return `<g>
      ${miembro(`M${dx} ${dy - 110}L${dx + 2} ${dy + 104}`, '#f1e6c8', 8)}
      <circle cx="${dx}" cy="${dy - 132}" r="40" fill="url(#brillo${id})"/>
      <circle cx="${dx}" cy="${dy - 132}" r="20" fill="none" stroke="${TINTA}" stroke-width="10"/>
      <circle cx="${dx}" cy="${dy - 132}" r="20" fill="none" stroke="#f4c24e" stroke-width="5"/>
      <path d="M${dx - 20} ${dy - 118}c-14-2-24 6-26 16 12 0 20-4 26-10zM${dx + 20} ${dy - 118}c14-2 24 6 26 16-12 0-20-4-26-10z" fill="#fff" ${T} stroke-width="2.2"/>
      <circle cx="${dx}" cy="${dy - 132}" r="6" fill="#9ff0ff" ${T} stroke-width="2"/></g>`;
  if (k === 'spellsword') return `<g transform="rotate(24 ${dx} ${dy})">
      <circle cx="${dx}" cy="${dy - 110}" r="46" fill="url(#brillo${id})" opacity=".7"/>
      <path d="M${dx - 10} ${dy - 22}L${dx - 6} ${dy - 170}L${dx} ${dy - 200}L${dx + 6} ${dy - 170}L${dx + 10} ${dy - 22}z" fill="url(#cristal${id})" ${T}/>
      <path d="M${dx} ${dy - 186}V${dy - 34}" stroke="#ffffff" stroke-width="2.4" opacity=".9"/>
      <path d="M${dx - 22} ${dy - 22}l22-10 22 10-22 8z" fill="${c.ropa}" ${T}/>
      <rect x="${dx - 5}" y="${dy - 16}" width="10" height="26" rx="4" fill="#33305a" ${T}/></g>
      <path d="M${dx + 34} ${dy - 150}l3 8 8 3-8 3-3 8-3-8-8-3 8-3zM${dx - 30} ${dy - 196}l2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#9ff7ef"/>`;
  if (k === 'fighter') return '';
  return '';
}

function manos(k, c) {
  const [dx, dy] = c.manoD, [ix, iy] = c.manoI;
  if (k === 'fighter') {
    const puno = (x, y) => `<rect x="${x - 15}" y="${y - 14}" width="30" height="28" rx="10" fill="${c.adorno}" ${T}/>
      <path d="M${x - 8} ${y - 14}v10M${x} ${y - 14}v10M${x + 8} ${y - 14}v10" stroke="${TINTA}" stroke-width="2.4"/>
      <rect x="${x - 13}" y="${y + 6}" width="26" height="10" rx="4" fill="#f4c24e" ${T} stroke-width="2.2"/>`;
    return puno(ix, iy) + puno(dx, dy);
  }
  return `<circle cx="${ix}" cy="${iy}" r="10" fill="${PIEL}" ${T}/><circle cx="${dx}" cy="${dy}" r="10" fill="${PIEL}" ${T}/>`;
}

function sombrero(k, c) {
  if (k === 'mage') return `<path d="M70 98c34-12 146-12 180 0-20 16-160 16-180 0z" fill="${c.ropa}" ${T}/>
    <path d="M104 92C116 60 138 18 196 -10c-14 26-12 46-4 62 6 14 18 30 24 42-40 10-80 8-112-2z" fill="${c.ropa}" ${T}/>
    <path d="M108 86c34 8 72 8 104 0" fill="none" stroke="${c.adorno}" stroke-width="7"/>
    <path d="M150 50l4 9 10 1-7 7 2 10-9-5-9 5 2-10-7-7 10-1z" fill="${c.adorno}" ${T} stroke-width="2"/>`;
  if (k === 'priest') return `<ellipse cx="160" cy="26" rx="46" ry="11" fill="none" stroke="#f4c24e" stroke-width="7" opacity=".95"/>
    <ellipse cx="160" cy="26" rx="46" ry="11" fill="none" stroke="#fff7c2" stroke-width="2"/>`;
  if (k === 'fighter') return `<path d="M86 104c40-12 108-12 148 0" fill="none" stroke="${TINTA}" stroke-width="13" stroke-linecap="round"/>
    <path d="M86 104c40-12 108-12 148 0" fill="none" stroke="${c.adorno}" stroke-width="8" stroke-linecap="round"/>
    <path d="M232 104c18 4 34 16 40 34-14-4-26-10-34-20 4 14 2 28-6 38-2-18-6-34-12-46z" fill="${c.adorno}" ${T}/>`;
  if (k === 'warrior') return `<path d="M96 96c30-18 98-18 128 0" fill="none" stroke="${TINTA}" stroke-width="11" stroke-linecap="round"/>
    <path d="M96 96c30-18 98-18 128 0" fill="none" stroke="#b8c6e6" stroke-width="6" stroke-linecap="round"/>
    <path d="M160 76l8 14h-16z" fill="${c.adorno}" ${T} stroke-width="2.2"/>
    <path d="M92 100c-20-14-30-34-28-52 14 8 24 22 30 36M228 100c20-14 30-34 28-52-14 8-24 22-30 36" fill="#fff" ${T} stroke-width="2.4"/>`;
  if (k === 'hunter') return `<path d="M210 70c14-10 30-12 44-6-8 4-14 10-16 18" fill="#8cc56a" ${T} stroke-width="2.4"/>
    <path d="M214 74c10-2 22 0 30 6" stroke="${TINTA}" stroke-width="2" fill="none"/>`;
  if (k === 'spellsword') return `<path d="M120 66l6-14 6 14M190 62l6-14 6 14" fill="none"/>
    <path d="M226 116c10 4 14 14 12 26" stroke="${c.adorno}" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="238" cy="146" r="5" fill="${c.adorno}" ${T} stroke-width="2"/>`;
  return '';
}

function extrasPelo(c) {
  let s = '';
  if (c.cola) s += `<path d="M218 66c48-16 82 30 70 92-6 34 4 62 22 82-38 2-62-34-60-80 2-40-8-66-32-80z" fill="${c.pelo}" ${T}/>
    <path d="M238 82c24 6 38 36 30 76-4 22 0 42 10 58-18-6-30-30-28-58 2-34-2-58-12-76z" fill="${c.peloSombra}" opacity=".45"/>`;
  if (c.rodetes) s += `<circle cx="98" cy="62" r="28" fill="${c.pelo}" ${T}/><circle cx="222" cy="62" r="28" fill="${c.pelo}" ${T}/>
    <path d="M84 50c8-8 20-10 30-6M208 44c10-4 22-2 30 6" stroke="#fff" stroke-width="4" opacity=".45" fill="none" stroke-linecap="round"/>`;
  return s;
}

// el personaje entero. op.recorte: 'cara' para el retrato de las pestanas
export function angel(k, op = {}) {
  const c = CLASES[k];
  const id = `${k}${++serie}`;
  const vb = op.recorte === 'cara' ? '62 18 196 196' : '0 -20 320 440';
  const brazoI = `M128 222Q${c.manoI[0] - 10} ${(222 + c.manoI[1]) / 2} ${c.manoI[0]} ${c.manoI[1]}`;
  const brazoD = `M192 222Q${c.manoD[0] + 10} ${(222 + c.manoD[1]) / 2} ${c.manoD[0]} ${c.manoD[1]}`;
  const largo = c.tunicaLarga;
  return `<svg class="angel angel-${k}${op.clase ? ' ' + op.clase : ''}" viewBox="${vb}" ${op.etiqueta === '' ? 'aria-hidden="true"' : `role="img" aria-label="${op.etiqueta || c.nombre}"`}>
  ${degradados(c, id)}
  <ellipse class="sombra-piso" cx="160" cy="384" rx="86" ry="12" fill="${TINTA}" opacity=".14"/>
  ${alas(c, id)}
  ${atras(k, c)}
  <path d="${PELO_ATRAS[c.peloAtras]}" fill="${c.pelo}" ${T}/>
  ${largo ? '' : `${miembro('M150 300L146 352', c.piernas, 15)}${miembro('M170 300L174 352', c.piernas, 15)}`}
  <path d="M126 346h28v18c0 8-4 12-12 12h-22c-8 0-8-8-2-12z" fill="${c.botas}" ${T}/>
  <path d="M194 346h-28v18c0 8 4 12 12 12h22c8 0 8-8 2-12z" fill="${c.botas}" ${T}/>
  ${ropa(k, c)}
  <rect x="150" y="190" width="20" height="24" fill="${PIEL_S}" ${T}/>
  ${miembro(brazoI, c.ropa === '#fbfbff' || c.ropa === '#f2f2f8' ? c.ropa : c.ropa, 17)}
  ${miembro(brazoD, c.ropa, 17)}
  <path d="${CABEZA}" fill="${PIEL}" ${T}/>
  <path d="M210 150c-6 32-26 46-50 50 30 0 64-16 70-58z" fill="${PIEL_S}" opacity=".5"/>
  ${cara(c, id)}
  ${extrasPelo(c)}
  <path d="${FLEQUILLO[c.flequillo]}" fill="${c.pelo}" ${T}/>
  <path d="M112 66q48-22 98 0" fill="none" stroke="#fff" stroke-width="6" opacity=".4" stroke-linecap="round"/>
  ${sombrero(k, c)}
  ${arma(k, c, id)}
  ${manos(k, c)}
</svg>`;
}

// ------------------------------------------------------------------ mascotas
// pompon: una bolita de nube con alitas; estrellita: un conejito-estrella; dragoncito
export function mascota(tipo, op = {}) {
  const cls = `mascota${op.clase ? ' ' + op.clase : ''}`;
  if (tipo === 'pompon') return `<svg class="${cls}" viewBox="0 0 120 100" aria-hidden="true">
    <ellipse cx="60" cy="94" rx="30" ry="5" fill="${TINTA}" opacity=".12"/>
    <path d="M30 50c-18-6-26-24-18-30 10 2 18 12 22 22M90 50c18-6 26-24 18-30-10 2-18 12-22 22" fill="#fff" ${T}/>
    <path d="M60 84c-24 0-40-12-40-30 0-12 8-20 18-22 2-12 12-20 22-20s20 8 22 20c10 2 18 10 18 22 0 18-16 30-40 30z" fill="#fff" ${T}/>
    <circle cx="48" cy="54" r="5" fill="${TINTA}"/><circle cx="72" cy="54" r="5" fill="${TINTA}"/><circle cx="46.5" cy="52" r="1.8" fill="#fff"/><circle cx="70.5" cy="52" r="1.8" fill="#fff"/>
    <path d="M55 64q5 5 10 0" fill="none" stroke="${TINTA}" stroke-width="2.4" stroke-linecap="round"/>
    <ellipse cx="40" cy="64" rx="6" ry="3" fill="#ff8fa6" opacity=".5"/><ellipse cx="80" cy="64" rx="6" ry="3" fill="#ff8fa6" opacity=".5"/></svg>`;
  if (tipo === 'estrella') return `<svg class="${cls}" viewBox="0 0 120 110" aria-hidden="true">
    <ellipse cx="60" cy="104" rx="28" ry="5" fill="${TINTA}" opacity=".12"/>
    <path d="M44 34c-6-18-2-30 6-32 8 6 8 20 4 32M76 34c6-18 2-30-6-32-8 6-8 20-4 32" fill="#ffe7a8" ${T}/>
    <path d="M60 24l10 22 24 3-18 16 5 24-21-12-21 12 5-24-18-16 24-3z" fill="#ffd25e" ${T}/>
    <circle cx="52" cy="54" r="4" fill="${TINTA}"/><circle cx="68" cy="54" r="4" fill="${TINTA}"/><circle cx="51" cy="52.5" r="1.4" fill="#fff"/><circle cx="67" cy="52.5" r="1.4" fill="#fff"/>
    <path d="M56 62q4 4 8 0" fill="none" stroke="${TINTA}" stroke-width="2.2" stroke-linecap="round"/></svg>`;
  return `<svg class="${cls}" viewBox="0 0 140 120" aria-hidden="true">
    <ellipse cx="70" cy="114" rx="34" ry="5" fill="${TINTA}" opacity=".12"/>
    <path d="M96 84c22 0 34 10 36 24-10-6-22-6-32-2z" fill="#7fd3b0" ${T}/>
    <path d="M44 50C28 30 30 14 40 6c4 14 14 22 26 26M94 50c16-20 14-36 4-44-4 14-14 22-26 26" fill="#c9f2e2" ${T}/>
    <path d="M70 108c-26 0-40-14-40-34s14-36 40-36 40 16 40 36-14 34-40 34z" fill="#7fd3b0" ${T}/>
    <path d="M70 104c-14 0-20-8-20-18s8-16 20-16 20 6 20 16-6 18-20 18z" fill="#e9fbf2" ${T} stroke-width="2.4"/>
    <path d="M52 40l-4-12 10 6M88 40l4-12-10 6" fill="#ffd25e" ${T} stroke-width="2.4"/>
    <circle cx="57" cy="60" r="5" fill="${TINTA}"/><circle cx="83" cy="60" r="5" fill="${TINTA}"/><circle cx="55.5" cy="58" r="1.8" fill="#fff"/><circle cx="81.5" cy="58" r="1.8" fill="#fff"/>
    <path d="M64 70q6 5 12 0" fill="none" stroke="${TINTA}" stroke-width="2.4" stroke-linecap="round"/></svg>`;
}

// ------------------------------------------------------------------ islas
// una isla flotante grande con columnas de templo, cascada y pasto; ancho en px
export function isla(op = {}) {
  const id = `isla${++serie}`;
  return `<svg class="isla-grande${op.clase ? ' ' + op.clase : ''}" viewBox="0 0 600 300" aria-hidden="true" preserveAspectRatio="xMidYMid meet">
  <defs>
    <linearGradient id="roca${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--roca-a)"/><stop offset="1" stop-color="var(--roca-b)"/></linearGradient>
    <linearGradient id="agua${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bfeaff"/><stop offset="1" stop-color="#bfeaff" stop-opacity="0"/></linearGradient>
  </defs>
  <path d="M40 96h520c-20 70-90 120-170 150-30 40-70 54-90 54s-60-14-90-54C130 216 60 166 40 96z" fill="url(#roca${id})" ${T}/>
  <path d="M120 150c40 20 80 26 120 22M330 196c40-6 90-26 130-56M220 236c30 10 70 12 100 2" fill="none" stroke="${TINTA}" stroke-width="2.4" opacity=".35" stroke-linecap="round"/>
  <path d="M396 100h22v150c0 10-22 10-22 0z" fill="url(#agua${id})"/>
  <path d="M30 100c0-20 30-30 70-30 20-14 60-18 90-8 30-14 90-16 130-2 30-12 90-12 120 2 40-4 100 8 110 38z" fill="var(--pasto)" ${T}/>
  <path d="M60 90c40-12 120-14 160-6M300 80c50-10 120-8 170 4" fill="none" stroke="#fff" stroke-width="5" opacity=".35" stroke-linecap="round"/>
  <g class="templo">
    <path d="M226 18l74-26 74 26z" fill="var(--marmol)" ${T}/>
    <rect x="232" y="18" width="136" height="12" fill="var(--marmol)" ${T}/>
    ${[246, 274, 302, 330, 352].map((x) => `<rect x="${x}" y="30" width="14" height="46" fill="var(--marmol)" ${T} stroke-width="2.4"/>`).join('')}
    <rect x="222" y="74" width="156" height="12" rx="3" fill="var(--marmol)" ${T}/>
  </g>
  <g fill="var(--flor)"><circle cx="110" cy="80" r="5"/><circle cx="128" cy="86" r="4"/><circle cx="470" cy="84" r="5"/><circle cx="500" cy="78" r="4"/><circle cx="420" cy="88" r="4"/></g>
</svg>`;
}

// el borde de nubes que separa secciones (ancho completo)
export const MAR_NUBES = `<svg viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden="true"><path d="M0 90V58c30-30 80-34 112-12 22-34 84-44 120-12 34-28 96-26 124 4 30-36 102-36 132 0 40-28 98-26 128 6 30-30 104-30 128 2 42-24 92-22 120 8 34-34 100-34 128 0 30-26 86-26 116-2 34-28 94-26 122 6 30-24 82-24 112 0 30-18 70-18 98 2V90z"/></svg>`;
