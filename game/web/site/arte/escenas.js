// Los fondos pintados del sitio: el cielo de la portada (dia y noche) con nubes, islas flotantes con templos, la plaza
// de marmol de Celestial Athens con cerezos, petalos y destellos; y fondos chicos para las paginas interiores.
// Todo con azar fijo (semilla) para que cada render salga igual.
import { Lienzo } from './pintura.js';

function azar(semilla) {
  let a = semilla >>> 0;
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const PALETAS = {
  dia: {
    cielo: [[0, '#2f8fe0'], [0.42, '#7cc6fb'], [0.72, '#cfeeff'], [1, '#fff4f4']],
    sol: '#fffbe6', solHalo: '#fff1c4', nube: '#ffffff', nubeSombra: '#b9d4ee', nubeLejos: '#e6f3ff',
    roca: ['#e8d2b8', '#a98b78'], pasto: '#a6e0a8', marmol: ['#fffaf2', '#e9dccb', '#c9b7a4'], linea: '#a08470',
    cerezo: ['#ffe4ec', '#f7b9cc', '#e98aa8'], tronco: '#8a6458', petalo: '#ffc4d6', velo: '#ffffff',
  },
  noche: {
    cielo: [[0, '#0d1238'], [0.45, '#25286a'], [0.75, '#5a4790'], [1, '#c48ab8']],
    sol: '#fffbe6', solHalo: '#c9c4ff', nube: '#6a6aa8', nubeSombra: '#2e2c66', nubeLejos: '#4a4888',
    roca: ['#7a6a88', '#3a3050'], pasto: '#4f8a7a', marmol: ['#d9d4ec', '#a9a2c8', '#7a7298'], linea: '#5a5078',
    cerezo: ['#ffd6ea', '#d98ab8', '#9a4a88'], tronco: '#4a3448', petalo: '#ffc4e6', velo: '#b9b4ff',
  },
};

// un cumulo de nubes: circulos superpuestos, panza sombreada y borde de luz arriba
function nube(lz, x, y, w, r, P, op = {}) {
  const n = Math.round(6 + w / 60), bolas = [];
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1), cx = x + (t - 0.5) * w, alto = Math.sin(t * Math.PI);
    bolas.push([cx + (r() - 0.5) * 30, y - alto * w * 0.16 - r() * 20, w * (0.12 + alto * 0.1 + r() * 0.05)]);
  }
  const circulos = (dy = 0, k = 1) => bolas.map(([cx, cy, rr]) => `<circle cx="${cx.toFixed(1)}" cy="${(cy + dy).toFixed(1)}" r="${(rr * k).toFixed(1)}"/>`).join('');
  const base = `<rect x="${x - w / 2}" y="${y - 10}" width="${w}" height="${w * 0.12}" rx="${w * 0.06}"/>`;
  return `<g opacity="${op.o ?? 1}" ${op.b ? lz.blur(op.b) : ''}>
    <g fill="${P.nubeSombra}">${circulos(10)}${base}</g>
    <g fill="${op.color || P.nube}">${circulos(-4, 0.94)}</g>
    <g fill="#ffffff" opacity=".7">${circulos(-12, 0.7)}</g></g>`;
}

// una isla flotante a lo lejos con un templo de columnas
function islaLejana(lz, x, y, s, P, templo = true) {
  const c = (n) => n * s;
  return `<g transform="translate(${x} ${y})">
    <ellipse cx="0" cy="${c(40)}" rx="${c(150)}" ry="${c(30)}" fill="${P.velo}" opacity=".35" ${lz.blur(4)}/>
    <path d="M${c(-150)} 0H${c(150)}C${c(130)} ${c(60)} ${c(60)} ${c(110)} 0 ${c(170)}C${c(-60)} ${c(110)} ${c(-130)} ${c(60)} ${c(-150)} 0Z" fill="${lz.lin([[0, P.roca[0]], [1, P.roca[1]]])}"/>
    <path d="M${c(-156)} ${c(4)}C${c(-150)} ${c(-16)} ${c(150)} ${c(-16)} ${c(156)} ${c(4)}Q0 ${c(20)} ${c(-156)} ${c(4)}Z" fill="${P.pasto}"/>
    <path d="M${c(60)} ${c(10)}h${c(10)}v${c(120)}h${c(-10)}z" fill="#ffffff" opacity=".6"/>
    ${templo ? `<g fill="${P.marmol[0]}" stroke="${P.linea}" stroke-width="${Math.max(0.8, s * 1.2)}">
      <path d="M${c(-60)} ${c(-50)}L0 ${c(-78)}L${c(60)} ${c(-50)}Z"/><rect x="${c(-60)}" y="${c(-50)}" width="${c(120)}" height="${c(8)}"/>
      ${[-50, -28, -6, 16, 38].map((cx) => `<rect x="${c(cx)}" y="${c(-42)}" width="${c(10)}" height="${c(38)}"/>`).join('')}
      <rect x="${c(-66)}" y="${c(-6)}" width="${c(132)}" height="${c(8)}"/></g>` : ''}
  </g>`;
}

