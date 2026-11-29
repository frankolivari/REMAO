"""
Fuentes de graficos y sonidos para la biblioteca de assets (r40s).

  'ao'   el cliente de AO (AO-Client/): es server/assets.py tal cual, el mismo
         modulo que usa el juego (cero cambios de comportamiento).
  'mao'  el cliente de MAO (MAO/, 天使之戀2, solo lectura): el MISMO assets.py
         cargado como un segundo modulo, apuntado a MAO/ con AO_CLIENTE y con
         su cache aparte en web_cache/fuentes/mao/<VERSION>/. Encima se le
         aplican las correcciones medidas el 07/10 (claude/plan_biblioteca_assets.md,
         punto 3), sin tocar assets.py:
           - los xml estan en setting/big5/ (traducidos al ingles), no en setting/eng/;
           - _stage_row sale del stage.xml de MAO (no de corpus/content.db, que es de AO);
           - sprites: tambien shape/chNN/(chr|mon|npc)/ y acciones con guion bajo;
             si el .obd pisa la lista de acciones de un id se suman los .spr directos;
           - cuadros con nombre que no es del estilo AO (a013): direccion y cuadro
             salen de los ultimos 3 digitos;
           - .obd de objetos y efectos: se suman mbao01 y mbao02;
           - paks: music, data1, update, update2, update19..update22 (sin distinguir
             mayusculas en el nombre del archivo).
         fx.py (los efectos de magic.so) tambien se carga una segunda vez sobre ese modulo.

Nada de aca escribe fuera de web_cache/ (y la de MAO solo en web_cache/fuentes/mao/).
Las caches van versionadas (VERSION): en la Mac no se borra nada, una version
nueva usa otra carpeta.
"""
import importlib.util
import os
import pathlib
import re
import sys
import threading
import types

RAIZ = pathlib.Path(__file__).resolve().parent.parent
for _p in (RAIZ / 'server', RAIZ / 'tools'):      # sin cambiar el orden si ya estan
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

VERSION = 'v1'
CACHE_FUENTES = pathlib.Path(os.environ.get('AO_CACHE_FUENTES') or RAIZ / 'web_cache' / 'sources')

FUENTES = {
    'ao': {'nombre': 'Angels Online', 'xml': 'setting/eng/'},
    'mao': {'nombre': 'MAO (AngelLove2)', 'xml': 'setting/big5/',
            'cliente': pathlib.Path(os.environ.get('AO_CLIENTE_MAO') or RAIZ / 'MAO'),
            'paks': ['music', 'data1', 'update', 'update2', 'update19', 'update20', 'update21', 'update22']},
}
_lock = threading.RLock()
_MOD = {}
_FX = {}


def cache(fuente: str) -> pathlib.Path:
    """Carpeta de cache propia de la biblioteca para una fuente (miniaturas, etc.)."""
    if fuente not in FUENTES:
        raise KeyError(fuente)
    return CACHE_FUENTES / fuente / VERSION


# ------------------------------------------------------------------ carga de modulos

def _ruta_pak_ci(cliente, nombre):
    """ruta_pak sin distinguir mayusculas (update19.pak / UPDATE19.PAK)."""
    for n in (nombre + '.pak', nombre + '.PAK', nombre.lower() + '.pak', nombre.upper() + '.PAK'):
        p = pathlib.Path(cliente) / n
        if p.exists():
            return p
    try:
        for p in pathlib.Path(cliente).iterdir():
            if p.name.lower() == nombre.lower() + '.pak':
                return p
    except OSError:
        pass
    return None


