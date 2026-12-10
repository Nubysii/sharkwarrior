"""Gera shark_warrior.animation.json (GeckoLib 4). Braços via IK para as mãos seguirem o cabo do machado."""
import json, sys, math
import numpy as np
from kin import arm_ik, grip_world, apply_bone, W0, Rm

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
MOD = "sharkwarrior"
STEP = 1 / 30
UP, DOWN, FWD = -90.0, 90.0, 90.0       # z: lâmina p/ cima / baixo ; y: lâmina p/ frente

Z3 = np.zeros(3)
BASE = {k: Z3.copy() for k in [
    "root_r", "root_p", "body_r", "body_p", "head_r", "head_p", "jaw_r", "tail1_r", "tail2_r", "tailfin_r",
    "legR_r", "legL_r", "shinR_r", "shinL_r", "footR_r", "footL_r", "weapon_r", "weapon_p",
    "coral_head_r", "coral_back_r", "armR_r", "armL_r", "foreR_r", "foreL_r", "padR_r", "padL_r"]}
BASE["eyes_s"] = np.ones(3)
BASE["finhead_r"] = Z3.copy()


def pose(**kw):
    p = {k: v.copy() for k, v in BASE.items()}
    for k, v in kw.items():
        p[k] = np.array(v if hasattr(v, "__len__") else [v] * 3, float) if k == "eyes_s" else np.array(v, float)
    return p


def ease(a):  # smoothstep (mantido para usos simples)
    return a * a * (3 - 2 * a)


def keyed(keys, tension=0.85):
    """keys: [(t, pose)] -> fn(t). Spline Hermite (Catmull-Rom não uniforme): o movimento flui entre poses,
    sem parar em cada keyframe. Início e fim têm velocidade zero (começa e termina na guarda)."""
    keys = sorted(keys, key=lambda k: k[0])
    names = list(keys[0][1].keys())
    n = len(keys)
    tan = []
    for i in range(n):
        if i == 0 or i == n - 1:
            tan.append({k: np.zeros_like(keys[i][1][k]) for k in names})
        else:
            dt = keys[i + 1][0] - keys[i - 1][0]
            tan.append({k: tension * (keys[i + 1][1][k] - keys[i - 1][1][k]) / dt for k in names})

    def fn(t):
        if t <= keys[0][0]:
            return keys[0][1]
        for i in range(n - 1):
            t0, p0 = keys[i]
            t1, p1 = keys[i + 1]
            if t <= t1:
                h = t1 - t0
                s = (t - t0) / h
                h00, h10, h01, h11 = 2*s**3 - 3*s**2 + 1, s**3 - 2*s**2 + s, -2*s**3 + 3*s**2, s**3 - s**2
                return {k: h00 * p0[k] + h10 * h * tan[i][k] + h01 * p1[k] + h11 * h * tan[i + 1][k] for k in names}
        return keys[-1][1]
    return fn


S = math.sin
C = math.cos
TAU = 2 * math.pi

# ----------------------------------------------------------------- locomoção
def idle(t):
    w = TAU * t / 3.0
    return pose(body_p=[0, 0.35 * S(w), 0], body_r=[1.2 * S(w), 1.5 * S(w * 0.5), 0],
                head_r=[-1.5 * S(w - 0.6), 3 * S(w * 0.5 - 0.5), 0], jaw_r=[5 + 2 * S(w - 1), 0, 0],
                tail1_r=[0, 7 * S(w - 0.4), 0], tail2_r=[0, 10 * S(w - 1.0), 0], tailfin_r=[0, 14 * S(w - 1.6), 0],
                weapon_r=[0, 0, 1.5 * S(w + 0.5)], weapon_p=[0, 0.4 * S(w + 0.3), 0],
                coral_head_r=[3 * S(w - 1), 0, 4 * S(w)], coral_back_r=[2 * S(w - 1.4), 0, 3 * S(w - 0.5)],
                eyes_s=[1 + 0.06 * S(2 * w)] * 3, legR_r=[0, 0, 0])


def walk(t, speed=1.0, run=False):
    L = 0.55 if run else 1.0
    ph = TAU * t / L
    A = 46 if run else 26
    K = 62 if run else 38
    lean = 14 if run else 3
    bob = 1.8 if run else 0.9
    return pose(
        body_p=[0, bob * abs(C(ph)) - bob, 0], body_r=[lean, (10 if run else 5) * S(ph), (3 if run else 1.5) * C(ph)],
        head_r=[-lean + 2, -(8 if run else 3.5) * S(ph), 0], jaw_r=[(10 if run else 6) + (6 if run else 2) * S(2 * ph), 0, 0],
        legR_r=[-A * S(ph), 0, 0], legL_r=[A * S(ph), 0, 0],
        shinR_r=[K * max(0, C(ph)) + 6, 0, 0], shinL_r=[K * max(0, -C(ph)) + 6, 0, 0],
        footR_r=[8 * S(ph) - 4 * max(0, C(ph)) * 0, 0, 0], footL_r=[-8 * S(ph), 0, 0],
        tail1_r=[0, (14 if run else 9) * S(ph - 0.5), 0], tail2_r=[0, (20 if run else 13) * S(ph - 1.1), 0],
        tailfin_r=[0, (26 if run else 17) * S(ph - 1.7), 0],
        weapon_r=[(-6 if run else 0), (9 if run else 4) * S(ph), (3 if run else 1.5) * C(ph)],
        weapon_p=[0, 0.7 * abs(C(ph)), (3 if run else 0)],
        coral_head_r=[(-8 if run else 0) + 3 * S(ph - 1), 0, 5 * S(ph)], coral_back_r=[(-10 if run else 0) + 4 * S(ph - 1), 0, 4 * C(ph)])


