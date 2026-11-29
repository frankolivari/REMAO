"""El mundo propio de REMAO como fuente de graficos, sonido y datos (el `assets` del modo propio, ver mao.py).

Tiene las mismas funciones que el `assets` de MAO (server/assets.py en modo 'mao') pero lee todo de
game/mundo/arte/, el arte propio ya pintado por tools/arte3d (personajes, monstruos, suelo, objetos, iconos,
efectos) y el sonido hecho por tools/sonido. Solo usa la libreria estandar: el tenido del pelo y de la piel se
hace aca, sobre PNG sin filtro (los escribe tools/arte3d/png.py) y con bytes.translate.

    game/mundo/arte/
      chardef.xml                    el muneco de papel (lo lee doll.py como el setting/chardef.xml de MAO)
      sprites/indice.json            {sprite: [acciones]}
      sprites/<sprite>/<accion>.png  la tira de cuadros; .json = meta (cuadros con ancla y direccion, secuencia)
      pinceles/<n>.png               texturas del suelo; pinceles/mascaras.png/.json las transiciones
      objetos/<seq>.png/.json        arboles, casas, cercas, portales (con su ancla)
      iconos/<n>.png, skills/<n>.png los iconos de objetos y habilidades
      efectos/<n>.png/.json          los efectos de los hechizos (tira con ancla)
      shp/<carpeta>/<nombre>.png     cursores (cursor), cifras de dano (font), globos (emot)...
      mapas/<id>/info.json, suelo.bin, paso.bin, objetos.json, fondo.png
      audio/music/*.ogg, audio/sound/*.ogg
"""
import json
import pathlib
import struct
import threading
import zlib

RAIZ = pathlib.Path(__file__).resolve().parents[2]
MUNDO = RAIZ / 'game' / 'mundo'
ARTE = MUNDO / 'arte'
CACHE = RAIZ / 'web_cache' / 'propio'
_lock = threading.Lock()
_memo = {}


