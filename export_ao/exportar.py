"""Exporta las instancias (etapas 關卡 / BOSS關卡) de MAO a un paquete editable e
independiente del motor: JSON legible por instancia y por mapa, mas las tablas que usan
(monstruos, guiones simpleai, hechizos, objetos, botin, NPC, textos).

    python3 export_ao/exportar.py                         # todas, a export_ao/paquete
    python3 export_ao/exportar.py 2 3 4 --salida /tmp/p   # algunas

El formato esta en export_ao/FORMATO.md. Los eventos y dialogos van con NOMBRES
(EVENT_ACT_* / EVENT_COND_* de setting/eventdef.xml de MAO) y argumentos en orden, no con
los numeros, para que el adaptador de otro juego (Angels Online numera distinto) los
traduzca y para poder editarlos a mano.
"""
import argparse
import json
import pathlib
import re
import sys
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
import mao  # noqa: E402,F401  deja `assets` apuntado al cliente de MAO
import assets  # noqa: E402
import content  # noqa: E402
import etapas  # noqa: E402

FORMATO = 'remao-instancias'
VERSION = 1

c = content.Contenido()
EVD = json.loads((AQUI / 'eventdef_mao.json').read_text())
ACC = {int(k): v for k, v in EVD['acciones'].items()}
CON = {int(k): v for k, v in EVD['condiciones'].items()}
DISP = {int(k): v for k, v in EVD['disparadores'].items()}


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


# ------------------------------------------------------------------ eventos con nombre
def accion(cod, a):
    return {'accion': ACC.get(cod, {}).get('id') or f'#{cod}', 'args': list(a)}


def condicion(cod, a, inv):
    d = {'cond': CON.get(cod, {}).get('id') or f'#{cod}', 'args': list(a)}
    if inv:
        d['no'] = True
    return d


def eventos(mid):
    ev = c.eventos(mid)
    out = {}
    for eid, e in (ev.ev.items() if ev else ()):
        out[str(eid)] = {'cursor': e.get('cursor', 0), 'disparadores': [
            {'disparo': t, 'disparo_nombre': DISP.get(t, ''), 'alguna': bool(o),
             'si': [condicion(cc, a, inv) for cc, a, inv in conds],
             'hacer': [accion(ac, a) for ac, a in accs]}
            for t, o, conds, accs in e['disparadores']]}
    return out


def guion(mid):
    g = c.guion(mid)
    if not g:
        return {}
    out = {}
    for nid, n in g.nodos.items():
        pasos = []
        for p in n.pasos:
            if p[0] == 'si':
                pasos.append({'si': [condicion(cc, a, inv) for cc, a, inv in p[2]], 'alguna': bool(p[1]), 'ir': p[3]})
            else:
                pasos.append({'hacer': [accion(ac, a) for ac, a in p[1]]})
        out[str(nid)] = {'msg': n.msg, 'siguiente': n.sig, 'cara': n.cara, 'pasos': pasos,
                         'opciones': [{'msg': m, 'ir': d} for m, d in n.opciones]}
    return out