// un cerezo: tronco con ramas, copa de racimos (cada racimo: mancha oscura de fondo, cuerpo rosa y luces claras
// desenfocadas) y florcitas nitidas en el borde
function cerezo(lz, x, y, s, P, r) {
  const racimos = [];
  for (let i = 0; i < 44; i++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()) * 170 * s;
    racimos.push([x + Math.cos(a) * d * 1.35, y - 220 * s + Math.sin(a) * d * 0.62, (22 + r() * 34) * s]);
  }
  racimos.sort((p, q) => p[1] - q[1]);
  const flores = [];
  for (let i = 0; i < 70; i++) {
    const a = r() * Math.PI * 2, d = (0.75 + r() * 0.3) * 170 * s;
    const fx = x + Math.cos(a) * d * 1.35, fy = y - 220 * s + Math.sin(a) * d * 0.62, fr = (3 + r() * 4) * s;
    flores.push(`<g transform="translate(${fx.toFixed(0)} ${fy.toFixed(0)})" fill="${P.cerezo[0]}">${[0, 72, 144, 216, 288].map((g) => `<ellipse cx="0" cy="${-fr}" rx="${(fr * 0.7).toFixed(1)}" ry="${fr.toFixed(1)}" transform="rotate(${g})"/>`).join('')}<circle r="${(fr * 0.4).toFixed(1)}" fill="${P.cerezo[2]}"/></g>`);
  }
  const rama = (x1, y1, x2, y2, w) => `<path d="M${x1} ${y1}Q${(x1 + x2) / 2 + 20 * s} ${(y1 + y2) / 2} ${x2} ${y2}" stroke="${P.tronco}" stroke-width="${w * s}" fill="none" stroke-linecap="round"/>`;
  return `<g>
    <path d="M${x - 16 * s} ${y + 170 * s}C${x - 10 * s} ${y + 60 * s} ${x - 24 * s} ${y - 40 * s} ${x - 6 * s} ${y - 120 * s}L${x + 12 * s} ${y - 120 * s}C${x + 22 * s} ${y - 40 * s} ${x + 14 * s} ${y + 60 * s} ${x + 20 * s} ${y + 170 * s}Z"
      fill="${lz.lin([[0, P.tronco], [1, '#5a3e3a']], [0, 0, 1, 0])}"/>
    ${rama(x, y - 100 * s, x - 150 * s, y - 230 * s, 14)}${rama(x, y - 110 * s, x + 160 * s, y - 250 * s, 13)}${rama(x, y - 120 * s, x + 10 * s, y - 300 * s, 11)}
    <g ${lz.blur(2)}>${racimos.map(([cx, cy, rr]) => `<circle cx="${(cx + 6).toFixed(0)}" cy="${(cy + 10).toFixed(0)}" r="${rr.toFixed(0)}" fill="${P.cerezo[2]}" opacity=".85"/>`).join('')}</g>
    <g ${lz.blur(1)}>${racimos.map(([cx, cy, rr]) => `<circle cx="${cx.toFixed(0)}" cy="${cy.toFixed(0)}" r="${(rr * 0.9).toFixed(0)}" fill="${P.cerezo[1]}"/>`).join('')}</g>
    <g ${lz.blur(2)}>${racimos.map(([cx, cy, rr]) => `<circle cx="${(cx - rr * 0.25).toFixed(0)}" cy="${(cy - rr * 0.3).toFixed(0)}" r="${(rr * 0.5).toFixed(0)}" fill="${P.cerezo[0]}" opacity=".9"/>`).join('')}</g>
    ${flores.join('')}
  </g>`;
}

