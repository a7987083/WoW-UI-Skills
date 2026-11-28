"""Deterministic multi-page TGA atlas. Unrotated, edge-extruded RGBA sprites."""
from PIL import Image

def require(ok,message):
    if not ok:
        raise ValueError(message)

def pow2(n):
    return 1 << (n-1).bit_length()

def atlas_config(d):
    cfg=d.get("atlas",False)
    if cfg is False:
        return None
    require(isinstance(cfg,dict) and not set(cfg)-{"max_size","gutter"},"invalid atlas configuration")
    size=cfg.get("max_size",512)
    gutter=cfg.get("gutter",2)
    require(type(size) is int and size in (64,128,256,512,1024),"atlas max_size must be a power of two in 64..1024")
    require(type(gutter) is int and 1<=gutter<=8,"atlas gutter must be 1..8")
    return size,gutter

def extrude(im,g):
    """Replicate RGBA edge and corner pixels; no alpha compositing."""
    w,h=im.size
    result=Image.new("RGBA",(w+2*g,h+2*g))
    result.paste(im,(g,g))
    result.paste(im.crop((0,0,1,h)).resize((g,h),Image.Resampling.NEAREST),(0,g))
    result.paste(im.crop((w-1,0,w,h)).resize((g,h),Image.Resampling.NEAREST),(g+w,g))
    result.paste(im.crop((0,0,w,1)).resize((w,g),Image.Resampling.NEAREST),(g,0))
    result.paste(im.crop((0,h-1,w,h)).resize((w,g),Image.Resampling.NEAREST),(g,g+h))
    for sx,sy,dx,dy in ((0,0,0,0),(w-1,0,g+w,0),(0,h-1,0,g+h),(w-1,h-1,g+w,g+h)):
        result.paste(Image.new("RGBA",(g,g),im.getpixel((sx,sy))),(dx,dy))
    return result

def descriptor(file,x,y,w,h,pw,ph):
    return {"file":file,"rect":[x,y,w,h],"texture_size":[pw,ph],
            "uv":[x/pw,(x+w)/pw,y/ph,(y+h)/ph],"size":[w,h]}

def pack_atlas(images,cfg):
    """Returns physical images and logical asset descriptors. Background and
    oversized sprites stay standalone. Stable shelf packing, no rotation."""
    physical={}
    refs={}
    if cfg is None:
        candidates=[]
    else:
        cap,g=cfg
        candidates=[name for name,im in images.items()
                    if name!="background" and max(im.size)+2*g<=cap]
    candidate_set=set(candidates)
    for name,im in images.items():
        if name not in candidate_set:
            w,h=im.size
            physical[name]=im
            refs[name]=descriptor(name,0,0,w,h,pow2(w),pow2(h))
    if cfg is None:
        return physical,refs
    pages=[]
    # Sort first by height then width then stable logical name.
    for name in sorted(candidates,key=lambda k:(-images[k].height,-images[k].width,k)):
        im=images[name]; w,h=im.size
        sw,sh=w+2*g,h+2*g
        placed=False
        for page in pages:
            for shelf in page["shelves"]:
                if sh<=shelf["height"] and shelf["x"]+sw<=cap:
                    x,y=shelf["x"],shelf["y"]
                    shelf["x"]+=sw
                    placed=True
                    break
            if placed:
                break
            if page["height"]+sh<=cap:
                x,y=0,page["height"]
                page["shelves"].append({"x":sw,"y":y,"height":sh})
                page["height"]+=sh
                placed=True
                break
        if not placed:
            page={"shelves":[{"x":sw,"y":0,"height":sh}],"height":sh,"width":0,"sprites":[]}
            pages.append(page)
            x,y=0,0
        page["width"]=max(page["width"],x+sw)
        page["sprites"].append((name,x,y))
    for index,page in enumerate(pages):
        name="atlas_%03d"%index
        require(name not in physical and name not in images,"reserved atlas filename collision")
        pw,ph=pow2(page["width"]),pow2(page["height"])
        sheet=Image.new("RGBA",(pw,ph))
        used=[]
        for key,x,y in page["sprites"]:
            im=images[key]
            block=extrude(im,g)
            bounds=(x,y,x+block.width,y+block.height)
            require(bounds[2]<=pw and bounds[3]<=ph,"atlas out of bounds")
            require(not any(x<b[2] and b[0]<bounds[2] and y<b[3] and b[1]<bounds[3] for b in used),"atlas overlap")
            used.append(bounds)
            sheet.paste(block,(x,y))
            refs[key]=descriptor(name,x+g,y+g,im.width,im.height,pw,ph)
        physical[name]=sheet
    return physical,refs

def validate_export(folder,images,refs,cfg):
    # Reopen physical TGA files, validate logical pixels and all extruded gutters.
    from pathlib import Path
    by_file={}
    for name,ref in refs.items():
        by_file.setdefault(ref["file"],[]).append(name)
    for file,names in by_file.items():
        with Image.open(Path(folder)/(file+".tga")) as decoded:
            im=decoded.convert("RGBA")
        for name in names:
            ref=refs[name];x,y,w,h=ref["rect"]
            require(list(im.size)==ref["texture_size"],"atlas texture dimension mismatch")
            require(im.crop((x,y,x+w,y+h)).tobytes()==images[name].tobytes(),"logical asset pixel mismatch: "+name)
            if cfg and file.startswith("atlas_"):
                g=cfg[1]
                require(im.crop((x-g,y-g,x+w+g,y+h+g)).tobytes()==extrude(images[name],g).tobytes(),"atlas gutter mismatch: "+name)
