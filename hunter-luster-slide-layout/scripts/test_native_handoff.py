"""标准库回归检查。运行 python3 -B scripts/test_native_handoff.py。"""
from hashlib import sha256
from io import BytesIO
import unittest
from zipfile import ZipFile

from audit_native_handoff import audit


def package(files):
    out = BytesIO()
    with ZipFile(out, "w") as file:
        for name, data in files.items():
            file.writestr(name, data)
    return out


def fixture(body="", kind="image", target="../media/photo.png", external=False):
    ns = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    mode = 'TargetMode="External"' if external else ""
    return {
        "ppt/presentation.xml": f'<presentation {ns}><sldIdLst><sldId r:id="s2"/><sldId r:id="s1"/></sldIdLst></presentation>',
        "ppt/_rels/presentation.xml.rels": '<rels><rel Id="s1" Type="slide" Target="slides/slide1.xml"/><rel Id="s2" Type="slide" Target="slides/slide2.xml"/></rels>',
        "ppt/slides/slide2.xml": '<sld><sp/><tbl/></sld>',
        "ppt/slides/slide1.xml": f'<sld {ns}><grpSp><grpSp><sp/>{body}</grpSp></grpSp></sld>',
        "ppt/slides/_rels/slide1.xml.rels": f'<rels><rel Id="r" Type="{kind}" Target="{target}" {mode}/></rels>',
        "ppt/slideLayouts/slideLayout1.xml": f'<layout {ns}><blip r:embed="logo"/></layout>',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": '<rels><rel Id="logo" Type="image" Target="../media/photo.png"/></rels>',
        "ppt/media/photo.png": b"sample",
    }


class HandoffTest(unittest.TestCase):
    def setUp(self):
        self.starter = package(fixture())

    def test_inheritance_and_group(self):
        issues, report = audit(package(fixture()), self.starter)
        self.assertFalse(issues)
        self.assertIn("页内形状（含文字） 2", report[-1])
        self.assertIn("组合 2 | 图表 0 | 表格 1", report[-1])
        grouped = fixture('<pic><blip r:embed="r"/></pic>')
        self.assertIn("P02", audit(package(grouped), self.starter)[0][0])
        issues, report = audit(package(grouped), self.starter, {sha256(b"sample").hexdigest()})
        self.assertFalse(issues)
        self.assertIn("已申报", report[0])
        grouped["ppt/media/photo.png"] = b"changed"
        self.assertEqual(len(audit(package(grouped), self.starter)[0]), 2)

    def test_svg_link_ole_web(self):
        files = fixture('<svgBlip r:embed="r"/>', target="../media/icon.svg")
        files["ppt/media/icon.svg"] = b"<svg/>"
        self.assertTrue(audit(package(files), self.starter, {sha256(b"<svg/>").hexdigest()})[0])
        for kind in ("image", "oleObject", "hyperlink"):
            files = fixture('<item r:id="r"/>', kind, external=kind != "oleObject")
            self.assertEqual(bool(audit(package(files), self.starter)[0]), kind != "hyperlink")
        files["ppt/webextensions/webextension1.xml"] = b"<webextension/>"
        self.assertTrue(audit(package(files), self.starter)[0])

    def test_native_chart(self):
        files = fixture('<graphicData><chart r:id="r"/></graphicData>', "chart", "../charts/chart1.xml")
        chart = "ppt/charts/chart1.xml"
        files[chart] = '<chartSpace><chart/></chartSpace>'
        self.assertTrue(audit(package(files), self.starter)[0])
        files[chart] = '<chartSpace xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><chart/><externalData r:id="book"/></chartSpace>'
        files["ppt/charts/_rels/chart1.xml.rels"] = '<rels><rel Id="book" Type="package" Target="../embeddings/test.xlsx"/></rels>'
        files["ppt/embeddings/test.xlsx"] = package({"xl/workbook.xml": "<workbook/>", "xl/worksheets/sheet1.xml": "<worksheet/>"}).getvalue()
        issues, report = audit(package(files), self.starter)
        self.assertFalse(issues)
        self.assertIn("图表 1", report[-1])


if __name__ == "__main__":
    unittest.main()
