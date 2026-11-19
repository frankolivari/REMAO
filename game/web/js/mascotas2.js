// Reencarnacion (68102, CreatePetTenseiWnd), secretos (68150 "Pet mystery" + 68180 "List of pet secrets") y crianza de
// bestias fantasma (61646 "Cultivation of fantasy beasts"). Ver docs/re/notas_mascotas2.md §4-§6.
//  - 68102: 68104 la mascota, 68108 la energia (0..200), 68106 / 68107 la pocion y la mezcla (se sueltan desde la mochila),
//    68103 inyecta (C->S 0x54 [105]), 68120 la probabilidad (FUN_005c7db0), 68112 -> 68113 (2302) reencarna (0x16 [106]).
//  - 68150: las 10 casillas 68160..68169 (abierta si i < reencarnaciones; si no, el candado 36005), 68170..68179 el nivel;
//    68151 abre 68180 con lo aprendido (68200..68239); se arrastra a una casilla (0x54 [107]); clic derecho la quita.
//  - 61646: 61651 la mascota que se invierte, 61652 la energia, 61647 "Sure" -> 61654 (3754), 61653 despierta, 61658 las
//    mascotas posibles (flechas 61659 / 61660), 61661 / 61662 el tiempo que falta.
import { h } from 'preact';
import htm from 'htm';
import { E, avisar, aviso } from './state.js';
import { mandar, al } from './network.js';
import { Wnd, UI, Letras } from './wnd.js';
import { iconoUI, iconoItem, iconoSkill } from './graphics.js';
import { tip, tipItem, Ventana } from './ui.js';
import { esModerno } from './moderno.js';

const html = htm.bind(h);
const img = (src, extra = '') => html`<img src=${src} draggable="false" style=${`position:absolute;left:0;top:0;${extra}`} onError=${(ev) => { ev.target.style.visibility = 'hidden'; }} />`;
const ESCALON = [[100, 100], [120, 80], [140, 60], [160, 40], [180, 20], [190, 10]];
const prob = (e, d2, mz) => Math.min(100, (ESCALON.find(([t]) => e + Math.abs(d2) <= t) || [0, 5])[1] + Math.max(0, mz));

