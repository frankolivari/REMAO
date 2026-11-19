"""Arma game/content/content.db: la base de contenido del juego web de MAO.

Todo sale del cliente de MAO (天使之戀2 7.7.8.4):
  - corpus/content.db: los xml de setting/big5, setting/ y server/ de los paks
    ya pasados a SQLite por tools/build_content.py (fila original en `datos`);
  - los .mpc de cada mapa (via game/server/mao.py): NPC, generadores de
    monstruos, puntos, rutas, el guion de dialogos y los eventos.

Las tablas tienen las columnas que usa el juego y una columna `datos` (JSON)
con la fila original completa, para no perder nada.

    python3 game/content/import_mao.py            # desde la raiz de REMAO
    python3 game/content/import_mao.py --solo mundo
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import sqlite3
import struct
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
SALIDA = pathlib.Path(os.environ.get('MAO_CONTENIDO') or pathlib.Path(__file__).resolve().parent / 'content.db')
CORPUS = RAIZ / 'corpus' / 'content.db'

ESQUEMA = """
create table meta(clave text primary key, valor text);
create table textos(fuente text, id integer, texto text, primary key(fuente, id));
create table clases(id integer primary key, nombre text, nombre_zh text, base integer, descripcion text, datos text);
create table items(id integer primary key, nombre text, prefijo text, categoria text, icono integer, apariencia integer,
    nivel integer, nivel_req integer, clases text, precio integer, venta integer, peso integer, apilable integer,
    usable integer, consumible integer, ranura text, dos_manos integer, genero text, stats text, magia integer,
    duracion_min integer, intransferible integer, descripcion text, datos text);
create table monstruos(id integer primary key, nombre text, sprite integer, nivel integer, elemento text,
    hp integer, atk integer, atk_var integer, def integer, matk integer, mdef integer, precision integer,
    bloqueo integer, critico integer, vel_mov integer, rango_mov integer, vel_atk integer, rango_atk integer,
    exp integer, exp_skill integer, botin integer, agresivo integer, hechizos text, datos text);
create table npcs(id integer primary key, nombre text, sprite integer, nivel integer, faccion text, datos text);
create table mapas(id integer primary key, nombre text, archivo text, radar text, musica text, tipo text,
    ciudad integer, datos text);
create table mapa_dim(mapa integer primary key, ancho integer, alto integer);
create table mpc_objetos(mapa integer, i integer, seq integer, clase text, nombre text, x integer, y integer, f text);
create index mpc_objetos_mapa on mpc_objetos(mapa);
create table spawns(id integer primary key autoincrement, mapa integer, tipo text, ref integer, nombre text,
    sprite integer, x integer, y integer, cantidad integer, radio integer, reaparece_s integer,
    dir integer, origen text, datos text);
create index spawns_mapa on spawns(mapa);
create table puntos(mapa integer, id integer, k integer, x integer, y integer);
create index puntos_mapa on puntos(mapa);
create table rutas(mapa integer, id integer, k integer, x integer, y integer);
create table guiones(mapa integer primary key, xml text);
create table eventos(mapa integer primary key, xml text);
create table portales(id integer primary key autoincrement, mapa integer, x integer, y integer, evento integer,
    disparo integer, destino integer, punto integer, dx integer, dy integer, condicion text, nombre text);
create index portales_mapa on portales(mapa);
create table tiendas(id integer primary key, items text);
create table botin(id integer primary key, factor integer, oro integer, oro_var integer, tiradas_min integer,
    tiradas_max integer, items text, datos text);
create table niveles(nivel integer primary key, exp integer, exp_skill integer, datos text);
create table hechizos(id integer primary key, nombre text, icono integer, efecto integer, accion text,
    objetivo text, rango integer, area integer, mp integer, cast_ms integer, cd_ms integer, dano integer,
    dano_var integer, cura integer, cura_pct integer, formula integer, rama text, nivel_req integer,
    clases text, grupo integer, nivel integer, duracion_s integer, descripcion text, datos text);
