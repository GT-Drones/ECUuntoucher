import numpy as np, trimesh
from trimesh.creation import box, cylinder
# ---- P50-J1 / P50-B1 (identical holder geometry) ----
TUBE=0.68; ROD=0.48; BORING=0.9; LENGTH=16.0; STROKE=2.6; MIN_INT=1.27
# ---- holder ----
BORE=0.75          # barrel press-fit (0.68 + FDM/resin fit). Receptacles (0.9) won't fit at 1.27 pitch.
LEADIN=0.95; LEADIN_D=0.5   # top guide chamfer for the leg tip / round head
TAIL=1.20; TAIL_D=1.0       # bottom relief for wire
THICK=7.0
PITCH_X=1.27       # along each SOIC row (= min test interval)
ROW_Y=5.40         # across the chip, lead-tip to lead-tip  (VERIFY on your chip: ~5.2-6.0)
EDGE=2.6
# SOIC-8 body locating pocket (drop the chip in legs-down)
POCK_X=5.1; POCK_Y=4.1; POCK_D=1.0
SECT=48
def hole():
    parts=[]
    c=cylinder(radius=BORE/2,height=THICK+2,sections=SECT);c.apply_translation([0,0,THICK/2]);parts.append(c)
    c=cylinder(radius=LEADIN/2,height=LEADIN_D+1,sections=SECT);c.apply_translation([0,0,THICK-LEADIN_D/2+0.5]);parts.append(c)
    c=cylinder(radius=TAIL/2,height=TAIL_D+1,sections=SECT);c.apply_translation([0,0,TAIL_D/2-0.5]);parts.append(c)
    return trimesh.boolean.union(parts,engine='manifold')
cols=4
W=(cols-1)*PITCH_X+2*EDGE; D=ROW_Y+2*EDGE
blk=box(extents=[W,D,THICK]); blk.apply_translation([W/2,D/2,THICK/2])
cuts=[]; h=hole()
xs=[EDGE+i*PITCH_X for i in range(cols)]
ys=[D/2-ROW_Y/2, D/2+ROW_Y/2]
for y in ys:
    for x in xs:
        hh=h.copy(); hh.apply_translation([x,y,0]); cuts.append(hh)
# locating pocket (top)
pk=box(extents=[POCK_X,POCK_Y,POCK_D+1]); pk.apply_translation([W/2,D/2,THICK-POCK_D/2+0.5]); cuts.append(pk)
# 2 alignment holes (M2) on the long ends
for mx in (1.3, W-1.3):
    c=cylinder(radius=2.2/2,height=THICK+2,sections=32); c.apply_translation([mx,D/2,THICK/2]); cuts.append(c)
allc=trimesh.boolean.union(cuts,engine='manifold')
m=trimesh.boolean.difference([blk,allc],engine='manifold')
m.export("out/models/probe_holder_P50_SOIC8_1.27mm.stl")
print(f"P50 SOIC-8 holder: watertight={m.is_watertight}, bbox={np.round(m.extents,2)} mm, "
      f"pitch {PITCH_X} x row {ROW_Y} mm, bore {BORE} mm")
