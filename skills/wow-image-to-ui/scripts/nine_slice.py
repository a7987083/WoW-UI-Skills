"""Nine-slice geometry and Lua helpers shared by the generator."""
from PIL import Image

def cuts(value,size):
    if value is None:
        return None
    if not isinstance(value,list) or len(value)!=4 or any(type(v) is not int or v<=0 for v in value):
        raise ValueError("nine_slice must be [left,top,right,bottom] positive integer pixels")
    l,t,r,b=value;w,h=size
    if l+r>=w or t+b>=h:
        raise ValueError("nine_slice leaves no positive center")
    return tuple(value)

def slices(size,cut):
    w,h=size;l,t,r,b=cuts(list(cut),size)
    xs=(0,l,w-r,w);ys=(0,t,h-b,h)
    return [(xs[i],ys[j],xs[i+1],ys[j+1]) for j in range(3) for i in range(3)]

def compose(im,cut,size):
    """CPU reference for nine-slice resizing. Corners never resampled."""
    src=slices(im.size,cut);dst=slices(size,cut)
    result=Image.new("RGBA",size)
    for a,b in zip(src,dst):
        patch=im.crop(a)
        target=(b[2]-b[0],b[3]-b[1])
        if patch.size!=target:
            patch=patch.resize(target,Image.Resampling.BILINEAR)
        result.paste(patch,b[:2])
    return result

LUA_HELPERS = r"""
local function applyTexture(tex, a)
  tex:SetTexture(a[1])
  tex:SetTexCoord(a[2], a[3], a[4], a[5])
end
local function paint(owner, layer, a)
  local tex = owner:CreateTexture(nil, layer)
  tex:SetAllPoints(owner); applyTexture(tex, a)
  return tex
end
local function setNine(skin, a)
  local c = skin.cuts
  local xs = {0, c[1], a[6]-c[3], a[6]}
  local ys = {0, c[2], a[7]-c[4], a[7]}
  local i,j
  for j=1,3 do
    for i=1,3 do
      local tex = skin.parts[(j-1)*3+i]
      tex:SetTexture(a[1])
      tex:SetTexCoord(a[2]+(a[3]-a[2])*xs[i]/a[6],
                      a[2]+(a[3]-a[2])*xs[i+1]/a[6],
                      a[4]+(a[5]-a[4])*ys[j]/a[7],
                      a[4]+(a[5]-a[4])*ys[j+1]/a[7])
    end
  end
end
local function makeNine(owner, layer, a, c)
  local skin = {parts={}, cuts=c}
  local hx = {"LEFT","LEFT","RIGHT","RIGHT"}
  local hy = {"TOP","TOP","BOTTOM","BOTTOM"}
  local ox = {0,c[1],-c[3],0}
  local oy = {0,-c[2],c[4],0}
  local i,j
  for j=1,3 do
    for i=1,3 do
      local tex = owner:CreateTexture(nil, layer)
      tex:SetPoint("TOPLEFT",owner,hy[j]..hx[i],ox[i],oy[j])
      tex:SetPoint("BOTTOMRIGHT",owner,hy[j+1]..hx[i+1],ox[i+1],oy[j+1])
      skin.parts[(j-1)*3+i] = tex
    end
  end
  setNine(skin, a)
  return skin
end
"""
