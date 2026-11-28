"""Image-derived artwork; semantic regions are supplied by the vision agent."""
from PIL import Image, ImageDraw, ImageStat, ImageChops
from repair_art import validate_repair, reconstruct

def require(ok, message):
    if not ok:
        raise ValueError(message)

def rect(value, source, name):
    require(isinstance(value,list) and len(value)==4 and all(type(v) is int for v in value), name+": invalid rect")
    x,y,w,h=value
    require(x>=0 and y>=0 and w>0 and h>0 and x+w<=source.width and y+h<=source.height, name+": rect out of bounds")
    return x,y,w,h

def mapped_rect(window, canvas, box):
    x,y,w,h=window
    cw,ch=canvas
    bx,by,bw,bh=box
    left=x+bx*w//cw
    top=y+by*h//ch
    right=x+((bx+bw)*w+cw-1)//cw
    bottom=y+((by+bh)*h+ch-1)//ch
    return [left,top,max(1,right-left),max(1,bottom-top)]

def validate_art(spec, source, name, size):
    require(isinstance(spec,dict),name+": invalid art spec")
    mode=spec.get("mode","sample")
    require(mode in ("sample","crop","tile","repair"),name+": invalid art mode")
    allowed={"mode","rect","clean_except_masks","protect_border","repairs"} if mode=="repair" else {"mode","rect","clean"}
    require(not set(spec)-allowed,name+": unknown art field")
    if mode=="repair":
        validate_repair(spec,source,name)
    if "rect" in spec:
        x,y,w,h=rect(spec["rect"],source,name)
        if mode in ("crop","repair"):
            tw,th=size
            require(abs(w*th-h*tw)*100<=2*h*tw,name+": crop aspect mismatch")
    if mode in ("crop","tile"):
        require("rect" in spec and spec.get("clean") is True,name+": clean rect required for pixel reuse")
    return mode

def patch(source, coords):
    x,y,w,h=coords
    return source.crop((x,y,x+w,y+h)).convert("RGBA")

def sample_rgb(im):
    # Robust color approximation, never copies text pixels into output.
    small=im.convert("RGBA")
    small.thumbnail((128,128))
    colors=[p[:3] for p in small.getdata() if p[3]>=128]
    require(bool(colors),"art sample has no sufficiently opaque pixels")
    sample=Image.new("RGB",(len(colors),1))
    sample.putdata(colors)
    return tuple(int(v) for v in ImageStat.Stat(sample).median)

def render_art(source, window, canvas, box, spec, border):
    name="art"
    _,_,w,h=box
    mode=validate_art(spec,source,name,(w,h))
    region=rect(spec.get("rect",mapped_rect(window,canvas,box)),source,name)
    if mode=="repair":
        result,report=reconstruct(source,spec)
        report["resampled"]=result.size!=(w,h)
        if report["resampled"]:
            result=result.resize((w,h),Image.Resampling.LANCZOS)
        return result,report
    img=patch(source,region)
    if mode=="crop":
        result=img.resize((w,h),Image.Resampling.LANCZOS) if img.size!=(w,h) else img
        return result,{"mode":mode,"source_rect":list(region),"clean_attested":True,"resampled":img.size!=(w,h)}
    radius=min(5,w//2,h//2)
    mask=Image.new("L",(w,h))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=radius,fill=255)
    if mode=="tile":
        # Reuse actual pixels from a clean, user/agent-approved texture swatch.
        result=Image.new("RGBA",(w,h))
        for yy in range(0,h,img.height):
            for xx in range(0,w,img.width):
                result.paste(img,(xx,yy))
        result.putalpha(ImageChops.multiply(result.getchannel("A"),mask))
    else:
        rgb=sample_rgb(img)
        result=Image.new("RGBA",(w,h))
        draw=ImageDraw.Draw(result)
        for yy in range(h):
            delta=round(7*(1-2*yy/max(1,h-1)))
            color=tuple(max(0,min(255,v+delta)) for v in rgb)+(255,)
            draw.line((0,yy,w-1,yy),fill=color)
        result.putalpha(mask)
    ImageDraw.Draw(result).rounded_rectangle((0,0,w-1,h-1),radius=radius,outline=border,width=1)
    return result,{"mode":mode,"source_rect":list(region),"clean_attested":spec.get("clean") is True}

def state_art(normal, state):
    # Keep the normal state's alpha and texture detail.
    if state=="normal":
        return normal
    tint,amount={"hover":((255,235,190),0.14),"pressed":((0,0,0),0.23),
                 "disabled":((105,105,105),0.48),"on":((85,155,90),0.36)}[state]
    rgb=Image.blend(normal.convert("RGB"),Image.new("RGB",normal.size,tint),amount)
    rgb.putalpha(normal.getchannel("A"))
    return rgb
