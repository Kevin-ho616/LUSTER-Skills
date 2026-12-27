#!/usr/bin/env python3
"""
native_ymate_brand.py — 100% Native Editable PowerPoint Spatial-AI Brand Engine for YMATE (元客视界).

Built directly from YMATE's official .ai logo geometry and 2026 VI Guidelines:
  - Exact right-pointing 'A' ('>' chevron, 15:26 ratio, vertical left cuts, crisp inner vertex,
    smooth cubic-Bezier rounded right apex)
  - Exact upright 'A' ('^' apex, 22.53:13.93 golden proportion, horizontal bottom cuts, rounded top apex)
  - Luminous multi-stop brand spectrum: Cyan (#1FD3DE) -> Electric Blue (#4EA8F6) -> Radiant Violet (#8B67F6)
  - Native OOXML soft blue-violet AI aura/glow (`<a:outerShdw>`), translucent 3D spatial orbs,
    and razor-thin orbital arcs with glowing celestial node dots.
  - All `<a:custGeom>` paths use exact shape EMU coordinates (w=cx, h=cy) for 1:1 cross-platform
    rendering across Microsoft PowerPoint, Apple Keynote, and LibreOffice.

10 Native DrawingML Primitives:
  1. draw_ymate_chevron        — Precision '>' brand symbol (gradient / luminous / solid / outline / mist / dark)
  2. draw_ymate_a_apex         — Precision upright 'A' ('^') brand symbol (Cyan->Blue->Violet left-to-right)
  3. draw_ymate_accent_pill    — Signature tiny Cyan->Blue->Violet pill bar under titles & sections
  4. draw_cropped_supergraphic — Full-bleed cropped '>' hero + luminous aura + spatial orb + orbital arc
  5. draw_content_spatial_chrome — Signature VI 02-10 content-slide atmosphere (subtle upper-right orb/orbit
                                   + glowing bottom-right cropped '>' corner accent)
  6. draw_chevron_progression  — Directional '>>>' sequence (escalating opacity or Cyan->Blue->Violet sweep)
  7. draw_chevron_frame        — Architectural brand frame with clipped glowing right-edge '>' motif
  8. draw_chevron_pattern      — Subtle low-alpha diagonal-fading '>' repeating spatial texture
  9. draw_chevron_pointer      — Interactive frosted medallion + gradient '>' pointer
 10. draw_spatial_portal       — 3D perspective receding '>' light-field gateway + vanishing optical grid
 11. draw_chevron_step_ribbon  — Sculptural '>' notched step ribbon with luminous gradient focus & vector icons
"""

from __future__ import annotations

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

# Official YMATE 2026 VI Palette
YMATE_CHARCOAL = "2F3135"
YMATE_INK = "23262B"
YMATE_BODY = "4A5059"
YMATE_MUTED = "7A8290"
YMATE_WHITE = "FFFFFF"
YMATE_MIST = "F3F5F7"
YMATE_MIST_BLUE = "EEF5FE"
YMATE_MIST_CYAN = "E6FAFC"
YMATE_MIST_VIOLET = "F3EEFE"
YMATE_BORDER = "DCE3F0"

YMATE_CYAN = "1FD3DE"
YMATE_CYAN_DEEP = "0EA5B7"
YMATE_BLUE = "4EA8F6"
YMATE_BLUE_DEEP = "1E6FD9"     # High contrast (>= 4.9:1 on white)
YMATE_VIOLET = "8B67F6"
YMATE_VIOLET_DEEP = "6941E0"   # High contrast (>= 5.6:1 on white)

# Official 3-stop luminous spectrum: Cyan -> Electric Blue -> Radiant Violet
YMATE_GRADIENT = (
    (0.0, YMATE_CYAN),
    (0.52, YMATE_BLUE),
    (1.0, YMATE_VIOLET),
)

# Exact official '>' geometry normalized to 15000 x 26000
CHEVRON_W = 15000
CHEVRON_H = 26000
CHEVRON_ASPECT = CHEVRON_W / CHEVRON_H  # 0.576923

# Exact official upright 'A' ('^') geometry normalized to 26000 x 15000 (90 deg CCW of '>')
APEX_W = 26000
APEX_H = 15000
APEX_ASPECT = APEX_W / APEX_H  # 1.733333


def apply_logo_gradient(slide):
    """Style only the generated foreground. Preserve dark reading text and data-series identity."""
    from native_drawing import PALETTE
    accents = {tone[0] for tone in PALETTE.values()} | {YMATE_CYAN, YMATE_BLUE, YMATE_VIOLET, YMATE_VIOLET_DEEP}
    tints = {tone[2] for tone in PALETTE.values()} | {YMATE_MIST_CYAN, YMATE_MIST_BLUE, YMATE_MIST_VIOLET}
    faces = {tone[3] for tone in PALETTE.values()}
    bevels = {tone[4] for tone in PALETTE.values()}

    # Keep the legend and distinct category slices paired. Only the focus uses the signature.
    if slide._element.cSld.get("name") == "mix":
        accents = {YMATE_BLUE_DEEP}

    def style(root):
        for fill in root.xpath(".//a:solidFill|.//a:gradFill"):
            parent = fill.getparent()
            kind = etree.QName(parent).localname
            if kind not in ("spPr", "ln", "rPr", "tcPr"):
                continue
            colors = tuple(v.get("val") for v in fill.iter(qn("a:srgbClr")))
            if not colors:
                continue
            if colors in faces or (len(colors) == 1 and colors[0] in tints):
                opacity = .18 if kind == "tcPr" else .12
            elif colors in bevels or (len(colors) == 1 and colors[0] in accents):
                opacity = 1
            else:
                continue
            if fill.find(".//" + qn("a:alpha")) is not None:
                continue
            # Substitute the fill in place, preserving connector ends, transforms and run properties.
            fill.clear()
            fill.tag = qn("a:gradFill")
            stops = etree.SubElement(fill, qn("a:gsLst"))
            for pos, color in YMATE_GRADIENT:
                gs = etree.SubElement(stops, qn("a:gs"), pos=str(round(pos*100000)))
                rgb = etree.SubElement(gs, qn("a:srgbClr"), val=color)
                if opacity < 1:
                    etree.SubElement(rgb, qn("a:alpha"), val=str(round(opacity*100000)))
                if kind == "rPr":
                    # Same editable logo stops, darker on white to keep labels legible.
                    lum = "78000" if int(parent.get("sz", 0)) >= 2600 else "53000"
                    etree.SubElement(rgb, qn("a:lumMod"), val=lum)
            etree.SubElement(fill, qn("a:lin"), ang="0", scaled="1")

    style(slide._element)
    for shape in slide.shapes:
        if shape.has_chart and len(shape.chart.series) == 1:
            style(shape.chart._chartSpace)



