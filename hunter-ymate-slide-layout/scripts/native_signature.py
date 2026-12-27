"""YMATE · cyan-to-violet motion study and editable spatial capture diagram."""
from math import cos, pi, sin
from native_drawing import BODY, INK, RED, WHITE, SPECTRUM
from native_ymate_brand import _set_stroke

SUBJECT = "motion_space"


def spectrum(shape, angle):
    _set_stroke(shape._element.spPr, width_pt=shape.line.width.pt, gradient=True, angle_deg=angle)


def art(c):
    # Elliptical sections around a closed, tilted trajectory. Each section remains a PowerPoint curve.
    def section(t, a):
        r = 147 + 27*cos(3*t) + (70+21*sin(2*t))*cos(a)
        u, v = r*cos(t), r*sin(t)
        z = 59*sin(2*t+.3) + 81*sin(a)
        return 699+.91*u+.43*(.70*v-.71*z), 272-.43*u+.91*(.70*v-.71*z)

    with c.group("空间轨迹 · 按弧段调色"):
        for j in range(6):
            with c.group(f"轨迹段 {j+1}"):
                for i in range(16):
                    t = (j*16+i)*pi/48 + .58
                    ring = []
                    for k in range(4):
                        a, b = k*pi/2, (k+1)*pi/2
                        p, q, m = section(t,a), section(t,b), section(t,0)
                        if k == 0:
                            ring.append(p)
                        mid = section(t,pi)
                        center = [(m[l]+mid[l])/2 for l in (0,1)]
                        c1 = tuple(p[l]+.552285*(q[l]-center[l]) for l in (0,1))
                        c2 = tuple(q[l]+.552285*(p[l]-center[l]) for l in (0,1))
                        ring.append(c1+c2+q)
                    spectrum(c.path(f"截面 {16*j+i+1:02}", ring,
                           ("FFFFFF12","4EA8F607","8B67F617"),
                           RED, 1.65), 24+18*cos(t))


def diagram(c, d):
    if d.keys() - {"kind", "title", "items", "note"} or len(d["items"]) != 3:
        raise ValueError("空间动作示意须按关节、轨迹、地面提供三组说明")
    x = 668
    cyan, violet, grid = "0EA5B7", "7C56F2", "A7CCEB"
    with c.group("坐标空间 · 地面与投影"):
        c.poly("地面", [(445,400),(x,323),(891,400),(x,477)],
               ("E7FBFE","F2F6FF","EFE7FF"),grid,.8,22)
        for i in range(1, 12):
            u = i/12
            c.line([(445+223*u,400-77*u),(668+223*u,477-77*u),None,
                    (445+223*u,400+77*u),(668+223*u,323+77*u)], "BDD5EF", .55, "地面网格")
        for a, b in [(445,400),(668,323),(891,400)]:
            c.line([(a,b),(a,b-213)], "C0D9ED", .65, "投影轴")
        c.line([(445,187),(668,110),(891,187)], "BDD6EE", .65, "视域")
        spectrum(c.shape("活动范围", 519,350,298,100,None,RED,1.25,27,True),27)

    with c.group("手腕轨迹 · 方向示意"):
        for i in range(6):
            dy = i*3.8
            spectrum(c.path("轨迹曲线", [(476,262+dy),(460,204+dy,573,179+dy,669,253+dy),
                                (765,324+dy,888,230+dy,848,152+dy)],None,
                   RED, 2.3 if not i else .7), 10)
        for a,b in [(476,262),(848,152)]:
            c.dot(a,b,5,violet,WHITE,1.2,"轨迹端点")

    with c.group("关节与骨架 · 动作示意"):
        # Left and right limbs are editable separately from each joint marker.
        for name, line, col in [
            ("后腿",[(648,290),(610,357),(544,374),(527,388)],cyan),
            ("后臂",[(648,200),(602,251),(537,240)],cyan),
            ("脊柱",[(679,168),(670,200),(656,245),(668,291)],RED),
            ("肩线",[(648,200),(670,200),(696,208)],RED),
            ("髋线",[(648,290),(668,291),(687,292)],RED),
            ("前腿",[(687,292),(746,331),(722,405),(748,416)],violet),
            ("前臂",[(696,208),(770,220),(848,152)],violet)
        ]:
            with c.group(name):
                c.line(line, WHITE, 8, "轮廓")
                c.line(line, col, 4.5, "骨段")
                for a,b in line:
                    c.dot(a,b,5.4,col,WHITE,1.5,"关节")
        c.dot(686,151,18,SPECTRUM,WHITE,2,"头部")
    for (label, detail), y, col in zip(d["items"], (158,283,408), (RED,violet,cyan)):
        with c.group(label):
            c.text(41,y-16,330,label,24,INK,True)
            c.text(41,y+24,351,detail,15,BODY)
            c.line([(320,y-16),(400,y-16)],col,1,"索引线")
            c.dot(400,y-16,3,col,name="索引点")

