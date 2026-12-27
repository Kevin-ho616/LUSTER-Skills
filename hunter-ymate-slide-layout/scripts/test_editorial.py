"""Company-template, editability, routing and negative regression checks."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from lxml import etree as ET
from pptx import Presentation
from audit_native_handoff import audit
from layout_audit import audit_presentation
from native_diagrams import add_diagram, build, new_deck
from native_signature import SUBJECT

ROOT = Path(__file__).resolve().parents[1]
STARTER = next((ROOT / "assets").glob("*-starter.pptx"))
PAGES = json.loads((ROOT / "references/editorial-examples.json").read_text(encoding="utf-8"))


class Editorial(unittest.TestCase):
    def test_default_fonts(self):
        for path in (ROOT / "assets").glob("*.pptx"):
            with self.subTest(asset=path.name), ZipFile(path) as source:
                theme = ET.fromstring(source.read("ppt/theme/theme1.xml"))
                for kind in ("majorFont", "minorFont"):
                    fonts = theme.find(".//{*}" + kind)
                    self.assertEqual(fonts.find("{*}latin").get("typeface"), "Arial")
                    self.assertEqual(fonts.find("{*}ea").get("typeface"), "微软雅黑")

    def test_output(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "proof.pptx"
            routes = [key for key, title in build(PAGES, dest)]
            self.assertEqual(routes[1:6], ["statement", SUBJECT, "sequence", "reading", "ruled_table"])
            self.assertEqual(audit(dest, STARTER)[0], [])
            self.assertEqual(audit_presentation(dest), [])
            deck = Presentation(dest)
            self.assertEqual(len(deck.slide_layouts), 2)
            self.assertEqual(len(deck.slides[0].shapes), 3)
            for s in deck.slides:
                self.assertFalse(s.element.xpath(".//p:pic|.//a:blip"))
                self.assertTrue(s.shapes.title.is_placeholder)
                self.assertLessEqual(set(s.element.xpath(".//a:latin/@typeface")), {"Arial"})
                self.assertLessEqual(set(s.element.xpath(".//a:ea/@typeface")), {"Microsoft YaHei"})
            for end in ("stCxn", "endCxn"):
                self.assertEqual(len(deck.slides[3].element.xpath(f".//a:{end}")), 3)
            chart = next(sh.chart for sh in deck.slides[4].shapes if sh.has_chart)
            self.assertEqual(list(chart.series[0].values), PAGES[4]["values"])
            table = next(sh.table for sh in deck.slides[5].shapes if sh.has_table)
            self.assertEqual(table.cell(1, 1).text, PAGES[5]["items"][0][1])
            with ZipFile(dest) as out, ZipFile(STARTER) as original:
                def cover(z):
                    root = ET.fromstring(z.read("ppt/slides/slide1.xml"))
                    for t in root.findall(".//{*}t"):
                        t.text = ""
                    return ET.tostring(root)
                self.assertEqual(cover(out), cover(original))
            deck.slide_layouts[1].name = "改版"
            deck.save(dest)
            self.assertTrue(any("版式" in err for err in audit(dest, STARTER)[0]))

    def test_routes_and_limits(self):
        prs = new_deck()
        d = dict(kind="list", title="评审", items=[["样件","原图"],["条件","参数"],["结果","记录"]])
        self.assertEqual(add_diagram(prs, d).element.cSld.get("name"), "open_rows")
        self.assertEqual(add_diagram(prs, dict(d, focus=2)).element.cSld.get("name"), "focus_split")
        self.assertEqual(add_diagram(prs, dict(d, layout="rosette")).element.cSld.get("name"), "rosette")
        branch = dict(d,kind="flow",links=[[1,2],[1,3]])
        self.assertNotEqual(add_diagram(prs, branch).element.cSld.get("name"), "sequence")
        count = len(prs.slides)
        for bad in (dict(PAGES[4], values=[1]), dict(PAGES[4], focus=0), dict(PAGES[4], roles=["x"]),
                    dict(PAGES[2], items=d["items"][:2]), dict(d, symbols=["camera"])):
            with self.assertRaises(ValueError):
                add_diagram(prs, bad)
        self.assertEqual(len(prs.slides), count)


if __name__ == "__main__":
    unittest.main()