def _cargar_mao():
    import extract_paks as pk0
    cfg = FUENTES['mao']
    pk = types.ModuleType('extraer_paks_mao')
    pk.__dict__.update({k: v for k, v in vars(pk0).items() if not k.startswith('__')})
    pk.ORDEN = list(cfg['paks'])
    pk.ruta_pak = _ruta_pak_ci
    cache_mao = cache('mao')
    if dir_al2tw() is not None:      # con la capa AL2 TW: su propia cache (los .json de indices cambian)
        cache_mao = cache_mao.parent / (VERSION + '_al2tw')
    # r41am: AO_FUENTE/AO_RECURSOS: el assets de MAO lee del almacen propio si tiene 'mao' completa
    import resources as _rec
    alm = _rec.ruta_almacen(dict(os.environ, AO_CLIENTE=os.environ.get('AO_CLIENTE_MAO', '')))
    env = {'AO_CLIENTE': str(cfg['cliente']), 'AO_CACHE_WEB': str(cache_mao), 'AO_VERSION_PAK': '',
           'AO_FUENTE': 'mao', 'AO_RECURSOS': str(alm) if alm else '0'}
    viejo_env = {k: os.environ.get(k) for k in env}
    viejo_pk = sys.modules.get('extract_paks')
    spec = importlib.util.spec_from_file_location('assets_mao', RAIZ / 'server' / 'assets.py')
    mod = importlib.util.module_from_spec(spec)
    try:
        os.environ.update(env)
        sys.modules['extract_paks'] = pk
        spec.loader.exec_module(mod)
    finally:
        for k, v in viejo_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if viejo_pk is not None:
            sys.modules['extract_paks'] = viejo_pk
        else:
            sys.modules.pop('extract_paks', None)
    mod.FUENTE = 'mao'
    _corregir_mao(mod)
    _capa_al2tw(mod)
    return mod


# ------------------------------------------------------------------ la capa AL2 TW (docs/research/AL2_TW_CLIENT.md)
# El cliente taiwanes de 天使之戀2 (8.1.2.1) es MAO hasta update21 mas cuatro parches propios (update23 .. UPDATE26) y
# su propio update22. Se suma SOLO lo que MAO no tiene (sprites, iconos, mapas, musica nuevos): nada de lo que MAO ya
# muestra cambia. REMAO_AL2TW = la carpeta con esos paks (por defecto ../_AL2_TW_Client junto al repo); 0 la apaga.
AL2TW_PAKS = ['update22', 'update23', 'update24', 'update25', 'update26']


def dir_al2tw():
    v = os.environ.get('REMAO_AL2TW')
    if v == '0':
        return None
    p = pathlib.Path(v).expanduser() if v else RAIZ.parent / '_AL2_TW_Client'
    return p if p.is_dir() and _ruta_pak_ci(p, 'update23') else None


_AL2 = {'ix': None, 'todo': None}


def indice_al2tw():
    """ruta -> entrada (con la ruta absoluta del pak) de los paks de AL2 TW, el ultimo gana; {} sin la carpeta."""
    with _lock:
        if _AL2['todo'] is not None:
            return _AL2['todo']
        d = dir_al2tw()
        out = {}
        if d is not None:
            import extract_paks as pk
            for nombre in AL2TW_PAKS:
                p = _ruta_pak_ci(d, nombre)
                if not p:
                    continue
                for n, met, cs, us, loc in pk.entradas(p):
                    if not n.endswith('/'):
                        out[n.lower().replace('\\', '/').lstrip('/')] = (str(p.resolve()), met, cs, us, loc)
        _AL2['todo'] = out
        return out


def leer_al2tw(ruta):
    """El archivo tal como lo trae AL2 TW (aunque MAO tenga el suyo), o None."""
    e = indice_al2tw().get(ruta.lower().replace('\\', '/').lstrip('/'))
    if not e:
        return None
    import extract_paks as pk
    p, met, cs, us, loc = e
    with open(p, 'rb') as fh:
        fh.seek(loc)
        comp = fh.read(cs)
    return comp if met == 0 else pk.descomprimir(comp, us)


def _capa_al2tw(mod):
    """indice() de MAO mas las rutas de AL2 TW que MAO no tiene (solo agrega)."""
    if dir_al2tw() is None:
        return
    indice0, firma0 = mod.indice, mod._firma_paks

    def indice():
        if _AL2['ix'] is None:
            base = indice0()
            ix = dict(base)
            for k, v in indice_al2tw().items():
                if k not in base:
                    ix[k] = v
            _AL2['ix'] = ix
            _AL2['nuevas'] = len(ix) - len(base)
        return _AL2['ix']

    def _firma_paks():
        f = firma0()
        d = dir_al2tw()
        extra = []
        for nombre in AL2TW_PAKS:
            p = _ruta_pak_ci(d, nombre)
            if p:
                st = p.stat()
                extra.append([p.name, st.st_size, int(st.st_mtime)])
        return {'mao': f, 'al2tw': extra} if f else f
    mod.indice = indice
    mod._firma_paks = _firma_paks
    leer0 = mod.leer
    fusion = {}

    def leer(ruta, ultima=False):
        r = ruta.lower().replace('\\', '/').lstrip('/')
        if r in _FUSIONAR and not ultima:
            with _lock:
                if r not in fusion:
                    fusion[r] = _fusionar(r, leer0(ruta), leer_al2tw(r))
            return fusion[r]
        return leer0(ruta, ultima)
    mod.leer = leer
    mod.CAPA_AL2TW = True