def _rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _clear_style(sh):
    style = sh._element.find(qn("p:style"))
    if style is not None:
        sh._element.remove(style)


def _insert_fill(spPr, fill_el):
    for tag in ("a:noFill", "a:solidFill", "a:gradFill"):
        old = spPr.find(qn(tag))
        if old is not None:
            spPr.remove(old)
    # Strict OOXML spPr ordering: xfrm -> geom -> fill -> ln -> effectLst
    for anchor_tag in ("a:ln", "a:effectLst", "a:effectDag"):
        anchor = spPr.find(qn(anchor_tag))
        if anchor is not None:
            spPr.insert(list(spPr).index(anchor), fill_el)
            return
    spPr.append(fill_el)


def _set_solid_fill(spPr, hex_color: str, alpha: float = 1.0):
    sf = etree.Element(qn("a:solidFill"))
    clr = etree.SubElement(sf, qn("a:srgbClr"))
    clr.set("val", hex_color.lstrip("#").upper())
    if alpha < 0.999:
        al = etree.SubElement(clr, qn("a:alpha"))
        al.set("val", str(max(1000, min(100000, int(round(alpha * 100000))))))
    _insert_fill(spPr, sf)


def _set_linear_gradient(
    spPr,
    stops: tuple[tuple[float, str], ...] = YMATE_GRADIENT,
    angle_deg: float = 90.0,
    alpha: float = 1.0,
):
    """
    Set native OOXML multi-stop linear gradient.
    OOXML ang convention:
      - 0 deg   (0)       : Left -> Right  (Cyan left -> Blue mid -> Violet right)
      - 90 deg  (5400000) : Top  -> Bottom (Cyan top  -> Blue apex -> Violet bottom)
      - 45 deg  (2700000) : Top-Left -> Bottom-Right
    """
    gf = etree.Element(qn("a:gradFill"))
    gf.set("flip", "none")
    gf.set("rotWithShape", "1")
    gs_lst = etree.SubElement(gf, qn("a:gsLst"))
    for pos, hex_c in stops:
        gs = etree.SubElement(gs_lst, qn("a:gs"))
        gs.set("pos", str(max(0, min(100000, int(round(pos * 100000))))))
        clr = etree.SubElement(gs, qn("a:srgbClr"))
        clr.set("val", hex_c.lstrip("#").upper())
        if alpha < 0.999:
            al = etree.SubElement(clr, qn("a:alpha"))
            al.set("val", str(max(1000, min(100000, int(round(alpha * 100000))))))
    lin = etree.SubElement(gf, qn("a:lin"))
    lin.set("ang", str(int(round((angle_deg % 360.0) * 60000))))
    lin.set("scaled", "1")
    _insert_fill(spPr, gf)


def _set_radial_orb_fill(spPr, stops: list[tuple[float, str, float]], focus=(38, 32)):
    gf = etree.Element(qn("a:gradFill"))
    gf.set("rotWithShape", "1")
    gs_lst = etree.SubElement(gf, qn("a:gsLst"))
    for pos, hex_c, alpha in stops:
        gs = etree.SubElement(gs_lst, qn("a:gs"))
        gs.set("pos", str(max(0, min(100000, int(round(pos * 100000))))))
        clr = etree.SubElement(gs, qn("a:srgbClr"))
        clr.set("val", hex_c.lstrip("#").upper())
        al = etree.SubElement(clr, qn("a:alpha"))
        al.set("val", str(max(0, min(100000, int(round(alpha * 100000))))))
    path_el = etree.SubElement(gf, qn("a:path"))
    path_el.set("path", "circle")
    fx, fy = int(focus[0] * 1000), int(focus[1] * 1000)
    ftr = etree.SubElement(path_el, qn("a:fillToRect"))
    ftr.set("l", str(fx))
    ftr.set("t", str(fy))
    ftr.set("r", str(100000 - fx))
    ftr.set("b", str(100000 - fy))
    _insert_fill(spPr, gf)


