#!/usr/bin/env python3
"""Unit tests for scripts/native_ymate_brand.py — verifies all 8 native '>' brand symbol extensions."""

from __future__ import annotations

import tempfile
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn

import native_ymate_brand as yb


def test_all_8_symbol_extensions():
    starter = Path(__file__).resolve().parents[1] / "assets" / "ymate-starter.pptx"
    prs = Presentation(str(starter))
    lay = prs.slide_layouts.get_by_name("标准内容页-带标题")

    # Slide A: chevron primitives, progression, pointer, pattern, frame
    sl1 = prs.slides.add_slide(lay)
    sl1.shapes.title.text = "右向 A 品牌符号延展自检"

    c1 = yb.draw_ymate_chevron(sl1, 1.5, 3.0, 2.2, style="gradient")
    assert c1._element.spPr.find(qn("a:custGeom")) is not None
    assert c1._element.spPr.find(qn("a:gradFill")) is not None

    yb.draw_ymate_chevron(sl1, 3.2, 3.0, 2.2, style="outline_gradient", stroke_pt=1.5)
    a1 = yb.draw_ymate_a_apex(sl1, 1.5, 6.2, w_cm=2.2, style="gradient", glow=True)
    assert a1._element.spPr.find(qn("a:custGeom")) is not None
    yb.draw_ymate_accent_pill(sl1, 1.5, 5.6)
    prog = yb.draw_chevron_progression(sl1, 5.5, 3.4, h_cm=1.3, count=3, mode="fade")
    assert len(prog) == 3

    pat = yb.draw_chevron_pattern(sl1, 9.8, 3.0, rows=2, cols=3, unit_h_cm=0.95)
    assert len(pat) == 6

    box, acc = yb.draw_chevron_frame(sl1, 15.0, 3.0, 8.2, 4.2)
    assert "ChevronFrame" in box.name and acc._element.spPr.find(qn("a:custGeom")) is not None

    halo, ptr = yb.draw_chevron_pointer(sl1, 24.5, 3.6, h_cm=0.72, variant="circle")
    assert halo is not None and ptr is not None

    ribbon = yb.draw_chevron_step_ribbon(
        sl1, 1.5, 8.8, 30.8, 4.6,
        steps=[
            ("空间感知", "FZMotion 亚毫米光学动捕"),
            ("光场重建", "LuStage / 4DGS 体积采集"),
            ("虚实融合", "InFision XR 实时渲染"),
            ("具身智能", "以人为中心机器人真值数采"),
        ],
        focus_idx=1,
        icon_names=["mocap", "lightfield", "stage", "robot"],
    )
    assert len(ribbon) >= 12

    # Slide B: supergraphic & 3D spatial portal
    sl2 = prs.slides.add_slide(lay)
    sl2.shapes.title.text = "裁切超级图形与空间透视之门自检"
    sg = yb.draw_cropped_supergraphic(sl2, side="right", mode="light", scale=0.75)
    assert len(sg) >= 5
    portal = yb.draw_spatial_portal(sl2, 1.8, 3.2, 14.5, 11.2, depth_layers=4, mode="light")
    assert len(portal) >= 10

    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "ymate_brand_test.pptx"
        prs.save(str(out))
        assert out.exists() and out.stat().st_size > 15000
        # Confirm zero raster images introduced by symbol engine on slide bodies
        reopened = Presentation(str(out))
        for sl in list(reopened.slides)[-2:]:
            assert not sl.element.xpath(".//p:pic|.//a:blip"), "Brand symbol engine must be 100% vector!"


if __name__ == "__main__":
    test_all_8_symbol_extensions()
    print("[PASS] native_ymate_brand.py: all 8 native '>' symbol extensions verified (100% vector).")
