"""Gera geo.json (Bedrock 1.12.0 / GeckoLib 4), textura e glowmask do Guerreiro Tubarão de Coral."""
import json, math, random, sys
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
TEX_W = TEX_H = 256

# ------------------------------------------------------------------ paletas
P = {
    "skin": [(112, 120, 128), (124, 132, 140), (100, 108, 116), (134, 142, 150), (90, 97, 105)],
    "belly": [(190, 198, 206), (202, 210, 216), (178, 186, 194)],
    "blue": [(32, 72, 164), (40, 86, 182), (26, 58, 142)],
    "orange": [(236, 142, 42), (250, 172, 52), (212, 112, 30)],
    "red": [(202, 52, 42), (226, 72, 52), (172, 36, 36)],
    "cblue": [(52, 92, 222), (72, 122, 242), (36, 66, 182)],
    "purple": [(152, 52, 192), (176, 76, 212), (122, 36, 162)],
    "pink": [(212, 62, 152), (232, 90, 172), (180, 44, 126)],
    "prism": [(76, 172, 152), (92, 192, 166), (62, 146, 132), (102, 206, 182)],
    "prism_d": [(44, 108, 100), (54, 126, 114), (36, 92, 86)],
    "stone": [(40, 40, 46), (55, 55, 62), (30, 30, 34), (70, 70, 78)],
    "steel": [(112, 114, 122), (142, 144, 152), (92, 94, 102)],
    "tooth": [(238, 238, 228), (216, 216, 206)],
    "glow": [(224, 255, 255), (186, 244, 248), (160, 232, 240)],
    "claw": [(62, 62, 68), (80, 80, 88), (48, 48, 54)],
    "gum": [(120, 40, 50), (140, 50, 60)],
}
TINT = {k: tuple(int(sum(c[i] for c in v) / len(v)) for i in range(3)) for k, v in P.items()}

rng = random.Random(7)
img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
glow = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
px = img.load()
gx = glow.load()

bones = {}
order = []


def bone(name, parent, pivot):
    bones[name] = {"name": name, "pivot": list(pivot), "cubes": []}
    if parent:
        bones[name]["parent"] = parent
    order.append(name)


cubes_todo = []


def cube(b, origin, size, mat, rot=None, rpivot=None, inflate=0.0, feat=None):
    if b == "weapon":  # arma mais perto do corpo (alcance dos braços)
        origin = (origin[0], origin[1], origin[2] + 2)
        rpivot = None if rpivot is None else (rpivot[0], rpivot[1], rpivot[2] + 2)
    cubes_todo.append(dict(b=b, origin=list(origin), size=[int(math.ceil(s)) if abs(s - round(s)) > 1e-6 else int(round(s)) for s in size],
                           mat=mat, rot=rot, rpivot=rpivot, inflate=inflate, feat=feat or {}))


# ------------------------------------------------------------------ pintura
def shade(mat):
    pal = P[mat]
    return pal[rng.randrange(len(pal))]


def fill(x0, y0, w, h, mat, noise=True):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            px[x, y] = shade(mat) + (255,)


