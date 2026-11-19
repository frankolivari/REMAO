// El HUD con las ventanas del cliente (wnd.js): la ficha (33000), el radar (269), la barra de
// atajos F1-F12 (33500, quickcmd.lua), el chat (143 / 101, main.lua), los botones de la derecha
// (116, command.lua), los marcos del equipo (35200, group.lua), las misiones seguidas y la barra de
// pociones (58500: usa sola la pocion o el cristal cuando la vida / el MP baja de su %).
// Si /api/ui.json no esta (copia sin el cliente), ui.js sigue con el HUD de HTML.
import { ConEnlaces } from './enlaces.js';
import { h } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir, aviso } from './state.js';
import { mandar } from './network.js';
import { animarRetrato } from './graphics.js';
import { irA } from './scene.js';
import { Wnd, UI } from './wnd.js';
import { infoGrupo, lanzar, tipHab, iconoHab } from './skills.js';
import { abrirEquipo, enEquipo } from './equipo.js';
import { Texto, tip, tipItem, usarItem } from './ui.js';
import { guardarAjustes } from './state.js';
import { iconoItem } from './graphics.js';
import { abrirMall } from './mall.js';
import { abrirAmigos } from './amigos.js';
import { abrirFabricar } from './fabricar.js';
import { alternarEmotes } from './emotes.js';
import { abrirOro } from './oro.js';
import { abrirGremio } from './gremio.js';
import { abrirFormacion, clicExpPropio } from './mascotas.js';
import { abrirJefes } from './jefes.js';
import { abrirEstrellas } from './estrellas.js';
import { abrirAcademia } from './preguntas.js';
import { abrirDescomp } from './descomp.js';
import { abrirLogros } from './logros.js';
import { abrirRobot } from './robot.js';

const html = htm.bind(h);
export const hudListo = () => UI.listo;

// ------------------------------------------------------------------ la cara (portrait)
export function Cara({ capas, w = 50, hh = 50, pies = 104, escala = 1.15 }) {
  const ref = useRef();
  const capasRef = useRef(capas);
  capasRef.current = capas;
  useEffect(() => animarRetrato(ref.current, () => ({ capas: capasRef.current, dir: 7, escala, piesY: pies }), { cada: 120 }), []);
  return html`<canvas ref=${ref} width=${w} height=${hh} class="hud-cara"></canvas>`;
}

// ------------------------------------------------------------------ la ficha (33000)
export function FichaWnd() {
  const b = E.barras, f = E.ficha || {};
  const yo = E.ents.get(E.yo);
  const exp = Math.max(0, b.exp - b.exp_nivel), tot = Math.max(1, b.exp_sig - b.exp_nivel);
  const spMax = (b.lamparas || 0) * (b.sp_lampara || 0) || 100;
  const oculto = { oculto: true };
  return html`<${Wnd} id=${33000} x=${0} y=${0} z=${6} b=${{
    33053: { texto: String(b.nivel || 1) },
    33051: { texto: f.nombre || '' },
    33005: { valor: b.sp || 0, max: spMax },
    33001: { valor: b.hp, max: b.hp_max },
    33002: { valor: b.mp, max: b.mp_max },
    33003: { valor: exp, max: tot, texto: `${((100 * exp) / tot).toFixed(2)} %`, tip: `EXP ${exp.toLocaleString('en')} / ${tot.toLocaleString('en')}` },
    33004: { html: html`<${Cara} capas=${yo && yo.capas} />`, clic: () => (E.cursorExp != null ? clicExpPropio() : abrir('ficha', 'alternar')) },
    48020: oculto, 48021: oculto, 48022: oculto, 48023: oculto, 508: oculto, 65006: oculto,
  }} />`;
}

