// Piezas que comparten los personajes: la cara (ojos, boca, rubor), los mechones de pelo, el metal y las telas.
import { LINEA, PIEL } from './pintura.js';

export const CARA = 'M184 238C184 170 234 138 300 138C366 138 416 170 416 238C416 300 388 346 344 372Q300 394 256 372C212 346 184 300 184 238Z';

// mezcla dos colores #rrggbb (t = 0 da a, 1 da b)
export function mezcla(a, b, t) {
  const h = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const [x, y] = [h(a), h(b)];
  return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join('');
}

// ------------------------------------------------------------------ ojos
// iris: [oscuro, medio, claro, pupila]. op: { ceja, cejaFin, cejaColor, cerrado, mirada (dx) }
export function ojo(lz, cx, cy, iris, espejo, op = {}) {
  const s = espejo ? -1 : 1;
  const mx = op.mirada || 0;
  if (op.cerrado) {
    return `<g transform="translate(${cx} ${cy}) scale(${s} 1)">
      <path d="M-32 0Q-2 26 32 -2" fill="none" stroke="#3a221c" stroke-width="5.5" stroke-linecap="round"/>
      <path d="M-30 4l-10 6M-24 12l-8 9" stroke="#3a221c" stroke-width="3" stroke-linecap="round"/>
      <path d="M-28 ${-56 + (op.ceja || 0)}Q-2 ${-68 + (op.ceja || 0)} 26 ${-56 + (op.cejaFin || 0)}" fill="none" stroke="${op.cejaColor || '#7a4a35'}" stroke-width="3.8" stroke-linecap="round"/></g>`;
  }
  const blanco = 'M-33 -4Q-30 -44 1 -45Q31 -43 34 -6Q32 36 2 40Q-30 36 -33 -4Z';
  const irisG = lz.radU([[0, iris[2]], [0.5, iris[1]], [1, iris[0]]], 2 + mx, 22, 38);
  return `<g transform="translate(${cx} ${cy}) scale(${s} 1)">
    ${lz.forma(blanco, { fill: '#ffffff', sinLinea: true, capas: [
      { d: `M${-24 + mx} -30Q${-22 + mx} -40 ${2 + mx} -40Q${26 + mx} -39 ${27 + mx} -28V44H${-24 + mx}Z`, c: irisG },
      { d: 'M-44 -56H44V-12Q0 -26 -44 -8Z', c: iris[0], o: 0.8, b: 2 },
      { d: `M${-10 + mx} -16Q${-10 + mx} -27 ${2 + mx} -27Q${14 + mx} -27 ${14 + mx} -16V12Q${14 + mx} 24 ${2 + mx} 24Q${-10 + mx} 24 ${-10 + mx} 12Z`, c: iris[3] || '#1c1530', o: 0.85 },
      { d: `M${-18 + mx} 18Q${2 + mx} 34 ${22 + mx} 16Q${14 + mx} 38 ${2 + mx} 38Q${-12 + mx} 36 ${-18 + mx} 18Z`, c: iris[2], o: 0.95, b: 1 },
      { d: `M${-22 + mx} -4Q${-26 + mx} 20 ${-12 + mx} 34`, c: '#ffffff', o: 0.25, b: 1 },
      { d: 'M-40 -60H40V-30Q0 -40 -40 -26Z', c: '#b9a6c0', o: 0.5, b: 2 },
    ] })}
    <ellipse cx="${-10 + mx}" cy="-15" rx="9.5" ry="12.5" fill="#fff"/>
    <ellipse cx="${13 + mx}" cy="15" rx="4.4" ry="5" fill="#fff" opacity=".95"/>
    <circle cx="${-15 + mx}" cy="11" r="2.6" fill="#fff" opacity=".85"/>
    <path d="M-38 0Q-33 -48 2 -49Q33 -48 40 -20L46 -28L41 -10L44 -6L36 -8Q30 -38 2 -40Q-26 -39 -33 4Z" fill="#3a221c"/>
    <path d="M-35 -2Q-30 -42 2 -43Q24 -42 34 -26" fill="none" stroke="#7a4a3c" stroke-width="1.6" opacity=".7"/>
    <path d="M-24 37Q0 45 20 38" fill="none" stroke="#9a6150" stroke-width="2.2" stroke-linecap="round" opacity=".75"/>
    <path d="M24 34l7 3" stroke="#3a221c" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M-28 ${-62 + (op.ceja || 0)}Q-2 ${-74 + (op.ceja || 0)} 26 ${-62 + (op.cejaFin || 0)}" fill="none" stroke="${op.cejaColor || '#7a4a35'}" stroke-width="4" stroke-linecap="round"/>
  </g>`;
}

