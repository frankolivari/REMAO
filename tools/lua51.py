"""Lee el bytecode de Lua 5.1 de los guiones del cliente de MAO (script/*.l: "\\x1bLuaQ") y lo escribe como
pseudo-codigo legible: cada funcion con sus constantes y sus instrucciones, con las expresiones armadas
(llamadas con sus argumentos, asignaciones a globales y tablas, saltos con su condicion). No es un
decompilador completo (no rearma if / while), pero alcanza para leer que ventanas abre cada funcion, a que
funciones game.* / window.* llama y con que valores.

    python3 tools/lua51.py script__mall.l [> mall.txt]
    python3 tools/lua51.py --resumen DIR        # por guion: funciones y las llamadas game.* que usa
"""
import struct
import sys
import pathlib
import collections

OPS = ('MOVE LOADK LOADBOOL LOADNIL GETUPVAL GETGLOBAL GETTABLE SETGLOBAL SETUPVAL SETTABLE NEWTABLE SELF ADD SUB '
       'MUL DIV MOD POW UNM NOT LEN CONCAT JMP EQ LT LE TEST TESTSET CALL TAILCALL RETURN FORLOOP FORPREP TFORLOOP '
       'SETLIST CLOSE CLOSURE VARARG').split()
BIN = {'ADD': '+', 'SUB': '-', 'MUL': '*', 'DIV': '/', 'MOD': '%', 'POW': '^'}


class Lector:
    def __init__(self, b):
        self.b, self.o = b, 0
        assert b[:4] == b'\x1bLua' and b[4] == 0x51, 'no es Lua 5.1'
        self.int_sz, self.st_sz, self.ins_sz, self.num_sz = b[7], b[8], b[9], b[10]
        self.o = 12

    def u8(self):
        v = self.b[self.o]
        self.o += 1
        return v

    def i32(self):
        v = struct.unpack_from('<i', self.b, self.o)[0]
        self.o += 4
        return v

    def st(self):
        v = struct.unpack_from('<I' if self.st_sz == 4 else '<Q', self.b, self.o)[0]
        self.o += self.st_sz
        return v

    def cad(self):
        n = self.st()
        if not n:
            return None
        s = self.b[self.o:self.o + n - 1]
        self.o += n
        return s.decode('cp950', errors='replace')

    def num(self):
        v = struct.unpack_from('<d', self.b, self.o)[0]
        self.o += 8
        return v

    def funcion(self):
        f = {'fuente': self.cad(), 'linea': self.i32(), 'fin': self.i32()}
        f['nups'], f['nparams'], f['vararg'], f['pila'] = self.u8(), self.u8(), self.u8(), self.u8()
        f['code'] = [struct.unpack_from('<I', self.b, self.o + 4 * i)[0] for i in range(self.i32())]
        self.o += 4 * len(f['code'])
        ks = []
        for _ in range(self.i32()):
            t = self.u8()
            ks.append(None if t == 0 else bool(self.u8()) if t == 1 else self.num() if t == 3 else self.cad())
        f['k'] = ks
        f['protos'] = [self.funcion() for _ in range(self.i32())]
        n = self.i32()
        self.o += 4 * n                                   # lineinfo
        f['locales'] = []
        for _ in range(self.i32()):
            f['locales'].append((self.cad(), self.i32(), self.i32()))
        f['upvals'] = [self.cad() for _ in range(self.i32())]
        return f


