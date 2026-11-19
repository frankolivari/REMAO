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
import { tip } from './ui.js';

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
al('secretos', (m) => { E.secretos = { ...m, lista: (E.secretos && E.secretos.uid === m.uid && E.secretos.verLista) || false }; E.secretos.verLista = E.secretos.lista; });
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

export function MascotasAvWnds() {
  return html`<${RenacerWnd} /><${SecretosWnd} /><${CrianzaWnd} />`;
}