export const BOCAS = {
  dientes: () => `<path d="M270 336Q300 352 332 334Q330 356 300 360Q272 358 270 336Z" fill="#fff" stroke="${PIEL.linea}" stroke-width="2.4" stroke-linejoin="round"/>
    <path d="M272 340Q300 350 330 338" fill="none" stroke="#e2d2cf" stroke-width="1.4"/><path d="M285 343v13M300 346v13M315 343v13" stroke="#d8c4c0" stroke-width="1.6"/>
    <path d="M266 332l6 4M334 330l-5 5" stroke="${PIEL.linea}" stroke-width="2.2" stroke-linecap="round"/>`,
  abierta: () => `<path d="M280 336Q300 342 320 334Q318 362 300 364Q282 362 280 336Z" fill="#b8434f" stroke="${PIEL.linea}" stroke-width="2.4" stroke-linejoin="round"/>
    <path d="M286 354Q300 346 314 354Q307 363 300 363Q292 363 286 354Z" fill="#f08a8e"/><path d="M282 337Q300 344 318 335V340Q300 348 282 342Z" fill="#fff"/>`,
  sonrisa: () => `<path d="M284 340Q300 352 316 339" fill="none" stroke="${PIEL.linea}" stroke-width="2.8" stroke-linecap="round"/><path d="M280 337l5 3" stroke="${PIEL.linea}" stroke-width="2" stroke-linecap="round"/>`,
  serena: () => `<path d="M290 344Q300 349 310 343" fill="none" stroke="${PIEL.linea}" stroke-width="2.6" stroke-linecap="round"/>`,
  picara: () => `<path d="M284 338Q302 352 318 334" fill="none" stroke="${PIEL.linea}" stroke-width="2.8" stroke-linecap="round"/><path d="M314 336l7-4" stroke="${PIEL.linea}" stroke-width="2.2" stroke-linecap="round"/>`,
};

// la cabeza: piel con su sombreado, orejas, rubor, ojos, nariz y boca. op: { iris, boca, ojoI, ojoD, sinOrejas }
export function cabeza(lz, op) {
  const p = PIEL;
  const oreja = (esp) => `<g ${esp ? 'transform="translate(600 0) scale(-1 1)"' : ''}>${lz.forma('M188 244q-20-10-26 12q-2 32 30 38z', { fill: p.base, linea: p.linea, w: 2.4,
    capas: [{ d: 'M176 254q-6 20 10 32', c: p.sombra2, o: 0.6, b: 1 }] })}</g>`;
  return `${op.sinOrejas ? '' : oreja(false) + oreja(true)}
    <path d="M282 360h36l2 46q-20 10-40 0z" fill="${p.base}" stroke="${p.linea}" stroke-width="2.2"/>
    <path d="M282 362h36v18q-18 12-36 0z" fill="${p.sombra2}" opacity=".7"/>
    ${lz.forma(CARA, { fill: p.base, linea: p.linea, w: 2.8, capas: [
      { d: 'M160 120H440V212Q380 194 300 202Q220 194 160 220Z', c: p.sombra, o: 0.95, b: 3 },
      { d: 'M396 220Q426 300 356 376H440V200Z', c: p.sombra, o: 0.75, b: 4 },
      { d: 'M360 330Q340 370 300 384Q340 392 380 360Z', c: p.sombra2, o: 0.35, b: 3 },
      { d: 'M206 296Q224 374 296 388Q252 360 244 296Z', c: '#ffffff', o: 0.3, b: 3 },
      { d: 'M240 226Q300 212 360 226Q300 236 240 236Z', c: '#ffffff', o: 0.25, b: 2 },
    ] })}
    <ellipse cx="228" cy="320" rx="28" ry="13" fill="${p.rubor}" opacity=".5" ${lz.blur(2)}/>
    <ellipse cx="372" cy="320" rx="28" ry="13" fill="${p.rubor}" opacity=".5" ${lz.blur(2)}/>
    <path d="M232 318l9-9M245 320l9-9M359 318l9-9M372 320l9-9" stroke="#e98c8c" stroke-width="1.8" stroke-linecap="round" opacity=".75"/>
    ${ojo(lz, 244, op.ojoY || 276, op.iris, false, op.ojoI || {})}
    ${ojo(lz, 356, op.ojoY || 276, op.iris, true, op.ojoD || {})}
    <path d="M302 302q-4 9 2 13" fill="none" stroke="${p.linea}" stroke-width="2.2" stroke-linecap="round" opacity=".7"/>
    <ellipse cx="306" cy="306" rx="3" ry="5" fill="#fff" opacity=".6"/>
    ${BOCAS[op.boca || 'sonrisa']()}`;
}

