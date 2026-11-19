// Las mascotas (petinfo.l). La formacion 43000 ("Pet formation [Alt+P]", 45002): la rejilla de 5 x 5 (43020..43044; la
// 12 es el dueño) donde se suelta el objeto mascota de la mochila para sacarla (clic derecho la retira), arriba los
// datos de la elegida (43001 nombre, 43002 nivel, 43003 EXP, 43004 HP, 43005 MP), 43006 el modo de todas (927),
// 43008 "n/max" y 43016 / 43017 la EXP exclusiva / repartida. Los marcos 40000 (hasta 10, 41000..): el retrato
// (peticon.xml) con la vida; clic abre los detalles 880 (nombre 881, barras, stats 904..917, skills 919..922 con
// 42024..42027, modo 882), clic derecho el menu 927. La comida 58600 (accion 79) y revivir 2963 (accion 46, con la
// confirmacion 943 si la intimidad es < 40).
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras, color } from './wnd.js';
import { iconoUI, iconoItem, iconoSkill } from './graphics.js';
import { tip, Ventana } from './ui.js';
import { lanzar, grupoDeHechizo as gruposDe } from './skills.js';
import { abrirSecretos } from './mascotas2.js';
import { esModerno } from './moderno.js';
import { MascotasM, MarcosM } from './mascotasM.js';

const html = htm.bind(h);
const fmt = (n) => Number(n || 0).toLocaleString('en-US');

E.mascotas = { lista: [], max: 1, modo_exp: 0 };
al('mascotas', (m) => {
  E.mascotas = m;
  if (E.mascotaSel && !m.lista.some((x) => x.uid === E.mascotaSel)) E.mascotaSel = m.lista[0] ? m.lista[0].uid : null;
  if (!E.mascotaSel && m.lista[0]) E.mascotaSel = m.lista[0].uid;
});
al('mascotas_comida', (m) => { E.mascotaComida = { lista: m.lista, sel: (E.mascotaComida && E.mascotaComida.sel) || null }; });
al('mascotas_muertas', (m) => { E.mascotaRevivir = { lista: m.lista, sel: (E.mascotaRevivir && E.mascotaRevivir.sel) || null }; });
al('hp', (m) => { const e = E.ents.get(m.id); if (e) e.hp = m.hp; });
al('nombre', (m) => { const e = E.ents.get(m.id); if (e) e.nombre = m.nombre; });
al('mapa', () => { E.mascotaComida = null; E.mascotaRevivir = null; E.mascotaMenu = null; });

export const sel = () => E.mascotas.lista.find((x) => x.uid === E.mascotaSel) || E.mascotas.lista[0] || null;
export function abrirFormacion() {
  if (esModerno() && (E.formacion || E.mascotaDetalle)) { E.formacion = false; E.mascotaDetalle = false; }
  else E.formacion = !E.formacion;
  avisar();
}
// la mascota elegida (para la comida / intimidad que se usa sobre una mascota)
export const mascotaElegida = () => (sel() ? sel().uid : null);

// ------------------------------------------------------------------ menu de modo (927)
function Menu() {
  const mm = E.mascotaMenu;
  if (!mm) return null;
  const cerrar = () => { E.mascotaMenu = null; avisar(); };
  const cmd = (c) => () => { mandar({ t: 'mascota', uid: mm.uid, cmd: c }); cerrar(); };
  if (esModerno()) {
    return html`<div style="position:fixed;inset:0;z-index:1499" onMouseDown=${cerrar} onContextMenu=${(ev) => { ev.preventDefault(); cerrar(); }}></div>
      <div class="m-menu" style=${`left:${Math.min(mm.x, innerWidth - 170)}px;top:${Math.min(mm.y, innerHeight - 130)}px`}>
        <div class="cab">${mm.uid ? 'Pet behaviour' : 'All pets'}</div>
        <button onClick=${cmd(1)} title="Attacks whatever comes close">Aggro</button>
        <button onClick=${cmd(0)} title="Attacks what you attack">Support</button>
        <button onClick=${cmd(2)} title="Never attacks">Safe</button></div>`;
  }
  return html`<${Wnd} id=${927} clave="mascota_menu" x=${mm.x} y=${mm.y} z=${80} b=${{ 928: { clic: cmd(1) }, 929: { clic: cmd(0) }, 930: { clic: cmd(2) } }} />
    <div style="position:fixed;inset:0;z-index:79" onClick=${cerrar} onContextMenu=${(ev) => { ev.preventDefault(); cerrar(); }}></div>`;
}
const menu = (uid, ev) => { E.mascotaMenu = { uid, x: ev.clientX, y: ev.clientY }; avisar(); };

