"""Cuentas y personajes (SQLite en <datos>/saves.db).

Cada personaje es un dict JSON: nombre, genero, clase, nivel, exp, oro, mapa,
x, y, hp, mp, bolsa, equipo, quests, ocultos... Las claves nuevas se agregan con
setdefault al cargar (los personajes viejos no las tienen).
Las contrasenas se guardan con PBKDF2-SHA256 y sal propia.
"""
import hashlib
import hmac
import json
import os
import pathlib
import re
import secrets
import sqlite3
import threading
import time

DATOS = pathlib.Path(os.environ.get('MAO_DATOS') or pathlib.Path(__file__).resolve().parents[1] / 'data')

ESQUEMA = """
create table if not exists cuentas(usuario text primary key, hash text, sal text, creada real, gm integer default 0);
create table if not exists personajes(id integer primary key autoincrement, usuario text, nombre text unique collate nocase,
    datos text, actualizado real);
create index if not exists personajes_usuario on personajes(usuario);
create table if not exists correos(id integer primary key autoincrement, para integer, de text, asunto text, cuerpo text,
    fecha real, leido integer default 0);
create index if not exists correos_para on correos(para);
create table if not exists vars_mundo(nombre integer, indice integer, valor integer, primary key (nombre, indice));
"""
NOMBRE_OK = re.compile(r'^[A-Za-z0-9_]{3,16}$')


def _hash(clave, sal):
    return hashlib.pbkdf2_hmac('sha256', clave.encode(), bytes.fromhex(sal), 120_000).hex()