// ------------------------------------------------------------------ reencarnacion
al('renacer', (m) => {
  if (m.cerrar) { E.renacer = null; return; }
  E.renacer = { ...m, pocion: E.renacer && E.renacer.k === m.k ? E.renacer.pocion : null, mezcla: E.renacer && E.renacer.k === m.k ? E.renacer.mezcla : null };
});
function RenacerWnd() {
  const w = E.renacer;
  if (!UI.listo || !w) return null;
  const cerrar = () => { E.renacer = null; avisar(); };
  const po = w.pociones.find((x) => x.id === w.pocion), mz = w.pociones.find((x) => x.id === w.mezcla);
  const casilla = (cual, tipo) => ({ mostrar: true, html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); const it = k !== '' && E.bolsa.bolsa[+k];
        const x = it && w.pociones.find((q) => q.id === it.id && q.tipo === tipo);
        if (x) { w[cual] = x.id; avisar(); } else aviso(tipo === 1 ? 'Put an energy potion here.' : 'Put a mixing potion here.', 'malo'); }}
      onContextMenu=${(ev) => { ev.preventDefault(); w[cual] = null; avisar(); }}>
    ${w[cual] ? (() => { const x = w.pociones.find((q) => q.id === w[cual]); return x ? html`${img(iconoItem(x.icono))}<span class="cant">${x.cant}</span>` : ''; })() : ''}</div>` });
  const b = {
    68104: { html: img(iconoUI(w.retrato)), tip: `${w.nombre} · Reincarnations: ${w.renac}/10` },
    68105: { texto: w.energia >= 100 ? 'Reincarnation is possible now.' : 'Rebirth upon reaching 100' },
    68106: casilla('pocion', 1), 68107: casilla('mezcla', 2),
    68108: { valor: w.energia, max: 200, tip: `Reincarnation energy ${w.energia} / 200` },
    68120: { texto: po ? `Infusion probability: ${prob(w.energia, po.d2, mz ? mz.d2 : 0)} %` : '' },
    68103: po ? { clic: () => mandar({ t: 'renacer', k: w.k, pocion: w.pocion, mezcla: w.mezcla || 0 }) } : { apagado: true },
    68112: w.energia >= 100 ? { clic: () => { w.confirma = true; avisar(); } } : { apagado: true },
    68110: { oculto: true }, 68111: { oculto: true }, 68117: {}, 68109: {}, 68118: {}, 68119: {},
  };
  const v = E.ventanas.renacer || {};
  return html`<${Wnd} id=${68102} clave="renacer" x=${40} y=${20} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.confirma ? html`<${Wnd} id=${68113} clave="renacer_conf" x=${(v.x ?? 40) + 50} y=${(v.y ?? 20) + 180} z=${(v.z ?? 10) + 3} b=${{
      68114: { texto: `${w.nombre}\nOriginal energy: ${w.energia}\nReincarnate the pet?\n\nNote: Pet green & potential will decrease.` },
      68115: { clic: () => { mandar({ t: 'renacer', k: w.k, reencarnar: true }); w.confirma = false; avisar(); } },
      68116: { clic: () => { w.confirma = false; avisar(); } } }} />` : ''}`;
}

// ------------------------------------------------------------------ secretos
// (la lista de aprendidas viene en m.lista; verLista recuerda si la 68180 estaba abierta para la misma mascota)
al('secretos', (m) => { E.secretos = { ...m, verLista: (E.secretos && E.secretos.uid === m.uid && E.secretos.verLista) || false }; });
export function abrirSecretos(uid) { mandar({ t: 'secreto', uid }); }
const tipSec = (x) => html`<div><b>${x.nombre}</b>${x.capa ? html`<div class="tenue">Requires slot Lv.${x.capa}</div>` : ''}<div class="tip-desc"><${Letras} t=${x.desc} w=${240} /></div></div>`;
function SecretosWnd() {
  const w = E.secretos;
  if (!UI.listo || !w) return null;
  const b = { 68151: { clic: () => { w.verLista = !w.verLista; avisar(); } } };
  for (let i = 0; i < 10; i++) {
    const x = w.casillas[i], abierta = i < w.renac;
    b[68160 + i] = { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const hz = ev.dataTransfer.getData('text/x-secreto-pet'); if (hz !== '') mandar({ t: 'secreto', uid: w.uid, casilla: i, hz: +hz }); }}
        onContextMenu=${(ev) => { ev.preventDefault(); if (x) mandar({ t: 'secreto', uid: w.uid, casilla: i, hz: 0 }); }}
        onMouseMove=${(ev) => tip(ev, x ? tipSec(x) : abierta ? 'Drag a learned secret here.' : 'This grid has not been opened yet!')} onMouseLeave=${() => tip(null)}>
      ${!abierta ? img(iconoUI(36005)) : x ? img(iconoSkill(x.icono), 'width:36px;height:36px') : ''}</div>` };
    b[68170 + i] = { texto: x ? String(x.nivel) : '' };
  }
  const cerrar = () => { E.secretos = null; avisar(); };
  const lb = { 68181: { oculto: true } };
  for (let i = 0; i < 40; i++) {
    const x = w.lista[i];
    lb[68200 + i] = x ? { mostrar: true, html: html`<img src=${iconoSkill(x.icono)} draggable="true" style="position:absolute;left:0;top:0;width:36px;height:36px"
        onDragStart=${(ev) => ev.dataTransfer.setData('text/x-secreto-pet', String(x.hz))}
        onMouseMove=${(ev) => tip(ev, tipSec(x))} onMouseLeave=${() => tip(null)} />` } : { oculto: true };
    lb[68300 + i] = x ? { texto: String(x.nivel) } : { oculto: true };
  }
  return html`<${Wnd} id=${68150} clave="secretos" x=${40} y=${20} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.verLista ? html`<${Wnd} id=${68180} clave="secretos_lista" x=${330} y=${20} arrastrable=${true} cerrar=${() => { w.verLista = false; avisar(); }} b=${lb} />` : ''}`;
}

