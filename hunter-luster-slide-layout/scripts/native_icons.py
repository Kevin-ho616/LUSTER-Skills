"""Compile bundled Tabler Outline SVG icons directly into native DrawingML shapes.

Zero HTML, zero raster images (<p:pic>/<a:blip>), 100% editable PowerPoint vector geometry.
"""

from __future__ import annotations

import argparse
import math
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from native_drawing import BODY, DARK, EDGE, INK, PALE, PALETTE, RED, TINT_BY_VIVID, WHITE, lines

ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = ROOT / "ppt-master" / "templates" / "icons" / "tabler-outline"

# Original 12 handcrafted dual-tone icons implemented in native_infographics.icon()
BUILTIN_DUOTONE = frozenset(
    {
        "target",
        "image",
        "judge",
        "archive",
        "search",
        "record",
        "user",
        "ruler",
        "settings",
        "layers",
        "chip",
        "check",
    }
)

# High-frequency English & Chinese semantic aliases -> verified tabler-outline basenames.
ALIASES: dict[str, str] = {
    # Vision / optics / industrial inspection
    "camera": "camera",
    "相机": "camera",
    "采图": "camera",
    "eye": "eye",
    "视觉": "eye",
    "观察": "eye",
    "lens": "aperture",
    "aperture": "aperture",
    "光圈": "aperture",
    "镜头": "aperture",
    "focus": "focus-2",
    "定位": "focus-2",
    "scan": "scan",
    "扫描": "scan",
    "检测": "scan",
    "microscope": "microscope",
    "显微": "microscope",
    "defect": "bug",
    "缺陷": "bug",
    "quality": "rosette-discount-check",
    "质检": "rosette-discount-check",
    "质量": "rosette-discount-check",
    "light": "bulb",
    "光源": "bulb",
    # AI / compute / architecture / data
    "cpu": "cpu",
    "算力": "cpu",
    "推理": "cpu",
    "ai": "brain",
    "brain": "brain",
    "算法": "brain",
    "智能": "brain",
    "robot": "robot",
    "具身": "robot",
    "自动化": "robot",
    "database": "database",
    "数据": "database",
    "数据库": "database",
    "server": "server",
    "服务器": "server",
    "cloud": "cloud",
    "云端": "cloud",
    "network": "network",
    "网络": "network",
    "code": "code",
    "软件": "code",
    "系统": "layout-grid",
    "module": "layout-grid",
    "模块": "layout-grid",
    "platform": "stack-2",
    "平台": "stack-2",
    "架构": "stack-2",
    "api": "plug-connected",
    "接口": "plug-connected",
    # Charts / metrics / business
    "chart": "chart-line",
    "trend": "trending-up",
    "趋势": "trending-up",
    "增长": "trending-up",
    "bar": "chart-bar",
    "对比": "chart-bar",
    "pie": "chart-pie",
    "占比": "chart-pie",
    "gauge": "gauge",
    "性能": "gauge",
    "效率": "gauge",
    "指标": "gauge",
    "cost": "coin",
    "money": "coin",
    "成本": "coin",
    "收益": "coin",
    "roi": "coin",
    # Process / management / collaboration / risk
    "workflow": "git-branch",
    "branch": "git-branch",
    "流程": "git-branch",
    "分支": "git-branch",
    "cycle": "refresh",
    "refresh": "refresh",
    "闭环": "refresh",
    "迭代": "refresh",
    "clock": "clock",
    "time": "clock",
    "节拍": "clock",
    "时效": "clock",
    "calendar": "calendar",
    "排期": "calendar",
    "里程碑": "flag",
    "flag": "flag",
    "目标": "flag",
    "rocket": "rocket",
    "落地": "rocket",
    "发布": "rocket",
    "加速": "rocket",
    "bulb": "bulb",
    "idea": "bulb",
    "洞察": "bulb",
    "方案": "bulb",
    "compass": "compass",
    "方向": "compass",
    "战略": "compass",
    "map": "map-pin",
    "现场": "map-pin",
    "工位": "map-pin",
    "users": "users",
    "team": "users",
    "团队": "users",
    "客户": "users",
    "协同": "users",
    "building": "building",
    "factory": "building-factory-2",
    "工厂": "building-factory-2",
    "产线": "building-factory-2",
    "truck": "truck",
    "交付": "truck",
    "供应链": "truck",
    "box": "package",
    "package": "package",
    "产品": "package",
    "tool": "tool",
    "wrench": "tool",
    "维护": "tool",
    "工具": "tool",
    "shield": "shield-check",
    "security": "shield-check",
    "安全": "shield-check",
    "合规": "shield-check",
    "lock": "lock",
    "保密": "lock",
    "alert": "alert-triangle",
    "risk": "alert-triangle",
    "warning": "alert-triangle",
    "风险": "alert-triangle",
    "预警": "alert-triangle",
    "award": "award",
    "star": "star",
    "优势": "award",
    "亮点": "star",
    "doc": "file-text",
    "file": "file-text",
    "文档": "file-text",
    "报告": "file-text",
    "list": "checklist",
    "checklist": "checklist",
    "清单": "checklist",
    "核对": "checklist",
    "link": "link",
    "关联": "link",
    "globe": "world",
    "生态": "world",
    "市场": "world",
    "zap": "bolt",
    "bolt": "bolt",
    "驱动": "bolt",
    "核心": "diamond",
    "value": "diamond",
    "价值": "diamond",
    "ok": "circle-check",
    "通过": "circle-check",
    "table": "table",
    "矩阵": "table",
    "zoom": "zoom-in",
    "放大": "zoom-in",
    "note": "notes",
    "总结": "notes",
    "结论": "message-2",
}