def _set_stroke(
    spPr,
    color: str | None = None,
    width_pt: float = 1.0,
    alpha: float = 1.0,
    gradient: bool = False,
    angle_deg: float = 90.0,
):
    old_ln = spPr.find(qn("a:ln"))
    if old_ln is not None:
        spPr.remove(old_ln)
    ln = etree.Element(qn("a:ln"))
    if not color and not gradient:
        etree.SubElement(ln, qn("a:noFill"))
    else:
        ln.set("w", str(int(round(width_pt * 12700))))
        ln.set("cap", "rnd")
        if gradient:
            gf = etree.SubElement(ln, qn("a:gradFill"))
            gs_lst = etree.SubElement(gf, qn("a:gsLst"))
            for pos, hex_c in YMATE_GRADIENT:
                gs = etree.SubElement(gs_lst, qn("a:gs"))
                gs.set("pos", str(int(round(pos * 100000))))
                clr = etree.SubElement(gs, qn("a:srgbClr"))
                clr.set("val", hex_c)
                if alpha < 0.999:
                    al = etree.SubElement(clr, qn("a:alpha"))
                    al.set("val", str(max(1000, min(100000, int(round(alpha * 100000))))))
            lin = etree.SubElement(gf, qn("a:lin"))
            lin.set("ang", str(int(round((angle_deg % 360.0) * 60000))))
            lin.set("scaled", "1")
        else:
            sf = etree.SubElement(ln, qn("a:solidFill"))
            clr = etree.SubElement(sf, qn("a:srgbClr"))
            clr.set("val", color.lstrip("#").upper())
            if alpha < 0.999:
                al = etree.SubElement(clr, qn("a:alpha"))
                al.set("val", str(max(1000, min(100000, int(round(alpha * 100000))))))
        etree.SubElement(ln, qn("a:round"))

    eff = spPr.find(qn("a:effectLst"))
    if eff is not None:
        spPr.insert(list(spPr).index(eff), ln)
    else:
        spPr.append(ln)


def _set_soft_glow(spPr, color: str = "5E96F6", blur_pt: float = 22.0, alpha: float = 0.28):
    """Apply subtle futuristic AI outer aura using native OOXML `<a:outerShdw>` (dist=0 concentric halo)."""
    old_eff = spPr.find(qn("a:effectLst"))
    if old_eff is not None:
        spPr.remove(old_eff)
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    shdw = etree.SubElement(eff, qn("a:outerShdw"))
    shdw.set("blurRad", str(int(round(blur_pt * 12700))))
    shdw.set("dist", "0")
    shdw.set("dir", "0")
    shdw.set("algn", "ctr")
    shdw.set("rotWithShape", "0")
    clr = etree.SubElement(shdw, qn("a:srgbClr"))
    clr.set("val", color.lstrip("#").upper())
    al = etree.SubElement(clr, qn("a:alpha"))
    al.set("val", str(max(1000, min(100000, int(round(alpha * 100000))))))


def _set_font(run, size_pt: float, color: str, bold: bool = False, latin: str = "Inter", ea: str = "PingFang SC"):
    """
    Set crisp modern geometric sans-serif typography matching YMATE VI (Inter + PingFang SC / YaHei).
    Note: `PingFang SC` renders ultra-clean modern sans in macOS Keynote & PowerPoint; Windows PowerPoint
    falls back cleanly to `Microsoft YaHei` via theme/EA settings when PingFang is absent.
    """
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = _rgb(color)
    run.font.name = ea
    rPr = run._r.get_or_add_rPr()
    rPr.set("lang", "zh-CN")
    for tag, face in (("a:latin", latin), ("a:ea", ea), ("a:cs", latin)):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", face)


def _replace_with_chevron_custgeom(sh, mirror: bool = False, outline_only: bool = False):
    """Inject exact official YMATE right-pointing 'A' ('>') Bezier geometry in exact EMU coordinates."""
    cx = max(1, int(sh.width))
    cy = max(1, int(sh.height))
    spPr = sh._element.spPr
    prst = spPr.find(qn("a:prstGeom"))
    cust = etree.Element(qn("a:custGeom"))
    for tag in ("a:avLst", "a:gdLst", "a:ahLst", "a:cxnLst"):
        etree.SubElement(cust, qn(tag))
    rect = etree.SubElement(cust, qn("a:rect"))
    rect.set("l", "l"); rect.set("t", "t"); rect.set("r", "r"); rect.set("b", "b")
    path_lst = etree.SubElement(cust, qn("a:pathLst"))
    p_el = etree.SubElement(path_lst, qn("a:path"))
    p_el.set("w", str(cx))
    p_el.set("h", str(cy))
    if outline_only:
        p_el.set("fill", "none")

    def _pt(parent, nx: int, ny: int):
        vx = (CHEVRON_W - nx) if mirror else nx
        pt = etree.SubElement(parent, qn("a:pt"))
        pt.set("x", str(int(round(vx * cx / CHEVRON_W))))
        pt.set("y", str(int(round(ny * cy / CHEVRON_H))))

    m = etree.SubElement(p_el, qn("a:moveTo"))
    _pt(m, 0, 26000)
    for px, py in ((0, 21232), (10574, 13000), (0, 4768), (0, 0), (14118, 11130)):
        ln = etree.SubElement(p_el, qn("a:lnTo"))
        _pt(ln, px, py)
    cb = etree.SubElement(p_el, qn("a:cubicBezTo"))
    _pt(cb, 15294, 12062)
    _pt(cb, 15294, 13938)
    _pt(cb, 14118, 14870)
    ln_end = etree.SubElement(p_el, qn("a:lnTo"))
    _pt(ln_end, 0, 26000)
    etree.SubElement(p_el, qn("a:close"))

    if prst is not None:
        spPr.replace(prst, cust)
    else:
        spPr.insert(1, cust)


