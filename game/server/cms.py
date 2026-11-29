"""El CMS (panel de administracion en /cms) y lo que el sitio web (/, /news, /rankings, /database, /account) lee.

Todo lo que se cambia queda en <datos>/cms.db:
  cambios     cada edicion de una tabla de content.db (fila entera en JSON, o null = borrada). content.db se
              regenera desde el cliente (game/content/import_mao.py): al arrancar se vuelven a aplicar todas, en
              orden, asi una edicion sobrevive a la importacion
  noticias    las del sitio (markdown)
  auditoria   quien hizo que y cuando
Las reglas (REGLAS de content.py, las (h)) se guardan en <datos>/reglas.json, que Contenido ya lee al arrancar.
Las cuentas, personajes, AG y GM estan en saves.db (saves.py).

Los permisos: el sitio es publico; /api/cuenta/* pide sesion; /api/cms/* pide una cuenta GM (cuentas.gm = 1). La
primera cuenta GM se marca con  python3 game/server/cms.py gm <usuario>  (o MAO_DEBUG da GM a todos en local).
"""
import collections
import json
import logging
import pathlib
import re
import secrets
import sqlite3
import sys
import threading
import time

import items as _items

log = logging.getLogger('cms')

ESQUEMA = """
create table if not exists cambios(id integer primary key autoincrement, tabla text, clave text, datos text, fecha real, autor text);
create table if not exists noticias(id integer primary key autoincrement, titulo text, cuerpo text, etiqueta text,
    fecha real, autor text, publicada integer default 1);
create table if not exists auditoria(id integer primary key autoincrement, fecha real, autor text, accion text, detalle text);
"""
# las tablas de content.db que no se editan a mano (indices, datos derivados enormes)
NO_EDITABLES = {'sqlite_sequence', 'meta'}
NOMBRE_TABLA = re.compile(r'^[a-z_][a-z0-9_]*$')
POR_PAGINA = 50


# ---------------------------------------------------------------- un registro en memoria para la pestaña Logs
class _Anillo(logging.Handler):
    def __init__(self, n=400):
        super().__init__()
        self.lineas = collections.deque(maxlen=n)

    def emit(self, r):
        try:
            self.lineas.append({'t': r.created, 'nivel': r.levelname, 'de': r.name, 'msg': self.format(r)})
        except Exception:
            pass


ANILLO = _Anillo()
ANILLO.setFormatter(logging.Formatter('%(message)s'))
logging.getLogger().addHandler(ANILLO)