def run(t):
    return walk(t, run=True)


def swim(t):
    w = TAU * t / 1.4
    return pose(root_r=[78 + 4 * S(w), 0, 0], root_p=[0, 15 + 0.8 * S(w), 15],
                body_r=[0, 5 * S(w), 0], head_r=[-62, 6 * S(w - 1.0), 0], jaw_r=[8, 0, 0],
                legR_r=[14 * S(w + 1.0), 0, 0], legL_r=[-14 * S(w + 1.0), 0, 0], shinR_r=[16 + 10 * S(w), 0, 0], shinL_r=[16 - 10 * S(w), 0, 0],
                tail1_r=[0, 20 * S(w), 0], tail2_r=[0, 28 * S(w - 0.9), 0], tailfin_r=[0, 38 * S(w - 1.8), 0],
                weapon_r=[0, 0, UP * 0.9], weapon_p=[0, 0, 3],
                coral_head_r=[-20, 0, 6 * S(w)], coral_back_r=[-24, 0, 8 * S(w - 1)])


def swim_idle(t):
    w = TAU * t / 3.2
    return pose(root_r=[28 + 5 * S(w), 0, 0], root_p=[0, 10 + 2 * S(w), 5], body_r=[0, 3 * S(w), 0],
                head_r=[-18 + 3 * S(w - 1), 5 * S(w * 0.5), 0], jaw_r=[6, 0, 0],
                legR_r=[8 * S(w), 0, 0], legL_r=[-8 * S(w), 0, 0], shinR_r=[12, 0, 0], shinL_r=[12, 0, 0],
                tail1_r=[0, 10 * S(w), 0], tail2_r=[0, 15 * S(w - 0.9), 0], tailfin_r=[0, 22 * S(w - 1.8), 0],
                weapon_r=[0, 0, 2 * S(w)], coral_head_r=[-10, 0, 6 * S(w)], coral_back_r=[-12, 0, 6 * S(w - 1)],
                eyes_s=[1 + 0.07 * S(2 * w)] * 3)


# ----------------------------------------------------------------- combate
G = pose()          # guarda


def mk(*specs):
    return keyed([(t, pose(**kw)) for t, kw in specs])


slash_h = mk(
    (0.00, {}),
    (0.30, dict(body_r=[3, -58, 0], body_p=[0, -1, 2], head_r=[0, 32, 0], weapon_r=[8, -34, -12], weapon_p=[0, 0, 2], legR_r=[10, 0, 0], legL_r=[-14, 0, 0], tail1_r=[0, 20, 0], jaw_r=[10, 0, 0])),
    (0.46, dict(body_r=[6, 64, 0], body_p=[0, -1.5, -4], head_r=[4, -36, 0], weapon_r=[6, 36, 6], weapon_p=[0, 0, -2], legR_r=[-22, 0, 0], legL_r=[22, 0, 0], shinL_r=[28, 0, 0], tail1_r=[0, -26, 0], tail2_r=[0, -30, 0], jaw_r=[34, 0, 0], eyes_s=[1.12] * 3)),
    (0.70, dict(body_r=[4, 50, 0], body_p=[0, -1, -3], head_r=[2, -26, 0], weapon_r=[4, 34, 4], weapon_p=[0, 0, -2], legR_r=[-20, 0, 0], legL_r=[20, 0, 0], shinL_r=[24, 0, 0], tail1_r=[0, -18, 0], jaw_r=[20, 0, 0])),
    (1.10, {}),
)
slash_h_len = 1.10

slash_v = mk(      # corte diagonal ascendente + descendente (combo 2)
    (0.00, {}),
    (0.28, dict(body_r=[-6, 36, 0], head_r=[-6, -20, 0], weapon_r=[0, 26, DOWN * 0.4], weapon_p=[4, -6, 0], legR_r=[8, 0, 0], legL_r=[-10, 0, 0], jaw_r=[10, 0, 0])),
    (0.52, dict(body_r=[14, -34, 0], body_p=[0, -2, -3], head_r=[10, 22, 0], weapon_r=[0, -24, UP * 0.6], weapon_p=[-3, 8, -4], legR_r=[-20, 0, 0], legL_r=[20, 0, 0], shinL_r=[26, 0, 0], jaw_r=[32, 0, 0], tail1_r=[0, 22, 0])),
    (0.80, dict(body_r=[10, -22, 0], weapon_r=[0, -18, UP * 0.5], weapon_p=[-2, 4, -3], legR_r=[-16, 0, 0], legL_r=[16, 0, 0], jaw_r=[16, 0, 0])),
    (1.20, {}),
)
slash_v_len = 1.20

