"""Un renderizador 3D chico, en numpy, para pintar el arte propio de REMAO (personajes, monstruos, objetos del mapa,
iconos) sin depender de nada externo.

No traza rayos: cada primitiva se proyecta en ortografica y se escribe en un z-buffer con su profundidad, normal,
color y numero de pieza, calculados analiticamente en su recuadro de pantalla. Primitivas:
  - elipsoide (centro, semiejes, rotacion): cabezas, cuerpos, manos, pelo, babosas...
  - capsula (dos puntos y dos radios): brazos, piernas, ramas (se arma con esferas a lo largo del eje)
  - triangulo (tres puntos): hojas de espada, capas, alas de sombrero, techos (dos caras)
  - caja redondeada como malla de triangulos (caja())
Despues se sombrea con bandas (toon: sombra, base y luz), un borde de luz y la linea de contorno marron donde
cambia la pieza o salta la profundidad, como el arte de los juegos de esa epoca. Se pinta al triple de tamano y
se reduce, asi el borde queda suave.

Uso: escena = Escena(); escena.elipsoide(...); img = escena.render(yaw, pitch, escala, ancho, alto, origen)
"""
import math

import numpy as np

LINEA = np.array([74, 44, 40], dtype=np.float32) / 255     # el marron de la linea de contorno


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def hexa(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255


class Escena:
    def __init__(self):
        self.prims = []
        self._id = 0
        self._piezas = {}
        self.capa = 'cuerpo'          # la capa del muneco de papel de lo que se agrega (cuerpo, pelo, ropa, arma...)
        self._capas = {}
        self.ocultar = set()          # capas que estan en la escena (para tapar) pero no se dibujan

    def _capa(self):
        if self.capa not in self._capas:
            self._capas[self.capa] = len(self._capas) + 1
        return self._capas[self.capa]

    def _nuevo_id(self, pieza):
        """Cada pieza con nombre (o cada primitiva suelta) tiene su numero: el contorno se dibuja entre piezas."""
        if pieza is None or pieza not in self._piezas:
            self._id += 1
            if pieza is not None:
                self._piezas[pieza] = self._id
            return self._id
        return self._piezas[pieza]

    # ------------------------------------------------------------------ primitivas
    def elipsoide(self, c, r, color, R=None, pieza=None, brillo=0.0, linea=True):
        """c: centro; r: semiejes (x, y, z) en el espacio local; R: rotacion 3x3 local -> mundo."""
        r = np.array(r if hasattr(r, '__len__') else (r, r, r), dtype=np.float64)
        self.prims.append(('e', np.array(c, dtype=np.float64), r, np.eye(3) if R is None else np.array(R),
                           hexa(color) if isinstance(color, str) else np.array(color, dtype=np.float32),
                           self._nuevo_id(pieza), brillo, linea, self._capa()))

    def esfera(self, c, r, color, **k):
        self.elipsoide(c, (r, r, r), color, **k)

    def capsula(self, a, b, ra, rb, color, pieza=None, **k):
        a, b = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
        pieza = self._nuevo_id(pieza)
        largo = np.linalg.norm(b - a)
        n = max(2, int(largo / (min(ra, rb) * 0.35)) + 1)
        for i in range(n):
            t = i / (n - 1)
            self.esfera(a + (b - a) * t, ra + (rb - ra) * t, color, pieza=pieza, **k)

    def triangulo(self, p0, p1, p2, color, pieza=None, brillo=0.0, linea=True):
        self.prims.append(('t', np.array([p0, p1, p2], dtype=np.float64),
                           hexa(color) if isinstance(color, str) else np.array(color, dtype=np.float32),
                           self._nuevo_id(pieza), brillo, linea, self._capa()))

    def poligono(self, puntos, color, pieza=None, **k):
        """Un poligono convexo plano (abanico de triangulos)."""
        pieza = self._nuevo_id(pieza)
        for i in range(1, len(puntos) - 1):
            self.triangulo(puntos[0], puntos[i], puntos[i + 1], color, pieza=pieza, **k)

    def caja(self, c, medio, color, R=None, pieza=None, **k):
        """Caja (centro, medio largo por eje, rotacion)."""
        R = np.eye(3) if R is None else np.array(R)
        c = np.array(c, dtype=np.float64)
        hx, hy, hz = medio
        v = [c + R @ np.array([sx * hx, sy * hy, sz * hz]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        pieza = self._nuevo_id(pieza)
        for f in caras:
            self.poligono([v[i] for i in f], color, pieza=pieza, **k)

    # ------------------------------------------------------------------ render
    def render(self, yaw, pitch=0.6, escala=1.0, ancho=128, alto=128, origen=(0.5, 0.85), super_=3,
               luz=(-0.5, 0.8, 0.6), contorno=1.0, rim=0.35, capas=None, emision=None):
        """Devuelve un array RGBA float32 (alto, ancho, 4) premultiplicado no, alfa recto.
        yaw: giro del modelo (0 = de frente); pitch: inclinacion de la camara (positivo = desde arriba);
        escala: px por unidad; origen: donde cae el (0,0,0) del mundo, en fraccion del lienzo."""
        S = super_
        W, H = ancho * S, alto * S
        k = escala * S
        V = rot_x(pitch) @ rot_y(yaw)                # mundo -> camara (la camara mira hacia -z)
        ox, oy = origen[0] * W, origen[1] * H
        prof = np.full((H, W), -1e9, dtype=np.float32)
        nor = np.zeros((H, W, 3), dtype=np.float32)
        col = np.zeros((H, W, 3), dtype=np.float32)
        pid = np.zeros((H, W), dtype=np.int32)
        bri = np.zeros((H, W), dtype=np.float32)
        lin = np.ones((H, W), dtype=np.bool_)
        cap = np.zeros((H, W), dtype=np.int16)
        self._cap = cap
        for p in self.prims:
            if p[0] == 'e':
                self._elipsoide(p, V, k, ox, oy, W, H, prof, nor, col, pid, bri, lin)
            else:
                self._triangulo(p, V, k, ox, oy, W, H, prof, nor, col, pid, bri, lin)
        cubierto = prof > -1e8
        # sombreado en bandas
        L = np.array(luz, dtype=np.float32)
        L /= np.linalg.norm(L)
        Lc = (rot_x(pitch) @ L).astype(np.float32)     # la luz sigue a la camara (iluminacion de estudio)
        nl = np.einsum('hwc,c->hw', nor, Lc)
        tono = np.where(nl > 0.55, 1.12, np.where(nl > 0.05, 1.0, np.where(nl > -0.35, 0.80, 0.66)))
        # transicion suave entre bandas (no del todo dura, como el aerografo de los splash)
        suave = 0.85 + 0.15 * np.clip(nl * 0.5 + 0.5, 0, 1)
        f = (tono * 0.8 + suave * 0.2)[..., None]
        rgb = col * f
        # brillo especular duro (metal, ojos)
        H_ = Lc + np.array([0, 0, 1], dtype=np.float32)
        H_ /= np.linalg.norm(H_)
        esp = np.clip(np.einsum('hwc,c->hw', nor, H_), 0, 1) ** 40
        rgb += (bri * (esp > 0.35))[..., None] * 0.65
        # borde de luz (contraluz celeste del lado contrario)
        borde = np.clip(1 - np.abs(nor[..., 2]), 0, 1) ** 3
        lado = np.clip(-nor[..., 0] * 0.3 + nor[..., 1] * 0.7, 0, 1)
        rgb += (borde * lado * rim)[..., None] * np.array([0.75, 0.85, 1.0], dtype=np.float32)
        if emision is not None:
            em = bri >= 2.0                       # brillo >= 2: luz propia (cristales, llamas): sin sombra
            rgb = np.where(em[..., None], col * 1.08, rgb)
        rgb = np.clip(rgb, 0, 1)
        # contorno: cambia la pieza o salta la profundidad (y el borde exterior)
        if contorno:
            dz = np.zeros((H, W), dtype=np.bool_)
            for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
                a = np.roll(np.roll(pid, dy, 0), dx, 1)
                za = np.roll(np.roll(prof, dy, 0), dx, 1)
                la = np.roll(np.roll(lin, dy, 0), dx, 1)
                corte = (a != pid) & (lin | la)
                corte |= np.abs(za - prof) > 0.12 * k
                dz |= corte
            dz &= cubierto | np.roll(cubierto, 1, 0) | np.roll(cubierto, 1, 1)
            # engrosar un poco (al triple de tamano: ~1 px final)
            g = int(max(1, round(S * 0.6 * contorno)))
            m = dz.copy()
            for _ in range(g - 1):
                m |= np.roll(m, 1, 0) | np.roll(m, 1, 1)
            oscuro = np.clip(col * 0.35 + LINEA * 0.65, 0, 1)
            rgb = np.where(m[..., None] & cubierto[..., None], oscuro, rgb)
            # el borde exterior: los pixeles vacios pegados al dibujo
            fuera = (~cubierto) & m
            rgb = np.where(fuera[..., None], LINEA, rgb)
            if capas is not None:
                # cada pixel de linea va a la capa que queda mas adelante a su alrededor (la linea de la armadura
                # sobre el cuerpo es de la armadura, el borde exterior de lo que bordea)
                pz = np.where(cubierto, prof, -1e9)
                for _ in range(g + 1):
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        zc = np.roll(np.roll(pz, dy, 0), dx, 1)
                        cc = np.roll(np.roll(cap, dy, 0), dx, 1)
                        toma = m & (zc > pz + 0.02 * k) & (cc > 0)
                        cap = np.where(toma, cc, cap)
                        pz = np.where(toma, zc, pz)
            cubierto = cubierto | fuera
        if capas is not None:
            out = {}
            for nombre in capas:
                i = self._capas.get(nombre)
                sel = cubierto & (cap == i) if i else np.zeros_like(cubierto)
                out[nombre] = _reducir(np.concatenate([rgb, sel[..., None].astype(np.float32)], axis=2), alto, ancho, S)
            return out
        rgba = np.concatenate([rgb, cubierto[..., None].astype(np.float32)], axis=2)
        # reducir: promedio por bloques, con el color pesado por el alfa
        rgba = rgba.reshape(alto, S, ancho, S, 4)
        a = rgba[..., 3].mean(axis=(1, 3))
        c = (rgba[..., :3] * rgba[..., 3:4]).sum(axis=(1, 3)) / np.maximum(rgba[..., 3:4].sum(axis=(1, 3)), 1e-6)
        return np.concatenate([c, a[..., None]], axis=2)

    def _elipsoide(self, p, V, k, ox, oy, W, H, prof, nor, col, pid, bri, lin):
        _, c, r, R, color, i, brillo, linea, ca = p
        M = V @ R                                       # local -> camara
        cc = V @ c
        # recuadro: el radio mayor alcanza
        rm = r.max()
        x0 = int(max(0, math.floor(ox + (cc[0] - rm) * k)))
        x1 = int(min(W, math.ceil(ox + (cc[0] + rm) * k) + 1))
        y0 = int(max(0, math.floor(oy - (cc[1] + rm) * k)))
        y1 = int(min(H, math.ceil(oy - (cc[1] - rm) * k) + 1))
        if x0 >= x1 or y0 >= y1:
            return
        xs = (np.arange(x0, x1, dtype=np.float64) + 0.5 - ox) / k
        ys = -(np.arange(y0, y1, dtype=np.float64) + 0.5 - oy) / k
        X, Y = np.meshgrid(xs, ys)
        # rayo: p = (X, Y, t) en camara, direccion (0,0,1). En local: q = Minv (p - cc)
        Mi = np.linalg.inv(M)
        D = Mi @ np.array([0, 0, 1.0])
        P0 = np.stack([X - cc[0], Y - cc[1], -cc[2] * np.ones_like(X)], -1) @ Mi.T   # punto con t=0
        Dn = D / r
        Pn = P0 / r
        a = (Dn ** 2).sum()
        b = 2 * (Pn * Dn).sum(-1)
        cq = (Pn ** 2).sum(-1) - 1
        disc = b * b - 4 * a * cq
        hit = disc >= 0
        if not hit.any():
            return
        t = (-b + np.sqrt(np.where(hit, disc, 0))) / (2 * a)     # la cara de adelante (z mas grande = mas cerca)
        z = t                                                     # profundidad en camara (+z hacia el que mira)
        reg = prof[y0:y1, x0:x1]
        gana = hit & (z * k > reg)
        if not gana.any():
            return
        q = P0 + t[..., None] * D                                 # punto en local
        n = q / (r ** 2)
        n = n @ M.T
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        reg[gana] = (z * k)[gana]
        nor[y0:y1, x0:x1][gana] = n[gana].astype(np.float32)
        col[y0:y1, x0:x1][gana] = color
        pid[y0:y1, x0:x1][gana] = i
        bri[y0:y1, x0:x1][gana] = brillo
        lin[y0:y1, x0:x1][gana] = linea
        self._cap[y0:y1, x0:x1][gana] = ca

    def _triangulo(self, p, V, k, ox, oy, W, H, prof, nor, col, pid, bri, lin):
        _, v, color, i, brillo, linea, ca = p
        vc = v @ V.T
        sx = ox + vc[:, 0] * k
        sy = oy - vc[:, 1] * k
        x0 = int(max(0, math.floor(sx.min())))
        x1 = int(min(W, math.ceil(sx.max()) + 1))
        y0 = int(max(0, math.floor(sy.min())))
        y1 = int(min(H, math.ceil(sy.max()) + 1))
        if x0 >= x1 or y0 >= y1:
            return
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        (ax, bx, cx), (ay, by, cy) = sx, sy
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            return
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        w2 = 1 - w0 - w1
        dentro = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not dentro.any():
            return
        z = (w0 * vc[0, 2] + w1 * vc[1, 2] + w2 * vc[2, 2]) * k
        reg = prof[y0:y1, x0:x1]
        gana = dentro & (z > reg)
        if not gana.any():
            return
        n = np.cross(vc[1] - vc[0], vc[2] - vc[0])
        n /= np.linalg.norm(n) + 1e-9
        if n[2] < 0:
            n = -n                                      # dos caras: siempre hacia la camara
        reg[gana] = z[gana]
        nor[y0:y1, x0:x1][gana] = n.astype(np.float32)
        col[y0:y1, x0:x1][gana] = color
        pid[y0:y1, x0:x1][gana] = i
        bri[y0:y1, x0:x1][gana] = brillo
        lin[y0:y1, x0:x1][gana] = linea
        self._cap[y0:y1, x0:x1][gana] = ca


def _reducir(rgba, alto, ancho, S):
    rgba = rgba.reshape(alto, S, ancho, S, 4)
    a = rgba[..., 3].mean(axis=(1, 3))
    c = (rgba[..., :3] * rgba[..., 3:4]).sum(axis=(1, 3)) / np.maximum(rgba[..., 3:4].sum(axis=(1, 3)), 1e-6)
    return np.concatenate([c, a[..., None]], axis=2)


def a_png(rgba, ruta=None):
    from PIL import Image
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')
    if ruta:
        im.save(ruta)
    return im
