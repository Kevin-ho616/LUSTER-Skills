"""Material presets, spatial assembly topology analyzer, and studio lighting rigs.

Shared across headless Blender (Cycles) and Cinema 4D (Standard / Redshift / Octane).
Pure Python standard library so both DCC runtimes load the exact same rules.
"""
from collections import Counter, defaultdict
import math
import re

# code, sRGB hex, metallic, roughness, pipe-separated labels.
# Longest match wins; row order breaks equal-length ties.
ROWS = """
A06.keep - 0 .40 商标|标识|贴花|贴纸|铭牌|标签|丝印|标牌|警示标|安全标|铭文|二维码|条码|logo|decal|label|nameplate|sticker|graphic|text|warning label|badge|emblem
A06.red BE2938 0 .38 红条|红色饰条|红腰线|防撞包边|红色包边|red trim|red stripe|accent stripe
B05.stop C72620 0 .30 急停按钮|急停头|急停开关|急停|安全红|emergency stop|e stop|estop
B05.guard EDB41D 0 .33 急停护圈|急停护罩|安全黄|黄底座|电源黄座|yellow collar|stop guard|loto base
B05.power D43820 0 .30 主电源开关|隔离开关|总电源开关|旋转断路器|电源旋钮|main switch|disconnect switch|rotary disconnect
B05.socket 23262B 0 .48 维护插座|防水插座|检修插座|网口插座|航空插座盒|service port|maintenance socket|socket cover
B05.curtain 24272D .2 .38 安全光幕|安全光栅|光幕传感器|保护光栅|light curtain|safety grating
B06.strip F5B841 0 .22 状态灯带|顶冠灯带|顶冠灯条|氛围灯带|长条指示灯|led strip|status strip|status light bar
F07.ruby B8143A 0 .03 红宝石测针|红宝石球|红宝石|测针球头|测球|ruby tip|ruby ball|stylus ruby
F07.probe CED3D8 1 .17 接触式测头|位移传感头|高精度测头|千分表|测针杆|测杆|探针杆|touch probe|contact probe|lvdt|stylus stem
F06.ceramic EEF0F2 0 .20 氧化铝陶瓷|微孔陶瓷|陶瓷吸盘|陶瓷载台|白陶瓷|陶瓷杆|碳化硅陶瓷|porous ceramic|alumina ceramic|ceramic chuck|ceramic stage
G06.gold D9A938 1 .20 镀金探针|金手指|探针卡|测试探针|镀金触点|pogo pin|probe card|gold contact|gold pin
H01 353B43 .45 .35 压电喷射阀|喷射阀|点胶阀|螺杆阀|涂布阀|涂布头|点胶头|dispensing valve|jetting valve|jet valve|coating head
H02.amber 733D1E 0 .18 琥珀胶筒|茶色胶筒|防uv胶筒|防紫外胶筒|amber syringe|uv syringe|amber barrel
H02.black 1D2024 0 .28 黑胶筒|避光胶筒|遮光胶筒|black syringe|opaque barrel
H02.clear E5E9ED 0 .30 点胶筒|注射器|储胶筒|针筒|胶筒|流体筒|syringe barrel|syringe|fluid cartridge|dispensing barrel
H03.needle CFD4D9 1 .14 点胶针头|鲁尔针头|毛细针头|点胶嘴|针头|针嘴|鲁尔接头|dispensing needle|luer needle|nozzle tip
H04.ptfe ECEEF0 0 .45 聚四氟乙烯|铁氟龙|擦胶块|刮胶块|清洁吸嘴座|擦胶台|ptfe|teflon|wiper block
H04.tube E2E6EA 0 .30 铁氟龙管|输胶管|流体软管|蠕动管|供胶管|ptfe tube|fluid line|glue tube
H05.uv 20242A .22 .38 uv固化头|uv灯头|固化灯箱|激光加工头|激光切割头|激光焊接头|振镜头|uv curing|uv head|laser head|galvo head
H06.copper C87548 1 .24 导电铜排|水冷铜块|热压焊头|加热铜块|紫铜|红铜|热压头|copper block|copper busbar|heater block|thermode
H06.brass CCA349 1 .25 黄铜接头|黄铜喷嘴|铜螺母|铜衬套|黄铜|铜套|brass nozzle|brass fitting|bronze bushing|brass
C04 23262E 0 .74 防震橡胶|减振胶垫|折叠护罩|风琴护罩|密封胶条|密封条|密封圈|防尘罩|风琴罩|波纹管|护线套|胶条|橡胶垫|脚垫|橡胶|gasket|seal|bellows|rubber pad|elastomer
C01.dark 25282E .2 .48 黑色合页|黑合页|锌合金合页|黑色拉手|塑料门把|black hinge|black handle|dark latch
C02 C4C7CA 1 .31 内六角螺钉|沉头螺钉|紧固件|重型合页|定位销|螺钉|螺丝|螺栓|螺母|沉头|垫圈|垫片|合页|铰链|卡簧|挡圈|五金|screw|bolt|washer|nut|hinge|fastener|dowel pin|rivet
G05.plug C6C9CA 1 .26 航空插头|金属插头|接插件外圈|connector ring|aviation plug
G05 282A2F 0 .55 相机线缆|电机线缆|传感线缆|线缆|电缆|线束|电线|连接器|接线座|插头|cable|wire|harness|connector|plug|camera cable|motor cable|sensor cable
G03.fit C8CAC9 1 .24 快插接头|气管接头|气动接头|快插|气嘴|气动快插|pneumatic fitting|push fitting|fitting|coupler
G03 4E82A6 0 .32 pu气管|气压软管|气管|软管|气路|pneumatic tube|air hose|air line|tube|hose
G01.cup DFE7EE 0 .07 透明滤杯|滤水杯|视液杯|储水杯|filter bowl|pc bowl|sight glass
G02.rod D0D4D8 1 .13 镀铬活塞杆|活塞杆|镀铬杆|气缸杆|piston rod|chrome rod
F03.glass D6E8F8 0 .025 光学镜片|镀膜镜片|前镜片|保护镜片|滤光片|分光棱镜|镜片|lens glass|lens element|front optic|optical filter|prism
F03.tele 1C1E23 .18 .38 远心镜头|双远心镜头|同轴远心镜筒|远心物镜|telecentric lens|telecentric
F03 212328 .10 .40 工业镜头|相机镜头|调焦环|光圈环|镜筒|镜头|camera lens|lens barrel|focus ring|lens
F05 D4DEE8 0 .05 被检玻璃|被测玻璃|显示模组|玻璃基板|硅晶圆|晶圆|样屏|背光板|glass sample|display module|wafer|glass substrate|fpc sample
B01.clear EDF3F8 0 .04 高透推拉门|无色透明窗|高透防护窗|无色玻璃|高透玻璃|清玻|透明推拉窗|透明防护门|透明亚克力|亚克力_透明|clear glass|clear window|sliding glass|transparent door|clear acrylic
B01.frost CFD6DE 0 .34 磨砂观察窗|磨砂玻璃|雾面亚克力|毛玻璃|雾面窗|frosted glass|frosted window|matte acrylic
B01.dark 1C2026 0 .08 深烟观察窗|深烟黑窗|高遮光窗|暗黑玻璃|黑玻|dark smoked window|black glass
B02 5E3222 0 .10 防uv观察窗|琥珀观察窗|激光防护窗|防紫外窗|黄光窗|茶色窗|琥珀窗|茶色|棕窗|茶玻|amber window|uv window|laser safety glass|bronze glass|brown glass|tinted brown
B03.bezel 1E2126 0 .46 显示器边框|工控屏边框|深黑边框|工控机面板|深黑拉丝面板|monitor bezel|screen frame|ipc panel
B03 0D1015 0 .055 高亮玻璃屏|工业显示器|触控显示屏|显示器|显示屏|触摸屏|液晶屏|触控屏|工控屏|屏幕|monitor|touchscreen|touch screen|display|screen|hmi
B01 4E5864 0 .09 烟灰观察窗|亚克力视窗|观察窗|观察玻璃|玻璃窗|视窗|防护玻璃|亚克力窗|玻璃门|烟灰玻璃|窗玻璃|黑色玻璃|防护窗|透明窗|玻璃|window|glass|smoked acrylic
B06 D3D8DD 0 .16 多色塔灯|信号塔灯|三色警示灯|塔灯|警示灯|指示灯|信号灯|三色灯|灯条|灯带|stack light|tower light|signal light|indicator|beacon
B05 34363C 0 .30 双手启动按钮|启动按钮|复位按钮|功能按钮|按钮|按键|旋钮|开关|pushbutton|button|switch|knob
B04 BDC2C9 1 .33 拉丝控制面板|金属操作面板|控制面板|操作面板|按钮面板|按键面板|控制板面|control panel|button panel|operator panel
C06.fm AEB4BC .55 .38 一体福马轮|水平调节脚轮|福马轮|footmaster|leveling caster
C06.clean E5E7EA 0 .48 洁净尼龙轮|白色尼龙轮|白脚轮|尼龙轮|white caster|nylon wheel|cleanroom caster
C06 26282C 0 .64 万向脚轮|聚氨酯轮|脚轮|轮胎|万向轮|caster|castor|tire|wheel
C05 CACED2 1 .21 不锈钢调平脚|调平蹄脚|脚杯|脚盘|调整脚|调平脚|调节脚|地脚|支撑脚|脚蹄|蹄脚|leveling foot|levelling foot|machine foot|foot|feet
C01 C7CACE 1 .29 嵌入式拉手|拉手五金|门锁拉手|拉手|门锁|把手|门把|锁芯|搭扣|handle|latch|door lock
C03 E0E2E6 0 .42 显示器悬臂|折叠支臂|键盘托盘|支臂|悬臂|键盘托|键盘架|显示器支架|keyboard tray|support arm|monitor arm
C03.keys 26292E 0 .50 机械键盘|工业键鼠|键帽|键盘|鼠标|腕托|keyboard|mouse|keycap
E03 2A2E33 0 .52 工程塑料拖链|坦克拖链|拖链|坦克链|穿线链|drag chain|cable carrier|energy chain
E04.mirror DCE1E6 1 .08 镀硬铬镜面辊|超精镜面辊|幅面导辊|镜面导辊|镜面辊|镀铬辊|张力辊|mirror roller|chrome roller|web guide roller
E04.rubber 323539 0 .65 聚氨酯包胶辊|丁腈包胶辊|牵引压辊|展平胶辊|包胶辊|胶轮|压辊|rubber roller|nip roller|pu roller
E04 C5C9CF 1 .24 不锈钢滚筒|输送滚筒|滚轮|辊筒|滚筒|输送辊|導辊|roller|conveyor roller
E05.wheel D0D4D8 1 .33 同步带轮|金属带轮|带轮|timing pulley|pulley
E05 21242A 0 .66 齿形同步带|同步带|传动皮带|皮带|timing belt|drive belt
E06 464A50 0 .58 真空硅胶吸盘|蜘蛛手吸嘴|防碰软垫|吸盘|吸嘴|软垫|suction cup|vacuum cup|vacuum pad
E01 265048 0 .60 防静电输送带|pvc输送带|墨绿皮带|输送带|传送带|输送皮带|conveyor belt|transport belt|conveyor
E02.esd 1F2125 0 .44 防静电电木|黑色电木|合成石治具|碳纤载板|工程塑胶_哑光黑|工程塑胶|哑光黑塑胶|电木|合成石|防静电板|esd plate|bakelite|peek|pom|delrin|black plastic
E02.mag D5D9DE 1 .34 卡匣插槽架|弹匣料仓|多层料匣|卡匣|弹匣|料匣|插槽仓|cassette|magazine rack|slot rack
E02 35393E 0 .48 精密载盘|定位料盘|载盘|托盘|料盘|载具|定位槽|carrier tray|pallet|tray
F01 17191D 0 .82 光学遮光板|消光黑内壁|遮光风琴帘|遮光|暗箱|暗室|暗腔|黑腔|内壁|内衬|光阑|挡光板|baffle|inner wall|dark chamber|light shield|liner
F02 24282E .15 .38 3d线激光轮廓仪|光谱共焦传感器|线阵工业相机|面阵工业相机|线阵相机|线扫相机|面阵相机|工业相机|轮廓仪|激光传感器|相机|摄像头|line scan camera|laser profiler|confocal sensor|camera|basler|cognex|keyence|hikrobot
F04.lit F4F8FF 0 .28 点亮背光源|高亮条形背光|工作态光源|发光扩散板|lit backlight|active light source
F04 E4E7E9 0 .38 积分球光源|同轴光源|环形光源|条形背光|乳白扩散片|扩散片|扩散板|检测光源|环形光|条形光|背光源|diffuser|ring light|backlight|coaxial light|dome light
F06 34373B 0 .34 天然花岗岩|精密大理石|济南青基座|气浮花岗石|大理石|花岗岩|花岗石|石材基座|granite|granite base|air bearing stage
G01 C7C9C8 1 .25 气源三联件|空气过滤器|减压调压阀|电磁阀岛|过滤杯|过滤器|调压阀|气源|油雾器|阀块|电磁阀|frl|regulator|air filter|manifold|valve
G02 DCE0E3 1 .38 平行气爪|手指气缸|滑台气缸|薄型气缸|无杆气缸|真空发生器|气缸|气爪|缸体|缸筒|cdq2|mxq|mhz2|hfz|air cylinder|pneumatic cylinder|air gripper|actuator
G04 32373F .10 .45 伺服减速电机|直驱dd马达|音圈电机|直线电机|步进电机|伺服电机|伺服|电机|马达|减速机|servo motor|stepper motor|voice coil|direct drive|motor|servo|gearbox
G06.pcb 1F5240 0 .32 印刷电路板|控制电路板|电路板|线路板|pcb|circuit board
G06 B8BDC4 0 .46 工控机机身|深钢灰机身|电控元件|浅灰工程塑胶|配电导轨|断路器|接触器|驱动器|开关电源|工控机|端子|线槽|继电器|terminal|breaker|relay|plc|ipc chassis|din rail
D05.mic CFD4D9 1 .24 千分尺微分头|测微头|千分尺|微分头|micrometer head|micrometer
D05 C2C6CC 1 .20 精密滚珠丝杠|角接触轴承|滚珠丝杆|联轴器|轴承座|丝杠|丝杆|轴承|滚珠|sfu|dfu|bsh|ball screw|ballscrew|lead screw|bearing|coupling
D04.block 23523B 0 .44 导轨滑块本体|工业深绿|滑块端盖|防尘刮油片|slider cap|wiper block|hiwin green
D04 C8CCD0 1 .18 精磨镀铬钢|交叉滚子导轨|直线导轨|导轨轴芯|导轨|滑块|滑轨|直线轨|滑杆|hgw|hgh|egh|mgn|ssr|shs|linear guide|guideway|cross roller|rail|slider
D06 C6CACF 1 .30 拉丝不锈钢|喷砂不锈钢|不锈钢接液盘|不锈钢工作面|底座钢板|不锈钢|工作台面|接液盘|接料槽|溜槽|钢板|stainless steel|stainless|drip tray|worktop|steel plate
D03 CACED2 1 .24 精密分度转盘|基准标定柱|导向光轴|镀铬光杆|转盘|转台|圆柱|心轴|主轴|光轴|法兰|indexing table|rotary table|turntable|spindle|shaft|flange
D01.hard 6A6B67 .78 .38 硬质阳极氧化|硬氧钛灰铝|硬质阳极铝|硬质氧化|钛灰铝|枪灰铝|hard anodized|titanium anodized
D02 252930 .18 .43 光学结构件_黑阳极铝|黑色阳极氧化|哑黑微调滑台|交叉滚子滑台|燕尾滑台|黑阳极铝|黑色氧化|黑氧化|黑色阳极|黑阳极|黑色底板|微调滑台|十字滑台|位移台|底座|滑台|滑座|black anodized|micrometer stage|linear stage|stage|base block|baseplate
D01 E1E5E8 1 .35 cnc加工件_喷砂本色铝|五轴精铣铝|喷砂本色铝|本色阳极铝块|cnc加工件|机加工铝|喷砂铝|本色铝|相机支架|镜头支架|电机支架|滑鞍|过渡板|连接板|转接板|夹具|治具|夹爪|夹块|支承块|定位块|安装板|支架|铝板|铝块|机加工|6061|7075|camera bracket|motor mount|bead blasted|cnc aluminum|machined|fixture|jig|clamp|gripper|bracket|mounting plate
A05.ffu E5E7EA 0 .45 层流净化风机|顶置过滤风箱|洁净风机箱|ffu|层流罩|净化风机|cleanroom ffu|fan filter unit
A05.fan 22252A 0 .54 轴流散热风扇|机柜散热扇|散热风扇|轴流风扇|风扇叶|dhazl|12025|12038|9225|8025|axial fan|cooling fan
A05 DFE2E5 0 .48 散热百叶_浅灰abs|风扇防尘网罩|外凸百叶罩|冲孔散热板|风罩|风机罩|风扇罩|通风口|格栅|百叶|散热口|过滤网|vent|grille|louver|filter cover
A04 E6E9EC 1 .34 本色阳极氧化铝型材|工业铝型材|铝型材_本色阳极氧化|铝型材|型材|铝框|铝梁|铝架|铝合金框|4040|4080|8080|8040|12040|extrusion|profile|aluminum frame|aluminium frame|t slot
A03.frame 23262B .15 .52 机架底座_深灰喷塑钢|方通焊接机架|重型焊接底架|深灰喷塑钢|方钢机架|焊接机架|焊接底架|方通架|welded frame|steel chassis|subframe
A03 34383F 0 .49 石墨灰舱门|深色操作舱|深钢灰门板|深色舱|深灰门板|深灰立柱|深灰|石墨灰|深色门|黑色面板|dark panel|graphite|charcoal
A02 CFD4DA .14 .37 珍珠银白金属漆|银白细纹罩壳|圆角银灰罩|银灰|银白|银色罩|silver housing|silver cover|silver paint|pearl silver
A01 E3E5E8 0 .46 spcc_灰平色_钣金|瓷白细砂钣金|静电喷粉白板|镀锌钢_洁净室机箱|spcc|冷轧板|钣金|门板|柜门|顶板|侧板|侧封|外壳|罩壳|机柜|顶盖|上罩|底板|防护罩|底柜|面板|白色|机罩|箱体|cabinet|enclosure|housing|side panel|panel|cover|door|sheet metal|white paint
"""

