"""Las formaciones de mascotas (__PET_ARRAY, pet_array.xml). Ver docs/re/notas_mascotas2.md §7.

Se aprenden con un objeto de categoria 陣行 (動態資料1 = id) y se ponen en la casilla 61617 de la matriz 43000 (C->S 0x14a
sub 2). Cada formacion exige un tipo (位置1..24) en algunas de las 24 casillas alrededor del dueño (la rejilla de 5 x 5
sin el centro). Cada mascota sacada tiene un tipo en su casilla (menu 61524, C->S 0x14a sub 4): por defecto el que
exige la formacion activa, o 1 "No form". Estado (FUN_006cdf10): 0 sin formacion o con una exigida vacia, 1 todas
ocupadas pero algun tipo no coincide, 2 cumplida. Del cliente sale todo eso; lo que no dice (h):
  - 第一段法術編號 (magic1) vale sobre las mascotas mientras la formacion esta activa y 第二段法術編號 (magic2) en lugar de
    ella cuando esta cumplida (las dos tienen el mismo 高權位, asi que se pisan);
  - el efecto propio de cada tipo (攻擊型 "own direct damage + pets' attack"...) no tiene numeros en el cliente: no se
    aplica.
"""
import json

TIPOS = {1: '無', 2: '攻擊型', 4: '防禦型', 8: '堅毅型', 0x10: '敏捷型', 0x20: '狂怒型', 0x40: '靈巧型'}
BIT = {v: k for k, v in TIPOS.items()}
PERMANENTE = 10 ** 9


def tabla(c):
    def f():
        try:
            return {r['id']: json.loads(r['datos']) for r in c.q('select id, datos from formaciones')}
        except Exception:
            return {}
    return c._c('formaciones', f)


def indice(pos):
    """Casilla de la rejilla 0..24 (12 = el dueño) -> posicion 1..24 de pet_array."""
    pos = int(pos)
    return None if pos == 12 or not 0 <= pos <= 24 else (pos + 1 if pos < 12 else pos)


def exigido(fo, pos):
    i = indice(pos)
    return BIT.get((fo or {}).get(f'位置{i}')) if i else None


def aprendidas(p):
    return sorted(int(x) for x in p.get('formaciones') or [])


def tipos(p):
    return p.setdefault('form_tipos', {})


def tipo_de(c, p, pos):
    fo = tabla(c).get(int(p.get('formacion') or 0))
    t = tipos(p).get(str(pos))
    return int(t) if t else (exigido(fo, pos) or 1)


def estado(s):
    import mascotas as _ms
    c, p = s.c, s.p
    fo = tabla(c).get(int(p.get('formacion') or 0))
    if not fo:
        return 0
    ocupadas = {getattr(e, 'pos', None) for e in _ms.afuera(s).values() if e is not None and not e.muerto}
    pedidas = [pos for pos in range(25) if exigido(fo, pos)]
    if not pedidas or any(pos not in ocupadas for pos in pedidas):
        return 0
    return 2 if all(tipo_de(c, p, pos) == exigido(fo, pos) for pos in pedidas) else 1


def aplicar(s):
    """Pone la magia que toca en cada mascota sacada y saca la de las demas formaciones."""
    import time
    import mascotas as _ms
    import habilidades as _hab
    c, p = s.c, s.p
    fo = tabla(c).get(int(p.get('formacion') or 0))
    todas = {int(f.get(k) or 0) for f in tabla(c).values() for k in ('第一段法術編號', '第二段法術編號')} - {0}
    st = estado(s) if fo else 0
    hz = int((fo or {}).get('第二段法術編號' if st == 2 else '第一段法術編號') or 0) if fo else 0
    d = c.hechizo_datos(hz) if hz else None
    for e in _ms.afuera(s).values():
        if e is None or e.muerto:
            continue
        cambio = False
        for k, x in list(e.estados.items()):
            if x['hz'] in todas and x['hz'] != hz:
                del e.estados[k]
                cambio = True
        if d:
            clave = _hab._n(d.get('高權位')) or -hz
            if e.estados.get(clave, {}).get('hz') != hz:
                mods = {}
                _hab._mods_de(d, mods)
                e.estados[clave] = {'hz': hz, 'hasta': time.monotonic() + PERMANENTE, 'mods': mods, 'src': s.j, 'bits': set()}
                cambio = True
        if cambio:
            e._avisar_estados()
    mandar(s)


def vista(s):
    c, p = s.c, s.p
    fo = tabla(c).get(int(p.get('formacion') or 0))
    t = tabla(c)
    return {'t': 'formacion', 'activa': int(p.get('formacion') or 0), 'estado': estado(s) if fo else 0,
            'nombre': (fo or {}).get('name', ''), 'icono': int((fo or {}).get('介面圖號') or 0),
            'exige': {pos: exigido(fo, pos) for pos in range(25) if fo and exigido(fo, pos)},
            'tipos': {pos: tipo_de(c, p, pos) for pos in range(25) if pos != 12},
            'aprendidas': [{'id': i, 'nombre': t.get(i, {}).get('name', ''), 'icono': int(t.get(i, {}).get('介面圖號') or 0),
                            'desc': t.get(i, {}).get('desc', '')} for i in aprendidas(p) if i in t]}


def mandar(s):
    s.mandar(vista(s))


def aprender(s, fid):
    """El objeto 陣行 (uso directo, C->S 46 [slot][0][0])."""
    c, p = s.c, s.p
    if int(fid) not in tabla(c):
        return False, 'Nothing happens.'
    if int(fid) in aprendidas(p):
        return False, 'You have already learned this formation.'
    p['formaciones'] = aprendidas(p) + [int(fid)]
    mandar(s)
    return True, f"You learned the pet formation {tabla(c)[int(fid)].get('name', '')}."


def poner(s, fid):
    """C->S 0x14a sub 2 [id] (0 = quitar): los tipos vuelven a los que exige la nueva."""
    p = s.p
    fid = int(fid or 0)
    if fid and fid not in aprendidas(p):
        return
    p['formacion'] = fid
    p['form_tipos'] = {}
    aplicar(s)


def tipo(s, pos, bit):
    """C->S 0x14a sub 4 [pos][bit]: solo con formacion activa y si cambia."""
    p = s.p
    if not p.get('formacion') or int(bit) not in TIPOS or indice(pos) is None:
        return
    tipos(p)[str(int(pos))] = int(bit)
    aplicar(s)
