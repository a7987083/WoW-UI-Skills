"""Explicit-mask image reconstruction with clean donor patches.

No generative inpainting. Unmasked source pixels remain byte-identical
before any requested proportional resize. Coordinates are source pixels.
"""
from PIL import Image, ImageOps

def require(ok, message):
    if not ok:
        raise ValueError(message)

def rect(value, source, name):
    require(isinstance(value,list) and len(value)==4 and all(type(v) is int for v in value),name+": invalid rect")
    x,y,w,h=value
    require(x>=0 and y>=0 and w>0 and h>0 and x+w<=source.width and y+h<=source.height,name+": rect out of bounds")
    return x,y,w,h

def intersects(a,b):
    x,y,w,h=a; X,Y,W,H=b
    return x<X+W and X<x+w and y<Y+H and Y<y+h

def inside(a,b):
    x,y,w,h=a; X,Y,W,H=b
    return X<=x and Y<=y and x+w<=X+W and y+h<=Y+H

def validate_repair(spec,source,name):
    require("rect" in spec and spec.get("clean_except_masks") is True,name+": repair requires rect and clean_except_masks attestation")
    require("clean" not in spec,name+": use clean_except_masks for repair")
    region=rect(spec["rect"],source,name)
    x,y,w,h=region
    require(w*h<=4_194_304,name+": repair region too large")
    inset=spec.get("protect_border",0)
    require(type(inset) is int and 0<=inset and 2*inset<min(w,h),name+": invalid protected border")
    inner=(x+inset,y+inset,w-2*inset,h-2*inset)
    rules=spec.get("repairs")
    require(isinstance(rules,list) and 1<=len(rules)<=128,name+": invalid repair list")
    masks=[]
    parsed=[]
    for i,r in enumerate(rules):
        tag=name+" repair "+str(i)
        require(isinstance(r,dict) and set(r)=={"mask","donor","method","donor_clean"},tag+": invalid fields")
        require(r["donor_clean"] is True,tag+": donor must be attested clean")
        dst=rect(r["mask"],source,tag+" mask")
        src=rect(r["donor"],source,tag+" donor")
        method=r["method"]
        require(method in ("copy","mirror_x","mirror_y","tile"),tag+": invalid method")
        require(inside(dst,inner),tag+": mask crosses protected border or crop")
        require(not any(intersects(dst,p) for p in masks),tag+": overlapping masks")
        if method!="tile":
            require(dst[2:]==src[2:],tag+": donor size mismatch")
        masks.append(dst)
        parsed.append((dst,src,method))
    require(sum(m[2]*m[3] for m in masks)*100<=w*h*65,name+": repair coverage exceeds 65%")
    for dst,src,method in parsed:
        require(not any(intersects(src,m) for m in masks),name+": donor intersects repair mask")
    return region,inset,parsed

def crop(source,r):
    x,y,w,h=r
    return source.crop((x,y,x+w,y+h)).convert("RGBA")

def reconstruct(source,spec):
    region,inset,rules=validate_repair(spec,source,"art")
    x,y,w,h=region
    result=crop(source,region)
    details=[]
    changed=0
    for dst,src,method in rules:
        dx,dy,dw,dh=dst
        donor=crop(source,src)
        if method=="mirror_x":
            donor=ImageOps.mirror(donor)
        elif method=="mirror_y":
            donor=ImageOps.flip(donor)
        elif method=="tile":
            tiled=Image.new("RGBA",(dw,dh))
            for yy in range(0,dh,donor.height):
                for xx in range(0,dw,donor.width):
                    tiled.paste(donor,(xx,yy))
            donor=tiled
        original=crop(source,dst)
        count=sum(a!=b for a,b in zip(original.getdata(),donor.getdata()))
        changed+=count
        # No mask blending: exact RGBA donor copy, including transparent pixels.
        result.paste(donor,(dx-x,dy-y))
        details.append({"mask":list(dst),"donor":list(src),"method":method,"changed_pixels":count})
    return result,{"mode":"repair","source_rect":list(region),"protected_border":inset,
                   "clean_except_masks_attested":True,"repairs":details,
                   "masked_pixels":sum(d[0][2]*d[0][3] for d in rules),
                   "changed_pixels":changed,"unmasked_pixels_preserved_before_resize":True,
                   "approximate_reconstruction":True}
