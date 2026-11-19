"""Arma game/content/al2tw_en.json (la traduccion provisional de la capa AL2 TW) a partir de las salidas por lote:
refs.json (k -> [(tabla, id, campo)]) y out_*.json (k -> ingles). Valida codigos de color y marcadores.

    python3 tools/al2tw_en.py <carpeta con refs.json y out_*.json>
"""
import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'game' / 'content' / 'al2tw_en.json'
CO = re.compile(r'/[cC](?:\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})|/[sS]#[0-9a-fA-F]{6}|/[iI]#[0-9a-fA-F]{16}')
PH = re.compile(r'%[-+#0]*\d*(?:\.\d+)?(?:h|l|ll|I64)?[diouxXsScfeEgG]|%\d')
CJK = re.compile(r'[㐀-鿿豈-﫿]')


def main(d):
    d = pathlib.Path(d)
    refs = json.loads((d / 'refs.json').read_text())
    fuentes = {}
    for f in d.glob('in_*.json'):
        for x in json.loads(f.read_text()):
            fuentes[str(x['k'])] = x['zh']
    en = {}
    for f in sorted(d.glob('out_*.json')):
        en.update(json.loads(f.read_text()))
    out, malos = {}, []
    for k, v in en.items():
        zh = fuentes.get(k, '')
        if not isinstance(v, str) or not v.strip() or CJK.search(v):
            malos.append((k, 'vacio o con chino'))
            continue
        if sorted(x.lower() for x in CO.findall(zh)) != sorted(x.lower() for x in CO.findall(v)) or \
                PH.findall(zh) != PH.findall(v):
            malos.append((k, 'codigos'))
            continue
        for tabla, i, campo in refs.get(k, []):
            if tabla == 'textos':
                out.setdefault('textos', {})[str(i)] = v
            else:
                out.setdefault(tabla, {}).setdefault(str(i), {})[campo] = v
    viejo = json.loads(SALIDA.read_text()) if SALIDA.exists() else {}
    for t, filas in out.items():            # suma a lo que ya estaba (las correcciones a mano en el archivo se pisan)
        viejo.setdefault(t, {}).update(filas)
    SALIDA.write_text(json.dumps(viejo, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
    print('textos:', sum(len(v) for v in viejo.values()), 'malos:', len(malos), malos[:10])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/al2tr')
