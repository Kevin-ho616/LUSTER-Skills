"""Native layouts for short, unambiguous content. Keep the catalog for richer relationships."""
from pptx.dml.color import RGBColor
from pptx.util import Pt

from native_drawing import BODY, EDGE, INK, RED, WHITE, Canvas, lines
from native_signature import art, diagram, SUBJECT


def preferred(d):
    """Only after normal catalog validation. Never drop a requested semantic field."""
    kind = d["kind"]
    items = d["items"]
    n = len(items)
    extra = d.keys() - {"kind", "title", "items", "intent", "note"}
    if kind == "matrix" and d.get("intent") in (None, "交叉") and extra <= {"columns", "cell"}:
        if 3 <= n <= 6 and 3 <= len(d["columns"]) <= 5:
            return "ruled_table"
    if kind == "flow" and d.get("intent") in (None, "顺序") and extra <= {"focus", "symbols", "links"}:
        if 3 <= n <= 5 and (not d.get("links") or {tuple(e) for e in d["links"]} == {(j, j + 1) for j in range(1, n)}):
            return "sequence"
    if kind in ("list", "agenda") and extra <= {"focus", "symbols"} and 3 <= n <= 5:
        if d.get("intent") in (None, "同级", "定位", "导览", "强调", "图标"):
            if d.get("focus") and d.get("intent") != "同级":
                return "focus_split"
            if not d.get("focus"):
                return "open_rows"


def statement(c, d):
    if d.keys() - {"kind", "title", "statement", "detail", "note"}:
        raise ValueError("主张页只接收标题、主张、说明和备注")
    art(c)
    figure = c.shapes[-1]
    scale = min(436 / figure.width.pt, 374 / figure.height.pt)
    w, h = figure.width.pt*scale, figure.height.pt*scale
    figure.left, figure.top, figure.width, figure.height = map(Pt, (695-w/2, 282-h/2, w, h))
    rows = lines(d["statement"], 399, 42, 2)
    with c.group("核心判断"):
        for j, row in enumerate(rows):
            c.text(44, 243+(j-(len(rows)-1)/2)*70, 404, row, 42, INK if j == 0 else RED, True)
        c.text(46, 361, 401, d["detail"], 16, BODY, limit=2)


def register(c, d):
    """Aligned rows. No invented priority on peer items."""
    n = len(d["items"])
    step = 365 / n
    for i, (label, detail) in enumerate(d["items"]):
        y = 287 + (i - (n - 1)/2) * step
        with c.group(f"{i+1:02} · {label}"):
            if d.get("symbols"):
                c.icon(d["symbols"][i], 64, y, 30, RED)
            else:
                c.text(41, y, 66, f"{i+1:02}", 31 if n <= 4 else 30, RED, True)
            c.text(144, y, 278, label, 26 if n <= 4 else 22, INK, True)
            c.text(452, y, 466, detail, 16, BODY, limit=2 if n <= 4 else 1)
        if i:
            c.line([(41, y-step/2), (918, y-step/2)], EDGE, .6, "行间分隔")


def spotlight(c, d):
    """A selected item and its peers. Keep the original numbering even when the focus moves."""
    k = d["focus"] - 1
    rows = d["items"]
    ids = [i for i in range(len(rows)) if i != k]
    symbols = d.get("symbols")
    with c.group("重点 · " + rows[k][0]):
        c.text(41, 184, 245, f"{k+1:02}", 92, RED, True)
        if symbols:
            c.icon(symbols[k], 338, 189, 51, RED)
        c.text(44, 290, 360, rows[k][0], 38, INK, True)
        c.text(45, 365, 356, rows[k][1], 17, BODY, limit=2)
    pitch = 346 / len(ids)
    for j, i in enumerate(ids):
        title, desc = rows[i]
        y = 290 + (j - (len(ids)-1)/2) * pitch
        with c.group(f"{i+1:02} · {title}"):
            c.text(457, y-14, 53, f"{i+1:02}", 16, BODY)
            x = 562 if symbols else 525
            if symbols:
                c.icon(symbols[i], 524, y-15, 22, BODY)
            c.text(x, y-17, 918-x, title, 21, INK, True)
            c.text(x, y+21, 918-x, desc, 14, BODY)
        if j:
            c.line([(457, y-pitch/2), (918, y-pitch/2)], EDGE, .65, "行间分隔")


def sequence(c, d):
    """A real connector between each pair of native nodes."""
    n = len(d["items"])
    pitch = 884 / n
    last = None
    for i, (title, detail) in enumerate(d["items"]):
        x = 480 + (i-(n-1)/2) * pitch
        on = i+1 == d.get("focus")
        col = RED if on else INK
        with c.group(f"阶段 {i+1} · {title}"):
            if d.get("symbols"):
                c.icon(d["symbols"][i], x, 164, 56 if on else 44, col, sw=2.3)
            else:
                c.text(x-64, 164, 128, f"{i+1:02}", 68 if on else 46, col, True, "c")
            c.text(x-pitch/2+8, 303, pitch-16, title, 22, col, True, "c")
            c.text(x-pitch/2+8, 364, pitch-16, detail, 15, BODY, False, "c", 2)
        r = 11 if on else 6
        node = c.shape(title, x-r, 242-r, 2*r, 2*r, RED if on else WHITE, RED, 2, oval=True)
        if last is not None:
            conn = c.connector(last, node)
            conn.line.width = Pt(1.8)
            conn.line.color.rgb = RGBColor.from_string(RED)
        last = node


def draw(prs, d, route):
    from native_data_pages import ledger, metric

    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
    s.shapes.title.text = lines(d["title"], 686, 28, 1)[0]
    if "symbols" in d and len(d["symbols"]) != len(d["items"]):
        raise ValueError("symbols 需按条目一一提供")
    fn = {SUBJECT: diagram, "reading": metric, "open_rows": register, "sequence": sequence,
          "focus_split": spotlight, "ruled_table": ledger, "statement": statement}[route]
    fn(Canvas(s), d)
    s._element.cSld.set("name", route)
    if d.get("note"):
        s.notes_slide.notes_text_frame.text = d["note"]
    return s
