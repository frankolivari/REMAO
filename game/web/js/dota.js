// El DotA (dota.py; docs/research/DOTA.md): el lobby (65250 "DotA lobby" + 65201 "Start a new game" + 65350 la sala),
// la eleccion del heroe (65400), la barra del heroe (32500: retrato, nivel, EXP, las 4 habilidades F1-F4 con su +,
// las 6 casillas 1-6, el oro, el KP y los refuerzos 65490), la tienda (34100: comprar, vender, recetas) y el
// resultado (65450). Teclas en la partida: Q W E R / F1-F4 las habilidades, 1-6 los objetos.
import { h } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Ventana, tip, Texto } from './ui.js';
import { iconoItem, animarRetrato } from './graphics.js';
import { iconoHab } from './skills.js';
import { bajoRaton, casillaRaton } from './scene.js';

const html = htm.bind(h);
const fmt = (n) => Math.round(n || 0).toLocaleString('en-US');
const TIPO = { agi: 'Agility', con: 'Constitution', mnd: 'Mind' };
const TIPO_C = { agi: '#7be37b', con: '#ff8a6b', mnd: '#79b8ff' };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const TECLAS_SKILL = ['Q', 'W', 'E', 'R'];

E.dotaLobby = null;     // la lista y la sala propia
E.dotaCrear = null;     // el formulario de "New match"
E.dotaElegir = null;
E.dotaHeroeSel = null;
E.dotaFiltro = '';
E.dotaEst = null;
E.dotaTienda = null;
E.dotaFin = null;
E.dotaRef = false;      // la ventana de refuerzos

al('dota_lobby', (m) => { E.dotaLobby = m; });
al('dota_elegir', (m) => {
  if (m.nada) { E.dotaElegir = null; return; }
  E.dotaElegir = m; E.dotaLobby = null;
  if (E.dotaHeroeSel == null) E.dotaHeroeSel = m.mio || (m.heroes[0] && m.heroes[0].id);
});
al('dota_estado', (m) => {
  if (m.nada) { E.dotaEst = null; E.dotaTienda = null; E.dotaRef = false; return; }
  E.dotaEst = { ...m, recibido: performance.now() };
});
al('dota_reloj', (m) => { if (E.dotaEst) Object.assign(E.dotaEst, { oro: m.oro, kp: m.kp, tiempo: m.tiempo, st: m.st, marcador: m.marcador, moral: m.moral,
  cdsReloj: m.cds, cdsT: performance.now(), quedan: m.quedan }); });
al('dota_exp', (m) => { if (E.dotaEst) Object.assign(E.dotaEst, m); });
al('dota_tienda', (m) => { E.dotaTienda = m; });
al('dota_fin', (m) => { E.dotaFin = { ...m, hasta: Date.now() + (m.volver || 20) * 1000 }; E.dotaTienda = null; E.dotaRef = false; });
al('dota_fin_cerrar', () => { E.dotaFin = null; });
al('dota_oro', (m) => { if (m.n > 0) aviso(`+${fmt(m.n)} gold (${m.motivo})`, 'botin'); });
al('mapa', (m) => { if (m.id !== 154) { E.dotaTienda = null; E.dotaRef = false; } });

// ------------------------------------------------------------------ el lobby
const REGLAS = html`<div class="dt-reglas">
  <h5>How DotA works</h5>
  <ul>
    <li>Two teams of up to 5 heroes fight on the DotA map. <b>Destroy the enemy headquarters</b> to win; after 2 hours the match is a draw.</li>
    <li>Everyone picks a <b>hero</b>. Your own level, skills and equipment do not count: only your hero's.</li>
    <li>Soldiers march down the three lanes from the barracks. Towers guard each lane and your fountain heals you at your base.</li>
    <li>Earn <b>gold</b> over time and by defeating soldiers, monsters, towers and heroes. Spend it at the merchants on your 6 item slots.</li>
    <li>Your hero levels up to 20. Each level gives a skill point: learn skills with the <b>+</b> buttons.</li>
    <li>Keys: <b>Q W E R</b> (or F1–F4) use your skills, <b>1–6</b> use your items.</li>
    <li>Everyone gets EXP and Medals of Honor at the end. After a match you must wait 1 hour to play again (2 hours if you leave early). Practice matches give no rewards.</li>
  </ul></div>`;

