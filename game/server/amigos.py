"""Amigos, lista negra, susurros y correo (friend.l / mail.l, ventana 2301; lo que hace el exe en
docs/SISTEMAS.md y re/notas_amigos_correo.md).

Amigos: hasta 300 (225 "Your friends list is full."); invitar por nombre (2304 -> 2351) o con el cursor sobre un
jugador (2308): el otro ve 2356 con 186 y acepta o no (228 "%s has been added to the friend list." / 230 "%s is not
ready to add you..."); se ignora sin avisar si quien invita esta en su lista negra o ya es su amigo. Borrar (2309
-> 200) saca a los dos. El arbol 2330: Online(N) (226) / Offline(N) (227), "Titulo(Nombre)(estado)" con los 10
estados 301..310 (el propio con 2314); el tooltip de los conectados: sexo, nivel, clase... Con 5 / 10 / 20 / 30
amigos conectados el botin sube 5 / 11 / 18 / 20 % (__FRIEND_ONLINE_BUFF, strings 3471..3474).
Lista negra: hasta 100 (323), guardada en el servidor; no puede ser uno mismo (204) ni un amigo (223); sus
susurros, su chat y sus invitaciones no llegan; el correo devuelve el error 3 (220). (La "Secret word list" 2336
es la lista de con quien se susurro: del cliente.)
Susurro: 178 "You tell (%s): %s" / 179 "(%s) tells you: %s" / 180 "%s is not in this world.".
Correo: sin adjuntos ni plata; cada copia (CC, hasta 50) cuesta 100 (216 si no alcanza); 217 enviado / 218 no
existe / 219 buzon lleno (h: 100) / 220 lista negra / 221 otro; 222 cerca del limite (mas de 89).
"""
import time

MAX_AMIGOS, MAX_NEGRA, MAX_BUZON, COPIA_ORO, MAX_CC = 300, 100, 100, 100, 50
TRAMOS_BOTIN = ((30, 20), (20, 18), (10, 11), (5, 5))       # amigos conectados -> % de botin


def lista(p):
    return p.setdefault('amigos', [])


def negra(p):
    return p.setdefault('negra', [])


def _low(n):
    return str(n or '').strip().lower()


def bloquea(p, nombre):
    return _low(nombre) in {_low(x) for x in negra(p)}


def es_amigo(p, pid):
    return any(a['id'] == pid for a in lista(p))


def en_linea(mundo, pid):
    return next((j.sesion for j in mundo.jugadores() if j.sesion.p and j.sesion.p.get('id') == pid), None)


def conectados(s):
    return [a for a in lista(s.p) if en_linea(s.mundo, a['id'])]


def bono_botin(s):
    """El % de botin por amigos conectados (3471..3474)."""
    n = len(conectados(s))
    return next((pct for tope, pct in TRAMOS_BOTIN if n >= tope), 0)


def vista(s):
    out = []
    for a in lista(s.p):
        o = en_linea(s.mundo, a['id'])
        fila = {'id': a['id'], 'nombre': a['nombre'], 'grupo': a.get('grupo', ''), 'estado': 10}
        if o:
            q = o.p
            fila.update(estado=int(q.get('estado_social') or 0), titulo=q.get('titulo') or '', nivel=q.get('nivel', 1),
                        clase=q.get('clase', 0), genero=q.get('genero'), mapa=(o.c.mapa(o.j.mapa.id) or {}).get('nombre', '')
                        if o.j else '')
        out.append(fila)
    c = s.c
    return {'t': 'amigos', 'lista': out, 'negra': list(negra(s.p)), 'estado': int(s.p.get('estado_social') or 0),
            'bono': bono_botin(s), 'titulo': s.p.get('titulo') or '',
            'textos': c._c(('textos_amigos',), lambda: {k: c.s(k) for k in (
                [200, 202, 203, 205, 226, 227, 3471, 3472, 3473, 3474] + list(range(301, 312)))})}


def avisar_a_amigos(s):
    """Que los amigos conectados vean el cambio (entro, salio, cambio de estado)."""
    for a in lista(s.p):
        o = en_linea(s.mundo, a['id'])
        if o and o is not s:
            o.mandar(vista(o))


