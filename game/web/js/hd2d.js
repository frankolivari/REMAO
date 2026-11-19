// El filtro "HD-2D" (Options > HD-2D): el cuadro del juego (el lienzo 2D de scene.js) pasa por un shader de WebGL
// antes de verse. Lo que hace, todo suave para no tapar el arte de MAO:
//   - profundidad de campo tipo tilt-shift: arriba y abajo de la pantalla se desenfoca, el centro queda nitido
//   - bloom: lo brillante (luces, magias, el cielo) se derrama un poco
//   - color: un poco mas de saturacion y contraste, luces calidas y sombras frias
//   - viñeta
// El lienzo 2D sigue arriba (transparente) para el mouse y el cursor; el de WebGL va abajo y es el que se ve.
// Si la maquina no llega (mas de ~24 ms por cuadro de promedio) se apaga solo y avisa.
import { E, aviso, guardarAjustes, avisar } from './state.js';

const VS = `attribute vec2 p; varying vec2 uv; void main(){ uv = p * .5 + .5; uv.y = 1. - uv.y; gl_Position = vec4(p, 0., 1.); }`;
const FS = `precision mediump float;
varying vec2 uv;
uniform sampler2D t; uniform vec2 px; uniform float k, dof, bloom;
vec3 tap(vec2 o){ return texture2D(t, uv + o * px).rgb; }
vec3 brillo(vec3 s){ return s * smoothstep(.86, 1., dot(s, vec3(.299, .587, .114))); }
void main(){
  vec3 c = tap(vec2(0.));
  // profundidad de campo: el desenfoque crece hacia arriba y hacia abajo (banda nitida en el medio)
  float d = abs(uv.y - .52);
  float r = smoothstep(.20, .50, d) * 3.2 * dof;
  vec3 b = vec3(0.); vec3 hi = vec3(0.);
  const int N = 12;
  for (int i = 0; i < N; i++) {
    float a = float(i) * 6.2831853 / float(N);
    vec2 o = vec2(cos(a), sin(a));
    vec3 s1 = tap(o * max(r, .001));
    vec3 s2 = tap(o * 6.);
    vec3 s3 = tap(o * 12.);
    b += s1;
    hi += brillo(s2) + brillo(s3) * .6;
  }
  b /= float(N);
  c = mix(c, b, smoothstep(0., 1., r / 3.2));
  // bloom: lo que pasa de cierto brillo se derrama alrededor
  c += hi / float(N) * .32 * bloom;
  // color: saturacion, contraste, separacion calido / frio
  float l = dot(c, vec3(.299, .587, .114));
  c = mix(vec3(l), c, 1. + .12 * k);
  c = (c - .5) * (1. + .08 * k) + .5;
  c += k * (vec3(.018, .008, -.012) * smoothstep(.5, 1., l) + vec3(-.012, .0, .022) * (1. - smoothstep(0., .4, l)));
  // viñeta
  vec2 q = uv - .5;
  c *= 1. - k * .32 * smoothstep(.38, .9, length(q * vec2(1.2, 1.)));
  gl_FragColor = vec4(clamp(c, 0., 1.), 1.);
}`;

let gl = null, prog = null, tex = null, salida = null, loc = {}, fallo = false;
const tiempos = [];
let ultimo = 0, desde = 0;

function iniciar(lienzo) {
  salida = document.createElement('canvas');
  salida.id = 'lienzo-hd2d';
  Object.assign(salida.style, { position: 'fixed', inset: '0', width: '100vw', height: '100vh', display: 'block', pointerEvents: 'none', zIndex: '0',
    imageRendering: 'pixelated' });
  lienzo.parentNode.insertBefore(salida, lienzo);
  gl = salida.getContext('webgl', { alpha: false, antialias: false, premultipliedAlpha: false, preserveDrawingBuffer: false });
  if (!gl) { fallo = true; return false; }
  const sh = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  try {
    prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  } catch (e) { console.warn('hd2d', e); fallo = true; return false; }
  gl.useProgram(prog);
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const ap = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(ap); gl.vertexAttribPointer(ap, 2, gl.FLOAT, false, 0, 0);
  tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  for (const n of ['t', 'px', 'k', 'dof', 'bloom']) loc[n] = gl.getUniformLocation(prog, n);
  return true;
}

export const hd2dActivo = () => E.ajustes.hd2d !== false && !fallo && E.pantalla === 'juego';

// despues de pintar el cuadro 2D: lo pasa por el shader (o deja ver el lienzo normal si el filtro esta apagado)
export function postproceso(lienzo) {
  const activo = hd2dActivo();
  if (!activo) {
    ultimo = 0;
    if (salida) salida.style.display = 'none';
    lienzo.style.opacity = '';
    return;
  }
  if (!gl && !fallo && !iniciar(lienzo)) { lienzo.style.opacity = ''; return; }
  if (fallo) return;
  const t0 = performance.now();
  if (salida.width !== lienzo.width || salida.height !== lienzo.height) { salida.width = lienzo.width; salida.height = lienzo.height; }
  salida.style.display = 'block';
  lienzo.style.opacity = '0';
  gl.viewport(0, 0, salida.width, salida.height);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, lienzo);
  const k = Math.max(0, Math.min(1.5, E.ajustes.hd2dFuerza ?? 1));
  gl.uniform1i(loc.t, 0);
  gl.uniform2f(loc.px, 1 / salida.width, 1 / salida.height);
  gl.uniform1f(loc.k, k);
  gl.uniform1f(loc.dof, E.ajustes.hd2dDof === false ? 0 : k);
  gl.uniform1f(loc.bloom, k);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  // si el filtro solo se come mas de ~24 ms por cuadro, o los cuadros enteros tardan mas de ~45 ms (la subida de la
  // textura y el dibujo de WebGL no se ven en t0: sin GPU, con SwiftShader, el juego cae a 4 cuadros por segundo), se apaga
  const ahora = performance.now();
  tiempos.push(Math.max(ahora - t0, ultimo ? Math.min(200, ahora - ultimo) * 0.53 : 0));   // (tope: una pestaña en segundo plano)
  ultimo = ahora;
  if (!desde) desde = ahora;
  if (tiempos.length > 90 || (tiempos.length >= 8 && ahora - desde > 2500)) {
    desde = 0;
    const prom = tiempos.reduce((a, b) => a + b, 0) / tiempos.length;
    tiempos.length = 0;
    if (prom > 24) {
      E.ajustes.hd2d = false; guardarAjustes(); avisar();
      aviso('The HD-2D filter was turned off to keep the game smooth. You can turn it back on in Options → Graphics.', 'sistema');
    }
  }
}
