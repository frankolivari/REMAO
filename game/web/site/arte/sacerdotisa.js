// La sacerdotisa: aureola, alas de plumas, pelo rubio largo con cintas, vestiduras blancas y celestes con oro, y un
// baculo sagrado con anillo y alas. Sonrisa serena, una mano sobre el pecho.
import { cabeza, mechon, pelo, metal, remache, gema, tela, bordado, PIEL } from './partes.js';

const PELO = { base: '#f5cf6a', claro: '#fff6cc', oscuro: '#c48a2a', linea: '#8a5a14' };
const BLANCO = { claro: '#ffffff', base: '#f6f6fd', oscuro: '#c3c9e6', linea: '#6a6a92' };
const CELESTE = { claro: '#bfeaff', base: '#62b6ec', oscuro: '#2a6aae', linea: '#1e4a80' };
const ORO = { claro: '#fff7cf', base: '#f2c14e', oscuro: '#b06f22', linea: '#7a4a1e' };

// un ala de angel (la izquierda; la derecha es su espejo): el borde de ataque sube del hombro a la "muneca" y de ahi
// cuelgan las plumas remeras hacia abajo y afuera; encima, dos filas de cobertoras
function pluma(lz, bx, by, tx, ty, w, tono = 0) {
  const dx = tx - bx, dy = ty - by, l = Math.hypot(dx, dy), a = (Math.atan2(dy, dx) * 180) / Math.PI;
  return `<g transform="translate(${bx} ${by}) rotate(${a.toFixed(1)})">${lz.forma(`M0 ${-w / 2}C${l * 0.3} ${-w * 0.75} ${l * 0.86} ${-w * 0.62} ${l} 0C${l * 0.86} ${w * 0.62} ${l * 0.3} ${w * 0.75} 0 ${w / 2}Z`, {
    fill: lz.lin([[0, '#ffffff'], [0.65, tono ? '#e6f0fc' : '#f2f8ff'], [1, '#bcd6f2']], [0, 0, 1, 0]), linea: '#7d8db2', w: 1.7,
    capas: [{ d: `M0 2C${l * 0.4} ${w * 0.3} ${l * 0.8} ${w * 0.3} ${l} 2V${w}H0Z`, c: '#a6c2e8', o: 0.55, b: 2 }] })}${lz.trazo(`M2 0Q${l * 0.5} -1 ${l * 0.92} 0`, '#a3b4d4', 1.1, 0.8)}</g>`;
}
function ala(lz, esp) {
  const n = 9, rem = [];
  for (let i = n - 1; i >= 0; i--) {
    const t = i / (n - 1);
    const bx = 132 + (246 - 132) * t, by = 196 + (424 - 196) * t;
    const tx = 50 + (196 - 50) * t + Math.sin(t * 3) * 10, ty = 300 + (660 - 300) * t;
    rem.push(pluma(lz, bx, by, tx, ty, 46 - t * 8));
  }
  const cob1 = [], cob2 = [];
  for (let i = 6; i >= 0; i--) {
    const t = i / 6;
    const bx = 140 + (250 - 140) * t, by = 196 + (410 - 196) * t;
    cob1.push(pluma(lz, bx, by, bx - 46 + t * 20, by + 120 - t * 30, 40, 1));
    cob2.push(pluma(lz, bx + 6, by - 4, bx - 20 + t * 10, by + 66, 34, 1));
  }
  const borde = lz.forma('M268 430C240 380 190 300 150 230C140 210 120 196 104 200C118 178 146 172 166 186C210 220 254 300 288 400Z', {
    fill: lz.lin([[0, '#ffffff'], [1, '#e2eefb']], [0, 0, 1, 1]), linea: '#7d8db2', w: 2,
    capas: [{ d: 'M110 196Q150 180 180 210L170 216Q146 196 116 204Z', c: '#ffffff', o: 1, b: 1 }] });
  return `<g ${esp ? 'transform="translate(600 0) scale(-1 1)"' : ''}>${rem.join('')}${cob1.join('')}${cob2.join('')}${borde}</g>`;
}

function peloAtras(lz) {
  return pelo(lz, [
    'M182 196C134 270 128 400 140 520C150 610 136 680 112 740C156 738 184 716 200 690C210 730 230 760 258 770C240 700 234 600 244 500L252 260Z',
    'M418 196C466 270 472 400 460 520C450 610 464 680 488 740C444 738 416 716 400 690C390 730 370 760 342 770C360 700 366 600 356 500L348 260Z',
  ], PELO, { y0: 180, y1: 760, raiz: 160 })
    + lz.trazo('M170 300C156 420 166 540 150 660M196 320C186 440 202 560 196 680M430 300C444 420 434 540 450 660M404 320C414 440 398 560 404 680', PELO.linea, 1.5, 0.5);
}

