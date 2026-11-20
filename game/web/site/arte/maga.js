// La maga: sombrero de ala ancha con estrellas, pelo lila largo, tunica en capas (indigo, blanco y oro) con mangas
// anchas, baculo con luna creciente y cristal, y un hechizo brillando en la otra mano.
import { cabeza, mechon, pelo, metal, remache, gema, tela, bordado, PIEL } from './partes.js';

const PELO = { base: '#a58cf0', claro: '#e6dcff', oscuro: '#5a43b0', linea: '#45328a' };
const INDIGO = { claro: '#6f6fd6', base: '#3a3a9a', oscuro: '#1c1c56', linea: '#15153e' };
const BLANCO = { claro: '#ffffff', base: '#f1effa', oscuro: '#bdb6d8', linea: '#6a6286' };
const ROSA = { claro: '#ffd6ea', base: '#f08ab8', oscuro: '#a83a78', linea: '#6e2250' };

const estrella = (x, y, r, c = '#ffd86a') => `<path d="M${x} ${y - r}l${r * 0.28} ${r * 0.62} ${r * 0.68} ${r * 0.1}-${r * 0.5} ${r * 0.46} ${r * 0.14} ${r * 0.68}-${r * 0.6}-${r * 0.34}-${r * 0.6} ${r * 0.34} ${r * 0.14}-${r * 0.68}-${r * 0.5}-${r * 0.46} ${r * 0.68}-${r * 0.1}z" fill="${c}" stroke="#7a4a1e" stroke-width="1.4" stroke-linejoin="round"/>`;

function peloAtras(lz) {
  return pelo(lz, [
    'M184 190C140 260 136 380 150 480C160 560 150 620 128 680C170 676 196 650 210 620C220 660 236 690 262 700C246 640 240 560 246 470L250 260Z',
    'M416 190C460 260 464 380 450 480C440 560 450 620 472 680C430 676 404 650 390 620C380 660 364 690 338 700C354 640 360 560 354 470L350 260Z',
  ], PELO, { y0: 180, y1: 700, raiz: 160 })
    + lz.trazo('M176 280C164 380 170 500 160 600M196 300C188 420 200 540 196 640M424 280C436 380 430 500 440 600M404 300C412 420 400 540 404 640', PELO.linea, 1.5, 0.55)
    + lz.forma('M168 520C190 516 214 524 226 540L214 556C200 546 184 544 170 548Z', { fill: lz.lin([[0, '#ffe08a'], [1, '#d8962c']]), linea: '#7a4a1e' })
    + lz.forma('M432 520C410 516 386 524 374 540L386 556C400 546 416 544 430 548Z', { fill: lz.lin([[0, '#ffe08a'], [1, '#d8962c']]), linea: '#7a4a1e' });
}

function tunica(lz) {
  return `
    ${tela(lz, 'M236 470Q300 488 364 470L470 850Q300 900 130 850Z', INDIGO, { dir: [0, 0, 0.6, 1],
      pliegues: ['M270 500L200 860H226L284 504Z', 'M330 500L404 862H382L318 504Z', 'M300 506V880H290V506Z'],
      capas: [{ d: 'M238 480L150 840L170 846L250 488Z', c: '#a8a8ff', o: 0.45, b: 2 }, { d: 'M300 480L470 850L380 880Z', c: '#0c0c30', o: 0.35, b: 4 }] })}
    ${tela(lz, 'M130 850Q300 900 470 850L476 868Q300 920 124 868Z', { claro: '#fff7cf', base: '#f2c14e', oscuro: '#b06f22', linea: '#7a4a1e' })}
    ${bordado(lz, 'M140 826Q300 872 460 826', '#f2c14e', 8)}
    ${estrella(196, 760, 14)}${estrella(392, 800, 10)}${estrella(250, 650, 8)}${estrella(350, 690, 12)}${estrella(420, 740, 7, '#fff1b8')}
    ${tela(lz, 'M262 478Q300 490 338 478L360 760Q300 790 240 760Z', BLANCO, { pliegues: ['M300 492V780H292V492Z', 'M322 500L344 766H334Z'] })}
    ${lz.trazo('M262 478L240 760M338 478L360 760', '#f2c14e', 3.2)}
    ${[540, 600, 660, 720].map((y) => `<path d="M${292} ${y}h16" stroke="#f2c14e" stroke-width="3"/>${gema(lz, 300, y, 5, '#8f6bf0', '#f2e6ff')}`).join('')}
    ${tela(lz, 'M246 380Q300 368 354 380L366 480Q300 500 234 480Z', INDIGO, { dir: [0, 0, 1, 0.3],
      pliegues: ['M330 386L366 480L334 492Z'], capas: [{ d: 'M250 390Q258 430 246 476H236Z', c: '#a8a8ff', o: 0.5, b: 1 }] })}
    ${tela(lz, 'M270 378Q300 400 330 378L318 452Q300 462 282 452Z', BLANCO)}
    ${lz.trazo('M270 380L282 452M330 380L318 452', '#f2c14e', 2.6)}
    ${tela(lz, 'M228 470Q300 494 372 470L376 494Q300 518 224 494Z', ROSA)}
    ${metal(lz, 'M282 474H318V506H282Z', { tono: 'oro' })}${gema(lz, 300, 490, 9, '#e04a9a', '#ffd6f0')}
    ${tela(lz, 'M286 504L270 570L292 556L300 590L308 556L330 570L314 504Z', ROSA)}`;
}