// ------------------------------------------------------------------ el radar (269)
function Radar() {
  const ref = useRef();
  useEffect(() => {
    const c = ref.current; if (!c) return;
    let vivo = true;
    const paso = () => {
      if (!vivo) return; requestAnimationFrame(paso);
      const g = c.getContext('2d'), mm = E.mapa, y0 = E.ents.get(E.yo);
      g.clearRect(0, 0, c.width, c.height);
      if (!mm || !mm.ancho) return;
      // centrado en el jugador, como el radar del cliente
      const k = Math.max(c.width / mm.ancho, c.height / mm.alto, 0.9);
      const cx = y0 ? y0.x : mm.ancho / 2, cy = y0 ? y0.y : mm.alto / 2;
      const ox = c.width / 2 - cx * k, oy = c.height / 2 - cy * k;
      if (mm.radar && mm.radar.complete && mm.radar.naturalWidth) g.drawImage(mm.radar, ox, oy, mm.ancho * k, mm.alto * k);
      for (const p of mm.portales || []) { g.fillStyle = '#7de0ff'; g.fillRect(ox + p.x * k - 2, oy + p.y * k - 2, 4, 4); }
      for (const e of E.ents.values()) {
        if (e.tipo === 'npc' && !e.oculto) { g.fillStyle = '#ffd84a'; g.fillRect(ox + e.x * k - 1.5, oy + e.y * k - 1.5, 3, 3); }
        else if (e.tipo === 'monstruo' && !e.muerto) { g.fillStyle = '#ff5050'; g.fillRect(ox + e.x * k - 1, oy + e.y * k - 1, 2, 2); }
        else if (e.tipo === 'jugador' && e.id !== E.yo) { g.fillStyle = '#9eff7a'; g.fillRect(ox + e.x * k - 1.5, oy + e.y * k - 1.5, 3, 3); }
      }
      if (y0) { g.fillStyle = '#fff'; g.beginPath(); g.arc(ox + y0.x * k, oy + y0.y * k, 2.5, 0, 7); g.fill(); }
    };
    paso();
    return () => { vivo = false; };
  }, []);
  const clic = (ev) => {
    const mm = E.mapa, c = ev.currentTarget, y0 = E.ents.get(E.yo); if (!mm || !mm.ancho) return;
    const r = c.getBoundingClientRect();
    const k = Math.max(c.width / mm.ancho, c.height / mm.alto, 0.9);
    const cx = y0 ? y0.x : mm.ancho / 2, cy = y0 ? y0.y : mm.alto / 2;
    const tx = (ev.clientX - r.left - c.width / 2) / k + cx, ty = (ev.clientY - r.top - c.height / 2) / k + cy;
    if (tx >= 0 && ty >= 0 && tx < mm.ancho && ty < mm.alto) { E.objetivo = null; irA(tx, ty); }
  };
  return html`<canvas ref=${ref} width="128" height="100" class="hud-radar" title="Click to walk there" onClick=${clic}></canvas>`;
}
export function RadarWnd() {
  const m = E.mapa, yo = E.ents.get(E.yo);
  return html`<${Wnd} id=${269} x=${innerWidth - 165} y=${0} z=${6} b=${{
    270: { texto: m ? m.nombre : '' },
    271: { texto: yo ? `( ${Math.round(yo.x)}, ${Math.round(yo.y)})` : '' },
    56524: { oculto: true },                 // el canal: hay uno solo (Franco: sin channels)
    56522: { oculto: true },
    272: { html: html`<${Radar} />` },
  }} />`;
}

