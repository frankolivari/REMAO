"""Recoleccion (物產: minerales, plantas, arboles; material.xml; lo que hace el exe en re/notas_crafting.md).

Los nodos son objetos '物產' del .mpc (3230 en 127 mapas): el cliente no los arma, los crea el servidor (S->C op 18
"OnMatObj": nombre y el dibujo 圖號 / sprite_id). Clic sobre el nodo -> el servidor contesta op 13 accion 9 con la
duracion (採集時間 s, la barra 387 "In Progress"); al terminar sale UNO de los 原料NN por su peso 機率NN (con
不產機率: nada). Cada nodo da 開採上限 veces y vuelve a los 重置時間 s. 等級限制 es el nivel del personaje (h: el
cliente no lo mira). No hay herramientas ni habilidad de recoleccion.
(h) Los textos de "nada" y de nivel; moverse corta la recoleccion.
"""
import json
import random

import items as _items


def material(c, i):
    def f():
        try:
            return {r['id']: json.loads(r['datos']) for r in c.q('select id, datos from materiales')}
        except Exception:
            return {}
    return c._c(('materiales',), f).get(int(i))


def _n(v, por=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return por


def tirada(m):
    """Un objeto de la tabla del material (pesos 機率NN contra la suma + 不產機率) o None."""
    tabla = [(_n(m.get(f'原料{k:02d}')), _n(m.get(f'機率{k:02d}'))) for k in range(1, 17)]
    tabla = [(i, p) for i, p in tabla if i and p > 0]
    total = sum(p for _, p in tabla) + max(0, _n(m.get('不產機率')))
    if total <= 0:
        return None
    r = random.randrange(total)
    for i, p in tabla:
        if r < p:
            return i
        r -= p
    return None


def empezar(s, ent):
    from world import dist
    c, j = s.c, s.j
    m = material(c, ent.mat) or {}
    if getattr(s, 'recolectando', None):
        return
    if dist(j, ent) > 2.6:
        return s.aviso('You are too far away.', 'malo')                      # (h)
    if int(s.p.get('nivel') or 1) < _n(m.get('等級限制')):
        return s.aviso(f"Level {_n(m.get('等級限制'))} required to gather this.", 'malo')   # (h)
    seg = max(1, _n(m.get('採集時間'), 1))
    token = object()
    s.recolectando = (ent, token)
    from world import direccion
    j.dir = direccion(ent.x - j.x, ent.y - j.y)
    j.mapa.difundir({'t': 'trabaja', 'id': j.id, 'ms': seg * 1000, 'dir': j.dir, 'nombre': ent.nombre})
    s.mundo.programar(seg, lambda: terminar(s, ent, token))


def terminar(s, ent, token):
    if getattr(s, 'recolectando', None) != (ent, token) or not s.j:
        return
    s.recolectando = None
    j, c = s.j, s.c
    j.mapa.difundir({'t': 'trabaja_fin', 'id': j.id})
    if ent.mapa is not j.mapa or ent.id not in j.mapa.ents:
        return
    m = material(c, ent.mat) or {}
    item = tirada(m)
    if item:
        if _items.agregar(c, s.p, item, 1) < 1:
            s._avisar_item(item, 1)
            s.mandar(_items.vista(c, s.p))
            s.guardar()
        else:
            s.aviso('Your backpack is full.', 'malo')
    else:
        s.aviso('Nothing was found.', 'malo')                              # (h)
    ent.restantes -= 1
    if ent.restantes <= 0:
        ent.agotar(max(5, _n(m.get('重置時間'), 180)))


def parar(s):
    r = getattr(s, 'recolectando', None)
    if r:
        s.recolectando = None
        if s.j:
            s.j.mapa.difundir({'t': 'trabaja_fin', 'id': s.j.id})
