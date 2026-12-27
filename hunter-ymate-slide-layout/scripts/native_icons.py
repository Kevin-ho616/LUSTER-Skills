#!/usr/bin/env python3
"""
native_icons.py — 100% Native Editable PowerPoint Vector Icon Engine for Hunter YMATE Slide Layout.

Converts any of the 5,138 bundled `tabler-outline` (or 1,055 `tabler-filled`) SVG icons
directly into a SINGLE native PowerPoint DrawingML `<a:custGeom>` vector shape:
  - Zero PNG rasterization, zero HTML/CSS, infinitely crisp at 4K/8K projection
  - Natively selectable, recolorable, and resizable inside PowerPoint & Keynote
  - Uniform rounded line caps & joins (`cap="rnd"`, `<a:round/>`) matching YMATE VI geometry
  - Exposes:
      * draw_icon            — Crisp standalone vector icon (solid or YMATE gradient stroke)
      * draw_icon_badge      — Soft spatial circular/chamfered medallion + native vector icon
      * draw_icon_heading    — Icon (+ optional YMATE '>' cue) + bold title for frameless block division
      * draw_icon_margin_rail— Peripheral left/right icon guide rail for airy non-web visual anchoring
"""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

SKILL_ROOT = Path(__file__).resolve().parents[1]
ICONS_ROOT = SKILL_ROOT / "ppt-master" / "templates" / "icons"
SVG_TO_PPTX_DIR = SKILL_ROOT / "ppt-master" / "scripts"
if str(SVG_TO_PPTX_DIR) not in sys.path:
    sys.path.insert(0, str(SVG_TO_PPTX_DIR))

from svg_to_pptx.drawingml.paths import (  # noqa: E402
    normalize_path_commands,
    parse_svg_path,
    svg_path_to_absolute,
)

