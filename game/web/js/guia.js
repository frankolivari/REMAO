// La guia del juego (la ventana 'ayuda', el boton "?" y Options -> How to play) y los primeros pasos de los personajes
// nuevos (la tarjeta debajo del seguimiento de misiones hasta nivel GUIA_NIVEL o hasta que se cierre). Los textos son
// de REMAO (el cliente original no trae una guia): cortos, con las teclas que el jugador tiene puestas ahora.
import { h } from 'preact';
import htm from 'htm';
import { MUNDO, E, avisar, abrir } from './state.js';
import { al } from './network.js';
import { Ventana } from './ui.js';
import { ACCIONES, GRUPOS_TECLAS, tecla, nombreTecla } from './teclas.js';

const html = htm.bind(h);
const abierta = (id) => !!(E.ventanas[id] && E.ventanas[id].abierta);
const K = (id) => nombreTecla(tecla(id));          // la tecla actual de una accion ("B", "Alt+B")
const Kb = (id) => html`<kbd>${K(id)}</kbd>`;

// ------------------------------------------------------------------ las paginas
const PAGINAS = [
  ['inicio', 'Getting started'],
  ['teclas', 'Controls'],
  ['combate', 'Combat & skills'],
  ['progreso', 'Progression'],
  ['social', 'Team, guild & chat'],
  ['sistemas', 'Game systems'],
];

function Inicio() {
  return html`<div class="gd-pag">
    <p class="gd-lead">Welcome to ${MUNDO.nombre}! This guide covers the essentials. Open it any time with the <b>?</b> button or from <b>Options</b>.</p>
    <ol class="gd-pasos">
      <li><b>Talk to ${MUNDO.guia}</b> in ${MUNDO.ciudad}. Click an NPC to talk; your first quests come from there.</li>
      <li><b>Move</b> by clicking the ground (hold the button to keep walking) or with the arrow keys. Click the <b>minimap</b> or the <b>World map</b> ${Kb('mapa')} to walk to a spot.</li>
      <li><b>Follow your quests</b> in the ${MUNDO.diario} ${Kb('quests')}. The tracker on the right shows the current step of each quest; click it to open the diary.</li>
      <li><b>Fight</b>: click a monster to attack it. ${Kb('objetivo')} selects the nearest one and ${Kb('atacar')} attacks it.</li>
      <li><b>Equip</b> what you find: open the Backpack ${Kb('bolsa')} and click an item to use or equip it. Right click an item for more options.</li>
      <li><b>Change map</b> by walking onto the glowing floor points at the edge of each area.</li>
    </ol>
    <p class="gd-nota">If you fall in battle you can return to your revival point. NPCs with a <b>Set revival point</b> option change where you come back.</p>
  </div>`;
}

function Teclas() {
  const fila = ([id, nombre]) => html`<tr><td>${nombre}</td><td><kbd>${K(id)}</kbd></td></tr>`;
  const fijas = [
    ['Walk', 'Left click the ground (hold to keep walking) · Arrow keys'],
    ['Talk / attack', 'Left click an NPC or a monster'],
    ['Player menu', 'Right click a player (invite to team, trade, view equipment, add friend, blacklist)'],
    ['Stop', 'Right click the ground'],
    ['Close window', 'Esc (with no window open: Options)'],
    ['Chat', 'Enter'],
    ['Link an item in chat', 'Shift + click it in the Backpack'],
    ['Emotes', 'Alt + 1 … 0'],
  ];
  const barra = ACCIONES.filter((x) => x[4] === 'Skill bar');
  return html`<div class="gd-pag">
    <p class="gd-nota">These are your current keys. Change them in <b>Options → Controls</b> (<a href="#" onClick=${(ev) => { ev.preventDefault(); abrir('opciones', true); E.opcionesPag = 1; avisar(); }}>open</a>).</p>
    <h5>Mouse & basics</h5>
    <table class="gd-teclas">${fijas.map(([a, b]) => html`<tr><td>${a}</td><td>${b}</td></tr>`)}</table>
    ${GRUPOS_TECLAS.filter((g) => g !== 'Skill bar').map((g) => html`<h5>${g === 'Combat' ? 'Combat' : `${g} windows`}</h5>
      <table class="gd-teclas">${ACCIONES.filter((x) => x[4] === g).map(fila)}</table>`)}
    <h5>Skill bar</h5>
    <p class="gd-nota">Slots 1–12: ${barra.map(([id], i) => html`${i ? ' ' : ''}<kbd>${K(id)}</kbd>`)}. <b>F1–F12</b> always work too. Use the arrows beside the bar to switch to its second page.</p>
  </div>`;
}

