"""Suma a game/content/content.db la capa AL2 TW: lo que el cliente taiwanes de 天使之戀2 (8.1.2.1) tiene y MAO no.

Ver docs/research/AL2_TW_CLIENT.md. MAO 7.7.8.4 sigue siendo la base (sus textos en ingles, sus numeros): de AL2 TW
entra SOLO lo que tiene un id que MAO no tiene (items, monstruos, NPC, hechizos, mapas con su mundo, misiones, botin,
mascotas, logros, trajes...). Cada fila agregada queda anotada en la tabla capas(tabla, id, fuente='al2tw'), asi la
capa se puede apagar desde el CMS (la regla al2tw_activo) o borrar (--quitar).

Los textos vienen en chino tradicional: la traduccion provisional al ingles va aparte, en game/content/al2tw_en.json
(nombres y descripciones por tabla e id), y la capa de textos (traducciones.py) la aplica.

Hace falta la carpeta de los paks de AL2 TW (update22 .. UPDATE26): REMAO_AL2TW, o ../_AL2_TW_Client junto al repo.

    python3 game/content/import_al2tw.py           # arma corpus/content_al2tw.db y suma la capa a content.db
    python3 game/content/import_al2tw.py --quitar  # saca la capa de content.db
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
sys.path.insert(0, str(RAIZ / 'server'))
sys.path.insert(0, str(RAIZ / 'tools'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_mao as im  # noqa: E402

CORPUS_AL2 = RAIZ / 'corpus' / 'content_al2tw.db'
SUBS = ('setting/big5', 'setting', 'server')
FUENTE = 'al2tw'

# Las tablas de content.db que se suman fila por fila (clave entera 'id') y el paso de import_mao que las arma
RESERVA = ('Empty number reservation', '', None)
TABLAS_ID = ['items', 'monstruos', 'npcs', 'botin', 'hechizos', 'quests', 'mapas', 'tiendas', 'mapselect']
PASOS = ['textos', 'items', 'monstruos', 'botin', 'hechizos', 'quests', 'mapas', 'mundo', 'portales', 'mall', 'doll',
         'logros', 'recetas', 'mascotas', 'conjuntos', 'formaciones']
# Las del mundo: por mapa (solo los mapas nuevos)
TABLAS_MAPA = {'mapa_dim': 'mapa', 'mpc_objetos': 'mapa', 'spawns': 'mapa', 'puntos': 'mapa', 'rutas': 'mapa',
               'guiones': 'mapa', 'eventos': 'mapa', 'portales': 'mapa'}


def armar_corpus():
    """Los xml de setting/big5, setting/ y server/ de los paks de AL2 TW (update22 .. UPDATE26, el ultimo gana) en
    corpus/content_al2tw.db, con el mismo formato que corpus/content.db (tools/build_content.py)."""
    import sources
    import extract_paks as pk
    from extract_content import parse_xml, CLAVES
    d = sources.dir_al2tw()
    if d is None:
        sys.exit('No AL2 TW client folder (REMAO_AL2TW or ../_AL2_TW_Client).')
    tmp = pathlib.Path(tempfile.mkdtemp())
    capas = {}
    for nombre in sources.AL2TW_PAKS:
        p = sources._ruta_pak_ci(d, nombre)
        if not p:
            continue
        for n_, met, cs, us, loc in pk.entradas(p):
            r = n_.lower().replace('\\', '/').lstrip('/')
            sub, _, arch = r.rpartition('/')
            if sub not in SUBS or not arch.endswith('.xml'):
                continue
            with open(p, 'rb') as fh:
                fh.seek(loc)
                comp = fh.read(cs)
            datos = comp if met == 0 else pk.descomprimir(comp, us)
            if datos[:2] in (b'\xff\xfe', b'\xfe\xff'):          # commonsetting.xml: UTF-16 con BOM
                datos = datos.decode('utf-16').encode('utf-8')
            f = tmp / nombre / sub / arch
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(datos)
            capas.setdefault((sub, arch), []).append((nombre, f))
    CORPUS_AL2.parent.mkdir(parents=True, exist_ok=True)
    if CORPUS_AL2.exists():
        CORPUS_AL2.unlink()
    db = sqlite3.connect(CORPUS_AL2)
    usadas = set()
    for (sub, nombre), lista in sorted(capas.items()):
        base = re.sub(r'\W', '_', nombre[:-4])
        tabla = base if sub == 'setting/big5' else f'{sub.replace("/", "_")}__{base}'
        if tabla in usadas:
            tabla = f'{tabla}__{sub.replace("/", "_")}'
        usadas.add(tabla)
        fusion, proc = {}, {}
        for pak, f in lista:
            _tag, recs = parse_xml(f)
            for i, r in enumerate(recs):
                rid = next((r[k] for k in CLAVES if r.get(k) is not None), None)
                if rid is None or not str(rid).strip().lstrip('-').isdigit():
                    rid = f'_{pak}_{i}'
                fusion[rid] = r
                proc[rid] = pak
        if not fusion:
            continue
        db.execute(f'CREATE TABLE "{tabla}" ("_id" TEXT, "_pak" TEXT, "datos" TEXT)')
        db.executemany(f'INSERT INTO "{tabla}" VALUES (?,?,?)',
                       [(str(k), proc[k], json.dumps(r, ensure_ascii=False)) for k, r in fusion.items()])
    db.commit()
    db.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print('corpus:', CORPUS_AL2, f'{CORPUS_AL2.stat().st_size / 1e6:.1f} MB')


def _cols(db, t):
    return [r[1] for r in db.execute(f'pragma table_info("{t}")')]


def quitar(db):
    """Saca de content.db todo lo que agrego la capa."""
    if not db.execute("select 1 from sqlite_master where name='capas'").fetchone():
        return 0
    n = 0
    for tabla, i in db.execute('select tabla, id from capas where fuente=?', (FUENTE,)).fetchall():
        if tabla == 'textos':
            fuente, _, k = str(i).partition(':')
            db.execute('delete from textos where fuente=? and id=?', (fuente, int(k)))
        elif tabla == 'mapa':
            for t, col in TABLAS_MAPA.items():
                db.execute(f'delete from {t} where {col}=?', (int(i),))
        else:
            db.execute(f'delete from "{tabla}" where id=?', (int(i),))
            previo = db.execute("select fila from capas_previo where tabla=? and id=?", (tabla, str(i))).fetchone() \
                if db.execute("select 1 from sqlite_master where name='capas_previo'").fetchone() else None
            if previo:
                fila = json.loads(previo[0])
                db.execute(f'insert into "{tabla}" values ({",".join("?" * len(fila))})', fila)
        n += 1
    db.execute('delete from capas where fuente=?', (FUENTE,))
    if db.execute("select 1 from sqlite_master where name='capas_previo'").fetchone():
        db.execute('delete from capas_previo')
    return n


# La traduccion provisional (game/content/al2tw_en.json): {tabla: {id: {campo de datos: ingles}}, 'textos': {'msg:N': ..}}.
# Se escribe en la fila (el chino queda en datos['_zh']) y en las columnas que lee el juego.
EN = pathlib.Path(__file__).resolve().parent / 'al2tw_en.json'
COLUMNAS = {'items': {'基本名稱': 'nombre', '原型名稱': 'prefijo', '說明定義': 'descripcion'},
            'monstruos': {'name': 'nombre'}, 'hechizos': {'name': 'nombre', 'desc': 'descripcion'},
            'mapas': {'name': 'nombre'}, 'quests': {'任務名稱': 'nombre'}, 'npcs': {'name': 'nombre'}}
LIMPIAR = {'descripcion'}


def aplicar_en(base):
    try:
        en = json.loads(EN.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 0
    n = 0
    for f_id, texto in (en.get('textos') or {}).items():
        fuente, _, k = f_id.partition(':')
        if base.execute('select 1 from capas where tabla=? and id=? and fuente=?', ('textos', f_id, FUENTE)).fetchone():
            base.execute('update textos set texto=? where fuente=? and id=?', (texto, fuente, int(k)))
            n += 1
    # los campos de las misiones que nombran un NPC, un monstruo o un mapa (承接 / 地點 / 起始...): por nombre
    nombres = en.get('nombres_zh') or {}
    for (i,) in base.execute("select cast(id as integer) from capas where tabla='quests' and fuente=?", (FUENTE,)).fetchall():
        r = base.execute('select datos from quests where id=?', (i,)).fetchone()
        d = json.loads(r[0] or '{}')
        zh = d.setdefault('_zh', {})
        cambio = False
        for k, v in list(d.items()):
            if (k.startswith('承接') or k.startswith('地點') or k in ('起始地點', '起始承接')) and isinstance(v, str) \
                    and v.strip() in nombres:
                zh.setdefault(k, v)
                d[k] = nombres[v.strip()]
                cambio = True
        if cambio:
            base.execute('update quests set datos=? where id=?', (json.dumps(d, ensure_ascii=False), i))
            n += 1
    for tabla, filas in en.items():
        if tabla in ('textos', 'nombres_zh') or not isinstance(filas, dict):
            continue
        for i, campos in filas.items():
            if not base.execute('select 1 from capas where tabla=? and id=? and fuente=?', (tabla, str(i), FUENTE)).fetchone():
                continue
            r = base.execute(f'select datos from "{tabla}" where id=?', (int(i),)).fetchone()
            if not r:
                continue
            d = json.loads(r[0] or '{}')
            zh = d.setdefault('_zh', {})
            sets = {}
            for campo, v in campos.items():
                zh.setdefault(campo, d.get(campo))
                d[campo] = v
                col = COLUMNAS.get(tabla, {}).get(campo)
                if col:
                    sets[col] = im.limpiar(v) if col in LIMPIAR else v.strip()
            sets['datos'] = json.dumps(d, ensure_ascii=False)
            base.execute(f'update "{tabla}" set {", ".join(f"{k}=?" for k in sets)} where id=?', (*sets.values(), int(i)))
            if tabla in ('monstruos', 'npcs') and 'name' in campos:
                base.execute(f"update spawns set nombre=? where tipo='{'monstruo' if tabla == 'monstruos' else 'npc'}' and ref=? and mapa in "
                             "(select cast(id as integer) from capas where tabla='mapa' and fuente=?)",
                             (campos['name'], int(i), FUENTE))
            n += 1
    return n


# Los numeros de MAO (AL2_TW_CLIENT.md, "MAO's own changes to the numbers"): en las filas que tienen los dos clientes,
# el update22 de MAO multiplica los premios de las misiones (EXP x10, oro x15, EXP de habilidad x20) y de las etapas
# (x10). Las filas nuevas de AL2 TW traen los valores oficiales: se escalan igual para que entren en la economia de MAO.
FACTORES = {'quests': {'獎勵經驗': 10, '獎勵金錢': 15, '獎勵技能經驗': 20},
            'mapas': {'副本經驗': 10, '副本金錢': 10, '副本經驗2': 10}}


def escalar(db):
    n = 0
    for tabla, campos in FACTORES.items():
        for i, datos in db.execute(f'select id, datos from {tabla}').fetchall():
            d = json.loads(datos or '{}')
            orig = {}
            for k, f in campos.items():
                try:
                    v = float(d.get(k) or 0)
                except (TypeError, ValueError):
                    continue
                if v:
                    orig[k] = d[k]
                    d[k] = str(int(v * f))
            if orig:
                d['_al2tw_oficial'] = orig
                db.execute(f'update {tabla} set datos=? where id=?', (json.dumps(d, ensure_ascii=False), i))
                n += 1
    print('  escalados:', n)


def importar():
    con = sqlite3.connect(f'file:{CORPUS_AL2}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    tmpd = pathlib.Path(tempfile.mkdtemp())
    tmp = tmpd / 'al2.db'
    nueva = sqlite3.connect(tmp)
    nueva.executescript(im.ESQUEMA)
    pasos = dict(im.PASOS)
    # magic3.xml (nuevo en AL2 TW, 3.453 hechizos de efecto: los 觸發法術 / 轉嫁法術 de sus habilidades nuevas)
    pasos['hechizos'] = lambda con_, db_: im.imp_hechizos(con_, db_, ('magic', 'magic2', 'magic3'))
    # la base: content.db (en un temporal: SQLite falla en algunas carpetas montadas)
    base_tmp = tmpd / 'content.db'
    shutil.copyfile(im.SALIDA, base_tmp)
    base = sqlite3.connect(base_tmp)
    base.execute('create table if not exists capas(tabla text, id text, fuente text, primary key(tabla, id))')
    print('quitando la capa anterior:', quitar(base))
    # los mapas que MAO lista sin su .mpc (372-375, 377...): AL2 TW trae el archivo, entra su mundo (no la fila)
    mapas_mao = {r[0] for r in base.execute('select id from mapas where id in (select mapa from mapa_dim)')}
    for p in PASOS:
        if p == 'mundo':
            # solo los mapas nuevos: el resto de la fila stage de AL2 ya esta en MAO (con su .mpc y su guion)
            nueva.execute(f'delete from mapas where id in ({",".join(str(i) for i in mapas_mao) or "-1"})')
        print(p)
        pasos[p](con, nueva)
        nueva.commit()
    escalar(nueva)
    agregado = {}

    def anotar(tabla, i):
        base.execute('insert or replace into capas values (?,?,?)', (tabla, str(i), FUENTE))
        agregado[tabla] = agregado.get(tabla, 0) + 1

    # textos (msg / string) que MAO no tiene
    tiene = {(f, i) for f, i in base.execute('select fuente, id from textos')}
    for f, i, t in nueva.execute('select fuente, id, texto from textos').fetchall():
        if (f, i) not in tiene and t:
            base.execute('insert into textos values (?,?,?)', (f, i, t))
            anotar('textos', f'{f}:{i}')
    # las tablas por id
    extra = [t for t in ('mall', 'logros', 'recetas', 'mascotas', 'doll', 'conjuntos', 'formaciones')
             if nueva.execute("select 1 from sqlite_master where name=?", (t,)).fetchone()
             and base.execute("select 1 from sqlite_master where name=?", (t,)).fetchone()]
    for t in TABLAS_ID + extra:
        cols = _cols(base, t)
        if 'id' not in cols or _cols(nueva, t) != cols:
            print(f'  ({t}: columnas distintas, se saltea)')
            continue
        ids = {r[0] for r in base.execute(f'select id from "{t}"')}
        for r in nueva.execute(f'select * from "{t}"').fetchall():
            i = r[cols.index('id')]
            if i in ids:
                continue
            base.execute(f'insert into "{t}" values ({",".join("?" * len(cols))})', r)
            anotar(t, i)
    # los NPC que MAO tiene solo como "Empty number reservation" y AL2 TW define (los de sus mapas nuevos): la fila de
    # AL2 reemplaza a la reserva, que queda guardada en capas_previo para --quitar
    base.execute('create table if not exists capas_previo(tabla text, id text, fila text, primary key(tabla, id))')
    cols = _cols(base, 'npcs')
    al2 = {r[0]: r for r in nueva.execute(f'select {",".join(cols)} from npcs')}
    for r in base.execute(f'select {",".join(cols)} from npcs').fetchall():
        i, nombre = r[0], r[1]
        if nombre in RESERVA and i in al2 and al2[i][1] and not str(al2[i][1]).startswith('空號'):
            base.execute('insert or replace into capas_previo values (?,?,?)', ('npcs', str(i), json.dumps(list(r), ensure_ascii=False)))
            base.execute(f'insert or replace into npcs values ({",".join("?" * len(cols))})', al2[i])
            anotar('npcs', i)
    # el mundo de los mapas nuevos
    for i, nombre in base.execute('select id, nombre from npcs').fetchall():
        nueva.execute('update npcs set nombre=? where id=?', (nombre, i))
    nuevos = [r[0] for r in nueva.execute('select id from mapas where id in (select mapa from mapa_dim)')
              if r[0] not in mapas_mao]
    for m in nuevos:
        for t, col in TABLAS_MAPA.items():
            if t == 'spawns':                # los NPC con el nombre de content.db (el ingles de MAO si lo tiene)
                nueva.execute("update spawns set nombre=coalesce((select nombre from npcs where id=spawns.ref), nombre) "
                              "where tipo='npc' and mapa=?", (m,))
            cols = [c for c in _cols(nueva, t) if not (t in ('spawns', 'portales') and c == 'id')]
            filas = nueva.execute(f'select {",".join(cols)} from {t} where {col}=?', (m,)).fetchall()
            if filas:
                base.executemany(f'insert into {t}({",".join(cols)}) values ({",".join("?" * len(cols))})', filas)
        anotar('mapa', m)
    print('traducciones:', aplicar_en(base))
    base.execute("insert or replace into meta values ('capa_al2tw', ?)", (json.dumps(agregado),))
    base.commit()
    base.close()
    shutil.copyfile(base_tmp, im.SALIDA)
    shutil.rmtree(tmpd, ignore_errors=True)
    print('capa al2tw:', agregado)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quitar', action='store_true', help='saca la capa de content.db')
    ap.add_argument('--sin-corpus', action='store_true', help='usa el corpus/content_al2tw.db que ya esta')
    ap.add_argument('--solo-en', action='store_true', help='solo vuelve a aplicar al2tw_en.json sobre content.db')
    a = ap.parse_args()
    if a.quitar:
        tmpd = pathlib.Path(tempfile.mkdtemp())
        t = tmpd / 'content.db'
        shutil.copyfile(im.SALIDA, t)
        db = sqlite3.connect(t)
        print('quitadas:', quitar(db))
        db.commit()
        db.close()
        shutil.copyfile(t, im.SALIDA)
        return
    if a.solo_en:
        tmpd = pathlib.Path(tempfile.mkdtemp())
        t = tmpd / 'content.db'
        shutil.copyfile(im.SALIDA, t)
        db = sqlite3.connect(t)
        print('traducciones:', aplicar_en(db))
        db.commit()
        db.close()
        shutil.copyfile(t, im.SALIDA)
        return
    if not a.sin_corpus or not CORPUS_AL2.exists():
        armar_corpus()
    importar()


if __name__ == '__main__':
    main()
