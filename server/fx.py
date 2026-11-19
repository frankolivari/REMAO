"""Efectos de magia tal como los arma el cliente original.

El cliente no tiene la composicion de los efectos en ningun xml: la arma un
bytecode, script/magic.so y script/effect.so ("Smart Script", ver
docs/09_NEW_GAME.md). Esos scripts crean objetos por su numero de
Sequence de los .obd de magia (setting/m01.obd, m02, m03, effect.obd) y los
mueven, escalan, desvanecen y atan al lanzador o al blanco. Aca se sirve lo
que el script necesita de cada objeto: sus animaciones ya recortadas por
direccion, con los tiempos, los eventos y la mezcla de color.

Sintaxis de "Sprite = <anim>, ..." en esos .obd (medida sobre m01..m03):
  #N          los cuadros que siguen duran N ticks de 1/60 s
  s036013*    cuadro con direccion: los ultimos k digitos (k = cantidad de
              '*') son la direccion; vienen dibujadas de N a S pasando por el
              oeste (3..7, 05..13, ...) y el este se espeja
  nullshp     cuadro vacio
  !Funcion    llama a esa funcion del script al llegar
  @SP_EVENT_ACT_FADEOUT / _REMOVE   se desvanece / se borra al llegar
  SCROVER     fin de la lista
"""
import json
import re

import assets as A

_ARCHIVOS = ('m01', 'm02', 'm03', 'effect', 'common', 'mapobj', 'npc', 'house', 'smallgame', 'mbao01', 'mbao02')
_DEF = None
MEZCLA = (('SP_ATTRIB_WHITELIGHT', 'lighter'), ('SP_ATTRIB_DARKLIGHT', 'multiply'),
          ('SP_ATTRIB_MIXER', 'screen'))


def definiciones():
    """Sequence -> {nombre, flags, space, carpeta, bias, anims: {nombre: [tokens]}}.
    Los .obd de magia van primero: 101..141 tambien estan en common.obd (mapas
    del mundo) y el script los usa como magia."""
    global _DEF
    if _DEF is None:
        _DEF = {}
        for a in _ARCHIVOS:
            r = f'setting/{a}.obd'
            if not A.existe(r):
                continue
            t = A.leer(r).decode('cp950', errors='replace')
            for blk in t.split('[OBJECT]')[1:]:
                m = re.search(r'Sequence\s*=\s*(\d+)', blk)
                if not m or int(m.group(1)) in _DEF:
                    continue
                g = lambda k: (re.search(k + r'\s*=\s*([^\r\n]*)', blk) or [None, ''])[1].strip()
                anims = {}
                for sp in re.findall(r'Sprite\s*=\s*([^\r\n]*)', blk):
                    partes = [x.strip() for x in sp.split(',')]
                    if partes and partes[0]:
                        anims.setdefault(partes[0].lower(), [x for x in partes[1:] if x])
                bias = []
                for b in re.findall(r'BaseBias\s*=\s*([^\r\n]*)', blk):
                    try:
                        v = [int(x.strip(), 0) for x in b.split(',')[:3]]
                        if len(v) == 3:
                            bias.append(tuple(v))
                    except ValueError:
                        pass
                sp = [int(x) for x in re.findall(r'-?\d+', g('Space'))][:3]
                _DEF[int(m.group(1))] = {'archivo': a, 'nombre': g('Name'), 'flags': g('Flags'),
                                         'space': sp + [0] * (3 - len(sp)),
                                         'carpeta': g('Directory').replace('\\', '/').strip('/').lower(),
                                         'bias': bias, 'anims': anims}
    return _DEF


def info(seq):
    f = A.CACHE / 'fx' / 'info' / f'{int(seq)}.json'
    d = A._json_cache(f)
    if d is not None:
        return d
    d = _info(seq)
    f.parent.mkdir(parents=True, exist_ok=True)
    A.escribir_cache(f, json.dumps(d, ensure_ascii=False))
    return d


def _info(seq):
    d = definiciones().get(int(seq))
    if not d:
        raise KeyError(f'fx {seq}')
    mezcla = next((m for f, m in MEZCLA if f in d['flags']), 'source-over')
    direccional = sorted(k for k, v in d['anims'].items() if any(x.endswith('*') for x in v))
    return {'seq': int(seq), 'nombre': d['nombre'], 'mezcla': mezcla, 'space': d['space'],
            'anims': sorted(d['anims']), 'direccional': direccional, 'flags': d['flags']}


def _direcciones(carpeta, base, k):
    """Direcciones dibujadas de un cuadro 'base' con k digitos de direccion."""
    pre = f'shape/{carpeta}/{base[:-k]}'.lower()
    hay = []
    rx = re.compile(re.escape(pre) + r'(\d{%d})\.shp$' % k)
    for r in A.indice():
        if r.startswith(pre):
            m = rx.match(r)
            if m:
                hay.append(int(m.group(1)))
    return sorted(hay)


