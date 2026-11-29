"""Los personajes del mundo propio: un muneco de unas dos cabezas y media, armado con primitivas, en capas.

El esqueleto (esqueleto()) se calcula una vez por pose: cadera, pecho, cuello, cabeza, hombros, codos, manos,
rodillas y pies, cada uno con su rotacion. Despues cada capa del muneco de papel dibuja lo suyo encima:

    cuerpo   piel, cara, ojos y la ropa interior           (sprite 1000 chico, 1050 chica)
    pelo     el peinado (claro: el servidor lo tine)        (1001.. y 1051..)
    ropa     la armadura o la tunica, mangas, guantes, capa (200000 + look / 300000 + look)
    botas    las botas
    casco    sombreros, cascos, vinchas
    arma     lo que va en la mano derecha
    escudo   lo que va en la izquierda

Las coordenadas: y hacia arriba, los pies en y = 0, de frente mirando a +z. La derecha del personaje es -x.
"""
import math

import numpy as np

from motor import Escena, rot_x, rot_y, rot_z

PIEL = '#ffe3cf'
PIEL_S = '#f4c2a8'
PELO_BASE = '#f2efea'        # el pelo se pinta casi blanco y el servidor lo multiplica por el color elegido
LARGO_PIERNA = 0.27


def _v(*a):
    return np.array(a, dtype=np.float64)


class Pose:
    """Angulos en radianes. brazo: (adelante, afuera, codo); pierna: (adelante, rodilla)."""
    def __init__(self, **k):
        self.alto = 0.0
        self.torso = 0.0
        self.giro = 0.0
        self.cabeza = 0.0
        self.cabeza_l = 0.0
        self.brazo_d = (0.0, 0.12, 0.2)
        self.brazo_i = (0.0, 0.12, 0.2)
        self.pierna_d = (0.0, 0.0)
        self.pierna_i = (0.0, 0.0)
        self.tendido = 0.0
        self.sentado = 0.0
        self.mano_d = 0.0        # giro de la muneca derecha (apunta el arma)
        self.mano_i = 0.0
        self.capa_viento = 0.0   # cuanto vuela la capa (corriendo)
        self.ojos = 1.0          # 1 abiertos, 0 cerrados
        self.__dict__.update(k)


class Esqueleto:
    pass


def esqueleto(pose: Pose, genero='b') -> Esqueleto:
    s = Esqueleto()
    s.g = genero
    T = np.eye(3)
    base = _v(0, 0.05 + pose.alto, 0)
    if pose.tendido:
        T = rot_x(-pose.tendido * 1.5)
        base = base + _v(0, 0.02 * pose.tendido, pose.tendido * 0.72)      # el cuerpo tendido queda centrado
    if pose.sentado:
        base = base + _v(0, -pose.sentado * 0.30, 0)
    s.T, s.base = T, base
    s.W = lambda p: base + T @ p
    Rg = rot_y(pose.giro) @ rot_x(pose.torso)
    s.Rt = T @ Rg
    cad = _v(0, 2 * LARGO_PIERNA - 0.02, 0)
    s.cad = cad
    s.pecho = cad + Rg @ _v(0, 0.40, 0)
    s.cuello = s.pecho + Rg @ _v(0, 0.07, 0)
    Rc = rot_y(pose.giro) @ rot_x(pose.torso + pose.cabeza) @ rot_z(pose.cabeza_l)
    s.c_cab = s.cuello + Rc @ _v(0, 0.31, 0.02)
    s.Rh = T @ Rc
    s.cab = s.W(s.c_cab)
    s.H = lambda p: s.cab + s.Rh @ np.array(p, dtype=np.float64)
    ancho_h = 0.25 if genero == 'b' else 0.225
    s.brazos = {}
    for lado, ang, muneca in ((1, pose.brazo_d, pose.mano_d), (-1, pose.brazo_i, pose.mano_i)):
        h = s.pecho + rot_y(pose.giro) @ rot_x(pose.torso * 0.5) @ _v(-lado * ancho_h, -0.05, 0)
        adelante, afuera, codo = ang
        R = rot_y(pose.giro) @ rot_x(-adelante) @ rot_z(-lado * afuera)
        e = h + R @ _v(0, -0.23, 0)
        R2 = R @ rot_x(-codo)
        m = e + R2 @ _v(0, -0.21, 0)
        Rm = R2 @ rot_x(-muneca)
        s.brazos[lado] = (s.W(h), s.W(e), s.W(m), T @ R, T @ R2, T @ Rm)
    s.piernas = {}
    for lado, ang in ((1, pose.pierna_d), (-1, pose.pierna_i)):
        if pose.sentado:
            ang = (1.45 * pose.sentado, -1.5 * pose.sentado)
        adelante, rodilla = ang
        cx = cad + _v(-lado * 0.11, -0.02, 0)
        R = rot_x(-adelante)
        k = cx + R @ _v(0, -LARGO_PIERNA, 0)
        R2 = R @ rot_x(rodilla)
        p = k + R2 @ _v(0, -LARGO_PIERNA + 0.03, 0)
        s.piernas[lado] = (s.W(cx), s.W(k), s.W(p), T @ R, T @ R2)
    s.pose = pose
    return s


