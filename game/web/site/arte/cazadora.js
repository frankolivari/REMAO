// La cazadora: gorra de exploradora con gafas, coleta al viento, chaqueta verde corta con ribetes dorados, corse de
// cuero, botas altas, arco recurvo en una mano y la otra sacando una flecha del carcaj.
import { cabeza, mechon, pelo, metal, remache, gema, tela, PIEL } from './partes.js';

const PELO = { base: '#c0703c', claro: '#f6c08a', oscuro: '#6c2e16', linea: '#5a2410' };
const VERDE = { claro: '#8fdc8a', base: '#3f9e5a', oscuro: '#1e5a36', linea: '#174028' };
const CUERO = { claro: '#c98d5c', base: '#8a5233', oscuro: '#4e2a18', linea: '#3a1e10' };
const BLANCO = { claro: '#ffffff', base: '#f3f1ea', oscuro: '#c9c2b4', linea: '#7a6a5a' };
const GORRA = { claro: '#7fd0f0', base: '#2f86c4', oscuro: '#173f78', linea: '#14305a' };

function coleta(lz) {
  return pelo(lz, [
    'M356 168C430 150 500 200 520 290C536 360 520 420 540 480C510 470 494 440 488 410C496 470 480 520 450 560C452 510 446 470 430 430C440 380 430 300 380 250Z',
    'M180 200C150 260 160 340 178 400C190 380 196 350 196 320C200 350 214 372 230 380C214 320 210 260 220 210Z',
  ], PELO, { y0: 150, y1: 560, raiz: 120 })
    + lz.trazo('M392 210C450 240 480 320 480 400M410 236C452 290 462 360 456 450M200 250C190 300 196 350 210 372', PELO.linea, 1.6, 0.6)
    + lz.forma('M352 168Q376 156 396 172L390 200Q370 206 352 196Z', { fill: lz.lin([[0, '#ffd27a'], [1, '#e08a2a']]), linea: '#7a4a1e' });
}

function arco(lz) {
  return `<g transform="rotate(-8 170 560)">
    ${lz.trazo('M156 312L156 808', '#f6f1e2', 1.6, 0.95)}
    ${lz.forma('M150 300C110 330 96 420 120 500C132 530 150 548 160 560C150 572 132 590 120 620C96 700 110 790 150 820L160 812C126 780 116 700 136 630C146 600 164 584 172 566L172 554C164 536 146 520 136 490C116 420 126 340 160 308Z', {
      fill: lz.lin([[0, '#e2a86a'], [0.5, '#9a5a2e'], [1, '#5a2e14']], [0, 0, 1, 0]), linea: '#3a1e10',
      capas: [{ d: 'M120 330Q104 420 124 500L132 496Q114 420 128 334Z', c: '#ffe2b8', o: 0.7, b: 1 }] })}
    ${metal(lz, 'M146 292Q156 284 166 296L160 312Q152 312 146 304Z', { tono: 'oro' })}${metal(lz, 'M146 828Q156 836 166 824L160 808Q152 808 146 816Z', { tono: 'oro' })}
    ${lz.forma('M150 536H180V584H150Z', { fill: lz.lin([[0, '#3f9e5a'], [1, '#1e5a36']]), linea: '#174028' })}
    ${lz.trazo('M150 546l30 6M150 562l30 6M150 576l30 6', '#174028', 1.4)}
    ${gema(lz, 128, 560, 7, '#3fbf6a', '#d8ffd2')}</g>`;
}

function carcaj(lz) {
  return `<g transform="translate(400 380) scale(.68) translate(-400 -380) translate(-30 0) rotate(28 400 470)">
    ${[372, 388, 404, 420].map((x, i) => `${lz.trazo(`M${x} 300V250`, '#8a5233', 3)}${lz.forma(`M${x - 8} ${262 - i * 4}l8-26 8 26-8 10z`, { fill: i % 2 ? '#ffffff' : '#ff9a6a', linea: '#7a4a35', w: 1.6 })}`).join('')}
    ${tela(lz, 'M360 290Q396 276 432 290L428 560Q396 572 364 560Z', CUERO, { dir: [0, 0, 1, 0], pliegues: ['M412 300L416 556H426L424 300Z'] })}
    ${metal(lz, 'M358 286Q396 270 434 286L432 304Q396 290 360 304Z', { tono: 'oro' })}
    ${lz.trazo('M368 340Q396 350 426 340M368 480Q396 490 426 480', '#e8b06a', 2.4)}</g>`;
}

