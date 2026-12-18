import pickle, numpy as np, trimesh
from trimesh.creation import box, cylinder, extrude_polygon
from shapely.affinity import scale as sscale
R=trimesh.transformations.rotation_matrix
U=trimesh.boolean.union; D=trimesh.boolean.difference; E='manifold'
OUT="out/models/"; REPO="pkg/ecu-page/docs/models/"
gt=pickle.load(open(OUT+"gt_logo.pkl","rb")); AGT=(gt.bounds[3]-gt.bounds[1])/(gt.bounds[2]-gt.bounds[0])
def gt_prism(W,t):
    g=sscale(gt,xfact=W,yfact=W,origin=(0,0)); parts=[g] if g.geom_type=='Polygon' else list(g.geoms)
    return U([extrude_polygon(p,t) for p in parts],engine=E)
def emboss(m,cx,cy,W,h=0.6,topz=None):
    if topz is None: topz=m.bounds[1,2]
    pr=gt_prism(W,h+0.02); pr.apply_translation([cx-W/2,cy-AGT*W/2,topz-0.01]); return U([m,pr],engine=E)
from shapely.geometry import Polygon
from shapely.affinity import translate as stran
# arrow pointing +Y (unit: x in [-0.5,0.5], y in [0,1])
ARROW=Polygon([(-0.2,0),(-0.2,0.55),(-0.5,0.55),(0,1),(0.5,0.55),(0.2,0.55),(0.2,0)])
def emboss_arrow(m,cx,cy,w,hh,topz,rise=0.6):
    g=sscale(ARROW,xfact=w,yfact=hh,origin=(0,0)); b=g.bounds
    g=stran(g,cx-(b[0]+b[2])/2, cy-(b[1]+b[3])/2)
    pr=extrude_polygon(g,rise+0.02); pr.apply_translation([0,0,topz-0.01]); return U([m,pr],engine=E)
from shapely.geometry import Polygon as SPoly
CH=6.0  # 45-deg corner key size (mm)
def corner_cut(m, pts, zlo=-1, zhi=30):
    pr=extrude_polygon(SPoly(pts), zhi-zlo); pr.apply_translation([0,0,zlo]); return D([m,pr],engine=E)
# --- gen_clamshell geometry ---
PITCH_X=1.27;ROW_Y=5.40;BORE=0.75;LEADIN=0.95;LEADIN_D=0.5;TAIL=1.2;TAIL_D=1.0
PX,PY=48.0,40.0;FLOOR=3.0;BLOCK_Z=7.0;SHELF_Z=11.5;OPEN_X,OPEN_Y=24.0,16.0;RING_X,RING_Y=34.0,26.0
HINGE_Y=38.0;HINGE_Z=13.0;HR=3.0;PINBORE=2.1;cx,cy=PX/2,PY/2;SECT=40
def phole():
    p=[];c=cylinder(radius=BORE/2,height=FLOOR+BLOCK_Z+2,sections=SECT);c.apply_translation([0,0,(FLOOR+BLOCK_Z)/2]);p.append(c)
    c=cylinder(radius=LEADIN/2,height=LEADIN_D+1,sections=SECT);c.apply_translation([0,0,FLOOR+BLOCK_Z-LEADIN_D/2+0.5]);p.append(c)
    c=cylinder(radius=TAIL/2,height=TAIL_D+1,sections=SECT);c.apply_translation([0,0,TAIL_D/2-0.5]);p.append(c);return U(p,engine=E)
def mushroom(x,y,z0):
    a=cylinder(radius=2.0,height=5,sections=24);a.apply_translation([x,y,z0+2.5])
    b=cylinder(radius=3.0,height=1.6,sections=24);b.apply_translation([x,y,z0+5-0.8]);return U([a,b],engine=E)
def knuckle(x0,x1,bore=False):
    r=PINBORE/2 if bore else HR;L=(x1-x0)+(2 if bore else 0)
    c=cylinder(radius=r,height=L,sections=(28 if bore else 40));c.apply_transform(R(np.pi/2,[0,1,0]));c.apply_translation([(x0+x1)/2,HINGE_Y,HINGE_Z]);return c
def strain_relief():
    bx=-4.0;body=box(extents=[12,16,7]);body.apply_translation([bx,cy,3.5]);cuts=[]
    slot=box(extents=[16,13,2.6]);slot.apply_translation([bx,cy,4.2]);cuts.append(slot)
    for dy in (-6,6):
        hh=cylinder(radius=1.1,height=9,sections=20);hh.apply_translation([bx,cy+dy,3.5]);cuts.append(hh)
    return body,cuts
