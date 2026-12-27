"""检查 PPTX 中的可编辑对象与嵌入工作簿。不能替代来源核对和 PowerPoint 抽改。"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import posixpath
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile


def relations(deck, part):
    folder, name = posixpath.split(part)
    path = f"{folder}/_rels/{name}.rels"
    if path not in deck.NameToInfo:
        return {}
    result = {}
    for rel in ET.fromstring(deck.read(path)):
        target = unquote(rel.attrib["Target"])
        path = posixpath.normpath(posixpath.join(folder, target)).lstrip("/")
        result[rel.attrib["Id"]] = (
            rel.attrib["Type"].split("/")[-1],
            None if rel.get("TargetMode") == "External" else path,
        )
    return result


def rid(node):
    return node.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")


def inherited(deck):
    for part in deck.namelist():
        if part.startswith(("ppt/slideMasters/", "ppt/slideLayouts/", "ppt/theme/")) and part.endswith(".xml"):
            yield part


def template_parts(deck):
    """Fingerprint corporate masters, layouts, themes and their relationship files."""
    parts = {p for p in deck.namelist() if p.startswith(("ppt/slideMasters/", "ppt/slideLayouts/"))
             and p.endswith((".xml", ".rels"))}
    # Creating speaker notes can add a separate notes theme, unrelated to the slides.
    themes = {file for part in parts if part.endswith(".xml")
              for kind, file in relations(deck, part).values() if kind == "theme" and file}
    return {p: sha256(deck.read(p)).digest() for p in parts | themes}


def check_chart(deck, xml, rels):
    data = xml.find(".//{*}externalData")
    if data is None:
        return False
    kind, target = rels.get(rid(data), ("", None))
    if kind != "package" or target not in deck.NameToInfo or not target.lower().endswith(".xlsx"):
        return False
    with ZipFile(BytesIO(deck.read(target))) as workbook:
        return "xl/workbook.xml" in workbook.NameToInfo and any(
            name.startswith("xl/worksheets/") and name.endswith(".xml") for name in workbook.namelist()
        )


def audit(path, starter=None, photos=()):
    trusted = set()
    if starter:
        with ZipFile(starter) as src:
            base = template_parts(src)
            size = ET.fromstring(src.read("ppt/presentation.xml")).find("{*}sldSz")
            trusted = {sha256(src.read(file)).hexdigest() for part in inherited(src)
                       for kind, file in relations(src, part).values() if kind == "image" and file}

    issues, report, counts = [], [], Counter()
    with ZipFile(path) as deck:
        main = "ppt/presentation.xml"
        presentation = ET.fromstring(deck.read(main))
        if starter:
            now = template_parts(deck)
            for part in sorted(base.keys() | now.keys()):
                if base.get(part) != now.get(part):
                    issues.append("公司母版、版式或主题与起稿不一致 " + part)
            if size is not None:
                current = presentation.find("{*}sldSz")
                if current is None or current.attrib != size.attrib:
                    issues.append("画布尺寸与起稿不一致")
        links = relations(deck, main)
        slides = [links[rid(s)][1] for s in presentation.findall("./{*}sldIdLst/{*}sldId")]
        if not slides:
            issues.append("没有可检查的幻灯片")
        if any("/webextensions/" in name.lower() for name in deck.namelist()):
            issues.append("含 Web 扩展，请移除网页组件")

        def inspect(part, label, *, template=False, chart_part=False):
            root = ET.fromstring(deck.read(part))
            rels = relations(deck, part)
            if not template and not chart_part:
                counts.update(n.tag.rsplit("}", 1)[-1] for n in root.iter())
                if starter and size is not None:
                    layouts = [p for k, p in rels.values() if k == "slideLayout"]
                    if len(layouts) != 1 or layouts[0] not in base:
                        issues.append(f"{label} 未继承公司版式")
                    if root.get("showMasterSp") in ("0", "false") or root.find("./{*}cSld/{*}bg") is not None:
                        issues.append(f"{label} 隐藏母版图形或覆盖了公司背景")
                    titles = [s for s in root.findall("./{*}cSld/{*}spTree/{*}sp")
                              if any(ph.get("type") in ("title","ctrTitle") for ph in s.findall(".//{*}ph"))]
                    if len(titles) != 1:
                        issues.append(f"{label} 请保留原生标题占位符")
                    elif titles[0].find(".//{*}ph").get("type") == "title" and titles[0].find("./{*}spPr/{*}xfrm") is not None:
                        issues.append(f"{label} 标题坐标有页内覆盖，请核对起稿")
            if chart_part and (root.tag.rsplit("}", 1)[-1] != "chartSpace" or not check_chart(deck, root, rels)):
                issues.append(f"{label} 图表缺少内嵌 XLSX 工作簿")
            used = {v for n in root.iter() for k, v in n.items() if v and "/relationships}" in k}
            for ident in sorted(used):
                kind, file = rels.get(ident, ("", None))
                if kind == "hyperlink":
                    continue
                if not file or file not in deck.NameToInfo:
                    issues.append(f"{label} {ident} 外链或缺失对象 {kind}")
                elif kind == "image":
                    digest = sha256(deck.read(file)).hexdigest()
                    msg = f"{label} {file} SHA-256={digest}"
                    if not file.lower().endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")):
                        issues.append("非原生图形 " + msg)
                    elif template and digest in trusted:
                        report.append("起稿继承 " + msg)
                    elif not template and not chart_part and digest in photos:
                        report.append("已申报照片/实测图 " + msg)
                    else:
                        issues.append("未核实图片 " + msg)
                elif kind in {"oleObject", "control", "webextension"} or (kind == "package" and not chart_part):
                    issues.append(f"{label} 嵌入对象 {file}")
            for chart in root.findall(".//{*}graphicData/{*}chart"):
                kind, file = rels.get(rid(chart), ("", None))
                if kind not in {"chart", "chartEx"} or file not in deck.NameToInfo or chart_part:
                    issues.append(f"{label} 无法解析图表 {file}")
                else:
                    inspect(file, f"{label} / {file}", chart_part=True)

        for i, part in enumerate(slides, 1):
            inspect(part, f"P{i:02d}")
        for part in inherited(deck):
            inspect(part, part, template=True)
        report.append(f"页面 {len(slides)} | 页内形状（含文字） {counts['sp']} | 连接符 {counts['cxnSp']} "
                      f"| 组合 {counts['grpSp']} | 图表 {counts['chart']} | 表格 {counts['tbl']}")
    return issues, report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pptx")
    cli.add_argument("--starter", help="经确认的公司起稿，仅豁免母版、版式与主题原图")
    cli.add_argument("--allow-photo", action="append", default=[], help="逐项核实的照片或实测图 SHA-256，可重复")
    args = cli.parse_args()
    if any(not re.fullmatch("[a-fA-F0-9]{64}", value) for value in args.allow_photo):
        cli.error("--allow-photo 需要完整的 64 位 SHA-256")
    try:
        issues, report = audit(args.pptx, args.starter, {x.lower() for x in args.allow_photo})
    except (KeyError, OSError, BadZipFile, ET.ParseError) as error:
        cli.error(f"无法核验文件结构 {error}")
    print(*report, *(f"FAIL {item}" for item in issues), sep="\n")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
