"""Muestra el guion de un NPC de un mapa: nodos alcanzables desde su entrada,
con el texto (msg.xml), las condiciones, las acciones y las opciones.

    python3 tools/guion.py 1 13           # mapa 1, nodo de entrada 13
    python3 tools/guion.py 1 --npc Cupid  # busca la entrada por nombre del NPC
"""
import argparse
import json
import os
import pathlib
import re
import sqlite3
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
import script  # noqa: E402

ACT = {1: 'STOP', 3: 'CHANGE_MAP', 4: 'SET_STEP', 7: 'ADD_PROPERTY', 9: 'REMOVE_ITEM', 10: 'CREATE_ITEM',
       12: 'LIST_REWARD', 13: 'SELECT_REWARD', 14: 'OPEN_SHOP', 15: 'CHANGE_SKILL', 17: 'SET_REBORN', 19: 'GIVE_MONEY',
       20: 'TAKE_MONEY', 22: 'OPEN_BANK', 23: 'SELECT_CLASS', 25: 'BEGIN_MESSAGE', 28: 'OPEN_REPAIR', 31: 'GENERATE',
       44: 'SET_TARGET_LIFE', 54: 'CAST', 55: 'CHAT', 66: 'MAP_SELECT', 70: 'SHOW_PIC_SP2', 71: 'LIST_REWARD2',
       73: 'SELECT_REWARD_EX2', 74: 'GIVE_REWARD_EX2', 75: 'GIVE_REWARD_EX3', 108: 'SETACHIEVEMENT', 110: 'SETJOB'}
COND = {1: 'SEX', 2: 'QUEST_STEP', 3: 'PROPERTY', 5: 'EQUIPITEM', 6: 'BAGITEM', 7: 'QUESTITEM', 8: 'EMPTYSLOTS',
        9: 'HAVE_LEARN_SKILL', 10: 'PROB', 11: 'QUEST_FINISH', 13: 'QUEST_RUNNING', 17: 'MONEY', 42: 'JOB', 72: 'ALLJOB'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mapa', type=int)
    ap.add_argument('nodo', type=int, nargs='?')
    ap.add_argument('--npc')
    ap.add_argument('--prof', type=int, default=6)
    ap.add_argument('--db', default=os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db'))
    a = ap.parse_args()
    db = sqlite3.connect(f'file:{a.db}?mode=ro', uri=True)
    tx = lambda i: (db.execute("select texto from textos where fuente='msg' and id=?", (i,)).fetchone() or [''])[0]
    g = script.Guion(db.execute('select xml from guiones where mapa=?', (a.mapa,)).fetchone()[0])
    nodo = a.nodo
    if a.npc:
        for r in db.execute("select nombre, datos from spawns where mapa=? and tipo='npc'", (a.mapa,)):
            if r[0].lower() == a.npc.lower():
                nodo = json.loads(r[1]).get('entrada')
                print(f'{r[0]}: entrada {nodo}')
                break
    vistos = set()

    def ver(nid, prof, ind=''):
        if nid in vistos or prof > a.prof or nid not in g.nodos:
            return
        vistos.add(nid)
        n = g.nodos[nid]
        t = re.sub(r'/c(\$.|\*|#\w{6})', '', tx(n.msg)).replace('\\n', ' ')[:140] if n.msg else ''
        print(f'{ind}[{nid}] {t!r}' + (f' -> {n.sig}' if n.sig else ''))
        for paso in n.pasos:
            if paso[0] == 'si':
                cs = ' Y '.join(f"{'NO ' if inv else ''}{COND.get(c, c)}{p}" for c, p, inv in paso[2])
                print(f'{ind}   si {cs} -> {paso[3]}')
            else:
                print(f'{ind}   hace ' + ', '.join(f'{ACT.get(c, c)}{p}' for c, p in paso[1]))
        for m, d in n.opciones:
            texto = re.sub(r'/c(\$.|\*|#\w{6})', '', tx(m))[:60]
            print(f'{ind}   opcion {texto!r} -> {d}')
        for paso in n.pasos:
            if paso[0] == 'si':
                ver(paso[3], prof + 1, ind + '  ')
        for m, d in n.opciones:
            ver(d, prof + 1, ind + '  ')
        if n.sig:
            ver(n.sig, prof + 1, ind + '  ')
    ver(nodo, 0)


if __name__ == '__main__':
    main()