# ------------------------------------------------------------------ cuerpo
def cuerpo(e: Escena, s: Esqueleto, piel=PIEL, ojos='#3a6ad0', ropa_int=('#e9e4f2', '#4a4766')):
    e.capa = 'cuerpo'
    W, Rt = s.W, s.Rt
    chica = s.g == 'g'
    # piernas
    for lado, (cx, k, p, R, R2) in s.piernas.items():
        e.capsula(cx, k, 0.085, 0.07, piel, pieza=f'pierna{lado}')
        e.capsula(k, p, 0.07, 0.06, piel, pieza=f'pierna{lado}')
        e.elipsoide(p + R2 @ _v(0, -0.03, 0.035), (0.075, 0.055, 0.11), ropa_int[1], R=R2, pieza=f'zapato{lado}')
    # cadera y torso (con la ropa interior)
    e.elipsoide(W(s.cad + _v(0, 0.04, 0)), (0.215 if not chica else 0.225, 0.12, 0.16), ropa_int[1], R=s.T, pieza='short')
    hombros = 0.215 if not chica else 0.19
    e.elipsoide(W(s.cad) + Rt @ _v(0, 0.22, 0), (hombros, 0.25, 0.165), ropa_int[0], R=Rt, pieza='remera')
    if chica:
        e.elipsoide(W(s.cad) + Rt @ _v(0, 0.27, 0.07), (0.15, 0.08, 0.09), ropa_int[0], R=Rt, pieza='remera')
    # brazos
    for lado, (h, codo, mano, R, R2, Rm) in s.brazos.items():
        e.esfera(h, 0.08, piel, pieza=f'hombro{lado}')
        e.capsula(h, codo, 0.068, 0.058, piel, pieza=f'brazo{lado}')
        e.capsula(codo, mano, 0.058, 0.05, piel, pieza=f'brazo{lado}')
        e.elipsoide(mano, (0.065, 0.07, 0.06), piel, R=Rm, pieza=f'mano{lado}')
    # cuello y cabeza
    e.capsula(W(s.pecho), W(s.cuello), 0.06, 0.06, PIEL_S, pieza='cuello')
    cabeza(e, s, piel, ojos)


def cabeza(e, s, piel, ojos):
    H, R = s.H, s.Rh
    chica = s.g == 'g'
    e.elipsoide(s.cab, (0.34, 0.31, 0.31), piel, R=R, pieza='cara')
    e.elipsoide(H((0, -0.09, 0.04)), (0.285, 0.21, 0.265), piel, R=R, pieza='cara')
    # orejas
    for sx in (-1, 1):
        e.elipsoide(H((sx * 0.32, -0.04, -0.01)), (0.05, 0.075, 0.05), piel, R=R, pieza=f'oreja{sx}')
    ab = s.pose.ojos
    for sx in (-1, 1):
        if ab < 0.5:              # cerrados: una raya
            e.elipsoide(H((sx * 0.12, -0.07, 0.285)), (0.06, 0.012, 0.02), '#3a2530', R=R, pieza=f'ojo{sx}', linea=False)
            continue
        alto = 0.095 if not chica else 0.105
        e.elipsoide(H((sx * 0.12, -0.05, 0.27)), (0.068, alto, 0.04), '#ffffff', R=R, pieza=f'blanco{sx}', linea=False)
        e.elipsoide(H((sx * 0.115, -0.06, 0.29)), (0.056, alto * 0.86, 0.03), ojos, R=R, pieza=f'iris{sx}', linea=False)
        e.elipsoide(H((sx * 0.115, -0.045, 0.302)), (0.032, alto * 0.5, 0.02), '#1d1830', R=R, pieza=f'pupila{sx}', linea=False)
        e.esfera(H((sx * 0.115 - 0.025, -0.01, 0.318)), 0.022, '#ffffff', pieza=f'brillo{sx}', linea=False, brillo=2.0)
        e.esfera(H((sx * 0.115 + 0.02, -0.10, 0.312)), 0.011, '#ffffff', pieza=f'brillo2{sx}', linea=False, brillo=2.0)
        # parpado de arriba (la linea oscura gruesa del anime)
        e.elipsoide(H((sx * 0.12, 0.035, 0.29)), (0.075, 0.018, 0.03), '#3a2530', R=R @ rot_z(sx * 0.12),
                    pieza=f'parpado{sx}', linea=False)
        if chica:
            e.elipsoide(H((sx * 0.185, 0.03, 0.27)), (0.03, 0.012, 0.02), '#3a2530', R=R @ rot_z(sx * 0.6),
                        pieza=f'pestana{sx}', linea=False)
        # cejas
        e.elipsoide(H((sx * 0.12, 0.10, 0.285)), (0.05, 0.011, 0.02), '#6b4a3a', R=R @ rot_z(sx * -0.1),
                    pieza=f'ceja{sx}', linea=False)
    e.elipsoide(H((0, -0.20, 0.27)), (0.03, 0.012, 0.02), '#c0606a', R=R, pieza='boca', linea=False)
    for sx in (-1, 1):
        e.elipsoide(H((sx * 0.20, -0.14, 0.23)), (0.05, 0.025, 0.03), '#ffa8a8', R=R, pieza=f'rubor{sx}', linea=False)


