"""La capa de textos en ingles: correcciones sobre la traduccion automatica del cliente, sin tocar content.db.

Tres niveles, en este orden:
  1. limpieza automatica de las descripciones (objetos y hechizos): el cliente parte las lineas a ~40 letras a mano
     ("After the wedding\\n, this message..."); aca se unen los cortes blandos y se dejan los que separan frases o
     pasos, y se arreglan espacios dobles y espacios antes de la puntuacion;
  2. el glosario (game/content/traducciones.json, "glosario"): reemplazos que valen en todos los textos (nombres
     inconsistentes como Aicara / Akara / Ekara diamond, "requires dream permission" -> "Requires Dream Authority");
  3. los textos puntuales, por tipo e id: los del archivo (curados, van en el repo) y los del CMS (tabla traducciones de
     cms.db, editables por los GMs; pisan a los del archivo).
Tipos: string, msg (textos del cliente), wnd (ventanas), item / hechizo (nombre, descripcion), mapa, quest (nombre,
intro, paso1..8, npcN / lugarN), monstruo y npc (nombre); "desc" va por texto: {descripcion original: reescrita}
(objetos y hechizos que comparten descripcion).
"""
import json
import pathlib
import re
import sqlite3
import threading

ARCHIVO = pathlib.Path(__file__).resolve().parents[1] / 'content' / 'traducciones.json'
_lock = threading.Lock()
_estado = {'curado': None, 'cms': None, 'glosario': None, 'ruta_cms': None, 'version': 0}


def _cargar_curado():
    try:
        d = json.loads(ARCHIVO.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    glos = []
    for g in d.get('glosario') or []:
        try:
            glos.append((re.compile(g['de'], 0 if g.get('mayusculas') else re.IGNORECASE), g['a']))
        except (re.error, KeyError):
            continue
    _estado['glosario'] = glos
    _estado['curado'] = {k: v for k, v in d.items() if k != 'glosario' and isinstance(v, dict)}


def usar_cms(ruta):
    """La base del CMS (data/cms.db) para las correcciones de los GMs."""
    _estado['ruta_cms'] = str(ruta)
    _estado['cms'] = None


def _cms():
    if _estado['cms'] is None:
        out = {}
        if _estado['ruta_cms']:
            try:
                db = sqlite3.connect(_estado['ruta_cms'])
                db.execute('create table if not exists traducciones(tipo text, id text, campo text, texto text, '
                           'autor text, fecha real, primary key(tipo, id, campo))')
                for tipo, i, campo, texto in db.execute('select tipo, id, campo, texto from traducciones'):
                    out.setdefault(tipo, {}).setdefault(str(i), {})[campo or 'texto'] = texto
                db.close()
            except sqlite3.Error:
                pass
        _estado['cms'] = out
    return _estado['cms']


def recargar():
    """Despues de editar desde el CMS: vuelve a leer y avisa a los caches (version)."""
    with _lock:
        _estado['curado'] = None
        _estado['cms'] = None
        _estado['version'] += 1


def version():
    return _estado['version']


def puntual(tipo, i, campo='texto'):
    """El texto corregido de (tipo, id, campo) o None."""
    with _lock:
        if _estado['curado'] is None:
            _cargar_curado()
        v = (_cms().get(tipo) or {}).get(str(i), {}).get(campo)
        if v is None:
            x = (_estado['curado'].get(tipo) or {}).get(str(i))
            v = x if isinstance(x, str) and campo == 'texto' else (x or {}).get(campo) if isinstance(x, dict) else None
        return v


def glosario(t):
    if not t:
        return t
    with _lock:
        if _estado['curado'] is None:
            _cargar_curado()
        glos = _estado['glosario']
    for rx, a in glos:
        t = rx.sub(a, t)
    return t


_MARCA = re.compile(r'(/c(?:\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})|/s#[0-9a-fA-F]{6}|/i#[0-9a-fA-F]+)')


def desenvolver(t):
    """Une los cortes de linea blandos del cliente (descripciones partidas a ~40 letras)."""
    if not t or '\n' not in t:
        return t
    lineas = t.replace('\r', '').split('\n')
    out = [lineas[0].rstrip()]
    for k, l in enumerate(lineas[1:], 1):
        prev = out[-1]
        s = l.strip()
        if not s:
            out.append('')
            continue
        plano = _MARCA.sub('', prev).rstrip()
        sig = _MARCA.sub('', s)
        ultima = _MARCA.sub('', lineas[k - 1]).strip()
        # un corte del cliente cae a ~40 letras: una linea corta termino a proposito
        corta = len(ultima) < 30 and not (sig[:1].islower() or sig[:1] in ',.;:!?)')
        duro = (not plano or plano[-1] in '.!?:~)]」】>' and (sig[:1].isupper() or sig[:1].isdigit() or sig[:1] in '[(「【<•*-'))
        duro = duro or corta or sig[:1] in '•*' or re.match(r'^(\d+[.)、]|Step \d|Note \d|\(\d)', sig) is not None
        if duro or not prev.strip():
            out.append(s)
        elif sig[:1] in ',.;:!?)':
            out[-1] = prev.rstrip() + s
        else:
            out[-1] = prev.rstrip() + ' ' + s
    t = '\n'.join(out)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r' +([,.;:!?])(?=\s|$)', r'\1', t)
    return t.strip()


