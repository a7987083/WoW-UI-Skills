"""Deterministic fixed-window UI generator. Semantic layout supplied by vision agent."""
import argparse
import html
import hashlib
import sys
import json
import re
import struct
import zipfile
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from image_art import rect, validate_art, render_art, state_art
from normalize_layout import normalize_layout

KINDS = {"label", "button", "input", "toggle", "close"}
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
COLORS = {"background":"#171b23","border":"#a88c58","accent":"#a88c58",
          "text":"#f3e8cd","danger":"#63383c"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def positive(v):
    return type(v) is int and v > 0

def checked_text(v):
    require(isinstance(v,str) and all(ord(c)>=32 for c in v), "invalid control text")
    return v

def validate(d, source):
    require(isinstance(d,dict), "layout must be object")
    require(isinstance(d.get("addon"),str) and IDENT.fullmatch(d["addon"]), "invalid addon identifier")
    require(d.get("target") in ("1.12","1.14"), "unsupported target")
    if d["target"] == "1.14":
        require(type(d.get("interface")) is int and 11400 <= d["interface"] <= 11499, "explicit 1.14 Interface required")
    w,h = (d["canvas"][k] for k in ("width","height"))
    require(positive(w) and positive(h) and max(w,h)<=1024,"invalid canvas dimensions")
    theme = dict(COLORS)
    require(isinstance(d.get("theme",{}),dict),"invalid theme")
    theme.update(d.get("theme",{}))
    require(set(theme)==set(COLORS) and all(isinstance(v,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in theme.values()),"invalid theme color")
    rect(d.get("source_window",[0,0,source.width,source.height]),source,"source_window")
    require(not ("background_crop" in d and "background_art" in d),"conflicting background specifications")
    validate_art(d.get("background_art",{}),source,"background_art",(w,h))
    if "background_crop" in d:
        r=d["background_crop"]
        require(isinstance(r,list) and len(r)==4 and all(type(v) is int for v in r),"invalid crop")
        x,y,cw,ch=r
        require(d.get("background_crop_clean") is True,"crop must be attested clean")
        require((cw,ch)==(w,h) and x>=0 and y>=0 and x+cw<=source.width and y+ch<=source.height,"crop outside image or wrong size")
    controls=d.get("controls")
    require(isinstance(controls,list) and 0<len(controls)<=200,"invalid control count")
    ids=set()
    groups={}
    for i,c in enumerate(controls):
        ident=c.get("id")
        require(isinstance(ident,str) and IDENT.fullmatch(ident) and ident not in ids,"invalid or duplicate control id")
        ids.add(ident)
        require(c.get("kind") in KINDS,"unsupported control kind: "+str(c.get("kind")))
        checked_text(c.get("text",""))
        x,y,cw,ch=(c[k] for k in ("x","y","w","h"))
        require(type(x) is int and type(y) is int and x>=0 and y>=0 and positive(cw) and positive(ch) and x+cw<=w and y+ch<=h,"out of bounds: "+ident)
        if "art" in c:
            require(c["kind"]!="label","labels cannot have art")
            validate_art(c["art"],source,ident,(cw,ch))
        for p in controls[:i]:
            require(not (x<p["x"]+p["w"] and p["x"]<x+cw and y<p["y"]+p["h"] and p["y"]<y+ch),"overlap: "+ident+"/"+p["id"])
        if "align_group" in c:
            group=c["align_group"]
            require(isinstance(group,str) and IDENT.fullmatch(group),"invalid alignment group")
            key=(x,cw,ch,c["kind"])
            require(groups.setdefault(group,key)==key,"alignment mismatch: "+group)
    return w,h,theme

def pow2(n):
    return 1 << (n-1).bit_length()

def texture(im, folder, name):
    im=im.convert("RGBA")
    w,h=im.size
    padded=Image.new("RGBA",(pow2(w),pow2(h)))
    padded.paste(im,(0,0))
    path=folder/(name+".tga")
    padded.save(path,compression=None)
    raw=path.read_bytes()
    require(raw[2]==2 and raw[16]==32 and raw[17]&15==8,"TGA header mismatch")
    require(struct.unpack_from("<HH",raw,12)==padded.size,"TGA dimensions mismatch")
    with Image.open(path) as result:
        require(result.convert("RGBA").tobytes()==padded.tobytes(),"TGA pixel mismatch")
    return (w/padded.width,h/padded.height)

def lq(s):
    return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'

def build(source_path, layout_path, out):
    d=json.loads(Path(layout_path).read_text(encoding="utf-8"))
    with Image.open(source_path) as src:
        require(src.width*src.height<=16000000,"source exceeds pixel limit")
        source=src.convert("RGBA")
    d,layout_report=normalize_layout(d,source)
    w,h,t=validate(d,source)
    out=Path(out)
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())),"output must be empty")
    out.mkdir(parents=True,exist_ok=True)
    addon=d["addon"]
    root=out/addon
    folder=root/"Textures"
    folder.mkdir(parents=True)
    preview=out/"preview-assets"
    preview.mkdir()
    prefix="Interface\\AddOns\\"+addon+"\\Textures\\"
    assets={}
    digests={}
    art_report={}
    window=rect(d.get("source_window",[0,0,source.width,source.height]),source,"source_window")
    def emit(name,im):
        im=im.convert("RGBA")
        digest=hashlib.sha256(struct.pack("<II",*im.size)+im.tobytes()).hexdigest()
        if digest in digests:
            return digests[digest]
        assets[name]=texture(im,folder,name)
        im.save(preview/(name+".png"))
        digests[digest]=name
        return name
    bg_spec=d.get("background_art",{})
    if "background_crop" in d:
        bg_spec={"mode":"crop","rect":d["background_crop"],"clean":True}
    bg,art_report["background"]=render_art(source,window,(w,h),(0,0,w,h),bg_spec,t["border"])
    emit("background",bg)
    lines=["-- Generated UI demo; business handlers must be supplied.",
           addon+" = "+addon+" or {}","local ui = "+addon,
           "local f = CreateFrame('Frame', "+lq(addon+"Window")+", UIParent)",
           "f:SetWidth("+str(w)+"); f:SetHeight("+str(h)+"); f:SetPoint('CENTER', UIParent, 'CENTER', 0, 0)",
           "f:SetFrameStrata('DIALOG'); f:EnableMouse(true)","ui.Frame = f; ui.Controls = {}",
           "local function action(id, value) if ui.OnAction then ui.OnAction(id, value) end end",
           "local function paint(owner, layer, path, u, v)",
           "  local tex = owner:CreateTexture(nil, layer); tex:SetTexture(path)",
           "  tex:SetAllPoints(owner); tex:SetTexCoord(0, u, 0, v); return tex",
           "end"]
    u,v=assets["background"]
    lines.append("paint(f, 'BACKGROUND', "+lq(prefix+"background")+", "+str(u)+", "+str(v)+")")
    nodes=[]
    for c in d["controls"]:
        ident,kind=c["id"],c["kind"]
        x,y,cw,ch=(c[k] for k in ("x","y","w","h"))
        label=c.get("text","")
        style=f"left:{x}px;top:{y}px;width:{cw}px;height:{ch}px;"
        escape=html.escape(label)
        lines.append("do")
        if kind=="label":
            lines.append("local b = f:CreateFontString(nil, 'OVERLAY', 'GameFontNormal')")
            nodes.append(f'<div class="label" style="{style}">{escape}</div>')
        else:
            typ="EditBox" if kind=="input" else "Button"
            lines.append("local b = CreateFrame("+lq(typ)+", nil, f)")
            normal_art,art_report[ident]=render_art(source,window,(w,h),(x,y,cw,ch),c.get("art",{}),t["border"])
            states=("normal",) if kind=="input" else ("normal","hover","pressed","disabled","on") if kind=="toggle" else ("normal","hover","pressed","disabled")
            names={state:emit(ident+"_"+state,state_art(normal_art,state)) for state in states}
            art_report[ident]["states"]=names
            u,v=assets[names["normal"]]
            lines.append("local normal = paint(b, 'BACKGROUND', "+lq(prefix+names["normal"])+", "+str(u)+", "+str(v)+")")
            if kind=="input":
                lines.extend(["b:SetFontObject(GameFontHighlightSmall); b:SetAutoFocus(false); b:SetTextInsets(6,6,0,0)",
                              "b:SetText("+lq(label)+")",
                              "b:SetScript('OnEnterPressed', function() action("+lq(ident)+", b:GetText()); b:ClearFocus() end)"])
                nodes.append(f'<input style="{style}background-image:url(preview-assets/{names["normal"]}.png)" value="{escape}">')
            else:
                lines.extend(["local hover = paint(b, 'ARTWORK', "+lq(prefix+names["hover"])+", "+str(u)+", "+str(v)+"); b:SetHighlightTexture(hover)",
                              "local pressed = paint(b, 'ARTWORK', "+lq(prefix+names["pressed"])+", "+str(u)+", "+str(v)+"); b:SetPushedTexture(pressed)",
                              "local disabled = paint(b, 'ARTWORK', "+lq(prefix+names["disabled"])+", "+str(u)+", "+str(v)+"); b:SetDisabledTexture(disabled)",
                              "local label = b:CreateFontString(nil, 'OVERLAY', 'GameFontNormal'); label:SetAllPoints(b); label:SetText("+lq(label)+")"])
                if kind=="toggle":
                    lines.extend(["local enabled = false","b:SetScript('OnClick', function() enabled = not enabled; if enabled then normal:SetTexture("+lq(prefix+names["on"])+") else normal:SetTexture("+lq(prefix+names["normal"])+") end; action("+lq(ident)+", enabled) end)"])
                elif kind=="close":
                    lines.append("b:SetScript('OnClick', function() f:Hide(); action("+lq(ident)+", true) end)")
                else:
                    lines.append("b:SetScript('OnClick', function() action("+lq(ident)+", true) end)")
                extra=' data-toggle="true" aria-pressed="false"' if kind=="toggle" else (' data-close="true"' if kind=="close" else '')
                encoded=html.escape(json.dumps(names),quote=True)
                nodes.append(f'<button data-id="{ident}" data-states="{encoded}"{extra} style="{style}background-image:url(preview-assets/{names["normal"]}.png)" >{escape}</button>')
        lines.append(f"b:SetWidth({cw}); b:SetHeight({ch}); b:SetPoint('TOPLEFT', f, 'TOPLEFT', {x}, {-y})")
        if kind=="label":
            lines.extend(["b:SetJustifyH('LEFT'); b:SetText("+lq(label)+")"])
        lines.extend(["ui.Controls["+lq(ident)+"] = b","end"])
    lines.extend(["SLASH_"+addon.upper()+"1 = '/"+addon.lower()+"'",
                  "SlashCmdList["+lq(addon.upper())+"] = function() if f:IsShown() then f:Hide() else f:Show() end end"])
    (root/"UI.lua").write_text("\n".join(lines)+"\n",encoding="utf-8")
    interface=11200 if d["target"]=="1.12" else d["interface"]
    (root/(addon+".toc")).write_text(f"## Interface: {interface}\n## Title: {addon}\nUI.lua\n",encoding="utf-8")
    (out/"preview.html").write_text(f'''<!doctype html><meta charset="utf-8"><title>{addon}</title>
<style>body{{background:#111;color:{t["text"]};font:14px sans-serif}}main{{position:relative;margin:30px auto;width:{w}px;height:{h}px;background:url(preview-assets/background.png)}}main>*{{position:absolute;box-sizing:border-box;color:inherit;font:inherit;overflow:hidden}}button,input{{border:0;background-color:transparent;background-size:100% 100%;padding:6px;cursor:pointer}}.label{{display:flex;align-items:center;white-space:nowrap}}</style>
<main>{''.join(nodes)}</main><script>
document.querySelectorAll('button').forEach(b=>{{const states=JSON.parse(b.dataset.states);let active=false;const set=s=>b.style.backgroundImage='url(preview-assets/'+states[s]+'.png)';const reset=()=>set(active?'on':'normal');b.onmouseenter=()=>set('hover');b.onmouseleave=reset;b.onmousedown=()=>set('pressed');b.onmouseup=()=>set('hover');b.onclick=()=>{{if(b.dataset.toggle){{active=!active;b.setAttribute('aria-pressed',String(active));reset()}}if(b.dataset.close)document.querySelector('main').hidden=true}}}});
</script>''',encoding="utf-8")
    with zipfile.ZipFile(out/(addon+".zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file(): z.write(p,p.relative_to(out))
    report={"status":"static_checks_passed","target":d["target"],"controls":len(d["controls"]),"textures":len(assets),
            "source_window":list(window),"source_sha256":hashlib.sha256(Path(source_path).read_bytes()).hexdigest(),
            "art":art_report,"checks":["bounds","non-overlap","alignment_groups","TGA header and pixel roundtrip","source region bounds","content deduplication"],
            "not_verified":["semantic image fidelity","font overflow","Lua syntax","client APIs","in-game rendering","business logic"]}
    (out/"layout.normalized.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report["normalization"]=layout_report
    if layout_report["enabled"]:
        report["checks"].append("bounded explicit layout normalization")
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--image",required=True)
    p.add_argument("--layout",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    print(json.dumps(build(a.image,a.layout,a.out),ensure_ascii=False,indent=2))