overhead = mk(
    (0.00, {}),
    (0.55, dict(body_r=[-14, 0, 0], body_p=[0, 1.5, 3], head_r=[-12, 0, 0], jaw_r=[28, 0, 0], weapon_r=[0, 0, UP * 0.7], weapon_p=[0, 7, 6],
                legR_r=[8, 0, 0], legL_r=[8, 0, 0], shinR_r=[14, 0, 0], shinL_r=[14, 0, 0], tail1_r=[-10, 0, 0], coral_back_r=[-14, 0, 0], eyes_s=[1.15] * 3)),
    (0.72, dict(body_r=[-14, 0, 0], body_p=[0, 1.5, 3], head_r=[-12, 0, 0], jaw_r=[30, 0, 0], weapon_r=[0, 0, UP * 0.7], weapon_p=[0, 7, 6])),
    (0.90, dict(body_r=[34, 0, 0], body_p=[0, -4, -7], head_r=[24, 0, 0], jaw_r=[40, 0, 0], weapon_r=[0, 0, DOWN * 0.15], weapon_p=[0, -4, -8],
                legR_r=[-26, 0, 0], legL_r=[-26, 0, 0], shinR_r=[34, 0, 0], shinL_r=[34, 0, 0], tail1_r=[18, 0, 0], tail2_r=[10, 0, 0], coral_back_r=[22, 0, 0])),
    (1.25, dict(body_r=[26, 0, 0], body_p=[0, -3.5, -6], head_r=[18, 0, 0], weapon_r=[0, 0, DOWN * 0.15], weapon_p=[0, -4, -8], legR_r=[-22, 0, 0], legL_r=[-22, 0, 0], shinR_r=[30, 0, 0], shinL_r=[30, 0, 0])),
    (1.80, {}),
)
overhead_len = 1.80

spin = mk(          # redemoinho: giro de 360° com a cauda
    (0.00, {}),
    (0.30, dict(body_r=[6, -50, 0], body_p=[0, -2, 0], weapon_r=[0, -14, 0], weapon_p=[0, 0, 3], legR_r=[10, 0, 0], legL_r=[-10, 0, 0], tail1_r=[0, 30, 0], jaw_r=[16, 0, 0])),
    (0.55, dict(root_r=[0, 130, 0], body_r=[8, -50, 0], weapon_r=[0, 30, 0], weapon_p=[-3, 0, -3], tail1_r=[0, -30, 0], tail2_r=[0, -38, 0], tailfin_r=[0, -45, 0], jaw_r=[34, 0, 0], eyes_s=[1.15] * 3)),
    (0.95, dict(root_r=[0, 330, 0], body_r=[8, 40, 0], weapon_r=[0, 34, 0], weapon_p=[-3, 0, -3], tail1_r=[0, -34, 0], tail2_r=[0, -42, 0], tailfin_r=[0, -50, 0], jaw_r=[36, 0, 0], eyes_s=[1.2] * 3)),
    (1.25, dict(root_r=[0, 360, 0], body_r=[6, 20, 0], weapon_r=[0, 20, 0], weapon_p=[-2, 0, -2], tail1_r=[0, -10, 0], jaw_r=[14, 0, 0])),
    (1.70, {}),
)
spin_len = 1.70

thrust = mk(        # estocada com a ponta da lança (lâmina para frente)
    (0.00, {}),
    (0.35, dict(body_r=[-4, -22, 0], weapon_r=[0, 50, -6], weapon_p=[0, 1, 8], legR_r=[14, 0, 0], legL_r=[-8, 0, 0], shinR_r=[16, 0, 0], jaw_r=[12, 0, 0], tail1_r=[0, 14, 0])),
    (0.52, dict(body_r=[16, 12, 0], body_p=[0, -2, -8], head_r=[8, -10, 0], weapon_r=[0, 56, 0], weapon_p=[0, 1, -3], legR_r=[-32, 0, 0], legL_r=[22, 0, 0], shinL_r=[34, 0, 0], jaw_r=[40, 0, 0], tail1_r=[0, -12, 0], eyes_s=[1.15] * 3)),
    (0.80, dict(body_r=[12, 8, 0], body_p=[0, -1.5, -6], weapon_r=[0, 56, 0], weapon_p=[0, 1, -3], legR_r=[-26, 0, 0], legL_r=[18, 0, 0], shinL_r=[26, 0, 0])),
    (1.25, {}),
)
thrust_len = 1.25

