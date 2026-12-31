"""Run with python3 test_cases.py. Uses only the supplied synthetic fixture."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
import xml.etree.ElementTree as ET
from generate_svg import generate
from check_svg import verify, DISCLAIMER, NS

ROOT = Path(__file__).resolve().parent
ET.register_namespace("", NS[1:-1])


class Cases(unittest.TestCase):
    def setUp(self):
        self.spec = (ROOT/"spec.txt").read_bytes()
        self.parts = json.loads((ROOT/"parts.json").read_bytes())
        self.root = ET.fromstring(generate(self.spec,self.parts))
        self.groups = {g.find(NS+"text").text:g for g in self.root.findall(NS+"g")}

    def check(self,status):
        result = verify(self.spec,self.parts,ET.tostring(self.root))
        self.assertEqual(result["status"],status,result["findings"])
        self.assertEqual(result["disclaimer"],DISCLAIMER)
        return result

    def test_01_valid(self):
        result = self.check("PASS")
        self.assertEqual(len(result["checks"]),8)
        self.assertEqual(result["findings"],[])

    def test_02_swapped(self):
        self.groups["70"].find(NS+"line").set("x2","155")
        self.groups["71"].find(NS+"line").set("x2","55")
        errors = self.check("FAIL")["findings"]
        self.assertEqual([(e["code"],e["numeral"],e["actual_hit"],e["span"]) for e in errors],
                         [("WRONG_TARGET","70","quick_connect_71",[202,204]),
                          ("WRONG_TARGET","71","quick_connect_70",[209,211])])

    def test_03_unmapped(self):
        extra = deepcopy(self.groups["70"])
        extra.find(NS+"text").text = "99"
        extra.find(NS+"text").set("x","105")
        extra.find(NS+"line").set("x1","105")
        self.root.append(extra)
        self.assertEqual(self.check("FAIL")["findings"][0]["code"],"UNMAPPED_LABEL")

    def test_04_duplicate(self):
        self.groups["71"].find(NS+"text").text = "70"
        self.assertEqual([(e["code"],e["numeral"]) for e in self.check("FAIL")["findings"]],
                         [("DUPLICATE_LABEL","70"),("MISSING_LABEL","71")])

    def test_05_gap(self):
        self.groups["70"].find(NS+"line").set("x2","105")
        self.assertEqual(self.check("FAIL")["findings"][0]["actual_hit"],"NONE")

    def test_06_edge(self):
        for i,p in enumerate(self.parts["parts"][4:6]):
            p.update(rect=[10*i,0,10*i+10,10],expected_tip=[5+10*i,5])
        self.root = ET.fromstring(generate(self.spec,self.parts))
        self.root.findall(NS+"g")[4].find(NS+"line").set("x2","10")
        errors = self.check("HUMAN_REVIEW")["findings"]
        self.assertIn(("AMBIGUOUS_TIP",[10,5]),[(e["code"],e.get("tip")) for e in errors])

    def test_change_text(self):
        self.spec = self.spec.replace(b"70 and",b"170 and")
        self.check("HUMAN_REVIEW")

    def test_transform(self):
        self.groups["70"].set("transform","translate(10)")
        self.check("HUMAN_REVIEW")

    def test_edited_rectangle(self):
        self.root.find(NS+"rect").set("width","72")
        self.check("HUMAN_REVIEW")

    def test_hidden_label(self):
        self.groups["70"].set("display","none")
        self.check("HUMAN_REVIEW")

    def test_repeated_mention(self):
        from hashlib import sha256
        self.spec += b"See connector 70."
        self.parts["spec_sha256"] = sha256(self.spec).hexdigest()
        self.check("PASS")

    def test_wrong_span(self):
        self.parts["parts"][0]["span_start"] += 1
        self.check("HUMAN_REVIEW")


if __name__ == "__main__":
    unittest.main(verbosity=2)