def texto(fuente, i, original):
    """string / msg / wnd: el puntual o el original con el glosario."""
    v = puntual(fuente, i)
    return glosario(original) if v is None else v


_CHICAS = {'of', 'the', 'and', 'in', 'on', 'to', 'a', 'an', 'at', 'for', 'with', 'from', 'by', 'or', 'vs'}
_PALABRA = re.compile(r"[A-Za-z]+(?:'[a-z]+)?")


def titulo(t):
    """Los nombres propios en Title Case como los del cliente oficial ("Cave bat" -> "Cave Bat", "Crown Of Storms" ->
    "Crown of Storms"): las palabras cortas van en minuscula salvo al principio o despues de "(", ":", "["."""
    if not t:
        return t
    def f(m):
        w, k = m.group(0), m.start()
        antes = t[:k].rstrip()
        inicio = not antes or antes[-1] in '([:-–]|' or antes.endswith('] ')
        if w.lower() in _CHICAS and not inicio and t[k - 1:k] in (' ',):
            return w.lower()
        if t[m.end():m.end() + 1].isdigit() or any(x.isupper() for x in w[1:]):   # "x2", "iPhone"
            return w
        if w[0].islower() and (k == 0 or t[k - 1] in ' ("[/'):
            return w[0].upper() + w[1:]
        return w
    return _PALABRA.sub(f, t)


_TITULO = {('npc', 'nombre'), ('monstruo', 'nombre'), ('item', 'nombre'), ('mapa', 'nombre'), ('hechizo', 'nombre'),
           ('quest', 'nombre')}


def campo(tipo, i, nombre_campo, original, desc=False):
    v = puntual(tipo, i, nombre_campo)
    if v is not None:
        return v
    if (tipo, nombre_campo) in _TITULO:
        return titulo(glosario(original))
    if desc and original:
        # "desc": descripciones reescritas por texto (muchos objetos comparten la misma), clave = el original tal cual
        v = ((_estado['curado'] or {}).get('desc') or {}).get(original)     # (puntual ya cargo el archivo)
        if v is not None:
            return v
    return glosario(desenvolver(original) if desc else original)


_UI = {}


def ui(d):
    """ui.json (assets.ui) con la capa: los textos de las ventanas (title / tooltext / text de 'textos' y el title de
    'ventanas') pasan por el glosario y por los puntuales 'wnd' (id, campo). Se arma una vez por version."""
    clave = (id(d), version())
    if clave in _UI:
        return _UI[clave]
    import copy
    out = copy.deepcopy(d)
    for i, x in (out.get('textos') or {}).items():
        for k, v in list(x.items()):
            if isinstance(v, str) and v:
                p = puntual('wnd', i, k)
                x[k] = glosario(v) if p is None else p
    for i, x in (out.get('ventanas') or {}).items():
        for k in ('title', 'text', 'tooltext'):
            if isinstance(x.get(k), str) and x[k]:
                p = puntual('wnd', i, k)
                x[k] = glosario(x[k]) if p is None else p
    _UI.clear()
    _UI[clave] = out
    return out


def curados(tipo):
    """Las correcciones de un tipo (traducciones.json y las del CMS encima): {id: {campo: texto}}."""
    with _lock:
        if _estado['curado'] is None:
            _cargar_curado()
        out = {k: dict(v) if isinstance(v, dict) else {'texto': v} for k, v in (_estado['curado'].get(tipo) or {}).items()}
        for k, v in (_cms().get(tipo) or {}).items():
            out.setdefault(str(k), {}).update(v)
    return out
