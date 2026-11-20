// El guerrero: casco alado, armadura de placas plateada con filos dorados, guanteletes de oro, capa al viento y un
// mandoble apoyado en diagonal. Pose: puno en guardia hacia adelante, la otra mano en la empunadura.
import { cabeza, mechon, pelo, metal, remache, gema, tela, PIEL } from './partes.js';

const PELO = { base: '#4fb0e8', claro: '#b4e8fd', oscuro: '#25609e', linea: '#1f4a78' };
const CAPA = { claro: '#e58a5e', base: '#b9533b', oscuro: '#6e2722', linea: '#4e2019' };
const FORRO = { claro: '#fff5d8', base: '#f2d79a', oscuro: '#b98c4a', linea: '#7a5426' };
const TUNICA = { claro: '#7cc0f0', base: '#3a7cc8', oscuro: '#1f3f7c', linea: '#1a3260' };
const MALLA = { claro: '#3f3c66', base: '#2c2a4c', oscuro: '#1c1a34', linea: '#16142a' };

function capa(lz) {
  // la capa sale de los hombros y vuela hacia la izquierda; el borde se da vuelta y muestra el forro
  return `${tela(lz, 'M246 396C196 440 150 520 120 610C96 690 72 760 40 830C86 812 120 822 150 846C170 820 196 812 224 826C232 760 246 690 268 620L300 430Z', CAPA, {
      dir: [0.2, 0, 0.6, 1],
      pliegues: ['M206 470Q170 600 120 760L150 770Q186 620 226 480Z', 'M250 500Q226 640 196 800L214 812Q240 660 262 520Z'],
      capas: [{ d: 'M240 410Q190 470 160 560L180 570Q214 480 258 420Z', c: '#ffc9a8', o: 0.5, b: 2 }] })}
    ${tela(lz, 'M40 830C86 812 120 822 150 846C140 858 110 856 84 852C66 850 52 846 40 830Z', FORRO)}
    ${lz.trazo('M44 828C88 810 122 820 150 846', '#f2c14e', 3)}
    ${tela(lz, 'M354 396C400 430 440 500 466 590C476 640 486 690 500 730C470 724 446 712 424 690C410 640 396 560 370 480Z', CAPA, {
      dir: [0, 0, 1, 1], pliegues: ['M400 470Q430 560 450 680L470 700Q446 580 414 470Z'] })}
    ${tela(lz, 'M500 730C470 724 446 712 424 690C436 712 452 736 476 746C488 748 496 742 500 730Z', FORRO)}`;
}

function espada(lz) {
  // mandoble: hoja ancha con canal, guarda de alas doradas y gema
  return `<g transform="rotate(22 404 486)">
    <ellipse cx="404" cy="230" rx="40" ry="190" fill="#e4f6ff" opacity=".45" ${lz.blur(4)}/>
    ${lz.forma('M386 452L388 112L404 54L420 112L422 452Z', { fill: lz.lin([[0, '#ffffff'], [0.42, '#e6edf7'], [0.5, '#a8b6cc'], [0.58, '#dbe3ee'], [1, '#9aa8c0']], [0, 0, 1, 0]), linea: '#4a4664', w: 2.6,
      capas: [{ d: 'M396 112L404 70L408 112V440H396Z', c: '#ffffff', o: 0.95, b: 1 }, { d: 'M412 140L422 140V452H412Z', c: '#6f7c96', o: 0.5, b: 2 }] })}
    ${lz.forma('M400 140H408V420H400Z', { fill: lz.lin([[0, '#8fa0bc'], [1, '#c8d3e4']], [0, 0, 1, 0]), linea: '#6f7c96', w: 1.4 })}
    ${lz.trazo('M396 170l16 10M396 210l16 10M396 250l16 10', '#4fb0e8', 1.4, 0.6)}
    ${metal(lz, 'M344 450C360 432 384 438 404 446C424 438 448 432 464 450C470 462 460 472 448 468C432 462 420 466 404 470C388 466 376 462 360 468C348 472 338 462 344 450Z', { tono: 'oro',
      luz: 'M350 448C364 438 384 442 400 448L398 452C384 448 366 446 352 454Z' })}
    ${metal(lz, 'M330 452Q324 432 338 424L346 446Z', { tono: 'oro' })}${metal(lz, 'M478 452Q484 432 470 424L462 446Z', { tono: 'oro' })}
    ${gema(lz, 404, 456, 10, '#2f86d8', '#bff0ff')}
    ${lz.forma('M394 472H414V552H394Z', { fill: lz.lin([[0, '#7a4a36'], [0.5, '#5a3426'], [1, '#3a2018']], [0, 0, 1, 0]), linea: '#2e1812' })}
    ${lz.trazo('M394 482l20 9M394 498l20 9M394 514l20 9M394 530l20 9', '#2a1610', 1.8)}
    ${metal(lz, 'M390 552Q404 542 418 552L422 570Q404 582 386 570Z', { tono: 'oro' })}
    ${gema(lz, 404, 562, 5, '#2f86d8', '#bff0ff')}</g>`;
}

