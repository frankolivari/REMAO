// La interfaz (Preact + htm): entrar, personajes, HUD y ventanas.
import { h } from 'preact';
import { useEffect, useRef, useState, useLayoutEffect } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, abrir, alFrente, guardarAjustes, aviso, usarEstado, CERRABLES } from './state.js';
import { mandar, al } from './network.js';
import { animarRetrato, iconoItem, iconoUI, DOLL, CASILLA } from './graphics.js';
import { ElegirClase, VentanaHabilidades, BarraRapida, Buffs, Casteo } from './skills.js';
import { irA } from './scene.js';
import { HudEtapa, Cartel, ResultadoEtapa, Cifras } from './etapa.js';
import { UI, Piezas, DLG1, DLG1_ARRIBA, Letras, Cerrar, Wnd, PALETA } from './wnd.js';
import { FichaWnd, RadarWnd, BarraWnd, ChatWnd, ComandosWnd, EquipoWnd, SeguimientoWnd, PocionesWnd, hudListo } from './hud.js';
import { MallWnd, abrirMall } from './mall.js';
import { MallM } from './mallm.js';
import { PersonajeM, TiendaM } from './fichaM.js';
import { HerenciaWnd } from './herencia.js';
import { ComercioWnd, invitarComercio, ponerEnComercio } from './comercio.js';
import { BancoWnd, plataBanco, guardarEnBanco } from './banco.js';
import { CanjeWnd } from './canje.js';
import { LogrosAviso, LogrosWnd, abrirTitulos } from './logros.js';
import { AmigosWnd } from './amigos.js';
import { FabricarWnd } from './fabricar.js';
import { EmotesWnd } from './emotes.js';
import { OroWnd } from './oro.js';
import { GremioWnds } from './gremio.js';
import { MascotasWnds, tipMascota, mascotaElegida, empezarExp, pedirSopa } from './mascotas.js';
import { JefesWnd } from './jefes.js';
import { EstrellasWnd } from './estrellas.js';
import { PuestoWnd, PuestoVerWnd, CarritoWnd, abrirPuesto } from './puesto.js';
import { AcademiaWnds } from './preguntas.js';
import { DescompWnd } from './descomp.js';
import { RankingWnd } from './ranking.js';
import { MarcadorCampo, FinCampo, EventosCampo } from './campo.js';
import { AsedioWnd } from './asedio.js';
import { RunasWnd } from './runas.js';
import { PaseWnd } from './pase.js';
import { RepararWnd } from './reparar.js';
import { MascotasAvWnds } from './mascotas2.js';
import { RobotWnd } from './robot.js';
import { RefuerzoWnd, empezarRefuerzo, empezarCursor, clicRefuerzo, cancelarRefuerzo } from './refuerzo.js';
import { MarcosEquipo, MenusEquipo, InvitacionEquipo, VentanaEquipo, PedidosEquipo, abrirEquipo } from './equipo.js';
import { esModerno, aplicarTema, HudModerno, BolsaM, OpcionesM, EmergentesModernos, MapaGrande, seguirNpc } from './moderno.js';
import { ACCIONES, tecla, nombreTecla, conTeclas } from './teclas.js';

export const html = htm.bind(h);

export const NOMBRE_STAT = {
  atk: 'Attack', atk_var: 'Attack var.', precision: 'Accuracy', vel_atk: 'Attack speed', rango: 'Range',
  critico: 'Critical', matk: 'Magic attack', def: 'Defense', mdef: 'Magic defense', agilidad: 'Agility', bloqueo: 'Block',
  vel_mov: 'Move speed', hp: 'HP', mp: 'MP', res_rayo: 'Thunder res.', res_fuego: 'Fire res.', res_hielo: 'Ice res.',
  res_corrosion: 'Corrosion res.', res_cuerpo: 'Body res.', res_mente: 'Mind res.', carga: 'Load', durabilidad: 'Durability',
};
export const NOMBRE_RANURA = {
  mano_der: 'Weapon', mano_izq: 'Off-hand', cabeza: 'Head', cuerpo: 'Body', manos: 'Gloves', pies: 'Shoes',
  espalda: 'Back', accesorio1: 'Accessory', accesorio2: 'Accessory', montura: 'Mount', insignia: 'Rank badge',
  fashion: 'Fashion', moda_cabeza: 'Fashion head', moda_cuerpo: 'Fashion body', moda_pies: 'Fashion shoes',
  moda_der: 'Fashion weapon', moda_izq: 'Fashion off-hand', moda_espalda: 'Fashion back',
};
export const CATEGORIA = {
  匕首: 'Dagger', 劍: 'Sword', 大劍: 'Greatsword', 斧: 'Axe', 大斧: 'Great axe', 錘: 'Mace', 大鎚: 'Hammer', 槍: 'Spear',
  杖: 'Staff', 法器: 'Magic tool', 弓箭: 'Bow', 彈弓: 'Slingshot', 拳套: 'Knuckles', 盾: 'Shield', 衣服: 'Clothes',
  頭飾: 'Headwear', 手套: 'Gloves', 鞋子: 'Shoes', 披風: 'Cape', 飾品: 'Accessory', 座騎: 'Mount', 紙娃娃: 'Fashion',
  一般: 'Item', 卷軸: 'Scroll', 配方: 'Recipe', 寶石: 'Gem', 寵物: 'Pet', 徽章: 'Badge', 禮物: 'Gift', 紅包: 'Lucky bag',
  扭蛋: 'Capsule', 任務: 'Quest item', 箭矢: 'Arrow', 彈藥: 'Ammo', 機甲: 'Robot', 一般大數量: 'Item',
};
const TIPO_MAPA = { 主城: 'City', 關卡: 'Stage', 通道: 'Field', BOSS關卡: 'Boss stage' };