def _elegir(hay, a16):
    """(direccion dibujada, espejo) para el angulo a16 (0..15, 0 = este, antihorario)."""
    if len(hay) < 2:
        return (hay[0] if hay else None), False
    n = 2 * (len(hay) - 1)                  # 5 dibujadas -> 8, 9 -> 16
    k = round(a16 * n / 16) % n
    if n // 4 <= k <= 3 * n // 4:
        return hay[0] + (k - n // 4), False
    k = (n // 2 - k) % n
    return hay[0] + (k - n // 4), True


def hoja(seq, anim='wait', a16=12, tintes=None):
    """(png, meta) de una animacion de un objeto de efecto en una direccion.
    meta = {cuadros: [{x, ancho, alto, ancla_x, ancla_y, ticks, vacio}],
            eventos: [{tras, tipo, valor}], espejo, mezcla}."""
    anim = anim.lower()
    a16 = int(a16) % 16
    extra = A._sp.encadenar(*[A._sp.tenir(*t[:3]) for t in tintes or ()])          # r41: el tinte del hechizo
    clave = f'fx/v6/{int(seq)}_{re.sub(r"[^a-z0-9]", "", anim)}_{a16}' + (f'_{A.sufijo_tintes(tintes)}' if extra else '')
    if (A.CACHE / (clave + '.png')).exists() and (A.CACHE / (clave + '.json')).exists():
        return A._cacheado(clave, None)       # ya hecha (sirve sin los .pak)
    d = definiciones().get(int(seq))
    if not d:
        raise KeyError(f'fx {seq}')
    toks = d['anims'].get(anim) or d['anims'].get('wait') or next(iter(d['anims'].values()), [])
    color = A._sp.encadenar(*[A._sp.tenir(*b) for b in d['bias']]) if d['bias'] else None
    color = A._sp.encadenar(color, extra)

    def gen():
        demora, cuadros, eventos, espejo = 6, [], [], False
        vacio = {'ancho': 1, 'alto': 1, 'ancla_x': 0, 'ancla_y': 0, 'rgba': bytearray(4)}
        imgs = []
        for t in toks:
            if t.startswith('#'):
                if t[1:].isdigit():
                    demora = int(t[1:])
                continue
            if t.startswith('!'):
                eventos.append({'tras': len(cuadros) - 1, 'tipo': 'llamar', 'valor': t[1:]})
                continue
            if t.startswith('@'):
                eventos.append({'tras': len(cuadros) - 1, 'tipo': t[1:].replace('SP_EVENT_ACT_', '').lower(), 'valor': ''})
                continue
            if t.upper() in ('SCROVER', 'LOOP', 'ONCE'):
                continue
            if t.lower() == 'nullshp':
                imgs.append(vacio); cuadros.append({'ticks': demora, 'vacio': True})
                continue
            nombre = t
            k = len(t) - len(t.rstrip('*'))
            if k:
                base = t.rstrip('*')
                hay = _direcciones(d['carpeta'], base, k)
                dd, esp = _elegir(hay, a16)
                if dd is not None:
                    nombre = base[:-k] + str(dd).zfill(k)
                    espejo = espejo or esp
                else:
                    nombre = base
            ruta = f'shape/{d["carpeta"]}/{nombre}.shp'.lower()
            try:
                c = A._sp.tlhs(A.leer(ruta), color=color)
            except Exception:
                c = vacio
            imgs.append(c); cuadros.append({'ticks': demora, 'vacio': c is vacio})
        if not imgs:
            imgs, cuadros = [vacio], [{'ticks': 60, 'vacio': True}]
        W, H, img, meta = A._sp.hoja(imgs)
        sg = lambda v: v - (1 << 32) if v >= (1 << 31) else v
        for c, m in zip(cuadros, meta):
            c.update(x=m['x'], ancho=m['ancho'], alto=m['alto'], ancla_x=sg(m['ancla_x']), ancla_y=sg(m['ancla_y']))
        mezcla = next((m for f, m in MEZCLA if f in d['flags']), 'source-over')
        if mezcla == 'multiply':
            # SP_ATTRIB_DARKLIGHT (el circulo y los hechizos de Wraith, 死靈): la
            # luz "negra" RESTA su color. Los dibujos traen fondo negro opaco:
            # con multiply directo quedaba una mancha negra bajo el personaje.
            # Restar c ~ multiplicar por (1 - c): se invierte y se multiplica.
            # r27: por brillo, sin color (el dibujo es verde: invertido teñia el
            # suelo de magenta). Queda una sombra con la forma del circulo.
            img = bytearray(img)
            for i in range(0, len(img), 4):
                if img[i + 3]:
                    v = 255 - min(255, int(1.4 * (0.3 * img[i] + 0.59 * img[i + 1] + 0.11 * img[i + 2])))
                    img[i] = img[i + 1] = img[i + 2] = v
        return A._png_bytes(W, H, img), {'seq': int(seq), 'anim': anim, 'cuadros': cuadros, 'eventos': eventos,
                                         'espejo': espejo, 'mezcla': mezcla}
    return A._cacheado(clave, gen)


def script(nombre):
    """Bytes crudos de script/<nombre>.so (solo magic y effect)."""
    if nombre not in ('magic', 'effect'):
        raise KeyError(nombre)
    f = A.CACHE / 'fx' / f'{nombre}.so'
    if f.exists():
        return f.read_bytes()
    d = A.leer(f'script/{nombre}.so')
    f.parent.mkdir(parents=True, exist_ok=True)
    A.escribir_cache(f, d)
    return d


def precalentar(seqs, log=print):
    """Genera de antemano las hojas de esos objetos (todas sus animaciones; las
    con direccion, en las 16)."""
    n = 0
    for s in seqs:
        try:
            i = info(s)
        except KeyError:
            continue
        for a in i['anims']:
            for a16 in (range(16) if a in i['direccional'] else (0,)):
                try:
                    hoja(s, a, a16); n += 1
                except Exception as e:  # noqa: BLE001
                    log(f'{s} {a} {a16}: {e}')
    return n
