"""Editable evidence pages. All coordinates in points on the corporate master."""

from math import isfinite

from native_drawing import BODY, INK, RED, WHITE, length, lines, sub, typeset
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_MARK
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Pt

RGB = RGBColor.from_string
SPATIAL = RED == "1E6FD9"
RULE = "DCE2EC" if SPATIAL else "D6D6D6"


def metric(c, d):
    """A selected observation and the series behind it, in one embedded workbook."""
    if d.keys() - {"kind", "title", "categories", "values", "unit", "measure", "focus", "context", "source", "note"}:
        raise ValueError("单系列观测页不接受额外关系或数据字段")
    cats, vals, focus = d["categories"], d["values"], d["focus"]
    if not 3 <= len(vals) == len(cats) <= 7 or type(focus) is not int or not 1 <= focus <= len(vals):
        raise ValueError("单系列图需 3–7 个对应观测，focus 从 1 开始")
    if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for v in vals):
        raise ValueError("此页仅适用于非负有限值")
    if any(not isinstance(t, str) or not t.strip() for t in [*cats, d["measure"], d["unit"], d["context"], d["source"]]):
        raise ValueError("请填写分类、指标、单位、观察条件与来源")
    for label, value in zip(cats, vals):
        lines(label, 482 / len(cats), 13, 1)
        lines(str(value), 482 / len(cats), 15, 1)

    k = focus - 1
    x, cx = (642, 41) if SPATIAL else (41, 354)
    value, unit = str(vals[k]), d["unit"]
    sz = min(98, int((271 - length(unit) * 23) / length(value)))
    if sz < 48:
        raise ValueError("主数值与单位过长，请使用宽栏或查阅表")
    with c.group("焦点读数 · 修改工作簿后须同步"):
        c.text(x, 140, 276, cats[k] + "  /  " + d["measure"], 17, INK, True)
        hero = c.text(x, 245, 276, value, sz, RED, True)
        hero.name = d["measure"] + " · 主数值与单位"
        run = hero.text_frame.paragraphs[0].add_run()
        run.text = " " + unit
        run.font.size, run.font.bold, run.font.color.rgb = Pt(23), True, RGB(INK)
        c.text(x, 348, 276, d["context"], 15, BODY, limit=2)
        c.text(x, 406, 276, d["source"], 12, BODY)

    data = CategoryChartData()
    data.categories = cats
    data.add_series(f'{d["measure"]}（{unit}）', vals)
    kind = XL_CHART_TYPE.LINE_MARKERS if SPATIAL else XL_CHART_TYPE.COLUMN_CLUSTERED
    frame = c.shapes.add_chart(kind, Pt(cx), Pt(111), Pt(564), Pt(344), data)
    frame.name = d["measure"] + " · 右键编辑数据"
    chart = frame.chart
    chart.has_title = chart.has_legend = False
    chart.font.name, chart.font.size, chart.font.color.rgb = "Inter Medium" if SPATIAL else "Arial", Pt(13), RGB(BODY)
    for axis in (chart.category_axis, chart.value_axis):
        axis.major_tick_mark = axis.minor_tick_mark = XL_TICK_MARK.NONE
        axis.format.line.fill.background()
    y = chart.value_axis
    y.minimum_scale = 0
    y.has_major_gridlines = True
    y.major_gridlines.format.line.color.rgb = RGB(RULE)
    y.major_gridlines.format.line.width = Pt(0.65)
    plot, series = chart.plots[0], chart.series[0]
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.show_value = True
    labels.position = XL_DATA_LABEL_POSITION.ABOVE if SPATIAL else XL_DATA_LABEL_POSITION.OUTSIDE_END
    labels.font.size, labels.font.bold, labels.font.color.rgb = Pt(15), True, RGB(INK)
    if SPATIAL:
        series.smooth = False
        series.format.line.width, series.format.line.color.rgb = Pt(2.8), RGB(RED)
        for i, point in enumerate(series.points):
            marker = point.marker
            marker.style, marker.size = XL_MARKER_STYLE.CIRCLE, 13 if i == k else 9
            marker.format.fill.solid()
            marker.format.fill.fore_color.rgb = RGB("7C56F2" if i == k else "0EA5B7")
            marker.format.line.color.rgb = RGB(WHITE)
            marker.format.line.width = Pt(1.5)
    else:
        plot.gap_width = 78
        for i, point in enumerate(series.points):
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = RGB(RED if i == k else "C0DFFA")
            point.format.line.fill.background()


def ledger(c, d):
    """Ruled native table. Index 0 is reserved for row and column headings."""
    rows = [d["columns"], *d["items"]]
    n, m = len(rows) - 1, len(rows[0])
    if not (3 <= n <= 6 and 3 <= m <= 5) or any(len(r) != m for r in rows):
        raise ValueError("请使用 3–6 行、3–5 列的等宽数据记录")
    if "cell" in d:
        r, k = d["cell"]
        if not (1 <= r <= n and 1 <= k < m):
            raise ValueError("重点格必须在数据区内")
    if any("\n" in value for row in rows for value in row):
        raise ValueError("多行参数请用可换行的查阅表")
    size = 16 if n <= 4 else 14
    widths = [max(104, 24 + max(length(v) for v in col) * size) for col in zip(*rows)]
    if sum(widths) > 877:
        raise ValueError("列内容较长，请改用宽表")
    spare = (877 - sum(widths)) / m
    row_height = min(90, 318 / n)
    height = 46 + row_height * n
    frame = c.shapes.add_table(n + 1, m, Pt(41), Pt(288 - height / 2), Pt(877), Pt(height))
    frame.name = "查阅表 · " + d["title"]
    table = frame.table
    table.first_row = table.horz_banding = False
    for j, col in enumerate(table.columns):
        col.width = Pt(widths[j] + spare)
    for i, row in enumerate(rows):
        table.rows[i].height = Pt(row_height if i else 46)
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            selected = d.get("cell") == [i, j]
            props = cell._tc.get_or_add_tcPr()
            for side in "LRTB":
                edge = i + (side == "B")
                ln = sub(props, "ln" + side, w=Pt(1.3 if edge == 1 else 0.65))
                if side in "LR" or edge == 0:
                    sub(ln, "noFill")
                else:
                    sub(sub(ln, "solidFill"), "srgbClr", val=INK if edge == 1 else RULE)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGB(("EAF3FE" if SPATIAL else "FDECEE") if selected else WHITE)
            sz = size if i else 14
            color = RED if selected else INK if not j or not i else BODY
            typeset(cell.text_frame, lines(value, widths[j] + spare - 24, sz, 1), sz, color, selected or not j or not i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Pt(11)
            cell.margin_top = cell.margin_bottom = 0