def _replace_with_apex_a_custgeom(sh, outline_only: bool = False):
    """Inject exact official YMATE upright 'A' ('^') Bezier geometry (90 deg CCW of '>') in exact EMUs."""
    cx = max(1, int(sh.width))
    cy = max(1, int(sh.height))
    spPr = sh._element.spPr
    prst = spPr.find(qn("a:prstGeom"))
    cust = etree.Element(qn("a:custGeom"))
    for tag in ("a:avLst", "a:gdLst", "a:ahLst", "a:cxnLst"):
        etree.SubElement(cust, qn(tag))
    rect = etree.SubElement(cust, qn("a:rect"))
    rect.set("l", "l"); rect.set("t", "t"); rect.set("r", "r"); rect.set("b", "b")
    path_lst = etree.SubElement(cust, qn("a:pathLst"))
    p_el = etree.SubElement(path_lst, qn("a:path"))
    p_el.set("w", str(cx))
    p_el.set("h", str(cy))
    if outline_only:
        p_el.set("fill", "none")

    # Transform (x_chev, y_chev) -> (x_apex = y_chev, y_apex = 15000 - x_chev)
    def _pt(parent, chev_x: int, chev_y: int):
        ax = chev_y
        ay = CHEVRON_W - chev_x
        pt = etree.SubElement(parent, qn("a:pt"))
        pt.set("x", str(int(round(ax * cx / APEX_W))))
        pt.set("y", str(int(round(ay * cy / APEX_H))))

    m = etree.SubElement(p_el, qn("a:moveTo"))
    _pt(m, 0, 0)
    for px, py in ((0, 4768), (10574, 13000), (0, 21232), (0, 26000), (14118, 14870)):
        ln = etree.SubElement(p_el, qn("a:lnTo"))
        _pt(ln, px, py)
    cb = etree.SubElement(p_el, qn("a:cubicBezTo"))
    _pt(cb, 15294, 13938)
    _pt(cb, 15294, 12062)
    _pt(cb, 14118, 11130)
    ln_end = etree.SubElement(p_el, qn("a:lnTo"))
    _pt(ln_end, 0, 0)
    etree.SubElement(p_el, qn("a:close"))

    if prst is not None:
        spPr.replace(prst, cust)
    else:
        spPr.insert(1, cust)


def draw_ymate_chevron(
    slide,
    x_cm: float,
    y_cm: float,
    h_cm: float,
    *,
    w_cm: float | None = None,
    style: str = "gradient",
    color: str | None = None,
    stroke_pt: float = 1.2,
    alpha: float = 1.0,
    angle_deg: float = 90.0,
    mirror: bool = False,
    glow: bool = False,
    glow_alpha: float = 0.28,
    name: str = "YMATE:Chevron",
):
    """
    1. Precision native '>' brand symbol (exact rotated 'A' geometry).
    Top arm = Cyan (#1FD3DE) -> Right apex = Blue (#4EA8F6) -> Bottom arm = Violet (#8B67F6).
    `style`: 'gradient' | 'solid' | 'outline' | 'outline_gradient' | 'mist' | 'dark'
    """
    cw = w_cm if w_cm is not None else h_cm * CHEVRON_ASPECT
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(cw), Cm(h_cm))
    sh.name = name
    _clear_style(sh)
    outline_only = style in ("outline", "outline_gradient")
    _replace_with_chevron_custgeom(sh, mirror=mirror, outline_only=outline_only)
    spPr = sh._element.spPr

    if style == "gradient":
        _set_linear_gradient(spPr, YMATE_GRADIENT, angle_deg=angle_deg, alpha=alpha)
        _set_stroke(spPr, None)
    elif style == "solid":
        _set_solid_fill(spPr, color or YMATE_BLUE, alpha=alpha)
        _set_stroke(spPr, None)
    elif style == "mist":
        _set_linear_gradient(spPr, YMATE_GRADIENT, angle_deg=angle_deg, alpha=min(alpha, 0.20))
        _set_stroke(spPr, None)
    elif style == "dark":
        _set_solid_fill(spPr, color or YMATE_CHARCOAL, alpha=alpha)
        _set_stroke(spPr, None)
    elif style == "outline":
        _insert_fill(spPr, etree.Element(qn("a:noFill")))
        _set_stroke(spPr, color or YMATE_BLUE, width_pt=stroke_pt, alpha=alpha, gradient=False)
    elif style == "outline_gradient":
        _insert_fill(spPr, etree.Element(qn("a:noFill")))
        _set_stroke(spPr, None, width_pt=stroke_pt, alpha=alpha, gradient=True, angle_deg=angle_deg)
    else:
        raise ValueError(f"Unknown chevron style: {style}")

    if glow:
        _set_soft_glow(spPr, color="6A8EF8", blur_pt=max(10.0, h_cm * 1.4), alpha=glow_alpha)

    return sh


def draw_ymate_a_apex(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    *,
    h_cm: float | None = None,
    style: str = "gradient",
    color: str | None = None,
    stroke_pt: float = 1.2,
    alpha: float = 1.0,
    glow: bool = False,
    name: str = "YMATE:ApexA",
):
    """
    2. Precision native upright 'A' ('^') brand symbol directly from YMATE wordmark.
    Left leg = Cyan (#1FD3DE) -> Top apex = Blue (#4EA8F6) -> Right leg = Violet (#8B67F6).
    Ideal for architecture crowns, growth elevation markers, value-house peaks, and hero crests.
    """
    ah = h_cm if h_cm is not None else w_cm / APEX_ASPECT
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(w_cm), Cm(ah))
    sh.name = name
    _clear_style(sh)
    outline_only = style in ("outline", "outline_gradient")
    _replace_with_apex_a_custgeom(sh, outline_only=outline_only)
    spPr = sh._element.spPr

    if style == "gradient":
        _set_linear_gradient(spPr, YMATE_GRADIENT, angle_deg=0.0, alpha=alpha)
        _set_stroke(spPr, None)
    elif style == "solid":
        _set_solid_fill(spPr, color or YMATE_BLUE, alpha=alpha)
        _set_stroke(spPr, None)
    elif style == "mist":
        _set_linear_gradient(spPr, YMATE_GRADIENT, angle_deg=0.0, alpha=min(alpha, 0.22))
        _set_stroke(spPr, None)
    elif style == "outline":
        _insert_fill(spPr, etree.Element(qn("a:noFill")))
        _set_stroke(spPr, color or YMATE_BLUE, width_pt=stroke_pt, alpha=alpha)
    elif style == "outline_gradient":
        _insert_fill(spPr, etree.Element(qn("a:noFill")))
        _set_stroke(spPr, None, width_pt=stroke_pt, alpha=alpha, gradient=True, angle_deg=0.0)
    else:
        raise ValueError(f"Unknown apex A style: {style}")

    if glow:
        _set_soft_glow(spPr, color="6A8EF8", blur_pt=max(8.0, w_cm * 1.3), alpha=0.28)
    return sh