function piernas(lz) {
  const pierna = (x, esp) => `<g ${esp ? `transform="translate(${2 * x} 0) scale(-1 1)"` : ''}>
    ${lz.forma(`M${x - 42} 596Q${x - 48} 650 ${x - 32} 730L${x + 24} 730Q${x + 38} 650 ${x + 32} 596Z`, { fill: lz.lin([[0, MALLA.claro], [1, MALLA.oscuro]], [0, 0, 1, 0]), linea: MALLA.linea,
      capas: [{ d: `M${x - 30} 610Q${x - 34} 670 ${x - 24} 728L${x - 16} 728Q${x - 22} 670 ${x - 18} 610Z`, c: '#7a78b0', o: 0.5, b: 2 }] })}
    ${metal(lz, `M${x - 36} 748Q${x - 4} 734 ${x + 28} 748Q${x + 40} 790 ${x + 30} 834Q${x - 4} 848 ${x - 36} 834Q${x - 46} 790 ${x - 36} 748Z`, {
      luz: `M${x - 30} 752Q${x - 22} 790 ${x - 28} 830L${x - 34} 830Q${x - 34} 790 ${x - 32} 752Z`, oscuro: `M${x + 14} 750L${x + 30} 750V834H${x + 12}Z` })}
    ${lz.trazo(`M${x - 4} 744V840`, '#8592ad', 1.6, 0.8)}
    ${metal(lz, `M${x - 40} 832Q${x - 2} 822 ${x + 32} 834L${x + 40} 852Q${x + 50} 872 ${x + 26} 878H${x - 46}Q${x - 62} 872 ${x - 52} 856Z`, {
      luz: `M${x - 44} 846Q${x - 10} 836 ${x + 30} 846V850Q${x - 10} 842 ${x - 44} 852Z` })}
    ${metal(lz, `M${x - 56} 858Q${x - 40} 852 ${x - 26} 862L${x - 26} 878H${x - 50}Q${x - 62} 872 ${x - 56} 858Z`, { tono: 'oro' })}
    ${metal(lz, `M${x - 40} 718Q${x - 6} 700 ${x + 28} 718Q${x + 34} 744 ${x - 6} 758Q${x - 46} 744 ${x - 40} 718Z`, {
      luz: `M${x - 32} 718Q${x - 10} 708 ${x + 10} 712L${x + 6} 718Q${x - 12} 716 ${x - 30} 726Z` })}
    ${metal(lz, `M${x - 22} 724Q${x - 6} 716 ${x + 10} 724Q${x + 12} 738 ${x - 6} 742Q${x - 24} 738 ${x - 22} 724Z`, { tono: 'oro' })}
    ${remache(x - 6, 731, 3.6, 'plata')}</g>`;
  return `<g transform="rotate(8 262 600)">${pierna(262, false)}</g><g transform="rotate(-7 338 600)">${pierna(338, true)}</g>`;
}