function piernas(lz) {
  const pierna = (x, rot, esp) => `<g transform="rotate(${rot} ${x} 600)"><g ${esp ? `transform="translate(${2 * x} 0) scale(-1 1)"` : ''}>
    ${lz.forma(`M${x - 30} 596Q${x - 34} 640 ${x - 26} 670L${x + 22} 670Q${x + 30} 640 ${x + 26} 596Z`, { fill: PIEL.base, linea: PIEL.linea,
      capas: [{ d: `M${x + 6} 596L${x + 30} 596V670H${x + 4}Z`, c: PIEL.sombra, o: 0.8, b: 3 }] })}
    ${tela(lz, `M${x - 32} 660Q${x - 2} 648 ${x + 26} 660L${x + 22} 770Q${x + 20} 820 ${x + 24} 846L${x + 38} 860Q${x + 46} 876 ${x + 24} 878H${x - 40}Q${x - 52} 872 ${x - 44} 858L${x - 30} 846Q${x - 26} 800 ${x - 30} 770Z`, CUERO, {
      dir: [0, 0, 1, 0.2], pliegues: [`M${x + 6} 668L${x + 22} 668L${x + 20} 846H${x + 6}Z`],
      capas: [{ d: `M${x - 28} 670Q${x - 22} 740 ${x - 26} 840H${x - 34}Q${x - 30} 740 ${x - 32} 670Z`, c: '#f2c39a', o: 0.6, b: 1 }] })}
    ${tela(lz, `M${x - 36} 652Q${x - 2} 636 ${x + 30} 652L${x + 28} 676Q${x - 2} 662 ${x - 34} 678Z`, VERDE)}
    ${lz.trazo(`M${x - 30} 718Q${x - 2} 708 ${x + 24} 718M${x - 28} 790Q${x - 2} 780 ${x + 22} 790`, '#e8b06a', 2.6)}
    ${remache(x - 2, 714, 3.6)}${remache(x - 2, 786, 3.6)}
    ${metal(lz, `M${x - 48} 858Q${x - 38} 852 ${x - 28} 860L${x - 30} 878H${x - 44}Q${x - 54} 872 ${x - 48} 858Z`, { tono: 'oro' })}</g></g>`;
  return pierna(266, 6, false) + pierna(334, -6, true);
}

function torso(lz) {
  return `
    ${tela(lz, 'M246 516Q300 534 354 516L388 604Q300 624 212 604Z', CUERO, {
      pliegues: ['M262 530L244 606H256L270 532Z', 'M300 536V616H290V536Z', 'M338 530L356 606H344L330 532Z'],
      capas: [{ d: 'M212 596Q300 620 388 596V606Q300 628 212 606Z', c: '#e8b06a', o: 1 }] })}
    ${tela(lz, 'M262 452Q300 444 338 452L342 470Q300 464 258 470Z', BLANCO)}
    ${tela(lz, 'M256 462Q300 452 344 462L354 524Q300 540 246 524Z', CUERO, { dir: [0, 0, 1, 0],
      pliegues: ['M330 466L354 524L330 532Z'], capas: [{ d: 'M262 470Q270 500 260 524H250Z', c: '#ffd2a8', o: 0.6, b: 1 }] })}
    ${lz.trazo('M282 470L318 488M318 470L282 488M282 490L318 508M318 490L282 508', '#f2e2c8', 1.8)}
    ${tela(lz, 'M272 386Q300 380 328 386L332 452Q300 466 268 452Z', BLANCO, { pliegues: ['M300 392V456H294V392Z'] })}
    ${tela(lz, 'M234 396Q256 382 278 388L276 470Q256 480 236 468Q230 430 234 396Z', VERDE, { dir: [0, 0, 1, 0.3],
      capas: [{ d: 'M238 400Q244 430 240 464H234Z', c: '#c8ffc0', o: 0.6, b: 1 }] })}
    ${tela(lz, 'M366 396Q344 382 322 388L324 470Q344 480 364 468Q370 430 366 396Z', VERDE, { dir: [1, 0, 0, 0.3], pliegues: ['M340 392L364 468L344 474Z'] })}
    ${lz.trazo('M276 390L274 470M324 390L326 470', '#f2c14e', 3)}
    ${tela(lz, 'M264 380Q300 404 336 380L328 398Q300 416 272 398Z', VERDE)}
    ${lz.trazo('M266 384Q300 406 334 384', '#f2c14e', 2.4)}
    ${gema(lz, 300, 404, 7, '#3fbf6a', '#d8ffd2')}`;
}

function brazos(lz) {
  const manga = (d) => tela(lz, d, VERDE, { dir: [0, 0, 1, 0.3] });
  return {
    izq: `${manga('M238 396Q206 406 192 452L230 470Q238 434 256 420Z')}
      ${lz.forma('M194 448Q178 500 168 546L198 556Q212 506 228 466Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M206 456L222 466L198 552Z', c: PIEL.sombra, o: 0.7, b: 2 }] })}
      ${tela(lz, 'M178 520Q194 512 206 524L198 558Q186 562 172 552Z', CUERO)}
      ${lz.forma('M160 548Q170 536 190 542Q204 556 196 574Q182 584 166 576Q154 566 160 548Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M180 560Q196 566 196 574L170 578Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}`,
    der: `${manga('M364 400Q392 408 400 444L380 456Q372 428 350 420Z')}
      ${lz.forma('M406 446Q418 410 404 370L380 378Q388 410 376 458Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M392 380Q400 410 392 446L404 444Q410 410 400 376Z', c: PIEL.sombra, o: 0.7, b: 2 }] })}
      ${tela(lz, 'M380 380Q394 372 406 380L404 404Q392 410 380 404Z', CUERO)}
      ${lz.forma('M378 368Q382 348 400 350Q416 356 412 374Q406 388 390 386Q376 382 378 368Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M400 352Q414 360 410 376L398 372Z', c: PIEL.sombra, o: 0.7, b: 1 }] })}
      ${lz.trazo('M384 358q8-4 14 2M386 368q8-4 14 2', PIEL.linea, 1.6, 0.8)}`,
  };
}

