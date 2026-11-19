"""El Guardian de las Green Vine Ruins (綠蔓遺跡, mapa 155): el "圍城" de server/battlefield5.xml (tipo 5).

Lo que viene en el cliente:
- server/battlefield5.xml: 区域 = el Green Vine Elf (NPC/monstruo 589) en el TAG 3 que hay que proteger; 55 波段
  (oleadas): cada una con sus 怪物定義 (monstruo, cantidad, TAG donde sale, 事件 del mapa al morir, 路徑 = la ruta del
  mapa por la que camina), 失敗跳回 (a que oleada se vuelve si muere el elfo), 定時下一波 (0 = cuando no queda
  ninguno), 啟動間隔 (la espera antes de que salga; h: segundos), 主次序 / 次次序 (el jefe y la oleada: 10 jefes con
  4-5 oleadas de esbirros, msg 57616), y la ultima con 波段音樂.
- eventdef.xml: EVENT_ACT_BF5_ACTION 114 (1 continuar, 2 empezar de nuevo) y EVENT_COND_BF5_COND 77 (1 esta en curso,
  2 enemigos que quedan, 3 la oleada actual).
- los mensajes 57614..57673 del comandante Shato: el progreso es del gremio (cada gremio su copia del mapa, 57659 /
  57671), si muere el elfo se vuelve al ultimo jefe vencido (57621), no hay castigo por morir y se revive ahi a los 5 s
  (57627), ganar 57669, perder 57670.
Lo que no dice (h): las unidades de 啟動間隔 (segundos), que el progreso se borra al reiniciar el servidor ("until the
world is reset", 57656), y que al ganar la "oleada actual" vale 74 (el numero que pide el guion para la charla de
victoria; el battlefield5.xml de MAO tiene 55).
"""
import time
import xml.etree.ElementTree as ET

MAPA = 155
VICTORIA = 74
_DEF = []


def _i(x, d=0):
    try:
        return int(x)
    except (TypeError, ValueError):
        return d


def definicion():
    """{'base': (npc, tag), 'olas': [{n, fallo, timer, espera, jefe, sub, musica, mobs: [(id, n, tag, ev, ruta)]}]}"""
    if _DEF:
        return _DEF[0]
    import assets
    try:
        raiz = ET.fromstring(assets.leer('server/battlefield5.xml').decode('utf-8-sig'))
    except Exception:
        _DEF.append(None)
        return None
    bf = raiz.find('戰場定義')
    area = bf.find('區域定義')
    olas = []
    for w in bf.findall('波段定義'):
        olas.append({'n': _i(w.get('波段編號')), 'fallo': _i(w.get('失敗跳回'), 1), 'timer': _i(w.get('定時下一波')),
                     'espera': _i(w.get('啟動間隔'), 1), 'jefe': _i(w.get('主次序')), 'sub': _i(w.get('次次序')),
                     'musica': w.get('波段音樂') or '',
                     'mobs': [(_i(m.get('怪物編號')), max(1, _i(m.get('怪物數量'), 1)), _i(m.get('怪物位置TAG')),
                               _i(m.get('怪物事件')), _i(m.get('怪物路徑'))) for m in w.findall('怪物定義')]})
    olas.sort(key=lambda o: o['n'])
    _DEF.append({'base': (_i(area.get('主城NPC編號'), 589), _i(area.get('主城Tag'), 3)), 'olas': olas})
    return _DEF[0]


def progreso(mundo, gid):
    p = getattr(mundo, 'guardian_progreso', None)
    if p is None:
        p = mundo.guardian_progreso = {}
    return p.setdefault(int(gid), {'ola': 1, 'fin': False})


def de(mapa):
    """La corrida de esta copia del mapa 155 (se crea al primer uso)."""
    g = getattr(mapa, 'guardia', None)
    if g is None and mapa.id == MAPA and getattr(mapa, 'gremio', None):
        g = mapa.guardia = Guardia(mapa, mapa.gremio)
    return g