function torso(lz) {
  return `
    ${tela(lz, 'M224 500Q300 528 376 500L412 612Q300 640 188 612Z', TUNICA, {
      pliegues: ['M244 530Q236 580 222 616L234 620Q246 582 254 532Z', 'M346 530Q356 580 372 618L384 614Q368 578 356 530Z', 'M300 540V630H290V540Z'],
      capas: [{ d: 'M190 600Q300 640 410 600L412 612Q300 650 188 612Z', c: '#f2c14e', o: 1 }] })}
    ${lz.trazo('M190 606Q300 640 410 606', '#7a4a1e', 1.6, 0.8)}
    <path d="M206 590Q300 616 394 590L398 602Q300 628 202 602Z" fill="${MALLA.base}" opacity=".9"/>
    ${[214, 236, 258, 280, 302, 324, 346, 368, 388].map((x) => `<path d="M${x} 594q11 10 22 0" fill="none" stroke="#8592ad" stroke-width="2"/>`).join('')}
    ${metal(lz, 'M226 512Q300 534 374 512L382 548Q300 572 218 548Z', { luz: 'M230 518Q262 530 296 534V540Q262 538 228 526Z', oscuro: 'M330 522L382 548L340 566Z' })}
    ${metal(lz, 'M218 546Q300 570 382 546L392 582Q300 608 208 582Z', { luz: 'M222 552Q262 566 300 570V576Q262 574 220 560Z', oscuro: 'M334 562L392 582L344 600Z' })}
    ${lz.trazo('M228 548Q300 568 374 548M220 582Q300 604 384 582', '#f2c14e', 2.4, 0.9)}
    ${metal(lz, 'M226 396Q300 372 374 396L390 500Q300 536 210 500Z', {
      luz: 'M236 402Q250 450 236 498L222 494Q228 450 230 404Z', oscuro: 'M330 392L390 500L328 526Z',
      capas: [{ d: 'M268 420Q300 412 300 470Q270 470 262 440Z', c: '#ffffff', o: 0.55, b: 2 }] })}
    ${lz.trazo('M300 388V528', '#8592ad', 2.2, 0.8)}
    ${lz.trazo('M244 438Q272 452 298 448M356 438Q328 452 302 448', '#8592ad', 1.8, 0.7)}
    ${lz.trazo('M236 474Q300 500 364 474', '#8592ad', 1.8, 0.7)}
    ${metal(lz, 'M262 388Q300 374 338 388L330 420Q300 432 270 420Z', { tono: 'oro', luz: 'M268 392Q290 384 312 384V388Q290 390 270 398Z' })}
    ${gema(lz, 300, 404, 9, '#2f86d8', '#bff0ff')}
    ${lz.forma('M210 498Q300 528 390 498L392 520Q300 552 208 520Z', { fill: lz.lin([[0, '#93603f'], [1, '#56321f']]), linea: '#331c12',
      capas: [{ d: 'M210 498Q300 528 390 498V504Q300 534 210 504Z', c: '#c4895c', o: 0.8, b: 1 }] })}
    ${lz.trazo('M214 508Q300 538 388 508', '#c4895c', 1.2, 0.8)}
    ${metal(lz, 'M282 506H318V538H282Z', { tono: 'oro', luz: 'M286 510H296V534H286Z' })}
    ${lz.forma('M292 514H308V530H292Z', { fill: '#7a4a1e', linea: '#4e2c10', w: 1.4 })}`;
}