# ---------------------------------------------------------------- amigos
def invitar(s, nombre):
    c, p = s.c, s.p
    nombre = str(nombre or '').strip()
    if not nombre or _low(nombre) == _low(p['nombre']):
        return
    if bloquea(p, nombre):
        return s.aviso(c.s(734, nombre, defecto='%s is already in your blacklist.'), 'malo')
    if any(_low(a['nombre']) == _low(nombre) for a in lista(p)):
        return s.aviso(c.s(223, nombre, defecto='%s is already in your friends list.'), 'malo')
    if len(lista(p)) >= MAX_AMIGOS:
        return s.aviso(c.s(225, defecto='Your friends list is full.'), 'malo')
    o = s._en_linea(nombre)
    if not o:
        return s.aviso(c.s(182, nombre, defecto='%s is not currently in this world.'), 'malo')
    if bloquea(o.p, p['nombre']) or es_amigo(o.p, p['id']):
        return                                      # el otro lo ignora sin avisar
    if len(lista(o.p)) >= MAX_AMIGOS:
        return s.aviso(c.s(224, nombre, defecto="%s's friend list is full."), 'malo')
    o.amigo_de = s
    s.aviso(c.s(1001, defecto="Waiting for the other party's response."), 'sistema')
    o.mandar({'t': 'amigo_pedido', 'nombre': p['nombre'],
              'texto': o.c.s(186, p['nombre'], defecto='%s invites you to join his friend list. Do you agree?')})


def responder(s, ok):
    de = getattr(s, 'amigo_de', None)
    s.amigo_de = None
    if de is None or not de.p:
        return
    if not ok:
        return de.aviso(de.c.s(230, s.p['nombre'], defecto='%s is not ready to add you to his friends list yet!'), 'malo')
    if len(lista(de.p)) >= MAX_AMIGOS or len(lista(s.p)) >= MAX_AMIGOS:
        return de.aviso(de.c.s(229, defecto='Failed to join friends!'), 'malo')
    for a, b in ((de, s), (s, de)):
        if not es_amigo(a.p, b.p['id']):
            lista(a.p).append({'id': b.p['id'], 'nombre': b.p['nombre'], 'grupo': ''})
        a.aviso(a.c.s(228, b.p['nombre'], defecto='%s has been added to the friend list.'), 'sistema')
        a.guardar()
        a.mandar(vista(a))


def borrar(s, pid):
    p = s.p
    a = next((x for x in lista(p) if x['id'] == pid), None)
    if not a:
        return s.aviso(s.c.s(326, defecto='Please choose your friends correctly.'), 'malo')
    p['amigos'] = [x for x in lista(p) if x['id'] != pid]
    s.guardar()
    s.mandar(vista(s))
    o = en_linea(s.mundo, pid)                      # (S->C 0x2E) al otro tambien se le va
    if o:
        o.p['amigos'] = [x for x in lista(o.p) if x['id'] != p['id']]
        o.guardar()
        o.mandar(vista(o))
    else:
        s.mundo.partidas.modificar(pid, lambda q: q.__setitem__('amigos', [x for x in q.get('amigos') or []
                                                                           if x.get('id') != p['id']]))


def estado(s, e):
    s.p['estado_social'] = max(0, min(9, int(e)))
    s.mandar(vista(s))
    avisar_a_amigos(s)


# ---------------------------------------------------------------- lista negra
def negra_poner(s, nombre):
    c, p = s.c, s.p
    nombre = str(nombre or '').strip()
    if not nombre:
        return
    if _low(nombre) == _low(p['nombre']):
        return s.aviso(c.s(204, defecto='You cannot blacklist yourself.'), 'malo')
    if any(_low(a['nombre']) == _low(nombre) for a in lista(p)):
        return s.aviso(c.s(223, nombre, defecto='%s is already in your friends list.'), 'malo')
    if bloquea(p, nombre):
        return s.aviso(c.s(734, nombre, defecto='%s is already in your blacklist.'), 'malo')
    if len(negra(p)) >= MAX_NEGRA:
        return s.aviso(c.s(323, defecto='Your blacklist is full.'), 'malo')
    negra(p).append(nombre)
    s.aviso(c.s(206, nombre, defecto='%s has been added to the blacklist'), 'sistema')
    s.guardar()
    s.mandar(vista(s))


