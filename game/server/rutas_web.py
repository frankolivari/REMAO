"""Las rutas JSON del sitio web, las cuentas y el CMS (cms.py). main.py les pasa lo que no es del juego.

  POST /api/auth/entrar      {usuario, clave, crear?}        -> {token, usuario, gm}
  POST /api/auth/salir
  GET  /api/auth/yo                                          -> {usuario, gm} o 401

  GET  /api/site/estado                                      -> online, cuentas, personajes...
  GET  /api/site/noticias                                    -> las publicadas
  GET  /api/site/ranking?tipo=nivel|riqueza|logros|gremios|dota
  GET  /api/site/eventos                                     -> los eventos con horario: proxima vez, estado, duenios
  GET  /api/site/buscar?tipo=items|monstruos|mapas&q=&pag=
  GET  /api/site/item/<id>                                   -> el objeto + de donde sale (mall, tiendas, monstruos)
  GET  /api/site/monstruo/<id>                               -> el monstruo + lo que tira + donde esta

  GET  /api/cuenta                                           (sesion) los personajes de la cuenta, AG, bonus
  POST /api/cuenta/clave     {actual, nueva}

  /api/cms/...                                               (cuenta GM) ver la tabla de abajo
El token va en  Authorization: Bearer <token>.
"""
import json
import re
import time

import items as _items
import mall as _mall


class Error(Exception):
    def __init__(self, codigo, msg):
        super().__init__(msg)
        self.codigo, self.msg = codigo, msg


def _tok(cab):
    a = cab.get('authorization', '')
    return a[7:].strip() if a.lower().startswith('bearer ') else ''