# ------------------------------------------------------------------ referencias
class Refs:
    def __init__(self):
        self.monstruos, self.npcs, self.hechizos, self.items, self.botin = set(), set(), set(), set(), set()
        self.simpleai, self.msg, self.string = set(), set(), set()

    def acciones(self, lista):
        for x in lista:
            nombre, a = x['accion'], x['args']
            if nombre in ('MAKE_NPC',) and a and a[0] > 0:
                (self.npcs if c.npc(a[0]) else self.monstruos).add(a[0])     # 21 tambien pone monstruos (h)
            elif nombre in ('MAKE_REVENGE_MONSTER',) and a:
                self.monstruos.add(a[0])
            elif nombre in ('CAST', 'NPC_CAST', 'SET_MAP_PARMANENT_BUFF') and a:
                self.hechizos.add(a[0])
            elif nombre in ('CREATE_ITEM', 'REMOVE_ITEM', 'CREATE_ITEM_DAY', 'GIVE_AND_BIND', 'REMOVEANDGIVE_ITEM'):
                self.items.update(a[k] for k in range(0, len(a) - 1, 2) if a[k] > 0)
            elif nombre in ('KILLTO_NEXTSTEP', 'DROP_QUESTITEM') and len(a) > 2:
                self.items.add(a[2])
            elif nombre in ('CHAT', 'NPC_CHAT'):
                self.msg.update(v for v in a[1:] if v)
            elif nombre == 'SENDNOTE' and a:
                self.string.add(a[0])
                self.msg.add(a[0])

    def eventos(self, evs):
        for e in evs.values():
            for d in e['disparadores']:
                self.acciones(d['hacer'])

    def guion(self, g):
        for n in g.values():
            if n['msg']:
                self.msg.add(n['msg'])
            for o in n['opciones']:
                if o['msg']:
                    self.msg.add(o['msg'])
            for p in n['pasos']:
                self.acciones(p.get('hacer', []))

    def cerrar(self):
        """Lo que arrastran los monstruos: sus guiones (cadena de 變換AI), hechizos, botin, llamados."""
        vistos = set()
        pila = list(self.monstruos)
        while pila:
            mid = pila.pop()
            if mid in vistos:
                continue
            vistos.add(mid)
            md = c.monstruo_datos(mid) or {}
            for k in ('攻擊法術1', '攻擊法術2', '攻擊法術3', '攻擊法術4', '補血法術1', '補血法術2', '常駐法術1', '常駐法術2', '物攻法術'):
                if _n(md.get(k)):
                    self.hechizos.add(_n(md.get(k)))
            b = (c.monstruo(mid) or {}).get('botin')
            if b:
                self.botin.add(b)
            reglas = [_n(md.get(k)) for k in ('SimAI', 'SimAI2', 'SimAI3') if _n(md.get(k)) > 0]
            while reglas:
                r = reglas.pop()
                if r in self.simpleai or r <= 0:
                    continue
                self.simpleai.add(r)
                x = c.simpleai(r) or {}
                for k in (1, 2, 3):
                    tipo, v1 = x.get(f'動作{k}'), _n(x.get(f'動作{k}值1'))
                    if tipo == '變換AI':
                        reglas.append(v1)
                    elif tipo in ('使用攻擊法術', '使用輔助法術', '使用補血法術', '發magic特效') and v1:
                        self.hechizos.add(v1)
                    elif tipo in ('招喚怪物', '產生怪物') and v1:
                        self.monstruos.add(v1)
                        pila.append(v1)
                    elif tipo == '說話':
                        self.msg.update(_n(x.get(f'動作{k}值{j}')) for j in (1, 2, 3) if _n(x.get(f'動作{k}值{j}')))
                    if _n(x.get(f'動作{k}喊話')):
                        self.msg.add(_n(x.get(f'動作{k}喊話')))
        for t in list(self.botin):
            for x in (c.botin(t) or {}).get('items') or []:
                if x.get('item'):
                    self.items.add(x['item'])