function Sala({ s, yo, host }) {
  const fila = (t) => (x) => html`<div class="dt-jug">
    <span class="dt-jug-n">${x.host ? html`<b title="Host">★</b> ` : ''}${x.nombre}</span>
    <span class="tenue">Lv ${x.nivel} · ${x.clase}</span>
    ${host && x.pid !== yo ? html`<button class="dt-x" title="Remove from the match" onClick=${() => mandar({ t: 'dota', a: 'echar', pid: x.pid })}>×</button>` : ''}</div>`;
  const huecos = (t) => Array.from({ length: Math.max(0, s.gente - s.equipos[t].length) }, () => html`<div class="dt-jug vacio">Open slot</div>`);
  return html`<div class="dt-sala">
    <div class="dt-sala-cab"><b>${s.nombre}</b><span class="tenue">${s.gente === 1 ? 'Practice' : `${s.gente} vs ${s.gente}`} · Lv ${s.nivel}+ ·
      ${s.repetir ? 'heroes can repeat' : 'unique heroes per team'}</span></div>
    <div class="dt-equipos">
      ${[1, 2].map((t) => html`<div class=${'dt-eq e' + t}><h5>Team ${t}</h5>${s.equipos[t].map(fila(t))}${huecos(t)}</div>`)}
    </div>
    <div class="fila">
      ${s.estado === 'espera' ? html`
        ${s.gente > 1 ? html`<button class="secundario chico" onClick=${() => mandar({ t: 'dota', a: 'lado' })}>Switch team</button>` : ''}
        ${host ? html`<button class="chico" onClick=${() => mandar({ t: 'dota', a: 'empezar' })}>Start match</button>`
          : html`<span class="tenue">Waiting for the host to start…</span>`}` : html`<span class="tenue">The match is starting…</span>`}
      <span class="espacio"></span>
      <button class="secundario chico" onClick=${() => mandar({ t: 'dota', a: 'salir' })}>Leave</button>
    </div>
  </div>`;
}

function Crear() {
  const f = E.dotaCrear;
  const set = (k, v) => { f[k] = v; avisar(); };
  return html`<div class="dt-crear">
    <h5>New match</h5>
    <label>Name<input maxLength="16" value=${f.nombre} onInput=${(ev) => set('nombre', ev.target.value)} /></label>
    <label>Password <span class="tenue">(optional)</span><input maxLength="8" value=${f.clave} onInput=${(ev) => set('clave', ev.target.value)} /></label>
    <label>Minimum level<select value=${f.nivel} onChange=${(ev) => set('nivel', +ev.target.value)}>
      ${[1, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120].map((n) => html`<option value=${n}>${n}</option>`)}</select></label>
    <label>Type<select value=${f.gente} onChange=${(ev) => set('gente', +ev.target.value)}>
      <option value="5">5 vs 5</option><option value="1">Practice (solo, no rewards)</option></select></label>
    <label>Mode<select value=${f.modo} onChange=${(ev) => set('modo', +ev.target.value)}>
      <option value="0">Normal</option><option value="1">Morale (kills and towers change your team's damage)</option></select></label>
    <label class="dt-check"><input type="checkbox" checked=${f.repetir} onChange=${(ev) => set('repetir', ev.target.checked)} /> Teammates can pick the same hero</label>
    <div class="fila"><button onClick=${() => { mandar({ t: 'dota', a: 'crear', ...f }); E.dotaCrear = null; avisar(); }}>Create</button>
      <button class="secundario" onClick=${() => { E.dotaCrear = null; avisar(); }}>Cancel</button></div>
  </div>`;
}

