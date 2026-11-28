import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw, ImageOps
BASE=Path(__file__).resolve().parents[1]/"skills"/"wow-image-to-ui"
spec=importlib.util.spec_from_file_location("build_repair",BASE/"scripts"/"build.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from repair_art import reconstruct
fs=importlib.util.spec_from_file_location("fixture",BASE/"examples"/"make_repair_fixture.py")
fixture=importlib.util.module_from_spec(fs);fs.loader.exec_module(fixture)

class RepairTests(unittest.TestCase):
    def setUp(self):
        self.im=Image.new("RGBA",(32,24))
        for y in range(24):
            for x in range(32):
                self.im.putpixel((x,y),(x*7,y*9,(x+y)*3,255 if x%2 else 120))
        self.rule={"mask":[8,8,4,4],"donor":[16,8,4,4],"method":"copy","donor_clean":True}
        self.spec={"mode":"repair","rect":[4,4,24,16],"clean_except_masks":True,"protect_border":2,"repairs":[self.rule]}
    def test_copy_preserves_outside_and_alpha(self):
        out,r=reconstruct(self.im,self.spec)
        for y in range(16):
            for x in range(24):
                sx,sy=x+4,y+4
                expected=self.im.getpixel((sx+8,sy)) if 8<=sx<12 and 8<=sy<12 else self.im.getpixel((sx,sy))
                self.assertEqual(out.getpixel((x,y)),expected)
        self.assertEqual(r["masked_pixels"],16)
        self.assertEqual(r["changed_pixels"],16)
    def test_mirror(self):
        for method,op in (("mirror_x",ImageOps.mirror),("mirror_y",ImageOps.flip)):
            self.rule["method"]=method
            out,_=reconstruct(self.im,self.spec)
            self.assertEqual(out.crop((4,4,8,8)).tobytes(),op(self.im.crop((16,8,20,12))).tobytes())
    def test_tile(self):
        self.rule.update(method="tile",donor=[16,8,2,2])
        out,_=reconstruct(self.im,self.spec)
        for y in range(4):
            for x in range(4):
                self.assertEqual(out.getpixel((4+x,4+y)),self.im.getpixel((16+x%2,8+y%2)))
    def test_protected_border(self):
        self.rule["mask"]=[4,8,4,4]
        with self.assertRaisesRegex(ValueError,"protected border"): reconstruct(self.im,self.spec)
    def test_donor_overlap(self):
        self.rule["donor"]=[9,8,4,4]
        with self.assertRaisesRegex(ValueError,"donor intersects"): reconstruct(self.im,self.spec)
    def test_mask_overlap(self):
        self.spec["repairs"].append(dict(self.rule))
        with self.assertRaisesRegex(ValueError,"overlapping masks"): reconstruct(self.im,self.spec)
    def test_attestation(self):
        self.rule["donor_clean"]=False
        with self.assertRaisesRegex(ValueError,"attested clean"): reconstruct(self.im,self.spec)
    def test_donor_size(self):
        self.rule["donor"]=[16,8,3,4]
        with self.assertRaisesRegex(ValueError,"size mismatch"): reconstruct(self.im,self.spec)
    def test_coverage(self):
        self.spec["protect_border"]=0
        self.rule.update(mask=[4,4,24,14],donor=[28,0,2,2],method="tile")
        with self.assertRaisesRegex(ValueError,"coverage"): reconstruct(self.im,self.spec)
    def test_patterned_fixture_full_pipeline(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); fixture.make(p)
            report=m.build(p/"reference.png",p/"layout.json",p/"dist")
            with Image.open(p/"clean.png") as clean, Image.open(p/"dist"/"RepairDemo"/"Textures"/"background.tga") as tga, Image.open(p/"dist"/"preview-assets"/"background.png") as preview:
                self.assertEqual(clean.tobytes(),tga.crop((0,0,480,268)).tobytes())
                self.assertEqual(clean.tobytes(),preview.tobytes())
            self.assertEqual(report["art"]["background"]["changed_pixels"],160*48)
            self.assertFalse(report["art"]["background"]["resampled"])
if __name__=="__main__": unittest.main()
