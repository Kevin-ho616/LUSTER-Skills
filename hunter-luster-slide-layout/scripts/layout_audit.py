#!/usr/bin/env python3
"""
layout_audit.py — Hunter LUSTER Slide Layout 终稿前真机字宽、行距间距与去网页感强制质检门禁
(Draft -> Audit & Active Refinement -> Final Delivery).

加载本机 Microsoft PowerPoint 原版微软雅黑字体 (msyh.ttc / msyhbd.ttc，无 Office 时回退苹方)
精确度量每一页「标准内容页-带标题」在真实放映态下的字宽、折行行数、真实底边、行距、间距与去网页感，拦截：
  E01: 主标题下方违规保留小标题/导语行，或正文最下方（页脚上方）来源小字墙
  E02: 上下/左右文本框真实渲染区域重叠或紧挨（间距 < 0.18 cm）
  E03: 文字真实折行后溢出所属背景卡片底边/右边，或距卡片上下边缘内边距过窄（< 0.24 cm）
  E04: 相邻卡片/模块之间、或上方卡片与下方分节标题之间外部间距过紧（< 0.30 cm）
  E05: 多行正文行距过密（line_spacing < 1.26）或多段列表缺少段后距（space_after < 4 pt）
  E06: 折行后行首出现禁则标点（，。、；：！？）》」”%）或段尾出现单字/标点孤行
  E07: 内页主标题折成 2 行或侵入右上角凌云光双行标识净空区（x > 28.45 cm）
  E08: 正文对象侵入底部母版页脚呼吸净空区（y > 17.42 cm）
  E09: HTML/网页仪表盘卡片堆砌（圆角套娃容器、过多圆角描边卡片或 CSS 细彩条滥用）
  E10: 单页过度拥挤或小字墙（非表格页正文超量或过多 < 10.5 pt 密排正文）
  E11: 多模块正文缺少清晰焦点（大字、原生图形、图标或图表等）
  E12: 疑似 HTML 整页栅格截图、大面积深色填充块或以 Emoji 替代原生矢量图标
"""

from __future__ import annotations

import argparse
import json
import os
import re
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
PT_SCALE = 10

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
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U0001F1E6-\U0001F1FF\u26A0\u26A1\u2705\u274C\u2728\u2B50\u23F0\u23F3]"
)


def _hex_luma(hex_str: str) -> float:
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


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
        return max(size_pt * 1.24, (asc + desc) / PT_SCALE)
    except Exception:
        return size_pt * 1.30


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
        ls = p.line_spacing if isinstance(p.line_spacing, (int, float)) else 1.28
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
            if (n_lines >= 2 or len(non_empty_paras) >= 2) and sz <= 16.0:
                multiline_spacings.append(ls_factor)
            if len(non_empty_paras) >= 2 and idx < len(tf.paragraphs) - 1 and word_wrap:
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
    """Yield (shape, x_emu, y_emu, w_emu, h_emu) recursively, mapping group coordinates accurately."""
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            grp_spPr = sh._element.find(qn("p:grpSpPr"))
            xfrm = grp_spPr.find(qn("a:xfrm")) if grp_spPr is not None else None
            if xfrm is not None:
                off = xfrm.find(qn("a:off"))
                ext = xfrm.find(qn("a:ext"))
                ch_off = xfrm.find(qn("a:chOff"))
                ch_ext = xfrm.find(qn("a:chExt"))
                gx = int(off.get("x", "0")) if off is not None else 0
                gy = int(off.get("y", "0")) if off is not None else 0
                gw = int(ext.get("cx", "1")) if ext is not None else 1
                gh = int(ext.get("cy", "1")) if ext is not None else 1
                cx = int(ch_off.get("x", "0")) if ch_off is not None else 0
                cy = int(ch_off.get("y", "0")) if ch_off is not None else 0
                cw = max(1, int(ch_ext.get("cx", "1"))) if ch_ext is not None else 1
                ch = max(1, int(ch_ext.get("cy", "1"))) if ch_ext is not None else 1
                nsx = sx * (gw / cw)
                nsy = sy * (gh / ch)
                ntx = tx + gx * sx - cx * nsx
                nty = ty + gy * sy - cy * nsy
                yield from _iter_positioned_shapes(sh.shapes, ntx, nty, nsx, nsy)
            else:
                yield from _iter_positioned_shapes(sh.shapes, tx, ty, sx, sy)
        else:
            x = tx + (sh.left or 0) * sx
            y = ty + (sh.top or 0) * sy
            w = (sh.width or 0) * sx
            h = (sh.height or 0) * sy
            yield sh, x, y, w, h


