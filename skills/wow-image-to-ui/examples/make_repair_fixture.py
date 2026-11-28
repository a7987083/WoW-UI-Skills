"""Generate an original patterned test source, clean truth and repair manifest."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

def make(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    w,h=480,268
    clean=Image.new("RGBA",(w,h))
    # 8-pixel repeating texture, ornate-style multi-band borders.
    px=clean.load()
    for y in range(h):
        for x in range(w):
            k=(x%8)*2+(y%8)*3
            px[x,y]=(22+k,26+k,33+k,255)
    d=ImageDraw.Draw(clean)
    for i,color in enumerate(("#382c1f","#8b6b38","#d3b477","#69502e","#262b35")):
        d.rounded_rectangle((i,i,w-1-i,h-1-i),radius=10,outline=color)
    for x in (12,w-13):
        for y in (12,h-13):
            d.polygon([(x,y-5),(x+5,y),(x,y+5),(x-5,y)],fill="#d3b477")
    src=clean.copy()
    mask=[32,64,160,48]
    ImageDraw.Draw(src).rectangle((32,64,191,111),fill="#d72557")
    clean.save(out/"clean.png");src.save(out/"reference.png")
    layout={"addon":"RepairDemo","target":"1.12","canvas":{"width":w,"height":h},
        "background_art":{"mode":"repair","rect":[0,0,w,h],"clean_except_masks":True,
          "protect_border":20,"repairs":[{"mask":mask,"donor":[208,64,8,8],"method":"tile","donor_clean":True}]},
        "controls":[{"id":"title","kind":"label","x":24,"y":24,"w":320,"h":24,"text":"纹理修复示例"},
                    {"id":"toggle","kind":"toggle","x":32,"y":64,"w":160,"h":48,"text":"启用","art":{"mode":"sample","rect":[208,64,8,8]}},
                    {"id":"close","kind":"close","x":416,"y":24,"w":32,"h":24,"text":"×"}]}
    (out/"layout.json").write_text(json.dumps(layout,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return layout
if __name__=="__main__":
    make(sys.argv[1])