class Partidas:
    def __init__(self, datos=DATOS):
        self.dir = pathlib.Path(datos)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.dir / 'saves.db', check_same_thread=False, isolation_level=None)
        self._db.execute('pragma journal_mode=wal')
        self._db.executescript(ESQUEMA)
        # el saldo de Angel Gold (AG) del item mall es de la cuenta (string 839 "You don't have enough
        # Angel Gold to purchase.", 3077 "Pay %s angel gold coins.")
        cols = {r[1] for r in self._db.execute('pragma table_info(cuentas)')}
        if 'ag' not in cols:
            self._db.execute('alter table cuentas add column ag integer default 0')
        # los puntos de bonus del mall (紅利, "Bonus" 56703 / 56704 de la ventana 12400): se cargan usando
        # "1 Bonus Point" (18600, 使用公式 44) y pagan la pestana de bonus (string 3249)
        if 'bonus' not in cols:
            self._db.execute('alter table cuentas add column bonus integer default 0')
        self._lock = threading.Lock()

    def _q(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    # ---------------------------------------------------------------- cuentas
    def entrar(self, usuario, clave, crear=False):
        """(ok, mensaje). Con crear=True registra la cuenta si no existe."""
        usuario = (usuario or '').strip().lower()
        if not NOMBRE_OK.match(usuario) or not clave or len(clave) < 4:
            return False, 'User: 3-16 letters or numbers. Password: at least 4 characters.'
        r = self._q('select hash, sal from cuentas where usuario=?', (usuario,))
        if not r:
            if not crear:
                return False, 'That account does not exist.'
            sal = secrets.token_hex(16)
            self._q('insert into cuentas (usuario, hash, sal, creada, gm) values (?,?,?,?,0)',
                    (usuario, _hash(clave, sal), sal, time.time()))
            return True, 'Account created.'
        if crear:
            return False, 'That user name is taken.'
        h, sal = r[0]
        return (True, '') if hmac.compare_digest(h, _hash(clave, sal)) else (False, 'Wrong password.')

    def ag(self, usuario, col='ag'):
        assert col in ('ag', 'bonus')
        r = self._q(f'select {col} from cuentas where usuario=?', (usuario,))
        return int(r[0][0] or 0) if r else 0

    def sumar_ag(self, usuario, n, col='ag'):
        """Suma (o resta) AG (o bonus); no deja el saldo en negativo. Devuelve el saldo nuevo o None."""
        assert col in ('ag', 'bonus')
        with self._lock:
            r = self._db.execute(f'select {col} from cuentas where usuario=?', (usuario,)).fetchone()
            if not r:
                return None
            nuevo = int(r[0] or 0) + int(n)
            if nuevo < 0:
                return None
            self._db.execute(f'update cuentas set {col}=? where usuario=?', (nuevo, usuario))
            return nuevo

    def bonus(self, usuario):
        return self.ag(usuario, 'bonus')

    def sumar_bonus(self, usuario, n):
        return self.sumar_ag(usuario, n, 'bonus')

    def cambiar_clave(self, usuario, nueva):
        sal = secrets.token_hex(16)
        self._q('update cuentas set hash=?, sal=? where usuario=?', (_hash(nueva, sal), sal, usuario))

    def es_gm(self, usuario):
        r = self._q('select gm from cuentas where usuario=?', (usuario,))
        return bool(r and r[0][0])

    # ---------------------------------------------------------------- personajes
    def lista(self, usuario):
        return [dict(json.loads(d), id=i) for i, d in self._q(
            'select id, datos from personajes where usuario=? order by id', (usuario,))]

    def crear(self, usuario, p):
        try:
            self._q('insert into personajes(usuario, nombre, datos, actualizado) values (?,?,?,?)',
                    (usuario, p['nombre'], json.dumps(p, ensure_ascii=False), time.time()))
        except sqlite3.IntegrityError:
            return None
        return self._q('select id from personajes where nombre=?', (p['nombre'],))[0][0]

    def cargar(self, usuario, pid):
        r = self._q('select datos from personajes where usuario=? and id=?', (usuario, int(pid)))
        return dict(json.loads(r[0][0]), id=int(pid)) if r else None

    def guardar(self, p):
        d = {k: v for k, v in p.items() if k != 'id'}
        self._q('update personajes set datos=?, actualizado=? where id=?',
                (json.dumps(d, ensure_ascii=False), time.time(), int(p['id'])))

    def borrar(self, usuario, pid):
        self._q('delete from personajes where usuario=? and id=?', (usuario, int(pid)))

    # las variables del mundo (EVENT_COND_WORLDVAR_INT 74 / EVENT_ACT_SET_WORLDVAR_INT 111): 1 CHRISTMAS, 2 MOTHERSDAY,
    # 3 MAP17VAR, cada una con su indice (el de Asgard 161: lo que juntaron todos para el arbol de Navidad)
    def var_mundo(self, nombre, indice):
        r = self._q('select valor from vars_mundo where nombre=? and indice=?', (int(nombre), int(indice)))
        return int(r[0][0]) if r else 0

    def sumar_var_mundo(self, nombre, indice, n):
        v = self.var_mundo(nombre, indice) + int(n)
        self._q('insert or replace into vars_mundo(nombre, indice, valor) values (?,?,?)', (int(nombre), int(indice), v))
        return v

    def renombrar(self, pid, nuevo):
        """Cambia el nombre del personaje pid (Angel Name Change Book). False si el nombre ya esta."""
        try:
            self._q('update personajes set nombre=? where id=?', (nuevo, int(pid)))
        except sqlite3.IntegrityError:
            return False
        return True

    def buscar(self, nombre):
        """(usuario, id) del personaje que se llama asi (sin mayusculas), o None."""
        r = self._q('select usuario, id from personajes where nombre=?', (str(nombre or '').strip(),))
        return (r[0][0], r[0][1]) if r else None

    def modificar(self, pid, f):
        """Carga el personaje pid (desconectado), le aplica f(p) y lo guarda. True si estaba."""
        with self._lock:
            r = self._db.execute('select datos from personajes where id=?', (int(pid),)).fetchone()
            if not r:
                return False
            p = json.loads(r[0])
            f(p)
            self._db.execute('update personajes set datos=?, actualizado=? where id=?',
                             (json.dumps(p, ensure_ascii=False), time.time(), int(pid)))
            return True

    # ---------------------------------------------------------------- correo (amigos.py)
    def correo_nuevo(self, para, de, asunto, cuerpo):
        self._q('insert into correos(para, de, asunto, cuerpo, fecha) values (?,?,?,?,?)',
                (int(para), de, asunto, cuerpo, time.time()))

    def correos(self, para):
        return [{'id': i, 'de': d, 'asunto': a, 'fecha': int(f), 'leido': bool(l)} for i, d, a, f, l in self._q(
            'select id, de, asunto, fecha, leido from correos where para=? order by id', (int(para),))]

    def correos_cuenta(self, para):
        return self._q('select count(*) from correos where para=?', (int(para),))[0][0]

    def correos_no_leidos(self, para):
        return self._q('select count(*) from correos where para=? and leido=0', (int(para),))[0][0]

    def correo_leer(self, para, cid):
        r = self._q('select id, de, asunto, cuerpo, fecha from correos where para=? and id=?', (int(para), int(cid)))
        if not r:
            return None
        self._q('update correos set leido=1 where id=?', (int(cid),))
        i, d, a, c, f = r[0]
        return {'id': i, 'de': d, 'asunto': a, 'cuerpo': c, 'fecha': int(f)}

    def correo_borrar(self, para, cid):
        n = self._q('select count(*) from correos where para=? and id=?', (int(para), int(cid)))[0][0]
        self._q('delete from correos where para=? and id=?', (int(para), int(cid)))
        return n

    def existe_nombre(self, nombre):
        return bool(self._q('select 1 from personajes where nombre=?', (nombre,)))
