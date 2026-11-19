"""Decodifica de antemano los graficos de unos mapas (y lo que el cliente pide
en ellos) a la cache de REMAO. Sirve para:
  - que la primera entrada a un mapa no espere a que se decodifique todo;
  - armar una copia de la cache para probar el juego en otra maquina sin el
    cliente (--empaquetar salida.tgz).

    python3 game/tests/precalentar.py 1 2 5 6
    python3 game/tests/precalentar.py 1 2 --empaquetar /tmp/cache_mao.tgz
"""
import argparse
import json
import os
import pathlib
import sqlite3
import sys
import tarfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
import mao  # noqa: E402
import doll  # noqa: E402

A = mao.A
ACC_PJ = ['wait', 'hwait', 'wait2', 'run1', 'hrun1', 'att1_l1', 'att1_l2', 'att1_l3', 'att1_l4', 'att1_m1', 'att1_m2',
          'att2_h1', 'att2_h2', 'sht1', 'sht2', 'hurt', 'dead', 'sit', 'rage']


def sprite_todo(sid, acciones=None, tintes=None, n=[0]):
    acc = A.sprites().get(int(sid)) or {}
    for a in (acciones or acc):
        if a in acc:
            try:
                A.hoja_sprite(int(sid), a, tintes)
                n[0] += 1
            except Exception as e:
                print('  sprite', sid, a, e)
    return n[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mapas', nargs='*', type=int, default=[1, 2])
    ap.add_argument('--empaquetar')
    ap.add_argument('--contenido', default=os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db'))
    a = ap.parse_args()
    t0 = time.time()
    db = sqlite3.connect(f'file:{a.contenido}?mode=ro', uri=True)
    A.indice()
    A.mascaras_png()
    cd = doll.chardef(A)
    for i in list(range(1, 60)):
        for f in ('c%02d_1' % i, 'c%02d_2' % i):
            try:
                A.imagen_shp(f'shape/cursor/{f}.shp')
            except Exception:
                pass
    for k in range(1, 23):
        try:
            A.imagen_shp(f'shape/font/w016_{k:02d}.shp')
        except Exception:
            pass
    for e in (47,):
        for k in range(1, 6):
            try:
                A.imagen_shp(f'shape/emot/em{e:03d}_{k}.shp')
            except Exception:
                pass
    # personajes: cuerpos, peinados con su color por defecto y con cada color en wait/run
    for g in ('b', 'g'):
        sprite_todo(cd['cuerpo'][g], ACC_PJ)
        for k, pelo in enumerate(cd['pelo'][g]):
            sprite_todo(pelo, ACC_PJ if k < 3 else ['wait', 'run1'], None)
    for k, b in enumerate(cd['color_pelo']):
        t = [tuple(b)] if (b[0] or b[1]) else []
        for g in ('b', 'g'):
            for pelo in cd['pelo'][g][:4]:
                sprite_todo(pelo, ACC_PJ if k < 6 else ['wait'], t)
    # la ropa y el arma de principiante (session.ROPA_INICIAL / KIT_INICIAL) y algo de equipo
    spr = A.sprites()
    for (look,) in db.execute("select apariencia from items where id in (16, 17, 18, 19, 20, 26, 27, 28, 2, 100, 500)"):
        for sid in (200000 + look, 300000 + look, 220000 + look):
            if sid in spr:
                sprite_todo(sid, ACC_PJ)
    # iconos de lo que venden las tiendas de esos mapas y del kit inicial
    iconos = set(r[0] for r in db.execute('select icono from items where id in (1002, 1012, 1001, 1011, 2, 100)'))
    for (its,) in db.execute('select items from tiendas'):
        for i in json.loads(its)[:60]:
            r = db.execute('select icono from items where id=?', (i,)).fetchone()
            if r:
                iconos.add(r[0])
    for i in iconos:
        try:
            A.icono_png(i)
        except Exception:
            pass
    # iconos de habilidades de las 6 clases base (ventana K y barra) y de sus pestanas
    import content
    import habilidades
    c = content.Contenido(a.contenido)
    ic = {r['icono'] for r in c.ramas().values() if r.get('icono')}
    for g in habilidades.indice(c)['grupos'].values():     # todas las lineas: ventana, 2nd Job y secretos
        ic |= {n['icono'] for n in g['niveles'].values() if n['icono']}
    for i in ic:
        try:
            A.icono_skill_png(i)
        except Exception:
            pass
    print('iconos de habilidades', len(ic), flush=True)
    # los efectos (特效編號) de las habilidades con las que arranca cada clase
    efs = set()
    for k in (1, 2, 3, 4, 13, 16):
        for g in habilidades.iniciales(c, k):
            for n in habilidades.grupo(c, g)['niveles'].values():
                h = c.hechizo(n['id']) or {}
                if h.get('efecto'):
                    efs.add(h['efecto'])
    for n in efs:
        try:
            A.efecto_png(n)
        except Exception as e:
            print('  efecto', n, e)
    print('efectos', len(efs), flush=True)
    # lo que dibujan las invocaciones (召喚型: el monstruo de 動態參數1) y las
    # transformaciones (變身型: el sprite de 動態參數1), y sus efectos
    otros = set()
    ids = {n['id'] for g in habilidades.indice(c)['grupos'].values() for n in g['niveles'].values()}
    for hz in ids:
        d = c.hechizo_datos(hz) or {}
        p1 = int(d.get('動態參數1') or 0)
        if not p1:
            continue
        if d.get('召喚型') == '是':
            r = db.execute('select sprite from monstruos where id=?', (p1,)).fetchone()
            if r and r[0]:
                otros.add(int(r[0]))
        elif d.get('變身型') == '是':
            otros.add(p1)
        if str(d.get('公式')) == '43':           # las posturas del Fighter: sus iconos de buff
            for k in ('動態參數1', '動態參數2'):
                h2 = c.hechizo(int(d.get(k) or 0)) or {}
                if h2.get('icono'):
                    try:
                        A.icono_skill_png(h2['icono'])
                    except Exception:
                        pass
    for sid in otros:
        sprite_todo(sid)
    print('invocaciones y transformaciones', len(otros), flush=True)
    # las cifras del juego (shape/font: a00..a99, c/d/e/f/g/h/i), el contador de las etapas
    # (shape/combo) y los carteles (shape/comm/w056 新GO)
    n = 0
    for r in A.indice():
        if r.startswith(('shape/font/', 'shape/combo/', 'shape/comm/w056')) and r.endswith('.shp'):
            try:
                A.imagen_shp(r)
                n += 1
            except Exception:
                pass
    print('cifras y carteles', n, flush=True)
    for st in a.mapas:
        print('mapa', st, flush=True)
        try:
            A.info_mapa(st)
            A.fondo_mapa(st)
        except Exception as e:
            print('  sin radar', e)
        suelo = A.suelo_mapa(st)
        A.banderas_mapa(st)
        import struct
        pinceles = set(struct.unpack(f'<{len(suelo) // 2}H', suelo))
        for p in pinceles:
            try:
                A.pincel_png(p)
            except Exception as e:
                print('  pincel', p, e)
        obs = A.objetos_mapa(st)
        for seq in {o[0] for o in obs['objetos']}:
            try:
                A.objeto_png(seq)
            except Exception as e:
                print('  objeto', seq, e)
        for tipo, ref, spr, datos in db.execute('select tipo, ref, sprite, datos from spawns where mapa=?', (st,)):
            sprite_todo(spr)
            if tipo == 'npc':
                d = json.loads(datos or '{}')
                if d.get('sprite_npc'):
                    sprite_todo(d['sprite_npc'])
        print(f'  listo ({time.time() - t0:.0f} s)', flush=True)
    if a.empaquetar:
        base = A.CACHE
        with tarfile.open(a.empaquetar, 'w:gz') as tf:
            tf.add(base, arcname='mao_cache')
        print('empaquetado', a.empaquetar, os.path.getsize(a.empaquetar) // 1024, 'KB')


if __name__ == '__main__':
    main()
