import pickle, numpy as np, trimesh
from trimesh.creation import box, cylinder, extrude_polygon
from shapely.affinity import scale as sscale
R=trimesh.transformations.rotation_matrix
U=trimesh.boolean.union; D=trimesh.boolean.difference; E='manifold'
OUT="out/models/"; REPO="pkg/ecu-page/docs/models/"
# ---------- GT tag helpers ----------
gt=pickle.load(open(OUT+"gt_logo.pkl","rb"))
AGT=(gt.bounds[3]-gt.bounds[1])/(gt.bounds[2]-gt.bounds[0])
def gt_prism(W,t):
    g=sscale(gt,xfact=W,yfact=W,origin=(0,0))
    parts=[g] if g.geom_type=='Polygon' else list(g.geoms)
    return U([extrude_polygon(p,t) for p in parts],engine=E)
def emboss(m,cx,cy,W,h=0.6,topz=None):
    if topz is None: topz=m.bounds[1,2]
    pr=gt_prism(W,h+0.02); pr.apply_translation([cx-W/2,cy-AGT*W/2,topz-0.01])
    return U([m,pr],engine=E)
def tag_tab(m,W,h=0.6,th=2.6):
    b=m.bounds; topz=b[1,2]; cx=(b[0,0]+b[1,0])/2; gh=AGT*W
    tab=box(extents=[W+3,gh+3,th]); cy=b[1,1]+(gh+3)/2-0.8
    tab.apply_translation([cx,cy,topz-th/2])
    return emboss(U([m,tab],engine=E),cx,cy,W,h,topz=topz)
# ---------- holders (gen_holders) ----------
PITCH=2.54;BORE=1.40;HEAD_CB=1.65;HEAD_CB_D=1.2;TAIL=2.30;TAIL_D=1.8;THK=10;EDGE=3;MH=3.2;S=48
def hole_h():
    p=[cylinder(radius=BORE/2,height=THK+2,sections=S)];p[0].apply_translation([0,0,THK/2])
    c=cylinder(radius=HEAD_CB/2,height=HEAD_CB_D+1,sections=S);c.apply_translation([0,0,THK-HEAD_CB_D/2+0.5]);p.append(c)
    c=cylinder(radius=TAIL/2,height=TAIL_D+1,sections=S);c.apply_translation([0,0,TAIL_D/2-0.5]);p.append(c)
    return U(p,engine=E)
def make_block(rows,cols):
    W=(cols-1)*PITCH+2*EDGE;Dd=(rows-1)*PITCH+2*EDGE
    blk=box(extents=[W,Dd,THK]);blk.apply_translation([W/2,Dd/2,THK/2])
    cuts=[];h=hole_h()
    for r in range(rows):
        for c in range(cols):
            hh=h.copy();hh.apply_translation([EDGE+c*PITCH,EDGE+r*PITCH,0]);cuts.append(hh)
    for (mx,my) in [(1.6,1.6),(W-1.6,1.6),(1.6,Dd-1.6),(W-1.6,Dd-1.6)]:
        cc=cylinder(radius=MH/2,height=THK+2,sections=32);cc.apply_translation([mx,my,THK/2]);cuts.append(cc)
    return D([blk,U(cuts,engine=E)],engine=E)
for name,(r,c),W in [("probe_holder_2x4_2.54mm.stl",(2,4),10),("probe_holder_1x8_2.54mm.stl",(1,8),14)]:
    m=tag_tab(make_block(r,c),W)
    m.export(OUT+name);m.export(REPO+name);print(name,m.is_watertight,np.round(m.extents,2))
# ---------- P50 SOIC-8 (gen_p50_soic8) ----------
PX5=1.27;RY=5.40;B5=0.75;LI=0.95;LID_=0.5;T5=1.2;TD5=1.0;TH5=7;E5=2.6;PKX=5.1;PKY=4.1;PKD=1.0
def hole5():
    p=[cylinder(radius=B5/2,height=TH5+2,sections=S)];p[0].apply_translation([0,0,TH5/2])
    c=cylinder(radius=LI/2,height=LID_+1,sections=S);c.apply_translation([0,0,TH5-LID_/2+0.5]);p.append(c)
    c=cylinder(radius=T5/2,height=TD5+1,sections=S);c.apply_translation([0,0,TD5/2-0.5]);p.append(c)
    return U(p,engine=E)
cols=4;W=(cols-1)*PX5+2*E5;Dd=RY+2*E5
blk=box(extents=[W,Dd,TH5]);blk.apply_translation([W/2,Dd/2,TH5/2])
cuts=[];h=hole5();xs=[E5+i*PX5 for i in range(cols)];ys=[Dd/2-RY/2,Dd/2+RY/2]
for y in ys:
    for x in xs:
        hh=h.copy();hh.apply_translation([x,y,0]);cuts.append(hh)
pk=box(extents=[PKX,PKY,PKD+1]);pk.apply_translation([W/2,Dd/2,TH5-PKD/2+0.5]);cuts.append(pk)
for mx in (1.3,W-1.3):
    cc=cylinder(radius=1.1,height=TH5+2,sections=24);cc.apply_translation([mx,Dd/2,TH5/2]);cuts.append(cc)
mp=D([blk,U(cuts,engine=E)],engine=E)
mp=tag_tab(mp,7)
mp.export(OUT+"probe_holder_P50_SOIC8_1.27mm.stl");mp.export(REPO+"probe_holder_P50_SOIC8_1.27mm.stl")
print("P50",mp.is_watertight,np.round(mp.extents,2))
print("holders+P50 tagged")
