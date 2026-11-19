"""Comercio entre jugadores (trade.l, ventana 51001 "Trade", la invitacion 3074 y la plata 3131).

trade.l: OnTrade_Invite (el boton 50025 de la mochila, Alt+T: al jugador elegido) -> tradeinvite; el otro ve
3074 con el string 370 "%s invites you to trade. Do you agree?" (OnTradeInvite_OK / _Cancel -> tradereject: 373
"%s refuses the transaction."). En 51001 arriba lo del otro (51350.., plata 51010) y abajo lo propio (51300..,
plata 51009 con el boton 51008 -> 3131); 51005 "I have set up trading items" (tradesetok) y 51007 "Seal the deal"
(tradetrade, apagado hasta que los dos confirman); 51006 cancela (tradeclose: 372 "Transaction is over.").
Strings: 339 ya comerciando, 342 empieza, 374 el otro esta ocupado, 2546 casillas llenas (10), 377 no entra,
337 fallo, 418 listo.
(h) Cualquier cambio (poner, sacar, la plata) apaga las dos confirmaciones; al sellar se revisa que lo puesto
siga en la mochila igual que cuando se puso.
"""
import items as _items

MAX = 10                                  # 51300..51309 / 51350..51359


def _de(s):
    return getattr(s, 'comercio', None)


class Comercio:
    def __init__(self, a, b):
        self.lados = {a: self._vacio(), b: self._vacio()}
        a.comercio = b.comercio = self

    @staticmethod
    def _vacio():
        return {'items': [], 'oro': 0, 'listo': False, 'sellado': False}

    def otro(self, s):
        return next(x for x in self.lados if x is not s)

    def _vista_lado(self, s):
        L = self.lados[s]
        out = []
        for k, snap in L['items']:
            i = _items.info(s.c, snap['item']) or {'id': snap['item'], 'nombre': f"Item {snap['item']}", 'icono': 0}
            out.append(dict(i, cant=snap['cant'], k=k))
        return {'nombre': s.p['nombre'], 'items': out, 'oro': L['oro'], 'listo': L['listo'], 'sellado': L['sellado']}

    def difundir(self):
        for s in self.lados:
            s.mandar({'t': 'comercio', 'yo': self._vista_lado(s), 'otro': self._vista_lado(self.otro(s))})

    def _cambio(self):
        for L in self.lados.values():
            L['listo'] = L['sellado'] = False
        self.difundir()

    # ---------------------------------------------------------------- acciones
    def poner(self, s, k):
        L = self.lados[s]
        bol = s.p['bolsa']
        if not (0 <= k < len(bol)) or not bol[k] or any(kk == k for kk, _ in L['items']):
            return
        it = s.c.item(bol[k]['item']) or {}
        if it.get('intransferible'):
            return s.aviso('This item cannot be traded.', 'malo')        # (h) el texto
        import mascotas as _ms
        if _ms.en_uso(s, bol[k]):
            return s.aviso(s.c.s(617), 'malo')
        if len(L['items']) >= MAX:
            return s.aviso(s.c.s(2546, defecto='The number of trading items is full'), 'malo')
        L['items'].append((k, dict(bol[k])))
        self._cambio()

    def quitar(self, s, pos):
        L = self.lados[s]
        if 0 <= pos < len(L['items']):
            L['items'].pop(pos)
            self._cambio()

    def oro(self, s, n):
        self.lados[s]['oro'] = max(0, min(int(n), int(s.p.get('oro') or 0)))
        self._cambio()

    def listo(self, s):
        self.lados[s]['listo'] = True
        self.difundir()

    def sellar(self, s):
        if not all(L['listo'] for L in self.lados.values()):
            return
        self.lados[s]['sellado'] = True
        if all(L['sellado'] for L in self.lados.values()):
            return self._hacer()
        self.difundir()

    def cerrar(self, s=None, texto=None):
        for x in self.lados:
            if getattr(x, 'comercio', None) is self:
                x.comercio = None
                x.mandar({'t': 'comercio_fin'})
                x.aviso(texto or x.c.s(372, defecto='Transaction is over.'), 'sistema')

    # ---------------------------------------------------------------- el intercambio
    def _hacer(self):
        a, b = list(self.lados)
        import copy
        nuevos = {}
        for s in (a, b):
            L, p = self.lados[s], s.p
            for k, snap in L['items']:
                x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
                if not x or x.get('item') != snap.get('item') or x.get('cant') != snap.get('cant'):
                    return self.cerrar(texto=s.c.s(337, defecto='Transaction failed!'))
            if L['oro'] > int(p.get('oro') or 0):
                return self.cerrar(texto=s.c.s(337, defecto='Transaction failed!'))
        # en copias: cada uno saca lo suyo y recibe lo del otro; si algo no entra, no se hace nada
        for s in (a, b):
            q = copy.deepcopy(s.p)
            for k, _ in self.lados[s]['items']:
                q['bolsa'][k] = None
            nuevos[s] = q
        for s in (a, b):
            o = self.otro(s)
            q = nuevos[s]
            for k, _ in self.lados[o]['items']:
                if not _items.colocar(s.c, q, dict(o.p['bolsa'][k])):
                    for x in (a, b):
                        x.aviso(x.c.s(377, defecto='The transaction item exceeds the load.') if x is s else
                                x.c.s(337, defecto='Transaction failed!'), 'malo')
                    return self.cerrar(texto=s.c.s(337, defecto='Transaction failed!'))
            q['oro'] = int(q.get('oro') or 0) - self.lados[s]['oro'] + self.lados[o]['oro']
        for s in (a, b):
            s.p['bolsa'], s.p['oro'] = nuevos[s]['bolsa'], nuevos[s]['oro']
            s.guardar()
            s.mandar(_items.vista(s.c, s.p))
            if s.j:
                s.j.yo()
        for s in (a, b):
            s.comercio = None
            s.mandar({'t': 'comercio_fin'})
            s.aviso(s.c.s(418, defecto='Transaction complete.'), 'sistema')