const petalo = (x, y, s, a, c) => `<path transform="translate(${x.toFixed(0)} ${y.toFixed(0)}) rotate(${a.toFixed(0)}) scale(${s.toFixed(2)})" d="M0 0C6 -10 18 -10 22 0C18 8 8 10 0 0Z" fill="${c}" opacity=".9"/>`;

// el fondo de la portada (1920 x 1080): cielo, sol, rayos, nubes, islas, plaza de marmol con columnas y cerezos
export function fondoPortada(modo = 'dia') {
  const P = PALETAS[modo], lz = new Lienzo(`fp-${modo}`), r = azar(modo === 'dia' ? 7 : 11);
  const W = 1920, H = 1080;
  const rayos = [];
  for (let i = 0; i < 14; i++) {
    const a = -150 + i * 11 + r() * 4;
    rayos.push(`<path d="M1380 230L${(1380 + Math.cos((a * Math.PI) / 180) * 2200).toFixed(0)} ${(230 + Math.sin((a * Math.PI) / 180) * 2200).toFixed(0)}L${(1380 + Math.cos(((a + 3) * Math.PI) / 180) * 2200).toFixed(0)} ${(230 + Math.sin(((a + 3) * Math.PI) / 180) * 2200).toFixed(0)}Z" fill="#ffffff" opacity="${(0.05 + r() * 0.07).toFixed(2)}"/>`);
  }
  const estrellas = modo === 'noche' ? Array.from({ length: 160 }, () => `<circle cx="${(r() * W).toFixed(0)}" cy="${(r() * H * 0.6).toFixed(0)}" r="${(0.6 + r() * 1.8).toFixed(1)}" fill="#fff" opacity="${(0.4 + r() * 0.6).toFixed(2)}"/>`).join('') : '';
  const petalos = Array.from({ length: 70 }, () => petalo(r() * W, 300 + r() * 780, 0.6 + r() * 1.3, r() * 360, P.petalo)).join('');
  const brillos = Array.from({ length: 10 }, () => lz.destello(r() * W, 120 + r() * 600, 6 + r() * 16)).join('');
  // la plaza: piso de marmol en perspectiva con baldosas y una fila de columnas al fondo
  const baldosas = [];
  for (let i = -12; i <= 12; i++) baldosas.push(`<path d="M960 760L${960 + i * 260} ${H + 40}" stroke="${P.linea}" stroke-width="1.6" opacity=".35"/>`);
  for (const y of [790, 830, 885, 955, 1045]) baldosas.push(`<path d="M0 ${y}H${W}" stroke="${P.linea}" stroke-width="1.6" opacity=".3"/>`);
  const columnas = [];
  for (let i = 0; i < 9; i++) {
    const x = 520 + i * 110;
    columnas.push(`<g><rect x="${x}" y="520" width="34" height="230" fill="${lz.lin([[0, P.marmol[0]], [0.6, P.marmol[1]], [1, P.marmol[2]]], [0, 0, 1, 0])}" stroke="${P.linea}" stroke-width="1.4"/>
      <rect x="${x - 8}" y="510" width="50" height="14" fill="${P.marmol[0]}" stroke="${P.linea}" stroke-width="1.4"/><rect x="${x - 8}" y="744" width="50" height="14" fill="${P.marmol[1]}" stroke="${P.linea}" stroke-width="1.4"/>
      ${[8, 16, 24].map((dx) => `<path d="M${x + dx} 528V744" stroke="${P.linea}" stroke-width="1" opacity=".35"/>`).join('')}</g>`);
  }
  const contenido = `
    <rect width="${W}" height="${H}" fill="${lz.lin(P.cielo)}"/>
    ${estrellas}
    <circle cx="1380" cy="230" r="620" fill="${lz.rad([[0, P.solHalo, modo === 'dia' ? 0.85 : 0.4], [0.35, P.solHalo, modo === 'dia' ? 0.35 : 0.15], [1, P.solHalo, 0]])}"/>
    ${modo === 'dia' ? rayos.join('') : ''}
    ${modo === 'dia' ? `<circle cx="1380" cy="230" r="90" fill="${P.sol}" ${lz.blur(3)}/><circle cx="1380" cy="230" r="70" fill="#ffffff"/>`
      : `<circle cx="1380" cy="230" r="80" fill="#fffbe6"/><circle cx="1414" cy="210" r="72" fill="#25286a"/><circle cx="1380" cy="230" r="150" fill="#c9c4ff" opacity=".25" ${lz.blur(4)}/>`}
    ${nube(lz, 240, 560, 760, r, P, { o: 0.9, b: 3, color: P.nubeLejos })}${nube(lz, 1700, 600, 820, r, P, { o: 0.9, b: 3, color: P.nubeLejos })}${nube(lz, 980, 640, 900, r, P, { o: 0.8, b: 3, color: P.nubeLejos })}
    ${islaLejana(lz, 330, 330, 0.9, P)}${islaLejana(lz, 1660, 420, 0.6, P)}${islaLejana(lz, 760, 210, 0.42, P, false)}${islaLejana(lz, 1120, 140, 0.32, P)}
    ${nube(lz, 120, 420, 420, r, P, { o: 0.95, b: 2 })}${nube(lz, 1840, 300, 380, r, P, { o: 0.9, b: 2 })}${nube(lz, 600, 470, 300, r, P, { o: 0.85, b: 2 })}
    <g ${lz.blur(2)} opacity=".85">${columnas.join('')}<rect x="480" y="490" width="1000" height="26" fill="${P.marmol[0]}" stroke="${P.linea}" stroke-width="1.4"/>
      <path d="M470 490L980 400L1490 490Z" fill="${P.marmol[0]}" stroke="${P.linea}" stroke-width="1.4"/></g>
    <rect x="0" y="752" width="${W}" height="${H - 752}" fill="${lz.lin([[0, P.marmol[1]], [0.3, P.marmol[0]], [1, P.marmol[1]]])}"/>
    <rect x="0" y="744" width="${W}" height="16" fill="${P.marmol[2]}" opacity=".6"/>
    ${baldosas.join('')}
    <ellipse cx="960" cy="900" rx="900" ry="160" fill="#ffffff" opacity="${modo === 'dia' ? 0.35 : 0.12}" ${lz.blur(5)}/>
    ${cerezo(lz, 150, 820, 1.25, P, r)}${cerezo(lz, 1800, 840, 1.35, P, r)}${cerezo(lz, 380, 760, 0.7, P, r)}${cerezo(lz, 1570, 770, 0.75, P, r)}
    ${petalos}${brillos}
    <rect width="${W}" height="${H}" fill="${lz.rad([[0.55, '#ffffff', 0], [1, modo === 'dia' ? '#ffffff' : '#0d1238', 0.5]], 0.5, 0.45, 0.75)}"/>`;
  return lz.svg(contenido, `0 0 ${W} ${H}`);
}

