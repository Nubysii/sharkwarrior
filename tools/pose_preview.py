import json, sys, numpy as np
from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from kin import RmB as Rm, apply_bone_B as apply_bone
R="/home/claude/gen/out/"
geo=json.load(open(R+"shark_warrior.geo.json"))["minecraft:geometry"][0]["bones"]
anim=json.load(open(R+"shark_warrior.animation.json"))["animations"]
tex=np.array(Image.open(R+"shark_warrior.png").convert("RGBA")).astype(float)
B={b["name"]:b for b in geo}
def avg(u,v,w,h):
    r=tex[v:v+h,u:u+w]; a=r[...,3]>0
    return (r[...,:3][a].mean(0)/255) if a.any() else np.array([.5,.5,.5])
def val(track,t,default):
    if not track: return np.array(default,float)
    ks=sorted((float(k),np.array(v,float)) for k,v in track.items())
    if t<=ks[0][0]: return ks[0][1]
    for (t0,v0),(t1,v1) in zip(ks,ks[1:]):
        if t<=t1: return v0+(v1-v0)*(t-t0)/(t1-t0)
    return ks[-1][1]
def chain(name):
    c=[]
    while name: c.append(name); name=B[name].get("parent")
    return c
def render(animname,t,az,el,out,ax=None):
    a=anim["animation.shark_warrior."+animname]["bones"]
    polys=[];cols=[]
    for b in geo:
        ch=chain(b["name"])
        for c in b["cubes"]:
            ox,oy,oz=c["origin"]; w,h,d=c["size"]; u,v=c["uv"]
            V=np.array([[x,y,z] for x in(ox,ox+w) for y in(oy,oy+h) for z in(oz,oz+d)],float)
            if "rotation" in c:
                p=np.array(c["pivot"]); V=np.array([p+Rm(c["rotation"])@(q-p) for q in V])
            out_V=[]
            for q in V:
                for bn in ch:
                    tr=a.get(bn,{})
                    rot=val(tr.get("rotation"),t,[0,0,0]); pos=val(tr.get("position"),t,[0,0,0])
                    q=apply_bone(q,B[bn]["pivot"],rot,pos)
                out_V.append(q)
            V=np.array(out_V)
            idx={"north":([0,2,6,4],(u+d,v+d,w,h)),"south":([1,3,7,5],(u+2*d+w,v+d,w,h)),"east":([4,6,7,5],(u,v+d,d,h)),
                 "west":([0,2,3,1],(u+d+w,v+d,d,h)),"up":([2,6,7,3],(u+d,v,w,d)),"down":([0,4,5,1],(u+d+w,v,w,d))}
            for f,(vi,uv) in idx.items(): polys.append(V[vi]); cols.append(avg(*uv))
    # ordem de pintura: do mais distante da câmera
    P=[p[:,[0,2,1]] for p in polys]
    azr,elr=np.radians(az),np.radians(el)
    cam=np.array([np.cos(elr)*np.cos(azr),np.cos(elr)*np.sin(azr),np.sin(elr)])
    order=np.argsort([np.dot(p.mean(0),cam) for p in P])
    ax.add_collection3d(Poly3DCollection([P[i] for i in order],facecolors=[cols[i] for i in order],edgecolor=(0,0,0,.15),linewidths=.3))
    ax.set_xlim(-40,40);ax.set_ylim(-40,40);ax.set_zlim(-5,75);ax.set_box_aspect((80,80,80))
    ax.view_init(el,az); ax.set_axis_off(); ax.set_title(f"{animname} t={t}",fontsize=9,color="w")
shots=[("idle",0.0),("run",0.1),("slash_h",0.46),("overhead",0.55),("thrust",0.52),("swim",0.3),("ground_slam",0.95),("death",1.7)]
fig=plt.figure(figsize=(16,8.4),dpi=90,facecolor="#16505f")
for i,(n,t) in enumerate(shots):
    ax=fig.add_subplot(2,4,i+1,projection="3d"); render(n,t,-125,14,None,ax)
fig.savefig("out/poses.png",bbox_inches="tight",facecolor="#16505f")