def negra_quitar(s, nombre):
    s.p['negra'] = [x for x in negra(s.p) if _low(x) != _low(nombre)]
    s.guardar()
    s.mandar(vista(s))


# ---------------------------------------------------------------- susurro
def susurrar(s, nombre, texto):
    c = s.c
    o = s._en_linea(nombre)
    if not o:
        return s.aviso(c.s(180, nombre, defecto='%s is not in this world.'), 'malo')
    s.mandar({'t': 'chat', 'canal': 'susurro', 'a': o.p['nombre'], 'de': s.p['nombre'], 'yo': True,
              'texto': c.s(178, o.p['nombre'], texto, defecto='You tell (%s): %s')})
    if bloquea(o.p, s.p['nombre']):
        return                                      # el bloqueado no se entera
    o.mandar({'t': 'chat', 'canal': 'susurro', 'de': s.p['nombre'],
              'texto': o.c.s(179, s.p['nombre'], texto, defecto='(%s) tells you: %s')})


# ---------------------------------------------------------------- correo
def correo_enviar(s, para, asunto, cuerpo, cc=()):
    """C->S 0x100. Devuelve el codigo de 0x3C (0 bien, 1 no existe, 2 buzon lleno, 3 lista negra, 4 otro)."""
    c, p, pt = s.c, s.p, s.mundo.partidas
    para, asunto, cuerpo = str(para or '').strip(), str(asunto or '').strip()[:32], str(cuerpo or '')[:2048]
    if not para:
        return s.aviso(c.s(213, defecto='Please enter the recipient of the message'), 'malo')
    if not asunto:
        return s.aviso(c.s(214, defecto='Please enter the subject of the letter'), 'malo')
    if not cuerpo.strip():
        return s.aviso(c.s(215, defecto='Please enter the content of the message'), 'malo')
    cc = [str(x).strip() for x in (cc or []) if str(x).strip()][:MAX_CC]
    costo = COPIA_ORO * len(cc)
    if int(p.get('oro') or 0) < costo:
        return s.aviso(c.s(216, defecto='Not enough money to send the letter.'), 'malo')
    res = []
    for nombre in [para] + cc:
        dest = pt.buscar(nombre)
        if not dest:
            res.append((1, nombre))
            continue
        q = pt.cargar(dest[0], dest[1])
        o = en_linea(s.mundo, dest[1])
        q = o.p if o else q
        if bloquea(q, p['nombre']):
            res.append((3, nombre))
            continue
        if pt.correos_cuenta(dest[1]) >= MAX_BUZON:
            res.append((2, nombre))
            continue
        pt.correo_nuevo(dest[1], p['nombre'], asunto, cuerpo)
        res.append((0, nombre))
        if o:
            o.mandar({'t': 'correo_nuevo', 'no_leidos': pt.correos_no_leidos(dest[1])})
    if cc:
        p['oro'] = int(p.get('oro') or 0) - costo
        if s.j:
            s.j.yo()
        s.guardar()
    textos = {0: (217, 'Sending letter successfully'), 1: (218, 'Failed to send letter, %s role does not exist.'),
              2: (219, "Failed to send the letter, %s recipient's mailbox is full."),
              3: (220, 'Failed to send the letter and has been blacklisted by %s.'), 4: (221, 'Failed to send letter')}
    for cod, nombre in res:
        sid, d = textos.get(cod, textos[4])
        s.aviso(c.s(sid, nombre, defecto=d), 'sistema' if cod == 0 else 'malo')
        s.mandar({'t': 'correo_res', 'codigo': cod, 'nombre': nombre})
    return res


def correo_lista(s):
    pt = s.mundo.partidas
    ls = pt.correos(s.p['id'])
    s.mandar({'t': 'correos', 'lista': ls})
    if len(ls) > 89:
        s.aviso(s.c.s(222, defecto='The number of letters is about to reach the limit'), 'malo')


def correo_leer(s, cid):
    r = s.mundo.partidas.correo_leer(s.p['id'], int(cid))
    if r:
        s.mandar({'t': 'correo', **r})


def correo_borrar(s, cid):
    ok = s.mundo.partidas.correo_borrar(s.p['id'], int(cid))
    s.mandar({'t': 'correo_borrado', 'id': int(cid), 'ok': bool(ok)})
