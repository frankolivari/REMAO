"""La musica y los sonidos del mundo propio, sintetizados (numpy + scipy) y guardados en Ogg Vorbis con ffmpeg.

    python3 tools/sonido/sintetizar.py            # todo
    python3 tools/sonido/sintetizar.py sonidos    # solo los efectos

Musica: game/mundo/arte/audio/music/{town,forest,steppe,crypt}.ogg (temas en bucle compuestos con reglas simples:
una progresion de acordes, un bajo, un arpegio y una melodia sobre la escala del tema). Sonidos:
game/mundo/arte/audio/sound/*.ogg (armas, golpes, monstruos, quejidos, avisos).
"""
import math
import pathlib
import subprocess
import sys
import tempfile
import wave

import numpy as np
from scipy.signal import lfilter, butter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
AUDIO = RAIZ / 'game' / 'mundo' / 'arte' / 'audio'
SR = 32000


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=0.005, d=0.1, s=0.6, r=0.2, total=None):
    """ADSR sobre n muestras."""
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    S = max(0, n - A - D - R)
    e = np.concatenate([np.linspace(0, 1, max(1, A)), np.linspace(1, s, max(1, D)), np.full(S, s), np.linspace(s, 0, max(1, R))])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def hz(nota):
    return 440.0 * 2 ** ((nota - 69) / 12)


def lowpass(x, fc, orden=2):
    b, a = butter(orden, min(0.99, fc / (SR / 2)), 'low')
    return lfilter(b, a, x)


def highpass(x, fc, orden=2):
    b, a = butter(orden, min(0.99, fc / (SR / 2)), 'high')
    return lfilter(b, a, x)


def bandpass(x, f0, f1, orden=2):
    b, a = butter(orden, [max(1e-4, f0 / (SR / 2)), min(0.99, f1 / (SR / 2))], 'band')
    return lfilter(b, a, x)


# ------------------------------------------------------------------ instrumentos
def pluck(f, dur, brillo=1.0):
    t = t_(dur)
    out = np.zeros_like(t)
    for k in range(1, 9):
        out += np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.5 + k * 1.6 / brillo)) / k ** 1.1
    return out * env(len(t), 0.002, 0.05, 1.0, 0.05)


def campana(f, dur):
    t = t_(dur)
    mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.0 * np.exp(-t * 3)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 1.6) * env(len(t), 0.002, 0.1, 1.0, 0.1)


def flauta(f, dur):
    t = t_(dur)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t * 3, 0, 1)
    fase = 2 * np.pi * f * np.cumsum(vib) / SR
    x = np.sin(fase) + 0.25 * np.sin(2 * fase) + 0.08 * np.sin(3 * fase)
    aire = bandpass(np.random.default_rng(int(f)).standard_normal(len(t)), f * 0.9, f * 1.3) * 0.05
    return (x + aire) * env(len(t), 0.06, 0.1, 0.8, 0.15)


def colchon(f, dur, oscuro=False):
    t = t_(dur)
    x = np.zeros_like(t)
    for det in (-0.12, 0.0, 0.13):
        ff = f * 2 ** (det / 12)
        x += 2 * ((t * ff) % 1) - 1                    # sierra
    x = lowpass(x, f * (2.0 if oscuro else 3.5))
    return x * env(len(t), 0.4, 0.3, 0.8, 0.6) * 0.25


def bajo(f, dur):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
    return x * env(len(t), 0.005, 0.15, 0.6, 0.08)


def bombo(dur=0.3):
    t = t_(dur)
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)


def chasquido(dur=0.12, fc=6000, semilla=0):
    t = t_(dur)
    return highpass(np.random.default_rng(semilla).standard_normal(len(t)), fc) * np.exp(-t * 40)


def tambor(f=180, dur=0.25):
    t = t_(dur)
    return (np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t * 18)
            + 0.3 * bandpass(np.random.default_rng(1).standard_normal(len(t)), 400, 2000) * np.exp(-t * 30))


