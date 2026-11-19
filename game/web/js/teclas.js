// Las teclas del juego (Options > Controls). Cada accion tiene una tecla; se guardan en E.ajustes.teclas como
// "Codigo" o "Alt+Codigo" (KeyboardEvent.code: independiente de la distribucion del teclado y de Option en la Mac).
// Presets: 'letras' (la letra sola: lo de siempre en la web) y 'original' (Alt+letra, como los tooltips del
// cliente: "Achievements [Alt+H]"). Se puede reasignar cualquier accion; los choques se marcan.
import { E, guardarAjustes, avisar } from './state.js';

// [id, nombre, preset letras, preset original, grupo] (grupo: el titulo de Options > Controls y de la Guia)
export const ACCIONES = [
  ['bolsa', 'Backpack', 'KeyB', 'Alt+KeyB', 'Character'],
  ['ficha', 'Character', 'KeyC', 'Alt+KeyE', 'Character'],
  ['habilidades', 'Skills', 'KeyS', 'Alt+KeyS', 'Character'],
  ['quests', 'Quests (Angel Diary)', 'KeyQ', 'Alt+KeyQ', 'Character'],
  ['mascotas', 'Pets', 'KeyP', 'Alt+KeyP', 'Character'],
  ['logros', 'Achievements', 'KeyH', 'Alt+KeyH', 'Character'],
  ['mapa', 'World map', 'KeyM', 'Alt+KeyM', 'World'],
  ['jefes', 'Monster Manual', 'KeyL', 'Alt+KeyL', 'World'],
  ['academia', 'Academy', 'KeyJ', 'Alt+KeyJ', 'World'],
  ['ranking', 'Rankings', 'KeyK', 'Alt+KeyK', 'World'],
  ['robot', 'Angel Baby (auto-hunt)', 'KeyR', 'Alt+KeyR', 'World'],
  ['robotMarcha', 'Angel Baby: start / stop', 'Alt+KeyD', 'Alt+KeyD', 'World'],
  ['robotCentro', 'Angel Baby: set hunting center here', 'Alt+KeyC', 'Alt+KeyC', 'World'],
  ['equipo', 'Team', 'KeyG', 'Alt+KeyG', 'Social'],
  ['amigos', 'Friends', 'KeyF', 'Alt+KeyF', 'Social'],
  ['gremio', 'Guild', 'KeyW', 'Alt+KeyW', 'Social'],
  ['emotes', 'Emotes', 'KeyN', 'Alt+KeyN', 'Social'],
  ['comercio', 'Trade', 'KeyT', 'Alt+KeyT', 'Social'],
  ['fabricar', 'Crafting', 'KeyO', 'Alt+KeyO', 'Items'],
  ['descomp', 'Decompose & Fuse', 'KeyX', 'Alt+KeyX', 'Items'],
  ['estrellas', 'Star System', 'KeyY', 'Alt+KeyY', 'Items'],
  ['mall', 'Item Mall', 'KeyI', 'Alt+KeyI', 'Items'],
  ['oro', 'Gold Exchange', 'KeyU', 'Alt+KeyU', 'Items'],
  ['objetivo', 'Target nearest monster', 'Tab', 'Tab', 'Combat'],
  ['atacar', 'Attack target', 'Space', 'Space', 'Combat'],
  ['sentarse', 'Sit / stand up', 'KeyZ', 'Insert', 'Combat'],
  ...Array.from({ length: 12 }, (_, i) => [`barra${i + 1}`, `Skill bar slot ${i + 1}`,
    ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9', 'Digit0', 'Minus', 'Equal'][i], `F${i + 1}`, 'Skill bar']),
];
export const GRUPOS_TECLAS = ['Character', 'World', 'Social', 'Items', 'Combat', 'Skill bar'];
export const PRESETS = { letras: 'Letters', original: 'Original (Alt + letter)' };

export function preset() { return E.ajustes.tecladoPreset || 'letras'; }
export function tecla(id) {
  const t = (E.ajustes.teclas || {})[id];
  if (t !== undefined) return t;
  const a = ACCIONES.find((x) => x[0] === id);
  return a ? (preset() === 'original' ? a[3] : a[2]) : '';
}
export function ponerTecla(id, combo) {
  E.ajustes.teclas = { ...(E.ajustes.teclas || {}), [id]: combo };
  guardarAjustes(); avisar();
}
export function ponerPreset(p) {
  E.ajustes.tecladoPreset = p; E.ajustes.teclas = {};
  guardarAjustes(); avisar();
}
// el combo de un evento: "Alt+KeyH", "KeyB", "F3", "Tab"...
export function comboDe(ev) {
  const base = ev.code || ev.key;
  if (['AltLeft', 'AltRight', 'ShiftLeft', 'ShiftRight', 'ControlLeft', 'ControlRight', 'MetaLeft', 'MetaRight'].includes(base)) return '';
  return (ev.altKey ? 'Alt+' : '') + (ev.shiftKey ? 'Shift+' : '') + base;
}
// la accion de un evento (o null). Las F1..F12 siempre usan la barra aunque las casillas tengan otra tecla.
export function accionDe(ev) {
  const c = comboDe(ev);
  if (!c) return null;
  for (const [id] of ACCIONES) if (tecla(id) === c) return id;
  const f = /^F(\d{1,2})$/.exec(c);
  if (f && +f[1] >= 1 && +f[1] <= 12) return `barra${f[1]}`;
  return null;
}
// lo que se muestra: "Alt+H", "B", "1", "F3", "Space"
export function nombreTecla(combo) {
  if (!combo) return '—';
  return combo.replace(/Key([A-Z])/, '$1').replace(/Digit(\d)/, '$1').replace('Minus', '-').replace('Equal', '=')
    .replace('Shift+', '⇧').replace('Space', 'Space');
}
// los textos del cliente nombran las teclas del original ("Achievements [Alt+H]", "open the world map (Alt+M)"): se
// cambian por la que el jugador tiene puesta en Options > Controls para esa accion (si la tiene)
const ORIGINAL = new Map(ACCIONES.filter((a) => a[3]).map((a) => [a[3], a[0]]));
export function conTeclas(t) {
  if (typeof t !== 'string' || !/alt\s*\+|insert/i.test(t)) return t;
  t = t.replace(/([([])Insert([)\]])/g, (todo, a, b) => (tecla('sentarse') ? a + nombreTecla(tecla('sentarse')) + b : todo));
  return t.replace(/\bAlt\s*\+\s*([A-Za-z0-9])\b/gi, (todo, l) => {
    const id = ORIGINAL.get(`Alt+${/\d/.test(l) ? 'Digit' : 'Key'}${l.toUpperCase()}`);
    const k = id ? tecla(id) : null;
    return k ? nombreTecla(k) : todo;
  });
}
// las acciones que comparten tecla
export function choques() {
  const por = {};
  for (const [id] of ACCIONES) { const t = tecla(id); if (t) (por[t] ||= []).push(id); }
  return new Set(Object.values(por).filter((l) => l.length > 1).flat());
}