export function DotaLobbyWnd() {
  const w = E.dotaLobby;
  if (!w || E.pantalla !== 'juego') return null;
  const cerrar = () => { mandar({ t: 'dota', a: 'cerrar' }); E.dotaLobby = null; E.dotaCrear = null; tip(null); avisar(); };
  const unirse = (s) => {
    if (s.clave) {
      E.confirmar = { titulo: s.nombre, texto: 'This match has a password.', texto0: '', maxLargo: 8, ayuda: 'Password', si: 'Join',
        hacer: (clave) => mandar({ t: 'dota', a: 'unirse', sala: s.id, clave }) };
      avisar();
    } else mandar({ t: 'dota', a: 'unirse', sala: s.id });
  };
  return html`<${Ventana} id="dota_lobby" clase="dota" titulo="DotA Lobby" ancho=${760} cerrar=${cerrar}>
    <div class="dt-lobby">
      <div class="dt-lista">
        <div class="fila"><b>Matches</b><span class="espacio"></span>
          <button class="secundario chico" title="Refresh" onClick=${() => mandar({ t: 'dota', a: 'lista' })}>↻</button>
          <button class="secundario chico" disabled=${!!w.mia} onClick=${() => mandar({ t: 'dota', a: 'rapido' })}>Quick join</button>
          <button class="chico" disabled=${!!w.mia} onClick=${() => { E.dotaCrear = { nombre: '', clave: '', nivel: 1, gente: 5, modo: 0, repetir: true }; avisar(); }}>New match</button></div>
        ${w.espera > 0 ? html`<div class="dt-espera">You can play again in ${mmss(w.espera)}.</div>` : ''}
        <div class="dt-salas">${w.salas.length ? w.salas.map((s) => html`<div class=${'dt-sala-f' + (w.mia && w.mia.id === s.id ? ' mia' : '')} key=${s.id}
            onDblClick=${() => !w.mia && s.estado === 'espera' && unirse(s)}>
          <span class="n">${s.clave ? '🔒 ' : ''}${s.nombre}</span>
          <span>${s.gente === 1 ? 'Practice' : `${s.gente} vs ${s.gente}`}${s.modo === 1 ? ' · Morale' : ''}</span>
          <span>${s.n} / ${s.gente * 2}</span><span>Lv ${s.nivel}+</span>
          <span class="tenue">${s.estado === 'espera' ? 'Waiting' : 'In progress'}</span>
          ${!w.mia && s.estado === 'espera' ? html`<button class="chico" onClick=${() => unirse(s)}>Join</button>` : html`<span></span>`}</div>`)
          : html`<div class="tenue dt-vacio">No matches yet. Create one!</div>`}</div>
      </div>
      <div class="dt-lado">${E.dotaCrear ? html`<${Crear} />` : w.mia ? html`<${Sala} s=${w.mia} yo=${w.yo} host=${w.host} />` : REGLAS}</div>
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ elegir heroe
function Muneco({ sprite }) {
  const ref = useRef();
  useEffect(() => (ref.current ? animarRetrato(ref.current, () => ({ capas: [sprite], dir: 7, escala: 1, ajustar: true })) : undefined), [sprite]);
  return html`<canvas ref=${ref} width="170" height="170" class="dt-muneco"></canvas>`;
}

export function DotaElegirWnd() {
  const w = E.dotaElegir;
  if (!w || E.pantalla !== 'juego') return null;
  const hs = w.heroes.filter((x) => !E.dotaFiltro || x.tipo === E.dotaFiltro);
  const sel = w.heroes.find((x) => x.id === E.dotaHeroeSel) || w.heroes[0];
  const resta = Math.max(0, Math.round(w.hasta - Date.now() / 1000));
  const tomado = (id) => (w.tomados || []).includes(id);
  return html`<${Ventana} id="dota_elegir" clase="dota" titulo=${`Choose your hero · ${resta}s`} ancho=${720} cerrar=${() => {}}>
    <div class="dt-elegir">
      <div>
        <div class="m-pestanas">${[['', 'All'], ['agi', 'Agility'], ['con', 'Constitution'], ['mnd', 'Mind']].map(([k, n]) => html`<button
          class=${E.dotaFiltro === k ? 'activa' : ''} onClick=${() => { E.dotaFiltro = k; avisar(); }}>${n}</button>`)}</div>
        <div class="dt-heroes">${hs.map((x) => html`<button key=${x.id} disabled=${tomado(x.id)}
            class=${'dt-heroe' + (x.id === E.dotaHeroeSel ? ' sel' : '') + (x.id === w.mio ? ' mio' : '')}
            style=${`--c:${TIPO_C[x.tipo]}`} onClick=${() => { E.dotaHeroeSel = x.id; avisar(); }}
            onDblClick=${() => mandar({ t: 'dota', a: 'heroe', heroe: x.id })}>${x.nombre}</button>`)}</div>
      </div>
      ${sel ? html`<div class="dt-ficha">
        <${Muneco} sprite=${sel.sprite} />
        <b class="dt-hn">${sel.nombre}</b>
        <span style=${`color:${TIPO_C[sel.tipo]}`}>${TIPO[sel.tipo]} hero · ${sel.rango > 2 ? 'ranged' : 'melee'}</span>
        <div class="dt-stats">
          <span>Attack</span><b>${sel.atk} ± ${sel.atk_var}</b><span>Defense</span><b>${sel.def}</b>
          <span>Agility</span><b>${sel.agi} <small>+${sel.g[0]}</small></b><span>Constitution</span><b>${sel.con} <small>+${sel.g[1]}</small></b>
          <span>Mind</span><b>${sel.mnd} <small>+${sel.g[2]}</small></b><span>Attack speed</span><b>${sel.vel_atk}</b></div>
        <div class="dt-skills">${sel.skills.map((hz, i) => {
          const sk = w.skills[hz] || {};
          return html`<span class="dt-sk" onMouseMove=${(ev) => tip(ev, html`<div style="max-width:300px"><b>${sk.nombre}</b>${i === 3 ? html` <span class="tenue">(ultimate)</span>` : ''}
              <div style="white-space:pre-line;margin-top:4px"><${Texto} t=${sk.desc} /></div></div>`)} onMouseLeave=${() => tip(null)}>
            <img src=${iconoHab(sk.icono)} draggable="false" /><i>${TECLAS_SKILL[i]}</i></span>`;
        })}</div>
        <button disabled=${tomado(sel.id)} onClick=${() => mandar({ t: 'dota', a: 'heroe', heroe: sel.id })}>${w.mio === sel.id ? 'Selected ✓' : 'Pick this hero'}</button>
        <small class="tenue">Heroes that are not picked in time are chosen at random.</small>
      </div>` : ''}
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ la partida
function cdDe(d, i) {
  const base = (d.cdsReloj && d.cdsReloj[i]) ?? (d.skills[i] && d.skills[i].cd) ?? 0;
  const pasado = (performance.now() - (d.cdsT || d.recibido || 0)) / 1000;
  return Math.max(0, base - pasado);
}

export function usarSkill(i) {
  const d = E.dotaEst;
  const s = d && d.skills[i];
  if (!s) return;
  if (!s.nivel) { aviso(d.puntos > 0 ? 'Learn this skill first: press its + button.' : 'You have not learned this skill yet.', 'malo'); return; }
  if (s.pasiva) { aviso('This skill is passive: it works by itself.', 'sistema'); return; }
  if (cdDe(d, i) > 0.05) { aviso('That skill is not ready yet.', 'malo'); return; }
  const m = { t: 'dota', a: 'skill', i };
  if (s.suelo) { const c = casillaRaton(); m.x = Math.round(c.x * 10) / 10; m.y = Math.round(c.y * 10) / 10; }
  else if (s.objetivo === '角色') {
    const sobre = bajoRaton();
    const o = E.objetivo && E.ents.get(E.objetivo);
    const t = sobre && !sobre.muerto && sobre.id !== E.yo && (sobre.tipo === 'jugador' || sobre.tipo === 'monstruo') ? sobre : o && !o.muerto ? o : null;
    if (t) { m.tgt = t.id; if (t.tipo !== 'jugador' || t.bando !== d.equipo) E.objetivo = t.id; }
  }
  mandar(m);
}
export function usarObjeto(k) {
  const d = E.dotaEst;
  const it = d && d.items[k];
  if (!it) return;
  const m = { t: 'dota', a: 'usar', k };
  const sobre = bajoRaton();
  const o = E.objetivo && E.ents.get(E.objetivo);
  const t = sobre && !sobre.muerto ? sobre : o && !o.muerto ? o : null;
  if (t) m.tgt = t.id;
  const c = casillaRaton(); m.x = Math.round(c.x * 10) / 10; m.y = Math.round(c.y * 10) / 10;
  mandar(m);
}
// las teclas de la partida (main.js las mira antes que las de Options > Controls)
export function dotaTecla(ev) {
  if (!E.dotaEst || ev.altKey) return false;
  const k = ev.code;
  const sk = { KeyQ: 0, KeyW: 1, KeyE: 2, KeyR: 3, F1: 0, F2: 1, F3: 2, F4: 3 }[k];
  if (sk != null) { ev.preventDefault(); if (!ev.repeat) usarSkill(sk); return true; }
  const it = /^Digit([1-6])$/.exec(k);
  if (it) { ev.preventDefault(); if (!ev.repeat) usarObjeto(+it[1] - 1); return true; }
  return false;
}

function Skill({ s, i, d }) {
  const cd = cdDe(d, i);
  const ult = i === 3;
  return html`<div class=${'dt-skill' + (s.nivel ? '' : ' apagada') + (s.pasiva ? ' pasiva' : '')}
      onClick=${() => usarSkill(i)}
      onMouseMove=${(ev) => tip(ev, html`<div style="max-width:320px"><b>${s.nombre}</b>${ult ? html` <span class="tenue">(ultimate)</span>` : ''}
        <div class="tenue">${s.pasiva ? 'Passive' : `${s.mp} MP · cooldown ${s.cd_total}s`} · level ${s.nivel} / ${s.max}</div>
        <div style="white-space:pre-line;margin-top:4px"><${Texto} t=${s.desc} /></div>
        <div class="tenue" style="margin-top:4px">Key ${TECLAS_SKILL[i]} or F${i + 1}</div></div>`)}
      onMouseLeave=${() => tip(null)}>
    <img src=${iconoHab(s.icono)} draggable="false" />
    <span class="tecla">${TECLAS_SKILL[i]}</span>
    <span class="dt-pips">${Array.from({ length: s.max }, (_, k) => html`<i class=${k < s.nivel ? 'on' : ''}></i>`)}</span>
    ${cd > 0 ? html`<div class="cd" style=${`--p:${Math.min(100, (100 * cd) / Math.max(0.1, s.cd_total))}%`}><span>${cd >= 1 ? Math.ceil(cd) : cd.toFixed(1)}</span></div>` : ''}
    ${s.puede ? html`<button class="dt-mas" title="Learn (uses a skill point)" onClick=${(ev) => { ev.stopPropagation(); mandar({ t: 'dota', a: 'aprender', i }); }}>+</button>` : ''}
  </div>`;
}

function Casilla({ it, k }) {
  return html`<div class=${'dt-item' + (it ? '' : ' vacio')}
      onClick=${() => it && usarObjeto(k)}
      onContextMenu=${(ev) => { ev.preventDefault(); if (it && E.dotaTienda) mandar({ t: 'dota', a: 'vender', k }); }}
      draggable=${!!it} onDragStart=${(ev) => ev.dataTransfer.setData('text/x-dota', String(k))}
      onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const de = ev.dataTransfer.getData('text/x-dota'); if (de !== '') mandar({ t: 'dota', a: 'mover', de: +de, hacia: k }); }}
      onMouseMove=${(ev) => tip(ev, it ? html`<div><b>${it.nombre}</b>${it.cant > 1 ? ` x${it.cant}` : ''}
        <div class="tenue">${it.usable ? `Key ${k + 1}: use` : 'Works while you carry it'}${E.dotaTienda ? ` · right click: sell for ${fmt(it.venta)}` : ''}</div></div>`
        : html`<div class="tenue">Empty slot ${k + 1}. Buy items from the merchants at your base.</div>`)}
      onMouseLeave=${() => tip(null)}>
    <span class="tecla">${k + 1}</span>
    ${it ? html`<img src=${iconoItem(it.icono)} draggable="false" />${it.cant > 1 ? html`<b class="n">${it.cant}</b>` : ''}` : ''}
  </div>`;
}

export function DotaHud() {
  const d = E.dotaEst;
  if (!d || E.pantalla !== 'juego') return null;
  const st = d.st || { k: 0, d: 0, a: 0 };
  const pct = d.exp_sig ? (100 * (d.exp - d.exp_nivel)) / Math.max(1, d.exp_sig - d.exp_nivel) : 100;
  const mk = d.marcador || [0, 0];
  return html`
    <div class="dt-arriba">
      <span class="e1">Team 1 <b>${mk[0]}</b>${d.moral ? html`<i class="dt-moral" title="Team 1 morale">⚑ ${d.moral[0]}</i>` : ''}</span>
      <span class="dt-reloj">${mmss(d.tiempo || 0)}</span>
      <span class="e2">${d.moral ? html`<i class="dt-moral" title="Team 2 morale">⚑ ${d.moral[1]}</i>` : ''}<b>${mk[1]}</b> Team 2</span>
    </div>
    <div class="dt-barra">
      <div class="dt-yo">
        <div class="dt-hnom" style=${`color:${TIPO_C[d.heroe.tipo]}`}>${d.heroe.nombre}</div>
        <div class="dt-nivel">Lv <b>${d.nivel}</b>${d.puntos > 0 ? html` <span class="dt-puntos" title="Unused skill points">+${d.puntos}</span>` : ''}</div>
        <div class="dt-exp" title=${d.exp_sig ? `${fmt(d.exp)} / ${fmt(d.exp_sig)} hero EXP` : 'Highest level'}><i style=${`width:${pct}%`}></i></div>
        <div class="dt-kda" title="Kills / deaths / assists">${st.k} / ${st.d} / ${st.a}</div>
      </div>
      <div class="dt-skills-b">${d.skills.map((s, i) => html`<${Skill} s=${s} i=${i} d=${d} />`)}</div>
      <div class="dt-items">${d.items.map((it, k) => html`<${Casilla} it=${it} k=${k} />`)}</div>
      <div class="dt-recursos">
        <div class="dt-oro" title="DotA gold: earned over time and by defeating enemies">${fmt(d.oro)}</div>
        <div class="dt-kp" title="KP: spent on reinforcements">KP ${d.kp}</div>
        <div class="dt-attr" title="Agility / Constitution / Mind"><span class="a">AGI ${Math.floor(d.attr.agi)}</span> <span class="c">CON ${Math.floor(d.attr.con)}</span> <span class="m">MND ${Math.floor(d.attr.mnd)}</span></div>
        <div class="fila">
          <button class="chico secundario" title="Call reinforcements" onClick=${() => { E.dotaRef = !E.dotaRef; avisar(); }}>⚑</button>
          <button class="chico secundario" title="Leave the match (your DotA gold is lost)" onClick=${() => {
            E.confirmar = { titulo: 'Leave the match', texto: d.practica ? 'Leave this practice match?' : 'Leave the match? Your DotA gold is lost and you must wait 2 hours to play again.',
              si: 'Leave', hacer: () => mandar({ t: 'dota', a: 'abandonar' }) }; avisar(); }}>⎋</button>
        </div>
      </div>
    </div>
    ${E.dotaRef ? html`<${Refuerzos} d=${d} />` : ''}`;
}

function Refuerzos({ d }) {
  const l = d.refuerzos || [];
  return html`<div class="dt-ref m-panel">
    <div class="fila"><b>Reinforcements</b><span class="espacio"></span><button class="secundario chico" onClick=${() => { E.dotaRef = false; avisar(); }}>×</button></div>
    ${['Top', 'Mid', 'Bottom'].map((c) => html`<div class="dt-ref-carril"><span class="tenue">${c} lane</span>
      ${l.filter((r) => r.carril === c).map((r) => {
        const q = d.quedan && d.quedan[r.id] != null ? d.quedan[r.id] : r.quedan;
        return html`<button class="chico" disabled=${!q || !r.cuartel_vivo} title=${`${r.nombre}: 4 units from your ${c.toLowerCase()} barracks · ${q} / ${r.total} left`}
          onClick=${() => mandar({ t: 'dota', a: 'refuerzo', id: r.id })}>${r.nombre}<small>${fmt(r.oro)} gold · ${r.kp} KP · ${q}/${r.total}</small></button>`;
      })}</div>`)}
  </div>`;
}

// ------------------------------------------------------------------ la tienda
export function DotaTiendaWnd() {
  const t = E.dotaTienda, d = E.dotaEst;
  if (!t || !d || E.pantalla !== 'juego') return null;
  const cerrar = () => { E.dotaTienda = null; tip(null); avisar(); };
  const tengo = (iid) => d.items.filter((x) => x && x.item === iid).length;
  return html`<${Ventana} id="dota_tienda" clase="dota" titulo=${t.nombre || 'Merchant'} ancho=${460} cerrar=${cerrar}>
    <div class="dt-tienda">
      <div class="dt-oro grande">${fmt(d.oro)} <small>gold</small></div>
      <div class="dt-goods">${t.items.map((x) => {
        const r = x.receta;
        const puedeSint = r && r.mats.every((m) => tengo(m) >= r.mats.filter((y) => y === m).length);
        return html`<div class="dt-good" key=${x.id}
            onMouseMove=${(ev) => tip(ev, html`<div style="max-width:300px"><b>${x.nombre}</b> <span class="tenue">${fmt(x.precio)} gold</span>
              <div style="white-space:pre-line;margin-top:4px"><${Texto} t=${x.desc} /></div>
              ${r ? html`<div style="margin-top:6px"><b>Recipe</b>: ${r.mats.map((m) => t.nombres[m] || m).join(' + ')} + ${fmt(r.fee)} gold
                <div class="tenue">With the materials in your slots, Combine costs only ${fmt(r.fee)} gold.</div></div>` : ''}</div>`)}
            onMouseLeave=${() => tip(null)}>
          <img src=${iconoItem(x.icono)} draggable="false" />
          <span class="n">${x.nombre}</span>
          <span class="p">${fmt(x.precio)}</span>
          <div class="b">
            <button class="chico" disabled=${d.oro < x.precio} onClick=${() => mandar({ t: 'dota', a: 'comprar', item: x.id })}>Buy</button>
            ${r ? html`<button class="chico secundario" disabled=${!puedeSint || d.oro < r.fee} onClick=${() => mandar({ t: 'dota', a: 'sintetizar', item: x.id })}>Combine</button>` : ''}
          </div></div>`;
      })}</div>
      <div class="tenue chico-txt">Right click an item in your slots to sell it for half its price.</div>
    </div>
  </${Ventana}>`;
}

// ------------------------------------------------------------------ el resultado
export function DotaFinWnd() {
  const f = E.dotaFin;
  if (!f || E.pantalla !== 'juego') return null;
  const resta = Math.max(0, Math.round((f.hasta - Date.now()) / 1000));
  const tit = { win: 'Victory!', lose: 'Defeat', draw: 'Draw' }[f.resultado];
  return html`<${Ventana} id="dota_fin" clase="dota" titulo="Match results" ancho=${620} cerrar=${() => { E.dotaFin = null; avisar(); }}>
    <div class="dt-fin">
      <div class=${'dt-res ' + f.resultado}>${tit}</div>
      ${[1, 2].map((t) => html`<div class=${'dt-tabla e' + t}><h5>Team ${t}</h5>
        <table><tr><th>Player</th><th>Hero</th><th>KP</th><th>Gold</th><th>Kills</th><th>Deaths</th><th>Assists</th></tr>
        ${f.filas.filter((x) => x.equipo === t).map((x) => html`<tr><td>${x.nombre}</td><td>${x.heroe}</td><td>${x.kp}</td><td>${fmt(x.oro)}</td>
          <td>${x.k}</td><td>${x.d}</td><td>${x.a}</td></tr>`)}</table></div>`)}
      ${f.premio && f.premio.length ? html`<div class="dt-premio"><b>Rewards:</b> ${f.premio.join(' · ')}</div>` : ''}
      <div class="tenue">Back to the Battlefront Area in ${resta} s.</div>
    </div>
  </${Ventana}>`;
}

export function DotaWnds() {
  return html`<${DotaLobbyWnd} /><${DotaElegirWnd} /><${DotaHud} /><${DotaTiendaWnd} /><${DotaFinWnd} />`;
}
// la cuenta regresiva de la eleccion y del resultado
setInterval(() => { if (E.dotaElegir || E.dotaFin || E.dotaEst) avisar(); }, 500);