# Physical shader traits shared across Blender and Cinema 4D.
TRAITS = {
    "A01": {"bump": "powder"},
    "A02": {"bump": "fine_pearl", "coat": (.22, .16)},
    "A03": {"bump": "powder"},
    "A03.frame": {"bump": "powder"},
    "A04": {"aniso": .45},
    "B01": {"trans": .92, "ior": 1.49},
    "B01.dark": {"trans": .72, "ior": 1.49, "coat": (.25, .07)},
    "B01.clear": {"trans": .98, "ior": 1.51},
    "B01.frost": {"trans": .78, "ior": 1.49},
    "B02": {"trans": .88, "ior": 1.49},
    "B03": {"coat": (.36, .06)},
    "B04": {"aniso": .52},
    "B05": {"coat": (.28, .09), "tintable": True},
    "B05.stop": {"coat": (.28, .09)},
    "B05.power": {"coat": (.26, .10)},
    "B06": {"trans": .42, "ior": 1.58, "coat": (.32, .08), "tintable": True, "emit": .18},
    "B06.strip": {"coat": (.24, .10), "tintable": True, "emit": 1.65},
    "D01": {"bump": "sandblast"},
    "D01.hard": {"bump": "sandblast"},
    "D06": {"aniso": .55},
    "E01": {"tintable": True},
    "E04.mirror": {"aniso": .35},
    "E06": {"tintable": True},
    "F02": {"bump": "sandblast"},
    "F03.glass": {"trans": .97, "ior": 1.52, "coat": (.35, .03)},
    "F04.lit": {"emit": 2.10},
    "F05": {"trans": .95, "ior": 1.51},
    "F06": {"bump": "granite"},
    "F06.ceramic": {"coat": (.18, .14)},
    "F07.ruby": {"trans": .88, "ior": 1.77, "coat": (.40, .03)},
    "G01.cup": {"trans": .90, "ior": 1.58},
    "G03": {"tintable": True},
    "G06.pcb": {"tintable": True},
    "H02.amber": {"trans": .70, "ior": 1.49, "coat": (.22, .10)},
    "H02.clear": {"trans": .58, "ior": 1.49},
    "H04.tube": {"trans": .46, "ior": 1.38},
}

