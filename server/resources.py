"""
Almacen propio de recursos (r41am, Claude; pedido de Franco 2026-10-09: "we
should be independent of everything, I want us to have all assets and
everything that we need outside of them").

Que es: todo lo que habia en los .pak de los clientes (AO-Client/ y MAO/),
sacado UNA vez a un formato nuestro, para poder borrar los clientes. El juego,
el CMS y la biblioteca leen de aca (server/assets.py, server/sources.py,
game/server/cms_versions.py); los .pak quedan solo como fuente de la
exportacion (game/server/export_resources.py).

Formato (medido el 09/10 sobre update3.pak, 21.228 archivos; la comparacion
esta en el informe limpieza_r41am.md): un almacen por contenido.

  resources/
    index.sqlite        que hay: capas (un .pak = una capa, en el orden del
                         cliente), entradas (fuente, capa, ruta -> sha256),
                         blobs (sha256 -> segmento, offset, tamano, metodo)
    blobs/ao-000.bin ..  segmentos de hasta 512 MiB, solo se les agrega al
    blobs/mao-000.bin .. final. Cada blob es el contenido de un archivo en
                         deflate crudo (el mismo stream del .pak, copiado sin
                         recomprimir) o guardado tal cual (metodo 0)
    MANIFEST.json      sha256 de cada segmento y del indice, conteos por capa
    manifest.tsv.gz    fuente, capa, ruta, sha256, tamano, crc32 de cada archivo

  - Se guardan TODAS las versiones de cada archivo (una capa por .pak): el
    selector de version del CMS (cms_versiones, <datos>/version.json) superpone
    las capas hasta la elegida igual que antes superponia los .pak.
  - El sha256 es del contenido descomprimido: un archivo igual en varios
    parches, o en AO y en MAO, se guarda una sola vez (AO+MAO: 300.037
    entradas, ~212.400 contenidos distintos, ~6,35 GB en vez de 9,2 GB de paks).
  - Los blobs de un contenido que aparece primero en AO van a los segmentos
    ao-*; los que solo tiene MAO, a mao-*. Para un servidor sin la biblioteca
    MAO alcanza con index.sqlite + blobs/ao-* (unos 4,3 GB).
  - La capa '_cliente' de cada fuente guarda los archivos sueltos del cliente
    que no estan en los .pak (Angel.exe, *.ini, server.xml, shop.xml de MAO,
    zdata/, faces/...): no entra en la superposicion del juego.

Lectura: os.pread sobre el segmento (sin seek, sirve con varios hilos) y una
conexion sqlite de solo lectura por hilo. Un archivo cuesta lo mismo que
leerlo del .pak (~190 us de media, casi todo es descomprimir).

Variables:
  AO_RECURSOS   carpeta del almacen (por defecto <repo>/recursos). '0' = no
                usar el almacen (leer los .pak, como antes: lo usa la
                verificacion y las pruebas que arman un cliente falso).
                Si no esta y AO_CLIENTE si (una prueba con un cliente propio),
                se leen los .pak de AO_CLIENTE.
"""
import os
import pathlib
import sqlite3
import threading
import zlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FORMATO = 1
SEGMENTO_MAX = 512 * 2 ** 20
CAPA_CLIENTE = '_cliente'

ESQUEMA = """
create table if not exists meta(clave text primary key, valor text);
create table if not exists segmento(nombre text primary key, fuente text, tam int not null default 0,
    sha256 text, tam_sha int);
create table if not exists blob(sha256 blob primary key, segmento text, off int, cs int, tam int, metodo int);
create table if not exists capa(fuente text, nombre text, orden int, archivo text, tam_archivo int, mtime int,
    entradas int, hechas int default 0, estado text, crc_malos int default 0, recomprimidos int default 0,
    fallos int default 0, primary key(fuente, nombre));
create table if not exists entrada(fuente text, capa text, ruta text, sha256 blob, tam int, crc32 int, fecha int,
    primary key(fuente, capa, ruta)) without rowid;
"""


def norm(ruta: str) -> str:
    """La ruta como la usa assets.py: minusculas, '/', sin '/' inicial."""
    return str(ruta).lower().replace('\\', '/').lstrip('/')


