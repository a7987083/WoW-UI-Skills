"""Stage 4.1A: explicit layered UI manifest, shared art/atlas/TGA pipeline.

Static shell only. Artwork must be clean or explicitly reconstructed. No
automatic button contours, font fitting, state recoloring or client claims.
"""
import hashlib
import html
import json
import re
import shutil
import struct
import tempfile
import zipfile
from pathlib import Path
from PIL import Image
from atlas import atlas_config, pack_atlas, validate_export
from image_art import rect, validate_art, render_art

IDENT=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
COLOR=re.compile(r"#[0-9a-fA-F]{6}\Z")
RESERVED=set("and break do else elseif end false for function if in local nil not or repeat return then true until while".split())
ROOT_KEYS={"layout_format","addon","target","interface","canvas","source_window","base_color","border_color","background_art","atlas","layers"}
KINDS={"panel","decoration","icon","button","label"}
PARENTS={"panel","button"}

def require(ok,message):
    if not ok: raise ValueError(message)

def ident(v):
    return isinstance(v,str) and bool(IDENT.fullmatch(v))

def color(v):
    return isinstance(v,str) and bool(COLOR.fullmatch(v))

def integer(v):
    return type(v) is int

def quote(s):
    return '"'+s.replace("\\","\\\\").replace('"','\\"')+'"'

def rgb(s):
    return ",".join(str(int(s[i:i+2],16)/255) for i in (1,3,5))

def intersects(a,b):
    x,y,w,h=a;X,Y,W,H=b
    return x<X+W and X<x+w and y<Y+H and Y<y+h

def validate_manifest(d,source):
    require(isinstance(d,dict) and d.get("layout_format")=="layered-v1" and not set(d)-ROOT_KEYS,"invalid layered manifest fields")
    addon=d.get("addon")
    require(ident(addon) and addon not in RESERVED,"invalid layered addon identifier")
    target=d.get("target")
    require(target in ("1.12","1.14"),"unsupported target")
    require(target=="1.12" or (integer(d.get("interface")) and 11400<=d["interface"]<=11499),"explicit 1.14 Interface required")
    require(target!="1.12" or d.get("interface",11200)==11200,"invalid 1.12 Interface")
    canvas=d.get("canvas")
    require(isinstance(canvas,dict) and set(canvas)=={"width","height"},"invalid canvas")
    w,h=canvas["width"],canvas["height"]
    require(integer(w) and integer(h) and 0<w<=1024 and 0<h<=1024,"invalid canvas dimensions")
    require(color(d.get("base_color")) and color(d.get("border_color","#a88c58")),"invalid base/border color")
    require("source_window" in d,"layered manifest requires explicit source_window")
    window=rect(d["source_window"],source,"source_window")
    require("background_art" in d,"layered manifest requires explicit background_art")
    validate_art(d["background_art"],source,"background_art",(w,h))
    config=atlas_config(d)
    nodes=d.get("layers")
    require(isinstance(nodes,list) and 0<len(nodes)<=200,"invalid layers")
    by_id={}
    children={None:[]}
    buttons=[]
    budget=w*h
    for n in nodes:
        require(isinstance(n,dict),"layer must be an object")
        k=n.get("kind");name=n.get("id")
        require(ident(name) and name not in by_id,"invalid or duplicate layer id")
        require(isinstance(k,str) and k in KINDS,"unsupported layer kind: "+name)
        common={"id","kind","parent","x","y","w","h"}
        extra={"text","font_size","color","align"} if k=="label" else {"art","close"} if k=="button" else {"art"}
        require(not set(n)-(common|extra),"unknown layer field: "+name)
        parent=n.get("parent")
        require(parent is None or (isinstance(parent,str) and parent in by_id),"parent must precede child: "+name)
        if parent is None:
            px,py,pw,ph=0,0,w,h
            depth=0
        else:
            p=by_id[parent]
            require(p["kind"] in PARENTS,"parent cannot contain children: "+name)
            px,py,pw,ph=p["absolute_rect"]
            depth=p["depth"]+1
            require(depth<=8,"layer depth exceeds 8")
            require(p["kind"]!="button" or k in ("label","icon","decoration"),"button cannot contain interactive/container layers")
        x,y,cw,ch=(n.get(q) for q in ("x","y","w","h"))
        require(all(integer(v) for v in (x,y,cw,ch)) and x>=0 and y>=0 and cw>0 and ch>0 and x+cw<=pw and y+ch<=ph,"layer outside parent: "+name)
        absolute=[px+x,py+y,cw,ch]
        if k=="label":
            text=n.get("text")
            require(isinstance(text,str) and len(text)<=4096 and all(ord(c)>=32 for c in text),"invalid label text: "+name)
            require(integer(n.get("font_size")) and 6<=n["font_size"]<=72,"invalid font size: "+name)
            require(color(n.get("color")) and n.get("align","LEFT") in ("LEFT","CENTER","RIGHT"),"invalid text style: "+name)
        else:
            if k!="panel":
                require("art" in n,"art required: "+name)
            if "art" in n:
                validate_art(n["art"],source,name,(cw,ch))
                budget+=cw*ch
            if k=="button":
                require(type(n.get("close",False)) is bool,"invalid close flag")
                for other,box in buttons:
                    require(not intersects(absolute,box),"interactive layer overlap: "+name+"/"+other)
                buttons.append((name,absolute))
        by_id[name]={**n,"absolute_rect":absolute,"depth":depth}
        children.setdefault(parent,[]).append(name)
        children[name]=[]
    require(budget<=16_777_216,"logical artwork pixel budget exceeded")
    order=[]
    def visit(parent):
        for name in children[parent]:
            order.append(name)
            visit(name)
    visit(None)
    return w,h,window,config,by_id,children,order