// ------------------------------------------------------------------ texto con color del cliente
// /c$N ... /c* (color N de la paleta del cliente) y /c#rrggbb. La paleta exacta no
// se midio: es aproximada.
export function Texto({ t }) {
  const partes = [];
  const re = /\/c(\$[0-9a-fA-F]|#[0-9a-fA-F]{6}|\*)/g;
  let color = null, i = 0, m;
  const s = conTeclas(String(t || '').replace(/\\n/g, '\n'));
  while ((m = re.exec(s))) {
    if (m.index > i) partes.push([s.slice(i, m.index), color]);
    color = m[1] === '*' ? null : m[1][0] === '$' ? PALETA[m[1][1].toLowerCase()] || null : m[1];
    i = re.lastIndex;
  }
  if (i < s.length) partes.push([s.slice(i), color]);
  return html`<span class="txt">${partes.map(([x, c]) => (c ? html`<span style=${`color:${c}`}>${x}</span>` : x))}</span>`;
}

// usar un objeto: va con el objetivo elegido (los que se usan sobre un monstruo o un jugador); los de suelo
// van a los pies del personaje (el clic es sobre la mochila, no sobre el mapa)
export function usarItem(k, extra = {}) {
  const it = E.bolsa && E.bolsa.bolsa && E.bolsa.bolsa[k];
  if (it && it.exp_propia && extra.mascota == null && extra.para == null) return empezarExp(k);   // USEITEM2PET: mascota o uno mismo
  if (it && it.sopa && extra.mascota == null) return pedirSopa(k);                                 // 59401 antes de usarla
  const m = { t: 'usar', k, ...extra };
  if (m.mascota == null && mascotaElegida()) m.mascota = mascotaElegida();   // la comida / intimidad va a la elegida
  if (E.objetivo && m.tgt == null) m.tgt = E.objetivo;
  mandar(m);
}

// ------------------------------------------------------------------ ventanas
export function Ventana({ id, titulo, children, ancho = 320, x0, y0, cerrar, clase }) {
  const v = E.ventanas[id] || (E.ventanas[id] = { abierta: true });
  if (v.x == null) { v.x = x0 ?? Math.max(10, innerWidth / 2 - ancho / 2); v.y = y0 ?? 90; }
  const arrastrar = (ev) => {
    if (ev.button !== 0) return;
    const dx = ev.clientX - v.x, dy = ev.clientY - v.y;
    alFrente(id);
    const mover = (e) => { v.x = Math.max(0, Math.min(innerWidth - 60, e.clientX - dx)); v.y = Math.max(0, Math.min(innerHeight - 30, e.clientY - dy)); avisar(); };
    const soltar = () => { removeEventListener('mousemove', mover); removeEventListener('mouseup', soltar); guardarAjustes(); };
    addEventListener('mousemove', mover); addEventListener('mouseup', soltar);
  };
  const x = () => (cerrar ? cerrar() : abrir(id, false));
  const cierre = useRef(x);
  cierre.current = x;
  useEffect(() => { CERRABLES.set(id, () => cierre.current()); return () => CERRABLES.delete(id); }, [id]);
  if (UI.listo && !esModerno()) return html`<${VentanaMAO} id=${id} v=${v} titulo=${titulo} ancho=${ancho} arrastrar=${arrastrar} cerrar=${x}>${children}</${VentanaMAO}>`;
  return html`<div class=${'ventana m-' + (clase || id)} style=${`left:${v.x}px;top:${v.y}px;width:${ancho}px;z-index:${v.z || 10}`} onMouseDown=${() => alFrente(id)}>
    <div class="ventana-titulo" onMouseDown=${arrastrar}><span>${titulo}</span>
      <button class="cerrar" onClick=${x}>×</button></div>
    <div class="ventana-cuerpo">${children}</div>
  </div>`;
}
// Con las ventanas del cliente: el marco DLG_1 (30011..30019, con las alas que salen del rango), el titulo
// centrado con el borde negro y la bola roja para cerrar. El contenido sigue siendo el de HTML, sobre el
// fondo 30019; el area de los hijos empieza en (4, 20) como en las ventanas de wnd*.xml.
function VentanaMAO({ id, v, titulo, ancho, arrastrar, cerrar, children }) {
  const ref = useRef();
  const [alto, setAlto] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current; if (!el) return;
    const medir = () => setAlto(el.offsetHeight);
    medir();
    const ro = new ResizeObserver(medir); ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return html`<div class="ventana-mao" ref=${ref} style=${`left:${v.x}px;top:${v.y}px;width:${ancho}px;z-index:${v.z || 10}`} onMouseDown=${() => alFrente(id)}>
    ${alto ? html`<${Piezas} ids=${DLG1} w=${ancho} h=${alto} arriba=${DLG1_ARRIBA} />` : ''}
    <div class="ventana-mao-titulo" onMouseDown=${arrastrar}><${Letras} t=${titulo} alinear="center" w=${ancho} hh=${DLG1_ARRIBA} /></div>
    ${alto ? html`<${Cerrar} x=${ancho - 3} y=${0} clic=${cerrar} />` : ''}
    <div class="ventana-cuerpo ventana-mao-cuerpo">${children}</div>
  </div>`;
}
const abierta = (id) => !!(E.ventanas[id] && E.ventanas[id].abierta);

// ------------------------------------------------------------------ tooltip
export function tip(ev, contenido) {
  E.tip = contenido ? { x: ev.clientX, y: ev.clientY, contenido: conTeclas(contenido) } : null;
  avisar();
}
function Tooltip() {
  const t = E.tip;
  const ref = useRef();
  useLayoutEffect(() => {
    const el = ref.current; if (!el || !t) return;
    const r = el.getBoundingClientRect();
    let x = t.x + 16, y = t.y + 16;
    if (x + r.width > innerWidth - 6) x = Math.max(6, t.x - r.width - 10);
    if (y + r.height > innerHeight - 6) y = Math.max(6, innerHeight - 6 - r.height);
    el.style.left = `${x}px`; el.style.top = `${y}px`;
  });
  if (!t) return null;
  return html`<div class="tooltip" ref=${ref}>${t.contenido}</div>`;
}
// el bloque del set del tooltip (FUN_0060b7d0 / 0060bbb0 / 0060b3a0): 1600 "nombre ( n / total )", las piezas (amarillas
// si estan puestas) y "N Pieces bonus:" (naranja si vale, gris si no) con las stats del objeto bono. Lo da el servidor
// ('conjunto') y se guarda hasta que cambie la mochila.
E.conjuntos = {};
al('conjunto', (m) => { E.conjuntos[m.id] = m; avisar(); });
al('bolsa', () => { E.conjuntos = {}; });
function bloqueSet(sid) {
  const v = E.conjuntos[sid];
  if (!v) {
    if (v === undefined) { E.conjuntos[sid] = null; mandar({ t: 'conjunto', id: sid }); }
    return '';
  }
  return html`<div class="tip-desc"><div style="color:#fff">${v.nombre} ( ${v.puestas} / ${v.total} )</div>
    ${v.piezas.map((p) => html`<div style=${p.puesta ? 'color:#ffdd01' : ''}>${p.nombre}</div>`)}
    ${v.bonos.map((b) => html`<div style=${`color:${b.activo ? '#e09000' : '#808080'};margin-top:2px`}>${b.n}${v.titulo}
      ${Object.entries(b.stats).filter(([k]) => NOMBRE_STAT[k]).map(([k, x]) => html`<div>${NOMBRE_STAT[k]} ${x > 0 ? '+' : ''}${x}</div>`)}
      ${b.desc ? html`<div><${Texto} t=${b.desc} /></div>` : ''}</div>`)}</div>`;
}
// 2269 "Durability %d /" max: el maximo verde si pasa la base, rojo si queda abajo; toda la linea roja con 0
function lineaDur(d) {
  const cm = d.max > d.base ? '#00ff00' : d.max < d.base ? '#ff0000' : null;
  return html`<div style=${d.act <= 0 ? 'color:#ff0000' : ''}>Durability ${d.act} /<span style=${cm && d.act > 0 ? `color:${cm}` : ''}>${d.max}</span>${d.max !== d.base ? html` <span class="tenue">(${d.base}${d.max > d.base ? '+' : ''}${d.max - d.base})</span>` : ''}</div>`;
}
// el tinte del icono puesto (FUN_0060ff30): rojo con 0, amarillo con actual*100/max <= 9
export function tinteDur(it) {
  const d = it && it.dur;
  if (!d || !d.base) return null;
  if (!d.max || d.act <= 0) return 'rgba(255,0,0,0.4)';
  if ((d.act * 100) / d.max <= 9) return 'rgba(225,225,0,0.4)';
  return null;
}
export function tipItem(it, precio) {
  if (!it) return null;
  const st = Object.entries(it.stats || {}).filter(([k]) => NOMBRE_STAT[k] && k !== 'durabilidad');
  const clases = (it.clases || []).map((k) => E.clases[k] || k).join(', ');
  return html`<div>
    <b class="tip-nombre">${it.nombre}</b>${it.cant > 1 ? html` <span class="tenue">x${it.cant}</span>` : ''}
    <div class="tenue">${CATEGORIA[it.categoria] || it.categoria || ''}${it.ranura ? ` · ${NOMBRE_RANURA[it.ranura] || ''}` : ''}</div>
    ${it.nivel_req > 1 ? html`<div class=${(E.barras.nivel || 1) < it.nivel_req ? 'malo' : ''}>Level ${it.nivel_req}</div>` : ''}
    ${clases ? html`<div class="tenue">Class: ${clases}</div>` : ''}
    ${st.map(([k, v]) => html`<div>${NOMBRE_STAT[k]} <b>${v > 0 && k !== 'vel_atk' ? '+' : ''}${v}</b></div>`)}
    ${it.verdes ? it.verdes.map((v) => html`<div style="color:#5dff5d">${v.nombre} +${v.valor}</div>`) : ''}
    ${it.gemas ? html`<div style="color:#9a9cf7">Inlaid gem (${it.gemas.length} / ${it.huecos})${it.gemas.map((g) => html`<div>· ${g}</div>`)}${Object.entries(it.gemas_bono || {}).map(([k, v]) => ` ${NOMBRE_STAT[k] || k} +${v}`).join(' ·')}</div>` : ''}
    ${it.ref ? html`<div style="color:#c894ff">Enhanced +${it.ref}${Object.entries(it.ref_bono || {}).map(([k, v]) => ` · ${NOMBRE_STAT[k] || k} +${v}`).join('')}</div>` : ''}
    ${it.dur ? lineaDur(it.dur) : ''}
    ${it.grabado ? html`<div style="color:#ff9ad5;font-style:italic">“${it.grabado}”${it.grabado_de ? html`<span class="tenue"> — ${it.grabado_de}</span>` : ''}</div>` : ''}
    ${it.gexp != null ? html`<div style="color:#5dff5d">Stored experience value: ${it.gexp}</div><div class="tenue">Use: Absorb the experience value from the gem.</div>` : ''}
    ${it.mascota ? tipMascota(it.mascota) : ''}
    ${it.set ? bloqueSet(it.set) : ''}
    ${it.desc ? html`<div class="tip-desc"><${Texto} t=${it.desc} /></div>` : ''}
    ${it.caja ? html`<div class="tip-desc"><div class="tenue">${it.caja.todo ? 'Contains:' : 'You get one of:'}</div>
      ${it.caja.items.map((x) => html`<div>${x.nombre}${x.cant > 1 ? ` x${x.cant}` : ''}${x.pct != null ? html` <span class="tenue">${x.pct}%</span>` : ''}</div>`)}
      ${it.caja.mas ? html`<div class="tenue">…and ${it.caja.mas} more</div>` : ''}</div>` : ''}
    ${it.receta ? (E.recetasIds && E.recetasIds.has(it.receta) ? html`<div style="color:#f33">Has learned</div>` : html`<div class="tenue">(right click to learn)</div>`) : ''}
    ${it.cargas_max ? html`<div>Uses left: <b>${it.cargas ?? it.cargas_max}</b> / ${it.cargas_max}</div>` : ''}
    ${precio != null ? html`<div class="oro">Price: ${precio}</div>` : it.venta ? html`<div class="tenue">Sells for ${it.venta}</div>` : ''}
  </div>`;
}
function Icono({ it, onClick, onContext, precio, chico }) {
  if (!it) return html`<div class=${'ranura' + (chico ? ' chica' : '')}></div>`;
  return html`<div class=${'ranura' + (chico ? ' chica' : '')} onClick=${onClick}
      onContextMenu=${(ev) => { ev.preventDefault(); onContext && onContext(); }}
      onMouseMove=${(ev) => tip(ev, tipItem(it, precio))} onMouseLeave=${() => tip(null)}>
    <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    ${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}
  </div>`;
}

// ------------------------------------------------------------------ entrar
export function Login() {
  const [u, setU] = useState(localStorage.getItem('mao_usuario') || '');
  const [c, setC] = useState('');
  const entrar = (crear) => {
    if (!E.conectado) return;
    localStorage.setItem('mao_usuario', u);
    E.error = ''; mandar({ t: 'entrar', usuario: u, clave: c, crear }); avisar();
  };
  return html`<div class="pantalla-login">
    <div class="logo">Myth Angels<small>web</small></div>
    <form class="caja" onSubmit=${(ev) => { ev.preventDefault(); entrar(false); }}>
      <label>Account<input value=${u} onInput=${(e) => setU(e.target.value)} autocomplete="username" /></label>
      <label>Password<input type="password" value=${c} onInput=${(e) => setC(e.target.value)} autocomplete="current-password" /></label>
      <div class="fila"><button type="submit" disabled=${!E.conectado}>Enter</button>
        <button type="button" class="secundario" disabled=${!E.conectado} onClick=${() => entrar(true)}>Create account</button></div>
      ${E.error ? html`<div class="malo">${E.error}</div>` : ''}
      ${!E.conectado ? html`<div class="tenue">Connecting to the server…</div>` : ''}
    </form>
    <div class="pie">Private recreation of 天使之戀2 / Angels Online Myth. Graphics and data come from the client installed on this machine.</div>
  </div>`;
}

function Retrato({ capas, ancho = 120, alto = 150, escala = 1 }) {
  const ref = useRef();
  const capasRef = useRef(capas);
  capasRef.current = capas;
  useEffect(() => animarRetrato(ref.current, () => ({ capas: capasRef.current, dir: 7, escala, ajustar: false, piesY: alto - 14 })), []);
  return html`<canvas ref=${ref} width=${ancho} height=${alto} class="retrato"></canvas>`;
}

export function Personajes() {
  const [creando, setCreando] = useState(false);
  const lista = E.personajes || [];
  return html`<div class="pantalla-pj">
    <h2>Choose your character</h2>
    <div class="pjs">
      ${lista.map((p) => html`<div class="pj">
        <${Retrato} capas=${p.capas} />
        <b>${p.nombre}</b><span>Lv ${p.nivel} ${E.clases[p.clase] || ''}</span><span class="tenue">${p.mapa}</span>
        <button onClick=${() => mandar({ t: 'jugar', id: p.id })}>Play</button>
        <button class="secundario chico" onClick=${() => { if (confirm(`Delete ${p.nombre}?`)) mandar({ t: 'borrar_pj', id: p.id }); }}>Delete</button>
      </div>`)}
      ${lista.length < (E.maxPj || 3) ? html`<div class="pj nuevo" onClick=${() => setCreando(true)}><span class="mas">+</span>New character</div>` : ''}
    </div>
    ${creando ? html`<${Crear} cerrar=${() => setCreando(false)} />` : ''}
  </div>`;
}

function Crear({ cerrar }) {
  const [nombre, setNombre] = useState('');
  const [genero, setGenero] = useState('g');
  const [pelo, setPelo] = useState(0);
  const [color, setColor] = useState(0);
  const [piel, setPiel] = useState(0);
  const [clase, setClase] = useState(0);
  const d = DOLL.d;
  if (!d) return html`<div class="caja crear">Loading…</div>`;
  const pelos = d.pelo[genero] || [];
  const capas = [{ id: d.cuerpo[genero], e: '裸體', ...(piel && (d.piel[piel][0] || d.piel[piel][1]) ? { t: d.piel[piel].join(',') } : {}) },
    { id: pelos[pelo % pelos.length], e: '頭部', t: (d.color_pelo[color][0] || d.color_pelo[color][1]) ? d.color_pelo[color].join(',') : '-' }];
  const muestras = d.muestras || { pelo: [], piel: [] };
  return html`<div class="caja crear">
    <h3>New character</h3>
    <div class="crear-fila">
      <${Retrato} capas=${capas} ancho=${170} alto=${230} escala=${1.5} />
      <div class="crear-opciones">
        <label>Name<input value=${nombre} maxLength="16" onInput=${(e) => setNombre(e.target.value)} /></label>
        <div class="fila">Gender
          <button class=${genero === 'b' ? '' : 'secundario'} onClick=${() => { setGenero('b'); setPelo(0); }}>Boy</button>
          <button class=${genero === 'g' ? '' : 'secundario'} onClick=${() => { setGenero('g'); setPelo(0); }}>Girl</button></div>
        <div class="fila">Hair <button class="secundario chico" onClick=${() => setPelo((pelo + pelos.length - 1) % pelos.length)}>‹</button>
          <span>${pelo + 1} / ${pelos.length}</span><button class="secundario chico" onClick=${() => setPelo((pelo + 1) % pelos.length)}>›</button></div>
        <div>Hair color<div class="muestras">${muestras.pelo.map((c, i) => html`<span class=${'muestra' + (i === color ? ' sel' : '')} style=${`background:${c}`} onClick=${() => setColor(i)}></span>`)}</div></div>
        <div>Skin<div class="muestras">${muestras.piel.slice(0, 24).map((c, i) => html`<span class=${'muestra' + (i === piel ? ' sel' : '')} style=${`background:${c}`} onClick=${() => setPiel(i)}></span>`)}</div></div>
      </div>
    </div>
    <div class="crear-clase"><div class="tenue">Class</div><${ElegirClase} clase=${clase} setClase=${setClase} /></div>
    <div class="tenue">You start in Celestial Athens. At higher levels each class can take an advanced class in the Eye of the Sky.</div>
    <div class="fila"><button disabled=${!clase} onClick=${() => { mandar({ t: 'crear_pj', nombre, genero, pelo, color_pelo: color, piel, clase }); cerrar(); }}>Create</button>
      <button class="secundario" onClick=${cerrar}>Cancel</button></div>
  </div>`;
}

// ------------------------------------------------------------------ HUD
function Barra({ v, max, clase, texto }) {
  const p = Math.max(0, Math.min(100, (100 * v) / Math.max(1, max)));
  return html`<div class=${'barra ' + clase}><div style=${`width:${p}%`}></div><span>${texto ?? `${v} / ${max}`}</span></div>`;
}
// Las lamparas de SP (消耗SP燈 de los secretos): se llenan peleando
function Lamparas({ b }) {
  const n = b.lamparas || 0, k = b.sp_lampara || 1, sp = b.sp || 0;
  if (!n) return null;
  return html`<div class="hud-lamparas" title=${`SP ${sp} / ${n * k}`}>
    <span class="tenue">SP</span>
    ${Array.from({ length: n }, (_, i) => {
      const p = Math.max(0, Math.min(1, (sp - i * k) / k));
      return html`<span class=${'lampara' + (p >= 1 ? ' llena' : '')}><i style=${`height:${Math.round(p * 100)}%`}></i></span>`;
    })}
  </div>`;
}
function Ficha() {
  const b = E.barras, f = E.ficha || {};
  const exp = Math.max(0, b.exp - b.exp_nivel), tot = Math.max(1, b.exp_sig - b.exp_nivel);
  return html`<div class="hud-ficha">
    <div class="hud-nivel">Lv<b><${Cifras} txt=${b.nivel} serie="c" /></b></div>
    <div class="hud-datos"><div class="hud-nombre">${f.nombre || ''} <span class="tenue">${f.clase_nombre || ''}</span></div>
      <${Barra} v=${b.hp} max=${b.hp_max} clase="hp" texto=${html`HP <${Cifras} txt=${b.hp} serie="d" alto=${12} /> / <${Cifras} txt=${b.hp_max} serie="d" alto=${12} />`} />
      <${Barra} v=${b.mp} max=${b.mp_max} clase="mp" texto=${html`MP <${Cifras} txt=${b.mp} serie="d" alto=${12} /> / <${Cifras} txt=${b.mp_max} serie="d" alto=${12} />`} />
      <${Barra} v=${exp} max=${tot} clase="exp" texto=${html`EXP <${Cifras} txt=${((100 * exp) / tot).toFixed(2).replace('.', ',')} serie="d" alto=${10} />%`} />
      <${Lamparas} b=${b} />
      ${b.bp_max ? html`<${Barra} v=${b.bp || 0} max=${b.bp_max} clase="bp" texto=${`BP ${b.bp || 0} / ${b.bp_max}`} />` : ''}
    </div>
  </div>`;
}
function Objetivo() {
  const e = E.objetivo && E.ents.get(E.objetivo);
  if (!e || e.tipo === 'jugador' && e.id === E.yo) return null;
  return html`<div class="hud-objetivo">
    <b>${e.nombre}</b>${e.nivel ? html` <span class="tenue">Lv ${e.nivel}</span>` : ''}
    ${e.tipo === 'monstruo' ? html`<${Barra} v=${e.hp ?? 100} max=${100} clase="hp" texto=${`${e.hp ?? 100}%`} />` : ''}
  </div>`;
}
function Minimapa() {
  const m = E.mapa, yo = E.ents.get(E.yo);
  const ref = useRef();
  useEffect(() => {
    const c = ref.current; if (!c) return;
    let vivo = true;
    const paso = () => {
      if (!vivo) return; requestAnimationFrame(paso);
      const g = c.getContext('2d'), mm = E.mapa, y0 = E.ents.get(E.yo);
      g.fillStyle = '#1b1208'; g.fillRect(0, 0, c.width, c.height);
      if (!mm || !mm.ancho) return;
      const k = Math.min(c.width / mm.ancho, c.height / mm.alto);
      const ox = (c.width - mm.ancho * k) / 2, oy = (c.height - mm.alto * k) / 2;
      if (mm.radar && mm.radar.complete && mm.radar.naturalWidth) g.drawImage(mm.radar, ox, oy, mm.ancho * k, mm.alto * k);
      for (const p of mm.portales || []) { g.fillStyle = '#7de0ff'; g.fillRect(ox + p.x * k - 2, oy + p.y * k - 2, 4, 4); }
      for (const e of E.ents.values()) {
        if (e.tipo === 'npc' && !e.oculto) { g.fillStyle = '#ffd84a'; g.fillRect(ox + e.x * k - 1.5, oy + e.y * k - 1.5, 3, 3); }
        else if (e.tipo === 'monstruo' && !e.muerto) { g.fillStyle = '#ff6b6b'; g.fillRect(ox + e.x * k - 1, oy + e.y * k - 1, 2, 2); }
        else if (e.tipo === 'jugador' && e.id !== E.yo) { g.fillStyle = '#9eff7a'; g.fillRect(ox + e.x * k - 1.5, oy + e.y * k - 1.5, 3, 3); }
      }
      if (y0) { g.fillStyle = '#fff'; g.beginPath(); g.arc(ox + y0.x * k, oy + y0.y * k, 3, 0, 7); g.fill(); }
    };
    paso();
    return () => { vivo = false; };
  }, []);
  return html`<div class="hud-minimapa">
    <div class="hud-mapa-nombre">${m ? m.nombre : ''}</div>
    <canvas ref=${ref} width="180" height="120" title="Click to walk there" onClick=${(ev) => {
      // clic en el radar: camina hasta ese punto del mapa
      const mm = E.mapa, c = ev.currentTarget; if (!mm || !mm.ancho) return;
      const r = c.getBoundingClientRect(), sx = c.width / r.width, sy = c.height / r.height;
      const k = Math.min(c.width / mm.ancho, c.height / mm.alto);
      const ox = (c.width - mm.ancho * k) / 2, oy = (c.height - mm.alto * k) / 2;
      const tx = ((ev.clientX - r.left) * sx - ox) / k, ty = ((ev.clientY - r.top) * sy - oy) / k;
      if (tx >= 0 && ty >= 0 && tx < mm.ancho && ty < mm.alto) { E.objetivo = null; irA(tx, ty); }
    }}></canvas>
    <div class="tenue coords">${yo ? `${Math.round(yo.x)}, ${Math.round(yo.y)}` : ''}</div>
  </div>`;
}
function Botones() {
  const b = (id, txt, tecla) => html`<button class=${abierta(id) ? 'activo' : ''} title=${tecla} onClick=${() => abrir(id, 'alternar')}>${txt}</button>`;
  return html`<div class="hud-botones">
    ${b('bolsa', 'Bag', 'B')}${b('ficha', 'Character', 'C')}${b('habilidades', 'Skills', 'K')}${b('quests', 'Quests', 'Q')}
    <button class=${abierta('equipo') ? 'activo' : ''} title="P" onClick=${abrirEquipo}>Team</button>
    <button title="Item Mall" class="boton-mall" onClick=${abrirMall}>Mall</button>
    <button title="Insert" onClick=${() => mandar({ t: 'sentarse' })}>Sit</button>
    <button title="Help" onClick=${() => abrir('ayuda', 'alternar')}>?</button>
  </div>`;
}
function Avisos() {
  const ahora = performance.now();
  const v = E.avisos.filter((a) => ahora - a.t < 5000 && a.tipo !== 'sistema').slice(-4);
  return html`<div class="hud-avisos">${v.map((a) => html`<div class=${'aviso ' + a.tipo}><${Texto} t=${a.texto} /></div>`)}</div>`;
}
function Chat() {
  const [t, setT] = useState('');
  const [canal, setCanal] = useState('general');      // los canales del chat (string 550 / 553): General / Team
  const ref = useRef();
  const lista = useRef();
  useEffect(() => { if (lista.current) lista.current.scrollTop = 1e9; });
  useEffect(() => {
    const k = (ev) => {
      if (ev.key === 'Enter' && document.activeElement !== ref.current && E.pantalla === 'juego'
        && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) { ev.preventDefault(); ref.current.focus(); }
    };
    addEventListener('keydown', k); return () => removeEventListener('keydown', k);
  }, []);
  return html`<div class="hud-chat">
    <div class="chat-lista" ref=${lista}>${E.chat.slice(-60).map((m) => html`<div class=${'chat-' + (m.tipo || m.canal)}>
      ${m.canal === 'equipo' ? html`<b>[Team]${m.de}> </b>` : m.de ? html`<b>${m.de}: </b>` : ''}<${Texto} t=${m.texto} /></div>`)}</div>
    <form onSubmit=${(ev) => { ev.preventDefault(); if (t.trim()) mandar({ t: 'chat', texto: t, canal }); setT(''); ref.current.blur(); }}>
      <button type="button" class=${'chat-canal ' + canal} title="Chat channel"
        onClick=${() => { const n = canal === 'general' ? 'equipo' : 'general'; setCanal(n); aviso(n === 'equipo' ? 'Switched to [TEAM] chat.' : 'Switched to [GENERAL] chat.', 'sistema'); }}>
        ${canal === 'equipo' ? 'Team' : 'General'}</button>
      <input ref=${ref} value=${t} maxLength="200" placeholder="Press Enter to chat" onInput=${(e) => setT(e.target.value)}
        onKeyDown=${(e) => { if (e.key === 'Escape') ref.current.blur(); }} /></form>
  </div>`;
}

// ------------------------------------------------------------------ ventanas del juego
// ------------------------------------------------------------------ item mall
// Con las ventanas del cliente: MallWnd (mall.js, la 12400 tal cual). Sin ellas (copia sin el cliente): una lista
// simple con las mismas paginas, Buy y el Mall Inventory.
function Mall() {
  if (esModerno()) return html`<${MallM} />`;
  if (UI.listo) return html`<${MallWnd} />`;
  const m = E.mall;
  if (!m) return html`<${Ventana} id="mall" titulo="Item Mall" ancho=${560}><div class="tenue">Loading…</div></${Ventana}>`;
  const NOM = { 0: 'Recommended', 1: 'Special', 2: 'Luckybags', 3: 'Pet, Mount', 4: 'Fashion', 5: 'Bonus', 10: 'Exhibit' };
  const pags = Object.keys(m.paginas || {});
  const pi = pags.includes(String(E.mallPag)) ? String(E.mallPag) : pags[0];
  const subs = m.paginas[pi] || [];
  const si = Math.min(E.mallSub || 0, Math.max(0, subs.length - 1));
  const lista = ((subs[si] || {}).ids || []).map((i) => m.entradas[i]).filter(Boolean);
  const sel = E.mallSel != null ? m.entradas[E.mallSel] : null;
  const poner = (k, v) => { E[k] = v; avisar(); };
  return html`<${Ventana} id="mall" titulo="Item Mall" ancho=${620} cerrar=${() => abrir('mall', false)}>
    <div class="mall-pags">${pags.map((p) => html`<button class=${p === pi ? 'activo' : 'secundario'}
      onClick=${() => { E.mallPag = p; E.mallSub = 0; E.mallSel = null; avisar(); }}>${NOM[p] || p}</button>`)}</div>
    <div class="mall-subs">${subs.map((p, k) => p.nombre ? html`<button class=${'chico ' + (k === si ? 'activo' : 'secundario')}
      onClick=${() => { E.mallSub = k; E.mallSel = null; avisar(); }}>${p.nombre}</button>` : '')}</div>
    <div class="mall-lista">${lista.map((x) => html`<div class=${'mall-item' + (sel && sel.id === x.id ? ' sel' : '')}
        onClick=${() => poner('mallSel', x.id)}>
      <${Icono} it=${x.info} chico />
      <div class="mall-nombre"><b>${x.info.nombre}</b>
        <div class="mall-precio">${(x.especial || x.precio).toLocaleString('en-US')} <span class="tenue">${x.cod === 60 ? 'Bonus' : 'AG'}</span></div></div>
    </div>`)}${!lista.length ? html`<div class="tenue">Nothing here.</div>` : ''}</div>
    <div class="mall-pie">
      <span class="tenue">AG</span> ${(E.ag || 0).toLocaleString('en-US')} <span class="tenue">Bonus</span> ${(E.bonus || 0).toLocaleString('en-US')}
      <span class="espacio"></span>
      <button disabled=${!sel || sel.cod === 100} onClick=${() => mandar({ t: 'mall_comprar', id: sel.id })}>Buy</button>
    </div>
    <div class="grilla">${(E.mallBolsa || []).map((it, k) => html`<${Icono} it=${it} chico onClick=${() => mandar({ t: 'mall_sacar', k })} />`)}</div>
  </${Ventana}>`;
}

// Un objeto dentro de una casilla de una ventana del cliente (el dibujo de la casilla lo pone el fondo)
export function IconoWnd({ it, onClick, onContext, precio, w = 36, slot, cont }) {
  if (!it) return '';
  // de PD / PD 2 se arrastra como 'text/x-pd' ("pd:k"): el deposito y el comercio solo toman los de la mochila
  return html`<div class="icono-wnd" style=${`width:${w}px;height:${w}px`} onClick=${onClick} draggable="true"
      onDragStart=${(ev) => { ev.dataTransfer.setData('text/x-item', String(it.id));
        if (slot != null) ev.dataTransfer.setData(cont ? 'text/x-pd' : 'text/x-slot', cont ? `${cont}:${slot}` : String(slot)); tip(null); }}
      onContextMenu=${(ev) => { ev.preventDefault(); onContext && onContext(); }}
      onMouseMove=${(ev) => tip(ev, tipItem(it, precio))} onMouseLeave=${() => tip(null)}>
    <img src=${iconoItem(it.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    ${it.cant > 1 ? html`<span class="cant">${it.cant}</span>` : ''}
  </div>`;
}
// La mochila: la ventana 50000 de wnd*.xml. Pestanas 50001 Bag (pagina 50003, casillas 50101..), 50002 PD "Dress up"
// (50004: 150 casillas que se ven de a 45 en 50501.., la barra 50028 baja de a fila) y 50005 PD 2 "Dress up 2"
// (50006: 100 casillas en 71001.., 4 tramos de 25 que abren las llaves PD Expansion; las cerradas con 50070+tramo).
// La plata 50020 y los botones de abajo son de las tres. Se pasa de una a otra arrastrando a una casilla de la otra
// pestana (no se suelta sobre la pestana); PD / PD 2 solo toman 紙娃娃.
const PESTANAS = [[50001, 50003, 'bolsa'], [50002, 50004, 'pd'], [50005, 50006, 'pd2']];
function BolsaWnd() {
  const b = E.bolsa;
  const usar = (k) => {
    if (clicRefuerzo({ cont: 'bolsa', k })) return;                       // el cursor de refuerzo (modo 14)
    const it = (b.bolsa || [])[k];
    if (it && (it.refuerzo || it.cursor) && !E.comercio && !E.tienda) return it.refuerzo ? empezarRefuerzo(k) : empezarCursor(k, it.cursor);
    return E.comercio ? ponerEnComercio(k) : E.tienda ? mandar({ t: 'vender', k }) : usarItem(k);
  };
  const pest = E.bolsaPest || 0;
  const cont = PESTANAS[pest][2];
  const lista = (cont === 'bolsa' ? b.bolsa : b[cont]) || [];
  const bb = {
    50000: {},
    50020: { texto: (E.barras.oro ?? b.oro ?? 0).toLocaleString('en-US'), tip: 'Silver' },
    50021: E.banco ? { clic: () => plataBanco('guardar') } : { apagado: true }, 50037: { oculto: true }, 50038: { oculto: true },
    // la barra del peso (PROGRESS 50022): lo que se lleva contra el tope (items.carga / carga_max)
    50022: b.peso ? { mostrar: true, valor: b.peso[0], max: Math.max(1, b.peso[1]), tip: `Weight: ${b.peso[0].toLocaleString('en-US')} / ${b.peso[1].toLocaleString('en-US')}` } : { oculto: true },
    50023: { tip: 'Right click an item to destroy it' }, 50024: { apagado: true }, 50025: { clic: invitarComercio }, 50026: { clic: abrirPuesto, tip: 'Set up a stall' },
    50027: { oculto: true }, 50028: { oculto: true }, 50039: { oculto: true }, 50030: { oculto: true },
  };
  PESTANAS.forEach(([t, panel], i) => {
    bb[t] = { check: pest === i, clic: () => { E.bolsaPest = i; E.bolsaDesde = 0; avisar(); }, ...(i === 2 ? { texto: 'PD 2' } : {}) };
    bb[panel] = i === pest ? { mostrar: true } : { oculto: true };
  });
  const filas = Math.ceil(lista.length / 5);
  const desde = cont === 'bolsa' ? 0 : Math.max(0, Math.min(filas - 9, E.bolsaDesde || 0));
  const rueda = (ev) => { if (cont === 'bolsa') return; ev.preventDefault(); E.bolsaDesde = Math.max(0, Math.min(filas - 9, desde + (ev.deltaY > 0 ? 1 : -1))); avisar(); };
  const base = { bolsa: 50101, pd: 50501, pd2: 71001 }[cont];
  for (let i = 0; i < 45; i++) {
    const k = desde * 5 + i, it = lista[k];
    // soltar: de otra casilla o de otra pestana (mover), del deposito (sacar) o del Mall Inventory (sacar a esta casilla)
    const soltar = (ev) => {
      ev.preventDefault();
      const s = ev.dataTransfer.getData('text/x-slot'), bk = ev.dataTransfer.getData('text/x-banco'), ml = ev.dataTransfer.getData('text/x-mall'),
        pd = ev.dataTransfer.getData('text/x-pd');
      if (cont === 'bolsa' && bk !== '') mandar({ t: 'banco', accion: 'sacar', b: +bk, a: k });
      else if (cont === 'bolsa' && ml !== '') mandar({ t: 'mall_sacar', k: +ml, a: k });
      else if (s !== '') { if (cont !== 'bolsa' || +s !== k) mandar({ t: 'mover_item', de: +s, a: k, cde: 'bolsa', ca: cont }); }
      else if (pd !== '') { const [c0, k0] = pd.split(':'); if (c0 !== cont || +k0 !== k) mandar({ t: 'mover_item', de: +k0, a: k, cde: c0, ca: cont }); }
    };
    const cerrada = cont === 'pd2' && k % 25 >= (b.pd2_abiertas || [0, 0, 0, 0])[Math.floor(k / 25)];
    if (k >= lista.length) { bb[base + i] = { oculto: true }; continue; }
    bb[base + i] = cerrada ? { html: html`<img src=${iconoUI(50070 + Math.floor(k / 25))} draggable="false" style="position:absolute;left:0;top:0"
        title="Use a PD Expansion key to open this slot" onWheel=${rueda} />` }
      : { html: html`<div style="width:36px;height:36px" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar} onWheel=${rueda}>
      <${IconoWnd} it=${it} slot=${k} cont=${cont === 'bolsa' ? null : cont}
        onClick=${() => it && (cont === 'bolsa' ? usar(k) : mandar({ t: 'usar', k, cont }))}
        onContext=${() => { if (E.objCursor) return cancelarRefuerzo(); if (!it) return; if (cont === 'bolsa' && E.banco) guardarEnBanco(k); else if (confirm(`Destroy ${it.nombre}?`)) mandar({ t: 'tirar', k, cont }); }} /></div>` };
  }
  for (const [, , c0] of PESTANAS) if (c0 !== cont) for (let i = 0; i < 45; i++) bb[{ bolsa: 50101, pd: 50501, pd2: 71001 }[c0] + i] ||= { oculto: true };
  if (cont !== 'bolsa') for (let i = 45; i < 100; i++) bb[base + i] = { oculto: true };
  return html`<${Wnd} id=${50000} clave="bolsa" x=${innerWidth - 330} y=${170} arrastrable=${true} cerrar=${() => abrir('bolsa', false)} b=${bb} />`;
}
function Bolsa() {
  if (esModerno()) return html`<${BolsaM} />`;
  if (UI.listo) return html`<${BolsaWnd} />`;
  const b = E.bolsa;
  const usar = (k) => (E.tienda ? mandar({ t: 'vender', k }) : usarItem(k));
  return html`<${Ventana} id="bolsa" titulo="Backpack" ancho=${262} x0=${innerWidth - 290} y0=${200}>
    <div class="grilla">${(b.bolsa || []).map((it, k) => html`<${Icono} it=${it} onClick=${() => usar(k)}
      onContext=${() => { if (it && confirm(`Destroy ${it.nombre}?`)) mandar({ t: 'tirar', k }); }} />`)}</div>
    <div class="fila entre"><span class="oro"><${Cifras} txt=${(E.barras.oro ?? b.oro).toLocaleString('en-US')} serie="g" /> gold</span>
      <span class="tenue">${E.tienda ? 'Click: sell' : 'Click: use / equip'}</span></div>
  </${Ventana}>`;
}
// La ventana de personaje 33800 "Character Summary" (charinfo.lua). Que casilla es que pieza lo dice el exe (FUN que pasa
// del control al slot virtual: 34901+i -> slot i+1, 34913 -> 302, 34914 -> 513, 34924 -> 514, 34926 / 34927 -> 683 / 684;
// la moda 34916..34923 -> 294..301) y el dibujo de fondo (w016_01: casco, armadura, manos, guantes, botas, capa, anillos,
// lampara, estrella). Slots: 1 cabeza, 2 cuerpo, 3 / 4 mano derecha / izquierda (11 / 12 el segundo juego de armas, con
// 34004 / 34005 "Switch weapon group": no esta), 5 guantes, 6 botas, 7 espalda, 8 / 9 accesorios, 10 montura, 302 la
// insignia (階級裝備, h por la estrella del dibujo); 513 / 514 / 683 / 684 no tienen piezas en item.xml (quedan vacias).
const CASILLA_RANURA = { 34901: 'cabeza', 34902: 'cuerpo', 34903: 'mano_der', 34904: 'mano_izq', 34905: 'manos', 34906: 'pies',
  34907: 'espalda', 34908: 'accesorio1', 34909: 'accesorio2', 34910: 'montura', 34913: 'insignia',
  34916: 'moda_cabeza', 34917: 'moda_cuerpo', 34918: 'moda_der', 34919: 'moda_izq', 34921: 'moda_pies', 34922: 'moda_espalda' };
function PersonajeWnd() {
  const f = E.ficha; const eq = (E.bolsa && E.bolsa.equipo) || {};
  if (!f) return null;
  const s = f.stats || {};
  const moda = !!E.fichaModa;
  const yo = E.ents.get(E.yo);
  const g = E.gremio;
  const b = {
    34000: { check: !moda, clic: () => { E.fichaModa = false; avisar(); } },
    34001: { check: moda, clic: () => { E.fichaModa = true; avisar(); } },
    34002: moda ? { oculto: true } : { mostrar: true }, 34003: moda ? { mostrar: true } : { oculto: true },
    34004: { apagado: true }, 34005: { apagado: true }, 34911: { oculto: true }, 34912: { oculto: true }, 34914: { oculto: true },
    33851: { texto: f.nombre }, 33853: { texto: String(f.nivel) }, 33855: { texto: f.clase_nombre || '' },
    33857: { texto: '0' }, 33865: { valor: 0, max: 100 },
    33859: { texto: g ? g.nombre || '' : '' }, 33860: { texto: g && g.rangos && g.yo ? g.rangos[g.yo.rango] || '' : '' },
    33862: { valorEdit: (yo && yo.titulo ? String(yo.titulo).replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '') : ''), onInput: () => {} },
    33864: { valorEdit: '', onInput: () => {} },
    33866: { mostrar: true, clic: abrirTitulos },
    33802: { texto: `${s.atk}` }, 33803: { oculto: true }, 33804: { oculto: true }, 33806: { texto: `${s.critico}` },
    33808: { texto: `${s.def}` }, 33810: { texto: `${s.matk}` }, 33812: { texto: `${s.mdef}` }, 33814: { texto: `${s.precision}` },
    33816: { texto: `${f.agilidad ?? 0}` }, 33818: { texto: `${f.res_cuerpo ?? 0}` }, 33820: { texto: `${f.res_mente ?? 0}` },
    33822: { texto: `${s.res_rayo ?? 0}` }, 33824: { texto: `${s.res_fuego ?? 0}` }, 33826: { texto: `${s.res_hielo ?? 0}` },
    33828: { texto: `${s.res_corrosion ?? 0}` }, 33830: { texto: `${s.bloqueo}` },
    33832: { texto: `${f.guardia ?? 0}` }, 33834: { texto: `${f.ofensa ?? 0}` },
  };
  for (const id of [34924, 34926, 34927, 34920, 34923]) b[id] = { html: '' };
  for (const [id, r] of Object.entries(CASILLA_RANURA)) {
    const it = eq[r];
    const soltar = (ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') mandar({ t: 'equipar', k: +k }); };
    b[id] = { html: html`<div style="width:36px;height:36px;position:relative" onDragOver=${(ev) => ev.preventDefault()} onDrop=${soltar}
        title=${it ? null : NOMBRE_RANURA[r]}>
      <${IconoWnd} it=${it} onClick=${() => it && !clicRefuerzo({ cont: 'equipo', r }) && mandar({ t: 'desequipar', r })}
        onContext=${() => it && mandar({ t: 'desequipar', r })} />
      ${tinteDur(it) ? html`<div style=${`position:absolute;left:0;top:0;width:36px;height:36px;pointer-events:none;background:${tinteDur(it)}`}></div>` : ''}</div>` };
  }
  return html`<${Wnd} id=${33800} clave="ficha" x=${20} y=${130} arrastrable=${true} cerrar=${() => abrir('ficha', false)} b=${b} />`;
}
function Personaje() {
  if (esModerno()) return html`<${PersonajeM} />`;
  if (UI.listo) return html`<${PersonajeWnd} />`;
  const f = E.ficha; const eq = (E.bolsa && E.bolsa.equipo) || {};
  if (!f) return null;
  const s = f.stats || {};
  const fila = (k) => html`<div class="stat"><span>${NOMBRE_STAT[k] || k}</span><b>${s[k]}</b></div>`;
  return html`<${Ventana} id="ficha" titulo="Character" ancho=${330} x0=${20} y0=${130}>
    <div class="ficha-cab"><b>${f.nombre}</b> Lv ${f.nivel} ${f.clase_nombre}</div>
    <div class="equipo">${Object.keys(NOMBRE_RANURA).filter((r) => r !== 'insignia' && r !== 'fashion').map((r) => html`<div class="equipo-ranura">
      <${Icono} it=${eq[r]} chico onClick=${() => eq[r] && !clicRefuerzo({ cont: 'equipo', r }) && mandar({ t: 'desequipar', r })} /><span>${NOMBRE_RANURA[r]}</span></div>`)}</div>
    <div class="stats">${['atk', 'matk', 'def', 'mdef', 'precision', 'bloqueo', 'critico', 'rango'].map(fila)}
      <div class="stat"><span>Attack every</span><b>${(f.intervalo_ms / 1000).toFixed(2)} s</b></div></div>
    <div class="fila entre"><span class="tenue">Click a piece to take it off.</span>
      <button class="chico" title="Achievement title menu (33866)" onClick=${abrirTitulos}>Title</button></div>
  </${Ventana}>`;
}
// El diario (Angel Diary): la ventana 54000 de wnd*.xml. Received (54001 -> 441) con el arbol 445 (las
// misiones en curso), Task / Map / Hint (451..453), la descripcion 454 y los premios 54004..54007 con la
// plata / experiencia (54008). Available (54002 -> 54100, quest.lua OnQuestCheck) usa los mismos hijos con
// las misiones que se pueden tomar (script.disponibles) agrupadas por 任務區域 (h) y los filtros 54009
// (Show/close low-level tasks) y 54012 (Show/close repeatable tasks): QUEST_SHOWLOWQUESTS / QUEST_SHOWREPEATQUESTS
// arrancan en false.
function ArbolDisp({ lista, sel }) {
  const cerradas = (E.questZonasCerradas ||= {});
  const zonas = new Map();
  for (const q of lista) {
    const z = q.zona || 'Other';
    if (!zonas.has(z)) zonas.set(z, []);
    zonas.get(z).push(q);
  }
  const filas = [];
  for (const [z, qs] of zonas) {
    const abierta = !cerradas[z];
    filas.push(html`<div class="quest-wnd-fila quest-wnd-zona" onClick=${() => { cerradas[z] = abierta; avisar(); }}>
      <img src=${iconoUI(abierta ? 50126 : 50125)} draggable="false" />${z} (${qs.length})</div>`);
    if (abierta) {
      for (const q of qs) {
        filas.push(html`<div class=${'quest-wnd-fila quest-wnd-hoja' + (q === sel ? ' sel' : '')}
          onClick=${() => { E.questSelDisp = q.id; avisar(); }}>[Lv.${q.nivel}] <${Texto} t=${q.nombre} /></div>`);
      }
    }
  }
  return html`<div class="quest-wnd-arbol">${filas}
    ${!lista.length ? html`<div class="tenue" style="padding:4px">No quests available.</div>` : ''}</div>`;
}
function QuestsWnd() {
  const pag = E.questPag || 0;
  const disp = (E.questsDisp || []).filter((q) => (E.questBajos || !q.bajo) && (E.questRepet || !q.repetible));
  const qs = E.quests || [];
  const sel = pag === 0 ? (qs.find((q) => q.id === E.questSel) || qs[0]) : disp.find((q) => q.id === E.questSelDisp);
  const pasos = (pag === 0 && sel && sel.pasos) || [];
  const k = Math.max(0, pasos.findIndex((p) => p.actual));
  const arbol = pag === 0
    ? html`<div class="quest-wnd-arbol">${qs.map((q) => html`<div class=${'quest-wnd-fila' + (q === sel ? ' sel' : '')}
        onClick=${() => { E.questSel = q.id; avisar(); }}>${q.nivel ? `[Lv.${q.nivel}]` : ''}<${Texto} t=${q.nombre} /></div>`)}
      ${!qs.length ? html`<div class="tenue" style="padding:4px">No quests in progress.</div>` : ''}</div>`
    : html`<${ArbolDisp} lista=${disp} sel=${sel} />`;
  const linea = (t) => (t ? html`<div class="quest-wnd-paso" title=${t}><${Texto} t=${t} /></div>` : ' ');
  const tab = (n) => () => { E.questPag = n; avisar(); };
  const b = {
    54001: { check: pag === 0, clic: tab(0) }, 54002: { check: pag === 1, clic: tab(1) },
    441: { oculto: pag !== 0 }, 54100: { oculto: pag !== 1, mostrar: true }, 60234: { oculto: true },
    445: { html: arbol }, 669: { oculto: true }, 444: { apagado: true },
    // 450 "Go" (OnFindQuestNpc -> game.findnpc): camina hasta el NPC del paso (o de donde empieza la mision)
    450: (pag === 0 ? pasos[k] && pasos[k].npc : sel && sel.npc) ? { mostrar: true, clic: () => (pag === 0 ? seguirNpc(pasos[k].npc, pasos[k].lugar) : seguirNpc(sel.npc, sel.lugar)) } : { oculto: true },
    // Received: el paso en curso. Available (h): el nombre, donde empieza (起始地點) y con quien (起始承接)
    451: { html: pag === 0 ? linea(sel && pasos[k] && pasos[k].texto) : linea(sel && sel.nombre) },
    452: pag === 0 ? { texto: '' } : { html: linea(sel && sel.lugar) },
    453: pag === 0 ? { texto: '' } : { html: linea(sel && sel.npc) },
    454: { html: sel ? html`<div class="quest-wnd-intro"><${Texto} t=${sel.intro || ''} /></div>` : '' },
    54003: { oculto: !sel }, 54011: { texto: '' },
    54008: { texto: sel ? [sel.oro ? `${sel.oro.toLocaleString('en-US')} Silver` : '', sel.exp ? `${sel.exp.toLocaleString('en-US')} EXP` : ''].filter(Boolean).join(' · ') : '' },
    670: { check: !(E.ventanas.seguimiento && E.ventanas.seguimiento.oculto),
      clic: () => { const v = (E.ventanas.seguimiento ||= {}); v.oculto = !v.oculto; avisar(); } },
    54009: { check: !!E.questBajos, clic: () => { E.questBajos = !E.questBajos; avisar(); } },
    54012: { check: !!E.questRepet, clic: () => { E.questRepet = !E.questRepet; avisar(); } },
  };
  [54004, 54005, 54006, 54007].forEach((id, i) => {
    const it = sel && (sel.premios || [])[i];
    b[id] = it ? { html: html`<${IconoWnd} it=${it} w=${38} />` } : { oculto: true };
  });
  return html`<${Wnd} id=${54000} clave="quests" x=${20} y=${130} arrastrable=${true} cerrar=${() => abrir('quests', false)} b=${b} />`;
}
// El diario en la interfaz moderna: las mismas dos pestanas (Received / Available), con los pasos de la mision elegida
// (hecho / en curso / lo que falta, cada uno con su NPC y "Go"), los premios con iconos y los filtros de Available.
function QuestsM() {
  const pag = E.questPag || 0;
  const disp = (E.questsDisp || []).filter((q) => (E.questBajos || !q.bajo) && (E.questRepet || !q.repetible));
  const qs = E.quests || [];
  const sel = pag === 0 ? (qs.find((q) => q.id === E.questSel) || qs[0]) : (disp.find((q) => q.id === E.questSelDisp) || disp[0]);
  const zonas = new Map();
  for (const q of disp) { const z = q.zona || 'Other'; if (!zonas.has(z)) zonas.set(z, []); zonas.get(z).push(q); }
  const cerradas = (E.questZonasCerradas ||= {});
  const fila = (q, onClick, sub) => html`<button class=${'qd-fila' + (q === sel ? ' sel' : '')} onClick=${onClick}>
    <span class="qd-nv">${q.nivel ? `Lv ${q.nivel}` : ''}</span><span class="qd-n"><${Texto} t=${q.nombre} /></span>${sub ? html`<small><${Texto} t=${sub} /></small>` : ''}</button>`;
  const pasos = (pag === 0 && sel && sel.pasos) || [];
  const seguido = !(E.ventanas.seguimiento && E.ventanas.seguimiento.oculto);
  return html`<${Ventana} id="quests" titulo="Angel Diary" ancho=${Math.min(760, innerWidth - 30)} x0=${20} y0=${110} cerrar=${() => abrir('quests', false)}>
    <div class="qd">
      <div class="m-pestanas"><button class=${pag === 0 ? 'activa' : ''} onClick=${() => { E.questPag = 0; avisar(); }}>In progress (${qs.length})</button>
        <button class=${pag === 1 ? 'activa' : ''} onClick=${() => { E.questPag = 1; avisar(); }}>Available (${disp.length})</button></div>
      <div class="qd-cuerpo">
        <div class="qd-lista">
          ${pag === 0 ? (qs.length ? qs.map((q) => fila(q, () => { E.questSel = q.id; avisar(); }, ((q.pasos || []).find((p) => p.actual) || {}).texto))
            : html`<div class="tenue qd-vacio">No quests in progress. Open <b>Available</b> to find one, or talk to the NPCs with a mark over their head.</div>`)
            : [...zonas].map(([z, l]) => html`<div class="qd-zona"><button class="qd-zona-n" onClick=${() => { cerradas[z] = !cerradas[z]; avisar(); }}>
                <span>${cerradas[z] ? '▸' : '▾'}</span>${z}<small>${l.length}</small></button>
                ${cerradas[z] ? '' : l.map((q) => fila(q, () => { E.questSelDisp = q.id; avisar(); }))}</div>`)}
          ${pag === 1 && !disp.length ? html`<div class="tenue qd-vacio">No quests available at your level.</div>` : ''}
          ${pag === 1 ? html`<div class="qd-filtros">
            <label class="fila"><input type="checkbox" checked=${!!E.questBajos} onChange=${() => { E.questBajos = !E.questBajos; avisar(); }} /> Low level</label>
            <label class="fila"><input type="checkbox" checked=${!!E.questRepet} onChange=${() => { E.questRepet = !E.questRepet; avisar(); }} /> Repeatable</label></div>` : ''}
        </div>
        <div class="qd-det">${sel ? html`
          <div class="qd-titulo"><span class="qd-nv grande">${sel.nivel ? `Lv ${sel.nivel}` : ''}</span><h3><${Texto} t=${sel.nombre} /></h3></div>
          ${pag === 1 && (sel.npc || sel.lugar) ? html`<div class="qd-donde">Starts with <b>${sel.npc || '—'}</b>${sel.lugar ? html` in <b>${sel.lugar}</b>` : ''}
            ${sel.npc ? html`<button class="chico" onClick=${() => seguirNpc(sel.npc, sel.lugar)}>Go</button>` : ''}</div>` : ''}
          ${sel.intro ? html`<div class="qd-intro"><${Texto} t=${sel.intro} /></div>` : ''}
          ${pasos.length ? html`<div class="qd-pasos">${pasos.map((p, i) => html`<div class=${'qd-paso' + (p.hecho ? ' hecho' : p.actual ? ' actual' : '')}>
            <span class="qd-punto">${p.hecho ? '✓' : i + 1}</span><span class="qd-paso-t"><${Texto} t=${p.texto} />
            ${p.actual && p.npc ? html`<small>${p.npc}${p.lugar ? ` · ${p.lugar}` : ''}</small>` : ''}</span>
            ${p.actual && p.npc ? html`<button class="chico" onClick=${() => seguirNpc(p.npc, p.lugar)}>Go</button>` : ''}</div>`)}</div>` : ''}
          ${sel.oro || sel.exp || (sel.premios || []).length ? html`<div class="qd-premios"><span class="qd-premios-t">Rewards</span>
            ${sel.exp ? html`<span class="qd-chip exp">${sel.exp.toLocaleString('en-US')} EXP</span>` : ''}
            ${sel.oro ? html`<span class="qd-chip oro">${sel.oro.toLocaleString('en-US')} Silver</span>` : ''}
            ${(sel.premios || []).map((it) => html`<span class="qd-item" onMouseMove=${(ev) => tip(ev, tipItem(it))} onMouseLeave=${() => tip(null)}>
              <img src=${iconoItem(it.icono)} />${it.cant > 1 ? html`<b>${it.cant}</b>` : ''}</span>`)}</div>` : ''}
          ${pag === 0 ? html`<label class="fila qd-seguir"><input type="checkbox" checked=${seguido}
            onChange=${() => { const v = (E.ventanas.seguimiento ||= {}); v.oculto = !v.oculto; avisar(); }} /> Show the quest tracker</label>` : ''}`
          : html`<div class="tenue qd-vacio">Select a quest.</div>`}</div>
      </div>
    </div>
  </${Ventana}>`;
}
function Quests() {
  if (esModerno()) return html`<${QuestsM} />`;
  if (UI.listo) return html`<${QuestsWnd} />`;
  return html`<${Ventana} id="quests" titulo="Quests" ancho=${340} x0=${20} y0=${130}>
    ${!E.quests.length ? html`<div class="tenue">No quests in progress. Talk to the NPCs of Celestial Athens.</div>` : ''}
    ${E.quests.map((q) => html`<div class="quest"><b><${Texto} t=${q.nombre} /></b>
      ${q.pasos.map((p) => html`<div class=${p.hecho ? 'hecho' : p.actual ? 'actual' : 'tenue'}>${p.hecho ? '✓ ' : p.actual ? '▶ ' : ''}<${Texto} t=${p.texto} /></div>`)}</div>`)}
  </${Ventana}>`;
}
function Dialogo() {
  const d = E.dialogo;
  if (!d) return null;
  const elegir = (op) => { mandar({ t: 'dialogo', npc: d.npc, opcion: op.id }); if (op.id === 'cerrar') { E.dialogo = null; avisar(); } };
  return html`<${Ventana} id="dialogo" titulo=${d.nombre || ' '} ancho=${420} y0=${innerHeight - 420} cerrar=${() => { E.dialogo = null; mandar({ t: 'dialogo', npc: d.npc, opcion: 'cerrar' }); avisar(); }}>
    <div class="dialogo-texto"><${Texto} t=${d.texto} /></div>
    ${d.premios && d.premios.length ? html`<div class="premios">${d.premios.map((it) => html`<${Icono} it=${it} chico />`)}</div>` : ''}
    <div class="opciones">${d.opciones.map((op) => html`<button class="opcion" onClick=${() => elegir(op)}><${Texto} t=${op.texto} /></button>`)}</div>
  </${Ventana}>`;
}
// La tienda: la ventana 13401 de wnd*.xml (Buy / Sell; la lista SALELIST 13411 de 8 filas sobre el dibujo
// 13401, la cantidad 13418, el total 13424, la plata 13421 y el boton 13423). En Sell la lista son los
// objetos de la mochila que se pueden vender (13405 / 13431..13443).
const FILAS_TIENDA = 8;
function FilaTienda({ it, precio, sel, onClick, onDbl }) {
  return html`<div class=${'tienda-wnd-fila' + (sel ? ' sel' : '')} onClick=${onClick} onDblClick=${onDbl}
      onMouseMove=${(ev) => tip(ev, tipItem(it, precio))} onMouseLeave=${() => tip(null)}>
    <div class="tienda-wnd-ico"><${IconoWnd} it=${it} /></div>
    <div class="tienda-wnd-txt"><div class="nom">${it.nombre}</div>
      <div class="pre">Price: <span>${(precio || 0).toLocaleString('en-US')}</span>${it.cant > 1 ? html` <span class="tenue">x${it.cant}</span>` : ''}</div></div>
  </div>`;
}
function TiendaWnd() {
  const t = E.tienda;
  const pag = E.tiendaPag || 0;
  const poner = (k, v) => { E[k] = v; avisar(); };
  const cerrar = () => { E.tienda = null; E.tiendaSel = null; avisar(); };
  const bolsa = ((E.bolsa && E.bolsa.bolsa) || []).map((it, k) => it && { ...it, k }).filter((it) => it && it.venta && !it.intransferible);
  const lista = pag === 0 ? t.items : bolsa;
  const sel = pag === 0 ? t.items.find((x) => x.id === E.tiendaSel) : bolsa.find((x) => x.k === E.tiendaSel);
  const cant = Math.max(1, Math.min(9999999, +E.tiendaCant || 1));
  const precio = (x) => (pag === 0 ? x.precio : x.venta);
  const total = sel ? precio(sel) * (pag === 0 ? cant : Math.min(cant, sel.cant || 1)) : 0;
  const hacer = (x = sel) => {
    if (!x) return;
    if (pag === 0) mandar({ t: 'comprar', item: x.id, cant: x.apilable > 1 ? cant : 1 });
    else mandar({ t: 'vender', k: x.k, cant: Math.min(cant, x.cant || 1) });
  };
  const contenido = html`<div class="tienda-wnd-lista">${lista.map((x) => html`<${FilaTienda} it=${x} precio=${precio(x)}
      sel=${sel === x} onClick=${() => { poner('tiendaSel', pag === 0 ? x.id : x.k); poner('tiendaCant', pag === 0 ? 1 : x.cant || 1); }}
      onDbl=${() => hacer(x)} />`)}
    ${!lista.length ? html`<div class="tenue" style="padding:8px">${pag === 0 ? 'Nothing for sale.' : 'Nothing in your backpack can be sold here.'}</div>` : ''}</div>`;
  const oro = (E.barras.oro ?? 0).toLocaleString('en-US');
  const b = {
    13401: { texto: t.nombre ? `Shop · ${t.nombre}` : 'Shop' },
    13402: { icono: pag === 0 ? 34001 : 34000, clic: () => { poner('tiendaPag', 0); poner('tiendaSel', null); } },
    13403: { icono: pag === 1 ? 34001 : 34000, clic: () => { poner('tiendaPag', 1); poner('tiendaSel', null); } },
    13404: { oculto: pag !== 0 }, 13405: { oculto: pag !== 1, mostrar: true },
    13411: { html: contenido }, 13431: { html: contenido },
    13418: { valorEdit: String(cant), onInput: (ev) => poner('tiendaCant', ev.target.value.replace(/\D/g, '')) },
    13438: { valorEdit: String(cant), onInput: (ev) => poner('tiendaCant', ev.target.value.replace(/\D/g, '')) },
    13424: { texto: total ? total.toLocaleString('en-US') : '' }, 13444: { texto: total ? total.toLocaleString('en-US') : '' },
    13425: { texto: '' }, 13445: { texto: '' },
    13421: { texto: oro }, 13441: { texto: oro },
    13422: { oculto: true }, 13442: { oculto: true }, 13426: { oculto: true }, 13427: { oculto: true },
    13423: { apagado: !sel, clic: () => hacer() }, 13443: { apagado: !sel, clic: () => hacer() },
  };
  return html`<${Wnd} id=${13401} clave="tienda" x=${Math.max(10, innerWidth / 2 - 380)} y=${110} arrastrable=${true} cerrar=${cerrar} b=${b} />`;
}
function Tienda() {
  const t = E.tienda;
  if (!t) return null;
  if (esModerno()) return html`<${TiendaM} />`;
  if (UI.listo) return html`<${TiendaWnd} />`;
  return html`<${Ventana} id="tienda" titulo=${`Shop · ${t.nombre || ''}`} ancho=${330} x0=${innerWidth / 2 - 360} y0=${110}
      cerrar=${() => { E.tienda = null; avisar(); }}>
    <div class="tienda">${t.items.map((it) => html`<div class="tienda-fila">
      <${Icono} it=${it} chico precio=${it.precio} /><div class="tienda-nombre"><b>${it.nombre}</b><span class="oro">${it.precio.toLocaleString()}</span></div>
      <button class="chico" onClick=${() => { const n = it.apilable > 1 ? +prompt('How many?', '1') || 0 : 1; if (n > 0) mandar({ t: 'comprar', item: it.id, cant: n }); }}>Buy</button>
    </div>`)}</div>
    <div class="tenue">Click items in your backpack to sell them.</div>
  </${Ventana}>`;
}
// La ventana 30000 "Instance" (wnd06.xml, mapselect.lua): a la izquierda el dibujo del mapa del mundo
// (圖片 8000N de mapselect.xml = shape/smap/areaNN, 511x381 en el recuadro 30007) con un marcador
// por destino (botones 30008.. "★" en 座標x/y, icono w050 que titila); a la derecha lo del destino
// elegido, la dificultad (31505-31507 Easy / Medium / Hard) y el boton para entrar.
// Los 座標x/y de mapselect.xml no son de la ilustracion: el punto cae en (x + 78, y + 28) del areaNN de 511x381
// (medido en RE:AO contra la ventana original en las 47 paginas: cada puntero en su nodo del camino), menos el
// ancla del w050 (la punta, en 12,26 del dibujo de 26x27)
const MARCA_DX = 78 - 12, MARCA_DY = 28 - 26;
const reloj = (s) => [Math.floor(s / 60), s % 60].map((v) => String(v).padStart(2, '0')).join(':');
function MapSelect() {
  const m = E.mapsel;
  if (!m) return null;
  const cerrar = () => { E.mapsel = null; avisar(); };
  const ir = (d) => { mandar({ t: 'mapselect', k: d.k, dif: E.mapselDif || 0 }); E.mapsel = null; avisar(); };
  const instancia = (accion, d, extra = {}) => {
    mandar({ t: 'instancia', accion, mapa: d.mapa, dif: E.mapselDif || 0, publica: !!E.mapselPub, ...extra });
    if (accion !== 'reset') { E.mapsel = null; avisar(); }
  };
  const sel = m.destinos.find((d) => d.k === E.mapselK) || m.destinos.find((d) => d.etapa && !d.cerrada && !d.hecha)
    || m.destinos.find((d) => !d.cerrada) || m.destinos[0];
  const elegir = (d) => { E.mapselK = d.k; avisar(); };
  const area = `/api/smap/area${String((m.imagen || 80001) - 80000).padStart(2, '0')}.png`;
  const fase = Math.floor(performance.now() / 500) % 2;
  const dif = E.mapselDif || 0;
  const difs = m.dificultades || ['Easy', 'Medium', 'Hard'];
  if (E.mapselSinDibujo) {                                // copia sin los paks: la lista de siempre
    return html`<${Ventana} id="mapsel" titulo="Instance" ancho=${320} cerrar=${cerrar}>
      <div class="opciones">${m.destinos.map((d) => html`<button class=${'opcion' + (d.cerrada ? ' cerrada' : '')} disabled=${d.cerrada}
          onClick=${() => ir(d)}>${d.cerrada ? '🔒 ' : ''}${d.nombre} <span class="tenue">${TIPO_MAPA[d.tipo] || ''}</span></button>`)}</div>
    </${Ventana}>`;
  }
  return html`<${Ventana} id="mapsel" titulo="Instance" ancho=${790} cerrar=${cerrar}>
    <div class="mapsel">
      <div class="mapsel-dibujo">
        <img class="mapsel-fondo" src=${area} draggable="false" onError=${() => { E.mapselSinDibujo = true; avisar(); }} />
        ${m.destinos.map((d, i) => {
          const base = (i % 6) * 2 + 1 + (d === sel ? fase : 0);
          return html`<div class=${'mapsel-marca' + (d === sel ? ' elegida' : '') + (d.cerrada ? ' cerrada' : '') + (d.hecha ? ' hecha' : '')}
              style=${`left:${d.x + MARCA_DX}px;top:${d.y + MARCA_DY}px`} onClick=${() => elegir(d)} onDblClick=${() => !d.cerrada && ir(d)}
              title=${d.nombre}>
            <img src=${`/api/wndbao/w050_${String(base).padStart(2, '0')}.png`} draggable="false" />
            <span class="mapsel-nombre">${d.cerrada ? '🔒 ' : ''}${d.nombre}</span></div>`;
        })}
      </div>
      <div class="mapsel-info">
        ${sel ? html`
          <div class="mapsel-titulo">${sel.nombre}</div>
          <div class="tenue">${TIPO_MAPA[sel.tipo] || 'Area'}${sel.hecha ? ' · cleared' : ''}</div>
          ${sel.etapa ? html`
            ${sel.texto ? html`<div class="mapsel-texto">${sel.texto.split('\n').slice(1).join('\n') || sel.texto}</div>` : ''}
            <div class="fila"><span class="etq">Base time</span><span>${reloj(sel.base_s || 0)}</span></div>
            <div class="fila"><span class="etq">Experience</span><span>${(sel.exp || 0).toLocaleString('en-US')}</span></div>
            <div class="fila"><span class="etq">Silver</span><span>${(sel.oro || 0).toLocaleString('en-US')}</span></div>
            ${sel.llave ? html`<div class=${'fila' + (sel.tengo_llave ? '' : ' falta')}><span class="etq">Key</span>
              <span>${sel.llave} (${sel.tengo_llave || 0})</span></div>` : ''}
            <div class="mapsel-dif"><span class="etq">Difficulty</span>
              ${difs.map((n, k) => html`<label class=${'radio' + (dif === k ? ' si' : '')}>
                <input type="radio" name="mapsel-dif" checked=${dif === k} onChange=${() => { E.mapselDif = k; avisar(); }} />${n}</label>`)}</div>
            <label class="mapsel-pub"><input type="checkbox" checked=${!!E.mapselPub} onChange=${(ev) => { E.mapselPub = ev.target.checked; avisar(); }} /> Public instance (others can join)</label>
            <div class="tenue chico">The higher the difficulty of the dungeon, the richer the experience gained from killing monsters and the treasure dropped.</div>
            ${(sel.copias || []).length ? html`<div class="mapsel-copias">
              ${sel.copias.map((cp) => html`<div class=${'mapsel-copia' + (cp.mia ? ' mia' : '')}>
                <span class="quien">${cp.mia ? 'Your instance' : cp.dueno}</span>
                <span class="tenue">${cp.nombre_dif} · ${reloj(cp.transcurrido)} · ${cp.gente}👤</span>
                <button class="chico" onClick=${() => instancia('entrar', sel, { clave: cp.clave })}>Enter</button></div>`)}</div>` : ''}
            ${(() => { const t = E.territorios && E.territorios.lista.find((x) => x.mapa === sel.mapa); if (!t) return '';
              return html`<div class="fila"><span class="etq">Territory</span><span>${t.dueno ? t.dueno.nombre : 'No guild'} · To Capture ${t.minimo.toLocaleString('en-US')}${E.gremio ? ` · ours ${t.mios.toLocaleString('en-US')}` : ''}</span></div>`; })()}
            ${sel.cerrada ? html`<div class="mapsel-cerrada">The conditions are not met and you cannot enter this map.</div>` : ''}
            <div class="tenue chico">Entries in the last 2 hours: ${sel.entradas || 0} / ${sel.entradas_max || 4}</div>
            <div class="mapsel-botones">
              <button disabled=${sel.cerrada} onClick=${() => instancia('rapida', sel)} title="Your instance, a public one, or a new one">Quick entry</button>
              <button disabled=${sel.cerrada || (sel.llave && !sel.tengo_llave)} onClick=${() => instancia('nueva', sel)}>New Instance</button>
              <button class="secundario" disabled=${!sel.corrida} onClick=${() => instancia('reset', sel)}>Reset Instance</button>
            </div>` : html`
            <button class="mapsel-entrar" onClick=${() => ir(sel)}>Go</button>`}` : ''}
      </div>
    </div>
  </${Ventana}>`;
}
function Ayuda() {
  return html`<${Ventana} id="ayuda" titulo="How to play" ancho=${360}>
    <ul class="ayuda">
      <li><b>Left click</b> the ground to walk; hold it to keep walking. Arrow keys also work.</li>
      <li><b>Click a monster</b> to attack it, <b>an NPC</b> to talk. <b>Tab</b> selects the nearest monster, <b>Space</b> attacks it.</li>
      <li>Click the <b>minimap</b> to walk there.</li>
      <li>Walk onto the <b>glowing floor points</b> to change map. The one in the south-east of Celestial Athens opens the world map.</li>
      <li>${ACCIONES.filter(([id]) => !/^barra/.test(id)).map(([id, nombre], i) => html`${i ? ', ' : ''}<b>${nombreTecla(tecla(id))}</b> ${nombre}`)}; <b>Esc</b> close / options, <b>Enter</b> chat.</li>
      <li><b>1–0</b>, <b>-</b>, <b>=</b> (or <b>F1–F12</b>) use the skills on the bar. All keys can be changed in <b>Options → Controls</b> (presets: single letters, or Alt + letter like the original). Attack skills hit your target (or the monster under the mouse); ground skills like Rush go where the mouse points.</li>
      <li>Defeating monsters gives <b>skill experience</b> to upgrade active skills (the <b>+</b> next to a skill); each level up gives a <b>skill point</b> for passives. New skills come from skill books (Skill Vendor).</li>
      <li><b>Secret skills</b> come from secret scrolls: put them in a <b>Mysteries</b> slot (List of mysteries) to use them. Passive Mysteries slots open at level 100.</li>
      <li>At level 80, go to the <b>Eye of the Sky</b> to take an advanced class: its skills appear in the <b>2nd Job</b> tab.</li>
      <li><b>${nombreTecla(tecla('equipo'))}</b> opens the <b>Team</b> window. <b>Right click a player</b> to invite them; teammates show on the left (click a frame to target them for support skills, double click to walk to them). Type <b>/t message</b> or switch the chat to <b>Team</b> to talk to your team.</li>
      <li><b>Right click</b>: stop. <b>Esc</b> closes windows and drops the target.</li>
    </ul>
  </${Ventana}>`;
}
// La peluqueria de los objetos de 使用公式 46 (Magic Germination Comb / Miracle Hair Dye / Magic Peeling Mud)
al('peluqueria', (m) => { E.peluqueria = { ...m, valor: m.actual }; avisar(); });
function Peluqueria() {
  const pq = E.peluqueria;
  const d = DOLL.d;
  if (!pq || !d) return null;
  const f = E.ficha || {}, genero = pq.genero === 'g' ? 'g' : 'b';
  const muestras = d.muestras || { pelo: [], piel: [] };
  const n = pq.campo === 'pelo' ? (d.pelo[genero] || []).length : pq.campo === 'color_pelo' ? muestras.pelo.length : muestras.piel.length;
  const titulo = { pelo: 'Hairstyle', color_pelo: 'Hair color', piel: 'Skin' }[pq.campo];
  const poner = (v) => { pq.valor = v; avisar(); };
  const cerrar = () => { E.peluqueria = null; avisar(); };
  return html`<${Ventana} id="peluqueria" titulo=${titulo} ancho=${300} cerrar=${cerrar}>
    <div class="muestras">${Array.from({ length: n }, (_, i) => pq.campo === 'pelo'
      ? html`<button class=${'chico' + (pq.valor === i ? ' activo' : '')} onClick=${() => poner(i)}>${i + 1}</button>`
      : html`<span class=${'muestra' + (pq.valor === i ? ' sel' : '')} style=${`background:${(pq.campo === 'piel' ? muestras.piel : muestras.pelo)[i]}`} onClick=${() => poner(i)}></span>`)}</div>
    <div class="fila"><button disabled=${pq.valor === pq.actual} onClick=${() => { mandar({ t: 'usar', k: pq.k, valor: pq.valor }); cerrar(); }}>Apply</button>
      <button class="secundario" onClick=${cerrar}>Cancel</button></div>
    <div class="tenue">${f.nombre || ''}: the item is used up when you apply the change.</div>
  </${Ventana}>`;
}
function Muerte() {
  if (!E.muerte) return null;
  // los objetos de revivir donde se cayo (使用公式 10: Phoenix Feathers, Revival Scroll)
  const bolsa = (E.bolsa && E.bolsa.bolsa) || [];
  const k = bolsa.findIndex((it) => it && it.revive);
  if (E.muerte.auto) return html`<div class="muerte"><div class="caja"><p>${E.muerte.texto}</p></div></div>`;
  return html`<div class="muerte"><div class="caja"><p>${E.muerte.texto}</p>
    <button onClick=${() => mandar({ t: 'revivir' })}>Revive</button>
    ${k >= 0 ? html` <button onClick=${() => mandar({ t: 'usar', k })}>Revive here (${bolsa[k].nombre})</button>` : ''}</div></div>`;
}
function Cargando() {
  if (!E.cargando) return null;
  return html`<div class="cargando"><div>${E.cargando}</div><small>Loading map…</small></div>`;
}

export function Juego() {
  // con /api/ui.json las ventanas del cliente (hud.js); sin el, el HUD de HTML de siempre
  aplicarTema();
  const mod = esModerno();
  const wnd = !mod && hudListo();
  return html`<div class=${'juego' + (wnd ? ' hud-wnd' : '')}>
    ${mod ? html`<${HudModerno} /><${MarcosEquipo} />`
      : wnd ? html`<${FichaWnd} /><${EquipoWnd} /><${RadarWnd} /><${ComandosWnd} /><${ChatWnd} /><${BarraWnd} /><${SeguimientoWnd} /><${PocionesWnd} />`
      : html`<${Ficha} /><${MarcosEquipo} /><${Minimapa} /><${Botones} /><${Chat} /><${BarraRapida} />`}
    <${Buffs} /><${Objetivo} /><${Avisos} /><${Casteo} />
    <${HudEtapa} /><${Cartel} /><${ResultadoEtapa} />
    ${abierta('bolsa') ? html`<${Bolsa} />` : ''}
    ${abierta('habilidades') ? html`<${VentanaHabilidades} />` : ''}
    ${abierta('ficha') ? html`<${Personaje} />` : ''}
    ${abierta('quests') ? html`<${Quests} />` : ''}
    ${abierta('ayuda') ? html`<${Ayuda} />` : ''}
    ${abierta('opciones') ? html`<${OpcionesM} />` : ''}
    ${abierta('mapa') ? html`<${MapaGrande} />` : ''}
    ${abierta('mall') ? html`<${Mall} />` : ''}
    ${abierta('herencia') ? html`<${HerenciaWnd} />` : ''}
    ${abierta('equipo') ? html`<${VentanaEquipo} Ventana=${Ventana} />` : ''}
    <${InvitacionEquipo} /><${PedidosEquipo} /><${MenusEquipo} /><${ComercioWnd} /><${BancoWnd} /><${CanjeWnd} /><${LogrosAviso} /><${LogrosWnd} /><${AmigosWnd} /><${FabricarWnd} /><${EmotesWnd} /><${OroWnd} /><${GremioWnds} /><${MascotasWnds} /><${JefesWnd} /><${EstrellasWnd} /><${PuestoWnd} /><${PuestoVerWnd} /><${CarritoWnd} /><${AcademiaWnds} /><${RefuerzoWnd} /><${DescompWnd} /><${RepararWnd} /><${MascotasAvWnds} /><${RobotWnd} /><${RankingWnd} /><${MarcadorCampo} /><${FinCampo} /><${EventosCampo} /><${AsedioWnd} /><${RunasWnd} /><${PaseWnd} />
    <${Dialogo} /><${Tienda} /><${MapSelect} /><${Peluqueria} /><${Muerte} /><${Cargando} />
    ${mod ? html`<${EmergentesModernos} />` : ''}
  </div>`;
}

export function App() {
  // se redibuja con cada avisar() (un cuadro como mucho: los mensajes del servidor, los
  // clics, abrir una ventana) y, ademas, cada medio segundo por los relojes (avisos que se
  // van, enfriamientos). Antes solo cada 1 s: las ventanas y las barras tardaban en cambiar.
  usarEstado();
  aplicarTema();
  const [, set] = useState(0);
  useEffect(() => { const t = setInterval(() => set((n) => n + 1), 500); return () => clearInterval(t); }, []);
  return html`<div>
    ${E.pantalla === 'login' ? html`<${Login} />` : E.pantalla === 'personajes' ? html`<${Personajes} />` : html`<${Juego} />`}
    <${Tooltip} />
  </div>`;
}
