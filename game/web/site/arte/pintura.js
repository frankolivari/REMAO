// Herramientas para pintar en SVG con el acabado de los splash de Angels Online: linea marron calida (de color en
// el pelo y el metal), base plana, sombras y luces difusas recortadas a cada forma (desenfoque gaussiano dentro de un
// clipPath, que es lo que da el aspecto de aerografo), brillos duros en el metal y los ojos, y un resplandor final.
// Un Lienzo junta los <defs> (degradados, recortes, filtros) de un dibujo; los ids llevan un prefijo para poder
// tener varios dibujos en la misma pagina.
export const LINEA = '#6a3f2c';
export const L = (w = 2.4, c = LINEA) => `stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`;

const DESENFOQUES = { 1: 1.4, 2: 3, 3: 6, 4: 11, 5: 20 };

export class Lienzo {
  constructor(prefijo) {
    this.p = prefijo;
    this.defs = [];
    this.n = 0;
  }
  id(k) { return `${this.p}-${k}${++this.n}`; }
  _stops(stops) {
    return stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}"${a != null ? ` stop-opacity="${a}"` : ''}/>`).join('');
  }
  // degradado lineal: dir = [x1, y1, x2, y2] en fraccion de la caja
  lin(stops, dir = [0, 0, 0, 1]) {
    const id = this.id('g');
    this.defs.push(`<linearGradient id="${id}" x1="${dir[0]}" y1="${dir[1]}" x2="${dir[2]}" y2="${dir[3]}">${this._stops(stops)}</linearGradient>`);
    return `url(#${id})`;
  }
  // degradado radial en fraccion de la caja
  rad(stops, cx = 0.5, cy = 0.5, r = 0.5, fx = cx, fy = cy) {
    const id = this.id('r');
    this.defs.push(`<radialGradient id="${id}" cx="${cx}" cy="${cy}" r="${r}" fx="${fx}" fy="${fy}">${this._stops(stops)}</radialGradient>`);
    return `url(#${id})`;
  }
  // degradado en coordenadas del dibujo (para que varias formas compartan la misma luz)
  linU(stops, x1, y1, x2, y2) {
    const id = this.id('g');
    this.defs.push(`<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}">${this._stops(stops)}</linearGradient>`);
    return `url(#${id})`;
  }
  radU(stops, cx, cy, r) {
    const id = this.id('r');
    this.defs.push(`<radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="${cx}" cy="${cy}" r="${r}">${this._stops(stops)}</radialGradient>`);
    return `url(#${id})`;
  }
  blur(k) { return `filter="url(#${this.p}-b${k})"`; }
  // sombra de contacto de una pieza sobre lo que tiene detras (oclusion)
  ocl() { return `filter="url(#${this.p}-oclusion)"`; }
  recorte(d) {
    const id = this.id('c');
    this.defs.push(`<clipPath id="${id}"><path d="${d}"/></clipPath>`);
    return `clip-path="url(#${id})"`;
  }
  // una forma pintada: base, capas difusas recortadas (sombras y luces) y la linea encima.
  // capas: [{ d, c (color), o (opacidad), b (desenfoque 1..5), modo }]
  forma(d, { fill, capas = [], linea = LINEA, w = 2.1, sinLinea = false, extra = '' } = {}) {
    let s = `<path d="${d}" fill="${fill}"${extra ? ' ' + extra : ''}/>`;
    if (capas.length) {
      s += `<g ${this.recorte(d)}>${capas.map((x) => `<path d="${x.d}" fill="${x.c}" opacity="${x.o ?? 1}"${x.b ? ' ' + this.blur(x.b) : ''}${x.modo ? ` style="mix-blend-mode:${x.modo}"` : ''}/>`).join('')}</g>`;
    }
    if (!sinLinea) s += `<path d="${d}" fill="none" ${L(w, linea)}/>`;
    return s;
  }
  // un trazo suelto (lineas interiores, mechones, costuras)
  trazo(d, c = LINEA, w = 1.8, o = 1) { return `<path d="${d}" fill="none" ${L(w, c)} opacity="${o}"/>`; }
  // un destello de cuatro puntas con halo
  destello(x, y, r, c = '#ffffff') {
    const k = r * 0.16;
    return `<g transform="translate(${x} ${y})"><circle r="${r * 0.9}" fill="${c}" opacity=".35" ${this.blur(3)}/>
      <path d="M0 ${-r}Q${k} ${-k} ${r} 0Q${k} ${k} 0 ${r}Q${-k} ${k} ${-r} 0Q${-k} ${-k} 0 ${-r}z" fill="${c}"/></g>`;
  }
  filtros() {
    return Object.entries(DESENFOQUES).map(([k, v]) =>
      `<filter id="${this.p}-b${k}" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="${v}"/></filter>`).join('')
      + `<filter id="${this.p}-oclusion" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="2" dy="6" stdDeviation="5" flood-color="#3b2440" flood-opacity=".38"/></filter>`
      + `<filter id="${this.p}-resplandor" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8" result="b"/>
          <feColorMatrix in="b" type="matrix" values="1 0 0 0 .08  0 1 0 0 .08  0 0 1 0 .08  0 0 0 .55 0"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
  }
  svg(contenido, viewBox, extra = '') {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" ${extra}><defs>${this.filtros()}${this.defs.join('')}</defs>${contenido}</svg>`;
  }
}

// colores de piel compartidos
export const PIEL = { base: '#fde8da', sombra: '#f1bfa6', sombra2: '#e2a28a', rubor: '#f59a9a', linea: '#8a5240' };