def draw_ymate_accent_pill(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float = 1.25,
    h_cm: float = 0.11,
    angle_deg: float = 0.0,
    name: str = "YMATE:AccentPill",
):
    """3. Signature YMATE tiny Cyan->Blue->Violet pill bar (VI manual divider cue under headlines)."""
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(w_cm), Cm(h_cm))
    sh.name = name
    sh.adjustments[0] = 0.5
    _clear_style(sh)
    _set_linear_gradient(sh._element.spPr, YMATE_GRADIENT, angle_deg=angle_deg, alpha=1.0)
    _set_stroke(sh._element.spPr, None)
    return sh


def draw_spatial_orb(
    slide,
    cx_cm: float,
    cy_cm: float,
    diameter_cm: float,
    *,
    mode: str = "light",
    with_orbit: bool = True,
    orbit_scale: float = 1.26,
    node_angle_deg: float = 325.0,
):
    """Draw YMATE's dreamy translucent 3D iridescent Spatial Orb + thin orbital arc & glowing blue dot."""
    import math

    created = []
    r = diameter_cm / 2.0
    orb = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(cx_cm - r), Cm(cy_cm - r), Cm(diameter_cm), Cm(diameter_cm))
    orb.name = "YMATE:SpatialOrb"
    _clear_style(orb)
    if mode == "dark":
        _set_radial_orb_fill(
            orb._element.spPr,
            [(0.0, "1FD3DE", 0.18), (0.45, "4EA8F6", 0.14), (0.78, "8B67F6", 0.08), (1.0, "161820", 0.0)],
            focus=(35, 30),
        )
    else:
        _set_radial_orb_fill(
            orb._element.spPr,
            [(0.0, "E2F1FF", 0.72), (0.48, "DFD9FF", 0.44), (0.82, "EEF3FF", 0.16), (1.0, "FFFFFF", 0.0)],
            focus=(36, 30),
        )
    _set_stroke(orb._element.spPr, None)
    created.append(orb)

    if with_orbit:
        or_d = diameter_cm * orbit_scale
        or_r = or_d / 2.0
        ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(cx_cm - or_r), Cm(cy_cm - or_r), Cm(or_d), Cm(or_d))
        ring.name = "YMATE:OrbitRing"
        _clear_style(ring)
        _insert_fill(ring._element.spPr, etree.Element(qn("a:noFill")))
        _set_stroke(
            ring._element.spPr,
            "6EA8FA" if mode == "dark" else "A6C5F4",
            width_pt=0.7,
            alpha=0.38 if mode == "dark" else 0.55,
        )
        created.append(ring)

        rad = math.radians(node_angle_deg)
        nx = cx_cm + or_r * math.cos(rad)
        ny = cy_cm + or_r * math.sin(rad)
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(nx - 0.13), Cm(ny - 0.13), Cm(0.26), Cm(0.26))
        dot.name = "YMATE:OrbitNode"
        _clear_style(dot)
        _set_solid_fill(dot._element.spPr, YMATE_CYAN if mode == "dark" else YMATE_BLUE, alpha=0.92)
        _set_stroke(dot._element.spPr, None)
        _set_soft_glow(dot._element.spPr, color=YMATE_BLUE, blur_pt=6.0, alpha=0.45)
        created.append(dot)
    return created


def draw_cropped_supergraphic(
    slide,
    *,
    side: str = "right",
    mode: str = "light",
    with_orbits: bool = True,
    with_orb: bool = True,
    scale: float = 1.0,
):
    """
    4. Iconic YMATE Full-Bleed Cropped '>' Supergraphic matching VI Manual Page 01/10:
    Oversized Cyan->Blue->Violet '>' bleeding off top & bottom edges with luminous AI glow,
    outer concentric wireframe echo, translucent 3D spatial orb, and fine orbital ring + node dot.
    """
    created = []
    if with_orb:
        created.extend(
            draw_spatial_orb(
                slide,
                cx_cm=19.2 if side == "right" else 14.6,
                cy_cm=16.8,
                diameter_cm=13.8 * scale,
                mode=mode,
                with_orbit=with_orbits,
                orbit_scale=1.24,
                node_angle_deg=205.0 if side == "right" else 335.0,
            )
        )

    # Full-bleed cropped '>' spanning slightly past top (-1.6 cm) and bottom (+1.6 cm) edges
    ch_h = 22.2 * scale
    ch_w = ch_h * CHEVRON_ASPECT
    cx = (18.6 if side == "right" else 2.2)
    cy = (19.05 - ch_h) / 2.0

    # Outer crisp wireframe echo chevron
    echo = draw_ymate_chevron(
        slide, cx + (1.15 if side == "right" else -1.15), cy - 0.70, ch_h + 1.4,
        w_cm=(ch_h + 1.4) * CHEVRON_ASPECT,
        style="outline_gradient",
        stroke_pt=0.95,
        alpha=0.38 if mode == "dark" else 0.42,
        mirror=(side == "left"),
        name="YMATE:SupergraphicEcho",
    )
    created.append(echo)

    # Subtle inner geometric wireframe echo (echoing VI Page 01 fine line)
    inner_echo = draw_ymate_chevron(
        slide, cx - (1.85 if side == "right" else -1.85), cy + 0.65, ch_h - 1.3,
        w_cm=(ch_h - 1.3) * CHEVRON_ASPECT,
        style="outline",
        color="5A96F5" if mode == "dark" else "C0D6F8",
        stroke_pt=0.65,
        alpha=0.28 if mode == "dark" else 0.48,
        mirror=(side == "left"),
        name="YMATE:SupergraphicInnerEcho",
    )
    created.append(inner_echo)

    # Main luminous full-bleed Cyan -> Blue -> Violet '>' hero with soft AI glow
    hero = draw_ymate_chevron(
        slide, cx, cy, ch_h,
        w_cm=ch_w,
        style="gradient",
        alpha=0.98,
        angle_deg=90.0,
        mirror=(side == "left"),
        glow=True,
        glow_alpha=0.34 if mode == "dark" else 0.26,
        name="YMATE:SupergraphicHero",
    )
    created.append(hero)
    return created