function capa(lz) {
  return tela(lz, 'M240 380C190 420 150 520 120 640C100 720 92 790 100 840C160 860 220 870 300 870C380 870 440 860 500 840C508 790 500 720 480 640C450 520 410 420 360 380Z',
    { claro: '#8a6ad6', base: '#4c3496', oscuro: '#22145a', linea: '#1a0f44' }, { dir: [0, 0, 1, 1],
      pliegues: ['M180 520Q150 680 140 830H164Q170 680 200 530Z', 'M420 520Q450 680 460 830H436Q430 680 400 530Z'] });
}

function mangas(lz) {
  const izq = `${tela(lz, 'M244 384Q206 400 192 440Q170 500 150 560Q182 580 214 572Q222 520 240 480Z', INDIGO, { dir: [0, 0, 1, 0.4],
      pliegues: ['M200 450Q186 510 168 566L182 570Q198 510 212 456Z'] })}
    ${tela(lz, 'M150 560Q182 580 214 572L210 590Q178 600 144 578Z', { claro: '#fff7cf', base: '#f2c14e', oscuro: '#b06f22', linea: '#7a4a1e' })}
    ${lz.forma('M166 584Q176 572 196 578Q208 594 198 610Q184 620 170 612Q158 600 166 584Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M184 596Q200 600 198 610L174 614Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}`;
  const der = `${tela(lz, 'M356 384Q394 400 410 434Q440 470 452 520Q424 540 396 532Q384 490 362 470Z', INDIGO, { dir: [1, 0, 0, 0.4],
      pliegues: ['M398 446Q420 484 430 528L418 532Q408 488 388 456Z'] })}
    ${tela(lz, 'M452 520Q424 540 396 532L400 552Q430 560 458 538Z', { claro: '#fff7cf', base: '#f2c14e', oscuro: '#b06f22', linea: '#7a4a1e' })}
    ${lz.forma('M404 548Q414 534 434 540Q446 556 436 572Q422 582 408 574Q396 562 404 548Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M422 558Q438 562 436 572L412 576Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}`;
  return { izq, der };
}

function baculo(lz) {
  return `<g transform="rotate(8 430 560)">
    ${lz.forma('M424 140L436 140L442 880L418 880Z', { fill: lz.lin([[0, '#c98d5c'], [0.5, '#7a4a2a'], [1, '#4e2a18']], [0, 0, 1, 0]), linea: '#3a1e10',
      capas: [{ d: 'M426 140H430V880H424Z', c: '#ffd8b0', o: 0.7, b: 1 }] })}
    ${lz.trazo('M420 300l20 10M420 320l20 10M420 340l20 10', '#3a1e10', 1.6, 0.8)}
    ${metal(lz, 'M414 284Q430 274 446 284L448 300Q430 308 412 300Z', { tono: 'oro' })}
    <circle cx="430" cy="110" r="70" fill="#c9a8ff" opacity=".45" ${lz.blur(4)}/>
    ${metal(lz, 'M470 60A64 64 0 1 0 478 160A50 50 0 1 1 470 60Z', { tono: 'oro', luz: 'M420 70Q390 100 404 150L398 152Q384 100 416 66Z' })}
    ${gema(lz, 432, 112, 22, '#9b6bf0', '#f6eaff')}
    ${metal(lz, 'M418 140Q430 130 442 140L438 160Q430 164 422 160Z', { tono: 'oro' })}
    ${estrella(482, 70, 10)}${estrella(372, 92, 7, '#fff1b8')}</g>`;
}