# 120+ Verified Semantic Aliases Tailored to YMATE (元客视界):
# Spatial Intelligence, Motion Capture, Light Field, Virtual Production, Digital Human & Embodied AI
YMATE_ICON_ALIASES: dict[str, str] = {
    # 1. Spatial Intelligence, 3D Coordinates & Optical Sensing
    "spatial": "cube-3d-sphere",
    "cube_3d": "cube-3d-sphere",
    "box_3d": "box-model-2",
    "axis_3d": "axis-x",
    "scan": "scan",
    "scan_3d": "photo-scan",
    "focus": "focus-2",
    "focus_center": "focus-centered",
    "camera": "camera",
    "camera_rotate": "camera-rotate",
    "view_360": "view-360",
    "aperture": "aperture",
    "eye": "eye",
    "radar": "radar-2",
    "radar_scan": "radar",
    "crosshair": "crosshair",
    "badge_3d": "badge-3d",
    "badge_4k": "badge-4k",
    "badge_vr": "badge-vr",
    "xr": "augmented-reality-2",
    "ar": "augmented-reality",
    "vr_headset": "cardboards",
    # 2. Motion Capture & Biomechanics (FZMotion / Xsens / MoLysis)
    "mocap": "body-scan",
    "walk": "walk",
    "run": "run",
    "skeleton": "bone",
    "pulse": "activity-heartbeat",
    "trajectory": "route",
    "route": "route-2",
    "hand_glove": "hand-grab",
    "finger": "hand-finger",
    "hand_click": "hand-click",
    "wave": "wave-sine",
    "calibration": "adjustments-horizontal",
    "gauge": "gauge",
    "ruler": "ruler-measure",
    # 3. Light Field, Volumetric Video & Virtual Production (LuStage / F7D / S4D / InFision)
    "lightfield": "prism-light",
    "prism": "prism",
    "sparkles": "sparkles",
    "ai": "sparkles",
    "sun": "sun-high",
    "stage": "movie",
    "video": "video",
    "live": "live-photo",
    "broadcast": "broadcast",
    "palette": "color-swatch",
    "wand": "wand",
    "polygon": "polygon",
    "mesh": "vector-triangle",
    "topology": "topology-star-3",
    "topology_net": "topology-complex",
    "layers": "stack-2",
    "layers_linked": "layers-linked",
    "layers_intersect": "layers-intersect",
    # 4. Digital Human, Media & Culture (H3D / XR / Spring Gala)
    "avatar": "user-scan",
    "face_cap": "face-id",
    "expression": "mood-smile",
    "theater": "masks-theater",
    "tv": "device-tv",
    "mic": "microphone",
    "audio": "headphones",
    # 5. Embodied AI, Robotics & Multi-Agent Data Collection
    "robot": "robot",
    "humanoid": "robot-face",
    "brain": "brain",
    "cpu": "cpu",
    "chip": "cpu-2",
    "drone": "drone",
    "vehicle": "car",
    "underwater": "submarine",
    "database": "database",
    "dataset": "database",
    "server": "server",
    "cloud": "cloud",
    "cloud_computing": "cloud-computing",
    "api": "api",
    "plug": "plug-connected",
    "network": "network",
    "tree": "binary-tree-2",
    "scatter": "chart-dots-3",
    "hierarchy": "hierarchy-2",
    # 6. Research, Education, Industry & Enterprise Delivery
    "school": "school",
    "book": "book",
    "lab": "microscope",
    "research": "flask",
    "building": "building",
    "enterprise": "building-skyscraper",
    "factory": "building-factory-2",
    "users": "users",
    "team": "users-group",
    "user_check": "user-check",
    "user_star": "user-star",
    "shield": "shield-check",
    "security": "shield-lock",
    "lock": "lock",
    "key": "key",
    "certificate": "certificate",
    "checklist": "clipboard-check",
    "file_check": "file-check",
    # 7. Strategy, Analytics, Growth & Milestones
    "chart": "chart-bar",
    "line_chart": "chart-line",
    "pie": "chart-pie",
    "trend": "trending-up",
    "target": "target-arrow",
    "rocket": "rocket",
    "bolt": "bolt",
    "cycle": "refresh",
    "exchange": "arrows-exchange",
    "merge": "arrows-join-2",
    "relation": "circles-relation",
    "award": "award",
    "trophy": "trophy",
    "star": "star",
    "bulb": "bulb",
    "briefcase": "briefcase",
    "calendar": "calendar-check",
    "timeline": "timeline",
    "grid": "layout-grid",
    "tools": "tools",
    "check": "check",
    "alert": "alert-triangle",
    "compass": "compass",
    "world": "world",
    "globe": "globe",
    "map": "map-pin",
    "map_network": "map-2",
    "desktop": "device-desktop",
    "mobile": "device-mobile",
    "laptop": "device-laptop",
    "share": "share",
    "marketing": "speakerphone",
    "coins": "coins",
    "law": "scale",
}

COORD_MAX = 24000
YMATE_GRAD_STOPS = ((0, "1FD3DE"), (52000, "4EA8F6"), (100000, "8B67F6"))


def _rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def resolve_icon_path(name: str, variant: str = "outline") -> Path:
    """Resolve an icon alias or Tabler icon stem to its bundled SVG file."""
    stem = YMATE_ICON_ALIASES.get(name, name).removesuffix(".svg")
    folder = "tabler-filled" if variant == "filled" else "tabler-outline"
    path = ICONS_ROOT / folder / f"{stem}.svg"
    if not path.is_file() and variant == "filled":
        path = ICONS_ROOT / "tabler-outline" / f"{stem}.svg"
    if not path.is_file():
        raise FileNotFoundError(
            f"Icon '{name}' (resolved '{stem}') not found in {ICONS_ROOT / folder}. "
            f"Use search_icons(keyword) to browse bundled Tabler icons."
        )
    return path


