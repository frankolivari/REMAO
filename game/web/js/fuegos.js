// Los fuegos artificiales de San Valentin (EVENT_ACT_VALENTINE_FIRE 105 [TAG centro, puntos 1..5], mapas 3 y 9): el
// servidor manda los puntos y aca se dibujan cohetes que suben y revientan en corazones de chispas. Es solo del cliente
// (no hay un efecto de magic.so para esto en los datos; la forma y los colores son nuestros).
import { al } from './network.js';
import { ganchosEscena } from './scene.js';
import { CASILLA } from './graphics.js';

const cohetes = [];
const COLORES = ['#ff5c8a', '#ffd166', '#ff8fab', '#c77dff', '#ffffff', '#ff4d6d'];
al('fuegos', (m) => {
  const t = performance.now();
  (m.puntos || []).forEach(([x, y], i) => {
    for (let k = 0; k < 3; k++) {
      cohetes.push({ x: x * CASILLA + (Math.random() - 0.5) * 40, y: y * CASILLA, t0: t + i * 260 + k * 700, alto: 150 + Math.random() * 90,
        color: COLORES[(i + k) % COLORES.length], corazon: (i + k) % 2 === 0 });
    }
  });
});
const SUBE = 700, REVIENTA = 1300;
ganchosEscena.carteles.push((ctx, ahora) => {
  for (let i = cohetes.length - 1; i >= 0; i--) {
    const c = cohetes[i], t = ahora - c.t0;
    if (t < 0) continue;
    if (t > SUBE + REVIENTA) { cohetes.splice(i, 1); continue; }
    ctx.save();
    if (t < SUBE) {                                   // la estela que sube
      const f = t / SUBE, y = c.y - c.alto * (1 - (1 - f) * (1 - f));
      ctx.fillStyle = '#fff6d5';
      ctx.globalAlpha = 0.9;
      ctx.beginPath(); ctx.arc(c.x, y, 2.2, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 0.35;
      ctx.fillRect(c.x - 0.8, y, 1.6, 18);
    } else {                                          // la explosion: 28 chispas en circulo o en corazon
      const f = (t - SUBE) / REVIENTA, cy = c.y - c.alto;
      ctx.globalAlpha = Math.max(0, 1 - f * f);
      ctx.fillStyle = c.color;
      ctx.shadowColor = c.color; ctx.shadowBlur = 8;
      const r = 12 + 60 * (1 - (1 - f) * (1 - f));
      for (let k = 0; k < 28; k++) {
        const a = (k / 28) * Math.PI * 2;
        let dx = Math.cos(a), dy = Math.sin(a);
        if (c.corazon) {                              // la curva del corazon (16 sin^3, 13 cos - 5 cos2 - 2 cos3 - cos4)
          dx = (16 * Math.sin(a) ** 3) / 17;
          dy = -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 17;
        }
        ctx.beginPath(); ctx.arc(c.x + dx * r, cy + dy * r + f * 20, 2.4 * (1 - f * 0.6), 0, Math.PI * 2); ctx.fill();
      }
    }
    ctx.restore();
  }
});
