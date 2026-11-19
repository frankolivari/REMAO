"""Cherubian Academy (q_and_a.l): las preguntas de opcion multiple (61230, a cualquier hora) y el Verdadero / Falso
(61355, con horario, en el mapa 173). Ver docs/re/notas_preguntas.md.

Lo del cliente o de los datos (y aca igual):
- Las preguntas y respuestas (qaquestion + serv_qaquestion, tfquestion + serv_tfquestion; las 關閉 no salen); el reloj de
  10 s y la respuesta 100 al agotarse; la permutacion de las opciones la pone el servidor.
- MAO no ofrece el modo practica (3835; 61406 solo trae Normal mode): cada respuesta cuesta plata (el cliente pide >= 100;
  3605) salvo con "Pick one of two" o "Percentage". Funciones: must-win 5 AG, dos opciones 3 AG, porcentaje 1 AG (3528);
  Add points 100 AG = +20 % (una vez, 3572); "Choose to receive" EXP o EXP de habilidad.
- La ruleta de 16 casillas y lo que dice cada una (61244..61259): 0 doble, 2 +10, 3 +1, 5 x3 / resta, 8 todos los que
  responden se reparten los World points, 10 World points / 2, 11 World points x 2, 13 los que aciertan se los reparten;
  las demas no hacen nada. World points: +1 cada vez que alguien acierta seguido.
- Rachas: los estados 3929-3938 (10/20/30/45/60/80/120/180/300/500 seguidas, 2 h) que el Angel del mapa 173 canjea.
- T/F: horario de server__questioncontrol (inscripcion a las 18:54 por 5 min, empieza 19:00; sabados y domingos tambien a
  las 10:00), nivel 20-150, 10.000 de plata y al mapa 173 (25989), 30 preguntas (25986), must-win y cambiar 5 AG (tooltips
  61359 / 61360), Add points 50 AG +20 %, el bono por gente (人數加成: 10 -> 1 %, 50 -> 7 %, 100 -> 20 %, 500 -> 200 %),
  la salida con la accion 121.
Lo que decidia el servidor original y aca son reglas (h): puntos por acierto (qa_puntos), plata por respuesta
(qa_costo), cuantos puntos dan de EXP / EXP de habilidad (qa_exp, qa_exp_hab, x nivel), la casilla de la ruleta (pareja),
la EXP del T/F por acierto (tf_exp, tf_exp_hab, x nivel), el bono de racha del T/F (= la racha maxima en %, como el
ejemplo de la ventana 61370: 16 -> 16 %), la nota (0-4 por aciertos) y que la inscripcion del T/F lleve al mapa 173.
"""
import json
import random
import time

RACHAS = [10, 20, 30, 45, 60, 80, 120, 180, 300, 500]
ESTADO_RACHA = 3929                       # 3929..3938 "Solve N questions in a row"
FUNC_AG = {1: 5, 2: 3, 3: 1}
SUMAR_AG_QA, SUMAR_AG_TF = 100, 50
CASILLAS = 16
T_PREGUNTA = 10
MAPA_TF = 173
TF_PREGUNTAS = 30
TF_COSTO = 10000


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _hoy():
    return time.strftime('%Y-%m-%d')


def nombres_iconos(c, textos):
    """Los "/i#NNNNNN..." de las preguntas son iconos de objetos (el 原型介面 de item.xml): el nombre del primer objeto
    con ese icono, para el tooltip y la etiqueta de la interfaz moderna."""
    import re
    out = {}
    for t in textos:
        for n in re.findall(r'/i#(\d{6})', str(t or '')):
            ic = int(n)
            if ic not in out:
                r = c._c(('icono_item', ic), lambda: c.q1('select nombre from items where icono=? order by id limit 1', (ic,)))
                if r:
                    out[ic] = r['nombre']
    return out


def preguntas(c, tipo):
    def f():
        return {r['id']: json.loads(r['datos']) for r in c.q('select id, datos from preguntas where tipo=?', (tipo,))
                if not json.loads(r['datos']).get('cerrada')}
    return c._c(('preguntas', tipo), f)


