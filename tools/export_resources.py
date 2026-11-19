"""
REMAO: exporta los .pak del cliente de MAO al almacen propio resources/ (traido de RE:AO, r41am).
Formato y lectura: server/resources.py. Despues de esto el juego no necesita el cliente.
El almacen es contenido de IGG: queda fuera del repositorio (.gitignore).

Es la UNICA parte del proyecto que lee los clientes. Despues de exportar y
verificar, el juego, el CMS y la biblioteca leen solo de resources/ y los
clientes se pueden borrar.

Idempotente y reanudable: cada corrida trabaja como mucho --segundos (140 por
defecto: entra en una tanda de 180 s) y deja todo consistente (los segmentos
se truncan al ultimo commit si una corrida se corta). Se corre hasta que diga
LISTO (sale con 0; con 3 si falta, SIGUE).

  python3 game/server/export_resources.py estado
  python3 game/server/export_resources.py exportar [--fuente ao|mao|todas]      # repetir hasta LISTO
  python3 game/server/export_resources.py verificar                              # almacen vs .pak (directorio: crc y tamano)
  python3 game/server/export_resources.py verificar --completo [--muestra 300]   # + sha256 de cada blob y bytes vs .pak (repetir hasta LISTO)
  python3 game/server/export_resources.py manifiesto                             # MANIFEST.json + manifest.tsv.gz
  python3 game/server/export_resources.py extraer --salida extracted_paks [--filtro '^setting/.*\\.xml$']
  python3 game/server/export_resources.py importar-arbol --fuente ao --raiz extracted_paks   # capas desde carpetas sueltas (nube/rescate)

Opciones comunes: --recursos (AO_RECURSOS o <repo>/recursos), --cliente-ao
(AO_CLIENTE o <repo>/AO-Client), --cliente-mao (AO_CLIENTE_MAO o <repo>/MAO),
--segundos.

Que se exporta por fuente:
  - una capa por .pak, en el orden del cliente (ao: tools/extraer_paks.ORDEN,
    28 paks; mao: server/fuentes.FUENTES['mao']['paks'], 8 paks); todas las
    versiones de cada archivo (el selector de version del CMS las superpone);
  - la capa '_cliente': los archivos sueltos del cliente que no estan en los
    paks, menos capturas (cap/), partidas guardadas (save/), volcados (*.dmp),
    logs, temporales, dll y los exe que no son el juego.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import os
import pathlib
import random
import re
import sqlite3
import struct
import sys
import time
import zlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
for _p in (RAIZ / 'server', RAIZ / 'tools'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import resources as R          # noqa: E402
import extract_paks as pk     # noqa: E402

PAKS_MAO = ['music', 'data1', 'update', 'update2', 'update19', 'update20', 'update21', 'update22']  # = fuentes.FUENTES['mao']['paks']
COMMIT_CADA = 2000            # entradas
COMMIT_SEG = 3.0              # segundos

# capa _cliente: lo que NO se lleva de la carpeta del cliente
_EXCLUIR_DIRS = {'cap', 'save', 'update', '__macosx'}
_EXCLUIR_EXT = ('.pak', '.dmp', '.log', '.tmp', '.temp', '.rar', '.dll', '.ds_store')
_EXE_DEL_JUEGO = {'angel.exe', 'aomyth-angels2.exe'}


def _orden(fuente):
    if fuente == 'ao':
        return list(pk.ORDEN)
    if fuente == 'mao':
        try:
            import sources as fuentes
            return list(fuentes.FUENTES['mao']['paks'])
        except Exception:
            return list(PAKS_MAO)
    raise KeyError(fuente)


def ruta_pak(cliente, nombre):
    """El .pak sin distinguir mayusculas (UPDATE10.PAK, update22.pak)."""
    cliente = pathlib.Path(cliente)
    for n in (nombre + '.pak', nombre + '.PAK'):
        if (cliente / n).exists():
            return cliente / n
    try:
        for p in cliente.iterdir():
            if p.name.lower() == nombre.lower() + '.pak':
                return p
    except OSError:
        pass
    return None


def directorio(path):
    """Entradas del .pak: [(ruta, metodo, crc32, csize, usize, offset, fecha_dos)].
    Si una ruta se repite gana la ultima (como el dict de assets.indice); orden
    del directorio central."""
    pie = pk.leer_pie(path)
    d = zlib.decompressobj(-15)
    cft = bytearray()
    with open(path, 'rb') as f:
        f.seek(pie['cft_off'] + 6)
        while len(cft) < pie['cft_dec'] and not d.eof:
            c = f.read(1 << 16)
            if not c:
                break
            cft += d.decompress(c, pie['cft_dec'] - len(cft))
    off, out = 0, {}
    while off + 46 <= len(cft) and cft[off:off + 4] in (b'OD\x01\x02', b'PK\x01\x02'):
        met, = struct.unpack_from('<H', cft, off + 10)
        hora, fecha = struct.unpack_from('<HH', cft, off + 12)
        crc, = struct.unpack_from('<I', cft, off + 16)
        cs, us, nl, xl, cl = struct.unpack_from('<IIHHH', cft, off + 20)
        loc, = struct.unpack_from('<I', cft, off + 42)
        raw = bytes(cft[off + 46:off + 46 + nl])
        try:
            n = raw.decode('utf-8')
        except UnicodeDecodeError:
            n = raw.decode('cp1252', errors='replace')
        n = n.replace('\\', '/')
        if not n.endswith('/'):
            r = R.norm(n)
            out.pop(r, None)
            out[r] = (r, met, crc, cs, us, loc, fecha)
        off += 46 + nl + xl + cl
    return list(out.values())


def contenido_pak(fd, e):
    """(datos, comprimido_para_guardar, metodo, recomprimido) de una entrada."""
    r, met, crc, cs, us, loc, _ = e
    comp = os.pread(fd, cs, loc)
    if met == 0:
        return comp, comp, 0, False
    d = None
    try:
        d = zlib.decompress(comp, -15)
    except zlib.error:
        d = None
    if d is not None and (us <= 0 or len(d) == us):
        return d, comp, 8, False
    d = pk.descomprimir(comp, us)      # cabeceras raras: lo mismo que hace assets.leer
    if d is None:
        raise ValueError(f'no se pudo descomprimir {r}')
    return d, _deflate(d), 8, True


def _deflate(d):
    c = zlib.compressobj(6, zlib.DEFLATED, -15)
    return c.compress(d) + c.flush()


def _clientes(a):
    return {'ao': pathlib.Path(a.cliente_ao), 'mao': pathlib.Path(a.cliente_mao)}


def _gb(n):
    return f'{(n or 0) / 2 ** 30:.2f} GB'


# ====================================================================== escritor

class Escritor:
    def __init__(self, raiz):
        self.raiz = pathlib.Path(raiz)
        (self.raiz / 'blobs').mkdir(parents=True, exist_ok=True)
        self._lockf = open(self.raiz / '.lock', 'w')
        try:
            fcntl.flock(self._lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit('otra exportacion esta corriendo sobre este almacen (resources/.lock)')
        self.con = sqlite3.connect(self.raiz / 'index.sqlite')
        self.con.execute('pragma journal_mode=delete')
        self.con.executescript(R.ESQUEMA)
        self.con.execute("insert or ignore into meta values('formato', ?)", (str(R.FORMATO),))
        self.con.commit()
        self._reparar()
        self._fh = {}           # segmento abierto por fuente: (nombre, archivo)
        self._pend_blobs = {}
        self._pend_ent = []
        self._pend_capa = {}
        self.escrito = 0

    def _reparar(self):
        """Un corte entre escribir el segmento y el commit deja cola sin indice: se trunca."""
        for nombre, tam in self.con.execute('select nombre, tam from segmento').fetchall():
            f = self.raiz / 'blobs' / nombre
            real = f.stat().st_size if f.exists() else -1
            if real > tam:
                with open(f, 'r+b') as fh:
                    fh.truncate(tam)
                print(f'  {nombre}: truncado a {tam} (corrida anterior cortada)')
            elif real < tam:
                raise SystemExit(f'{nombre}: tiene {real} bytes y el indice espera {tam}: almacen danado')

    def _segmento(self, fuente, cs):
        nombre, fh = self._fh.get(fuente, (None, None))
        if fh is not None and fh.tell() + cs <= R.SEGMENTO_MAX:
            return nombre, fh
        if fh is not None:
            self._cerrar_seg(fuente)
        filas = self.con.execute('select nombre, tam from segmento where fuente=? order by nombre', (fuente,)).fetchall()
        if filas and filas[-1][1] + cs <= R.SEGMENTO_MAX:
            nombre = filas[-1][0]
        else:
            nombre = f'{fuente}-{len(filas):03d}.bin'
            self.con.execute('insert or ignore into segmento(nombre, fuente, tam) values(?,?,0)', (nombre, fuente))
        fh = open(self.raiz / 'blobs' / nombre, 'ab')
        self._fh[fuente] = (nombre, fh)
        return nombre, fh

    def _cerrar_seg(self, fuente):
        nombre, fh = self._fh.pop(fuente, (None, None))
        if fh is not None:
            fh.flush()
            os.fsync(fh.fileno())
            self.con.execute('update segmento set tam=? where nombre=?', (fh.tell(), nombre))
            fh.close()

    def hay_blob(self, sha):
        return sha in self._pend_blobs or \
            self.con.execute('select 1 from blob where sha256=?', (sha,)).fetchone() is not None

    def blob(self, fuente, sha, comp, tam, metodo):
        if self.hay_blob(sha):
            return
        nombre, fh = self._segmento(fuente, len(comp))
        off = fh.tell()
        fh.write(comp)
        self.escrito += len(comp)
        self._pend_blobs[sha] = (sha, nombre, off, len(comp), tam, metodo)

    def entrada(self, fuente, capa, ruta, sha, tam, crc, fecha):
        self._pend_ent.append((fuente, capa, ruta, sha, tam, crc, fecha))

    def commit(self, capa_estado=None):
        for fuente in list(self._fh):
            nombre, fh = self._fh[fuente]
            fh.flush()
            os.fsync(fh.fileno())
            self.con.execute('update segmento set tam=? where nombre=?', (fh.tell(), nombre))
        self.con.executemany('insert or ignore into blob values(?,?,?,?,?,?)', self._pend_blobs.values())
        self.con.executemany('insert or replace into entrada values(?,?,?,?,?,?,?)', self._pend_ent)
        for (fuente, capa), d in (capa_estado or {}).items():
            sets = ', '.join(f'{k}=?' for k in d)
            self.con.execute(f'update capa set {sets} where fuente=? and nombre=?', (*d.values(), fuente, capa))
        self.con.commit()
        self._pend_blobs, self._pend_ent = {}, []

    def cerrar(self):
        for f in list(self._fh):
            self._cerrar_seg(f)
        self.con.commit()
        self.con.close()


# ====================================================================== exportar

def _plan(W, fuente, cliente):
    """Registra las capas de la fuente (los .pak que estan + _cliente). Devuelve [(capa, path|None)]."""
    plan = []
    for i, nombre in enumerate(_orden(fuente)):
        p = ruta_pak(cliente, nombre)
        if not p:
            continue
        st = p.stat()
        fila = W.con.execute('select archivo, tam_archivo, mtime, estado from capa where fuente=? and nombre=?',
                             (fuente, nombre)).fetchone()
        if fila is None:
            W.con.execute('insert into capa(fuente, nombre, orden, archivo, tam_archivo, mtime, estado) values(?,?,?,?,?,?,?)',
                          (fuente, nombre, i, p.name, st.st_size, int(st.st_mtime), 'pendiente'))
        elif fila[1] is not None and (fila[1] != st.st_size) and fila[3] == 'hecha':
            print(f'  AVISO {fuente}/{nombre}: el .pak cambio desde la exportacion ({fila[1]} -> {st.st_size} bytes);'
                  ' para rehacer esa capa: borrarla del indice (ver informe)')
        plan.append((nombre, p))
    if cliente.is_dir() and plan:
        if not W.con.execute('select 1 from capa where fuente=? and nombre=?', (fuente, R.CAPA_CLIENTE)).fetchone():
            W.con.execute('insert into capa(fuente, nombre, orden, archivo, estado) values(?,?,?,?,?)',
                          (fuente, R.CAPA_CLIENTE, 1000, cliente.name, 'pendiente'))
        plan.append((R.CAPA_CLIENTE, None))
    W.con.commit()
    return plan


def _sueltos(cliente):
    out = []
    for base, dirs, files in os.walk(cliente):
        rel = pathlib.Path(base).relative_to(cliente)
        if rel.parts and rel.parts[0].lower() in _EXCLUIR_DIRS:
            dirs[:] = []
            continue
        if not rel.parts:
            dirs[:] = [d for d in dirs if d.lower() not in _EXCLUIR_DIRS]
        for f in files:
            fl = f.lower()
            if fl.endswith(_EXCLUIR_EXT) or fl.startswith(('unins', 'err', 'updmgr')) or fl == '.ds_store':
                continue
            if fl.endswith('.exe') and fl not in _EXE_DEL_JUEGO:
                continue
            out.append(pathlib.Path(base) / f)
    return sorted(out, key=lambda p: str(p).lower())


def _exportar_capa(W, fuente, capa, p, cliente, limite, prog):
    fila = W.con.execute('select hechas, estado, crc_malos, recomprimidos, fallos from capa where fuente=? and nombre=?',
                         (fuente, capa)).fetchone()
    hechas, estado, malos, recomp, fallos = fila
    if estado == 'hecha':
        return True
    if capa == R.CAPA_CLIENTE:
        ents = _sueltos(cliente)
    else:
        ents = sorted(directorio(p), key=lambda e: e[5])      # leer el pak en orden
    W.con.execute('update capa set entradas=?, estado=? where fuente=? and nombre=?', (len(ents), 'parcial', fuente, capa))
    fd = os.open(p, os.O_RDONLY) if p else None
    ult = time.time()
    n_commit = 0
    try:
        for e in ents[hechas:]:
            if time.time() > limite:
                W.commit({(fuente, capa): {'hechas': hechas, 'crc_malos': malos, 'recomprimidos': recomp, 'fallos': fallos}})
                prog(fuente, capa, hechas, len(ents))
                return False
            if capa == R.CAPA_CLIENTE:
                d = e.read_bytes()
                ruta = R.norm(str(e.relative_to(cliente)))
                comp = _deflate(d)
                met = 8 if len(comp) < len(d) else 0
                comp = comp if met == 8 else d
                crc, fecha = zlib.crc32(d), int(e.stat().st_mtime)
            else:
                ruta, crc, fecha = e[0], e[2], e[6]
                try:
                    d, comp, met, rc = contenido_pak(fd, e)
                except ValueError as ex:
                    print(f'  FALLO {fuente}/{capa}: {ex}')
                    fallos += 1
                    hechas += 1
                    continue
                recomp += rc
                if zlib.crc32(d) != crc:
                    malos += 1
            sha = hashlib.sha256(d).digest()
            W.blob(fuente, sha, comp, len(d), met)
            W.entrada(fuente, capa, ruta, sha, len(d), crc, fecha)
            hechas += 1
            n_commit += 1
            if n_commit >= COMMIT_CADA or time.time() - ult > COMMIT_SEG:
                W.commit({(fuente, capa): {'hechas': hechas, 'crc_malos': malos, 'recomprimidos': recomp, 'fallos': fallos}})
                n_commit, ult = 0, time.time()
    finally:
        if fd is not None:
            os.close(fd)
    W.commit({(fuente, capa): {'hechas': hechas, 'estado': 'hecha', 'crc_malos': malos,
                               'recomprimidos': recomp, 'fallos': fallos}})
    prog(fuente, capa, hechas, len(ents))
    return True


def cerrar_fuente(W, fuente):
    """Si todas las capas de la fuente estan hechas, la marca completa (desde ahi
    assets/fuentes leen del almacen) y anota sus segmentos."""
    pend = W.con.execute("select count(*) from capa where fuente=? and estado!='hecha'", (fuente,)).fetchone()[0]
    n = W.con.execute('select count(*) from capa where fuente=?', (fuente,)).fetchone()[0]
    if pend or not n:
        return False
    segs = [s for (s,) in W.con.execute('select distinct b.segmento from entrada e join blob b on b.sha256=e.sha256 '
                                        'where e.fuente=? order by 1', (fuente,))]
    W.con.execute('insert or replace into meta values(?,?)', (f'segmentos_{fuente}', ','.join(segs)))
    W.con.execute('insert or replace into meta values(?,?)', (f'completa_{fuente}', time.strftime('%Y-%m-%dT%H:%M:%S')))
    W.con.commit()
    return True


def cmd_exportar(a):
    t0 = time.time()
    limite = t0 + a.segundos
    W = Escritor(a.recursos)
    fuentes = ['ao', 'mao'] if a.fuente == 'todas' else [a.fuente]
    cli = _clientes(a)

    def prog(fuente, capa, h, n):
        tot = W.con.execute('select sum(hechas), sum(entradas) from capa where fuente=?', (fuente,)).fetchone()
        print(f'  {fuente} {capa:9} {h}/{n}' + (f'  ({100 * h // n}%)' if n else '') +
              f'   {fuente} total {tot[0] or 0} entradas   escrito en esta corrida {_gb(W.escrito)}   {time.time() - t0:.0f} s',
              flush=True)
    listo = True
    try:
        for fuente in fuentes:
            if not cli[fuente].is_dir():
                if W.con.execute('select valor from meta where clave=?', (f'completa_{fuente}',)).fetchone():
                    print(f'{fuente}: el cliente {cli[fuente]} no esta; el almacen ya la tiene completa')
                else:
                    print(f'{fuente}: el cliente {cli[fuente]} no esta: nada que exportar')
                continue
            plan = _plan(W, fuente, cli[fuente])
            print(f'{fuente}: {len(plan)} capas ({cli[fuente]})', flush=True)
            for capa, p in plan:
                if not _exportar_capa(W, fuente, capa, p, cli[fuente], limite, prog):
                    listo = False
                    break
            if not listo:
                break
            if cerrar_fuente(W, fuente):
                print(f'{fuente}: completa')
    finally:
        W.cerrar()
    _resumen(a.recursos)
    print('LISTO' if listo else 'SIGUE (correr de nuevo el mismo comando)', flush=True)
    return 0 if listo else 3


# ====================================================================== importar-arbol

def cmd_importar_arbol(a):
    """Capas desde carpetas sueltas <raiz>/<pak>/<ruta> (el formato de
    extracted_paks/). Solo agrega lo que la capa no tenga; una capa exportada
    de su .pak no se toca. Sirve para la nube (sin paks) o para rescatar."""
    t0 = time.time()
    W = Escritor(a.recursos)
    raiz = pathlib.Path(a.raiz)
    orden = _orden(a.fuente)
    bajos = {n.lower(): (i, n) for i, n in enumerate(orden)}
    listo = True
    try:
        for d in sorted(raiz.iterdir()):
            if not d.is_dir() or d.name.lower() not in bajos:
                continue
            i, capa = bajos[d.name.lower()]
            fila = W.con.execute('select estado, archivo from capa where fuente=? and nombre=?', (a.fuente, capa)).fetchone()
            if fila and fila[1] and not fila[1].endswith('(arbol)') and fila[0] == 'hecha':
                continue                                      # ya salio del .pak
            if not fila:
                W.con.execute('insert into capa(fuente, nombre, orden, archivo, estado) values(?,?,?,?,?)',
                              (a.fuente, capa, i, f'{capa}.pak(arbol)', 'parcial'))
            ya = {r for (r,) in W.con.execute('select ruta from entrada where fuente=? and capa=?', (a.fuente, capa))}
            n = 0
            for base, _, files in os.walk(d):
                for f in sorted(files):
                    fp = pathlib.Path(base) / f
                    ruta = R.norm(str(fp.relative_to(d)))
                    if ruta in ya:
                        continue
                    if time.time() > t0 + a.segundos:
                        listo = False
                        break
                    datos = fp.read_bytes()
                    sha = hashlib.sha256(datos).digest()
                    comp = _deflate(datos)
                    met = 8 if len(comp) < len(datos) else 0
                    W.blob(a.fuente, sha, comp if met else datos, len(datos), met)
                    W.entrada(a.fuente, capa, ruta, sha, len(datos), zlib.crc32(datos), 0)
                    n += 1
                if not listo:
                    break
            tot = W.con.execute('select count(*) from entrada where fuente=? and capa=?', (a.fuente, capa)).fetchone()[0] + n
            W.commit({(a.fuente, capa): {'entradas': tot, 'hechas': tot, 'estado': 'hecha' if listo else 'parcial'}})
            print(f'  {a.fuente} {capa}: +{n} archivos de {d}', flush=True)
            if not listo:
                break
        if listo and cerrar_fuente(W, a.fuente):
            print(f'{a.fuente}: completa')
    finally:
        W.cerrar()
    print('LISTO' if listo else 'SIGUE (correr de nuevo el mismo comando)')
    return 0 if listo else 3


# ====================================================================== verificar

def cmd_verificar(a):
    t0 = time.time()
    A = R.Almacen(a.recursos)
    if not A.db.exists():
        print('no hay almacen en', a.recursos)
        return 1
    errores = 0
    cli = _clientes(a)
    fuentes = ['ao', 'mao'] if a.fuente == 'todas' else [a.fuente]
    # 1) segmentos completos
    for nombre, tam in A.q('select nombre, tam from segmento order by nombre'):
        f = A.raiz / 'blobs' / nombre
        real = f.stat().st_size if f.exists() else -1
        if real != tam:
            errores += 1
            print(f'  SEGMENTO {nombre}: {real} bytes en disco, {tam} en el indice')
    # 2) almacen vs directorio de cada .pak (ruta, crc32, tamano), sin descomprimir
    for fuente in fuentes:
        print(f'{fuente}: completa={A.disponible(fuente)}  capas {len(A.capas(fuente))}')
        if not cli[fuente].is_dir():
            print(f'  (el cliente {cli[fuente]} no esta: no se compara con los .pak)')
            continue
        for capa, archivo in A.capas(fuente):
            p = ruta_pak(cli[fuente], capa)
            if not p:
                continue
            pak = {e[0]: (e[2], e[4]) for e in directorio(p)}
            alm = {r: (c & 0xffffffff, t) for r, c, t in A.q('select ruta, crc32, tam from entrada where fuente=? and capa=?',
                                                               (fuente, capa))}
            faltan = [r for r in pak if r not in alm]
            sobran = [r for r in alm if r not in pak]
            distintos = [r for r in pak if r in alm and alm[r] != pak[r]]
            est = A.q('select estado, crc_malos, fallos from capa where fuente=? and nombre=?', (fuente, capa))[0]
            ok = not (faltan or sobran or distintos) and est[0] == 'hecha'
            errores += not ok
            print(f'  {"ok " if ok else "MAL"} {capa:9} {len(pak):6} archivos  faltan {len(faltan)} sobran {len(sobran)}'
                  f' distintos {len(distintos)}  estado {est[0]}  crc_malos {est[1]}  fallos {est[2]}'
                  + (f'  p.ej. {(faltan or sobran or distintos)[:3]}' if not ok and (faltan or sobran or distintos) else ''))
    if not a.completo:
        print(f'verificacion rapida: {errores} errores ({time.time() - t0:.0f} s)')
        print('LISTO' if not errores else 'CON ERRORES')
        return 0 if not errores else 2
    # 3) cada blob: sha256 del contenido == su clave (reanudable)
    con = sqlite3.connect(A.db)
    con.executescript(R.ESQUEMA)
    desde = int((con.execute("select valor from meta where clave='verif_rowid'").fetchone() or ['0'])[0])
    total = con.execute('select count(*) from blob').fetchone()[0]
    malos = 0
    listo = True
    hechos = con.execute('select count(*) from blob where rowid<=?', (desde,)).fetchone()[0]
    for rowid, sha in con.execute('select rowid, sha256 from blob where rowid>? order by rowid', (desde,)).fetchall():
        if time.time() > t0 + a.segundos * 0.8:
            listo = False
            break
        try:
            ok = hashlib.sha256(A.leer_sha(sha)).digest() == bytes(sha)
        except Exception as ex:
            ok = False
            print('  ', ex)
        if not ok:
            malos += 1
            print(f'  BLOB MAL {bytes(sha).hex()}')
        desde = rowid
        hechos += 1
    con.execute("insert or replace into meta values('verif_rowid', ?)", (str(desde),))
    if listo:
        con.execute("insert or replace into meta values('verificado', ?)", (time.strftime('%Y-%m-%dT%H:%M:%S'),))
    con.commit()
    con.close()
    errores += malos
    print(f'blobs verificados {hechos}/{total}  malos en esta corrida {malos}')
    # 4) muestra al azar: bytes del almacen == bytes del .pak (como los lee assets)
    if listo and a.muestra:
        rnd = random.Random(a.semilla)
        for fuente in fuentes:
            if not cli[fuente].is_dir():
                continue
            capas = [(c, ruta_pak(cli[fuente], c)) for c, _ in A.capas(fuente)]
            capas = [(c, p) for c, p in capas if p]
            capas = rnd.sample(capas, min(len(capas), 8))
            n_ok = n = 0
            for capa, p in capas:
                ents = directorio(p)
                fd = os.open(p, os.O_RDONLY)
                try:
                    for e in rnd.sample(ents, min(len(ents), max(1, a.muestra // len(capas)))):
                        n += 1
                        try:
                            d_pak = contenido_pak(fd, e)[0]
                        except ValueError:
                            continue
                        d_alm = A.leer(fuente, e[0], [capa])
                        n_ok += d_pak == d_alm
                        if d_pak != d_alm:
                            print(f'  DISTINTO {fuente}/{capa}/{e[0]}')
                finally:
                    os.close(fd)
            errores += n - n_ok
            print(f'{fuente}: muestra almacen vs .pak {n_ok}/{n} iguales')
    print(f'verificacion completa: {errores} errores ({time.time() - t0:.0f} s)')
    if not listo:
        print('SIGUE (correr de nuevo el mismo comando)')
        return 3
    print('LISTO' if not errores else 'CON ERRORES')
    return 0 if not errores else 2


# ====================================================================== manifiesto

def cmd_manifiesto(a):
    t0 = time.time()
    raiz = pathlib.Path(a.recursos)
    con = sqlite3.connect(raiz / 'index.sqlite')
    listo = True
    for nombre, tam, sha, tam_sha in con.execute('select nombre, tam, sha256, tam_sha from segmento order by nombre').fetchall():
        if sha and tam_sha == tam:
            continue
        if time.time() > t0 + a.segundos * 0.8:
            listo = False
            break
        h = hashlib.sha256()
        with open(raiz / 'blobs' / nombre, 'rb') as f:
            restan = tam
            while restan > 0:
                b = f.read(min(restan, 8 << 20))
                if not b:
                    break
                h.update(b)
                restan -= len(b)
        con.execute('update segmento set sha256=?, tam_sha=? where nombre=?', (h.hexdigest(), tam, nombre))
        con.commit()
        print(f'  {nombre}: {_gb(tam)} sha256 {h.hexdigest()[:16]}...', flush=True)
    if not listo:
        con.close()
        print('SIGUE (correr de nuevo el mismo comando)')
        return 3
    # manifest.tsv.gz: una linea por archivo
    with gzip.open(raiz / 'manifest.tsv.gz', 'wt', encoding='utf-8', compresslevel=6) as f:
        f.write('fuente\tcapa\truta\tsha256\ttam\tcrc32\n')
        for fu, ca, ru, sha, tam, crc in con.execute(
                'select e.fuente, e.capa, e.ruta, e.sha256, e.tam, e.crc32 from entrada e '
                'join capa c on c.fuente=e.fuente and c.nombre=e.capa order by e.fuente, c.orden, e.ruta'):
            f.write(f'{fu}\t{ca}\t{ru}\t{bytes(sha).hex()}\t{tam}\t{crc & 0xffffffff:08x}\n')
    m = {'formato': R.FORMATO, 'creado': time.strftime('%Y-%m-%dT%H:%M:%S'),
         'que_es': 'RE:Angels Online - almacen propio de recursos (server/resources.py). Privado: contenido de los clientes de IGG.',
         'fuentes': {}, 'segmentos': [], 'blobs': {}}
    for fu, in con.execute('select distinct fuente from capa order by 1'):
        comp = con.execute('select valor from meta where clave=?', (f'completa_{fu}',)).fetchone()
        segs = con.execute('select valor from meta where clave=?', (f'segmentos_{fu}',)).fetchone()
        m['fuentes'][fu] = {
            'completa': comp[0] if comp else None,
            'segmentos': (segs[0].split(',') if segs and segs[0] else []),
            'capas': [dict(zip(('nombre', 'orden', 'archivo', 'tam_archivo', 'entradas', 'estado', 'crc_malos', 'recomprimidos', 'fallos'), r))
                      for r in con.execute('select nombre, orden, archivo, tam_archivo, entradas, estado, crc_malos, recomprimidos, fallos '
                                           'from capa where fuente=? order by orden', (fu,))],
            'archivos': con.execute('select count(*) from entrada where fuente=?', (fu,)).fetchone()[0],
            'bytes_descomprimidos': con.execute('select sum(tam) from entrada where fuente=?', (fu,)).fetchone()[0]}
    m['segmentos'] = [dict(zip(('nombre', 'fuente', 'tam', 'sha256'), r))
                      for r in con.execute('select nombre, fuente, tam, sha256 from segmento order by nombre')]
    b = con.execute('select count(*), sum(cs), sum(tam) from blob').fetchone()
    m['blobs'] = {'cantidad': b[0], 'bytes_guardados': b[1], 'bytes_descomprimidos': b[2]}
    con.close()
    h = hashlib.sha256()
    with open(raiz / 'index.sqlite', 'rb') as f:
        for c in iter(lambda: f.read(8 << 20), b''):
            h.update(c)
    m['indice'] = {'archivo': 'index.sqlite', 'tam': (raiz / 'index.sqlite').stat().st_size, 'sha256': h.hexdigest()}
    h = hashlib.sha256((raiz / 'manifest.tsv.gz').read_bytes())
    m['manifiesto_tsv'] = {'archivo': 'manifest.tsv.gz', 'sha256': h.hexdigest()}
    (raiz / 'MANIFEST.json').write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f'MANIFEST.json: {len(m["segmentos"])} segmentos, {b[0]} blobs ({_gb(b[1])} guardados, {_gb(b[2])} descomprimidos)')
    print('LISTO')
    return 0


# ====================================================================== extraer / estado

def cmd_extraer(a):
    """Del almacen a carpetas sueltas <salida>/<capa>/<ruta> (lo que antes era
    extracted_paks/, para import_content.py / extract_content.py / build_version.py)."""
    t0 = time.time()
    A = R.Almacen(a.recursos)
    pat = re.compile(a.filtro, re.I)
    sal = pathlib.Path(a.salida)
    n = ya = 0
    for capa, _ in A.capas(a.fuente):
        for ruta, sha, tam in A.q('select ruta, sha256, tam from entrada where fuente=? and capa=?', (a.fuente, capa)):
            if not pat.search(ruta):
                continue
            dst = sal / capa / ruta.replace('..', '')
            if dst.exists() and dst.stat().st_size == tam:
                ya += 1
                continue
            if time.time() > t0 + a.segundos:
                print(f'escritos {n}, ya estaban {ya}\nSIGUE (correr de nuevo el mismo comando)')
                return 3
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(A.leer_sha(sha))
            n += 1
    print(f'escritos {n}, ya estaban {ya} -> {sal}\nLISTO')
    return 0


def _resumen(raiz):
    db = pathlib.Path(raiz) / 'index.sqlite'
    if not db.exists():
        print('no hay almacen en', raiz)
        return
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    for fu, in con.execute('select distinct fuente from capa order by 1'):
        c = con.execute("select count(*), sum(estado='hecha'), sum(hechas), sum(entradas), sum(crc_malos), sum(fallos), "
                        "sum(recomprimidos) from capa where fuente=?", (fu,)).fetchone()
        comp = con.execute('select valor from meta where clave=?', (f'completa_{fu}',)).fetchone()
        print(f'{fu}: capas {c[1]}/{c[0]} hechas, entradas {c[2]}/{c[3] or "?"}, crc_malos {c[4]}, fallos {c[5]}, '
              f'recomprimidos {c[6]}, completa: {comp[0] if comp else "no"}')
    b = con.execute('select count(*), sum(cs), sum(tam) from blob').fetchone()
    segs = con.execute('select count(*), sum(tam) from segmento').fetchone()
    print(f'blobs {b[0]} ({_gb(b[1])} en disco, {_gb(b[2])} descomprimidos), segmentos {segs[0]} ({_gb(segs[1])})')
    con.close()


def cmd_estado(a):
    _resumen(a.recursos)
    return 0


def _cliente_mao():
    """Donde buscar el cliente de MAO (como game/server/mao.ruta_cliente)."""
    for c in (os.environ.get('MAO_CLIENTE'), '~/Downloads/MAO', str(RAIZ.parent / 'MAO'), str(RAIZ.parent / '_MAO_Original_Client'), str(RAIZ / 'MAO')):
        if c and (pathlib.Path(c).expanduser() / 'data1.pak').exists():
            return str(pathlib.Path(c).expanduser())
    return str(RAIZ / 'MAO')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Exporta los .pak de los clientes al almacen propio resources/.')
    ap.add_argument('accion', choices=['estado', 'exportar', 'verificar', 'manifiesto', 'extraer', 'importar-arbol'])
    ap.add_argument('--recursos', default=os.environ.get('AO_RECURSOS') or str(RAIZ / 'resources'))
    ap.add_argument('--cliente-ao', default=os.environ.get('AO_CLIENTE') or str(RAIZ / 'AO-Client'))
    ap.add_argument('--cliente-mao', default=os.environ.get('AO_CLIENTE_MAO') or _cliente_mao())
    ap.add_argument('--fuente', default=None, help='ao | mao | todas (exportar/verificar: todas; extraer/importar-arbol: ao)')
    ap.add_argument('--segundos', type=float, default=140)
    ap.add_argument('--completo', action='store_true', help='verificar: sha256 de cada blob y muestra de bytes vs .pak')
    ap.add_argument('--muestra', type=int, default=300)
    ap.add_argument('--semilla', type=int, default=41)
    ap.add_argument('--salida', default=str(RAIZ / 'extracted_paks'))
    ap.add_argument('--filtro', default=r'^setting/.*\.xml$')
    ap.add_argument('--raiz', default=str(RAIZ / 'extracted_paks'))
    a = ap.parse_args(argv)
    if a.recursos.strip().lower() in ('0', 'no', 'off', 'paks'):
        a.recursos = str(RAIZ / 'resources')
    a.fuente = a.fuente or 'mao'           # REMAO: solo el cliente de MAO
    return {'estado': cmd_estado, 'exportar': cmd_exportar, 'verificar': cmd_verificar, 'manifiesto': cmd_manifiesto,
            'extraer': cmd_extraer, 'importar-arbol': cmd_importar_arbol}[a.accion](a)


if __name__ == '__main__':
    sys.exit(main())