function gorra(lz) {
  return `${tela(lz, 'M168 214C160 132 222 86 300 86C378 86 440 132 432 214Q300 190 168 214Z', GORRA, {
      capas: [{ d: 'M196 196C196 136 240 104 290 100Q238 130 226 200Z', c: '#d8f4ff', o: 0.7, b: 2 }, { d: 'M380 104Q440 150 432 214L384 206Z', c: '#0e2a56', o: 0.5, b: 3 }],
      pliegues: ['M300 92V196H292V92Z'] })}
    ${tela(lz, 'M210 110Q300 92 390 110L392 126Q300 108 208 126Z', { claro: '#ffe08a', base: '#f2a83c', oscuro: '#b0641c', linea: '#7a4012' })}
    ${tela(lz, 'M160 206Q300 182 440 206L438 230Q300 206 162 230Z', { claro: '#ffe08a', base: '#f2a83c', oscuro: '#b0641c', linea: '#7a4012' })}
    ${tela(lz, 'M150 222Q236 206 300 208Q232 238 140 256Q132 240 150 222Z', GORRA)}
    ${lz.trazo('M152 236Q220 220 284 216', '#d8f4ff', 2, 0.8)}
    <g ${lz.ocl()}>
      ${metal(lz, 'M222 150a34 34 0 1 1 0 .1z', { tono: 'oro' })}${metal(lz, 'M314 140a34 34 0 1 1 0 .1z', { tono: 'oro' })}
      <circle cx="256" cy="150" r="24" fill="${lz.rad([[0, '#e8fbff'], [0.6, '#7fd6f0'], [1, '#2a6a9a']], 0.4, 0.35, 0.7)}" stroke="#7a4012" stroke-width="2"/>
      <circle cx="348" cy="140" r="24" fill="${lz.rad([[0, '#e8fbff'], [0.6, '#7fd6f0'], [1, '#2a6a9a']], 0.4, 0.35, 0.7)}" stroke="#7a4012" stroke-width="2"/>
      <path d="M244 138q8-8 18-6M336 128q8-8 18-6" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
      ${metal(lz, 'M284 140Q302 132 318 136L316 148Q300 144 286 152Z', { tono: 'oro' })}</g>
    ${lz.forma('M430 160C470 120 520 110 556 128C520 134 488 152 466 176C490 170 512 172 530 182C496 192 462 192 436 186Z', {
      fill: lz.lin([[0, '#ffffff'], [1, '#c7e9d2']], [0, 0, 1, 1]), linea: '#5a7a68', capas: [{ d: 'M440 170Q490 140 540 130L544 134Q494 148 446 178Z', c: '#3f9e5a', o: 0.5, b: 1 }] })}`;
}

function flequillo(lz) {
  const y0 = 212;
  return pelo(lz, [
    mechon(176, 220, y0, 182, 330, 14), mechon(380, 424, y0, 418, 330, -14),
    mechon(200, 246, y0, 214, 268, 10), mechon(354, 400, y0, 386, 262, -8),
    mechon(232, 284, y0, 246, 250, 8), mechon(306, 360, y0, 344, 256, -10),
    mechon(262, 312, y0, 282, 286, 6), mechon(296, 336, y0, 320, 274, -4),
  ], PELO, { y0: 190, y1: 320, raiz: 222 })
    + lz.trazo('M214 236Q210 262 214 280M384 236Q388 260 386 276M282 236Q284 262 282 282M320 236Q318 256 320 270', PELO.linea, 1.4, 0.6);
}

export function cazadora(lz) {
  const { izq, der } = brazos(lz);
  const cuerpo = coleta(lz) + carcaj(lz) + piernas(lz) + torso(lz) + der + `<g ${lz.ocl()}>${arco(lz)}${izq}</g>`;
  const cab = `<g ${lz.ocl()}><g transform="translate(0 14) rotate(4 300 380)">
    ${cabeza(lz, { iris: ['#1d5a34', '#3fae66', '#d4ffc8', '#0c2a18'], boca: 'abierta', ojoY: 282,
      ojoI: { ceja: 16, cejaFin: 10, cejaColor: '#6c2e16' }, ojoD: { cerrado: true, ceja: 16, cejaFin: 10, cejaColor: '#6c2e16' } })}
    ${flequillo(lz)}${gorra(lz)}</g></g>`;
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + lz.destello(470, 120, 18) + lz.destello(120, 300, 12);
}