def draw_content_spatial_chrome(slide, *, include_orb: bool = False):
    """
    5. Optional Spatial-AI Accent Chrome (off by default on standard content master):
       Standard inner content slides keep a 100% pure optical-white canvas with NO background orb,
       orbit ring, or floating dot so they adapt cleanly to tables, charts, photos, and any layout.
       Pass `include_orb=True` only on sparse brand-hero slides that explicitly want a soft orb backdrop.
    """
    if not include_orb:
        return []
    return draw_spatial_orb(
        slide,
        cx_cm=24.8,
        cy_cm=7.0,
        diameter_cm=11.0,
        mode="light",
        with_orbit=True,
        orbit_scale=1.30,
        node_angle_deg=332.0,
    )


def draw_chevron_progression(
    slide,
    x_cm: float,
    y_cm: float,
    h_cm: float = 1.05,
    *,
    count: int = 3,
    spacing_ratio: float = 0.72,
    mode: str = "fade",
    mirror: bool = False,
):
    """
    6. Directional '>>>' progression sequence (VI 04-03 Directional Device).
    `mode`:
      - 'fade': escalating opacity Cyan->Blue->Violet gradient chevrons (0.18 -> 0.48 -> 1.0)
      - 'spectrum': solid Cyan -> Electric Blue -> Radiant Violet transition
    """
    count = max(2, min(6, count))
    cw = h_cm * CHEVRON_ASPECT
    step = cw * spacing_ratio
    shapes = []
    spectrum = [YMATE_CYAN, YMATE_BLUE, YMATE_VIOLET]
    for i in range(count):
        t = i / max(1, count - 1)
        px = x_cm + i * step
        if mode == "spectrum":
            col = spectrum[min(len(spectrum) - 1, int(round(t * (len(spectrum) - 1))))]
            sh = draw_ymate_chevron(
                slide, px, y_cm, h_cm, style="solid", color=col,
                alpha=0.38 + 0.62 * t, mirror=mirror, glow=(i == count - 1), glow_alpha=0.22,
                name=f"YMATE:Prog{i+1}",
            )
        else:
            alpha = 0.16 + 0.84 * (t ** 1.35)
            sh = draw_ymate_chevron(
                slide, px, y_cm, h_cm, style="gradient",
                alpha=alpha, angle_deg=90.0, mirror=mirror,
                glow=(i == count - 1), glow_alpha=0.20,
                name=f"YMATE:Prog{i+1}",
            )
        shapes.append(sh)
    return shapes


def draw_chevron_frame(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    h_cm: float,
    *,
    bg: str = YMATE_WHITE,
    border: str = YMATE_BORDER,
    accent_alpha: float = 0.94,
    accent_style: str = "gradient",
    mode: str = "light",
    name: str = "YMATE:ChevronFrame",
):
    """
    7. Signature YMATE Architectural Container (VI 04-04 Frame / Container):
    Crisp hairline frame with luminous Cyan->Blue->Violet '>' motif flush inside right edge.
    """
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(w_cm), Cm(h_cm))
    box.name = name
    box.adjustments[0] = 0.04
    _clear_style(box)
    fill_col = "25282F" if mode == "dark" else bg
    edge_col = "3C4250" if mode == "dark" else border
    _set_solid_fill(box._element.spPr, fill_col, alpha=0.96 if mode == "light" else 1.0)
    _set_stroke(box._element.spPr, edge_col, width_pt=0.85, alpha=1.0)

    pad = min(0.24, h_cm * 0.08)
    ch_h = max(0.8, h_cm - pad * 2.0)
    ch_w = min(ch_h * CHEVRON_ASPECT, w_cm * 0.28)
    ch_x = x_cm + w_cm - ch_w - pad * 0.85
    ch_y = y_cm + (h_cm - ch_h) / 2.0
    ch = draw_ymate_chevron(
        slide, ch_x, ch_y, ch_h, w_cm=ch_w,
        style=accent_style, alpha=accent_alpha, angle_deg=90.0,
        glow=True, glow_alpha=0.22, name=f"{name}:Accent",
    )
    return box, ch


def draw_chevron_pattern(
    slide,
    x_cm: float,
    y_cm: float,
    *,
    rows: int = 3,
    cols: int = 4,
    unit_h_cm: float = 1.05,
    gap_x_cm: float = 0.28,
    gap_y_cm: float = 0.22,
    alpha: float = 0.30,
):
    """8. Subtle diagonal-fading repeating Cyan->Blue->Violet '>' pattern (VI 04-02)."""
    unit_w = unit_h_cm * CHEVRON_ASPECT
    created = []
    for r in range(rows):
        for c in range(cols):
            t = (r + c) / max(1, (rows + cols - 2))
            a = alpha * (0.38 + 0.62 * t)
            px = x_cm + c * (unit_w + gap_x_cm)
            py = y_cm + r * (unit_h_cm + gap_y_cm)
            sh = draw_ymate_chevron(
                slide, px, py, unit_h_cm, style="gradient", alpha=a, angle_deg=90.0,
                name=f"YMATE:Pattern_{r}_{c}",
            )
            created.append(sh)
    return created