function Combate() {
  return html`<div class="gd-pag">
    <h5>Attacking</h5>
    <ul>
      <li>Click a monster to walk up to it and attack. Your character keeps attacking until the target falls.</li>
      <li>Attack skills go to your current target, or to the monster under the mouse. Ground skills (Rush, area spells) land where the mouse points.</li>
      <li>Keep an eye on your <b>HP</b> and <b>MP</b>. The <b>auto potion</b> slots next to the skill bar drink a potion by themselves when HP or MP falls below the percentage you set.</li>
    </ul>
    <h5>Skills</h5>
    <ul>
      <li>Open <b>Skills</b> ${Kb('habilidades')} and drag a skill onto the skill bar, or click it and then a slot.</li>
      <li>Defeating monsters earns <b>skill experience</b>. Spend it with the <b>+</b> next to an active skill to raise its level.</li>
      <li>Each character level gives a <b>skill point</b> for passive skills.</li>
      <li>New skills come from <b>skill books</b>, sold by the Skill Vendor or dropped by monsters.</li>
      <li><b>Secret skills</b> come from secret scrolls and only work in a <b>Mysteries</b> slot. Passive Mysteries slots open at level 100.</li>
    </ul>
    <h5>Sitting and recovery</h5>
    <ul><li>Out of combat, HP and MP recover by themselves. Sit down ${Kb('sentarse')} to recover faster.</li></ul>
  </div>`;
}

