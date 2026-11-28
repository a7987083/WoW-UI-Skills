import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image
BASE=Path(__file__).resolve().parents[1]/"skills"/"wow-image-to-ui"
spec=importlib.util.spec_from_file_location("build",BASE/"scripts"/"build.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.img=self.root/"source.png"
        Image.new("RGBA",(480,268),"#123456").save(self.img)
        self.layout=json.loads((BASE/"examples"/"layout.json").read_text())
    def run_build(self):
        p=self.root/"layout.json"
        p.write_text(json.dumps(self.layout))
        return m.build(self.img,p,self.root/"out")
    def test_build(self):
        report=self.run_build()
        self.assertEqual(report["status"],"static_checks_passed")
        out=self.root/"out"
        with Image.open(out/"BuffFilterUI"/"Textures"/"background.tga") as im:
            self.assertEqual(im.size,(512,512))
        with zipfile.ZipFile(out/"BuffFilterUI.zip") as z:
            self.assertIn("BuffFilterUI/UI.lua",z.namelist())
        self.assertIn("SetTexCoord",(out/"BuffFilterUI"/"UI.lua").read_text())
        self.assertTrue((out/"preview.html").exists())
    def test_source_changes_output(self):
        a=self.run_build()
        first=(self.root/"out"/"BuffFilterUI"/"Textures"/"background.tga").read_bytes()
        Image.new("RGBA",(480,268),"#ab1234").save(self.img)
        second=m.build(self.img,self.root/"layout.json",self.root/"other")
        self.assertNotEqual(first,(self.root/"other"/"BuffFilterUI"/"Textures"/"background.tga").read_bytes())
        self.assertNotEqual(a["source_sha256"],second["source_sha256"])
        self.assertEqual(a["art"]["background"]["mode"],"sample")
    def test_clean_crop_and_state_alpha(self):
        from PIL import ImageDraw
        im=Image.new("RGBA",(480,268),"#123456")
        ImageDraw.Draw(im).rectangle((364,116,463,147),fill="#956830")
        im.putpixel((364,116),(0,0,0,0))
        im.save(self.img)
        ctrl=next(c for c in self.layout["controls"] if c["id"]=="add")
        ctrl["art"]={"mode":"crop","rect":[364,116,100,32],"clean":True}
        report=self.run_build()
        names=report["art"]["add"]["states"]
        path=self.root/"out"/"BuffFilterUI"/"Textures"
        with Image.open(path/(names["normal"]+".tga")) as normal, Image.open(path/(names["hover"]+".tga")) as hover:
            self.assertEqual(normal.crop((0,0,100,32)).tobytes(),im.crop((364,116,464,148)).tobytes())
            self.assertEqual(normal.getchannel("A").tobytes(),hover.getchannel("A").tobytes())
            self.assertNotEqual(normal.tobytes(),hover.tobytes())
    def test_tile_preserves_pixels(self):
        im=Image.new("RGBA",(480,268),"#123456")
        im.putpixel((3,3),(200,120,80,255))
        im.save(self.img)
        self.layout["background_art"]={"mode":"tile","rect":[2,2,4,4],"clean":True}
        report=self.run_build()
        with Image.open(self.root/"out"/"BuffFilterUI"/"Textures"/"background.tga") as bg:
            self.assertEqual(bg.getpixel((9,9)),(200,120,80,255))
        self.assertEqual(report["art"]["background"]["mode"],"tile")
    def test_dedup(self):
        report=self.run_build()
        self.assertEqual(report["art"]["delete1"]["states"],report["art"]["delete2"]["states"])
        self.assertEqual(report["art"]["add"]["states"],report["art"]["delete2"]["states"])
        self.assertLess(report["textures"],23)
    def test_crop_requires_clean(self):
        self.layout["controls"][5]["art"]={"mode":"crop","rect":[364,116,100,32]}
        with self.assertRaisesRegex(ValueError,"clean rect"): self.run_build()
    def test_source_window_bounds(self):
        self.layout["source_window"]=[0,0,481,268]
        with self.assertRaisesRegex(ValueError,"out of bounds"): self.run_build()
    def test_overlap(self):
        self.layout["controls"][1]["x"]=20
        with self.assertRaisesRegex(ValueError,"overlap"): self.run_build()
    def test_bounds(self):
        self.layout["controls"][0]["w"]=999
        with self.assertRaisesRegex(ValueError,"out of bounds"): self.run_build()
    def test_align(self):
        self.layout["controls"][-1]["x"]-=1
        self.layout["controls"][-1]["w"]-=1
        with self.assertRaisesRegex(ValueError,"alignment mismatch"): self.run_build()
    def test_classic_requires_interface(self):
        self.layout["target"]="1.14"
        with self.assertRaisesRegex(ValueError,"Interface"): self.run_build()
    def test_crop(self):
        self.layout["background_crop"]=[0,0,480,268]
        with self.assertRaisesRegex(ValueError,"attested"): self.run_build()
if __name__=="__main__": unittest.main()