# Los archivos que ambos cambiaron y de los que dependen los sprites y los iconos nuevos: el de MAO mas las filas de
# AL2 TW con un id que MAO no tiene (las definiciones de objetos por Sequence, los iconos por id).
_FUSIONAR = {f'setting/{n}.obd' for n in ('char', 'char3', 'common', 'npc', 'mapobj', 'robotride')} | \
    {f'setting/{n}.xml' for n in ('itemicon', 'peticon', 'skillicon', 'othericon', 'faceicon', 'cardicon')} | \
    {'brush/brush.gic', 'setting/chardef.xml'}
_RX_SEQ = re.compile(rb'Sequence\s*=\s*(\d+)')
_RX_ICON = re.compile(rb'<icon\s[^>]*?id="(\d+)"[^>]*>')


def _fusionar(r, mao, al2):
    if not al2 or mao == al2:
        return mao
    if r == 'brush/brush.gic':
        # el orden de los pinceles: AL2 TW es el de MAO con 9 pinceles nuevos al final (los de sus mapas)
        import struct
        orden = lambda b: list(struct.unpack_from(f'<{struct.unpack_from("<I", b, 24)[0]}H', b, 36))
        om, oa = orden(mao), orden(al2)
        return al2 if oa[:len(om)] == om else mao
    if r == 'setting/chardef.xml':
        # las monturas van por orden (原型外觀 N = la N-esima <騎乘>): AL2 TW agrega las suyas al final
        rx = re.compile(rb'<\xe9\xa8\x8e\xe4\xb9\x98\s[^>]*>')          # <騎乘 ...>
        fm, fa = rx.findall(mao), rx.findall(al2)
        norm = lambda x: re.sub(rb'\s+', b' ', x.replace(b'/>', b' />')).strip()
        if len(fa) > len(fm) and [norm(x) for x in fa[:len(fm)]] == [norm(x) for x in fm]:
            return mao + b'\r\n' + b'\r\n'.join(fa[len(fm):])
        return mao
    if r.endswith('.obd'):
        vistos = set(_RX_SEQ.findall(mao))
        extra = [b for b in al2.split(b'[OBJECT]')[1:] if (m := _RX_SEQ.search(b)) and m.group(1) not in vistos]
        return mao + b''.join(b'\r\n[OBJECT]' + b for b in extra) if extra else mao
    vistos = set(_RX_ICON.findall(mao))
    extra = [m.group(0) for m in _RX_ICON.finditer(al2) if m.group(1) not in vistos]
    return mao + b'\r\n' + b'\r\n'.join(extra) if extra else mao


def modulo(fuente: str):
    """El modulo assets de esa fuente ('ao' = el de siempre)."""
    with _lock:
        if fuente in _MOD:
            return _MOD[fuente]
        if fuente == 'ao':
            import assets as m
        elif fuente == 'mao':
            m = _cargar_mao()
            try:
                # objetos_obd() deja el dict a medio llenar mientras lee: con pedidos en
                # paralelo (el CMS) otro hilo veia un objeto "que no existe". Se arma aca, una vez.
                m.objetos_obd()
            except Exception:
                pass                      # sin paks (solo cache)
        else:
            raise KeyError(fuente)
        _MOD[fuente] = m
        return m


def fx(fuente: str):
    """server/fx.py ligado al assets de esa fuente ('ao' = el de siempre)."""
    with _lock:
        if fuente in _FX:
            return _FX[fuente]
        if fuente == 'ao':
            import fx as f
        else:
            A = modulo(fuente)
            spec = importlib.util.spec_from_file_location(f'fx_{fuente}', RAIZ / 'server' / 'fx.py')
            f = importlib.util.module_from_spec(spec)
            viejo = sys.modules.get('assets')
            try:
                sys.modules['assets'] = A
                spec.loader.exec_module(f)
            finally:
                if viejo is not None:
                    sys.modules['assets'] = viejo
                else:
                    sys.modules.pop('assets', None)
            if fuente == 'mao':
                f._ARCHIVOS = tuple(f._ARCHIVOS) + ('mbao01', 'mbao02')
        try:
            # misma carrera que objetos_obd(): definiciones() se llena despues de publicarse
            f.definiciones()
        except Exception:
            pass
        _FX[fuente] = f
        return f