def build_base(knuck=True,relief=True):
    pos=[];pl=box(extents=[PX,PY,FLOOR]);pl.apply_translation([cx,cy,FLOOR/2]);pos.append(pl)
    blk=box(extents=[18,18,BLOCK_Z]);blk.apply_translation([cx,cy,FLOOR+BLOCK_Z/2]);pos.append(blk)
    ro=box(extents=[RING_X,RING_Y,SHELF_Z-FLOOR]);ro.apply_translation([cx,cy,FLOOR+(SHELF_Z-FLOOR)/2])
    ri=box(extents=[OPEN_X,OPEN_Y,SHELF_Z+2]);ri.apply_translation([cx,cy,FLOOR+(SHELF_Z+2)/2]);pos.append(D([ro,ri],engine=E))
    cuts=[]
    if knuck:
        for (x0,x1) in [(5,13),(35,43)]:
            pos.append(knuckle(x0,x1));w=box(extents=[x1-x0,3,HINGE_Z-FLOOR]);w.apply_translation([(x0+x1)/2,HINGE_Y,FLOOR+(HINGE_Z-FLOOR)/2]);pos.append(w);cuts.append(knuckle(x0,x1,True))
    pos.append(mushroom(8,2.5,0));pos.append(mushroom(PX-8,2.5,0))
    if relief:
        b,c=strain_relief();pos.append(b);cuts+=c
    base=U(pos,engine=E);ph=phole();xs=[cx+(i-1.5)*PITCH_X for i in range(4)];ys=[cy-ROW_Y/2,cy+ROW_Y/2]
    for y in ys:
        for x in xs:
            h=ph.copy();h.apply_translation([x,y,0]);cuts.append(h)
    return D([base,U(cuts,engine=E)],engine=E)
def build_lid():
    lp=[];pl=box(extents=[PX,PY,4]);pl.apply_translation([cx,cy,HINGE_Z+2.5]);lp.append(pl)
    boss=box(extents=[OPEN_X-2,OPEN_Y-2,3]);boss.apply_translation([cx,cy,HINGE_Z-1.0]);lp.append(boss)
    for (x0,x1) in [(15,23),(25,33)]:lp.append(knuckle(x0,x1))
    lid=U(lp,engine=E);lid=D([lid,U([knuckle(15,23,True),knuckle(25,33,True)],engine=E)],engine=E)
    lid=U([lid,mushroom(8,PY-2.5,HINGE_Z+4.5),mushroom(PX-8,PY-2.5,HINGE_Z+4.5)],engine=E);return lid
# base (tag front strip)
base=corner_cut(build_base(),[(0,0),(CH,0),(0,CH)])
base=emboss(base,24,3.5,12,0.6,topz=3.0)
base=emboss_arrow(base,3.6,20,4.4,8.0,3.0)
base.export(OUT+"clamshell_base_P50_SOIC8.stl");base.export(REPO+"clamshell_base_P50_SOIC8.stl");print("base",base.is_watertight)
# lid: tag on outer plate face, then flip for print
lid=build_lid()
lid=corner_cut(lid,[(0,0),(CH,0),(0,CH)])
PLATE_TOP=HINGE_Z+4.5  # outer plate face
lid=emboss(lid,cx,cy-5,22,0.6,topz=PLATE_TOP)
lid=emboss_arrow(lid,cx,33,4.4,8.0,PLATE_TOP)
# print boss-DOWN so the raised GT (outer face) points up and prints cleanly
lidP=lid.copy();lidP.apply_translation([0,0,-lidP.bounds[0,2]])
lidP.export(OUT+"clamshell_lid_P50_SOIC8.stl");lidP.export(REPO+"clamshell_lid_P50_SOIC8.stl");print("lid",lidP.is_watertight,"zmax",round(lidP.bounds[1,2],2))
# one-piece
T=4.0;G=3.0
bhalf=build_base(knuck=False,relief=True)
bhalf=corner_cut(bhalf,[(0,0),(CH,0),(0,CH)])
lp=[];pl=box(extents=[PX,PY,T]);pl.apply_translation([cx,cy,T/2]);lp.append(pl)
boss=box(extents=[OPEN_X-2,OPEN_Y-2,3]);boss.apply_translation([cx,cy,T+1.5]);lp.append(boss)
lidflat=U(lp,engine=E);lidflat=U([lidflat,mushroom(8,cy-14,T),mushroom(PX-8,cy-14,T)],engine=E);lidflat.apply_translation([PX+G,0,0])
_lx=2*PX+G
lidflat=corner_cut(lidflat,[(_lx,0),(_lx-CH,0),(_lx,CH)])
ribs=[]
for yy in (cy-12,cy,cy+12):
    rb=box(extents=[G+4,7,0.6]);rb.apply_translation([PX+G/2,yy,1.5]);ribs.append(rb)
onep=U([bhalf,lidflat,U(ribs,engine=E)],engine=E)
onep=emboss(onep,24,3.5,12,0.6,topz=3.0)   # GT on base-half front strip (visible, prints up)
onep=emboss_arrow(onep,3.6,20,4.4,8.0,3.0)
onep.export(OUT+"clamshell_onepiece_P50_SOIC8.stl");onep.export(REPO+"clamshell_onepiece_P50_SOIC8.stl");print("onepiece",onep.is_watertight)