// ------------------------------------------------------------------ formaciones (pet_array.xml)
export const TIPO_PET = { 1: 'None', 2: 'Aggressive', 4: 'Defensive', 8: 'Perseverance', 16: 'Agile', 32: 'Furious', 64: 'Dexterous' };
const MENU_TIPO = { 61525: 1, 61526: 2, 61527: 4, 61528: 8, 61529: 16, 61530: 32, 61531: 64 };
al('formacion', (m) => { E.formacionPet = m; });
function FormacionListaWnd() {
  const F = E.formacionPet;
  if (!UI.listo || !E.formacionLista || !F) return null;
  const b = { 61535: { oculto: true } };
  for (let i = 0; i < 40; i++) {
    const a = F.aprendidas[i];
    b[61536 + i] = a ? { mostrar: true, html: html`<img src=${iconoUI(a.icono)} draggable="true" style="position:absolute;left:0;top:0"
        onDragStart=${(ev) => ev.dataTransfer.setData('text/x-formacion', String(a.id))}
        onDblClick=${() => mandar({ t: 'formacion', poner: a.id })}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${a.nombre}</b><div class="tip-desc"><${Letras} t=${a.desc} w=${240} /></div><div class="tenue">Drag it to the formation square.</div></div>`)}
        onMouseLeave=${() => tip(null)} />` } : { oculto: true };
  }
  return html`<${Wnd} id=${61534} clave="formacion_lista" x=${320} y=${11} arrastrable=${true} cerrar=${() => { E.formacionLista = false; avisar(); }} b=${b} />`;
}
function FormacionMenu() {
  const mm = E.formacionMenu;
  if (!mm) return null;
  const cerrar = () => { E.formacionMenu = null; avisar(); };
  const b = {};
  for (const [id, bit] of Object.entries(MENU_TIPO)) b[id] = { clic: () => { mandar({ t: 'formacion', pos: mm.pos, bit }); cerrar(); } };
  return html`<${Wnd} id=${61524} clave="formacion_menu" x=${mm.x} y=${mm.y} z=${80} b=${b} />
    <div style="position:fixed;inset:0;z-index:79" onClick=${cerrar} onContextMenu=${(ev) => { ev.preventDefault(); cerrar(); }}></div>`;
}

// ------------------------------------------------------------------ Auto-PB (configuracion local 0x1783)
// FUN_00563e40: si la mascota guardada esta sacada, lanza sobre ella la "Pet Breeding" (magias 151-160) mas alta
// aprendida que no este en enfriamiento. Es un lanzamiento normal; no hay paquete propio.
export const autoPB = () => { try { const v = localStorage.getItem('mao_autopb'); return v ? +v : null; } catch { return null; } };
export function ponerPB(uid) { try { if (uid == null) localStorage.removeItem('mao_autopb'); else localStorage.setItem('mao_autopb', String(uid)); } catch { /* */ } avisar(); }
setInterval(() => {
  const uid = autoPB();
  if (uid == null || E.pantalla !== 'juego' || !E.hab) return;
  const p = E.mascotas.lista.find((x) => x.uid === uid);
  if (!p || !p.id || p.hp <= 0) return;
  const yo = E.ents.get(E.yo);
  if (!yo || yo.muerto) return;
  let mejor = null;
  for (const id of [160, 159, 158, 157, 156, 155, 154, 153, 152, 151]) {
    const x = [...(E.hechizos || [])].find((h) => h.id === id);
    if (x) { mejor = id; break; }
  }
  if (!mejor) return;
  const g = gruposDe(mejor);
  if (g == null) return;
  const cd = E.cds[g];
  if (cd && cd.fin > performance.now()) return;
  lanzar(g, p.id);
}, 2000);

// ------------------------------------------------------------------ gemas llenas y esencias (USEITEM2PET)
// clic en el retrato de una mascota: se la da; en el propio: 58800 "Role" / "Skill" (C->S 0x2F [59][1000|2000 + slot])
export function empezarExp(k) {
  E.cursorExp = k;
  aviso('Click the portrait of a pet, or your own portrait (right click to cancel).', 'sistema');
  avisar();
}
const clicExpMascota = (uid) => { const k = E.cursorExp; E.cursorExp = null; mandar({ t: 'usar', k, mascota: uid }); avisar(); };
export function clicExpPropio() { E.expPropia = E.cursorExp; E.cursorExp = null; avisar(); }
addEventListener('contextmenu', () => { if (E.cursorExp != null) { E.cursorExp = null; avisar(); } });
function ExpPropiaWnd() {
  const k = E.expPropia;
  if (k == null) return null;
  const ir = (para) => () => { mandar({ t: 'usar', k, para }); E.expPropia = null; avisar(); };
  if (esModerno()) {
    return html`<${ElegirM} titulo="Want to give experience to a character or skill?" cerrar=${() => { E.expPropia = null; avisar(); }}
      filas=${[{ texto: 'Role', sub: 'Character experience', ok: true, hacer: ir('pj') }, { texto: 'Skill', sub: 'Skill experience', ok: true, hacer: ir('hab') }]} />`;
  }
  if (!UI.listo) return null;
  return html`<${Wnd} id=${58800} clave="exp_propia" x=${Math.round(innerWidth / 2 - 120)} y=${Math.round(innerHeight / 2 - 60)} z=${70}
    b=${{ 58802: { clic: ir('pj') }, 58803: { clic: ir('hab') } }} />
    <div style="position:fixed;inset:0;z-index:69" onClick=${() => { E.expPropia = null; avisar(); }}></div>`;
}

// ------------------------------------------------------------------ sopa de potencial (59401)
// 2786 "Use on %s?\nSuccess probability %d%%": DAT_00848e9c [100,90,80,70,60,50,40,30][potencial / 10] (>= 71: 30)
const SOPA = [100, 90, 80, 70, 60, 50, 40, 30];
export function pedirSopa(k) {
  const x = sel();
  if (!x) return aviso('Summon the pet first.', 'malo');
  E.sopa = { k, uid: x.uid };
  avisar();
}
function SopaWnd() {
  const w = E.sopa;
  if (!w) return null;
  const x = E.mascotas.lista.find((m) => m.uid === w.uid);
  if (!x) return null;
  const pct = x.pot < 71 ? SOPA[Math.floor(x.pot / 10)] : 30;
  const cerrar = () => { E.sopa = null; avisar(); };
  if (esModerno()) {
    return html`<div class="m-velo" onMouseDown=${cerrar}></div>
      <div class="m-confirmar" style=${`left:${innerWidth / 2 - 160}px;top:${innerHeight / 2 - 90}px;width:320px`}>
        <div class="t">Potential soup</div><div>Use on <b>${x.nombre}</b>? (potential ${x.pot})</div>
        <div class="rf-tasa" style="margin:10px 0"><div class="rf-tasa-barra"><i style=${`width:${pct}%;background:${pct >= 70 ? '#4ade80' : pct >= 40 ? '#facc15' : '#f87171'}`}></i></div><b>${pct}%</b></div>
        <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button>
          <button class="principal" onClick=${() => { mandar({ t: 'usar', k: w.k, mascota: w.uid }); cerrar(); }}>Use</button></div></div>`;
  }
  if (!UI.listo) return null;
  return html`<${Wnd} id=${59401} clave="sopa" x=${Math.round(innerWidth / 2 - 120)} y=${Math.round(innerHeight / 2 - 60)} z=${70} b=${{
    59402: { texto: `Use on ${x.nombre}?\nSuccess probability ${pct}%` },
    59403: { clic: () => { mandar({ t: 'usar', k: w.k, mascota: w.uid }); cerrar(); } },
    59404: { clic: cerrar } }} />`;
}

// ------------------------------------------------------------------ mantequilla (59410): la secundaria que se quita
E.manteca = null;
al('manteca', (m) => { E.manteca = m; });
// en la interfaz moderna: una tarjeta con la lista para elegir (la mantequilla y la evolucion de secundarias)
function ElegirM({ titulo, filas, cerrar }) {
  return html`<div class="m-velo" onMouseDown=${cerrar}></div>
    <div class="m-confirmar" style=${`left:${innerWidth / 2 - 190}px;top:${Math.max(40, innerHeight / 2 - 200)}px;width:380px`}>
      <div class="t">${titulo}</div>
      <div class="ms-elegir">${filas.map((f) => html`<button class=${'ms-elegir-fila' + (f.ok ? '' : ' off')} disabled=${!f.ok}
          onClick=${() => { f.hacer(); cerrar(); }}><b>${f.texto}</b>${f.sub ? html`<small>${f.sub}</small>` : ''}</button>`)}</div>
      <div class="botones"><button class="secundario" onClick=${cerrar}>Cancel</button></div>
    </div>`;
}

function MantecaWnd() {
  const w = E.manteca;
  if (!w) return null;
  const cerrar = () => { E.manteca = null; avisar(); };
  if (esModerno()) {
    return html`<${ElegirM} titulo="Select the secondary pet you want to remove (it will disappear)" cerrar=${cerrar}
      filas=${w.lista.map((f, i) => ({ texto: f.nombre, ok: true, sub: Object.entries(f.bono).map(([k, v]) => `${k} +${v}`).join(' · '),
        hacer: () => mandar({ t: 'manteca', k: w.k, destino: w.destino, i }) }))} />`;
  }
  if (!UI.listo) return null;
  const b = { 59411: { texto: 'Select the secondary pet you want to adjust' }, 59412: { clic: cerrar } };
  for (let i = 0; i < 20; i++) {
    const f = w.lista[i];
    b[59413 + i] = f ? { mostrar: true, html: html`<div class="mascota-fila" style="cursor:pointer;height:18px" onClick=${() => { mandar({ t: 'manteca', k: w.k, destino: w.destino, i }); cerrar(); }}
      title=${Object.entries(f.bono).map(([k, v]) => `${k} +${v}`).join(', ')}>${f.nombre}</div>` } : { oculto: true };
  }
  return html`<${Wnd} id=${59410} clave="manteca" x=${Math.round(innerWidth / 2 - 130)} y=${100} z=${70} arrastrable=${true} cerrar=${cerrar} b=${b} />`;
}

// ------------------------------------------------------------------ evolucion de secundarias (使用公式 50): el menu de 3637
// (el original lo armaba el servidor; aca la misma lista en una tarjeta / en la ventana 59410)
E.evoSec = null;
al('evo_sec', (m) => { E.evoSec = m; });
function EvoSecWnd() {
  const w = E.evoSec;
  if (!w) return null;
  const cerrar = () => { E.evoSec = null; avisar(); };
  const elegir = (i) => mandar({ t: 'evo_sec', k: w.k, destino: w.destino, i });
  if (esModerno()) {
    return html`<${ElegirM} titulo=${w.titulo} cerrar=${cerrar} filas=${w.lista.map((f) => ({ ok: f.ok, hacer: () => elegir(f.i),
      texto: `${f.nombre} (${f.etapa})`, sub: f.ok ? `Evolves into ${f.a} (${f.a_etapa})` : f.texto }))} />`;
  }
  if (!UI.listo) return null;
  const b = { 59411: { texto: w.titulo }, 59412: { clic: cerrar } };
  for (let i = 0; i < 20; i++) {
    const f = w.lista[i];
    b[59413 + i] = f ? { mostrar: true, html: html`<div class="mascota-fila" style=${`cursor:${f.ok ? 'pointer' : 'default'};height:18px;opacity:${f.ok ? 1 : 0.5}`}
      onClick=${() => { if (f.ok) { elegir(f.i); cerrar(); } }} title=${f.ok ? `-> ${f.a} (${f.a_etapa})` : f.texto}>${f.nombre} (${f.etapa})</div>` } : { oculto: true };
  }
  return html`<${Wnd} id=${59410} clave="evo_sec" x=${Math.round(innerWidth / 2 - 130)} y=${100} z=${70} arrastrable=${true} cerrar=${cerrar} b=${b} />`;
}

// ------------------------------------------------------------------ marcos (40000)
export function MarcosWnd() {
  const l = E.mascotas.lista;
  if (!UI.listo || !l.length || E.pantalla !== 'juego') return null;
  const b = { 40000: { w: 50 * l.length } };
  for (let i = 0; i < 10; i++) {
    const x = l[i];
    b[41000 + i] = x ? { mostrar: true, html: html`<div class=${'mascota-marco' + (x.uid === E.mascotaSel ? ' sel' : '')}
        onClick=${() => { if (E.cursorExp != null) return clicExpMascota(x.uid); E.mascotaSel = x.uid; E.mascotaDetalle = true; E.mascotasPest = 'pets'; avisar(); }}
        onContextMenu=${(ev) => { ev.preventDefault(); E.mascotaSel = x.uid; menu(x.uid, ev); }}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${x.nombre}</b> Lv ${x.nivel}<div>HP ${fmt(x.hp)} / ${fmt(x.hp_max)}</div>
          <div class="tenue">${x.rareza} ${x.etapa} · ${{ 15: 'Aggro', 0: 'Support', '-1': 'Safe' }[x.ia] || ''}</div><div class="tenue">Click: details · Right click: behavior</div></div>`)}
        onMouseLeave=${() => tip(null)}>
      <img src=${iconoUI(x.retrato)} draggable="false" onError=${(ev) => { ev.target.src = iconoItem(x.icono); }} />
      <div class="mascota-vida"><div style=${`width:${Math.round((100 * x.hp) / Math.max(1, x.hp_max))}%`}></div></div>
      <span class="mascota-nv">${x.nivel}</span></div>` } : { oculto: true };
  }
  return html`<${Wnd} id=${40000} clave="mascotas_marcos" x=${284} y=${20} z=${6} b=${b} />
    <div class="mascota-todas" style=${`left:${(E.ventanas.mascotas_marcos?.x ?? 284) - 20}px;top:${(E.ventanas.mascotas_marcos?.y ?? 20) + 2}px`}
      title="Collect/release pets" onClick=${() => mandar({ t: 'mascota', uid: 0, cmd: 7 })}><img src=${iconoUI(30034)} draggable="false" /></div>`;
}