def horarios(c):
    return c._c(('preguntas_horario',), lambda: [json.loads(r['datos']) for r in c.q('select datos from preguntas_horario')])


# ======================================================================== opcion multiple
class QA:
    """Lo compartido: World points, el ranking del dia, los porcentajes de cada pregunta y quienes estan jugando."""
    def __init__(self):
        self.mundo_pts = 0
        self.ranking = {}            # dia -> {nombre: puntos}
        self.pct = {}                # qid -> [n1, n2, n3, n4] (por opcion original)
        self.jugando = set()


def qa_de(mundo):
    if not hasattr(mundo, 'qa'):
        mundo.qa = QA()
    return mundo.qa


def _estado(p):
    d = p.setdefault('qa', {})
    if d.get('dia') != _hoy():
        d.update({'dia': _hoy(), 'hoy': 0, 'puntos_hoy': 0})
    for k in ('sin_cobrar', 'aciertos', 'racha', 'racha_max', 'sumado', 'previo'):
        d.setdefault(k, 0)
    return d


def _ranking(s):
    q = qa_de(s.mundo)
    r = q.ranking.get(_hoy(), {})
    return [[n, v] for n, v in sorted(r.items(), key=lambda x: -x[1])[:10]]


def _vista(s, abrir=False):
    q, d = qa_de(s.mundo), _estado(s.p)
    st = getattr(s, 'qa', None) or {}
    return {'t': 'qa', 'abrir': abrir, 'modo': 2, 'mundo': q.mundo_pts, 'hoy': d['hoy'], 'puntos_hoy': d['puntos_hoy'],
            'sin_cobrar': d['sin_cobrar'], 'puntos': st.get('puntos', 0), 'racha': d['racha'],
            'ranking': _ranking(s), 'jugadores': sorted(o.p['nombre'] for o in q.jugando if getattr(o, 'p', None)),
            'ag': s.mundo.partidas.ag(s.usuario), 'oro': _n(s.p.get('oro'))}


def unirse(s):
    q = qa_de(s.mundo)
    if getattr(s, 'qa', None) is not None:
        return s.aviso(s.c.s(3625), 'malo')
    s.qa = {'qid': None, 'token': 0, 'puntos': 0}
    for o in q.jugando:
        o.aviso(s.c.s(3555, s.p['nombre']), 'sistema')
    q.jugando.add(s)
    s.mandar(_vista(s, abrir=True))
    _programar(s, 2)


def salir(s, avisar=True):
    q = qa_de(s.mundo)
    if getattr(s, 'qa', None) is None:
        return
    s.qa = None
    q.jugando.discard(s)
    for o in q.jugando:
        o.aviso(s.c.s(3556, s.p['nombre']), 'sistema')
    if avisar:
        s.mandar({'t': 'qa_cerrar'})


def _programar(s, seg):
    st = s.qa
    st['token'] += 1
    tk = st['token']

    def f():
        if getattr(s, 'qa', None) is st and st['token'] == tk and s.j:
            ronda(s)
    s.mundo.programar(seg, f)


def ronda(s):
    """UpdateData2 106 (la ruleta) y op 370 (la pregunta con su permutacion); 10 s de reloj."""
    c, q, st = s.c, qa_de(s.mundo), s.qa
    tabla = preguntas(c, 'qa')
    if not tabla:
        return
    desde = st.get('casilla', 0)
    casilla = random.randrange(CASILLAS)
    if casilla == 10:
        q.mundo_pts //= 2
    elif casilla == 11:
        q.mundo_pts *= 2
    qid = random.choice([i for i in tabla if i not in st.get('vistas', [])[-50:]] or list(tabla))
    perm = random.sample([1, 2, 3, 4], 4)
    st.update({'qid': qid, 'perm': perm, 't0': time.time(), 'respondida': False, 'funcion': 0, 'casilla': casilla})
    st.setdefault('vistas', []).append(qid)
    d = tabla[qid]
    s.mandar({'t': 'qa_ronda', 'desde': desde, 'hasta': casilla, 'mundo': q.mundo_pts})
    ops = [d['op'][k - 1] for k in perm]
    s.mandar({'t': 'qa_pregunta', 'qid': qid, 'texto': d['q'], 'op': ops, 'segs': T_PREGUNTA,
              'mundo': q.mundo_pts, 'iconos': nombres_iconos(c, [d['q'], *ops])})
    tk = st['token'] = st['token'] + 1

    def vence():
        if getattr(s, 'qa', None) is st and st['token'] == tk and not st['respondida']:
            responder(s, qid, 100)
    s.mundo.programar(T_PREGUNTA + 1.5, vence)


