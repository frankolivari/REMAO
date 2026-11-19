"""
Extrae los .pak del cliente a extracted_paks/<pak>/<ruta en minusculas>.

Formato (documentado por github.com/Cricket6969/Angels-Online-PAK-Ripper y
verificado aca sobre los 28 paks del cliente 8.5.1.0, 2026-10-01):

  * Los ultimos 22 bytes son un "end of central directory" de ZIP con la firma
    cambiada a 'OD\\x05\\x06' y los bytes 4..21 XOReados con una clave que
    arranca en 0xB1 y suma 3 por byte.
  * Ahi estan el offset del directorio central (BeginCFT) y su tamano
    descomprimido. El directorio esta en deflate crudo a partir de BeginCFT+6.
  * Cada entrada del directorio es la de ZIP (46 B + nombre), con firma
    'OD\\x01\\x02'. El offset local apunta DIRECTO a los datos (no hay header
    local) y el metodo es 0 (guardado) u 8 (deflate crudo).

Las rutas se pasan a minusculas: el cliente es de Windows y los paks mezclan
SETTING/ y setting/; el codigo del servidor usa siempre minusculas por dentro.

Uso:
  python3 tools/extract_paks.py                       # solo setting/*.xml
  python3 tools/extract_paks.py --filtro '^shape/magic/'
  python3 tools/extract_paks.py --filtro '.'          # todo (~12 GB)
  python3 tools/extract_paks.py --listar               # inventario, sin extraer
Despues: python3 tools/extract_content.py extracted_paks corpus/content.db
"""
import argparse, os, re, struct, sys, zlib, pathlib, collections

RAIZ = pathlib.Path(__file__).resolve().parent.parent
# music.pak (2007) trae las pistas 01..34 (el Lyceum, el Guide Palace y las
# capitales usan 02..10); los parches solo traen de la 35 en adelante. Sin el
# no sonaba la musica de la mayoria de los mapas (Fable, 2026-10-04).
ORDEN = ['music', 'data1', 'update', 'update2', 'update3'] + \
        [f'UPDATE{i}' for i in range(4, 22)] + [f'update{i}' for i in range(22, 27)]


def leer_pie(path):
    tam = os.path.getsize(path)
    with open(path, 'rb') as f:
        f.seek(tam - 22); b = bytearray(f.read(22))
    k = 0xB1
    for i in range(4, 22):
        b[i] ^= k; k = (k + 3) & 0xFF
    if bytes(b[:4]) != b'OD\x05\x06':
        raise ValueError(f'{path}: firma de pie inesperada {bytes(b[:4])!r}')
    return {'cft_dec': struct.unpack_from('<i', b, 12)[0],
            'cft_off': struct.unpack_from('<i', b, 16)[0]}


def entradas(path):
    pie = leer_pie(path)
    d = zlib.decompressobj(-15); cft = bytearray()
    with open(path, 'rb') as f:
        f.seek(pie['cft_off'] + 6)
        while len(cft) < pie['cft_dec'] and not d.eof:
            c = f.read(1 << 16)
            if not c: break
            cft += d.decompress(c, pie['cft_dec'] - len(cft))
    off, out = 0, []
    while off + 46 <= len(cft) and cft[off:off+4] in (b'OD\x01\x02', b'PK\x01\x02'):
        met, = struct.unpack_from('<H', cft, off + 10)
        cs, us, nl, xl, cl = struct.unpack_from('<IIHHH', cft, off + 20)
        loc, = struct.unpack_from('<I', cft, off + 42)
        raw = bytes(cft[off+46:off+46+nl])
        try: nombre = raw.decode('utf-8')
        except UnicodeDecodeError: nombre = raw.decode('cp1252', errors='replace')
        out.append((nombre.replace('\\', '/'), met, cs, us, loc))
        off += 46 + nl + xl + cl
    return out


def descomprimir(comp, us):
    for skip in (0, 2, 4, 6, 8, 10, 12, 16):
        for wb in (-15, 15):
            try:
                o = zlib.decompress(comp[skip:], wb)
                if us <= 0 or len(o) == us: return o
            except zlib.error:
                pass
    return None


def ruta_pak(cliente, nombre):
    for n in (nombre + '.pak', nombre + '.PAK'):
        p = cliente / n
        if p.exists(): return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cliente', default=str(RAIZ / 'AO-Client'))
    ap.add_argument('--salida', default=os.environ.get('AO_PAKS') or str(RAIZ / 'extracted_paks'))
    ap.add_argument('--filtro', default=r'^setting/.*\.xml$', help='regex sobre la ruta interna (sin distinguir mayusculas)')
    ap.add_argument('--listar', action='store_true')
    a = ap.parse_args()
    cliente, salida, pat = pathlib.Path(a.cliente), pathlib.Path(a.salida), re.compile(a.filtro, re.I)
    tot = collections.Counter()
    for pk in ORDEN:
        p = ruta_pak(cliente, pk)
        if not p:
            print(f'{pk}: no esta, se saltea'); continue
        ents = entradas(p)
        if a.listar:
            print(f'{pk:10} {len(ents):6} entradas  {sum(e[3] for e in ents)/2**20:8.1f} MB'); continue
        with open(p, 'rb') as fh:
            for nombre, met, cs, us, loc in ents:
                if nombre.endswith('/') or not pat.search(nombre): continue
                dst = salida / pk / nombre.lower().lstrip('/').replace('..', '')
                if dst.exists() and dst.stat().st_size == us: tot['ya_estaba'] += 1; continue
                fh.seek(loc); comp = fh.read(cs)
                datos = comp if met == 0 else descomprimir(comp, us) if met == 8 else None
                if datos is None:
                    tot['fallo'] += 1; print('FALLO', pk, nombre, 'metodo', met); continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(datos); tot['ok'] += 1
        print(f'{pk:10} {dict(tot)}', flush=True)
    print('listo:', dict(tot), '->', salida)


if __name__ == '__main__':
    main()
