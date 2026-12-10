import json, sys, numpy as np
from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from kin import RmB as Rm
geo=json.load(open("out/shark_warrior.geo.json"))["minecraft:geometry"][0]
tex=np.array(Image.open("out/shark_warrior.png").convert("RGBA")).astype(float)
def avg(u,v,w,h):
    r=tex[v:v+h,u:u+w]; a=r[...,3]>0
    return (r[...,:3][a].mean(0)/255) if a.any() else np.array([.5,.5,.5])
polys=[];cols=[]
for b in geo["bones"]:
    for c in b["cubes"]:
        ox,oy,oz=c["origin"]; w,h,d=c["size"]; u,v=c["uv"]
        x0,y0,z0=ox,oy,oz; x1,y1,z1=ox+w,oy+h,oz+d
        V=np.array([[x,y,z] for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float)
        if "rotation" in c:
            p=np.array(c["pivot"]); V=np.array([p+Rm(c["rotation"])@(q-p) for q in V])
        idx={ "north":([0,2,6,4],(u+d,v+d,w,h)),"south":([1,3,7,5],(u+2*d+w,v+d,w,h)),
              "east":([4,6,7,5],(u,v+d,d,h)),"west":([0,2,3,1],(u+d+w,v+d,d,h)),
              "up":([2,6,7,3],(u+d,v,w,d)),"down":([0,4,5,1],(u+d+w,v,w,d))}
        for f,(vi,uv) in idx.items():
            polys.append(V[vi]); cols.append(avg(*uv))
def render(az,el,name):
    fig=plt.figure(figsize=(7,7),dpi=110); ax=fig.add_subplot(111,projection="3d")
    # mapear: x->x, z->y(profundidade), y->z(up); frente do mob = -z
    P=[p[:,[0,2,1]] for p in polys]
    pc=Poly3DCollection(P,facecolors=cols,edgecolor=(0,0,0,.15),linewidths=.3); ax.add_collection3d(pc)
    ax.set_xlim(-35,25);ax.set_ylim(-30,30);ax.set_zlim(0,60);ax.set_box_aspect((60,60,60))
    ax.view_init(el,az); ax.set_axis_off(); fig.savefig(name,bbox_inches="tight",facecolor="#16505f")
render(-125,15,"out/prev_front.png"); render(-60,15,"out/prev_side.png")