tail_whip = mk(
    (0.00, {}),
    (0.32, dict(body_r=[0, 40, 0], head_r=[0, -40, 0], tail1_r=[0, -55, 0], tail2_r=[0, -55, 0], tailfin_r=[0, -35, 0], weapon_r=[0, 15, 0], jaw_r=[28, 0, 0], legL_r=[10, 0, 0])),
    (0.52, dict(body_r=[2, -70, 0], head_r=[0, 55, 0], tail1_r=[0, 60, 0], tail2_r=[0, 70, 0], tailfin_r=[0, 60, 0], weapon_r=[0, -15, 0], jaw_r=[38, 0, 0], legL_r=[10, 0, 0], eyes_s=[1.15] * 3)),
    (0.75, dict(body_r=[0, -30, 0], head_r=[0, 25, 0], tail1_r=[0, 24, 0], tail2_r=[0, 26, 0], tailfin_r=[0, 20, 0], weapon_r=[0, -8, 0], jaw_r=[20, 0, 0])),
    (1.05, {}),
)
tail_whip_len = 1.05

bite = mk(
    (0.00, {}),
    (0.28, dict(body_r=[-8, 0, 0], head_r=[-26, 0, 0], jaw_r=[62, 0, 0], body_p=[0, 0.5, 3], weapon_r=[0, 0, 4], tail1_r=[-6, 0, 0], coral_head_r=[-14, 0, 0])),
    (0.42, dict(body_r=[22, 0, 0], body_p=[0, -2, -6], head_r=[30, 0, 0], jaw_r=[-2, 0, 0], legR_r=[-20, 0, 0], legL_r=[10, 0, 0], weapon_p=[0, 0, -5], tail1_r=[10, 0, 0], eyes_s=[1.1] * 3)),
    (0.55, dict(body_r=[22, 0, 0], body_p=[0, -2, -6], head_r=[30, 0, 0], jaw_r=[40, 0, 0], legR_r=[-20, 0, 0], legL_r=[10, 0, 0], weapon_p=[0, 0, -5])),
    (0.62, dict(body_r=[22, 0, 0], body_p=[0, -2, -6], head_r=[30, 0, 0], jaw_r=[-2, 0, 0], legR_r=[-20, 0, 0], legL_r=[10, 0, 0], weapon_p=[0, 0, -5])),
    (1.05, {}),
)
bite_len = 1.05

ground_slam = mk(       # onda de choque subaquática
    (0.00, {}),
    (0.70, dict(body_r=[-20, 0, 0], body_p=[0, 4, 4], head_r=[-20, 0, 0], jaw_r=[34, 0, 0], weapon_r=[0, 0, UP * 0.7], weapon_p=[0, 8, 6], legR_r=[6, 0, 0], legL_r=[6, 0, 0], shinR_r=[10, 0, 0], shinL_r=[10, 0, 0], eyes_s=[1.25] * 3, coral_back_r=[-18, 0, 0], coral_head_r=[-14, 0, 0])),
    (0.95, dict(body_r=[40, 0, 0], body_p=[0, -5, -8], head_r=[30, 0, 0], jaw_r=[44, 0, 0], weapon_r=[0, 0, DOWN * 0.12], weapon_p=[0, -6, -10], legR_r=[-30, 0, 0], legL_r=[-30, 0, 0], shinR_r=[44, 0, 0], shinL_r=[44, 0, 0], tail1_r=[22, 0, 0], eyes_s=[1.3] * 3)),
    (1.40, dict(body_r=[30, 0, 0], body_p=[0, -4, -7], head_r=[22, 0, 0], weapon_r=[0, 0, DOWN * 0.12], weapon_p=[0, -6, -10], legR_r=[-26, 0, 0], legL_r=[-26, 0, 0], shinR_r=[38, 0, 0], shinL_r=[38, 0, 0])),
    (2.00, {}),
)
ground_slam_len = 2.0

charge = mk(        # investida: loop curto
    (0.00, dict(body_r=[26, 0, 0], head_r=[12, 0, 0], weapon_r=[0, 56, 0], weapon_p=[0, 0, -2], legR_r=[-42, 0, 0], legL_r=[40, 0, 0], shinL_r=[60, 0, 0], shinR_r=[12, 0, 0], tail1_r=[0, 10, 0], jaw_r=[40, 0, 0], eyes_s=[1.2] * 3)),
    (0.20, dict(body_r=[28, 6, 0], head_r=[14, 0, 0], weapon_r=[0, 56, 0], weapon_p=[0, 0, -2], legR_r=[40, 0, 0], legL_r=[-42, 0, 0], shinR_r=[60, 0, 0], shinL_r=[12, 0, 0], tail1_r=[0, -10, 0], jaw_r=[40, 0, 0], eyes_s=[1.2] * 3)),
    (0.40, dict(body_r=[26, 0, 0], head_r=[12, 0, 0], weapon_r=[0, 56, 0], weapon_p=[0, 0, -2], legR_r=[-42, 0, 0], legL_r=[40, 0, 0], shinL_r=[60, 0, 0], shinR_r=[12, 0, 0], tail1_r=[0, 10, 0], jaw_r=[40, 0, 0], eyes_s=[1.2] * 3)),
)
charge_len = 0.40