// escarcelas: dos placas sobre cada muslo, colgando del faldar
function escarcelas(lz) {
  const placa = (x, r) => `<g transform="rotate(${r} ${x} 590)">
    ${metal(lz, `M${x - 44} 586Q${x - 6} 600 ${x + 34} 586L${x + 30} 650Q${x - 6} 664 ${x - 40} 650Z`, {
      luz: `M${x - 38} 594Q${x - 30} 620 ${x - 36} 646L${x - 40} 646Q${x - 42} 620 ${x - 42} 596Z`, oscuro: `M${x + 14} 590L${x + 34} 586L${x + 30} 650H${x + 12}Z` })}
    ${lz.trazo(`M${x - 40} 640Q${x - 6} 654 ${x + 30} 640`, '#f2c14e', 2.6)}
    ${metal(lz, `M${x - 36} 618Q${x - 6} 630 ${x + 26} 618L${x + 24} 676Q${x - 6} 688 ${x - 34} 676Z`, {
      luz: `M${x - 30} 626Q${x - 24} 650 ${x - 30} 672L${x - 34} 672Q${x - 34} 650 ${x - 34} 628Z` })}
    ${lz.trazo(`M${x - 34} 668Q${x - 6} 680 ${x + 24} 668`, '#f2c14e', 2.2)}${remache(x - 6, 604, 3.6)}</g>`;
  return placa(258, 8) + placa(342, -8);
}

function hombrera(lz, cx, esp) {
  const t = esp ? `transform="translate(${2 * cx} 0) scale(-1 1)"` : '';
  return `<g ${t}>
    ${metal(lz, `M${cx - 58} 470Q${cx - 70} 446 ${cx - 56} 430Q${cx - 6} 450 ${cx + 40} 430Q${cx + 46} 452 ${cx + 30} 468Q${cx - 14} 486 ${cx - 58} 470Z`, {
      luz: `M${cx - 54} 444Q${cx - 6} 460 ${cx + 30} 444V450Q${cx - 6} 468 ${cx - 56} 452Z` })}
    ${lz.trazo(`M${cx - 62} 462Q${cx - 10} 480 ${cx + 36} 460`, '#f2c14e', 2.6)}
    ${metal(lz, `M${cx - 68} 434C${cx - 74} 386 ${cx - 34} 360 ${cx + 6} 362C${cx + 44} 366 ${cx + 60} 392 ${cx + 50} 422Q${cx - 8} 456 ${cx - 68} 434Z`, {
      luz: `M${cx - 58} 424C${cx - 58} 392 ${cx - 30} 376 ${cx - 2} 374Q${cx - 34} 392 ${cx - 40} 430Z`,
      oscuro: `M${cx + 20} 368Q${cx + 62} 392 ${cx + 50} 422L${cx + 20} 440Z` })}
    ${metal(lz, `M${cx - 72} 436Q${cx - 8} 460 ${cx + 52} 424L${cx + 50} 442Q${cx - 10} 478 ${cx - 70} 456Z`, { tono: 'oro',
      luz: `M${cx - 66} 440Q${cx - 8} 462 ${cx + 46} 432V436Q${cx - 8} 468 ${cx - 66} 446Z` })}
    ${remache(cx - 46, 446)}${remache(cx - 8, 452)}${remache(cx + 30, 440)}
    ${lz.trazo(`M${cx - 48} 410Q${cx - 6} 388 ${cx + 30} 396M${cx - 36} 392Q${cx - 4} 376 ${cx + 20} 380`, '#8592ad', 1.8, 0.7)}</g>`;
}

