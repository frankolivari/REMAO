"""
Decodifica los graficos del cliente (.shp y .spr) a PNG. Sin dependencias.

Formatos, medidos sobre data1.pak el 2026-10-01:

.SHP  (magia 'TLHS')  una imagen. Offsets relativos al inicio del bloque.
  0x14  u32 ancho, u32 alto, u32 ancla_x, u32 ancla_y   (el ancla es el pie)
  0x2C  u32 inicio de los pixeles     0x40 u32 offset de la paleta (0 = usa la del .spr)
  0x50  u32 x alto: offset de cada fila
  fila: tramos [u16 cantidad][u16 x][u32 offset de pixeles] hasta [0][0xFFFF][u32 acumulado]
  0x0C  u32 formato: 0x300 = 1 byte por pixel, indice a una paleta de 256 colores
        RGB565; 0x200 = 2 bytes por pixel, RGB565 directo (items, ventanas, mapas).
  Lo que no cae en un tramo es transparente.

.SPR  (magia 'EWSP')  una animacion: contenedor de varios TLHS.
  0x08  u32 cantidad de cuadros, u32 offset de la tabla, u32 offset de la paleta
  tabla: por cuadro [u32 offset del nombre][u32 offset del TLHS][u32 tamano]
  nombre: p.ej. 'hw013.SHP' = (h)caballo (w)ait, cuadro 1, direccion 3. Las
  direcciones 3..7 vienen dibujadas; las otras tres se espejan.

Uso:
  python3 tools/sprites.py archivo.spr salida.png   -> hoja + salida.json (cuadros y anclas)
  python3 tools/sprites.py archivo.shp salida.png
"""
import json, struct, sys, zlib, pathlib