// ------------------------------------------------------------------ pelo
// un mechon que cuelga de la raiz (x0..x1 a la altura y0) hasta la punta (tx, ty); k curva el mechon
export function mechon(x0, x1, y0, tx, ty, k = 0) {
  const mx = (x0 + tx) / 2 - k, my = (y0 + ty) / 2;
  const nx = (x1 + tx) / 2 - k, ny = (y0 + ty) / 2;
  return `M${x0} ${y0}Q${mx} ${my} ${tx} ${ty}Q${nx} ${ny} ${x1} ${y0}Z`;
}
// una tanda de mechones con el mismo degradado, sombra bajo la raiz, brillo y lineas de hebra
export function pelo(lz, mechones, col, op = {}) {
  const g = lz.linU([[0, col.claro], [0.45, col.base], [1, col.oscuro]], 0, op.y0 ?? 150, 0, op.y1 ?? 360);
  const y0 = op.y0 ?? 150, y1 = op.y1 ?? 360, ya = y0 + (y1 - y0) * (op.anillo ?? 0.32);
  return mechones.map((d) => lz.forma(d, { fill: g, linea: col.linea, w: 2.1, capas: [
    { d: `M0 0H600V${(op.raiz ?? 230) + 6}H0Z`, c: col.oscuro, o: 0.55, b: 3 },
    { d: `M0 ${y1 - 40}H600V900H0Z`, c: col.oscuro, o: 0.45, b: 3 },
    { d: `M0 ${ya - 8}Q300 ${ya - 22} 600 ${ya - 8}V${ya + 6}Q300 ${ya - 6} 0 ${ya + 6}Z`, c: '#ffffff', o: 0.75, b: 1 },
    { d: `M400 0H600V900H400Z`, c: col.oscuro, o: 0.25, b: 4 },
  ] })).join('');
}

// ------------------------------------------------------------------ metal
export const METALES = {
  plata: { a: '#ffffff', b: '#e3e9f3', c: '#aeb9cc', d: '#6f7c96', l: '#56506c', g: '#8592ad' },
  oro: { a: '#fff7cf', b: '#f8d466', c: '#dd9a2e', d: '#9c5c1c', l: '#77461c', g: '#b06f22' },
  acero: { a: '#f4f7ff', b: '#bcc8de', c: '#7f8ca8', d: '#4b5674', l: '#3a3656', g: '#5d6a88' },
  bronce: { a: '#ffe9cc', b: '#e3a86a', c: '#b0683a', d: '#6d3b22', l: '#55301e', g: '#8a4d2a' },
};
// una placa de metal: degradado frio, borde iluminado, nucleo oscuro del otro lado y brillo duro
export function metal(lz, d, { tono = 'plata', capas = [], w = 2.4, luz = null, oscuro = null } = {}) {
  const T = METALES[tono];
  const c = [...capas];
  if (luz) c.push({ d: luz, c: '#ffffff', o: 0.95, b: 1 });
  if (oscuro) c.push({ d: oscuro, c: T.d, o: 0.6, b: 3 });
  return lz.forma(d, { fill: lz.lin([[0, T.a], [0.3, T.b], [0.72, T.c], [1, T.d]], [0, 0, 0.35, 1]), linea: T.l, w, capas: c });
}
export const remache = (x, y, r = 4.5, tono = 'oro') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${METALES[tono].b}" stroke="${METALES[tono].l}" stroke-width="1.6"/><circle cx="${x - r * 0.3}" cy="${y - r * 0.3}" r="${r * 0.38}" fill="#fff"/>`;
export function gema(lz, x, y, r, color, claro) {
  return `<circle cx="${x}" cy="${y}" r="${r * 1.8}" fill="${color}" opacity=".35" ${lz.blur(2)}/>
    <circle cx="${x}" cy="${y}" r="${r}" fill="${lz.rad([[0, claro], [0.6, color], [1, '#1d2a55']], 0.4, 0.35, 0.7)}" stroke="#3a2a40" stroke-width="1.8"/>
    <ellipse cx="${x - r * 0.35}" cy="${y - r * 0.4}" rx="${r * 0.32}" ry="${r * 0.22}" fill="#fff"/><circle cx="${x + r * 0.35}" cy="${y + r * 0.35}" r="${r * 0.12}" fill="#fff" opacity=".8"/>`;
}

// ------------------------------------------------------------------ telas
// una tela: base, sombra amplia del lado lejano, pliegues y luz del lado cercano
export function tela(lz, d, col, { pliegues = [], capas = [], w = 2.2, dir = [0, 0, 0.4, 1] } = {}) {
  // claro -> base, y del 60 % en adelante una sombra de borde nitido (como el sombreado celular de los splash)
  return lz.forma(d, { fill: lz.lin([[0, col.claro], [0.3, col.base], [0.58, col.base], [0.64, mezcla(col.base, col.oscuro, 0.6)], [1, col.oscuro]], dir), linea: col.linea, w,
    capas: [...capas, ...pliegues.map((p) => ({ d: p, c: col.oscuro, o: 0.55, b: 2 }))] });
}

// un bordado a lo largo de un trazo: dos hilos de oro y una fila de rombitos entre ellos
export function bordado(lz, d, color = '#f2c14e', ancho = 10) {
  return `<path d="${d}" fill="none" stroke="#7a4a1e" stroke-width="${ancho + 3}" opacity=".25" stroke-linecap="round"/>
    <path d="${d}" fill="none" stroke="${color}" stroke-width="${ancho}" stroke-linecap="round" opacity=".95"/>
    <path d="${d}" fill="none" stroke="#fff6d6" stroke-width="${ancho * 0.45}" stroke-dasharray="1 ${ancho * 0.9}" stroke-linecap="round"/>
    <path d="${d}" fill="none" stroke="#9c5c1c" stroke-width="1.2" stroke-dasharray="${ancho * 0.6} ${ancho * 0.3}" opacity=".7"/>`;
}

export { LINEA, PIEL };
