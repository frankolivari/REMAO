"""Corre el efecto (Jugador._efecto -> aplicar) de TODAS las habilidades activas de jugador (las de las ventanas,
2nd Job y los secretos, cada una en su primer nivel) dentro del proceso, sin WebSocket: un personaje y un monstruo
de prueba en un mapa. Anota las que el servidor no sabe hacer ("its effect is not implemented yet") y las que tiran
una excepcion.

    python3 game/tests/auditar_efectos.py [--salida efectos.json] [--todos-los-niveles]
Termina con FALLOS: N (excepciones + sin efecto).
"""
import argparse
import collections
import json
import pathlib
import sys
import traceback

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
sys.path.insert(0, str(RAIZ / 'server'))
import mao  # noqa: E402,F401
import character as _pj  # noqa: E402
import habilidades as _hab  # noqa: E402
from content import Contenido  # noqa: E402
from world import Jugador, Monstruo, Mundo  # noqa: E402


class Partidas:
    def es_gm(self, u):
        return True


class Sesion:
    def __init__(self, p):
        self.p, self.msgs, self.avisos = p, [], []
        self.reclutando = None

    def mandar(self, m):
        self.msgs.append(m)
        if m.get('t') == 'aviso':
            self.avisos.append(m.get('texto', ''))

    def aviso(self, texto, tipo='info'):
        self.avisos.append(texto)

    def actualizar_apariencia(self, avisar=True):
        pass

    def al_morir(self):
        pass

    def en_casilla(self, x, y):
        pass

    def pisar(self, x, y):
        pass

    def revivir_aqui(self, *a, **k):
        return True

    def evento(self, *a, **k):
        pass

    def contar_muerte(self, *a, **k):
        pass

    def habilidad_cambio(self):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--salida')
    ap.add_argument('--todos-los-niveles', action='store_true')
    a = ap.parse_args()
    c = Contenido()
    mundo = Mundo(c, Partidas())
    mapa = mundo.mapa(2)
    blanco = c.q1("select id from monstruos where agresivo=0 and hp>=200000 and nombre!='' and nivel<=60 order by hp limit 1")['id']
    m = c.monstruo(blanco)
    idx = _hab.indice(c)
    res, por_formula = {}, collections.Counter()
    for g, info in sorted(idx['grupos'].items()):
        if info['pasiva']:
            continue
        niveles = sorted(info['niveles']) if a.todos_los_niveles else [info['min']]
        for lv in niveles:
            hz = info['niveles'][lv]['id']
            d = c.hechizo_datos(hz) or {}
            h = c.hechizo(hz) or {}
            if not d:
                continue
            p = _pj.nuevo(c, 'Auditor', 'g', 0, 0, 0, info['clase'] if info['clase'] in (1, 2, 3, 4, 13, 16) else 1)
            p['clase'] = info['clase'] or 1
            p['nivel'] = 200
            s = Sesion(p)
            j = Jugador(mapa, s, p)
            j.x, j.y = 100.0, 100.0
            mapa.poner(j, avisar=False)
            mo = Monstruo(mapa, {'datos': {'suelto': True}, 'radio': 2, 'ref': m['id'], 'x': 102, 'y': 100}, m, 102.0, 100.0)
            mapa.poner(mo, avisar=False)
            obj = d.get('對象', '')
            ataque = d.get('攻擊型') == _hab.SI
            t = mo if ataque or obj == '角色' and d.get('不能對怪物施放') != _hab.SI and ataque else (j if obj != '屍體' else None)
            if obj == '屍體':
                r = 'revivir (necesita un jugador caido)'
            else:
                try:
                    j._efecto(hz, d, h, t, (mo.x, mo.y) if obj.startswith('地面') or ataque else (j.x, j.y), mapa)
                    tipos = {x.get('t') for x in s.msgs}
                    if any('not implemented' in x for x in s.avisos):
                        r = 'SIN EFECTO'
                    elif ataque and not tipos & {'golpe', 'efecto_suelo', 'efecto', 'pos', 'aparece', 'estados', 'efectos'} \
                            and not d.get('消耗法術') and not any(
                                (c.hechizo_datos(_hab._n(d.get('轉嫁法術' + k))) or {}).get('消耗法術') for k in ('', '2', '3', '4')):
                        # (los que piden un estado antes, 消耗法術, como las posturas del Magic Gunner, no pegan solos)
                        r = 'ATAQUE SIN GOLPE ' + str(sorted(tipos))
                    else:
                        r = 'ok'
                except Exception:  # noqa: BLE001
                    r = 'EXCEPCION ' + traceback.format_exc().strip().splitlines()[-1]
            mapa.quitar(j)
            mapa.quitar(mo)
            res[f'{g}:{lv}'] = {'grupo': g, 'nombre': info['nombre'], 'hz': hz, 'clase': info['clase'],
                                'secreta': info['secreta'], 'columna': info['columna'], 'formula': d.get('公式'),
                                'objeto': obj, 'r': r}
            if r != 'ok':
                por_formula[(d.get('公式'), obj, r[:30])] += 1
    malos = {k: v for k, v in res.items() if v['r'].startswith(('SIN', 'EXC', 'ATAQUE'))}
    print(f'{len(res)} habilidades activas probadas; ok {sum(1 for v in res.values() if v["r"] == "ok")}; '
          f'sin efecto {sum(1 for v in malos.values() if v["r"] == "SIN EFECTO")}; '
          f'excepciones {sum(1 for v in malos.values() if v["r"].startswith("EXC"))}')
    for k, v in por_formula.most_common(30):
        print('  ', k, v)
    for k, v in list(malos.items())[:60]:
        print('  ', k, v['nombre'], v['formula'], v['objeto'], v['r'])
    if a.salida:
        pathlib.Path(a.salida).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print('\nFALLOS:', len(malos))
    return 1 if malos else 0


if __name__ == '__main__':
    sys.exit(main())