def draw_chevron_pointer(
    slide,
    x_cm: float,
    y_cm: float,
    h_cm: float = 0.55,
    *,
    variant: str = "solid",
    halo_bg: str = YMATE_WHITE,
    halo_border: str | None = "C6DCFA",
    name: str = "YMATE:Pointer",
):
    """9. Interactive frosted circular medallion + glowing Cyan->Blue->Violet '>' pointer (VI 04-05)."""
    if variant == "circle":
        d = max(h_cm * 1.98, 1.00)
        bg = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x_cm), Cm(y_cm), Cm(d), Cm(d))
        bg.name = f"{name}:Halo"
        _clear_style(bg)
        _set_solid_fill(bg._element.spPr, halo_bg, alpha=1.0)
        _set_stroke(bg._element.spPr, halo_border, width_pt=0.85 if halo_border else 0.0, gradient=(halo_border is None))
        _set_soft_glow(bg._element.spPr, color="7A9AF8", blur_pt=12.0, alpha=0.22)
        cw = h_cm * CHEVRON_ASPECT
        ch = draw_ymate_chevron(
            slide,
            x_cm + (d - cw) / 2.0 + cw * 0.05,
            y_cm + (d - h_cm) / 2.0,
            h_cm,
            style="gradient",
            angle_deg=90.0,
            name=name,
        )
        return bg, ch
    return draw_ymate_chevron(slide, x_cm, y_cm, h_cm, style="gradient", angle_deg=90.0, name=name)


def draw_spatial_portal(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    h_cm: float,
    *,
    depth_layers: int = 4,
    mode: str = "light",
):
    """10. 3D Perspective Spatial Gateway (VI 04-06) of receding luminous '>' portals & vanishing optical grid."""
    created = []
    vanish_x = x_cm + w_cm * 0.34
    vanish_y = y_cm + h_cm * 0.50
    line_col = "5698F8" if mode == "dark" else "B2CCF6"

    corners = [
        (x_cm, y_cm + h_cm),
        (x_cm + w_cm * 0.32, y_cm + h_cm),
        (x_cm + w_cm * 0.68, y_cm + h_cm),
        (x_cm + w_cm, y_cm + h_cm),
        (x_cm, y_cm),
        (x_cm + w_cm, y_cm),
    ]
    for idx, (cx, cy) in enumerate(corners):
        lx0 = min(cx, vanish_x)
        ly0 = min(cy, vanish_y)
        lw = max(0.05, abs(cx - vanish_x))
        lh = max(0.05, abs(cy - vanish_y))
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(lx0), Cm(ly0), Cm(lw), Cm(lh))
        sh.name = f"YMATE:SpatialRay{idx+1}"
        _clear_style(sh)
        spPr = sh._element.spPr
        prst = spPr.find(qn("a:prstGeom"))
        cust = etree.Element(qn("a:custGeom"))
        for tag in ("a:avLst", "a:gdLst", "a:ahLst", "a:cxnLst"):
            etree.SubElement(cust, qn(tag))
        rect = etree.SubElement(cust, qn("a:rect"))
        rect.set("l", "l"); rect.set("t", "t"); rect.set("r", "r"); rect.set("b", "b")
        pl = etree.SubElement(cust, qn("a:pathLst"))
        rcx = max(1, int(sh.width))
        rcy = max(1, int(sh.height))
        p = etree.SubElement(pl, qn("a:path"))
        p.set("w", str(rcx)); p.set("h", str(rcy)); p.set("fill", "none")
        sx = 0 if cx <= vanish_x else rcx
        sy = 0 if cy <= vanish_y else rcy
        ex = rcx - sx
        ey = rcy - sy
        m = etree.SubElement(p, qn("a:moveTo"))
        pt1 = etree.SubElement(m, qn("a:pt")); pt1.set("x", str(sx)); pt1.set("y", str(sy))
        ln = etree.SubElement(p, qn("a:lnTo"))
        pt2 = etree.SubElement(ln, qn("a:pt")); pt2.set("x", str(ex)); pt2.set("y", str(ey))
        if prst is not None:
            spPr.replace(prst, cust)
        _insert_fill(spPr, etree.Element(qn("a:noFill")))
        _set_stroke(spPr, line_col, width_pt=0.70, alpha=0.40 if mode == "dark" else 0.50)
        created.append(sh)

    for i in range(depth_layers):
        t = (i + 1) / depth_layers
        lh = h_cm * (0.34 + 0.62 * t)
        lw = lh * CHEVRON_ASPECT
        px = x_cm + w_cm * (0.28 + 0.40 * t) - lw * 0.5
        py = y_cm + (h_cm - lh) / 2.0
        is_front = (i == depth_layers - 1)
        sh = draw_ymate_chevron(
            slide, px, py, lh, w_cm=lw,
            style="gradient" if is_front else "outline_gradient",
            stroke_pt=1.5 if i == depth_layers - 2 else 0.95,
            alpha=0.95 if is_front else (0.30 + 0.48 * t),
            angle_deg=90.0,
            glow=is_front,
            glow_alpha=0.32 if mode == "dark" else 0.22,
            name=f"YMATE:SpatialPortal{i+1}",
        )
        created.append(sh)
    return created