# ------------------------------------------------------------------ composicion
ESCALAS = {'mayor': [0, 2, 4, 5, 7, 9, 11], 'dorica': [0, 2, 3, 5, 7, 9, 10], 'menor': [0, 2, 3, 5, 7, 8, 10],
           'lidia': [0, 2, 4, 6, 7, 9, 11]}
TEMAS = {
    'town': dict(tonica=60, escala='mayor', bpm=104, acordes=[0, 4, 5, 3, 0, 4, 3, 4], compases=32, arpegio='pluck',
                 melodia='flauta', ritmo='vals', reverb=0.25),
    'forest': dict(tonica=57, escala='dorica', bpm=84, acordes=[0, 6, 3, 4, 0, 6, 3, 2], compases=32, arpegio='pluck',
                   melodia='flauta', ritmo='suave', reverb=0.4, colchon=True),
    'steppe': dict(tonica=55, escala='dorica', bpm=96, acordes=[0, 0, 6, 6, 3, 3, 4, 4], compases=32, arpegio='pluck',
                   melodia='flauta', ritmo='tambores', reverb=0.3, colchon=True),
    'crypt': dict(tonica=50, escala='menor', bpm=70, acordes=[0, 5, 3, 4, 0, 5, 6, 4], compases=32, arpegio='campana',
                  melodia='campana', ritmo='ninguno', reverb=0.55, colchon=True, oscuro=True),
}