# ------------------------------------------------------------------ mapa
def mapa_json(mid, refs):
    info = c.mapa(mid) or {}
    datos = c.datos_mapa(mid)
    try:
        im = assets.info_mapa(mid)
    except Exception:
        im = {}
    objetos = []
    for r in c.q('select i, seq, clase, nombre, x, y, f from mpc_objetos where mapa=? order by i', (mid,)):
        f = json.loads(r['f'] or '[]')
        o = {'i': r['i'], 'obj': r['seq'], 'clase': r['clase'], 'nombre': r['nombre'], 'x': r['x'], 'y': r['y'],
             'tag': (f[4] >> 8) if len(f) > 4 else 0}
        if r['clase'] in ('otro', 'marca', 'casa', 'npc') and len(f) > 6 and f[6]:
            o['evento'] = f[6]
        if r['clase'] == 'npc' and len(f) > 5 and f[5]:
            o['npc'] = f[5]
        objetos.append(o)
    import parches                          # (h) eventos sin dueno en el cliente (Ruin Cave)
    for o in parches.objetos(c, mid):
        objetos.append({'i': None, 'obj': 0, 'clase': 'marca', 'nombre': o['nombre'], 'x': o['x'], 'y': o['y'],
                        'tag': 0, 'evento': o['evento'], 'parche': True})
    gens = []
    for s in c.spawns(mid):
        d = s.get('datos') or {}
        g = {'tipo': s['tipo'], 'ref': s['ref'], 'x': s['x'], 'y': s['y'], 'cantidad': s.get('cantidad') or 1,
             'radio': s.get('radio') or 0, 'reaparece_s': s.get('reaparece_s') or 0, 'dir': s.get('dir') or 0,
             'grupo': d.get('grupo') or 0, 'evento': d.get('evento') or 0, 'por_evento': bool(d.get('por_evento')),
             'una_vez': bool(d.get('una_vez')), 'dialogo': d.get('entrada') or 0, 'ruta': d.get('variante') or 0}
        pos = d.get('pos')
        if pos is None:
            pos = c.pos_generador(mid, d.get('i'))
        if pos:
            # 位置 (u16[17]): los monstruos salen en una casilla al azar de las marcas TAG-* de ese TAG
            g['pos'] = pos
            g['pos_casillas'] = [list(q) for q in c.puntos_marca(mid, pos)]
        if d.get('parche'):
            g['parche'] = True
            if d.get('tras_grupo'):
                g['tras_grupo'], g['demora'] = d['tras_grupo'], d.get('demora') or 0
        if s['tipo'] == 'monstruo':
            refs.monstruos.add(s['ref'])
        else:
            refs.npcs.add(s['ref'])
        gens.append(g)
    puntos = {}
    for r in c.q('select id, x, y from puntos where mapa=? order by id, k', (mid,)):
        puntos.setdefault(str(r['id']), []).append([r['x'], r['y']])
    rutas = {}
    for r in c.q('select id, x, y from rutas where mapa=? order by id, k', (mid,)):
        rutas.setdefault(str(r['id']), []).append([r['x'], r['y']])
    evs = eventos(mid)
    gui = guion(mid)
    refs.eventos(evs)
    refs.guion(gui)
    geo = etapas.geometria(c, mid) if etapas.es_etapa(c, mid) else {}
    return {
        'id': mid, 'nombre': info.get('nombre'), 'tipo': info.get('tipo') or '',
        'archivo': info.get('archivo'), 'musica': info.get('musica'), 'radar': datos.get('雷達圖'),
        'ancho': im.get('ancho'), 'alto': im.get('alto'), 'casilla': im.get('casilla', 32),
        'brillo': _n(datos.get('亮度')), 'clima': _n(datos.get('天氣')),
        'objetos': objetos, 'generadores': gens, 'puntos': puntos, 'rutas': rutas,
        'eventos': evs, 'guion': gui,
        'barreras': {str(k): sorted([list(p) for p in v]) for k, v in geo.items()},   # informativo (lo deriva el motor)
        'contadores': sorted(parches.CONTADORES.get(mid, ())),       # (h) grupos que cuentan vivos, quietos
        'relojes': [{'tag': o['tag'], 'evento': o.get('evento', 0), 'x': o['x'], 'y': o['y']}
                    for o in objetos if o['nombre'] == '計時器'],
    }


def instancia_json(mid, refs):
    d = etapas.datos(c, mid)
    info = c.mapa(mid) or {}
    tablas = [_n(d.get(f'副本掉寶{k}')) for k in range(1, 7) if _n(d.get(f'副本掉寶{k}'))]
    refs.botin.update(tablas)
    llave = _n(d.get('進入需求物品'))
    if llave:
        refs.items.add(llave)
    ent_x, ent_y = etapas.entrada(c, mid)
    return {
        'id': mid, 'mapa': mid, 'nombre': info.get('nombre'), 'jefe': info.get('tipo') == 'BOSS關卡',
        'texto': d.get('文字檔') or '', 'tiempo_base_s': _n(d.get('副本基本時間')),
        'entrada': {'x': ent_x, 'y': ent_y}, 'salida': {'mapa': _n(d.get('副本入口')), 'tag': _n(d.get('副本入口tag'))},
        'siguiente': _n(d.get('下一關1')) or None, 'abre': _n(d.get('開啟副本開關')) or None,
        'llave': {'item': llave, 'cantidad': max(1, _n(d.get('刪除數量'), 1))} if llave else None,
        'premio': {'exp': _n(d.get('副本經驗')), 'exp_habilidad': _n(d.get('副本經驗2')), 'oro': _n(d.get('副本金錢')),
                   'botin': tablas},
        'fin': fin_de(mid),
        'reparto': d.get('分配類型') or '', 'copias_max': _n(d.get('平行空間')),
        'pagina_mapa_mundo': next((r['id'] for r in c.q('select id, destinos from mapselect')
                                   if any(x.get('mapa') == mid for x in json.loads(r['destinos']))), None),
    }


