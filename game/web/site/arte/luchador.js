// El luchador (Fighter): pelo rosa en puntas con vincha y cintas, chaleco de artes marciales sin mangas con faja,
// pantalones anchos, guanteletes con cuchillas de puno y una lanza cruzada a la espalda. Guino y signo de la paz.
import { cabeza, mechon, pelo, metal, remache, gema, tela, PIEL } from './partes.js';

const PELO = { base: '#f27aa6', claro: '#ffd2e4', oscuro: '#a83a6a', linea: '#7c2450' };
const ROJO = { claro: '#ff8a7a', base: '#d8403e', oscuro: '#7a1a22', linea: '#5a1218' };
const CREMA = { claro: '#fffaf0', base: '#f3e6cc', oscuro: '#c2a87e', linea: '#7a5a36' };
const AZUL = { claro: '#6a7ad6', base: '#33408e', oscuro: '#161c4e', linea: '#10143a' };

function lanza(lz) {
  return `<g transform="rotate(-38 300 470)">
    ${lz.forma('M292 40H308L310 900H290Z', { fill: lz.lin([[0, '#d8a46a'], [0.5, '#8a5233'], [1, '#4e2a18']], [0, 0, 1, 0]), linea: '#3a1e10' })}
    ${lz.forma('M300 -100L322 -10L312 44H288L278 -10Z', { fill: lz.lin([[0, '#ffffff'], [0.45, '#e3e9f3'], [0.55, '#9fadc4'], [1, '#d6deeb']], [0, 0, 1, 0]), linea: '#4e4a68',
      capas: [{ d: 'M298 -80L300 -96L302 -80V40H298Z', c: '#fff', o: 0.9, b: 1 }] })}
    ${metal(lz, 'M276 40Q300 30 324 40L322 60Q300 52 278 60Z', { tono: 'oro' })}
    ${lz.forma('M310 60C340 70 350 100 336 130C330 110 320 96 306 90Z', { fill: lz.lin([[0, '#ff8a7a'], [1, '#7a1a22']]), linea: '#5a1218' })}
    ${lz.forma('M290 60C260 76 254 110 268 136C272 114 282 98 296 90Z', { fill: lz.lin([[0, '#ff8a7a'], [1, '#7a1a22']]), linea: '#5a1218' })}</g>`;
}

function piernas(lz) {
  return `${tela(lz, 'M226 560Q300 580 374 560L404 780Q376 800 336 790L304 640H296L264 790Q224 800 196 780Z', CREMA, { dir: [0, 0, 0.6, 1],
      pliegues: ['M244 600Q230 690 214 776H228Q240 690 256 604Z', 'M356 600Q370 690 386 776H372Q360 690 344 604Z', 'M300 600V650H294V600Z'],
      capas: [{ d: 'M232 572Q216 680 200 776H208Q222 680 240 576Z', c: '#ffffff', o: 0.7, b: 1 }] })}
    ${tela(lz, 'M198 770Q232 790 266 780L262 810Q232 818 200 806Z', AZUL)}${tela(lz, 'M334 780Q368 790 402 770L400 806Q368 818 338 810Z', AZUL)}
    ${tela(lz, 'M206 806Q236 816 262 808L270 852Q278 874 254 878H196Q180 870 192 852Z', ROJO, { capas: [{ d: 'M210 812Q216 840 206 870H196Z', c: '#ffc8b8', o: 0.6, b: 1 }] })}
    ${tela(lz, 'M338 808Q364 816 394 806L408 852Q420 870 404 878H346Q322 874 330 852Z', ROJO)}
    ${lz.trazo('M206 830Q234 838 264 830M336 830Q366 838 396 830', '#f2c14e', 2.4)}`;
}

function torso(lz) {
  return `
    ${tela(lz, 'M250 392Q300 380 350 392L364 520Q300 540 236 520Z', AZUL, { dir: [0, 0, 1, 0.3],
      pliegues: ['M330 398L364 520L334 530Z', 'M300 400V520H294V400Z'], capas: [{ d: 'M254 398Q262 450 248 516H240Z', c: '#a8b4ff', o: 0.6, b: 1 }] })}
    ${tela(lz, 'M276 392L300 450L324 392L320 420L300 470L280 420Z', CREMA)}
    ${tela(lz, 'M262 386L300 470L338 386L344 400L300 492L256 400Z', ROJO)}
    ${lz.trazo('M262 388L300 474L338 388', '#f2c14e', 2.4)}
    ${tela(lz, 'M226 508Q300 534 374 508L382 568Q300 594 218 568Z', ROJO, { pliegues: ['M260 520Q256 548 260 576H270Q266 548 270 522Z', 'M330 522Q334 548 330 578H340Q344 548 340 520Z'],
      capas: [{ d: 'M226 512Q300 538 374 512V520Q300 546 226 520Z', c: '#ffb4a4', o: 0.8, b: 1 }] })}
    ${tela(lz, 'M330 560C350 600 352 650 336 700C360 680 376 640 374 600Z', ROJO)}${tela(lz, 'M314 566C320 610 312 660 290 700C318 690 340 650 342 606Z', ROJO)}
    ${metal(lz, 'M286 530H314V560H286Z', { tono: 'oro' })}${gema(lz, 300, 545, 7, '#e04a6a', '#ffe0ea')}`;
}

