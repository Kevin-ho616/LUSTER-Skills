#!/usr/bin/env python3
"""
layout_audit.py — Hunter YMATE Slide Layout 终稿前真机字宽、舒适行距、元素呼吸间距、品牌净空与去 HTML 网页感强制质检门禁
(Draft -> Audit & Visual Polish -> Final).

使用本机 Microsoft PowerPoint 原版微软雅黑 / 苹方字体文件精确度量每一页「标准内容页-带标题」在真实放映态下的
字宽、折行行数、真实底边、图标/分割线净空与模块留白，自动拦截：
  E01: 违规在页眉紧贴处塞入杂乱小字导语，或在正文最下方（页脚上方）塞入来源/口径底注小字
  E02: 文本框真实渲染区域重叠或紧挨（上下间距 < 0.30 cm 或同行左右间距 < 0.25 cm）
  E03: 文字真实折行后溢出所属容器底边/右边，或距容器上下边缘内边距过窄（< 0.30 cm）
  E04: 相邻模块之间、或上方容器与下方分节标题之间外部间距过紧（< 0.38 cm）
  E05: 多行正文行距过密（line_spacing < 1.40，推荐 1.45–1.55）或多段内容段后距过窄（space_after < 6.0 pt）
  E06: 折行后行首出现禁则标点（，。、；：！？）》」”%）或段尾出现单字/标点孤行
  E07: 内页主标题折成 2 行或侵入右上角元客视界（YMATE）官方标识净空区（x > 29.40 cm）
  E08: 正文对象侵入底部母版页脚呼吸净空区（y > 17.40 cm）
  E09: HTML/网页仪表盘卡片堆砌（单页过多圆角描边卡片、网页套娃容器或满屏细彩条装饰卡）
  E10: 单页过度拥挤或小字墙（非表格页正文超量或过多 < 10.5 pt 密排正文，缺乏 PPT 留白呼吸感）
  E11: 多模块正文缺少清晰焦点（大字、原生图形、图标或图表等）
  E12: 图标/圆章（IconBadge:* / Icon:*）与周边文字重叠或紧贴（上下 < 0.26 cm 或左右 < 0.24 cm）
  E13: 细分割线与相邻文字过近造成挤压（横线上下 < 0.22–0.24 cm 或竖线左右 < 0.30 cm）
  E14: 正文文字超出页面右侧呼吸边距（右端 > 32.60 cm）
"""

import argparse
import json
import os
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

EMU_PER_CM = 360000.0
EMU_PER_PT = 12700.0
PT_SCALE = 10  # Measure at 10x pt size in Pillow for sub-pixel accuracy

YAHEI_REG_PATHS = [
    "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/msyh.ttc",
    "/Library/Fonts/Microsoft/Microsoft YaHei.ttf",
    "/System/Library/Fonts/PingFang.ttc",
]
YAHEI_BOLD_PATHS = [
    "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/msyhbd.ttc",
    "/Library/Fonts/Microsoft/Microsoft YaHei Bold.ttf",
    "/System/Library/Fonts/PingFang.ttc",
]

LEADING_FORBIDDEN_PUNCT = set("，。、；：！？）》」』】”’%‰°")


