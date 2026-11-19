"""Fabricacion (Crafting: make.l, ventanas 57000 "Crafting - List of Recipes" y 2800 "Production - Recipe
Information"; lo que hace el exe en re/notas_crafting.md).

- Se abre con Alt+O (o el boton 45000 de la barra de comandos); no hay NPC.
- Las recetas se aprenden usando el objeto 配方 (動態資料1 = id de make.xml): el servidor marca el bit (S->C op 30
  atributo 11). En el tooltip "Has learned" (731) / "(right click to learn)" (3130).
- 等級1 es el nivel del personaje; no hay habilidad ni experiencia de produccion.
- La cola es del cliente: por cada unidad manda 0x36 (receta), espera 製作時間 s (menos el 製作速度 %), el servidor
  gasta los materiales, tira 成功機率 y da 製作數量 del objeto (o una tirada de la tabla de drop.xml si 參考掉寶) y
  contesta op 77 (exito, receta); con 0 "Failed to create item." (386). 0x37 para (op 78: "Crafting items
  interrupted." 388). No se fabrica sentado (2909).
(h) Moverse corta la fabricacion; "The item was successfully crafted." (387) lo dice el servidor.
"""
import json
import random

import items as _items


def receta(c, i):
    def f():
        try:
            return {r['id']: dict(r, materiales=json.loads(r['materiales'] or '[]')) for r in c.q('select * from recetas')}
        except Exception:
            return {}
    return c._c(('recetas',), f).get(int(i))


def todas(c):
    receta(c, 0)
    return c._c(('recetas',), lambda: {})


def aprendidas(p):
    return p.setdefault('recetas', [])


def producto(c, r):
    """El objeto que se ve de la receta (con 參考掉寶: el primero de la tabla con probabilidad)."""
    if not r['drop_']:
        return r['item']
    t = c.botin(r['item'])
    its = [x for x in (t or {}).get('items', []) if x['item'] and x['prob'] > 0]
    return its[0]['item'] if its else 0


def posibles(c, r):
    if not r['drop_']:
        return [(r['item'], r['cant'])]
    t = c.botin(r['item'])
    return [(x['item'], x['cant']) for x in (t or {}).get('items', []) if x['item'] and x['prob'] > 0][:5]


def vista(c, p):
    """Las recetas aprendidas para el arbol 2814 (carpeta = 分類) con lo que da y lo que pide."""
    out = []
    for i in aprendidas(p):
        r = receta(c, i)
        if not r:
            continue
        info = lambda x: _items.info(c, x) or {'id': x, 'nombre': f'Item {x}', 'icono': 0}
        out.append({'id': r['id'], 'tipo': r['tipo'], 'nombre': info(producto(c, r))['nombre'], 'nivel': r['nivel'],
                    'prob': r['prob'], 'tiempo': r['tiempo'],
                    'da': [dict(info(x), cant=n) for x, n in posibles(c, r)],
                    'pide': [dict(info(x), cant=n) for x, n in r['materiales']]})
    return {'t': 'recetas', 'lista': out, 'textos': {k: c.s(k) for k in (381, 382, 383, 384, 385)}}


def aprender(s, rid):
    """Usar un 配方. (ok, mensaje)."""
    r = receta(s.c, rid)
    if not r:
        return False, 'That recipe does not exist.'
    ap = aprendidas(s.p)
    if r['id'] in ap:
        return False, 'You have already learned that recipe.'          # (h) el texto
    ap.append(r['id'])
    s.mandar(vista(s.c, s.p))
    return True, f"You learned the recipe: {(_items.info(s.c, producto(s.c, r)) or {}).get('nombre', '')}."   # (h)


def puede(c, p, r):
    """None o el motivo por el que no se puede una unidad."""
    if r['id'] not in aprendidas(p):
        return 'You have not learned that recipe.'
    if int(p.get('nivel') or 1) < r['nivel']:
        return f"Level {r['nivel']} required."
    for x, n in r['materiales']:
        if _items.cuantos(p, x) < n:
            return 'Not enough materials.'
    return None


def empezar(s, rid):
    """C->S 0x36: una unidad de la receta."""
    c, p = s.c, s.p
    r = receta(c, rid)
    if not r or getattr(s, 'fabricando', None):
        return
    if s.j and s.j.sentado:
        return s.aviso(c.s(2909, defecto='Cannot be crafted while sitting down.'), 'malo')
    motivo = puede(c, p, r)
    if motivo:
        s.mandar({'t': 'fabricado', 'id': r['id'], 'ok': False, 'parar': True})
        return s.aviso(motivo, 'malo')
    vel = max(0, min(90, int((getattr(s.j, 'd', None) or {}).get('vel_fab', 0))))
    seg = max(0.3, r['tiempo'] * (100 - vel) / 100)
    token = object()
    s.fabricando = (r['id'], token)
    s.mandar({'t': 'fabricando', 'id': r['id'], 'ms': int(seg * 1000)})
    s.mundo.programar(seg, lambda: terminar(s, r['id'], token))


def terminar(s, rid, token):
    c, p = s.c, s.p
    if not p or getattr(s, 'fabricando', None) != (rid, token):
        return
    s.fabricando = None
    r = receta(c, rid)
    if puede(c, p, r):
        s.mandar({'t': 'fabricado', 'id': rid, 'ok': False, 'parar': True})
        return s.aviso(puede(c, p, r), 'malo')
    for x, n in r['materiales']:
        _items.quitar(c, p, x, n)
    ok = random.randrange(100) < (r['prob'] or 100)
    if ok:
        if r['drop_']:
            _oro, objs = _items.tirar_botin(c, {'botin': r['item']}, 1.0)
            objs = objs or posibles(c, r)[:1]
        else:
            objs = [(r['item'], r['cant'])]
        if r['extra']:
            objs.append((r['extra'], 1))                   # (h) 額外製作: un objeto mas
        for x, n in objs:
            if _items.agregar(c, p, x, n) < n:
                s._avisar_item(x, n)
        s.aviso(c.s(387, defecto='The item was successfully crafted.'), 'sistema')
        import logros as _logros
        _logros.evento(s, 'fabrica', rid)                  # 針對指定合成編號進行合成
        for x, n in objs:
            _logros.evento(s, 'fabrica_item', x, n)       # 合成出指定編號物品
    else:
        s.aviso(c.s(386, defecto='Failed to create item.'), 'malo')
    s.guardar()
    s.mandar(_items.vista(c, p))
    s.mandar({'t': 'fabricado', 'id': rid, 'ok': ok})


def parar(s, avisar=True):
    if getattr(s, 'fabricando', None):
        s.fabricando = None
        s.mandar({'t': 'fabricado', 'id': 0, 'ok': False, 'parar': True})
        if avisar:
            s.aviso(s.c.s(388, defecto='Crafting items interrupted.'), 'malo')