# ------------------------------------------------------------------ pelo
def pelo(e, s, estilo='corto', color=PELO_BASE, bajo_casco=False):
    """bajo_casco: la variante para debajo de un sombrero o casco (sin puntas ni rodete arriba, mas pegado)."""
    e.capa = 'pelo'
    H, R = s.H, s.Rh
    c = color
    if bajo_casco and estilo in ('puntas', 'revuelto', 'rodete', 'corto', 'raya', 'atado'):
        estilo = {'rodete': 'largo_corto'}.get(estilo, 'nada')
    e.elipsoide(H((0, 0.06 if bajo_casco else 0.08, -0.07)), (0.35, 0.29, 0.32) if bajo_casco else (0.36, 0.31, 0.33),
                c, R=R, pieza='pelo')
    # nuca
    e.elipsoide(H((0, -0.08, -0.15)), (0.33, 0.26, 0.22), c, R=R, pieza='pelo')
    # flequillo: mechones en abanico
    n = 7
    for i in range(n):
        t = (i / (n - 1)) * 2 - 1
        largo = 0.13 + 0.04 * math.cos(t * 2.2) + (0.03 if i % 2 else 0)
        e.elipsoide(H((t * 0.25, 0.10 - largo * 0.55, 0.255 - abs(t) * 0.06)), (0.075, largo, 0.06), c,
                    R=R @ rot_z(-t * 0.30) @ rot_x(0.30), pieza='pelo')
    # costados (patillas)
    for sx in (-1, 1):
        e.elipsoide(H((sx * 0.31, -0.10, 0.07)), (0.075, 0.19, 0.10), c, R=R @ rot_z(sx * 0.10), pieza='pelo')
    if estilo in ('corto', 'nada'):
        pass
    elif estilo == 'largo_corto':
        for sx in (-1, 1):
            e.elipsoide(H((sx * 0.30, -0.28, 0.05)), (0.06, 0.18, 0.07), c, R=R, pieza='pelo')
    elif estilo == 'puntas':
        for i in range(7):
            a = -1.2 + i * 0.4
            base = (math.sin(a) * 0.24, 0.22, -0.06 + math.cos(a) * 0.06)
            punta = (math.sin(a) * 0.42, 0.40 + 0.05 * (i % 2), -0.20)
            e.capsula(H(base), H(punta), 0.11, 0.015, c, pieza='pelo')
        e.capsula(H((0, 0.05, -0.28)), H((0, -0.18, -0.45)), 0.13, 0.02, c, pieza='pelo')
    elif estilo == 'revuelto':
        for i, (x, y, z) in enumerate(((-.22, .27, .05), (.18, .30, .02), (0, .33, -.12), (-.30, .12, -.18),
                                       (.30, .10, -.16), (.05, .22, .18))):
            e.capsula(H((x * 0.6, y * 0.6, z * 0.6)), H((x * 1.35, y * 1.15, z * 1.2 - 0.04)), 0.10, 0.02, c, pieza='pelo')
    elif estilo == 'atado':          # cola corta atras
        e.esfera(H((0, 0.0, -0.36)), 0.07, '#5a4060', pieza='cinta')
        e.capsula(H((0, -0.02, -0.40)), H((0, -0.24, -0.50)), 0.10, 0.03, c, pieza='pelo')
    elif estilo == 'raya':          # raya al costado, flequillo largo de un lado
        e.elipsoide(H((-0.16, 0.0, 0.22)), (0.13, 0.22, 0.08), c, R=R @ rot_z(0.4), pieza='pelo')
    elif estilo == 'largo':
        e.elipsoide(H((0, -0.34, -0.20)), (0.34, 0.42, 0.15), c, R=R @ rot_x(0.10), pieza='pelo')
        for sx in (-1, 1):
            e.elipsoide(H((sx * 0.33, -0.36, -0.02)), (0.085, 0.30, 0.10), c, R=R @ rot_z(sx * 0.06), pieza='pelo')
    elif estilo == 'coleta':
        e.esfera(H((0, 0.14, -0.33)), 0.075, '#e24a6a', pieza='cinta')
        e.capsula(H((0, 0.08, -0.40)), H((0, -0.45, -0.55)), 0.13, 0.05, c, pieza='pelo')
    elif estilo == 'colitas':        # dos colitas
        for sx in (-1, 1):
            e.esfera(H((sx * 0.30, 0.12, -0.12)), 0.06, '#e24a6a', pieza=f'cinta{sx}')
            e.capsula(H((sx * 0.36, 0.08, -0.16)), H((sx * 0.50, -0.40, -0.20)), 0.11, 0.04, c, pieza='pelo')
    elif estilo == 'rodete':
        e.esfera(H((0, 0.32, -0.18)), 0.15, c, pieza='pelo')
        e.elipsoide(H((0, 0.24, -0.18)), (0.16, 0.035, 0.16), '#4a6ad0', R=R, pieza='cinta')
        for sx in (-1, 1):
            e.elipsoide(H((sx * 0.30, -0.28, 0.05)), (0.06, 0.18, 0.07), c, R=R, pieza='pelo')
    elif estilo == 'melena':         # corte carre
        e.elipsoide(H((0, -0.14, -0.06)), (0.37, 0.24, 0.32), c, R=R, pieza='pelo')
    # brillo del pelo (el anillo de luz)
    if bajo_casco:
        return
    e.elipsoide(H((0.02, 0.21, 0.16)), (0.19, 0.022, 0.08), '#ffffff', R=R @ rot_x(-0.55), pieza='brillo_pelo',
                linea=False)


