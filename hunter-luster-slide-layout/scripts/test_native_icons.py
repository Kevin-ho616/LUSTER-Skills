"""Verify native DrawingML icon compilation, universal symbols/lead_icon, and anti-web craft auditing."""

import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_slide_craft import audit_deck
from layout_audit import audit_presentation
from native_diagrams import add_diagram, build, new_deck
from native_drawing import APPROVED_CHROMATIC, BODY, DARK, EDGE, INK, RED, Canvas
from native_icons import (
    ALIASES,
    ICON_DIR,
    _load_tabler_paths,
    draw_icon,
    draw_lead_signpost,
    draw_open_block,
    draw_peripheral_anchor,
    resolve_icon,
    search_icons,
)
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]


class NativeIconsTest(unittest.TestCase):
    def test_all_aliases_and_bundled_svgs_parse(self):
        for alias, target in ALIASES.items():
            kind, path = resolve_icon(alias)
            self.assertEqual(kind, "tabler", alias)
            self.assertIsNotNone(path)
            self.assertTrue(path.is_file(), f"{alias} -> {target}")
        svgs = sorted(ICON_DIR.glob("*.svg"))
        self.assertGreater(len(svgs), 5000)
        for p in svgs:
            vw, vh, segs = _load_tabler_paths(p)
            self.assertEqual((vw, vh), (24.0, 24.0), p.name)
            self.assertTrue(segs, p.name)
        self.assertTrue(search_icons("camera"))
        self.assertTrue(search_icons("风险"))
        with self.assertRaises(ValueError):
            resolve_icon("nonexistent-icon-xyz-999")

    def test_canvas_icon_and_open_blocks_pure_native(self):
        prs = new_deck()
        slide = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
        slide.shapes.title.text = "开放式图标分块测试"
        c = Canvas(slide)
        for i, (badge, icon_name, col) in enumerate(
            [
                ("none", "camera", "2582D8"),
                ("soft", "算力", "DF0011"),
                ("ring", "质检", "2B9E6F"),
                ("hub", "shield-check", "E87B0E"),
            ]
        ):
            c.icon(icon_name, 140 + i * 210, 165, size=24, color=col, badge=badge, focus=i == 1)
        draw_open_block(c, 50, 235, 260, "实时采图", "高速线扫精准捕捉微米级特征", "相机", focus=True)
        draw_open_block(c, 350, 235, 260, "算力推理", "边缘端低延迟完成缺陷判级", "算力", badge="ring", color="blue")
        draw_peripheral_anchor(
            c, 650, 290, 250, "闭环追溯", "质量记录自动归档至产线平台", "数据", side="right", color="teal"
        )

        root = slide.element
        self.assertFalse(root.xpath(".//p:pic|.//a:blip"))
        self.assertGreaterEqual(len(root.xpath(".//a:custGeom")), 7)
        for col in root.xpath(".//a:srgbClr/@val"):
            self.assertTrue(col in APPROVED_CHROMATIC or col[:2] == col[2:4] == col[4:6], col)

    def test_universal_lead_icon_and_symbols_across_diagrams(self):
        pages = [
            {
                "kind": "agenda",
                "layout": "dial",
                "title": "项目评审章节导航",
                "focus": 2,
                "items": [["现状", "工位问题"], ["架构", "视觉方案"], ["验证", "盲测指标"], ["交付", "上线排期"]],
                "symbols": ["现场", "架构", "质检", "交付"],
            },
            {
                "kind": "list",
                "layout": "spread",
                "title": "去框化三支柱能力",
                "focus": 1,
                "items": [
                    ["光学成像", "同轴与暗场协同捕捉微小划痕"],
                    ["边缘推理", "单帧处理耗时稳定控制在毫秒级"],
                    ["闭环追溯", "缺陷图像与工单记录自动绑定"],
                ],
                "symbols": ["相机", "算力", "数据"],
            },
            {
                "kind": "list",
                "layout": "list",
                "title": "六项交付核查清单",
                "items": [[f"核查项{i + 1}", "确认参数与口径一致"] for i in range(6)],
                "symbols": ["camera", "cpu", "database", "shield", "clock", "flag"],
            },
            {
                "kind": "flow",
                "layout": "ribbon",
                "title": "四步标准交付流程",
                "focus": 2,
                "items": [["勘查", "确认工位"], ["采图", "锁定样本"], ["建模", "调优精度"], ["验收", "签发报告"]],
                "links": [[1, 2], [2, 3], [3, 4]],
                "symbols": ["现场", "相机", "算法", "通过"],
            },
            {
                "kind": "flow",
                "layout": "timeline",
                "title": "四周试点里程碑",
                "items": [["架设", "相机到位"], ["采图", "建立样本"], ["盲测", "复核误报"], ["切换", "上线运行"]],
                "tags": ["第1周", "第2周", "第3周", "第4周"],
                "symbols": ["工具", "相机", "质检", "落地"],
            },
            {
                "kind": "cycle",
                "layout": "iris",
                "title": "四阶段质量闭环",
                "subject": "质量闭环",
                "focus": 3,
                "items": [["采集", "留存原图"], ["判级", "算法识别"], ["复核", "标注争议"], ["迭代", "更新模型"]],
                "links": [[1, 2], [2, 3], [3, 4], [4, 1]],
                "symbols": ["相机", "算力", "judge", "迭代"],
            },
            {
                "kind": "hierarchy",
                "layout": "layers",
                "title": "四层视觉检测技术栈",
                "focus": 2,
                "items": [
                    ["质量决策层", "良率统计与异常预警"],
                    ["AI推理层", "模型调度与结果融合"],
                    ["成像采集层", "线扫相机与多角度光源"],
                    ["产线工位层", "高速涂布与分切机台"],
                ],
                "symbols": ["趋势", "算法", "相机", "产线"],
            },
            {
                "kind": "hierarchy",
                "layout": "house",
                "title": "AI 视觉升级价值屋",
                "items": [
                    ["构建低侵入高可靠的质量闭环", "统一标准与实时反馈"],
                    ["高速成像", "适配产线节拍"],
                    ["精准识别", "降低漏检误报"],
                    ["快速部署", "标准化镜像交付"],
                    ["工业相机、算法引擎与质量平台共享底座", "跨工序复用"],
                ],
                "symbols": ["目标", "相机", "算法", "落地", "平台"],
            },
            {
                "kind": "relation",
                "layout": "versus",
                "title": "离线抽检与在线全检对比",
                "items": [
                    ["人工离线抽检", "仅覆盖少量样件，异常发现滞后且口径难统一"],
                    ["视觉在线全检", "全量实时判定缺陷，异常秒级告警并留存原图"],
                ],
                "symbols": ["清单", "视觉"],
            },
            {
                "kind": "other",
                "layout": "trend",
                "title": "六周漏检率持续下降",
                "unit": "%",
                "values": [3.8, 2.9, 2.1, 1.4, 0.8, 0.4],
                "items": [[f"第{i + 1}周", "产线复核记录"] for i in range(6)],
                "symbols": ["flag", "camera", "scan", "cpu", "shield", "ok"],
            },
            {
                "kind": "other",
                "layout": "metric",
                "title": "试点产线关键收益",
                "unit": "%",
                "values": [99.6, 42, 65],
                "items": [
                    ["AI 二次分类准确率", "实测覆盖三万件样本"],
                    ["复判人力节省", "替代重复人工目检"],
                    ["换型调参提速", "模板化配置快速复用"],
                ],
                "symbols": ["质检", "团队", "节拍"],
            },
        ]
        with TemporaryDirectory() as td:
            out = Path(td) / "icons_showcase.pptx"
            build(pages, out)
            deck = Presentation(out)
            self.assertEqual(len(deck.slides), len(pages))
            for slide in deck.slides:
                root = slide.element
                self.assertFalse(root.xpath(".//p:pic|.//a:blip"))
                self.assertGreater(len(root.xpath(".//a:custGeom")), 0)
                for col in root.xpath(".//a:srgbClr/@val"):
                    self.assertTrue(
                        col in APPROVED_CHROMATIC or col[:2] == col[2:4] == col[4:6], col
                    )
            audit = audit_deck(out)
            self.assertEqual(audit["status"], "PASS", audit)
            self.assertEqual(audit["fail_count"], 0)
            self.assertEqual(audit["warn_count"], 0)
            layout_issues = audit_presentation(out)
            self.assertEqual(layout_issues, [], f"layout_audit 发现排版问题: {layout_issues}")

    def test_audit_slide_craft_catches_html_and_web_cards(self):
        with TemporaryDirectory() as td:
            td_path = Path(td)
            # 1. Full-page raster (simulated HTML screenshot) -> FAIL
            img_path = td_path / "fake_html.png"
            Image.new("RGB", (1280, 720), "white").save(img_path)
            prs = new_deck()
            s1 = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
            s1.shapes.title.text = "网页截图反例"
            s1.shapes.add_picture(str(img_path), Pt(10), Pt(10), Pt(940), Pt(520))

            # 2. Dense web-card overload (24 rounded cards) + Emoji + >300 chars -> FAIL + WARNs
            s2 = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
            s2.shapes.title.text = "网页卡片墙反例"
            for r in range(4):
                for col in range(6):
                    sh = s2.shapes.add_shape(
                        MSO_SHAPE.ROUNDED_RECTANGLE, Pt(45 + col * 145), Pt(110 + r * 95), Pt(135), Pt(82)
                    )
                    sh.fill.solid()
                    sh.fill.fore_color.rgb = RGBColor.from_string("F2F2F2")
                    sh.text_frame.text = "🔥 这是一张过度密集的网页风格卡片内容描述"

            # 3. Large dark fill block + unwanted subtitle below title -> FAIL + WARN
            s3 = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
            s3.shapes.title.text = "深色色块反例"
            draw_lead_signpost(Canvas(s3), "这是一行不需要的主标题下方小标题", "方向")
            dark = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(50), Pt(120), Pt(500), Pt(300))
            dark.fill.solid()
            dark.fill.fore_color.rgb = RGBColor.from_string("1A1A1A")

            bad_pptx = td_path / "bad.pptx"
            prs.save(bad_pptx)
            report = audit_deck(bad_pptx)
            self.assertEqual(report["status"], "FAIL")
            codes = {f["code"] for sl in report["slides"] for f in sl["findings"]}
            self.assertIn("HTML_OR_RASTER_SLIDE", codes)
            self.assertIn("WEB_CARD_OVERLOAD", codes)
            self.assertIn("HIGH_TEXT_DENSITY", codes)
            self.assertIn("EMOJI_AS_ICON", codes)
            self.assertIn("LARGE_DARK_BLOCK", codes)
            self.assertIn("SUBTITLE_BELOW_TITLE", codes)

    def test_layout_audit_catches_cramped_spacing_subtitle_and_collisions(self):
        with TemporaryDirectory() as td:
            td_path = Path(td)
            prs = new_deck()
            s = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
            s.shapes.title.text = "排版缺陷反例校验"
            # 1. Forbidden subtitle right below title (E01)
            draw_lead_signpost(Canvas(s), "主标题下方不应再加小标题导语行", "方向")
            # 2. Cramped line spacing (< 1.24) + missing paragraph spacing (E05)
            tb1 = s.shapes.add_textbox(Pt(50), Pt(150), Pt(260), Pt(80))
            tf1 = tb1.text_frame
            tf1.word_wrap = True
            p1 = tf1.paragraphs[0]
            p1.line_spacing = 1.0
            p1.space_after = Pt(0)
            r1 = p1.add_run()
            r1.text = "这是一段行距被压成一倍且没有段后距的多行正文内容用来测试自动拦截能力"
            r1.font.size = Pt(13)
            p2 = tf1.add_paragraph()
            p2.line_spacing = 1.0
            p2.space_after = Pt(0)
            r2 = p2.add_run()
            r2.text = "第二段直接粘在第一段下面缺乏段落呼吸空间"
            r2.font.size = Pt(13)
            # 3. Colliding textbox directly overlapping tb1 (E02) + Emoji (E12)
            tb2 = s.shapes.add_textbox(Pt(50), Pt(170), Pt(240), Pt(40))
            tb2.text_frame.paragraphs[0].text = "🔥 这段文字与上方正文重叠"
            tb2.text_frame.paragraphs[0].runs[0].font.size = Pt(13)

            bad = td_path / "cramped.pptx"
            prs.save(bad)
            issues = audit_presentation(bad)
            codes = {it["code"] for it in issues}
            self.assertIn("E01_FORBIDDEN_SUBTITLE", codes)
            self.assertIn("E02_TEXT_COLLISION", codes)
            self.assertIn("E05_LINE_SPACING_CRAMPED", codes)
            self.assertIn("E05_PARA_SPACING_CRAMPED", codes)
            self.assertIn("E12_EMOJI_AS_ICON", codes)

    def test_skill_md_integrity_for_sync_github(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"^---\n.*?name: hunter-luster-slide-layout\n.*?description: \S", re.S)
        self.assertIn("scripts/sync_github.py", text)
        for link in re.findall(r"\]\(([^):#]+)(?:#[^)]*)?\)", text):
            target = ROOT / link
            self.assertTrue(target.is_file(), f"SKILL.md 链接缺失: {link}")


if __name__ == "__main__":
    unittest.main()
