// Las mascotas en la interfaz moderna: una sola ventana con dos pestañas.
// - Pets: a la izquierda las sacadas (retrato, vida) y las que esperan en la mochila (clic = sacarla en la primera casilla
//   libre alrededor del dueño); a la derecha la elegida: nombre (se edita), rareza / etapa / potencial / fusiones, las
//   barras (EXP, HP, MP, saciedad, intimidad), el comportamiento (Aggro / Support / Safe = cmd 1 / 0 / 2), los stats,
//   los cuatro skills con su interruptor (cmd 8..11), la gema de EXP (cmd 3) y los secretos.
// - Formation: la rejilla de 5 x 5 (la 12 es el dueño) donde se sueltan o mueven las mascotas, la formacion aprendida
//   puesta (con el tipo que pide cada casilla), la lista de formaciones aprendidas, el modo de la EXP y el Auto-PB.
// Los mensajes son los mismos que la ventana clasica (mascotas.js): 'mascota', 'mascota_sacar', 'mascota_nombre',
// 'mascota_modo_exp', 'formacion'.
import { h } from 'preact';
import htm from 'htm';
import { useState } from 'preact/hooks';
import { E, avisar } from './state.js';
import { mandar } from './network.js';
import { iconoUI, iconoItem, iconoSkill } from './graphics.js';
import { tip, Ventana } from './ui.js';
import { sel, TIPO_PET, autoPB, ponerPB } from './mascotas.js';
import { abrirSecretos } from './mascotas2.js';

const html = htm.bind(h);
const fmt = (n) => Math.round(Number(n || 0)).toLocaleString('en-US');
const limpio = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').replace(/\\n/g, '\n');
const IA = [[1, 15, 'Aggro', 'Attacks every enemy nearby'], [0, 0, 'Support', 'Fights what you fight'], [2, -1, 'Safe', 'Never fights']];
// el orden en que se llenan las casillas al sacar con un clic: primero las que tocan al dueño
const ORDEN = [11, 13, 7, 17, 6, 8, 16, 18, 10, 14, 2, 22, 5, 9, 15, 19, 1, 3, 21, 23, 0, 4, 20, 24];
const STATS = [['atk', 'Attack'], ['def', 'Defense'], ['matk', 'Magic attack'], ['mdef', 'Magic defense'], ['precision', 'Accuracy'],
  ['agilidad', 'Agility'], ['bloqueo', 'Block'], ['critico', 'Critical'], ['estamina', 'Stamina'], ['alma', 'Soul'],
  ['res_fuego', 'Fire res.'], ['res_hielo', 'Ice res.'], ['res_rayo', 'Thunder res.'], ['res_corrosion', 'Corrosion res.']];

function cerrar() { E.formacion = false; E.mascotaDetalle = false; avisar(); }
const elegir = (uid) => { E.mascotaSel = uid; E.mascotaNombre = null; avisar(); };
// las de la mochila: las que ya salieron alguna vez traen su resumen; las nuevas (huevos) solo la marca
const enMochila = () => (E.bolsa && E.bolsa.bolsa || []).map((it, k) => (it && (it.mascota || it.mascota_nueva)
  ? { ...it, k, mascota: it.mascota || { uid: -1 - k, nombre: it.nombre, nivel: 1, hp: 1, nueva: true } } : null)).filter(Boolean)
  .filter((it) => !E.mascotas.lista.some((m) => m.uid === it.mascota.uid));
function sacar(k, pos) {
  if (pos == null) pos = ORDEN.find((i) => !E.mascotas.lista.some((m) => m.pos === i));
  if (pos != null) mandar({ t: 'mascota_sacar', k, pos });
}

function Barra({ cls, v, max, txt, ayuda }) {
  const p = Math.max(0, Math.min(100, (100 * (v || 0)) / Math.max(1, max || 0)));
  return html`<div class=${'pm-barra ' + cls} onMouseMove=${ayuda ? (ev) => tip(ev, ayuda) : null} onMouseLeave=${() => tip(null)}>
    <i style=${`width:${p}%`}></i><span>${txt}</span></div>`;
}

function Retrato({ x, chico }) {
  return html`<div class=${'pm-retrato' + (chico ? ' chico' : '')}><img src=${iconoUI(x.retrato)} draggable="false"
    onError=${(ev) => { ev.target.onerror = null; ev.target.src = iconoItem(x.icono); }} /></div>`;
}

