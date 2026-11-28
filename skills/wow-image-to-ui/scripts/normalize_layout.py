"""Bounded, deterministic layout correction for explicit semantic groups.

Only disjoint groups are supported. Input and output use integer logical pixels.
The generator must still validate bounds, overlap, and art constraints afterward.
"""
from copy import deepcopy
from image_art import mapped_rect, rect

KEYS=("x","y","w","h")
MODES={"row","column","mirror_x","mirror_y","center_x","center_y"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def integer(v):
    return type(v) is int

def midpoint(values):
    """Round median toward positive infinity for half-integer ties."""
    s=sorted(values)
    n=len(s)
    return s[n//2] if n%2 else (s[n//2-1]+s[n//2]+1)//2

def box(c):
    return [c[k] for k in KEYS]

def normalize_layout(layout, source):
    d=deepcopy(layout)
    require(isinstance(d,dict),"layout must be object")
    cfg=d.get("normalize")
    if cfg is None:
        return d,{"enabled":False,"changes":[],"groups":[]}
    require(isinstance(cfg,dict) and not set(cfg)-{"max_delta","groups"},"invalid normalization config")
    limit=cfg.get("max_delta",8)
    require(integer(limit) and 0<=limit<=64,"normalization max_delta must be 0..64")
    canvas=d.get("canvas")
    require(isinstance(canvas,dict),"invalid canvas")
    w,h=canvas.get("width"),canvas.get("height")
    require(integer(w) and integer(h) and 0<w<=1024 and 0<h<=1024,"invalid canvas dimensions")
    window=rect(d.get("source_window",[0,0,source.width,source.height]),source,"source_window")
    controls=d.get("controls")
    require(isinstance(controls,list) and 0<len(controls)<=200,"invalid control count")
    by_id={}
    originals={}
    for c in controls:
        require(isinstance(c,dict),"invalid control")
        ident=c.get("id")
        require(isinstance(ident,str) and ident and ident not in by_id,"invalid or duplicate control id")
        vals=[c.get(k) for k in KEYS]
        require(all(integer(v) for v in vals) and vals[2]>0 and vals[3]>0,"invalid original geometry: "+ident)
        x,y,cw,ch=vals
        # Keep raw observations inside the image's logical canvas. Out-of-bounds
        # input is ambiguous and cannot be safely sampled or silently repaired.
        require(x>=0 and y>=0 and x+cw<=w and y+ch<=h,"original out of bounds: "+ident)
        by_id[ident]=c
        originals[ident]=vals
    rules=cfg.get("groups")
    require(isinstance(rules,list) and 0<len(rules)<=200,"invalid normalization groups")
    claimed=set()
    names=set()
    records=[]
    for g in rules:
        require(isinstance(g,dict) and not set(g)-{"id","mode","members","gap","equal_size"},"invalid normalization group")
        name=g.get("id")
        mode=g.get("mode")
        members=g.get("members")
        require(isinstance(name,str) and name and name not in names,"invalid or duplicate normalization group id")
        names.add(name)
        require(isinstance(mode,str) and mode in MODES,"invalid normalization mode: "+name)
        require(isinstance(members,list) and all(isinstance(m,str) and m in by_id for m in members),"unknown normalization member: "+name)
        require(len(set(members))==len(members) and not claimed.intersection(members),"overlapping normalization groups: "+name)
        expected=1 if mode.startswith("center") else 2
        require(len(members)==expected if mode.startswith(("mirror","center")) else len(members)>=2,"invalid member count: "+name)
        claimed.update(members)
        items=[by_id[m] for m in members]
        equal=g.get("equal_size",True)
        require(type(equal) is bool,"equal_size must be boolean")
        require("gap" not in g or (mode in ("row","column") and integer(g["gap"]) and 0<=g["gap"]<=1024),"invalid gap: "+name)
        if mode.startswith(("mirror","center")):
            require(equal,"mirror and center require equal_size")
        if equal and len(items)>1:
            require(len({c.get("kind") for c in items})==1,"equal_size requires same control kind: "+name)
            cw=midpoint([c["w"] for c in items])
            ch=midpoint([c["h"] for c in items])
            for c in items:
                c["w"],c["h"]=cw,ch
        if mode in ("row","column"):
            axis,cross,size=("x","y","w") if mode=="row" else ("y","x","h")
            ordered=sorted(items,key=lambda c:(originals[c["id"]][KEYS.index(axis)],c["id"]))
            require([c["id"] for c in ordered]==members,"members must be in visual order: "+name)
            cross_value=midpoint([c[cross] for c in ordered])
            ai,si=KEYS.index(axis),KEYS.index(size)
            raw_gaps=[originals[b["id"]][ai]-originals[a["id"]][ai]-originals[a["id"]][si] for a,b in zip(ordered,ordered[1:])]
            gap=g.get("gap",max(0,midpoint(raw_gaps)))
            offsets=[0]
            for c in ordered[:-1]:
                offsets.append(offsets[-1]+c[size]+gap)
            start=midpoint([originals[c["id"]][ai]-off for c,off in zip(ordered,offsets)])
            for c,off in zip(ordered,offsets):
                c[axis],c[cross]=start+off,cross_value
            records.append({"id":name,"mode":mode,"members":members,"gap":gap,"equal_size":equal})
        elif mode.startswith("mirror"):
            axis,cross,size,span=("x","y","w",w) if mode=="mirror_x" else ("y","x","h",h)
            a,b=items
            require(a[axis]<b[axis],"mirror members must be in visual order: "+name)
            ai=KEYS.index(axis)
            start=midpoint([originals[a["id"]][ai],span-originals[b["id"]][ai]-b[size]])
            a[axis],b[axis]=start,span-start-b[size]
            require(a[axis]+a[size]<=b[axis],"mirror overlap: "+name)
            a[cross]=b[cross]=midpoint([a[cross],b[cross]])
            records.append({"id":name,"mode":mode,"members":members,"axis_twice":span,"equal_size":True})
        else:
            axis,size,span=("x","w",w) if mode=="center_x" else ("y","h",h)
            c=items[0]
            c[axis]=(span-c[size])//2
            records.append({"id":name,"mode":mode,"members":members,"center_error_px":abs(2*c[axis]+c[size]-span)/2})
    changes=[]
    for ident,c in by_id.items():
        before=originals[ident]
        after=box(c)
        if before==after:
            continue
        delta=max(abs(a-b) for a,b in zip(before,after))
        require(delta<=limit,"normalization max_delta exceeded: "+ident)
        x,y,cw,ch=after
        require(x>=0 and y>=0 and cw>0 and ch>0 and x+cw<=w and y+ch<=h,"normalized out of bounds: "+ident)
        # Preserve the *observed* region when moving a widget. Explicit crops
        # remain absolute, and their aspect ratio is checked after correction.
        if c.get("kind")!="label":
            spec=c.get("art",{})
            require(isinstance(spec,dict),"invalid art spec: "+ident)
            if spec.get("mode","sample")=="sample" and "rect" not in spec:
                c["art"]={**spec,"rect":mapped_rect(window,(w,h),before)}
        changes.append({"id":ident,"before":before,"after":after,"max_delta":delta})
    return d,{"enabled":True,"max_delta":limit,"changes":changes,"groups":records}