GLASS_KEYS = {k for k, v in TRAITS.items() if v.get("trans", 0) >= .45}
TINTABLE_KEYS = {k for k, v in TRAITS.items() if v.get("tintable")}

# Twenty-four calibrated commercial-studio & environmental scene presets: 11 Basic Studios + 4 Advanced Categories.
# Light tuple: (name, x_right, y_front, z_up, width, height, blender_power, c4d_power, rgb_tone, cast_shadow)
STUDIO_CATEGORIES = (
    (
        "basic",
        "基础商业影棚十一款（日常高频必选）",
        (
            "catalog_light",
            "pure_white",
            "basic_warm_white",
            "basic_silver_satin",
            "transparent_png",
            "basic_mid_gray",
            "basic_dark_gray",
            "dark_drama",
            "basic_royal_blue",
            "cinema_promo",
            "basic_deep_teal",
        ),
    ),
    ("mineral_color", "一、进阶矿物色与特色调性影棚", ("warm_greige", "glacier_blue", "basic_black")),
    ("material_floor", "二、真实材质地面与无缝展厅", ("showroom_gray", "micro_cement", "slate_bench", "tech_grid")),
    ("arch_light", "三、建筑光影与几何构图棚", ("cleanroom_lab", "arch_gobo", "museum_plinth")),
    ("real_env", "四、克制虚化的实景工业空间", ("cleanroom_env", "factory_hall", "optical_darkroom")),
)

