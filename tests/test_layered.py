import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parents[1]/"skills"/"wow-image-to-ui"
spec=importlib.util.spec_from_file_location("build_layered_test",BASE/"scripts"/"build.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from layered import validate_manifest

class LayeredTests(unittest.TestCase):
    def setUp(self):
        self.im=Image.new("RGBA",(320,180),"#253b56")
        self.im.paste((0,0,0,0),(80,32,108,60))
        ImageDraw.Draw(self.im).ellipse((82,34,105,57),fill="#64aaff")
        self.layout=json.loads((BASE/"examples"/"layout-layered.json").read_text())
    def test_nested_coordinates_and_order(self):
        _,_,_,_,nodes,_,order=validate_manifest(self.layout,self.im)
        self.assertEqual(nodes["icon"]["absolute_rect"],[32,58,28,28])
        self.assertEqual(nodes["closeText"]["absolute_rect"],[194,128,94,24])
        self.assertLess(order.index("detail"),order.index("icon"))
    def test_reject_outside_parent(self):
        self.layout["layers"][-1]["x"]=100
        with self.assertRaisesRegex(ValueError,"outside parent"): validate_manifest(self.layout,self.im)
    def test_reject_unknown_parent(self):
        self.layout["layers"][0]["parent"]="header"
        with self.assertRaisesRegex(ValueError,"parent must precede"): validate_manifest(self.layout,self.im)
    def test_reject_interactive_overlap(self):
        self.layout["layers"].append({"id":"other","kind":"button","x":200,"y":130,"w":30,"h":20,"art":{"mode":"sample"}})
        with self.assertRaisesRegex(ValueError,"interactive layer overlap"): validate_manifest(self.layout,self.im)
    def test_reject_silent_unsupported_state(self):
        self.layout["layers"][-2]["states"]={}
        with self.assertRaisesRegex(ValueError,"unknown layer field"): validate_manifest(self.layout,self.im)
    def test_reject_missing_background_art(self):
        del self.layout["background_art"]
        with self.assertRaisesRegex(ValueError,"background_art"): validate_manifest(self.layout,self.im)
    def test_build_preserves_background_and_transparent_icon(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/"src.png";layout=p/"layout.json";out=p/"out"
            self.im.save(src);layout.write_text(json.dumps(self.layout))
            report=m.build(src,layout,out)
            self.assertEqual(report["status"],"layered_static_checks_passed")
            self.assertTrue(report["background_opaque"])
            self.assertTrue(report["composed_opaque"])
            self.assertEqual(report["art"]["icon"]["alpha_extrema"],[0,255])
            refs=json.loads((out/"atlas.json").read_text())
            with Image.open(out/"art-preview.png") as composed, Image.open(out/"preview-assets"/"background.png") as bg:
                self.assertEqual(composed.getchannel("A").getextrema(),(255,255))
                self.assertEqual(bg.getchannel("A").getextrema(),(255,255))
                self.assertNotEqual(composed.getpixel((46,72)),bg.getpixel((46,72)))
            lua=(out/"LayeredDemo"/"UI.lua").read_text()
            self.assertIn('CreateFrame("Button",nil,frames["panel"])',lua)
            self.assertIn('CreateFrame("Frame",nil,frames["close"])',lua)
            self.assertNotIn("OnEnter",lua)
            self.assertIn('text:SetText("关闭")',lua)
            self.assertIn('data-id="closeText"',(out/"preview.html").read_text())
            with zipfile.ZipFile(out/"LayeredDemo.zip") as z:
                self.assertIsNone(z.testzip())
                self.assertIn("LayeredDemo/UI.lua",z.namelist())
            self.assertEqual(len({v["file"] for v in refs.values()}),report["textures"])
    def test_failure_no_partial_output(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/"src.png";layout=p/"layout.json";out=p/"out"
            self.im.save(src)
            self.layout["layers"][-2]["art"]={"mode":"sample","rect":[80,32,2,2]}
            layout.write_text(json.dumps(self.layout))
            with self.assertRaisesRegex(ValueError,"opaque pixels"): m.build(src,layout,out)
            self.assertFalse(out.exists())
if __name__=="__main__":unittest.main()