_CMD_ARGS = {
    "M": 2, "m": 2, "L": 2, "l": 2,
    "H": 1, "h": 1, "V": 1, "v": 1,
    "C": 6, "c": 6, "S": 4, "s": 4,
    "Q": 4, "q": 4, "T": 2, "t": 2,
    "A": 7, "a": 7, "Z": 0, "z": 0,
}
_TOKEN_RE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")
_NUM_RE = re.compile(r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$")


def _arc_to_cubics(x1: float, y1: float, rx: float, ry: float, phi_deg: float, large: int, sweep: int, x2: float, y2: float):
    """Convert one SVG elliptical arc (F.6.5/F.6.6) into cubic Bézier 6-tuples."""
    if math.hypot(x2 - x1, y2 - y1) < 1e-9:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9:
        return [(x2, y2)]
    phi = math.radians(phi_deg % 360.0)
    c_phi, s_phi = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p = c_phi * dx2 + s_phi * dy2
    y1p = -s_phi * dx2 + c_phi * dy2
    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s
    num = max(0.0, rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p)
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(num / den) if den > 1e-12 else 0.0
    if large == sweep:
        coef = -coef
    cxp = coef * (rx * y1p / ry)
    cyp = coef * (-ry * x1p / rx)
    cx = c_phi * cxp - s_phi * cyp + (x1 + x2) / 2.0
    cy = s_phi * cxp + c_phi * cyp + (y1 + y2) / 2.0

    def _angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        cos_a = max(-1.0, min(1.0, dot / mag)) if mag > 1e-12 else 1.0
        ang = math.acos(cos_a)
        return -ang if (ux * vy - uy * vx) < 0 else ang

    vx1, vy1 = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx2, vy2 = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    theta1 = _angle(1.0, 0.0, vx1, vy1)
    dtheta = _angle(vx1, vy1, vx2, vy2)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    elif sweep and dtheta < 0:
        dtheta += 2.0 * math.pi

    segs = max(1, int(math.ceil(abs(dtheta) / (math.pi / 2.0))))
    step = dtheta / segs
    alpha = (4.0 / 3.0) * math.tan(step / 4.0)

    def _pt(t: float) -> tuple[float, float]:
        ct, st = math.cos(t), math.sin(t)
        return cx + c_phi * rx * ct - s_phi * ry * st, cy + s_phi * rx * ct + c_phi * ry * st

    def _deriv(t: float) -> tuple[float, float]:
        ct, st = math.cos(t), math.sin(t)
        return -c_phi * rx * st - s_phi * ry * ct, -s_phi * rx * st + c_phi * ry * ct

    out = []
    t1 = theta1
    p1 = _pt(t1)
    for _ in range(segs):
        t2 = t1 + step
        p2 = _pt(t2)
        d1 = _deriv(t1)
        d2 = _deriv(t2)
        out.append(
            (
                p1[0] + alpha * d1[0],
                p1[1] + alpha * d1[1],
                p2[0] - alpha * d2[0],
                p2[1] - alpha * d2[1],
                p2[0],
                p2[1],
            )
        )
        t1, p1 = t2, p2
    return out


def parse_svg_path(d: str) -> list[tuple[float, ...] | None]:
    """Parse one SVG path `d` string into Canvas.path() primitives in SVG user units."""
    raw_tokens = _TOKEN_RE.findall(d)
    coords: list[tuple[float, ...] | None] = []
    idx = 0
    cmd = ""
    cx = cy = sx = sy = 0.0
    last_cpx = last_cpy = None
    last_qpx = last_qpy = None
    in_subpath = False
    subpath_has_seg = False

    def _start_subpath(x: float, y: float) -> None:
        nonlocal cx, cy, sx, sy, in_subpath, subpath_has_seg
        if in_subpath:
            if not subpath_has_seg:
                coords.append((cx + 0.01, cy))
            coords.append(None)
        cx = sx = x
        cy = sy = y
        coords.append((cx, cy))
        in_subpath = True
        subpath_has_seg = False

    def _read_nums(n: int, is_arc: bool = False) -> list[float]:
        nonlocal idx
        vals: list[float] = []
        while len(vals) < n:
            if idx >= len(raw_tokens):
                raise ValueError(f"SVG 路径参数不足: {d}")
            tok = raw_tokens[idx]
            idx += 1
            if is_arc and len(vals) in (3, 4):
                # SVG permits compact flag digits such as "012" or "10-4".
                if tok[0] not in ("0", "1"):
                    raise ValueError(f"SVG 弧线标志无效: {tok}")
                vals.append(float(tok[0]))
                rem = tok[1:]
                if rem:
                    raw_tokens.insert(idx, rem)
            else:
                if not _NUM_RE.match(tok):
                    raise ValueError(f"SVG 路径数值无效: {tok}")
                vals.append(float(tok))
        return vals

    while idx < len(raw_tokens):
        tok = raw_tokens[idx]
        if tok in _CMD_ARGS:
            cmd = tok
            idx += 1
            if cmd in ("Z", "z"):
                if in_subpath and math.hypot(cx - sx, cy - sy) > 1e-6:
                    coords.append((sx, sy))
                    subpath_has_seg = True
                cx, cy = sx, sy
                last_cpx = last_cpy = last_qpx = last_qpy = None
                continue
        elif not cmd:
            raise ValueError(f"SVG 路径必须以命令开头: {d}")

        n = _CMD_ARGS[cmd]
        args = _read_nums(n, is_arc=cmd in ("A", "a"))
        if cmd in ("M", "m"):
            x, y = (cx + args[0], cy + args[1]) if cmd == "m" else (args[0], args[1])
            _start_subpath(x, y)
            cmd = "l" if cmd == "m" else "L"
            last_cpx = last_cpy = last_qpx = last_qpy = None
        elif cmd in ("L", "l"):
            x, y = (cx + args[0], cy + args[1]) if cmd == "l" else (args[0], args[1])
            coords.append((x, y))
            cx, cy = x, y
            subpath_has_seg = True
            last_cpx = last_cpy = last_qpx = last_qpy = None
        elif cmd in ("H", "h"):
            x = cx + args[0] if cmd == "h" else args[0]
            coords.append((x, cy))
            cx = x
            subpath_has_seg = True
            last_cpx = last_cpy = last_qpx = last_qpy = None
        elif cmd in ("V", "v"):
            y = cy + args[0] if cmd == "v" else args[0]
            coords.append((cx, y))
            cy = y
            subpath_has_seg = True
            last_cpx = last_cpy = last_qpx = last_qpy = None
        elif cmd in ("C", "c"):
            x1, y1, x2, y2, x, y = args
            if cmd == "c":
                x1, y1, x2, y2, x, y = cx + x1, cy + y1, cx + x2, cy + y2, cx + x, cy + y
            coords.append((x1, y1, x2, y2, x, y))
            last_cpx, last_cpy = x2, y2
            last_qpx = last_qpy = None
            cx, cy = x, y
            subpath_has_seg = True
        elif cmd in ("S", "s"):
            x2, y2, x, y = args
            if cmd == "s":
                x2, y2, x, y = cx + x2, cy + y2, cx + x, cy + y
            x1, y1 = (2 * cx - last_cpx, 2 * cy - last_cpy) if last_cpx is not None else (cx, cy)
            coords.append((x1, y1, x2, y2, x, y))
            last_cpx, last_cpy = x2, y2
            last_qpx = last_qpy = None
            cx, cy = x, y
            subpath_has_seg = True
        elif cmd in ("Q", "q"):
            qx, qy, x, y = args
            if cmd == "q":
                qx, qy, x, y = cx + qx, cy + qy, cx + x, cy + y
            x1, y1 = cx + (2.0 / 3.0) * (qx - cx), cy + (2.0 / 3.0) * (qy - cy)
            x2, y2 = x + (2.0 / 3.0) * (qx - x), y + (2.0 / 3.0) * (qy - y)
            coords.append((x1, y1, x2, y2, x, y))
            last_qpx, last_qpy = qx, qy
            last_cpx = last_cpy = None
            cx, cy = x, y
            subpath_has_seg = True
        elif cmd in ("T", "t"):
            x, y = (cx + args[0], cy + args[1]) if cmd == "t" else (args[0], args[1])
            qx, qy = (2 * cx - last_qpx, 2 * cy - last_qpy) if last_qpx is not None else (cx, cy)
            x1, y1 = cx + (2.0 / 3.0) * (qx - cx), cy + (2.0 / 3.0) * (qy - cy)
            x2, y2 = x + (2.0 / 3.0) * (qx - x), y + (2.0 / 3.0) * (qy - y)
            coords.append((x1, y1, x2, y2, x, y))
            last_qpx, last_qpy = qx, qy
            last_cpx = last_cpy = None
            cx, cy = x, y
            subpath_has_seg = True
        elif cmd in ("A", "a"):
            rx, ry, rot, large, sweep, x, y = args
            if cmd == "a":
                x, y = cx + x, cy + y
            for seg in _arc_to_cubics(cx, cy, rx, ry, rot, int(large), int(sweep), x, y):
                coords.append(seg)
                subpath_has_seg = True
            cx, cy = x, y
            last_cpx = last_cpy = last_qpx = last_qpy = None

    if in_subpath and not subpath_has_seg:
        coords.append((cx + 0.01, cy))
    return coords


def resolve_icon(name: str) -> tuple[str, Path | None]:
    """Resolve an alias, builtin name, or tabler-outline name to ('builtin'|'tabler', path)."""
    key = name.strip()
    if key.startswith("tabler-outline/"):
        key = key.split("/", 1)[1]
    if key.endswith(".svg"):
        key = key[:-4]
    if key in BUILTIN_DUOTONE:
        return "builtin", None
    mapped = ALIASES.get(key) or ALIASES.get(key.lower()) or key.lower().replace("_", "-")
    path = ICON_DIR / f"{mapped}.svg"
    if path.is_file():
        return "tabler", path
    raise ValueError(
        f"未找到原生矢量图标 '{name}'。请运行 `python scripts/native_icons.py --search <关键词>` 查询可用图标名。"
    )


@lru_cache(maxsize=512)
def _load_tabler_paths(path: Path) -> tuple[float, float, tuple[tuple[float, ...] | None, ...]]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    vb = [float(v) for v in root.attrib.get("viewBox", "0 0 24 24").split()]
    vw, vh = vb[2], vb[3]
    combined: list[tuple[float, ...] | None] = []
    for elem in root.iter():
        if elem.tag.split("}")[-1] != "path":
            continue
        d = elem.attrib.get("d", "").strip()
        if not d:
            continue
        segs = parse_svg_path(d)
        if not segs:
            continue
        if combined:
            combined.append(None)
        combined.extend(segs)
    return vw, vh, tuple(combined)


def _transform(coords, x: float, y: float, size: float, vw: float, vh: float):
    scale = size / max(vw, vh)
    ox = x - (vw * scale) / 2.0
    oy = y - (vh * scale) / 2.0
    out = []
    for pt in coords:
        if pt is None:
            out.append(None)
        else:
            out.append(tuple((ox if i % 2 == 0 else oy) + v * scale for i, v in enumerate(pt)))
    return out


def draw_icon(
    c,
    name: str,
    x: float,
    y: float,
    size: float = 22.0,
    color: str = DARK,
    sw: float | None = None,
    badge: str = "none",
    accent: str = RED,
    focus: bool = False,
    tint: str | None = None,
):
    """Draw a 100% native DrawingML vector icon centered at (x, y) on Canvas `c`.

    `badge`:
      - "none": pure line vector icon (most open, zero container)
      - "soft": soft tinted circle anchor (automatically matches chromatic icon color)
      - "ring": crisp white circle with matching chromatic or neutral hairline ring
      - "hub": metallic rim badge matching native_infographics.hub()
    """
    kind, path = resolve_icon(name)
    stroke_col = accent if focus else color
    stroke_w = sw if sw is not None else max(1.1, round(size * 0.082, 2))
    r_badge = size * 0.82
    soft_bg = tint or TINT_BY_VIVID.get(stroke_col, PALE)
    ring_col = stroke_col if stroke_col in TINT_BY_VIVID else (accent if focus else EDGE)

    def _emit_glyph(glyph_size: float) -> None:
        if kind == "builtin":
            from native_infographics import icon as builtin_icon

            builtin_icon(c, name.strip(), x, y, glyph_size * 0.52, stroke_col, accent if focus else stroke_col)
        else:
            vw, vh, raw = _load_tabler_paths(path)
            pts = _transform(raw, x, y, glyph_size, vw, vh)
            c.path(f"图标 · {name}", pts, fill=None, stroke=stroke_col, sw=stroke_w)

    if badge == "none":
        _emit_glyph(size)
        return
    if badge == "hub":
        from native_infographics import RIM, FROST

        with c.group(f"图标徽章 · {name}"):
            c.dot(x, y, r_badge + 2.5, RIM, WHITE, 0.9, angle=55)
            c.dot(x, y, r_badge, WHITE, ring_col if focus else stroke_col, 0.9)
            c.dot(x, y, r_badge - 2.5, soft_bg if stroke_col in TINT_BY_VIVID else FROST, WHITE, 0.7)
            _emit_glyph(size * 0.92)
        return

    with c.group(f"图标锚点 · {name}"):
        if badge == "soft":
            c.dot(
                x,
                y,
                r_badge,
                soft_bg,
                stroke_col if (focus or stroke_col in TINT_BY_VIVID) else None,
                1.35 if focus else (0.75 if stroke_col in TINT_BY_VIVID else 0),
                name="图标衬底",
            )
        elif badge == "ring":
            c.dot(
                x,
                y,
                r_badge,
                WHITE,
                ring_col,
                1.5 if focus else 1.15,
                name="图标细环",
            )
        else:
            raise ValueError(f"未知图标承托样式 '{badge}'，可选 none / soft / ring / hub")
        _emit_glyph(size * 0.9)


def draw_lead_signpost(
    c,
    text: str,
    icon_name: str | None = None,
    x: float = 41.0,
    y: float = 80.0,
    w: float = 878.0,
    size: float = 16.0,
    color: str = BODY,
    accent: str = RED,
):
    """Draw the page lead/subtitle line cleanly led by a crisp native vector icon."""
    if not icon_name:
        return c.text(x, y, w, text, size, color)
    with c.group("导语引领"):
        draw_icon(c, icon_name, x + 9, y, size=16.0, color=accent, sw=1.45, badge="none", accent=accent)
        c.text(x + 26, y, w - 26, text, size, color)


def _resolve_color(color_spec: str | None, fallback: str) -> str:
    if not color_spec:
        return fallback
    if color_spec in PALETTE:
        return PALETTE[color_spec][0]
    return color_spec


def draw_open_block(
    c,
    x: float,
    y: float,
    w: float,
    title: str,
    body: str,
    icon_name: str,
    focus: bool = False,
    align: str = "l",
    badge: str = "soft",
    title_size: float = 19.0,
    body_size: float = 14.0,
    limit: int = 2,
    color: str | None = None,
):
    """Open, card-free content block anchored by a chromatic native icon and short hairline."""
    vivid = RED if focus else _resolve_color(color, PALETTE["blue"][0])
    title_col = RED if focus else INK
    icon_sz = 24.0
    r_badge = icon_sz * 0.82
    icon_x = x + r_badge if align == "l" else x + w / 2 if align == "c" else x + w - r_badge
    title_cy = y + 60.0
    title_h = title_size * 1.42
    body_rows = lines(body, w, body_size, limit) if body else []
    body_h = body_size * 1.42 * len(body_rows)
    body_cy = title_cy + title_h / 2 + 12.0 + body_h / 2
    with c.group(f"分块 · {title}"):
        draw_icon(c, icon_name, icon_x, y, size=icon_sz, color=vivid, badge=badge, accent=RED, focus=focus)
        if align == "l":
            c.line([(x, y + 34), (x + min(42, w * 0.35), y + 34)], vivid, 2.2 if focus else 1.8, "分块引线")
            c.text(x, title_cy, w, title, title_size, title_col, True, "l")
            if body:
                c.text(x, body_cy, w, body, body_size, BODY, False, "l", limit)
        elif align == "c":
            c.line([(x + w / 2 - 18, y + 34), (x + w / 2 + 18, y + 34)], vivid, 2.2 if focus else 1.8, "分块引线")
            c.text(x, title_cy, w, title, title_size, title_col, True, "c")
            if body:
                c.text(x, body_cy, w, body, body_size, BODY, False, "c", limit)
        else:
            c.line([(x + w - min(42, w * 0.35), y + 34), (x + w, y + 34)], vivid, 2.2 if focus else 1.8, "分块引线")
            c.text(x, title_cy, w, title, title_size, title_col, True, "r")
            if body:
                c.text(x, body_cy, w, body, body_size, BODY, False, "r", limit)


def draw_peripheral_anchor(
    c,
    x: float,
    y: float,
    w: float,
    title: str,
    body: str,
    icon_name: str,
    side: str = "left",
    focus: bool = False,
    badge: str = "ring",
    title_size: float = 18.0,
    body_size: float = 14.0,
    limit: int = 2,
    color: str | None = None,
):
    """Peripheral callout block surrounding a central visual, anchored by a chromatic ringed icon."""
    align = "r" if side == "left" else "l"
    vivid = RED if focus else _resolve_color(color, PALETTE["teal"][0])
    icon_sz = 20.0
    r_badge = icon_sz * 0.82
    icon_x = x + w - r_badge if side == "left" else x + r_badge
    text_x = x if side == "left" else x + r_badge * 2 + 18
    text_w = w - (r_badge * 2 + 18)
    title_h = title_size * 1.42
    body_rows = lines(body, text_w, body_size, limit) if body else []
    body_h = body_size * 1.42 * len(body_rows)
    gap = 12.0 if body else 0.0
    total_h = title_h + gap + body_h
    title_cy = y - total_h / 2 + title_h / 2 if body else y
    body_cy = y + total_h / 2 - body_h / 2
    with c.group(f"周边分块 · {title}"):
        draw_icon(c, icon_name, icon_x, y - 2, size=icon_sz, color=vivid, badge=badge, accent=RED, focus=focus)
        c.text(text_x, title_cy, text_w, title, title_size, RED if focus else INK, True, align)
        if body:
            c.text(text_x, body_cy, text_w, body, body_size, BODY, False, align, limit)


def search_icons(query: str, limit: int = 25) -> list[str]:
    """Search aliases and bundled tabler-outline icon basenames by substring."""
    q = query.strip().lower()
    hits: list[str] = []
    for alias, target in ALIASES.items():
        if q in alias.lower() or q in target:
            entry = f"{alias} -> {target}"
            if entry not in hits:
                hits.append(entry)
    if ICON_DIR.is_dir():
        for p in sorted(ICON_DIR.glob("*.svg")):
            if q in p.stem:
                if p.stem not in hits:
                    hits.append(p.stem)
                if len(hits) >= limit:
                    break
    return hits[:limit]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="查询可用于原生 PowerPoint DrawingML 的矢量图标名")
    parser.add_argument("--search", required=True, help="中英文语义词或物件关键词，如 camera / cpu / 风险 / 趋势")
    parser.add_argument("--limit", type=int, default=25)
    args = parser.parse_args()
    matches = search_icons(args.search, args.limit)
    if not matches:
        print("未找到匹配图标，请改用具体物件词（如 camera / cpu / chart / shield / users / rocket）。")
    else:
        for item in matches:
            print(item)