# ------------------------------------------------------------------ xml

def xml(fuente: str, nombre: str) -> str:
    """Texto de un xml del cliente: setting/<idioma>/<nombre> o setting/<nombre>."""
    A = modulo(fuente)
    for r in (FUENTES[fuente]['xml'] + nombre, 'setting/' + nombre):
        if A.existe(r):
            return A.leer(r).decode('utf-8', errors='replace')
    raise KeyError(f'{fuente}: no hay {nombre}')


_RX_FILA = re.compile(r'<([^\s/>!?]+)\s+([^>]*?)/?>')
_RX_ATTR = re.compile(r'([^\s=]+)="([^"]*)"')


def filas_xml(texto: str, etiqueta: str = None):
    """[{atributo: valor}] de las filas <etiqueta .../> de un xml del cliente."""
    out = []
    for m in _RX_FILA.finditer(texto):
        if etiqueta and m.group(1) != etiqueta:
            continue
        if m.group(1) in ('root', 'INCLUDE', 'xml'):
            continue
        out.append(dict(_RX_ATTR.findall(m.group(2))))
    return out


# ------------------------------------------------------------------ correcciones MAO

_STAGE_MAO = None


def _stage_mao(mod, stage):
    """_stage_row de MAO: la fila del stage.xml de MAO con las claves que espera
    assets.py (地圖檔, 雷達圖, 配樂檔1, 'name')."""
    global _STAGE_MAO
    if _STAGE_MAO is None:
        d = {}
        textos = []
        try:
            textos.append(xml('mao', 'stage.xml'))
        except Exception:
            pass
        if dir_al2tw() is not None:                 # los mapas nuevos de AL2 TW (solo los ids que MAO no tiene)
            b = leer_al2tw('setting/big5/stage.xml')
            if b:
                textos.append(b.decode('utf-8', errors='replace'))
        for t in textos:
            for a in filas_xml(t, '場景'):
                if a.get('編號', '').isdigit() and int(a['編號']) not in d:
                    a = dict(a)
                    a['name'] = a.get('名稱', '')
                    a['id'] = a['編號']
                    for k in ('雷達圖', '地圖檔'):  # "\\smap\\378" (filas 281+ de los dos clientes): sin la barra inicial
                        if a.get(k):
                            a[k] = a[k].lstrip('\\/')
                    d[int(a['編號'])] = a
        _STAGE_MAO = d
    return _STAGE_MAO.get(int(stage))


def _corregir_mao(mod):
    mod._stage_row = lambda stage: _stage_mao(mod, stage)
    # sprites tambien en shape/chNN/... y acciones con guion bajo
    mod._RX_SPR = re.compile(r'^shape/(?:ch\d+/)?(chr|mon|npc)/[^/]+/(\d+)_([a-z0-9_]+)\.spr$')
    # .obd de objetos de MAO: mbao01 (efectos de magia) y mbao02 (objetos)
    mod._OBD_ARCHIVOS = tuple(mod._OBD_ARCHIVOS) + ('mbao01', 'mbao02')
    sprites0 = mod.sprites

    def sprites():
        if mod._SPRITES is not None:
            return mod._SPRITES
        s = sprites0()
        # el .obd puede pisar la lista de acciones: se suman los .spr directos
        directos = {}
        for r in mod.indice():
            m = mod._RX_SPR.match(r)
            if m:
                directos.setdefault(int(m.group(2)), {})[m.group(3)] = r
        for sid in list(mod._SPR_OBD):
            for acc, r in (directos.get(sid) or {}).items():
                s[sid].setdefault(acc, r)
        if not mod._firma_paks():
            # sin los paks (una copia solo con la cache): los que el .obd piso se
            # reconocen por el nombre de su hoja en cache (..._obd.json)
            for f in (mod.CACHE / 'spr' / 'v7').glob('*_obd.json'):
                try:
                    mod._SPR_OBD.add(int(f.name.split('_')[0]))
                except ValueError:
                    pass
        return s
    mod.sprites = sprites
    hoja0 = mod.hoja_sprite

    def hoja_sprite(sprite_id, accion, tintes=None):
        png, meta = hoja0(sprite_id, accion, tintes)
        _cuadros_mao(meta)
        return png, meta
    mod.hoja_sprite = hoja_sprite

    def _xml_mas_nuevo(nombre):
        for r in (f'setting/big5/{nombre}', f'setting/{nombre}'):
            if mod.existe(r):
                return mod.leer(r).decode('utf-8', errors='replace')
        return ''
    mod._xml_mas_nuevo = _xml_mas_nuevo