def funcion(s, f):
    """[85][1/2/3]: must-win (5 AG), dos opciones (3 AG), porcentaje (1 AG); una por pregunta."""
    c, st = s.c, getattr(s, 'qa', None)
    f = _n(f)
    if not st or not st.get('qid') or st['respondida'] or f not in FUNC_AG or st['funcion']:
        return
    pt = s.mundo.partidas
    if pt.ag(s.usuario) < FUNC_AG[f] or pt.sumar_ag(s.usuario, -FUNC_AG[f]) is None:
        return s.aviso(c.s(3528), 'malo')
    s.mandar(s._mall_saldos())
    st['funcion'] = f
    resp = preguntas(c, 'qa')[st['qid']]['resp']
    out = {'t': 'qa_funcion', 'f': f}
    if f == 2:                                   # quedan la correcta y una incorrecta al azar
        malas = [i + 1 for i, k in enumerate(st['perm']) if k != resp]
        out['quitar'] = random.sample(malas, 2)
    elif f == 3:
        cuenta = qa_de(s.mundo).pct.get(st['qid'], [0, 0, 0, 0])
        tot = max(1, sum(cuenta))
        out['pct'] = [round(100 * cuenta[k - 1] / tot) for k in st['perm']]
    s.mandar(out)


def responder(s, qid, boton):
    """[86][qid][boton 1..4 | 100 = se acabo el tiempo] -> op 374."""
    c, q, st = s.c, qa_de(s.mundo), getattr(s, 'qa', None)
    if not st or st.get('qid') != _n(qid) or st['respondida']:
        return
    boton = _n(boton)
    if boton != 100 and time.time() - st['t0'] > T_PREGUNTA + 2:
        boton = 100
    costo = _n(c.regla('qa_costo'))
    if boton != 100 and st['funcion'] not in (2, 3) and costo:
        if _n(s.p.get('oro')) < costo:
            return s.aviso(c.s(3605), 'malo')
        s.p['oro'] = _n(s.p.get('oro')) - costo
    st['respondida'] = True
    d = _estado(s.p)
    preg = preguntas(c, 'qa')[st['qid']]
    resp = preg['resp']
    correcta = st['perm'].index(resp) + 1
    bien = boton != 100 and (st['funcion'] == 1 or st['perm'][boton - 1] == resp)
    if 1 <= boton <= 4:
        cnt = q.pct.setdefault(st['qid'], [0, 0, 0, 0])
        cnt[st['perm'][boton - 1] - 1] += 1
    base = _n(c.regla('qa_puntos'))
    cas = st['casilla']
    pts = 0
    if bien:
        pts = base * (2 if cas == 0 else 3 if cas == 5 else 1) + (10 if cas == 2 else 1 if cas == 3 else 0)
        if d['racha'] >= 1:
            q.mundo_pts += 1                     # 61260: "continues to answer correctly"
        if cas == 13:                            # los que aciertan se reparten los World points
            pts += q.mundo_pts
            q.mundo_pts = 0
        d['racha'] = min(500, d['racha'] + 1)
        d['racha_max'] = max(d['racha_max'], d['racha'])
        d['aciertos'] += 1
        if d['racha'] in RACHAS:
            _racha(s, RACHAS.index(d['racha']))
        if preg.get('logro'):
            import logros as _logros
            _logros.dar(s, preg['logro'])
    else:
        if cas == 5 and boton != 100:
            pts = -base * 3
        d['racha'] = 0
    if cas == 8 and boton != 100:                # todos los que responden se reparten los World points
        pts += q.mundo_pts
        q.mundo_pts = 0
    d['hoy'] += 1
    st['puntos'] = max(0, st['puntos'] + pts)
    d['puntos_hoy'] = max(0, d['puntos_hoy'] + pts)
    d['sin_cobrar'] = max(0, d['sin_cobrar'] + pts)
    q.ranking.setdefault(_hoy(), {})[s.p['nombre']] = d['puntos_hoy']
    s.mandar({'t': 'qa_resultado', 'bien': bien, 'correcta': correcta, 'racha': d['racha'], 'hoy': d['hoy'],
              'puntos': st['puntos'], 'puntos_hoy': d['puntos_hoy'], 'sin_cobrar': d['sin_cobrar'], 'pts': pts,
              'mundo': q.mundo_pts, 'oro': _n(s.p.get('oro'))})
    s.mandar(_vista(s))
    _programar(s, 3)


