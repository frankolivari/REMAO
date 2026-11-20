// El espadachin magico (Spellsword): pelo plateado, abrigo largo violeta con faldones y ribetes turquesa, hombrera
// de cristal, la espada de cristal magico brillando en alto y un circulo runico detras.
import { cabeza, mechon, pelo, metal, remache, gema, tela, bordado, PIEL } from './partes.js';

const PELO = { base: '#c9d2ee', claro: '#ffffff', oscuro: '#7d86b8', linea: '#535c8e' };
const VIOLETA = { claro: '#a38ae6', base: '#5e44a8', oscuro: '#2c1d66', linea: '#21154c' };
const NEGRO = { claro: '#58587e', base: '#33335a', oscuro: '#1a1a36', linea: '#12122a' };
const TURQ = { claro: '#c8fff6', base: '#4fd6c8', oscuro: '#1f8a88', linea: '#14605e' };
const BLANCO = { claro: '#ffffff', base: '#f1f0f8', oscuro: '#c0bcd6', linea: '#6a6286' };

function runas(lz) {
  const marcas = [];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2, x = 300 + Math.cos(a) * 252, y = 470 + Math.sin(a) * 252;
    marcas.push(`<path d="M${x - 6} ${y - 8}l6 16 6-16M${x - 7} ${y}h14" transform="rotate(${(a * 180) / Math.PI + 90} ${x} ${y})" stroke="#9ff7ef" stroke-width="2" fill="none" opacity=".8"/>`);
  }
  return `<g opacity=".9"><circle cx="300" cy="470" r="270" fill="#7ff0e6" opacity=".12" ${lz.blur(4)}/>
    <circle cx="300" cy="470" r="270" fill="none" stroke="#9ff7ef" stroke-width="3" opacity=".7"/>
    <circle cx="300" cy="470" r="234" fill="none" stroke="#9ff7ef" stroke-width="1.6" opacity=".6"/>
    <circle cx="300" cy="470" r="200" fill="none" stroke="#9ff7ef" stroke-width="1.2" stroke-dasharray="6 10" opacity=".6"/>
    <path d="M300 230L507 590H93Z M300 710L93 350H507Z" fill="none" stroke="#9ff7ef" stroke-width="1.4" opacity=".45"/>${marcas.join('')}</g>`;
}

function abrigo(lz) {
  return `
    ${tela(lz, 'M236 470C226 560 196 700 170 850Q216 862 262 846L290 600H310L338 846Q384 862 430 850C404 700 374 560 364 470Z', VIOLETA, { dir: [0, 0, 0.5, 1],
      pliegues: ['M240 520Q216 680 196 840L214 846Q234 680 254 524Z', 'M360 520Q384 680 404 840L386 846Q366 680 346 524Z'],
      capas: [{ d: 'M238 480Q220 640 184 846L172 846Q206 640 230 484Z', c: '#c8b6ff', o: 0.5, b: 1 }] })}
    ${lz.trazo('M172 846Q216 858 262 842M338 842Q384 858 428 846', '#4fd6c8', 3)}
    ${tela(lz, 'M268 560L258 760H288L300 620L312 760H342L332 560Z', NEGRO)}
    ${tela(lz, 'M250 744Q272 734 292 744L296 840L312 856Q318 874 298 878H246Q232 872 240 858Z', NEGRO, { capas: [{ d: 'M252 750Q262 800 256 850H246Z', c: '#9a9ad0', o: 0.6, b: 1 }] })}
    ${tela(lz, 'M308 744Q330 734 350 744L360 858Q368 872 354 878H302Q282 874 288 856L304 840Z', NEGRO)}
    ${metal(lz, 'M248 800Q272 790 296 800L296 814Q272 806 248 816Z', { tono: 'plata' })}${metal(lz, 'M304 800Q328 790 352 800L352 816Q328 806 304 814Z', { tono: 'plata' })}
    ${tela(lz, 'M240 386Q300 370 360 386L368 486Q300 512 232 486Z', VIOLETA, { dir: [0, 0, 1, 0.3],
      pliegues: ['M330 390L368 486L334 500Z'], capas: [{ d: 'M246 392Q254 440 242 484H234Z', c: '#c8b6ff', o: 0.55, b: 1 }] })}
    ${tela(lz, 'M276 380L300 450L324 380L318 440L300 470L282 440Z', BLANCO)}
    ${tela(lz, 'M262 382Q300 352 338 382L326 404L300 384L274 404Z', VIOLETA)}
    ${lz.trazo('M276 388L300 466L324 388', '#4fd6c8', 2.6)}
    ${[410, 440].map((y) => `<path d="M286 ${y}h28" stroke="#d6c89a" stroke-width="3"/>`).join('')}
    ${tela(lz, 'M228 480Q300 504 372 480L376 504Q300 528 224 504Z', NEGRO)}
    ${metal(lz, 'M282 482H318V512H282Z', { tono: 'plata' })}${gema(lz, 300, 497, 8, '#2fc6b8', '#e8fffb')}
    ${lz.trazo('M244 396V480M356 396V480', '#4fd6c8', 2.4)}
    ${[414, 438, 462].map((y) => `${remache(262, y, 4.4, 'plata')}${remache(338, y, 4.4, 'plata')}`).join('')}
    ${tela(lz, 'M244 384C214 400 196 440 192 500Q214 520 238 516Q236 460 262 420Z', { claro: '#5ad8c8', base: '#1f8a88', oscuro: '#0e4a50', linea: '#0b3a3e' })}
    ${lz.trazo('M196 498Q216 514 238 512', '#d6c89a', 2.4)}
    ${tela(lz, 'M330 512Q352 508 362 520L358 560Q344 568 330 560Z', { claro: '#c98d5c', base: '#8a5233', oscuro: '#4e2a18', linea: '#3a1e10' })}
    ${metal(lz, 'M338 520h16v10h-16z', { tono: 'plata' })}
    ${bordado(lz, 'M180 840Q230 852 262 842', '#4fd6c8', 6)}${bordado(lz, 'M338 842Q372 852 422 840', '#4fd6c8', 6)}`;
}