def search_icons(keyword: str, variant: str = "outline", limit: int = 30) -> list[str]:
    """Search bundled Tabler icons by substring."""
    folder = "tabler-filled" if variant == "filled" else "tabler-outline"
    kw = keyword.lower().strip()
    matches = sorted(
        p.stem for p in (ICONS_ROOT / folder).glob("*.svg") if kw in p.stem.lower()
    )
    return matches[:limit]


def _shape_elem_to_d(elem: ET.Element) -> str | None:
    tag = elem.tag.split("}")[-1]
    if tag == "path":
        d = (elem.attrib.get("d") or "").strip()
        if not d or d.replace(" ", "") in ("M00h24v24H0z", "M0,0h24v24H0z"):
            return None
        if elem.attrib.get("stroke") == "none" and elem.attrib.get("fill") == "none":
            return None
        return d
    if tag == "circle":
        cx = float(elem.attrib.get("cx", "0"))
        cy = float(elem.attrib.get("cy", "0"))
        r = float(elem.attrib.get("r", "0"))
        if r <= 0:
            return None
        return f"M {cx - r} {cy} a {r} {r} 0 1 0 {2 * r} 0 a {r} {r} 0 1 0 {-2 * r} 0"
    if tag == "line":
        x1, y1 = float(elem.attrib.get("x1", "0")), float(elem.attrib.get("y1", "0"))
        x2, y2 = float(elem.attrib.get("x2", "0")), float(elem.attrib.get("y2", "0"))
        return f"M {x1} {y1} L {x2} {y2}"
    if tag == "rect":
        x, y = float(elem.attrib.get("x", "0")), float(elem.attrib.get("y", "0"))
        w, h = float(elem.attrib.get("width", "0")), float(elem.attrib.get("height", "0"))
        rx = min(float(elem.attrib.get("rx", "0")), w / 2.0)
        ry = min(float(elem.attrib.get("ry", str(rx))), h / 2.0)
        if w <= 0 or h <= 0:
            return None
        if rx <= 0:
            return f"M {x} {y} H {x + w} V {y + h} H {x} Z"
        return (
            f"M {x + rx} {y} H {x + w - rx} A {rx} {ry} 0 0 1 {x + w} {y + ry} "
            f"V {y + h - ry} A {rx} {ry} 0 0 1 {x + w - rx} {y + h} "
            f"H {x + rx} A {rx} {ry} 0 0 1 {x} {y + h - ry} "
            f"V {y + ry} A {rx} {ry} 0 0 1 {x + rx} {y} Z"
        )
    if tag in ("polyline", "polygon"):
        pts = [p for p in (elem.attrib.get("points") or "").replace(",", " ").split() if p]
        if len(pts) < 4:
            return None
        segs = [f"M {pts[0]} {pts[1]}"]
        for i in range(2, len(pts) - 1, 2):
            segs.append(f"L {pts[i]} {pts[i + 1]}")
        if tag == "polygon":
            segs.append("Z")
        return " ".join(segs)
    return None


@lru_cache(maxsize=512)
def _load_icon_paths(svg_path_str: str) -> tuple[tuple[tuple[str, tuple[int, ...]], ...], ...]:
    root = ET.parse(svg_path_str).getroot()
    vb = (root.attrib.get("viewBox") or "0 0 24 24").replace(",", " ").split()
    vb_x, vb_y, vb_w, vb_h = (
        (float(vb[0]), float(vb[1]), float(vb[2]), float(vb[3])) if len(vb) == 4 else (0.0, 0.0, 24.0, 24.0)
    )
    sx = COORD_MAX / max(vb_w, 1e-6)
    sy = COORD_MAX / max(vb_h, 1e-6)

    def _ix(v: float) -> int:
        return int(round((v - vb_x) * sx))

    def _iy(v: float) -> int:
        return int(round((v - vb_y) * sy))

    paths_out = []
    for elem in root.iter():
        d = _shape_elem_to_d(elem)
        if not d:
            continue
        raw = parse_svg_path(d)
        abs_cmds = svg_path_to_absolute(raw)
        norm = normalize_path_commands(abs_cmds)
        seq = []
        for c in norm:
            if c.cmd in ("M", "L"):
                seq.append((c.cmd, (_ix(c.args[0]), _iy(c.args[1]))))
            elif c.cmd == "C":
                seq.append((
                    "C",
                    (
                        _ix(c.args[0]), _iy(c.args[1]),
                        _ix(c.args[2]), _iy(c.args[3]),
                        _ix(c.args[4]), _iy(c.args[5]),
                    ),
                ))
            elif c.cmd == "Z":
                seq.append(("Z", ()))
        if seq:
            paths_out.append(tuple(seq))
    return tuple(paths_out)


