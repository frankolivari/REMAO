"""
Recursos graficos del cliente, leidos directo de los .pak.

No hace falta extraer nada a disco: se arma un indice de todas las entradas de
los 28 paks (el parche posterior pisa al anterior, igual que hace el cliente)
y cada archivo se lee y descomprime al pedirlo. Lo decodificado (PNG) se
guarda en web_cache/ para no repetir el trabajo.

Esto es lo que alimenta al cliente web: el servidor solo escucha en
127.0.0.1, asi que los graficos salen del cliente que tiene instalado cada
uno y no se publican en ningun lado.
"""
import io
import json
import os
import pathlib
import re
import html as _html
import sqlite3
import struct
import sys
import threading

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'tools'))
import extract_paks as _pk          # noqa: E402  formato de los .pak
import sprites as _sp               # noqa: E402  formato .shp / .spr
import resources as _rec             # noqa: E402  r41am: el almacen propio (resources/)

CLIENTE = pathlib.Path(os.environ.get('AO_CLIENTE') or RAIZ / 'AO-Client')
# r41am: de donde salen los archivos. Si el almacen propio (AO_RECURSOS o
# <repo>/recursos, server/resources.py) tiene esta fuente completa, de ahi; si
# no, de los .pak de CLIENTE como siempre. FUENTE la pone sources.py ('mao').
FUENTE = os.environ.get('AO_FUENTE') or 'ao'
_RECURSOS = _rec.ruta_almacen()


_ALM = []


def _alm():  # r41am
    """El Almacen (resources/) si tiene esta fuente completa, o None (paks).
    Se decide una vez (como el indice): exportar pide reiniciar el servidor."""
    if not _ALM:
        _ALM.append(_rec.almacen(FUENTE, _RECURSOS) if _RECURSOS is not None else None)
    return _ALM[0]


def _version_elegida():  # r40 version
    """r40 version: la "version del cliente" elegida en el CMS = hasta que .pak
    se superponen (<datos>/version.json {"hasta": "UPDATE10"}; AO_VERSION_PAK la
    pisa). None = todos (la ultima, como siempre). Se lee al arrancar: cambiarla
    pide reiniciar el servidor."""
    v = os.environ.get('AO_VERSION_PAK')
    if v is None:
        datos = pathlib.Path(os.environ.get('AO_DATOS') or RAIZ / 'game' / 'data')
        try:
            v = json.loads((datos / 'version.json').read_text(encoding='utf-8')).get('hasta')
        except (OSError, ValueError, AttributeError):
            v = None
    bajos = [n.lower() for n in _pk.ORDEN]
    if not v or str(v).lower() not in bajos or str(v).lower() == bajos[-1]:
        return None
    return _pk.ORDEN[bajos.index(str(v).lower())]


VERSION = _version_elegida()  # r40 version: None = la ultima
ORDEN_VERSION = _pk.ORDEN if VERSION is None else _pk.ORDEN[:_pk.ORDEN.index(VERSION) + 1]  # r40 version
_CACHE_BASE = pathlib.Path(os.environ.get('AO_CACHE_WEB') or RAIZ / 'web_cache')  # r40 version
# r40 version: otra version usa otra carpeta hermana (web_cache_update10): no se
# mezcla con la de la ultima ni se borra nada de ella
CACHE = _CACHE_BASE if VERSION is None else _CACHE_BASE.with_name(f'{_CACHE_BASE.name}_{VERSION.lower()}')
_lock = threading.Lock()
_INDICE = None          # ruta en minusculas -> (pak, metodo, csize, usize, offset)
_SPRITES = None         # sprite_id -> {accion: ruta}


def escribir_cache(f, datos):
    """r41as (S1): un archivo de la cache compartida (web_cache: Eden y Testing la usan a la vez)
    se escribe con un tmp UNICO (pid + hilo) y os.replace: nadie lee nunca uno a medias ni
    dos procesos se pisan el tmp."""
    f = pathlib.Path(f)
    tmp = f.with_name(f'.{f.name}.{os.getpid()}.{threading.get_ident()}.tmp')
    try:
        tmp.write_bytes(datos.encode('utf-8') if isinstance(datos, str) else bytes(datos))
        os.replace(tmp, f)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _json_cache(f):
    """Lee un JSON de web_cache/, o None si no esta, esta vacio o roto."""
    try:
        if f.exists() and f.stat().st_size:
            return json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        pass
    return None


# ------------------------------------------------------------------ indice

def _firma_paks():
    a = _alm()  # r41am: con el almacen, su firma (no vacia = hay datos)
    if a is not None:
        return a.firma(FUENTE)
    out = []
    for nombre in _pk.ORDEN:
        p = _pk.ruta_pak(CLIENTE, nombre)
        if p:
            st = p.stat(); out.append([p.name, st.st_size, int(st.st_mtime)])
    return out


def indice():
    global _INDICE
    with _lock:
        if _INDICE is not None:
            return _INDICE
        CACHE.mkdir(parents=True, exist_ok=True)
        a = _alm()  # r41am: las capas del almacen hasta la version elegida
        if a is not None:
            _INDICE = a.indice(FUENTE, ORDEN_VERSION)
            return _INDICE
        f = CACHE / 'pak_index.json'
        firma = _firma_paks()
        if f.exists():
            try:
                d = json.loads(f.read_text(encoding='utf-8'))
                if d.get('firma') == firma or not firma:
                    _INDICE = {k: tuple(v) for k, v in d['entradas'].items()}
                    return _INDICE
            except Exception:
                pass
        ent = {}
        for nombre in ORDEN_VERSION:  # r40 version: solo hasta el pak elegido
            p = _pk.ruta_pak(CLIENTE, nombre)
            if not p:
                continue
            for n, met, cs, us, loc in _pk.entradas(p):
                if n.endswith('/'):
                    continue
                ent[n.lower().replace('\\', '/').lstrip('/')] = (p.name, met, cs, us, loc)
        escribir_cache(f, json.dumps({'firma': firma, 'entradas': ent}))
        _INDICE = ent
        return _INDICE


def _sufijo_mapa(stage):
    """Las caches de un mapa llevan la version si su .mpc esta fijado."""
    row = _stage_row(stage) or {}
    mpc = (row.get('地圖檔') or f'map\\map{int(stage):03d}.mpc').replace('\\', '/').lower()
    v = VERSION_FIJA.get(mpc)
    return f'_{v}' if v else ''


def existe(ruta: str) -> bool:
    return ruta.lower().replace('\\', '/').lstrip('/') in indice()


# Versiones fijadas. El ultimo parche (update26, diciembre 2025) dejo el Angel
# Lyceum vestido de invierno: 97 adornos de Navidad (munecos de nieve, regalos,
# bastones de caramelo, nieve) y el pasto y las flores cambiados por los del
# hielo; ademas stage.xml le puso 天氣=小雪. Las 29 versiones anteriores de
# map041.mpc (data1 .. update25) no tienen nada de eso. Se usa la de todo el ano
# para lo que se ve y donde esta cada cosa; el guion (dialogos/misiones) se lee
# siempre de la ultima (leer(..., ultima=True)): update26 le agrego un paso real.
# Los adornos de temporada estan aparte (stage.xml 裝飾地圖檔: 041xmas.mpc,
# 041halloween.mpc, 041sakura.mpc, 041matsuri.mpc).
VERSION_FIJA = {'map/map041.mpc': 'update25'}
_FIJAS = {}


def _entrada_fija(r):
    nombre = VERSION_FIJA.get(r)
    if not nombre:
        return None
    if r not in _FIJAS:
        _FIJAS[r] = None
        a = _alm()  # r41am: la capa de esa version en el almacen
        p = None if a is not None else _pk.ruta_pak(CLIENTE, nombre)
        if a is not None:
            _FIJAS[r] = a.entrada(FUENTE, nombre, r)
        if p:
            for n, met, cs, us, loc in _pk.entradas(p):
                if n.lower().replace('\\', '/').lstrip('/') == r:
                    _FIJAS[r] = (p.name, met, cs, us, loc)
                    break
    return _FIJAS[r]


def version_fija(ruta: str):
    """El pak del que sale `ruta` si esta fijada a una version vieja, o None."""
    e = _entrada_fija(ruta.lower().replace('\\', '/').lstrip('/'))
    return e and e[0]


def leer(ruta: str, ultima: bool = False) -> bytes:
    r = ruta.lower().replace('\\', '/').lstrip('/')
    fija = not ultima and _entrada_fija(r)
    if fija and VERSION is not None and fija[0].rsplit('.', 1)[0].lower() not in {n.lower() for n in ORDEN_VERSION}:
        fija = None               # r40 version: la fijada (map041 de update25) es mas nueva que la elegida
    pak, met, cs, us, loc = fija or indice()[r]
    if met == 'R':                # r41am: del almacen (cs = sha256 del contenido)
        return _alm().leer_sha(cs)
    with open(CLIENTE / pak, 'rb') as fh:
        fh.seek(loc)
        comp = fh.read(cs)
    if met == 0:
        return comp
    d = _pk.descomprimir(comp, us)
    if d is None:
        raise ValueError(f'no se pudo descomprimir {ruta}')
    return d


# ------------------------------------------------------------------ sprites

_RX_SPR = re.compile(r'^shape/(chr|mon|npc)/[^/]+/(\d+)_([a-z0-9]+)\.spr$')


_SPR_OBD = set()          # ids cuyo .spr directo se reemplazo por el SpriteFile del .obd


def sprites():
    """sprite_id -> {accion: ruta}. El id es el 圖號 de monster.xml / npc.xml
    y el sprite_id del 0x0008: 42055 -> shape/mon/m055/42055_wait.spr."""
    global _SPRITES
    if _SPRITES is None:
        s = {}
        for r in indice():
            m = _RX_SPR.match(r)
            if m:
                s.setdefault(int(m.group(2)), {})[m.group(3)] = r
        # Variantes de color: muchos NPC del .obd no tienen .spr propio y usan
        # el de otro con su BaseBias/MaskBias ("SpriteFile = Wait,
        # 40005_Wait.spr" en la Sequence 40049, Director Wolay). Sin esto se
        # dibujaban como un rectangulo.
        try:
            vistos = set()
            for a in _OBD_SPR_ARCHIVOS:
                r = f'setting/{a}.obd'
                if not existe(r):
                    continue
                t = leer(r).decode('cp950', errors='replace')
                for blk in t.split('[OBJECT]')[1:]:
                    m = re.search(r'Sequence\s*=\s*(\d+)', blk)
                    if not m:
                        continue
                    dr = re.search(r'Directory\s*=\s*([^\r\n]*)', blk)
                    carpeta = (dr.group(1).strip() if dr else '').replace('\\', '/').strip('/').lower()
                    acc = {}
                    for ac, f in re.findall(r'SpriteFile\s*=\s*([^,\r\n]+),\s*([^\r\n]+)', blk):
                        ruta = f'shape/{carpeta}/{f.strip()}'.lower()
                        if existe(ruta):
                            acc[ac.strip().lower()] = ruta
                    # El .obd manda: la 40053 (House Pickets, Gaoler Angel) tiene un
                    # 40053_wait.spr suelto en npc/n052 que es otra cosa (una
                    # estatua rosa); su SpriteFile dice 40005 con su MaskBias.
                    # Vale el primer .obd que lo define (npc antes que npc_hch), y solo
                    # se pisa un .spr directo si esta en otra carpeta que la del .obd.
                    sid = int(m.group(1))
                    if not acc or sid in vistos:
                        continue
                    vistos.add(sid)
                    if sid not in s:
                        s[sid] = acc
                    elif carpeta and not (s[sid].get('wait') or next(iter(s[sid].values()))).startswith(f'shape/{carpeta}/'):
                        _SPR_OBD.add(sid)
                        s[sid] = acc
        except Exception:
            pass                      # sin paks (solo cache): quedan los directos
        _SPRITES = s
    return _SPRITES


def _png_bytes(w, h, rgba):
    buf = io.BytesIO()
    import zlib
    raw = b''.join(b'\x00' + bytes(rgba[y*w*4:(y+1)*w*4]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    buf.write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
              + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))
    return buf.getvalue()


