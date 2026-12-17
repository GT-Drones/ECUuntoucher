import numpy as np, trimesh
from trimesh.creation import box, cylinder
U=trimesh.boolean.union; D=trimesh.boolean.difference; E='manifold'
R=trimesh.transformations.rotation_matrix
# probe pattern (P50 SOIC-8)
PITCH_X=1.27; ROW_Y=5.40; BORE=0.75; LEADIN=0.95; LEADIN_D=0.5; TAIL=1.2; TAIL_D=1.0
PX,PY=48.0,40.0; FLOOR=3.0; BLOCK_Z=7.0; SHELF_Z=11.5
OPEN_X,OPEN_Y=24.0,16.0; RING_X,RING_Y=34.0,26.0
HINGE_Y=38.0; HINGE_Z=13.0; HR=3.0; PINBORE=2.1
cx,cy=PX/2,PY/2; SECT=40
def phole():
    p=[]
    c=cylinder(radius=BORE/2,height=FLOOR+BLOCK_Z+2,sections=SECT);c.apply_translation([0,0,(FLOOR+BLOCK_Z)/2]);p.append(c)
    c=cylinder(radius=LEADIN/2,height=LEADIN_D+1,sections=SECT);c.apply_translation([0,0,FLOOR+BLOCK_Z-LEADIN_D/2+0.5]);p.append(c)
    c=cylinder(radius=TAIL/2,height=TAIL_D+1,sections=SECT);c.apply_translation([0,0,TAIL_D/2-0.5]);p.append(c)
    return U(p,engine=E)
def mushroom(x,y,z0):
    a=cylinder(radius=2.0,height=5,sections=24);a.apply_translation([x,y,z0+2.5])
    b=cylinder(radius=3.0,height=1.6,sections=24);b.apply_translation([x,y,z0+5-0.8])
    return U([a,b],engine=E)
def knuckle(x0,x1,bore=False):
    r=PINBORE/2 if bore else HR; L=(x1-x0)+(2 if bore else 0)
    c=cylinder(radius=r,height=L,sections=(28 if bore else 40)); c.apply_transform(R(np.pi/2,[0,1,0]))
    c.apply_translation([(x0+x1)/2,HINGE_Y,HINGE_Z]); return c
def strain_relief(side_x):
    # block protruding at X=side_x edge; cable slot (through X) + zip-tie holes (through Z)
    bx = -4.0 if side_x=='-' else PX+4.0
    body=box(extents=[12,16,7]); body.apply_translation([bx,cy,3.5])
    cuts=[]
    slot=box(extents=[16,13,2.6]); slot.apply_translation([bx,cy,4.2]); cuts.append(slot)   # ribbon passes in X
    for dy in (-6,6):
        h=cylinder(radius=1.1,height=9,sections=20); h.apply_translation([bx,cy+dy,3.5]); cuts.append(h)  # zip-tie
    return body,cuts
def build_base(with_knuckles=True, with_relief=True):
    pos=[]; 
    plate=box(extents=[PX,PY,FLOOR]); plate.apply_translation([cx,cy,FLOOR/2]); pos.append(plate)
    blk=box(extents=[18,18,BLOCK_Z]); blk.apply_translation([cx,cy,FLOOR+BLOCK_Z/2]); pos.append(blk)
    ro=box(extents=[RING_X,RING_Y,SHELF_Z-FLOOR]); ro.apply_translation([cx,cy,FLOOR+(SHELF_Z-FLOOR)/2])
    ri=box(extents=[OPEN_X,OPEN_Y,SHELF_Z+2]); ri.apply_translation([cx,cy,FLOOR+(SHELF_Z+2)/2])
    pos.append(D([ro,ri],engine=E))
    cuts=[]
    if with_knuckles:
        for (x0,x1) in [(5,13),(35,43)]:
            pos.append(knuckle(x0,x1))
            web=box(extents=[x1-x0,3,HINGE_Z-FLOOR]); web.apply_translation([(x0+x1)/2,HINGE_Y,FLOOR+(HINGE_Z-FLOOR)/2]); pos.append(web)
            cuts.append(knuckle(x0,x1,bore=True))
    pos.append(mushroom(8,2.5,0)); pos.append(mushroom(PX-8,2.5,0))
    if with_relief:
        b,c=strain_relief('-'); pos.append(b); cuts+=c
    base=U(pos,engine=E)
    xs=[cx+(i-1.5)*PITCH_X for i in range(4)]; ys=[cy-ROW_Y/2,cy+ROW_Y/2]; ph=phole()
    for y in ys:
        for x in xs:
            h=ph.copy(); h.apply_translation([x,y,0]); cuts.append(h)
    return D([base,U(cuts,engine=E)],engine=E)