def draw_icon(
    slide,
    name: str,
    x_cm: float,
    y_cm: float,
    size_cm: float = 0.72,
    color: str = "1E6FD9",
    stroke_pt: float = 1.75,
    variant: str = "outline",
    gradient: bool = True,
):
    """
    Draw any bundled Tabler icon as a SINGLE 100% native editable DrawingML `<a:custGeom>` vector shape.
    Default to the logo gradient. Use gradient=False for contrast on a colored background.
    """
    svg_path = resolve_icon_path(name, variant=variant)
    is_filled = variant == "filled" and svg_path.parent.name == "tabler-filled"
    subpaths = _load_icon_paths(str(svg_path))

    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(size_cm), Cm(size_cm))
    sh.name = f"Icon:{svg_path.stem}"
    cx_emu = max(1, int(sh.width))
    cy_emu = max(1, int(sh.height))
    spPr = sh._element.spPr

    prst = spPr.find(qn("a:prstGeom"))
    cust = etree.Element(qn("a:custGeom"))
    for tag in ("a:avLst", "a:gdLst", "a:ahLst", "a:cxnLst"):
        etree.SubElement(cust, qn(tag))
    rect = etree.SubElement(cust, qn("a:rect"))
    rect.set("l", "l"); rect.set("t", "t"); rect.set("r", "r"); rect.set("b", "b")
    path_lst = etree.SubElement(cust, qn("a:pathLst"))

    def _sx(v: int) -> str:
        return str(int(round(v * cx_emu / COORD_MAX)))

    def _sy(v: int) -> str:
        return str(int(round(v * cy_emu / COORD_MAX)))

    for seq in subpaths:
        p_el = etree.SubElement(path_lst, qn("a:path"))
        p_el.set("w", str(cx_emu))
        p_el.set("h", str(cy_emu))
        if not is_filled:
            p_el.set("fill", "none")
        for cmd, args in seq:
            if cmd == "M":
                m = etree.SubElement(p_el, qn("a:moveTo"))
                pt = etree.SubElement(m, qn("a:pt")); pt.set("x", _sx(args[0])); pt.set("y", _sy(args[1]))
            elif cmd == "L":
                ln = etree.SubElement(p_el, qn("a:lnTo"))
                pt = etree.SubElement(ln, qn("a:pt")); pt.set("x", _sx(args[0])); pt.set("y", _sy(args[1]))
            elif cmd == "C":
                cb = etree.SubElement(p_el, qn("a:cubicBezTo"))
                for j in (0, 2, 4):
                    pt = etree.SubElement(cb, qn("a:pt")); pt.set("x", _sx(args[j])); pt.set("y", _sy(args[j + 1]))
            elif cmd == "Z":
                etree.SubElement(p_el, qn("a:close"))

    if prst is not None:
        spPr.replace(prst, cust)
    else:
        spPr.append(cust)

    style = sh._element.find(qn("p:style"))
    if style is not None:
        sh._element.remove(style)

    hex_c = color.lstrip("#").upper()
    gradient = gradient and hex_c != "FFFFFF"
    if is_filled:
        if gradient:
            sh.fill.gradient()
            gf = spPr.find(qn("a:gradFill"))
            gf.clear()
            gs_lst = etree.SubElement(gf, qn("a:gsLst"))
            for pos, hc in YMATE_GRAD_STOPS:
                gs = etree.SubElement(gs_lst, qn("a:gs")); gs.set("pos", str(pos))
                etree.SubElement(gs, qn("a:srgbClr")).set("val", hc)
            lin = etree.SubElement(gf, qn("a:lin")); lin.set("ang", "2700000"); lin.set("scaled", "0")
        else:
            sh.fill.solid()
            sh.fill.fore_color.rgb = _rgb(hex_c)
        sh.line.fill.background()
    else:
        sh.fill.background()
        sh.line.width = Pt(stroke_pt)
        ln_el = sh.line._get_or_add_ln()
        ln_el.set("cap", "rnd")
        if gradient:
            for old in list(ln_el):
                if old.tag in (qn("a:solidFill"), qn("a:noFill"), qn("a:gradFill")):
                    ln_el.remove(old)
            gf = etree.Element(qn("a:gradFill"))
            gs_lst = etree.SubElement(gf, qn("a:gsLst"))
            for pos, hc in YMATE_GRAD_STOPS:
                gs = etree.SubElement(gs_lst, qn("a:gs")); gs.set("pos", str(pos))
                etree.SubElement(gs, qn("a:srgbClr")).set("val", hc)
            lin = etree.SubElement(gf, qn("a:lin")); lin.set("ang", "2700000"); lin.set("scaled", "0")
            ln_el.insert(0, gf)
        else:
            sh.line.color.rgb = _rgb(hex_c)
        if ln_el.find(qn("a:round")) is None:
            etree.SubElement(ln_el, qn("a:round"))

    return sh