function brazos(lz) {
  // izquierdo (del que mira): puno en guardia, grande, con nudillos y placas
  const izq = `${lz.forma('M196 440Q166 470 160 520L196 530Q204 490 226 466Z', { fill: lz.lin([[0, MALLA.claro], [1, MALLA.oscuro]], [0, 0, 1, 0]), linea: MALLA.linea })}
    ${metal(lz, 'M150 494Q138 470 166 462L216 468Q238 478 232 506L222 560Q208 586 174 582L146 570Q124 556 132 530Z', { tono: 'oro',
      luz: 'M146 484Q160 520 148 560L136 556Q128 520 138 490Z', oscuro: 'M200 468L232 506L220 572L198 572Z' })}
    ${metal(lz, 'M140 470Q178 456 220 466L224 484Q178 476 138 490Z', { tono: 'plata' })}
    ${lz.trazo('M138 476Q178 466 222 474', '#f2c14e', 2)}
    ${[0, 1, 2, 3].map((i) => metal(lz, `M${140 + i * 20} ${506 + i * 2}q10-6 20 0v${40 - i * 4}q-10 8-20 0z`, { tono: 'oro',
      luz: `M${143 + i * 20} ${510 + i * 2}h5v${30 - i * 4}h-5z` })).join('')}
    ${metal(lz, 'M196 548Q214 540 230 552Q234 570 212 576Q190 576 186 562Z', { tono: 'oro', luz: 'M196 550Q210 546 222 552L220 556Q208 552 198 556Z' })}
    ${remache(168, 494, 4.8, 'plata')}${remache(198, 494, 4.8, 'plata')}`;
  const der = lz.forma('M372 434Q406 446 414 474L390 490Q378 468 360 460Z', { fill: lz.lin([[0, MALLA.claro], [1, MALLA.oscuro]], [0, 0, 1, 0]), linea: MALLA.linea });
  return { izq, der };
}

function manoDerecha(lz) {
  return `${metal(lz, 'M378 462Q374 442 398 440L432 444Q452 452 448 474L440 504Q428 520 404 516L384 510Q368 498 374 482Z', { tono: 'oro',
      luz: 'M380 450Q392 480 382 508L370 504Q366 476 374 456Z', oscuro: 'M420 446L448 474L438 512Z' })}
    ${lz.trazo('M386 470Q412 466 442 474M384 490Q410 486 438 494', '#9c5c1c', 2.2, 0.85)}
    ${remache(400, 456, 4, 'plata')}`;
}

function casco(lz) {
  const ala = (esp) => `<g ${esp ? 'transform="translate(600 0) scale(-1 1)"' : ''}>
    ${metal(lz, 'M406 178C446 146 490 104 532 30C540 78 534 104 520 126C544 118 566 120 584 130C560 156 530 168 502 174C522 180 534 190 540 204C498 212 452 214 416 218Z', {
      luz: 'M420 176C460 150 500 112 528 52L532 62C508 112 470 150 426 184Z', oscuro: 'M430 212C470 206 510 200 536 202L540 204C500 214 454 218 418 220Z' })}
    ${metal(lz, 'M412 196C452 186 494 172 526 150C516 168 498 182 476 192C494 194 506 200 512 208C478 214 446 216 418 216Z', { tono: 'plata' })}
    ${lz.trazo('M428 192C468 172 506 144 532 96M434 204C476 194 516 178 552 152M440 212C474 210 504 206 524 202', '#8592ad', 1.8, 0.8)}
    <path d="M500 66Q520 50 534 38" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".95"/></g>`;
  return `${ala(false)}${ala(true)}
    ${metal(lz, 'M166 232C152 126 220 62 300 62C380 62 448 126 434 232Q300 200 166 232Z', {
      luz: 'M190 206C186 126 236 84 300 78Q234 112 222 210Z', oscuro: 'M380 86Q446 136 434 232L380 222Z',
      capas: [{ d: 'M250 90Q300 76 350 90Q300 96 250 106Z', c: '#ffffff', o: 0.9, b: 1 }] })}
    ${metal(lz, 'M286 66Q300 58 314 66L318 204Q300 212 282 204Z', { luz: 'M290 70Q296 66 300 66V204H290Z', oscuro: 'M308 70L318 204H308Z' })}
    ${lz.trazo('M236 190C226 150 250 130 272 140C286 148 280 168 266 166M364 190C374 150 350 130 328 140C314 148 320 168 334 166', '#c69a3c', 3, 0.95)}
    ${lz.trazo('M206 214C196 176 210 150 232 146M394 214C404 176 390 150 368 146', '#c69a3c', 2.4, 0.8)}
    ${lz.trazo('M246 120Q260 104 290 112M310 112Q340 104 354 120', '#ffffff', 2.6, 0.9)}
    ${metal(lz, 'M158 240Q150 300 172 340Q186 312 190 260Z', { luz: 'M162 252Q160 292 170 322L174 318Q168 290 168 252Z' })}
    ${metal(lz, 'M442 240Q450 300 428 340Q414 312 410 260Z', { oscuro: 'M430 250Q446 300 428 336Z' })}
    ${lz.trazo('M164 300Q172 312 182 314M436 300Q428 312 418 314', '#f2c14e', 2.2)}
    ${metal(lz, 'M154 230Q300 188 446 230L442 258Q300 218 158 258Z', { luz: 'M160 232Q300 194 440 232V236Q300 200 160 238Z' })}
    ${lz.trazo('M158 252Q300 214 442 252', '#f2c14e', 2.6)}
    ${remache(190, 240, 4)}${remache(244, 228, 4)}${remache(356, 228, 4)}${remache(410, 240, 4)}
    ${metal(lz, 'M282 100Q300 82 318 100L314 142Q300 152 286 142Z', { tono: 'oro', luz: 'M288 100Q298 90 306 92L302 96Q294 96 290 104Z' })}
    ${gema(lz, 300, 122, 8, '#2f86d8', '#bff0ff')}`;
}