guard = mk(
    (0.00, {}),
    (0.25, dict(body_r=[6, 0, 0], body_p=[0, -1.5, 0], head_r=[8, 0, 0], weapon_r=[0, 0, UP * 0.45], weapon_p=[0, 5, 5], legR_r=[-8, 0, 0], legL_r=[-8, 0, 0], shinR_r=[14, 0, 0], shinL_r=[14, 0, 0], jaw_r=[2, 0, 0])),
    (0.60, dict(body_r=[6, 0, 0], body_p=[0, -1.5, 0], head_r=[8, 0, 0], weapon_r=[0, 0, UP * 0.45], weapon_p=[0, 5, 5], legR_r=[-8, 0, 0], legL_r=[-8, 0, 0], shinR_r=[14, 0, 0], shinL_r=[14, 0, 0], jaw_r=[2, 0, 0])),
    (0.90, {}),
)
guard_len = 0.9

hurt = mk(
    (0.00, {}),
    (0.10, dict(body_r=[-16, 0, 6], body_p=[0, 0, 4], head_r=[-20, 8, 0], jaw_r=[40, 0, 0], weapon_r=[0, 0, 8], weapon_p=[0, 0, 4], tail1_r=[-12, 0, 0], eyes_s=[1.2] * 3)),
    (0.45, {}),
)
hurt_len = 0.45

roar = mk(          # aparição / rugido
    (0.00, dict(body_r=[16, 0, 0], head_r=[22, 0, 0], weapon_r=[0, 0, 0], weapon_p=[0, -3, -2], eyes_s=[0.5] * 3)),
    (0.70, dict(body_r=[-12, 0, 0], body_p=[0, 2, 3], head_r=[-30, 0, 0], jaw_r=[66, 0, 0], weapon_r=[0, 0, UP * 0.5], weapon_p=[0, 8, 6], eyes_s=[1.35] * 3,
                coral_head_r=[-16, 0, 0], coral_back_r=[-20, 0, 0], tail1_r=[-8, 0, 0])),
    (1.50, dict(body_r=[-12, 0, 0], body_p=[0, 2, 3], head_r=[-30, 0, 0], jaw_r=[64, 0, 0], weapon_r=[0, 0, UP * 0.5], weapon_p=[0, 8, 6], eyes_s=[1.4] * 3,
                coral_head_r=[-16, 0, 4], coral_back_r=[-20, 0, -4], tail1_r=[-8, 0, 0])),
    (2.30, {}),
)
roar_len = 2.3

death = mk(
    (0.00, {}),
    (0.25, dict(body_r=[-14, 0, 0], head_r=[-24, 0, 0], jaw_r=[50, 0, 0], eyes_s=[1.2] * 3, weapon_r=[0, 0, 6], armR_r=[-30, 0, 0])),
    (0.90, dict(root_r=[-30, 0, 0], root_p=[0, -4, 6], body_r=[-12, 0, 0], head_r=[-30, 0, 0], jaw_r=[40, 0, 0], legR_r=[-18, 0, 0], legL_r=[12, 0, 0], shinR_r=[30, 0, 0], shinL_r=[10, 0, 0], eyes_s=[0.8] * 3, weapon_r=[0, 40, 0], weapon_p=[8, -10, -8])),
    (1.70, dict(root_r=[-90, 0, 0], root_p=[0, -1, 22], body_r=[-4, 0, 0], head_r=[-12, 12, 0], jaw_r=[30, 0, 0], legR_r=[-8, 0, 6], legL_r=[4, 0, -6], shinR_r=[14, 0, 0], shinL_r=[10, 0, 0], eyes_s=[0.1] * 3, weapon_r=[0, 85, 10], weapon_p=[14, -14, -2], tail1_r=[0, 12, 0], tail2_r=[0, 16, 0], coral_back_r=[10, 0, 0], coral_head_r=[8, 0, 0])),
)
death_len = 1.7


def follow(fn, length, loop):
    """Acrescenta sobreposição (follow-through): cauda, corais e cabeça atrasam em relação ao corpo."""
    def at(t):
        if loop is True:
            return fn(t % length)
        return fn(min(max(t, 0.0), length))

    def g(t):
        p = {k: v.copy() for k, v in at(t).items()}
        def body_y(q): return q["body_r"][1] + q["root_r"][1]
        def body_x(q): return q["body_r"][0] + q["root_r"][0] * 0.0
        for key, d, c in (("tail1_r", 0.07, 0.8), ("tail2_r", 0.13, 1.0), ("tailfin_r", 0.19, 1.1)):
            q = at(t - d)
            p[key][1] += float(np.clip(-c * (body_y(p) - body_y(q)), -32, 32))
            p[key][0] += float(np.clip(-0.5 * c * (body_x(p) - body_x(q)), -18, 18))
        q = at(t - 0.10)
        p["head_r"][1] += float(np.clip(-0.35 * (body_y(p) - body_y(q)), -14, 14))
        p["head_r"][0] += float(np.clip(-0.30 * (body_x(p) - body_x(q)), -12, 12))
        p["coral_back_r"][0] += float(np.clip(-0.9 * (body_x(p) - body_x(q)), -20, 20))
        p["coral_head_r"][0] += float(np.clip(-0.9 * (body_x(p) - body_x(q)), -20, 20))
        p["coral_back_r"][2] += float(np.clip(0.5 * (body_y(p) - body_y(q)), -16, 16))
        return p
    return g