def draw_icon_badge(
    slide,
    name: str,
    cx_cm: float,
    cy_cm: float,
    badge_cm: float = 1.12,
    icon_ratio: float = 0.56,
    bg: str = "EEF5FE",
    border: str | None = "D6E6FC",
    border_pt: float = 0.85,
    color: str = "1E6FD9",
    stroke_pt: float = 1.80,
    shape: str = "circle",
    variant: str = "outline",
    gradient_icon: bool = True,
    gradient_bg: bool = False,
    gradient_ring: bool = False,
):
    """
    Draw a luminous spatial-AI icon medallion (circle or subtle architectural square) centered at (cx_cm, cy_cm)
    with a native editable vector icon centered inside.
    Supports:
      - `gradient_bg=True`: soft luminous Cyan->Blue->Violet frosted fill (echoing VI Page 02 translucent prisms)
      - `gradient_ring=True`: crisp Cyan->Blue->Violet spectrum outline ring
    """
    from native_ymate_brand import _set_linear_gradient, _set_soft_glow, _set_stroke

    mso = MSO_SHAPE.OVAL if shape == "circle" else MSO_SHAPE.ROUNDED_RECTANGLE
    bx = cx_cm - badge_cm / 2.0
    by = cy_cm - badge_cm / 2.0
    bg_sh = slide.shapes.add_shape(mso, Cm(bx), Cm(by), Cm(badge_cm), Cm(badge_cm))
    bg_sh.name = f"IconBadge:{name}"
    if shape != "circle":
        bg_sh.adjustments[0] = 0.20
    style = bg_sh._element.find(qn("p:style"))
    if style is not None:
        bg_sh._element.remove(style)

    spPr = bg_sh._element.spPr
    if gradient_bg:
        _set_linear_gradient(spPr, ((0.0, "1FD3DE"), (0.52, "4EA8F6"), (1.0, "8B67F6")), angle_deg=45.0, alpha=1.0)
        _set_stroke(spPr, None)
        _set_soft_glow(spPr, color="6A8EF8", blur_pt=8.0, alpha=0.28)
        icon_col = "FFFFFF"
    else:
        bg_sh.fill.solid()
        bg_sh.fill.fore_color.rgb = _rgb(bg)
        if gradient_ring:
            _set_stroke(spPr, None, width_pt=max(1.15, border_pt), alpha=0.85, gradient=True, angle_deg=45.0)
        elif border:
            bg_sh.line.color.rgb = _rgb(border)
            bg_sh.line.width = Pt(border_pt)
        else:
            bg_sh.line.fill.background()
        icon_col = color

    ic_sz = badge_cm * icon_ratio
    ic_sh = draw_icon(
        slide, name,
        x_cm=cx_cm - ic_sz / 2.0,
        y_cm=cy_cm - ic_sz / 2.0,
        size_cm=ic_sz,
        color=icon_col,
        stroke_pt=stroke_pt,
        variant=variant,
        gradient=(gradient_icon and not gradient_bg),
    )
    return bg_sh, ic_sh