function vestido(lz) {
  return `
    ${tela(lz, 'M244 470Q300 486 356 470L452 852Q300 900 148 852Z', BLANCO, { dir: [0, 0, 0.6, 1],
      pliegues: ['M272 500L196 862H220L286 504Z', 'M328 500L404 864H382L316 504Z'],
      capas: [{ d: 'M300 480L452 852L380 880Z', c: '#9aa8d6', o: 0.35, b: 4 }] })}
    ${tela(lz, 'M148 852Q300 900 452 852L458 872Q300 922 142 872Z', CELESTE)}
    ${bordado(lz, 'M160 820Q300 866 440 820', '#f2c14e', 8)}
    ${tela(lz, 'M300 500C250 560 222 650 214 760Q250 740 270 700Q280 600 300 520Z', { claro: '#ffffff', base: '#eef4fd', oscuro: '#b9c8e6', linea: '#6a6a92' })}
    ${tela(lz, 'M300 500C350 560 378 650 386 760Q350 740 330 700Q320 600 300 520Z', { claro: '#ffffff', base: '#eef4fd', oscuro: '#b9c8e6', linea: '#6a6a92' })}
    ${bordado(lz, 'M300 520Q236 620 220 750', '#f2c14e', 5)}${bordado(lz, 'M300 520Q364 620 380 750', '#f2c14e', 5)}
    ${lz.trazo('M150 846Q300 894 450 846', '#f2c14e', 3)}
    ${tela(lz, 'M268 486Q300 494 332 486L350 860Q300 876 250 860Z', CELESTE, { pliegues: ['M300 496V870H292V496Z'] })}
    ${lz.trazo('M268 486L250 860M332 486L350 860', '#f2c14e', 3)}
    ${[560, 680, 800].map((y) => `${metal(lz, `M286 ${y - 14}h28v28h-28z`, { tono: 'oro' })}<path d="M300 ${y - 10}v20M290 ${y}h20" stroke="#7a4a1e" stroke-width="3" stroke-linecap="round"/>`).join('')}
    ${tela(lz, 'M246 384Q300 372 354 384L360 478Q300 496 240 478Z', BLANCO, { dir: [0, 0, 1, 0.3], pliegues: ['M328 390L360 478L330 488Z'] })}
    ${tela(lz, 'M262 380Q300 406 338 380L326 440Q300 452 274 440Z', CELESTE)}
    ${lz.trazo('M262 382Q300 408 338 382', '#f2c14e', 3)}
    ${gema(lz, 300, 418, 9, '#3a9ae8', '#e2f6ff')}
    ${tela(lz, 'M236 470Q300 492 364 470L368 492Q300 516 232 492Z', ORO)}
    ${tela(lz, 'M286 494L270 600L300 580L330 600L314 494Z', CELESTE)}
    ${tela(lz, 'M226 380C210 392 196 410 192 430Q240 420 260 392Z', CELESTE)}${tela(lz, 'M374 380C390 392 404 410 408 430Q360 420 340 392Z', CELESTE)}`;
}

function brazos(lz) {
  const manga = (d) => tela(lz, d, BLANCO, { dir: [0, 0, 1, 0.4] });
  return {
    izq: `${manga('M240 390Q212 404 204 444Q196 480 222 500Q252 486 274 470L262 420Z')}
      ${lz.trazo('M206 444Q212 476 222 498', '#f2c14e', 2.4)}
      ${lz.forma('M262 452Q282 440 300 446Q312 458 304 474Q288 484 270 478Q256 468 262 452Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M282 464Q304 466 304 474L272 480Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}
      ${lz.trazo('M276 452q10-4 20 2M274 462q10-4 22 2', PIEL.linea, 1.4, 0.8)}`,
    der: `${manga('M360 390Q392 404 404 444Q420 490 430 540Q404 556 380 548Q374 500 356 470Z')}
      ${lz.trazo('M404 446Q416 494 428 540', '#f2c14e', 2.4)}
      ${lz.forma('M396 548Q404 532 424 538Q438 552 430 570Q416 582 400 574Q388 562 396 548Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M414 560Q430 562 430 570L404 576Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}`,
  };
}