# Os braços na morte não usam IK (a arma cai)
NO_IK = {"death"}

ANIMS = {
    "idle": (idle, 3.0, True), "walk": (walk, 1.0, True), "run": (run, 0.55, True),
    "swim": (swim, 1.4, True), "swim_idle": (swim_idle, 3.2, True),
    "slash_h": (slash_h, slash_h_len, False), "slash_v": (slash_v, slash_v_len, False),
    "overhead": (overhead, overhead_len, False), "spin": (spin, spin_len, False),
    "thrust": (thrust, thrust_len, False), "tail_whip": (tail_whip, tail_whip_len, False),
    "bite": (bite, bite_len, False), "ground_slam": (ground_slam, ground_slam_len, False),
    "charge": (charge, charge_len, True), "guard": (guard, guard_len, False),
    "hurt": (hurt, hurt_len, False), "roar": (roar, roar_len, False), "death": (death, death_len, "hold"),
}

# eventos de som/partícula (tempo -> evento)
SND = {
    "walk": {0.0: "step", 0.5: "step"}, "run": {0.0: "step", 0.275: "step"},
    "swim": {0.0: "swim", 0.7: "swim"},
    "idle": {0.0: "breath"},
    "slash_h": {0.18: "swing", 0.46: "hit_axe"}, "slash_v": {0.22: "swing", 0.52: "hit_axe"},
    "overhead": {0.60: "charge_up", 0.90: "slam"}, "spin": {0.30: "swing", 0.75: "swing", 1.05: "swing"},
    "thrust": {0.30: "swing", 0.52: "hit_axe"}, "tail_whip": {0.30: "swish", 0.52: "whip"},
    "bite": {0.20: "jaw_open", 0.42: "bite"}, "ground_slam": {0.15: "charge_up", 0.95: "slam", 1.0: "shockwave"},
    "charge": {0.0: "step", 0.2: "step"}, "guard": {0.15: "guard"},
    "hurt": {0.0: "hurt"}, "roar": {0.30: "roar", 0.70: "roar_loud"}, "death": {0.0: "death"},
}
PRT = {
    "overhead": {0.90: "slam_burst"}, "ground_slam": {0.95: "shock_ring"}, "spin": {0.55: "bubble_trail", 0.95: "bubble_trail"},
    "slash_h": {0.46: "slash_arc"}, "slash_v": {0.52: "slash_arc"}, "thrust": {0.52: "bubble_trail"},
    "roar": {0.70: "roar_bubbles"}, "charge": {0.0: "bubble_trail"}, "swim": {0.0: "bubble_trail"},
    "tail_whip": {0.52: "bubble_trail"}, "bite": {0.42: "blood_bubble"}, "death": {0.9: "roar_bubbles"},
}


# ----------------------------------------------------------------- amostragem + IK
TOL = 0.6
clipped = []


def reach_err(wr, wp, guess):
    e = 0.0
    for sg in (1, -1):
        tgt = grip_world(sg, wr, wp, Z3, Z3)
        _, _, er = arm_ik(sg, tgt, guess[sg], rest=([-62, 0, 0], -55))
        e = max(e, er)
    return e


def fit_weapon(wr, wp, guess):
    """Reduz a amplitude da pose da arma (posição primeiro, depois rotação) até as duas mãos alcançarem o cabo."""
    if reach_err(wr, wp, guess) <= TOL:
        return wr, wp, 1.0
    lo, hi = 0.0, 1.0
    if reach_err(wr, wp * 0, guess) <= TOL:          # só a posição é o problema
        for _ in range(7):
            mid = (lo + hi) / 2
            if reach_err(wr, wp * mid, guess) <= TOL:
                lo = mid
            else:
                hi = mid
        return wr, wp * lo, lo
    for _ in range(7):                                # rotação também
        mid = (lo + hi) / 2
        if reach_err(wr * mid, wp * mid, guess) <= TOL:
            lo = mid
        else:
            hi = mid
    return wr * lo, wp * lo, lo


# instantes de impacto (s) = ticks de impacto do servidor / 20  (SharkWarriorEntity.Attack)
IMPACTS = {"slash_h": [0.45], "slash_v": [0.50], "overhead": [0.90], "spin": [0.55, 0.75, 0.95],
           "ground_slam": [0.95]}