def asegurar_base():
    """game/mundo/mundo.db armada desde game/mundo/datos (si falta o quedo vieja)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('construir_mundo', MUNDO / 'construir.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.asegurar()


def _json(f):
    k = ('j', str(f))
    if k not in _memo:
        _memo[k] = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
    return _memo[k]


def _bytes(f):
    try:
        return pathlib.Path(f).read_bytes()
    except FileNotFoundError:
        raise KeyError(str(f))


def _png_meta(base):
    """(png, meta) de base.png / base.json."""
    png = _bytes(base.with_suffix('.png'))
    j = base.with_suffix('.json')
    return png, (_json(j) if j.exists() else {})


# ------------------------------------------------------------------ archivos sueltos (como los del .pak)
_RUTAS = {'setting/chardef.xml': 'chardef.xml'}


def _ruta(r):
    r = r.replace('\\', '/').lstrip('/').lower()
    if r in _RUTAS:
        return ARTE / _RUTAS[r]
    if r.startswith('music/') or r.startswith('sound/'):
        f = ARTE / 'audio' / r
        if not f.exists() and r.endswith('.wav'):
            f = f.with_suffix('.ogg')
        return f
    return None


def existe(ruta: str) -> bool:
    f = _ruta(ruta)
    return bool(f and f.exists())


def leer(ruta: str, ultima: bool = False) -> bytes:
    f = _ruta(ruta)
    if not f:
        raise KeyError(ruta)
    return _bytes(f)


def indice():
    """Las rutas 'del cliente' que hay (los emotes las buscan aca)."""
    out = ['setting/chardef.xml']
    for carpeta in ('music', 'sound'):
        d = ARTE / 'audio' / carpeta
        if d.exists():
            out += [f'{carpeta}/{f.name}' for f in sorted(d.iterdir())]
    d = ARTE / 'shp' / 'emot'
    if d.exists():
        out += [f'shape/emot/{f.stem}.shp' for f in sorted(d.glob('*.png'))]
    return out


def precalentar():
    return None


def objetos_obd():
    """Los objetos del mapa con sus banderas (world.py busca los de luz; content.py los ocultos)."""
    f = ARTE / 'objetos' / 'indice.json'
    return {int(k): v for k, v in _json(f).items()} if f.exists() else {}


def ui():
    """Sin las ventanas del cliente: el juego usa el HUD moderno (moderno.js)."""
    return None


def ui_icono(n, estado='normal'):
    """Los pocos iconos de interfaz que tiene el mundo propio (arte/ui: las medallas de los logros)."""
    base = ARTE / 'ui' / str(int(n))
    if not base.with_suffix('.png').exists():
        raise KeyError(f'ui {n}')
    return _png_meta(base)


# ------------------------------------------------------------------ PNG (sin filtro) y tenido
def png_bytes(w, h, rgba):
    raw = b''.join(b'\x00' + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def png_rgba(datos):
    """(ancho, alto, bytearray RGBA) de un PNG RGBA de 8 bits. Rapido con filtro 0 (los de tools/arte3d)."""
    w, h, prof, tipo = struct.unpack('>IIBB', datos[16:26])
    if prof != 8 or tipo != 6:
        raise ValueError('solo PNG RGBA de 8 bits')
    pos, idat = 8, []
    while pos < len(datos):
        n, t = struct.unpack('>I4s', datos[pos:pos + 8])
        if t == b'IDAT':
            idat.append(datos[pos + 8:pos + 8 + n])
        pos += 12 + n
    raw = zlib.decompress(b''.join(idat))
    fila = w * 4
    out = bytearray(w * h * 4)
    prev = bytearray(fila)
    for y in range(h):
        f = raw[y * (fila + 1)]
        lin = bytearray(raw[y * (fila + 1) + 1:(y + 1) * (fila + 1)])
        if f == 1:
            for i in range(4, fila):
                lin[i] = (lin[i] + lin[i - 4]) & 255
        elif f == 2:
            for i in range(fila):
                lin[i] = (lin[i] + prev[i]) & 255
        elif f == 3:
            for i in range(fila):
                lin[i] = (lin[i] + (((lin[i - 4] if i >= 4 else 0) + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(fila):
                lin[i] = (lin[i] + _paeth(lin[i - 4] if i >= 4 else 0, prev[i], prev[i - 4] if i >= 4 else 0)) & 255
        out[y * fila:(y + 1) * fila] = lin
        prev = lin
    return w, h, out


def tenir(rgba, color):
    """Multiplica el RGB por color (r, g, b) / 255. El arte tenible esta pintado claro (el pelo casi blanco)."""
    for c in range(3):
        k = max(0, min(255, int(color[c])))
        tabla = bytes((v * k + 127) // 255 for v in range(256))
        rgba[c::4] = bytes(rgba[c::4]).translate(tabla)
    return rgba


def tintes_de(texto):
    """'r,g,b;r,g,b' -> [(r, g, b)] ('-' = sin tinte)."""
    if texto in (None, '', '-'):
        return []
    out = []
    for t in str(texto).split(';'):
        try:
            v = tuple(int(x, 0) for x in t.split(',')[:3])
        except ValueError:
            continue
        if len(v) == 3:
            out.append(v)
    return out


def muestra(bias, clave=0):
    """El color de muestra (#rrggbb) de un tinte para la ventana de crear personaje."""
    base = (236, 232, 228) if clave == 0x9492 else (255, 226, 206)
    if not any(bias):
        return '#%02x%02x%02x' % base           # sin tinte: el color pintado
    r, g, b = (base[i] * int(bias[i]) // 255 for i in range(3))
    return '#%02x%02x%02x' % (r, g, b)


# ------------------------------------------------------------------ sprites
def sprites():
    f = ARTE / 'sprites' / 'indice.json'
    if not f.exists():
        return {}
    k = ('spr',)
    if k not in _memo:
        _memo[k] = {int(s): {a: f'{s}/{a}' for a in acc} for s, acc in _json(f).items()}
    return _memo[k]


def pelo_bajo_casco(sid):
    """El peinado para debajo de un sombrero o casco (el sprite + 100), si esta pintado."""
    return sid + 100 if sid + 100 in sprites() else sid


def hoja_sprite(sprite_id: int, accion: str, tintes=None):
    acc = sprites().get(int(sprite_id))
    if not acc:
        raise KeyError(f'sprite {sprite_id}')
    if accion not in acc:
        accion = 'wait' if 'wait' in acc else sorted(acc)[0]
    base = ARTE / 'sprites' / str(int(sprite_id)) / accion
    tintes = [t for t in (tintes or []) if t]
    if not tintes:
        return _png_meta(base)
    t = tintes[0]
    nombre = f'{int(sprite_id)}_{accion}_{t[0]}-{t[1]}-{t[2]}'
    png_f, meta_f = CACHE / (nombre + '.png'), base.with_suffix('.json')
    if png_f.exists():
        return png_f.read_bytes(), _json(meta_f)
    w, h, rgba = png_rgba(_bytes(base.with_suffix('.png')))
    png = png_bytes(w, h, tenir(rgba, t))
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = png_f.with_name(png_f.name + f'.{threading.get_ident()}.tmp')
        tmp.write_bytes(png)
        tmp.replace(png_f)
    except OSError:
        pass
    return png, _json(meta_f)


def imagen_shp(ruta: str):
    """shape/<carpeta>/<nombre>.shp -> arte/shp/<carpeta>/<nombre>.png (cursores, cifras, globos)."""
    r = ruta.replace('\\', '/').lower()
    if r.startswith('shape/'):
        r = r[6:]
    if r.endswith('.shp'):
        r = r[:-4]
    if '..' in r:
        raise KeyError(ruta)
    return _png_meta(ARTE / 'shp' / r)


def efecto_png(n: int):
    return _png_meta(ARTE / 'efectos' / str(int(n)))


def icono_png(n: int):
    return _png_meta(ARTE / 'iconos' / str(int(n)))


def icono_skill_png(n: int):
    return _png_meta(ARTE / 'skills' / str(int(n)))


def objeto_png(seq: int):
    return _png_meta(ARTE / 'objetos' / str(int(seq)))


# ------------------------------------------------------------------ mapas
def _mapa(stage):
    d = ARTE / 'mapas' / str(int(stage))
    if not d.exists():
        raise KeyError(f'mapa {stage}')
    return d


def info_mapa(stage: int) -> dict:
    return dict(_json(_mapa(stage) / 'info.json'))


def fondo_mapa(stage: int):
    return _png_meta(_mapa(stage) / 'fondo')


def suelo_mapa(stage: int) -> bytes:
    return _bytes(_mapa(stage) / 'suelo.bin')


def banderas_mapa(stage: int) -> bytes:
    return _bytes(_mapa(stage) / 'paso.bin')


def objetos_mapa(stage: int) -> dict:
    f = _mapa(stage) / 'objetos.json'
    return _json(f) if f.exists() else {'objetos': []}


def pincel_png(n: int):
    return _png_meta(ARTE / 'pinceles' / str(int(n)))


def mascaras_png():
    return _png_meta(ARTE / 'pinceles' / 'mascaras')