// ------------------------------------------------------------------ la barra de atajos (33500)
// quickcmd.lua CreateQuickCommandButtons: 12 casillas de 30 px desde x = 20 cada 31 (+3 de la 5ta
// a la 8va, +6 de la 9na a la 12va), y = 3. Teclas F1..F12 (y 1..0, -, =, nuestro) sobre la pagina que se ve (FUN_00550ae0 ->
// FUN_0055c690(tecla, pagina)); las filas 2 y 3 (33624..33647) el cliente las crea pero no las muestra nunca.
const sigla = (n) => String(n || '').split(/\s+/).map((w) => w[0]).join('').slice(0, 3);
export function BarraWnd() {
  const d = E.hab;
  const ahora = performance.now();
  const poner = (k, g) => { mandar({ t: 'barra', k, grupo: g }); E.eligiendo = null; avisar(); };
  const barra = (d && d.barra) || [];
  const pag = E.paginaBarra || 0;               // QUICK_COMMAND_PAGE: 0 muestra 33600..33611, 1 muestra 33612..33623
  const casillas = Array.from({ length: 12 }, (_, j) => {
    const i = pag * 12 + j;
    const g = barra[i];
    const x = g != null ? infoGrupo(g) : null;
    const cd = g != null && E.cds[g];
    const resta = cd ? Math.max(0, cd.fin - ahora) : 0;
    const left = 20 + j * 31 + (j >= 8 ? 6 : j >= 4 ? 3 : 0);
    return html`<div class=${'hud-atajo' + (E.eligiendo != null ? ' destino' : '')} style=${`left:${left}px;top:3px`}
      onClick=${() => (E.eligiendo != null ? poner(i, E.eligiendo) : g != null && lanzar(g))}
      onContextMenu=${(ev) => { ev.preventDefault(); if (g != null) poner(i, null); }}
      onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const gg = +ev.dataTransfer.getData('text/x-grupo'); if (gg) poner(i, gg); }}
      onMouseMove=${(ev) => x && tip(ev, tipHab(x))} onMouseLeave=${() => tip(null)}>
      ${x ? html`<span class="abbr">${sigla(x.nombre)}</span><img src=${iconoHab(x.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` : ''}
      ${resta > 0 ? html`<div class="cd" style=${`--p:${(100 * resta) / cd.ms}%`}><span>${resta >= 1000 ? Math.ceil(resta / 1000) : ''}</span></div>` : ''}
    </div>`;
  });
  return html`<${Wnd} id=${33500} x=${Math.max(520, Math.round(innerWidth / 2 - 40))} y=${innerHeight - 36} z=${6} b=${{
    33500: { extra: casillas },
    61645: { clic: () => mandar({ t: 'sentarse' }) },
    // OnChangeQuickCommandSize: cambia de pagina (0 <-> 1) y el icono 52019 / 52020
    33501: { icono: pag ? 52020 : 52019, clic: () => { E.paginaBarra = pag ? 0 : 1; avisar(); }, tip: `Page ${pag + 1} / 2` },
  }} />`;
}
// ------------------------------------------------------------------ el chat (143 grande / 101 chico)
const COMBATE = /^(Obtain|Gain|Lost [\d,]+ (?:skill )?(?:EXP|experience)|You (?:have )?(?:obtained|gained)|Your bag is full)/;
export function ChatWnd() {
  const [t, setT] = useState('');
  const [chico, setChico] = useState(false);
  const [pest, setPest] = useState(0);              // 0 General, 1 Battle
  const [canal, setCanal] = useState('general');
  const ref = useRef(), lista = useRef();
  useEffect(() => { if (lista.current) lista.current.scrollTop = 1e9; });
  useEffect(() => {
    const k = (ev) => {
      if (ev.key === 'Enter' && document.activeElement !== ref.current && E.pantalla === 'juego'
        && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) { ev.preventDefault(); ref.current && ref.current.focus(); }
    };
    addEventListener('keydown', k); return () => removeEventListener('keydown', k);
  }, []);
  const id = chico ? 101 : 143;
  const ids = chico ? { lista: 129, edit: 103, canal: 104, filtro: 105, tam: 107, nombre: 57402, extra: [234, 235, 236] }
    : { lista: 150, edit: 145, canal: 146, filtro: 147, tam: 149, nombre: 57400, extra: [237, 238, 239] };
  const lineas = E.chat.slice(-80).filter((m) => {
    const combate = m.canal === 'sistema' && COMBATE.test(String(m.texto || ''));
    return pest === 1 ? combate || m.tipo === 'malo' : !combate;
  });
  const enviar = () => { if (t.trim()) mandar({ t: 'chat', texto: t, canal }); setT(''); ref.current && ref.current.blur(); };
  const contenido = html`<div class="hud-chat-lista" ref=${lista}>${lineas.map((m) => html`<div class=${'chat-' + (m.tipo || m.canal)}>
      ${m.canal === 'equipo' ? html`<span class="chat-equipo">[Team]${m.de}></span>` : m.canal === 'gremio' ? html`<span class="chat-gremio">[Guild]${m.de}></span>`
        : m.canal === 'pareja' ? html`<span style="color:#ffccdd">[mate]${m.de}></span>`
        : m.de ? html`<span class="chat-de">${m.de}></span>` : ''}<${ConEnlaces} t=${m.texto} Texto=${Texto} /></div>`)}</div>`;
  const b = {
    108: { check: pest === 0, clic: () => setPest(0) },
    109: { check: pest === 1, clic: () => setPest(1) },
    [ids.lista]: { html: contenido },
    [ids.edit]: { valorEdit: t, ref, onInput: (e) => setT(e.target.value), placeholder: canal === 'equipo' ? '[Team]' : canal === 'gremio' ? '[Guild]' : canal === 'pareja' ? '[Lover]' : '',
      onKeyDown: (e) => { if (e.key === 'Enter') enviar(); if (e.key === 'Escape') ref.current.blur(); } },
    // general -> [Team] -> [Guild] (554 "Switched to [GUILD] chat.", canal 4 del cliente) -> general
    // ... -> [Guild] -> Lover (958, habla 5: solo casados) -> general
    [ids.canal]: { clic: () => { const casado = E.amor && E.amor.pareja;
      const n = canal === 'general' ? 'equipo' : canal === 'equipo' ? 'gremio' : canal === 'gremio' && casado ? 'pareja' : 'general'; setCanal(n);
      aviso(n === 'equipo' ? 'Switched to [TEAM] chat.' : n === 'gremio' ? 'Switched to [GUILD] chat.' : n === 'pareja' ? 'Switched to [Lover] chat.' : 'Switched to [GENERAL] chat.', 'sistema'); },
      tip: canal === 'equipo' ? 'Speaking: [Team]' : canal === 'gremio' ? 'Speaking: [Guild]' : canal === 'pareja' ? 'Speaking: [Lover]' : 'Speaking: [General]' },
    [ids.filtro]: { oculto: true },
    [ids.tam]: { clic: () => setChico(!chico) },
    [ids.nombre]: { oculto: true },
  };
  for (const x of ids.extra) b[x] = { oculto: true };
  return html`<${Wnd} id=${id} x=${0} y=${innerHeight - (chico ? 94 : 184)} z=${6} b=${b} />`;
}

// ------------------------------------------------------------------ botones de la derecha (116)
// command.lua: Item Mall (12600), Equipment (124), Team (122), Angel Journal (119), System (126)
// lo que abre cada boton de la columna 116 (tambien el dock de la interfaz moderna)
export function accionesMenu() {
  return {
    12600: abrirMall, 120: () => abrirAmigos(2302), 45000: abrirFabricar, 60189: abrirLogros, 121: alternarEmotes, 59105: abrirOro, 123: abrirGremio, 45002: abrirFormacion, 45003: abrirJefes, 45001: abrirDescomp, 70001: abrirEstrellas, 61396: abrirAcademia, 61397: abrirAcademia, 45004: abrirRobot,
    124: () => abrir('ficha', 'alternar'), 122: abrirEquipo, 125: () => abrir('mapa', 'alternar'), 119: () => abrir('quests', 'alternar'), 126: () => abrir('ayuda', 'alternar'),
    55900: () => abrir('bolsa', 'alternar'), 55901: () => abrir('habilidades', 'alternar'),
    117: () => abrir('bolsa', 'alternar'), 118: () => abrir('habilidades', 'alternar'), 55902: () => abrir('quests', 'alternar'),
  };
}
export function ComandosWnd() {
  // main.lua: WND_COMMAND_X = ancho - ancho(116) - 4. Los botones van en columna (range y 0..310); en las
  // capturas la columna termina ~145 px sobre el borde de abajo (h). Backpack / Skills: los botones grandes
  // 55900 / 55901 (iconos 52022 / 52023) a la izquierda de la columna, que el cliente muestra en PC (h).
  const acc = accionesMenu();
  // command.lua (function#7): al pasar el raton por un boton de la columna se abren los de su grupo hacia la
  // izquierda (COMMAND_ANIMATE_LOOPn de 0 a 10: x - 12 por paso, y +-3): las posiciones finales
  const GRUPOS = {
    12600: { 59105: [-90, 0] },             // "Gold Exchange [Alt+U]" sale del Item Mall (LOOP1 x 9, misma altura)
    124: { 117: [-60, 70], 118: [-60, 130], 45000: [-120, 90], 45001: [-120, 150], 70001: [-100, 210] },
    122: { 120: [-60, 140], 123: [-60, 200], 45002: [-120, 120], 121: [-120, 180] },
    119: { 125: [-60, 210], 45003: [-60, 270], 60189: [-120, 270], 61396: [-120, 210] },   // (h) la bombilla 61396 (25983: "in the Angel Journal")
    126: { 45004: [-60, 310] },             // "Angel Baby [Alt+R]" (OnCommandCommand4, la misma fila que System)
  };
  const g = E.cmdGrupo;
  const b = {};
  for (const id of (UI.v[116] || { hijos: [] }).hijos) {
    const abierto = g && GRUPOS[g] && GRUPOS[g][id];
    if (abierto) b[id] = { x: abierto[0], y: abierto[1], mostrar: true, clic: acc[id] || (() => aviso('That is not available yet.', 'malo')),
      apagado: !acc[id] };
    else if (GRUPOS[id]) b[id] = { clic: acc[id], mostrar: true, mover: () => { if (E.cmdGrupo !== id) { E.cmdGrupo = id; avisar(); } } };
    else if (Object.values(GRUPOS).some((x) => x[id])) b[id] = { oculto: true };
    else b[id] = acc[id] && [126, 55900, 55901].includes(id) ? { clic: acc[id], mostrar: true } : { oculto: true };
  }
  // 70005: el aviso del astrolabio (una casilla nueva por nivel; FUN_006d5ba0), parpadea con 100009 hasta abrir 70010
  // 61397 "Activity [Alt+J]": aparece (parpadeando) mientras esta abierta la inscripcion del Verdadero / Falso
  b[61397] = E.tf && E.tf.inscripcion ? { mostrar: true, clic: abrirAcademia, estilo: 'animation:wnd-parpadea .8s steps(2,start) infinite' } : { oculto: true };
  b[70005] = E.estAviso ? { mostrar: true, clic: abrirEstrellas, estilo: 'animation:wnd-parpadea .8s steps(2,start) infinite' } : { oculto: true };
  b[116] = { salir: () => { clearTimeout(E.cmdCierre); E.cmdCierre = setTimeout(() => { E.cmdGrupo = null; avisar(); }, 900); },
    mover: () => clearTimeout(E.cmdCierre) };
  return html`<${Wnd} id=${116} x=${innerWidth - 66} y=${innerHeight - 455} z=${6} b=${b} />`;
}

// ------------------------------------------------------------------ marcos del equipo (35200)
export function EquipoWnd() {
  if (!enEquipo()) return null;
  const otros = E.equipo.miembros.map((x, i) => ({ ...x, i })).filter((x) => !x.yo).slice(0, 4);
  const b = {};
  [35201, 35202, 35203, 35204].forEach((id, k) => {
    const x = otros[k];
    if (!x) { b[id] = { oculto: true }; return; }
    b[id] = {
      estilo: x.aqui ? '' : 'opacity:.55',
      extra: html`<div class="hud-eq-hot" style="left:8px;top:10px;width:83px;height:60px"
        title=${x.conectado ? (x.aqui ? x.nombre : `${x.nombre} · ${x.mapa_nombre}`) : `${x.nombre} (offline)`}
        onClick=${() => {
          if (E.cursorEquipo === 'ascender' || E.cursorEquipo === 'echar') { mandar({ t: E.cursorEquipo === 'ascender' ? 'equipo_lider' : 'equipo_echar', nombre: x.nombre }); E.cursorEquipo = null; avisar(); return; }
          if (x.aqui && x.id) { E.objetivo = x.id; avisar(); }
        }}
        onDblClick=${() => { if (x.aqui) irA(x.x, x.y); }}
        onContextMenu=${(ev) => { ev.preventDefault(); E.menuEquipo = { x: ev.clientX, y: ev.clientY, nombre: x.nombre, i: x.i }; avisar(); }}></div>`,
    };
  });
  // los hijos de cada marco son los mismos ids (35300...): se distinguen por el padre, asi que cada marco
  // se dibuja aparte con sus valores
  return html`<div class="hud-equipo">${otros.map((x, k) => html`<${Wnd} id=${35201 + k} clave=${'eqm' + k} x=${5} y=${125 + k * 65} z=${6} b=${{
    ...b,
    [35201 + k]: { ...b[35201 + k], x: 0, y: 0 },
    35304: { texto: x.nombre },
    35306: { texto: String(x.nivel) },
    35302: { valor: x.hp, max: x.hp_max, texto: '' },
    35303: { valor: x.mp, max: x.mp_max, texto: '' },
    35305: { html: html`<${Cara} capas=${x.capas} w=${37} hh=${37} pies=${80} />` },
    35301: { oculto: x.nombre !== E.equipo.lider },
    35300: { oculto: true },
    35500: { oculto: true },
    35308: { oculto: true },
  }} />`)}</div>`;
}

// ------------------------------------------------------------------ las misiones seguidas (bajo el radar)
// El cliente lo dibuja en codigo (no hay ventana en wnd*.xml): una franja oscura transparente con
// "[Lv.78]Dragon Rider Elegy" y el paso actual "1. Defeat the dragon warrior: 0/10"; sin misiones,
// el string 697 "There are currently no tasks being tracked". Posicion y colores de las capturas (h).
export function SeguimientoWnd() {
  if (E.ventanas.seguimiento && E.ventanas.seguimiento.oculto) return null;
  const qs = (E.quests || []).slice(0, 4);
  const cerrar = () => { (E.ventanas.seguimiento ||= {}).oculto = true; avisar(); };
  return html`<div class="hud-seguimiento" style=${`left:${innerWidth - 292}px;top:150px`}>
    <span class="hud-seg-x" title="Hide" onClick=${cerrar}>×</span>
    ${!qs.length ? html`<div class="hud-seg-paso">There are currently no tasks being tracked</div>`
      : qs.map((q) => {
        const pasos = q.pasos || [];
        const k = Math.max(0, pasos.findIndex((p) => p.actual));
        const p = pasos[k];
        return html`<div class="hud-seg-q" onClick=${() => abrir('quests', 'alternar')}>
          <div class="hud-seg-nombre">${q.nivel ? `[Lv.${q.nivel}]` : ''}<${Texto} t=${q.nombre} /></div>
          ${p ? html`<div class="hud-seg-paso">${k + 1}. <${Texto} t=${p.texto} /></div>` : ''}</div>`;
      })}
  </div>`;
}

// ------------------------------------------------------------------ la barra de pociones (58500)
// Cuatro casillas (58512..58515 sobre el dibujo 52025) donde se arrastra una pocion o un cristal desde la
// mochila; abajo el % (las flechitas de la derecha de cada casilla lo suben y bajan de a 5) y arriba cuantas
// quedan. Cuando la vida (o el MP, segun lo que cure el objeto) baja de ese %, se usa sola. Las capturas
// muestran HP HP MP MP con 70% 65% 8% 29%: los valores de arranque son esos (h).
export const POCION_DEF = [70, 65, 8, 29];
E.ajustes.pociones = E.ajustes.pociones || [null, null, null, null];
export function pocionSlot(i) {
  const v = E.ajustes.pociones[i];
  return v && typeof v === 'object' ? v : { id: null, pct: POCION_DEF[i] };
}
export function enBolsa(id) {
  const b = (E.bolsa && E.bolsa.bolsa) || [];
  let n = 0, k = -1, it = null;
  b.forEach((x, j) => { if (x && x.id === id) { n += x.cargas ?? x.cant ?? 1; if (k < 0) { k = j; it = x; } } });
  return { n, k, it };
}
let proxPocion = 0;
setInterval(() => {
  if (E.pantalla !== 'juego' || E.muerto || !E.barras || !E.barras.hp_max) return;
  const ahora = performance.now();
  if (ahora < proxPocion) return;
  for (let i = 0; i < 4; i++) {
    const s = pocionSlot(i);
    if (!s.id) continue;
    const { k, it } = enBolsa(s.id);
    if (k < 0 || !it || !it.cura) continue;
    const r = it.cura.hp ? E.barras.hp / E.barras.hp_max : E.barras.mp_max ? E.barras.mp / E.barras.mp_max : 1;
    if (r * 100 < s.pct) { usarItem(k); proxPocion = ahora + 1100; return; }
  }
}, 300);
export function PocionesWnd() {
  const poner = (i, v) => { E.ajustes.pociones[i] = { ...pocionSlot(i), ...v }; guardarAjustes(); avisar(); };
  const b = {};
  [58512, 58513, 58514, 58515].forEach((id, i) => {
    const s = pocionSlot(i);
    const x = s.id ? enBolsa(s.id) : null;
    // las casillas derivan de la ventana misma (derive=58500): sin su dibujo ni sus hijos
    b[id] = { clase: 'WND_CLASS_BASE', icono: 0, hijos: [], html: html`<div class="hud-pocion"
        onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const it = +ev.dataTransfer.getData('text/x-item'); if (it) poner(i, { id: it }); }}
        onClick=${() => { if (x && x.k >= 0) usarItem(x.k); }}
        onContextMenu=${(ev) => { ev.preventDefault(); poner(i, { id: null }); }}
        onMouseMove=${(ev) => tip(ev, x && x.it ? tipItem(x.it) : html`<div class="tenue">Drag a potion or a crystal here: it is used by itself below this %. Right click: empty.</div>`)}
        onMouseLeave=${() => tip(null)}>
      ${x && x.it ? html`<img src=${iconoItem(x.it.icono)} />` : ''}
      ${s.id ? html`<span class="n">${x ? x.n : 0}</span>` : ''}
      <span class="pct">${s.pct}%</span>
      <i class="arriba" title="+5%" onClick=${(ev) => { ev.stopPropagation(); poner(i, { pct: Math.min(95, s.pct + 5) }); }}></i>
      <i class="abajo" title="-5%" onClick=${(ev) => { ev.stopPropagation(); poner(i, { pct: Math.max(5, s.pct - 5) }); }}></i>
    </div>` };
  });
  return html`<${Wnd} id=${58500} x=${Math.round(innerWidth / 2 - 30)} y=${2} z=${6} b=${b} />`;
}
