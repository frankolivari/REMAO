"""El paseo del Angel Baby por los NPC de la ciudad (pestaña Supply 10054 del robot, autosupply.so / runInTownBehavior).

En MAO el robot es entero del cliente: busca un NPC visible cuyo tipo (obj+0x22c, lo manda el servidor) es el pedido,
camina hasta el con la ruta automatica y usa los paquetes de siempre: reparar (C->S 0x3C), comprar (0x27), vender
(0x28), depositar. Ver docs/re/notas_minijuegos_robot.md parte B.
Aca el tipo del NPC sale de su guion: los dialogos que se alcanzan desde su entrada con OPEN_SHOP 14 [tienda],
OPEN_REPAIR 28 [gratis] y OPEN_BANK 22. 'robot_npc' hace lo que haria la accion del guion (deja la tienda, la
reparacion o el deposito abiertos) sin abrir la ventana, si el jugador esta al lado del NPC; despues el robot manda
'comprar' / 'vender' / 'reparar' / 'banco' como siempre.
"""
import world as _w

DISTANCIA = 4          # (h) cuan cerca del NPC (el cliente camina hasta tocarlo)


def servicios(c, mapa_id, entrada):
    """{'tienda': id, 'reparar': True, 'gratis': bool, 'banco': True} de lo que abre el guion del NPC."""
    def f():
        g = c.guion(mapa_id)
        out = {}
        if not g or not entrada or entrada not in g.nodos:
            return out
        vistos, pila = set(), [entrada]
        while pila and len(vistos) < 400:
            nid = pila.pop()
            if nid in vistos or nid not in g.nodos:
                continue
            vistos.add(nid)
            n = g.nodos[nid]
            if n.sig:
                pila.append(n.sig)
            pila += [d for _, d in n.opciones if d]
            for paso in n.pasos:
                if paso[0] == 'si':
                    if paso[3]:
                        pila.append(paso[3])
                    continue
                for cod, a in paso[1]:
                    if cod == 14 and a and c.tienda(a[0]) and 'tienda' not in out:
                        out['tienda'] = int(a[0])
                    elif cod == 28:
                        out['reparar'] = True
                        out['gratis'] = bool(a and a[0] == 1)
                    elif cod == 22:
                        out['banco'] = True
        return out
    return c._c(('robot_serv', int(mapa_id), int(entrada)), f)


def lista(s):
    """Los NPC del mapa con algo que le sirva al robot."""
    c, j = s.c, s.j
    out = []
    if j is None:
        return out
    for e in j.mapa.ents.values():
        if not isinstance(e, _w.Npc) or e.oculto:
            continue
        sv = servicios(c, j.mapa.id, e.entrada)
        if not sv:
            continue
        v = {'id': e.id, 'nombre': e.nombre, 'x': e.x, 'y': e.y, **sv}
        if sv.get('tienda'):
            v['items'] = list((c.tienda(sv['tienda']) or {}).get('items') or [])
        out.append(v)
    return out


def npc(s, nid, que):
    """c2s 'robot_npc' {npc, que: tienda | reparar | banco}: abre esa funcion del NPC sin ventana. Devuelve si pudo."""
    c, j = s.c, s.j
    try:
        e = j.mapa.ents.get(int(nid)) if j is not None else None
    except (TypeError, ValueError):
        return False
    if not isinstance(e, _w.Npc) or j.muerto or _w.dist(j, e) > DISTANCIA:
        return False
    sv = servicios(c, j.mapa.id, e.entrada)
    if que == 'tienda' and sv.get('tienda'):
        s.tienda_abierta = sv['tienda']
        s.tienda_npc = getattr(e, 'ref', None)
    elif que == 'reparar' and sv.get('reparar'):
        s.reparar_abierto = True
        s.reparar_gratis = bool(sv.get('gratis'))
    elif que == 'banco' and sv.get('banco'):
        s.banco_abierto = True
        s.banco_modo = None
    else:
        return False
    return True