def _is_icon_shape(sh) -> bool:
    nm = (sh.name or "").strip()
    return nm.startswith(("Icon:", "IconBadge:", "图标", "图意"))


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
    if sh.is_placeholder or sh.has_table or sh.has_chart or _is_icon_shape(sh):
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
    prst = spPr.find(qn("a:prstGeom"))
    if prst is not None and prst.get("prst") in ("ellipse", "donut", "arc", "pie", "chord", "blockArc"):
        return False
    has_fill = spPr.find(qn("a:solidFill")) is not None or spPr.find(qn("a:gradFill")) is not None
    if spPr.find(qn("a:custGeom")) is not None:
        return False
    return has_fill or _has_visible_border(sh)


def audit_presentation(pptx_path: Path, check_anti_html: bool = True) -> list[dict]:
    prs = Presentation(str(pptx_path))
    slide_area_cm2 = (prs.slide_width / EMU_PER_CM) * (prs.slide_height / EMU_PER_CM)
    issues = []

    def flag(slide_no: int, code: str, severity: str, shape_name: str, detail: str):
        issues.append({
            "slide": slide_no,
            "code": code,
            "severity": severity,
            "shape": shape_name,
            "detail": detail,
        })

    for s_idx, slide in enumerate(prs.slides, 1):
        lname = slide.slide_layout.name if slide.slide_layout else ""
        if "封面" in lname:
            continue

        cards = []
        text_items = []
        has_chart_or_table = False
        has_picture = False
        icon_count = 0
        has_focal_type = False
        has_diagram = False
        bordered_round_cards = []
        css_accent_bars = 0
        total_body_chars = 0
        tiny_body_frames = 0
        fullpage_raster = False
        large_dark_blocks = 0
        emoji_hits: list[str] = []

        for sh, x_emu, y_emu, w_emu, h_emu in _iter_positioned_shapes(slide.shapes):
            x_cm = x_emu / EMU_PER_CM
            y_cm = y_emu / EMU_PER_CM
            w_cm = w_emu / EMU_PER_CM
            h_cm = h_emu / EMU_PER_CM
            area_ratio = (w_cm * h_cm) / slide_area_cm2 if slide_area_cm2 > 0 else 0.0

            if _is_icon_shape(sh):
                icon_count += 1
                continue

            spPr = sh._element.find(qn("p:spPr"))
            if spPr is not None and min(w_cm, h_cm) >= 1.5:
                has_diagram |= bool(spPr.xpath("./a:custGeom|./a:prstGeom[not(@prst='rect' or @prst='roundRect')]"))

            # Large dark fill check (LUSTER light-canvas law)
            if not sh.is_placeholder and not sh.has_table and not sh.has_chart and sh.shape_type != MSO_SHAPE_TYPE.PICTURE:
                if area_ratio >= 0.15 and spPr is not None:
                    for col in spPr.xpath("./a:solidFill/a:srgbClr/@val"):
                        if len(col) == 6 and _hex_luma(col) < 0.22:
                            large_dark_blocks += 1

            if not sh.is_placeholder and not sh.has_table and not sh.has_chart and sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                if (0.05 <= w_cm <= 0.16 and h_cm >= 1.20) or (0.05 <= h_cm <= 0.15 and w_cm >= 3.0):
                    css_accent_bars += 1

            # E07: Title Placeholder check
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                t_txt = sh.text.strip()
                if t_txt:
                    _, max_tw_cm, p_info, _, _ = measure_text_frame(sh.text_frame, int(w_emu), default_pt=28.0)
                    total_title_lines = sum(len(p["lines"]) for p in p_info)
                    if total_title_lines >= 2 or "\n" in t_txt:
                        flag(s_idx, "E07_TITLE_WRAP", "error", sh.name,
                             f"内页主标题折成了 {total_title_lines} 行（'{t_txt[:26]}…'），须精简为单行标题。")
                    if x_cm + max_tw_cm > 28.45:
                        flag(s_idx, "E07_LOGO_INTRUSION", "error", sh.name,
                             f"主标题右端延伸至 {x_cm + max_tw_cm:.2f} cm，侵入右上角凌云光双行标识净空区（上限 28.45 cm）。")
                continue

            if sh.has_chart or sh.has_table:
                has_chart_or_table = True
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                has_picture = True
                if area_ratio >= 0.68:
                    fullpage_raster = True

            if not sh.is_placeholder and (y_cm + h_cm > 17.55):
                flag(s_idx, "E08_FOOTER_INTRUSION", "error", sh.name,
                     f"对象底边到达 {y_cm + h_cm:.2f} cm，侵入底部母版页脚净空区（上限 17.55 cm）。")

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

            if sh.has_table:
                tbl = sh.table
                col_widths = [c.width for c in tbl.columns]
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
                continue

            if not getattr(sh, "has_text_frame", False) or not sh.text.strip():
                continue

            th_cm, tw_cm, p_info, min_ls, min_sa = measure_text_frame(sh.text_frame, int(w_emu))
            anchor = sh.text_frame.vertical_anchor
            if str(anchor).endswith("MIDDLE (3)") or "MIDDLE" in str(anchor):
                eff_y0 = y_cm + max(0.0, (h_cm - th_cm) / 2.0)
            else:
                eff_y0 = y_cm
            eff_y1 = eff_y0 + th_cm

            clean_txt = "".join(ch for ch in sh.text if not ch.isspace())
            total_body_chars += len(clean_txt)
            emoji_hits.extend(_EMOJI_RE.findall(sh.text))

            body_sizes = [p["size_pt"] for p in p_info if not p["bold"] and len(p["text"].strip()) >= 12]
            if body_sizes and min(body_sizes) < 10.5:
                tiny_body_frames += 1

            # E01: Forbidden subtitle below title or bottom footnote text wall
            max_sz = max((p["size_pt"] for p in p_info), default=14.0)
            has_focal_type |= max_sz >= 30
            if 2.05 <= y_cm <= 3.30 and x_cm <= 3.20 and w_cm >= 11.5 and h_cm <= 1.25 and max_sz <= 17.5 and "返回总览" not in sh.text:
                flag(s_idx, "E01_FORBIDDEN_SUBTITLE", "error", sh.name,
                     f"检测到主标题下方存在小标题/导语行（y={y_cm:.2f} cm, '{sh.text.strip()[:26]}'），标准内页默认不加小标题，请移除并留白。")
            if y_cm >= 16.95 and w_cm >= 14.0 and max_sz <= 12.0:
                flag(s_idx, "E01_FORBIDDEN_FOOTNOTE", "error", sh.name,
                     f"检测到页面最下方底注小字（y={y_cm:.2f} cm, '{sh.text.strip()[:26]}'），建议移入讲者备注保持页面整洁。")

            # E05: Line spacing & paragraph spacing
            if min_ls is not None and min_ls < 1.24:
                flag(s_idx, "E05_LINE_SPACING_CRAMPED", "error", sh.name,
                     f"多行正文行距仅 {min_ls:.2f}（要求 >= 1.26，推荐 1.28–1.38），阅读挤压。")
            if min_sa is not None and min_sa < 3.8:
                flag(s_idx, "E05_PARA_SPACING_CRAMPED", "error", sh.name,
                     f"多段列表段后距仅 {min_sa:.1f} pt（要求 >= 4.0 pt，推荐 5–7 pt），段落粘连。")

            # E06: Leading punctuation & orphan wraps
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
                                 f"段落自动折行后末尾出现孤字/孤标点 '{tail}': '{pi['text'][:24]}'")

            if eff_y1 > 17.55:
                flag(s_idx, "E08_FOOTER_INTRUSION", "error", sh.name,
                     f"文字真实渲染底边达 {eff_y1:.2f} cm，侵入页脚上方净空区。")

            text_items.append({
                "name": sh.name,
                "text": sh.text.strip().replace("\n", " / "),
                "x0": x_cm, "y0": eff_y0, "x1": x_cm + min(w_cm, tw_cm), "y1": eff_y1,
                "box_w": w_cm, "box_h": h_cm, "tw": tw_cm, "th": th_cm,
                "max_sz": max_sz, "shape": sh,
            })

        # E02: Textbox-to-Textbox collision / cramped gap
        n_t = len(text_items)
        for i in range(n_t):
            a = text_items[i]
            for j in range(i + 1, n_t):
                b = text_items[j]
                ox = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
                if ox <= 0.25:
                    continue
                upper, lower = (a, b) if a["y0"] <= b["y0"] else (b, a)
                gap_y = lower["y0"] - upper["y1"]
                if gap_y < 0.16:
                    flag(s_idx, "E02_TEXT_COLLISION", "error", f"{upper['name']} <-> {lower['name']}",
                         f"上下文字紧挨或重叠（真实间距 {gap_y:.2f} cm < 0.16 cm）：'{upper['text'][:14]}' 与 '{lower['text'][:14]}'")

        # E03: Card container padding & overflow
        for ti in text_items:
            cx_mid = (ti["x0"] + ti["x0"] + ti["box_w"]) / 2.0
            cy_top = ti["y0"] + 0.12
            enclosing = [
                c for c in cards
                if c["shape"] != ti["shape"]
                and (c["x0"] - 0.08 <= ti["x0"] <= c["x1"])
                and (c["x0"] <= cx_mid <= c["x1"] + 0.08)
                and (c["y0"] - 0.08 <= cy_top <= c["y1"] + 0.05)
            ]
            if not enclosing:
                continue
            card = min(enclosing, key=lambda c: c["area"])
            if card["h"] <= 1.35:
                if ti["y1"] > card["y1"] + 0.06:
                    flag(s_idx, "E03_BADGE_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                         f"胶囊内文字底边 {ti['y1']:.2f} cm 超出底边 {card['y1']:.2f} cm。")
                continue
            top_pad = ti["y0"] - card["y0"]
            bot_pad = card["y1"] - ti["y1"]
            if top_pad < 0.22:
                flag(s_idx, "E03_CARD_TOP_CRAMPED", "error", f"{ti['name']} in {card['name']}",
                     f"文字距卡片顶边仅 {top_pad:.2f} cm（要求 >= 0.24 cm）：'{ti['text'][:18]}'")
            if bot_pad < 0.24:
                flag(s_idx, "E03_CARD_BOTTOM_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                     f"文字距卡片底边仅 {bot_pad:.2f} cm（< 0.24 cm，存在贴底或溢框）：'{ti['text'][:18]}'")
            if ti["tw"] > ti["box_w"] + 0.15 and (ti["x0"] + ti["tw"] > card["x1"] - 0.12):
                flag(s_idx, "E03_CARD_RIGHT_OVERFLOW", "error", f"{ti['name']} in {card['name']}",
                     f"单行文字宽 {ti['tw']:.2f} cm 超出卡片右边界（'{ti['text'][:18]}'）。")

        # E04: Card-to-card & card-to-heading gaps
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
                    if 0.02 < v_gap < 0.28:
                        flag(s_idx, "E04_CARD_GAP_TIGHT", "error", f"{up['name']} / {lo['name']}",
                             f"上下相邻卡片间距仅 {v_gap:.2f} cm（要求 >= 0.30 cm，推荐 0.40–0.55 cm）。")

            for ti in text_items:
                ox = min(ca["x1"], ti["x1"]) - max(ca["x0"], ti["x0"])
                if ox > 0.50 and ti["y0"] >= ca["y1"] - 0.05:
                    v_gap = ti["y0"] - ca["y1"]
                    if v_gap < 0.28:
                        flag(s_idx, "E04_HEADING_BELOW_CARD_TIGHT", "error", f"{ca['name']} -> {ti['name']}",
                             f"卡片下方标题 '{ti['text'][:14]}' 距上方卡片底边仅 {v_gap:.2f} cm（要求 >= 0.30 cm）。")

        # Anti-HTML, Density, Icon & Brand Gates (E09–E12)
        if check_anti_html:
            if fullpage_raster and len(text_items) <= 2:
                flag(s_idx, "E12_HTML_OR_RASTER_SLIDE", "error", f"Slide {s_idx:02d}",
                     "检测到覆盖画布 ≥68% 的整页位图且几乎无原生可编辑正文，疑似 HTML 截图或整页栅格化；严禁使用 HTML 截图方式生成 PPT。")
            if large_dark_blocks > 0:
                flag(s_idx, "E12_LARGE_DARK_BLOCK", "error", f"Slide {s_idx:02d}",
                     f"检测到 {large_dark_blocks} 处大面积深色填充块（占画布 ≥15%），违反浅色通透底板规范。")
            if emoji_hits:
                flag(s_idx, "E12_EMOJI_AS_ICON", "error", f"Slide {s_idx:02d}",
                     f"检测到 Emoji 字符（{''.join(dict.fromkeys(emoji_hits))[:8]}）；请改用 scripts/native_icons.py 原生矢量图标。")
            if nested_round_wrappers >= 1:
                flag(s_idx, "E09_WEB_CARD_NESTING", "error", f"Slide {s_idx:02d}",
                     f"检测到 {nested_round_wrappers} 处“圆角外框套圆角描边内卡”网页套娃结构，请拆除冗余外框，改用纯白画布 + 细线 + 彩色原生图标分块。")
            if len(bordered_round_cards) >= 9:
                flag(s_idx, "E09_WEB_CARD_SPAM", "error", f"Slide {s_idx:02d}",
                     f"单页含 {len(bordered_round_cards)} 个圆角描边卡片（上限 8 个），呈现明显 HTML/网页风，请去框留白并改用 PPT 原生图形与无框分栏。")
            if css_accent_bars >= 6:
                flag(s_idx, "E09_CSS_ACCENT_SPAM", "error", f"Slide {s_idx:02d}",
                     f"单页含 {css_accent_bars} 条细彩条边框装饰，请改用统一线性原生图标与清爽字号层级引领分块。")
            if not has_chart_or_table and total_body_chars > 360:
                flag(s_idx, "E10_OVERCROWDED_COPY", "error", f"Slide {s_idx:02d}",
                     f"非表格/图表页上屏正文达 {total_body_chars} 字（建议 ≤ 220 字，硬上限 360 字），请精简短句、细则移入讲者备注或拆页以保证留白。")
            if tiny_body_frames >= 5:
                flag(s_idx, "E10_TINY_BODY_FONT", "error", f"Slide {s_idx:02d}",
                     f"单页有 {tiny_body_frames} 处正文字号 < 10.5 pt，阅读吃力且偏网页密排风；常规内页正文建议 ≥ 12–14 pt。")
            if not (icon_count or has_diagram or has_focal_type) and not has_chart_or_table and not has_picture and len(text_items) >= 3:
                flag(s_idx, "E11_MISSING_LEAD_ICONS", "error", f"Slide {s_idx:02d}",
                     "多模块文字缺少主次，请突出关键判断或读数，或用有业务含义的原生主图和图标分组。")

    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx", type=Path, help="待检查的初稿或终稿 .pptx 路径")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    ap.add_argument("--no-anti-html", action="store_true", help="跳过 E09–E12 检查（仅跑基础字宽与间距度量）")
    args = ap.parse_args()

    issues = audit_presentation(args.pptx, check_anti_html=not args.no_anti_html)
    if args.json:
        print(json.dumps({"file": str(args.pptx), "issue_count": len(issues), "issues": issues}, ensure_ascii=False, indent=2))
    else:
        if not issues:
            print(f"[LAYOUT AUDIT PASS] {args.pptx.name}: 0 defects (Microsoft YaHei metrics + spacing + Anti-HTML & Icon checks passed).")
        else:
            print(f"[LAYOUT AUDIT FAILED] {args.pptx.name}: {len(issues)} defect(s) must be fixed before final output:")
            for it in issues:
                print(f"  - Slide {it['slide']:02d} [{it['code']}] ({it['shape']}): {it['detail']}")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