def draw_icon_heading(
    slide,
    name: str,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    title: str,
    font_pt: float = 15.0,
    color: str = "2F3135",
    icon_color: str = "1E6FD9",
    icon_cm: float = 0.70,
    badge_bg: str | None = "EEF5FE",
    badge_border: str | None = None,
    stroke_pt: float = 1.80,
    gap_cm: float = 0.34,
    chevron_cue: bool = False,
    gradient_icon: bool = True,
    gradient_badge: bool = False,
    gradient_ring: bool = False,
):
    """
    Signature YMATE frameless section heading: crisp native vector icon (raw, frosted gradient-ring,
    or luminous Cyan->Blue->Violet gradient medallion) + bold title (+ optional mini '>' brand cue)
    with generous breathing clearance between chevron, badge, and title text.
    """
    has_badge = bool(badge_bg or gradient_badge)
    b_sz = max(icon_cm * 1.46, 0.98) if has_badge else icon_cm
    row_h = max(b_sz + 0.08, (font_pt / 72.0) * 2.54 * 1.52)
    cy = y_cm + row_h / 2.0
    cur_x = x_cm

    if chevron_cue:
        from native_ymate_brand import CHEVRON_ASPECT, draw_ymate_chevron

        ch_h = icon_cm * 0.64
        draw_ymate_chevron(slide, cur_x, cy - ch_h / 2.0, ch_h, style="gradient", angle_deg=90.0, name="YMATE:HeadingCue")
        cur_x += ch_h * CHEVRON_ASPECT + 0.22

    if has_badge:
        draw_icon_badge(
            slide, name, cur_x + b_sz / 2.0, cy,
            badge_cm=b_sz, icon_ratio=0.55, bg=badge_bg or "EEF5FE", border=badge_border,
            color=icon_color, stroke_pt=stroke_pt, gradient_icon=gradient_icon,
            gradient_bg=gradient_badge, gradient_ring=gradient_ring,
        )
        text_x = cur_x + b_sz + gap_cm
    else:
        draw_icon(
            slide, name, cur_x, cy - icon_cm / 2.0,
            size_cm=icon_cm, color=icon_color, stroke_pt=stroke_pt, gradient=gradient_icon,
        )
        text_x = cur_x + icon_cm + gap_cm

    tb = slide.shapes.add_textbox(Cm(text_x), Cm(y_cm), Cm(max(1.0, w_cm - (text_x - x_cm))), Cm(row_h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Cm(0.02)
    tf.margin_top = tf.margin_bottom = Cm(0.02)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.line_spacing = 1.18
    r = p.add_run()
    r.text = title
    r.font.size = Pt(font_pt)
    r.font.bold = True
    r.font.color.rgb = _rgb(color)
    r.font.name = "PingFang SC"
    rPr = r._r.get_or_add_rPr()
    rPr.set("lang", "zh-CN")
    for tag, face in (("a:latin", "Inter"), ("a:ea", "PingFang SC"), ("a:cs", "Inter")):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", face)
    return tb


def draw_icon_margin_rail(
    slide,
    items: list[tuple[str, str]],
    x_cm: float,
    y_top_cm: float,
    y_bot_cm: float,
    *,
    focus_idx: int = 0,
    badge_cm: float = 0.96,
    label_side: str = "right",
    rail_line: bool = True,
    y_centers: list[float] | None = None,
    label_gap_cm: float = 0.32,
):
    """
    Draw a clean peripheral vertical icon guide rail (e.g. along the left or right margin of a slide)
    with a crisp gradient connecting spine and native vector icons to anchor content blocks cleanly
    without boxing everything into dense web cards.
    `items`: list of (icon_alias, short_label).
    `y_centers`: optional explicit vertical center list (cm) to snap icons cleanly to table/section rows.
    """
    n = len(items)
    if n < 2:
        raise ValueError("draw_icon_margin_rail requires at least 2 items.")
    cx = x_cm + badge_cm / 2.0
    if y_centers is not None and len(y_centers) == n:
        centers = list(y_centers)
    else:
        step = (y_bot_cm - y_top_cm) / (n - 1)
        centers = [y_top_cm + i * step for i in range(n)]
    y_first, y_last = centers[0], centers[-1]
    created = []

    if rail_line:
        from native_ymate_brand import _set_linear_gradient

        ln_sh = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Cm(cx - 0.02), Cm(y_first + badge_cm / 2.0),
            Cm(0.04), Cm(max(0.2, y_last - y_first - badge_cm)),
        )
        ln_sh.name = "YMATE:IconRailSpine"
        style = ln_sh._element.find(qn("p:style"))
        if style is not None:
            ln_sh._element.remove(style)
        _set_linear_gradient(ln_sh._element.spPr, ((0.0, "1FD3DE"), (0.52, "4EA8F6"), (1.0, "8B67F6")), angle_deg=90.0, alpha=0.55)
        ln_sh.line.fill.background()
        created.append(ln_sh)

    rail_cols = ["0EA5B7", "1E6FD9", "4EA8F6", "6941E0", "8B67F6"]
    for i, (ic_name, label) in enumerate(items):
        cy = centers[i]
        is_focus = (i == focus_idx)
        bg, ic = draw_icon_badge(
            slide, ic_name, cx, cy,
            badge_cm=badge_cm,
            bg="FFFFFF",
            border="DCE3F0",
            border_pt=0.9,
            color=rail_cols[i % len(rail_cols)],
            gradient_bg=is_focus,
            gradient_ring=(not is_focus),
        )
        created.extend([bg, ic])
        if label:
            lx = (cx + badge_cm / 2.0 + label_gap_cm) if label_side == "right" else (cx - badge_cm / 2.0 - label_gap_cm - 2.40)
            tb = slide.shapes.add_textbox(Cm(lx), Cm(cy - 0.34), Cm(2.4), Cm(0.68))
            tf = tb.text_frame; tf.clear(); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if label_side == "right" else PP_ALIGN.RIGHT
            r = p.add_run()
            r.text = label
            r.font.size = Pt(11.8)
            r.font.bold = is_focus
            r.font.color.rgb = _rgb("2F3135" if is_focus else "5A6373")
            r.font.name = "PingFang SC"
            rPr = r._r.get_or_add_rPr()
            for tag, face in (("a:latin", "Inter"), ("a:ea", "PingFang SC"), ("a:cs", "Inter")):
                el = rPr.find(qn(tag))
                if el is None:
                    el = etree.SubElement(rPr, qn(tag))
                el.set("typeface", face)
            created.append(tb)
    return created


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Search bundled Tabler icons for Hunter YMATE Slide Layout.")
    ap.add_argument("query", nargs="?", default="", help="Substring to search (empty lists aliases)")
    args = ap.parse_args()
    if not args.query:
        for k, v in sorted(YMATE_ICON_ALIASES.items()):
            print(f"  {k:<18} -> {v}")
    else:
        for stem in search_icons(args.query):
            print(f"  {stem}")
