// Las teclas del juego (Options > Controls). Cada accion tiene una tecla; se guardan en E.ajustes.teclas como
// "Codigo" o "Alt+Codigo" (KeyboardEvent.code: independiente de la distribucion del teclado y de Option en la Mac).
// Presets: 'letras' (la letra sola: lo de siempre en la web) y 'original' (Alt+letra, como los tooltips del
// cliente: "Achievements [Alt+H]"). Se puede reasignar cualquier accion; los choques se marcan.
import { E, guardarAjustes, avisar } from './state.js';

// [id, nombre, preset letras, preset original]
export const ACCIONES = [
  ['bolsa', 'Backpack', 'KeyB', 'Alt+KeyB'],
  ['habilidades', 'Skills', 'KeyS', 'Alt+KeyS'],
  ['ficha', 'Character / equipment', 'KeyC', 'Alt+KeyE'],
  ['quests', 'Angel Diary (quests)', 'KeyQ', 'Alt+KeyQ'],
  ['mapa', 'World map', 'KeyM', 'Alt+KeyM'],
  ['equipo', 'Team', 'KeyG', 'Alt+KeyG'],
  ['amigos', 'Friends', 'KeyF', 'Alt+KeyF'],
  ['gremio', 'Guild', 'KeyW', 'Alt+KeyW'],
  ['mascotas', 'Pet formation', 'KeyP', 'Alt+KeyP'],
  ['emotes', 'Emotes', 'KeyN', 'Alt+KeyN'],
  ['mall', 'Item Mall', 'KeyI', 'Alt+KeyI'],
  ['oro', 'Gold exchange', 'KeyU', 'Alt+KeyU'],
  ['jefes', 'Monster manual', 'KeyL', 'Alt+KeyL'],
  ['logros', 'Achievements', 'KeyH', 'Alt+KeyH'],
  ['fabricar', 'Crafting', 'KeyO', 'Alt+KeyO'],
  ['descomp', 'Decomposition and fusion', 'KeyX', 'Alt+KeyX'],
  ['estrellas', 'Star system', 'KeyY', 'Alt+KeyY'],
  ['academia', 'Activity (Academy)', 'KeyJ', 'Alt+KeyJ'],
  ['robot', 'Angel Baby', 'KeyR', 'Alt+KeyR'],
  ['comercio', 'Trade', 'KeyT', 'Alt+KeyT'],
  ['ranking', 'Hall of Fame (rankings)', 'KeyK', 'Alt+KeyK'],
  ['sentarse', 'Sit / stand', 'KeyZ', 'Insert'],
  ['objetivo', 'Target nearest monster', 'Tab', 'Tab'],
  ['atacar', 'Attack target', 'Space', 'Space'],
  ...Array.from({ length: 12 }, (_, i) => [`barra${i + 1}`, `Slot ${i + 1}`,
    ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9', 'Digit0', 'Minus', 'Equal'][i], `F${i + 1}`]),
];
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
  return t.replace(/\bAlt\s*\+\s*([A-Za-z0-9])\b/g, (todo, l) => {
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