# ------------------------------------------------------------------ ropa
def _tronco(e, s, color, grosor=0.0, alto=1.0, pieza='torso', brillo=0.0):
    chica = s.g == 'g'
    hombros = (0.215 if not chica else 0.19) + 0.02 + grosor
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.21 * alto + 0.01, 0.0), (hombros, 0.25 * alto + 0.012 + grosor, 0.175 + grosor),
                color, R=s.Rt, pieza=pieza, brillo=brillo)
    if chica:
        e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.27, 0.075), (0.155 + grosor, 0.085, 0.095), color, R=s.Rt, pieza=pieza,
                    brillo=brillo)


def _mangas(e, s, color, largo=1.0, grosor=0.012, puno=None, brillo=0.0):
    for lado, (h, codo, mano, R, R2, Rm) in s.brazos.items():
        e.esfera(h, 0.085 + grosor, color, pieza=f'manga{lado}', brillo=brillo)
        e.capsula(h, codo, 0.074 + grosor, 0.066 + grosor, color, pieza=f'manga{lado}', brillo=brillo)
        if largo > 0.5:
            fin = codo + (mano - codo) * min(1.0, largo - 0.5) * 2 * 0.8
            e.capsula(codo, fin, 0.066 + grosor, 0.06 + grosor, color, pieza=f'manga{lado}', brillo=brillo)
            if puno:
                e.esfera(fin, 0.07 + grosor, puno, pieza=f'puno{lado}', brillo=brillo)


def _guantes(e, s, color, brillo=0.0):
    for lado, (h, codo, mano, R, R2, Rm) in s.brazos.items():
        e.elipsoide(mano, (0.074, 0.078, 0.07), color, R=Rm, pieza=f'guante{lado}', brillo=brillo)
        e.capsula(codo + (mano - codo) * 0.55, mano, 0.064, 0.062, color, pieza=f'guante{lado}', brillo=brillo)


def _pantalon(e, s, color, hasta=1.0):
    for lado, (cx, k, p, R, R2) in s.piernas.items():
        e.capsula(cx, k, 0.093, 0.08, color, pieza=f'pant{lado}')
        if hasta > 0.5:
            e.capsula(k, k + (p - k) * (hasta - 0.5) * 2, 0.08, 0.07, color, pieza=f'pant{lado}')
    e.elipsoide(s.W(s.cad + _v(0, 0.04, 0)), (0.235, 0.135, 0.175), color, R=s.T, pieza='cadera')


def _falda(e, s, color, largo=0.28, ancho=0.34, cintura=0.06, borde=None, abierta=False):
    """Una falda o tunica de paneles: cuelga de la cintura y se abre."""
    n = 12
    c = s.cad + _v(0, cintura, 0)
    for i in range(n):
        if abierta and (i in (0, n - 1)):
            continue
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        pts = []
        for a, r, y, rz in ((a0, 0.22, 0.0, 0.17), (a1, 0.22, 0.0, 0.17), (a1, ancho, -largo, ancho * 0.8),
                            (a0, ancho, -largo, ancho * 0.8)):
            pts.append(s.W(c + _v(r * math.sin(a), y, rz * math.cos(a))))
        e.poligono(pts, color, pieza='falda')
        if borde:
            b0 = [s.W(c + _v(ancho * math.sin(a), -largo + 0.04 * k, ancho * 0.8 * math.cos(a))) for a, k in ((a0, 0), (a1, 0), (a1, 1), (a0, 1))]
            e.poligono(b0, borde, pieza='borde_falda')


def _cinto(e, s, color='#7a4a2e', hebilla='#f2c14e'):
    e.elipsoide(s.W(s.cad + _v(0, 0.10, 0)), (0.245, 0.04, 0.19), color, R=s.T, pieza='cinto')
    e.esfera(s.W(s.cad + _v(0, 0.10, 0.19)), 0.035, hebilla, pieza='hebilla', brillo=1.0)


def _hombreras(e, s, color, tam=1.0, brillo=0.8, borde=None):
    for lado, (h, codo, mano, R, R2, Rm) in s.brazos.items():
        e.elipsoide(h + s.Rt @ _v(-lado * 0.02, 0.05, 0), (0.12 * tam, 0.075 * tam, 0.115 * tam), color,
                    R=s.Rt @ rot_z(lado * 0.4), pieza=f'hombrera{lado}', brillo=brillo)
        if borde:
            e.elipsoide(h + s.Rt @ _v(-lado * 0.06, -0.0, 0), (0.08 * tam, 0.03 * tam, 0.11 * tam), borde,
                        R=s.Rt @ rot_z(lado * 0.7), pieza=f'borde_h{lado}', brillo=brillo)


def _capa(e, s, color, largo=0.55, ancho=0.26, forro=None):
    """Capa colgando de los hombros, por la espalda."""
    p = s.pose
    vuelo = p.capa_viento
    arriba = s.pecho + _v(0, -0.01, -0.13)
    filas = 4
    for i in range(-3, 3):
        for j in range(filas):
            x0, x1 = i / 3 * ancho, (i + 1) / 3 * ancho
            y0, y1 = -j / filas * largo, -(j + 1) / filas * largo
            def P(x, y):
                t = -y / largo
                return s.W(arriba + _v(x * (1 + t * 0.5), y, -0.03 - t * (0.12 + vuelo * 0.35) - abs(x) * 0.15))
            e.poligono([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], color, pieza='capa')
    e.elipsoide(s.W(arriba + _v(0, 0.02, 0.06)), (0.20, 0.05, 0.12), forro or color, R=s.Rt, pieza='cuello_capa')


