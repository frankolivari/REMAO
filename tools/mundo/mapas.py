"""Arma los cuatro mapas del mundo propio: suelo (pinceles por casilla), paso (lo que bloquea), objetos y el radar.

    python3 tools/mundo/mapas.py

Lee game/mundo/datos/mapas.json y npcs.json (donde van los NPC, los generadores, los puntos y los portales: eso
queda libre) y escribe game/mundo/arte/mapas/<id>/{info.json, suelo.bin, paso.bin, objetos.json, fondo.png}.
"""
import json
import math
import pathlib
import struct
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'arte3d'))
import objetos as OB  # noqa: E402
from png import png_bytes  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / 'game' / 'mundo' / 'arte'
DATOS = RAIZ / 'game' / 'mundo' / 'datos'
BLOQUEA, FUERA = 1, 2
# pinceles (tools/mundo/pinceles.py)
PASTO, BOSQUE, TIERRA, ADOQUIN, SECO, ROJA, AGUA, BALDOSA, VACIO, LAVA, FLORES, MADERA = range(1, 13)
NO_PISABLE = {AGUA, VACIO, LAVA}


class Mapa:
    def __init__(self, m, npcs, semilla):
        self.m = m
        self.W, self.H = m['ancho'], m['alto']
        self.suelo = np.full((self.H, self.W), PASTO, np.uint16)
        self.bloq = np.zeros((self.H, self.W), np.uint8)
        self.reservado = np.zeros((self.H, self.W), bool)   # no se pone nada encima (caminos, NPC, puntos)
        self.objetos = []
        self.r = np.random.default_rng(semilla)
        y, x = np.mgrid[0:self.H, 0:self.W]
        self.X, self.Y = x, y
        for n in npcs:
            if n['mapa'] == m['id']:
                self.reservar(n['x'], n['y'], 2)
        for casillas in (m.get('puntos') or {}).values():
            for x0, y0 in casillas:
                self.reservar(x0, y0, 1)
        for p in m.get('portales') or []:
            self.reservar(p['x'], p['y'], 3)

    # ------------------------------------------------------------ suelo
    def reservar(self, x, y, r):
        self.reservado |= (self.X - x) ** 2 + (self.Y - y) ** 2 <= r * r

    def circulo(self, x, y, r, pincel, ruido=0.0, reservar=False):
        d = np.sqrt((self.X - x) ** 2 + (self.Y - y) ** 2)
        if ruido:
            d = d + self._ruido(ruido)
        sel = d <= r
        self.suelo[sel] = pincel
        if reservar:
            self.reservado |= sel
        return sel

    def rect(self, x0, y0, x1, y1, pincel, reservar=False):
        self.suelo[y0:y1 + 1, x0:x1 + 1] = pincel
        if reservar:
            self.reservado[y0:y1 + 1, x0:x1 + 1] = True

    def camino(self, puntos, ancho, pincel, ruido=0.6, reservar=True):
        for (x0, y0), (x1, y1) in zip(puntos[:-1], puntos[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
            for i in range(n + 1):
                t = i / n
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                self.circulo(x, y, ancho / 2 + self.r.uniform(-ruido, ruido) * 0.5, pincel, reservar=reservar)

    def _ruido(self, amp):
        f = np.zeros((self.H, self.W))
        for _ in range(5):
            kx, ky = self.r.uniform(0.05, 0.25, 2)
            f += np.sin(self.X * kx + self.Y * ky + self.r.uniform(0, 6))
        return f / 5 * amp * 2

    def manchas(self, pincel, n, rmin, rmax, donde=None):
        for _ in range(n):
            x, y = self.r.integers(0, self.W), self.r.integers(0, self.H)
            if donde is not None and self.suelo[y, x] not in donde:
                continue
            d = np.sqrt((self.X - x) ** 2 + (self.Y - y) ** 2) + self._ruido(1.0)
            sel = (d <= self.r.uniform(rmin, rmax))
            if donde is not None:
                sel &= np.isin(self.suelo, list(donde))
            self.suelo[sel] = pincel

    # ------------------------------------------------------------ objetos
    def libre(self, x, y, pie):
        for dx, dy in pie:
            xx, yy = x + dx, y + dy
            if not (1 <= xx < self.W - 1 and 1 <= yy < self.H - 1):
                return False
            if self.bloq[yy, xx] or self.reservado[yy, xx] or self.suelo[yy, xx] in NO_PISABLE:
                return False
        return True

    def poner(self, seq, x, y, forzar=False, plano=None, espejo=0):
        pie = OB.pie(seq) or []
        if not forzar and not self.libre(x, y, pie or [(0, 0)]):
            return False
        for dx, dy in pie:
            if 0 <= x + dx < self.W and 0 <= y + dy < self.H:
                self.bloq[y + dy, x + dx] = BLOQUEA
        pl = OB.OBJETOS[seq][2] if plano is None else plano
        self.objetos.append([seq, x * 32 + 16, y * 32 + 24, pl, espejo, 0, 0, 0, 0, 0, 0])
        return True

    def sembrar(self, seqs, n, x0=0, y0=0, x1=None, y1=None, en=None, separacion=0):
        x1 = self.W - 1 if x1 is None else x1
        y1 = self.H - 1 if y1 is None else y1
        puestos = 0
        for _ in range(n * 6):
            if puestos >= n:
                break
            x, y = int(self.r.integers(x0, x1 + 1)), int(self.r.integers(y0, y1 + 1))
            if en is not None and self.suelo[y, x] not in en:
                continue
            if separacion and any(abs(o[1] // 32 - x) <= separacion and abs(o[2] // 32 - y) <= separacion for o in self.objetos[-200:]):
                continue
            seq = seqs[int(self.r.integers(0, len(seqs)))]
            if self.poner(seq, x, y, espejo=int(self.r.integers(0, 2))):
                puestos += 1
        return puestos

    def borde(self, seqs, grosor=3, cada=2):
        """Arboles o rocas en el borde del mapa (y todo el borde bloqueado, salvo los portales)."""
        for x in range(0, self.W, cada):
            for y in list(range(0, grosor)) + list(range(self.H - grosor, self.H)):
                self.poner(seqs[(x + y) % len(seqs)], x, y)
        for y in range(0, self.H, cada):
            for x in list(range(0, grosor)) + list(range(self.W - grosor, self.W)):
                self.poner(seqs[(x + y) % len(seqs)], x, y)

    def cerrar_borde(self):
        borde = np.zeros_like(self.reservado)
        borde[0, :] = borde[-1, :] = True
        borde[:, 0] = borde[:, -1] = True
        self.bloq[borde & ~self.reservado] |= BLOQUEA

    # ------------------------------------------------------------ salida
    def guardar(self):
        m = self.m
        d = ARTE / 'mapas' / str(m['id'])
        d.mkdir(parents=True, exist_ok=True)
        paso = self.bloq.copy()
        paso[np.isin(self.suelo, list(NO_PISABLE))] |= BLOQUEA
        paso[self.reservado & ~np.isin(self.suelo, list(NO_PISABLE))] &= ~np.uint8(BLOQUEA)
        (d / 'suelo.bin').write_bytes(self.suelo.astype('<u2').tobytes())
        (d / 'paso.bin').write_bytes(paso.astype(np.uint8).tobytes())
        self.objetos.sort(key=lambda o: (o[3], o[2]))
        (d / 'objetos.json').write_text(json.dumps({'objetos': self.objetos}, separators=(',', ':')))
        (d / 'info.json').write_text(json.dumps({'stage': m['id'], 'nombre': m['nombre'], 'ancho': self.W, 'alto': self.H,
                                                 'casilla': 32, 'fondo': f'smap/{m["id"]:03d}', 'musica': f'music/{m["musica"]}.ogg'}))
        (d / 'fondo.png').write_bytes(png_bytes(self.radar(paso)))
        return paso

    def radar(self, paso, k=4):
        colores = {}
        for n in range(1, 13):
            f = ARTE / 'pinceles' / f'{n}.png'
            from PIL import Image
            colores[n] = np.array(Image.open(f).convert('RGB')).reshape(-1, 3).mean(0)
        img = np.zeros((self.H, self.W, 3))
        for n, c in colores.items():
            img[self.suelo == n] = c
        img[(paso & BLOQUEA) > 0] *= 0.72
        img = np.repeat(np.repeat(img, k, 0), k, 1)
        for o in self.objetos:
            x, y = o[1] * k // 32, o[2] * k // 32
            c = (60, 110, 50) if o[0] <= 10 else (150, 90, 70) if 20 <= o[0] <= 25 else (90, 90, 100)
            img[max(0, y - 2):y + 1, max(0, x - 1):x + 2] = c
        return np.concatenate([np.clip(img, 0, 255).astype(np.uint8), np.full(img.shape[:2] + (1,), 255, np.uint8)], 2)


# ------------------------------------------------------------------ los mapas
def brightwater(M):
    M.manchas(FLORES, 14, 2, 4)
    # la plaza y los caminos
    M.circulo(40, 34, 9.5, ADOQUIN, ruido=0.4, reservar=True)
    M.camino([(40, 34), (60, 32), (83, 32)], 4.5, ADOQUIN)
    M.camino([(40, 26), (40, 21), (40, 0)], 3, TIERRA)
    M.camino([(31, 35), (20, 34), (0, 36)], 3, TIERRA)
    M.camino([(40, 43), (42, 52), (40, 63)], 3, TIERRA)
    M.camino([(22, 34), (22, 28)], 2.5, TIERRA)
    M.camino([(50, 30), (50, 20)], 2.5, TIERRA)
    M.camino([(56, 40), (48, 38)], 2, TIERRA)
    # el estanque del norte
    M.circulo(66, 12, 5, AGUA, ruido=0.8)
    for seq, x, y in ((26, 40, 31), (22, 40, 19), (23, 22, 24), (24, 50, 16), (25, 34, 37), (27, 27, 41),
                      (20, 16, 14), (21, 26, 50), (20, 54, 50), (21, 64, 22), (20, 12, 42), (21, 58, 8), (20, 22, 6),
                      (39, 78, 32)):
        M.poner(seq, x, y, forzar=True)
    for x, y in ((34, 27), (46, 27), (31, 40), (49, 40), (60, 29), (60, 35), (72, 29), (72, 35), (40, 46), (20, 31)):
        M.poner(28, x, y)
    for x, y in ((35, 29), (45, 29)):
        M.poner(35, x, y)
    # el corral de Pip
    for x in (58, 61):
        M.poner(29, x, 38)
        M.poner(29, x, 45)
    for y in (40, 43):
        M.poner(30, 63, y)
    for seq, x, y in ((31, 18, 26), (32, 25, 27), (31, 37, 39), (38, 30, 44), (33, 74, 36), (31, 47, 18), (32, 60, 42)):
        M.poner(seq, x, y)
    M.borde([1, 10, 2, 1, 3], grosor=3, cada=2)
    M.sembrar([1, 10, 4, 5, 3], 45, 3, 3, M.W - 4, M.H - 4, en={PASTO, FLORES}, separacion=1)
    M.sembrar([5, 4, 9], 25, 3, 3, M.W - 4, M.H - 4, en={PASTO, FLORES})


def whisperwood(M):
    M.suelo[:] = BOSQUE
    M.manchas(PASTO, 30, 3, 7)
    M.manchas(FLORES, 8, 2, 3, donde={PASTO})
    M.camino([(0, 44), (14, 44), (26, 40), (40, 46), (58, 46), (72, 40), (86, 34), (100, 30), (111, 30)], 3.2, TIERRA, ruido=1)
    M.camino([(72, 40), (80, 52), (90, 62), (96, 70)], 2.5, TIERRA, ruido=1)
    M.circulo(58, 44, 6, PASTO, ruido=0.8, reservar=True)
    M.circulo(98, 74, 6, PASTO, ruido=0.6, reservar=True)
    M.circulo(64, 80, 5.5, AGUA, ruido=1.2)
    M.circulo(24, 72, 4, AGUA, ruido=1.0)
    for seq, x, y in ((36, 63, 41), (37, 55, 44), (38, 52, 49), (31, 64, 46), (33, 15, 47), (33, 74, 37), (57, 3, 44),
                      (57, 108, 30)):
        M.poner(seq, x, y, forzar=True)
    # claros de los monstruos: menos arboles
    for z in M.m['zonas']:
        M.reservar(z['x'], z['y'], max(2, z['radio'] - 3))
    M.borde([2, 1, 3, 2], grosor=4, cada=2)
    M.sembrar([1, 2, 3, 10, 2], 420, en={BOSQUE, PASTO}, separacion=1)
    M.sembrar([4, 5, 6, 8, 9], 120, en={BOSQUE, PASTO})
    M.sembrar([7], 14, en={BOSQUE})


def estepa(M):
    M.suelo[:] = SECO
    M.manchas(ROJA, 26, 3, 8)
    M.camino([(0, 30), (12, 31), (24, 38), (30, 42)], 3.2, TIERRA, ruido=1)
    M.camino([(30, 42), (44, 50), (62, 58), (78, 66), (92, 74), (98, 80)], 3.2, TIERRA, ruido=1)
    M.circulo(29, 38, 7, TIERRA, ruido=0.8, reservar=True)
    for (x, y, r) in ((92, 58, 3.5), (80, 64, 2.5), (100, 50, 3), (64, 46, 2.2)):
        M.circulo(x, y, r, LAVA, ruido=0.8)
    for seq, x, y in ((36, 24, 33), (36, 34, 33), (37, 29, 40), (38, 22, 40), (32, 36, 37), (31, 20, 36), (44, 40, 32),
                      (56, 98, 78), (57, 3, 30), (33, 40, 46)):
        M.poner(seq, x, y, forzar=True)
    for z in M.m['zonas']:
        M.reservar(z['x'], z['y'], max(2, z['radio'] - 4))
    M.borde([41, 45, 40, 41], grosor=3, cada=2)
    M.sembrar([43], 12, 70, 40, 108, 80, en={SECO, ROJA}, separacion=2)
    M.sembrar([40, 41, 42, 45, 42, 44], 200, en={SECO, ROJA}, separacion=1)


def cripta(M):
    M.suelo[:] = VACIO
    salas = [(30, 60, 42, 70), (10, 50, 25, 62), (47, 50, 62, 62), (28, 34, 44, 52), (8, 28, 22, 44), (50, 26, 64, 44),
             (12, 12, 24, 22), (48, 10, 60, 22), (27, 3, 45, 24)]
    pasillos = [(34, 70, 38, 75), (26, 64, 29, 66), (43, 64, 46, 66), (34, 53, 38, 59), (14, 45, 17, 49), (23, 38, 27, 40),
                (55, 45, 58, 49), (45, 36, 49, 38), (16, 23, 19, 27), (16, 27, 22, 29), (53, 23, 56, 25), (34, 25, 38, 33),
                (25, 8, 26, 10), (46, 8, 47, 10)]
    for x0, y0, x1, y1 in salas + pasillos:
        M.rect(x0, y0, x1, y1, BALDOSA)
    # muros: arriba de cada casilla de piso que tiene vacio al norte
    piso = M.suelo == BALDOSA
    for y in range(1, M.H):
        for x in range(1, M.W - 1, 2):
            if piso[y, x] and not piso[y - 1, x] and piso[y, x + 1]:
                M.objetos.append([52, x * 32 + 32, (y - 1) * 32 + 30, 1, 0, 0, 0, 0, 0, 0, 0])
    for seq, x, y in ((54, 36, 6), (53, 30, 9), (53, 42, 9), (53, 32, 63), (53, 41, 68), (53, 33, 49), (53, 39, 49),
                      (57, 36, 72), (53, 11, 31), (53, 63, 29)):
        M.poner(seq, x, y, forzar=True)
    for x, y in ((29, 14), (43, 14), (29, 20), (43, 20), (30, 37), (42, 37), (30, 45), (42, 45), (10, 31), (20, 31), (52, 29),
                 (62, 29), (12, 53), (23, 53), (49, 53), (60, 53), (14, 15), (22, 15), (50, 13), (58, 13)):
        M.poner(50, x, y)
    M.sembrar([51, 58, 55, 44], 40, en={BALDOSA})


def main():
    mapas = json.loads((DATOS / 'mapas.json').read_text())['mapas']
    npcs = json.loads((DATOS / 'npcs.json').read_text())['npcs']
    for m, f in zip(mapas, (brightwater, whisperwood, estepa, cripta)):
        M = Mapa(m, npcs, m['id'] * 17)
        f(M)
        M.cerrar_borde()
        paso = M.guardar()
        # control: los NPC, los puntos y los portales quedaron en casillas libres
        mal = [(n['nombre'], n['x'], n['y']) for n in npcs if n['mapa'] == m['id'] and paso[n['y'], n['x']] & BLOQUEA]
        for pid, cas in (m.get('puntos') or {}).items():
            mal += [(f'punto {pid}', x, y) for x, y in cas if paso[y, x] & BLOQUEA]
        for z in m.get('zonas') or []:
            if paso[z['y'], z['x']] & BLOQUEA:
                mal.append((f"zona {z['monstruo']}", z['x'], z['y']))
        # y que se llega caminando desde el punto 1 a todo
        x0, y0 = m['puntos']['1'][0]
        visto = np.zeros_like(paso, bool)
        pila = [(x0, y0)]
        visto[y0, x0] = True
        while pila:
            x, y = pila.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < M.W and 0 <= yy < M.H and not visto[yy, xx] and not paso[yy, xx] & BLOQUEA:
                    visto[yy, xx] = True
                    pila.append((xx, yy))
        lejos = [(n['nombre'], n['x'], n['y']) for n in npcs if n['mapa'] == m['id'] and not visto[n['y'], n['x']]]
        lejos += [(f"zona {z['monstruo']}", z['x'], z['y']) for z in m.get('zonas') or [] if not visto[z['y'], z['x']]]
        lejos += [('portal', p['x'], p['y']) for p in m.get('portales') or [] if not visto[p['y'], p['x']]]
        print(f"mapa {m['id']} {m['nombre']}: {len(M.objetos)} objetos, {visto.sum()} casillas alcanzables",
              'BLOQUEADOS: ' + str(mal) if mal else '', 'INALCANZABLES: ' + str(lejos) if lejos else '')


if __name__ == '__main__':
    main()
