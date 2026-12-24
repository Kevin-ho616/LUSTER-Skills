"""Audit a PPTX deck for native PowerPoint craft, anti-HTML/web-card hygiene, density, and icon signposting."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pptx import Presentation

EMU_PER_PT = 12700.0
_CARD_PRSTS = {"rect", "roundRect", "snip1Rect", "snip2SameRect", "round1Rect", "round2SameRect"}
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U0001F1E6-\U0001F1FF\u26A0\u26A1\u2705\u274C\u2728\u2B50\u23F0\u23F3]"
)


def _hex_luma(hex_str: str) -> float:
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _iter_leaf_shapes(shapes):
    for sh in shapes:
        if sh.shape_type.name == "GROUP":
            yield from _iter_leaf_shapes(sh.shapes)
        else:
            yield sh


def audit_deck(pptx_path: Path) -> dict:
    prs = Presentation(pptx_path)
    sw = prs.slide_width / EMU_PER_PT
    sh = prs.slide_height / EMU_PER_PT
    slide_area = sw * sh
    slides_report = []
    fail_count = 0
    warn_count = 0

    for idx, slide in enumerate(prs.slides, 1):
        layout_name = slide.slide_layout.name if slide.slide_layout else ""
        is_cover = "封面" in layout_name or (idx == 1 and "cover" in layout_name.lower())
        title_text = ""
        title_shape_id = None
        if slide.shapes.title is not None:
            title_shape_id = slide.shapes.title.shape_id
            title_text = (slide.shapes.title.text or "").strip()

        findings: list[dict] = []
        card_rects = 0
        cust_geoms = 0
        charts = 0
        tables = 0
        pics = 0
        connectors = 0
        body_textboxes = 0
        body_chars = 0
        emoji_hits: list[str] = []
        large_dark_blocks = 0
        fullpage_raster = False
        subtitle_below_title = False

        for shape in _iter_leaf_shapes(slide.shapes):
            st = shape.shape_type.name
            el = shape._element
            w_pt = (shape.width or 0) / EMU_PER_PT
            h_pt = (shape.height or 0) / EMU_PER_PT
            area_ratio = (w_pt * h_pt) / slide_area if slide_area > 0 else 0.0

            if st == "PICTURE":
                pics += 1
                if not is_cover and area_ratio >= 0.68:
                    fullpage_raster = True
            elif shape.has_chart:
                charts += 1
            elif shape.has_table:
                tables += 1
            elif st == "LINE":
                connectors += 1

            cust_geoms += len(el.xpath("./p:spPr/a:custGeom"))
            prst_nodes = el.xpath("./p:spPr/a:prstGeom/@prst")
            prst = prst_nodes[0] if prst_nodes else ""

            if shape.shape_id != title_shape_id and st not in ("PICTURE", "CHART", "TABLE", "PLACEHOLDER"):
                has_fill = bool(el.xpath("./p:spPr/a:solidFill|./p:spPr/a:gradFill"))
                has_line = bool(el.xpath("./p:spPr/a:ln/a:solidFill"))
                if prst in _CARD_PRSTS and w_pt >= 34 and h_pt >= 20 and (has_fill or has_line):
                    card_rects += 1
                if not is_cover and area_ratio >= 0.15:
                    for col in el.xpath("./p:spPr/a:solidFill/a:srgbClr/@val"):
                        if len(col) == 6 and _hex_luma(col) < 0.22:
                            large_dark_blocks += 1

            if shape.has_text_frame and shape.shape_id != title_shape_id:
                txt = shape.text_frame.text.strip()
                if txt:
                    body_textboxes += 1
                    body_chars += len(re.sub(r"\s+", "", txt))
                    top_pt = (shape.top or 0) / EMU_PER_PT
                    left_pt = (shape.left or 0) / EMU_PER_PT
                    if not is_cover and 60.0 <= top_pt <= 94.0 and left_pt <= 90.0 and w_pt >= 320.0 and h_pt <= 34.0:
                        subtitle_below_title = True
                    found_emoji = _EMOJI_RE.findall(txt)
                    if found_emoji:
                        emoji_hits.extend(found_emoji)

        if fullpage_raster and body_textboxes <= 2:
            findings.append(
                {
                    "level": "FAIL",
                    "code": "HTML_OR_RASTER_SLIDE",
                    "message": "检测到覆盖画布 ≥68% 的整页位图且几乎无原生可编辑正文，疑似 HTML 截图或整页栅格化；严禁使用 HTML 截图方式生成 PPT。",
                }
            )
        if large_dark_blocks > 0:
            findings.append(
                {
                    "level": "FAIL",
                    "code": "LARGE_DARK_BLOCK",
                    "message": f"检测到 {large_dark_blocks} 处大面积深色填充块（占画布 ≥15%），违反凌云光浅色底板规范。",
                }
            )
        if not is_cover:
            fail_rects = 36 if connectors >= 3 else 22
            warn_rects = 28 if connectors >= 3 else 14
            if card_rects >= fail_rects:
                findings.append(
                    {
                        "level": "FAIL",
                        "code": "WEB_CARD_OVERLOAD",
                        "message": f"正文区含 {card_rects} 个矩形/圆角框容器，呈明显网页卡片墙堆叠；请去框化，改用原生矢量图标 + 细线 + 留白分块或拆页。",
                    }
                )
            elif card_rects >= warn_rects:
                findings.append(
                    {
                        "level": "WARN",
                        "code": "WEB_CARD_DENSE",
                        "message": f"正文区含 {card_rects} 个矩形框容器，偏网页化；建议去掉多余外框，改用原生图标锚点与留白分层。",
                    }
                )
            char_limit = 520 if tables > 0 else 300
            if body_chars > char_limit:
                findings.append(
                    {
                        "level": "WARN",
                        "code": "HIGH_TEXT_DENSITY",
                        "message": f"单页正文约 {body_chars} 字（建议{'表格查阅页 ≤520 字' if tables else '常规汇报页 ≤220 字，上限 300 字'}）；请精简短语、下沉讲者备注或拆页以保证呼吸感。",
                    }
                )
            if subtitle_below_title:
                findings.append(
                    {
                        "level": "WARN",
                        "code": "SUBTITLE_BELOW_TITLE",
                        "message": "检测到主标题下方存在小标题/导语行；凌云光标准内页默认不需要标题下方小标题，请删去以留出顶部呼吸空间（保真改稿原件自带除外）。",
                    }
                )
            if emoji_hits:
                findings.append(
                    {
                        "level": "WARN",
                        "code": "EMOJI_AS_ICON",
                        "message": f"检测到 Emoji 字符（{''.join(dict.fromkeys(emoji_hits))[:8]}）；请改用 scripts/native_icons.py 绘制 PowerPoint 原生矢量图标。",
                    }
                )
            if body_textboxes >= 3 and body_chars >= 60 and (cust_geoms + charts + tables + pics + connectors) == 0:
                findings.append(
                    {
                        "level": "WARN",
                        "code": "NO_ICON_OR_VISUAL_ANCHOR",
                        "message": "本页仅有纯文字与基础框体，缺少主图和原生图标引领；建议在导语、分块或画面周边添加原生矢量图标（scripts/native_icons.py）做视觉分块。",
                    }
                )

        for item in findings:
            if item["level"] == "FAIL":
                fail_count += 1
            elif item["level"] == "WARN":
                warn_count += 1

        slides_report.append(
            {
                "slide": idx,
                "layout": layout_name,
                "title": title_text,
                "metrics": {
                    "card_rects": card_rects,
                    "cust_geoms": cust_geoms,
                    "charts": charts,
                    "tables": tables,
                    "pics": pics,
                    "body_textboxes": body_textboxes,
                    "body_chars": body_chars,
                },
                "findings": findings,
            }
        )

    return {
        "file": str(pptx_path),
        "slide_count": len(prs.slides),
        "fail_count": fail_count,
        "warn_count": warn_count,
        "status": "FAIL" if fail_count else ("WARN" if warn_count else "PASS"),
        "slides": slides_report,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path, help="待检查的 .pptx 文件路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出核查结果")
    parser.add_argument("--strict", action="store_true", help="存在 WARN 时也返回非零退出码")
    args = parser.parse_args(argv)
    report = audit_deck(args.pptx)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{report['status']}] {report['file']} | slides={report['slide_count']} "
            f"fail={report['fail_count']} warn={report['warn_count']}"
        )
        for s in report["slides"]:
            m = s["metrics"]
            tag = "OK" if not s["findings"] else "/".join(f["level"] for f in s["findings"])
            print(
                f"  P{s['slide']:02d} [{tag}] rects={m['card_rects']} custGeom={m['cust_geoms']} "
                f"chars={m['body_chars']} | {s['title'][:36]}"
            )
            for f in s["findings"]:
                print(f"       - [{f['level']}] {f['code']}: {f['message']}")
    if report["fail_count"] > 0 or (args.strict and report["warn_count"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
