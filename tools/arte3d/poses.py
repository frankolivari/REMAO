"""Las poses de cada accion del muneco, cuadro por cuadro, y cuanto dura cada cuadro (ms).

wait (de pie, respira), run1 (corre), att (golpe con el arma), sht1 (tira con el arco), rage (lanza un hechizo),
hurt (recibe un golpe), dead (cae), sit (sentado).
"""
import math

from personaje import Pose

DURACION = {'wait': [300, 240, 300, 240], 'run1': [95] * 6, 'att': [90, 80, 110, 170], 'sht1': [110, 160, 90, 170],
            'rage': [140, 140, 180, 200], 'hurt': [110, 200], 'dead': [110, 120, 140, 400], 'sit': [500]}
ACCIONES = list(DURACION)
LETRA = {'wait': 'w', 'run1': 'r', 'att': 'a', 'sht1': 's', 'rage': 'c', 'hurt': 'h', 'dead': 'd', 'sit': 't'}


def pose(accion, k):
    n = len(DURACION[accion])
    if accion == 'wait':
        r = [0, -0.006, -0.010, -0.006][k]
        return Pose(alto=r, brazo_d=(0.15 + r * 3, 0.22, 1.15), brazo_i=(0.05, 0.16 - r * 2, 0.35), cabeza=-r * 3,
                    mano_d=-0.15, mano_i=0.0)
    if accion == 'run1':
        f = k / n * 2 * math.pi
        s, c = math.sin(f), math.cos(f)
        return Pose(alto=0.025 * abs(s) - 0.01, torso=0.16,
                    pierna_d=(0.75 * s, 0.35 + 0.55 * max(0.0, -c)), pierna_i=(-0.75 * s, 0.35 + 0.55 * max(0.0, c)),
                    brazo_d=(0.35 - 0.55 * s, 0.18, 0.95), brazo_i=(0.0 + 0.6 * s, 0.18, 0.95), mano_d=0.4,
                    cabeza=-0.08, capa_viento=0.8)
    if accion == 'att':
        fr = [dict(brazo_d=(2.4, 0.35, 1.1), giro=0.35, torso=-0.08, brazo_i=(0.4, 0.3, 0.6), mano_d=0.9),
              dict(brazo_d=(1.6, 0.15, 0.4), giro=0.1, torso=0.05, brazo_i=(0.2, 0.3, 0.5), mano_d=0.4),
              dict(brazo_d=(0.6, 0.05, 0.05), giro=-0.35, torso=0.22, brazo_i=(-0.2, 0.3, 0.4), mano_d=-0.1,
                   pierna_d=(0.45, 0.25), pierna_i=(-0.25, 0.15), alto=-0.02),
              dict(brazo_d=(0.45, 0.15, 0.5), giro=-0.12, torso=0.1, brazo_i=(0.0, 0.2, 0.3), mano_d=0.2)][k]
        return Pose(**fr)
    if accion == 'sht1':
        fr = [dict(brazo_d=(1.0, 0.1, 0.2), brazo_i=(0.7, -0.1, 0.9), giro=-0.3),
              dict(brazo_d=(1.45, 0.05, 0.0), brazo_i=(1.35, -0.25, 1.9), giro=-0.55, cabeza=0.05),
              dict(brazo_d=(1.45, 0.05, 0.0), brazo_i=(1.1, 0.1, 0.9), giro=-0.5),
              dict(brazo_d=(0.8, 0.12, 0.3), brazo_i=(0.3, 0.15, 0.4), giro=-0.2)][k]
        return Pose(mano_d=-1.55, **fr)
    if accion == 'rage':
        fr = [dict(brazo_d=(0.6, 0.0, 1.2), brazo_i=(0.6, 0.0, 1.2), torso=0.05, alto=-0.01),
              dict(brazo_d=(1.6, 0.25, 0.6), brazo_i=(1.6, 0.25, 0.6), torso=-0.08, cabeza=-0.1),
              dict(brazo_d=(1.35, 0.1, 0.15), brazo_i=(1.35, 0.1, 0.15), torso=0.12, alto=0.01),
              dict(brazo_d=(1.2, 0.15, 0.25), brazo_i=(1.2, 0.15, 0.25), torso=0.08)][k]
        return Pose(mano_d=0.6, mano_i=0.6, **fr)
    if accion == 'hurt':
        return Pose(torso=-0.22 - 0.06 * k, cabeza=-0.25, alto=-0.02, brazo_d=(0.6, 0.45, 1.0), brazo_i=(0.6, 0.45, 1.0),
                    pierna_d=(-0.15, 0.2), ojos=0.0, mano_d=0.3)
    if accion == 'dead':
        t = [0.25, 0.6, 0.9, 1.0][k]
        return Pose(tendido=t, brazo_d=(0.5 + t, 0.6 * t, 0.3), brazo_i=(0.4 + t, 0.7 * t, 0.2), cabeza=-0.2 * t,
                    pierna_d=(0.2 * t, 0.3 * t), ojos=0.0, mano_d=0.0)
    if accion == 'sit':
        return Pose(sentado=1.0, brazo_d=(0.9, 0.25, 0.9), brazo_i=(0.9, 0.25, 0.9), torso=0.1, mano_d=0.0, cabeza=0.05)
    raise KeyError(accion)