// ------------------------------------------------------------------ crianza
al('crianza', (m) => {
  if (m.cerrar) { E.crianza = null; return; }
  E.crianza = { ...m, pet: E.crianza && E.crianza.k === m.k ? E.crianza.pet : null, ver: (E.crianza && E.crianza.ver) || 0, desde: performance.now() };
});
setInterval(() => { if (E.crianza && E.crianza.conv > 0) avisar(); }, 1000);
function CrianzaWnd() {
  const w = E.crianza;
  if (!UI.listo || !w) return null;
  const cerrar = () => { E.crianza = null; avisar(); };
  const resta = Math.max(0, Math.round(w.conv - (performance.now() - w.desde) / 1000));
  const lleno = w.energia >= w.necesita;
  const pet = w.pet != null && E.bolsa.bolsa[w.pet];
  const pos = w.posibles[w.ver % Math.max(1, w.posibles.length)];
  const hh = Math.floor(resta / 3600), mm = Math.floor((resta % 3600) / 60);
  const b = {
    61648: { html: pos ? img(iconoItem(pos.icono), 'left:32px;top:47px') : '', tip: pos ? pos.nombre : '' },
    61658: {}, 61663: {}, 61650: { oculto: true },
    61659: { clic: () => { w.ver = (w.ver + w.posibles.length - 1) % Math.max(1, w.posibles.length); avisar(); } },
    61660: { clic: () => { w.ver = (w.ver + 1) % Math.max(1, w.posibles.length); avisar(); } },
    61649: { texto: lleno ? 'Please press the switch button to wake up the sleeping fantasy beast'
      : w.conv > 0 ? `${w.este ? 'This' : 'Already'} egg of the fantasy beast is undergoing energy conversion`
        : pet ? 'Press the OK button to start energy conversion' : 'Please put pets' },
    61651: { html: html`<div style="position:absolute;inset:0" onDragOver=${(ev) => ev.preventDefault()}
        onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); const it = k !== '' && E.bolsa.bolsa[+k];
          if (it && it.mascota && it.mascota.cria) { w.pet = +k; avisar(); } else aviso('This pet cannot be used as an energy source.', 'malo'); }}
        onContextMenu=${(ev) => { ev.preventDefault(); w.pet = null; avisar(); }}>${pet ? img(iconoItem(pet.icono)) : ''}</div>` },
    61652: { valor: w.energia, max: Math.max(1, w.necesita), tip: `Energy: ${w.energia} / ${w.necesita}` },
    61647: lleno ? { oculto: true } : pet && w.conv <= 0 ? { mostrar: true, clic: () => { w.confirma = true; avisar(); } } : { mostrar: true, apagado: true },
    61653: lleno ? { mostrar: true, clic: () => mandar({ t: 'crianza', huevo: w.k, despertar: true }) } : { oculto: true },
    61661: resta > 0 ? { mostrar: true } : { oculto: true },
    61662: resta > 0 ? { mostrar: true, texto: `${String(hh).padStart(2, '0')} : ${String(mm).padStart(2, '0')}` } : { oculto: true },
  };
  for (const id of [61664, 61665, 61666, 61667]) b[id] = { oculto: true };
  const v = E.ventanas.crianza || {};
  return html`<${Wnd} id=${61646} clave="crianza" x=${40} y=${20} arrastrable=${true} cerrar=${cerrar} b=${b} />
    ${w.confirma && pet ? html`<${Wnd} id=${61654} clave="crianza_conf" x=${(v.x ?? 40) + 50} y=${(v.y ?? 20) + 180} z=${(v.z ?? 10) + 3} b=${{
      61655: { texto: pet.mascota.cria ? `${pet.mascota.nombre}\nOriginal energy: ${pet.mascota.cria[0]}\nFusion bonus: ${pet.mascota.cria[1]}\nFinal evaluation: ${pet.mascota.cria[0] + pet.mascota.cria[1]}\n\nNote: Once the pet is used as the energy source, it cannot be retrieved.`
        : 'This pet cannot be used as an energy source.' },
      61656: { clic: () => { mandar({ t: 'crianza', huevo: w.k, mascota: w.pet }); w.pet = null; w.confirma = false; avisar(); } },
      61657: { clic: () => { w.confirma = false; avisar(); } } }} />` : ''}`;
}

