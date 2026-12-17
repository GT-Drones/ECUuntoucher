import cv2, numpy as np, pickle
img=cv2.imread("/mnt/user-data/uploads/d206fc8d-image.jpg")
rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
white=(rgb>200).all(axis=2).astype(np.uint8)*255
# fill the white box so the letters (holes in the box) become part of the solid box
cnts,_=cv2.findContours(white,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
box=max(cnts,key=cv2.contourArea)
boxfill=np.zeros_like(white); cv2.drawContours(boxfill,[box],-1,255,-1)
letters=((boxfill>0)&(white==0)).astype(np.uint8)*255   # G, T and DRONES, full fill, no bg
# band-split: GT is the top tall band
rowsum=letters.sum(axis=1); rows=np.where(rowsum>letters.shape[1]*0.3)[0]
bands=[]; start=prev=rows[0]
for r in rows[1:]:
    if r-prev>8: bands.append((start,prev)); start=r
    prev=r
bands.append((start,prev)); bands=[b for b in bands if b[1]-b[0]>20]
gt_band=bands[0]; print("bands",bands,"GT",gt_band)
gtmask=np.zeros_like(letters); gtmask[gt_band[0]:gt_band[1]+1]=letters[gt_band[0]:gt_band[1]+1]
gtmask=cv2.morphologyEx(gtmask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
cv2.imwrite("out/models/gt_mask.png",gtmask)
cnts,hier=cv2.findContours(gtmask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE); hier=hier[0]
from shapely.geometry import Polygon; from shapely.ops import unary_union
from shapely.affinity import translate, scale as sscale
polys=[]
for i,c in enumerate(cnts):
    if hier[i][3]!=-1 or cv2.contourArea(c)<200: continue
    holes=[cnts[j][:,0,:] for j in range(len(cnts)) if hier[j][3]==i and cv2.contourArea(cnts[j])>80]
    p=Polygon(c[:,0,:],holes).buffer(0)
    if not p.is_empty: polys.append(p)
gt=unary_union(polys)
minx,miny,maxx,maxy=gt.bounds; w=maxx-minx; h=maxy-miny
gt=translate(gt,-minx,-miny); gt=sscale(gt,1,-1,origin=(0,0)); gt=translate(gt,0,h)
gt=sscale(gt,1.0/w,1.0/w,origin=(0,0))
pickle.dump(gt,open("out/models/gt_logo.pkl","wb"))
parts=list(gt.geoms) if gt.geom_type=='MultiPolygon' else [gt]
print(f"parts={len(parts)}  areas={[round(p.area,4) for p in parts]}  aspect={h/w:.3f}")