function brazos(lz) {
  const piel = (d, s) => lz.forma(d, { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: s, c: PIEL.sombra, o: 0.75, b: 2 }] });
  const guante = (d, luz) => metal(lz, d, { tono: 'oro', luz });
  return {
    // brazo izquierdo (del que mira) en guardia hacia adelante, con el puno grande
    izq: `${piel('M252 400Q218 410 204 448Q194 480 200 510L226 512Q224 482 236 458Q248 440 262 432Z', 'M236 460Q226 486 226 510H212Z')}
      ${guante('M180 500Q176 480 200 476L236 480Q256 488 252 512L244 556Q232 576 204 572L180 566Q162 556 168 536Z', 'M182 488Q194 520 184 560L172 556Q166 524 174 496Z')}
      ${metal(lz, 'M182 486Q148 470 134 444Q160 452 186 470Z', { tono: 'plata' })}${metal(lz, 'M194 480Q170 456 166 428Q186 446 200 474Z', { tono: 'plata' })}
      ${[0, 1, 2, 3].map((i) => guante(`M${176 + i * 18} ${514 + i * 2}q9-6 18 0v${34 - i * 4}q-9 7-18 0z`, `M${179 + i * 18} ${518 + i * 2}h4v${24 - i * 4}h-4z`)).join('')}
      ${tela(lz, 'M196 470Q220 460 248 470L252 488Q222 478 194 488Z', ROJO)}`,
    // brazo derecho arriba haciendo la V
    der: `<g transform="translate(52 6) rotate(18 400 380)">${piel('M348 400Q382 400 400 372Q414 350 418 318L394 312Q390 340 378 354Q364 370 340 376Z', 'M394 316Q392 346 380 360L404 354Q416 336 416 320Z')}
      ${guante('M386 330Q376 316 392 304L420 300Q438 304 436 322L432 346Q422 360 404 356L392 352Q380 346 386 330Z', 'M388 316Q398 330 392 350L384 346Q380 332 384 320Z')}
      ${lz.forma('M398 306L388 250Q386 238 396 238Q404 238 406 250L414 302Z', { fill: PIEL.base, linea: PIEL.linea })}
      ${lz.forma('M414 302L420 246Q422 234 432 236Q440 240 436 252L428 304Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M428 240L436 252L428 304H424Z', c: PIEL.sombra, o: 0.7, b: 1 }] })}
      ${tela(lz, 'M380 344Q404 336 428 346L426 364Q404 356 382 362Z', ROJO)}</g>${piel('M346 396Q380 392 404 380L410 404Q380 418 350 420Z', 'M380 400L408 396V404Z')}`,
  };
}

function cabello(lz) {
  const y0 = 204;
  const puntas = pelo(lz, [
    'M176 236L120 170L190 176L150 96L224 140L232 50L282 118L320 40L344 120L404 60L396 142L470 110L420 184L486 196L424 236Q300 190 176 236Z',
  ], PELO, { y0: 40, y1: 240, raiz: 0 });
  const fleq = pelo(lz, [
    mechon(170, 212, y0, 156, 318, 10), mechon(388, 430, y0, 446, 312, -10),
    mechon(196, 240, y0, 200, 270, 10), mechon(360, 404, y0, 406, 266, -8),
    mechon(226, 272, y0, 238, 256, 8), mechon(326, 372, y0, 364, 250, -8),
    mechon(258, 302, y0, 266, 290, 10), mechon(298, 340, y0, 330, 270, -8),
  ], PELO, { y0: 120, y1: 320, raiz: 214 });
  return puntas + fleq + lz.trazo('M230 120Q240 160 236 200M320 110Q314 160 318 196M400 150Q384 180 380 206M200 186Q210 206 212 220', PELO.linea, 1.6, 0.6)
    + lz.forma('M232 136Q290 104 352 126Q290 120 240 152Z', { fill: '#ffffff', sinLinea: true, extra: 'opacity=".6"' });
}

function vincha(lz) {
  return `${tela(lz, 'M168 214Q300 172 432 214L430 240Q300 198 170 240Z', ROJO, { capas: [{ d: 'M168 214Q300 172 432 214V220Q300 180 168 222Z', c: '#ffc8b8', o: 0.8, b: 1 }] })}
    ${metal(lz, 'M282 188Q300 180 318 188L314 214Q300 220 286 214Z', { tono: 'plata' })}
    ${lz.trazo('M290 198l20 8M310 198l-20 8', '#5d5470', 2)}
    ${tela(lz, 'M430 218C470 220 500 250 520 300C500 290 484 284 464 286C480 300 490 320 492 348C468 320 446 290 428 240Z', ROJO, { dir: [0, 0, 1, 1] })}
    ${tela(lz, 'M426 230C456 250 466 290 460 330C450 306 438 290 420 282Z', ROJO)}`;
}

export function luchador(lz) {
  const { izq, der } = brazos(lz);
  const cuerpo = `<g ${lz.ocl()}>${lanza(lz)}</g>` + piernas(lz) + torso(lz) + `<g ${lz.ocl()}>${der}</g>` + `<g ${lz.ocl()}>${izq}</g>`;
  const cab = `<g ${lz.ocl()}><g transform="translate(0 14) rotate(5 300 380)">
    ${cabeza(lz, { iris: ['#6a3a2a', '#c07a4a', '#ffe0b8', '#2a160c'], boca: 'abierta', ojoY: 282,
      ojoI: { cerrado: true, ceja: 14, cejaFin: 24, cejaColor: '#a83a6a' }, ojoD: { ceja: 14, cejaFin: 24, cejaColor: '#a83a6a' } })}
    ${cabello(lz)}${vincha(lz)}</g></g>`;
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + lz.destello(470, 240, 16) + lz.destello(120, 600, 11);
}