function cabello(lz) {
  const y0 = 214;
  const fleq = [
    mechon(172, 214, y0, 174, 346, 12), mechon(386, 428, y0, 426, 346, -12),
    mechon(190, 232, y0, 196, 300, 8), mechon(368, 410, y0, 404, 300, -8),
    mechon(214, 252, y0, 222, 244, 4), mechon(348, 386, y0, 378, 244, -4),
    mechon(236, 276, y0, 250, 236, 6), mechon(324, 364, y0, 350, 236, -6),
    mechon(258, 300, y0, 284, 268, 8), mechon(300, 342, y0, 318, 270, -8),
    mechon(280, 320, y0, 298, 290, 2),
  ];
  return pelo(lz, fleq, PELO, { y0: 196, y1: 330, raiz: 222 })
    + lz.trazo('M206 254Q204 276 206 296M392 254Q396 276 394 296M262 254Q262 274 264 292M338 254Q338 274 336 292M300 252V306', PELO.linea, 1.4, 0.6);
}

export function guerrero(lz) {
  const { izq, der } = brazos(lz);
  const cuerpo = capa(lz) + piernas(lz) + torso(lz) + escarcelas(lz) + der + `<g ${lz.ocl()}>${espada(lz)}${manoDerecha(lz)}</g>` + `<g ${lz.ocl()}><g transform="translate(236 410) scale(.86) translate(-236 -410)">${hombrera(lz, 236, false)}</g><g transform="translate(364 410) scale(.86) translate(-364 -410)">${hombrera(lz, 364, true)}</g></g>` + `<g ${lz.ocl()}>${izq}</g>`;
  const cab = `<g ${lz.ocl()}><g transform="translate(0 14) rotate(-3 300 380)">${cabeza(lz, { iris: ['#24466e', '#4f86c0', '#c4e6ff', '#141c34'], boca: 'dientes',
    ojoY: 282, ojoI: { ceja: 18, cejaFin: 26, cejaColor: '#25609e' }, ojoD: { ceja: 18, cejaFin: 26, cejaColor: '#25609e' } })}
    ${cabello(lz)}<g transform="translate(300 196) scale(.96 .84) translate(-300 -232)">${casco(lz)}</g></g></g>`;
  const brillos = lz.destello(520, 130, 22) + lz.destello(150, 470, 14) + lz.destello(470, 330, 10);
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + brillos;
}
