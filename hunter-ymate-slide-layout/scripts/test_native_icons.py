#!/usr/bin/env python3
"""Unit tests for scripts/native_icons.py — verifies 100% native DrawingML vector icons for Hunter YMATE Slide Layout."""

from __future__ import annotations

import tempfile
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn

import native_icons as ni


def test_all_aliases_resolve_and_parse():
    assert len(ni.YMATE_ICON_ALIASES) >= 110, f"Expected >=110 aliases, got {len(ni.YMATE_ICON_ALIASES)}"
    for alias, stem in ni.YMATE_ICON_ALIASES.items():
        p = ni.resolve_icon_path(alias)
        assert p.is_file(), f"Missing SVG for alias {alias} -> {stem}"
        paths = ni._load_icon_paths(str(p))
        assert len(paths) >= 1, f"Empty geometry parsed for {alias}"


def test_render_native_custgeom_into_starter():
    starter = ni.SKILL_ROOT / "assets" / "ymate-starter.pptx"
    prs = Presentation(str(starter))
    slide = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
    slide.shapes.title.text = "元客视界原生矢量图标引擎自检"

    sh1 = ni.draw_icon(slide, "spatial", 2.0, 3.2, size_cm=0.80, color="1E6FD9")
    assert sh1.name == "Icon:cube-3d-sphere"
    cust = sh1._element.spPr.find(qn("a:custGeom"))
    assert cust is not None
    assert len(cust.findall(".//" + qn("a:path"))) >= 2

    sh_grad = ni.draw_icon(slide, "lightfield", 3.4, 3.2, size_cm=0.80, gradient=True)
    assert sh_grad.name == "Icon:prism-light"

    bg, ic = ni.draw_icon_badge(slide, "mocap", 5.5, 3.6, badge_cm=1.1, bg="EEF5FE", color="1E6FD9")
    assert bg.name == "IconBadge:mocap"
    assert ic.name == "Icon:body-scan"

    tb = ni.draw_icon_heading(
        slide, "robot", 7.5, 3.2, 10.0, "具身智能数采引擎",
        badge_bg="F3EFFD", icon_color="6941E0", chevron_cue=True,
    )
    assert "具身智能" in tb.text

    rail = ni.draw_icon_margin_rail(
        slide,
        [("camera", "光学动捕"), ("lightfield", "光场重建"), ("stage", "虚拟拍摄"), ("robot", "具身数采")],
        x_cm=2.0, y_top_cm=5.4, y_bot_cm=14.6, focus_idx=1,
    )
    assert len(rail) >= 9

    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "ymate_icon_test.pptx"
        prs.save(str(out))
        assert out.exists() and out.stat().st_size > 10000


if __name__ == "__main__":
    test_all_aliases_resolve_and_parse()
    test_render_native_custgeom_into_starter()
    print(f"[PASS] native_icons.py: all {len(ni.YMATE_ICON_ALIASES)} YMATE aliases & 4 layout helpers verified.")