def lit(v):
    if isinstance(v, str):
        return repr(v)
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def pseudo(f, nombre='main', prof=0):
    """Lineas de pseudo-codigo de la funcion f (y sus anidadas)."""
    ind = '  ' * prof
    out = [f"{ind}function {nombre}({', '.join(f'a{i}' for i in range(f['nparams']))}{', ...' if f['vararg'] else ''})"]
    R = {}
    K = f['k']
    rk = lambda x: lit(K[x - 256]) if x >= 256 else R.get(x, f'r{x}')
    nombres = {}
    for i, ins in enumerate(f['code']):
        op = OPS[ins & 0x3F]
        a, c, b = (ins >> 6) & 0xFF, (ins >> 14) & 0x1FF, (ins >> 23) & 0x1FF
        bx = ins >> 14
        sbx = bx - 131071
        e = None
        if op == 'MOVE':
            R[a] = R.get(b, f'r{b}')
        elif op == 'LOADK':
            R[a] = lit(K[bx])
        elif op == 'LOADBOOL':
            R[a] = 'true' if b else 'false'
        elif op == 'LOADNIL':
            for r in range(a, b + 1):
                R[r] = 'nil'
        elif op == 'GETUPVAL':
            R[a] = f['upvals'][b] if b < len(f['upvals']) and f['upvals'][b] else f'up{b}'
        elif op == 'GETGLOBAL':
            R[a] = str(K[bx])
        elif op == 'GETTABLE':
            k = K[c - 256] if c >= 256 else None
            R[a] = f"{R.get(b, f'r{b}')}.{k}" if isinstance(k, str) and k.isidentifier() else f"{R.get(b, f'r{b}')}[{rk(c)}]"
        elif op == 'SETGLOBAL':
            e = f"{K[bx]} = {R.get(a, f'r{a}')}"
        elif op == 'SETUPVAL':
            e = f"up{b} = {R.get(a, f'r{a}')}"
        elif op == 'SETTABLE':
            e = f"{R.get(a, f'r{a}')}[{rk(b)}] = {rk(c)}"
        elif op == 'NEWTABLE':
            R[a] = '{}'
        elif op == 'SELF':
            R[a + 1] = R.get(b, f'r{b}')
            R[a] = f"{R.get(b, f'r{b}')}:{K[c - 256] if c >= 256 else rk(c)}"
        elif op in BIN:
            R[a] = f'({rk(b)} {BIN[op]} {rk(c)})'
        elif op == 'UNM':
            R[a] = f"-{R.get(b, f'r{b}')}"
        elif op == 'NOT':
            R[a] = f"not {R.get(b, f'r{b}')}"
        elif op == 'LEN':
            R[a] = f"#{R.get(b, f'r{b}')}"
        elif op == 'CONCAT':
            R[a] = ' .. '.join(R.get(r, f'r{r}') for r in range(b, c + 1))
        elif op == 'JMP':
            e = f'goto L{i + 1 + sbx}'
        elif op in ('EQ', 'LT', 'LE'):
            s = {'EQ': ('==', '~='), 'LT': ('<', '>='), 'LE': ('<=', '>')}[op]
            e = f"if {rk(b)} {s[1] if a else s[0]} {rk(c)} then skip"
        elif op == 'TEST':
            e = f"if {'not ' if c else ''}{R.get(a, f'r{a}')} then skip"
        elif op == 'TESTSET':
            e = f"if {'not ' if c else ''}{R.get(b, f'r{b}')} then skip else r{a} = {R.get(b, f'r{b}')}"
        elif op in ('CALL', 'TAILCALL'):
            fn = R.get(a, f'r{a}')
            n = (b - 1) if b else None
            args = [R.get(r, f'r{r}') for r in range(a + 1, a + 1 + (n if n is not None else 1))]
            if fn.find(':') >= 0 and args:
                args = args[1:]                       # el self de SELF
            txt = f"{fn}({', '.join(args)}{', ...' if n is None else ''})"
            nombres[fn] = nombres.get(fn, 0) + 1
            if c == 1:
                e = txt
            else:
                e = f'r{a} = {txt}'
                R[a] = f'r{a}'
                if c == 2:
                    R[a] = txt if len(txt) < 120 else f'r{a}'
                    e = f'r{a} = {txt}' if len(txt) >= 120 else None
                    if e is None:
                        R[a] = txt
            if op == 'TAILCALL':
                e = f'return {txt}'
        elif op == 'RETURN':
            e = 'return ' + ', '.join(R.get(r, f'r{r}') for r in range(a, a + b - 1)) if b > 1 else 'return'
        elif op == 'FORPREP':
            e = f"for r{a + 3} = {R.get(a, f'r{a}')}, {R.get(a + 1, f'r{a + 1}')}, {R.get(a + 2, f'r{a + 2}')} do  -- hasta L{i + 1 + sbx}"
            R[a + 3] = f'r{a + 3}'
        elif op == 'FORLOOP':
            e = f'end for (L{i + 1 + sbx})'
        elif op == 'TFORLOOP':
            e = f"for r{a + 3}.. in {R.get(a, f'r{a}')} do"
        elif op == 'SETLIST':
            e = f"{R.get(a, f'r{a}')}[...] = r{a + 1}..r{a + b}"
        elif op == 'CLOSURE':
            sub = f['protos'][bx]
            R[a] = f'function#{bx}'
            out.extend(pseudo(sub, f'function#{bx}', prof + 1))
        elif op == 'VARARG':
            R[a] = '...'
        if e:
            out.append(f'{ind}  L{i}: {e}')
    out.append(f'{ind}end')
    return out


def leer(p):
    return Lector(pathlib.Path(p).read_bytes()).funcion()


def nombrar(main):
    """Los nombres de las funciones de primer nivel (function#k seguido de SETGLOBAL nombre)."""
    out = {}
    code, K = main['code'], main['k']
    for i, ins in enumerate(code):
        if OPS[ins & 0x3F] == 'CLOSURE' and i + 1 < len(code) and OPS[code[i + 1] & 0x3F] == 'SETGLOBAL':
            out[ins >> 14] = K[code[i + 1] >> 14]
    return out


def texto(p):
    main = leer(p)
    nom = nombrar(main)
    lineas = pseudo(main)
    for k, n in nom.items():
        lineas = [x.replace(f'function#{k}(', f'{n}(', 1) if x.strip().startswith(f'function function#{k}(') else x
                  for x in lineas]
    return '\n'.join(lineas)


def llamadas(f, out):
    K = f['k']
    for i, ins in enumerate(f['code']):
        if OPS[ins & 0x3F] == 'GETTABLE':
            pass
    # globales y campos usados (game.xxx, window.xxx)
    R = {}
    for ins in f['code']:
        op = OPS[ins & 0x3F]
        a, c, b, bx = (ins >> 6) & 0xFF, (ins >> 14) & 0x1FF, (ins >> 23) & 0x1FF, ins >> 14
        if op == 'GETGLOBAL':
            R[a] = K[bx]
        elif op == 'GETTABLE' and c >= 256 and R.get(b) in ('game', 'window', 'item', 'skill', 'pet', 'player'):
            out[f'{R[b]}.{K[c - 256]}'] += 1
            R[a] = None
        elif op in ('MOVE',):
            R[a] = R.get(b)
        else:
            R.pop(a, None)
    for p in f['protos']:
        llamadas(p, out)


if __name__ == '__main__':
    if sys.argv[1] == '--resumen':
        for p in sorted(pathlib.Path(sys.argv[2]).glob('script__*.l')):
            main = leer(p)
            c = collections.Counter()
            llamadas(main, c)
            print(f"== {p.name}: {len(nombrar(main))} funciones; " + ', '.join(f'{k}' for k, _ in c.most_common(40)))
    else:
        print(texto(sys.argv[1]))