def stripes(x0, y0, w, h, face_seed):
    r = random.Random(face_seed)
    x = r.randrange(1, 3)
    while x < w - 1:
        top = r.randrange(0, max(1, h // 3))
        ln = r.randrange(max(2, h // 3), max(3, h - top))
        for y in range(y0 + top, min(y0 + h, y0 + top + ln)):
            if r.random() < 0.9:
                px[x0 + x, y] = shade("blue") + (255,)
                if r.random() < 0.35 and x + 1 < w:
                    px[x0 + x + 1, y] = shade("blue") + (255,)
        x += r.randrange(3, 6)


def speckle(x0, y0, w, h, mat, density, face_seed):
    r = random.Random(face_seed)
    for _ in range(int(w * h * density)):
        px[x0 + r.randrange(w), y0 + r.randrange(h)] = shade(mat) + (255,)


def paint_cube(c, u, v, idx):
    w, h, d = c["size"]
    mat = c["mat"]
    feat = c["feat"]
    faces = {
        "east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h),
        "south": (u + 2 * d + w, v + d, w, h), "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
    }
    for fname, (x0, y0, fw, fh) in faces.items():
        base = feat.get("face_mat", {}).get(fname, mat)
        fill(x0, y0, fw, fh, base)
        if feat.get("skin") and base == "skin":
            if fname != "up" and fname != "down":
                stripes(x0, y0, fw, fh, idx * 31 + hash(fname) % 97)
            speckle(x0, y0, fw, fh, "blue", 0.04, idx * 17 + len(fname))
        if feat.get("dark_bottom") and fname in ("east", "west", "north", "south"):
            for yy in range(y0 + fh - 2, y0 + fh):
                for xx in range(x0, x0 + fw):
                    px[xx, yy] = shade("stone") + (255,)
    # ---------- detalhes específicos
    if feat.get("belly"):  # frente clara com listras azuis
        x0, y0, fw, fh = faces["north"]
        for y in range(y0, y0 + fh):
            for x in range(x0 + 2, x0 + fw - 2):
                px[x, y] = shade("belly") + (255,)
        for xx in (x0 + 4, x0 + fw // 2 - 1, x0 + fw - 5):
            for y in range(y0 + 1, y0 + fh - 2):
                if rng.random() < 0.92:
                    px[xx, y] = shade("blue") + (255,)
                    px[xx + 1, y] = shade("blue") + (255,)
    if feat.get("eye"):  # olho do tubarão
        for fname, ex in (("east", feat["eye"][0]), ("west", feat["eye"][1])):
            x0, y0, fw, fh = faces[fname]
            ey = y0 + feat["eye"][2]
            for dx in range(2):
                for dy in range(2):
                    px[x0 + ex + dx, ey + dy] = (12, 12, 16, 255)
            px[x0 + ex, ey] = (245, 245, 245, 255)
            # guelras (3 riscos)
            gxo = x0 + (fw - 4 if fname == "east" else 1) - (0 if fname == "east" else 0)
    if feat.get("gills"):
        for fname, off in (("east", 1), ("west", feat["size_d"] - 3)):
            x0, y0, fw, fh = faces[fname]
            for k in range(3):
                for y in range(y0 + 2, y0 + fh - 2):
                    px[x0 + off + k, y] = (60, 66, 74, 255)
    if feat.get("teeth_face"):
        for fname in feat["teeth_face"]:
            x0, y0, fw, fh = faces[fname]
            for x in range(x0, x0 + fw):
                px[x, y0] = shade("gum") + (255,)
    if feat.get("eyeglow"):  # olho de guardião: esclera brilhante + pupila
        x0, y0, fw, fh = faces["north"]
        for y in range(y0, y0 + fh):
            for x in range(x0, x0 + fw):
                px[x, y] = shade("glow") + (255,)
                gx[x, y] = (255, 255, 255, 255)
        cx, cy = x0 + fw // 2, y0 + fh // 2
        for dx in (0, 1):
            for dy in (0, 1):
                px[cx - 1 + dx + (0 if fw % 2 else 0), cy - 1 + dy] = (20, 60, 70, 255)
                gx[cx - 1 + dx, cy - 1 + dy] = (0, 0, 0, 0)
        for fname in ("east", "west", "south", "up", "down"):
            x0, y0, fw, fh = faces[fname]
            for y in range(y0, y0 + fh):
                for x in range(x0, x0 + fw):
                    gx[x, y] = (255, 255, 255, 255)
    if feat.get("glow"):
        for fname, (x0, y0, fw, fh) in faces.items():
            for y in range(y0, y0 + fh):
                for x in range(x0, x0 + fw):
                    if rng.random() < feat["glow"]:
                        gx[x, y] = px[x, y]
    if feat.get("serrate"):  # lâmina serrilhada na face norte/sul
        for fname in ("north", "south"):
            x0, y0, fw, fh = faces[fname]
            for y in range(y0, y0 + fh):
                for x in range(x0, x0 + fw):
                    if (x - x0 + y - y0) % 7 == 0:
                        px[x, y] = shade("steel") + (255,)
            for x in range(x0, x0 + fw):
                px[x, y0 + fh - 1] = shade("steel") + (255,)
    if feat.get("pupil_dark"):
        pass


# ------------------------------------------------------------------ esqueleto
bone("root", None, (0, 0, 0))
bone("body", "root", (0, 16, 0))
bone("chest_eyes", "body", (0, 24, -5))
bone("coral_back", "body", (0, 26, 5))
bone("head", "body", (0, 32, 0))
bone("jaw", "head", (0, 34, -4))
bone("coral_head", "head", (0, 40, 0))
bone("head_fin", "head", (0, 40, 1))
bone("tail1", "body", (0, 14, 4))
bone("tail2", "tail1", (0, 13.5, 12))
bone("tail_fin", "tail2", (0, 13, 19))
for sg, s in ((1, "R"), (-1, "L")):   # R = +x
    bone(f"arm_{s}", "body", (sg * 10.5, 28, 0))
    bone(f"pad_{s}", f"arm_{s}", (sg * 10.5, 28, 0))
    bone(f"forearm_{s}", f"arm_{s}", (sg * 10.5, 18, 0))
    bone(f"bracer_{s}", f"forearm_{s}", (sg * 10.5, 14, 0))
    bone(f"hand_{s}", f"forearm_{s}", (sg * 10.5, 8, 0))
    bone(f"leg_{s}", "root", (sg * 4, 14, 0))
    bone(f"shin_{s}", f"leg_{s}", (sg * 4, 7, 0.5))
    bone(f"foot_{s}", f"shin_{s}", (sg * 4, 1.5, -1))
bone("weapon", "body", (0, 19.8, -11))

SK = {"skin": True}

# --- tronco
cube("body", (-8, 14, -4.5), (16, 17, 9), "skin", feat={"skin": True, "belly": True})
cube("body", (-6, 11, -3.5), (12, 4, 7), "skin", feat=SK)
cube("body", (-9, 28, -4), (18, 4, 8), "skin", feat=SK)           # trapézios / ombros
# --- olhos de guardião no peito (cacho)
for i, (ox, oy, oz, sz) in enumerate([(-3.5, 25, -6.3, 4), (0.5, 26, -6.3, 4), (-1.5, 21.5, -6.3, 4),
                                       (-5, 21, -5.9, 3), (3.2, 22.5, -5.9, 3), (-2, 29, -5.9, 3)]):
    cube("chest_eyes", (ox, oy, oz), (sz, sz, 2), "glow", feat={"eyeglow": True})

# --- cabeça
cube("head", (-5, 32, -5), (10, 8, 10), "skin", feat={"skin": True, "eye": (6, 2, 3), "gills": True, "size_d": 10})
cube("head", (-4, 34, -12), (8, 4, 7), "skin", feat=SK)
cube("head", (-3, 34.5, -14.5), (6, 3, 3), "skin", feat={"face_mat": {"north": "stone"}})
for i, x in enumerate((-3.5, -1.5, 0.5, 2.5)):
    cube("head", (x, 32.9, -13.0), (1, 2, 1), "tooth")
for x in (-3.5, 2.5):
    for z in (-10.5, -8.5, -6.5):
        cube("head", (x, 32.9, z), (1, 2, 1), "tooth")
# mandíbula
cube("jaw", (-4, 32, -12), (8, 2, 7), "skin", feat={"face_mat": {"up": "gum"}})
for x in (-3.5, -1.5, 0.5, 2.5):
    cube("jaw", (x, 33.9, -12.2), (1, 2, 1), "tooth")
for x in (-3.5, 2.5):
    for z in (-10.5, -8.5, -6.5):
        cube("jaw", (x, 33.9, z), (1, 2, 1), "tooth")
# barbatana dorsal da cabeça
cube("head_fin", (-0.5, 40, -1), (1, 7, 5), "skin", rot=[-18, 0, 0], rpivot=(0, 40, 2), feat=SK)
cube("head_fin", (-0.5, 45, 1.5), (1, 3, 3), "skin", rot=[-30, 0, 0], rpivot=(0, 45, 3), feat=SK)

# --- corais na cabeça
r = random.Random(11)
for i in range(11):
    mat = ["orange", "orange", "cblue", "cblue", "red", "purple", "pink"][i % 7]
    x = -4.5 + i * 0.9 + r.uniform(-0.3, 0.3)
    h = r.randint(4, 8)
    cube("coral_head", (x, 39.5, r.uniform(-4, 3)), (2, h, 2), mat, rot=[r.uniform(-18, 18), 0, r.uniform(-22, 22)],
         rpivot=(x + 1, 40, 0))
for i in range(4):
    cube("coral_head", (-4 + i * 2.3, 40, 3.2), (2, 5 + i % 3, 2), ["cblue", "purple", "cblue", "red"][i],
         rot=[16, 0, (i - 1.5) * 12], rpivot=(-3 + i * 2.3, 40, 4))

# --- corais nas costas
for i in range(9):
    mat = ["cblue", "cblue", "purple", "red", "orange", "cblue", "pink", "cblue", "red"][i]
    x = -7 + i * 1.7 + r.uniform(-0.4, 0.4)
    cube("coral_back", (x, 31, r.uniform(2.5, 5)), (2, r.randint(4, 8), 2), mat,
         rot=[r.uniform(10, 24), 0, r.uniform(-20, 20)], rpivot=(x + 1, 31, 4))

# --- braços e armaduras
for sg, s in ((1, "R"), (-1, "L")):
    ax = sg * 10.5
    cube(f"arm_{s}", (ax - 2.5, 18, -2.5), (5, 12, 5), "skin", feat=SK)
    cube(f"forearm_{s}", (ax - 2.5, 8, -2.5), (5, 10, 5), "skin", feat=SK)
    # manoplas / mãos com garras
    cube(f"hand_{s}", (ax - 2.5, 3.5, -3), (5, 5, 6), "skin", feat={"face_mat": {"down": "claw"}})
    for k in (-1.5, 0.2, 1.9):
        cube(f"hand_{s}", (ax + k - 0.5, 2, -3.2), (1, 2, 1), "claw")
    # ombreira prismarinho + corais
    cube(f"pad_{s}", (ax - 4.5, 28.5, -4), (9, 3, 8), "prism", feat={"glow": 0.0})
    cube(f"pad_{s}", (ax - 3.5, 31.5, -3), (7, 2, 6), "prism_d")
    for i, m in enumerate(["red", "orange", "purple", "red", "cblue"]):
        x = ax - 3.5 + i * 1.6
        cube(f"pad_{s}", (x, 33, r.uniform(-2.5, 1.5)), (2, r.randint(4, 7), 2), m,
             rot=[r.uniform(-15, 15), 0, sg * r.uniform(5, 30)], rpivot=(x + 1, 33, 0))
    # braçadeira
    cube(f"bracer_{s}", (ax - 3.5, 11.5, -3.5), (7, 4, 7), "prism", feat={})
    cube(f"bracer_{s}", (ax - 2.5, 15.2, -3.5), (5, 2, 7), "red")
    for i, m in enumerate(["red", "cblue", "purple"]):
        cube(f"bracer_{s}", (ax - 3 + i * 2, 15.5, -1.5), (2, 5 + i, 2), m,
             rot=[0, 0, sg * (10 + 12 * i)], rpivot=(ax - 2 + i * 2, 15.5, -0.5))
    # pernas
    lx = sg * 4
    cube(f"leg_{s}", (lx - 3, 7, -3), (6, 8, 6), "skin", feat=SK)
    cube(f"shin_{s}", (lx - 2.5, 1.5, -2.5), (5, 5.5, 5), "skin", feat=SK)
    cube(f"foot_{s}", (lx - 3, 0, -5.5), (6, 2, 8), "skin", feat={"face_mat": {"down": "claw"}})
    for k in (-2.2, -0.5, 1.2):
        cube(f"foot_{s}", (lx + k, 0, -7), (1.5, 1.5, 2), "claw")
cube("leg_R", (6.5, 7.5, -1.5), (1, 3, 3), "red")  # coral tornozelo solto
cube("leg_L", (-7.5, 7.5, -1.5), (1, 3, 3), "cblue")

# --- cauda
cube("tail1", (-3, 11, 3.5), (6, 7, 8), "skin", feat=SK)
cube("tail2", (-2.5, 11, 11), (5, 6, 8), "skin", feat=SK)
cube("tail_fin", (-0.5, 11, 18), (1, 12, 7), "skin", rot=[-22, 0, 0], rpivot=(0, 13, 19), feat=SK)
cube("tail_fin", (-0.5, 4, 18.5), (1, 8, 5), "skin", rot=[30, 0, 0], rpivot=(0, 13, 19), feat=SK)
cube("tail_fin", (-0.5, 17, 20), (1, 5, 3), "skin", rot=[-35, 0, 0], rpivot=(0, 17, 20), feat=SK)

# --- arma: machado-tridente de prismarinho
cube("weapon", (-20, 18.8, -14), (40, 2, 2), "prism", feat={"face_mat": {"down": "prism_d"}})
for x in (-9, 3, 12):     # anéis do cabo
    cube("weapon", (x, 18.5, -14.3), (1, 2.6, 2.6), "prism_d")
cube("weapon", (-24, 17.5, -14.5), (5, 5, 3), "prism", feat={})         # bloco de encaixe
cube("weapon", (-24, 22.5, -14.2), (5, 2, 2.4), "prism_d")
for i, m in enumerate(["red", "red", "orange"]):                         # coral no encaixe
    cube("weapon", (-24 + i * 1.6, 22.5, -14 + i * 0.3), (2, 5 + i, 2), m,
         rot=[0, 0, -18 + 18 * i], rpivot=(-23 + i * 1.6, 22.5, -13))
# lâmina larga serrilhada
cube("weapon", (-33, 13, -13.7), (10, 7, 1.4) if False else (10, 7, 2), "stone", feat={"serrate": True})
cube("weapon", (-31, 8.5, -13.7), (8, 5, 2), "stone", feat={"serrate": True}, rot=[0, 0, 12], rpivot=(-27, 11, -13))
cube("weapon", (-30, 20, -13.7), (7, 5, 2), "steel", rot=[0, 0, -15], rpivot=(-26, 22, -13))
cube("weapon", (-30, 14, -13.2), (6, 3, 1), "red")                      # coral vermelho na lâmina
cube("weapon", (-27, 16, -12.6), (4, 4, 1), "red", rot=[0, 0, 20], rpivot=(-25, 18, -12))
cube("weapon", (-30, 12, -12.8), (3, 3, 1), "red")
# ponta superior (lança de obsidiana)
cube("weapon", (-27.5, 24.5, -14), (3, 8, 2), "stone", rot=[0, 0, 28], rpivot=(-26, 24.5, -13), feat={"serrate": True})
cube("weapon", (-31.5, 31, -14), (2, 4, 2), "stone", rot=[0, 0, 28], rpivot=(-30.5, 31, -13))
# contrapeso
cube("weapon", (20, 18.3, -14.4), (3, 3, 3), "prism_d")

# ------------------------------------------------------------------ atlas (shelf packer)
items = []
for i, c in enumerate(cubes_todo):
    w, h, d = c["size"]
    items.append((i, 2 * (d + w), d + h))
items.sort(key=lambda t: (-t[2], -t[1]))
x = y = shelf_h = 0
placed = {}
for i, bw, bh in items:
    if x + bw > TEX_W:
        x = 0
        y += shelf_h
        shelf_h = 0
    if y + bh > TEX_H:
        raise SystemExit(f"atlas cheio ({y}+{bh})")
    placed[i] = (x, y)
    x += bw
    shelf_h = max(shelf_h, bh)
print("atlas usado até y =", y + shelf_h, "de", TEX_H, "| cubos:", len(cubes_todo))

for i, c in enumerate(cubes_todo):
    u, v = placed[i]
    paint_cube(c, u, v, i)
    cj = {"origin": c["origin"], "size": c["size"], "uv": [u, v]}
    if c["inflate"]:
        cj["inflate"] = c["inflate"]
    if c["rot"]:
        cj["pivot"] = list(c["rpivot"])
        cj["rotation"] = [c["rot"][0], -c["rot"][1], -c["rot"][2]]   # convenção Bedrock
    bones[c["b"]]["cubes"].append(cj)

geo = {
    "format_version": "1.12.0",
    "minecraft:geometry": [{
        "description": {"identifier": "geometry.shark_warrior", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [bones[n] for n in order],
    }],
}
import os
os.makedirs(OUT, exist_ok=True)
json.dump(geo, open(f"{OUT}/shark_warrior.geo.json", "w"), indent=1)
img.save(f"{OUT}/shark_warrior.png")
glow.save(f"{OUT}/shark_warrior_glowmask.png")
json.dump({"cubes": cubes_todo, "placed": {str(k): v for k, v in placed.items()}, "order": order,
           "bones": {n: {"parent": bones[n].get("parent"), "pivot": bones[n]["pivot"]} for n in order}},
          open(f"{OUT}/_debug.json", "w"))
print("ok")