function hombrera(lz) {
  return `<g ${lz.ocl()}>${metal(lz, 'M330 392C350 360 400 356 420 380C430 396 426 414 410 424Q370 416 338 412Z', { tono: 'plata',
      luz: 'M346 382Q370 366 398 368L396 374Q372 374 350 390Z' })}
    ${lz.forma('M352 394L370 352L390 392L380 406Z', { fill: lz.lin([[0, '#ffffff'], [0.5, '#9ff7ef'], [1, '#2fb8aa']], [0, 0, 1, 1]), linea: '#14605e' })}
    ${lz.forma('M384 396L410 362L414 404L400 414Z', { fill: lz.lin([[0, '#ffffff'], [0.5, '#9ff7ef'], [1, '#2fb8aa']], [0, 0, 1, 1]), linea: '#14605e' })}</g>`;
}

function brazos(lz) {
  return {
    izq: `${tela(lz, 'M244 390Q206 402 192 446Q182 490 192 532L232 534Q230 490 242 460Z', VIOLETA, { dir: [0, 0, 1, 0.4] })}
      ${tela(lz, 'M196 512Q214 502 232 512L232 546Q214 554 196 546Z', NEGRO)}
      ${lz.trazo('M196 516Q214 508 232 516', '#4fd6c8', 2.2)}
      ${lz.forma('M196 548Q206 536 226 542Q238 558 230 574Q216 584 200 576Q188 564 196 548Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M214 560Q230 562 230 574L204 578Z', c: PIEL.sombra, o: 0.8, b: 1 }] })}`,
    der: `${tela(lz, 'M356 392Q392 380 412 350Q430 320 432 286L406 280Q402 316 380 340Q362 360 344 372Z', VIOLETA, { dir: [1, 0, 0, 0.4] })}
      ${tela(lz, 'M408 300Q420 288 438 296L434 318Q420 324 404 316Z', NEGRO)}`,
  };
}