def fin_de(mid):
    """Como termina la corrida: eventos con SHOW_SCORE_BOARD, el NPC del marcador (98 etapas) o el
    ultimo 王."""
    fin = {'eventos_marcador': sorted(etapas.eventos_jefe(c, mid)),
           'jefes': sorted({s['ref'] for s in etapas.reyes(c, mid)})}
    if etapas.puntaje_en_dialogo(c, mid):
        g = c.guion(mid)
        for s in c.spawns(mid):
            d = s.get('datos') or {}
            if s['tipo'] == 'npc' and d.get('entrada') and etapas.llega_a(g, d['entrada'], (etapas.ACC_PUNTAJE,)):
                fin['dialogo'] = {'npc': s['ref'], 'nodo': d['entrada'], 'x': s['x'], 'y': s['y'],
                                  'por_evento': bool(d.get('por_evento'))}
                break
    return fin


def tablas(refs):
    mons = {}
    for mid in sorted(refs.monstruos):
        m = c.monstruo(mid)
        if m:
            mons[str(mid)] = {'resumen': m, 'datos': c.monstruo_datos(mid)}
    hz = {}
    for h in sorted(refs.hechizos):
        r = c.hechizo(h)
        if r:
            hz[str(h)] = {'resumen': r, 'datos': c.hechizo_datos(h)}
    its = {}
    for i in sorted(refs.items):
        r = c.item(i)
        if r:
            its[str(i)] = r
    bot = {}
    for t in sorted(refs.botin):
        r = c.botin(t)
        if r:
            bot[str(t)] = r
    npcs = {}
    for n in sorted(refs.npcs):
        r = c.npc(n)
        if r:
            npcs[str(n)] = dict(r)
    sai = {str(i): c.simpleai(i) for i in sorted(refs.simpleai) if c.simpleai(i)}
    for x in its.values():
        pass
    textos = {'msg': {str(i): c.texto(i, 'msg') for i in sorted(refs.msg) if c.texto(i, 'msg')},
              'string': {str(i): c.texto(i, 'string') for i in sorted(refs.string | {835, 1929, 2251, 2252, 2253,
                                                                                    2254, 2257, 2258, 2259, 2390, 3478})
                         if c.texto(i, 'string')}}
    return {'monstruos': mons, 'hechizos': hz, 'items': its, 'botin': bot, 'npcs': npcs, 'simpleai': sai,
            'textos': textos}


def escribir(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1, default=list))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='*', type=int)
    ap.add_argument('--salida', default=str(AQUI / 'paquete'))
    a = ap.parse_args()
    sal = pathlib.Path(a.salida)
    ids = a.ids or [r['id'] for r in c.q('select id from mapas order by id') if etapas.es_etapa(c, r['id'])]
    refs = Refs()
    insts, mapas = [], set()
    for mid in ids:
        if not etapas.hay_mapa(c, mid):
            print(f'  {mid}: sin .mpc en este cliente, se salta')
            continue
        inst = instancia_json(mid, refs)
        escribir(sal / 'instancias' / f'{mid}.json', inst)
        escribir(sal / 'mapas' / f'{mid}.json', mapa_json(mid, refs))
        insts.append(mid)
        mapas.add(mid)
    refs.cerrar()
    t = tablas(refs)
    for k, v in t.items():
        escribir(sal / 'tablas' / f'{k}.json', v)
    escribir(sal / 'eventdef.json', EVD)
    escribir(sal / 'manifest.json', {
        'formato': FORMATO, 'version': VERSION, 'origen': 'Myth Angels Online (cliente local, REMAO)',
        'generado': time.strftime('%Y-%m-%d %H:%M:%S'), 'instancias': insts, 'mapas': sorted(mapas),
        'cuentas': {k: len(v) for k, v in t.items() if k != 'textos'},
        'reglas_h': {k: c.regla(k) for k in ('dif_vida', 'dif_ataque', 'dif_exp', 'dif_botin', 'etapa_vacia_s',
                                             'inst_entradas_max', 'inst_entradas_h', 'aggro_max', 'aggro_dif_nivel')},
    })
    print(f"{len(insts)} instancias -> {sal} ({', '.join(f'{k} {len(v)}' for k, v in t.items() if k != 'textos')})")


if __name__ == '__main__':
    main()
