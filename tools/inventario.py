import sys, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import extract_paks as pk
CLI = pathlib.Path(sys.argv[1])
ORDEN = ['music','data1','update','update2','update19','update20','update21','update22']
out = open(sys.argv[2], 'w')
for n in ORDEN:
    p = CLI / (n + '.pak')
    ents = pk.entradas(p)
    tops = collections.Counter()
    for e in ents:
        parts = e[0].lower().strip('/').split('/')
        tops['/'.join(parts[:2]) if len(parts) > 2 else parts[0]] += 1
    print(f'{n:10} {len(ents):6} entradas {sum(e[3] for e in ents)/2**20:9.1f} MB  metodos={collections.Counter(e[1] for e in ents)}')
    for e in ents:
        out.write(f'{n}\t{e[0]}\t{e[1]}\t{e[2]}\t{e[3]}\n')
    print('   ', ', '.join(f'{k}:{v}' for k, v in tops.most_common(25)))