// ------------------------------------------------------------------ barras comunes (884 EXP, 885 HP, 886 MP)
function barras(x, ids) {
  return {
    [ids[0]]: { valor: x ? x.exp - x.exp_ini : 0, max: x ? Math.max(1, x.exp_sig - x.exp_ini) : 1, tip: x ? `EXP ${fmt(x.exp)} / ${fmt(x.exp_sig)}` : '' },
    [ids[1]]: { valor: x ? x.hp : 0, max: x ? x.hp_max : 1 },
    [ids[2]]: { valor: x ? x.mp : 0, max: x ? Math.max(1, x.mp_max) : 1 },
  };
}

// ------------------------------------------------------------------ formacion (43000)
function FormacionWnd() {
  if (!UI.listo || !E.formacion) return null;
  const M = E.mascotas, x = sel();
  const b = {
    43001: { texto: x ? x.nombre : '' }, 43002: { texto: x ? String(x.nivel) : '' },
    ...barras(x, [43003, 43004, 43005]),
    43006: { clic: (ev) => menu(0, ev) },
    43008: { texto: `${M.lista.length}/${M.max}` },
    43009: x ? { html: html`<img src=${iconoUI(x.retrato)} draggable="false" style="position:absolute;left:0;top:0" />`, tip: `${x.rareza} ${x.etapa}` } : {},
    43010: x ? { tip: x.rareza } : { oculto: true },
    43016: M.modo_exp === 0 ? { mostrar: true, clic: () => mandar({ t: 'mascota_modo_exp', modo: 1 }) } : { oculto: true },
    43017: M.modo_exp === 1 ? { mostrar: true, clic: () => mandar({ t: 'mascota_modo_exp', modo: 0 }) } : { oculto: true },
  };
  for (const id of [43050, 43051, 43052]) b[id] = { oculto: true };
  // la formacion (__PET_ARRAY): 61617 la casilla (soltar desde 61534, clic derecho la quita), 61643 su nombre, 61533 la
  // lista de aprendidas, 61532 el tipo de la elegida (menu 61524) y 61619..61642 el tipo de cada casilla
  const F = E.formacionPet || { activa: 0, tipos: {}, exige: {}, aprendidas: [] };
  b[61616] = { mostrar: true };
  b[61643] = { mostrar: true, texto: F.activa ? `${F.nombre}${F.estado === 2 ? ' ✓' : ''}` : '' ,
    tip: F.activa ? ['Formation incomplete', 'Formation types do not match', 'Formation configuration matched'][F.estado] : '' };
  b[61617] = { mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const f = ev.dataTransfer.getData('text/x-formacion'); if (f !== '') mandar({ t: 'formacion', poner: +f }); }}
      onContextMenu=${(ev) => { ev.preventDefault(); if (F.activa) mandar({ t: 'formacion', poner: 0 }); }}
      onMouseMove=${(ev) => { const a = F.aprendidas.find((x) => x.id === F.activa); tip(ev, a ? html`<div><b>${a.nombre}</b><div class="tip-desc"><${Letras} t=${a.desc} w=${240} /></div></div>` : 'Drop a learned formation here.'); }}
      onMouseLeave=${() => tip(null)}>
    ${F.activa ? html`<img src=${iconoUI(F.icono)} draggable="false" style="position:absolute;left:0;top:0" />` : ''}</div>` };
  b[61533] = { mostrar: true, clic: () => { E.formacionLista = !E.formacionLista; avisar(); } };
  b[61532] = x && F.activa ? { mostrar: true, clic: (ev) => { E.formacionMenu = { pos: x.pos, x: ev.clientX, y: ev.clientY }; avisar(); } } : { mostrar: true, apagado: true };
  for (let i = 0; i < 24; i++) {
    const pos = i < 12 ? i : i + 1, t = F.tipos[pos] || 1, ex = F.exige[pos];
    b[61619 + i] = F.activa && (ex || t !== 1) ? { mostrar: true, estilo: 'pointer-events:none', html: html`<div class="formacion-tipo" style=${ex && ex !== t ? 'color:#ff6060' : ex ? 'color:#ffdd01' : ''}
      title=${`${TIPO_PET[t]}${ex ? ` (needs ${TIPO_PET[ex]})` : ''}`}>${TIPO_PET[ex || t].slice(0, 4)}</div>` } : { oculto: true };
  }
  // Auto-PB (__PETEQUIP_RESIDENT, 43056 / 43057): la mascota a la que se le lanza sola la Pet Breeding mas alta (3319)
  const pb = autoPB(), pbm = pb && E.bolsa && (E.bolsa.bolsa || []).find((it) => it && it.mascota && it.mascota.uid === pb);
  b[43056] = { mostrar: true };
  b[43057] = { mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'), u = ev.dataTransfer.getData('text/x-mascota');
        const it = k !== '' && E.bolsa.bolsa[+k];
        if (it && it.mascota) ponerPB(it.mascota.uid); else if (u !== '') ponerPB(+u); }}
      onContextMenu=${(ev) => { ev.preventDefault(); ponerPB(null); }}
      onMouseMove=${(ev) => tip(ev, `When a pet placed in a breeding suit can be cast, ${pbm ? pbm.mascota.nombre : 'Pet Breeding'} will be used automatically. Can be cleared by right-clicking the mouse.`)}
      onMouseLeave=${() => tip(null)}>
    ${pbm ? html`<img src=${iconoItem(pbm.icono)} draggable="false" style="position:absolute;left:0;top:0" />` : ''}</div>` };
  for (let i = 0; i < 25; i++) {
    const p = M.lista.find((m) => m.pos === i);
    if (i === 12) {
      b[43020 + i] = { mostrar: true, html: html`<div class="mascota-celda dueno" title="You"></div>` };
      continue;
    }
    b[43020 + i] = { mostrar: true, html: html`<div class=${'mascota-celda' + (p && p.uid === E.mascotaSel ? ' sel' : '')}
        onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const s = ev.dataTransfer.getData('text/x-slot'), u = ev.dataTransfer.getData('text/x-mascota');
          if (s !== '') mandar({ t: 'mascota_sacar', k: +s, pos: i });
          else if (u !== '') { const q = M.lista.find((m) => m.uid === +u); if (q) mandar({ t: 'mascota_sacar', k: q.k, pos: i }); } }}
        onClick=${() => { if (p) { E.mascotaSel = p.uid; avisar(); } }}
        onContextMenu=${(ev) => { ev.preventDefault(); if (p) mandar({ t: 'mascota', uid: p.uid, cmd: 7 }); }}>
      ${p ? html`<img src=${iconoItem(p.icono)} draggable="true" title=${`${p.nombre} Lv ${p.nivel} (right click: collect)`}
        onDragStart=${(ev) => ev.dataTransfer.setData('text/x-mascota', String(p.uid))} />` : ''}</div>` };
  }
  return html`<${Wnd} id=${43000} clave="formacion" x=${30} y=${11} arrastrable=${true} cerrar=${() => { E.formacion = false; avisar(); }} b=${b} />`;
}