// ------------------------------------------------------------------ la interfaz moderna
// Las tres ventanas como tarjetas: lo que se suelta (o se elige con un clic en la mochila), las barras de energia, la
// probabilidad y las confirmaciones dentro de la misma ventana.
const limpio = (t) => String(t || '').replace(/\/c([$#][0-9a-fA-F]+|\*)/g, '').replace(/\\n/g, '\n');
export function ponerEnMascotasAv(k) {
  const it = (E.bolsa.bolsa || [])[k];
  if (!it) return false;
  const r = E.renacer, c = E.crianza;
  if (r) {
    const x = r.pociones.find((q) => q.id === it.id);
    if (x) { r[x.tipo === 1 ? 'pocion' : 'mezcla'] = x.id; avisar(); return true; }
  }
  if (c && it.mascota && it.mascota.cria) { c.pet = k; avisar(); return true; }
  return false;
}
function Hueco({ children, titulo, soltar, quitar, ayuda }) {
  return html`<div class="dc-ranura-c"><div class=${'dc-ranura grande' + (children ? '' : ' vacia')} onDragOver=${(ev) => ev.preventDefault()}
      onDrop=${(ev) => { ev.preventDefault(); const k = ev.dataTransfer.getData('text/x-slot'); if (k !== '') soltar(+k); }}
      onContextMenu=${(ev) => { ev.preventDefault(); if (quitar) quitar(); }} onClick=${() => { if (children && quitar) quitar(); }}
      onMouseMove=${ayuda ? (ev) => tip(ev, ayuda) : null} onMouseLeave=${() => tip(null)}>${children || html`<span class="dc-vacio">+</span>`}</div>
    <div class="dc-etiq">${titulo}</div></div>`;
}
function RenacerM() {
  const w = E.renacer;
  const cerrar = () => { E.renacer = null; avisar(); };
  const po = w.pociones.find((x) => x.id === w.pocion), mz = w.pociones.find((x) => x.id === w.mezcla);
  const p = po ? prob(w.energia, po.d2, mz ? mz.d2 : 0) : null;
  const soltar = (tipo) => (k) => { const it = E.bolsa.bolsa[k]; const x = it && w.pociones.find((q) => q.id === it.id && q.tipo === tipo);
    if (x) { w[tipo === 1 ? 'pocion' : 'mezcla'] = x.id; avisar(); } else aviso(tipo === 1 ? 'Put an energy potion here.' : 'Put a mixing potion here.', 'malo'); };
  const icono = (x) => (x ? html`<img src=${iconoItem(x.icono)} /><span class="cant">${x.cant}</span>` : null);
  return html`<${Ventana} id="renacer_m" clase="rebirth" titulo="Pet Reincarnation" ancho=${420} x0=${40} y0=${120} cerrar=${cerrar}>
    <div class="dc">
      <div class="pm-cab"><div class="pm-retrato"><img src=${iconoUI(w.retrato)} /></div>
        <div class="pm-cab-txt"><b style="font-size:16px">${w.nombre}</b><div class="tenue">Reincarnations ${w.renac} / 10</div></div></div>
      <div class="rn-energia"><div class="pm-barra ini" style="height:20px"><i style=${`width:${Math.min(100, w.energia / 2)}%`}></i>
        <span>Energy ${w.energia} / 200</span></div><div class="rn-marca" title="100: reincarnation possible"></div></div>
      <div class="dc-centro">
        <${Hueco} titulo="Energy potion" soltar=${soltar(1)} quitar=${() => { w.pocion = null; avisar(); }} ayuda="Click or drop an energy potion from your backpack.">${icono(po)}</${Hueco}>
        <span class="rf-flecha">+</span>
        <${Hueco} titulo="Mixing potion" soltar=${soltar(2)} quitar=${() => { w.mezcla = null; avisar(); }} ayuda="Optional: raises the chance.">${icono(mz)}</${Hueco}>
      </div>
      ${p != null ? html`<div class="rf-tasa"><div class="rf-tasa-barra"><i style=${`width:${p}%;background:${p >= 70 ? '#4ade80' : p >= 40 ? '#facc15' : '#f87171'}`}></i></div><b>${p}%</b><span class="tenue">to infuse</span></div>` : ''}
      ${w.confirma ? html`<div class="dc-conf"><span>Reincarnate ${w.nombre}? Its green attributes and potential decrease.</span>
          <button class="secundario chico" onClick=${() => { w.confirma = false; avisar(); }}>No</button>
          <button class="peligro chico" onClick=${() => { mandar({ t: 'renacer', k: w.k, reencarnar: true }); w.confirma = false; avisar(); }}>Reincarnate</button></div>`
        : html`<div class="sm-pie"><span class="tenue chico-txt">${w.energia >= 100 ? 'Reincarnation is possible now.' : 'Reincarnation opens at 100 energy.'}</span><span class="espacio"></span>
          <button class="secundario" disabled=${!po} onClick=${() => mandar({ t: 'renacer', k: w.k, pocion: w.pocion, mezcla: w.mezcla || 0 })}>Infuse</button>
          <button class="principal" disabled=${w.energia < 100} onClick=${() => { w.confirma = true; avisar(); }}>Reincarnate</button></div>`}
    </div>
  </${Ventana}>`;
}
function SecretosM() {
  const w = E.secretos;
  const cerrar = () => { E.secretos = null; avisar(); };
  return html`<${Ventana} id="secretos_m" clase="secrets" titulo="Pet Secrets" ancho=${470} x0=${500} y0=${120} cerrar=${cerrar}>
    <div class="dc">
      <p class="tenue chico-txt">Each reincarnation opens one more slot. Drag a learned secret into an open slot; right click removes it.</p>
      <div class="sx-casillas">${Array.from({ length: 10 }, (_, i) => { const x = w.casillas[i], abierta = i < w.renac;
        return html`<div class=${'sc-casilla' + (abierta ? '' : ' bloqueada')} onDragOver=${(ev) => ev.preventDefault()}
            onDrop=${(ev) => { ev.preventDefault(); const hz = ev.dataTransfer.getData('text/x-secreto-pet'); if (hz !== '' && abierta) mandar({ t: 'secreto', uid: w.uid, casilla: i, hz: +hz }); }}
            onContextMenu=${(ev) => { ev.preventDefault(); if (x) mandar({ t: 'secreto', uid: w.uid, casilla: i, hz: 0 }); }}
            onMouseMove=${(ev) => tip(ev, x ? tipSec(x) : abierta ? 'Drag a learned secret here.' : 'This slot is not open yet: reincarnate the pet.')} onMouseLeave=${() => tip(null)}>
          ${!abierta ? '🔒' : x ? html`<img src=${iconoSkill(x.icono)} /><span class="sc-nv">${x.nivel}</span>` : ''}</div>`; })}</div>
      <h5 class="sx-h">Learned secrets</h5>
      <div class="sx-lista">${w.lista.map((x) => html`<div class="sx-sec" draggable="true" onDragStart=${(ev) => { tip(null); ev.dataTransfer.setData('text/x-secreto-pet', String(x.hz)); }}
          onMouseMove=${(ev) => tip(ev, tipSec(x))} onMouseLeave=${() => tip(null)}>
        <img src=${iconoSkill(x.icono)} /><div><b>${x.nombre}</b><span class="tenue">Lv ${x.nivel}${x.capa ? ` · slot Lv.${x.capa}+` : ''}</span></div></div>`)}
        ${!w.lista.length ? html`<div class="tenue pm-vacio">No secrets learned yet. Secret books teach them.</div>` : ''}</div>
    </div>
  </${Ventana}>`;
}
function CrianzaM() {
  const w = E.crianza;
  const cerrar = () => { E.crianza = null; avisar(); };
  const resta = Math.max(0, Math.round(w.conv - (performance.now() - w.desde) / 1000));
  const lleno = w.energia >= w.necesita;
  const pet = w.pet != null && E.bolsa.bolsa[w.pet];
  const hh = Math.floor(resta / 3600), mm = Math.floor((resta % 3600) / 60), ss = resta % 60;
  const soltar = (k) => { const it = E.bolsa.bolsa[k]; if (it && it.mascota && it.mascota.cria) { w.pet = k; avisar(); } else aviso('This pet cannot be used as an energy source.', 'malo'); };
  return html`<${Ventana} id="crianza_m" clase="beasts" titulo="Fantasy Beast Egg" ancho=${460} x0=${980} y0=${120} cerrar=${cerrar}>
    <div class="dc">
      <div class="cz-posibles"><span class="tenue chico-txt">It can hatch into</span>
        <div class="cz-lista">${w.posibles.map((p) => html`<div class="sc-mini" onMouseMove=${(ev) => tip(ev, p.nombre)} onMouseLeave=${() => tip(null)}><img src=${iconoItem(p.icono)} /></div>`)}</div></div>
      <div class="pm-barra ini" style="height:20px"><i style=${`width:${Math.min(100, (100 * w.energia) / Math.max(1, w.necesita))}%`}></i><span>Energy ${w.energia} / ${w.necesita}</span></div>
      ${lleno ? html`<div class="rf-aviso" style="color:#bbf7d0;background:rgba(74,222,128,.12)">The beast is ready to wake up!</div>`
        : resta > 0 ? html`<div class="cz-reloj"><span class="tenue">${w.este ? 'This egg is converting energy' : 'Another egg is converting energy'}</span>
            <b>${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}</b></div>`
        : html`<div class="dc-centro"><${Hueco} titulo="Pet to sacrifice" soltar=${soltar} quitar=${() => { w.pet = null; avisar(); }}
            ayuda="Click or drop a pet from your backpack. It becomes energy and cannot be recovered.">${pet ? html`<img src=${iconoItem(pet.icono)} />` : null}</${Hueco}>
          ${pet && pet.mascota.cria ? html`<div class="cz-eval"><b>${pet.mascota.nombre}</b><span>Energy ${pet.mascota.cria[0]}</span><span>Fusion bonus +${pet.mascota.cria[1]}</span>
            <span class="verde">Total ${pet.mascota.cria[0] + pet.mascota.cria[1]}</span></div>` : ''}</div>`}
      ${w.confirma && pet ? html`<div class="dc-conf"><span>Use ${pet.mascota.nombre} as the energy source? It cannot be retrieved.</span>
          <button class="secundario chico" onClick=${() => { w.confirma = false; avisar(); }}>No</button>
          <button class="peligro chico" onClick=${() => { mandar({ t: 'crianza', huevo: w.k, mascota: w.pet }); w.pet = null; w.confirma = false; avisar(); }}>Convert</button></div>`
        : html`<div class="sm-pie"><span class="espacio"></span>
          ${lleno ? html`<button class="principal" onClick=${() => mandar({ t: 'crianza', huevo: w.k, despertar: true })}>Wake it up</button>`
            : html`<button class="principal" disabled=${!pet || resta > 0} onClick=${() => { w.confirma = true; avisar(); }}>Convert energy</button>`}</div>`}
    </div>
  </${Ventana}>`;
}

export function MascotasAvWnds() {
  if (esModerno()) return html`${E.renacer ? html`<${RenacerM} />` : ''}${E.secretos ? html`<${SecretosM} />` : ''}${E.crianza ? html`<${CrianzaM} />` : ''}`;
  return html`<${RenacerWnd} /><${SecretosWnd} /><${CrianzaWnd} />`;
}