class Guardia:
    def __init__(self, mapa, gid):
        self.mapa, self.gid = mapa, int(gid)
        self.corriendo = False
        self.ola = None              # el indice en olas de la que esta saliendo / peleando
        self.salir_en = 0            # cuando sale la ola pendiente (0 = ya salio)
        self.vivos = set()
        self.elfo = None
        self.timer_hasta = 0

    # ---- lo que leen los guiones
    def estado(self, k):
        d = definicion()
        if k == 1:
            return 1 if self.corriendo else 0
        if k == 2:
            return len(self._vivos())
        if k == 3:
            pr = progreso(self.mapa.mundo, self.gid)
            if pr['fin']:
                return VICTORIA
            return d['olas'][self.ola]['n'] if (d and self.ola is not None) else pr['ola']
        return 0

    def _vivos(self):
        return [e for e in (self.mapa.ents.get(i) for i in self.vivos) if e is not None and not e.muerto]

    def _indice(self, n):
        olas = definicion()['olas']
        return next((k for k, o in enumerate(olas) if o['n'] >= n), 0)

    def _avisar(self, t, tipo='sistema'):
        for j in self.mapa.jugadores():
            j.mandar({'t': 'aviso', 'texto': t, 'tipo': tipo})
            j.mandar({'t': 'chat', 'canal': 'sistema', 'de': '', 'texto': t})

    # ---- acciones (114)
    def accion(self, tipo):
        d = definicion()
        if not d or self.corriendo:
            return False
        pr = progreso(self.mapa.mundo, self.gid)
        if tipo == 2 or pr['fin']:
            pr['ola'], pr['fin'] = 1, False
        self.corriendo = True
        self._preparar(self._indice(pr['ola']))
        jefe = d['olas'][self.ola]['jefe']
        self._avisar(f"The defence begins! Wave {d['olas'][self.ola]['sub'] or 1} of boss {jefe or '?'} is coming.")
        return True

    def _preparar(self, k):
        d = definicion()
        self.ola = k
        self.salir_en = time.monotonic() + max(1, d['olas'][k]['espera'])
        self.timer_hasta = 0

    def _elfo(self):
        if self.elfo is not None and not self.elfo.muerto and self.mapa.ents.get(self.elfo.id) is self.elfo:
            return self.elfo
        from world import Monstruo
        d = definicion()
        c = self.mapa.mundo.c
        npc, tag = d['base']
        m = c.monstruo(npc)
        pts = c.puntos_marca(self.mapa.id, tag) or c.punto(self.mapa.id, tag)
        if not m or not pts:
            return None
        x, y = self.mapa.libre_cerca(*pts[0], 3)
        e = Monstruo(self.mapa, {'ref': npc, 'radio': 0, 'datos': {'suelto': True}}, m, x, y)
        e.inmovil = True
        e.protegido = True               # los jugadores no le pegan
        e.guardia_elfo = True
        self.mapa.poner(e)
        self.elfo = e
        return e

    def _sacar(self, ola):
        from world import Monstruo
        c = self.mapa.mundo.c
        for mid, n, tag, ev, ruta in ola['mobs']:
            m = c.monstruo(mid)
            pts = c.puntos_marca(self.mapa.id, tag) or c.punto(self.mapa.id, tag)
            if not m or not pts:
                continue
            camino = c.ruta_patrulla(self.mapa.id, ruta) if ruta else []
            for k in range(n):
                x, y = self.mapa.libre_cerca(*pts[k % len(pts)], 4)
                datos = {'suelto': True}
                if ev:
                    datos['evento'] = ev
                e = Monstruo(self.mapa, {'ref': mid, 'radio': 0, 'datos': datos}, m, x, y)
                e.guardia = self
                e.guardia_ruta = list(camino)
                e.guardia_paso = 0
                e.sin_correa_guardia = True
                self.mapa.poner(e)
                self.vivos.add(e.id)

    # ---- el reloj (Mapa.tick)
    def tick(self, ahora):
        d = definicion()
        if not d:
            return
        if self.corriendo and self.elfo is not None and self.elfo.muerto:
            return self._perder()
        elfo = self._elfo()
        if not self.corriendo:
            return
        if elfo is None:
            return self._perder()
        olas = d['olas']
        if self.salir_en:
            if ahora >= self.salir_en:
                self.salir_en = 0
                o = olas[self.ola]
                self.vivos = set()
                self._sacar(o)
                if o['timer']:
                    self.timer_hasta = ahora + o['timer']
                if o['musica']:
                    for j in self.mapa.jugadores():
                        j.mandar({'t': 'musica', 'archivo': o['musica'].replace('\\', '/')})
            return
        if self._vivos() and not (self.timer_hasta and ahora >= self.timer_hasta):
            return
        # ola terminada: la siguiente (o ganar)
        o = olas[self.ola]
        pr = progreso(self.mapa.mundo, self.gid)
        if self.ola + 1 >= len(olas):
            self.corriendo = False
            self.ola = None
            pr['ola'], pr['fin'] = 1, True
            msg = self.mapa.mundo.c.msg(57669) or 'Successfully prevented the invasion!'
            return self._avisar(msg, 'nivel')
        sig = olas[self.ola + 1]
        if sig['jefe'] != o['jefe']:
            pr['ola'] = sig['n']             # un jefe vencido: de aca se sigue si muere el elfo (57621)
            self._avisar(f"Boss {o['jefe']} defeated! The next attack is coming.")
        self._preparar(self.ola + 1)

    def _perder(self):
        d = definicion()
        o = d['olas'][self.ola] if self.ola is not None else None
        for e in self._vivos():
            e.muerto = True
            self.mapa.quitar(e)
        self.vivos = set()
        self.corriendo = False
        pr = progreso(self.mapa.mundo, self.gid)
        if o:
            pr['ola'] = o['fallo'] or 1
        self.ola = None
        self.elfo = None
        self._avisar(self.mapa.mundo.c.msg(57670) or 'The green vine elf died and the guardianship mission failed!', 'malo')

    # ---- los monstruos de las olas (Monstruo.tick)
    def mover(self, mo, ahora):
        """Camina su ruta y despues va por el elfo; si un jugador le pega, pelea con el (lo de siempre).
        True = ya hizo lo suyo este cuadro."""
        if mo.objetivo is not None and not getattr(mo.objetivo, 'guardia_elfo', False):
            return False
        elfo = self.elfo
        if mo.guardia_paso < len(mo.guardia_ruta):
            x, y = mo.guardia_ruta[mo.guardia_paso]
            if abs(mo.x - x) <= 1.5 and abs(mo.y - y) <= 1.5:
                mo.guardia_paso += 1
                return True
            if not mo.ruta and ahora >= mo.prox:
                mo.prox = ahora + 0.8
                r = mo.mapa.camino(mo.casilla(), (x, y), limite=2500)
                if r:
                    mo.ir(r[:8])
                else:
                    mo.guardia_paso += 1
            mo.ox, mo.oy = mo.x, mo.y        # sin correa: el origen va con el
            return True
        if elfo is not None and not elfo.muerto and mo.objetivo is None:
            mo.objetivo = elfo
        mo.ox, mo.oy = mo.x, mo.y
        return False