function Progreso() {
  return html`<div class="gd-pag">
    <ul>
      <li><b>Quests</b> are the fastest way to level up early on. NPCs in every town have work for you; the ${MUNDO.diario} ${Kb('quests')} lists what each quest asks for.</li>
      ${MUNDO.avanzada ? html`<li><b>Advanced class</b>: at level 80, visit the <b>Eye of the Sky</b> to take your class's advanced class. Its skills appear in the <b>2nd Job</b> tab of the Skills window.</li>` : ''}
      <li><b>Instances</b> are private copies of dungeons for you or your team. Higher difficulties give more EXP and better drops. You can enter the same instance up to 4 times every 2 hours.</li>
      <li><b>Equipment</b> can be enhanced (+1, +2…), fitted with gems and refined with green attributes. The Monster Manual ${Kb('jefes')} shows where each boss lives and what it drops.</li>
      <li><b>Achievements</b> ${Kb('logros')} reward titles and items for milestones.</li>
      ${MUNDO.propio ? '' : html`<li><b>Daily Rewarder</b>: visit this NPC in Celestial Athens every day for a free reward.</li>`}
    </ul>
  </div>`;
}

function Social() {
  return html`<div class="gd-pag">
    <h5>Team</h5>
    <ul>
      <li>Right click a player and choose <b>Invite to team</b>, or open <b>Team</b> ${Kb('equipo')} to invite by name or put up a recruiting sign.</li>
      <li>Teammates appear on the left: click a frame to target them with support skills; double click to walk to them.</li>
      <li>The team mode decides how EXP and loot are shared.</li>
    </ul>
    <h5>Guild</h5>
    <ul><li>Open <b>Guild</b> ${Kb('gremio')} to create one or manage yours: ranks, the guild warehouse, guild skills and territories. Guilds can take a city in the <b>city war</b> (Wednesday and Saturday, 20:00).</li></ul>
    <h5>Chat</h5>
    <table class="gd-teclas">
      <tr><td><code>/t message</code></td><td>Team chat</td></tr>
      <tr><td><code>/g message</code></td><td>Guild chat</td></tr>
      <tr><td><code>/w Name message</code></td><td>Whisper to a player</td></tr>
      <tr><td><code>/love message</code></td><td>Chat with your spouse</td></tr>
      <tr><td><code>/world message</code></td><td>World chat (uses a Broadcaster)</td></tr>
      <tr><td><code>/shout message</code></td><td>Server-wide broadcast (uses a Super Broadcaster)</td></tr>
    </table>
    <p class="gd-nota">The chat tabs filter what you see; the channel you type in is shown in the chat box.</p>
    <h5>Trade and stalls</h5>
    <ul>
      <li>Right click a player and choose <b>Trade</b>. Both sides confirm before anything changes hands.</li>
      <li>Open a <b>stall</b> with the <b>Stall</b> button of the Backpack to sell items to other players.</li>
    </ul>
  </div>`;
}

function Sistemas() {
  const filas = [
    ['Pets', 'mascotas', 'Summon pets, set their formation and raise them. Pets fight beside you.'],
    ['Crafting', 'fabricar', 'Learn recipes and craft equipment, potions and materials.'],
    ['Decompose & Fuse', 'descomp', 'Break equipment into materials, or fuse pets and items.'],
    ['Star System', 'estrellas', 'Fit star cores on your astrolabe for extra stats.'],
    ['Angel Baby', 'robot', 'Automatic hunting: it fights, loots and drinks potions for you.'],
    ['Academy', 'academia', 'Daily activities such as the True or False and multiple-choice quizzes.'],
    ['Rankings', 'ranking', 'The Hall of Fame: levels, wealth, guilds and more.'],
    ['Item Mall', 'mall', 'Premium items, paid with Angel Gold or bonus points.'],
    ['Gold Exchange', 'oro', 'Trade silver for Angel Gold with other players.'],
  ];
  return html`<div class="gd-pag">
    <table class="gd-sistemas">${filas.map(([n, id, t]) => html`<tr><td><b>${n}</b><kbd>${K(id)}</kbd></td><td>${t}</td></tr>`)}</table>
    <h5>Battles</h5>
    <ul>
      <li><b>DotA</b>: hero battles, up to 5 vs 5 (or a solo practice match; in Morale mode kills and towers change each team's damage). Talk to the <b>DotA Master</b> in the Battlefront Area (reached from Lady Justice in any capital) to open the lobby.
        In a match, <kbd>Q</kbd> <kbd>W</kbd> <kbd>E</kbd> <kbd>R</kbd> (or <kbd>F1</kbd>–<kbd>F4</kbd>) cast your hero's skills, <kbd>1</kbd>–<kbd>6</kbd> use the items in your hero's slots, and you buy, sell and combine items by standing next to a merchant.</li>
      <li><b>Holy Battlefield</b> (Friday and Sunday, 20:00) and the <b>city war</b> (Wednesday and Saturday, 20:00): sign up with Lady Justice in any capital.</li>
    </ul>
    ${E.paseHay ? html`<p class="gd-nota"><b>Season Pass</b> and <b>Runestones</b> (Angels Love Online 2 content) are enabled on this server: find them in the menu on the right.</p>` : ''}
  </div>`;
}

const CONTENIDO = { inicio: Inicio, teclas: Teclas, combate: Combate, progreso: Progreso, social: Social, sistemas: Sistemas };

export function Guia() {
  if (!abierta('ayuda')) return null;
  const pag = E.guiaPag || 'inicio';
  const C = CONTENIDO[pag] || Inicio;
  return html`<${Ventana} id="ayuda" titulo="Game Guide" ancho=${600}>
    <div class="gd">
      <nav class="gd-menu">${PAGINAS.map(([k, n]) => html`<button class=${pag === k ? 'activa' : ''} onClick=${() => { E.guiaPag = k; avisar(); }}>${n}</button>`)}</nav>
      <div class="gd-cuerpo"><${C} /></div>
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ los primeros pasos
export const GUIA_NIVEL = 15;
const PASOS = [
  ['guia', () => `Talk to ${MUNDO.guia}`],
  ['bolsa', () => html`Open your Backpack ${Kb('bolsa')}`],
  ['quests', () => html`Check your quests ${Kb('quests')}`],
  ['habilidades', () => html`Open your Skills ${Kb('habilidades')}`],
  ['monstruo', 'Defeat a monster'],
  ['nivel', 'Reach level 5'],
];
const clave = () => `remao_pasos_${(E.ficha && E.ficha.nombre) || ''}`;
function leer() { try { return JSON.parse(localStorage.getItem(clave()) || '{}'); } catch { return {}; } }
function guardar(st) { try { localStorage.setItem(clave(), JSON.stringify(st)); } catch { /* sin almacenamiento */ } }
let st = null, deQuien = null;
function estado() {
  const k = clave();
  if (deQuien !== k) { st = leer(); deQuien = k; }
  return st;
}
function marcar(id) {
  if (!E.ficha) return;
  const s = estado();
  if (s[id] || s.cerrado) return;
  s[id] = true;
  guardar(s);
  avisar();
}
al('dialogo', (m) => { if ((m.nombre || '').toLowerCase() === MUNDO.guia.toLowerCase()) marcar('guia'); });
al('ganancia', (m) => { if (m.exp) marcar('monstruo'); });

export function PrimerosPasos() {
  const f = E.ficha;
  if (!f || E.pantalla !== 'juego') return null;
  const s = estado();
  for (const id of ['bolsa', 'quests', 'habilidades']) if (abierta(id) && !s[id]) { s[id] = true; guardar(s); }
  if ((E.barras.nivel || f.nivel || 1) >= 5 && !s.nivel) { s.nivel = true; guardar(s); }
  if (s.cerrado || (f.nivel || 1) > GUIA_NIVEL) return null;
  const hechos = PASOS.filter(([id]) => s[id]).length;
  const listo = hechos === PASOS.length;
  const cerrar = () => { s.cerrado = true; guardar(s); avisar(); };
  return html`<div class="gd-primeros">
    <div class="gd-pr-cab"><b>${listo ? 'You are all set!' : 'First steps'}</b><span class="tenue">${hechos} / ${PASOS.length}</span>
      <button class="cerrar" title="Hide" onClick=${cerrar}>×</button></div>
    ${listo ? html`<p>Open the <b>Game Guide</b> (the <b>?</b> button) whenever you need a hand.</p>
        <button class="chico" onClick=${cerrar}>Got it</button>`
      : html`<ul>${PASOS.map(([id, t]) => html`<li class=${s[id] ? 'hecho' : ''}><i>${s[id] ? '✓' : ''}</i><span>${typeof t === 'function' ? t() : t}</span></li>`)}</ul>
        <a href="#" class="gd-pr-guia" onClick=${(ev) => { ev.preventDefault(); abrir('ayuda', true); }}>Open the Game Guide</a>`}
  </div>`;
}