function espada(lz) {
  return `<g transform="rotate(18 424 276)">
    <ellipse cx="424" cy="80" rx="60" ry="230" fill="#7ff0e6" opacity=".4" ${lz.blur(5)}/>
    ${lz.forma('M408 250L406 -40L424 -110L442 -40L440 250Z', { fill: lz.lin([[0, '#e8fffb'], [0.35, '#9ff7ef'], [0.5, '#ffffff'], [0.65, '#6fe0d6'], [1, '#1f9a96']], [0, 0, 1, 0]), linea: '#14605e', w: 2.4,
      capas: [{ d: 'M418 -60L424 -100L428 -60V240H418Z', c: '#ffffff', o: 0.95, b: 1 }, { d: 'M408 0L440 -20V40L408 60Z', c: '#ffffff', o: 0.35, b: 2 }, { d: 'M408 140L440 120V180L408 200Z', c: '#ffffff', o: 0.3, b: 2 }] })}
    ${lz.trazo('M414 -20L434 -40M414 60L434 40M414 140L434 120M414 210L434 190', '#ffffff', 1.6, 0.8)}
    ${metal(lz, 'M372 252Q424 236 476 252L470 270Q424 258 378 270Z', { tono: 'plata' })}
    ${lz.forma('M372 252L350 230L366 262Z', { fill: '#9ff7ef', linea: '#14605e', w: 1.6 })}${lz.forma('M476 252L498 230L482 262Z', { fill: '#9ff7ef', linea: '#14605e', w: 1.6 })}
    ${gema(lz, 424, 262, 10, '#2fc6b8', '#e8fffb')}
    ${lz.forma('M414 272H434V340H414Z', { fill: lz.lin([[0, '#5e44a8'], [1, '#2c1d66']], [0, 0, 1, 0]), linea: '#21154c' })}
    ${lz.trazo('M414 284l20 8M414 300l20 8M414 316l20 8', '#4fd6c8', 1.6)}
    ${metal(lz, 'M410 340Q424 330 438 340L440 356Q424 366 408 356Z', { tono: 'plata' })}</g>
    ${lz.forma('M412 278Q414 262 432 262Q450 266 448 284Q444 300 428 300Q412 296 412 278Z', { fill: PIEL.base, linea: PIEL.linea, capas: [{ d: 'M430 266Q448 272 446 286L432 282Z', c: PIEL.sombra, o: 0.7, b: 1 }] })}
    ${lz.trazo('M418 272q10-4 22 2M416 284q10-4 24 2', PIEL.linea, 1.6, 0.8)}
    ${lz.destello(560, 60, 20)}${lz.destello(470, 130, 12)}`;
}

function cabello(lz) {
  const y0 = 196;
  const atras = pelo(lz, ['M170 230C150 170 196 104 300 100C404 104 450 170 430 230C452 290 444 340 420 380L404 300L396 340L380 280H220L204 340L196 300L180 380C156 340 148 290 170 230Z'], PELO, { y0: 100, y1: 380, raiz: 0 });
  const coronilla = pelo(lz, ['M172 230C162 150 222 108 300 108C378 108 438 150 428 230Q300 196 172 230Z'], PELO, { y0: 100, y1: 260, raiz: 0 });
  const fleq = coronilla + pelo(lz, [
    mechon(168, 214, y0, 160, 352, 12), mechon(386, 432, y0, 444, 340, -14),
    mechon(194, 244, y0, 196, 290, 12), mechon(356, 406, y0, 410, 286, -12),
    mechon(222, 272, y0, 218, 254, 14), mechon(328, 378, y0, 386, 248, -10),
    mechon(250, 300, y0, 252, 300, 14), mechon(290, 334, y0, 316, 262, -6),
    'M190 220C210 140 280 110 340 120C300 130 270 150 250 186Z',
  ], PELO, { y0: 120, y1: 330, raiz: 206 });
  return { atras, fleq: fleq + lz.trazo('M200 230Q196 270 198 300M402 226Q406 260 404 290M262 230Q258 262 256 292', PELO.linea, 1.4, 0.55)
    + lz.forma('M214 150Q290 112 370 136Q290 126 220 166Z', { fill: '#ffffff', sinLinea: true, extra: 'opacity=".7"' }) };
}

export function espadachin(lz) {
  const { izq, der } = brazos(lz);
  const { atras, fleq } = cabello(lz);
  const cuerpo = runas(lz) + abrigo(lz) + `<g ${lz.ocl()}>${der}${espada(lz)}</g>` + hombrera(lz) + `<g ${lz.ocl()}>${izq}</g>`;
  const cab = `<g ${lz.ocl()}><g transform="translate(0 16) rotate(3 300 380)">${atras}
    ${cabeza(lz, { iris: ['#145a5e', '#2fb8aa', '#d8fff8', '#06282a'], boca: 'picara', ojoY: 282,
      ojoI: { ceja: 12, cejaFin: 20, cejaColor: '#535c8e', mirada: 4 }, ojoD: { ceja: 18, cejaFin: 22, cejaColor: '#535c8e', mirada: -4 } })}
    ${fleq}
    ${gema(lz, 170, 330, 6, '#2fc6b8', '#e8fffb')}</g></g>`;
  return `<g transform="translate(300 0) scale(1.1 1) translate(-300 0)">${cuerpo}</g>` + cab + lz.destello(110, 250, 12) + lz.destello(500, 620, 10);
}
