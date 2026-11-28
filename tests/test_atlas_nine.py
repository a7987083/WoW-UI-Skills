import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image
BASE=Path(__file__).resolve().parents[1]/"skills"/"wow-image-to-ui"
spec=importlib.util.spec_from_file_location("build_atlas",BASE/"scripts"/"build.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from atlas import pack_atlas,extrude,atlas_config
from nine_slice import cuts,compose,slices

class AtlasNineTests(unittest.TestCase):
    def test_gutters_and_alpha(self):
        im=Image.new("RGBA",(3,2))
        im.putdata([(i*20,i*10,i*3,255-i*30) for i in range(6)])
        result=extrude(im,2)
        for y in range(result.height):
            for x in range(result.width):
                self.assertEqual(result.getpixel((x,y)),im.getpixel((max(0,min(2,x-2)),max(0,min(1,y-2)))))
    def test_multipage_and_fallback(self):
        images={"background":Image.new("RGBA",(60,60)), "oversize":Image.new("RGBA",(64,16))}
        for i in range(7):
            images["s"+str(i)]=Image.new("RGBA",(30,30),(i,44,80,255))
        pages,refs=pack_atlas(images,(64,2))
        self.assertEqual(len([k for k in pages if k.startswith("atlas_")]),7)
        self.assertEqual(refs["oversize"]["file"],"oversize")
        self.assertEqual(refs["background"]["file"],"background")
        self.assertEqual(pack_atlas(dict(reversed(list(images.items()))),(64,2))[1],refs)
    def test_atlas_prefix_standalone(self):
        from atlas import validate_export
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            images={"atlas_named_normal":Image.new("RGBA",(64,16),"#123456"),
                    "small":Image.new("RGBA",(8,8),"#654321")}
            physical,refs=pack_atlas(images,(64,2))
            self.assertEqual(refs["atlas_named_normal"]["file"],"atlas_named_normal")
            for name,im in physical.items():
                m.texture(im,folder,name)
            validate_export(folder,images,refs,(64,2))
    def test_nine_pixel_reference(self):
        im=Image.new("RGBA",(13,11))
        for y in range(im.height):
            for x in range(im.width):
                im.putpixel((x,y),(x*15,y*20,(x+y)*9,255))
        cut=[2,3,4,2]
        self.assertEqual(compose(im,cut,im.size).tobytes(),im.tobytes())
        larger=compose(im,cut,(37,28))
        for i in (0,2,6,8):
            a=slices(im.size,cut)[i];b=slices(larger.size,cut)[i]
            self.assertEqual(im.crop(a).tobytes(),larger.crop(b).tobytes())
        with self.assertRaisesRegex(ValueError,"positive center"): compose(im,cut,(5,11))
    def test_invalid_atlas(self):
        with self.assertRaisesRegex(ValueError,"power of two"): atlas_config({"atlas":{"max_size":300}})
        with self.assertRaisesRegex(ValueError,"gutter"): atlas_config({"atlas":{"gutter":0}})
    def test_invalid_slice(self):
        for c in ([0,2,3,4],[4,2,6,3],[1,2,3],["1",2,3,4]):
            with self.assertRaises(ValueError): cuts(c,(10,10))
    def test_full_atlas_nine_build(self):
        data=json.loads((BASE/"examples"/"layout-atlas.json").read_text())
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);src=p/"src.png";layout=p/"layout.json";out=p/"out"
            im=Image.new("RGBA",(480,268),"#34303a")
            for i in range(480):
                im.putpixel((i,0),(i%256,0,0,255))
            im.save(src);layout.write_text(json.dumps(data))
            report=m.build(src,layout,out)
            refs=json.loads((out/"atlas.json").read_text())
            self.assertTrue(report["atlas_enabled"])
            self.assertLess(report["textures"],report["logical_textures"])
            self.assertEqual(report["background_nine_slice"],[8,8,8,8])
            self.assertGreaterEqual(report["atlas_pages"],1)
            root=out/"BuffFilterUI"
            for name,r in refs.items():
                x,y,w,h=r["rect"];pw,ph=r["texture_size"]
                self.assertEqual(r["uv"],[x/pw,(x+w)/pw,y/ph,(y+h)/ph])
                with Image.open(root/"Textures"/(r["file"]+".tga")) as sheet, Image.open(out/"preview-assets"/(name+".png")) as png:
                    self.assertEqual(sheet.crop((x,y,x+w,y+h)).tobytes(),png.tobytes())
            lua=(root/"UI.lua").read_text()
            self.assertIn("SetTexCoord",lua)
            self.assertIn("makeNine(f, 'BACKGROUND', assets[\"background\"], {8,8,8,8})",lua)
            self.assertIn("function ui.ResizeWindow",lua)
            self.assertIn("setNine(normal,states[s])",lua)
            self.assertIn("atlas_000",lua)
            self.assertIn("applyTexture(hover,",lua) # non-sliced close button
            self.assertIn("border-image:",(out/"preview.html").read_text())
            with zipfile.ZipFile(out/"BuffFilterUI.zip") as z:
                files=[n for n in z.namelist() if n.endswith(".tga")]
                self.assertEqual(len(files),report["textures"])
                self.assertEqual(set(Path(n).stem for n in files),{a["file"] for a in refs.values()})
    def test_toggle_uv_refresh_without_slice(self):
        data=json.loads((BASE/"examples"/"layout-atlas.json").read_text())
        for c in data["controls"]: c.pop("nine_slice",None)
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);src=p/"src.png";layout=p/"layout.json"
            Image.new("RGBA",(480,268),"#34303a").save(src);layout.write_text(json.dumps(data))
            r=m.build(src,layout,p/"out")
            lua=(p/"out"/"BuffFilterUI"/"UI.lua").read_text()
            self.assertIn('applyTexture(normal,assets["enable_on"])',lua)
            self.assertIn('applyTexture(normal,assets["enable_normal"])',lua)
if __name__=="__main__": unittest.main()