def ruta_almacen(env=None):
    """Carpeta del almacen elegida por el entorno, o None si no se usa.
    AO_RECURSOS='0' (o 'no', 'off') = no usarlo; AO_RECURSOS=<dir> = ese;
    sin AO_RECURSOS: <repo>/recursos, salvo que AO_CLIENTE este puesta (un
    cliente explicito, como el falso de prueba_r40_cms_mapas)."""
    env = os.environ if env is None else env
    v = env.get('AO_RECURSOS')
    if v is not None:
        if v.strip().lower() in ('', '0', 'no', 'off', 'paks'):
            return None
        return pathlib.Path(v)
    if env.get('AO_CLIENTE'):
        return None
    return RAIZ / 'resources'


class Almacen:
    """Lectura del almacen. Una instancia por carpeta (almacen())."""

    def __init__(self, raiz):
        self.raiz = pathlib.Path(raiz)
        self.db = self.raiz / 'index.sqlite'
        self._local = threading.local()
        self._fds = {}
        self._lock = threading.Lock()
        self._disp = {}

    # -------------------------------------------------------------- sqlite
    def con(self):
        c = getattr(self._local, 'con', None)
        if c is None:
            c = sqlite3.connect(f'file:{self.db}?mode=ro', uri=True, check_same_thread=False)
            self._local.con = c
        return c

    def q(self, sql, args=()):
        return self.con().execute(sql, args).fetchall()

    # -------------------------------------------------------------- estado
    def disponible(self, fuente: str) -> bool:
        """True si la fuente esta exportada entera (todas sus capas 'hecha',
        la marca de completa del exportador) y estan sus segmentos."""
        with self._lock:
            if fuente in self._disp:
                return self._disp[fuente]
        ok = False
        try:
            if self.db.exists():
                comp = self.q('select valor from meta where clave=?', (f'completa_{fuente}',))
                pend = self.q("select count(*) from capa where fuente=? and estado!='hecha'", (fuente,))[0][0]
                capas = self.q("select count(*) from capa where fuente=? and nombre!=?", (fuente, CAPA_CLIENTE))[0][0]
                if comp and comp[0][0] and not pend and capas:
                    # los segmentos que usa la fuente los anota el exportador al completarla
                    segs = self.q('select valor from meta where clave=?', (f'segmentos_{fuente}',))
                    segs = [x for x in (segs[0][0] if segs else '').split(',') if x]
                    ok = all((self.raiz / 'blobs' / s).exists() for s in segs)
        except sqlite3.Error:
            ok = False
        with self._lock:
            self._disp[fuente] = ok
        return ok

    def capas(self, fuente: str, con_cliente=False):
        """[(nombre, archivo)] en el orden del cliente."""
        filas = self.q('select nombre, archivo from capa where fuente=? order by orden', (fuente,))
        return [(n, a) for n, a in filas if con_cliente or n != CAPA_CLIENTE]

    def firma(self, fuente: str):
        """Reemplaza la firma de los .pak (nombre, tamano, mtime): cambia si se
        vuelve a exportar. Lista no vacia = 'hay datos' (assets la usa asi)."""
        ident = self.q('select valor from meta where clave=?', (f'completa_{fuente}',))
        n = self.q('select count(*) from entrada where fuente=?', (fuente,))[0][0]
        return [['recursos', fuente, n, ident[0][0] if ident else '']]

    # -------------------------------------------------------------- indice
    def _capas_de(self, fuente, orden):
        """Las capas de la fuente que estan en `orden` (nombres de pak, sin
        distinguir mayusculas), en ese orden."""
        mias = {n.lower(): (n, a) for n, a in self.capas(fuente)}
        return [mias[o.lower()] for o in orden if o.lower() in mias]

    def indice(self, fuente: str, orden) -> dict:
        """ruta -> ('<archivo>', 'R', sha256, tamano, 0), superponiendo las capas de
        `orden` (la ultima gana), como assets.indice() con los .pak."""
        out = {}
        for nombre, archivo in self._capas_de(fuente, orden):
            for ruta, sha, tam in self.q('select ruta, sha256, tam from entrada where fuente=? and capa=?',
                                         (fuente, nombre)):
                out[ruta] = (archivo, 'R', sha, tam, 0)
        return out

    def entrada(self, fuente: str, capa: str, ruta: str):
        """La entrada de una capa concreta (las versiones fijadas de assets)."""
        nombre = {n.lower(): (n, a) for n, a in self.capas(fuente)}.get(str(capa).lower())
        if not nombre:
            return None
        f = self.q('select sha256, tam from entrada where fuente=? and capa=? and ruta=?',
                   (fuente, nombre[0], norm(ruta)))
        return (nombre[1], 'R', f[0][0], f[0][1], 0) if f else None

    def crcs(self, fuente: str, orden) -> dict:
        """ruta -> 'crc32:tamano' (hex) superpuesto, igual que fuentes.crcs con los .pak."""
        out = {}
        for nombre, _ in self._capas_de(fuente, orden):
            for ruta, crc, tam in self.q('select ruta, crc32, tam from entrada where fuente=? and capa=?',
                                         (fuente, nombre)):
                out[ruta] = f'{crc & 0xffffffff:08x}:{tam:x}'
        return out

    def fechas(self, fuente: str, capa: str):
        """[(ruta, fecha DOS)] de una capa (cms_versiones.detalle_paks)."""
        return self.q('select ruta, fecha from entrada where fuente=? and capa=?', (fuente, capa))

    # -------------------------------------------------------------- blobs
    def _fd(self, seg):
        fd = self._fds.get(seg)
        if fd is None:
            with self._lock:
                fd = self._fds.get(seg)
                if fd is None:
                    fd = os.open(self.raiz / 'blobs' / seg, os.O_RDONLY)
                    self._fds[seg] = fd
        return fd

    def leer_sha(self, sha) -> bytes:
        f = self.q('select segmento, off, cs, tam, metodo from blob where sha256=?', (sha,))
        if not f:
            raise KeyError(f'blob {bytes(sha).hex()} no esta en el almacen')
        seg, off, cs, tam, met = f[0]
        b = os.pread(self._fd(seg), cs, off)
        if len(b) != cs:
            raise OSError(f'{seg}: blob cortado en {off}')
        if met == 0:
            return b
        d = zlib.decompress(b, -15)
        if len(d) != tam:
            raise ValueError(f'blob {bytes(sha).hex()}: tamano {len(d)} != {tam}')
        return d

    def leer(self, fuente: str, ruta: str, orden=None) -> bytes:
        """Un archivo por ruta (la ultima capa de `orden`, o de todas)."""
        orden = orden or [n for n, _ in self.capas(fuente)]
        for nombre, _ in reversed(self._capas_de(fuente, orden)):
            f = self.q('select sha256 from entrada where fuente=? and capa=? and ruta=?', (fuente, nombre, norm(ruta)))
            if f:
                return self.leer_sha(f[0][0])
        raise KeyError(f'{fuente}: {ruta}')

    def leer_suelto(self, fuente: str, ruta: str) -> bytes:
        """Un archivo suelto del cliente (capa _cliente: Angel.exe, server.xml...)."""
        f = self.q('select sha256 from entrada where fuente=? and capa=? and ruta=?', (fuente, CAPA_CLIENTE, norm(ruta)))
        if not f:
            raise KeyError(f'{fuente}: {ruta} (suelto)')
        return self.leer_sha(f[0][0])


_ALMACENES = {}
_LOCK = threading.Lock()


def abrir(raiz=None):
    """El Almacen de esa carpeta (por defecto la de ruta_almacen()), o None."""
    raiz = ruta_almacen() if raiz is None else pathlib.Path(raiz)
    if raiz is None or not (pathlib.Path(raiz) / 'index.sqlite').exists():
        return None
    k = str(pathlib.Path(raiz).resolve())
    with _LOCK:
        if k not in _ALMACENES:
            _ALMACENES[k] = Almacen(raiz)
        return _ALMACENES[k]


def almacen(fuente: str, raiz=None):
    """El Almacen si tiene la fuente completa; si no, None (se leen los .pak)."""
    a = abrir(raiz)
    return a if a is not None and a.disponible(fuente) else None