ROPAS = {}


def ropa(nombre):
    def dec(f):
        ROPAS[nombre] = f
        return f
    return dec


@ropa('viajero')
def ropa_viajero(e, s):
    _pantalon(e, s, '#6a5a4a', 0.9)
    _tronco(e, s, '#cfae7e')
    _falda(e, s, '#b8915e', largo=0.15, ancho=0.29, borde='#8a6440')
    _mangas(e, s, '#cfae7e', largo=0.7)
    _cinto(e, s, '#6b4a30', '#c9a24e')
    e.elipsoide(s.W(s.pecho + _v(0, 0.0, 0)), (0.17, 0.05, 0.14), '#3f7a5a', R=s.Rt, pieza='bufanda')


@ropa('vanguardia')       # guerrero: placas de acero con azul
def ropa_vanguardia(e, s):
    acero, azul, oro = '#c8d2e0', '#2e5aa8', '#f0c75a'
    _pantalon(e, s, '#38406a', 1.0)
    _tronco(e, s, acero, grosor=0.02, brillo=0.9)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.24, 0.12), (0.12, 0.13, 0.07), azul, R=s.Rt, pieza='tabardo')
    e.esfera(s.W(s.cad) + s.Rt @ _v(0, 0.27, 0.19), 0.035, oro, pieza='gema', brillo=1.2)
    _falda(e, s, azul, largo=0.22, ancho=0.31, borde=oro)
    _mangas(e, s, acero, largo=1.0, grosor=0.02, brillo=0.8)
    _hombreras(e, s, acero, tam=1.25, borde=azul)
    _guantes(e, s, '#9aa6b8', brillo=0.8)
    _cinto(e, s, '#4a3a5a', oro)
    _capa(e, s, azul, largo=0.55, ancho=0.25, forro=acero)


@ropa('guardabosque')     # cazador: cuero verde con capucha
def ropa_guardabosque(e, s):
    verde, cuero, claro = '#4e8a4a', '#8a5a36', '#c9d68a'
    _pantalon(e, s, '#5b4a36', 1.0)
    _tronco(e, s, verde)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.22, 0.02), (0.22, 0.17, 0.18), cuero, R=s.Rt, pieza='chaleco')
    _falda(e, s, verde, largo=0.2, ancho=0.3, borde=claro, abierta=True)
    _mangas(e, s, '#e8dcc0', largo=0.95, puno=cuero)
    _guantes(e, s, cuero)
    _cinto(e, s, '#5b3a22', '#d8c070')
    # capucha caida sobre los hombros
    e.elipsoide(s.W(s.pecho + _v(0, -0.02, -0.10)), (0.24, 0.10, 0.18), verde, R=s.Rt, pieza='capucha')
    # aljaba en la espalda
    a = s.W(s.pecho + _v(0.10, -0.10, -0.20))
    b = s.W(s.pecho + _v(-0.12, 0.18, -0.24))
    e.capsula(a, b, 0.06, 0.07, cuero, pieza='aljaba')
    for k in range(3):
        e.capsula(b + _v(0.02 * k - 0.02, 0, 0), b + s.Rt @ _v(-0.05 + 0.03 * k, 0.12, -0.02), 0.012, 0.012, '#e8e0d0',
                  pieza='flechas')


@ropa('tejeestrellas')    # maga: tunica azul noche con estrellas
def ropa_tejeestrellas(e, s):
    noche, plata, violeta = '#3a3f8a', '#e6e8f4', '#7a5ad0'
    _pantalon(e, s, '#2a2a50', 0.6)
    _tronco(e, s, noche)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.30, 0.10), (0.11, 0.14, 0.08), plata, R=s.Rt, pieza='pechera')
    _falda(e, s, noche, largo=0.44, ancho=0.40, borde=plata)
    _mangas(e, s, noche, largo=1.0, grosor=0.03, puno=plata)
    _cinto(e, s, violeta, '#f6e08a')
    for k, (x, y) in enumerate(((0.12, -0.12), (-0.15, -0.25), (0.05, -0.33))):
        e.esfera(s.W(s.cad + _v(x, y, 0.3 - abs(y) * 0.2)), 0.022, '#fff6b0', pieza=f'estrella{k}', brillo=2.0, linea=False)
    _capa(e, s, violeta, largo=0.5, ancho=0.22, forro=noche)


@ropa('guardaalba')       # sacerdote: blanco y oro
def ropa_guardaalba(e, s):
    blanco, oro, celeste = '#f6f2ea', '#e6b84a', '#8ac0e8'
    _pantalon(e, s, '#d8d2c4', 0.6)
    _tronco(e, s, blanco)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.24, 0.12), (0.08, 0.20, 0.06), oro, R=s.Rt, pieza='estola')
    _falda(e, s, blanco, largo=0.42, ancho=0.38, borde=oro)
    _mangas(e, s, blanco, largo=1.0, grosor=0.035, puno=oro)
    _hombreras(e, s, oro, tam=0.8, brillo=0.9)
    _cinto(e, s, celeste, oro)
    e.esfera(s.W(s.cad) + s.Rt @ _v(0, 0.36, 0.17), 0.04, '#ffe27a', pieza='sol', brillo=2.0)