def acorde(tonica, escala, grado):
    e = ESCALAS[escala]
    return [tonica + e[(grado + k) % 7] + 12 * ((grado + k) // 7) for k in (0, 2, 4)]


def poner(buf, x, inicio, vol=1.0):
    i = int(inicio * SR)
    if i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * vol


def reverb(x, cantidad):
    out = x.copy()
    for d, g in ((0.031, 0.5), (0.047, 0.45), (0.071, 0.4), (0.113, 0.33), (0.173, 0.28), (0.241, 0.22)):
        k = int(d * SR)
        eco = np.zeros_like(x)
        eco[k:] = x[:-k] * g
        out += lowpass(eco, 3500) * cantidad
    return out


def componer(nombre, cfg):
    rng = np.random.default_rng(sum(map(ord, nombre)))
    negra = 60 / cfg['bpm']
    compas = negra * (3 if cfg['ritmo'] == 'vals' else 4)
    pulsos = 3 if cfg['ritmo'] == 'vals' else 4
    total = compas * cfg['compases']
    L = np.zeros(int((total + 4) * SR))
    R = np.zeros_like(L)
    esc = ESCALAS[cfg['escala']]
    nota_mel = cfg['tonica'] + 12
    for c in range(cfg['compases']):
        grado = cfg['acordes'][c % len(cfg['acordes'])]
        ac = acorde(cfg['tonica'], cfg['escala'], grado)
        t0 = c * compas
        # bajo
        for p in range(pulsos):
            if p == 0 or (cfg['ritmo'] != 'suave' and p == pulsos // 2):
                poner(L, bajo(hz(ac[0] - 12), negra * 0.95), t0 + p * negra, 0.35)
        # colchon
        if cfg.get('colchon'):
            for n in ac:
                x = colchon(hz(n), compas + 0.6, cfg.get('oscuro'))
                poner(L, x, t0, 0.18)
                poner(R, x, t0 + 0.01, 0.18)
        # arpegio en corcheas
        inst = pluck if cfg['arpegio'] == 'pluck' else campana
        patron = [0, 1, 2, 1] if pulsos == 4 else [0, 1, 2]
        for k in range(pulsos * 2):
            n = ac[patron[k % len(patron)]] + (12 if k >= pulsos else 0)
            x = inst(hz(n), negra * 1.5)
            pan = 0.35 + 0.3 * ((k % 2) == 0)
            poner(L, x, t0 + k * negra / 2, 0.16 * pan)
            poner(R, x, t0 + k * negra / 2, 0.16 * (1 - pan))
        # melodia: frases de 4 compases, la ultima vuelve a la tonica
        if c % 8 >= 2:
            opciones = [[2, 1, 1], [1, 1, 2], [1.5, 0.5, 2], [3, 1], [2, 2]] if pulsos == 4 else [[2, 1], [1, 1, 1], [3]]
            figuras = opciones[int(rng.integers(0, len(opciones)))]
            t = 0.0
            for dur in figuras:
                if rng.random() < 0.15:
                    t += dur
                    continue
                objetivo = ac[int(rng.integers(0, 3))] + 12
                paso = int(np.clip(objetivo - nota_mel, -4, 4))
                nota_mel += paso if rng.random() < 0.7 else int(rng.choice([-2, -1, 1, 2]))
                nota_mel = int(np.clip(nota_mel, cfg['tonica'] + 7, cfg['tonica'] + 24))
                while (nota_mel - cfg['tonica']) % 12 not in esc:
                    nota_mel += 1
                if c % 4 == 3 and dur == figuras[-1]:
                    nota_mel = ac[0] + 12
                minst = flauta if cfg['melodia'] == 'flauta' else campana
                x = minst(hz(nota_mel), dur * negra * 0.95)
                poner(L, x, t0 + t * negra, 0.22)
                poner(R, x, t0 + t * negra + 0.008, 0.2)
                t += dur
        # percusion
        for p in range(pulsos):
            tp = t0 + p * negra
            if cfg['ritmo'] == 'vals':
                if p == 0:
                    poner(L, bombo(), tp, 0.25), poner(R, bombo(), tp, 0.25)
                else:
                    poner(R, chasquido(semilla=p), tp, 0.05)
            elif cfg['ritmo'] == 'tambores':
                poner(L, tambor(150 if p % 2 == 0 else 210), tp, 0.22)
                poner(R, tambor(150 if p % 2 == 0 else 210), tp + 0.005, 0.22)
                if p == 3:
                    poner(L, tambor(260, 0.15), tp + negra / 2, 0.12)
            elif cfg['ritmo'] == 'suave' and p == 0 and c % 2 == 0:
                poner(R, chasquido(0.2, 3000, c), tp, 0.03)
    # cola del bucle sobre el principio (para que empalme)
    n = int(total * SR)
    for B in (L, R):
        B[:len(B) - n] += B[n:]
    L, R = L[:n], R[:n]
    L, R = reverb(L, cfg['reverb']), reverb(R, cfg['reverb'])
    est = np.stack([L, R], 1)
    est /= max(1e-6, np.abs(est).max()) / 0.8
    return est


# ------------------------------------------------------------------ efectos
def mezclar(*xs):
    n = max(len(x) for x in xs)
    return sum(np.pad(x, (0, n - len(x))) for x in xs)


def ruido(dur, semilla=0):
    return np.random.default_rng(semilla).standard_normal(len(t_(dur)))


def zumbido(dur, f0, f1, semilla=0, q=0.25):
    """Un barrido de ruido filtrado (el 'swish' de un arma)."""
    x = ruido(dur, semilla)
    n = len(x)
    out = np.zeros(n)
    trozos = 16
    for i in range(trozos):
        a, b = i * n // trozos, (i + 1) * n // trozos
        f = f0 + (f1 - f0) * i / trozos
        out[a:b] = bandpass(x, f * (1 - q), f * (1 + q))[a:b]
    return out * np.sin(np.linspace(0, np.pi, n)) ** 1.5


def golpe(dur, f, ruido_fc=1500, metal=0.0, semilla=0):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t * (1 - 0.4 * t)) * np.exp(-t * 25)
    x += lowpass(ruido(dur, semilla), ruido_fc) * np.exp(-t * 35) * 0.8
    if metal:
        for k, m in ((1, 1.0), (2.76, 0.5), (5.4, 0.3)):
            x += np.sin(2 * np.pi * 1800 * k * t) * np.exp(-t * 18) * metal * m * 0.3
    return x


def voz(f0, dur, formantes, semilla=0, ruidoso=0.0):
    """Un quejido o grunido: pulso glotal con dos formantes y caida de tono."""
    t = t_(dur)
    f = f0 * (1.1 - 0.35 * t / dur)
    fase = 2 * np.pi * np.cumsum(f) / SR
    pulso = np.sign(np.sin(fase)) * 0.5 + np.sin(fase)
    x = sum(bandpass(pulso, fm * 0.85, fm * 1.15) * g for fm, g in formantes)
    if ruidoso:
        x += bandpass(ruido(dur, semilla), 300, 3000) * ruidoso
    return x * env(len(t), 0.01, 0.05, 0.8, dur * 0.4)


# las vocales de los emotes: formantes (Hz, ganancia); el genero los corre un poco
VOCALES = {'a': [(800, 1.0), (1250, 0.6)], 'o': [(520, 1.0), (900, 0.6)], 'e': [(480, 1.0), (1900, 0.5)],
           'm': [(280, 1.0), (1100, 0.15)], 'i': [(320, 1.0), (2300, 0.5)]}
# las silabas de cada emote: (inicio s, duracion s, tono al empezar, tono al terminar (x f0), vocal)
EMOTES = {
    0: [(0, 0.12, 1.0, 1.05, 'm'), (0.16, 0.16, 1.2, 1.3, 'm')],                              # Happy
    1: [(0, 0.09, 1.25, 1.2, 'a'), (0.13, 0.09, 1.2, 1.15, 'a'), (0.26, 0.11, 1.15, 1.05, 'a')],  # Laugh
    2: [(0, 0.38, 1.05, 1.0, 'o')],                                                            # Love ("aww")
    3: [(0, 0.45, 1.1, 0.75, 'o')],                                                            # Sad
    4: [(0, 0.22, 0.8, 0.72, 'm'), (0.24, 0.12, 0.85, 0.7, 'a')],                              # Angry
    5: [(0, 0.2, 1.05, 1.55, 'o')],                                                            # Surprised
    6: [(0, 0.26, 0.95, 1.4, 'm')],                                                            # Huh?
    7: [(0, 0.12, 1.15, 1.1, 'e'), (0.18, 0.28, 1.05, 0.85, 'e')],                             # Phew
    11: [(0, 0.55, 1.25, 0.8, 'a')],                                                           # Sleepy (bostezo)
    12: [(0, 0.12, 1.0, 1.0, 'a'), (0.15, 0.12, 1.12, 1.12, 'a'), (0.3, 0.18, 1.26, 1.26, 'a')],   # La la la
    20: [(0, 0.18, 1.1, 1.5, 'a')],                                                            # Idea!
    22: [(0, 0.1, 1.0, 1.1, 'i'), (0.12, 0.26, 1.35, 1.25, 'e')],                              # Great!
}


def voz_emote(silabas, f0, corrimiento=1.0, semilla=0):
    """Un emote dicho: silabas con su curva de tono (pulso glotal por dos formantes), un poco de aire."""
    dur = max(a + d for a, d, *_ in silabas) + 0.08
    out = np.zeros(int(dur * SR))
    for a, d, t0, t1, v in silabas:
        t = t_(d)
        f = f0 * (t0 + (t1 - t0) * t / d)
        fase = 2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))) / SR
        pulso = np.sign(np.sin(fase)) * 0.35 + np.sin(fase)
        x = sum(bandpass(pulso, fm * corrimiento * 0.85, fm * corrimiento * 1.15) * g for fm, g in VOCALES[v])
        x += bandpass(ruido(d, semilla), 500, 4000) * 0.04
        poner(out, x * env(len(t), 0.015, 0.04, 0.85, d * 0.35), a, 1.0)
    return out