def build_layered(d,source,source_path,out,texture):
    w,h,window,config,by_id,children,order=validate_manifest(d,source)
    out=Path(out)
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())),"output must be empty")
    out.parent.mkdir(parents=True,exist_ok=True)
    # Do not publish partially generated addon directories on failure.
    with tempfile.TemporaryDirectory(prefix=".layered-",dir=out.parent) as tmp:
        stage=Path(tmp)/"result";stage.mkdir()
        report=_generate(d,source,source_path,stage,texture,w,h,window,config,by_id,children,order)
        if out.exists(): out.rmdir()
        stage.rename(out)
    return report

def _generate(d,source,source_path,out,texture,w,h,window,config,by_id,children,order):
    addon=d["addon"];root=out/addon;folder=root/"Textures";folder.mkdir(parents=True)
    preview=out/"preview-assets";preview.mkdir()
    prefix="Interface\\AddOns\\"+addon+"\\Textures\\"
    images={};digests={};art_report={};layer_assets={}
    def emit(name,im):
        im=im.convert("RGBA")
        digest=hashlib.sha256(struct.pack("<II",*im.size)+im.tobytes()).hexdigest()
        if digest in digests:return digests[digest]
        images[name]=im
        digests[digest]=name
        im.save(preview/(name+".png"))
        return name
    border=d.get("border_color","#a88c58")
    bg,bgr=render_art(source,window,(w,h),(0,0,w,h),d["background_art"],border)
    base=Image.new("RGBA",(w,h),d["base_color"])
    base.alpha_composite(bg)
    require(base.getchannel("A").getextrema()==(255,255),"background must remain opaque")
    emit("background",base)
    art_report["background"]=bgr
    # No cutout / punch-through of background for any foreground layer.
    for name in order:
        n=by_id[name]
        if "art" in n:
            im,r=render_art(source,window,(w,h),tuple(n["absolute_rect"]),n["art"],border)
            layer_assets[name]=emit("layer_"+name,im)
            art_report[name]=r
            art_report[name]["alpha_extrema"]=list(im.getchannel("A").getextrema())
    physical,refs=pack_atlas(images,config)
    for name,im in physical.items():texture(im,folder,name)
    validate_export(folder,images,refs,config)
    # Compose the actual decoded TGA regions; never paste from original source.
    decoded={}
    for name,a in refs.items():
        x,y,cw,ch=a["rect"]
        with Image.open(folder/(a["file"]+".tga")) as im:
            decoded[name]=im.convert("RGBA").crop((x,y,x+cw,y+ch))
    composed=decoded["background"].copy()
    for name in order:
        if name in layer_assets:
            x,y,_,_=by_id[name]["absolute_rect"]
            composed.alpha_composite(decoded[layer_assets[name]],(x,y))
    require(composed.getchannel("A").getextrema()==(255,255),"composed background hole")
    composed.save(out/"art-preview.png")
    (out/"atlas.json").write_text(json.dumps(refs,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["-- Static layered demo; client API and visual fidelity not yet verified.",
           "local assets = {"]
    for name,a in sorted(refs.items()):
        fields=[quote(prefix+a["file"])]+[str(v) for v in a["uv"]]
        lines.append("  ["+quote(name)+"] = {"+",".join(fields)+"},")
    lines+=["}",addon+" = {}; local ui = "+addon,
            "local root = CreateFrame('Frame', "+quote(addon+"Window")+", UIParent)",
            f"root:SetWidth({w}); root:SetHeight({h}); root:SetPoint('CENTER',UIParent,'CENTER',0,0)",
            "root:SetFrameStrata('DIALOG'); root:EnableMouse(true); ui.Frame=root; ui.Controls={}; local frames={}",
            "local function skin(f,a) local t=f:CreateTexture(nil,'ARTWORK'); t:SetAllPoints(f); t:SetTexture(a[1]); t:SetTexCoord(a[2],a[3],a[4],a[5]); return t end",
            'skin(root,assets["background"])']
    for index,name in enumerate(order,1):
        n=by_id[name];k=n["kind"];parent=n.get("parent")
        p="root" if parent is None else "frames["+quote(parent)+"]"
        x,y,cw,ch=(n[q] for q in ("x","y","w","h"))
        typ="Button" if k=="button" else "Frame"
        lines.extend(["do",f"local f = CreateFrame({quote(typ)},nil,{p})",
                      f"f:SetWidth({cw}); f:SetHeight({ch}); f:SetPoint('TOPLEFT',{p},'TOPLEFT',{x},{-y})",
                      f"f:SetFrameLevel(root:GetFrameLevel()+{index})",
                      "frames["+quote(name)+"]=f; ui.Controls["+quote(name)+"]=f"])
        if name in layer_assets:
            lines.append("skin(f,assets["+quote(layer_assets[name])+"])")
        if k=="label":
            lines.extend(["local text=f:CreateFontString(nil,'OVERLAY','GameFontNormal')",
                          "text:SetAllPoints(f); local font=GameFontNormal:GetFont()",
                          f"if font then text:SetFont(font,{n['font_size']}) end",
                          "text:SetTextColor("+rgb(n["color"])+"); text:SetJustifyH("+quote(n.get("align","LEFT"))+"); text:SetJustifyV('MIDDLE')",
                          "text:SetText("+quote(n["text"])+"); ui.Controls["+quote(name)+"]=text"])
        if k=="button":
            action="root:Hide(); " if n.get("close",False) else ""
            lines.append("f:SetScript('OnClick',function() "+action+"if ui.OnAction then ui.OnAction("+quote(name)+",true) end end)")
        lines.append("end")
    lines.extend(["SLASH_"+addon.upper()+"1 = '/"+addon.lower()+"'",
                  "SlashCmdList["+quote(addon.upper())+"]=function() if root:IsShown() then root:Hide() else root:Show() end end"])
    (root/"UI.lua").write_text("\n".join(lines)+"\n",encoding="utf-8")
    interface=11200 if d["target"]=="1.12" else d["interface"]
    (root/(addon+".toc")).write_text(f"## Interface: {interface}\n## Title: {addon}\nUI.lua\n",encoding="utf-8")
    # DOM nesting and Lua share the same parent-relative coordinates and DFS order.
    def render(name):
        n=by_id[name];k=n["kind"]
        x,y,cw,ch=(n[q] for q in ("x","y","w","h"))
        style=f"left:{x}px;top:{y}px;width:{cw}px;height:{ch}px;"
        if name in layer_assets:style+=f"background-image:url(preview-assets/{layer_assets[name]}.png);"
        content=""
        if k=="label":
            align={"LEFT":"flex-start","CENTER":"center","RIGHT":"flex-end"}[n.get("align","LEFT")]
            style+=f"font-size:{n['font_size']}px;color:{n['color']};justify-content:{align};"
            content=html.escape(n["text"])
        child="".join(render(c) for c in children[name])
        attrs=' role="button" tabindex="0"' if k=="button" else ''
        if k=="button" and n.get("close"):attrs+=' data-close="true"'
        return f'<div class="node {k}" data-id="{name}"{attrs} style="{style}">{content}{child}</div>'
    html_text=f'''<!doctype html><meta charset="utf-8"><title>{addon}</title>
<style>body{{background:#333;margin:24px;font:14px sans-serif}}main{{position:relative;margin:auto;width:{w}px;height:{h}px;background:url(preview-assets/background.png);isolation:isolate}}.node{{position:absolute;box-sizing:border-box;z-index:0;background-size:100% 100%;pointer-events:none}}.label{{display:flex;align-items:center;white-space:nowrap;overflow:hidden}}.button{{pointer-events:auto;cursor:pointer}}.button:focus-visible{{outline:1px dashed #fff;outline-offset:-2px}}</style>
<main>{''.join(render(n) for n in children[None])}</main>
<script>document.querySelectorAll('[data-close]').forEach(n=>{{n.onclick=()=>document.querySelector('main').hidden=true}})</script>'''
    (out/"preview.html").write_text(html_text,encoding="utf-8")
    with zipfile.ZipFile(out/(addon+".zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():z.write(p,p.relative_to(out))
    resolved=[{**by_id[name],"asset":layer_assets.get(name),"draw_order":i} for i,name in enumerate(order,1)]
    (out/"layout.resolved.json").write_text(json.dumps({"canvas":d["canvas"],"layers":resolved},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report={"status":"layered_static_checks_passed","layout_format":"layered-v1","target":d["target"],
            "source_sha256":hashlib.sha256(Path(source_path).read_bytes()).hexdigest(),
            "layers":len(order),"buttons":sum(n["kind"]=="button" for n in resolved),"textures":len(physical),
            "logical_textures":len(images),"background_opaque":True,"composed_opaque":True,"art":art_report,
            "checks":["parent bounds","acyclic parent order","interactive non-overlap","shared atlas/TGA pixel roundtrip","opaque base and decoded art composition"],
            "not_verified":["automatic semantic segmentation","clean attestation","button contour/state rendering","font fitting","client API and visual fidelity","business logic"]}
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report