function baculo(lz) {
  return `<g transform="rotate(6 414 560)">
    ${lz.forma('M406 130H420L424 880H402Z', { fill: lz.lin([[0, '#ffffff'], [0.5, '#e7e2d2'], [1, '#a89e86']], [0, 0, 1, 0]), linea: '#6a5a40',
      capas: [{ d: 'M408 130H412V880H406Z', c: '#ffffff', o: 0.9, b: 1 }] })}
    ${[300, 420, 700].map((y) => metal(lz, `M398 ${y}Q413 ${y - 8} 428 ${y}L430 ${y + 16}Q413 ${y + 24} 396 ${y + 16}Z`, { tono: 'oro' })).join('')}
    <circle cx="413" cy="96" r="80" fill="#fff6c8" opacity=".55" ${lz.blur(4)}/>
    ${lz.forma('M413 36a58 58 0 1 1 -.1 0zM413 52a42 42 0 1 0 .1 0z', { fill: lz.lin([[0, '#fff7cf'], [0.4, '#f8d466'], [1, '#b06f22']], [0, 0, 0.3, 1]), linea: '#7a4a1e', extra: 'fill-rule="evenodd"' })}
    ${lz.forma('M355 92C330 70 300 70 282 84C300 92 314 104 322 118C306 116 292 120 282 130C306 140 334 134 357 110Z', { fill: lz.lin([[0, '#ffffff'], [1, '#cfe2f7']], [0, 0, 1, 0]), linea: '#7a8aae' })}
    ${lz.forma('M471 92C496 70 526 70 544 84C526 92 512 104 504 118C520 116 534 120 544 130C520 140 492 134 469 110Z', { fill: lz.lin([[0, '#cfe2f7'], [1, '#ffffff']], [0, 0, 1, 0]), linea: '#7a8aae' })}
    ${gema(lz, 413, 94, 18, '#3a9ae8', '#f2fbff')}
    ${metal(lz, 'M400 150Q413 140 426 150L422 170Q413 176 404 170Z', { tono: 'oro' })}</g>`;
}

function flequillo(lz) {
  const y0 = 200;
  const coronilla = pelo(lz, ['M174 226C164 150 224 108 300 108C376 108 436 150 426 226Q300 196 174 226Z'], PELO, { y0: 100, y1: 260, raiz: 0 })
    + lz.forma('M216 150Q300 112 384 150Q300 132 216 166Z', { fill: '#ffffff', sinLinea: true, extra: 'opacity=".6"' });
  return coronilla + pelo(lz, [
    mechon(176, 222, y0, 166, 380, 18), mechon(378, 424, y0, 434, 380, -18),
    mechon(198, 248, y0, 204, 300, 12), mechon(352, 402, y0, 396, 300, -12),
    mechon(230, 284, y0, 236, 254, 10), mechon(316, 370, y0, 364, 254, -10),
    mechon(264, 304, y0, 278, 276, 6), mechon(296, 336, y0, 322, 276, -6),
  ], PELO, { y0: 160, y1: 340, raiz: 214 })
    + lz.trazo('M210 240Q202 290 206 330M390 240Q398 290 394 330M262 228Q262 250 268 264M338 228Q338 250 332 264', PELO.linea, 1.4, 0.55)
;
}

function adornos(lz) {
  return `${tela(lz, 'M188 176Q300 140 412 176L408 196Q300 162 192 196Z', CELESTE)}
    ${lz.trazo('M190 182Q300 148 410 182', '#f2c14e', 2.4)}
    ${gema(lz, 300, 160, 9, '#3a9ae8', '#e2f6ff')}
    ${tela(lz, 'M412 186C440 196 456 230 452 270C438 250 424 238 406 232C420 222 424 204 412 186Z', CELESTE)}
    ${tela(lz, 'M188 186C160 196 144 230 148 270C162 250 176 238 194 232C180 222 176 204 188 186Z', CELESTE)}
    <ellipse cx="300" cy="22" rx="98" ry="22" fill="none" stroke="#fff3b0" stroke-width="16" opacity=".5" ${lz.blur(3)}/>
    <ellipse cx="300" cy="22" rx="94" ry="20" fill="none" stroke="${lz.lin([[0, '#fff7cf'], [0.5, '#f8d466'], [1, '#d8962c']], [0, 0, 1, 1])}" stroke-width="9"/>
    <ellipse cx="300" cy="22" rx="94" ry="20" fill="none" stroke="#fffbe6" stroke-width="2.5"/>`;
}

export function sacerdotisa(lz) {
  const { izq, der } = brazos(lz);
  const cuerpo = `<g ${lz.ocl()}>${ala(lz, false)}${ala(lz, true)}</g>` + peloAtras(lz) + vestido(lz) + der + `<g ${lz.ocl()}>${baculo(lz)}</g>` + `<g ${lz.ocl()}>${izq}</g>`;
  const cab = `<g ${lz.ocl()}><g transform="translate(0 14) rotate(-3 300 380)">
    ${cabeza(lz, { iris: ['#1e5a8a', '#4fa6dc', '#e2f8ff', '#0c2440'], boca: 'serena', ojoY: 284,
      ojoI: { ceja: 18, cejaFin: 16, cejaColor: '#c48a2a' }, ojoD: { ceja: 18, cejaFin: 16, cejaColor: '#c48a2a' } })}
    ${flequillo(lz)}${adornos(lz)}</g></g>`;
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + lz.destello(160, 130, 16) + lz.destello(480, 470, 12) + lz.destello(110, 560, 9);
}