BLADE_PT = np.array([-28.0, 19.8, -11.0])      # ponto do eixo do cabo, junto da lâmina
ROOT_PIVOT, BODY_PIVOT = np.zeros(3), np.array([0.0, 16.0, 0.0])
roll_report = {}


def blade_world(p, wr, wp):
    q = apply_bone(BLADE_PT, W0, wr, wp)
    q = apply_bone(q, BODY_PIVOT, p["body_r"], p["body_p"])
    return apply_bone(q, ROOT_PIVOT, p["root_r"], p["root_p"])


def frame_rot(p, wr_noroll):
    """Orientação (no frame raiz) do osso da arma SEM a rotação de rolagem em torno do cabo."""
    return Rm(p["root_r"]) @ Rm(p["body_r"]) @ Rm([0, wr_noroll[1], wr_noroll[2]])


def edge_roll(frames, name, length):
    """Gira o machado em volta do cabo para o FIO da lâmina ir na frente do movimento (em vez da face plana)."""
    if name not in IMPACTS:
        return None
    dt = frames[1][0] - frames[0][0]
    pos = np.array([blade_world(f[1], f[2], f[3]) for f in frames])
    vel = np.gradient(pos, dt, axis=0)
    thetas = []
    for ti in IMPACTS[name]:
        k0 = max(0, int(round((ti - 0.07) / dt)))
        k1 = min(len(frames) - 1, int(round((ti + 0.03) / dt)))
        vs = []
        for k in range(k0, k1 + 1):
            f = frames[k]
            v = frame_rot(f[1], f[2]).T @ vel[k]       # velocidade no frame do osso da arma
            vs.append(v)
        v = np.mean(vs, axis=0)
        n = np.hypot(v[1], v[2])
        if n < 0.35 * np.linalg.norm(v) or n < 1e-6:
            continue                                   # movimento ao longo do cabo (estocada): não precisa girar
        alpha = math.atan2(-v[2], -v[1])               # direção "pendurada" da lâmina = direção do movimento
        thetas.append(-math.degrees(alpha))
    if not thetas:
        return None
    ang = math.degrees(math.atan2(np.mean([math.sin(math.radians(t)) for t in thetas]),
                                  np.mean([math.cos(math.radians(t)) for t in thetas])))
    first, last = min(IMPACTS[name]), max(IMPACTS[name])
    up_end = max(0.12, first - 0.14)
    down_start = min(length - 0.1, last + 0.12)
    out = []
    for f in frames:
        t = f[0]
        if t <= up_end:
            w = ease(max(0.0, t / up_end))
        elif t <= down_start:
            w = 1.0
        else:
            w = 1.0 - ease(min(1.0, (t - down_start) / max(1e-6, length - down_start)))
        out.append(ang * w)
    roll_report[name] = round(ang)
    return out


def check_edge(frames, name):
    """Mede, no instante do impacto, o ângulo entre a velocidade da lâmina e a face plana (deve ser ~90°)."""
    dt = frames[1][0] - frames[0][0]
    pos = np.array([blade_world(f[1], f[2], f[3]) for f in frames])
    vel = np.gradient(pos, dt, axis=0)
    res = []
    for ti in IMPACTS[name]:
        k = min(len(frames) - 1, int(round(ti / dt)))
        f = frames[k]
        Rt = frame_rot(f[1], f[2]) @ Rm([f[3][0] * 0 + f[2][0], 0, 0]) if False else None
        R = Rm(f[1]["root_r"]) @ Rm(f[1]["body_r"]) @ Rm(f[2])
        nrm = R @ np.array([0, 0, 1.0])
        hang = R @ np.array([0, -1.0, 0])
        v = vel[k]
        sp = np.linalg.norm(v)
        if sp < 1e-6:
            continue
        res.append((round(math.degrees(math.acos(abs(float(nrm @ v) / sp)))), round(float(hang @ v) / sp, 2), round(sp / 1.0)))
    return res