class CMS:
    def __init__(self, mundo, datos):
        self.mundo, self.c = mundo, mundo.c
        self.dir = pathlib.Path(datos)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.dir / 'cms.db', check_same_thread=False, isolation_level=None)
        self._db.execute('pragma journal_mode=wal')
        self._db.executescript(ESQUEMA)
        import traducciones as _tr                  # las correcciones de textos de los GMs (tabla traducciones)
        _tr.usar_cms(self.dir / 'cms.db')
        self._lock = threading.Lock()
        self.sesiones = {}                       # token -> (usuario, vence)
        self.inicio = time.time()
        # content.db para escribir (Contenido la abre de solo lectura)
        try:
            self._cont = sqlite3.connect(str(self.c.ruta), check_same_thread=False, isolation_level=None)
            self._cont.row_factory = sqlite3.Row
            self._cont.execute('pragma busy_timeout=5000')
        except sqlite3.Error:
            self._cont = None
        self._reaplicar()

    def _q(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def auditar(self, autor, accion, detalle=''):
        self._q('insert into auditoria(fecha, autor, accion, detalle) values (?,?,?,?)',
                (time.time(), autor, accion, json.dumps(detalle, ensure_ascii=False) if not isinstance(detalle, str) else detalle))

    # ------------------------------------------------------------ sesiones (sitio y CMS)
    def entrar(self, usuario, clave, crear=False):
        ok, msg = self.mundo.partidas.entrar(usuario, clave, crear=crear)
        if not ok:
            return None, msg
        tok = secrets.token_urlsafe(24)
        self.sesiones[tok] = (str(usuario).strip().lower(), time.time() + 7 * 86400)
        return tok, ''

    def usuario(self, tok):
        x = self.sesiones.get(tok or '')
        if not x or x[1] < time.time():
            self.sesiones.pop(tok or '', None)
            return None
        return x[0]

    def es_gm(self, usuario):
        return bool(usuario) and (self.mundo.partidas.es_gm(usuario) or bool(getattr(self.mundo, 'debug', False)))

    def salir(self, tok):
        self.sesiones.pop(tok or '', None)

    # ------------------------------------------------------------ tablas de content.db
    def _pk(self, tabla):
        cols = self._cols(tabla)
        pk = [c['name'] for c in sorted(cols, key=lambda c: c['pk']) if c['pk']]
        return pk or ['rowid']

    def _cols(self, tabla):
        return self.c._c(('cms_cols', tabla), lambda: [dict(r) for r in self.c.q(f'pragma table_info({tabla})')])

    def tablas(self):
        out = []
        for r in self.c.q("select name from sqlite_master where type='table' order by name"):
            t = r['name']
            if t in NO_EDITABLES:
                continue
            n = self.c.q1(f'select count(*) n from {t}')['n']
            out.append({'nombre': t, 'filas': n, 'columnas': [c['name'] for c in self._cols(t)], 'clave': self._pk(t),
                        'editadas': self._q('select count(distinct clave) from cambios where tabla=?', (t,))[0][0]})
        return out

    def _tabla_ok(self, t):
        return bool(NOMBRE_TABLA.match(t or '')) and t not in NO_EDITABLES and any(
            r['name'] == t for r in self.c.q("select name from sqlite_master where type='table'"))

    def filas(self, tabla, q='', pagina=0):
        if not self._tabla_ok(tabla):
            return None
        cols = [c['name'] for c in self._cols(tabla)]
        pk = self._pk(tabla)
        sel = ('rowid as _rowid, ' if pk == ['rowid'] else '') + ', '.join(cols)
        donde, args = '', []
        q = (q or '').strip()
        if q:
            if q.isdigit() and pk != ['rowid']:
                donde = f'where {pk[0]} = ?'
                args = [int(q)]
            else:
                textos = [c['name'] for c in self._cols(tabla) if (c['type'] or '').upper() in ('TEXT', '')][:8]
                if textos:
                    donde = 'where ' + ' or '.join(f'{c} like ?' for c in textos)
                    args = [f'%{q}%'] * len(textos)
        n = self.c.q1(f'select count(*) n from {tabla} {donde}', args)['n']
        orden = ', '.join(pk)
        filas = self.c.q(f'select {sel} from {tabla} {donde} order by {orden} limit ? offset ?',
                         args + [POR_PAGINA, max(0, int(pagina)) * POR_PAGINA])
        editadas = {r[0] for r in self._q('select distinct clave from cambios where tabla=?', (tabla,))}
        if 'item' in cols:                          # las tablas que apuntan a un objeto (mall...): su nombre al lado
            cols = cols[:cols.index('item') + 1] + ['item_nombre'] + cols[cols.index('item') + 1:]
            for f in filas:
                f['item_nombre'] = (self.c.item(f['item']) or {}).get('nombre', '') if f.get('item') else ''
        for f in filas:
            f['_clave'] = self._clave_de(pk, f)
            f['_editada'] = f['_clave'] in editadas
            for k, v in list(f.items()):
                if isinstance(v, bytes):
                    f[k] = f'<{len(v)} bytes>'
                elif isinstance(v, str) and len(v) > 300:
                    f[k] = v[:300] + '…'
        return {'tabla': tabla, 'columnas': cols, 'clave': pk, 'total': n, 'pagina': int(pagina), 'por_pagina': POR_PAGINA,
                'filas': filas}

    @staticmethod
    def _clave_de(pk, fila):
        return json.dumps([fila.get('_rowid' if k == 'rowid' else k) for k in pk])

    def fila(self, tabla, clave):
        if not self._tabla_ok(tabla):
            return None
        pk = self._pk(tabla)
        vals = json.loads(clave)
        sel = ('rowid as _rowid, ' if pk == ['rowid'] else '') + '*'
        f = self.c.q1(f'select {sel} from {tabla} where ' + ' and '.join(f'{k}=?' for k in pk), vals)
        if not f:
            return None
        for k, v in list(f.items()):
            if isinstance(v, bytes):
                f[k] = None
        cols = self._cols(tabla)
        hist = [{'fecha': r[0], 'autor': r[1]} for r in self._q(
            'select fecha, autor from cambios where tabla=? and clave=? order by id desc limit 10', (tabla, clave))]
        return {'tabla': tabla, 'clave': pk, 'fila': f, 'columnas': cols, 'historial': hist}

    def _escribir(self, tabla, fila, borrar_clave=None):
        if self._cont is None:
            raise RuntimeError('content.db is read-only on this server')
        pk = self._pk(tabla)
        if borrar_clave is not None:
            self._cont.execute(f'delete from {tabla} where ' + ' and '.join(f'{k}=?' for k in pk), json.loads(borrar_clave))
        else:
            cols = [c['name'] for c in self._cols(tabla) if c['name'] in fila]
            self._cont.execute(f'insert or replace into {tabla} ({", ".join(cols)}) values ({", ".join("?" * len(cols))})',
                               [fila[c] for c in cols])
        self.c._cache.clear()

    def guardar(self, tabla, fila, autor):
        """Guarda (inserta o reemplaza) una fila entera. Devuelve su clave."""
        if not self._tabla_ok(tabla) or not isinstance(fila, dict):
            raise ValueError('bad table or row')
        pk = self._pk(tabla)
        if pk == ['rowid']:
            raise ValueError('this table has no primary key and cannot be edited row by row')
        cols = {c['name']: (c['type'] or '').upper() for c in self._cols(tabla)}
        limpia = {}
        for k, v in fila.items():
            if k not in cols:
                continue
            if isinstance(v, (dict, list)):
                v = json.dumps(v, ensure_ascii=False)
            if cols[k] in ('INTEGER', 'INT', 'REAL', 'FLOAT') and v == '':
                v = None
            elif cols[k] in ('INTEGER', 'INT') and v is not None:
                v = int(float(v))
            elif cols[k] in ('REAL', 'FLOAT') and v is not None:
                v = float(v)
            limpia[k] = v
        if any(limpia.get(k) in (None, '') for k in pk):
            raise ValueError('missing key: ' + ', '.join(pk))
        self._escribir(tabla, limpia)
        clave = self._clave_de(pk, limpia)
        self._q('insert into cambios(tabla, clave, datos, fecha, autor) values (?,?,?,?,?)',
                (tabla, clave, json.dumps(limpia, ensure_ascii=False), time.time(), autor))
        self.auditar(autor, 'edit', {'tabla': tabla, 'clave': clave})
        return clave

    def borrar(self, tabla, clave, autor):
        if not self._tabla_ok(tabla):
            raise ValueError('bad table')
        self._escribir(tabla, None, borrar_clave=clave)
        self._q('insert into cambios(tabla, clave, datos, fecha, autor) values (?,?,?,?,?)',
                (tabla, clave, None, time.time(), autor))
        self.auditar(autor, 'delete', {'tabla': tabla, 'clave': clave})

    def _reaplicar(self):
        """Las ediciones guardadas, otra vez sobre content.db (por si se regenero). Idempotente."""
        if self._cont is None:
            return
        ultimas = {}
        for tabla, clave, datos in self._q('select tabla, clave, datos from cambios order by id'):
            ultimas[(tabla, clave)] = datos
        n = 0
        for (tabla, clave), datos in ultimas.items():
            try:
                if not self._tabla_ok(tabla):
                    continue
                self._escribir(tabla, json.loads(datos) if datos else None, borrar_clave=None if datos else clave)
                n += 1
            except (sqlite3.Error, ValueError) as e:
                log.warning('cms: no se pudo reaplicar %s %s: %s', tabla, clave, e)
        if n:
            log.info('cms: %d ediciones aplicadas sobre content.db', n)

    # ------------------------------------------------------------ reglas
    def reglas(self):
        import content
        f = self.dir / 'reglas.json'
        propias = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        notas = self._notas_reglas()
        out = []
        for k, v in sorted(self.c.reglas.items()):
            out.append({'k': k, 'v': v, 'defecto': content.REGLAS.get(k), 'cambiada': k in propias, 'nota': notas.get(k, '')})
        return out

    @staticmethod
    def _notas_reglas():
        """El comentario que acompana a cada regla en content.py (lo que es y de donde sale)."""
        src = (pathlib.Path(__file__).parent / 'content.py').read_text(encoding='utf-8')
        cuerpo = src[src.index('REGLAS = {'):src.index('\n}\n', src.index('REGLAS = {'))]
        notas, previa = {}, []
        for linea in cuerpo.splitlines()[1:]:
            t = linea.strip()
            if t.startswith('#'):
                previa.append(t.lstrip('# '))
                continue
            claves = re.findall(r"'([a-z0-9_]+)':", t)
            com = t.split('#', 1)[1].strip() if '#' in t else ''
            for k in claves:
                notas[k] = com or ' '.join(previa)
            if claves:
                previa = []
        return notas

    def poner_regla(self, k, v, autor, quitar=False):
        import content
        if k not in content.REGLAS:
            raise ValueError('unknown rule')
        f = self.dir / 'reglas.json'
        propias = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        if quitar:
            propias.pop(k, None)
            self.c.reglas[k] = content.REGLAS[k]
        else:
            d = content.REGLAS[k]
            if isinstance(d, bool):
                v = bool(v)
            elif isinstance(d, int) and not isinstance(v, bool):
                v = int(float(v))
            elif isinstance(d, float):
                v = float(v)
            elif isinstance(d, (list, dict)) and isinstance(v, str):
                v = json.loads(v)
            propias[k] = v
            self.c.reglas[k] = v
        f.write_text(json.dumps(propias, ensure_ascii=False, indent=1), encoding='utf-8')
        self.c._cache.clear()
        self.auditar(autor, 'rule', {'k': k, 'v': None if quitar else v})

    # ------------------------------------------------------------ jugadores
    def _sesion_de(self, pid):
        for j in self.mundo.jugadores():
            s = j.sesion
            if s.p and s.p.get('id') == int(pid):
                return s
        return None

    def jugadores(self, q=''):
        pt = self.mundo.partidas
        en_linea = {j.sesion.p.get('id') for j in self.mundo.jugadores() if j.sesion.p}
        q = (q or '').strip()
        filas = pt._q('select c.usuario, c.creada, c.gm, c.ag, c.bonus, p.id, p.nombre, p.datos, p.actualizado from cuentas c '
                      'left join personajes p on p.usuario = c.usuario '
                      + ('where c.usuario like ? or p.nombre like ? ' if q else '') + 'order by c.creada desc limit 300',
                      (f'%{q}%', f'%{q}%') if q else ())
        cuentas = {}
        for u, creada, gm, ag, bonus, pid, nombre, datos, act in filas:
            x = cuentas.setdefault(u, {'usuario': u, 'creada': creada, 'gm': bool(gm), 'ag': ag or 0, 'bonus': bonus or 0, 'pjs': []})
            if pid:
                d = json.loads(datos)
                x['pjs'].append({'id': pid, 'nombre': nombre, 'nivel': d.get('nivel'), 'clase': d.get('clase'),
                                 'oro': d.get('oro'), 'mapa': d.get('mapa'), 'visto': act, 'en_linea': pid in en_linea})
        return list(cuentas.values())

    def personaje(self, pid):
        s = self._sesion_de(pid)
        if s:
            p = s.p
        else:
            r = self.mundo.partidas._q('select usuario, datos from personajes where id=?', (int(pid),))
            if not r:
                return None
            p = dict(json.loads(r[0][1]), id=int(pid))
        bolsa = [dict(_items.info(self.c, x['item']) or {'id': x['item'], 'nombre': '?'}, cant=x['cant'], k=k)
                 for k, x in enumerate(p.get('bolsa') or []) if x]
        resumen = {k: p.get(k) for k in ('id', 'nombre', 'nivel', 'exp', 'oro', 'clase', 'genero', 'mapa', 'x', 'y', 'hp', 'mp',
                                         'puntos', 'gremio', 'pareja')}
        return {'p': resumen, 'bolsa': bolsa, 'en_linea': bool(s)}

    EDITABLES_PJ = {'nivel': int, 'exp': int, 'oro': int, 'mapa': int, 'x': int, 'y': int, 'puntos': int}

    def editar_personaje(self, pid, cambios, autor):
        lim = {k: self.EDITABLES_PJ[k](v) for k, v in (cambios or {}).items() if k in self.EDITABLES_PJ}
        if 'nivel' in lim:
            lim['nivel'] = max(1, min(self.c.regla('nivel_max'), lim['nivel']))
        s = self._sesion_de(pid)
        if s:
            s.p.update(lim)
            if s.j:
                s.j.recalcular()
                s.j.yo()
            s.guardar()
        elif not self.mundo.partidas.modificar(pid, lambda p: p.update(lim)):
            raise ValueError('character not found')
        self.auditar(autor, 'character', {'pid': pid, 'cambios': lim})

    def dar_item(self, pid, item, cant, autor):
        it = self.c.item(int(item))
        if not it:
            raise ValueError('unknown item')
        cant = max(1, min(9999, int(cant)))
        s = self._sesion_de(pid)
        if s:
            _items.agregar(self.c, s.p, it['id'], cant)
            s.mandar(_items.vista(self.c, s.p))
            s.aviso(f"A Game Master gave you {it['nombre']} x{cant}.", 'sistema')
            s.guardar()
        elif not self.mundo.partidas.modificar(pid, lambda p: _items.agregar(self.c, p, it['id'], cant)):
            raise ValueError('character not found')
        self.auditar(autor, 'give', {'pid': pid, 'item': it['id'], 'cant': cant})

    def sumar_saldo(self, usuario, n, col, autor):
        if col not in ('ag', 'bonus'):
            raise ValueError('bad currency')
        r = self.mundo.partidas.sumar_ag(usuario, int(n), col)
        if r is None:
            raise ValueError('not enough balance or unknown account')
        for j in self.mundo.jugadores():
            if j.sesion.usuario == usuario:
                j.sesion.mandar(j.sesion._mall_saldos())
        self.auditar(autor, col, {'usuario': usuario, 'n': int(n)})

    def poner_gm(self, usuario, gm, autor):
        self.mundo.partidas._q('update cuentas set gm=? where usuario=?', (1 if gm else 0, usuario))
        self.auditar(autor, 'gm', {'usuario': usuario, 'gm': bool(gm)})

    def en_linea(self):
        out = []
        for j in self.mundo.jugadores():
            s = j.sesion
            out.append({'id': s.p.get('id'), 'nombre': j.nombre, 'usuario': s.usuario, 'nivel': s.p.get('nivel'),
                        'mapa': j.mapa.id, 'mapa_nombre': j.mapa.info.get('nombre'), 'ip': getattr(s, 'ip', '?')})
        return out

    def anuncio(self, texto, autor):
        texto = str(texto or '').strip()[:300]
        if not texto:
            raise ValueError('empty')
        for j in self.mundo.jugadores():
            j.sesion.mandar({'t': 'chat', 'canal': 'difusion', 'de': 'GM', 'texto': texto})
        self.auditar(autor, 'announce', texto)

    def expulsar(self, pid, autor):
        s = self._sesion_de(pid)
        if not s:
            raise ValueError('not online')
        s.aviso('You were disconnected by a Game Master.', 'malo')
        f = getattr(s, 'expulsar', None)
        if f:
            f()
        self.auditar(autor, 'kick', {'pid': pid})

    # ------------------------------------------------------------ noticias
    def noticias(self, todas=False, n=50):
        filas = self._q('select id, titulo, cuerpo, etiqueta, fecha, autor, publicada from noticias '
                        + ('' if todas else 'where publicada=1 ') + 'order by fecha desc limit ?', (n,))
        return [{'id': i, 'titulo': t, 'cuerpo': c, 'etiqueta': e, 'fecha': f, 'autor': a, 'publicada': bool(p)}
                for i, t, c, e, f, a, p in filas]

    def guardar_noticia(self, d, autor):
        titulo = str(d.get('titulo') or '').strip()[:140]
        if not titulo:
            raise ValueError('title required')
        cuerpo, etiqueta = str(d.get('cuerpo') or '')[:20000], str(d.get('etiqueta') or 'News')[:24]
        pub = 1 if d.get('publicada', True) else 0
        if d.get('id'):
            self._q('update noticias set titulo=?, cuerpo=?, etiqueta=?, publicada=? where id=?',
                    (titulo, cuerpo, etiqueta, pub, int(d['id'])))
        else:
            self._q('insert into noticias(titulo, cuerpo, etiqueta, fecha, autor, publicada) values (?,?,?,?,?,?)',
                    (titulo, cuerpo, etiqueta, time.time(), autor, pub))
        self.auditar(autor, 'news', titulo)

    def borrar_noticia(self, i, autor):
        self._q('delete from noticias where id=?', (int(i),))
        self.auditar(autor, 'news-delete', str(i))

    # ------------------------------------------------------------ registros
    def logs(self):
        return list(ANILLO.lineas)[-300:]

    def auditoria(self, n=200):
        return [{'fecha': f, 'autor': a, 'accion': x, 'detalle': d} for f, a, x, d in
                self._q('select fecha, autor, accion, detalle from auditoria order by id desc limit ?', (n,))]

    def resumen(self):
        pt = self.mundo.partidas
        return {'en_linea': sum(1 for _ in self.mundo.jugadores()), 'cuentas': pt._q('select count(*) from cuentas')[0][0],
                'personajes': pt._q('select count(*) from personajes')[0][0],
                'ediciones': self._q('select count(*) from cambios')[0][0],
                'noticias': self._q('select count(*) from noticias')[0][0],
                'mapas_despiertos': sum(1 for m in self.mundo.mapas.values() if any(True for _ in m.jugadores())),
                'arriba_desde': self.inicio, 'debug': bool(getattr(self.mundo, 'debug', False))}

    # ------------------------------------------------------------ el sitio: rankings y base de datos
    def ranking(self, tipo):
        pt = self.mundo.partidas
        filas = []
        for pid, nombre, datos in pt._q('select id, nombre, datos from personajes'):
            d = json.loads(datos)
            ds = d.get('dota_st') or {}
            filas.append({'nombre': nombre, 'nivel': d.get('nivel') or 1, 'exp': d.get('exp') or 0, 'clase': d.get('clase') or 0,
                          'oro': d.get('oro') or 0, 'logros': len(d.get('logros') or {}), 'gremio': d.get('gremio'),
                          'dota_v': ds.get('victorias', 0), 'dota_p': ds.get('partidas', 0), 'dota_k': ds.get('kills', 0)})
        if tipo == 'dota':                               # los rankings 39-41 de pvp.l: victorias, % de victorias, muertes
            filas = [f for f in filas if f['dota_p']]
            filas.sort(key=lambda f: (-f['dota_v'], -f['dota_v'] / max(1, f['dota_p']), -f['dota_k']))
        elif tipo == 'riqueza':
            filas.sort(key=lambda f: -f['oro'])
        elif tipo == 'logros':
            filas.sort(key=lambda f: (-f['logros'], -f['nivel']))
        elif tipo == 'gremios':
            gs = getattr(self.mundo, 'gremios', None)
            if gs is None:
                import gremio as _g
                gs = self.mundo.gremios = _g.Gremios(pt)
            out = [{'nombre': g['nombre'], 'nivel': g.get('nivel', 1), 'miembros': len(g['miembros']), 'id': g.get('id'),
                    'logo': g.get('logo', 1), 'logo_v': g.get('logo_v', 0),
                    'lider': next((m.get('nombre') for m in g['miembros'].values() if m.get('rango') == 0), '')}
                   for g in gs.g.values()]
            return sorted(out, key=lambda g: (-g['nivel'], -g['miembros']))[:50]
        else:
            filas.sort(key=lambda f: (-f['nivel'], -f['exp']))
        clases = {c['id']: c['nombre'] for c in self.c.clases()} if hasattr(self.c, 'clases') else {}
        for f in filas:
            f['clase_nombre'] = clases.get(f['clase'], '')
            f.pop('gremio', None)
        return filas[:50]

    def buscar(self, tipo, q, pagina=0):
        q = (q or '').strip()
        lim, off = 40, max(0, int(pagina)) * 40
        if tipo == 'items':
            # el nombre de la base o el corregido (traducciones.json / CMS): "Straw Hat" encuentra ムギワラハット
            import traducciones as _tr
            ids = {r['id'] for r in self.c.q('select id from items where nombre like ? or id = ?', (f'%{q}%', q if q.isdigit() else -1))}
            ql = q.lower()
            if ql:
                for tipo_tr in (_tr.curados('item'),):
                    for i, e in tipo_tr.items():
                        n = e.get('nombre') if isinstance(e, dict) else None
                        if n and ql in n.lower():
                            ids.add(int(i))
            filas = [{'id': i} for i in sorted(ids)[off:off + lim]]
            out = []
            for r in filas:
                i = _items.info(self.c, r['id'])
                if i and not _items.oculto(self.c, r['id']):
                    out.append({k: i.get(k) for k in ('id', 'nombre', 'icono', 'nivel_req', 'categoria', 'precio', 'ranura')})
            return out
        if tipo == 'monstruos':
            return self.c.q('select id, nombre, nivel from monstruos where nombre like ? or id = ? order by nivel, id limit ? offset ?',
                            (f'%{q}%', q if q.isdigit() else -1, lim, off))
        if tipo == 'mapas':
            return self.c.q('select id, nombre from mapas where nombre like ? or id = ? order by id limit ? offset ?',
                            (f'%{q}%', q if q.isdigit() else -1, lim, off))
        return []


def principal():
    """python3 game/server/cms.py gm <usuario>: le da GM a una cuenta (para entrar al CMS)."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import mao  # noqa: F401  elige el mundo (y su carpeta de cuentas) igual que el servidor
    import saves
    if len(sys.argv) == 3 and sys.argv[1] == 'gm':
        pt = saves.Partidas()
        pt._q('update cuentas set gm=1 where usuario=?', (sys.argv[2],))
        if pt.es_gm(sys.argv[2]):
            print(f'{sys.argv[2]} is now a Game Master: sign in again and open /cms')
        else:
            print(f'There is no account called {sys.argv[2]}: create it in the game first')
    else:
        print(principal.__doc__)


if __name__ == '__main__':
    principal()