@lru_cache(maxsize=64)
def get_font(size_pt: float, bold: bool = False):
    px_size = max(10, int(round(size_pt * PT_SCALE)))
    candidates = YAHEI_BOLD_PATHS if bold else YAHEI_REG_PATHS
    for p in candidates:
        if os.path.exists(p):
            try:
                idx = 1 if (bold and p.endswith("PingFang.ttc")) else 0
                return ImageFont.truetype(p, px_size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(p, px_size)
                except Exception:
                    pass
    return ImageFont.load_default()


def char_width_pt(ch: str, size_pt: float, bold: bool = False) -> float:
    font = get_font(round(size_pt, 1), bold)
    try:
        return (font.getlength(ch) / PT_SCALE) * 1.035
    except Exception:
        ea = unicodedata.east_asian_width(ch)
        return size_pt * (1.04 if ea in ("W", "F") else 0.58)


def line_box_height_pt(size_pt: float, bold: bool = False) -> float:
    font = get_font(round(size_pt, 1), bold)
    try:
        asc, desc = font.getmetrics()
        return max(size_pt * 1.28, (asc + desc) / PT_SCALE)
    except Exception:
        return size_pt * 1.32


def simulate_paragraph_wrap(text: str, avail_width_pt: float, size_pt: float, bold: bool = False) -> list[str]:
    if not text:
        return [""]
    avail_width_pt = max(size_pt * 1.2, avail_width_pt)
    out_lines = []
    for raw_seg in text.split("\n"):
        if not raw_seg:
            out_lines.append("")
            continue
        tokens = []
        buf = ""
        for ch in raw_seg:
            if ch.isascii() and (ch.isalnum() or ch in "._-+/%"):
                buf += ch
            else:
                if buf:
                    tokens.append(buf)
                    buf = ""
                tokens.append(ch)
        if buf:
            tokens.append(buf)

        cur = ""
        cur_w = 0.0
        for tok in tokens:
            tw = sum(char_width_pt(c, size_pt, bold) for c in tok)
            if cur and (cur_w + tw > avail_width_pt):
                out_lines.append(cur)
                cur = tok.lstrip(" ")
                cur_w = sum(char_width_pt(c, size_pt, bold) for c in cur)
            else:
                cur += tok
                cur_w += tw
        if cur or not out_lines:
            out_lines.append(cur)
    return out_lines


def get_para_font_info(para, default_pt=14.0):
    sizes = []
    bolds = []
    for r in para.runs:
        if r.text:
            sz = r.font.size.pt if r.font.size is not None else default_pt
            sizes.append(sz)
            bolds.append(bool(r.font.bold))
    if not sizes:
        return default_pt, False
    return max(sizes), any(bolds)


def measure_text_frame(tf, box_w_emu: int, default_pt: float = 14.0):
    ml = (tf.margin_left or 0) / EMU_PER_PT
    mr = (tf.margin_right or 0) / EMU_PER_PT
    mt = (tf.margin_top or 0) / EMU_PER_PT
    mb = (tf.margin_bottom or 0) / EMU_PER_PT
    avail_w_pt = max(12.0, (box_w_emu / EMU_PER_PT) - ml - mr)
    word_wrap = tf.word_wrap is not False

    total_h_pt = mt + mb
    max_line_w_pt = 0.0
    paras_info = []
    multiline_spacings = []
    para_spaces_after = []

    non_empty_paras = [p for p in tf.paragraphs if p.text.strip()]
    for idx, p in enumerate(tf.paragraphs):
        txt = p.text
        sz, bld = get_para_font_info(p, default_pt)
        lh_base = line_box_height_pt(sz, bld)
        ls = p.line_spacing if isinstance(p.line_spacing, (int, float)) else 1.15
        ls_factor = (float(ls) / max(sz, 1.0)) if ls > 10 else float(ls)

        if word_wrap and txt.strip():
            w_lines = simulate_paragraph_wrap(txt, avail_w_pt, sz, bld)
        else:
            w_lines = txt.split("\n")

        for wl in w_lines:
            lw = sum(char_width_pt(c, sz, bld) for c in wl)
            max_line_w_pt = max(max_line_w_pt, lw + ml + mr)

        n_lines = max(1, len(w_lines))
        para_h_pt = lh_base * (1.0 + (n_lines - 1) * ls_factor)
        sb = p.space_before.pt if p.space_before is not None else 0.0
        sa = p.space_after.pt if p.space_after is not None else 0.0
        total_h_pt += sb + para_h_pt + (sa if idx < len(tf.paragraphs) - 1 else 0.0)

        if txt.strip():
            if n_lines >= 2 and sz <= 14.8:
                multiline_spacings.append(ls_factor)
            if len(non_empty_paras) >= 2 and idx < len(tf.paragraphs) - 1:
                para_spaces_after.append(sa)
            paras_info.append({
                "text": txt,
                "size_pt": sz,
                "bold": bld,
                "lines": w_lines,
                "line_spacing": ls_factor,
                "space_after": sa,
            })

    total_h_cm = (total_h_pt * EMU_PER_PT) / EMU_PER_CM
    max_w_cm = (max_line_w_pt * EMU_PER_PT) / EMU_PER_CM
    min_ls = min(multiline_spacings) if multiline_spacings else None
    min_sa = min(para_spaces_after) if para_spaces_after else None
    return total_h_cm, max_w_cm, paras_info, min_ls, min_sa


def _iter_positioned_shapes(shapes, tx=0.0, ty=0.0, sx=1.0, sy=1.0):
    """Map nested group translations and scaling to slide EMUs. Rotation needs visual review."""
    for sh in shapes:
        x = tx + (sh.left or 0) * sx
        y = ty + (sh.top or 0) * sy
        w = (sh.width or 0) * sx
        h = (sh.height or 0) * sy
        if sh.shape_type != MSO_SHAPE_TYPE.GROUP:
            yield sh, x, y, w, h
            continue
        xf = sh._element.xfrm
        if xf is None:
            yield from _iter_positioned_shapes(sh.shapes, tx, ty, sx, sy)
            continue
        # chOff and chExt describe the original child coordinate system.
        child_sx = w / xf.chExt.cx if xf.chExt is not None and xf.chExt.cx else sx
        child_sy = h / xf.chExt.cy if xf.chExt is not None and xf.chExt.cy else sy
        if xf.chOff is not None:
            x -= xf.chOff.x * child_sx
            y -= xf.chOff.y * child_sy
        yield from _iter_positioned_shapes(sh.shapes, x, y, child_sx, child_sy)


def _is_icon_shape(sh) -> bool:
    nm = (sh.name or "").strip()
    return nm.startswith("Icon:") or nm.startswith("IconBadge:")


def _is_ymate_brand_shape(sh) -> bool:
    nm = (sh.name or "").strip()
    return nm.startswith("YMATE:") and not nm.startswith("YMATE:StepText")


def _is_round_rect(sh) -> bool:
    spPr = sh._element.find(qn("p:spPr"))
    if spPr is None:
        return False
    prst = spPr.find(qn("a:prstGeom"))
    return prst is not None and prst.get("prst") == "roundRect"


def _has_visible_border(sh) -> bool:
    spPr = sh._element.find(qn("p:spPr"))
    if spPr is None:
        return False
    ln = spPr.find(qn("a:ln"))
    return ln is not None and ln.find(qn("a:noFill")) is None


def is_filled_card(sh, w_cm: float, h_cm: float) -> bool:
    """True if shape is a non-textbox, non-icon, non-decorative-brand container."""
    if sh.is_placeholder or sh.has_table or sh.has_chart or _is_icon_shape(sh):
        return False
    nm = (sh.name or "").strip()
    if nm.startswith("YMATE:") and "Frame" not in nm:
        return False
    if sh.shape_type in (MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.GROUP):
        return False
    if w_cm < 1.8 or h_cm < 1.05:
        return False
    cNvSpPr = sh._element.find(".//" + qn("p:cNvSpPr"))
    if cNvSpPr is not None and cNvSpPr.get("txBox") == "1":
        spPr = sh._element.find(qn("p:spPr"))
        if spPr is not None and spPr.find(qn("a:noFill")) is not None and spPr.find(qn("a:ln")) is None:
            return False
    spPr = sh._element.find(qn("p:spPr"))
    if spPr is None:
        return False
    has_fill = spPr.find(qn("a:solidFill")) is not None or spPr.find(qn("a:gradFill")) is not None
    # A curved contour without straight sides is not a rectangular text container.
    if spPr.xpath("./a:custGeom/a:pathLst/a:path/a:cubicBezTo") and not spPr.xpath("./a:custGeom/a:pathLst/a:path/a:lnTo"):
        return False
    if spPr.find(qn("a:custGeom")) is not None and not has_fill:
        return False
    return has_fill or _has_visible_border(sh)


def audit_presentation(
    pptx_path: Path,
    check_anti_html: bool = True,
    return_metrics: bool = False,
):
    prs = Presentation(str(pptx_path))
    issues = []
    slide_metrics = []

    def flag(slide_no: int, code: str, severity: str, shape_name: str, detail: str):
        issues.append({
            "slide": slide_no,
            "code": code,
            "severity": severity,
            "shape": shape_name,
            "detail": detail,
        })

    for s_idx, slide in enumerate(prs.slides, 1):
        lname = slide.slide_layout.name
        if lname != "标准内容页-带标题":
            continue

        cards = []
        text_items = []
        icon_badges = []
        raw_icons = []
        h_rules = []
        v_rules = []
        has_chart_or_table = False
        has_picture = False
        icon_count = 0
        has_focal_type = False
        has_diagram = False
        bordered_round_cards = []
        css_accent_bars = 0
        total_body_chars = 0
        tiny_body_frames = 0
        slide_min_ls = None
        slide_min_sa = None
        slide_min_tgap = None
        slide_min_igap = None

        for sh, x_emu, y_emu, w_emu, h_emu in _iter_positioned_shapes(slide.shapes):
            x_cm = x_emu / EMU_PER_CM
            y_cm = y_emu / EMU_PER_CM
            w_cm = w_emu / EMU_PER_CM
            h_cm = h_emu / EMU_PER_CM
            nm = (sh.name or "").strip()

            # Check before skipping icon and brand shapes, including grouped artwork.
            if not sh.is_placeholder and (y_cm + h_cm > 17.42):
                flag(s_idx, "E08_FOOTER_INTRUSION", "error", sh.name,
                     f"对象底边到达 {y_cm + h_cm:.2f} cm，侵入底部母版页脚净空区（上限 17.40 cm）。")

            if _is_icon_shape(sh):
                rec = {"name": nm, "x0": x_cm, "y0": y_cm, "x1": x_cm + w_cm, "y1": y_cm + h_cm, "w": w_cm, "h": h_cm}
                if nm.startswith("IconBadge:"):
                    icon_badges.append(rec)
                elif nm.startswith("Icon:"):
                    icon_count += 1
                    raw_icons.append(rec)
                continue

            # Track structural horizontal / vertical divider rules before skipping YMATE:* brand chrome
            is_h_rule = (h_cm <= 0.09 and w_cm >= 3.0 and "Pill" not in nm and "WeekGrid" not in nm)
            is_v_rule = (w_cm <= 0.09 and h_cm >= 2.5 and "WeekGrid" not in nm and "IconRailSpine" not in nm)
            if is_h_rule:
                h_rules.append({
                    "name": nm or "HorizontalRule",
                    "x0": x_cm, "y0": y_cm, "x1": x_cm + w_cm, "y1": y_cm + h_cm,
                    "is_header_underline": any(k in nm for k in ("Head", "TopGrad", "Header")),
                })
            elif is_v_rule:
                v_rules.append({
                    "name": nm or "VerticalRule",
                    "x0": x_cm, "y0": y_cm, "x1": x_cm + w_cm, "y1": y_cm + h_cm,
                })

            if _is_ymate_brand_shape(sh) and "Frame" not in nm:
                has_diagram |= min(w_cm, h_cm) >= 1.5
                if "Apex" in nm:
                    raw_icons.append({
                        "name": nm,
                        "x0": x_cm, "y0": y_cm, "x1": x_cm + w_cm, "y1": y_cm + h_cm,
                        "w": w_cm, "h": h_cm,
                    })
                continue

            spPr = sh._element.find(qn("p:spPr"))
            if spPr is not None and min(w_cm, h_cm) >= 1.5:
                has_diagram |= bool(spPr.xpath("./a:custGeom|./a:prstGeom[not(@prst='rect' or @prst='roundRect')]"))

            # Detect CSS-style thin border-left / border-top accent bars (0.06..0.16 cm thin stripes)
            if not sh.is_placeholder and not sh.has_table and not sh.has_chart and sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                if (0.05 <= w_cm <= 0.16 and h_cm >= 1.20) or (0.05 <= h_cm <= 0.15 and w_cm >= 3.0):
                    css_accent_bars += 1

            # Check Title Placeholder (E07)
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                t_txt = sh.text.strip()
                if t_txt:
                    _, max_tw_cm, p_info, _, _ = measure_text_frame(sh.text_frame, int(w_emu), default_pt=26.0)
                    total_title_lines = sum(len(p["lines"]) for p in p_info)
                    if total_title_lines >= 2 or "\n" in t_txt:
                        flag(s_idx, "E07_TITLE_WRAP", "error", sh.name,
                             f"内页主标题折成了 {total_title_lines} 行（'{t_txt[:26]}…'），须精简为单行标题。")
                    if x_cm + max_tw_cm > 29.40:
                        flag(s_idx, "E07_LOGO_INTRUSION", "error", sh.name,
                             f"主标题右端延伸至 {x_cm + max_tw_cm:.2f} cm，侵入右上角元客视界（YMATE）标识净空区（上限 29.40 cm）。")
                continue

            if sh.has_chart or sh.has_table:
                has_chart_or_table = True
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                has_picture = True

            if is_filled_card(sh, w_cm, h_cm):
                card_rec = {
                    "name": sh.name,
                    "x0": x_cm, "y0": y_cm, "x1": x_cm + w_cm, "y1": y_cm + h_cm,
                    "w": w_cm, "h": h_cm, "area": w_cm * h_cm, "shape": sh,
                    "is_round": _is_round_rect(sh),
                    "has_border": _has_visible_border(sh),
                }
                cards.append(card_rec)
                if card_rec["is_round"] and card_rec["has_border"]:
                    bordered_round_cards.append(card_rec)

            # Audit Table cells
            if sh.has_table:
                tbl = sh.table
                col_scale = w_emu / sh.width if sh.width else 1.0
                col_widths = [int(c.width * col_scale) for c in tbl.columns]
                for r_i, row in enumerate(tbl.rows):
                    for c_i, cell in enumerate(row.cells):
                        ct = cell.text.strip()
                        if not ct:
                            continue
                        _, _, cp_info, _, _ = measure_text_frame(cell.text_frame, col_widths[c_i], default_pt=12.0)
                        for pi in cp_info:
                            lns = pi["lines"]
                            if len(lns) >= 2:
                                for ln_s in lns[1:]:
                                    if ln_s and ln_s[0] in LEADING_FORBIDDEN_PUNCT:
                                        flag(s_idx, "E06_BAD_PUNCT_WRAP", "error", f"{sh.name}[R{r_i+1}C{c_i+1}]",
                                             f"表格单元格折行后行首出现标点 '{ln_s[0]}': '{ln_s[:16]}'")
                                tail = lns[-1].strip()
                                if len(tail) == 1 and tail in LEADING_FORBIDDEN_PUNCT:
                                    flag(s_idx, "E06_ORPHAN_WRAP", "error", f"{sh.name}[R{r_i+1}C{c_i+1}]",
                                         f"表格单元格末尾标点 '{tail}' 单独掉行: '{pi['text'][:22]}…'")
                continue

            if not getattr(sh, "has_text_frame", False) or not sh.text.strip():
                continue

            th_cm, tw_cm, p_info, min_ls, min_sa = measure_text_frame(sh.text_frame, int(w_emu))
            anchor = sh.text_frame.vertical_anchor
            if str(anchor).endswith("MIDDLE (3)") or "MIDDLE" in str(anchor):
                eff_y0 = y_cm + max(0.0, (h_cm - th_cm) / 2.0)
            elif str(anchor).endswith("BOTTOM (4)") or "BOTTOM" in str(anchor):
                eff_y0 = y_cm + max(0.0, h_cm - th_cm)
            else:
                eff_y0 = y_cm
            eff_y1 = eff_y0 + th_cm

            # Compute horizontal effective alignment bounds for accurate spacing measurement
            first_align = sh.text_frame.paragraphs[0].alignment
            align_str = str(first_align)
            eff_w = min(w_cm, tw_cm)
            if "CENTER" in align_str:
                eff_x0 = x_cm + max(0.0, (w_cm - eff_w) / 2.0)
            elif "RIGHT" in align_str:
                eff_x0 = x_cm + max(0.0, w_cm - eff_w)
            else:
                eff_x0 = x_cm
            eff_x1 = eff_x0 + eff_w

            if min_ls is not None:
                slide_min_ls = min_ls if slide_min_ls is None else min(slide_min_ls, min_ls)
            if min_sa is not None:
                slide_min_sa = min_sa if slide_min_sa is None else min(slide_min_sa, min_sa)

            clean_txt = "".join(ch for ch in sh.text if not ch.isspace())
            total_body_chars += len(clean_txt)
            body_sizes = [p["size_pt"] for p in p_info if not p["bold"] and len(p["text"].strip()) >= 12]
            if body_sizes and min(body_sizes) < 10.5:
                tiny_body_frames += 1

            # E01: Cramped under-title subtitle strip or bottom footnote clutter
            max_sz = max((p["size_pt"] for p in p_info), default=14.0)
            has_focal_type |= max_sz >= 30
            if 1.92 <= y_cm <= 2.48 and w_cm >= 15.0 and max_sz <= 14.5 and "返回总览" not in sh.text:
                flag(s_idx, "E01_FORBIDDEN_SUBTITLE", "error", sh.name,
                     f"检测到紧贴标题下方的紧凑导语小字（y={y_cm:.2f} cm, '{sh.text.strip()[:26]}…'），按规范须移除或上移释放留白。")
            if y_cm >= 16.95 and w_cm >= 14.0 and max_sz <= 12.5:
                flag(s_idx, "E01_FORBIDDEN_FOOTNOTE", "error", sh.name,
                     f"检测到页面最下方底注小字（y={y_cm:.2f} cm, '{sh.text.strip()[:26]}…'），按规范须移入讲者备注。")

            # E05: Comfortable YMATE VI Line Spacing & Paragraph Spacing
            if min_ls is not None and min_ls < 1.40:
                flag(s_idx, "E05_LINE_SPACING_CRAMPED", "error", sh.name,
                     f"多行正文行距仅 {min_ls:.2f}（要求 >= 1.40，推荐 1.45–1.55，贴合元客视界 VI 舒适呼吸感）。")
            if min_sa is not None and min_sa < 6.0:
                flag(s_idx, "E05_PARA_SPACING_CRAMPED", "error", sh.name,
                     f"多段内容段后距仅 {min_sa:.1f} pt（要求 >= 6.0 pt，推荐 8–11 pt，避免标题与正文粘连）。")

            # E06: Orphan char & leading punctuation wrap
            for pi in p_info:
                lns = [l for l in pi["lines"] if l != ""]
                if len(lns) >= 2:
                    for ln_s in lns[1:]:
                        if ln_s[0] in LEADING_FORBIDDEN_PUNCT:
                            flag(s_idx, "E06_BAD_PUNCT_WRAP", "error", sh.name,
                                 f"折行后行首出现禁则标点 '{ln_s[0]}': '{ln_s[:18]}'")
                    tail = lns[-1].strip()
                    if len(tail) == 1 or (len(tail) == 2 and tail[-1] in "。！？」）”"):
                        if "\n" not in pi["text"]:
                            flag(s_idx, "E06_ORPHAN_WRAP", "error", sh.name,
                                 f"段落自动折行后末尾出现孤字/孤标点 '{tail}': '{pi['text'][:24]}…'")

            if eff_y1 > 17.40:
                flag(s_idx, "E08_FOOTER_INTRUSION", "error", sh.name,
                     f"文字真实渲染底边达 {eff_y1:.2f} cm，侵入页脚上方净空区。")

            # E14: Right margin breathing clearance (symmetric 1.40 cm margin -> max x <= 32.60 cm)
            if eff_x1 > 32.60:
                flag(s_idx, "E14_RIGHT_MARGIN_INTRUSION", "error", sh.name,
                     f"右侧文字延伸至 {eff_x1:.2f} cm，侵入右侧页边距净空区（上限 32.60 cm），请缩窄宽度保留对称呼吸留白。")

            text_items.append({
                "name": sh.name,
                "text": sh.text.strip().replace("\n", " / "),
                "x0": eff_x0, "y0": eff_y0, "x1": eff_x1, "y1": eff_y1,
                "box_x0": x_cm, "box_w": w_cm, "box_h": h_cm, "tw": tw_cm, "th": th_cm,
                "max_sz": max_sz, "shape": sh,
            })

        # E02: Textbox-to-Textbox Vertical & Horizontal Crowding / Collision
        n_t = len(text_items)
        for i in range(n_t):
            a = text_items[i]
            for j in range(i + 1, n_t):
                b = text_items[j]
                ox = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
                oy = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
                if ox > 0.25:
                    upper, lower = (a, b) if a["y0"] <= b["y0"] else (b, a)
                    gap_y = lower["y0"] - upper["y1"]
                    if gap_y < 1.50:
                        slide_min_tgap = gap_y if slide_min_tgap is None else min(slide_min_tgap, gap_y)
                    if gap_y < 0.28:
                        flag(s_idx, "E02_TEXT_COLLISION", "error", f"{upper['name']} <-> {lower['name']}",
                             f"上下文字紧挨或重叠（真实间距 {gap_y:.2f} cm < 0.28 cm，推荐 >= 0.38 cm）：'{upper['text'][:14]}' 与 '{lower['text'][:14]}'")
                elif oy > 0.25:
                    # Side-by-side textboxes (skip tiny axis ticks like W1..W12)
                    if (a["box_w"] < 1.55 and len(a["text"]) <= 4) and (b["box_w"] < 1.55 and len(b["text"]) <= 4):
                        continue
                    left_t, right_t = (a, b) if a["x0"] <= b["x0"] else (b, a)
                    gap_x = right_t["x0"] - left_t["x1"]
                    if gap_x < 0.22:
                        flag(s_idx, "E02_TEXT_HORIZONTAL_CROWDED", "error", f"{left_t['name']} <-> {right_t['name']}",
                             f"左右并排文字间距过窄（{gap_x:.2f} cm < 0.22 cm，推荐 >= 0.35 cm）：'{left_t['text'][:12]}' 与 '{right_t['text'][:12]}'")

        # E12: Icon / IconBadge Proximity & Collision vs Text
        # Deduplicate raw icons that sit inside an IconBadge so we measure against the outer badge ring
        standalone_icons = []
        for ic in raw_icons:
            inside_badge = any(
                b["x0"] - 0.05 <= ic["x0"] and ic["x1"] <= b["x1"] + 0.05
                and b["y0"] - 0.05 <= ic["y0"] and ic["y1"] <= b["y1"] + 0.05
                for b in icon_badges
            )
            if not inside_badge:
                standalone_icons.append(ic)
        icon_anchors = icon_badges + standalone_icons

        for ic in icon_anchors:
            for ti in text_items:
                ox = min(ic["x1"], ti["x1"]) - max(ic["x0"], ti["x0"])
                oy = min(ic["y1"], ti["y1"]) - max(ic["y0"], ti["y0"])
                if ox > 0.02 and oy > 0.02:
                    flag(s_idx, "E12_ICON_TEXT_OVERLAP", "error", f"{ic['name']} <-> {ti['name']}",
                         f"图标/圆章与文字 '{ti['text'][:16]}' 发生重叠，须拉开净空。")
                    slide_min_igap = -0.1
                elif ox > 0.18:
                    v_gap = max(ti["y0"] - ic["y1"], ic["y0"] - ti["y1"])
                    if v_gap < 1.20:
                        slide_min_igap = v_gap if slide_min_igap is None else min(slide_min_igap, v_gap)
                    if v_gap < 0.26:
                        flag(s_idx, "E12_ICON_TEXT_CROWDED", "error", f"{ic['name']} <-> {ti['name']}",
                             f"图标/圆章与上下文字 '{ti['text'][:16]}' 垂直间距仅 {v_gap:.2f} cm（要求 >= 0.26 cm，推荐 0.35–0.45 cm）。")
                elif oy > 0.18:
                    h_gap = max(ti["x0"] - ic["x1"], ic["x0"] - ti["x1"])
                    if h_gap < 1.20:
                        slide_min_igap = h_gap if slide_min_igap is None else min(slide_min_igap, h_gap)
                    if h_gap < 0.22:
                        flag(s_idx, "E12_ICON_TEXT_CROWDED", "error", f"{ic['name']} <-> {ti['name']}",
                             f"图标/圆章与左右文字 '{ti['text'][:16]}' 水平间距仅 {h_gap:.2f} cm（要求 >= 0.22 cm，推荐 0.30–0.38 cm）。")

        # E13: Divider Rule Breathing Clearance vs Text
        for rl in h_rules:
            for ti in text_items:
                ox = min(rl["x1"], ti["x1"]) - max(rl["x0"], ti["x0"])
                if ox <= 0.35:
                    continue
                if rl["y0"] >= ti["y1"] - 0.05:
                    g_abv = rl["y0"] - ti["y1"]
                    min_req = 0.12 if rl["is_header_underline"] else 0.22
                    if g_abv < min_req:
                        flag(s_idx, "E13_RULE_CROWDED", "error", f"{ti['name']} / {rl['name']}",
                             f"分割线上方文字 '{ti['text'][:16]}' 距细线仅 {g_abv:.2f} cm（要求 >= {min_req:.2f} cm）。")
                elif ti["y0"] >= rl["y1"] - 0.05:
                    g_blw = ti["y0"] - rl["y1"]
                    if g_blw < 0.24:
                        flag(s_idx, "E13_RULE_CROWDED", "error", f"{rl['name']} / {ti['name']}",
                             f"分割线下方文字 '{ti['text'][:16]}' 距细线仅 {g_blw:.2f} cm（要求 >= 0.24 cm，推荐 0.32–0.45 cm）。")
        for rl in v_rules:
            for ti in text_items:
                oy = min(rl["y1"], ti["y1"]) - max(rl["y0"], ti["y0"])
                if oy <= 0.35:
                    continue
                g_h = max(ti["x0"] - rl["x1"], rl["x0"] - ti["x1"])
                if g_h < 0.28:
                    flag(s_idx, "E13_VRULE_CROWDED", "error", f"{rl['name']} / {ti['name']}",
                         f"竖向分割线距文字 '{ti['text'][:16]}' 仅 {g_h:.2f} cm（要求 >= 0.28 cm）。")

        # E03: Text vs Enclosing Card Container Padding & Overflow
        for ti in text_items:
            cx_mid = (ti["box_x0"] + ti["box_x0"] + ti["box_w"]) / 2.0
            cy_top = ti["y0"] + 0.12
            enclosing = [
                c for c in cards
                if c["shape"] != ti["shape"]
                and (c["x0"] - 0.08 <= ti["box_x0"] <= c["x1"])
                and (c["x0"] <= cx_mid <= c["x1"] + 0.08)
                and (c["y0"] - 0.08 <= cy_top <= c["y1"] + 0.05)
            ]
            if not enclosing:
                continue
            card = min(enclosing, key=lambda c: c["area"])
            if card["h"] <= 1.35:
                if ti["y1"] > card["y1"] + 0.06:
                    flag(s_idx, "E03_BADGE_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                         f"胶囊内文字底边 {ti['y1']:.2f} cm 超出胶囊底边 {card['y1']:.2f} cm。")
                continue
            top_pad = ti["y0"] - card["y0"]
            bot_pad = card["y1"] - ti["y1"]
            if top_pad < 0.28:
                flag(s_idx, "E03_CARD_TOP_CRAMPED", "error", f"{ti['name']} in {card['name']}",
                     f"文字距容器顶边仅 {top_pad:.2f} cm（要求 >= 0.28 cm，推荐 0.38–0.50 cm）：'{ti['text'][:18]}'")
            if bot_pad < 0.28:
                flag(s_idx, "E03_CARD_BOTTOM_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                     f"文字距容器底边仅 {bot_pad:.2f} cm（< 0.28 cm，存在贴底或溢框）：'{ti['text'][:18]}'")
            if ti["tw"] > ti["box_w"] + 0.15 and (ti["box_x0"] + ti["tw"] > card["x1"] - 0.12):
                flag(s_idx, "E03_CARD_RIGHT_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                     f"单行文字宽 {ti['tw']:.2f} cm 超出容器右边界（'{ti['text'][:18]}'）。")

        # E04: Card-to-Card & Card-to-External-Heading Cramped Spacing
        leaf_cards = []
        nested_round_wrappers = 0
        for c in cards:
            inner_children = [
                other for other in cards
                if other != c and c["x0"] <= other["x0"] + 0.05 and other["x1"] <= c["x1"] + 0.05
                and c["y0"] <= other["y0"] + 0.05 and other["y1"] <= c["y1"] + 0.05
                and c["area"] > other["area"] * 1.35
            ]
            if inner_children:
                if c["is_round"] and c["has_border"] and sum(1 for ch in inner_children if ch["is_round"] and ch["has_border"]) >= 2:
                    nested_round_wrappers += 1
            elif c["h"] >= 1.35:
                leaf_cards.append(c)

        for i in range(len(leaf_cards)):
            ca = leaf_cards[i]
            for j in range(i + 1, len(leaf_cards)):
                cb = leaf_cards[j]
                ox = min(ca["x1"], cb["x1"]) - max(ca["x0"], cb["x0"])
                if ox > 0.50:
                    up, lo = (ca, cb) if ca["y0"] <= cb["y0"] else (cb, ca)
                    v_gap = lo["y0"] - up["y1"]
                    if 0.02 < v_gap < 0.36:
                        flag(s_idx, "E04_CARD_GAP_TIGHT", "error", f"{up['name']} / {lo['name']}",
                             f"上下相邻容器间距仅 {v_gap:.2f} cm（要求 >= 0.36 cm，推荐 0.45–0.65 cm）。")

            for ti in text_items:
                ox = min(ca["x1"], ti["x1"]) - max(ca["x0"], ti["x0"])
                if ox > 0.50 and ti["y0"] >= ca["y1"] - 0.05:
                    v_gap = ti["y0"] - ca["y1"]
                    if v_gap < 0.36:
                        flag(s_idx, "E04_HEADING_BELOW_CARD_TIGHT", "error", f"{ca['name']} -> {ti['name']}",
                             f"容器下方标题 '{ti['text'][:14]}' 距上方容器底边仅 {v_gap:.2f} cm（要求 >= 0.36 cm）。")

        # ------------------------------------------------------------------
        # Anti-HTML / Native PPT Aesthetics Gates (E09, E10, E11)
        # ------------------------------------------------------------------
        if check_anti_html:
            if nested_round_wrappers >= 1:
                flag(s_idx, "E09_WEB_CARD_NESTING", "error", f"Slide {s_idx:02d}",
                     f"检测到 {nested_round_wrappers} 处“圆角外框套圆角描边内卡”网页仪表盘套娃结构，请拆除冗余外框，改用纯白画布直排 + 细分割线 + 矢量图标分块。")
            if len(bordered_round_cards) >= 9:
                flag(s_idx, "E09_WEB_CARD_SPAM", "error", f"Slide {s_idx:02d}",
                     f"单页含 {len(bordered_round_cards)} 个圆角描边卡片（上限 8 个），呈现明显 HTML/网页风，请去框留白并改用 PPT 原生图形与无框分栏。")
            if css_accent_bars >= 6:
                flag(s_idx, "E09_CSS_ACCENT_SPAM", "error", f"Slide {s_idx:02d}",
                     f"单页含 {css_accent_bars} 条细彩条边框装饰（类似 CSS border-left/top），请改用统一线性矢量图标与清爽字号层级引领分块。")

            if not has_chart_or_table and total_body_chars > 460:
                flag(s_idx, "E10_OVERCROWDED_COPY", "error", f"Slide {s_idx:02d}",
                     f"非表格/图表页上屏正文达 {total_body_chars} 字（上限 460 字），信息过于密集，请提炼核心关键词并保留 ≥ 30% 纯白呼吸留白。")
            if tiny_body_frames >= 5:
                flag(s_idx, "E10_TINY_BODY_FONT", "error", f"Slide {s_idx:02d}",
                     f"单页有 {tiny_body_frames} 处正文字号 < 10.5 pt，阅读吃力且偏网页密排风；常规内页正文建议 ≥ 12 pt，精炼文字给画面留出呼吸空间。")

            if not (icon_count or has_diagram or has_focal_type) and not has_chart_or_table and not has_picture and len(text_items) >= 4:
                flag(s_idx, "E11_MISSING_LEAD_ICONS", "error", f"Slide {s_idx:02d}",
                     "多模块文字缺少主次，请突出关键判断或读数，或用有业务含义的原生主图和图标分组。")

        slide_issues = [it for it in issues if it["slide"] == s_idx]
        slide_metrics.append({
            "slide": s_idx,
            "chars": total_body_chars,
            "icons": icon_count,
            "min_ls": round(slide_min_ls, 2) if slide_min_ls is not None else None,
            "min_sa_pt": round(slide_min_sa, 1) if slide_min_sa is not None else None,
            "min_text_gap_cm": round(slide_min_tgap, 2) if slide_min_tgap is not None else None,
            "min_icon_gap_cm": round(slide_min_igap, 2) if slide_min_igap is not None else None,
            "defects": len(slide_issues),
        })

    return (issues, slide_metrics) if return_metrics else issues


def _print_scorecard(metrics: list[dict]):
    if not metrics:
        return
    print("\n[BREATHING & SPACING SCORECARD — 终稿前排版体检表]")
    print(f"  {'页码':<6} {'字数':<6} {'图标':<5} {'最小行距':<9} {'最小段距':<9} {'最小字距':<9} {'最小图标距':<10} {'状态'}")
    for m in metrics:
        ls_s = f"{m['min_ls']:.2f}" if m["min_ls"] is not None else "-"
        sa_s = f"{m['min_sa_pt']:.1f}pt" if m["min_sa_pt"] is not None else "-"
        tg_s = f"{m['min_text_gap_cm']:.2f}cm" if m["min_text_gap_cm"] is not None else "-"
        ig_s = f"{m['min_icon_gap_cm']:.2f}cm" if m["min_icon_gap_cm"] is not None else "-"
        st = "PASS" if m["defects"] == 0 else f"FAIL({m['defects']})"
        print(f"  P{m['slide']:02d}    {m['chars']:<6} {m['icons']:<5} {ls_s:<9} {sa_s:<9} {tg_s:<9} {ig_s:<10} {st}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx", type=Path, help="待检查的初稿或终稿 .pptx 路径")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    ap.add_argument("--scorecard", action="store_true", help="同时打印逐页行距/间距呼吸感体检表")
    ap.add_argument("--no-anti-html", action="store_true", help="跳过 E09-E11 去网页感与图标检查（仅跑基础度量）")
    args = ap.parse_args()

    issues, metrics = audit_presentation(
        args.pptx,
        check_anti_html=not args.no_anti_html,
        return_metrics=True,
    )
    if args.json:
        print(json.dumps({
            "file": str(args.pptx),
            "issue_count": len(issues),
            "metrics": metrics,
            "issues": issues,
        }, ensure_ascii=False, indent=2))
    else:
        if not issues:
            print(f"[LAYOUT AUDIT PASS] {args.pptx.name}: 0 defects (YMATE spacing, line-height, anti-HTML & icon gates all passed).")
        else:
            print(f"[LAYOUT AUDIT FAILED] {args.pptx.name}: {len(issues)} defect(s) must be fixed before final delivery:")
            for it in issues:
                print(f"  - Slide {it['slide']:02d} [{it['code']}] ({it['shape']}): {it['detail']}")
        if args.scorecard or issues:
            _print_scorecard(metrics)
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