def png(path, w, h, rgba):
    raw = b''.join(b'\x00' + bytes(rgba[y*w*4:(y+1)*w*4]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    pathlib.Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                                   + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def rgb565(v):
    return ((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)


def paleta(d, off):
    # algunas paletas vienen cortas (las chispas 3x3 de stage/27/particle):
    # lo que falta queda negro
    n = max(0, min(256, (len(d) - off) // 2))
    return [rgb565(struct.unpack_from('<H', d, off + 2*i)[0]) for i in range(n)] + [(0, 0, 0)] * (256 - n)


def tlhs(d, base=0, pal=None, color=None, pal_fija=None):
    """-> dict(ancho, alto, ancla_x, ancla_y, rgba). `color` (opcional)
    transforma cada color (r, g, b) -> (r, g, b): ver tenir(). `pal_fija`:
    una paleta ya tenida (tenir_paleta) que reemplaza a la del archivo."""
    if d[base:base+4] != b'TLHS': raise ValueError(f'no es TLHS en {base:#x}')
    if len(d) - base < 0x54 or (struct.unpack_from('<I', d, base + 0x0C)[0] == 0
                                and struct.unpack_from('<I', d, base + 0x24)[0] == 0x24 + 4 * struct.unpack_from('<I', d, base + 0x18)[0]):
        return _tlhs_corto(d, base, color)
    # el ancla es CON signo: el garrote de espaldas (30009, fw013) tiene ancla_x -17;
    # leida sin signo quedaba en 4294967279 y el arma no se veia mirando al norte
    w, h, ax, ay = struct.unpack_from('<IIii', d, base + 0x14)
    fmt = struct.unpack_from('<I', d, base + 0x0C)[0]   # 0x300 = indexado 8 bits, 0x200 = RGB565 directo
    # 0x08: 2 = un byte por pixel; 4 = DOS bytes, [indice][alfa 0..255]. Los
    # tornados de los portales (27-042-1U*), los brillos y las capas
    # translucidas de los monstruos son asi; leidos de a un byte salian a rayas.
    con_alfa = fmt == 0x300 and struct.unpack_from('<I', d, base + 0x08)[0] == 4
    # 0x200 con 0x08 = 4: CUATRO bytes por pixel, [RGB565][alfa][relleno]. Son
    # los fondos translucidos de la interfaz (w003_01 del chat, w038_03 del
    # login: la lista de servidores es transparente salvo las vinetas). Leidos
    # de a dos bytes salian a rayas violetas y fucsias (Fable, 2026-10-04).
    rgb_alfa = fmt == 0x200 and struct.unpack_from('<I', d, base + 0x08)[0] == 4
    po = struct.unpack_from('<I', d, base + 0x40)[0]
    if po: pal = pal_fija or paleta(d, base + po)
    if color and pal and po: pal = [color(c) for c in pal]
    img = bytearray(w * h * 4)
    # 0x34: otro TLHS adentro (offset relativo). Los monstruos de dos capas
    # (Goat Demon m046): el cuerpo opaco va en ese sub-bloque (un byte por
    # pixel) y este bloque trae solo el borde suavizado con alfa. Sin el
    # sub-bloque el monstruo era una silueta de lineas.
    sub = struct.unpack_from('<I', d, base + 0x34)[0]
    if sub and base + sub + 4 <= len(d) and d[base + sub:base + sub + 4] == b'TLHS':
        c2 = tlhs(d, base + sub, pal, color)
        if (c2['ancho'], c2['alto']) == (w, h):
            img[:] = c2['rgba']
    for y in range(h):
        o = base + struct.unpack_from('<I', d, base + 0x50 + 4*y)[0]
        while True:
            n, x, p = struct.unpack_from('<HHI', d, o); o += 8
            if n == 0 and x == 0xFFFF: break
            for i in range(n):
                a = 255
                if rgb_alfa:
                    r, g, b = rgb565(struct.unpack_from('<H', d, base + p + 4*i)[0])
                    a = d[base + p + 4*i + 2]
                    if color: r, g, b = color((r, g, b))
                elif fmt == 0x200:
                    r, g, b = rgb565(struct.unpack_from('<H', d, base + p + 2*i)[0])
                    if color: r, g, b = color((r, g, b))
                elif con_alfa:
                    # [indice][alfa]: en el Angel Elementary Teacher (40215) el
                    # segundo byte es 255 en 3058 de 3346 pixeles (opaco) y el
                    # primero recorre sus colores; al reves salia translucido
                    r, g, b = pal[d[base + p + 2*i]]
                    a = d[base + p + 2*i + 1]
                else: r, g, b = pal[d[base + p + i]]
                k = (y*w + x + i) * 4
                if a < 255 and img[k + 3]:
                    # sobre el cuerpo del sub-bloque: mezcla "over"
                    da = img[k + 3] / 255; sa = a / 255; oa = sa + da * (1 - sa)
                    mix = lambda s_, d_: int((s_ * sa + d_ * da * (1 - sa)) / oa + .5)
                    img[k:k+4] = bytes((mix(r, img[k]), mix(g, img[k+1]), mix(b, img[k+2]), int(oa * 255 + .5)))
                else:
                    img[k:k+4] = bytes((r, g, b, a))
    return {'ancho': w, 'alto': h, 'ancla_x': ax, 'ancla_y': ay, 'rgba': img}


def _tlhs_corto(d, base, color=None):
    """TLHS compacto (chispas y humo de stage/27/particle, 亮光2-小十字星):
    u32 ancho/alto/ancla en 0x14..0x20, filas desde 0x24 y cada fila
    [u16 x][u16 n][n x u16 RGB565]... hasta 0xFFFF. Son luces (WHITELIGHT): se
    suman, el negro no se ve."""
    w, h, ax, ay = struct.unpack_from('<IIii', d, base + 0x14)
    img = bytearray(w * h * 4)
    for y in range(h):
        if base + 0x24 + 4 * y + 4 > len(d):
            break
        o = base + struct.unpack_from('<I', d, base + 0x24 + 4 * y)[0]
        while o + 2 <= len(d):
            x = struct.unpack_from('<H', d, o)[0]
            if x == 0xFFFF or o + 4 > len(d):
                break
            n = struct.unpack_from('<H', d, o + 2)[0]
            o += 4
            for i in range(n):
                if o + 2 > len(d) or x + i >= w:
                    break
                r, g, b = rgb565(struct.unpack_from('<H', d, o)[0])
                if color: r, g, b = color((r, g, b))
                k = (y * w + x + i) * 4
                img[k:k + 4] = bytes((r, g, b, 255))
                o += 2
    return {'ancho': w, 'alto': h, 'ancla_x': ax, 'ancla_y': ay, 'rgba': img}


# ------------------------------------------------------------------ Bias (Angel.exe)
#
# r38e (Claude): el tinte EXACTO del cliente, sacado del desensamblado de
# Angel.exe. Reemplaza las aproximaciones de antes (radio RGB, "rampas",
# tolerancia de tono a ojo, grupos 0..63 adivinados).
#
#   0x768680  lee BaseBias / MaskBias del .obd: p1 u32, p2 u16, p3 u8
#             (en itemicon/skillicon: basebias/basecolor/baserange, 0x6a5e00).
#   0x76e3d0  arma el tinte de una capa (0 = Base, 1 = Mask):
#               si p1 == 0 la capa no tine;
#               tono_clave = tabla_hsv[p2] & 63;
#               lo/hi = tono_clave -/+ (p3 & 63) (si lo < 0, los dos + 64);
#               absoluto = p3 >> 7.
#   0x77ca50  tine la PALETTE de un TLHS indexado (0x300). El byte 0x44 del
#             encabezado del TLHS es N: la capa Mask va a las entradas 0..N-1
#             y la Base a N..255 (N = 64 en los personajes y monstruos de dos
#             capas, 0 en los demas).
#   0x77c590  tine los pixeles RGB565 directos (0x200): solo la capa Base.
#   Cada color: codigo = tabla_hsv[c] (bits 0-5 tono 0..63, 6-10 saturacion
#             0..31, 11-15 brillo 0..31). Si su tono (o tono + 64) cae en
#             [lo, hi]: tono' = p1 & 0xFF si absoluto, si no (tono + p1) & 63;
#             sat' = sat + (p1 >> 8 con signo), brillo' = brillo + (p1 >> 16
#             con signo), los dos topeados a 0..31; el color nuevo sale de la
#             tabla inversa. Si no cae, queda igual. No mira la saturacion: los
#             grises tienen tono 0 y se tinen si la ventana incluye el 0.
#   0x7735e0  las dos tablas: RGB565 -> HSV (0x77cd30, HSV clasico en float de
#             32 bits, redondeo +0.5 truncado) y HSV -> RGB565 (0x77cf30).

def _f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def _rgb_hsv(r, g, b):
    """0x77cd30: (r, g, b) 0..255 -> (h, s, v) 0..255."""
    R, G, B = _f32(_f32(r) / 255.0), _f32(_f32(g) / 255.0), _f32(_f32(b) / 255.0)
    mx = max(max(R, G), B)
    mn = min(min(R, G), B)
    v = int(mx * 255.0 + 0.5)
    if mx != 0.0:
        s = int((mx - mn) * 255.0 / mx + 0.5)
    else:
        s = 0
    if s == 0:
        return 0, 0, v
    dl = mx - mn
    if R == mx:
        h = _f32((G - B) / dl)
    elif G == mx:
        h = _f32((B - R) / dl + 2.0)
    else:
        h = _f32((R - G) / dl + 4.0)
    h = _f32(h / 6.0)
    if h < 0.0:
        h = _f32(h + 1.0)
    return int(h * 255.0 + 0.5), s, v


def _hsv_rgb(h, s, v):
    """0x77cf30: (h, s, v) 0..255 -> (r, g, b) 0..255."""
    if v == 0:
        return 0, 0, 0
    if h == 1:
        h = 0
    H, S, V = _f32(_f32(h) / 255.0), _f32(_f32(s) / 255.0), _f32(_f32(v) / 255.0)
    h6 = _f32(H * 6.0)
    i = int(h6)
    if s == 0:
        x = int(V * 255.0 + 0.5)
        return x, x, x
    f = _f32(h6 - _f32(i))
    p = int((1.0 - S) * V * 255.0 + 0.5)
    q = int((1.0 - f * S) * V * 255.0 + 0.5)
    t = int((1.0 - (1.0 - f) * S) * V * 255.0 + 0.5)
    vv = int(V * 255.0 + 0.5)
    return ((vv, t, p), (q, vv, p), (p, vv, t), (p, q, vv), (t, p, vv), (vv, p, q))[i] if i < 6 else (0, 0, 0)


_TABLAS = None


def tablas_hsv():
    """(rgb565 -> codigo HSV, codigo HSV -> rgb565), como 0x7735e0."""
    global _TABLAS
    if _TABLAS is None:
        a = [0] * 65536
        for c in range(65536):
            h, s_, v = _rgb_hsv((c >> 8) & 0xF8, (c >> 3) & 0xFC, (c << 3) & 0xF8)
            a[c] = ((v & 0xF8) << 8) | ((s_ & 0xF8) << 3) | (h >> 2)
        b = [0] * 65536
        for v in range(32):
            for s_ in range(32):
                for h in range(64):
                    r, g, bb = _hsv_rgb(h * 4, s_ * 8, v * 8)
                    b[(v << 11) | (s_ << 6) | h] = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (bb >> 3)
        _TABLAS = (a, b)
    return _TABLAS


def bias(p1, p2, p3):
    """(lo, hi, p1, absoluto) de 0x76e3d0, o None si p1 == 0 (la capa no tine)."""
    p1, p2, p3 = int(p1) & 0xFFFFFFFF, int(p2) & 0xFFFF, int(p3) & 0xFF
    if not p1:
        return None
    clave = tablas_hsv()[0][p2] & 0x3F
    lo, hi = clave - (p3 & 0x3F), clave + (p3 & 0x3F)
    if lo < 0:
        lo += 64
        hi += 64
    return lo, hi, p1, p3 >> 7


def bias_565(c, b):
    """Un color RGB565 con un bias(...) (0x77ca50 / 0x77c6b4)."""
    if not b:
        return c
    lo, hi, p1, absoluto = b
    a, inv = tablas_hsv()
    code = a[c & 0xFFFF]
    h = code & 0x3F
    if not (lo <= h <= hi or lo <= h + 64 <= hi):
        return c
    sb = lambda x: x - 256 if x > 127 else x
    hh = (p1 & 0xFF) if absoluto else (h + p1) & 0x3F
    s_ = min(31, max(0, ((code >> 6) & 0x1F) + sb((p1 >> 8) & 0xFF)))
    v = min(31, max(0, ((code >> 11) & 0x1F) + sb((p1 >> 16) & 0xFF)))
    return inv[(((v << 5) | s_) << 6 | hh) & 0xFFFF]


_A565 = None


def a_565(c):
    """(r, g, b) de rgb565() -> el RGB565 original (rgb565 es invertible)."""
    global _A565
    if _A565 is None:
        _A565 = ({r * 255 // 31: r for r in range(32)}, {g * 255 // 63: g for g in range(64)})
    r5, g6 = _A565
    return (r5[c[0]] << 11) | (g6[c[1]] << 5) | r5[c[2]]


def _capas(tintes):
    """[(p1, p2, p3[, 'base'|'mascara'])] -> ([bias base], [bias mascara])."""
    base, masc = [], []
    for t in tintes or []:
        if not t:
            continue
        b = bias(*t[:3])
        if b:
            (masc if len(t) > 3 and t[3] == 'mascara' else base).append(b)
    return base, masc


def paleta_tenida(crudo, n, tintes):
    """Paleta RGB565 (256) -> colores (r, g, b) con Base en n..255 y Mask en 0..n-1."""
    base, masc = _capas(tintes)
    out = []
    for i, c in enumerate(crudo):
        for b in (masc if i < n else base):
            c = bias_565(c, b)
        out.append(rgb565(c))
    return out


def tenir_paleta(d, po, tintes, n=None):
    """Aplica los Bias a la paleta de d[po:] como Angel.exe (ver arriba).
    `n`: el byte 0x44 del TLHS (la division Mask / Base); None = 0."""
    crudo = [struct.unpack_from('<H', d, po + 2*i)[0] if po + 2*i + 2 <= len(d) else 0 for i in range(256)]
    return paleta_tenida(crudo, int(n or 0), tintes)


def tenir(p1, p2, p3):
    """El Bias de una capa Base sobre colores (r, g, b) sueltos (los RGB565
    directos, 0x77c590). Devuelve una funcion, o None si no tine."""
    b = bias(p1, p2, p3)
    if not b:
        return None
    cache = {}

    def f(c):
        x = cache.get(c)
        if x is None:
            x = cache[c] = rgb565(bias_565(a_565(c), b))
        return x
    return f


tenir_tono = tenir      # r38e: ya no hay dos reglas; el rango de p3 es de tono en las dos


def tlhs_bias(d, base=0, tintes=None, color=None):
    """Un TLHS con Base/Mask como el cliente: indexado -> paleta partida por el
    byte 0x44; RGB565 directo -> solo la Base, pixel por pixel."""
    fmt = struct.unpack_from('<I', d, base + 0x0C)[0] if len(d) >= base + 0x44 else 0
    po = struct.unpack_from('<I', d, base + 0x40)[0] if len(d) >= base + 0x44 else 0
    if not tintes:
        return tlhs(d, base, color=color)
    if fmt == 0x300 and po:
        pal = tenir_paleta(d, base + po, tintes, d[base + 0x44])
        if color:
            pal = [color(c) for c in pal]
        return tlhs(d, base, pal_fija=pal)
    fb = encadenar(*[tenir(*t[:3]) for t in tintes if not (len(t) > 3 and t[3] == 'mascara')])
    return tlhs(d, base, color=encadenar(fb, color))


def _mismo_tono(pal, clave, tol=0.085):
    import colorsys
    kh, ks, kv = colorsys.rgb_to_hsv(*(v / 255 for v in rgb565(clave)))
    if ks < 0.04:                    # clave gris: no hay tono que comparar
        return range(256)
    out = []
    for i, c in enumerate(pal):
        h, s_, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
        d = abs(h - kh)
        if s_ >= 0.05 and v >= 0.12 and min(d, 1 - d) <= tol:
            out.append(i)
    return out


def _dist(c1, c2):
    return ((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2) ** .5


def ewsp(d, color=None, tintes=None):
    """-> lista de cuadros (dict con 'nombre' + lo de tlhs). `tintes`: lista
    de Bias (p1, p2, p3), ver tenir_paleta()."""
    if d[:4] != b'EWSP': raise ValueError('no es EWSP')
    n, tab, po = struct.unpack_from('<III', d, 8)
    if tintes:
        # r38e: el byte 0x44 del primer cuadro = N (Mask en 0..N-1, Base en N..255)
        off0 = struct.unpack_from('<I', d, tab + 4)[0] if n else 0
        pal = tenir_paleta(d, po, tintes, d[off0 + 0x44] if n and off0 + 0x44 < len(d) else 0)
    else:
        pal = paleta(d, po)
    out = []
    if color: pal = [color(c) for c in pal]
    for i in range(n):
        no, off, _ = struct.unpack_from('<III', d, tab + 12*i)
        c = tlhs(d, off, pal, color); c['nombre'] = d[no:d.index(b'\0', no)].decode('latin1'); out.append(c)
    return out


# Las dos de abajo son la aproximacion VIEJA (distancia RGB a la clave), de antes de
# r38e. Se llamaban igual que las exactas de arriba y las pisaban: el tinte de los
# RGB565 directos (las columnas de luz 光柱閘門-白, BaseBias 0xE100 = saturacion -31)
# casi no hacia nada. Quedan con otro nombre por si algo viejo las quiere.
def tenir_aprox(p1, p2, p3):
    """El "Bias" de los .obd y de chardef.xml: (p1, p2, p3).

      p2  color clave en RGB565; p3  distancia maxima a la clave (RGB, 0..255)
      p1  0xLLSSHH: HH = tono absoluto en 64 pasos; SS y LL con signo, se
          SUMAN a la saturacion y al brillo (HSV) en pasos de 1/31.

    Ajustado contra las 36 muestras de color de pelo de la ventana de
    creacion del cliente (error medio ~7 por canal) y comprobado en el Little
    Slarm (BaseBias 0x11 sobre un sprite azul -> verde, como en el juego).
    Devuelve una funcion (r, g, b) -> (r, g, b), o None si no hay tinte."""
    import colorsys
    if not p1 and not p2:
        return None
    kr, kg, kb = rgb565(p2)
    sb = lambda v: v - 256 if v > 127 else v
    L, S, H = sb((p1 >> 16) & 255), sb((p1 >> 8) & 255), p1 & 255
    lim = p3 * p3
    cache = {}
    def f(c):
        if c in cache:
            return cache[c]
        r, g, b = c
        if (r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2 > lim:
            cache[c] = c; return c
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        s = min(1, max(0, s + S / 31)); v = min(1, max(0, v + L / 31))
        rr, gg, bb = colorsys.hsv_to_rgb((H % 64) / 64, s, v)
        out = (int(rr * 255 + .5), int(gg * 255 + .5), int(bb * 255 + .5))
        cache[c] = out
        return out
    return f


def tenir_tono_aprox(p1, p2, p3):
    """Bias con rango chico (los iconos: baserange 2..5). Ahi p3 no es una
    distancia RGB sino una tolerancia de TONO (0..255 = la vuelta entera): con
    2 se tine todo el papel del pergamino i0256 (un solo tono) y no su borde
    oscuro ni los grises. Con rangos de 128 o mas da lo mismo que tenir()."""
    import colorsys
    if not p1 and not p2:
        return None
    kh, ks, _ = colorsys.rgb_to_hsv(*(v / 255 for v in rgb565(p2)))
    base = tenir_aprox(p1, p2, 255 * 2)
    # el rango va en pasos de tono de 64 por vuelta (como el tono HH del p1):
    # el fuego azul (rango 11) cubre todo el naranja-amarillo de la llama;
    # el pergamino (rango 2) solo el tono de su papel
    tol = (p3 + 0.5) / 64
    cache = {}
    def f(c):
        if c in cache:
            return cache[c]
        h, s_, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
        d = abs(h - kh)
        d = min(d, 1 - d)
        ok = s_ > 0.06 and v > 0.25 and d <= tol if ks > 0.06 else s_ <= 0.06
        cache[c] = base(c) if ok else c
        return cache[c]
    return f


def encadenar(*fs):
    fs = [f for f in fs if f]
    if not fs:
        return None
    def g(c):
        for f in fs:
            c = f(c)
        return c
    return g


def hoja(cuadros):
    W = sum(c['ancho'] for c in cuadros); H = max(c['alto'] for c in cuadros)
    img = bytearray(W * H * 4); x0 = 0; meta = []
    for c in cuadros:
        w = c['ancho']
        for y in range(c['alto']):
            img[(y*W + x0)*4:(y*W + x0 + w)*4] = c['rgba'][y*w*4:(y+1)*w*4]
        meta.append({k: c[k] for k in ('nombre', 'ancho', 'alto', 'ancla_x', 'ancla_y') if k in c} | {'x': x0})
        x0 += w
    return W, H, img, meta


if __name__ == '__main__':
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    d = src.read_bytes()
    cuadros = ewsp(d) if d[:4] == b'EWSP' else [tlhs(d)]
    W, H, img, meta = hoja(cuadros)
    png(dst, W, H, img)
    dst.with_suffix('.json').write_text(json.dumps(meta, indent=1))
    print(f'{src.name}: {len(cuadros)} cuadros -> {dst} ({W}x{H})')