def _int(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


def manejar(cms, metodo, ruta, q, cuerpo, cab):
    """(codigo, objeto) o None si la ruta no es de aca."""
    if not (ruta.startswith('/api/site/') or ruta.startswith('/api/auth/') or ruta.startswith('/api/cms/')
            or ruta == '/api/cuenta' or ruta.startswith('/api/cuenta/')):
        return None
    try:
        d = json.loads(cuerpo.decode('utf-8')) if cuerpo else {}
        if not isinstance(d, dict):
            d = {}
    except ValueError:
        return 400, {'error': 'bad json'}
    g = lambda k, x='': (q.get(k) or [x])[0]
    try:
        if ruta.startswith('/api/auth/'):
            return _auth(cms, metodo, ruta, d, cab)
        if ruta.startswith('/api/site/'):
            return _sitio(cms, ruta, g)
        usuario = cms.usuario(_tok(cab))
        if not usuario:
            raise Error(401, 'Sign in first.')
        if ruta.startswith('/api/cuenta'):
            return _cuenta(cms, metodo, ruta, d, usuario)
        if not cms.es_gm(usuario):
            raise Error(403, 'This account is not a Game Master.')
        return _cms(cms, metodo, ruta, g, d, usuario)
    except Error as e:
        return e.codigo, {'error': e.msg}
    except (ValueError, KeyError, RuntimeError) as e:
        return 400, {'error': str(e) or 'bad request'}


def _auth(cms, metodo, ruta, d, cab):
    if ruta == '/api/auth/entrar' and metodo == 'POST':
        tok, msg = cms.entrar(str(d.get('usuario') or '').strip(), str(d.get('clave') or ''), bool(d.get('crear')))
        if not tok:
            raise Error(400, msg or 'Could not sign in.')
        u = cms.usuario(tok)
        return 200, {'token': tok, 'usuario': u, 'gm': cms.es_gm(u)}
    if ruta == '/api/auth/salir':
        cms.salir(_tok(cab))
        return 200, {'ok': True}
    if ruta == '/api/auth/yo':
        u = cms.usuario(_tok(cab))
        if not u:
            raise Error(401, 'Not signed in.')
        return 200, {'usuario': u, 'gm': cms.es_gm(u)}
    raise Error(404, 'not found')


def _sitio(cms, ruta, g):
    c = cms.c
    if ruta == '/api/site/estado':
        r = cms.resumen()
        return 200, {k: r[k] for k in ('en_linea', 'cuentas', 'personajes', 'arriba_desde')}
    if ruta == '/api/site/noticias':
        return 200, cms.noticias(n=_int(g('n', '20'), 20))
    if ruta == '/api/site/eventos':
        return 200, eventos(cms)
    if ruta == '/api/site/ranking':
        return 200, cms.ranking(g('tipo', 'nivel'))
    if ruta == '/api/site/buscar':
        return 200, cms.buscar(g('tipo', 'items'), g('q'), _int(g('pag')))
    m = re.fullmatch(r'/api/site/item/(\d+)', ruta)
    if m:
        i = int(m.group(1))
        info = _items.info(c, i)
        if not info or _items.oculto(c, i):
            raise Error(404, 'No such item.')
        return 200, {'item': info, 'fuentes': _fuentes_item(c, i)}
    m = re.fullmatch(r'/api/site/monstruo/(\d+)', ruta)
    if m:
        mo = c.q1('select * from monstruos where id=?', (int(m.group(1)),))
        if not mo:
            raise Error(404, 'No such monster.')
        drops = []
        t = c.botin(mo.get('botin')) if mo.get('botin') else None
        for x in (t or {}).get('items', [])[:40]:
            i = _items.info(c, x['item'])
            if i:
                drops.append({'id': i['id'], 'nombre': i['nombre'], 'icono': i['icono'], 'cant': x['cant']})
        mapas = [dict(r) for r in c.q('select distinct s.mapa, m.nombre from spawns s join mapas m on m.id = s.mapa '
                                      "where s.ref = ? and s.tipo = 'monstruo' limit 20", (mo['id'],))]
        return 200, {'monstruo': {k: mo.get(k) for k in ('id', 'nombre', 'nivel', 'hp', 'atk', 'def', 'matk', 'mdef', 'exp', 'elemento', 'agresivo')},
                     'botin': drops, 'mapas': mapas}
    raise Error(404, 'not found')


def _fuentes_item(c, i):
    """De donde sale un objeto: el mall, las tiendas de NPC y los monstruos que lo tiran."""
    out = {'mall': [], 'tiendas': [], 'monstruos': []}
    for e in _mall.entradas(c).values():
        if e['item'] == i and e['cod'] != _mall.VIDRIERA:
            out['mall'].append({'precio': _mall.precio(e), 'moneda': 'Bonus' if e['cod'] == _mall.BONUS else 'AG', 'cant': e['cant']})
    pat = re.compile(r'\b%d\b' % i)
    for r in c.q('select id, items from tiendas'):
        if pat.search(str(r['items'] or '')):
            out['tiendas'].append({'id': r['id'], 'precio': (_items.info(c, i) or {}).get('precio')})
    pat_item = re.compile(r'"item": %d\b' % i)
    tablas = [r['id'] for r in c.q("select id, items from botin where items like ?", (f'%{i}%',)) if pat_item.search(r['items'] or '')]
    if tablas:
        marcas = ','.join('?' * len(tablas[:200]))
        for r in c.q(f'select id, nombre, nivel from monstruos where botin in ({marcas}) order by nivel limit 30', tablas[:200]):
            out['monstruos'].append(dict(r))
    return out


def _tiene_col(c, t, col):
    return any(x['name'] == col for x in c.q(f'pragma table_info({t})'))


def _cuenta(cms, metodo, ruta, d, usuario):
    pt = cms.mundo.partidas
    if ruta == '/api/cuenta' and metodo == 'GET':
        clases = {x['id']: x['nombre'] for x in cms.c.clases()}
        pjs = [{'nombre': p['nombre'], 'nivel': p.get('nivel'), 'clase': clases.get(p.get('clase'), ''), 'clase_id': p.get('clase', 0),
                'mapa': (cms.c.mapa(p.get('mapa')) or {}).get('nombre') if p.get('mapa') else ''} for p in pt.lista(usuario)]
        return 200, {'usuario': usuario, 'gm': cms.es_gm(usuario), 'ag': pt.ag(usuario), 'bonus': pt.bonus(usuario), 'personajes': pjs}
    if ruta == '/api/cuenta/clave' and metodo == 'POST':
        ok, msg = pt.entrar(usuario, str(d.get('actual') or ''))
        if not ok:
            raise Error(400, 'The current password is wrong.')
        nueva = str(d.get('nueva') or '')
        if len(nueva) < 6:
            raise Error(400, 'The new password needs at least 6 characters.')
        pt.cambiar_clave(usuario, nueva)
        return 200, {'ok': True}
    raise Error(404, 'not found')


def _cms(cms, metodo, ruta, g, d, autor):
    post = metodo == 'POST'
    if ruta == '/api/cms/resumen':
        return 200, cms.resumen()
    if ruta == '/api/cms/tablas':
        return 200, cms.tablas()
    m = re.fullmatch(r'/api/cms/tabla/([a-z_0-9]+)', ruta)
    if m:
        r = cms.filas(m.group(1), g('q'), _int(g('pag')))
        if r is None:
            raise Error(404, 'No such table.')
        return 200, r
    m = re.fullmatch(r'/api/cms/fila/([a-z_0-9]+)', ruta)
    if m and not post:
        r = cms.fila(m.group(1), g('clave'))
        if r is None:
            raise Error(404, 'No such row.')
        return 200, r
    if m and post:
        return 200, {'clave': cms.guardar(m.group(1), d.get('fila'), autor)}
    m = re.fullmatch(r'/api/cms/borrar/([a-z_0-9]+)', ruta)
    if m and post:
        cms.borrar(m.group(1), str(d.get('clave')), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/textos':                    # la capa de textos (traducciones.py): buscar
        return 200, textos(cms, g('tipo', 'item'), g('q'), _int(g('pag')), g('solo') == 'editados')
    if ruta == '/api/cms/texto' and post:            # corregir un texto (None / '' vuelve al de la capa)
        import traducciones as _tr
        tipo, i, campo = str(d.get('tipo') or ''), str(d.get('id') or ''), str(d.get('campo') or 'texto')
        if tipo not in TIPOS_TEXTO or not i:
            raise Error(400, 'Unknown text.')
        t = d.get('texto')
        with cms._lock:
            cms._db.execute('create table if not exists traducciones(tipo text, id text, campo text, texto text, '
                            'autor text, fecha real, primary key(tipo, id, campo))')
            if t is None or str(t) == '':
                cms._db.execute('delete from traducciones where tipo=? and id=? and campo=?', (tipo, i, campo))
            else:
                cms._db.execute('insert or replace into traducciones values (?,?,?,?,?,?)', (tipo, i, campo, str(t)[:8000], autor, time.time()))
        _tr.recargar()
        cms.c._cache.clear()
        cms.auditar(autor, 'text', {'tipo': tipo, 'id': i, 'campo': campo})
        return 200, {'ok': True}
    if ruta == '/api/cms/campos':
        return 200, eventos(cms)
    if ruta == '/api/cms/campo' and post:            # fuerza la fase de un campo de batalla (campo.py)
        import campo as _campo
        mid, fase = _int(d.get('mapa')), str(d.get('fase') or '')
        if mid not in _campo.mapas(cms.c) or fase not in ('inscripcion', 'combate', 'fin'):
            raise Error(400, 'Unknown battlefield or phase.')
        cp = _campo.de(cms.mundo, mid)
        cp.forzado = True
        mins = float(d.get('minutos') or (10 if fase == 'inscripcion' else 60))
        _campo.pasar(cp, None if fase == 'fin' else fase, minutos=max(1, min(600, mins)))
        cms.auditar(autor, 'battlefield', {'mapa': mid, 'fase': fase, 'minutos': mins})
        return 200, {'fase': cp.fase}
    if ruta == '/api/cms/ciudad' and post:           # quien tiene una ciudad de la guerra de ciudades (asedio.py)
        import asedio as _as
        import gremio as _gr
        mid = _int(d.get('mapa'))
        if not _as.es_mapa(mid):
            raise Error(400, 'Not a city war map.')
        nombre = str(d.get('gremio') or '').strip()
        gs = getattr(cms.mundo, 'gremios', None) or _gr.Gremios(cms.mundo.partidas)
        cms.mundo.gremios = gs
        g = gs.por_nombre(nombre) if nombre else None
        if nombre and not g:
            raise Error(404, 'No guild with that name.')
        _as._poner(cms.mundo, mid, 0, g['id'] if g else 0)
        _as._poner(cms.mundo, mid, 1, int(d.get('defensas') or (1 if g else 0)))
        cms.auditar(autor, 'city owner', {'mapa': mid, 'gremio': nombre})
        return 200, {'ok': True}
    if ruta == '/api/cms/reglas':
        return 200, cms.reglas()
    if ruta == '/api/cms/regla' and post:
        cms.poner_regla(str(d.get('k')), d.get('v'), autor, quitar=bool(d.get('quitar')))
        return 200, {'ok': True}
    if ruta == '/api/cms/jugadores':
        return 200, cms.jugadores(g('q'))
    m = re.fullmatch(r'/api/cms/personaje/(\d+)', ruta)
    if m and not post:
        r = cms.personaje(int(m.group(1)))
        if r is None:
            raise Error(404, 'No such character.')
        return 200, r
    if m and post:
        cms.editar_personaje(int(m.group(1)), d.get('cambios'), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/dar' and post:
        cms.dar_item(_int(d.get('pid')), _int(d.get('item')), _int(d.get('cant'), 1), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/saldo' and post:
        cms.sumar_saldo(str(d.get('usuario')), _int(d.get('n')), str(d.get('col') or 'ag'), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/gm' and post:
        cms.poner_gm(str(d.get('usuario')), bool(d.get('gm')), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/en_linea':
        return 200, cms.en_linea()
    if ruta == '/api/cms/anuncio' and post:
        cms.anuncio(d.get('texto'), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/expulsar' and post:
        cms.expulsar(_int(d.get('pid')), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/noticias':
        return 200, cms.noticias(todas=True, n=200)
    if ruta == '/api/cms/noticia' and post:
        cms.guardar_noticia(d, autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/noticia_borrar' and post:
        cms.borrar_noticia(_int(d.get('id')), autor)
        return 200, {'ok': True}
    if ruta == '/api/cms/logs':
        return 200, cms.logs()
    if ruta == '/api/cms/auditoria':
        return 200, cms.auditoria()
    if ruta == '/api/cms/buscar_item':
        return 200, cms.buscar('items', g('q'))
    raise Error(404, 'not found')


def eventos(cms):
    """Los eventos con horario para la portada: el Holy Battlefield y las guerras de ciudades (campo.py / asedio.py) y el
    Verdadero / Falso de la academia (preguntas.py): cuando empiezan la proxima vez, si estan abiertos y quien tiene cada
    ciudad."""
    import time
    import campo as _campo
    import asedio as _as
    import preguntas as _preg
    c, mundo = cms.c, cms.mundo
    ahora = time.time()

    def proxima(dia, hm):
        """La proxima vez (epoch) que es ese dia de la semana (0 domingo) a esa hora."""
        lt = time.localtime(ahora)
        base = time.mktime(lt[:3] + (0, 0, 0) + lt[6:])
        h, m = (int(x) for x in str(hm).split(':'))
        for k in range(0, 8):
            t = base + k * 86400 + h * 3600 + m * 60
            if (time.localtime(t).tm_wday + 1) % 7 == int(dia) and t > ahora - 1:
                return t
        return None
    out = []
    hor = c.regla('campo_horarios') or {}
    for mid, filas in sorted(hor.items(), key=lambda x: int(x[0])):
        mid = int(mid)
        cp = getattr(mundo, 'campos', {}).get(mid)
        prox = sorted(filter(None, (proxima(d, ini) for d, ins, ini, fin in filas)))
        e = {'mapa': mid, 'nombre': (c.mapa(mid) or {}).get('nombre', ''), 'tipo': 'asedio' if _as.es_mapa(mid) else 'campo',
             'horario': [{'dia': d, 'inscripcion': ins, 'empieza': ini, 'termina': fin} for d, ins, ini, fin in filas],
             'proxima': prox[0] if prox else None, 'fase': cp.fase if cp else None, 'hasta': cp.hasta if cp and cp.fase else None}
        if _as.es_mapa(mid):
            d = _as.dueno(mundo, mid)
            e['ciudad'] = _as._nombre_ciudad(c, mid)
            e['dueno'] = _as._nombre_gremio(mundo, d) if d else ''
            e['defensas'] = _as.defensas(mundo, mid)
        out.append(e)
    tf = []
    for h in _preg.horarios(c) or []:
        try:
            dia = int(h.get('星期幾舉辦'))
            hm = f"{int(h.get('幾點開始報名')):02d}:{int(h.get('幾分開始報名')):02d}"
        except (TypeError, ValueError):
            continue
        tf.append({'dia': dia, 'inscripcion': hm, 'proxima': proxima(dia, hm)})
    if tf:
        out.append({'tipo': 'academia', 'nombre': 'True or False', 'horario': tf,
                    'proxima': min(x['proxima'] for x in tf if x['proxima']) if any(x['proxima'] for x in tf) else None})
    return {'ahora': ahora, 'eventos': out}



# ---------------------------------------------------------------- la capa de textos (traducciones.py)
TIPOS_TEXTO = {
    'item': ('items', ('nombre', 'descripcion')), 'hechizo': ('hechizos', ('nombre', 'descripcion')),
    'mapa': ('mapas', ('nombre',)), 'quest': ('quests', ('nombre',)), 'string': ('textos', ('texto',)),
    'msg': ('textos', ('texto',)), 'wnd': (None, ('title', 'tooltext', 'text')),
    'monstruo': ('monstruos', ('nombre',)), 'npc': ('npcs', ('nombre',)),
}


def textos(cms, tipo, q='', pag=0, solo_editados=False):
    """Las filas de un tipo con el original, lo que se ve (capa) y la correccion del CMS, 50 por pagina."""
    import traducciones as _tr
    import html as _html
    c = cms.c
    if tipo not in TIPOS_TEXTO:
        raise Error(400, 'Unknown text type.')
    q = str(q or '').strip().lower()
    editados = (_tr._cms().get(tipo) or {})
    filas = []
    if tipo == 'wnd':
        import assets
        d = assets.ui() or {}
        for i, x in (d.get('textos') or {}).items():
            for k in ('title', 'tooltext', 'text'):
                if isinstance(x.get(k), str) and x[k]:
                    filas.append((i, k, x[k]))
    elif tipo in ('string', 'msg'):
        for r in c.q('select id, texto from textos where fuente=?', (tipo,)):
            filas.append((str(r['id']), 'texto', _html.unescape((r['texto'] or '').replace('\\n', '\n'))))
    else:
        tabla, campos = TIPOS_TEXTO[tipo]
        for r in c.q(f'select id, {", ".join(campos)} from {tabla}'):
            for k in campos:
                if r.get(k):
                    filas.append((str(r['id']), k, r[k]))
    out = []
    for i, k, orig in filas:
        ed = (editados.get(i) or {}).get(k)
        if solo_editados and ed is None:
            continue
        if q and q not in str(orig).lower() and q != i and (ed is None or q not in ed.lower()):
            continue
        out.append((i, k, orig, ed))
    total = len(out)
    out = out[pag * 50:(pag + 1) * 50]
    res = []
    for i, k, orig, ed in out:
        if tipo in ('string', 'msg'):
            visto = _tr.texto(tipo, i, orig)
        elif tipo == 'wnd':
            p = _tr.puntual('wnd', i, k)
            visto = _tr.glosario(orig) if p is None else p
        else:
            visto = _tr.campo(tipo, i, 'nombre' if k == 'nombre' else k, orig, desc=(k == 'descripcion'))
        res.append({'id': i, 'campo': k, 'original': orig, 'visto': visto, 'cms': ed})
    return {'total': total, 'pag': pag, 'filas': res}