function hechizo(lz) {
  return `<g>
    <circle cx="180" cy="600" r="70" fill="#d6b8ff" opacity=".55" ${lz.blur(4)}/>
    <circle cx="180" cy="600" r="54" fill="none" stroke="#f6eaff" stroke-width="2" opacity=".9"/>
    <circle cx="180" cy="600" r="44" fill="none" stroke="#c9a8ff" stroke-width="1.6" stroke-dasharray="4 6" opacity=".9"/>
    <path d="M180 552l8 48-8 48-8-48zM132 600l48 8 48-8-48-8z" fill="#ffffff" opacity=".85"/>
    ${lz.destello(180, 600, 26)}${lz.destello(122, 560, 8)}${lz.destello(236, 650, 10)}</g>`;
}

function sombrero(lz) {
  return `${tela(lz, 'M188 168C200 100 236 40 300 0C360 -36 430 -40 470 -10C430 -6 400 14 380 50C360 90 376 130 410 166Q300 150 188 168Z', INDIGO, { dir: [0, 0, 1, 1],
      pliegues: ['M330 30Q300 90 320 160L340 158Q324 90 350 34Z'],
      capas: [{ d: 'M220 150C230 90 260 46 300 20Q256 80 250 158Z', c: '#a8a8ff', o: 0.55, b: 2 }] })}
    ${tela(lz, 'M470 -10C480 0 486 14 482 30C470 20 456 16 440 18C452 8 462 -2 470 -10Z', { claro: '#fff7cf', base: '#f2c14e', oscuro: '#b06f22', linea: '#7a4a1e' })}
    ${tela(lz, 'M186 150Q300 128 414 150L420 182Q300 160 180 182Z', ROSA)}
    ${lz.trazo('M184 156Q300 134 416 156', '#ffd6ea', 2, 0.9)}
    ${tela(lz, 'M110 200C100 170 190 150 300 150C410 150 500 170 490 200C480 236 400 244 300 236C200 244 120 236 110 200Z', INDIGO, {
      capas: [{ d: 'M120 190Q300 150 480 190V200Q300 166 120 206Z', c: '#a8a8ff', o: 0.6, b: 1 }, { d: 'M110 210Q300 250 490 210V250H110Z', c: '#0c0c30', o: 0.4, b: 2 }] })}
    ${lz.trazo('M116 206Q300 244 484 206', '#f2c14e', 3)}
    ${estrella(248, 110, 13)}${estrella(338, 70, 9)}${estrella(286, 40, 6, '#fff1b8')}
    ${gema(lz, 388, 160, 10, '#e04a9a', '#ffd6f0')}`;
}

function flequillo(lz) {
  const y0 = 214;
  return pelo(lz, [
    mechon(176, 222, y0, 170, 360, 16), mechon(378, 424, y0, 430, 360, -16),
    mechon(198, 244, y0, 206, 300, 10), mechon(356, 402, y0, 394, 300, -10),
    mechon(224, 276, y0, 238, 262, 10), mechon(324, 376, y0, 362, 262, -10),
    mechon(262, 304, y0, 270, 280, 6), mechon(296, 338, y0, 330, 280, -6),
  ], PELO, { y0: 190, y1: 340, raiz: 226 })
    + lz.trazo('M206 240Q198 280 200 320M394 240Q402 280 400 320M262 236Q262 256 268 270M338 236Q338 256 332 270', PELO.linea, 1.4, 0.55);
}

export function maga(lz) {
  const { izq, der } = mangas(lz);
  const cuerpo = peloAtras(lz) + capa(lz) + tunica(lz) + der + `<g ${lz.ocl()}>${baculo(lz)}</g>` + `<g ${lz.ocl()}>${izq}</g>` + hechizo(lz);
  const cab = `<g ${lz.ocl()}><g transform="translate(0 16) rotate(-4 300 380)">
    ${cabeza(lz, { iris: ['#4a2a8a', '#8a5ad8', '#f0d8ff', '#1c0f3a'], boca: 'sonrisa', ojoY: 282,
      ojoI: { ceja: 16, cejaFin: 18, cejaColor: '#5a43b0' }, ojoD: { ceja: 16, cejaFin: 18, cejaColor: '#5a43b0' } })}
    ${flequillo(lz)}<g transform="translate(0 20)">${sombrero(lz)}</g></g></g>`;
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + lz.destello(500, 260, 14) + lz.destello(90, 420, 10);
}