// ------------------------------------------------------------------ detalles (880)
const STATS = [[904, 'atk'], [905, 'def'], [906, 'matk'], [907, 'mdef'], [908, 'precision'], [909, 'agilidad'], [910, 'bloqueo'],
  [911, 'critico'], [912, 'estamina'], [913, 'alma'], [914, 'res_fuego'], [915, 'res_hielo'], [916, 'res_rayo'], [917, 'res_corrosion']];
function DetalleWnd() {
  const x = sel();
  if (!UI.listo || !E.mascotaDetalle || !x) return null;
  const l = E.mascotas.lista, i = l.indexOf(x);
  const b = {
    881: { valorEdit: E.mascotaNombre ?? x.nombre, onInput: (ev) => { E.mascotaNombre = ev.target.value.slice(0, 12); },
      onKeyDown: (ev) => { if (ev.key === 'Enter') { mandar({ t: 'mascota_nombre', uid: x.uid, nombre: E.mascotaNombre ?? x.nombre }); E.mascotaNombre = null; ev.target.blur(); } } },
    882: { clic: (ev) => menu(x.uid, ev), tip: { 15: 'Aggro', 0: 'Support', '-1': 'Safe' }[x.ia] },
    883: { texto: String(x.nivel) },
    ...barras(x, [884, 885, 886]),
    887: { html: html`<img src=${iconoUI(x.retrato)} draggable="false" style="position:absolute;left:0;top:0" />` },
    923: { valor: Math.min(100, x.sac), max: 100, texto: `${x.sac} / 100`, tip: `Satiety ${x.sac} / 100` },
    924: { valor: x.ini, max: 100, texto: `${x.ini} / 100`, tip: `Closeness ${x.ini} / 100` },
    // la gema de EXP (42023 / UpdateData 73): 925 "Experience gems accumulate experience %d / %d" (938) o 2277 sin gema;
    // 926 la saca (confirmacion 938 -> petcommand(3))
    925: x.gema ? { valor: x.gema.exp, max: Math.max(1, x.gema.cap), tip: `Experience gems accumulate experience ${fmt(x.gema.exp)} / ${fmt(x.gema.cap)}` }
      : { valor: 0, max: 1, tip: 'Equipping your pet with experience gems allows the experience gained by your pet to be accumulated into the gems, and then extracted and used!' },
    926: x.gema ? { clic: () => { E.gemaSacar = x.uid; avisar(); } } : { apagado: true },
    42023: x.gema ? { html: html`<img src=${iconoItem(x.gema.icono)} draggable="false" style="position:absolute;left:0;top:0" />`,
      tip: `+${x.gema.pct}% experience stored · ${fmt(x.gema.exp)} / ${fmt(x.gema.cap)}` } : { oculto: true },
    61644: { oculto: true }, 68125: { clic: () => abrirSecretos(x.uid) },
    42028: { tip: `${x.rareza} ${x.etapa} · Potential ${x.pot}${x.fus ? ` · Number of fusions: ${x.fus}/${x.fus_max}` : ''}` },
    42030: { clic: () => { if (l.length) { E.mascotaSel = l[(i + l.length - 1) % l.length].uid; avisar(); } } },
    42031: { clic: () => { if (l.length) { E.mascotaSel = l[(i + 1) % l.length].uid; avisar(); } } },
  };
  for (const [id, k] of STATS) b[id] = { texto: fmt(x.stats[k]) };
  for (let s = 0; s < 4; s++) {
    const sk = x.skills[s];
    b[919 + s] = sk ? { html: html`<img src=${iconoSkill(sk.icono)} draggable="false" style=${`position:absolute;left:0;top:0;width:36px;height:36px;${sk.on ? '' : 'filter:grayscale(1)'}`}
      onMouseMove=${(ev) => tip(ev, sk.nombre)} onMouseLeave=${() => tip(null)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />` } : {};
    b[42024 + s] = sk ? { check: sk.on, clic: () => mandar({ t: 'mascota', uid: x.uid, cmd: 8 + s }) } : { oculto: true };
  }
  // las estrellas de "Magnitude" (42040..42049) y las 42055..42057 no se usan aca
  for (let s = 0; s < 10; s++) b[42040 + s] = { oculto: true };
  for (const id of [42055, 42056, 42057]) b[id] = { oculto: true };
  const v = E.ventanas.mascota_detalle || {};
  return html`<${Wnd} id=${880} clave="mascota_detalle" x=${30} y=${11} arrastrable=${true}
    cerrar=${() => { E.mascotaDetalle = false; avisar(); }} b=${b} />
  ${E.gemaSacar ? html`<${Wnd} id=${938} clave="mascota_938" x=${(v.x ?? 30) + 40} y=${(v.y ?? 11) + 160} z=${(v.z ?? 10) + 3} b=${{
    940: { clic: () => { mandar({ t: 'mascota', uid: E.gemaSacar, cmd: 3 }); E.gemaSacar = null; avisar(); } },
    941: { clic: () => { E.gemaSacar = null; avisar(); } } }} />` : ''}`;
}

