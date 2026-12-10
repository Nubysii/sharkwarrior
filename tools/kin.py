"""Cinemática (FK/IK) no espaço Bedrock/GeckoLib.

Convenção: rotação em graus [x, y, z]; matemática = Rz(z) @ Ry(-y) @ Rx(-x).
Posição de animação: x invertido (-x), y e z normais.
"""
import numpy as np
from scipy.optimize import least_squares


def Rm(rot):
    x, y, z = np.radians(rot)
    x, y = -x, -y
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def apply_bone(p, pivot, rot, pos=(0, 0, 0)):
    pivot = np.asarray(pivot, float)
    t = np.array([-pos[0], pos[1], pos[2]], float)
    return t + pivot + Rm(rot) @ (np.asarray(p, float) - pivot)


# ----------------------------------------------------------------- braço
ARM_S_Y, ARM_E_Y, ARM_H_Y = 28.0, 18.0, 6.0
ARM_X = 10.5


def arm_geometry(sg):
    S = np.array([sg * ARM_X, ARM_S_Y, 0.0])
    E = np.array([sg * ARM_X, ARM_E_Y, 0.0])
    H = np.array([sg * ARM_X, ARM_H_Y, 0.0])
    return S, E, H


def arm_fk(sg, s_rot, e_rot):
    S, E, H = arm_geometry(sg)
    p = apply_bone(H, E, (e_rot, 0, 0))
    p = apply_bone(p, S, s_rot)
    return p


def arm_ik(sg, target, guess, rest=None, reg=0.015):
    """Retorna (shoulder_rot[3], elbow_x, erro_px)."""
    rest = guess if rest is None else rest
    g = np.array(list(guess[0]) + [guess[1]], float)
    r = np.array(list(rest[0]) + [rest[1]], float)

    def res(v):
        p = arm_fk(sg, v[:3], v[3])
        return np.concatenate([(p - target) * 1.0, reg * (v - r)])

    lo = [-175, -85, -85, -150]
    hi = [70, 85, 85, 0]
    sol = least_squares(res, np.clip(g, lo, hi), bounds=(lo, hi))
    v = sol.x
    err = float(np.linalg.norm(arm_fk(sg, v[:3], v[3]) - target))
    return v[:3].copy(), float(v[3]), err


# ----------------------------------------------------------------- arma
W0 = np.array([0.0, 19.8, -11.0])   # pivô do cabo
GRIP = 6.5                          # distância das mãos ao centro do cabo


def grip_world(sg, wA_rot, wA_pos, wB_rot, wB_pos):
    g = np.array([sg * GRIP, W0[1], W0[2]])
    g = apply_bone(g, W0, wB_rot, wB_pos)
    g = apply_bone(g, W0, wA_rot, wA_pos)
    return g


# ------------------------------------------------------------------ convenção REAL (Bedrock / GeckoLib)
# Os arquivos exportados usam esta convenção: matriz = Rz(-z) @ Ry(+y) @ Rx(-x), posição (x, y, z) direta.
# (Rm / apply_bone acima são o "frame de projeto" do IK; o exportador converte: rot -> (x,-y,-z), pos -> (-x,y,z).)
def RmB(rot):
    x, y, z = np.radians(rot)
    x, z = -x, -z
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def apply_bone_B(p, pivot, rot, pos=(0, 0, 0)):
    pivot = np.asarray(pivot, float)
    return np.asarray(pos, float) + pivot + RmB(rot) @ (np.asarray(p, float) - pivot)