def sample(name, fn, length, loop):
    ts = list(np.arange(0, length + 1e-9, STEP))
    if abs(ts[-1] - length) > 1e-6:
        ts.append(length)
    use_ik = name not in NO_IK
    fn = follow(fn, length, loop)
    prev_arm = {}
    jump = [0.0]
    guess = {1: ([-70, 0, 0], -50), -1: ([-70, 0, 0], -50)}
    tracks = {}
    max_err = 0.0

    def add(bone, ch, t, v):
        v = [float(x) for x in v]
        if ch == "rotation":          # frame de projeto (IK) -> convenção Bedrock/GeckoLib: inverte Y e Z
            v = [v[0], -v[1], -v[2]]
        elif ch == "position":
            v = [-v[0], v[1], v[2]]
        tracks.setdefault(bone, {}).setdefault(ch, []).append((t, [round(x, 3) + 0.0 for x in v]))

    # ---- passo 1: poses + ajuste de alcance + IK dos braços
    frames = []
    for t in ts:
        p = fn(t % length if (loop is True and t >= length) else t)
        wr, wp = p["weapon_r"], p["weapon_p"]
        if use_ik:
            wr, wp, lam = fit_weapon(wr, wp, guess)
            if lam < 0.999:
                clipped.append(lam)
        arms = {}
        for sg, s in ((1, "R"), (-1, "L")):
            if use_ik:
                tgt = grip_world(sg, wr, wp, Z3, Z3)
                sh, el, err = arm_ik(sg, tgt, guess[sg], rest=([-62, 0, 0], -55))
                max_err = max(max_err, err)
                guess[sg] = (sh, el)
                cur = np.array(list(sh) + [el])
                if sg in prev_arm:
                    jump[0] = max(jump[0], float(np.max(np.abs(cur - prev_arm[sg]))))
                prev_arm[sg] = cur
            else:
                sh, el = p[f"arm{s}_r"], -20 if name == "death" else 0
            arms[s] = (sh, el)
        frames.append((t, p, np.array(wr, float), np.array(wp, float), arms))

    # ---- passo 2: rolagem do machado em torno do cabo -> fio na frente do golpe
    rolls = edge_roll(frames, name, length) if use_ik else None
    if rolls is not None:
        frames = [(t, p, wr + np.array([r, 0, 0]), wp, arms) for (t, p, wr, wp, arms), r in zip(frames, rolls)]
        edge_report[name] = check_edge(frames, name)

    # ---- passo 3: emite as trilhas
    for t, p, wr, wp, arms in frames:
        add("root", "rotation", t, p["root_r"]); add("root", "position", t, p["root_p"])
        add("body", "rotation", t, p["body_r"]); add("body", "position", t, p["body_p"])
        add("head", "rotation", t, p["head_r"]); add("jaw", "rotation", t, p["jaw_r"])
        add("tail1", "rotation", t, p["tail1_r"]); add("tail2", "rotation", t, p["tail2_r"]); add("tail_fin", "rotation", t, p["tailfin_r"])
        add("leg_R", "rotation", t, p["legR_r"]); add("leg_L", "rotation", t, p["legL_r"])
        add("shin_R", "rotation", t, p["shinR_r"]); add("shin_L", "rotation", t, p["shinL_r"])
        add("foot_R", "rotation", t, p["footR_r"]); add("foot_L", "rotation", t, p["footL_r"])
        add("weapon", "rotation", t, wr); add("weapon", "position", t, wp)
        add("coral_head", "rotation", t, p["coral_head_r"]); add("coral_back", "rotation", t, p["coral_back_r"])
        add("chest_eyes", "scale", t, p["eyes_s"])
        for s in ("R", "L"):
            sh, el = arms[s]
            add(f"arm_{s}", "rotation", t, sh)
            add(f"forearm_{s}", "rotation", t, [el, 0, 0])
    return tracks, (max_err, jump[0])


edge_report = {}


def tracks_to_json(tracks):
    bones = {}
    for b, chs in tracks.items():
        for ch, arr in chs.items():
            base = 1.0 if ch == "scale" else 0.0
            if all(abs(x - base) < 1e-3 for _, v in arr for x in v):
                continue
            # remove pontos colineares/redundantes
            out = {}
            prev = None
            for i, (t, v) in enumerate(arr):
                if prev is not None and i < len(arr) - 1 and all(abs(a - b2) < 1e-3 for a, b2 in zip(v, prev)) and \
                        all(abs(a - b2) < 1e-3 for a, b2 in zip(v, arr[i + 1][1])):
                    continue
                out[f"{t:.3f}"] = v
                prev = v
            bones.setdefault(b, {})[ch] = out
    return bones


anims = {}
report = {}
for name, (fn, length, loop) in ANIMS.items():
    clipped.clear()
    tr, err = sample(name, fn, length, loop)
    report[name] = (round(err[0], 2), f"salto máx. braço {err[1]:.0f}°/quadro", f"{len(clipped)} limitados, min {min(clipped):.2f}" if clipped else "ok")
    a = {"animation_length": round(length, 3), "bones": tracks_to_json(tr)}
    if loop is True:
        a["loop"] = True
    elif loop == "hold":
        a["loop"] = "hold_on_last_frame"
    if name in SND:
        a["sound_effects"] = {f"{t:.2f}": {"effect": f"{MOD}.{n}"} for t, n in SND[name].items()}
    if name in PRT:
        a["particle_effects"] = {f"{t:.2f}": {"effect": n, "locator": "root"} for t, n in PRT[name].items()}
    anims[f"animation.shark_warrior.{name}"] = a

import os
os.makedirs(OUT, exist_ok=True)
json.dump({"format_version": "1.8.0", "animations": anims}, open(f"{OUT}/shark_warrior.animation.json", "w"))
print("erro IK máximo por animação (px):", report)
print("rolagem do machado (graus):",roll_report)
print("fio na frente do golpe [ângulo vel×face (90=ideal), vel·lâmina (+=fio à frente), velocidade]:",edge_report)
print("bytes:", os.path.getsize(f"{OUT}/shark_warrior.animation.json"))