create table quests(id integer primary key, nombre text, datos text);
create table mapselect(id integer primary key, imagen integer, destinos text, datos text);
"""

SI = '是'
J = lambda x: json.dumps(x, ensure_ascii=False)


def n(v, por=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return por


def corpus():
    con = sqlite3.connect(f'file:{CORPUS}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    return con


def filas(con, tabla):
    """Las filas de una tabla del corpus con id numerico, como dict (fila original)."""
    try:
        for r in con.execute(f'select datos from "{tabla}" where _id glob \'[0-9]*\' order by cast(_id as integer)'):
            yield json.loads(r['datos'])
    except sqlite3.OperationalError:
        return


def limpiar(t):
    return re.sub(r'/c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', t or '').replace('\\n', '\n')


# ------------------------------------------------------------------ textos y clases
def imp_textos(con, db):
    for fuente, tabla in (('msg', 'msg'), ('string', 'string')):
        rows = []
        for d in filas(con, tabla):
            rows.append((fuente, n(d.get('id', d.get('編號'))), d.get('文字', '')))
        db.executemany('insert or replace into textos values (?,?,?)', rows)
        print(f'  textos {fuente}: {len(rows)}')


# Las restricciones de clase de item.xml usan estos nombres (巫師 = el Mage de class.xml)
CLASE_ZH = {'見習生': 0, '戰士': 1, '獵人': 2, '巫師': 3, '法師': 3, '牧師': 4, '狂戰士': 5, '聖域騎士': 6, '聖域戰士': 6,
            '風行者': 7, '迅影': 8, '大法師': 9, '黑暗領主': 10, '驅魔師': 11, '神官': 12, '魔劍士': 13,
            '魔法武士': 14, '賢者': 15, '武鬥家': 16, '聖拳鬥士': 17, '魔槍士': 18}
# la clase base de cada una (las avanzadas heredan las restricciones de su base)
BASE = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3, 10: 3, 11: 4, 12: 4, 13: 13, 14: 13, 15: 13,
        16: 16, 17: 16, 18: 16}


def imp_clases(con, db):
    rows = []
    for d in filas(con, 'class'):
        i = n(d['id'])
        rows.append((i, d.get('name', ''), d.get('adv_name', ''), BASE.get(i, i), limpiar(d.get('help', '')), J(d)))
    db.executemany('insert or replace into clases values (?,?,?,?,?,?)', rows)
    print(f'  clases {len(rows)}')


# ------------------------------------------------------------------ items
RANURAS = [('右手裝備', 'mano_der'), ('雙手裝備', 'mano_der'), ('左手裝備', 'mano_izq'), ('頭部裝備', 'cabeza'),
           ('身體裝備', 'cuerpo'), ('手部裝備', 'manos'), ('腳部裝備', 'pies'), ('背部裝備', 'espalda'),
           ('飾品裝備1', 'accesorio'), ('飾品裝備2', 'accesorio'), ('寵物座騎裝備', 'montura'),
           ('階級裝備', 'insignia')]
STATS = {'atk_avg': 'atk', 'atk_var': 'atk_var', 'accuracy': 'precision', 'atk_speed': 'vel_atk',
         'atk_range': 'rango', 'crit_rate': 'critico', 'matk': 'matk', 'def': 'def', 'mdef': 'mdef',
         'agility': 'agilidad', '格擋': 'bloqueo', 'move_speed': 'vel_mov', 'hp': 'hp', 'mp': 'mp',
         'res_lightning': 'res_rayo', 'res_fire': 'res_fuego', 'res_ice': 'res_hielo',
         'res_corrosion': 'res_corrosion', 'res_body': 'res_cuerpo', 'res_mind': 'res_mente',
         '負重': 'carga', '耐久': 'durabilidad', '敏捷': 'agilidad2'}


def imp_items(con, db):
    vistos, rows = set(), []
    for t in ('item', 'item2'):
        for d in filas(con, t):
            i = n(d['id'])
            if i in vistos or not d.get('基本名稱'):
                continue
            vistos.add(i)
            ranuras = [r for col, r in RANURAS if d.get(col) == SI]
            cat = d.get('物品類別', '')
            if cat == '紙娃娃':
                ranuras = ['fashion']        # su 原型外觀 es un numero de doll.xml, no una pieza
            ranura = ranuras[0] if ranuras else ''
            # hp/mp de un consumible son la cura, no un stat de equipo
            stats = {k2: n(d[k]) for k, k2 in STATS.items() if d.get(k) not in (None, '') and n(d[k])}
            if not ranura:
                stats = {k: v for k, v in stats.items() if k not in ('hp', 'mp')}
            clases = sorted({CLASE_ZH[d[k]] for k in ('職業限制', '職業限制2', '職業限制3', '職業限制4')
                             if d.get(k) in CLASE_ZH})
            usable = d.get('可使用') == SI
            apil = d.get('可堆疊')
            apilable = n(apil) if str(apil or '').isdigit() else (999 if apil == SI else 1)
            rows.append((i, d.get('基本名稱', ''), (d.get('原型名稱') or '').strip(), cat, n(d.get('原型介面')),
                         n(d.get('原型外觀')), n(d.get('物品等級')), n(d.get('等級限制')), J(clases), n(d.get('price')),
                         n(d.get('收購價格')), n(d.get('weight')), apilable, int(usable),
                         int(usable and d.get('使用不扣') != SI), ranura, int(d.get('雙手裝備') == SI),
                         d.get('男女裝備', ''), J(stats), n(d.get('常駐法術')), n(d.get('持續時間')),
                         int(d.get('不可交易') == SI), limpiar(d.get('說明定義', '')), J(d)))
    db.executemany(f'insert or replace into items values ({",".join("?" * 24)})', rows)
    print(f'  items {len(rows)}')


# ------------------------------------------------------------------ seres
def imp_monstruos(con, db):
    rows = []
    for d in filas(con, 'monster'):
        if not d.get('id'):
            continue
        # sin 名稱: los monstruos "de mecanica" (圖號 43000 transparente: trampas, lanzadores de
        # hechizos de las etapas, el 1220 del Palace of Night). Antes se salteaban y sus 204
        # generadores quedaban como objetos sueltos.
        d.setdefault('name', '')
        hz = [n(v) for k, v in d.items() if (k.startswith('攻擊法術') or k.startswith('物攻法術')) and n(v)]
        rows.append((n(d['id']), d.get('name', ''), n(d.get('sprite_id')), n(d.get('level'), 1), d.get('element', ''),
                     max(1, n(d.get('hp'), 1)), n(d.get('atk_avg')), n(d.get('atk_var')), n(d.get('def')),
                     n(d.get('matk')), n(d.get('mdef')), n(d.get('命中') or d.get('accuracy')),
                     n(d.get('格擋') or d.get('格檔')), n(d.get('crit_rate')), n(d.get('move_speed')),
                     n(d.get('move_range'), 4), n(d.get('atk_speed'), 100), max(1, n(d.get('atk_range'), 1)),
                     n(d.get('exp_value'), 1), n(d.get('技能經驗')), n(d.get('一般掉寶') or d.get('drop_id')),
                     n(d.get('主動')), J(hz), J(d)))
    db.executemany(f'insert or replace into monstruos values ({",".join("?" * 24)})', rows)
    npcs = [(n(d['id']), d.get('name', ''), n(d.get('sprite_id')), n(d.get('level')), d.get('faction', ''), J(d))
            for d in filas(con, 'npc') if d.get('name') is not None]
    db.executemany('insert or replace into npcs values (?,?,?,?,?,?)', npcs)
    print(f'  monstruos {len(rows)}, npcs {len(npcs)}')


def imp_botin(con, db):
    """drop.xml y serv_drop.xml (la del servidor manda: trae el oro). Mismo
    formato: factor (10.000.000), item/count/prob 1..N, 搖寶次數 (cuantas tiradas)."""
    tablas = {}
    for t in ('drop', 'serv_drop'):
        for d in filas(con, t):
            tablas[n(d['id'])] = d
    rows = []
    for i, d in tablas.items():
        its = []
        for k in range(1, 120):
            if d.get(f'item{k}'):
                its.append({'item': n(d[f'item{k}']), 'cant': max(1, n(d.get(f'count{k}'), 1)),
                            'prob': n(d.get(f'prob{k}'))})
        rows.append((i, n(d.get('factor'), 10000000), n(d.get('平均金錢')), n(d.get('金錢變數')),
                     n(d.get('搖寶次數下限'), 1), n(d.get('搖寶次數上限'), 1), J(its), J(d)))
    db.executemany('insert or replace into botin values (?,?,?,?,?,?,?,?)', rows)
    # tiendas: el shop.xml suelto de la raiz del cliente (2024) es el mas nuevo
    tiendas = {}
    for t in ('setting__shop', 'shop'):
        for d in filas(con, t):
            its = [n(d[f'item{k}']) for k in range(1, 300) if n(d.get(f'item{k}'))]
            tiendas[n(d['id'])] = its
    db.executemany('insert or replace into tiendas values (?,?)', [(k, J(v)) for k, v in tiendas.items()])
    print(f'  botin {len(rows)}, tiendas {len(tiendas)}')


def imp_niveles(con, db):
    rows = []
    for d in filas(con, 'setting__level'):
        if 'level' not in d:
            continue
        rows.append((n(d['level']), n(d.get('exp_char')), n(d.get('技能')), J(d)))
    db.executemany('insert or replace into niveles values (?,?,?,?)', rows)
    print(f'  niveles {len(rows)}')


OBJETIVO = {'角色': 'enemigo', '自己': 'propio', '地面': 'suelo', '隊伍': 'grupo', '屍體': 'cadaver'}
ACCION = {'攻擊動作': 'att', '施法動作': 'cast', '射擊動作': 'sht', '無動作': ''}


def imp_hechizos(con, db, tablas=('magic', 'magic2')):
    rows, vistos = [], set()
    for t in tablas:
        for d in filas(con, t):
            i = n(d['id'])
            if i in vistos or not d.get('name'):
                continue
            vistos.add(i)
            obj = OBJETIVO.get(d.get('對象'), 'enemigo')
            if obj == 'enemigo' and d.get('攻擊型') != SI:
                obj = 'aliado' if d.get('對象') == '角色' else obj
            clases = sorted({CLASE_ZH[d[k]] for k in ('職業限制', '職業限制2', '職業限制3', '職業限制4') if d.get(k) in CLASE_ZH})
            cura = n(d.get('hp')) if d.get('攻擊型') != SI else 0
            rows.append((i, d.get('name', ''), n(d.get('介面圖號')), n(d.get('特效編號') or d.get('命中特效')),
                         ACCION.get(d.get('施展動作'), 'cast'), obj, max(1, n(d.get('射程'), 1)), n(d.get('範圍')),
                         n(d.get('消耗MP')), n(d.get('前置時間')), max(300, n(d.get('後置時間'), 1000)),
                         n(d.get('平均傷害')), n(d.get('傷害變數')), cura, int(d.get('HP定義') == '百分比'),
                         n(d.get('公式')), d.get('技能限制1', ''), n(d.get('技能等限')), J(clases),
                         n(d.get('群組編號')), n(d.get('法術等級')), n(d.get('持續時間')), limpiar(d.get('desc', '')), J(d)))
    db.executemany(f'insert or replace into hechizos values ({",".join("?" * 24)})', rows)
    print(f'  hechizos {len(rows)}')


# skill.xml: las pestanas de la ventana de habilidades, en el orden de los
# 技能限制1 de magic.xml (el xml trae solo nombre, 介面 e id). 1..3 son los tipos
# de armadura (Pack lightly / Reinstall / Robe), no pestanas.
RAMA_SKILL = {4: '通用主動', 5: '通用奧義主動', 6: '通用被動', 7: '通用奧義被動',
              8: '戰士主動', 9: '戰士主動奧義', 10: '戰士被動猛攻', 11: '戰士被動守護', 12: '戰士被動奧義',
              13: '獵人主動', 14: '獵人主動奧義', 15: '獵人被動獵殺', 16: '獵人被動生存', 17: '獵人被動奧義',
              18: '法師主動', 19: '法師主動奧義', 20: '法師被動元素', 21: '法師被動奧秘', 22: '法師被動奧義',
              23: '牧師主動', 24: '牧師主動奧義', 25: '牧師被動神怒', 26: '牧師被動生命', 27: '牧師被動奧義'}


def imp_ramas(con, db):
    db.execute('create table if not exists ramas(rama text primary key, id integer, nombre text, icono integer, descripcion text)')
    db.execute('delete from ramas')
    rows = []
    for d in filas(con, 'skill'):
        i = n(d.get('id'))
        if i in RAMA_SKILL and d.get('name'):
            rows.append((RAMA_SKILL[i], i, d['name'], n(d.get('介面')), limpiar(d.get('desc', ''))))
    db.executemany('insert or replace into ramas values (?,?,?,?,?)', rows)
    print(f'  ramas {len(rows)}')


def imp_quests(con, db):
    rows = [(n(d['id']), d.get('任務名稱') or d.get('name', ''), J(d)) for d in filas(con, 'quest')]
    db.executemany('insert or replace into quests values (?,?,?)', rows)
    ms = []
    for d in filas(con, 'mapselect'):
        dest = []
        for k in range(1, 40):
            if d.get(f'地圖{k}'):
                dest.append({'mapa': n(d[f'地圖{k}']), 'punto': n(d.get(f'地圖tag{k}')),
                             'x': n(d.get(f'座標x{k}')), 'y': n(d.get(f'座標y{k}'))})
        ms.append((n(d['id']), n(d.get('圖片')), J(dest), J(d)))
    db.executemany('insert or replace into mapselect values (?,?,?,?)', ms)
    print(f'  quests {len(rows)}, mapselect {len(ms)}')


# ------------------------------------------------------------------ mundo
def imp_mapas(con, db):
    rows = []
    for d in filas(con, 'stage'):
        if not d.get('name'):
            continue
        rows.append((n(d['id']), d.get('name', ''), (d.get('地圖檔') or '').replace('\\', '/').lower(),
                     (d.get('雷達圖') or '').replace('\\', '/'), (d.get('配樂檔1') or '').replace('\\', '/'),
                     d.get('名稱備註', ''), n(d.get('所屬主城')), J(d)))
    db.executemany('insert or replace into mapas values (?,?,?,?,?,?,?,?)', rows)
    print(f'  mapas {len(rows)}')


def dir_sprite(g):
    """La direccion del .mpc (u16[4] & 255 / 32: angulo antihorario desde el este,
    y hacia arriba) a la de los .spr (3=N 4=NO 5=O 6=SO 7=S, 0..2 espejados): +1."""
    return (int(g) % 8 + 1) % 8


# objetos de server.obd que no son seres: marcas, rejas, pisos, puertas de luz...
NO_SER = ('TAG', 'TEST', 'Test', '光柱閘門', '地板點', '營寨大門', '大黃火', '物產')


def _mpc(A, archivo, stage):
    ruta = (archivo or f'map/map{stage:03d}.mpc').replace('\\', '/').lower()
    try:
        d = A.leer(ruta)
    except Exception:
        return None
    if len(d) < 0x60 or d[:3] != b'MAP':
        return None
    return d


def imp_mundo(con, db):
    """Por cada mapa: dimension, objetos del .mpc, generadores, NPC, puntos,
    rutas, guion y eventos. Los portales se arman despues (imp_portales)."""
    import mao
    A = mao.A
    defs = A.objetos_obd()
    mons = {r[0]: r for r in db.execute('select id, nombre, sprite, rango_mov from monstruos')}
    npcs = {r[0]: r for r in db.execute('select id, nombre, sprite from npcs')}
    mats = {}
    for d in filas(con, 'material'):
        mats[n(d.get('id'))] = d
    spawns, cuenta = [], {}
    for stage, archivo in db.execute('select id, archivo from mapas').fetchall():
        d = _mpc(A, archivo, stage)
        if d is None:
            continue
        h = struct.unpack_from('<24I', d, 0)
        db.execute('insert or replace into mapa_dim values (?,?,?)', (stage, h[1], h[2]))
        # guion (header[15]) y eventos (header[8]): u32 largo + XML
        for idx, tabla in ((15, 'guiones'), (8, 'eventos')):
            o = h[idx]
            if o and o + 4 <= len(d):
                largo = struct.unpack_from('<I', d, o)[0]
                x = d[o + 4:o + 4 + largo]
                if x.lstrip().startswith(b'<?xml'):
                    db.execute(f'insert or replace into {tabla} values (?,?)', (stage, x.decode('utf-8', 'replace')))
        # puntos con nombre (header[19], [20] cuantos)
        o, cuantos = h[19], h[20]
        if o and cuantos < 5000:
            for _ in range(cuantos):
                if o + 8 > len(d):
                    break
                pid, n_ = struct.unpack_from('<II', d, o)
                o += 8
                if n_ > 1000 or o + 8 * n_ > len(d):
                    break
                db.executemany('insert into puntos values (?,?,?,?,?)',
                               [(stage, pid, k, *(v // 32 for v in struct.unpack_from('<ii', d, o + 8 * k)))
                                for k in range(n_)])
                o += 8 * n_
        # rutas de patrulla (header[17], [18] bytes)
        o, fin = h[17], h[17] + h[18]
        if o and h[18] >= 4 and fin <= len(d):
            c = struct.unpack_from('<I', d, o)[0]
            o += 4
            nuevas = []
            for _ in range(min(c, 500)):
                if o + 16 > fin:
                    break
                rid, _a, n_, _b = struct.unpack_from('<4I', d, o)
                o += 16
                if o + 24 * n_ > fin:
                    break
                nuevas += [(stage, rid, k, *(v // 32 for v in struct.unpack_from('<ii', d, o + 24 * k))) for k in range(n_)]
                o += 24 * n_
            if o == fin:
                db.executemany('insert into rutas values (?,?,?,?,?)', nuevas)
        # registros de 74 bytes: [u32 seq][i32 x][i32 y][31 x u16]
        off, cant = h[6], h[7]
        for k in range(cant):
            p = off + 74 * k
            if p + 74 > len(d):
                break
            seq, px, py = struct.unpack_from('<Iii', d, p)
            o = defs.get(seq) or {}
            arch, nom = o.get('archivo', '?'), o.get('nombre', '')
            if arch == 'mapobj':
                continue
            f = list(struct.unpack_from('<31H', d, p + 12))
            x, y = px // 32, py // 32
            reap = f[13] | (f[14] << 16)        # u32: 99999 = una vez, 0xFFFFFFFF = por evento
            if arch == 'npc':
                clase = 'npc'
                if f[5] in npcs:
                    _, nm, spr = npcs[f[5]]
                    spawns.append((stage, 'npc', f[5], nm, seq, x, y, 1, 0, 0, dir_sprite((f[4] & 255) // 32), 'mpc',
                                   J({'entrada': f[9], 'variante': f[11], 'i': k, 'sprite_npc': spr, 'evento': f[6]})))
            elif arch == 'server' and f[11] and not nom.startswith(NO_SER):
                if f[11] in mons:
                    clase = 'generador'
                    _, nm, spr, rmov = mons[f[11]]
                    spawns.append((stage, 'monstruo', f[11], nm, spr, x, y, max(1, min(f[15] or 1, 40)),
                                   min(f[23] or rmov or 4, 20), reap, dir_sprite((f[4] & 255) // 32), 'mpc',
                                   J({'evento': f[19], 'i': k, 'grupo': f[4] >> 8, 'evento_gen': f[6],
                                      'una_vez': 99999 <= reap < 0xFFFFFFFF, 'por_evento': reap == 0xFFFFFFFF,
                                      # u16[17] 位置: el TAG donde salen los monstruos (orden de los
                                      # parametros de SET_GENERATOR); 0 = al lado del generador
                                      'pos': f[17], 'seq': seq})))
                elif f[11] in npcs:
                    clase = 'generador_npc'
                    _, nm, spr = npcs[f[11]]
                    spawns.append((stage, 'npc', f[11], nm, spr, x, y, max(1, min(f[15] or 1, 40)), min(f[23], 20),
                                   reap, dir_sprite((f[4] & 255) // 32), 'mpc:gen',
                                   J({'evento': f[19], 'i': k, 'grupo': f[4] >> 8, 'entrada': f[25],
                                      'por_evento': reap == 0xFFFFFFFF, 'pos': f[17], 'seq': seq})))
                else:
                    clase = 'otro'
            elif arch == 'server' and nom.startswith('物產') and f[5]:
                clase = 'recurso'
                m = mats.get(f[5]) or {}
                spawns.append((stage, 'recurso', f[5], m.get('name') or m.get('名稱') or f'Material {f[5]}', seq, x, y, 1, 0,
                               n(m.get('重置時間'), 180), dir_sprite((f[4] & 255) // 32), 'mpc',
                               J({'evento': f[6] or f[19], 'i': k})))
            elif arch == 'server' and nom.startswith('TAG'):
                clase = 'marca'
            elif arch == 'house':
                clase = 'casa'
            else:
                clase = 'otro'
            db.execute('insert into mpc_objetos values (?,?,?,?,?,?,?,?)', (stage, k, seq, clase, nom, x, y, J(f)))
            cuenta[clase] = cuenta.get(clase, 0) + 1
    db.executemany('insert into spawns(mapa, tipo, ref, nombre, sprite, x, y, cantidad, radio, reaparece_s, dir,'
                   ' origen, datos) values (?,?,?,?,?,?,?,?,?,?,?,?,?)', spawns)
    print(f'  mundo: {len(spawns)} spawns, objetos {cuenta}')


def imp_portales(con, db):
    """Las salidas de cada mapa: objetos del .mpc con un evento (u16[6]) cuyo
    disparador lleva la accion 3 [mapa, punto] (viajar a un punto del .mpc).
    Disparadores: 2 = pisarlo / tocarlo, 3 = clic (cursor 3). La llegada es el
    primer punto con ese id en el .mpc de destino."""
    sys.path.insert(0, str(RAIZ / 'game' / 'server'))
    import script as guion
    pts = {}
    for m_, pid, k, x, y in db.execute('select mapa, id, k, x, y from puntos order by k'):
        pts.setdefault((m_, pid), []).append((x, y))
    rows = []
    for stage, xml in db.execute('select mapa, xml from eventos').fetchall():
        try:
            ev = guion.Eventos(xml)
        except Exception as e:
            print(f'  (eventos {stage}: {e})')
            continue
        objs = db.execute("select x, y, nombre, f from mpc_objetos where mapa=? and clase in ('otro','marca','casa')",
                          (stage,)).fetchall()
        for x, y, nom, f in objs:
            f = json.loads(f)
            e = f[6]
            if not e or e not in ev.ev:
                continue
            for disp, o, conds, accs in ev.ev[e]['disparadores']:
                via = [a for c, a in accs if c == 3 and len(a) >= 2]
                if not via:
                    continue
                dest, punto = via[0][0], via[0][1]
                llegada = (pts.get((dest, punto)) or [(None, None)])[0]
                rows.append((stage, x, y, e, disp, dest, punto, llegada[0], llegada[1], J({'o': o, 'conds': conds}), nom))
    db.executemany('insert into portales(mapa, x, y, evento, disparo, destino, punto, dx, dy, condicion, nombre)'
                   ' values (?,?,?,?,?,?,?,?,?,?,?)', rows)
    sin = sum(1 for r in rows if r[7] is None)
    print(f'  portales {len(rows)} ({sin} sin punto de llegada)')


# El item mall (setting/mall.xml): 道具編號, 排序, 分類類別, 數量, 售價 (en AG, "Angel Gold"),
# las marcas 最新商品 / 熱賣商品 / 限時搶購 y 有效期限. Las pestanas de la ventana 12400 (wnd05.xml)
# las arma el servidor con el 分類類別 (ver game/server/mall.py).
def imp_mall(con, db):
    db.execute('create table if not exists mall(id integer primary key, item integer, orden integer, categoria text, '
               'cant integer, precio integer, nuevo integer, hot integer, datos text)')
    db.execute('delete from mall')
    rows = []
    for d in filas(con, 'mall'):
        if not d.get('道具編號'):
            continue
        rows.append((n(d['id']), n(d['道具編號']), n(d.get('排序')), d.get('分類類別') or '', n(d.get('數量'), 1) or 1,
                     n(d.get('售價')), 1 if d.get('最新商品') == '是' else 0, 1 if d.get('熱賣商品') == '是' else 0, J(d)))
    db.executemany('insert or replace into mall values (?,?,?,?,?,?,?,?,?)', rows)
    print(f'  mall: {len(rows)}')


def imp_simpleai(con, db):
    """simpleai.xml: los guiones de los monstruos (SimAI / SimAI2 / SimAI3 de monster.xml).
    Cada fila: cond_type (判斷類型), cond_v1/cond_v2 (判斷值), trigger_interval (觸發間隔, s) y
    hasta tres acciones 動作N con su 機率 (%), 值1..3 y 喊話 (un msg que se grita)."""
    db.execute('create table if not exists simpleai(id integer primary key, datos text)')
    db.execute('delete from simpleai')
    rows = [(n(d['id']), J(d)) for d in filas(con, 'simpleai') if d.get('cond_type')]
    db.executemany('insert or replace into simpleai values (?,?)', rows)
    print(f'  simpleai: {len(rows)}')


def imp_doll(con, db):
    """doll.xml: el aspecto de los 紙娃娃 (Fashion). El 原型外觀 de la pieza es el 編號 de aca; cada parte (頭部,
    身體, 腳部, 主手, 副手, 背部) es un 外觀 de pieza (sprite 200000 + n, como el equipo) y 座騎 / 機甲 cambian la
    montura (la entrada de <騎乘> de chardef.xml)."""
    db.execute('create table if not exists doll(id integer primary key, datos text)')
    db.execute('delete from doll')
    rows = [(n(d['id']), J(d)) for d in filas(con, 'doll') if d.get('id')]
    db.executemany('insert or replace into doll values (?,?)', rows)
    print(f'  doll: {len(rows)}')


# setting/word.xml: los canjes de fichas / medallas (EVENT_ACT_OPEN_WORD [grupo]). El DEFINE del xml:
# 集字方式 指定 0, 任意不重複 1, 任意可重複 2, 指定數量 3, 功勳兌換 4; 字卡類別 無 0, 普通版 1, 特殊版 2, 稀有版 3 (h el
# orden de 字卡類別: los 字卡 de 普通版 traen 動態資料1 = 1).
MODO_CANJE = {'指定': 0, '任意不重複': 1, '任意可重複': 2, '指定數量': 3, '功勳兌換': 4}
TIPO_CANJE = {'無': 0, '普通版': 1, '特殊版': 2, '稀有版': 3}


def imp_canjes(con, db):
    db.execute('create table if not exists canjes(id integer primary key, grupo integer, premio integer, premio_cant integer, '
               'modo integer, tipo integer, cant integer, palabras text, descripcion text)')
    db.execute('create index if not exists canjes_grupo on canjes(grupo)')
    db.execute('delete from canjes')
    rows = []
    for d in filas(con, 'word'):
        if not d.get('群組') or not d.get('獎賞原型'):
            continue
        pal = [n(d.get(f'word{i}')) for i in range(1, 13) if n(d.get(f'word{i}'))]
        rows.append((n(d['id']), n(d['群組']), n(d['獎賞原型']), n(d.get('獎賞數量'), 1) or 1,
                     MODO_CANJE.get(d.get('集字方式'), 3), TIPO_CANJE.get(d.get('字卡類別'), 0), n(d.get('集字數量')),
                     json.dumps(pal), limpiar(d.get('desc') or d.get('說明') or '')))
    db.executemany('insert or replace into canjes values (?,?,?,?,?,?,?,?,?)', rows)
    print(f'  canjes: {len(rows)}')


# setting/big5/achievement.xml: los logros (主類別 / 次類別 / 難度, hasta 4 reglas 規則N類別 + 參數, los bonos
# 附加能力N, el 稱號 y el 獎賞道具編號). Los parches repiten ids: gana el ultimo.
def imp_logros(con, db):
    db.execute('create table if not exists logros(id integer primary key, datos text)')
    db.execute('delete from logros')
    por = {}
    for d in filas(con, 'achievement'):
        if str(d.get('id', '')).isdigit() and d.get('主類別'):
            por[n(d['id'])] = d
    db.executemany('insert or replace into logros values (?,?)', [(i, J(d)) for i, d in por.items()])
    print(f'  logros: {len(por)}')


# setting/big5/order.xml: las ordenes de entrega (EVENT_ACT_CHECK_ORDER). 訂單類別 del DEFINE: 武器 1, 防具 2,
# 裁縫 3, 工藝 4, 烹飪 5, 免訂單 6; dan 功勳值 (creditos), 經驗值, 金錢 y un 額外獎賞 con 獎賞機率 %.
TIPO_ORDEN = {'武器': 1, '防具': 2, '裁縫': 3, '工藝': 4, '烹飪': 5, '免訂單': 6}


def imp_ordenes(con, db):
    db.execute('create table if not exists ordenes(id integer primary key, tipo integer, item integer, cant integer, '
               'creditos integer, exp integer, oro integer, premio integer, premio_cant integer, premio_pct integer)')
    db.execute('delete from ordenes')
    rows = [(n(d['id']), TIPO_ORDEN.get(d.get('訂單類別'), 0), n(d.get('成品編號')), n(d.get('成品數量'), 1) or 1,
             n(d.get('功勳值')), n(d.get('經驗值')), n(d.get('金錢')), n(d.get('額外獎賞')), n(d.get('獎賞數量'), 1) or 1,
             n(d.get('獎賞機率'))) for d in filas(con, 'order') if d.get('成品編號')]
    db.executemany('insert or replace into ordenes values (?,?,?,?,?,?,?,?,?,?)', rows)
    print(f'  ordenes: {len(rows)}')


# setting/big5/make.xml: las recetas (Crafting, Alt+O). 等級1 = nivel del personaje; 參考掉寶 (旗標 0x1): el
# 物品編號 es una tabla de drop.xml y el producto sale de ahi; 製作數量 por unidad; 成功機率 %; 製作時間 s.
def imp_recetas(con, db):
    db.execute('create table if not exists recetas(id integer primary key, item integer, tipo text, drop_ integer, '
               'cant integer, nivel integer, prob integer, tiempo integer, efecto integer, extra integer, materiales text)')
    db.execute('delete from recetas')
    rows = []
    for d in filas(con, 'make'):
        if not d.get('物品編號'):
            continue
        mats = [(n(d.get(f'原料{k}')), n(d.get(f'數量{k}'), 1) or 1) for k in range(1, 6) if n(d.get(f'原料{k}'))]
        rows.append((n(d['id']), n(d['物品編號']), d.get('分類') or 'Other', 1 if d.get('參考掉寶') == '是' else 0,
                     n(d.get('製作數量'), 1) or 1, n(d.get('等級1')), n(d.get('成功機率'), 100) if d.get('成功機率') else 100,
                     n(d.get('製作時間'), 1) or 1, n(d.get('製作特效')), n(d.get('額外製作')), json.dumps(mats)))
    db.executemany('insert or replace into recetas values (?,?,?,?,?,?,?,?,?,?,?)', rows)
    print(f'  recetas: {len(rows)}')


# setting/big5/material.xml: los recursos (物產) que se recolectan: 開採上限 recolecciones antes de agotarse,
# 重置時間 s para volver, 採集時間 s, 等級限制 (nivel del personaje), 使用技能 (挖礦 / 採藥 / 伐木 / 釣魚) y los
# 原料NN con su peso 機率NN (con 不產機率: nada).
def imp_materiales(con, db):
    db.execute('create table if not exists materiales(id integer primary key, datos text)')
    db.execute('delete from materiales')
    rows = [(n(d['id']), J(d)) for d in filas(con, 'material') if d.get('id')]
    db.executemany('insert or replace into materiales values (?,?)', rows)
    print(f'  materiales: {len(rows)}')


def imp_gremio(con, db):
    """guild_contrib: lo que se dona al gremio (收取物資 x 數量 por unidad, 獲得名聲 de reputacion por unidad)."""
    db.execute('create table if not exists gremio_donaciones(id integer primary key, item integer, cant integer, fama integer)')
    db.execute('delete from gremio_donaciones')
    rows = [(n(d['id']), n(d.get('收取物資')), n(d.get('數量')), n(d.get('獲得名聲'))) for d in filas(con, 'guild_contrib') if d.get('id')]
    db.executemany('insert or replace into gremio_donaciones values (?,?,?,?)', rows)
    print(f'  gremio_donaciones: {len(rows)}')


def imp_mascotas(con, db):
    """pet.xml (cada forma de cada mascota: etapa, tipo, stats con su 上限, 技能1-4, 升階等級 / 升階變化N), petattrib.xml
    (la curva de stats por 寵物類型 y nivel) y pet_array.xml (formaciones)."""
    db.execute('create table if not exists mascotas(id integer primary key, datos text)')
    db.execute('create table if not exists mascota_attrib(tipo integer, nivel integer, datos text, primary key (tipo, nivel))')
    db.execute('delete from mascotas')
    db.execute('delete from mascota_attrib')
    rows = [(n(d['id']), J(d)) for d in filas(con, 'pet') if d.get('id')]
    db.executemany('insert or replace into mascotas values (?,?)', rows)
    attr = [(n(d.get('寵物類型')), n(d.get('level')), J(d)) for d in filas(con, 'petattrib') if d.get('level')]
    db.executemany('insert or replace into mascota_attrib values (?,?,?)', attr)
    print(f'  mascotas: {len(rows)}, curvas: {len(attr)}')


def imp_gemas(con, db):
    """jeweleffect.xml: que estadistica de la gema vale en cada parte (影響武器 / 影響裝備2..9 / 影響盾, x3) y 最低等級 /
    等級上限 del equipo."""
    db.execute('create table if not exists gemas_efecto(id integer primary key, datos text)')
    db.execute('delete from gemas_efecto')
    rows = [(n(d['id']), J(d)) for d in filas(con, 'jeweleffect') if d.get('id')]
    db.executemany('insert or replace into gemas_efecto values (?,?)', rows)
    print(f'  gemas_efecto: {len(rows)}')


def imp_verdes(con, db):
    """adv.xml: el rango (下限 / 上限) de cada atributo verde por parte (原型對應部位) y nivel (怪物等級 5..310)."""
    db.execute('create table if not exists verdes(parte text, nivel integer, datos text, primary key (parte, nivel))')
    db.execute('delete from verdes')
    rows = [(d.get('原型對應部位'), n(d.get('怪物等級')), J(d)) for d in filas(con, 'adv') if d.get('原型對應部位') and d.get('怪物等級')]
    db.executemany('insert or replace into verdes values (?,?,?)', rows)
    print(f'  verdes: {len(rows)}')


def xml_cliente(nombre):
    """Un xml del cliente leido directo del .pak (el corpus fusiona por id y pierde filas de star_client.xml), o de la
    carpeta MAO_XML_DIR / extracted/update22/setting si no hay cliente."""
    for d in (os.environ.get('MAO_XML_DIR'), RAIZ / 'extracted' / 'update22' / 'setting'):
        if d and (pathlib.Path(d) / nombre).exists():
            return (pathlib.Path(d) / nombre).read_text(encoding='utf-8-sig', errors='replace')
    sys.path.insert(0, str(RAIZ / 'game' / 'server'))
    import mao
    return mao.xml(nombre)


def _filas_xml(texto, etiqueta):
    return [dict(re.findall(r'([^\s=]+)="([^"]*)"', m.group(1))) for m in re.finditer(rf'<{etiqueta}\s+([^>]*?)/?>', texto)]


def _defines(texto):
    d = {}
    for m in re.finditer(r'<DEFINE\s+([^>]*?)/?>', texto):
        d.update({k: int(v) for k, v in re.findall(r'([^\s=]+)="(-?\d+)"', m.group(1))})
    return d


def imp_estrellas(con, db):
    """star_client.xml (星牌資訊: los nucleos estelares, 兌換資訊: el canje) y star_serv.xml (等級開啟, 賓果獎勵, 抽獎) del
    sistema de nucleos estelares (ventana 70010). Id del nucleo = rango*10000 + nombre*100 + nivel (FUN_006b7570)."""
    db.execute('create table if not exists estrellas(id integer primary key, datos text)')
    db.execute('create table if not exists estrellas_canje(id integer primary key, grupo integer, datos text)')
    db.execute('create table if not exists estrellas_serv(clave text primary key, datos text)')
    for t in ('estrellas', 'estrellas_canje', 'estrellas_serv'):
        db.execute(f'delete from {t}')
    try:
        cli, srv = xml_cliente('star_client.xml'), xml_cliente('star_serv.xml')
    except (KeyError, OSError, ImportError) as e:
        print(f'  estrellas: sin star_client.xml / star_serv.xml ({e})')
        return
    D = _defines(cli) | _defines(srv)
    cod = lambda r, nm, lv: D.get(r, 0) * 10000 + D.get(nm, 0) * 100 + n(lv)
    filas_c = []
    for d in _filas_xml(cli, '星牌資訊'):
        props = [[D.get(d.get(k), 0), n(d.get(v))] for k, v in (('主能力', '主數值'), ('副能力', '副數值'), ('第三能力', '第三數值'))
                 if d.get(k) and D.get(d.get(k), 99) != 99]
        x = {'fila': n(d.get('編號')), 'rango': D.get(d.get('階級'), 0), 'nombre': D.get(d.get('牌名'), 0), 'nivel': n(d.get('等級')),
             'props': props, 'turn': n(d.get('轉化獲得')), 'upgrade': n(d.get('升級所需'))}
        filas_c.append((cod(d.get('階級'), d.get('牌名'), d.get('等級')), J(x)))
    db.executemany('insert or replace into estrellas values (?,?)', filas_c)
    filas_x = []
    for d in _filas_xml(cli, '兌換資訊'):
        mats = [[cod(d.get(f'材料牌種{i}'), d.get(f'材料牌名{i}'), d.get(f'材料等級{i}')), n(d.get(f'材料數量{i}'))]
                for i in (1, 2) if d.get(f'材料牌名{i}')]
        x = {'producto': cod(d.get('品項牌種'), d.get('品項牌名'), 1), 'materiales': mats}
        filas_x.append((n(d.get('編號')), n(d.get('群組')), J(x)))
    db.executemany('insert or replace into estrellas_canje values (?,?,?)', filas_x)
    serv = {
        'abre': sorted([n(d.get('第幾格')), n(d.get('等級達'))] for d in _filas_xml(srv, '等級開啟')),
        'bingo': sorted([n(d.get('連線數')), D.get(d.get('獎勵物品名稱'), 0), n(d.get('數量'))] for d in _filas_xml(srv, '賓果獎勵')),
        'loterias': {d['id']: {'moneda': D.get(d.get('花費道具'), 0), 'costo': n(d.get('花費數量')), 'sube': n(d.get('上升機率')),
                               'cartas': [[cod(d.get(f'GetCardRank{i}'), d.get(f'GetCardID{i}'), d.get(f'GetCardLv{i}')), n(d.get(f'GetCardProb{i}'))]
                                          for i in range(1, 40) if d.get(f'GetCardID{i}')]}
                     for d in _filas_xml(srv, '抽獎') if d.get('id')},
    }
    db.executemany('insert or replace into estrellas_serv values (?,?)', [(k, json.dumps(v, ensure_ascii=False)) for k, v in serv.items()])
    print(f'  estrellas: {len(filas_c)} nucleos, {len(filas_x)} canjes, {len(serv["loterias"])} loterias')


def imp_preguntas(con, db):
    """Las preguntas de la Cherubian Academy: qaquestion (opcion multiple; la respuesta solo en serv_qaquestion) y
    tfquestion (verdadero / falso; serv_tfquestion: 對 / 錯), y el horario del T/F (server__questioncontrol)."""
    db.execute('create table if not exists preguntas(tipo text, id integer, datos text, primary key (tipo, id))')
    db.execute('create table if not exists preguntas_horario(id integer primary key, datos text)')
    db.execute('delete from preguntas')
    db.execute('delete from preguntas_horario')
    resp = {n(d.get('id')): n(d.get('正確答案')) for d in filas(con, 'serv_qaquestion') if d.get('id')}
    rows = []
    for d in filas(con, 'qaquestion'):
        i = n(d.get('id'))
        if not d.get('題目') or not 1 <= resp.get(i, 0) <= 4:
            continue
        rows.append(('qa', i, J({'q': d['題目'], 'op': [d.get('答案選擇', ''), d.get('答案選擇2', ''), d.get('答案選擇3', ''),
                                                   d.get('答案選擇4', '')], 'resp': resp[i], 'cerrada': d.get('關閉') == '是',
                                 'logro': n(d.get('成就索引'))})))
    tf = {n(d.get('id')): d.get('答案') for d in filas(con, 'serv_tfquestion') if d.get('id')}
    for d in filas(con, 'tfquestion'):
        i = n(d.get('id'))
        if not d.get('題目') or tf.get(i) not in ('對', '錯'):
            continue
        rows.append(('tf', i, J({'q': d['題目'], 'resp': tf[i] == '對', 'cerrada': d.get('關閉') == '是', 'logro': n(d.get('成就索引'))})))
    db.executemany('insert or replace into preguntas values (?,?,?)', rows)
    hs = []
    try:
        for r in con.execute('select datos from "server__questioncontrol"'):
            d = json.loads(r['datos'])
            if d.get('活動編號'):
                hs.append((n(d['活動編號']), J(d)))
    except sqlite3.OperationalError:
        pass
    db.executemany('insert or replace into preguntas_horario values (?,?)', hs)
    print(f"  preguntas: {sum(1 for r in rows if r[0] == 'qa')} opcion multiple, {sum(1 for r in rows if r[0] == 'tf')} T/F, {len(hs)} horarios")


def imp_conjuntos(con, db):
    """itemset.xml (套裝定義檔): las piezas (頭部..飾品2 = ids de item.xml) y los bonos 兩樣..九樣 (ids de item.xml "Set
    effect:"). Del xml del cliente (setting/big5/itemset.xml, etiqueta 套裝 編號 名稱) o, si no esta, del corpus."""
    db.execute('create table if not exists conjuntos(id integer primary key, datos text)')
    db.execute('delete from conjuntos')
    rows = []
    texto = None
    for d in (os.environ.get('MAO_XML_DIR'), RAIZ / 'extracted' / 'update22' / 'setting' / 'big5',
              RAIZ / 'extracted' / 'update22' / 'setting'):
        if d and (pathlib.Path(d) / 'itemset.xml').exists():
            texto = (pathlib.Path(d) / 'itemset.xml').read_text(encoding='utf-8-sig', errors='replace')
            break
    if texto:
        for d in _filas_xml(texto, '套裝'):
            if d.get('編號'):
                d['id'] = d.pop('編號')
                d['name'] = d.pop('名稱', '')
                rows.append((n(d['id']), J(d)))
    else:
        rows = [(n(d['id']), J(d)) for d in filas(con, 'itemset') if d.get('id')]
    db.executemany('insert or replace into conjuntos values (?,?)', rows)
    print(f'  conjuntos: {len(rows)}' + ('' if texto else ' (corpus)'))


def imp_formaciones(con, db):
    """pet_array.xml (__PET_ARRAY): las 30 formaciones de mascotas (位置1..24 = tipo exigido, 第一段 / 第二段法術編號 =
    la magia de la formacion activa / cumplida). Del xml del cliente (setting/big5) o del corpus."""
    db.execute('create table if not exists formaciones(id integer primary key, datos text)')
    db.execute('delete from formaciones')
    texto = None
    for d in (os.environ.get('MAO_XML_DIR'), RAIZ / 'extracted' / 'update22' / 'setting' / 'big5'):
        if d and (pathlib.Path(d) / 'pet_array.xml').exists():
            texto = (pathlib.Path(d) / 'pet_array.xml').read_text(encoding='utf-8-sig', errors='replace')
            break
    rows = []
    if texto:
        for d in _filas_xml(texto, 'pet_array'):
            if d.get('編號'):
                d['id'] = d.pop('編號')
                d['name'] = d.pop('名稱', '')
                d['desc'] = d.pop('說明', '')
                rows.append((n(d['id']), J(d)))
    else:
        rows = [(n(d['id']), J(d)) for d in filas(con, 'pet_array') if d.get('id')]
    db.executemany('insert or replace into formaciones values (?,?)', rows)
    print(f'  formaciones: {len(rows)}' + ('' if texto else ' (corpus)'))


PASOS = [('textos', imp_textos), ('clases', imp_clases), ('items', imp_items), ('monstruos', imp_monstruos),
         ('botin', imp_botin), ('niveles', imp_niveles), ('hechizos', imp_hechizos), ('ramas', imp_ramas), ('quests', imp_quests),
         ('mapas', imp_mapas), ('mundo', imp_mundo), ('portales', imp_portales), ('mall', imp_mall), ('simpleai', imp_simpleai),
         ('doll', imp_doll), ('canjes', imp_canjes), ('logros', imp_logros), ('ordenes', imp_ordenes), ('recetas', imp_recetas), ('materiales', imp_materiales),
         ('gremio', imp_gremio), ('mascotas', imp_mascotas), ('gemas', imp_gemas), ('verdes', imp_verdes), ('estrellas', imp_estrellas), ('preguntas', imp_preguntas), ('conjuntos', imp_conjuntos), ('formaciones', imp_formaciones)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--solo', help='pasos separados por coma: ' + ','.join(p for p, _ in PASOS))
    a = ap.parse_args()
    solo = set(a.solo.split(',')) if a.solo else None
    # SQLite da "disk I/O error" en algunas carpetas montadas: se arma en un temporal
    tmp = pathlib.Path(tempfile.mkdtemp()) / 'content.db'
    if solo and SALIDA.exists():
        shutil.copyfile(SALIDA, tmp)
    nueva = not tmp.exists()
    db = sqlite3.connect(tmp)
    if nueva:
        db.executescript(ESQUEMA)
    con = corpus()
    for nombre, f in PASOS:
        if solo and nombre not in solo:
            continue
        if solo:      # rehacer el paso: se vacian sus tablas
            for t in {'textos': ['textos'], 'mundo': ['mapa_dim', 'mpc_objetos', 'spawns', 'puntos', 'rutas',
                                                      'guiones', 'eventos'], 'portales': ['portales']}.get(nombre, []):
                db.execute(f'delete from {t}')
        print(nombre)
        f(con, db)
        db.commit()
    db.execute("insert or replace into meta values ('importado', ?)", (datetime.datetime.now().isoformat(),))
    db.commit()
    db.close()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tmp, SALIDA)
    print('listo:', SALIDA, f'{SALIDA.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