// ------------------------------------------------------------------ Pets
function Lista() {
  const l = E.mascotas.lista, bolsa = enMochila(), x = sel();
  return html`<div class="pm-lista">
    <div class="pm-tit"><span>Summoned</span><b>${l.length} / ${E.mascotas.max}</b></div>
    ${l.map((m) => html`<div key=${m.uid} class=${'pm-fila' + (x && m.uid === x.uid ? ' sel' : '') + (m.hp <= 0 ? ' muerta' : '')} onClick=${() => elegir(m.uid)}
        onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'mascota', uid: m.uid, cmd: 7 }); }}
        title="Right click: send it back to the backpack">
      <${Retrato} x=${m} chico=${true} />
      <div class="pm-fila-txt"><b>${m.nombre}</b><span>Lv ${m.nivel} · ${m.rareza}</span>
        <div class="pm-mini"><i style=${`width:${Math.round((100 * m.hp) / Math.max(1, m.hp_max))}%`}></i></div></div></div>`)}
    ${!l.length ? html`<div class="tenue pm-vacio">No pet is out. Click one below, or drop it on the formation grid.</div>` : ''}
    <div class="pm-tit"><span>In the backpack</span><b>${bolsa.length}</b></div>
    ${bolsa.map((it) => html`<div key=${'b' + it.k} class=${'pm-fila bolsa' + (it.mascota.hp > 0 ? '' : ' muerta')}
        onClick=${() => (it.mascota.hp > 0 ? sacar(it.k) : null)}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${it.mascota.nombre}</b> Lv ${it.mascota.nivel}<div class="tenue">${it.mascota.hp > 0 ? 'Click to summon it.' : 'This pet has died: revive it first.'}</div></div>`)}
        onMouseLeave=${() => tip(null)}>
      <div class="pm-retrato chico"><img src=${iconoItem(it.icono)} draggable="false" onError=${(ev) => { ev.target.replaceWith(Object.assign(document.createElement('span'), { textContent: '🥚' })); }} /></div>
      <div class="pm-fila-txt"><b>${it.mascota.nombre}</b><span>${it.mascota.nueva ? 'Never summoned' : `Lv ${it.mascota.nivel}`}${it.mascota.hp > 0 ? '' : ' · dead'}</span></div>
      ${it.mascota.hp > 0 ? html`<span class="pm-sacar">Summon</span>` : ''}</div>`)}
    ${!bolsa.length ? html`<div class="tenue pm-vacio">No other pets in the backpack.</div>` : ''}
    ${l.length ? html`<button class="secundario chico pm-todas" onClick=${() => mandar({ t: 'mascota', uid: 0, cmd: 7 })}>Recall all</button>` : ''}
  </div>`;
}

function Ficha() {
  const x = sel();
  const [gema, setGema] = useState(false);
  if (!x) return html`<div class="pm-ficha pm-nada"><div>🐾</div><div>Summon a pet to see its details.</div></div>`;
  const nombre = E.mascotaNombre ?? x.nombre;
  const guardar = () => { if (nombre.trim() && nombre !== x.nombre) mandar({ t: 'mascota_nombre', uid: x.uid, nombre: nombre.trim() }); E.mascotaNombre = null; avisar(); };
  const ia = IA.find((a) => a[1] === x.ia) || IA[1];
  return html`<div class="pm-ficha">
    <div class="pm-cab"><${Retrato} x=${x} />
      <div class="pm-cab-txt">
        <input class="pm-nombre" maxLength="12" value=${nombre} title="Rename your pet"
          onInput=${(ev) => { E.mascotaNombre = ev.target.value.slice(0, 12); avisar(); }} onBlur=${guardar}
          onKeyDown=${(ev) => { ev.stopPropagation(); if (ev.key === 'Enter') ev.target.blur(); else if (ev.key === 'Escape') { E.mascotaNombre = null; ev.target.blur(); } }} />
        <div class="fm-sub"><span class="fm-chip">Lv ${x.nivel}</span><span>${x.rareza} ${x.etapa}</span></div>
        <div class="pm-chips"><span title="Potential: how far the pet can grow">Potential <b>${x.pot}</b></span>
          ${x.fus_max ? html`<span>Fusions <b>${x.fus}/${x.fus_max}</b></span>` : ''}
          ${x.renac ? html`<span>Reincarnations <b>${x.renac}/10</b></span>` : ''}
          ${x.evo ? html`<span title="Level at which it can evolve">Evolves at <b>Lv ${x.evo}</b></span>` : ''}</div>
      </div></div>
    <div class="pm-barras">
      <${Barra} cls="exp" v=${x.exp - x.exp_ini} max=${x.exp_sig - x.exp_ini} txt=${`EXP ${(100 * (x.exp - x.exp_ini) / Math.max(1, x.exp_sig - x.exp_ini)).toFixed(1)}%`} ayuda=${`EXP ${fmt(x.exp)} / ${fmt(x.exp_sig)}`} />
      <${Barra} cls="hp" v=${x.hp} max=${x.hp_max} txt=${`HP ${fmt(x.hp)} / ${fmt(x.hp_max)}`} />
      <${Barra} cls="mp" v=${x.mp} max=${x.mp_max} txt=${`MP ${fmt(x.mp)} / ${fmt(x.mp_max)}`} />
      <${Barra} cls="sac" v=${x.sac} max=${100} txt=${`Satiety ${x.sac}`} ayuda="A hungry pet loses closeness. Feed it with pet food or at the pet keeper." />
      <${Barra} cls="ini" v=${x.ini} max=${100} txt=${`Closeness ${x.ini}`} ayuda="Closeness drops when the pet dies or starves; under 40 reviving it costs more." />
    </div>
    <div class="pm-ia"><span class="tenue">Behaviour</span>
      <div class="seg">${IA.map(([cmd, v, n, d]) => html`<button class=${v === ia[1] ? 'activo' : 'secundario'} title=${d}
        onClick=${() => mandar({ t: 'mascota', uid: x.uid, cmd })}>${n}</button>`)}</div></div>
    <div class="pm-stats">${STATS.map(([k, n]) => html`<div class="fm-stat"><span>${n}</span><b>${fmt(x.stats[k])}</b></div>`)}</div>
    <div class="pm-skills"><span class="tenue">Skills</span>
      ${[0, 1, 2, 3].map((s) => { const sk = x.skills[s];
        return sk ? html`<button class=${'pm-skill' + (sk.on ? ' on' : '')} onClick=${() => mandar({ t: 'mascota', uid: x.uid, cmd: 8 + s })}
            onMouseMove=${(ev) => tip(ev, html`<div><b>${sk.nombre}</b><div class="tenue">${sk.on ? 'On' : 'Off'} · click to switch</div></div>`)} onMouseLeave=${() => tip(null)}>
          <img src=${iconoSkill(sk.icono)} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} /></button>`
          : html`<span class="pm-skill vacio"></span>`; })}</div>
    <div class="pm-pie">
      ${x.gema ? html`<div class="pm-gema"><img src=${iconoItem(x.gema.icono)} />
          <div><b>EXP gem +${x.gema.pct}%</b><div class="pm-mini"><i style=${`width:${Math.min(100, (100 * x.gema.exp) / Math.max(1, x.gema.cap))}%`}></i></div>
            <span class="tenue">${fmt(x.gema.exp)} / ${fmt(x.gema.cap)}</span></div>
          ${gema ? html`<button class="principal chico" onClick=${() => { mandar({ t: 'mascota', uid: x.uid, cmd: 3 }); setGema(false); }}>Take it out</button>
            <button class="secundario chico" onClick=${() => setGema(false)}>No</button>`
            : html`<button class="secundario chico" onClick=${() => setGema(true)}>Extract</button>`}</div>`
        : html`<span class="tenue chico-txt">No EXP gem: equip one to store the EXP this pet earns.</span>`}
      <span class="espacio"></span>
      <button class="secundario chico" onClick=${() => abrirSecretos(x.uid)}>Secrets…</button>
    </div>
  </div>`;
}

// ------------------------------------------------------------------ Formation
function Rejilla() {
  const M = E.mascotas, x = sel();
  const F = E.formacionPet || { activa: 0, tipos: {}, exige: {}, aprendidas: [] };
  const [sobre, setSobre] = useState(-1);
  return html`<div class="pm-rejilla">${Array.from({ length: 25 }, (_, i) => {
    if (i === 12) return html`<div class="pm-celda dueno" title="You">You</div>`;
    const p = M.lista.find((m) => m.pos === i), t = F.tipos[i] || 1, ex = F.exige[i];
    const caso = F.activa && ex ? (ex === t ? 'ok' : 'mal') : '';
    return html`<div key=${i} class=${'pm-celda' + (p && x && p.uid === x.uid ? ' sel' : '') + (sobre === i ? ' sobre' : '') + (caso ? ' ' + caso : '')}
        onDragOver=${(ev) => { ev.preventDefault(); if (sobre !== i) setSobre(i); }} onDragLeave=${() => setSobre(-1)}
        onDrop=${(ev) => { ev.preventDefault(); setSobre(-1); const s = ev.dataTransfer.getData('text/x-slot'), u = ev.dataTransfer.getData('text/x-mascota');
          if (s !== '') sacar(+s, i); else if (u !== '') { const q = M.lista.find((m) => m.uid === +u); if (q) sacar(q.k, i); } }}
        onClick=${() => { if (p) elegir(p.uid); }}
        onContextMenu=${(ev) => { ev.preventDefault(); if (p) mandar({ t: 'mascota', uid: p.uid, cmd: 7 }); }}>
      ${p ? html`<img src=${iconoUI(p.retrato)} onError=${(ev) => { ev.target.onerror = null; ev.target.src = iconoItem(p.icono); }} draggable="true" onDragStart=${(ev) => ev.dataTransfer.setData('text/x-mascota', String(p.uid))}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${p.nombre}</b> Lv ${p.nivel}<div>Type: ${TIPO_PET[t]}</div><div class="tenue">Drag to move · right click: recall</div></div>`)}
        onMouseLeave=${() => tip(null)} />` : ''}
      ${F.activa && ex ? html`<span class="pm-tipo">${TIPO_PET[ex].slice(0, 4)}</span>` : ''}</div>`;
  })}</div>`;
}

function Formacion() {
  const M = E.mascotas, x = sel();
  const F = E.formacionPet || { activa: 0, tipos: {}, exige: {}, aprendidas: [] };
  const act = F.aprendidas.find((a) => a.id === F.activa);
  const pb = autoPB(), pbm = pb && (E.bolsa && E.bolsa.bolsa || []).find((it) => it && it.mascota && it.mascota.uid === pb);
  const ESTADO = ['Incomplete: fill every marked square', 'Types do not match', 'Formation active ✓'];
  return html`<div class="pm-form">
    <div class="pm-form-izq">
      <${Rejilla} />
      <div class="tenue chico-txt">Drop a pet from your backpack on a square, drag it to move it, right click to recall it.</div>
    </div>
    <div class="pm-form-der">
      <section><h5>Formation</h5>
        ${act ? html`<div class="pm-activa"><img src=${iconoUI(act.icono)} /><div><b>${act.nombre}</b>
            <div class=${F.estado === 2 ? 'bueno' : 'tenue'}>${ESTADO[F.estado] || ''}</div></div>
            <button class="secundario chico" onClick=${() => mandar({ t: 'formacion', poner: 0 })}>Remove</button></div>
          <div class="pm-desc">${limpio(act.desc)}</div>`
          : html`<div class="tenue">No formation set. ${F.aprendidas.length ? 'Pick one you learned:' : 'Formations are learned from formation scrolls.'}</div>`}
        <div class="pm-aprendidas">${F.aprendidas.map((a) => html`<button key=${a.id} class=${'pm-apr' + (a.id === F.activa ? ' activa' : '')}
            onClick=${() => mandar({ t: 'formacion', poner: a.id })}
            onMouseMove=${(ev) => tip(ev, html`<div><b>${a.nombre}</b><div class="tip-desc" style="white-space:pre-line">${limpio(a.desc)}</div></div>`)} onMouseLeave=${() => tip(null)}>
          <img src=${iconoUI(a.icono)} /></button>`)}</div>
        ${act && x ? html`<div class="pm-tipo-sel"><span class="tenue">${x.nombre}'s type</span>
          <select value=${F.tipos[x.pos] || 1} onChange=${(ev) => mandar({ t: 'formacion', pos: x.pos, bit: +ev.target.value })}>
            ${Object.entries(TIPO_PET).map(([b, n]) => html`<option value=${b}>${n}</option>`)}</select></div>` : ''}
      </section>
      <section><h5>Experience</h5>
        <div class="seg"><button class=${M.modo_exp === 0 ? 'activo' : 'secundario'} onClick=${() => mandar({ t: 'mascota_modo_exp', modo: 0 })}
            title="Each pet keeps the EXP it earns">Exclusive</button>
          <button class=${M.modo_exp === 1 ? 'activo' : 'secundario'} onClick=${() => mandar({ t: 'mascota_modo_exp', modo: 1 })}
            title="EXP is shared among the pets that are out">Shared</button></div></section>
      <section><h5>Auto Pet Breeding</h5>
        <div class="pm-pb" onDragOver=${(ev) => ev.preventDefault()}
          onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'), u = ev.dataTransfer.getData('text/x-mascota');
            const it = k !== '' && E.bolsa.bolsa[+k]; if (it && it.mascota) ponerPB(it.mascota.uid); else if (u !== '') ponerPB(+u); }}>
          ${pbm ? html`<img src=${iconoItem(pbm.icono)} /><span>${pbm.mascota.nombre}</span>
            <button class="secundario chico" onClick=${() => ponerPB(null)}>Clear</button>`
            : html`<span class="tenue">${x ? html`Drop a pet here, or <button class="secundario chico" onClick=${() => ponerPB(x.uid)}>Use ${x.nombre}</button>` : 'Drop a pet here.'} Your highest Pet Breeding is cast on it whenever it is ready.</span>`}
        </div></section>
    </div>
  </div>`;
}

export function MascotasM() {
  if (!E.formacion && !E.mascotaDetalle) return null;
  const pest = E.mascotasPest || 'pets';
  const ir = (p) => { E.mascotasPest = p; avisar(); };
  return html`<${Ventana} id="mascotas_m" clase="pets" titulo="Pets" ancho=${660} x0=${30} y0=${150} cerrar=${cerrar}>
    <div class="m-pestanas"><button class=${pest === 'pets' ? 'activa' : ''} onClick=${() => ir('pets')}>Pets</button>
      <button class=${pest === 'form' ? 'activa' : ''} onClick=${() => ir('form')}>Formation</button></div>
    ${pest === 'pets' ? html`<div class="pm"><${Lista} /><${Ficha} /></div>` : html`<${Formacion} />`}
  </${Ventana}>`;
}

// ------------------------------------------------------------------ los retratos bajo la ficha del HUD
// Uno por mascota sacada, con un anillo de vida: clic abre sus detalles, clic derecho la retira; un clic con una gema
// llena o una esencia en el cursor se la da (lo mismo que los marcos 40000).
export function MarcosM({ clicExp }) {
  const l = E.mascotas.lista;
  if (!l.length || E.pantalla !== 'juego') return null;
  return html`<div class="pm-marcos">${l.map((x) => {
    const p = Math.max(0, Math.min(1, x.hp / Math.max(1, x.hp_max)));
    return html`<div key=${x.uid} class=${'pm-marco' + (x.uid === E.mascotaSel && (E.mascotaDetalle || E.formacion) ? ' sel' : '') + (x.hp <= 0 ? ' muerta' : '')}
        style=${`--p:${p * 360}deg;--c:${p > 0.5 ? '#4ade80' : p > 0.25 ? '#facc15' : '#f87171'}`}
        onClick=${() => { if (E.cursorExp != null) return clicExp(x.uid); E.mascotaSel = x.uid; E.mascotaDetalle = true; E.mascotasPest = 'pets'; avisar(); }}
        onContextMenu=${(ev) => { ev.preventDefault(); mandar({ t: 'mascota', uid: x.uid, cmd: 7 }); }}
        onMouseMove=${(ev) => tip(ev, html`<div><b>${x.nombre}</b> Lv ${x.nivel}<div>HP ${fmt(x.hp)} / ${fmt(x.hp_max)}</div>
          <div class="tenue">${(IA.find((a) => a[1] === x.ia) || IA[1])[2]} · click: details · right click: recall</div></div>`)}
        onMouseLeave=${() => tip(null)}>
      <img src=${iconoUI(x.retrato)} draggable="false" onError=${(ev) => { ev.target.onerror = null; ev.target.src = iconoItem(x.icono); }} />
      <span>${x.nivel}</span></div>`;
  })}</div>`;
}