@ropa('guardaprisma')     # espadachin magico: violeta con cristales
def ropa_guardaprisma(e, s):
    violeta, negro, cristal = '#6a4ab0', '#33304a', '#b8f0ff'
    _pantalon(e, s, negro, 1.0)
    _tronco(e, s, violeta)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0.0, 0.23, 0.05), (0.20, 0.18, 0.15), negro, R=s.Rt, pieza='chaleco')
    _falda(e, s, violeta, largo=0.34, ancho=0.33, borde=cristal, abierta=True)
    _mangas(e, s, violeta, largo=1.0, puno=negro)
    _guantes(e, s, negro)
    _cinto(e, s, negro, cristal)
    for lado in (1, -1):
        h = s.brazos[lado][0]
        e.elipsoide(h + s.Rt @ _v(-lado * 0.03, 0.06, 0), (0.06, 0.09, 0.06), cristal,
                    R=s.Rt @ rot_z(lado * 0.3), pieza=f'cristal{lado}', brillo=1.5)


@ropa('brasa')            # luchador: gi rojo con faja negra
def ropa_brasa(e, s):
    rojo, negro, blanco = '#c8383a', '#2a2228', '#f2e8dc'
    _pantalon(e, s, blanco, 0.85)
    _tronco(e, s, rojo)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.28, 0.14), (0.05, 0.16, 0.04), negro, R=s.Rt @ rot_z(0.5), pieza='solapa')
    _mangas(e, s, rojo, largo=0.55, grosor=0.02)
    _guantes(e, s, '#e8d8c0')
    e.elipsoide(s.W(s.cad + _v(0, 0.10, 0)), (0.255, 0.05, 0.20), negro, R=s.T, pieza='faja')
    e.capsula(s.W(s.cad + _v(0.10, 0.08, 0.19)), s.W(s.cad + _v(0.16, -0.16, 0.22)), 0.03, 0.02, negro, pieza='faja2')


# ------------------------------------------------------------------ botas
BOTAS = {
    'viajero': ('#7a5236', 0.55, None), 'vanguardia': ('#a8b4c8', 0.75, '#2e5aa8'), 'guardabosque': ('#6a4a2e', 0.8, '#4e8a4a'),
    'tejeestrellas': ('#3a3f8a', 0.45, '#e6e8f4'), 'guardaalba': ('#e6b84a', 0.35, '#f6f2ea'),
    'guardaprisma': ('#33304a', 0.85, '#b8f0ff'), 'brasa': ('#e8d8c0', 0.4, '#2a2228'),
}


def botas(e, s, nombre):
    e.capa = 'botas'
    color, alto, borde = BOTAS[nombre]
    for lado, (cx, k, p, R, R2) in s.piernas.items():
        arriba = p + (k - p) * alto
        e.capsula(arriba, p, 0.078, 0.072, color, pieza=f'bota{lado}', brillo=0.3)
        e.elipsoide(p + R2 @ _v(0, -0.03, 0.04), (0.085, 0.065, 0.125), color, R=R2, pieza=f'bota{lado}', brillo=0.3)
        if borde:
            e.elipsoide(arriba, (0.085, 0.03, 0.085), borde, R=R2, pieza=f'borde_bota{lado}')


# ------------------------------------------------------------------ cascos y sombreros
def casco(e, s, nombre):
    e.capa = 'casco'
    H, R = s.H, s.Rh
    if nombre == 'vanguardia':
        e.elipsoide(H((0, 0.10, -0.02)), (0.375, 0.30, 0.36), '#c8d2e0', R=R, pieza='casco', brillo=1.0)
        e.elipsoide(H((0, 0.02, 0.0)), (0.385, 0.05, 0.37), '#2e5aa8', R=R, pieza='aro')
        for k in range(5):
            e.elipsoide(H((0, 0.36 - k * 0.02, -0.06 - k * 0.07)), (0.03, 0.08, 0.05), '#3a7ad8', R=R @ rot_x(0.6),
                        pieza='penacho')
    elif nombre == 'guardabosque':
        e.elipsoide(H((0, 0.15, -0.02)), (0.36, 0.20, 0.35), '#4e8a4a', R=R, pieza='gorro')
        e.elipsoide(H((0, 0.07, 0.04)), (0.43, 0.035, 0.40), '#3e7a3a', R=R, pieza='ala')
        e.capsula(H((0.20, 0.20, -0.10)), H((0.48, 0.45, -0.30)), 0.03, 0.012, '#e24a3a', pieza='pluma')
    elif nombre == 'tejeestrellas':
        e.elipsoide(H((0, 0.10, 0.0)), (0.52, 0.035, 0.50), '#3a3f8a', R=R, pieza='ala')
        e.capsula(H((0, 0.10, 0.0)), H((0.0, 0.46, -0.06)), 0.30, 0.10, '#3a3f8a', pieza='copa')
        e.capsula(H((0, 0.46, -0.06)), H((-0.12, 0.66, -0.20)), 0.10, 0.02, '#3a3f8a', pieza='copa')
        e.esfera(H((-0.06, 0.24, 0.27)), 0.05, '#fff2a0', pieza='luna', brillo=2.0)
    elif nombre == 'guardaalba':
        e.elipsoide(H((0, 0.13, 0.0)), (0.37, 0.035, 0.36), '#e6b84a', R=R @ rot_x(0.12), pieza='aro', brillo=1.2)
        e.esfera(H((0, 0.15, 0.36)), 0.05, '#8ac0e8', pieza='piedra', brillo=2.0)
    elif nombre == 'guardaprisma':
        e.elipsoide(H((0, 0.02, 0.18)), (0.30, 0.09, 0.16), '#b8f0ff', R=R, pieza='mascara', brillo=1.5)
        e.elipsoide(H((0, 0.04, 0.30)), (0.06, 0.04, 0.04), '#6a4ab0', R=R, pieza='gema', brillo=1.5)
    elif nombre == 'brasa':
        e.elipsoide(H((0, 0.13, 0.0)), (0.37, 0.05, 0.36), '#c8383a', R=R @ rot_x(0.1), pieza='vincha')
        for sx in (1, -1):
            e.capsula(H((0.05 * sx, 0.12, -0.34)), H((0.20 * sx, -0.20, -0.48)), 0.035, 0.03, '#c8383a', pieza='cintas')


