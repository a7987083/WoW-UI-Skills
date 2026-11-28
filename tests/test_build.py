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