STUDIOS = {
    "catalog_light": {
        "category": "basic",
        "label": "浅灰影棚（柔灰白画册默认棚）",
        "summary": "柔冷浅灰无缝商业影棚，纯漫射地面无杂乱倒影，脚底短实接地影，画册与官网主力",
        "dark": False,
        "world_color": (.80, .815, .85),
        "world_strength": .20,
        "exposure": -.02,
        "floor_base": (.425, .445, .47),
        "floor_rough": .71,
        "floor_coat": 0.,
        "floor_emit_color": (.90, .925, .97),
        "floor_fade": (.29, 2.05, .055, .47),
        "c4d_sweep_rgb": (.83, .85, .88),
        "c4d_floor_lum": (.58, .80, .86),
        "flag_strength": 2.35,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.92, 1.10, 1.45, 1.55, 1.22, 19.5, 1.22, (1.0, .977, .947), True),
            ("Right fill", 1.15, 1.02, .72, 1.15, 1.00, 5.2, .44, (.98, .99, 1.0), False),
            ("Strip", 1.22, .60, .42, .34, 1.45, 3.8, .88, (.93, .96, 1.0), False),
            ("Top edge", -.05, -.84, 1.32, 1.65, .52, 20.0, .85, (.92, .96, 1.0), True),
            ("Bounce", -.66, 1.35, -.22, 1.05, .55, 6.8, .32, (1.0, 1.0, 1.0), False),
            ("Work light", -.18, .96, .02, .64, .18, 3.3, .28, (1.0, .995, .99), False),
        ],
    },
    "pure_white": {
        "category": "basic",
        "label": "纯白影棚（高调净白商业棚）",
        "summary": "纯净高调纯白商业影棚（#F9FAFC ~ #FFFFFF），内置双侧负补光黑卡防银铝与镀铬件泛白",
        "dark": False,
        "world_color": (.94, .955, .98),
        "world_strength": .32,
        "exposure": -.06,
        "floor_base": (.68, .70, .73),
        "floor_rough": .82,
        "floor_coat": 0.,
        "floor_emit_color": (.985, .99, 1.0),
        "floor_fade": (.24, 1.55, .14, .94),
        "c4d_sweep_rgb": (.96, .97, .98),
        "c4d_floor_lum": (.68, .94, .97),
        "flag_strength": 2.50,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.90, 1.12, 1.42, 1.65, 1.30, 19.0, 1.18, (1.0, .985, .965), True),
            ("Fill", 1.05, 1.05, .85, 1.25, 1.15, 7.8, .56, (.97, .985, 1.0), False),
            ("Strip", 1.28, .48, .45, .32, 1.45, 4.2, .86, (.93, .96, 1.0), False),
            ("Top edge", -.04, -.82, 1.36, 1.70, .55, 18.5, .80, (.94, .97, 1.0), True),
            ("Work light", -.16, .95, .02, .66, .20, 3.6, .30, (1.0, .995, .99), False),
        ],
    },
    "basic_warm_white": {
        "category": "basic",
        "label": "暖白象牙影棚（柔暖奶油白画册棚）",
        "summary": "柔暖象牙白/奶油白商业影棚（#EFECE6 ~ #F8F5EF），去除冷白生硬感，配双侧负补光黑卡呈现高端画册亲和质感",
        "dark": False,
        "world_color": (.95, .925, .885),
        "world_strength": .28,
        "exposure": -.05,
        "floor_base": (.68, .655, .615),
        "floor_rough": .76,
        "floor_coat": 0.,
        "floor_emit_color": (.97, .945, .90),
        "floor_fade": (.26, 1.75, .10, .78),
        "c4d_sweep_rgb": (.94, .92, .88),
        "c4d_floor_lum": (.64, .89, .94),
        "flag_strength": 2.45,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.92, 1.12, 1.42, 1.62, 1.28, 19.5, 1.20, (1.0, .972, .936), True),
            ("Fill", 1.08, 1.04, .82, 1.25, 1.12, 7.6, .54, (.99, .978, .960), False),
            ("Strip", 1.26, .50, .44, .32, 1.45, 4.4, .88, (.97, .975, .99), False),
            ("Top edge", -.05, -.82, 1.36, 1.68, .54, 19.0, .82, (.99, .975, .955), True),
            ("Work light", -.16, .95, .02, .66, .20, 3.6, .30, (1.0, .992, .982), False),
        ],
    },
    "basic_silver_satin": {
        "category": "basic",
        "label": "亮银白倒影影棚（高调丝缎微反棚）",
        "summary": "高调亮银白无缝影棚配细腻丝缎地面微反射（R 0.22），在白亮底上清晰映出底框与脚杯柔和倒影，发布会白底大片经典",
        "dark": False,
        "world_color": (.86, .88, .91),
        "world_strength": .24,
        "exposure": -.02,
        "floor_base": (.58, .61, .65),
        "floor_rough": .22,
        "floor_coat": .26,
        "floor_emit_color": (.92, .94, .97),
        "floor_fade": (.30, 2.05, .068, .58),
        "c4d_sweep_rgb": (.87, .89, .92),
        "c4d_floor_lum": (.60, .82, .90),
        "flag_strength": 2.60,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.94, 1.08, 1.42, 1.52, 1.20, 20.0, 1.22, (1.0, .982, .958), True),
            ("Right fill", 1.14, 1.00, .70, 1.15, 1.00, 6.0, .48, (.97, .985, 1.0), False),
            ("Overhead", .0, .06, 1.62, 1.75, .74, 13.5, .74, (.94, .97, 1.0), True),
            ("Strip", 1.25, .52, .44, .30, 1.48, 4.8, .92, (.92, .96, 1.0), False),
            ("Top edge", -.05, -.84, 1.34, 1.66, .50, 19.0, .84, (.94, .97, 1.0), True),
            ("Work light", -.16, .94, .03, .64, .18, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "transparent_png": {
        "category": "basic",
        "label": "透明底影棚 PNG（免抠带柔和接地影）",
        "summary": "商业影棚级中性柔光 + 负补光黑卡 + Shadow Catcher 接地影，一键直出 16 位 RGBA 透明 PNG，零白边锯齿",
        "dark": False,
        "transparent": True,
        "world_color": (.94, .955, .98),
        "world_strength": .36,
        "exposure": .08,
        "floor_base": (.68, .70, .73),
        "floor_rough": .88,
        "floor_coat": 0.,
        "floor_emit_color": (.985, .99, 1.0),
        "floor_fade": (.24, 1.55, .14, .94),
        "c4d_sweep_rgb": (.96, .97, .98),
        "c4d_floor_lum": (.68, .94, .97),
        "flag_strength": 2.55,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.90, 1.12, 1.42, 1.65, 1.30, 20.5, 1.22, (1.0, .985, .965), True),
            ("Fill", 1.05, 1.05, .85, 1.30, 1.18, 9.2, .60, (.97, .985, 1.0), False),
            ("Floor bounce", -.15, 1.25, -.28, 1.45, .62, 8.5, .36, (1.0, 1.0, 1.0), False),
            ("Strip", 1.28, .48, .45, .32, 1.45, 4.4, .88, (.93, .96, 1.0), False),
            ("Top edge", -.04, -.82, 1.36, 1.70, .55, 19.0, .82, (.94, .97, 1.0), True),
            ("Work light", -.16, .95, .02, .66, .20, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "basic_mid_gray": {
        "category": "basic",
        "label": "标准中灰影棚（德系中性中灰棚）",
        "summary": "经典德系 50% 中性中灰无缝漫射棚（#8E949E ~ #AAB0B9），无镜面干扰，同时兼顾白漆与黑色机构部件轮廓分离度",
        "dark": False,
        "world_color": (.42, .435, .46),
        "world_strength": .22,
        "exposure": .05,
        "floor_base": (.26, .27, .285),
        "floor_rough": .68,
        "floor_coat": 0.,
        "floor_emit_color": (.46, .475, .50),
        "floor_fade": (.32, 2.25, .045, .28),
        "c4d_sweep_rgb": (.56, .58, .61),
        "c4d_floor_lum": (.44, .56, .66),
        "flag_strength": 2.65,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.94, 1.06, 1.40, 1.42, 1.16, 21.0, 1.24, (1.0, .98, .955), True),
            ("Right fill", 1.14, .98, .66, 1.12, .96, 6.2, .48, (.96, .98, 1.0), False),
            ("Strip", 1.25, .52, .44, .30, 1.48, 5.4, .94, (.91, .96, 1.0), False),
            ("Top edge", -.05, -.86, 1.34, 1.65, .48, 19.5, .86, (.92, .96, 1.0), True),
            ("Bounce", -.60, 1.32, -.18, 1.05, .55, 5.6, .28, (1.0, 1.0, 1.0), False),
            ("Work light", -.16, .92, .03, .62, .18, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "basic_dark_gray": {
        "category": "basic",
        "label": "深灰影棚（沉稳深炭灰商业棚）",
        "summary": "商业影棚级深炭灰渐变场（#303640 ~ #4C5564），配中心柔光追光池、丝缎微反射暗灰地面（R 0.30）与双侧冷银轮廓光",
        "dark": True,
        "world_color": (.165, .180, .205),
        "world_strength": .26,
        "exposure": .06,
        "floor_base": (.105, .115, .130),
        "floor_rough": .30,
        "floor_coat": .16,
        "floor_emit_color": (.23, .255, .295),
        "floor_fade": (.24, 2.35, .095, .145),
        "c4d_sweep_rgb": (.26, .28, .32),
        "c4d_floor_lum": (.24, .30, .40),
        "flag_strength": 3.20,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.90, 1.04, 1.38, 1.24, 1.06, 20.0, 1.24, (1.0, .978, .950), True),
            ("Right strip", 1.22, .42, .46, .26, 1.50, 8.6, 1.12, (.88, .94, 1.0), False),
            ("Left rim", -1.10, -.64, .76, .28, 1.42, 10.6, 1.06, (.90, .95, 1.0), True),
            ("Top rim", .02, -.88, 1.38, 1.64, .42, 22.5, 1.12, (.90, .95, 1.0), True),
            ("Bounce", .54, 1.28, -.14, 1.05, .55, 4.8, .30, (.94, .96, 1.0), False),
            ("Work light", -.15, .90, .03, .58, .18, 4.6, .40, (1.0, .992, .98), False),
        ],
    },
    "dark_drama": {
        "category": "basic",
        "label": "黑底旗舰影棚（深曜石暗调商业棚）",
        "summary": "深曜石暗黑商业影棚，脚底克制冷灰追光池 + 丝缎半镜面黑台面（R 0.22）+ 双侧冷银刀刻轮廓光，发布会 KV 首选",
        "dark": True,
        "world_color": (.035, .042, .056),
        "world_strength": .13,
        "exposure": .06,
        "floor_base": (.040, .046, .058),
        "floor_rough": .22,
        "floor_coat": .28,
        "floor_emit_color": (.15, .185, .24),
        "floor_fade": (.18, 2.10, .085, .005),
        "c4d_sweep_rgb": (.080, .090, .112),
        "c4d_floor_lum": (.10, .09, .18),
        "flag_strength": 3.35,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.88, .98, 1.32, 1.08, .96, 19.2, 1.24, (1.0, .975, .945), True),
            ("Right strip", 1.18, .35, .46, .24, 1.52, 9.6, 1.18, (.86, .93, 1.0), False),
            ("Left rim", -1.12, -.62, .72, .26, 1.42, 11.8, 1.14, (.88, .94, 1.0), True),
            ("Top rim", .04, -.92, 1.36, 1.62, .38, 24.5, 1.20, (.88, .94, 1.0), True),
            ("Bounce", .55, 1.28, -.15, 1.00, .50, 3.8, .25, (.90, .94, 1.0), False),
            ("Work light", -.14, .86, .04, .52, .16, 5.1, .44, (1.0, .99, .97), False),
        ],
    },
    "basic_royal_blue": {
        "category": "basic",
        "label": "科技宝蓝影棚（企业钴蓝商业棚）",
        "summary": "正统明亮的企业科技钴蓝/宝蓝渐变商业棚（#16386B ~ #2C62AD），配丝缎蓝微反射台面与 5400K 纯白主光守色准，发布会与展板主视觉利器",
        "dark": True,
        "world_color": (.045, .135, .340),
        "world_strength": .30,
        "exposure": .04,
        "floor_base": (.055, .145, .340),
        "floor_rough": .26,
        "floor_coat": .22,
        "floor_emit_color": (.12, .30, .64),
        "floor_fade": (.24, 2.35, .14, .095),
        "c4d_sweep_rgb": (.14, .28, .54),
        "c4d_floor_lum": (.18, .24, .42),
        "flag_strength": 3.30,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.88, 1.04, 1.36, 1.22, 1.06, 20.5, 1.28, (1.0, .972, .935), True),
            ("Ice strip", 1.20, .40, .48, .26, 1.52, 9.6, 1.18, (.82, .92, 1.0), False),
            ("Left rim", -1.08, -.64, .78, .28, 1.42, 11.6, 1.12, (.80, .91, 1.0), True),
            ("Top rim", .04, -.86, 1.40, 1.65, .42, 23.0, 1.16, (.86, .94, 1.0), True),
            ("Bounce", .62, 1.26, -.08, 1.08, .58, 4.8, .30, (.90, .95, 1.0), False),
            ("Work light", -.15, .88, .04, .56, .18, 5.0, .44, (1.0, .988, .968), False),
        ],
    },
    "cinema_promo": {
        "category": "basic",
        "label": "深蓝影棚（午夜深钢蓝冷暖商业棚）",
        "summary": "旗舰午夜深钢蓝商业影棚，5400K 中性微暖主光严守白漆与品牌红色准，7200K 冰银双轮廓光配暗蓝丝缎微反台面",
        "dark": True,
        "world_color": (.042, .058, .090),
        "world_strength": .17,
        "exposure": .06,
        "floor_base": (.048, .062, .086),
        "floor_rough": .25,
        "floor_coat": .24,
        "floor_emit_color": (.17, .23, .33),
        "floor_fade": (.22, 2.25, .098, .010),
        "c4d_sweep_rgb": (.090, .112, .154),
        "c4d_floor_lum": (.11, .11, .22),
        "flag_strength": 3.45,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.86, 1.04, 1.36, 1.16, 1.02, 20.2, 1.28, (1.0, .962, .915), True),
            ("Ice strip", 1.20, .40, .48, .26, 1.52, 10.6, 1.24, (.76, .88, 1.0), False),
            ("Back kicker", -.98, -.74, .88, .32, 1.38, 13.8, 1.18, (.74, .87, 1.0), True),
            ("Top rim", .06, -.88, 1.38, 1.65, .42, 23.0, 1.16, (.82, .91, 1.0), True),
            ("Cool fill", .74, 1.22, .12, 1.15, .70, 4.6, .30, (.80, .90, 1.0), False),
            ("Work light", -.15, .88, .04, .54, .17, 5.4, .48, (1.0, .98, .95), False),
        ],
    },
    "basic_deep_teal": {
        "category": "basic",
        "label": "深青蓝光电影棚（暗松石科技商业棚）",
        "summary": "高端光电/激光/半导体行业常用暗青松石色商业影棚（#0D2933 ~ #1F5160），5400K 纯白主光守色准 + 冰青银双轮廓光 + 丝缎微反台面",
        "dark": True,
        "world_color": (.028, .125, .165),
        "world_strength": .26,
        "exposure": .05,
        "floor_base": (.034, .125, .160),
        "floor_rough": .25,
        "floor_coat": .24,
        "floor_emit_color": (.085, .285, .355),
        "floor_fade": (.22, 2.30, .135, .055),
        "c4d_sweep_rgb": (.09, .24, .30),
        "c4d_floor_lum": (.12, .18, .32),
        "flag_strength": 3.35,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.86, 1.04, 1.36, 1.18, 1.04, 20.2, 1.26, (1.0, .970, .932), True),
            ("Right strip", 1.20, .40, .48, .26, 1.52, 9.8, 1.20, (.76, .94, 1.0), False),
            ("Left rim", -1.08, -.64, .78, .28, 1.42, 12.2, 1.14, (.78, .95, 1.0), True),
            ("Top rim", .04, -.86, 1.40, 1.65, .42, 23.5, 1.18, (.82, .95, 1.0), True),
            ("Bounce", .64, 1.26, -.08, 1.06, .58, 4.6, .28, (.84, .95, .98), False),
            ("Work light", -.15, .88, .04, .56, .18, 5.1, .45, (1.0, .986, .965), False),
        ],
    },
    "warm_greige": {
        "category": "mineral_color",
        "label": "暖岩灰建筑美学影棚",
        "summary": "蔡司/徕卡/红点奖风格暖岩灰矿物影棚，柔化工业冷硬感，明亮通透、极衬白漆与银铝",
        "dark": False,
        "world_color": (.82, .785, .735),
        "world_strength": .23,
        "exposure": -.04,
        "floor_base": (.49, .46, .42),
        "floor_rough": .52,
        "floor_coat": .08,
        "floor_emit_color": (.88, .845, .795),
        "floor_fade": (.28, 2.05, .065, .46),
        "c4d_sweep_rgb": (.83, .80, .75),
        "c4d_floor_lum": (.56, .76, .84),
        "flag_strength": 2.50,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.94, 1.08, 1.44, 1.48, 1.18, 20.5, 1.24, (1.0, .976, .944), True),
            ("Right fill", 1.16, .95, .62, 1.10, .98, 6.4, .48, (.98, .975, .96), False),
            ("Strip", 1.26, .52, .44, .30, 1.46, 4.8, .92, (.96, .975, 1.0), False),
            ("Top edge", -.06, -.85, 1.34, 1.65, .50, 20.5, .86, (.98, .97, .95), True),
            ("Bounce", -.64, 1.32, -.20, 1.05, .55, 6.2, .30, (1.0, .985, .96), False),
            ("Work light", -.17, .95, .02, .64, .18, 3.5, .30, (1.0, .995, .985), False),
        ],
    },
    "glacier_blue": {
        "category": "mineral_color",
        "label": "冰川浅青蓝光学影棚",
        "summary": "明亮清透的极低饱和冰川浅蓝灰商业影棚 + 丝缎微反射浅蓝台面，与深蓝影棚形成一明一暗科技蓝双绝",
        "dark": False,
        "world_color": (.71, .785, .875),
        "world_strength": .23,
        "exposure": .04,
        "floor_base": (.42, .485, .56),
        "floor_rough": .30,
        "floor_coat": .18,
        "floor_emit_color": (.78, .855, .94),
        "floor_fade": (.30, 2.25, .052, .38),
        "c4d_sweep_rgb": (.75, .81, .89),
        "c4d_floor_lum": (.52, .70, .84),
        "flag_strength": 2.65,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.94, 1.08, 1.42, 1.48, 1.16, 20.5, 1.24, (1.0, .985, .962), True),
            ("Right fill", 1.16, .98, .66, 1.12, .98, 5.6, .46, (.95, .98, 1.0), False),
            ("Overhead", .0, .06, 1.62, 1.75, .74, 13.5, .75, (.92, .965, 1.0), True),
            ("Strip", 1.25, .52, .44, .30, 1.48, 5.2, .96, (.88, .95, 1.0), False),
            ("Rim", -.76, -.86, 1.28, 1.45, .46, 16.5, .88, (.90, .96, 1.0), True),
            ("Work light", -.16, .93, .03, .64, .18, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "basic_black": {
        "category": "mineral_color",
        "label": "极简纯黑净底影棚",
        "summary": "边缘纯净深黑（#030406）无缝融入纯黑官网/暗色 UI，脚下带克制丝缎暗反影与高能冷银护边轮廓光防融黑",
        "dark": True,
        "world_color": (.008, .010, .014),
        "world_strength": .08,
        "exposure": .08,
        "floor_base": (.017, .020, .025),
        "floor_rough": .30,
        "floor_coat": .14,
        "floor_emit_color": (.040, .048, .062),
        "floor_fade": (.18, 1.75, .030, .001),
        "c4d_sweep_rgb": (.034, .038, .046),
        "c4d_floor_lum": (.04, .03, .06),
        "flag_strength": 3.45,
        "neg_fill": False,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.88, 1.00, 1.34, 1.16, 1.00, 19.2, 1.24, (1.0, .976, .948), True),
            ("Right strip", 1.18, .36, .46, .24, 1.52, 10.0, 1.20, (.86, .93, 1.0), False),
            ("Left rim", -1.12, -.62, .74, .26, 1.44, 12.8, 1.16, (.88, .94, 1.0), True),
            ("Top rim", .04, -.86, 1.42, 1.66, .38, 27.5, 1.26, (.88, .94, 1.0), True),
            ("Bounce", .55, 1.28, -.15, 1.00, .50, 4.2, .28, (.92, .95, 1.0), False),
            ("Work light", -.14, .88, .04, .54, .17, 5.0, .44, (1.0, .99, .975), False),
        ],
    },
    "showroom_gray": {
        "category": "material_floor",
        "label": "中冷石板灰丝缎展厅棚",
        "summary": "中冷石板灰弧形展厅配丝缎微反射地面（R 0.28），映出底框柔和倒影，单机与整线鸟瞰百搭",
        "dark": False,
        "world_color": (.44, .475, .53),
        "world_strength": .21,
        "exposure": .08,
        "floor_base": (.31, .335, .375),
        "floor_rough": .28,
        "floor_coat": .20,
        "floor_emit_color": (.54, .58, .64),
        "floor_fade": (.35, 2.55, .035, .18),
        "c4d_sweep_rgb": (.52, .55, .60),
        "c4d_floor_lum": (.42, .50, .62),
        "flag_strength": 2.75,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Key", -.96, 1.05, 1.40, 1.35, 1.12, 22.0, 1.30, (1.0, .98, .95), True),
            ("Right fill", 1.14, .98, .64, 1.10, .95, 5.8, .48, (.95, .975, 1.0), False),
            ("Overhead", .0, .08, 1.62, 1.75, .75, 14.5, .78, (.92, .96, 1.0), True),
            ("Strip", 1.26, .52, .44, .30, 1.48, 5.8, .98, (.89, .95, 1.0), False),
            ("Rim", -.78, -.88, 1.26, 1.35, .44, 15.5, .88, (.90, .95, 1.0), True),
            ("Work light", -.16, .92, .03, .62, .18, 4.0, .34, (1.0, .995, .99), False),
        ],
    },
    "micro_cement": {
        "category": "material_floor",
        "label": "微水泥清水混凝土展厅",
        "summary": "真实手批云斑磨光微水泥地面 + 柔和建筑分缝槽 + 暖冷平衡天空光，极简美术馆/红点奖质感",
        "dark": False,
        "world_color": (.67, .655, .635),
        "world_strength": .22,
        "exposure": .06,
        "floor_base": (.42, .41, .395),
        "floor_rough": .44,
        "floor_coat": .12,
        "floor_emit_color": (.72, .705, .685),
        "floor_fade": (.48, 2.95, .024, .28),
        "c4d_sweep_rgb": (.69, .675, .655),
        "c4d_floor_lum": (.48, .62, .72),
        "flag_strength": 2.65,
        "neg_fill": True,
        "floor_style": "concrete",
        "lights": [
            ("Key", -.98, 1.04, 1.42, 1.38, 1.12, 21.5, 1.26, (1.0, .978, .948), True),
            ("Right fill", 1.14, .98, .64, 1.10, .95, 5.6, .46, (.97, .975, .98), False),
            ("Skylight", .04, .12, 1.66, 1.80, .88, 13.5, .76, (.95, .975, 1.0), True),
            ("Strip", 1.26, .52, .44, .30, 1.48, 5.2, .94, (.92, .96, 1.0), False),
            ("Rim", -.76, -.88, 1.28, 1.40, .46, 16.0, .88, (.93, .96, 1.0), True),
            ("Work light", -.16, .92, .03, .62, .18, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "slate_bench": {
        "category": "material_floor",
        "label": "磨砂暗石板精密台面",
        "summary": "立体劈裂磨砂暗石板矿物台面 + 深炭背景顶部护边轮廓光，与花岗岩基座和 CNC 铝件呼应，适合量测/光学单机",
        "dark": True,
        "world_color": (.090, .098, .112),
        "world_strength": .20,
        "exposure": .06,
        "floor_base": (.082, .089, .100),
        "floor_rough": .36,
        "floor_coat": .10,
        "floor_emit_color": (.20, .22, .255),
        "floor_fade": (.26, 2.35, .062, .018),
        "c4d_sweep_rgb": (.15, .16, .18),
        "c4d_floor_lum": (.15, .15, .26),
        "flag_strength": 3.25,
        "neg_fill": False,
        "floor_style": "slate",
        "lights": [
            ("Key", -.88, 1.02, 1.36, 1.18, 1.02, 19.2, 1.24, (1.0, .976, .948), True),
            ("Right strip", 1.22, .42, .46, .28, 1.50, 8.0, 1.10, (.88, .94, 1.0), False),
            ("Left rim", -1.10, -.64, .76, .28, 1.42, 11.4, 1.12, (.90, .95, 1.0), True),
            ("Top rim", .04, -.86, 1.44, 1.66, .40, 28.0, 1.26, (.90, .95, 1.0), True),
            ("Bounce", .56, 1.26, -.12, 1.02, .52, 4.4, .28, (.92, .95, 1.0), False),
            ("Work light", -.14, .88, .04, .54, .16, 5.0, .44, (1.0, .99, .975), False),
        ],
    },
    "tech_grid": {
        "category": "material_floor",
        "label": "极淡工程基准网格地坪",
        "summary": "浅冷灰丝缎地坪叠加主副双层级非发光 1px 精密坐标网格（远端径向渐隐零摩尔纹），强化高精度工程视觉",
        "dark": False,
        "world_color": (.75, .785, .83),
        "world_strength": .22,
        "exposure": .04,
        "floor_base": (.46, .49, .525),
        "floor_rough": .34,
        "floor_coat": .14,
        "floor_emit_color": (.84, .875, .915),
        "floor_fade": (.34, 2.35, .046, .39),
        "c4d_sweep_rgb": (.78, .81, .85),
        "c4d_floor_lum": (.54, .72, .84),
        "flag_strength": 2.55,
        "neg_fill": True,
        "floor_style": "grid",
        "lights": [
            ("Key", -.92, 1.08, 1.42, 1.48, 1.18, 20.0, 1.22, (1.0, .982, .958), True),
            ("Right fill", 1.15, .98, .66, 1.12, .96, 5.4, .44, (.96, .98, 1.0), False),
            ("Overhead", .0, .06, 1.62, 1.72, .72, 12.8, .72, (.93, .965, 1.0), True),
            ("Strip", 1.24, .54, .44, .30, 1.46, 4.8, .92, (.90, .955, 1.0), False),
            ("Top edge", -.05, -.86, 1.34, 1.65, .48, 18.8, .84, (.91, .96, 1.0), True),
            ("Work light", -.16, .94, .03, .64, .18, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "cleanroom_lab": {
        "category": "arch_light",
        "label": "洁净室平行长条灯带棚",
        "summary": "机顶三排平行 LED 洁净灯带 + 浅青灰微反射环氧地坪，在机壳、导辊与视窗上拉出规整线性高光带",
        "dark": False,
        "world_color": (.73, .78, .84),
        "world_strength": .23,
        "exposure": .02,
        "floor_base": (.45, .49, .535),
        "floor_rough": .25,
        "floor_coat": .22,
        "floor_emit_color": (.79, .84, .89),
        "floor_fade": (.32, 2.35, .045, .33),
        "c4d_sweep_rgb": (.75, .79, .84),
        "c4d_floor_lum": (.52, .68, .82),
        "flag_strength": 2.60,
        "neg_fill": True,
        "floor_style": "smooth",
        "lights": [
            ("Bay front", -.08, .56, 1.58, 1.85, .24, 14.0, .76, (.96, .985, 1.0), True),
            ("Bay mid", -.08, -.04, 1.62, 1.85, .24, 14.5, .78, (.95, .98, 1.0), False),
            ("Bay rear", -.08, -.64, 1.58, 1.85, .24, 13.5, .72, (.94, .975, 1.0), True),
            ("Key", -.94, 1.14, 1.18, 1.45, 1.10, 15.8, 1.02, (1.0, .985, .965), True),
            ("Right fill", 1.14, 1.00, .64, 1.10, .94, 5.2, .44, (.96, .985, 1.0), False),
            ("Strip", 1.24, .55, .42, .32, 1.42, 4.6, .84, (.92, .96, 1.0), False),
            ("Work light", -.16, .94, .03, .64, .19, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "arch_gobo": {
        "category": "arch_light",
        "label": "建筑百叶斜射光影棚",
        "summary": "暖岩微水泥无缝弧墙 + 42° 柔边斜射建筑窗影，主体明亮通透、Apple/极简展厅大片感",
        "dark": False,
        "world_color": (.64, .615, .585),
        "world_strength": .17,
        "exposure": .04,
        "floor_base": (.38, .362, .338),
        "floor_rough": .46,
        "floor_coat": .08,
        "floor_emit_color": (.62, .595, .56),
        "floor_fade": (.50, 3.40, .016, .17),
        "c4d_sweep_rgb": (.70, .68, .65),
        "c4d_floor_lum": (.48, .62, .72),
        "flag_strength": 2.55,
        "neg_fill": True,
        "floor_style": "concrete",
        "stage": "gobo",
        "lights": [
            ("Key", -.94, 1.10, 1.38, 1.42, 1.12, 21.0, 1.24, (1.0, .968, .925), True),
            ("Right fill", 1.14, .98, .62, 1.12, .96, 6.2, .48, (.99, .975, .95), False),
            ("Strip", 1.24, .56, .44, .32, 1.46, 4.8, .92, (.94, .97, 1.0), False),
            ("Top edge", -.05, -.84, 1.34, 1.60, .48, 17.0, .80, (.98, .975, .96), True),
            ("Bounce", -.58, 1.34, -.18, 1.05, .55, 5.8, .30, (1.0, .98, .95), False),
            ("Work light", -.16, .94, .03, .62, .18, 3.6, .32, (1.0, .995, .985), False),
        ],
    },
    "museum_plinth": {
        "category": "arch_light",
        "label": "极简悬浮展台发布会棚",
        "summary": "哑光微倒角暗石悬浮展台 + 深嵌漫射暗槽微光 + 虚化竖向金属格栅背光墙，发布会首图与展会巨幅背板神器",
        "dark": True,
        "world_color": (.045, .054, .072),
        "world_strength": .15,
        "exposure": .08,
        "floor_base": (.045, .051, .064),
        "floor_rough": .36,
        "floor_coat": .08,
        "floor_emit_color": (.11, .135, .18),
        "floor_fade": (.36, 2.50, .042, .007),
        "c4d_sweep_rgb": (.085, .096, .122),
        "c4d_floor_lum": (.10, .10, .20),
        "flag_strength": 3.35,
        "neg_fill": False,
        "floor_style": "smooth",
        "stage": "plinth",
        "dof_blur": .00022,
        "lights": [
            ("Key", -.88, 1.02, 1.36, 1.18, 1.02, 19.2, 1.24, (1.0, .974, .942), True),
            ("Right strip", 1.22, .42, .48, .28, 1.52, 8.6, 1.12, (.84, .92, 1.0), False),
            ("Left rim", -1.10, -.60, .74, .28, 1.42, 11.2, 1.10, (.86, .93, 1.0), True),
            ("Top rim", .04, -.86, 1.42, 1.64, .40, 25.5, 1.22, (.88, .94, 1.0), True),
            ("Bounce", .58, 1.26, -.12, 1.02, .54, 4.4, .28, (.90, .94, 1.0), False),
            ("Work light", -.14, .88, .04, .54, .16, 5.1, .45, (1.0, .99, .97), False),
        ],
    },
    "cleanroom_env": {
        "category": "real_env",
        "label": "无尘车间实景虚化空间",
        "summary": "斜角透视三维洁净室彩钢隔墙、渐层磨砂观察窗与顶置灯槽倒影 + 摄影级景深虚化，落地信赖感极强",
        "dark": False,
        "world_color": (.64, .69, .75),
        "world_strength": .18,
        "exposure": .02,
        "floor_base": (.42, .465, .51),
        "floor_rough": .21,
        "floor_coat": .28,
        "floor_emit_color": (.70, .75, .80),
        "floor_fade": (.65, 3.80, .018, .18),
        "c4d_sweep_rgb": (.70, .74, .79),
        "c4d_floor_lum": (.48, .64, .76),
        "flag_strength": 2.65,
        "neg_fill": True,
        "floor_style": "epoxy_panel",
        "stage": "cleanroom_env",
        "dof_blur": .00028,
        "lights": [
            ("Bay front", -.06, .58, 1.48, 1.95, .20, 14.5, .76, (.96, .985, 1.0), True),
            ("Bay mid", -.06, -.02, 1.52, 1.95, .20, 14.5, .76, (.95, .98, 1.0), False),
            ("Bay rear", -.06, -.62, 1.48, 1.95, .20, 13.5, .72, (.94, .975, 1.0), True),
            ("Key", -.94, 1.12, 1.24, 1.45, 1.10, 17.2, 1.08, (1.0, .985, .965), True),
            ("Right fill", 1.14, 1.00, .64, 1.10, .94, 5.2, .44, (.96, .985, 1.0), False),
            ("Strip", 1.24, .54, .42, .32, 1.42, 4.8, .88, (.92, .96, 1.0), False),
            ("Work light", -.16, .94, .03, .64, .19, 3.8, .32, (1.0, .995, .99), False),
        ],
    },
    "factory_hall": {
        "category": "real_env",
        "label": "现代智慧工厂展厅空间",
        "summary": "16° 透视银灰钢柱 + 渐层磨砂幕墙自然窗光 + 大尺度厂房环氧地坪与透视分区浅线 + 克制虚化，凸显规模交付感",
        "dark": False,
        "world_color": (.54, .58, .63),
        "world_strength": .19,
        "exposure": .05,
        "floor_base": (.35, .38, .415),
        "floor_rough": .26,
        "floor_coat": .22,
        "floor_emit_color": (.60, .64, .69),
        "floor_fade": (.65, 3.90, .016, .17),
        "c4d_sweep_rgb": (.59, .63, .68),
        "c4d_floor_lum": (.44, .56, .68),
        "flag_strength": 2.75,
        "neg_fill": True,
        "floor_style": "epoxy_panel",
        "stage": "factory_hall",
        "dof_blur": .00028,
        "lights": [
            ("Key", -.96, 1.06, 1.38, 1.40, 1.14, 21.0, 1.26, (1.0, .982, .955), True),
            ("Right fill", 1.14, .98, .64, 1.12, .96, 6.0, .48, (.95, .975, 1.0), False),
            ("Skylight", .0, .14, 1.66, 1.85, .82, 13.5, .76, (.93, .965, 1.0), True),
            ("Strip", 1.26, .52, .44, .30, 1.48, 5.4, .96, (.90, .955, 1.0), False),
            ("Rim", -.78, -.88, 1.28, 1.40, .46, 15.5, .88, (.91, .96, 1.0), True),
            ("Work light", -.16, .92, .03, .62, .18, 4.0, .34, (1.0, .995, .99), False),
        ],
    },
    "optical_darkroom": {
        "category": "real_env",
        "label": "精密光学暗室实验室",
        "summary": "精细微孔暗黑阳极铝光学面包板基准台面 + 聚焦工位舞台追光 + 顶部冷银护边，凸显光学镜头与精密机构",
        "dark": True,
        "world_color": (.034, .042, .056),
        "world_strength": .14,
        "exposure": -.02,
        "floor_base": (.034, .039, .048),
        "floor_rough": .40,
        "floor_coat": 0.,
        "floor_emit_color": (.10, .13, .175),
        "floor_fade": (.18, 1.95, .052, .003),
        "c4d_sweep_rgb": (.060, .068, .085),
        "c4d_floor_lum": (.08, .07, .14),
        "flag_strength": 3.55,
        "neg_fill": False,
        "floor_style": "breadboard",
        "lights": [
            ("Key", -.86, .98, 1.32, 1.12, .98, 15.8, 1.10, (1.0, .976, .948), True),
            ("Right strip", 1.22, .40, .46, .26, 1.50, 8.2, 1.08, (.82, .91, 1.0), False),
            ("Left rim", -1.10, -.64, .76, .26, 1.42, 11.8, 1.14, (.84, .92, 1.0), True),
            ("Top rim", .04, -.84, 1.44, 1.64, .36, 27.0, 1.24, (.84, .92, 1.0), True),
            ("Bounce", .56, 1.26, -.12, 1.00, .50, 4.0, .26, (.88, .93, 1.0), False),
            ("Work spot", -.14, .82, .05, .44, .14, 1.35, .36, (1.0, .992, .975), True),
        ],
    },
}

MACHINES = ("auto", "general", "inspection", "metrology", "process")
COATS = ("auto", "silver_frame", "unibody_white", "silver_white", "dark_mid")

PLACEHOLDER_WORDS = {
    "m", "mat", "material", "default", "clay", "white", "whitemodel", "model", "base",
    "solid", "part", "mesh", "object", "obj", "surface", "surf", "phong", "lambert",
    "standard", "principled", "bsdf", "cad", "step", "stp", "iges", "igs", "color",
    "colour", "rgb", "auto", "temp", "layer", "level", "none", "null", "empty",
    "unnamed", "untitled", "generic", "gray", "grey", "placeholder",
    "默认", "材质", "白模", "泥模", "底图", "未命名", "无标题", "图层", "零件", "实体", "组件", "装配", "颜色",
}
SERIAL_TOKEN_RX = re.compile(r"^[a-z]{1,3}\d{4,}$")


def _token_pattern(word):
    if not word.isascii():
        return re.escape(word)
    left = r"(?<![a-z])" if word[0].isalpha() else r"(?<![0-9])"
    right = r"(?:s)?(?![a-z])" if word[-1].isalpha() else r"(?![0-9])"
    return left + re.escape(word) + right


PRESETS = {}
RULES = []
for _row in ROWS.strip().splitlines():
    _key, _color, _metal, _rough, _labels = _row.split(" ", 4)
    PRESETS[_key] = (_color, float(_metal), float(_rough))
    _words = sorted((w.strip() for w in _labels.split("|") if w.strip()), key=len, reverse=True)
    RULES.append((_key, re.compile("|".join(_token_pattern(w) for w in _words))))


def normal(s):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(s or "")).lower()
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", s).strip()


def is_placeholder_name(name):
    tokens = normal(name).split()
    if not tokens:
        return True
    for tok in tokens:
        if tok.isdigit() or tok in PLACEHOLDER_WORDS or SERIAL_TOKEN_RX.match(tok):
            continue
        if any(tok.replace(w, "") == "" for w in ("默认", "材质", "白模", "泥模", "未命名", "零件", "实体", "颜色")):
            continue
        return False
    return True


def named(s):
    s = normal(s)
    if not s:
        return None, ""
    hits = []
    for i, (k, rx) in enumerate(RULES):
        best = None
        for m in rx.finditer(s):
            cand = (m.end() - m.start(), m[0])
            if best is None or cand[0] > best[0]:
                best = cand
        if best:
            if k == "A06.keep":
                return k, best[1]
            hits.append((best[0], -i, k, best[1]))
    return max(hits)[2:] if hits else (None, "")


def shape(size, center, near_edge):
    """Single-part fallback compatible with legacy callers (size normalized, center[2] = height)."""
    d1, d2, d3 = sorted(size)
    h = center[2]
    if h < .085 and d3 < .13 and d2 > .014:
        return "C05", "底部接地支承"
    if h > .88 and d3 > .05 and d2 < .085 and d3 > d2 * 1.45:
        return "B06", "顶部边角塔灯候选"
    if h > .84 and d2 > .12 and d1 < .42 * d3:
        return "A05.ffu", "机顶风罩候选"
    if near_edge and d2 > .09 and d1 < .012 and d1 < .035 * d2:
        return ("B03", "外层显示面板候选") if .48 <= h <= .80 and 1.2 <= d3 / max(d2, 1e-6) <= 1.92 else ("B01", "外层观察薄窗候选")
    if d2 > .15 and d1 < .10 * d2 and near_edge:
        return "A01", "外围大钣金薄板"
    if d3 > .24 and d2 < d3 * .14 and d1 > d2 * .42:
        return ("A04", "外围长铝型材") if near_edge else ("D04", "内腔导轨/长轴")
    if not near_edge and .32 <= h <= .85:
        if d1 < .045 * d2 and d2 > .14:
            return "F01", "内腔遮光隔板"
        if h < .48 and d1 > .022 and d2 > .16:
            return "D02", "内腔承重底座台板"
        return "D01", "内腔机加工机构件"
    if h < .35 and not near_edge:
        return ("A03.frame", "下部机架梁") if d3 > .22 else ("G06", "下部电控气动件")
    return ("A01", "外围围护钣金") if near_edge else ("D01", "内部结构件")


def _quantile(vals, q):
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = max(0, min(len(s) - 1, int(round((len(s) - 1) * q))))
    return s[idx]


def analyze_assembly(entries, *, up_axis=2, machine="auto", coat="auto"):
    """Understand whole-machine spatial zones, instance clusters, and co-occurrence before material assignment.

    Each entry in `entries` is a dict:
      uid: unique slot id
      name: object label
      slot_name: material slot or polygon selection label
      parents: list[str]
      lo: (x, y, z) world min
      hi: (x, y, z) world max
      semantic_key: optional pre-matched preset key (or None)
    Returns:
      dict(machine=..., coat=..., zones={uid: zone}, inferred={uid: (preset_key, reason)})
    """
    if not entries:
        return {"machine": "general", "coat": coat, "zones": {}, "inferred": {}}

    axes = [0, 1, 2]
    lat_axes = [a for a in axes if a != up_axis]
    u_ax, v_ax = lat_axes[0], lat_axes[1]

    g_lo = [min(e["lo"][a] for e in entries) for a in axes]
    g_hi = [max(e["hi"][a] for e in entries) for a in axes]
    g_ext = [max(g_hi[a] - g_lo[a], 1e-8) for a in axes]
    scale = max(g_ext)

    # 1. Detect equipment archetype from any semantic hits across the assembly.
    sem_keys = [e.get("semantic_key") for e in entries if e.get("semantic_key")]
    if machine == "auto":
        if any(k.startswith("H0") or k == "B02" for k in sem_keys):
            machine = "process"
        elif any(k in ("F06", "F06.ceramic", "F07.probe", "F07.ruby", "D05.mic", "F03.tele") for k in sem_keys):
            machine = "metrology"
        elif any(k.startswith("F0") or k in ("E04.mirror", "G06.gold") for k in sem_keys):
            machine = "inspection"
        else:
            machine = "general"

    # 2. Compute robust main cabinet lateral core hull (resists protruding monitor arms / conveyor tails).
    u_mins, u_maxs, v_mins, v_maxs, h_tops = [], [], [], [], []
    for e in entries:
        sz = [e["hi"][a] - e["lo"][a] for a in axes]
        vol_w = max(sz[0] * sz[1] + sz[1] * sz[2] + sz[0] * sz[2], 1e-8)
        h_c = ((e["lo"][up_axis] + e["hi"][up_axis]) * .5 - g_lo[up_axis]) / g_ext[up_axis]
        if .08 <= h_c <= .86 and max(sz) > .05 * scale:
            reps = max(1, min(12, int(round(vol_w / (scale * scale) * 40))))
            u_mins.extend([e["lo"][u_ax]] * reps)
            u_maxs.extend([e["hi"][u_ax]] * reps)
            v_mins.extend([e["lo"][v_ax]] * reps)
            v_maxs.extend([e["hi"][v_ax]] * reps)
        if max(sz[u_ax], sz[v_ax]) > .14 * scale:
            h_tops.append((e["hi"][up_axis] - g_lo[up_axis]) / g_ext[up_axis])

    core_u0 = _quantile(u_mins, .04) if u_mins else g_lo[u_ax]
    core_u1 = _quantile(u_maxs, .96) if u_maxs else g_hi[u_ax]
    core_v0 = _quantile(v_mins, .04) if v_mins else g_lo[v_ax]
    core_v1 = _quantile(v_maxs, .96) if v_maxs else g_hi[v_ax]
    if core_u1 - core_u0 < .45 * g_ext[u_ax]:
        core_u0, core_u1 = g_lo[u_ax], g_hi[u_ax]
    if core_v1 - core_v0 < .45 * g_ext[v_ax]:
        core_v0, core_v1 = g_lo[v_ax], g_hi[v_ax]
    roof_h = min(.92, max(.78, _quantile(h_tops, .90))) if h_tops else .88

    # 3. Precompute normalized geometry records & congruent instance clusters.
    recs = {}
    clusters = defaultdict(list)
    for e in entries:
        uid = e["uid"]
        lo, hi = e["lo"], e["hi"]
        raw_sz = [max(hi[a] - lo[a], 0.0) for a in axes]
        nsz = [d / scale for d in raw_sz]
        d1, d2, d3 = sorted(nsz)
        ctr = [((lo[a] + hi[a]) * .5 - g_lo[a]) / g_ext[a] for a in axes]
        h_min = (lo[up_axis] - g_lo[up_axis]) / g_ext[up_axis]
        h_max = (hi[up_axis] - g_lo[up_axis]) / g_ext[up_axis]
        h_c = ctr[up_axis]

        du_out = max(core_u0 - lo[u_ax], hi[u_ax] - core_u1, 0.0) / scale
        dv_out = max(core_v0 - lo[v_ax], hi[v_ax] - core_v1, 0.0) / scale
        protrude = max(du_out, dv_out)
        hull_depth = min(
            abs(lo[u_ax] - core_u0),
            abs(core_u1 - hi[u_ax]),
            abs(lo[v_ax] - core_v0),
            abs(core_v1 - hi[v_ax]),
        ) / scale
        near_skin = hull_depth < .048 or protrude > .015

        if h_max < .125 and h_c < .09:
            zone = "base_support"
        elif h_c > max(roof_h, .86) or (h_max > .945 and h_min > roof_h - .05):
            zone = "top_crown"
        elif protrude > .045 and .33 <= h_c <= .82:
            zone = "operator_front"
        elif near_skin and .075 <= h_c <= roof_h + .02:
            zone = "outer_shell"
        elif h_c >= .32:
            zone = "work_cavity"
        else:
            zone = "lower_bay"

        sig = (round(d1, 3), round(d2, 3), round(d3, 3))
        clusters[sig].append(uid)
        recs[uid] = {
            "e": e,
            "nsz": nsz,
            "sorted": (d1, d2, d3),
            "du": raw_sz[u_ax] / scale,
            "dv": raw_sz[v_ax] / scale,
            "dh": raw_sz[up_axis] / scale,
            "ctr": ctr,
            "h_min": h_min,
            "h_max": h_max,
            "h_c": h_c,
            "hull_depth": hull_depth,
            "protrude": protrude,
            "near_skin": near_skin,
            "zone": zone,
            "sig": sig,
        }

    # 4. Co-occurrence: opaque backing panels for HMI screen vs window disambiguation,
    #    and parallel slender rails/rods in work_cavity.
    opaque_panels = [
        r for r in recs.values()
        if r["zone"] in ("outer_shell", "operator_front")
        and r["sorted"][1] > .08
        and r["sorted"][0] >= .008
    ]
    slender_cavity = [
        (uid, r) for uid, r in recs.items()
        if r["zone"] == "work_cavity" and r["sorted"][2] > .16 and r["sorted"][2] / max(r["sorted"][1], 1e-6) > 6.2
    ]
    rail_sigs = Counter(r["sig"] for _, r in slender_cavity)

    def _has_close_backing(rec):
        e = rec["e"]
        thin_ax = min(axes, key=lambda a: e["hi"][a] - e["lo"][a])
        other = [a for a in axes if a != thin_ax]
        mid_t = (e["lo"][thin_ax] + e["hi"][thin_ax]) * .5
        for p in opaque_panels:
            if p is rec:
                continue
            pe = p["e"]
            overlap = True
            for a in other:
                ov = min(e["hi"][a], pe["hi"][a]) - max(e["lo"][a], pe["lo"][a])
                if ov < .65 * (e["hi"][a] - e["lo"][a]):
                    overlap = False
                    break
            if not overlap:
                continue
            pmid = (pe["lo"][thin_ax] + pe["hi"][thin_ax]) * .5
            if 0 < abs(pmid - mid_t) / scale < .045:
                return True
        return False

    def _enclosure_paint(h_c):
        if coat == "silver_white":
            return "A02"
        if coat == "dark_mid" and .37 <= h_c <= .80:
            return "A03"
        return "A01"

    zones = {uid: r["zone"] for uid, r in recs.items()}
    inferred = {}

    for uid, r in recs.items():
        d1, d2, d3 = r["sorted"]
        du, dv, dh = r["du"], r["dv"], r["dh"]
        h_c, h_min, h_max = r["h_c"], r["h_min"], r["h_max"]
        zone = r["zone"]
        cnt = len(clusters[r["sig"]])

        # A. High-count small congruent repeats -> fasteners.
        if d3 < .024 and d1 > .18 * d3 and cnt >= 6:
            inferred[uid] = ("C02", f"空间聚类 重复紧固件×{cnt}")
            continue

        # B. Interior chain-link cluster -> drag chain.
        if zone in ("work_cavity", "lower_bay") and .015 <= d3 <= .058 and d2 > .34 * d3 and cnt >= 14:
            inferred[uid] = ("E03", f"空间聚类 拖链链节×{cnt}")
            continue

        # C. Stacked congruent thin plates inside opening/cavity -> cassette magazine or baffle slats.
        if zone == "work_cavity" and cnt >= 8 and d1 < .008 and d2 > .08:
            key = "E02.mag" if dh < max(du, dv) * .25 else "F01"
            label = "多层卡匣插槽板" if key == "E02.mag" else "阵列遮光隔板"
            inferred[uid] = (key, f"空间聚类 {label}×{cnt}")
            continue

        # D. Zone-by-zone spatial architecture rules.
        if zone == "base_support":
            if d3 > .26:
                inferred[uid] = ("A03.frame", "空间位置 底部承重主梁")
            elif h_min < .007 and .72 <= du / max(dv, 1e-6) <= 1.38:
                if dh / max(d2, 1e-6) > 1.05 and cnt in (4, 6, 8):
                    inferred[uid] = ("C06.fm", "空间位置 底部四角复合福马轮")
                else:
                    inferred[uid] = ("C05", "空间位置 底部接地调平脚杯")
            else:
                inferred[uid] = ("C06", "空间位置 底部脚轮组件")
            continue

        if zone == "top_crown":
            if max(du, dv) < .088 and dh > max(du, dv) * 1.35 and h_max > .93:
                inferred[uid] = ("B06", "空间位置 机顶边角信号塔灯")
            elif d2 > .10 and dh < .48 * d3:
                inferred[uid] = ("A05.ffu", "空间位置 机顶FFU层流风罩")
            elif d3 < .09 and d1 < .02:
                inferred[uid] = ("C02", "空间位置 机顶五金提手/附件")
            else:
                inferred[uid] = (_enclosure_paint(h_c), "空间位置 顶冠围护罩壳")
            continue

        if zone == "operator_front":
            if .34 <= h_c <= .57 and du * dv > .006 and dh < .08:
                inferred[uid] = ("C03", "空间位置 外伸键鼠托盘/悬臂")
            elif d1 < .012 and .46 <= h_c <= .82 and 1.2 <= d3 / max(d2, 1e-6) <= 1.92:
                inferred[uid] = ("B03", "空间位置 悬臂工业显示屏")
            elif d3 < .042:
                inferred[uid] = ("B05", "空间位置 前侧操作按键")
            else:
                inferred[uid] = ("B04", "空间位置 前侧金属操作面板")
            continue

        if zone == "outer_shell":
            # Disambiguate true unbent glass/screen sheets (<0.55% scale ~3-10mm, mid/upper window band)
            # from full-height walls, lower electrical doors, and bent sheet-metal panels.
            is_thin_pane = (
                d1 < .0055
                and d1 < .022 * max(d2, 1e-6)
                and d2 > .085
                and .42 <= h_c <= .86
                and h_min >= .24
                and dh < .52
            )
            if is_thin_pane:
                aspect = d3 / max(d2, 1e-6)
                if .46 <= h_c <= .84 and 1.20 <= aspect <= 1.92 and d3 < .36 and _has_close_backing(r):
                    inferred[uid] = ("B03", "空间位置 外层嵌入式显示屏盖板")
                elif cnt == 2 and .40 <= h_c <= .74 and machine == "process":
                    inferred[uid] = ("B01.clear", "空间位置 工位高透推拉防护门")
                elif machine == "process":
                    inferred[uid] = ("B02", "空间位置 制程防UV琥珀观察窗")
                else:
                    inferred[uid] = ("B01", "空间位置 外层烟灰观察视窗")
            elif coat != "unibody_white" and d3 > .23 and d2 < .13 * d3 and d1 > .40 * d2:
                inferred[uid] = ("A04", "空间位置 外露阳极氧化铝型材框")
            elif .10 <= h_c <= .42 and .048 <= d2 <= .16 and .75 <= d3 / max(d2, 1e-6) <= 1.45 and d1 < .042:
                inferred[uid] = ("A05", "空间位置 下柜外凸散热风扇百叶罩")
            elif .20 <= h_c <= .72 and .04 <= dh <= .15 and max(du, dv) < .038:
                inferred[uid] = ("C01", "空间位置 柜门嵌入式拉手锁具")
            elif d2 > .12 and d1 < .14 * d2:
                inferred[uid] = (_enclosure_paint(h_c), "空间位置 外围护壳喷涂钣金")
            elif .36 <= h_c <= .60 and d3 / max(d2, 1e-6) > 2.2 and d1 < .035:
                inferred[uid] = ("B04", "空间位置 中腰拉丝操作面板")
            else:
                inferred[uid] = (_enclosure_paint(h_c), "空间位置 外层围护组件")
            continue

        if zone == "work_cavity":
            # Thin perimeter inner wall -> matte black optical baffle.
            if d1 < .042 * max(d2, 1e-6) and d2 > .15 and r["hull_depth"] < .13:
                inferred[uid] = ("F01", "空间位置 工作腔消光黑遮光内衬")
            # Heavy lower worktable foundation slab -> granite (metrology) or black anodized baseplate.
            elif h_c < .49 and dh > .022 and min(du, dv) > .16:
                if machine == "metrology":
                    inferred[uid] = ("F06", "空间位置 量测腔花岗石精密基座")
                else:
                    inferred[uid] = ("D02", "空间位置 工作腔黑阳极承重底板")
            # Spanning upper gantry beam.
            elif h_c > .55 and max(du, dv) > .28 and d2 < .22 * d3:
                inferred[uid] = ("D01", "空间位置 工作腔精铣铝龙门横梁")
            # Slender rails, web rollers, and lead screws.
            elif d3 > .15 and d3 / max(d2, 1e-6) > 6.0:
                if max(du, dv) > .34 and .78 <= d2 / max(d1, 1e-6) <= 1.28 and machine == "inspection":
                    inferred[uid] = ("E04.mirror", "空间位置 幅面检测镀铬镜面导辊")
                elif rail_sigs[r["sig"]] >= 2:
                    inferred[uid] = ("D04", "空间共生 成对平行精磨直线导轨")
                else:
                    inferred[uid] = ("D05", "空间共生 精密滚珠丝杠/导向光轴")
            # Flat rotary indexing disc.
            elif .85 <= du / max(dv, 1e-6) <= 1.18 and du > .07 and 3.5 <= du / max(dh, 1e-6) <= 14.0:
                inferred[uid] = ("D03", "空间位置 车削缎面分度转盘")
            # Upper-cavity optical camera/lens or process dispensing head.
            elif h_c > .52 and .022 <= d3 <= .13:
                if .82 <= du / max(dv, 1e-6) <= 1.22 and dh > 1.15 * max(du, dv):
                    if machine == "process":
                        inferred[uid] = ("H02.amber", "空间位置 制程头防UV点胶筒")
                    elif machine == "metrology" and dh > 2.4 * max(du, dv):
                        inferred[uid] = ("F03.tele", "空间位置 量测远心物镜筒")
                    else:
                        inferred[uid] = ("F03", "空间位置 视觉光学镜筒")
                elif d1 > .35 * d3:
                    if machine == "process":
                        inferred[uid] = ("H01", "空间位置 制程点胶喷射阀体")
                    elif machine == "metrology":
                        inferred[uid] = ("F07.probe", "空间位置 精密量测传感测头")
                    else:
                        inferred[uid] = ("F02", "空间位置 工业视觉相机机身")
                else:
                    inferred[uid] = ("D01", "空间位置 光学/执行头精铣铝支架")
            # Mid-cavity stages vs CNC aluminum fixtures (create black-stage + silver-fixture contrast).
            elif h_c < .52 and dh < .045 and min(du, dv) > .08:
                inferred[uid] = ("D02", "空间位置 哑黑阳极运动滑台")
            else:
                inferred[uid] = ("D01", "空间位置 工作腔CNC喷砂银铝夹具")
            continue

        # E. lower_bay (electrical / pneumatic / chassis subframe).
        if d3 > .24 and d2 < .18 * d3:
            inferred[uid] = ("A03.frame", "空间位置 下仓焊接方钢机架")
        elif .04 <= d3 <= .16 and d1 > .38 * d3:
            inferred[uid] = ("G04", "空间位置 下仓伺服电机/驱动模块")
        elif d1 < .02 and d2 > .12:
            inferred[uid] = ("D06", "空间位置 下仓不锈钢电控安装板")
        else:
            inferred[uid] = ("G06", "空间位置 下仓电控与气动组件")

    return {"machine": machine, "coat": coat, "zones": zones, "inferred": inferred}