# ------------------------------------------------------------------ armas
def _hoja(e, base, punta, ancho, color, filo=None, pieza='hoja', brillo=1.0, Rlado=None):
    """Una hoja plana: rombo alargado entre base y punta (dos caras), con el plano segun Rlado (vector)."""
    eje = punta - base
    lado = Rlado if Rlado is not None else np.cross(eje, _v(0, 0, 1))
    lado = lado / (np.linalg.norm(lado) + 1e-9) * ancho
    grosor = np.cross(eje, lado)
    grosor = grosor / (np.linalg.norm(grosor) + 1e-9) * ancho * 0.18
    medio = base + eje * 0.12
    for g in (grosor, -grosor):
        e.poligono([base + g * 0.5, medio + lado, punta, medio - lado], color, pieza=pieza, brillo=brillo)
        e.poligono([base - lado * 0.9 + g, base + lado * 0.9 + g, medio + lado, medio - lado], color, pieza=pieza, brillo=brillo)
    if filo:
        e.capsula(medio + eje * 0.05, punta - eje * 0.08, 0.012, 0.006, filo, pieza=pieza + '_filo', brillo=2.0, linea=False)


def arma(e, s, nombre, lado=1):
    """El arma en la mano `lado` (1 derecha). Las armas apuntan por el eje -y local de la mano (la direccion del
    antebrazo) y se doblan hacia adelante: 'adelante' del puno = -y rotado."""
    e.capa = 'arma' if lado == 1 else 'escudo'
    h, codo, mano, R, R2, Rm = s.brazos[lado]
    ar = Rm @ _v(-lado * 0.30, 0.20, 0.93)  # hacia donde apunta el arma (el pulgar, un poco hacia afuera)
    ar = ar / np.linalg.norm(ar)
    costado = Rm @ _v(1, 0, 0)
    if nombre in ('entrenamiento', 'vanguardia', 'cristal', 'prisma'):
        colores = {'entrenamiento': ('#cfd6e0', '#7a5a3a', '#a0a8b0'), 'vanguardia': ('#e4ecf6', '#2e5aa8', '#f0c75a'),
                   'cristal': ('#c8b0ff', '#33304a', '#e8dcff'), 'prisma': ('#b8f0ff', '#6a4ab0', '#ffffff')}[nombre]
        hoja, puno, guarda = colores
        largo = {'entrenamiento': 0.62, 'vanguardia': 0.74, 'cristal': 0.64, 'prisma': 0.72}[nombre]
        ancho = {'entrenamiento': 0.045, 'vanguardia': 0.065, 'cristal': 0.04, 'prisma': 0.05}[nombre]
        e.capsula(mano - ar * 0.10, mano + ar * 0.05, 0.028, 0.028, puno, pieza='puno_arma')
        e.esfera(mano - ar * 0.12, 0.04, guarda, pieza='pomo', brillo=1.0)
        e.capsula(mano + ar * 0.07 - costado * 0.11, mano + ar * 0.07 + costado * 0.11, 0.032, 0.032, guarda,
                  pieza='guarda', brillo=1.0)
        brillo = 2.0 if nombre in ('cristal', 'prisma') else 1.0
        _hoja(e, mano + ar * 0.08, mano + ar * (0.08 + largo), ancho, hoja, filo='#ffffff', brillo=brillo, Rlado=costado)
        if nombre == 'vanguardia':
            e.esfera(mano + ar * 0.07, 0.035, '#3a7ad8', pieza='gema', brillo=1.5)
    elif nombre in ('caza', 'viento'):           # arcos: en la mano, vertical, la cuerda del lado del cuerpo
        madera, cuerda = ('#8a5a36', '#f2ead8') if nombre == 'caza' else ('#4e8a4a', '#d8f0ff')
        arriba = Rm @ _v(0, 0, 1)
        arriba = arriba / np.linalg.norm(arriba)
        fr = Rm @ _v(0, -1, 0)
        n = 8
        pts = []
        for k in range(n + 1):
            t = k / n * 2 - 1
            pts.append(mano + arriba * t * 0.42 + fr * (0.13 * (1 - t * t)) + fr * -0.02)
        for a, b in zip(pts[:-1], pts[1:]):
            e.capsula(a, b, 0.028, 0.028, madera, pieza='arco', brillo=0.4)
        e.capsula(pts[0], pts[-1], 0.006, 0.006, cuerda, pieza='cuerda', linea=False)
        e.esfera(mano, 0.04, '#5b3a22' if nombre == 'caza' else '#c9d68a', pieza='agarre')
        if nombre == 'viento':
            for p in (pts[0], pts[-1]):
                e.esfera(p, 0.035, '#d8f0ff', pieza='punta_arco', brillo=1.5)
    elif nombre in ('aprendiz', 'estrella', 'acolito', 'alba'):    # bastones y cetros
        largo = {'aprendiz': 0.95, 'estrella': 1.05, 'acolito': 0.55, 'alba': 0.62}[nombre]
        palo = {'aprendiz': '#9a6a3e', 'estrella': '#5a5f9a', 'acolito': '#c9a24e', 'alba': '#f0d27a'}[nombre]
        e.capsula(mano - ar * (0.30 if largo > 0.8 else 0.10), mano + ar * largo, 0.026, 0.024, palo, pieza='baston', brillo=0.6)
        tope = mano + ar * largo
        if nombre == 'aprendiz':
            e.esfera(tope + ar * 0.04, 0.075, '#5aa8f0', pieza='orbe', brillo=2.0)
            e.capsula(tope - ar * 0.04 - costado * 0.06, tope - ar * 0.04 + costado * 0.06, 0.02, 0.02, palo, pieza='garra')
        elif nombre == 'estrella':
            for k in range(5):
                a = k / 5 * 2 * math.pi
                d = costado * math.cos(a) + np.cross(ar, costado) * math.sin(a)
                e.capsula(tope, tope + ar * 0.10 + d * 0.11, 0.022, 0.008, '#c8cce8', pieza='corona', brillo=1.0)
            e.esfera(tope + ar * 0.09, 0.07, '#ffe27a', pieza='estrella', brillo=2.0)
        else:
            e.elipsoide(tope + ar * 0.06, (0.10, 0.10, 0.03), '#ffe27a' if nombre == 'alba' else '#e6b84a',
                        R=Rm, pieza='sol', brillo=2.0 if nombre == 'alba' else 1.2)
            e.esfera(tope + ar * 0.06, 0.045, '#ff9a4a' if nombre == 'alba' else '#f6f2ea', pieza='centro', brillo=1.5)
    elif nombre in ('nudillos', 'garras'):
        metal = '#b0b8c4' if nombre == 'nudillos' else '#d84a2a'
        for l2 in (1, -1):
            hh, cc, mm, _, _, Rmm = s.brazos[l2]
            e.capa = 'arma'
            e.elipsoide(mm + Rmm @ _v(0, -0.02, 0.03), (0.082, 0.05, 0.08), metal, R=Rmm, pieza=f'nudillo{l2}', brillo=1.0)
            if nombre == 'garras':
                fr = Rmm @ _v(0, -1, 0.35)
                fr = fr / np.linalg.norm(fr)
                cs = Rmm @ _v(1, 0, 0)
                for k in (-1, 0, 1):
                    b = mm + cs * 0.035 * k
                    e.capsula(b, b + fr * 0.20, 0.016, 0.004, '#ffcc66', pieza=f'garra{l2}', brillo=1.5)
    elif nombre in ('roble', 'cometa'):          # escudos (mano izquierda)
        frente = Rm @ _v(0, 0, 1)
        frente = frente / np.linalg.norm(frente)
        frente = frente * 0.5 + (s.Rt @ _v(0, 0, 1)) * 0.5
        frente /= np.linalg.norm(frente)
        cen = mano + frente * 0.06
        Rs = _base_desde(frente)
        if nombre == 'roble':
            e.elipsoide(cen, (0.24, 0.24, 0.05), '#9a6a3e', R=Rs, pieza='escudo')
            e.elipsoide(cen + frente * 0.03, (0.07, 0.07, 0.04), '#b0b8c4', R=Rs, pieza='umbo', brillo=1.0)
            e.elipsoide(cen, (0.255, 0.255, 0.035), '#6b4a30', R=Rs, pieza='borde_escudo')
        else:
            pts = [cen + Rs @ _v(x, y, 0) for x, y in ((-0.20, 0.25), (0.20, 0.25), (0.22, 0.0), (0.0, -0.38), (-0.22, 0.0))]
            for g in (0.035, -0.035):
                e.poligono([p + frente * g for p in pts], '#e4ecf6', pieza='escudo', brillo=0.9)
            e.elipsoide(cen + frente * 0.045, (0.08, 0.08, 0.02), '#f0c75a', R=Rs, pieza='sol', brillo=1.5)
            e.elipsoide(cen + frente * 0.04 + Rs @ _v(0, -0.03, 0), (0.03, 0.22, 0.02), '#2e5aa8', R=Rs, pieza='franja')


def _base_desde(z):
    z = z / np.linalg.norm(z)
    y = _v(0, 1, 0) - z * z[1]
    if np.linalg.norm(y) < 1e-6:
        y = _v(0, 0, 1)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    return np.stack([x, y, z], 1)