def chirrido(dur, f0, f1, semilla=0):
    t = t_(dur)
    f = f0 * (f1 / f0) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.005, 0.05, 0.7, dur * 0.4)


def acorde_aviso(notas, dur=0.9, inst=None):
    out = np.zeros(int(dur * SR))
    for i, n in enumerate(notas):
        x = (inst or campana)(hz(n), dur - i * 0.08)
        poner(out, x, i * 0.08, 0.4)
    return out


def sonidos():
    s = {}
    armas = {'sword': (1400, 3800, 0.6), 'punch': (500, 1500, 0.0), 'staff': (700, 2200, 0.15), 'bow': (900, 2600, 0.0),
             'dagger': (1800, 4200, 0.5), 'axe': (500, 1600, 0.4), 'hammer': (300, 1000, 0.5), 'spear': (1000, 3000, 0.4)}
    for nombre, (f0, f1, metal) in armas.items():
        s[f'{nombre}_attack'] = zumbido(0.22, f0, f1, 1)
        s[f'{nombre}_attack2'] = zumbido(0.2, f0 * 1.2, f1 * 1.1, 2)
        s[f'{nombre}_hit'] = golpe(0.25, 140 if nombre != 'staff' else 260, metal=metal, semilla=3)
        s[f'{nombre}_hit2'] = golpe(0.22, 160, metal=metal, semilla=4)
        s[f'{nombre}_critical'] = golpe(0.4, 110, ruido_fc=3000, metal=metal + 0.3, semilla=5) * 1.3
    s['bow_attack'] = mezclar(chirrido(0.18, 220, 140) * 0.6, zumbido(0.25, 2500, 4000, 6) * 0.5)
    s['staff_attack'] = mezclar(acorde_aviso([79, 84, 88], 0.35, pluck) * 0.6, zumbido(0.2, 900, 2500, 7) * 0.4)
    s['miss'] = zumbido(0.2, 900, 1600, 8) * 0.6
    for i in range(1, 5):
        s[f'b00{i}'] = voz(130 + i * 8, 0.28, [(600, 1.0), (1100, 0.5)], i, 0.1)
        s[f'g00{i}'] = voz(260 + i * 12, 0.26, [(800, 1.0), (1500, 0.5)], i, 0.05)
    for t, silabas in EMOTES.items():                     # los emotes del jugador: b/g (T + 17)
        s[f'b{t + 17:03d}'] = voz_emote(silabas, 150, 1.0, t)
        s[f'g{t + 17:03d}'] = voz_emote(silabas, 290, 1.17, t)
    s['quest1'] = acorde_aviso([72, 76, 79, 84])
    s['quest2'] = acorde_aviso([79, 84, 88, 91], 1.2)
    s['go1'] = acorde_aviso([67, 72], 0.5)
    s['go2'] = acorde_aviso([72, 79], 0.6)
    s['levelup'] = acorde_aviso([72, 76, 79, 84, 88], 1.4)
    monstruos = {'slime': (('blub', 300), ('blub', 200)), 'puff': (('puf', 600), ('puf', 400)),
                 'thorn': (('cruje', 300), ('cruje', 200)), 'boar': (('grunido', 110), ('chillido', 500)),
                 'moth': (('aleteo', 0), ('chillido', 1400)), 'wolf': (('grunido', 160), ('aullido', 500)),
                 'stump': (('grunido', 70), ('cruje', 90)), 'lizard': (('silbido', 0), ('chillido', 700)),
                 'imp': (('risa', 400), ('chillido', 900)), 'crab': (('clac', 0), ('clac', 0)),
                 'harpy': (('chillido', 1200), ('chillido', 900)), 'golem': (('grunido', 60), ('derrumbe', 0)),
                 'rat': (('chillido', 1800), ('chillido', 1400)), 'wisp': (('fantasma', 500), ('fantasma', 300)),
                 'knight': (('grunido', 95), ('derrumbe', 0)), 'ghoul': (('grunido', 130), ('aullido', 260)),
                 'king': (('grunido', 55), ('aullido', 120)), 'pet': (('chillido', 1600), ('chillido', 1200))}
    for nombre, ((a, fa), (d, fd)) in monstruos.items():
        for sufijo, tipo, f in (('atk', a, fa), ('die', d, fd), ('idle', a, fa * 0.9 or 0)):
            s[f'{nombre}_{sufijo}'] = sonido_monstruo(tipo, f, sufijo == 'die', semilla=hash(nombre + sufijo) % 1000)
    return s