// un fondo corto para las cabeceras de las paginas interiores (1920 x 520)
export function fondoInterior(modo = 'dia') {
  const P = PALETAS[modo], lz = new Lienzo(`fi-${modo}`), r = azar(modo === 'dia' ? 3 : 5);
  const W = 1920, H = 520;
  const estrellas = modo === 'noche' ? Array.from({ length: 90 }, () => `<circle cx="${(r() * W).toFixed(0)}" cy="${(r() * H * 0.7).toFixed(0)}" r="${(0.6 + r() * 1.6).toFixed(1)}" fill="#fff" opacity="${(0.4 + r() * 0.6).toFixed(2)}"/>`).join('') : '';
  const contenido = `<rect width="${W}" height="${H}" fill="${lz.lin(P.cielo)}"/>${estrellas}
    <circle cx="1500" cy="120" r="520" fill="${lz.rad([[0, P.solHalo, 0.8], [0.4, P.solHalo, 0.3], [1, P.solHalo, 0]])}"/>
    ${islaLejana(lz, 1180, 200, 0.5, P)}${islaLejana(lz, 300, 150, 0.36, P, false)}
    ${nube(lz, 520, 540, 560, r, P, { o: 0.85, b: 2 })}${nube(lz, 1260, 560, 640, r, P, { o: 0.85, b: 2 })}${nube(lz, 1820, 520, 420, r, P, { o: 0.9, b: 2 })}
    ${cerezo(lz, 70, 560, 1.1, P, r)}
    ${Array.from({ length: 26 }, () => petalo(r() * W, 60 + r() * 420, 0.5 + r(), r() * 360, P.petalo)).join('')}
    ${Array.from({ length: 6 }, () => lz.destello(r() * W, 40 + r() * 300, 6 + r() * 10)).join('')}`;
  return lz.svg(contenido, `0 0 ${W} ${H}`);
}