_RX_3 = re.compile(r'([a-z]?)(\d)(\d)(\d)\.shp$')


def _cuadros_mao(meta):
    """Cuadros cuyo nombre no es del estilo AO: direccion y cuadro de los
    ultimos 3 digitos ([variante][cuadro][direccion])."""
    for c in meta.get('cuadros') or []:
        if c.get('clave'):
            continue
        m = _RX_3.search(str(c.get('nombre', '')).lower())
        if m:
            c['cuadro'] = int(m.group(3))
            c['dir'] = int(m.group(4))
            c['clave'] = f'{m.group(1) or "x"}{m.group(2)}{m.group(3)}'
    return meta


# ------------------------------------------------------------------ utilidades comunes

def acciones(fuente: str, sprite_id: int):
    return sorted((modulo(fuente).sprites().get(int(sprite_id)) or {}).keys())


def existe(fuente: str, ruta: str) -> bool:
    return modulo(fuente).existe(ruta)


def leer(fuente: str, ruta: str) -> bytes:
    return modulo(fuente).leer(ruta)


_CRC = {}


def crcs(fuente: str) -> dict:
    """ruta -> 'crc32:tamano' de cada archivo de los paks, leido del directorio
    central (el pak trae el CRC32 de ZIP; comprobado sobre 40 archivos de MAO
    descomprimidos). Sirve de hash sin descomprimir nada: dos archivos con el
    mismo crc y tamano son el mismo. Se guarda en cache(fuente)/crc_paks.json."""
    import json
    import struct
    import zlib
    with _lock:
        if fuente in _CRC:
            return _CRC[fuente]
        A = modulo(fuente)
        f = cache(fuente) / 'crc_paks.json'
        firma = A._firma_paks()
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
            if d.get('firma') == firma or not firma:
                _CRC[fuente] = d['crc']
                return _CRC[fuente]
        except (OSError, ValueError, KeyError):
            pass
        alm = A._alm()  # r41am: el almacen guarda el crc32 del directorio de cada .pak (mismos hashes)
        if alm is not None:
            out = alm.crcs(fuente, A.ORDEN_VERSION)
            f.parent.mkdir(parents=True, exist_ok=True)
            import assets as _a_r41as
            _a_r41as.escribir_cache(f, json.dumps({'firma': firma, 'crc': out}))
            _CRC[fuente] = out
            return out
        out = {}
        for nombre in A.ORDEN_VERSION:
            p = A._pk.ruta_pak(A.CLIENTE, nombre)
            if not p:
                continue
            pie = A._pk.leer_pie(p)
            dz = zlib.decompressobj(-15)
            cft = bytearray()
            with open(p, 'rb') as fh:
                fh.seek(pie['cft_off'] + 6)
                while len(cft) < pie['cft_dec'] and not dz.eof:
                    c = fh.read(1 << 16)
                    if not c:
                        break
                    cft += dz.decompress(c, pie['cft_dec'] - len(cft))
            off = 0
            while off + 46 <= len(cft) and cft[off:off + 4] in (b'OD\x01\x02', b'PK\x01\x02'):
                crc, = struct.unpack_from('<I', cft, off + 16)
                cs, us, nl, xl, cl = struct.unpack_from('<IIHHH', cft, off + 20)
                raw = bytes(cft[off + 46:off + 46 + nl])
                try:
                    n = raw.decode('utf-8')
                except UnicodeDecodeError:
                    n = raw.decode('cp1252', errors='replace')
                n = n.replace('\\', '/').lower().lstrip('/')
                if not n.endswith('/'):
                    out[n] = f'{crc:08x}:{us:x}'
                off += 46 + nl + xl + cl
        f.parent.mkdir(parents=True, exist_ok=True)
        import assets as _a_r41as
        _a_r41as.escribir_cache(f, json.dumps({'firma': firma, 'crc': out}))
        _CRC[fuente] = out
        return out


