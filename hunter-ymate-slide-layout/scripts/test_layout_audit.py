#!/usr/bin/env python3
"""Unit tests for upgraded layout_audit.py spacing, line-height, icon, rule, and corner gates (E02/E05/E12/E13/E14)."""

from pathlib import Path
import tempfile
import sys

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Pt

import layout_audit as la
import native_icons as ni
import native_ymate_brand as yb


def _add_tb(slide, x, y, w, h, lines, pt=13.0, ls=1.48, sa=8.0, name="TB"):
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tb.name = name
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, txt in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = ls
        if i < len(lines) - 1:
            p.space_after = Pt(sa)
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(pt)
    return tb


def test_catches_cramped_draft_and_passes_polished_final():
    starter = SKILL_DIR / "assets/ymate-starter.pptx"
    with tempfile.TemporaryDirectory() as td:
        # 1. Cramped draft should trigger E05, E12, E13, E14
        prs_bad = Presentation(str(starter))
        s = prs_bad.slides[1]
        s.shapes.title.text = "拥挤初稿测试页"
        # Cramped line spacing (1.28) + small space_after (4pt)
        _add_tb(s, 2.0, 3.5, 10.0, 4.0, [
            "这是一个多行正文测试段落，故意设置较窄的行距用来触发 E05 舒适行距告警。",
            "第二段与第一段间距也偏窄，触发段后距告警。",
        ], pt=13.0, ls=1.28, sa=4.0, name="BadBody")
        # Icon overlapping / touching text (E12)
        ni.draw_icon_badge(s, "robot", 3.0, 9.5, badge_cm=1.0, bg="FFFFFF", color="1E6FD9", gradient_ring=True)
        _add_tb(s, 2.0, 10.05, 8.0, 0.8, ["紧贴图标下方的标签"], pt=13.0, name="TooCloseToIcon")
        # Horizontal rule too close to text (E13)
        rule = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(14.0), Cm(6.0), Cm(10.0), Cm(0.03))
        rule.name = "YMATE:TestRule"
        _add_tb(s, 14.0, 6.10, 10.0, 1.0, ["紧贴分割线下方的正文文字"], pt=13.0, name="TooCloseToRule")
        # Right-margin overflow (E14)
        _add_tb(s, 25.0, 15.6, 8.6, 1.2, ["这段右侧文字故意延伸超出右侧页边距净空线以测试检测。"], pt=12.5, name="MarginCollision")

        bad_path = Path(td) / "bad_draft.pptx"
        prs_bad.save(str(bad_path))
        issues_bad = la.audit_presentation(bad_path)
        codes = {it["code"] for it in issues_bad}
        assert "E05_LINE_SPACING_CRAMPED" in codes, f"Missing E05 line spacing in {codes}"
        assert "E05_PARA_SPACING_CRAMPED" in codes, f"Missing E05 para spacing in {codes}"
        assert "E12_ICON_TEXT_CROWDED" in codes or "E12_ICON_TEXT_OVERLAP" in codes, f"Missing E12 in {codes}"
        assert "E13_RULE_CROWDED" in codes, f"Missing E13 in {codes}"
        assert "E14_RIGHT_MARGIN_INTRUSION" in codes, f"Missing E14 in {codes}"

        # 2. Properly spaced final slide should pass with 0 defects
        prs_ok = Presentation(str(starter))
        # Remove starter sample slide 2 so we test a clean fresh standard content slide
        sld_ids = prs_ok.slides._sldIdLst
        prs_ok.part.drop_rel(sld_ids[1].rId)
        sld_ids.remove(sld_ids[1])
        s2 = prs_ok.slides.add_slide(prs_ok.slide_layouts.get_by_name("标准内容页-带标题"))
        s2.shapes.title.text = "舒展终稿测试页"
        ni.draw_icon_heading(s2, "robot", 1.8, 3.4, 14.0, "空间感知与具身智能", chevron_cue=True, gradient_ring=True)
        _add_tb(s2, 1.8, 4.95, 13.5, 4.5, [
            "多行正文采用一点四八倍舒适行距，完整贴合元客视界空间视觉呼吸规范要求。",
            "段落之间保持九磅段后留白，让不同层次信息一目了然且毫不拥挤。",
        ], pt=13.2, ls=1.48, sa=9.0, name="GoodBody")
        rule2 = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(1.8), Cm(10.2), Cm(14.0), Cm(0.02))
        rule2.name = "YMATE:GoodRule"
        ni.draw_icon_heading(s2, "lightfield", 1.8, 10.85, 14.0, "光场重建引擎", chevron_cue=True, gradient_ring=True)
        _add_tb(s2, 1.8, 12.40, 13.5, 3.0, ["毛孔级光场与四维高斯溅射动态重建，兼顾影视级质感与端侧流畅渲染体验。"], pt=13.2, ls=1.48, sa=9.0, name="GoodBody2")

        ok_path = Path(td) / "good_final.pptx"
        prs_ok.save(str(ok_path))
        issues_ok, metrics_ok = la.audit_presentation(ok_path, return_metrics=True)
        assert not issues_ok, f"Expected 0 defects on polished slide, got: {issues_ok}"
        assert metrics_ok and metrics_ok[0]["defects"] == 0
        print("[PASS] test_layout_audit.py: E02/E05/E12/E13/E14 spacing & breathing gates verified.")


def test_nested_group_move_and_resize():
    from native_diagrams import new_deck

    prs = new_deck()
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
    s.shapes.title.text = "组合内文字"
    a = _add_tb(s, 2, 4, 2, 1, ["左栏"], name="Left")
    b = _add_tb(s, 6, 4, 2, 1, ["右栏"], name="Right")
    inner = s.shapes.add_group_shape([a, b])
    inner.left, inner.top = Cm(6), Cm(7)
    icon = ni.draw_icon(s, "robot", 2, 4)
    outer = s.shapes.add_group_shape([inner, icon])
    outer.left, outer.top = Cm(13), Cm(8)
    outer.width, outer.height = Cm(20), Cm(8)
    # Right now starts at (29, 14) cm, away from its original (6, 4).
    fixed = _add_tb(s, 29, 14, 3, 1, ["外部"], name="Fixed")
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "groups.pptx"
        prs.save(path)
        issues, metrics = la.audit_presentation(path, return_metrics=True)
        assert any(i["code"] == "E02_TEXT_COLLISION" and "Right" in i["shape"] for i in issues), issues
        assert metrics[0]["chars"] == 6 and metrics[0]["icons"] == 1
        fixed.left, fixed.top = Cm(6), Cm(4)
        prs.save(path)
        assert not la.audit_presentation(path)


if __name__ == "__main__":
    test_catches_cramped_draft_and_passes_polished_final()
    test_nested_group_move_and_resize()
