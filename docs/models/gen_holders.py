import numpy as np, trimesh
from trimesh.creation import box, cylinder

# ---- P100-E2 probe dimensions (mm) ----
HEAD_DIA   = 1.5     # cone-head / plunger shoulder (sits above the barrel)
TUBE_DIA   = 1.36    # barrel (press into the bore)
ROD_DIA    = 0.99    # plunger rod
BORING     = 1.70    # maker's recommended mount hole (for a receptacle)
PITCH      = 2.54    # minimum test interval  <-- grid pitch
# ---- holder parameters ----
BORE        = 1.40   # barrel press-fit hole (TUBE +0.04 for FDM); set 1.70 for receptacles
HEAD_CB     = 1.65   # top counterbore so the head shoulder seats
HEAD_CB_D   = 1.2
TAIL_DIA    = 2.30   # bottom relief for solder tail + wire
TAIL_D      = 1.8
THICK       = 10.0   # block thickness
EDGE        = 3.0    # material around the hole grid
MH_DIA      = 3.2    # corner mounting/alignment holes (M3 clearance)
SECT        = 64     # cylinder facets

def stepped_hole():
    # built around Z=0..THICK ; top face = THICK (DUT side)
    parts=[]
    # main barrel bore, full through
    c = cylinder(radius=BORE/2, height=THICK+2, sections=SECT); c.apply_translation([0,0,THICK/2])
    parts.append(c)
    # top counterbore (head seat)
    c = cylinder(radius=HEAD_CB/2, height=HEAD_CB_D+1, sections=SECT); c.apply_translation([0,0,THICK-HEAD_CB_D/2+0.5]); parts.append(c)
    # bottom tail relief
    c = cylinder(radius=TAIL_DIA/2, height=TAIL_D+1, sections=SECT); c.apply_translation([0,0,TAIL_D/2-0.5]); parts.append(c)
    return trimesh.boolean.union(parts, engine='manifold')

def make_block(rows, cols, mount_holes=True):
    W=(cols-1)*PITCH+2*EDGE; D=(rows-1)*PITCH+2*EDGE
    blk=box(extents=[W,D,THICK]); blk.apply_translation([W/2,D/2,THICK/2])
    cuts=[]
    hole=stepped_hole()
    for r in range(rows):
        for cc in range(cols):
            x=EDGE+cc*PITCH; y=EDGE+r*PITCH
            h=hole.copy(); h.apply_translation([x,y,0]); cuts.append(h)
    if mount_holes:
        for (mx,my) in [(1.6,1.6),(W-1.6,1.6),(1.6,D-1.6),(W-1.6,D-1.6)]:
            c=cylinder(radius=MH_DIA/2,height=THICK+2,sections=48); c.apply_translation([mx,my,THICK/2]); cuts.append(c)
    allcuts=trimesh.boolean.union(cuts, engine='manifold')
    out=trimesh.boolean.difference([blk,allcuts], engine='manifold')
    return out

for name,(r,c) in {"probe_holder_2x4_2.54mm":(2,4),"probe_holder_1x8_2.54mm":(1,8)}.items():
    m=make_block(r,c)
    m.export(f"out/models/{name}.stl")
    print(f"{name}: watertight={m.is_watertight}, vol={m.volume/1000:.2f} cm^3, "
          f"bbox={np.round(m.extents,2)} mm, verts={len(m.vertices)}")