# ---------------------------------------------------------------- desde la sesion
def invitar(s, otro):
    if _de(s):
        return s.aviso(s.c.s(339, defecto='You are already trading.'), 'malo')
    if otro is None or otro is s or not otro.j:
        return
    if _de(otro) or getattr(otro, 'comercio_de', None) or getattr(otro, 'puesto_abierto', False):
        return s.aviso(s.c.s(374, defecto='The other party is trading or setting up a stall.'), 'malo')
    otro.comercio_de = s
    otro.mandar({'t': 'comercio_pedido', 'nombre': s.p['nombre'],
                 'texto': otro.c.s(370, s.p['nombre'], defecto='%s invites you to trade. Do you agree?')})


def responder(s, ok):
    de = getattr(s, 'comercio_de', None)
    s.comercio_de = None
    if de is None or not de.j:
        return
    if not ok:
        return de.aviso(de.c.s(373, s.p['nombre'], defecto='%s refuses the transaction.'), 'malo')
    if _de(de) or _de(s):
        return s.aviso(s.c.s(374, defecto='The other party is trading or setting up a stall.'), 'malo')
    c = Comercio(de, s)
    for x in (de, s):
        x.aviso(x.c.s(342, defecto='Start trading.'), 'sistema')
    c.difundir()


def mensaje(s, m):
    """c2s 'comercio': {accion: poner k | quitar pos | oro n | listo | sellar | cerrar}."""
    c = _de(s)
    if not c:
        return
    a = m.get('accion')
    try:
        if a == 'poner':
            c.poner(s, int(m.get('k', -1)))
        elif a == 'quitar':
            c.quitar(s, int(m.get('pos', -1)))
        elif a == 'oro':
            c.oro(s, int(m.get('n', 0) or 0))
        elif a == 'listo':
            c.listo(s)
        elif a == 'sellar':
            c.sellar(s)
        elif a == 'cerrar':
            c.cerrar(s)
    except (TypeError, ValueError):
        return


def salir(s):
    """Se fue (desconexion o cambio de mapa): se corta el comercio."""
    c = _de(s)
    if c:
        c.cerrar()
    s.comercio_de = None
