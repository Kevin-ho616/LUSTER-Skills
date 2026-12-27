"""LUSTER · iris and a schematic for the sensor, imaging lens and sample."""
from native_drawing import BODY, INK, RED, WHITE, arc, point

SUBJECT = "optical_section"


def art(c):
    x, y = 703, 282
    with c.group("光圈 · 可独立调整叶片和标尺"):
        with c.group("外圈 · 角度刻线"):
            c.dot(x, y, 231, None, "D9D9D9", .55, "外径")
            c.dot(x, y, 201, None, "9F9F9F", .6, "内径")
            for step, r, sw, color in [(1.5, 216, .45, "999999"), (7.5, 221, .85, "333333"), (30, 228, 1.2, RED)]:
                ticks = []
                for i in range(round(360/step)):
                    ticks.extend([point(x, y, 205, i*step), point(x, y, r, i*step), None])
                c.line(ticks, color, sw, "刻线组")
            for start in [5, 185]:
                c.line(arc(x, y, 236, start, start+66), RED, 1.8, "红色游标")
        with c.group("十二片光圈"):
            for i in range(12):
                a = 30*i-12
                # Each blade extends from one common opening to the outer rim.
                p = arc(x, y, 194, a, a+30) + [point(x, y, 65, a+96), point(x, y, 65, a+66)]
                c.poly(f"叶片 {i+1:02}", p, ("78000D", "DF0011", "FF5C50"), WHITE, .6, a+60)
        with c.group("光轴 · 对焦标记"):
            c.dot(x, y, 46, None, "BCBCBC", .65, "对焦环")
            c.line([(x-36, y), (x+36, y), None, (x, y-36), (x, y+36)], INK, .75, "十字轴")
            c.dot(x, y, 6, RED, WHITE, 2, "对焦点")


def diagram(c, d):
    if d.keys() - {"kind", "title", "items", "note"} or len(d["items"]) != 3:
        raise ValueError("光路示意须按传感器、镜头、样件提供三组说明")
    # The optical axis is vertical. The sample, lens and active sensor are distinct groups.
    with c.group("传感器 · 有效面"):
        c.poly("感光面基板", [(152,124),(265,91),(386,124),(273,157)],
               ("D8E2F3", "7396C4"), "38668E", .9, 30)
        c.poly("感光区域", [(181,124),(266,100),(355,124),(272,148)], "16528E")
        for i in range(1, 10):
            u = i/10
            c.line([(181+85*u,124-24*u),(272+83*u,148-24*u),
                    None,(181+91*u,124+24*u),(266+89*u,100+24*u)], "98C8ED", .45, "像素列")
    with c.group("样件 · 划痕位置"):
        c.poly("切面", [(54,394),(273,450),(488,394),(488,408),(273,465),(54,409)],
               ("ACB9C8", "75808F", "E6ECF2"))
        c.poly("表面", [(54,394),(269,339),(488,394),(273,450)], ("FFFFFF","DAE2EA","FBFCFE"),
               "93A6B9", .85, 35)
        c.line([(207,397),(249,390),(270,394),(299,390),(332,392)], RED, 2.4, "划痕")
        c.shape("采样区域", 192, 374, 157, 40, None, RED, 1, oval=True)
    with c.group("成像光束 · 仅表示方向"):
        c.poly("物方光束", [(214,394),(166,262),(371,262),(323,394)],
               ("DF001133","DF001105"), angle=90)
        c.poly("像方光束", [(166,243),(219,124),(318,124),(371,243)],
               ("DF001110","DF001130"), angle=90)
        for a,b in [(214,371),(323,166)]:
            c.line([(a,394),(b,251),(a+5 if a == 214 else a-5,124)], RED, 1.1, "成像示意线")
        c.line([(269,124),(269,394)], "BC2936", .65, "中心轴")
    with c.group("镜头 · 光学元件简图"):
        for j, y in enumerate([277,253,229]):
            c.poly("镜片外缘", arc(269,y,118,0,180,29) + arc(269,y-9,118,180,0,29),
                   ("A5BCD3","F2F8FC","698BB2","DAEEFF"), "6D8CB0", .6)
            c.shape("透镜",151,y-38,236,58,("EAF4FD76","79B9F253","FFFFFF82"),"6A96C0",1,22,True)
            c.line(arc(269,y-9,101,14,141,23),"FFFFFF",1.7,"镜片亮边")
    for (label, detail), y, a, color in zip(d["items"], (125,251,394), (386,389,489), ("16528E","16528E",RED)):
        with c.group(label + " · 引出说明"):
            c.line([(a+6,y),(556,y)], "AEB7C2", .8, "标注线")
            c.dot(a+6,y,3,color,name="定位")
            c.text(578,y-15,333,label,22,INK,True)
            c.text(578,y+24,335,detail,15,BODY)