// ------------------------------------------------------------------ comida (58600) y revivir (2963)
function ListaMascotas({ filas, elegida, elegir, col }) {
  return html`<div class="mascota-lista">${filas.map((f) => html`<div class=${'mascota-fila' + (elegida === f.uid ? ' sel' : '')} onClick=${() => elegir(f.uid)}>
    <img src=${iconoItem(f.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />
    <div><${Letras} t=${`${f.nombre}  Lv ${f.nivel}`} w=${150} hh=${16} /><${Letras} t=${col(f)} col=${color(103)} w=${180} hh=${16} /></div></div>`)}
    ${!filas.length ? html`<div class="tenue" style="padding:6px">Nothing here.</div>` : ''}</div>`;
}
// en la interfaz moderna: la lista con la barra de saciedad / intimidad, el costo y los dos botones
function ListaM({ w, barra, etiqueta, boton, todos, hacer, total }) {
  const elegida = w.lista.find((f) => f.uid === w.sel);
  return html`<div class="pv">
    <div class="pv-lista">${w.lista.map((f) => html`<button class=${'pv-fila' + (w.sel === f.uid ? ' sel' : '')} onClick=${() => { w.sel = f.uid; avisar(); }}>
        <img src=${f.retrato ? iconoUI(f.retrato) : iconoItem(f.icono)} onError=${(ev) => { if (ev.target.dataset.f) { ev.target.style.visibility = 'hidden'; return; } ev.target.dataset.f = 1; ev.target.src = iconoItem(f.icono); }} />
        <div class="pv-cuerpo"><b>${f.nombre}</b><small>Lv ${f.nivel}</small>
          <div class="pv-barra"><i style=${`width:${Math.max(0, Math.min(100, barra(f)))}%`}></i><span>${etiqueta(f)}</span></div></div>
        <span class="pv-costo">${fmt(f.costo)}</span></button>`)}
      ${!w.lista.length ? html`<div class="mm-nada">Nothing here.</div>` : ''}</div>
    <div class="sm-pie"><span class="tenue chico-txt">Silver: <b>${fmt(E.barras.oro ?? (E.bolsa && E.bolsa.oro))}</b></span><span class="espacio"></span>
      <button class="secundario" disabled=${!w.lista.length} onClick=${() => hacer(w.lista, true)}>${todos} (${fmt(total)})</button>
      <button class="principal" disabled=${!elegida} onClick=${() => hacer([elegida])}>${boton}</button></div></div>`;
}

function ComidaWnd() {
  const w = E.mascotaComida;
  if (!w) return null;
  const cerrar = () => { E.mascotaComida = null; mandar({ t: 'mascota_alimentar', cerrar: true }); avisar(); };
  const total = w.lista.reduce((s, f) => s + f.costo, 0);
  if (esModerno()) {
    return html`<${Ventana} id="mascota_comida_m" titulo="Feed pets" ancho=${380} x0=${innerWidth / 2 - 190} y0=${90} cerrar=${cerrar}>
      <${ListaM} w=${w} barra=${(f) => f.sac} etiqueta=${(f) => `Satiety ${f.sac} / 100`} boton="Feed" todos="Feed all" total=${total}
        hacer=${(fs, todas) => mandar({ t: 'mascota_alimentar', uid: todas ? 0 : fs[0].uid })} /></${Ventana}>`;
  }
  if (!UI.listo) return null;
  return html`<${Wnd} id=${58600} clave="mascota_comida" x=${Math.round(innerWidth / 2 - 140)} y=${80} arrastrable=${true} cerrar=${cerrar} b=${{
    58601: { html: html`<${ListaMascotas} filas=${w.lista} elegida=${w.sel} elegir=${(u) => { w.sel = u; avisar(); }}
      col=${(f) => `Satiety ${f.sac} / 100 · ${fmt(f.costo)} silver`} />` },
    58606: { oculto: true }, 58603: { oculto: true },
    58602: { texto: fmt(E.barras.oro ?? (E.bolsa && E.bolsa.oro)) },
    58604: w.sel ? { clic: () => mandar({ t: 'mascota_alimentar', uid: w.sel }) } : { apagado: true },
    58605: w.lista.length ? { clic: () => mandar({ t: 'mascota_alimentar', uid: 0 }), tip: `Feed all pets (${fmt(total)} silver)` } : { apagado: true },
  }} />`;
}
function RevivirWnd() {
  const w = E.mascotaRevivir;
  if (!w) return null;
  const cerrar = () => { E.mascotaRevivir = null; mandar({ t: 'mascota_revivir', cerrar: true }); avisar(); };
  const pedir = (filas) => {
    const ks = filas.map((f) => f.k);
    if (!filas.some((f) => f.ini < 40)) return mandar({ t: 'mascota_revivir', ks });
    if (esModerno()) {
      E.confirmar = { titulo: 'Pet resurrection', si: 'Revive', hacer: () => mandar({ t: 'mascota_revivir', ks }),
        texto: "When the pet's intimacy is lower than 40, the pet will have a chance to escape after resurrection. Are you sure you want to revive it?" };
      return avisar();
    }
    w.confirma = ks; avisar();
  };
  if (esModerno()) {
    return html`<${Ventana} id="mascota_revivir_m" titulo="Pet resurrection" ancho=${380} x0=${innerWidth / 2 - 190} y0=${90} cerrar=${cerrar}>
      <${ListaM} w=${w} barra=${(f) => f.ini} etiqueta=${(f) => `Closeness ${f.ini} / 100`} boton="Revive" todos="Revive all"
        total=${w.lista.reduce((s, f) => s + f.costo, 0)} hacer=${pedir} /></${Ventana}>`;
  }
  if (!UI.listo) return null;
  const elegida = w.lista.find((f) => f.uid === w.sel);
  const v = E.ventanas.mascota_revivir || {};
  return html`<${Wnd} id=${2963} clave="mascota_revivir" x=${Math.round(innerWidth / 2 - 140)} y=${80} arrastrable=${true} cerrar=${cerrar} b=${{
    2964: { html: html`<${ListaMascotas} filas=${w.lista} elegida=${w.sel} elegir=${(u) => { w.sel = u; avisar(); }}
      col=${(f) => `Closeness ${f.ini} / 100 · ${fmt(f.costo)} silver`} />` },
    2965: { oculto: true }, 2967: { oculto: true },
    2966: { texto: fmt(E.barras.oro ?? (E.bolsa && E.bolsa.oro)) },
    2968: elegida ? { clic: () => pedir([elegida]) } : { apagado: true },
    2969: w.lista.length ? { clic: () => pedir(w.lista) } : { apagado: true },
  }} />
  ${w.confirma ? html`<${Wnd} id=${943} clave="mascota_943" x=${(v.x ?? 400) + 50} y=${(v.y ?? 80) + 180} z=${(v.z ?? 10) + 3} b=${{
    945: { clic: () => { mandar({ t: 'mascota_revivir', ks: w.confirma }); w.confirma = null; avisar(); } },
    946: { clic: () => { w.confirma = null; avisar(); } } }} />` : ''}`;
}

export function MascotasWnds() {
  if (esModerno()) return html`<${MarcosM} clicExp=${clicExpMascota} /><${MascotasM} /><${ComidaWnd} /><${RevivirWnd} /><${Menu} /><${ExpPropiaWnd} /><${SopaWnd} /><${MantecaWnd} /><${EvoSecWnd} />`;
  return html`<${MarcosWnd} /><${FormacionWnd} /><${DetalleWnd} /><${ComidaWnd} /><${RevivirWnd} /><${Menu} /><${ExpPropiaWnd} /><${SopaWnd} /><${MantecaWnd} /><${EvoSecWnd} /><${FormacionListaWnd} /><${FormacionMenu} />`;
}

// el tooltip de una mascota en la mochila (string 605: Prototype, Level, Potential, HP, Satisfaction, Intimacy)
export function tipMascota(m) {
  if (!m) return '';
  return html`<div class="tip-desc"><div>${m.nombre} <span class="tenue">(${m.forma})</span></div>
    <div>Prototype: ${m.rareza} ${m.etapa}</div><div>Level: ${m.nivel} Potential: ${m.pot}</div>
    <div class=${m.hp > 0 ? '' : 'malo'}>${m.hp > 0 ? `HP: ${fmt(m.hp)}` : 'The pet has died.'}</div>
    <div>Satisfaction: ${m.sac} / 100 · Intimacy: ${m.ini} / 100</div>
    ${m.renac ? html`<div>Reincarnations: ${m.renac}/10</div>` : ''}
    ${m.renac_en ? html`<div style="color:#ffdd01">(Pet is being reincarnated…)</div>` : ''}
    ${m.fus ? html`<div>Number of fusions: ${m.fus}/${m.fus_max}</div>` : ''}
    ${m.gema ? html`<div style="color:#5dff5d">Experience gems accumulate experience ${fmt(m.gema.exp)} / ${fmt(m.gema.cap)}</div>` : ''}</div>`;
}