def draw_chevron_step_ribbon(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    h_cm: float,
    steps: list[tuple[str, str]],
    *,
    focus_idx: int = 0,
    icon_names: list[str] | None = None,
    gap_cm: float = 0.22,
):
    """11. Sculptural '>' notched step ribbon with luminous Cyan->Blue->Violet focus & native vector icons."""
    from native_icons import draw_icon

    n = len(steps)
    if n < 2 or n > 6:
        raise ValueError("draw_chevron_step_ribbon supports 2..6 steps.")
    step_w = (w_cm - gap_cm * (n - 1)) / n
    bevel = min(0.64, step_w * 0.11, h_cm * 0.23)
    created = []
    icon_palette = [YMATE_CYAN_DEEP, YMATE_BLUE_DEEP, YMATE_VIOLET_DEEP, YMATE_BLUE_DEEP, YMATE_CYAN_DEEP, YMATE_VIOLET_DEEP]

    for i, (title, desc) in enumerate(steps):
        sx = x_cm + i * (step_w + gap_cm)
        is_focus = (i == focus_idx)

        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(sx), Cm(y_cm), Cm(step_w), Cm(h_cm))
        sh.name = f"YMATE:StepRibbon{i+1}"
        _clear_style(sh)
        spPr = sh._element.spPr
        prst = spPr.find(qn("a:prstGeom"))
        cust = etree.Element(qn("a:custGeom"))
        for tag in ("a:avLst", "a:gdLst", "a:ahLst", "a:cxnLst"):
            etree.SubElement(cust, qn(tag))
        rect = etree.SubElement(cust, qn("a:rect"))
        rect.set("l", "l"); rect.set("t", "t"); rect.set("r", "r"); rect.set("b", "b")
        pl = etree.SubElement(cust, qn("a:pathLst"))
        p_el = etree.SubElement(pl, qn("a:path"))
        W = max(1, int(sh.width))
        H = max(1, int(sh.height))
        B = int(round((bevel / step_w) * W))
        p_el.set("w", str(W)); p_el.set("h", str(H))
        pts = [(0, 0), (W - B, 0), (W, H // 2), (W - B, H), (0, H), (B if i > 0 else 0, H // 2)]
        m = etree.SubElement(p_el, qn("a:moveTo"))
        pt0 = etree.SubElement(m, qn("a:pt")); pt0.set("x", str(pts[0][0])); pt0.set("y", str(pts[0][1]))
        for px, py in pts[1:]:
            ln = etree.SubElement(p_el, qn("a:lnTo"))
            pt = etree.SubElement(ln, qn("a:pt")); pt.set("x", str(px)); pt.set("y", str(py))
        etree.SubElement(p_el, qn("a:close"))
        if prst is not None:
            spPr.replace(prst, cust)

        if is_focus:
            _set_linear_gradient(spPr, YMATE_GRADIENT, angle_deg=20.0, alpha=1.0)
            _set_stroke(spPr, None)
            _set_soft_glow(spPr, color="6A8EF8", blur_pt=14.0, alpha=0.26)
        else:
            _set_solid_fill(spPr, "F6F8FC" if i % 2 == 0 else "FFFFFF", alpha=0.96)
            _set_stroke(spPr, YMATE_BORDER, width_pt=0.85)
        created.append(sh)

        inset_l = (bevel + 0.36) if i > 0 else 0.46
        inset_r = bevel + 0.32
        inner_w = max(1.2, step_w - inset_l - inset_r)

        cur_y = y_cm + 0.42
        if icon_names and i < len(icon_names) and icon_names[i]:
            ic_sz = 0.62
            ic = draw_icon(
                slide, icon_names[i], sx + inset_l, cur_y, size_cm=ic_sz,
                color=YMATE_WHITE if is_focus else icon_palette[i % len(icon_palette)],
                stroke_pt=1.85,
            )
            created.append(ic)
            ntb = slide.shapes.add_textbox(Cm(sx + inset_l + ic_sz + 0.30), Cm(cur_y), Cm(1.2), Cm(ic_sz))
            ntb.name = f"YMATE:StepNum{i+1}"
            ntf = ntb.text_frame; ntf.clear(); ntf.vertical_anchor = MSO_ANCHOR.MIDDLE
            ntf.margin_left = ntf.margin_right = ntf.margin_top = ntf.margin_bottom = 0
            nr = ntf.paragraphs[0].add_run()
            nr.text = f"{i+1:02d}"
            _set_font(nr, 12.0, YMATE_WHITE if is_focus else YMATE_MUTED, bold=True)
            created.append(ntb)
            cur_y += ic_sz + 0.38

        tb = slide.shapes.add_textbox(Cm(sx + inset_l), Cm(cur_y), Cm(inner_w), Cm(max(1.2, y_cm + h_cm - cur_y - 0.36)))
        tb.name = f"YMATE:StepText{i+1}"
        tf = tb.text_frame; tf.clear(); tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Cm(0.02); tf.margin_top = tf.margin_bottom = Cm(0.02)

        p1 = tf.paragraphs[0]; p1.alignment = PP_ALIGN.LEFT; p1.space_after = Pt(8); p1.line_spacing = 1.28
        r1 = p1.add_run(); r1.text = title
        _set_font(r1, 14.2, YMATE_WHITE if is_focus else YMATE_CHARCOAL, bold=True)

        if desc:
            p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.LEFT; p2.line_spacing = 1.48
            r2 = p2.add_run(); r2.text = desc
            _set_font(r2, 11.8, "F2F7FF" if is_focus else YMATE_BODY, bold=False)
        created.append(tb)

    return created


if __name__ == "__main__":
    print("YMATE Spatial-AI Brand Symbol Engine ready — 11 native DrawingML '>' & 'A' extensions.")