def _cacheado(nombre, generar):
    """Devuelve (png, meta) desde web_cache/, generandolos si hace falta."""
    png_f = CACHE / (nombre + '.png')
    meta_f = CACHE / (nombre + '.json')
    if png_f.exists() and meta_f.exists():
        try:
            png = png_f.read_bytes()
            if png[:8] == b'\x89PNG\r\n\x1a\n':
                return png, json.loads(meta_f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            pass                      # a medio escribir: se vuelve a generar
    png, meta = generar()
    png_f.parent.mkdir(parents=True, exist_ok=True)
    # Atomico: el servidor atiende pedidos en paralelo y uno podia leer el
    # .png a medio escribir por otro (la primera ranura de la barra salia rota).
    for f, datos in ((png_f, png), (meta_f, json.dumps(meta).encode())):
        tmp = f.with_name(f'{f.name}.{os.getpid()}.{threading.get_ident()}.tmp')
        tmp.write_bytes(datos)
        os.replace(tmp, f)
    return png, meta


def hoja_sprite(sprite_id: int, accion: str, tintes=None):
    """(png, meta) de una animacion. meta = {cuadros:[{nombre,x,ancho,alto,
    ancla_x,ancla_y,cuadro,dir,clave}], secuencia:[[clave, ms], ...]}.
    dir es la direccion dibujada (3..7); las otras tres se espejan.
    `tintes`: lista de (p1, p2, p3); None = los del .obd del sprite."""
    acciones = sprites().get(int(sprite_id))
    if not acciones:
        # sin los .pak (la nube) se sirve lo que ya este en la cache
        cand = sorted((CACHE / 'spr' / 'v7').glob(f'{int(sprite_id)}_{accion}_*.png')) or \
            sorted((CACHE / 'spr' / 'v7').glob(f'{int(sprite_id)}_wait_*.png'))
        if cand:
            return _cacheado(f'spr/v7/{cand[0].stem}', None)
        raise KeyError(f'sprite {sprite_id} no existe')
    if accion not in acciones:
        accion = 'wait' if 'wait' in acciones else sorted(acciones)[0]
    ruta = acciones[accion]
    if tintes is None:
        tintes = tintes_por_defecto(sprite_id)
    tintes = [tuple(int(x) for x in t[:3]) + tuple(t[3:4]) for t in tintes if t and (t[0] or t[1])]

    def gen():
        cuadros = _sp.ewsp(leer(ruta), tintes=tintes)
        W, H, img, meta = _sp.hoja(cuadros)
        for c in meta:
            # nombre tipo 'hw013.SHP': letras, accion, '0', cuadro (1..9),
            # direccion (3..7). Siempre tres digitos (muestra de 80 sprites).
            m = re.search(r'([a-z])\d(\d)(\d)\.shp$', c['nombre'].lower())
            if m:
                c['cuadro'] = int(m.group(2)); c['dir'] = int(m.group(3))
                c['clave'] = f'{m.group(1)}0{m.group(2)}'
            else:
                c['cuadro'] = 0; c['dir'] = 0; c['clave'] = ''
        # orden y duracion de los cuadros segun el .obd
        claves = {c['clave'] for c in meta}
        sec = (obd_sprites().get(int(sprite_id)) or {}).get('anims', {}).get(accion) or []
        if sec:
            # el primer '#N' vale tambien para los cuadros que van antes que el
            primero = next((d for _, d in sec[1:] if d != 6), sec[0][1])
            sec = [[k, primero if i == 0 else d] for i, (k, d) in enumerate(sec)]
        sec = [[k, round(d * 1000 / 60)] for k, d in sec if k in claves]
        return _png_bytes(W, H, img), {'sprite': sprite_id, 'accion': accion,
                                       'ancho': W, 'alto': H, 'cuadros': meta,
                                       'secuencia': sec}
    # la capa solo cambia el resultado con MaskBias: el resto conserva su cache
    sufijo = '_'.join(f'{t[0]:x}-{t[1]:x}-{t[2]}' + ('m' if t[3:] == ('mascara',) else '') for t in tintes) or 'sin'
    if tintes:
        sufijo += '_t4'      # r38e: el tinte exacto de Angel.exe
    obd = '_obd' if int(sprite_id) in _SPR_OBD else ''
    return _cacheado(f'spr/v7/{sprite_id}_{accion}_{sufijo}{obd}', gen)


def imagen_shp(ruta: str):
    def gen():
        c = _sp.tlhs(leer(ruta))
        return _png_bytes(c['ancho'], c['alto'], c['rgba']), \
            {k: c[k] for k in ('ancho', 'alto', 'ancla_x', 'ancla_y')}
    seguro = re.sub(r'[^a-z0-9_.-]', '_', ruta.lower())
    return _cacheado(f'shp/v4/{seguro}', gen)


# ------------------------------------------------------------------ mapas

def _stage_row(stage: int):
    db = RAIZ / 'corpus' / 'content.db'
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    try:
        cols = [r[1] for r in con.execute('pragma table_info(stage)')]
        row = con.execute('select * from stage where id=?', (str(stage),)).fetchone()
        return dict(zip(cols, row)) if row else None
    finally:
        con.close()


def info_mapa(stage: int) -> dict:
    f = CACHE / 'map' / f'{int(stage)}{_sufijo_mapa(stage)}_v2.json'     # v2: el radar de los 281+
    d = _json_cache(f)
    if d is not None:
        return d
    d = _info_mapa(int(stage))
    f.parent.mkdir(parents=True, exist_ok=True)
    escribir_cache(f, json.dumps(d))
    return d


def _info_mapa(stage: int) -> dict:
    """Datos de un mapa para el cliente web.

    .mpc (medido sobre map002 y map041): 'MAP\\0', u32 ancho y alto en casillas,
    u32 flags, u32 casilla_w/h (32 px), y desde 0x60 una grilla de ancho*alto
    registros de 6 bytes (byte 0 = pincel del suelo, byte 1 = banderas).
    El dibujo del suelo y los objetos todavia no esta descifrado; mientras
    tanto se usa el 'radar' (shape/smap/NNN.shp), que es el mapa entero
    renderizado en chico."""
    row = _stage_row(stage) or {}
    out = {'stage': stage, 'nombre': row.get('name') or f'Stage {stage}',
           'ancho': 0, 'alto': 0, 'casilla': 32, 'fondo': None,
           'musica': (row.get('配樂檔1') or '').replace('\\', '/') or None}
    mpc = (row.get('地圖檔') or f'map\\map{stage:03d}.mpc').replace('\\', '/')
    if existe(mpc):
        d = leer(mpc)
        if d[:4] == b'MAP\x00':
            out['ancho'], out['alto'] = struct.unpack_from('<II', d, 4)
            out['casilla'] = struct.unpack_from('<I', d, 16)[0] or 32
    radar = (row.get('雷達圖') or f'smap\\{stage:03d}').replace('\\', '/').strip('/')        # los 281+ vienen como '\\smap\\281'
    candidatos = [f'shape/{radar}m.shp', f'shape/{radar}.shp']
    for c in candidatos:
        if existe(c):
            out['fondo'] = c
            break
    return out


def fondo_mapa(stage: int):
    i = info_mapa(stage)
    if not i['fondo']:
        raise KeyError(f'el stage {stage} no tiene radar')
    return imagen_shp(i['fondo'])


# ------------------------------------------------------------------ apariencia
#
# El personaje es un "muneco de papel": se dibujan varias animaciones una
# encima de otra, cada una con su propia ancla por cuadro. Medido armando a
# mano el Students' Uniform (item 26, 原型外觀 129) sobre el cuerpo base:
#   cuerpo   chico 999  / chica 1100        (shape/chr/p001b, p001g)
#   pelo     chico 1001 / chica 1101 ...    (chardef.xml: 男生髮型 / 女生髮型)
#   pieza    shape/chr/i<外觀><b|g>[l]/  ->  30129 chico / 20129 chica
# Cada carpeta de pieza trae dos ids (30129 y 35129); el mayor es la variante
# montada, igual que 999/1050 en el cuerpo.

CUERPO = {'b': 999, 'g': 1100}
PELO = {'b': 1001, 'g': 1101}
_ORDEN_CATEGORIA = ['披風', '鞋子', '衣服', '手套', '盾', '劍', '刀', '錘', '斧', '槍', '杖',
                    '弓箭', '影刃', '彈弓', '釣竿', '頭飾', '紙娃娃', '背包']
_ROPA_MONTADO = ('披風', '鞋子', '衣服', '手套', '頭飾', '紙娃娃')
_ITEMS = None
_PIEZAS = None
# chardef.xml <DEFINE 裸體="0" 頭部="1" 手部="2" 衣褲="3" 腳部="4" 背包="5" 右手="6"
# 左手="7" 騎乘="8" 頭髮="9" 袍裙="10" 披風="11">: las 12 capas del muneco
ELEMENTOS = ('裸體', '頭部', '手部', '衣褲', '腳部', '背包', '右手', '左手', '騎乘', '頭髮', '袍裙', '披風')


def _elemento(cat, f):
    """La capa (ELEMENTOS) de una pieza, como la carga Angel.exe (0x4ad200..0x4ad6f3):
    la ropa va en 衣褲 o, si el item es 身體袍, en 袍裙; lo de la espalda va en
    背包 o, si es 背部另一層, en 披風; las armas en 右手 salvo las que solo van
    en la mano izquierda (escudos)."""
    if cat == '衣服':
        return 10 if '身體袍' in f else 3
    if cat in ('披風', '背包'):
        return 11 if '背部另一層' in f else 5
    if cat == '頭飾':
        return 1
    if cat == '鞋子':
        return 4
    if cat == '手套':
        return 2
    if cat == '盾' or ('左手裝備' in f and '右手裝備' not in f):
        return 7
    return 6


_BRILLOS = None


def _brillos():
    """{item: 發光外觀} de los item*.xml (r39a)."""
    global _BRILLOS
    if _BRILLOS is None:
        _BRILLOS = {}
        con = sqlite3.connect(f'file:{RAIZ / "corpus" / "content.db"}?mode=ro', uri=True)
        try:
            for t in ['item'] + [f'item{i}' for i in range(2, 10)]:
                cols = [r[1] for r in con.execute(f'pragma table_info({t})')]
                if '發光外觀' not in cols:
                    continue
                for iid, b in con.execute(f'select id, 發光外觀 from {t} where 發光外觀 is not null'):
                    if str(iid).isdigit() and str(b).strip().isdigit() and int(b):
                        _BRILLOS[int(iid)] = int(b)
        finally:
            con.close()
    return _BRILLOS


def _items():
    global _ITEMS
    if _ITEMS is None:
        _ITEMS = {}
        con = sqlite3.connect(f'file:{RAIZ / "corpus" / "content.db"}?mode=ro', uri=True)
        try:
            for t in ['item'] + [f'item{i}' for i in range(2, 10)]:
                cols = [r[1] for r in con.execute(f'pragma table_info({t})')]
                if '原型外觀' not in cols:
                    continue
                # los 紙娃娃 (Fashion) se ordenan como la pieza de su ranura
                flags = [k for k in ('身體裝備', '頭部裝備', '腳部裝備', '手部裝備', '背部裝備', '背部另一層',
                                     '右手裝備', '左手裝備', '身體袍') if k in cols]
                extra = ''.join(f', {k}' for k in flags)
                for fila in con.execute(f'select id, 原型外觀, 物品類別{extra} from {t} where 原型外觀 is not null'):
                    iid, look, cat = fila[:3]
                    if str(iid).isdigit() and str(look).isdigit() and int(look):
                        cat = cat or ''
                        fila = (iid, look, cat) + tuple(fila[3:])
                        f = {k for k, v in zip(flags, fila[3:]) if v == '是'}
                        if cat == '紙娃娃':
                            cat = ('衣服' if '身體裝備' in f else '頭飾' if '頭部裝備' in f else '鞋子' if '腳部裝備' in f
                                   else '手套' if '手部裝備' in f else '披風' if '背部另一層' in f else '背包' if '背部裝備' in f
                                   else '劍' if '右手裝備' in f else '盾' if '左手裝備' in f else cat)
                        _ITEMS[int(iid)] = (int(look), cat, _elemento(cat, f), fila[2] == '紙娃娃')
        finally:
            con.close()
    return _ITEMS


# r41: lo que el CMS cambia de un objeto para dibujarlo (game/server/overrides.py lo
# instala): ITEM_EXTRA(iid) -> None o {'base': id del que se copio, 'look': 原型外觀,
# 'tinte': 'p1,p2,p3[,m];...', 'brillo': 發光外觀, 'tinte_brillo': ...}. Sin esto los
# objetos editados o nuevos (>= 900000) se dibujaban con lo del corpus o sin capa.
ITEM_EXTRA = None
MONTA_EXTRA = None   # r41w: cms_assets.monta_virtual (monturas / robots de MAO)


def _fila_item(iid):
    """((look, cat, elem, moda) o None, extra o None) con lo del CMS encima."""
    t = _items()
    iid = int(iid)
    ex = ITEM_EXTRA(iid) if ITEM_EXTRA is not None else None
    base = t.get(iid)
    if ex is None:
        return base, None
    if base is None and ex.get('base') is not None:
        base = t.get(int(ex['base']))
    if base is None:
        return None, ex
    if ex.get('look'):
        base = (int(ex['look']),) + tuple(base[1:])
    return base, ex


def _piezas():
    """(外觀, genero) -> [sprite_id, ...] segun las carpetas shape/chr/i<NNN><g>[l]."""
    global _PIEZAS
    if _PIEZAS is None:
        _PIEZAS = {}
        rx = re.compile(r'^shape/chr/i(\d+)([bg])l?/(\d+)_wait\.spr$')
        for r in indice():
            m = rx.match(r)
            if m:
                _PIEZAS.setdefault((int(m.group(1)), m.group(2)), set()).add(int(m.group(3)))
    return _PIEZAS


def chardef():
    """setting/chardef.xml: peinados por genero, colores de pelo y de piel
    (los mismos que ofrece la ventana "Character Shape" al crear). Cada color
    es un Bias (p1, p2, p3) y se calcula su muestra sobre el color clave."""
    f = CACHE / 'chardef.json'
    d = _json_cache(f)
    if d is not None and 'montas' in d and 'orden' in d:
        return d
    try:
        t = leer('setting/chardef.xml').decode('utf-8', errors='replace')
    except (OSError, KeyError):
        if d is not None:                 # cache vieja sin monturas y sin los .pak
            return dict(d, montas=d.get('montas') or [], orden=d.get('orden') or {})
        raise
    def lista(tag):
        m = re.search(rf'<{tag}>(.*?)</{tag}>', t, re.S)
        return [int(x) for x in re.findall(r'<號碼>(\d+)</號碼>', m.group(1))] if m else []
    def colores(tag, clave_def):
        out = []
        for a in re.findall(rf'<{tag}\s+([^>]*)/>', t):
            at = dict(re.findall(r'([^\s=]+)="([^"]*)"', a))
            b = [int(at.get(f'參數{i}', '0'), 0) for i in (1, 2, 3)]
            f_ = _sp.tenir(*b)
            base = _sp.rgb565(b[1] or clave_def)
            muestra = f_(base) if f_ else base
            out.append({'bias': b, 'muestra': '#%02x%02x%02x' % muestra})
        return out
    # <騎乘 號碼 高度 層級 種類>: las monturas y robots, en el orden de 原型外觀
    # (el item con 原型外觀 N usa la N-esima: Cask 23 -> 1314 R014小木桶, Pink
    # Griffin 416 -> 1626 獅鷲). 高度 = cuanto sube el jinete.
    montas = [[int(a), int(b), c, int(k)] for a, b, c, k in re.findall(
        r'<騎乘\s+號碼="(\d+)"\s+高度="(-?\d+)"\s+層級="(\w+)"\s+種類="(\d+)"', t)]
    # <站立背面 第一層=.. 第十二層=..> x 5 direcciones (背面 背左 正左 側左 正面) x 3
    # modos (站立 = DOLL_LAYER_NORMAL 0, 座騎 = RIDE 1, 機甲 = ROBOT 2): el orden en
    # que Angel.exe dibuja las 12 capas (tabla 0x958620, [modo][direccion][capa])
    orden = {}
    for modo, pre in enumerate(('站立', '座騎', '機甲')):
        filas = []
        for suf in ('背面', '背左', '正左', '側左', '正面'):
            m = re.search(rf'<{pre}{suf}\s+([^>]*)/>', t)
            at = dict(re.findall(r'([^\s=]+)="([^"]*)"', m.group(1))) if m else {}
            filas.append([ELEMENTOS.index(at[f'第{n}層']) for n in ('一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二')
                          if at.get(f'第{n}層') in ELEMENTOS])
        orden[str(modo)] = filas
    d = {'pelo': {'b': lista('男生髮型'), 'g': lista('女生髮型')},
         'color_pelo': colores('髮色', 0x9492), 'piel': colores('膚色', 0xfe53),
         'cuerpo': CUERPO, 'montas': montas, 'orden': orden}
    escribir_cache(f, json.dumps(d, ensure_ascii=False))
    return d


_PIPE = {'mtime': None, 'd': {}}


def _apariencias_pipeline():
    """r37: el mapa del pipeline de sprites (tools/pipeline_sprites/README.md):
    web_cache/pipeline/v1/apariencias.json = {"<外觀>": {"b"|"g": {"0"|"1"|"2":
    [sprite, tintes]}}}. Si no esta, se sigue con las carpetas (_piezas)."""
    f = CACHE / 'pipeline' / 'v1' / 'apariencias.json'
    try:
        mt = f.stat().st_mtime
    except OSError:
        return {}
    if _PIPE['mtime'] != mt:
        try:
            _PIPE['d'] = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            _PIPE['d'] = {}
        _PIPE['mtime'] = mt
    return _PIPE['d']


def _pieza_pipeline(look, genero, modo):
    """r38: el sprite del pipeline o None, SIN su tinte (el tinte lo pone el .obd
    del sprite, como siempre). Solo de respaldo: primero va la regla del exe
    (sprite_pieza). El json va por 外觀, asi que no sirve para los 紙娃娃 (su
    原型外觀 es un numero de doll.xml y choca con los 外觀 comunes)."""
    x = (((_apariencias_pipeline().get(str(look)) or {}).get(genero) or {}).get(str(modo)))
    if not x:
        return None
    sid = x[0] if isinstance(x, list) else x
    return {'id': int(sid)} if sid else None


def sprite_pieza(look, genero, modo=0, variante=0):
    """El sprite de una pieza de equipo como lo calcula Angel.exe (0x4ad730 con
    原型外觀 + 20000, y 0x4ad7f0 para 外觀 >= 2000). genero: chico 1, chica 0
    (x 10000); modo 1 (montado) + 5000; variante 1 = mano izquierda (x 2000
    debajo de 2000, x 2500 arriba). Los rangos de 0x4ad7f0: 2000..4499 +68000,
    4500..6999 +85500, 7001..9500 +107000, 9501..12000 +130500; fuera de eso 0.
    None si no da nada."""
    x = int(look or 0)
    if x <= 0:
        return None
    g = 1 if genero == 'b' else 0
    if x < 2000:
        sid = x + 20000 + g * 10000 + variante * 2000
    else:
        if x < 4500:
            base = x + 68000
        elif x < 7000:
            base = x + 85500
        elif 7000 < x <= 9500:
            base = x + 107000
        elif 9500 < x <= 12000:
            base = x + 130500
        else:
            return None
        sid = base + g * 10000 + variante * 2500
    if modo == 1:
        sid += 5000
    return sid


# setting/eng/doll.xml <旗標>: los bits de cada 紙娃娃
DOLL_BITS = {'頭部裝備': 0x1, '身體裝備': 0x2, '主手裝備': 0x4, '副手裝備': 0x8, '手部裝備': 0x10, '腳部裝備': 0x20,
             '背部裝備': 0x40, '座騎裝備': 0x80, '機甲裝備': 0x100, '頭部半罩': 0x200, '頭部全罩': 0x400,
             '身體袍': 0x800, '背部另一層': 0x1000, '變身換圖': 0x2000}
# campo de doll.xml -> elemento (ELEMENTOS) y variante de 0x4ad730
DOLL_PIEZAS = (('頭部', 1, 0), ('身體', 3, 0), ('手部', 2, 0), ('腳部', 4, 0), ('背部', 5, 0), ('主手', 6, 0), ('副手', 7, 1))
_DOLL = None


def doll():
    """setting/eng/doll.xml: {編號: {'bits', '頭部', '身體', ..., '座騎', '機甲'}}.
    Los 紙娃娃 (Fashion) de item.xml tienen como 原型外觀 un 編號 de aca
    (Angel.exe 0x8b420c: "角色身上的道具%d的原形外觀%lu在紙娃娃doll.xml中找不到")."""
    global _DOLL
    if _DOLL is None:
        out = {}
        try:
            t = leer('setting/eng/doll.xml').decode('utf-8', errors='replace')
        except Exception:
            t = ''
        for m in re.finditer(r'<紙娃娃\s+([^>]*?)/>', t):
            a = dict(re.findall(r'(\S+?)="([^"]*)"', m.group(1)))
            try:
                i = int(a['編號'])
            except (KeyError, ValueError):
                continue
            d = {'bits': sum(v for k, v in DOLL_BITS.items() if a.get(k) == '是'), 'nombre': a.get('名稱', '')}
            for k in ('頭部', '身體', '手部', '腳部', '背部', '主手', '副手', '座騎', '機甲'):
                try:
                    d[k] = int(a.get(k) or 0)
                except ValueError:
                    d[k] = 0
            out[i] = d
        _DOLL = out
    return _DOLL


def apariencia(items, genero='b', pelo=None, color_pelo=None, piel=None, izq=None):
    """Capas a dibujar, de atras hacia adelante: [{'id': sprite, 't': tintes}].
    't' (opcional) reemplaza el tinte del .obd: 'p1,p2,p3;...' o '-' = ninguno.
    pelo / color_pelo / piel son indices de chardef().

    Robots y monturas: el sprite sale de chardef.xml <騎乘>, la entrada numero
    原型外觀 (1-based), y se dibuja como Angel.exe (0x4afb80, 0x4ad200..0x4ad6f3):
      層級 DOLL_LAYER_RIDE (modo 1): cuerpo y pelo montados (+50), armas +5000.
      層級 DOLL_LAYER_ROBOT (modo 2): el jinete con los sprites de estar parado,
        sin armas, mochila ni capa (capas 5, 6, 7 y 11 en 0).
    'h' = 高度 tal cual (el jinete va en y - 高度), 'l' = modo, 'k' = 種類 (en
    modo robot: 3 sin jinete, 1 sin jinete de espaldas). Cada capa lleva 'e', su
    elemento de chardef (ELEMENTOS), para que el cliente las ordene con las
    tablas <站立/座騎/機甲 背面..正面> segun la direccion.
    izq (r38i): ids que van en la mano izquierda (el Swordsman con dos espadas:
    las que el xml marca 右手裝備 y 左手裝備). Van en 左手 con la variante 1."""
    genero = 'g' if genero == 'g' else 'b'
    izq = [int(x) for x in (izq or []) if x]
    cd = chardef()
    tabla, extras = {}, {}
    for i in items or []:
        if i:
            f, ex = _fila_item(i)
            if f:
                tabla[int(i)] = f
            if ex:
                extras[int(i)] = ex
    dl = doll()
    lm = cd.get('montas') or []
    spr = sprites()
    # 紙娃娃 (Fashion): su 原型外觀 es un 編號 de doll.xml (r38)
    modas = [dl.get(tabla[int(i)][0]) for i in items or [] if i and int(i) in tabla and tabla[int(i)][3]]
    modas = [m for m in modas if m]
    monta = next((tabla[int(i)][0] for i in items or [] if i and int(i) in tabla and tabla[int(i)][1] in ('機甲', '座騎')
                  and not tabla[int(i)][3]), None)
    if monta:
        # Aspecto de montura de Fashion (Fiery Fox: doll 4732 座騎 1294): solo
        # con una montura o un robot de verdad puesto ("You must equip a ride or
        # robot"); el 座騎 o el 機甲 de doll.xml que no sea 0 reemplaza la entrada
        # de <騎乘> (0x4dcc66: primero 座騎, despues 機甲).
        for m in modas:
            for k in ('座騎', '機甲'):
                if m[k] and 0 < m[k] <= len(lm) and lm[m[k] - 1][0] in spr:
                    monta = m[k]
    if monta and monta > len(lm) and MONTA_EXTRA is not None:   # r41w: montura / robot de otra fuente
        monta = MONTA_EXTRA(monta)
        robot = monta[0] if monta else None
    else:
        monta = lm[monta - 1] if monta and 0 < monta <= len(lm) else None
        robot = monta[0] if monta else None
        if robot is not None and robot not in spr:
            robot = monta = None
    modo = {'DOLL_LAYER_RIDE': 1, 'DOLL_LAYER_ROBOT': 2}.get(monta[2], 0) if monta else 0
    # 變身換圖 (0x4dc942): el traje entero; queda solo su 身體, sin pelo, sin el
    # resto del equipo y sin montura (0x37c..0x3b0 en 0, 0x3b8 = 2)
    cambio = next((m for m in modas if m['bits'] & 0x2000 and m['身體']), None)
    if cambio:
        sid = sprite_pieza(cambio['身體'], genero, 0)
        if sid in spr:
            return [{'id': sid, 'e': 10 if cambio['bits'] & 0x800 else 3}]
    # modo 1: 999 -> 1050 (chico), 1100 -> 1150 (chica), pelos +50 (0x71d470: + 0x32)
    montada = (lambda i: {999: 1050}.get(i) or (i + 50 if (i + 50) in spr else i)) if modo == 1 else (lambda i: i)
    cuerpo = {'id': montada(CUERPO[genero]), 'e': 0}
    if piel is not None and 0 <= int(piel) < len(cd['piel']):
        b = cd['piel'][int(piel)]['bias']
        if b[0] or b[1]:
            cuerpo['t'] = ','.join(str(x) for x in b)
    capas = [(-1, cuerpo)]
    if robot is not None:
        capa = {'id': robot, 'h': monta[1], 'm': 1, 'l': modo, 'k': int(monta[3] or 0), 'e': 8}
        if modo == 1:
            capa['ride'] = 1      # montura: el jinete pelea y se anima con sus armas
        capas.append((99, capa))
    piezas = _piezas()
    tapa_pelo = 0
    rangos = []                       # r41: (item, desde que capa) para ponerle su tinte
    for iid in items or []:
        rangos.append((int(iid) if iid else 0, len(capas)))
        if not iid or int(iid) not in tabla:
            continue
        look, cat, elem, moda = tabla[int(iid)]
        if cat in ('機甲', '座騎') and not moda:
            continue
        if not moda and int(iid) in izq:
            izq.remove(int(iid))
            elem = 7                      # 左手 (0x384): la variante de la mano izquierda
        orden = _ORDEN_CATEGORIA.index(cat) if cat in _ORDEN_CATEGORIA else len(_ORDEN_CATEGORIA)
        if moda:
            m = dl.get(look)
            if not m:
                continue
            # 0x4dc82c: 頭部全罩 = sin pelo, 頭部半罩 = el peinado 12 (0x4ad04a)
            if m['頭部'] and m['bits'] & 0x400:
                tapa_pelo = 2
            elif m['頭部'] and m['bits'] & 0x200:
                tapa_pelo = max(tapa_pelo, 1)
            for campo, el, var in DOLL_PIEZAS:
                if not m[campo]:
                    continue
                if campo == '身體' and m['bits'] & 0x800:
                    el = 10                       # 身體袍: 0x3b4 = 1
                if campo == '背部' and m['bits'] & 0x1000:
                    el = 11                       # 背部另一層: 0x3bc = 1
                if modo == 2 and el in (5, 6, 7, 11):
                    continue
                sid = sprite_pieza(m[campo], genero, 1 if modo == 1 else 0, var)
                if sid in spr:
                    capas.append((orden, {'id': sid, 'e': el}))
            continue
        if modo == 2 and elem in (5, 6, 7, 11):
            # robot: el jinete no lleva armas, mochila ni capa (0x4ad375, 0x4ad663)
            continue
        # r38: la regla del exe primero (0x4ad730; variante 1 en la mano izquierda)
        var = 1 if elem == 7 else 0
        sid = sprite_pieza(look, genero, 1 if modo == 1 else 0, var)
        if sid not in spr and elem in (6, 7):
            # arcos y gomeras (dos manos) solo tienen la variante de la mano
            # izquierda (32017 = 30000 + 17 + 2000): van en 左手 (0x384)
            otra = sprite_pieza(look, genero, 1 if modo == 1 else 0, 1 - var)
            if otra in spr:
                sid, elem = otra, 7 if var == 0 else 6
        if sid not in spr and int(look or 0) >= 2000:
            # r39a (Claude): 1724 piezas con 原型外觀 >= 2000 tienen el sprite en la
            # cuenta directa de 0x4ad730 (原型外觀 + 20000 + 10000 chico), no en los
            # rangos de 0x4ad7f0: Halo Glory 5002 = shape/chr/i002b/35002 (chico) y
            # i002g/25002 (chica); Lovely Venus 2363 = 32363...
            g = 1 if genero == 'b' else 0
            for v in ((var, 1 - var) if elem == 6 else (var,)):
                d = int(look) + 20000 + g * 10000 + v * 2000 + (5000 if modo == 1 else 0)
                if d in spr:
                    sid = d
                    if v != var:
                        elem = 7 if var == 0 else 6
                    break
        if sid in spr:
            capas.append((orden, {'id': sid, 'e': elem}))
            # r39a (Claude): 發光外觀 (item.xml 'shine', registro +8). Angel.exe
            # (0x4c63b6..0x4c66c5) lo guarda al lado de la pieza (CChar+0x324[capa])
            # y lo dibuja justo despues, en la misma capa (0x4af194 / 0x4aff64),
            # siempre que el objeto este puesto: no mira el +N ni la calidad.
            ex = extras.get(int(iid)) or {}
            brillo = ex.get('brillo') or _brillos().get(int(iid)) or (_brillos().get(int(ex['base'])) if ex.get('base') else None)
            if brillo:
                gs = sprite_pieza(brillo, genero, 1 if modo == 1 else 0, 1 if elem == 7 else 0)
                if gs not in spr:
                    g = 1 if genero == 'b' else 0
                    gs = brillo + 20000 + g * 10000 + (2000 if elem == 7 else 0) + (5000 if modo == 1 else 0)
                if gs in spr:
                    capas.append((orden, {'id': gs, 'e': elem, 'b': 1}))
            continue
        pp = _pieza_pipeline(look, genero, modo)
        if pp is not None and pp['id'] in spr:
            capas.append((orden, dict(pp, e=elem)))
            continue
        ids = sorted(piezas.get((look, genero), ()))
        if not ids:
            continue
        if modo == 2:
            capas.append((orden, {'id': ids[0], 'e': elem}))
            continue
        if modo == 1 and cat not in _ROPA_MONTADO:
            # montura: el arma va en su variante montada, el sprite + 5000
            # (30001 -> 35001, 32017 -> 37017, 81111 -> 86111; 0x4ad730: + 0x1388)
            if ids[0] + 5000 not in spr:
                continue
            capas.append((orden, {'id': ids[0] + 5000, 'e': elem}))
            continue
        capas.append((orden, {'id': ids[-1] if modo == 1 else ids[0], 'e': elem}))
    # r41: el tinte del CMS de cada objeto (datos.tinte) en sus capas y el del brillo en la suya
    for k, (iid, desde) in enumerate(rangos):
        ex = extras.get(iid)
        if not ex:
            continue
        hasta = rangos[k + 1][1] if k + 1 < len(rangos) else len(capas)
        for _, capa in capas[desde:hasta]:
            t = ex.get('tinte_brillo') if capa.get('b') else ex.get('tinte')
            if t:
                capa['t'] = t
    if tapa_pelo == 2:
        return [c for _, c in sorted(capas, key=lambda x: x[0])]
    pelos = cd['pelo'][genero] or [PELO[genero]]
    if tapa_pelo == 1 and len(pelos) > 12:
        i_pelo = 12
    else:
        i_pelo = int(pelo) % len(pelos) if pelo is not None else None
    capa_pelo = {'id': montada(pelos[i_pelo] if i_pelo is not None else PELO[genero]), 'e': 9}
    if color_pelo is not None and 0 <= int(color_pelo) < len(cd['color_pelo']):
        b = cd['color_pelo'][int(color_pelo)]['bias']
        capa_pelo['t'] = ','.join(str(x) for x in b) if (b[0] or b[1]) else '-'
    # el pelo va justo antes del sombrero, para que este lo tape
    capas.append((_ORDEN_CATEGORIA.index('頭飾') - 0.5, capa_pelo))
    return [c for _, c in sorted(capas, key=lambda x: x[0])]


# ------------------------------------------------------------------ suelo
#
# El suelo de cada mapa es una grilla de casillas de 32x32, cada una pintada
# con un "pincel" (brush/brush.bNN, NN = numero de pincel en hexadecimal).
# Medido sobre map041 / map051 / map002 el 2026-10-01:
#
#   .mpc  desde 0x60, ancho*alto registros. El tamano del registro depende
#         de la version (u32 en 0x0C): 0x10005 -> 6 bytes [u8 pincel][u8][4 B]
#         0x10006 -> 7 bytes [u16 pincel][u8][4 B]. Se deduce sin adivinar:
#         (offset de la seccion siguiente, en 0x34) - 0x60 = ancho*alto*registro.
#   .bNN  [u32 id][u32 0][u32 columnas][u32 filas][u32 1][u32 8] ... hasta 0x34,
#         paleta de 256 colores RGB565 (512 B) y despues columnas*filas
#         casillas de 32x32 a 1 byte por pixel. La textura se repite: la
#         casilla (x, y) del mapa usa la (x % columnas, y % filas) del pincel.
#
# Faltan las transiciones entre pinceles (probablemente los bytes de despues
# del pincel) y los objetos del mapa (arboles, estatuas, casas), que salen de
# setting/mapobj.obd y de la seccion de registros de 74 bytes del .mpc.

def suelo_mapa(stage: int) -> bytes:
    """ancho*alto u16 LE con el pincel de cada casilla."""
    f = CACHE / 'map' / f'{int(stage)}_floor{_sufijo_mapa(stage)}.bin'
    if f.exists():
        return f.read_bytes()
    info = info_mapa(stage)
    row = _stage_row(stage) or {}
    mpc = (row.get('地圖檔') or f'map\\map{stage:03d}.mpc').replace('\\', '/')
    d = leer(mpc)
    W, H = struct.unpack_from('<II', d, 4)
    sig = struct.unpack_from('<I', d, 0x34)[0]
    rs = (sig - 0x60) // (W * H) if W and H else 0
    out = bytearray(W * H * 2)
    for i in range(W * H):
        o = 0x60 + i * rs
        b = d[o] if rs == 6 else struct.unpack_from('<H', d, o)[0]
        struct.pack_into('<H', out, 2 * i, b)
    f.parent.mkdir(parents=True, exist_ok=True)
    escribir_cache(f, bytes(out))
    return bytes(out)


def pincel_png(n: int):
    """Textura de un pincel como PNG (columnas*32 x filas*32)."""
    def gen():
        d = leer(f'brush/brush.b{int(n):02x}')
        cols, filas = struct.unpack_from('<II', d, 8)
        pal = [bytes(_sp.rgb565(struct.unpack_from('<H', d, 52 + 2 * i)[0])) + b'\xff' for i in range(256)]
        px = d[564:]
        W, H = cols * 32, filas * 32
        img = bytearray(W * H * 4)
        for c in range(cols * filas):
            cx, cy = (c % cols) * 32, (c // cols) * 32
            base = c * 1024
            for y in range(32):
                fila = px[base + y * 32: base + y * 32 + 32]
                k = ((cy + y) * W + cx) * 4
                img[k:k + 128] = b''.join(pal[v] for v in fila)
        return _png_bytes(W, H, img), {'columnas': cols, 'filas': filas}
    return _cacheado(f'brush/{int(n)}', gen)


# ------------------------------------------------------------------ transiciones del suelo
#
# Los bordes entre pinceles NO estan en la grilla del .mpc: el cliente los
# arma solo (como se ve en el radar shape/smap/NNN, que es el mapa original
# renderizado en chico: el pasto termina en diagonales suaves, no en
# escalones). Medido el 2026-10-03:
#
#   brush/brush.gic  'ICON', u32 [6] = cuantos, desde 36 u16 x cuantos: el ORDEN
#                    de los pinceles. El que esta mas adelante pinta encima.
#   brush/brush.p00  [u32 id][u32 16 columnas][u32 6 filas][u32 8], desde 32:
#                    96 mascaras de 32x32, un byte por pixel 0..31 (0 = el
#                    pincel de encima, 31 = el de abajo). Es una plantilla de
#                    manchas redondeadas; clasificadas por sus cuatro esquinas
#                    (MASCARAS) salen los 15 casos de "marching squares".
#   (brush.p01..p04, ids 109..112, son ruido 15..27: sin uso conocido)
#
# Regla (comparada contra el radar del Lyceum): en una casilla de pincel A,
# para cada pincel B de mas prioridad entre sus 8 vecinas, la esquina TL es B
# si alguna de N, NO u O es B (igual las otras); se pinta B encima con la
# mascara de esas esquinas. Asi B avanza media casilla y los escalones quedan
# en diagonal.

# bits: TL 8, TR 4, BL 2, BR 1 -> mascaras de brush.p00 (variantes)
MASCARAS = {1: [0, 6], 2: [5, 9], 4: [22, 32], 8: [25, 37], 3: [2, 3, 70, 73], 12: [34, 35, 86, 89],
            5: [16, 38, 48, 54, 62], 10: [21, 41, 47, 49, 57], 7: [28, 42, 56, 76, 94], 11: [27, 45, 55, 75, 95],
            13: [12, 40, 44, 78, 92], 14: [11, 39, 43, 79, 91], 15: [10, 13, 17, 18, 19, 20, 26, 29, 58, 61]}


def orden_pinceles() -> list:
    f = CACHE / 'brush' / 'orden.json'
    d = _json_cache(f)
    if d is not None:
        return d
    g = leer('brush/brush.gic')
    n = struct.unpack_from('<I', g, 24)[0]
    d = list(struct.unpack_from(f'<{n}H', g, 36))
    f.parent.mkdir(parents=True, exist_ok=True)
    escribir_cache(f, json.dumps(d))
    return d


def mascaras_png():
    """brush.p00 como PNG 512x192: blanco con alfa = (31 - v) * 255 / 31."""
    def gen():
        d = leer('brush/brush.p00')
        cols, filas = struct.unpack_from('<II', d, 4)
        px = d[32:]
        W, H = cols * 32, filas * 32
        img = bytearray(W * H * 4)
        for t in range(cols * filas):
            cx, cy = (t % cols) * 32, (t // cols) * 32
            for y in range(32):
                for x in range(32):
                    a = max(0, min(255, (31 - px[t * 1024 + y * 32 + x]) * 255 // 31))
                    k = ((cy + y) * W + cx + x) * 4
                    img[k:k + 4] = bytes((255, 255, 255, a))
        return _png_bytes(W, H, img), {'columnas': cols, 'filas': filas, 'casos': MASCARAS,
                                       'orden': orden_pinceles()}
    return _cacheado('brush/mascaras_v1', gen)


# ------------------------------------------------------------------ objetos
#
# Arboles, casas, estatuas, bordes de suelo... Medido el 2026-10-01 sobre
# map041, map051 y map002 (los 4.855 registros resuelven, ninguno cae fuera
# del mapa):
#
#   .mpc  seccion de registros de 74 bytes: offset en 0x18, CANTIDAD en 0x1C.
#         [u32 Sequence][i32 x][i32 y][...]  (x, y en pixeles del mapa)
#   .obd  (setting/mapobj.obd, house.obd, m01-03.obd, common.obd, npc.obd,
#         server.obd) texto con bloques [OBJECT]:
#           Sequence = 5001
#           Flags = SP_ATTRIB_SHADOW, SP_ATTRIB_STATIC, SP_ATTRIB_ZBUFFER1
#           Directory = \stage\21\
#           Sprite = Wait, 21-001-1U0, SCROVER     -> shape/stage/21/21-001-1u0.shp
# Los de server.obd y npc.obd son puntos de aparicion del servidor (los
# manda el propio servidor), no se dibujan.

_OBD = None
_OBD_ARCHIVOS = ('mapobj', 'house', 'm01', 'm02', 'm03', 'common', 'npc', 'server', 'effect', 'smallgame')


def objetos_obd():
    """Sequence -> {archivo, nombre, flags, shp:[rutas]}."""
    global _OBD
    if _OBD is None:
        _OBD = {}
        for a in _OBD_ARCHIVOS:
            r = f'setting/{a}.obd'
            if not existe(r):
                continue
            t = leer(r).decode('cp950', errors='replace')
            for blk in t.split('[OBJECT]')[1:]:
                m = re.search(r'Sequence\s*=\s*(\d+)', blk)
                if not m or int(m.group(1)) in _OBD:
                    continue
                dr = re.search(r'Directory\s*=\s*([^\r\n]*)', blk)
                sp = re.search(r'Sprite\s*=\s*([^\r\n]*)', blk)
                fl = re.search(r'Flags\s*=\s*([^\r\n]*)', blk)
                nm = re.search(r'Name\s*=\s*([^\r\n]*)', blk)
                carpeta = (dr.group(1).strip() if dr else '').replace('\\', '/').strip('/')
                shp, ms = [], []
                if sp:
                    # "Wait, #8, a1, #10, a2, a3": '#N' es la duracion (en
                    # ticks de 1/60 s) de los cuadros que siguen; 6 si no hay.
                    partes = [x.strip() for x in sp.group(1).split(',')][1:]   # [0] = accion
                    demora, vista = 6, False
                    for x in partes:
                        if x.startswith('#') and x[1:].isdigit():
                            demora = int(x[1:])
                            if not vista:             # el primero vale tambien hacia atras
                                ms = [demora] * len(ms)
                            vista = True
                        elif x and x.upper() not in ('SCROVER', 'LOOP', 'ONCE'):
                            shp.append(f'shape/{carpeta}/{x}.shp'.replace('//', '/').lower())
                            ms.append(demora)
                bb = re.search(r'BaseBias\s*=\s*([^\r\n]*)', blk)
                mb = re.search(r'MaskBias\s*=\s*([^\r\n]*)', blk)
                zx = re.search(r'ZoomX\s*=\s*([\d.]+)', blk)
                zy = re.search(r'ZoomY\s*=\s*([\d.]+)', blk)
                co = re.search(r'Color\s*=\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)', blk)
                _OBD[int(m.group(1))] = {'archivo': a, 'nombre': (nm.group(1).strip() if nm else ''),
                                         'flags': fl.group(1) if fl else '', 'shp': shp,
                                         'ms': [round(d * 1000 / 60) for d in ms],
                                         # r38e: con la capa (Base / Mask) para la paleta partida
                                         'tintes': [tuple(t[:3]) + (capa,) for t, capa in
                                                    ((_bias(bb and bb.group(1)), 'base'), (_bias(mb and mb.group(1)), 'mascara')) if t],
                                         'zoom': [float(zx.group(1)) if zx else 1.0, float(zy.group(1)) if zy else 1.0],
                                         'color': [int(x) for x in co.groups()] if co else None}
    return _OBD


# ZBUFFER2 que se pisan: escaleras (宮廷樓梯04, 山壁樓梯, 古蹟樓梯, 樓梯), puentes
# (石橋, 木橋), pisos (長樂高地板, 地版飛鏢) y plataformas (黑暗平台, no sus
# paredes 平台牆壁). Ordenados en tiras por su linea de base tapaban al jugador
# parado encima (Lyceum, 151,47); van al suelo, debajo de los personajes. Las
# banderas de paso no los separan de los setos (las dos caen sobre casillas 1 y 16).
_SE_PISA = ('樓梯', '橋', '地版', '地板', '平台')


def _se_pisa(nombre):
    return any(k in nombre for k in _SE_PISA) and '牆' not in nombre


def objetos_mapa(stage: int) -> dict:
    """{objetos: [[seq, x, y, plano, espejo, alto, capa, nube, luz, pisa, tag(, oculto)], ...]}.

    plano 0 = pegado al suelo (se dibuja antes que todo, por capa) y 1 = se
    ordena por la y con los personajes. Del registro de 74 bytes del .mpc:
      u16[0] alto: se dibuja esos px mas arriba sin cambiar su y de orden (las
             nubes van a 200-500 sobre el suelo, las flores 90 dentro del florero);
      u16[2] bit 2 espejo horizontal (setos, bordes de baldosa, faroles: se
             comprobo contra el radar shape/smap/041). Los bits 1 y 4 no se
             leyeron todavia (el 4 no es espejo vertical);
      u16[8] byte bajo: capa de los objetos del suelo (bordes y escaleras 3-7).
    nube = 1 para 雲/雲霧: el cliente las hace translucidas."""
    f = CACHE / 'map' / f'{int(stage)}_objects_v15{_sufijo_mapa(stage)}.json'
    d = _json_cache(f)
    if d is not None:
        return d
    row = _stage_row(stage) or {}
    mpc = (row.get('地圖檔') or f'map\\map{stage:03d}.mpc').replace('\\', '/')
    d = leer(mpc)
    off, n = struct.unpack_from('<II', d, 0x18)
    defs = objetos_obd()
    out = []
    for k in range(n):
        if off + 74 * k + 12 > len(d):
            break
        s, x, y = struct.unpack_from('<Iii', d, off + 74 * k)
        o = defs.get(s)
        if not o or o['archivo'] == 'npc':
            continue
        u = struct.unpack_from('<31H', d, off + 74 * k + 12) if off + 74 * k + 74 <= len(d) else (0,) * 31
        tag = u[4] >> 8
        servidor = o['archivo'] == 'server'
        if servidor and tag and ('SP_ATTRIB_HIDE' in o['flags'] or not o['shp']):
            # una marca oculta con TAG (TEST黃(1格), TAG-黃2(4格)...): no se ve, pero un evento
            # CHANGE_STATICOBJ puede cambiarla por algo visible (el 地板點 60037 de los saltos)
            out.append([s, x, y, 0, 0, 0, 0, 0, 0, 0, tag, 1])
            continue
        if not o['shp']:
            continue
        # de server.obd solo los objetos fijos (STATIC): hornos, telares y
        # cocinas de los oficios, estatuas, carteles. No los ocultos (HIDE),
        # ni el tornado 60001 (lo dibuja el cliente en cada portal), ni los
        # totems (van con su NPC)
        # MAO: el portal es el 地板點 (60037, "punto del piso": alas y remolino, 8 cuadros), que
        # no es STATIC; el tornado de AO (60001) en MAO es TAG-黑, una marca oculta
        piso = servidor and '地板點' in o['nombre'] and 'SP_ATTRIB_HIDE' not in o['flags']
        if servidor and not piso and ('SP_ATTRIB_STATIC' not in o['flags'] or 'SP_ATTRIB_HIDE' in o['flags'] or s == 60001):
            continue
        # SKIP_RENDER: fuentes de luz (光源) y marcas del editor. Se dibujaban
        # como circulos amarillos enormes en el Angel Lyceum.
        if 'SKIP_RENDER' in o['flags']:
            continue
        if not existe(o['shp'][0]):
            continue
        plano = 1 if 'ZBUFFER' in o['flags'] or servidor else 0
        # escaleras, puentes y pisos: se ordenan en tiras con los otros objetos
        # (un seto detras queda detras), pero un personaje parado encima va
        # siempre por arriba (pisa = 1; ver scene.js). En el suelo (sync_r18)
        # los setos de atras se dibujaban encima del borde de la escalera.
        pisa = 1 if 'ZBUFFER2' in o['flags'] and _se_pisa(o['nombre']) else 0
        if pisa:
            # r26, comparado con el radar shape/smap/041 y una captura del juego
            # original (la escalera de la plaza del Lyceum): los costados
            # rayados de la escalera (宮廷樓梯04) quedan DEBAJO de los setos, que
            # los tapan. Van al suelo con su capa (5/6), como en r18; en tiras
            # se veian como una pared alta y cortaban los setos en franjas.
            plano = 0
        nube = 1 if '雲' in o['nombre'] else 0
        luz = 1 if 'WHITELIGHT' in o['flags'] else 0      # se dibuja sumando (lighter)
        alto = u[0] if u[0] < 2000 else 0
        if plano == 0 and alto and not nube:
            # r38 (Franco): lo que va levantado (u16[0]) sobre otro objeto, como
            # las llamas azules 大火1-1-藍色 (alto 90) dentro de los floreros
            # 花瓶01 (ZBUFFER1), se ordena con ellos por la y. En el suelo quedaba
            # debajo del florero y de los bordes del piso (capa 7): la llama del
            # florero de abajo del Training Palace no se veia.
            plano = 1
        if piso:
            plano = 0                    # va en el suelo, debajo de los personajes
        # u16[4] >> 8: el TAG del objeto (光柱閘門 101, 102...: EVENT_ACT_CHANGE_STATICOBJ [tag, objeto])
        # el 地板點 de los portales va arriba de los bordes y escalones del suelo (capa 3-7): en la salida
        # "Portal" de Celestial Athens (180,119, sobre la escalera 5961 de capa 7) quedaba tapado del todo
        capa = 255 if piso else u[8] & 0xFF
        out.append([s, x, y, plano, 1 if u[2] & 2 else 0, u[0] if u[0] < 2000 else 0, capa, nube, luz, pisa,
                    u[4] >> 8])
    # los del suelo, por capa (estable: dentro de una capa, en el orden del
    # archivo). r29: las paredes ZBUFFER2 que van al suelo (los costados
    # rayados 宮廷樓梯04) van ANTES que todo el resto del suelo: los escalones y
    # las cornisas (宮廷樓梯01/03/05) quedan encima. Franco: la pared tapaba
    # escalones (escalera derecha e izquierda del Lyceum) y cortaba la fila de
    # ladrillos de arriba de la pared (central). Contra el radar shape/smap/041
    # da mas parecido que por capa (y que las paredes al final).
    out.sort(key=lambda r: (r[3], 0 if r[3] or r[9] else 1, r[6] if r[3] == 0 else 0))
    r = {'stage': stage, 'objetos': out}
    f.parent.mkdir(parents=True, exist_ok=True)
    escribir_cache(f, json.dumps(r))
    return r


def _linea_base(c):
    """SP_ATTRIB_ZBUFFER2 (959 objetos: setos en diagonal 草牆, escaleras
    宮廷樓梯04...): el orden de dibujo no es un punto sino una linea, la base
    del objeto. Se ajusta una recta al pixel opaco mas bajo de cada columna:
    [a, s] con y = a + s * x en coordenadas de la imagen. El cliente lo dibuja
    en tiras verticales y ordena cada una con su y de la recta."""
    w, h, px = c['ancho'], c['alto'], c['rgba']
    xs, ys = [], []
    for x in range(0, w, 2):
        for y in range(h - 1, -1, -1):
            if px[(y * w + x) * 4 + 3] > 128:
                xs.append(x); ys.append(y)
                break
    if len(xs) < 4:
        return None
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs) or 1
    pend = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    pend = max(-0.75, min(0.75, pend))
    return [round(my - pend * mx, 2), round(pend, 4)]


def _base_columnas(c, paso=4):
    """El pixel opaco mas bajo de cada grupo de `paso` columnas (-1 si no hay):
    la base real del dibujo. Las paredes en L (la esquina del muro del colegio,
    los canteros) no son una recta: con zlinea la esquina quedaba mas abajo
    que el pie del que estaba delante y lo tapaba (playtest r24)."""
    w, h, px = c['ancho'], c['alto'], c['rgba']
    out = []
    for x0 in range(0, w, paso):
        b = -1
        for x in range(x0, min(w, x0 + paso)):
            for y in range(h - 1, b, -1):
                if px[(y * w + x) * 4 + 3] > 128:
                    b = y
                    break
        out.append(b)
    return out


_SPR_PIPE = None


def _sprite_pipeline(sid):
    """web_cache/pipeline/v1/sprites.json: {monstruos|npcs|mascotas|monturas:
    {id: {shp, tintes, nombre}}} (los que no tienen .spr)."""
    global _SPR_PIPE
    if _SPR_PIPE is None:
        _SPR_PIPE = {}
        try:
            d = json.loads((CACHE / 'pipeline' / 'v1' / 'sprites.json').read_text(encoding='utf-8'))
            for grupo in d.values():
                for k, v in (grupo or {}).items():
                    if v and v.get('shp') and str(k).isdigit():
                        _SPR_PIPE.setdefault(int(k), v)
        except (OSError, ValueError):
            pass
    return _SPR_PIPE.get(int(sid))


def objeto_png(seq: int):
    """(png, meta) de un objeto del mapa. Si el .obd le da varios cuadros
    (fuego, agua, mariposas) el png es una tira y meta['cuadros'] trae
    [{x, ancho, alto, ancla_x, ancla_y, ms}]; ancho/alto/ancla de arriba son
    los del primer cuadro."""
    def gen():
        o = objetos_obd().get(int(seq))
        if not o or not o['shp']:
            raise KeyError(f'objeto {seq} sin grafico')
        rutas = [(r, d) for r, d in zip(o['shp'], o.get('ms') or [100] * len(o['shp'])) if existe(r)]
        if not rutas:
            # r38c: el .obd nombra una carpeta que no esta (los cristales M352
            # "\mon\m352\24-165-2U0"); el pipeline encontro el mismo .shp en
            # shape/stage (web_cache/pipeline/v1/sprites.json)
            alt = _sprite_pipeline(seq)
            if alt and existe(alt['shp']):
                rutas = [(alt['shp'], 100)]
                if alt.get('tintes') and not o.get('tintes'):
                    o = dict(o, tintes=[tuple(t[:3]) for t in alt['tintes']])
        if not rutas:
            raise KeyError(f'objeto {seq}: no estan sus .shp')
        # BaseBias/MaskBias del .obd tambien en los objetos del mapa: el
        # 大火1-1-藍色 (fuego azul del Training Palace) es el fuego naranja con
        # BaseBias 0x20 (tono 180) sobre la clave 0xed87 en rango 11 (de tono);
        # los 花叢01-3 (448 en el Lyceum) cambian de color igual.
        tintes = o.get('tintes') or []
        # r38e: el tinte de Angel.exe (Base y Mask, ver tools/sprites.py "Bias")
        color = None
        if o.get('color') and 'WHITELIGHT' in o['flags']:
            k = [v / 255 for v in o['color']]
            mult = lambda c: tuple(int(v * f) for v, f in zip(c, k))
            color = _sp.encadenar(color, mult)
        extra = {}
        if o.get('zoom') and o['zoom'] != [1.0, 1.0]:
            extra['zoom'] = o['zoom']
        if len(rutas) == 1:
            if 'ZBUFFER2' not in o['flags'] and not color and not extra and not tintes:
                return imagen_shp(rutas[0][0])
            c = _sp.tlhs_bias(leer(rutas[0][0]), 0, tintes, color=color)
            meta = {k: c[k] for k in ('ancho', 'alto', 'ancla_x', 'ancla_y')}
            if 'ZBUFFER2' in o['flags']:
                meta['zlinea'] = _linea_base(c)
                meta['zbase'] = _base_columnas(c)
            meta.update(extra)
            return _png_bytes(c['ancho'], c['alto'], c['rgba']), meta
        decod, cuadros = {}, []
        for r, d in rutas:
            if r not in decod:
                decod[r] = _sp.tlhs_bias(leer(r), 0, tintes, color=color)
            cuadros.append((decod[r], d))
        unicos = list(decod.values())
        W, H, img, meta = _sp.hoja(unicos)
        pos = {id(c): m for c, m in zip(unicos, meta)}
        lista = [{k: pos[id(c)][k] for k in ('x', 'ancho', 'alto', 'ancla_x', 'ancla_y')} | {'ms': max(16, d)}
                 for c, d in cuadros]
        return _png_bytes(W, H, img), dict({k: lista[0][k] for k in ('ancho', 'alto', 'ancla_x', 'ancla_y')},
                                           cuadros=lista, total=sum(c['ms'] for c in lista), **extra)
    return _cacheado(f'obj/v10/{int(seq)}', gen)  # r38c: los que fallaban no tienen cache


def habilidades():
    """Las habilidades de setting/eng/skill.xml: [{id, nombre, texto}]."""
    f = CACHE / 'skills.json'
    d = _json_cache(f)
    if d is not None:
        return d
    t = leer('setting/eng/skill.xml').decode('utf-8', errors='replace')
    out = []
    for m in re.finditer(r'<技能\s+([^>]*)/?>', t):
        a = dict(re.findall(r'([^\s=]+)="([^"]*)"', m.group(1)))
        if a.get('編號', '').isdigit():
            txt = re.sub(r'/c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', a.get('說明', '')).replace('\\n', '\n')
            out.append({'id': int(a['編號']), 'nombre': a.get('名稱', ''), 'texto': txt})
    escribir_cache(f, json.dumps(out, ensure_ascii=False))
    return out


# ------------------------------------------------------------------ items
# Icono de un item: 原型介面 de item.xml -> setting/itemicon*.xml
# (<icon id="5129" dir="\item\" normal="i0129">) -> shape/item/i0129.shp

_ICONOS = None
_ITEM_INFO = None


_ICONO_TINTE = {}


def _iconos():
    """icono -> ruta del .shp. Muchos iconos comparten dibujo y cambian solo
    de color: <icon id="5612" normal="i0256" basebias="0xfe0803"
    basecolor="0xff17" baserange="2"> es el pergamino i0256 tenido (los de
    Sword, Axe, Spear y Bow son el mismo rollo en cuatro colores). El tinte
    queda en _ICONO_TINTE."""
    global _ICONOS
    if _ICONOS is None:
        _ICONOS = {}
        rx = re.compile(r'<icon\s+id="(\d+)"\s+dir="([^"]*)"\s+normal="([^"]+)"([^>]*)>')
        for n in ('itemicon', 'itemicon1', 'itemicon2', 'itemicon3', 'itemicon4'):
            r = f'setting/{n}.xml'
            if existe(r):
                for i, dr, nm, resto in rx.findall(leer(r).decode('utf-8', errors='replace')):
                    _ICONOS[int(i)] = f"shape/{dr.replace(chr(92), '/').strip('/')}/{nm}.shp".lower()
                    a = dict(re.findall(r'((?:base|mask)\w+)="([^"]*)"', resto))
                    tt = []
                    for capa in ('base', 'mask'):        # siempre los dos: [base, mascara]
                        try:
                            tt.append((int(a.get(capa + 'bias') or '0', 0), int(a.get(capa + 'color') or '0', 0),
                                       int(a.get(capa + 'range') or '0', 0)))
                        except ValueError:
                            tt.append((0, 0, 0))
                    if any(x[0] or x[1] for x in tt):
                        _ICONO_TINTE[int(i)] = tt
    return _ICONOS



def item_info(item_id: int) -> dict:
    """{id, nombre, categoria, icono}. Lee las nueve tablas de items."""
    global _ITEM_INFO
    if _ITEM_INFO is None:
        _ITEM_INFO = {}
        con = sqlite3.connect(f'file:{RAIZ / "corpus" / "content.db"}?mode=ro', uri=True)
        try:
            for t in ['item'] + [f'item{i}' for i in range(2, 10)]:
                cols = [r[1] for r in con.execute(f'pragma table_info({t})')]
                if '原型介面' not in cols:
                    continue
                for iid, nom, cat, ico in con.execute(
                        f'select id, 基本名稱, 物品類別, 原型介面 from {t}'):
                    if str(iid).isdigit():
                        _ITEM_INFO[int(iid)] = (nom or f'Item {iid}', cat or '',
                                                int(ico) if str(ico).isdigit() else 0)
        finally:
            con.close()
    nom, cat, ico = _ITEM_INFO.get(int(item_id), (f'Item {item_id}', '', 0))
    return {'id': int(item_id), 'nombre': nom, 'categoria': cat, 'icono': ico}


def _icono_tenido(d, t):
    """Un icono (.shp) con los Bias de itemicon*.xml / skillicon.xml: t =
    [(bias, color, rango)] base y mascara. r38e: la regla exacta de Angel.exe
    (tools/sprites.py, "Bias"): indexado -> Mask en 0..N-1 y Base en N..255
    (N = byte 0x44 del TLHS); RGB565 directo -> solo la Base."""
    tt = [tuple(x) + (('base', 'mascara')[min(k, 1)],) for k, x in enumerate(t) if x and x[0]]
    return _sp.tlhs_bias(d, 0, tt)


def icono_png(icon_id: int):
    def gen():
        r = _iconos().get(int(icon_id))
        if not r or not existe(r):
            raise KeyError(f'icono {icon_id}')
        t = _ICONO_TINTE.get(int(icon_id))
        if not t:
            return imagen_shp(r)
        # base y mascara con la MISMA regla de paleta que la ropa puesta
        # (tenir_paleta): el tinte va al grupo de la paleta donde esta la
        # clave. Antes se tenia todo lo cercano a la clave en la imagen entera.
        c = _icono_tenido(leer(r), t)
        return _png_bytes(c['ancho'], c['alto'], c['rgba']), \
            {k: c[k] for k in ('ancho', 'alto', 'ancla_x', 'ancla_y')}
    _iconos()
    return _cacheado(f'icon/{int(icon_id)}' + ('_t6' if int(icon_id) in _ICONO_TINTE else ''), gen)


def tienda(shop_id: int) -> list:
    """Lo que vende una tienda (tabla shop de content.db, columnas item1..N)
    con el precio de compra que cobra el servidor (app._precio_compra:
    price de item.xml * 7/8)."""
    con = sqlite3.connect(f'file:{RAIZ / "corpus" / "content.db"}?mode=ro', uri=True)
    try:
        cols = [r[1] for r in con.execute('pragma table_info(shop)')]
        row = con.execute('select * from shop where id=?', (str(shop_id),)).fetchone()
        if not row:
            return []
        d = dict(zip(cols, row))
        ids = [int(d[c]) for c in cols if re.fullmatch(r'item\d+', c) and str(d.get(c) or '').isdigit()]
        out = []
        for iid in ids:
            r = con.execute('select price from item where id=?', (str(iid),)).fetchone()
            precio = int(float(r[0])) if r and r[0] else 0
            i = item_info(iid)
            out.append({'id': iid, 'nombre': i['nombre'], 'icono': i['icono'],
                        'precio': max(1, int(precio * 7 / 8))})
        return out
    finally:
        con.close()


def precalentar():
    """Arma los indices que se usan al entrar al mundo, para que la primera
    vez no frene el bucle del servidor (lo llama web.py al arrancar)."""
    indice(); sprites(); _items(); _piezas(); item_info(0); obd_sprites(); doll()


# ------------------------------------------------------------------ sprites: .obd
#
# Cada sprite de personaje / monstruo / NPC tiene su bloque [OBJECT] en
# setting/char*.obd y npc*.obd. De ahi salen dos cosas que el .spr no trae:
#
#   BaseBias / MaskBias = p1, p2, p3   el tinte (ver tools/sprites.tenir).
#       El Students' Uniform es gris en el .spr y sale azul (chico,
#       0xa0a22) o rosa (chica, 0x9093c); el Little Slarm usa el sprite azul
#       m035 y sale verde (BaseBias 0x11).
#   Sprite = Wait, fw013*, #8, fw023*, fw033*, fw023*
#       el ORDEN de los cuadros (aca 1-2-3-2, ida y vuelta) y su duracion:
#       #N = N ticks de DelayUnit (60 por segundo).
# npc.obd manda sobre npc_hch.obd / npc_alan.obd (variantes de otros servidores).

_OBD_SPR = None
_OBD_SPR_ARCHIVOS = ('char', 'char2', 'char3', 'char4', 'npc', 'npc_hch', 'npc_alan')


def _bias(txt):
    if not txt:
        return None
    try:
        v = [int(x.strip(), 0) for x in txt.split(',')[:3]]
        return v if len(v) == 3 else None
    except ValueError:
        return None


def obd_sprites():
    global _OBD_SPR
    if _OBD_SPR is not None:
        return _OBD_SPR
    f = CACHE / 'obd_sprites.json'
    d = _json_cache(f)
    if d is not None:
        _OBD_SPR = {int(k): v for k, v in d.items()}
        return _OBD_SPR
    out = {}
    rx_tok = re.compile(r'([a-z])(\d)(\d)\d\*?$')
    for a in _OBD_SPR_ARCHIVOS:
        r = f'setting/{a}.obd'
        if not existe(r):
            continue
        t = leer(r).decode('cp950', errors='replace')
        for blk in t.split('[OBJECT]')[1:]:
            m = re.search(r'Sequence\s*=\s*(\d+)', blk)
            if not m or int(m.group(1)) in out:
                continue
            anims = {}
            for linea in re.findall(r'Sprite\s*=\s*([^\r\n]*)', blk):
                toks = [x.strip() for x in linea.split(',')]
                if not toks:
                    continue
                accion, delay, sec = toks[0].lower(), 6, []
                for tk in toks[1:]:
                    if tk.startswith('#') and tk[1:].isdigit():
                        delay = int(tk[1:])
                    else:
                        mm = rx_tok.search(tk.lower())
                        if mm:
                            sec.append([f'{mm.group(1)}{mm.group(2)}{mm.group(3)}', delay])
                if sec:
                    anims[accion] = sec
            bb = re.search(r'BaseBias\s*=\s*([^\r\n]*)', blk)
            mb = re.search(r'MaskBias\s*=\s*([^\r\n]*)', blk)
            out[int(m.group(1))] = {'base': _bias(bb and bb.group(1)), 'mascara': _bias(mb and mb.group(1)),
                                    'anims': anims}
    escribir_cache(f, json.dumps(out))
    _OBD_SPR = out
    return out


def tintes_por_defecto(sprite_id: int):
    """[(p1, p2, p3, capa)]: capa 'base' o 'mascara' (ver sprites.tenir_paleta)."""
    o = obd_sprites().get(int(sprite_id)) or {}
    return [tuple(o[k]) + (k,) for k in ('base', 'mascara') if o.get(k)]


def banderas_mapa(stage: int) -> bytes:
    """ancho*alto bytes: el byte que sigue al pincel en la grilla del .mpc.

    Es la transitabilidad. Medido pintandolo sobre el Angel Lyceum: 0 = suelo
    caminable (calza con plazas y caminos), 1 = bloqueado (setos, muros,
    bordes), 2 = fuera del mapa (nubes, cielo), 16 = edificios; 4 y 8 aparecen
    sueltos sobre suelo caminable. El cliente web bloquea los bits 1, 2 y 16."""
    f = CACHE / 'map' / f'{int(stage)}_walk{_sufijo_mapa(stage)}.bin'
    if f.exists() and f.stat().st_size:
        return f.read_bytes()
    row = _stage_row(stage) or {}
    mpc = (row.get('地圖檔') or f'map\\map{stage:03d}.mpc').replace('\\', '/')
    d = leer(mpc)
    W, H = struct.unpack_from('<II', d, 4)
    rs = (struct.unpack_from('<I', d, 0x34)[0] - 0x60) // (W * H) if W and H else 0
    o = 1 if rs == 6 else 2
    out = bytes(d[0x60 + i * rs + o] for i in range(W * H))
    f.parent.mkdir(parents=True, exist_ok=True)
    escribir_cache(f, out)
    return out


# ------------------------------------------------------------------ efectos de magia
#
# El 特效編號 de magic.xml es una carpeta: shape/magic/<NNN>/ (136 = Slicing
# Hit). Adentro, cuadros sueltos "s<GGG><FF><DD>.shp": GGG grafico, FF numero
# de cuadro, DD direccion o variante. La composicion exacta (que grafico va
# primero, donde, cuanto dura) esta en script/magic.so, un bytecode que todavia
# no se leyo. Mientras tanto: el grafico con mas cuadros, en una direccion, a
# ~70 ms por cuadro, centrado en su ancla.

_RX_EFECTO = re.compile(r'^(.*?)(\d*)\.shp$')


def _partes_efecto(nombre):
    """'s2100105.shp' -> (('s', 7, '210'), '01', '05'): grupo, indice a, indice b.
    Los nombres varian (s0109, s079011, a01010101, light00000...): con 5 o mas
    digitos los 3 primeros son el grafico; el resto se parte al medio."""
    m = _RX_EFECTO.match(nombre)
    if not m:
        return None
    pre, d = m.group(1), m.group(2)
    g, r = (d[:3], d[3:]) if len(d) >= 5 else ('', d)
    k = len(r) // 2
    return (pre, len(d), g), r[:k], r[k:]


def tintes_de(crudo):
    """r41: 'p1,p2,p3[,m];...' (la consulta ?t= o datos.tinte) -> [(p1, p2, p3[, 'mascara'])] o None."""
    if not crudo:
        return None
    try:
        return [] if crudo == '-' else [tuple(int(x, 0) for x in t.split(',')[:3]) + (('mascara',) if t.split(',')[3:4] == ['m'] else ())
                                        for t in str(crudo).split(';') if t]
    except ValueError:
        return None


def sufijo_tintes(tintes):
    return '_'.join(f'{t[0]:x}-{t[1]:x}-{t[2]}' + ('m' if t[3:] == ('mascara',) else '') for t in tintes or ())


def efecto_png(n: int, tintes=None):
    """r41: `tintes` = el tinte del hechizo (datos._tinte) sobre los colores del efecto."""
    color = _sp.encadenar(*[_sp.tenir(*t[:3]) for t in tintes or ()])

    def gen():
        pref = f'shape/magic/{int(n):03d}/'
        grupos = {}
        for r in indice():
            if r.startswith(pref) and 'nullshp' not in r:
                x = _partes_efecto(r[len(pref):])
                if x:
                    grupos.setdefault(x[0], []).append((x[1], x[2], r))
        if not grupos:
            raise KeyError(f'efecto {n}')
        # el grafico con mas archivos. De sus dos indices, el que mas valores
        # distintos tiene son los cuadros; del otro (direccion) se usa el del medio.
        g = max(grupos, key=lambda k: len(grupos[k]))
        fs = grupos[g]
        va, vb = sorted({x[0] for x in fs}), sorted({x[1] for x in fs})
        if len(vb) >= len(va):
            fijo = va[len(va) // 2]
            cuadros = sorted((x[1], x[2]) for x in fs if x[0] == fijo)
        else:
            fijo = vb[len(vb) // 2]
            cuadros = sorted((x[0], x[2]) for x in fs if x[1] == fijo)
        decod = []
        for _, r in cuadros[:40]:
            try:
                decod.append(_sp.tlhs(leer(r), color=color))
            except Exception:
                pass
        if not decod:
            raise KeyError(f'efecto {n}: sin cuadros legibles')
        W, H, img, meta = _sp.hoja(decod)
        con_signo = lambda v: v - (1 << 32) if v >= (1 << 31) else v
        lista = [{'x': m['x'], 'ancho': m['ancho'], 'alto': m['alto'], 'ancla_x': con_signo(m['ancla_x']),
                  'ancla_y': con_signo(m['ancla_y'])} for m in meta]
        return _png_bytes(W, H, img), {'cuadros': lista, 'ms': 70, 'grafico': ''.join(map(str, g))}
    return _cacheado(f'effect/v7/{int(n)}' + (f'_{sufijo_tintes(tintes)}' if color else ''), gen)


# ------------------------------------------------------------------ hechizos

_ICONOS_SKILL = None


def magia(magic_id: int) -> dict:
    """Lo que la barra F1-F12 necesita de un hechizo (tabla magic de content.db).

    objetivo: 'enemigo' (對象=角色), 'propio' (自己), 'suelo' (地面), 'grupo', 'cadaver'.
    rango en casillas (射程), cast/cd en ms (前置時間 / 後置時間)."""
    con = sqlite3.connect(f'file:{RAIZ / "corpus" / "content.db"}?mode=ro', uri=True)
    try:
        cols = [r[1] for r in con.execute('pragma table_info(magic)')]
        r = con.execute('select * from magic where id=?', (str(int(magic_id)),)).fetchone()
    finally:
        con.close()
    if not r:
        return {'id': int(magic_id), 'nombre': f'Hechizo {magic_id}', 'icono': 0, 'objetivo': 'enemigo',
                'rango': 1, 'mp': 0, 'sp': 0, 'cast': 0, 'cd': 1000, 'accion': 'att', 'desc': ''}
    d = dict(zip(cols, r))
    num = lambda k, por=0: int(float(d[k])) if d.get(k) not in (None, '') else por
    obj = {'角色': 'enemigo', '自己': 'propio', '地面': 'suelo', '隊伍': 'grupo', '屍體': 'cadaver'}.get(d.get('對象'), 'enemigo')
    if obj == 'enemigo' and d.get('不能對怪物施放') == '是':
        obj = 'aliado'          # curas: se tiran sobre uno mismo o un jugador
    accion = {'攻擊動作': 'att', '施法動作': 'cast', '射擊動作': 'sht', '無動作': ''}.get(d.get('施展動作'), 'cast')
    return {'id': int(magic_id), 'nombre': d.get('name') or '', 'icono': num('介面圖號'),
            'objetivo': obj, 'rango': num('射程', 1) or 1, 'area': num('範圍'),
            'mp': num('消耗MP'), 'sp': num('消耗SP燈'), 'cast': num('前置時間'),
            'cd': max(num('後置時間', 1000), 300), 'accion': accion, 'efecto': num('特效編號'),
            'desc': d.get('desc') or ''}


_ICONO_SKILL_TINTE = {}


def icono_skill_png(icon_id: int):
    """setting/skillicon.xml: <icon id="10623" dir="\\skill\\" normal="m136">.
    699 de los 2263 traen basebias/maskbias como los de items (los hechizos
    del Assassin, las cartas de exp): se tinen con la misma regla."""
    global _ICONOS_SKILL
    if _ICONOS_SKILL is None:
        _ICONOS_SKILL = {}
        rx = re.compile(r'<icon\s+id="(\d+)"\s+dir="([^"]*)"\s+normal="([^"]+)"([^>]*)>')
        if existe('setting/skillicon.xml'):
            for i, dr, nm, resto in rx.findall(leer('setting/skillicon.xml').decode('utf-8', errors='replace')):
                _ICONOS_SKILL[int(i)] = f"shape/{dr.replace(chr(92), '/').strip('/')}/{nm}.shp".lower()
                a = dict(re.findall(r'((?:base|mask)\w+)="([^"]*)"', resto))
                tt = []
                for capa in ('base', 'mask'):
                    try:
                        tt.append((int(a.get(capa + 'bias') or '0', 0), int(a.get(capa + 'color') or '0', 0),
                                   int(a.get(capa + 'range') or '0', 0)))
                    except ValueError:
                        tt.append((0, 0, 0))
                if any(x[0] or x[1] for x in tt):
                    _ICONO_SKILL_TINTE[int(i)] = tt

    def gen():
        r = _ICONOS_SKILL.get(int(icon_id))
        if not r or not existe(r):
            raise KeyError(f'icono de hechizo {icon_id}')
        t = _ICONO_SKILL_TINTE.get(int(icon_id))
        if not t:
            return imagen_shp(r)
        c = _icono_tenido(leer(r), t)
        return _png_bytes(c['ancho'], c['alto'], c['rgba']), \
            {k: c[k] for k in ('ancho', 'alto', 'ancla_x', 'ancla_y')}
    return _cacheado(f'skill_icon/{int(icon_id)}' + ('_t2' if int(icon_id) in _ICONO_SKILL_TINTE else ''), gen)


# ------------------------------------------------------------------ interfaz
#
# Las ventanas del cliente estan definidas en setting/eng/wnd01..05.xml:
#   <window class="WND_CLASS_BASE" id="158" range="0,0,205,62" icon="158">
#       <child>159</child> ...                      (posiciones relativas)
#   <icon id="158" dir="\wnd01\" normal="w008_01_1" focus=... down=...>
#   <color id="103" normal="255,255,255" .../>
# El cliente web las arma tal cual (web/ui.js), asi la ficha, la barra
# F1-F12, el minimapa y las demas salen con los graficos y medidas originales.

def _xml_mas_nuevo(nombre):
    for pak in reversed(_pk.ORDEN):
        r = f'setting/eng/{nombre}'
        # el indice es global (gana el ultimo parche); basta con leerlo
        break
    for r in (f'setting/eng/{nombre}', f'setting/{nombre}'):
        if existe(r):
            return leer(r).decode('utf-8', errors='replace')
    return ''


def ui():
    f = CACHE / 'ui_v5.json'          # v5: las <template> aparte (las plantillas de derive: 70020, 70100, 50101...)
    d = _json_cache(f)
    if d is not None:
        return _ui_otros(f, d)
    ventanas, iconos, colores, textos, plantillas = {}, {}, {}, {}, {}
    rx_attr = re.compile(r'([\w]+)\s*=\s*"([^"]*)"')
    # MAO trae tambien wnd06..wnd08 (habilidades, equipos, reclutamiento, etapas...)
    for n in ('wnd01.xml', 'wnd02.xml', 'wnd03.xml', 'wnd04.xml', 'wnd05.xml', 'wnd06.xml', 'wnd07.xml', 'wnd08.xml'):
        t = _xml_mas_nuevo(n)
        t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
        for m in re.finditer(r'<(window|template)\s+([^>]*?)(/>|>(.*?)</(?:window|template)>)', t, re.S):
            a = dict(rx_attr.findall(m.group(2)))
            if not a.get('id', '').lstrip('-').isdigit():
                continue
            cuerpo = m.group(4) or ''
            estilo = re.findall(r'(\w+)=""', ' '.join(re.findall(r'<style\s+([^>]*)/?>', cuerpo))) + \
                a.get('style', '').replace(',', ' ').split()
            v = {k: _html.unescape(a[k]) for k in a if k not in ('id', 'style')}
            v['hijos'] = [int(x) for x in re.findall(r'<child>(-?\d+)</child>', cuerpo)]
            v['estilo'] = sorted(set(estilo))
            for ev in ('OnCommand', 'OnClose', 'OnUpdate', 'OnDrop', 'OnDrag', 'OnCommandEx'):
                mm = re.search(rf'<{ev}>\s*(\w+)\s*</{ev}>', cuerpo)
                if mm:
                    v[ev] = mm.group(1)
            # las plantillas tienen su propio espacio de ids (50101 es plantilla y tambien la casilla 1 de la mochila)
            (plantillas if m.group(1) == 'template' else ventanas).setdefault(a['id'], v)
        for m in re.finditer(r'<icon\s+([^>]*?)/?>', t):
            a = dict(rx_attr.findall(m.group(1)))
            if a.get('id', '').isdigit():
                iconos.setdefault(a['id'], {k: a[k] for k in a if k != 'id'})
        for m in re.finditer(r'<color\s+([^>]*?)/?>', t):
            a = dict(rx_attr.findall(m.group(1)))
            if a.get('id', '').isdigit():
                colores.setdefault(a['id'], {k: a[k] for k in a if k != 'id'})
    # los textos en ingles de cada ventana (wndtextNN.xml: title / tooltext)
    for n in ('wndtext01.xml', 'wndtext02.xml', 'wndtext03.xml', 'wndtext04.xml', 'wndtext05.xml', 'wndtext06.xml',
              'wndtext07.xml', 'wndtext08.xml'):
        t = _xml_mas_nuevo(n)
        for m in re.finditer(r'<window\s+([^>]*?)/?>', t):
            a = dict(rx_attr.findall(m.group(1)))
            if a.get('id', '').lstrip('-').isdigit() and (a.get('title') or a.get('tooltext')):
                textos.setdefault(a['id'], {k: _html.unescape(a[k]) for k in ('title', 'tooltext') if a.get(k)})
    d = {'ventanas': ventanas, 'iconos': iconos, 'colores': colores, 'textos': textos, 'plantillas': plantillas}
    escribir_cache(f, json.dumps(d, ensure_ascii=False))
    return _ui_otros(f, d)


def _ui_otros(f, d):
    """MAO: setting/othericon.xml (4012.. emot/emNNN, 4046.. emot/phiz/NNN: los iconos de los emotes) y
    setting/peticon.xml (los retratos de las mascotas, 頭像編號 de pet.xml) se suman a los iconos de las ventanas (los
    de wnd*.xml ganan). Se agrega una sola vez a la cache."""
    if d.get('otros') == 2:
        return d
    rx_attr = re.compile(r'([\w]+)\s*=\s*"([^"]*)"')
    hubo = False
    for nombre in ('setting/othericon.xml', 'setting/peticon.xml'):
        if not existe(nombre):
            continue
        try:
            t = leer(nombre).decode('utf-8', errors='replace')
        except (OSError, KeyError):
            return d                                # sin el cliente (la copia de prueba con la cache sola)
        hubo = True
        for m in re.finditer(r'<icon\s+([^>]*?)/?>', t):
            a = dict(rx_attr.findall(m.group(1)))
            if a.get('id', '').isdigit():
                d['iconos'].setdefault(a['id'], {k: a[k] for k in a if k != 'id'})
    if hubo:
        d['otros'] = 2
        escribir_cache(f, json.dumps(d, ensure_ascii=False))
    return d


_CARTAS_ICONO = None


def carta_png(icon_id: int):
    """r38c: setting/cardicon.xml (<icon id="25001" dir="\\card\\" normal="c0001">):
    el dibujo de cada carta (card.xml 圖號), los marcos y los de los sets
    (s011/s012/s013: sin completar, completo, canjeado)."""
    global _CARTAS_ICONO
    if _CARTAS_ICONO is None:
        _CARTAS_ICONO = {}
        if existe('setting/cardicon.xml'):
            t = leer('setting/cardicon.xml').decode('utf-8', errors='replace')
            for i, dr, nm in re.findall(r'<icon\s+id="(\d+)"\s+dir="([^"]*)"\s+normal="([^",]+)', t):
                _CARTAS_ICONO[int(i)] = f"shape/{dr.replace(chr(92), '/').strip('/')}/{nm.strip()}.shp".lower()
    r = _CARTAS_ICONO.get(int(icon_id))
    if not r or not existe(r):
        raise KeyError(f'carta {icon_id}')
    return imagen_shp(r)


def ui_icono(icon_id: int, estado: str = 'normal'):
    """(png, meta) de un icono de interfaz. 'focus' puede traer una animacion
    ('btn247_f,#12, btn247_n'): se usa el primer cuadro. 'normal' en focus/down
    significa "igual que normal"."""
    i = ui()['iconos'].get(str(int(icon_id)))
    if not i:
        raise KeyError(f'icono de interfaz {icon_id}')
    nombre = (i.get(estado) or 'normal').split(',')[0].strip()
    if nombre == 'normal' or not nombre:
        nombre = i.get('normal', '').split(',')[0].strip()
    carpeta = i.get('dir', '').replace('\\', '/').strip('/')
    ruta = f'shape/{carpeta}/{nombre}.shp'.lower()
    seguro = re.sub(r'[^a-z0-9_.-]', '_', ruta)
    if not existe(ruta) and not (CACHE / f'shp/v4/{seguro}.png').exists():
        raise KeyError(ruta)
    return imagen_shp(ruta)