def sonido_monstruo(tipo, f, muere, semilla):
    dur = 0.5 if muere else 0.3
    if tipo == 'blub':
        t = t_(dur)
        x = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t * 20))) / SR) * np.exp(-t * (6 if muere else 12))
    elif tipo == 'puf':
        x = lowpass(ruido(dur, semilla), f * 3) * np.exp(-t_(dur) * 14)
    elif tipo == 'cruje':
        x = sum(golpe(dur, f * (1 + i * 0.3), 800, semilla=semilla + i) * (0.6 ** i) for i in range(3))
    elif tipo == 'grunido':
        x = voz(f, dur + 0.1, [(400, 1.0), (900, 0.5)], semilla, 0.35)
    elif tipo == 'chillido':
        x = chirrido(dur, f, f * (0.5 if muere else 1.3)) * 0.7
    elif tipo == 'aullido':
        x = voz(f, dur + 0.4, [(700, 1.0), (1200, 0.4)], semilla, 0.05)
    elif tipo == 'aleteo':
        t = t_(dur)
        x = lowpass(ruido(dur, semilla), 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * t))
    elif tipo == 'silbido':
        x = bandpass(ruido(dur, semilla), 3000, 7000) * env(len(t_(dur)), 0.02, 0.1, 0.6, 0.1)
    elif tipo == 'risa':
        t = t_(dur + 0.2)
        x = voz(f, dur + 0.2, [(900, 1.0), (1700, 0.4)], semilla) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 9 * t)))
    elif tipo == 'clac':
        x = golpe(0.15, 900, 4000, metal=0.6, semilla=semilla)
        x = np.concatenate([x, x * 0.7])
    elif tipo == 'derrumbe':
        x = lowpass(ruido(0.8, semilla), 600) * np.exp(-t_(0.8) * 4) + golpe(0.8, 60, semilla=semilla)
    elif tipo == 'fantasma':
        t = t_(dur + 0.4)
        x = np.sin(2 * np.pi * f * t * (1 + 0.05 * np.sin(2 * np.pi * 6 * t))) * env(len(t), 0.1, 0.1, 0.8, 0.3) * 0.6
        x = mezclar(x, bandpass(ruido(dur + 0.4, semilla), 1500, 4000) * 0.15)
    else:
        x = ruido(dur, semilla)
    return x


# ------------------------------------------------------------------ salida
def a_ogg(datos, destino, calidad=4):
    datos = np.asarray(datos, dtype=np.float64)
    if datos.ndim == 1:
        datos = datos[:, None]
    pico = np.abs(datos).max()
    if pico > 0:
        datos = datos / pico * 0.85
    pcm = (datos * 32767).astype('<i2')
    with tempfile.TemporaryDirectory() as d:
        w = pathlib.Path(d) / 'x.wav'
        with wave.open(str(w), 'wb') as f:
            f.setnchannels(pcm.shape[1])
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes(pcm.tobytes())
        destino.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(w), '-c:a', 'libvorbis', '-q:a', str(calidad), str(destino)],
                       check=True)


def main():
    que = sys.argv[1:] or ['musica', 'sonidos']
    if 'sonidos' in que:
        for nombre, x in sonidos().items():
            a_ogg(x, AUDIO / 'sound' / f'{nombre}.ogg', 3)
        print('sonidos listos')
    if 'musica' in que:
        for nombre, cfg in TEMAS.items():
            a_ogg(componer(nombre, cfg), AUDIO / 'music' / f'{nombre}.ogg', 3)
            print('musica', nombre)


if __name__ == '__main__':
    main()