def build_lid():
    lp=[]; 
    lplate=box(extents=[PX,PY,4]); lplate.apply_translation([cx,cy,HINGE_Z+2.5]); lp.append(lplate)
    boss=box(extents=[OPEN_X-2,OPEN_Y-2,3]); boss.apply_translation([cx,cy,HINGE_Z-1.0]); lp.append(boss)
    for (x0,x1) in [(15,23),(25,33)]: lp.append(knuckle(x0,x1))
    lid=U(lp,engine=E)
    lid=D([lid,U([knuckle(15,23,bore=True),knuckle(25,33,bore=True)],engine=E)],engine=E)
    lid=U([lid, mushroom(8,PY-2.5,HINGE_Z+4.5), mushroom(PX-8,PY-2.5,HINGE_Z+4.5)],engine=E)
    return lid

# ---------- two-piece (base now has strain relief) ----------
base=build_base(with_knuckles=True, with_relief=True)
base.export("out/models/clamshell_base_P50_SOIC8.stl")
lid=build_lid()
lidP=lid.copy(); lidP.apply_transform(R(np.pi,[1,0,0])); lidP.apply_translation([0,0,-lidP.bounds[0,2]])
lidP.export("out/models/clamshell_lid_P50_SOIC8.stl")
print("two-piece base:",base.is_watertight, np.round(base.extents,2)," lid:",lidP.is_watertight)

# ---------- one-piece living hinge (flat print) ----------
T=4.0; G=3.0
# base half: flat, no knuckles, features up, with relief; keep its own z-range
bhalf=build_base(with_knuckles=False, with_relief=True)
# lid half as a flat plate with boss UP (print orientation), placed at X[PX+G, 2PX+G]
lp=[]
lplate=box(extents=[PX,PY,T]); lplate.apply_translation([cx,cy,T/2]); lp.append(lplate)
boss=box(extents=[OPEN_X-2,OPEN_Y-2,3]); boss.apply_translation([cx,cy,T+1.5-0.0]); lp.append(boss)
lidflat=U(lp,engine=E)
lidflat=U([lidflat, mushroom(8,cy-14,T), mushroom(PX-8,cy-14,T)],engine=E)
lidflat.apply_translation([PX+G,0,0])
# living hinge: 3 thin ribs at z mid joining base(+X edge x=PX) to lid(-X edge x=PX+G)
ribs=[]
for yy in (cy-12, cy, cy+12):
    rb=box(extents=[G+4, 7, 0.6]); rb.apply_translation([PX+G/2, yy, 1.5]); ribs.append(rb)
hinge=U(ribs,engine=E)
onepiece=U([bhalf, lidflat, hinge],engine=E)
onepiece.export("out/models/clamshell_onepiece_P50_SOIC8.stl")
print("one-piece:",onepiece.is_watertight, np.round(onepiece.extents,2))

# ---------- previews ----------
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def preview(meshes, out, title, elev=26, azim=-60):
    fig=plt.figure(figsize=(6.4,4.6),dpi=200); ax=fig.add_subplot(111,projection='3d')
    allb=[]
    for m,col in meshes:
        n=m.face_normals; Lt=np.array([0.3,0.4,0.85]); Lt=Lt/np.linalg.norm(Lt); sh=np.clip(n@Lt,0,1)*0.6+0.35
        fc=np.stack([sh*col[0],sh*col[1],sh*col[2]],axis=1)
        ax.add_collection3d(Poly3DCollection(m.triangles,facecolors=fc,edgecolors=(0,0,0,0.07),linewidths=0.12)); allb.append(m.bounds)
    allb=np.vstack(allb)
    ax.set_xlim(allb[:,0].min(),allb[:,0].max());ax.set_ylim(allb[:,1].min(),allb[:,1].max());ax.set_zlim(0,max(allb[:,2].max(),8))
    ax.set_box_aspect((allb[:,0].ptp(),allb[:,1].ptp(),max(allb[:,2].max(),8)))
    ax.view_init(elev=elev,azim=azim); ax.set_axis_off(); ax.set_title(title,fontsize=11,color="#1f2937")
    fig.tight_layout(); fig.savefig(out,facecolor="#f2efe2"); plt.close(fig); print("wrote",out)
# reload base/lid assembled preview
preview([(base,[0.80,0.62,0.20]),(lid,[0.55,0.60,0.72])],"out/models/preview_clamshell.png","Clamshell (two-piece, assembled)")
preview([(onepiece,[0.80,0.62,0.20])],"out/models/preview_clamshell_onepiece.png","Clamshell (one-piece, living hinge — prints flat)",elev=42,azim=-70)
