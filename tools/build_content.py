"""content.db de MAO: TODOS los xml de setting/big5, setting/ y server/ de los paks
(en orden de parche, merge por id: el posterior pisa) mas los xml sueltos de la raiz
del cliente (shop.xml, star_client.xml... fechados 2024, mas nuevos que los paks:
el cliente los lee por encima). Cada tabla guarda columnas traducidas (TRAD de AO)
y `datos` con la fila original en JSON. Tabla _origen: archivo -> pak -> registros."""
import sys, pathlib, sqlite3, json, re
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from extract_content import parse_xml, CLAVES
R = pathlib.Path(__file__).resolve().parent.parent
PAKS = ['data1', 'update', 'update2', 'UPDATE19', 'UPDATE20', 'UPDATE21', 'update22']
SUBS = ['setting/big5', 'setting', 'server']
cli = pathlib.Path(sys.argv[1]); dbp = sys.argv[2]
capas = {}   # (sub, archivo) -> [(pak, path)]
for pak in PAKS:
    for sub in SUBS:
        d = R / 'extracted' / pak / sub
        if d.is_dir():
            for f in sorted(d.glob('*.xml')):
                capas.setdefault((sub, f.name.lower()), []).append((pak, f))
for f in sorted(cli.glob('*.xml')):
    if f.name.lower() != 'server.xml':
        capas.setdefault(('raiz', f.name.lower()), []).append(('RAIZ', f))
db = sqlite3.connect(dbp)
db.execute('DROP TABLE IF EXISTS _origen'); db.execute('CREATE TABLE _origen (tabla, sub, archivo, pak, tag, registros INT)')
usadas = {}
for (sub, nombre), lista in sorted(capas.items()):
    base = re.sub(r'\W', '_', nombre[:-4])
    tabla = base if sub in ('setting/big5', 'raiz') else f'{sub.replace("/", "_")}__{base}'
    if tabla in usadas: tabla = f'{tabla}__{sub.replace("/", "_")}'
    usadas[tabla] = 1
    fusion, proc, crudo, n_sin = {}, {}, {}, 0
    for pak, f in lista:
        tag, recs = parse_xml(f)
        db.execute('INSERT INTO _origen VALUES (?,?,?,?,?,?)', (tabla, sub, nombre, pak, tag, len(recs)))
        for i, r in enumerate(recs):
            rid = next((r[k] for k in CLAVES if r.get(k) is not None), None)
            if rid is None or not str(rid).strip().lstrip('-').isdigit():
                rid = f'_{pak}_{i}'; n_sin += 1      # sin id: se conserva igual, en orden
            fusion[rid] = r; proc[rid] = pak
    if not fusion: continue
    cols = []
    for r in fusion.values():
        for k in r:
            if k not in cols: cols.append(k)
    nombres = []; low = set()
    for k in cols:
        c = k; n = 2
        while c.lower() in low or c.lower() in ('_pak', '_id', 'datos'): c = f'{k}_{n}'; n += 1
        low.add(c.lower()); nombres.append(c)
    db.execute(f'DROP TABLE IF EXISTS "{tabla}"')
    defs = ', '.join('"%s" TEXT' % c for c in nombres)
    db.execute(f'CREATE TABLE "{tabla}" ("_id" TEXT, {defs}, "_pak" TEXT, "datos" TEXT)')
    db.executemany(f'INSERT INTO "{tabla}" VALUES ({",".join("?" * (len(cols) + 3))})',
                   [[str(k)] + [r.get(c) for c in cols] + [proc[k], json.dumps(r, ensure_ascii=False)] for k, r in fusion.items()])
    print(f'{tabla:28} {len(fusion):7} filas {len(cols):4} cols  capas={",".join(p for p, _ in lista)}' + (f'  (sin id: {n_sin})' if n_sin else ''))
db.commit(); db.close()