def hash_rutas(fuente: str, rutas) -> str:
    """Hash de contenido de una o varias rutas (sha1 de sus crc:tamano)."""
    import hashlib
    c = crcs(fuente)
    partes = sorted(c.get(str(r).lower(), '?') for r in rutas if r)
    if not partes or all(p == '?' for p in partes):
        return ''
    return hashlib.sha1('|'.join(partes).encode()).hexdigest()[:20]


# ------------------------------------------------------------------ script/magic.so

# operaciones con un operando de 32 bits (5 y 0x40 llevan dos): las de script_fx.js
_OP1 = {1, 2, 3, 4, 6, 7, 8, 9, 0xb, 0xc, 0x1d, 0x1e, 0x20, 0x21, 0x3b, 0x3c, 0x3d, 0x4e, 0x51}


def funciones_so(fuente: str, nombre: str = 'magic') -> dict:
    """Lectura estatica de script/<nombre>.so ("Smart Script"): por funcion,
    {'nativas': [ids], 'sonidos': [cadenas pasadas a la nativa 0x84],
     'seqs': [Sequence creadas con 0x21..0x23 cuando van como constante],
     'llama': [funciones por nombre]}. Mismo formato que lee script_fx.js."""
    import struct
    A = modulo(fuente)
    try:
        b = A.leer(f'script/{nombre}.so')
    except (KeyError, OSError):
        return {}
    u = lambda o: struct.unpack_from('<I', b, o)[0]

    def cstr(o):
        e = b.index(b'\0', o)
        return b[o:e].decode('latin1')
    ftab, nf, stab, ns = u(24), u(28), u(32), u(36)
    funcs = []
    for i in range(nf):
        funcs.append((u(ftab + 16 * i), cstr(u(ftab + 16 * i + 8))))
    strs = [cstr(u(stab + 4 * i)) for i in range(ns)]
    funcs.sort()
    out = {}
    for k, (addr, fn) in enumerate(funcs):
        fin = funcs[k + 1][0] if k + 1 < len(funcs) else min(ftab, stab)
        pc, pila, nat, son, seqs, llama = addr, [], set(), [], set(), set()
        while pc + 4 <= fin and pc + 4 <= len(b):
            op = u(pc)
            if op in (5, 0x40):
                a = struct.unpack_from('<i', b, pc + 4)[0] if pc + 12 <= len(b) else 0
                b2 = u(pc + 8) if pc + 12 <= len(b) else 0
                pc += 12
            elif op in _OP1:
                a = struct.unpack_from('<i', b, pc + 4)[0] if pc + 8 <= len(b) else 0
                pc += 8
            else:
                a = None
                pc += 4
            if op == 5:
                nat.add(a)
                n = b2 & 0xffff
                args = pila[-n:] if n else []
                if a == 0x84 and len(args) >= 2 and isinstance(args[1], str):
                    son.append(args[1])
                if a in (0x21, 0x22, 0x23) and args and isinstance(args[0], int):
                    seqs.add(args[0])
                if a in (0x11, 0x12, 0x13) and args and isinstance(args[0], str):
                    llama.add(args[0])
                pila = []
            elif op == 6:
                pila.append(a)
            elif op == 7:
                pila.append(strs[a] if 0 <= a < len(strs) else '')
            elif op == 0x47:
                llama.update(x for x in pila[-5:-4] if isinstance(x, str))
                pila = []
            elif op in (8, 9):
                pila.append(None)
            elif op in (1, 2, 0x3b, 0x3c, 0x3d):
                pila = []
        out[fn] = {'nativas': sorted(nat), 'sonidos': sorted(set(son)), 'seqs': sorted(seqs), 'llama': sorted(llama)}
    return out


def buscar_audio(fuente: str, carpeta: str, nombre: str):
    """La ruta de un sonido o pista (carpeta/nombre.wav|.ogg) que exista, o None."""
    n = str(nombre or '').lower().replace('\\', '/').split('/')[-1]
    n = re.sub(r'\.(wav|ogg)$', '', n)
    if not n:
        return None
    A = modulo(fuente)
    for ext in ('.wav', '.ogg'):
        r = f'{carpeta}/{n}{ext}'
        if A.existe(r):
            return r
    return None
