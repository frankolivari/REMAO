// Los personajes del sitio, uno por clase inicial, con su armadura completa y su arma. Proporcion de los splash de
// Angels Online (cabeza grande, unas tres cabezas de alto), linea marron, sombreado de aerografo y metal brillante.
// Cada uno se dibuja en un lienzo de 600 x 960 (de y = -60 a 900, por los sombreros) con los pies cerca de y = 875. personaje(clase) devuelve el <svg>.
import { Lienzo } from './pintura.js';
import { guerrero } from './guerrero.js';
import { cazadora } from './cazadora.js';
import { maga } from './maga.js';
import { sacerdotisa } from './sacerdotisa.js';
import { espadachin } from './espadachin.js';
import { luchador } from './luchador.js';

const CLASES = { warrior: guerrero, hunter: cazadora, mage: maga, priest: sacerdotisa, spellsword: espadachin, fighter: luchador };
export const CLASES_DIBUJADAS = Object.keys(CLASES);
export function personaje(clase, op = {}) {
  const lz = new Lienzo(op.prefijo || `p-${clase}`);
  const contenido = CLASES[clase](lz);
  return lz.svg(`<g>${contenido}</g>`, op.viewBox || '0 -60 600 960', op.atributos || '');
}