def _racha(s, k):
    hz = ESTADO_RACHA + k
    d = s.c.hechizo_datos(hz)
    if not d:
        return
    import habilidades as _hab
    b = _hab.poner_buff(s.c, s.p, hz, d)
    b['hasta'] = time.time() + 7200              # "2 hours" (25991)
    s.aviso(s.c.hechizo(hz)['nombre'], 'sistema')
    if s.j:
        s.j.recalcular()
        s.j._mandar_buffs()


def _premio(c, p, total):
    nv = _n(p.get('nivel'), 1)
    return int(total * _n(c.regla('qa_exp')) * nv), int(total * _n(c.regla('qa_exp_hab')) * nv)


def premios(s):
    """[85][13] -> op 377 (61341)."""
    c, d = s.c, _estado(s.p)
    if d['sin_cobrar'] <= 0:
        return s.aviso(c.s(3573), 'malo')
    bono = d['sin_cobrar'] * 20 // 100 if d['sumado'] else 0
    total = d['sin_cobrar'] + bono
    exp, hexp = _premio(c, s.p, total)
    s.mandar({'t': 'qa_premios', 'previo': d['previo'], 'aciertos': d['aciertos'], 'puntos': d['sin_cobrar'], 'bono': bono,
              'total': total, 'racha_max': d['racha_max'], 'exp': exp, 'exp_hab': hexp, 'sumado': bool(d['sumado'])})


def sumar(s):
    """[85][14]: Add points, 100 AG, +20 %."""
    c, d = s.c, _estado(s.p)
    if d['sin_cobrar'] <= 0 or d['sumado']:
        return s.aviso(c.s(3572), 'malo')
    pt = s.mundo.partidas
    if pt.ag(s.usuario) < SUMAR_AG_QA or pt.sumar_ag(s.usuario, -SUMAR_AG_QA) is None:
        return s.aviso(c.s(3528), 'malo')
    s.mandar(s._mall_saldos())
    d['sumado'] = 1
    premios(s)


