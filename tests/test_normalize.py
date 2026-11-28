import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image

BASE=Path(__file__).resolve().parents[1]/"skills"/"wow-image-to-ui"
spec=importlib.util.spec_from_file_location("build_normalization",BASE/"scripts"/"build.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
from normalize_layout import normalize_layout

def item(id,x,y,w=40,h=20,kind="button"):
    return dict(id=id,kind=kind,x=x,y=y,w=w,h=h,text=id)

def manifest(controls,group,limit=8):
    return dict(addon="TestUI",target="1.12",canvas=dict(width=200,height=100),
                controls=controls,normalize=dict(max_delta=limit,groups=[group]))

def rects(d):
    return {c["id"]:[c[k] for k in ("x","y","w","h")] for c in d["controls"]}

class NormalizeTests(unittest.TestCase):
    def setUp(self):
        self.source=Image.new("RGBA",(200,100),"#443322")
    def normalized(self,controls,mode,members,**fields):
        d=manifest(controls,dict(id="g",mode=mode,members=members,**fields))
        n,r=normalize_layout(d,self.source)
        m.validate(n,self.source)
        return n,r,d
    def test_column_and_original_sampling(self):
        n,r,d=self.normalized([item("a",20,10,40,20),item("b",22,35,38,22),item("c",19,61,41,19)],"column",["a","b","c"],gap=5)
        a,b,c=n["controls"]
        self.assertEqual([a["x"],b["x"],c["x"]],[20]*3)
        self.assertEqual([a["w"],b["w"],c["w"]],[40]*3)
        self.assertEqual([a["h"],b["h"],c["h"]],[20]*3)
        self.assertEqual([b["y"]-a["y"]-a["h"],c["y"]-b["y"]-b["h"]],[5,5])
        self.assertEqual(b["art"]["rect"],[22,35,38,22])
        self.assertEqual(rects(d)["b"],[22,35,38,22])
        self.assertTrue(r["changes"])
        again,_=normalize_layout(n,self.source)
        self.assertEqual(n,again)
    def test_row_mixed_kinds(self):
        n,r,_=self.normalized([item("a",10,12,90,20,"input"),item("b",106,14,40,22)],"row",["a","b"],gap=8,equal_size=False)
        a,b=n["controls"]
        self.assertEqual(a["y"],b["y"])
        self.assertEqual(b["x"]-a["x"]-a["w"],8)
        self.assertEqual((a["w"],b["w"]),(90,40))
    def test_mirror_x(self):
        n,r,_=self.normalized([item("a",12,10,41,20),item("b",146,12,39,20)],"mirror_x",["a","b"])
        a,b=n["controls"]
        self.assertEqual(a["x"]+b["x"]+b["w"],200)
        self.assertEqual(a["y"],b["y"])
        self.assertEqual(a["w"],b["w"])
    def test_mirror_y(self):
        n,r,_=self.normalized([item("a",20,9),item("b",22,69)],"mirror_y",["a","b"])
        a,b=n["controls"]
        self.assertEqual(a["y"]+b["y"]+b["h"],100)
        self.assertEqual(a["x"],b["x"])
    def test_center_odd_width(self):
        n,r,_=self.normalized([item("a",75,10,45)],"center_x",["a"])
        self.assertEqual(n["controls"][0]["x"],77)
        self.assertEqual(r["groups"][0]["center_error_px"],0.5)
    def test_limit_rejects(self):
        d=manifest([item("a",10,10),item("b",100,45)],dict(id="g",mode="column",members=["a","b"]),limit=2)
        with self.assertRaisesRegex(ValueError,"max_delta exceeded"): normalize_layout(d,self.source)
    def test_conflict_rejects(self):
        d=manifest([item("a",10,10),item("b",10,40)],dict(id="g",mode="column",members=["a","b"]))
        d["normalize"]["groups"].append(dict(id="h",mode="center_x",members=["a"]))
        with self.assertRaisesRegex(ValueError,"overlapping normalization groups"): normalize_layout(d,self.source)
    def test_post_normalization_overlap_rejects(self):
        d=manifest([item("a",10,10),item("b",55,10),item("c",101,10,10,20)],dict(id="g",mode="row",members=["a","b"],gap=20))
        n,_=normalize_layout(d,self.source)
        with self.assertRaisesRegex(ValueError,"overlap"): m.validate(n,self.source)
    def test_explicit_crop_not_relocated(self):
        a=item("a",10,10)
        a["art"]={"mode":"crop","rect":[1,1,40,20],"clean":True}
        n,_,_=self.normalized([a,item("b",14,40)],"column",["a","b"])
        self.assertEqual(n["controls"][0]["art"],a["art"])
    def test_build_normalized_fixture(self):
        d=json.loads((BASE/"examples"/"layout-skewed.json").read_text())
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); src=p/"src.png"; layout=p/"layout.json"; out=p/"out"
            Image.new("RGBA",(480,268),"#443322").save(src)
            layout.write_text(json.dumps(d))
            r=m.build(src,layout,out)
            self.assertEqual(r["status"],"static_checks_passed")
            self.assertEqual(len(r["normalization"]["changes"]),2)
            n=json.loads((out/"layout.normalized.json").read_text())
            a,b=[c for c in n["controls"] if c["id"] in ("delete1","delete2")]
            self.assertEqual((a["x"],a["w"],a["h"]),(b["x"],b["w"],b["h"]))
            self.assertEqual(b["y"]-a["y"]-a["h"],12)
            lua=(out/"BuffFilterUI"/"UI.lua").read_text()
            html=(out/"preview.html").read_text()
            for c in (a,b):
                self.assertIn(f"b:SetWidth({c['w']}); b:SetHeight({c['h']}); b:SetPoint('TOPLEFT', f, 'TOPLEFT', {c['x']}, {-c['y']})",lua)
                self.assertIn(f"left:{c['x']}px;top:{c['y']}px;width:{c['w']}px;height:{c['h']}px;",html)
if __name__=="__main__": unittest.main()
