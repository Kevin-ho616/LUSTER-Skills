"""Render starting points. Order resolves names like 'camera cable' and 'door hinge'."""
import re

# code, sRGB, metallic, roughness, recognizable part labels. Suffixes separate subparts.
ROWS = """
A06.keep - 0 .4 商标|标识|贴花|贴纸|铭牌|标签|丝印|logo|decal|label|nameplate|sticker|graphic|text
A06.red BE2938 0 .4 红条|红色饰条|red trim|red stripe
B05.stop C72620 0 .31 急停按钮|急停头|急停开关|急停|emergency stop|e stop|estop
B05.guard EDB41D 0 .34 急停护圈|急停护罩|yellow collar|stop guard
C04 252831 0 .74 密封条|密封圈|防尘罩|风琴罩|折叠护罩|胶条|橡胶垫|脚垫|gasket|seal|bellows|rubber pad
C02 C4C7CA 1 .33 螺钉|螺丝|螺栓|螺母|紧固件|沉头|垫圈|垫片|合页|铰链|screw|bolt|washer|nut|hinge|fastener
G05.plug C6C9CA 1 .26 金属插头|接插件外圈|connector ring
G05 282A2F 0 .55 线缆|电缆|线束|电线|连接器|接线座|插头|cable|wire|harness|connector|plug|camera cable|motor cable|sensor cable
G03.fit C8CAC9 1 .26 快插|气管接头|气动接头|气嘴|fitting|coupler
G03 608A9F 0 .34 气管|软管|气路|tube|hose|air line
G02.rod CBCED1 1 .15 活塞杆|镀铬杆|piston rod|chrome rod
F03.glass E5EEFA 0 .035 镜片|光学玻璃|lens glass|lens element|front optic
F03 24262A 0 .41 相机镜头|camera lens|镜筒|调焦环|镜头|lens barrel|lens|focus ring
F05 D7E0E7 0 .07 被检玻璃|被测玻璃|显示模组|样屏|glass sample|display module
B02 865648 0 .13 茶色|棕窗|茶玻|amber window|bronze glass|brown glass|tinted brown
B03 101419 0 .06 显示器|显示屏|触摸屏|液晶屏|触控屏|屏幕|monitor|touchscreen|touch screen|display|screen|hmi
B01 566270 0 .105 观察窗|观察玻璃|玻璃窗|视窗|防护玻璃|亚克力窗|玻璃门|烟灰玻璃|窗玻璃|黑色玻璃|防护窗|透明窗|玻璃|window|glass|smoked acrylic
B06 D3D8DD 0 .2 塔灯|警示灯|指示灯|信号灯|三色灯|灯条|灯带|stack light|tower light|signal light|indicator|beacon
B05 34363C 0 .32 按钮|按键|旋钮|开关|button|switch|knob
B04 BDC2C9 1 .34 控制面板|操作面板|按钮面板|按键面板|控制板面|control panel|button panel
C06 28292D 0 .65 脚轮|轮胎|万向轮|caster|castor|tire
C05 C5C8CC 1 .24 脚杯|脚盘|调整脚|调平脚|调节脚|地脚|支撑脚|脚蹄|leveling foot|levelling foot|machine foot|foot|feet
C01 C7CACE 1 .30 拉手|门锁|把手|门把|锁芯|handle|latch|door lock
C03 E0E2E6 0 .42 支臂|悬臂|键盘托|键盘架|显示器支架|keyboard tray|support arm|monitor arm
C03.keys 292B30 0 .48 键帽|键盘|鼠标|keyboard|mouse
E03 2C3035 0 .53 拖链|坦克链|drag chain|cable carrier|energy chain
E04.rubber 353739 0 .66 包胶辊|胶轮|rubber roller
E04 C3C8CE 1 .26 滚轮|辊筒|滚筒|输送辊|roller
E05.wheel D0D4D8 1 .33 带轮|pulley
E05 21242A 0 .66 同步带|皮带|timing belt|drive belt
E06 494C52 0 .61 吸盘|软垫|suction cup|vacuum cup
E01 23514B 0 .62 输送带|传送带|输送皮带|conveyor belt|transport belt|conveyor
E02 373B40 0 .5 载盘|托盘|料盘|载具|定位槽|carrier tray|pallet|tray
F01 1C1F24 0 .74 遮光|暗箱|暗室|暗腔|黑腔|内壁|内衬|光阑|baffle|inner wall|dark chamber|liner
F02 282C32 0 .39 工业相机|相机|摄像头|camera
F04 E1E4E5 0 .42 扩散片|扩散板|检测光源|环形光|条形光|diffuser|ring light|backlight
F06 3A3C40 0 .39 大理石|花岗岩|花岗石|granite
G01 C7C9C8 1 .26 过滤杯|过滤器|调压阀|气源|油雾器|阀块|regulator|air filter|valve
G02 DDE0E2 1 .40 气缸|缸体|缸筒|air cylinder|pneumatic cylinder|actuator
G04 373D45 0 .46 伺服|电机|马达|减速机|motor|servo|gearbox
G06.pcb 205140 0 .34 电路板|线路板|pcb|circuit board
G06 C6C9CD 0 .48 端子|线槽|断路器|接触器|电控元件|terminal|breaker|relay|plc
D05 C0C4CA 1 .21 丝杠|丝杆|轴承|滚珠|ball screw|ballscrew|lead screw|bearing
D04 C5C9CD 1 .21 导轨|滑块|滑轨|直线轨|滑杆|rail|guideway|linear guide|slider
D06 C4C8CD 1 .32 不锈钢|工作台面|钢板|stainless|worktop|steel plate
D03 C9CDD1 1 .26 转盘|转台|圆柱|心轴|主轴|光轴|法兰|turntable|spindle|shaft|flange|rotary table
D02 282D34 0 .44 底座|滑台|滑座|黑色氧化|黑氧化|黑色阳极|黑色底板|black anodized|stage|base block|baseplate
D01 E3E6E8 1 .36 夹具|治具|夹爪|夹块|支承块|定位块|安装板|支架|铝板|相机支架|镜头支架|电机支架|camera bracket|motor mount|机加工|machined|fixture|jig|clamp|gripper|bracket|mounting plate
A05 E0E2E4 0 .51 风罩|风机罩|风扇罩|通风口|格栅|百叶|散热口|过滤网|vent|grille|louver|filter cover
A04 E8EAEC 1 .35 铝型材|型材|铝框|铝梁|铝架|铝合金框|extrusion|profile|aluminum frame|aluminium frame|t slot
A03 383C42 0 .49 深色舱|深灰门板|深灰立柱|深灰|石墨灰|深色门|黑色面板|dark panel|graphite|charcoal
A02 CFD3D8 0 .39 银灰|银白|银色罩|silver housing|silver cover|silver paint
A01 E3E5E8 0 .46 钣金|门板|柜门|顶板|侧板|侧封|外壳|罩壳|机柜|顶盖|上罩|底板|防护罩|底柜|面板|白色|机罩|箱体|cabinet|enclosure|housing|side panel|panel|cover|door|sheet metal|white paint
"""
PRESETS = {}
RULES = []
for row in ROWS.strip().splitlines():
    key, color, metal, rough, labels = row.split(' ',4)
    PRESETS[key]=(color,float(metal),float(rough))
    words = [re.escape(s) if not s.isascii() else r'(?<![a-z])'+re.escape(s)+r'(?:s)?(?![a-z])' for s in labels.split('|')]
    RULES.append((key,re.compile('|'.join(words))))
# Prefer specific phrases, then rule order. Keep names with Latin camel case searchable.
def normal(s):
    return re.sub('[^a-z0-9一-鿿]+',' ',re.sub('([a-z])([A-Z])',r'\1 \2',s).lower()).strip()

def named(s):
    s=normal(s)
    hits=[(m.end()-m.start(),-i,k,m[0]) for i,(k,rx) in enumerate(RULES) if (m:=rx.search(s))]
    for _,_,k,match in hits:
        if k=='A06.keep':return k,match
    return max(hits)[2:] if hits else (None,'')

def shape(size,center,near_edge):
    """Normalized extents and relative center are weak evidence only."""
    x,y,z=sorted(size)
    if y>.18 and x<.09*y and near_edge: return 'A01','外围大薄板'
    if z>.27 and y<z*.13 and x>y*.45: return ('A04','外围长框件') if near_edge else ('D04','内部细长件')
    if center[2]<.08 and z<.105 and y>.015: return 'C05','底部小支承候选'
    return None,'依据不足'