def cobrar(s, cual):
    """[85][15] EXP / [85][16] EXP de habilidad."""
    c, d = s.c, _estado(s.p)
    if d['sin_cobrar'] <= 0:
        return s.aviso(c.s(3573), 'malo')
    total = d['sin_cobrar'] + (d['sin_cobrar'] * 20 // 100 if d['sumado'] else 0)
    exp, hexp = _premio(c, s.p, total)
    if _n(cual) == 2:
        import habilidades as _hab
        _hab.ganar_exp(c, s.p, hexp)
        s.aviso(f'Skill EXP +{hexp:,}', 'sistema')
        s.mandar(_hab.vista(c, s.p))
    else:
        s.dar_exp(exp)
    d['previo'] += d['sin_cobrar']
    d.update({'sin_cobrar': 0, 'aciertos': 0, 'racha_max': 0, 'sumado': 0})
    s.mandar({'t': 'qa_premios_fin'})
    if getattr(s, 'qa', None) is not None:
        s.mandar(_vista(s))


# ======================================================================== verdadero / falso
class TF:
    def __init__(self):
        self.fase = None             # None | 'inscripcion' | 'juego' | 'fin'
        self.hasta = 0
        self.fila = None
        self.inscriptos = {}         # sesion -> {resp, racha, racha_max, aciertos, bloques, funcion, cambios}
        self.n = 0
        self.qids = []
        self.qid = None
        self.t0 = 0
        self.aviso2 = False


def tf_de(mundo):
    if not hasattr(mundo, 'tf'):
        mundo.tf = TF()
    return mundo.tf


def instalar(mundo):
    """Revisa el horario cada 20 s (server__questioncontrol)."""
    def mirar():
        try:
            _mirar(mundo)
        finally:
            mundo.programar(20, mirar)
    mundo.programar(5, mirar)


def _mirar(mundo, forzar=None):
    tf = tf_de(mundo)
    if tf.fase is not None:
        return
    lt = time.localtime()
    dia = (lt.tm_wday + 1) % 7                    # 星期幾舉辦: 0 domingo .. 6 sabado
    for h in horarios(mundo.c):
        if _n(h.get('星期幾舉辦'), -1) != dia:
            continue
        ini = _n(h.get('幾點開始報名')) * 60 + _n(h.get('幾分開始報名'))
        ahora = lt.tm_hour * 60 + lt.tm_min
        if ini <= ahora < ini + _n(h.get('開放報名分鐘'), 5):
            empezar_inscripcion(mundo, h, minutos=ini + _n(h.get('開放報名分鐘'), 5) - ahora)
            return


def empezar_inscripcion(mundo, h=None, minutos=5):
    tf = tf_de(mundo)
    if tf.fase is not None:
        return
    h = h or (horarios(mundo.c) or [{}])[0]
    tf.fase, tf.fila, tf.hasta, tf.inscriptos, tf.aviso2 = 'inscripcion', h, time.time() + minutos * 60, {}, False
    for j in list(mundo.jugadores()):
        s = j.sesion
        if _puede(s, h):
            s.mandar({'t': 'tf_aviso', 'a': 1, 'min': minutos})
            s.aviso(s.c.s(3627), 'sistema')

    def paso():
        if tf.fase != 'inscripcion':
            return
        resta = tf.hasta - time.time()
        if resta <= 120 and not tf.aviso2:
            tf.aviso2 = True
            for j in list(mundo.jugadores()):
                if _puede(j.sesion, tf.fila):
                    j.sesion.aviso(mundo.c.s(3628), 'sistema')
        if resta <= 0:
            for j in list(mundo.jugadores()):
                j.sesion.mandar({'t': 'tf_aviso', 'a': 4})
                if j.sesion in tf.inscriptos:
                    j.sesion.aviso(mundo.c.s(3629), 'sistema')
            return empezar_juego(mundo)
        mundo.programar(5, paso)
    mundo.programar(5, paso)


def _puede(s, h):
    nv = _n(s.p.get('nivel')) if getattr(s, 'p', None) else 0
    return _n((h or {}).get('最低等級'), 20) <= nv <= _n((h or {}).get('最高等級'), 150)


def inscribirse(s):
    """[89][0]: nivel, 10.000 de plata y al mapa 173 (25989)."""
    c, tf = s.c, tf_de(s.mundo)
    if tf.fase != 'inscripcion':
        return s.aviso(c.s(3526).replace('\\n', ' '), 'malo')
    if s in tf.inscriptos:
        return s.aviso(c.s(3582), 'malo')
    if not _puede(s, tf.fila):
        return s.aviso(c.s(3524), 'malo')
    if _n(s.p.get('oro')) < TF_COSTO:
        return s.aviso(c.s(3523), 'malo')
    s.p['oro'] = _n(s.p.get('oro')) - TF_COSTO
    tf.inscriptos[s] = {'resp': None, 'racha': 0, 'racha_max': 0, 'aciertos': 0, 'bloques': [0, 0, 0], 'funcion': 0,
                        'cobrado': False, 'sumado': False}
    s.mandar({'t': 'tf_aviso', 'a': 2})
    if s.j and s.j.mapa.id != MAPA_TF:
        s.p['tf_vuelta'] = [s.j.mapa.id, round(s.j.x), round(s.j.y)]
        s.viajar(_n(tf.fila.get('活動地圖'), MAPA_TF), 0)
    _gente(s.mundo)


def _bono_gente(tf):
    n, pct = len(tf.inscriptos), 0
    for k in (1, 2, 3, 4):
        if n >= _n(tf.fila.get(f'人數加成{k}人數'), 10 ** 9):
            pct = _n(tf.fila.get(f'人數加成{k}倍率'))
    return pct


def _gente(mundo):
    tf = tf_de(mundo)
    for s in list(tf.inscriptos):
        s.mandar({'t': 'tf_gente', 'gente': len(tf.inscriptos), 'pct': _bono_gente(tf)})


def empezar_juego(mundo):
    tf = tf_de(mundo)
    tabla = preguntas(mundo.c, 'tf')
    if not tf.inscriptos or not tabla:
        tf.fase = None
        return
    tf.fase, tf.n = 'juego', 0
    tf.qids = random.sample(list(tabla), min(_n(mundo.c.regla('tf_preguntas')) or TF_PREGUNTAS, len(tabla)))
    mundo.programar(3, lambda: _tf_pregunta(mundo))


def _tf_pregunta(mundo):
    tf = tf_de(mundo)
    if tf.fase != 'juego':
        return
    tf.inscriptos = {s: v for s, v in tf.inscriptos.items() if s.j and s.j.mapa.id == MAPA_TF}
    if not tf.inscriptos:
        tf.fase = None
        return
    if tf.n >= len(tf.qids):
        return _tf_fin(mundo)
    tf.qid = tf.qids[tf.n]
    tf.n += 1
    tf.t0 = time.time()
    texto = preguntas(mundo.c, 'tf')[tf.qid]['q']
    for s, v in tf.inscriptos.items():
        v['resp'], v['funcion'] = None, 0
        s.mandar({'t': 'tf_pregunta', 'qid': tf.qid, 'n': tf.n, 'texto': texto, 'segs': T_PREGUNTA,
                  'iconos': nombres_iconos(s.c, [texto])})
    mundo.programar(T_PREGUNTA + 1, lambda n=tf.n: _tf_cerrar(mundo, n))


def _tf_cerrar(mundo, n):
    tf = tf_de(mundo)
    if tf.fase != 'juego' or tf.n != n:
        return
    bien = preguntas(mundo.c, 'tf')[tf.qid]['resp']
    for s, v in tf.inscriptos.items():
        ok = v['funcion'] == 1 or (v['resp'] is not None and v['resp'] == bien)
        if ok:
            v['aciertos'] += 1
            v['racha'] += 1
            v['racha_max'] = max(v['racha_max'], v['racha'])
            v['bloques'][(n - 1) // 10] += 1
        else:
            v['racha'] = 0
        s.mandar({'t': 'tf_resultado', 'bien': ok, 'correcta': 'O' if bien else 'X'})
    mundo.programar(3, lambda: _tf_pregunta(mundo))


def tf_responder(s, a):
    """[89][1] O / [89][2] X / [89][4] must-win / [89][3] cambiar (5 AG cada funcion)."""
    c, tf = s.c, tf_de(s.mundo)
    v = tf.inscriptos.get(s)
    a = _n(a)
    if tf.fase != 'juego' or not v or time.time() - tf.t0 > T_PREGUNTA + 1:
        return
    if a in (1, 2):
        if v['resp'] is not None:
            return
        v['resp'] = a == 1
    elif a in (3, 4):
        if (a == 3 and v['resp'] is None) or v['funcion'] == 1:
            return
        pt = s.mundo.partidas
        costo = _n(c.regla('tf_funcion_ag'))
        if pt.ag(s.usuario) < costo or pt.sumar_ag(s.usuario, -costo) is None:
            return s.aviso(c.s(3528), 'malo')
        s.mandar(s._mall_saldos())
        if a == 4:
            v['funcion'] = 1
            v['resp'] = preguntas(c, 'tf')[tf.qid]['resp']
        else:
            v['resp'] = not v['resp']
    else:
        return
    s.mandar({'t': 'tf_elegida', 'sel': 0 if v['resp'] else 1})


def _nota(aciertos):
    """(h) 0-4 (icono 60104..60100)."""
    return 4 if aciertos >= 28 else 3 if aciertos >= 24 else 2 if aciertos >= 18 else 1 if aciertos >= 10 else 0


def _tf_premio(c, s, v, tf):
    nv = _n(s.p.get('nivel'), 1)
    pct = 100 + v['racha_max'] + _bono_gente(tf) + (20 if v['sumado'] else 0)
    return (int(v['aciertos'] * _n(c.regla('tf_exp')) * nv * pct / 100),
            int(v['aciertos'] * _n(c.regla('tf_exp_hab')) * nv * pct / 100))


def _tf_vista_fin(c, s, v, tf):
    exp, hexp = _tf_premio(c, s, v, tf)
    return {'t': 'tf_fin', 'aciertos': v['aciertos'], 'racha_max': v['racha_max'], 'racha_pct': v['racha_max'],
            'gente_pct': _bono_gente(tf), 'funcion_pct': 20 if v['sumado'] else 0, 'nota': _nota(v['aciertos']),
            'exp': exp, 'exp_hab': hexp, 'bloques': [b * 10 for b in v['bloques']], 'cobrado': v['cobrado']}


def _tf_fin(mundo):
    tf = tf_de(mundo)
    tf.fase = 'fin'
    for s, v in tf.inscriptos.items():
        s.mandar({'t': 'tf_aviso', 'a': 5})
        s.mandar(_tf_vista_fin(mundo.c, s, v, tf))
    # los premios se pueden cobrar hasta la proxima inscripcion
    mundo.programar(600, lambda: setattr(tf, 'fase', None) if tf.fase == 'fin' else None)


def tf_sumar(s):
    c, tf = s.c, tf_de(s.mundo)
    v = tf.inscriptos.get(s)
    if tf.fase != 'fin' or not v or v['sumado'] or v['cobrado']:
        return s.aviso(c.s(3572), 'malo')
    pt = s.mundo.partidas
    if pt.ag(s.usuario) < SUMAR_AG_TF or pt.sumar_ag(s.usuario, -SUMAR_AG_TF) is None:
        return s.aviso(c.s(3528), 'malo')
    s.mandar(s._mall_saldos())
    v['sumado'] = True
    s.mandar(_tf_vista_fin(c, s, v, tf))


def tf_cobrar(s):
    c, tf = s.c, tf_de(s.mundo)
    v = tf.inscriptos.get(s)
    if tf.fase != 'fin' or not v or v['cobrado']:
        return s.aviso(c.s(3573), 'malo')
    exp, hexp = _tf_premio(c, s, v, tf)
    v['cobrado'] = True
    if exp:
        s.dar_exp(exp)
    if hexp:
        import habilidades as _hab
        _hab.ganar_exp(c, s.p, hexp)
        s.aviso(f'Skill EXP +{hexp:,}', 'sistema')
        s.mandar(_hab.vista(c, s.p))
    s.mandar({'t': 'tf_cerrar'})


def tf_salir(s):
    """Accion 121 LEAVE_TF: sale del evento y vuelve adonde estaba (h)."""
    tf = tf_de(s.mundo)
    tf.inscriptos.pop(s, None)
    s.mandar({'t': 'tf_cerrar'})
    v = s.p.pop('tf_vuelta', None)
    if v and v[0] != MAPA_TF:
        s.entrar_mapa(v[0], v[1], v[2])
        return True
    r = s.p.get('revivir') or {}
    if r.get('mapa'):
        s.entrar_mapa(r['mapa'], r.get('x'), r.get('y'))
        return True
    return s.viajar(s.c.regla('mapa_revivir'), s.c.regla('punto_revivir'))


def al_salir(s):
    salir(s, avisar=False)
    tf_de(s.mundo).inscriptos.pop(s, None)


import content as _contenido
for _k, _v in {'qa_puntos': 10, 'qa_costo': 100, 'qa_exp': 5, 'qa_exp_hab': 1, 'tf_exp': 50, 'tf_exp_hab': 10,
               'tf_funcion_ag': 5, 'tf_preguntas': TF_PREGUNTAS}.items():
    _contenido.REGLAS.setdefault(_k, _v)
