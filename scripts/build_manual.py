"""构建南极秦岭站高比例新能源微电网 MILP 调度平台《软件使用说明书》

特点：
1. 9 大完整章节（新增「第 1 章 项目背景、设计目的及产品特征」与「第 9 章 项目总结」），全篇平实说人话、零 AI 套话；
2. 内嵌 12 张全站核心界面实景图 + 2 幅高清 SVG 矢量架构图 + 8 个手把手实战示例共 31 步「每步必有对应实景操作截图」；
3. 生成 100% 离线单文件 `docs/software_manual.html` 与 A4 出版级中文 `docs/software_manual.pdf`。
"""
from __future__ import annotations

import argparse
import base64
import html
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config as app_config
from common.manual_export import MANUAL_HTML_PATH, ensure_manual_pdf

ASSETS_DIR = ROOT / "docs" / "manual_assets"
STEPS_DIR = ASSETS_DIR / "steps"


def _data_uri(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"缺少说明书实景截图: {path}")
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _figure(filename: str, fig_no: str, title: str, desc: str) -> str:
    uri = _data_uri(ASSETS_DIR / filename)
    return f"""
    <figure class="shot-card">
      <div class="shot-frame"><img src="{uri}" alt="{html.escape(title)}" loading="lazy"></div>
      <figcaption>
        <span class="fig-badge">{html.escape(fig_no)}</span>
        <strong>{html.escape(title)}</strong>
        <span class="fig-desc">{html.escape(desc)}</span>
      </figcaption>
    </figure>
    """


def _step_card(step_no: int, title: str, action_html: str, shot_file: str, caption: str, tip: str = "") -> str:
    uri = _data_uri(STEPS_DIR / shot_file)
    tip_html = f'<div class="step-tip"><strong>看什么 / 注意点：</strong>{tip}</div>' if tip else ""
    return f"""
    <div class="step-card">
      <div class="step-head">
        <span class="step-num">第 {step_no} 步</span>
        <strong>{html.escape(title)}</strong>
      </div>
      <div class="step-body">
        <p class="step-action">{action_html}</p>
        {tip_html}
        <figure class="step-shot">
          <div class="shot-frame"><img src="{uri}" alt="{html.escape(caption)}" loading="lazy"></div>
          <figcaption>{html.escape(caption)}</figcaption>
        </figure>
      </div>
    </div>
    """


SVG_THREE_TIER = """
<svg class="arch-svg" viewBox="0 0 920 260" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="三层协同优化架构图">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
    </marker>
  </defs>
  <rect x="6" y="6" width="908" height="248" rx="12" fill="var(--svg-bg)" stroke="var(--border-strong)" stroke-width="1.2"/>
  <text x="24" y="32" font-size="13" font-weight="700" fill="var(--text-primary)">周前看大势、日前排细账、日内兜波动 —— 三层协同调度关系图</text>

  <rect x="24" y="50" width="252" height="148" rx="10" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.8"/>
  <rect x="24" y="50" width="252" height="30" rx="10" fill="#0284c7"/>
  <text x="38" y="70" font-size="12.5" font-weight="700" fill="#ffffff">L1 周前计划 (weekly_plan)</text>
  <text x="38" y="100" font-size="11.5" fill="var(--text-primary)">• 管未来 7 天（168 步 × 每步 1 小时）</text>
  <text x="38" y="120" font-size="11.5" fill="var(--text-primary)">• 干什么：有大风提前制氢，遇暴雪留足油氢</text>
  <text x="38" y="140" font-size="11.5" fill="var(--text-primary)">• 独立建模：自带模式、安全边界与控制开关</text>
  <text x="38" y="160" font-size="11.5" fill="#0284c7" font-weight="600">→ 传给下层：每天结束该留多少氢、多少电</text>
  <text x="38" y="180" font-size="11.5" fill="#0284c7" font-weight="600">→ 传给下层：柴油机一周的大致启停安排</text>

  <line x1="276" y1="124" x2="328" y2="124" stroke="#0284c7" stroke-width="2.2" marker-end="url(#arr)"/>
  <text x="302" y="114" text-anchor="middle" font-size="10.5" fill="#0284c7" font-weight="600">日末目标</text>

  <rect x="334" y="50" width="252" height="148" rx="10" fill="var(--card-bg)" stroke="#059669" stroke-width="1.8"/>
  <rect x="334" y="50" width="252" height="30" rx="10" fill="#059669"/>
  <text x="348" y="70" font-size="12.5" font-weight="700" fill="#ffffff">L2 日前计划 (daily_plan)</text>
  <text x="348" y="100" font-size="11.5" fill="var(--text-primary)">• 管未来 24 小时（96 步 × 每步 15 分钟）</text>
  <text x="348" y="120" font-size="11.5" fill="var(--text-primary)">• 干什么：踩着周前日末目标，排好次日细账</text>
  <text x="348" y="140" font-size="11.5" fill="var(--text-primary)">• 算清负荷：保命基荷 + 采暖调峰 + 可挪科研</text>
  <text x="348" y="160" font-size="11.5" fill="#059669" font-weight="600">→ 传给下层：次日 96 个时段的参考出力曲线</text>
  <text x="348" y="180" font-size="11.5" fill="#059669" font-weight="600">→ 传给下层：每 15 分钟旋转备用安全底线</text>

  <line x1="586" y1="124" x2="638" y2="124" stroke="#059669" stroke-width="2.2" marker-end="url(#arr-g)"/>
  <text x="612" y="114" text-anchor="middle" font-size="10.5" fill="#059669" font-weight="600">日前参考</text>

  <rect x="644" y="50" width="252" height="148" rx="10" fill="var(--card-bg)" stroke="#d97706" stroke-width="1.8"/>
  <rect x="644" y="50" width="252" height="30" rx="10" fill="#d97706"/>
  <text x="658" y="70" font-size="12.5" font-weight="700" fill="#ffffff">L3 日内滚动 (hourly_plan)</text>
  <text x="658" y="100" font-size="11.5" fill="var(--text-primary)">• 看未来 4 小时（16×15m），但只发当下第 1 步</text>
  <text x="658" y="120" font-size="11.5" fill="var(--text-primary)">• 干什么：按刚更新的风光实测，马上纠偏</text>
  <text x="658" y="140" font-size="11.5" fill="var(--text-primary)">• 支持闭环仿真：连滚 4/8/16 步看抗扰表现</text>
  <text x="658" y="160" font-size="11.5" fill="#d97706" font-weight="600">→ 输出：每台电池/氢/柴发的当下精确 kW 定值</text>
  <text x="658" y="180" font-size="11.5" fill="#d97706" font-weight="600">→ 校核：构网电源撑不撑得住、备用够不够</text>

  <path d="M 770 198 L 770 232 L 150 232 L 150 198" fill="none" stroke="#64748b" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#arr)"/>
  <rect x="300" y="220" width="320" height="22" rx="11" fill="var(--subtle-bg)" stroke="var(--border-strong)"/>
  <text x="460" y="235" text-anchor="middle" font-size="11" fill="var(--text-secondary)">每一步真实执行完，电池余电、氢罐余量、机组运行状态自动回写落库</text>
</svg>
"""

SVG_RTDB_FLOW = """
<svg class="arch-svg" viewBox="0 0 920 235" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="五大RTDB数据源读写架构图">
  <defs>
    <marker id="a2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="a3" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
    </marker>
  </defs>
  <rect x="6" y="6" width="908" height="223" rx="12" fill="var(--svg-bg)" stroke="var(--border-strong)" stroke-width="1.2"/>
  <text x="24" y="30" font-size="13" font-weight="700" fill="var(--text-primary)">五个数据库怎么流转：外部四个输入库 → 求解器算完 → 写进 schedule.db 给页面展示</text>

  <rect x="24" y="46" width="215" height="36" rx="7" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.4"/>
  <text x="36" y="68" font-size="11.5" font-weight="700" fill="var(--text-primary)">devices.db <tspan font-weight="400" fill="var(--text-secondary)">(站里有哪些设备)</tspan></text>

  <rect x="24" y="90" width="215" height="36" rx="7" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.4"/>
  <text x="36" y="112" font-size="11.5" font-weight="700" fill="var(--text-primary)">renewgen.db <tspan font-weight="400" fill="var(--text-secondary)">(风/光发多少电)</tspan></text>

  <rect x="24" y="134" width="215" height="36" rx="7" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.4"/>
  <text x="36" y="156" font-size="11.5" font-weight="700" fill="var(--text-primary)">load.db <tspan font-weight="400" fill="var(--text-secondary)">(全站用多少电)</tspan></text>

  <rect x="24" y="178" width="215" height="36" rx="7" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.4"/>
  <text x="36" y="200" font-size="11.5" font-weight="700" fill="var(--text-primary)">weather.db <tspan font-weight="400" fill="var(--text-secondary)">(风速/光照/气温)</tspan></text>

  <path d="M 239 64 L 296 128 M 239 108 L 296 128 M 239 152 L 296 128 M 239 196 L 296 128" fill="none" stroke="#0284c7" stroke-width="1.5" marker-end="url(#a2)"/>

  <rect x="302" y="54" width="268" height="150" rx="10" fill="var(--card-bg)" stroke="#7c3aed" stroke-width="1.8"/>
  <text x="436" y="78" text-anchor="middle" font-size="12.5" font-weight="700" fill="#7c3aed">后端调度服务 (FastAPI + Pyomo)</text>
  <text x="318" y="102" font-size="11.5" fill="var(--text-primary)">• 缺库/缺表自动建空表，绝不编假数据</text>
  <text x="318" y="122" font-size="11.5" fill="var(--text-primary)">• 直接兼容 RTDB 原生表与托管分表</text>
  <text x="318" y="142" font-size="11.5" fill="var(--text-primary)">• 严格调 MILP 求解器：HiGHS/CPLEX/CBC</text>
  <text x="318" y="162" font-size="11.5" fill="var(--text-primary)">• 求解过程通过 SSE 实时推送到网页终端</text>
  <text x="318" y="182" font-size="11.5" fill="var(--text-primary)">• 算完再独立复核一次，过关才标 PASS</text>

  <line x1="570" y1="100" x2="634" y2="100" stroke="#059669" stroke-width="2" marker-end="url(#a3)"/>
  <rect x="640" y="52" width="256" height="82" rx="9" fill="var(--card-bg)" stroke="#059669" stroke-width="1.6"/>
  <text x="654" y="74" font-size="12" font-weight="700" fill="#059669">schedule.db (调度主数据库)</text>
  <text x="654" y="95" font-size="11" fill="var(--text-primary)">• 各层计算模式 / 运行结果 / 过程日志</text>
  <text x="654" y="113" font-size="11" fill="var(--text-primary)">• 各层独立暂停/发布/回退控制状态</text>
  <text x="654" y="128" font-size="11" fill="var(--text-primary)">• schedule_dispatch_intervals 扁平结果宽表</text>

  <line x1="570" y1="176" x2="634" y2="176" stroke="#0284c7" stroke-width="2" marker-end="url(#a2)"/>
  <rect x="640" y="148" width="256" height="62" rx="9" fill="var(--card-bg)" stroke="#0284c7" stroke-width="1.6"/>
  <text x="654" y="170" font-size="12" font-weight="700" fill="#0284c7">浏览器操作界面 (Portal + 12 子页)</text>
  <text x="654" y="190" font-size="11" fill="var(--text-primary)">• 14 套皮肤、中英俄三语、Ctrl+K 快捷搜索</text>
  <text x="654" y="204" font-size="11" fill="var(--text-primary)">• 库里有什么就画什么，没数据一律显示“—”</text>
</svg>
"""


def build_manual_html() -> str:
    build_date = datetime.now().strftime("%Y-%m-%d")
    listen_host = app_config.get_host()
    connect_host = "127.0.0.1" if listen_host in ("0.0.0.0", "::", "") else listen_host
    web_port = app_config.get_port("web")
    mcp_port = app_config.get_port("mcp")
    web_base_url = f"http://{connect_host}:{web_port}"

    figs = {
        "home_corr": _figure(
            "01_home_corridor.png", "图 5-1", "系统首页（分页 1：气象与多能耦合时空走廊 + 三层瀑布卡）",
            "上面看整周或整天风、光、负荷与强风/暴雪背景，下面直接总览周前、日前、日内三层结果并一键跳进各子页面。",
        ),
        "home_topo": _figure(
            "01b_home_topology.png", "图 5-2", "系统首页（分页 2：多能流闭环拓扑 + 右侧实时遥测舱）",
            "左边看清此刻风、光、柴发、电池、氢系统谁在发、谁在吃；右边看供电占比环图、备用覆盖率、氢罐/电池液位和 4 条气象影响量化条。",
        ),
        "system": _figure(
            "02_system_screen.png", "图 5-3", "整站大屏（全站拓扑、电源构成、氢储液位与机组负载）",
            "站长或值班员一眼看清全站多能流向、发电占比、减柴省油效果以及每台设备当前扛了多少负荷。",
        ),
        "weekly": _figure(
            "03_weekly_screen.png", "图 5-4", "周前调度大屏（6 焦点指标 + 双分页主图 + 液位舱 + 7 日能源日历 + 甘特图）",
            "顶部 6 个大字槽把 7 天总负荷、绿电、弃电、烧油、成本和极端风温亮出来；左下 7 天日历卡片一眼分出哪天零柴、哪天有寒潮。",
        ),
        "daily": _figure(
            "04_daily_screen.png", "图 5-5", "日前调度大屏（24h 功率平衡 + 引导三弧表 + 96 点备用走廊 + 24h 热力图）",
            "右下角 4 行 × 24 小时热力格不用挨个点曲线，扫一眼颜色深浅就知道全天几点风光旺、几点电池充放、几点制氢、几点开了柴油机。",
        ),
        "intraday": _figure(
            "05_intraday_screen.png", "图 5-6", "日内滚动大屏（16×15m 窗口 + T0 下发定值表 + 扰动吸收 + 构网表盘）",
            "顶栏可直接注入 -30% 等风速跌落做演练；右上列表带条形负载条，直接列出当下 T0 步要发给每台设备的精确 kW 定值。",
        ),
        "input": _figure(
            "06_module_input.png", "图 5-7", "输入数据工作区（左侧计算模式栏 + 鼠标拖拽曲线 + 下方参数明细表）",
            "最左边是可拖宽、可拖拽排序的计算模式列表；右上方曲线按住鼠标就能直接拖着改；下方 4/5 个标签页管齐曲线、柴发、储能、氢能和初态。",
        ),
        "run": _figure(
            "07_module_run.png", "图 5-8", "算法与安全工作台（LIVE SSE 进度条 + 子系统开关 + 参数/安全双表 + 初态/求解器右栏）",
            "把求解器配置、跨层衔接和孤岛安全边界整合在一张屏里，点一次「保存配置」全部存好，再也不用切两个页面重复填数。",
        ),
        "output": _figure(
            "08_module_output.png", "图 5-9", "输出结果页（双轴功率/SOC 与氢能曲线 + 右侧核心指标栏 + 分步明细表）",
            "把 7 项核心统计指标挪到最右边竖排，让中间的电功率/SOC 曲线、氢能曲线和 15 列分步明细表尽量宽敞。",
        ),
        "compare": _figure(
            "08b_module_compare.png", "图 5-10", "多计算模式横向对比（多套方案曲线叠画 + 相对基准省油/成本差值表）",
            "勾选想对比的模式和指标，曲线直接叠在一张图上，下面自动算出每套方案比基准多烧还是少烧了多少升柴油。",
        ),
        "logs": _figure(
            "09_module_logs.png", "图 5-11", "控制与日志台（本层独立暂停/恢复/发布/回退 + SSE 实时终端 + 历史运行表）",
            "周前、日前、日内各管各的启停与发布状态；日志区像命令行一样实时滚出 [1/6]~[6/6] 求解步骤，点历史记录行即可回看那次的日志。",
        ),
        "console": _figure(
            "10_console.png", "图 5-12", "系统首页第 3 分页（储氢 / SOC / 柴油轨迹 + 三连仪表 + 三层多能减柴评价总账）",
            "与首页时空走廊、多能流拓扑共享顶部周前/日前/日内切换与时间游标，一屏汇总三层负荷、绿电、弃电、制氢、柴油、节油、减碳、多模式评价及一键直达子页。",
        ),
        "ai_assistant": _figure(
            "11_ai_assistant.png", "图 5-13", "内置 DeepSeek + Agent Harness 全功能 AI 工作台（左侧历史 + 分屏日志/结果 + 独立 Client ID）",
            "顶栏「AI 助手」或 Alt+A 一键呼出，支持 8 向自由调节窗口尺寸、风格跟随 14 套主画面、左侧历史筛选与删除、独立结果页/分屏、指令排队与实时插入，以及 ≥50 人独立并发隔离。",
        ),
    }

    # ==================== 8 个实战示例 × 31 步全分步图解 ====================
    tut1_steps = "".join([
        _step_card(
            1, "打开首页，先确认服务和数据库都在线",
            f"在终端运行 <code>python run.py</code>（或 <code>python -m uvicorn api.main:app --host {html.escape(listen_host)} --port {web_port}</code>）后，用浏览器打开 <code>{html.escape(web_base_url)}/</code>（注意 Windows 上别敲 <code>0.0.0.0</code>）。盯住顶栏左上角，看到绿色 <code>SQLite 在线</code> 和 <code>孤岛模式</code>，说明五库连通正常。",
            "t1_s1_home_online.jpg",
            f"示例 1 · 步骤 1：打开 {web_base_url} 确认顶栏「SQLite 在线」「孤岛模式」与默认 HiGHS 求解器",
            "如果顶栏提示数据库没模型，不用慌，进任意模块的「输入数据」点「同步电网模型」或「手工录入站区模型」即可。",
        ),
        _step_card(
            2, "点右上角「三层联动」，再用聚焦按钮看风光与制氢配合",
            "点击顶栏右上角蓝色 <strong>「三层联动」</strong> 按钮，后台会自动按顺序算完周前、日前、日内三层计划。算完后点击曲线右上方的 <strong>「风速↔制氢」</strong>，把画面聚焦到风速、风电出力、制氢功率和储氢量 4 条线上，下方三张卡片同时给出 L1→L2→L3 全貌。",
            "t1_s2_focus_cascade.jpg",
            "示例 1 · 步骤 2：切换「风速↔制氢」聚焦视角，同步核对下方 L1 周前 → L2 日前 → L3 日内三层瀑布卡片",
            "背景青色竖带表示「强下降风蓄氢」窗口，暗红竖带表示「寒潮暴雪」窗口，能直接看出大风来时有没有抓紧制氢。",
        ),
        _step_card(
            3, "切到第 2 个分页，看懂此刻全站电往哪儿流",
            "点击主视窗左上角的第 2 个分页标签 <strong>「气象驱动多能流闭环（当前游标）」</strong>。左边拓扑图画出当前这一步风电、光伏、柴发、储能和氢系统的实时流向；右边遥测舱同步给出供电占比环图、绿电渗透、备用覆盖和氢罐/电池液位。",
            "t1_s3_topology_tab.jpg",
            "示例 1 · 步骤 3：切换至首页分页 2「气象驱动多能流闭环」，查看宽幅拓扑与右侧三段式实时遥测舱",
            "切到分页 2 后，原来属于曲线页的「全耦合/风速↔制氢」按钮会自动收起，画面干净不杂乱。",
        ),
        _step_card(
            4, "拖动时间轴滑块（或点 ▶ 播放），回放任意时刻的运行状态",
            "把首页顶部最右边的滑块拖到 <code>T48</code>（或直接点 <code>▶</code> 自动播放），你会看到顶部风速、辐照、气温数字与拓扑图、右侧遥测舱里的数值和液位条一起实时跳动，就像在看站里的实时运行录像。",
            "t1_s4_slider_playback.jpg",
            "示例 1 · 步骤 4：拖动游标至 T48，观察气象数值、母线能量流与右侧实时遥测舱同步刷新",
            "顶栏右侧的「周前 / 日前 / 日内」切换按钮可以让你随时换一套时间尺度来回放。",
        ),
    ])

    tut2_steps = "".join([
        _step_card(
            1, "进入「周前计划 → 输入数据」，先看左侧计算模式列表",
            "在左栏点开 <strong>「周前计划」→「输入数据」</strong>。紧贴目录树右边就是周前专属的「计算模式」侧栏，默认已有 3 套互不干扰的策略（如极寒高安全保守、无氢能对照基线、新能源+氢储优先）。",
            "t2_s1_weekly_input.jpg",
            "示例 2 · 步骤 1：进入周前输入数据页，确认左侧计算模式列表与当前选中的策略",
            "每套模式都有自己独立的一份设备台账、预测曲线和算法参数，改这套绝不会碰坏另外几套。",
        ),
        _step_card(
            2, "点 ⧉ 复制一套副本，专门用来做暴雪压测",
            "把鼠标移到想借鉴的模式卡片上，点击右下角第 2 个小按钮 <strong><code>⧉</code>（复制模式）</strong>。弹窗会自动填好「原名 - 副本」和新 ID，你改成 <code>极寒暴雪压测版</code> 点确认即可克隆出一套独立实验沙箱。",
            "t2_s2_copy_mode_modal.jpg",
            "示例 2 · 步骤 2：点击卡片右下角 ⧉ 弹出「复制计算模式」窗口，一键深拷贝创建对照方案",
            "想给已有模式改名，直接双击卡片上的名称或点 ✎ 铅笔图标就行；按住左侧 ⋮⋮ 还能上下拖顺序。",
        ),
        _step_card(
            3, "切到「风电 (kW)」，直接用鼠标拖曲线或点 -10% 压低风电",
            "在上方预测曲线面板把曲线切到 <strong>「风电 (kW)」</strong>，刷子宽度选 <strong>「柔和 ±4」</strong>，直接按住鼠标在暴雪时段往下拖，或者点工具栏 <strong>「-10%」</strong> 快速整体下调风电。拖错了随时点「撤销」。",
            "t2_s3_edit_wind_curve.jpg",
            "示例 2 · 步骤 3：切换风电曲线、设置柔和 ±4 刷宽并压低风电出力模拟弱风暴雪",
            "鼠标拖完之后，下面明细表里的数字会马上跟着变，记得最后点蓝色「保存至当前模式」才真正落库。",
        ),
        _step_card(
            4, "切到下方「柴发与油耗曲线」，微调柴油单价与分段油耗",
            "点击下半区子标签 <strong>「柴发与油耗曲线」</strong>。左边表格可以直接改每台柴油机的功率上下限、油价和启停费（输入框无缝嵌在格子里，支持任意小数不报红框）；右边实时画出对应机组的分段线性油耗曲线，改完点右上角 <strong>「保存至当前模式」</strong>。",
            "t2_s4_diesel_fuel_edit.jpg",
            "示例 2 · 步骤 4：在「柴发与油耗曲线」标签页编辑机组油价、出力上下限并实时预览分段油耗曲线",
            "如果站里要临时加一台备用柴发做方案测算，点表格工具条的「+ 新增柴发」就能直接加上。",
        ),
        _step_card(
            5, "跑完批量求解，在「多计算模式对比」里看省了多少油",
            "切到「算法与安全」点「批量求解全部」，算完会自动跳到 <strong>「输出结果 → 多计算模式对比」</strong>。上方勾选参与对比的模式，下拉挑 <code>柴发功率 (kW)</code> 或 <code>累计柴油消耗 (L)</code> 同图叠画；下方对比矩阵自动算出相对基准的柴油差值（ΔL）和运行成本。",
            "t2_s5_compare_modes.jpg",
            "示例 2 · 步骤 5：在「多计算模式对比」视图叠加多方案曲线，并核查下方柴油与成本差值表",
            "多套方案对比完，哪套既安全（PASS）又省油、省钱，一目了然，直接拿去做运行决策依据。",
        ),
    ])

    tut3_steps = "".join([
        _step_card(
            1, "进「日前计划 → 算法与安全」，选定要排哪一天并勾上「承接周前边界」",
            "在左栏点开 <strong>「日前计划」→「算法与安全」</strong>。先看顶部胶囊开关，确保 <strong>「承接周前边界」</strong> 已勾亮；再在左表把 <code>目标调度日</code> 选成 <code>D3</code>，<code>衔接周前模式</code> 保持「自动匹配同名/最新」或指定某套周前模式。",
            "t3_s1_daily_guidance.jpg",
            "示例 3 · 步骤 1：在日前「算法与安全」勾选承接周前边界，并指定目标调度日为 D3",
            "这样做的好处是：日前不会只顾今天省油把氢罐放空，而是乖乖朝着周前给 D3 定好的日末储氢/SOC 目标走。",
        ),
        _step_card(
            2, "在右表调紧孤岛安全边界，顺便看一眼右边求解器状态",
            "直接在旁边 <strong>「孤岛安全边界」</strong> 表里把 <code>负荷备用比</code> 调到 <code>0.12</code>，把最右侧状态栏切到 <strong>「求解器」</strong> 标签确认 HiGHS 显示绿色 <code>OK</code>，然后点顶部蓝色 <strong>「启动当前模式 MILP」</strong>（点启动会自动先保存再算）。",
            "t3_s2_daily_security_solver.jpg",
            "示例 3 · 步骤 2：在右表设定日前独立负荷备用比，并核验右侧 HiGHS 求解器可用状态",
            "日前的安全参数和周前、日内完全分开保存，这里调紧 0.12 绝不会把周前或日内的设置改掉。",
        ),
        _step_card(
            3, "到日前「输出结果」，对照右边指标栏看 96 步双轴曲线",
            "算完切到 <strong>「日前计划 → 输出结果」</strong>。左边看 96 步（每 15 分钟一个点）的电功率与 SOC 双轴曲线，点「氢能运行曲线」可切换看制氢/产氢/氢电/用氢/储氢 5 条线；右边竖栏把 24 小时总负荷、绿电、柴发、柴油、弃电、成本和安全结论一眼列齐。",
            "t3_s3_daily_output.jpg",
            "示例 3 · 步骤 3：查看日前 96×15m 单模式输出结果与右侧纵向核心指标栏",
            "当日前成功衔接周前时，右侧指标栏还会多出一枚「衔接周前 SOC 差」徽标，曲线上也能勾选叠加周前参考虚线。",
        ),
        _step_card(
            4, "切回日前「调度大屏」，用 24h 热力图和备用走廊做最终把关",
            "点左栏 <strong>「日前计划 → 调度大屏」</strong>。重点看下面两块：左下 <strong>「96点孤岛旋转备用安全走廊」</strong> 确认绿色可用备用始终包住红色需求线；右下 <strong>「24h 多能时段运行热力矩阵」</strong> 一眼扫清 00:00–23:00 每个小时风光、储能、制氢、柴发谁在干活。",
            "t3_s4_daily_screen_heatmap.jpg",
            "示例 3 · 步骤 4：在日前大屏核验 96 点旋转备用走廊与 4 行 × 24 时多能运行热力矩阵",
            "把鼠标悬停在热力矩阵任意一个小色块上，都会浮出该小时精确的平均功率 kW 数值。",
        ),
    ])

    tut4_steps = "".join([
        _step_card(
            1, "进入「日内滚动 → 调度大屏」，先看当前 T0 步负荷与下发定值",
            "点左栏 <strong>「日内滚动 → 调度大屏」</strong>。顶部 6 个焦点槽直接报出当下 <code>T0 瞬时负荷</code>、超短期风速、扰动幅度、旋转备用余量和窗口柴油；右上表已按设备列出当下 T0 步该发多少 kW。",
            "t4_s1_intraday_overview.jpg",
            "示例 4 · 步骤 1：进入日内滚动大屏，核对 T0 瞬时负荷、滚动窗口与右上 T0 精确下发定值表",
            "日内每次看未来 4 小时（16 步），但真正发给现场执行的永远只有最前面的第 1 步（高亮橙框标出的 T0）。",
        ),
        _step_card(
            2, "把风速扰动拉到 Wind -30%，点击「闭环仿真」做抗扰演练",
            "在顶栏最右边操作区，把步数设为 <code>8×15m</code>，把风速扰动选为 <strong><code>Wind -30%</code></strong>（顶部「扰动注入」卡片立即变红警示，态势脉冲切为「寒潮暴雪预警」），随后点 <strong>「闭环仿真」</strong> 连滚 8 步，观察左下「扰动吸收与多能实时贡献分解」中电储和氢电如何顶上缺口。",
            "t4_s2_wind_perturbation.jpg",
            "示例 4 · 步骤 2：注入 Wind -30% 扰动并触发 8 步闭环仿真，观察顶部警示与左下多能扰动吸收分解",
            "如果只测当下这一步怎么应对，点蓝色「单步滚动」即可，1–2 秒就能出 T0 定值。",
        ),
        _step_card(
            3, "切换左上方第 2 个分页，盯紧电池 SOC、储氢趋势与构网安全表盘",
            "点左上面板上的 <strong>「实时 SOC &amp; 储氢轨迹」</strong> 分页，查看连续抗扰期间电池余电和储氢罐是不是下降过快；同时看右下角 3 枚弧表（绿电渗透 / 构网占比 / 备用覆盖）与实时液位舱，确认孤岛稳得住。",
            "t4_s3_intraday_h2soc.jpg",
            "示例 4 · 步骤 3：切换查看滚动窗口实时 SOC & 储氢双轨曲线，对照右下构网与备用安全表盘",
            "一旦右下「备用覆盖」或「构网占比」掉下来，就要及时评估是否需要提前起一台柴油机保底。",
        ),
        _step_card(
            4, "若需手动校准现场初值，去日内「输入数据 → 日内实时初态」改数",
            "点左栏 <strong>「日内滚动 → 输入数据」</strong>，切到下方最右侧标签 <strong>「日内实时初态」</strong>，即可直接改滚动起点步索引、各电池实测 SOC、氢罐余量和柴发当前开关机状态，改完保存再滚。",
            "t4_s4_intraday_runtime_init.jpg",
            "示例 4 · 步骤 4：在日内「输入数据 → 日内实时初态」手动校准电池 SOC、氢罐余量与柴发启停初态",
            "只有日内模块带有这个「日内实时初态」子标签，方便现场联调时对接实测遥测值。",
        ),
    ])

    tut5_steps = "".join([
        _step_card(
            1, "打开「日内滚动 → 控制与日志」，查看本层独立运行状态",
            "点左栏 <strong>「日内滚动 → 控制与日志」</strong>。顶部条清清楚楚写着 <code>日内滚动 · 独立控制</code> 和绿色 <code>AUTO: ON</code>，下面深色终端实时连着 <code>LIVE SSE</code>。",
            "t5_s1_intraday_ctrl_on.jpg",
            "示例 5 · 步骤 1：进入日内「控制与日志」台，查看日内独立控制状态（AUTO: ON）与实时日志终端",
            "点击终端上方「立即启动求解并看流」，可以在不离开本页的情况下直接盯着 [1/6]~[6/6] 全过程日志。",
        ),
        _step_card(
            2, "点「暂停自动」，只把日内自动滚动按暂停",
            "点击顶部控制条的 <strong>「暂停自动」</strong> 按钮，日内状态徽标立刻变成琥珀色 <code>AUTO: PAUSED</code>，并在下方日志流里自动记下一条暂停审计记录。",
            "t5_s2_intraday_paused.jpg",
            "示例 5 · 步骤 2：点击「暂停自动」后日内状态立即切换为 AUTO: PAUSED，审计流同步记录",
            "现场做设备检修或临时切手动下发时，先点暂停自动最安全。",
        ),
        _step_card(
            3, "切到「周前计划 → 控制与日志」，验证周前完全不受影响",
            "再点左栏 <strong>「周前计划 → 控制与日志」</strong>。你会看到周前的独立控制条依然稳稳显示绿色 <code>AUTO: ON</code>——三层的控制状态存在各自独立记录里，互不干扰。",
            "t5_s3_weekly_still_on.jpg",
            "示例 5 · 步骤 3：切换至周前「控制与日志」，实证周前依然为 AUTO: ON，三层控制彻底隔离",
            "同理，点击历史运行记录表的任意一行，日志终端会自动过滤出那一次运行对应的全部过程日志。",
        ),
        _step_card(
            4, "点红色「版本回退」，体验高危操作模态确认保护",
            "如果不小心发布了不满意的计划，点击红色 <strong>「版本回退」</strong>。系统绝不会静默直接执行，而是先弹出醒目的高危确认对话框（默认焦点停在安全的「取消」按钮上），核对对象无误再点确认才会真正回退。",
            "t5_s4_rollback_modal.jpg",
            "示例 5 · 步骤 4：点击「版本回退」触发高危操作模态确认弹窗，防止误点造成生产事故",
            "全站所有删除模式、重置初态、版本回退等不可逆操作都配有同类确认弹窗。",
        ),
    ])

    tut6_steps = "".join([
        _step_card(
            1, "点左栏顶部 ‹ 按钮，一键收成 56px 矢量图标轨",
            "看曲线或大表格嫌左栏占地方时，直接点左栏顶部的 <strong><code>‹</code></strong> 按钮。侧栏丝滑缩成 <code>56px</code> 紧凑图标轨，5 枚统一线宽 SVG 图标居中锁定，左侧滑动指示条精准跟在当前页图标旁，右边主图自动撑宽重绘。",
            "t6_s1_sidebar_collapsed.jpg",
            "示例 6 · 步骤 1：点击左栏 ‹ 折叠为 56px 紧凑矢量图标轨，为右侧大屏与曲线释放最大横向空间",
            "展开状态下，把鼠标移到左栏右边缘（亮起 2px 主题色细线）还能自由拖宽或拖窄，双击边缘一键恢复默认宽度。",
        ),
        _step_card(
            2, "图标轨下悬停任意图标，右侧安全弹出浮出式子菜单",
            "不用重新展开侧栏！直接把鼠标移到左侧「周前计划（周历图标）」上，紧贴图标右侧就会浮出完整的 5 项子菜单（调度大屏 / 输入数据 / 算法与安全 / 输出结果 / 控制与日志），鼠标移上去直接点就行。",
            "t6_s2_sidebar_flyout.jpg",
            "示例 6 · 步骤 2：在折叠图标轨状态下悬停周历图标，右侧弹出防裁切浮出式子菜单直达任意子页",
            "浮出菜单带 150ms 防抖关闭容错，鼠标斜着滑过去不会误关；按 Esc 键可立刻收起。",
        ),
        _step_card(
            3, "点顶栏三合一外观按钮，随心切换 14 套皮肤与中/英/俄三语",
            "点击顶栏右侧占宽极小的 <strong>「双色圆点 + 中」</strong> 合并按钮，上方一行一键切换 <code>中文 / EN / RU</code>，下方 14 套深浅皮肤（6 套浅色纸感 + 8 套暗黑/科幻）双色点选，点哪套全站和内嵌子页、Canvas 曲线瞬间同步换装。",
            "t6_s3_theme_lang_popover.jpg",
            "示例 6 · 步骤 3：点击顶栏紧凑三合一按钮展开 14 套深浅主题双色快选网格与中/英/俄实时语言切换",
            "白天在强光办公室推荐切「极简浅色 / 极地冰霜」，夜间值班室推荐「科幻·电光青 / 精密暗黑」。",
        ),
        _step_card(
            4, "按快捷键 Ctrl+K（或点 ⌘K），键盘盲操秒跳全站功能",
            "按下 <code>Ctrl+K</code> 打开全局命令面板，打几个字就能秒搜并回车直达任意大屏、触发三层联动或日内仿真，或者直接下载 HTML / PDF 版软件说明书。",
            "t6_s4_command_palette.jpg",
            "示例 6 · 步骤 4：通过 Ctrl+K 或顶栏 ⌘K 唤起全局命令面板，快速检索视图、求解与说明书下载",
            "用方向键 ↑↓ 选中、回车执行、Esc 关闭，全程不用动鼠标。",
        ),
    ])

    tut7_steps = "".join([
        _step_card(
            1, "在「输入数据 → 储能参数」细调电池容量、充放上限与日动作次数",
            "打开周前「输入数据」，点下方 <strong>「储能参数」</strong> 标签。每一台储能电池的容量 (kWh)、最大充/放电功率、充放效率、SOC 上下限、初始 SOC 和 <strong><code>日动作次数 (次/日)</code></strong> 都能直接进格修改，右上角还支持动态增删储能单元。",
            "t7_s1_bess_params.jpg",
            "示例 7 · 步骤 1：在「储能参数」标签页编辑各储能单元容量、效率、SOC 边界与 max_daily_cycles",
            "限制日动作次数能有效防止电池在调度方案里频繁浅充浅放折损寿命，改完别忘点「保存至当前模式」。",
        ),
        _step_card(
            2, "切到「氢能参数」，配置电解槽/氢罐/燃料电池效率与最小开机时间",
            "点开 <strong>「氢能参数」</strong> 标签，整套电-氢-电系统拆成电解制氢、储氢罐、燃料电池三段展示：可以直接调功率上下限、电氢/氢电转化效率、开机成本和 <strong><code>最小开机时间 (h)</code></strong>，系统会自动同步换算耗电系数和耗氢系数。",
            "t7_s2_h2_params.jpg",
            "示例 7 · 步骤 2：在「氢能参数」标签页精细配置电解槽、储氢罐与燃料电池全量物理参数",
            "最小开机时间设为 1–2 小时可避免电解槽或燃料电池每隔十几分钟频繁启停伤膜电极。",
        ),
        _step_card(
            3, "到「算法与安全」右侧查设备初态，按需单独重置本模式初态",
            "切到「算法与安全」，右侧 <strong>「设备初态」</strong> 栏把当前模式每台电池 SOC、氢罐余量和柴发初始出力列得清清楚楚。如果反复仿真后想把初态打回原点，点红色 <strong>「重置初态」</strong>，弹出确认框核对无误点确认即可——仅重置当前这一套模式。",
            "t7_s3_reset_runtime_modal.jpg",
            "示例 7 · 步骤 3：在「算法与安全」右侧点击「重置初态」，弹窗确认后仅重置当前模式设备初始状态",
            "重置单模式初态绝不会动到其他计算模式，也不会影响另外两个调度层级。",
        ),
    ])

    tut8_steps = "".join([
        _step_card(
            1, "在「输入数据」用 CSV 一键导出模板或批量粘贴/上传预测曲线",
            "打开任意模块「输入数据」，点曲线栏上的 <strong>「导出 CSV」</strong> 即可拿到带表头的标准文件；外部气象/预测模型跑出新数据后，点 <strong>「导入 CSV」</strong> 弹出导入框，既能选本地 <code>.csv</code> 文件也能直接把 Excel/CSV 文本粘进去一键覆盖当前模式曲线。",
            "t8_s1_csv_import_export.jpg",
            "示例 8 · 步骤 1：点击「导入 CSV」打开批量导入弹窗，支持上传文件或直接粘贴风/光/荷预测序列",
            "CSV 只需包含 <code>step,wind_kw,pv_kw,demand_kw</code> 四列，导入后系统自动校验步数与非负值。",
        ),
        _step_card(
            2, "在「输入数据 → 柴发与油耗曲线」核查机组分段油耗与比油耗",
            "在周前/日前/日内任一模块的「输入数据」下方点 <strong>「柴发与油耗曲线」</strong> 标签。直接审阅并编辑每台柴油机的最小/最大出力、爬坡、最小开停时间及各负荷点分段油耗（L/h），核查低负载段是否平滑合理。",
            "t8_s2_console_fuel_curve.jpg",
            "示例 8 · 步骤 2：在模块「输入数据 → 柴发与油耗曲线」检视并编辑站区柴油机分段线性油耗参数",
            "改动后按 <code>Ctrl+S</code> 保存即可立即在当前计算模式生效，不干扰其他对比模式。",
        ),
        _step_card(
            3, "在首页第 3 分页核对三层减柴评价总账，或用 Python 脚本读 RTDB 宽表",
            "回到系统首页切到第 3 分页 <strong>「储氢 / SOC / 柴油轨迹与三层评价总账」</strong>，一屏核对周前/日前/日内三层能耗、节油、减碳与多模式评价；如需对接外部 SCADA 或自动化巡检，直接按下方 15 行 Python 代码调 REST API 或读取 <code>schedule_dispatch_intervals</code> 宽表即可。",
            "t8_s3_console_control_audit.jpg",
            "示例 8 · 步骤 3：在首页第 3 分页核对储氢/SOC/柴油轨迹与三层多能减柴评价明细表",
            "所有 API 返回均为标准 JSON，且 <code>schedule_dispatch_intervals</code> 宽表可直接被 RTDB 引擎无缝读取。",
        ),
    ])

    tut9_steps = "".join([
        _step_card(
            1, "打开「AI 助手（Alt+A）」，运行快捷指令查站区真源与五大库源",
            "点击门户顶栏蓝色 <strong>「AI 助手」</strong>（或按 <code>Alt+A</code>）呼出工作台。依次点击底部快捷胶囊 <strong>「值班简报」</strong> 与 <strong>「库源巡检」</strong>，无需先填密钥即可直连本地 MCP 工具读取实时 <code>SOC / 储氢</code> 与五大 RTDB 数据库表状态，左侧自动沉淀历史指令卡片。",
            "t9_s1_open_briefing.jpg",
            "示例 9 · 步骤 1：呼出 AI 调度台并执行「值班简报」与「库源巡检」，左侧自动沉淀历史指令记录",
            "弹窗最底栏居中显示本机隔离 <code>Client ID</code>（如 <code>usr-manual99</code>），点击即可复制；≥50 人同时在线各自拥有独立空间。",
        ),
        _step_card(
            2, "切至独立「结果」直览页，使用上下份切换、复制、打印与下载工具",
            "点击主区顶栏 <strong>「结果」</strong> 标签，进入独立结果直览页查看完整高密度表格与报告结论；右上角配齐 <strong>上一份 / 下一份</strong>、<strong>复制</strong>、<strong>打印 / PDF</strong>、<strong>结果全屏</strong>、<strong>新窗口</strong> 与 <strong>下载（.md/.html）</strong> 全套工具。",
            "t9_s2_result_page.jpg",
            "示例 9 · 步骤 2：在独立「结果」页全幅审阅报告与真源数据表，并用右上角工具栏导出或切换上下份",
            "若模型输出包含完整交互式 HTML 页面，结果页会自动按主画面主题内嵌渲染，并提供「原文 / 网页」切换。",
        ),
        _step_card(
            3, "8 向自由拖拽调节窗口尺寸，并开启宽窗「分屏（日志 + 结果）」",
            "拖动弹窗任意四边或四角边缘将窗口拓宽至 <code>≥740px</code>（双击边缘一键复位，顶栏亦支持最大化/右侧停靠），点击 <strong>「分屏」</strong> 标签即可左看实时工具轨迹日志、右看完整结构化结果，中间分隔条同样可左右拖拽。",
            "t9_s3_split_resize.jpg",
            "示例 9 · 步骤 3：拖拽放大 AI 工作台并切换「分屏」模式，左侧历史、中间日志、右侧结果同屏联动",
            "窗口宽高、停靠态、侧栏宽度与分屏比例均会自动记忆到浏览器本地。",
        ),
        _step_card(
            4, "运行中连续发送指令自动进入「等候序列」，支持排序、删除与实时「↳ 插入当前」",
            "当上一条指令仍在执行时，继续输入或点选新指令会自动排入输入框上方的 <strong>「等候序列」</strong> 托盘（支持拖拽与上/下移排序、撤回编辑、直接删除）；点击任意排队条的 <strong><code>↳ 插入当前</code></strong>（或输入区 <strong>「插入」</strong> 按钮），可立即向运行中的 Harness 注入补充/修正指令；点击红色 <strong>「中止」</strong> 可优雅终止当前任务并自动拉起队列下一条。",
            "t9_s4_queue_steer.jpg",
            "示例 9 · 步骤 4：运行中展示「等候序列」排队托盘（上/下移、↳ 插入当前、撤回编辑、删除）与「插入 / 中止 / 排队」按钮",
            "底部输入框还支持键盘 <code>↑ / ↓</code> 快速翻阅并重用历史指令。",
        ),
        _step_card(
            5, "在左侧「历史指令」栏按关键词/状态筛选，并安全删除单条或批量历史",
            "在左侧 <strong>「历史指令」</strong> 顶部输入关键词（如 <code>库源</code>）或切状态下拉即时筛选；点条目右上角垃圾桶图标（或右键菜单选「删除当前筛选 / 清空全部历史」），系统会弹出稳居窗口最前方的模态二次确认框，确认后立即安全删除且绝不影响其他在线用户。",
            "t9_s5_history_delete_modal.jpg",
            "示例 9 · 步骤 5：左侧按关键词筛选历史指令并点击删除，模态二次确认框稳居最前方无遮挡",
            "正在执行中的指令受后端保护禁止删除，防止误删导致状态异常。",
        ),
        _step_card(
            6, "切换主画面 14 套深浅皮肤，AI 工作台与结果页 100% 同步跟随",
            "在主门户顶栏打开色点主题面板，切换任意浅色或暗色皮肤（例如 <strong>「极简明亮」</strong>），AI 工作台的顶栏、左侧历史栏、日志流、结果直览页及输入框全部瞬间同步配色，零深浅割裂穿帮。",
            "t9_s6_theme_follow.jpg",
            "示例 9 · 步骤 6：主门户切换至浅色「极简明亮」皮肤，AI 调度台全界面同步变浅色且高对比度清晰呈现",
            "简中 / English / Русский 三语切换同样会实时刷新 AI 工作台全部按钮与状态文案。",
        ),
        _step_card(
            7, "展开 ⚙ DeepSeek 配置面板，填入 API Key、测试连接或「换新 ID」切换独立空间",
            "点击窗口右上角 <strong>⚙ 设置</strong> 图标，填入 <code>DEEPSEEK_API_KEY</code>、选择 <code>deepseek-chat (V3)</code> 或 <code>deepseek-reasoner (R1)</code> 与最大工具步数，先点 <strong>「测试连接」</strong> 验证连通后点 <strong>「保存配置」</strong> 即可启用完整自由推理与自动隔离压测；如需在同一终端开全新隔离空间，点 <strong>「换新 ID」</strong> 保存即可。",
            "t9_s7_config_clientid.jpg",
            "示例 9 · 步骤 7：在 ⚙ DeepSeek & Harness 配置抽屉中管理密钥、模型、步数上限与独立 Client ID",
            "密钥保存在本地 <code>data/ai_config.json</code>（已加入 <code>.gitignore</code>）且下发前端严格脱敏；点 ⚙ 左侧扳手图标可随时查验 24 个工具的风险分级。",
        ),
    ])

    return f"""<!doctype html>
<html lang="zh-CN" data-reading-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>南极秦岭站高比例新能源微电网三层协同 MILP 调度平台 · 软件使用说明书</title>
  <style>
    :root,
    [data-reading-theme="light"] {{
      --bg: #f4f7fb;
      --surface: #ffffff;
      --subtle-bg: #f1f5f9;
      --card-bg: #ffffff;
      --svg-bg: #f8fafc;
      --text-primary: #0f172a;
      --text-secondary: #475569;
      --text-muted: #64748b;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --accent: #0284c7;
      --accent-soft: rgba(2, 132, 199, 0.10);
      --ok: #059669;
      --ok-soft: rgba(5, 150, 105, 0.11);
      --warn: #d97706;
      --warn-soft: rgba(217, 119, 6, 0.12);
      --danger: #dc2626;
      --code-bg: #0f172a;
      --code-fg: #e2e8f0;
      --shadow: 0 4px 18px rgba(15, 23, 42, 0.06);
      --font-sans: "Inter", "PingFang SC", "Microsoft YaHei", "Segoe UI", system-ui, sans-serif;
      --font-mono: "JetBrains Mono", "Cascadia Code", Consolas, ui-monospace, monospace;
    }}
    [data-reading-theme="dark"] {{
      --bg: #070d18;
      --surface: #0e1726;
      --subtle-bg: #152238;
      --card-bg: #111c2e;
      --svg-bg: #0b1322;
      --text-primary: #e8f1fb;
      --text-secondary: #9fb3cc;
      --text-muted: #6e86a6;
      --border: rgba(148, 163, 184, 0.18);
      --border-strong: rgba(56, 189, 248, 0.34);
      --accent: #38bdf8;
      --accent-soft: rgba(56, 189, 248, 0.14);
      --ok: #34d399;
      --ok-soft: rgba(52, 211, 153, 0.16);
      --warn: #fbbf24;
      --warn-soft: rgba(251, 191, 36, 0.16);
      --danger: #f87171;
      --code-bg: #040812;
      --code-fg: #dff4ff;
      --shadow: 0 8px 26px rgba(0, 0, 0, 0.35);
    }}

    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; font-size: 14px; }}
    body {{
      margin: 0;
      font-family: var(--font-sans);
      background: var(--bg);
      color: var(--text-primary);
      line-height: 1.7;
    }}

    .doc-topbar {{
      position: sticky; top: 0; z-index: 60; height: 50px; padding: 0 18px;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      background: var(--surface); border-bottom: 1px solid var(--border);
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
    }}
    .tb-brand {{ display: flex; align-items: center; gap: 10px; min-width: 0; }}
    .tb-logo {{
      width: 28px; height: 28px; border-radius: 7px;
      background: linear-gradient(135deg, #0284c7, #06b6d4); color: #fff;
      font-weight: 800; font-family: var(--font-mono);
      display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
    }}
    .tb-title {{ font-weight: 700; font-size: 14.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .tb-ver {{
      font-family: var(--font-mono); font-size: 11px; padding: 2px 7px; border-radius: 999px;
      background: var(--accent-soft); color: var(--accent); font-weight: 600; white-space: nowrap;
    }}
    .tb-actions {{ display: flex; align-items: center; gap: 7px; flex-shrink: 0; }}
    .btn {{
      height: 30px; padding: 0 12px; border-radius: 6px; border: 1px solid var(--border-strong);
      background: var(--subtle-bg); color: var(--text-primary); font-size: 12.5px; font-weight: 600;
      text-decoration: none; cursor: pointer; display: inline-flex; align-items: center; gap: 5px;
      white-space: nowrap; transition: border-color 150ms ease, background 150ms ease;
    }}
    .btn:hover {{ border-color: var(--accent); color: var(--accent); }}
    .btn-primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    .btn-primary:hover {{ filter: brightness(1.07); color: #fff; }}
    .btn-ok {{ background: var(--ok); border-color: var(--ok); color: #fff; }}
    .btn-ok:hover {{ filter: brightness(1.07); color: #fff; }}

    .doc-layout {{
      max-width: 1180px; margin: 0 auto;
      display: grid; grid-template-columns: 248px minmax(0, 210mm);
      justify-content: center;
      gap: 20px; padding: 20px 18px 48px; align-items: start;
    }}
    .doc-toc {{
      position: sticky; top: 66px; max-height: calc(100vh - 84px); overflow-y: auto;
      background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
      padding: 12px 10px; box-shadow: var(--shadow);
    }}
    .toc-head {{
      font-size: 12px; font-weight: 700; letter-spacing: 0.04em; color: var(--text-muted);
      padding: 0 8px 8px; border-bottom: 1px solid var(--border); margin-bottom: 6px;
    }}
    .toc-nav {{ position: relative; display: flex; flex-direction: column; gap: 2px; }}
    .toc-indicator {{
      position: absolute; left: 0; top: 0; width: 3px; height: 26px; border-radius: 3px;
      background: var(--accent); transition: transform 190ms cubic-bezier(0.2, 0, 0, 1), height 190ms ease;
      pointer-events: none;
    }}
    .toc-link {{
      display: block; padding: 5px 10px 5px 12px; border-radius: 6px;
      color: var(--text-secondary); text-decoration: none; font-size: 12.2px; line-height: 1.35;
      transition: background 120ms ease, color 120ms ease;
    }}
    .toc-link.sub {{ padding-left: 20px; font-size: 11.5px; color: var(--text-muted); }}
    .toc-link:hover {{ background: var(--subtle-bg); color: var(--text-primary); }}
    .toc-link.active {{ background: var(--accent-soft); color: var(--accent); font-weight: 700; }}

    /* 标准 A4 纸张幅面（210mm × 297mm）所见即所得排版，便于直接打印装订，严防图片超宽溢出 */
    .doc-content {{
      width: 210mm; max-width: 100%; box-sizing: border-box; overflow-x: hidden;
      background: var(--surface); border: 1px solid var(--border-strong); border-radius: 6px;
      padding: 16mm 15mm 18mm; box-shadow: 0 12px 32px rgba(15, 23, 42, 0.12); min-width: 0;
    }}
    .doc-content img {{ max-width: 100% !important; height: auto; box-sizing: border-box; }}

    .doc-cover {{
      padding: 22px 24px; border-radius: 10px;
      background: linear-gradient(135deg, #06182c 0%, #0b2d4d 55%, #0e4a6d 100%);
      color: #f0f9ff; margin-bottom: 22px; border: 1px solid rgba(56, 189, 248, 0.35);
    }}
    .cover-kicker {{
      font-family: var(--font-mono); font-size: 10.5px; letter-spacing: 0.1em;
      text-transform: uppercase; color: #38bdf8; margin-bottom: 8px;
    }}
    .doc-cover h1 {{ margin: 0 0 10px; font-size: 22px; line-height: 1.35; color: #fff; }}
    .cover-sub {{ margin: 0 0 16px; font-size: 13px; color: #cbd5e1; max-width: 100%; }}
    .cover-meta {{
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px;
      padding-top: 12px; border-top: 1px solid rgba(148, 163, 184, 0.25);
    }}
    .cm-box span {{ display: block; font-size: 10.5px; color: #94a3b8; }}
    .cm-box strong {{ font-family: var(--font-mono); font-size: 11.8px; color: #e0f2fe; }}

    h2 {{
      margin: 26px 0 10px; padding-bottom: 6px; border-bottom: 2px solid var(--accent);
      font-size: 17.5px; color: var(--text-primary); display: flex; align-items: center; gap: 8px;
      scroll-margin-top: 66px;
    }}
    .ch-num {{
      display: inline-flex; align-items: center; justify-content: center;
      padding: 2px 8px; border-radius: 6px; background: var(--accent); color: #fff;
      font-family: var(--font-mono); font-size: 12.5px; font-weight: 700;
    }}
    h3 {{ margin: 22px 0 8px; font-size: 16px; color: var(--text-primary); scroll-margin-top: 66px; }}
    p {{ margin: 0 0 10px; color: var(--text-primary); }}
    ul, ol {{ margin: 6px 0 12px; padding-left: 22px; }}
    li {{ margin-bottom: 5px; }}
    code {{
      font-family: var(--font-mono); font-size: 12.2px; padding: 1.5px 5px; border-radius: 4px;
      background: var(--subtle-bg); border: 1px solid var(--border); color: var(--accent);
    }}
    pre {{
      margin: 10px 0 14px; padding: 12px 14px; border-radius: 8px;
      background: var(--code-bg); color: var(--code-fg);
      font-family: var(--font-mono); font-size: 12px; line-height: 1.55;
      overflow-x: auto; border: 1px solid var(--border);
    }}
    pre code {{ background: transparent; border: 0; padding: 0; color: inherit; }}

    .tbl-wrap {{ overflow-x: auto; margin: 10px 0 16px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.8px; }}
    th, td {{ padding: 8px 10px; border: 1px solid var(--border); text-align: left; vertical-align: middle; }}
    th {{ background: var(--subtle-bg); font-weight: 700; color: var(--text-primary); white-space: nowrap; }}
    tbody tr:nth-child(even) {{ background: color-mix(in srgb, var(--subtle-bg) 45%, transparent); }}

    .feat-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 12px 0 18px; }}
    .feat-card {{
      padding: 12px 14px; border: 1px solid var(--border); border-top: 3px solid var(--accent);
      border-radius: 8px; background: var(--subtle-bg);
    }}
    .feat-card strong {{ display: block; font-size: 13.5px; margin-bottom: 4px; }}
    .feat-card p {{ margin: 0; font-size: 12.4px; color: var(--text-secondary); }}

    .callout {{
      padding: 11px 14px; border-radius: 8px; border: 1px solid var(--border);
      border-left: 4px solid var(--accent); background: var(--accent-soft);
      margin: 12px 0 16px; font-size: 13px;
    }}
    .callout.is-ok {{ border-left-color: var(--ok); background: var(--ok-soft); }}
    .callout.is-warn {{ border-left-color: var(--warn); background: var(--warn-soft); }}
    .callout strong {{ display: block; margin-bottom: 3px; }}

    /* 实战示例与分步图解卡片 */
    .tutorial-section {{
      margin: 22px 0 28px; padding: 16px 18px;
      border: 1px solid var(--border-strong); border-radius: 12px;
      background: color-mix(in srgb, var(--subtle-bg) 45%, var(--surface));
    }}
    .tut-header {{
      display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;
      padding-bottom: 10px; margin-bottom: 12px; border-bottom: 1px solid var(--border-strong);
    }}
    .tut-header h3 {{ margin: 0; font-size: 16.5px; color: var(--text-primary); }}
    .tut-tag {{
      font-family: var(--font-mono); font-size: 11px; padding: 2px 9px; border-radius: 999px;
      background: var(--ok-soft); color: var(--ok); font-weight: 700; white-space: nowrap;
    }}
    .tut-goal {{ margin: 0 0 12px; font-size: 13px; color: var(--text-secondary); }}

    .step-card {{
      margin: 12px 0 16px; border: 1px solid var(--border); border-radius: 10px;
      background: var(--card-bg); overflow: hidden; break-inside: avoid;
    }}
    .step-head {{
      padding: 8px 12px; background: var(--subtle-bg); border-bottom: 1px solid var(--border);
      display: flex; align-items: center; gap: 9px;
    }}
    .step-num {{
      font-family: var(--font-mono); font-size: 11px; font-weight: 800;
      padding: 2px 8px; border-radius: 999px; background: var(--accent); color: #fff; white-space: nowrap;
    }}
    .step-head strong {{ font-size: 13.5px; color: var(--text-primary); }}
    .step-body {{ padding: 10px 14px 12px; }}
    .step-action {{ margin: 0 0 8px; font-size: 13px; }}
    .step-tip {{
      margin: 0 0 10px; padding: 7px 10px; border-radius: 6px;
      background: var(--accent-soft); border-left: 3px solid var(--accent);
      font-size: 12.2px; color: var(--text-secondary);
    }}
    .step-shot {{
      margin: 0; max-width: 100%; box-sizing: border-box;
      border: 1px solid var(--border); border-radius: 8px; overflow: hidden; background: var(--subtle-bg);
    }}
    .step-shot figcaption {{ padding: 6px 10px; font-size: 11.8px; color: var(--text-secondary); font-weight: 600; }}

    .tut-check {{
      padding: 9px 12px; border-radius: 7px; background: var(--ok-soft);
      border-left: 3px solid var(--ok); color: var(--text-primary); font-size: 12.6px; margin-top: 10px;
    }}

    .arch-svg {{ width: 100%; max-width: 100%; height: auto; display: block; margin: 12px 0 18px; }}
    .shot-card {{
      margin: 14px 0 20px; max-width: 100%; box-sizing: border-box;
      border: 1px solid var(--border-strong); border-radius: 10px;
      overflow: hidden; background: var(--subtle-bg); break-inside: avoid;
    }}
    .shot-frame {{
      width: 100%; max-width: 100%; box-sizing: border-box; overflow: hidden;
      background: #040812; padding: 5px; border-bottom: 1px solid var(--border);
    }}
    .shot-frame img {{
      width: 100%; max-width: 100% !important; height: auto; display: block;
      object-fit: contain; border-radius: 4px;
    }}
    .shot-card figcaption {{
      padding: 9px 12px; font-size: 12.5px; display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px;
    }}
    .fig-badge {{
      font-family: var(--font-mono); font-size: 11px; padding: 1px 7px; border-radius: 4px;
      background: var(--accent); color: #fff; font-weight: 700;
    }}
    .fig-desc {{ width: 100%; color: var(--text-secondary); font-size: 12px; margin-top: 2px; }}

    .formula-box {{
      padding: 10px 14px; margin: 8px 0 12px; border-radius: 8px;
      border: 1px solid var(--border); background: var(--subtle-bg);
      font-family: var(--font-mono); font-size: 12.2px; line-height: 1.7; overflow-x: auto;
    }}
    .pill {{ display: inline-block; padding: 1px 7px; border-radius: 999px; font-family: var(--font-mono); font-size: 11px; font-weight: 700; }}
    .pill-get {{ background: rgba(2,132,199,0.14); color: #0284c7; }}
    .pill-post {{ background: rgba(5,150,105,0.14); color: #059669; }}
    .pill-put {{ background: rgba(217,119,6,0.16); color: #b45309; }}
    .pill-del {{ background: rgba(220,38,38,0.14); color: #dc2626; }}

    .doc-footer {{
      margin-top: 34px; padding-top: 14px; border-top: 1px solid var(--border);
      display: flex; justify-content: space-between; font-size: 12px; color: var(--text-muted);
    }}

    @media (max-width: 1020px) {{
      .doc-layout {{ grid-template-columns: 1fr; padding: 12px; }}
      .doc-toc {{ position: static; max-height: none; }}
      .doc-content {{ padding: 20px 18px; }}
      .cover-meta, .feat-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}

    @page {{
      size: A4 portrait;
      margin: 15mm 14mm 16mm 14mm;
      @top-left {{
        content: "南极秦岭站微电网调度平台 · 软件使用说明书（A4 打印版）";
        font-size: 8.5pt;
        color: #64748b;
      }}
      @top-right {{
        content: "v2.7.0";
        font-size: 8.5pt;
        color: #64748b;
      }}
      @bottom-center {{
        content: "第 " counter(page) " 页 / 共 " counter(pages) " 页";
        font-size: 8.5pt;
        color: #475569;
      }}
    }}
    @page :first {{
      @top-left {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-center {{ content: none; }}
    }}
    @media print {{
      html, body {{
        background: #fff !important; color: #0f172a !important; font-size: 9.8pt; line-height: 1.55;
        -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important;
      }}
      .doc-topbar, .doc-toc {{ display: none !important; }}
      .doc-layout {{ display: block !important; max-width: none !important; padding: 0 !important; }}
      .doc-content {{
        width: auto !important; max-width: none !important;
        border: 0 !important; border-radius: 0 !important; box-shadow: none !important;
        padding: 0 !important; background: #fff !important;
      }}
      .doc-cover {{
        break-after: page; page-break-after: always;
        padding: 22mm 14mm !important; margin-bottom: 0 !important;
      }}
      h2 {{
        break-before: page; page-break-before: always;
        margin-top: 0 !important; font-size: 14.5pt !important;
      }}
      #ch1 {{ break-before: auto; page-break-before: auto; }}
      h2, h3, .tut-header {{ page-break-after: avoid; break-after: avoid; }}
      table, tr, .shot-card, .step-card, .callout, .feat-card, .arch-svg, .formula-box {{
        break-inside: avoid; page-break-inside: avoid;
      }}
      figure, .shot-card, .step-shot, .shot-frame {{
        max-width: 100% !important; width: 100% !important; box-sizing: border-box !important; overflow: hidden !important;
      }}
      .shot-frame img {{
        max-width: 100% !important; width: auto !important; height: auto !important;
        max-height: 98mm; margin: 0 auto; object-fit: contain;
      }}
      .step-shot .shot-frame img {{
        max-width: 100% !important; width: auto !important; height: auto !important;
        max-height: 76mm; margin: 0 auto; object-fit: contain;
      }}
      .tutorial-section {{
        border-color: #cbd5e1 !important; background: #ffffff !important;
        padding: 10px 12px !important; margin: 12px 0 16px !important;
      }}
      .step-card {{ margin: 8px 0 10px !important; }}
      .step-body {{ padding: 7px 10px 9px !important; }}
      table {{ font-size: 8.6pt !important; }}
      th, td {{ padding: 5px 7px !important; }}
      pre {{ white-space: pre-wrap; word-break: break-word; font-size: 8.2pt !important; }}
      a {{ color: inherit; text-decoration: none; }}
    }}
  </style>
</head>
<body>
  <header class="doc-topbar">
    <div class="tb-brand">
      <span class="tb-logo">Q</span>
      <span class="tb-title">南极秦岭站微电网 MILP 调度平台 · 软件使用说明书</span>
      <span class="tb-ver">v2.7 · A4 打印版 · 51 图</span>
    </div>
    <div class="tb-actions">
      <a href="/" class="btn online-only">← 返回调度中心</a>
      <a href="/manual/download/html" class="btn btn-primary online-only" download>⬇ 下载 HTML</a>
      <a href="/manual/download/pdf" class="btn btn-ok online-only" download>⬇ 下载 A4 PDF</a>
      <button type="button" class="btn" id="btn-toggle-theme">☾ 深色阅读</button>
      <button type="button" class="btn" onclick="window.print()">🖨 A4 打印</button>
    </div>
  </header>

  <div class="doc-layout">
    <aside class="doc-toc" aria-label="说明书章节目录">
      <div class="toc-head">目录导航 (CONTENTS)</div>
      <nav class="toc-nav" id="toc-nav">
        <div class="toc-indicator" id="toc-indicator" aria-hidden="true"></div>
        <a class="toc-link active" href="#ch1">第 1 章 项目背景、设计目的与产品特征</a>
        <a class="toc-link" href="#ch2">第 2 章 系统怎么运转：三层协同</a>
        <a class="toc-link" href="#ch3">第 3 章 底层算什么：物理约束与 MILP</a>
        <a class="toc-link" href="#ch4">第 4 章 五个数据库从哪来、存哪去</a>
        <a class="toc-link" href="#ch5">第 5 章 界面功能逐项详解</a>
        <a class="toc-link sub" href="#sec5-1">5.1 顶栏与侧边栏 6 项顺手交互</a>
        <a class="toc-link sub" href="#sec5-2">5.2 系统首页（三分页与遥测舱）</a>
        <a class="toc-link sub" href="#sec5-3">5.3 整站 / 周前 / 日前 / 日内大屏</a>
        <a class="toc-link sub" href="#sec5-4">5.4 左侧计算模式管理栏</a>
        <a class="toc-link sub" href="#sec5-5">5.5 输入数据与拖拽改曲线</a>
        <a class="toc-link sub" href="#sec5-6">5.6 算法与安全工作台</a>
        <a class="toc-link sub" href="#sec5-7">5.7 输出结果与多模式对比</a>
        <a class="toc-link sub" href="#sec5-8">5.8 控制与日志台（SSE 实时流）</a>
        <a class="toc-link sub" href="#sec5-9">5.9 首页三层轨迹与评价总账</a>
        <a class="toc-link sub" href="#sec5-10">5.10 AI 助手弹窗（DeepSeek + Harness）</a>
        <a class="toc-link" href="#ch6">第 6 章 手把手实战教学（9 例 38 图）</a>
        <a class="toc-link sub" href="#tut1">示例 1：新手 5 分钟跑通三层联动</a>
        <a class="toc-link sub" href="#tut2">示例 2：周前暴雪压测与多模式比省油</a>
        <a class="toc-link sub" href="#tut3">示例 3：日前承接周前 D3 与热力分析</a>
        <a class="toc-link sub" href="#tut4">示例 4：日内阵风骤降 -30% 闭环仿真</a>
        <a class="toc-link sub" href="#tut5">示例 5：独立暂停、发布、回退与 SSE</a>
        <a class="toc-link sub" href="#tut6">示例 6：侧栏折叠、浮出菜单与换肤</a>
        <a class="toc-link sub" href="#tut7">示例 7：储能/氢能细调与初态重置</a>
        <a class="toc-link sub" href="#tut8">示例 8：CSV 导入、总账核查与 API 集成</a>
        <a class="toc-link sub" href="#tut9">示例 9：AI 调度台全功能实战（7 步 7 图）</a>
        <a class="toc-link" href="#ch7">第 7 章 常用接口、网址与 MCP 服务</a>
        <a class="toc-link sub" href="#sec7-3">7.3 标准 MCP 服务（AI 调用与安全门禁）</a>
        <a class="toc-link" href="#ch8">第 8 章 安装部署、测试与常见排错</a>
        <a class="toc-link" href="#ch9">第 9 章 项目总结</a>
      </nav>
    </aside>

    <main class="doc-content">
      <!-- 封面 -->
      <section class="doc-cover">
        <div class="cover-kicker">ANTARCTIC QINLING STATION · USER &amp; OPERATION MANUAL</div>
        <h1>南极秦岭站高比例新能源微电网<br>三层协同 MILP 调度平台 · 软件使用说明书</h1>
        <p class="cover-sub">
          一份写给一线调度员、站区运维工程师和科研仿真人员的实用操作手册。全书用大白话讲透系统怎么装、数据从哪来、每个页面怎么点，
          并附带 8 个从头到尾的实战示例，每一步都配有真实界面截图。
        </p>
        <div class="cover-meta">
          <div class="cm-box"><span>软件版本</span><strong>v2.7.0 (A4 打印版)</strong></div>
          <div class="cm-box"><span>核心求解器</span><strong>HiGHS / CPLEX / CBC</strong></div>
          <div class="cm-box"><span>全书实景截图</span><strong>51 张（含 38 步分步图解）</strong></div>
          <div class="cm-box"><span>更新日期</span><strong>{build_date}</strong></div>
        </div>
      </section>

      <!-- 第 1 章：项目背景、设计目的及产品特征 -->
      <h2 id="ch1"><span class="ch-num">第 1 章</span> 项目背景、设计目的与产品特征</h2>

      <h3>1.1 项目背景：为什么南极秦岭站需要专门做一套调度软件？</h3>
      <p>
        南极秦岭站（74°56′S, 163°42′E）建在罗斯海恩克斯堡岛上，没有国家大电网连进来，全站取暖、通信、生命保障和科考仪器全靠站里自己一张<strong>孤岛微电网</strong>撑着。
        在这儿搞供电，和内地园区完全不是一回事，现场有四个实打实的硬骨头：
      </p>
      <ul>
        <li><strong>烧柴油太贵、太难运</strong>：科考站用的极地柴油全靠破冰船一年集中运一次，储存成本和环保压力极大，能用风电、光伏顶上的，绝不多烧一升油。</li>
        <li><strong>极地天气翻脸快</strong>：风好的时候强下降风呼呼吹，风电发出来的电根本用不完；可一旦碰上连着两三天的暴风雪或静风寒潮，风光出力骤降，电采暖负荷反而飙升，全站供电马上吃紧。</li>
        <li><strong>只靠电池存不住几天电</strong>：锂电池反应快、能稳住电网频率，但容量有限，最多扛几个小时；要跨天、跨周把大风天的绿电存下来留给暴雪天用，必须把<strong>电解制氢 + 高压储氢罐 + 氢燃料电池</strong>拉进来打配合。</li>
        <li><strong>孤岛电网一不小心就失稳</strong>：风光占比高了以后，电网惯量变小，必须时刻算清在线的构网型储能（VSG）和同步柴油机够不够撑住网，备用容量能不能兜住下一刻阵风突降。</li>
      </ul>

      <h3>1.2 设计目的：这套软件具体要帮现场解决什么问题？</h3>
      <p>我们做这套软件，不是为了画几张好看的图，而是围绕现场值班与运行分析的 4 件真事展开：</p>
      <ol>
        <li><strong>提前算账，少烧柴油、少弃风弃光</strong>：用严格的数学优化（MILP）把未来 7 天、未来 24 小时和未来 4 小时的风光、电池、氢系统、柴油机和采暖负荷一起算明白，有大风早点制氢存着，尽量少开柴油机。</li>
        <li><strong>守住孤岛安全底线</strong>：每一次算出来的调度计划，不仅要求每一步功率严丝合缝，还必须硬性满足动态旋转备用和构网支撑容量，算完之后再走一遍独立复核，过关标 <code>PASS</code>，有风险立刻标红 <code>ALERT</code>。</li>
        <li><strong>让工程师放心做“如果……会怎样”的方案对比</strong>：天气预报不准、油价涨了、某台电池检修怎么办？软件让你可以随手复制出一套隔离的计算模式，直接用鼠标拖曲线、改参数，算完摆在一张表里比省油、比成本，绝不弄乱正在跑的生产方案。</li>
        <li><strong>一切数据讲真话，直接对接站区数据库</strong>：界面上看到的每一个数字，都直接来自站区 5 个真实的 SQLite / RTDB 数据库。库里没数就老老实实显示 <code>—</code>，绝不拿假曲线哄人。</li>
      </ol>

      <h3>1.3 产品特征：用起来和普通后台有什么不一样？</h3>
      <div class="feat-grid">
        <div class="feat-card">
          <strong>1. 三层彻底分开管，又能串起来跑</strong>
          <p>周前、日前、日内三层各有独立的计算模式、安全边界、启停发布开关和运行日志，互不打架；需要联合运行点一下「三层联动」就能从上到下自动衔接。</p>
        </div>
        <div class="feat-card">
          <strong>2. 严格 MILP 提速求解，绝不糊弄</strong>
          <p>柴油机按真实分段油耗曲线算账，计入最小开停时间和储能日循环上限；通过同构机组无损聚合、两阶段零失荷优先与未收敛 <code>NOT SOLVED</code> 拦截，又快又稳，绝不偷偷降级凑数。</p>
        </div>
        <div class="feat-card">
          <strong>3. 像画图一样改曲线，表格直接嵌着填</strong>
          <p>预测曲线按住鼠标就能连续拖，也支持 Excel/CSV 整表导入与 CSV/PNG 导出；参数表所有输入框无缝嵌在格子里并实时校验合法性，支持 <code>Ctrl+S</code> 保存与未保存防丢提醒。</p>
        </div>
        <div class="feat-card">
          <strong>4. 算到哪一步，网页实时看直播</strong>
          <p>单模式与批量全部求解均为后台异步防连点执行，顶部带实时进度条与计时，并通过 SSE 长连接把 [1/6]~[6/6] 建模、求解、安全校核和落库日志毫秒级滚出来。</p>
        </div>
        <div class="feat-card">
          <strong>5. 高密度工程台 + 全站评价对比联动</strong>
          <p>首页通栏三分页展开时空走廊、多能流拓扑与三层评价总账，整站与三大屏直接透出多模式评价摘要与一键对比入口，配合分日日历、24h 热力图、液位舱、柱状总览与 GZip 极速加载，把 80% 以上屏幕面积留给图形与数据。</p>
        </div>
        <div class="feat-card">
          <strong>6. 顺手的现代交互体验</strong>
          <p>左侧栏支持滑动指示条、折叠成 56px 矢量图标轨、浮出菜单、拖拽调宽与模式拖拽排序；内置 14 套深浅皮肤、中英俄三语和 Ctrl+K 快捷搜索。</p>
        </div>
      </div>

      <!-- 第 2 章 -->
      <h2 id="ch2"><span class="ch-num">第 2 章</span> 系统怎么运转：三层协同与数据流向</h2>
      <p>
        为什么不能只用一套模型一口气把未来 7 天按每 15 分钟全算完？原因很现实：一方面 7 天后的风速预报精度本来就粗，按 15 分钟算既慢又没意义；另一方面，如果只看眼前 4 小时，又看不到两天后要来的大暴雪，容易把氢罐提前放空。
        所以软件拆成<strong>周前、日前、日内</strong>三层接力跑：
      </p>
      {SVG_THREE_TIER}
      <div class="tbl-wrap">
        <table>
          <thead>
            <tr><th>层级</th><th>代号</th><th>管多久 / 步长</th><th>这一层主要管什么</th><th>怎么跟下一层衔接</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>L1 周前计划</strong></td>
              <td><code>weekly</code></td>
              <td>7 天（<code>168 × 1h</code>）</td>
              <td>盯住未来一周的强风和寒潮，安排哪天多制氢、哪天保底烧油</td>
              <td>把每天结束时建议留下的储氢量（kg）和电池 SOC 交给日前做目标</td>
            </tr>
            <tr>
              <td><strong>L2 日前计划</strong></td>
              <td><code>daily</code></td>
              <td>24 小时（<code>96 × 15m</code>）</td>
              <td>踩着周前给的日末目标，把次日每 15 分钟的风光氢储柴和采暖负荷排细</td>
              <td>把次日 96 步参考出力与 SOC/储氢轨迹交给日内跟着跑</td>
            </tr>
            <tr>
              <td><strong>L3 日内滚动</strong></td>
              <td><code>intraday</code></td>
              <td>4 小时（<code>16×15m → 1</code>）</td>
              <td>结合刚更新的超短期风光实测与设备当前真实状态，马上纠偏，只发当下 T0 定值</td>
              <td>每滚完一步，把真实末态写回库里作为下一步的起点</td>
            </tr>
          </tbody>
        </table>
      </div>
      {SVG_RTDB_FLOW}

      <!-- 第 3 章 -->
      <h2 id="ch3"><span class="ch-num">第 3 章</span> 底层算什么：物理约束与严格 MILP 求解</h2>
      <p>很多人关心：“点一下求解，后台到底是怎么算出来的？”简单说，求解器在每一步都要同时满足电力物理规律，并在所有可行方案里挑出<strong>花钱最少、烧油最少、弃电最少</strong>的那一组操作指令：</p>
      <div class="formula-box">
目标 = 最小化 [ 柴油燃油费 + 柴发启停费 + 弃风弃光惩罚 + 电解槽/燃料电池启动费
             + 切负荷天价惩罚 + 偏离上层氢/电引导目标的软惩罚 ]
      </div>
      <ul>
        <li><strong>发多少用多少，一步都不能差</strong>：每一步的风电 + 光伏 + 柴发 + 电池净放电 + 燃料电池发电，必须精确等于 刚性基荷 + 柔性电采暖 + 可挪动科研负荷 + 电解槽制氢用电。</li>
        <li><strong>柴油机按真实油耗曲线算</strong>：柴油机不是线性省油的，低负载运行特别费油。模型直接按机组真实的「出力 kW → 油耗 L/h」分段曲线算油耗，同时管住功率上下限、爬坡速度和最小开停机时间（防止刚开机十几分钟又停机）。</li>
        <li><strong>电池管容量、效率，也管每天别折腾太多次</strong>：每台储能独立限制充放电上限、效率、SOC 安全区间（比如 15%–90%）以及 <code>max_daily_cycles</code>（日动作次数上限），并且禁止同一时段既充又放。</li>
        <li><strong>氢系统管住质量守恒和防环流</strong>：电解槽用电产氢进罐，燃料电池耗氢发电，罐内余量每一步严格守恒且不越上下限；同时硬性规定同一时段不能一边制氢一边燃料电池发电（防止自己给自己空转白耗电），并考虑最小开机时间。</li>
        <li><strong>孤岛安全三条硬红线</strong>：
          <ol>
            <li><em>动态旋转备用</em>：留出来的备用必须覆盖 <code>负荷×负荷备用比 + 风电×风电备用比 + 光伏×光伏备用比</code>；</li>
            <li><em>真实可放能量核验</em>：电池只剩 16% 电或氢罐见底时，绝不会虚报成“还能顶 100 kW 备用”；</li>
            <li><em>构网支撑容量（VSG）</em>：在线构网型储能加上开着的柴油机容量，必须托得住孤岛交流母线。</li>
          </ol>
        </li>
      </ul>
      <div class="callout is-warn">
        <strong>为什么求解器不可用或超时无解时直接拦截，而不凑合算一个结果？</strong>
        本平台支持 <code>HiGHS</code>（默认内置，推荐使用）、<code>CPLEX</code> 和 <code>CBC</code> 三种严格 MILP 求解器，并通过<strong>同构电池/柴发无损聚合与精确拆解</strong>、<strong>两阶段零失荷优先求解</strong>及<strong>惰性电池防环流复检</strong>大幅提升求解速度。如果选了本机没装的求解器，接口直接返回 422；若极端工况超时未收敛，系统明确标记 <code>NOT SOLVED</code> 并拦截伪零方案落库，绝不把 0-1 启停整数变量偷偷松弛成小数去糊弄出假方案。
      </div>

      <!-- 第 4 章 -->
      <h2 id="ch4"><span class="ch-num">第 4 章</span> 五个数据库从哪来、存哪去</h2>
      <p>
        现场最怕软件表面看着曲线很漂亮，一问数据哪来的发现是写死在代码里的演示假数。本软件定死一条规矩：<strong>所有台账、预测、气象、模式、结果和日志，全部读写下面 5 个 SQLite / RTDB 数据库</strong>。
        如果部署在新机器上某个库还没拷进来，软件会自动把标准空表建好、不崩溃，页面老实显示 <code>—</code>，等你同步或手工录入。
      </p>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>数据库</th><th>默认存放位置</th><th>改路径环境变量</th><th>里面装什么</th></tr></thead>
          <tbody>
            <tr><td><strong>devices.db</strong></td><td><code>{html.escape(str(app_config.get_model_db_path()))}</code></td><td><code>SCHEDULE_MODEL_DB</code></td><td>站里所有风电、光伏、柴发、储能、氢系统的设备台账</td></tr>
            <tr><td><strong>renewgen.db</strong></td><td><code>{html.escape(str(app_config.get_renewgen_db_path()))}</code></td><td><code>SCHEDULE_RENEWGEN_DB</code></td><td>风电和光伏的周前、日前、超短期发电功率预测</td></tr>
            <tr><td><strong>load.db</strong></td><td><code>{html.escape(str(app_config.get_load_db_path()))}</code></td><td><code>SCHEDULE_LOAD_DB</code></td><td>全站基荷、采暖和科研可平移负荷预测</td></tr>
            <tr><td><strong>weather.db</strong></td><td><code>{html.escape(str(app_config.get_weather_db_path()))}</code></td><td><code>SCHEDULE_WEATHER_DB</code></td><td>极地风速 (m/s)、太阳辐照 (W/m²)、气温 (°C) 和天气类型</td></tr>
            <tr><td><strong>schedule.db</strong></td><td><code>{html.escape(str(app_config.get_schedule_db_path()))}</code></td><td><code>SCHEDULE_DB_PATH</code></td><td>调度主库：各层模式、运行结果、SSE 日志、独立控制状态和 RTDB 扁平宽表 <code>schedule_dispatch_intervals</code></td></tr>
          </tbody>
        </table>
      </div>

      <!-- 第 5 章 -->
      <h2 id="ch5"><span class="ch-num">第 5 章</span> 界面功能逐项详解</h2>

      <h3 id="sec5-1">5.1 顶栏与侧边栏 6 项顺手交互</h3>
      <p>不管你点进首页、四大屏，还是周前/日前/日内下面哪一个子页，<strong>顶栏和左侧导航栏永远固定在原位不变样</strong>，不会像老系统那样点个子菜单整套页面风格全换了。</p>
      <ul>
        <li><strong>顶栏左边</strong>：选全局求解器（HiGHS/CPLEX/CBC）、刷新数据、看孤岛/并网状态、看秦岭站极昼/极夜坐标、看 SQLite 是否在线。</li>
        <li><strong>顶栏右边</strong>：一键「三层联动」；<strong>「AI 助手」（<code>Alt+A</code>）</strong>实时调度智能体弹窗；紧凑三合一「主题+语言」小按钮（14 套深浅皮肤 + 简中/EN/RU）；<code>⌘K</code> 快捷命令板；全屏；以及打开本页的「说明书」。</li>
        <li><strong>左侧导航栏 6 项实用交互</strong>：
          <ol>
            <li><strong>滑动指示条</strong>：点哪一项，左侧蓝色竖条就顺滑滑到哪一项，不会生硬乱跳；</li>
            <li><strong>折叠图标轨</strong>：点左上角 <code>‹</code> 一键缩成 56px 矢量图标列（用房屋、屏幕、周历、时钟、波形 5 个直观图标对应首页、整站与三层调度），省出大片屏幕看图；</li>
            <li><strong>平滑手风琴菜单</strong>：周前/日前/日内三组默认点开一组自动收起另外两组（按住 <code>Ctrl</code> 点击可同时展开多组）；</li>
            <li><strong>浮出式子菜单</strong>：缩成图标轨后不用展开，鼠标往图标上一放，右边直接浮出该层全部子菜单；</li>
            <li><strong>拖拽调宽</strong>：鼠标放左栏右边缘可自由拉宽或拉窄，松手自动记住，双击边缘立刻复位；</li>
            <li><strong>拖拽排序</strong>：进子页后的「计算模式」左栏，按住每条前面的 <code>⋮⋮</code> 就能把常用方案拖到最前面。</li>
          </ol>
        </li>
      </ul>

      <h3 id="sec5-2">5.2 系统首页（通栏三分页主视窗 + 实时遥测舱 + 三层瀑布卡）</h3>
      <p>首页就是全站值班总览台：顶部一行集中呈现绿电渗透、消纳率、烧油量、估算节油、零柴时段、安全校核与气象三要素，还能切周前/日前/日内时间轴拖动回放（切离视图或隐藏浏览器标签页时自动暂停回放省电）；中间用<strong>通栏三分页</strong>把“时空走廊曲线”、“多能流闭环拓扑+右侧遥测舱”和“储氢/SOC/柴油轨迹与三层评价总账”彻底展开；下面 3 张瀑布卡片同步盯住周前、日前、日内三层（显式标注 <code>← L1 / ← L2</code> 跨层衔接状态），底下 6 枚按钮一步跳到大屏、各子页或「对比」评价视图。</p>
      {figs["home_corr"]}
      {figs["home_topo"]}

      <h3 id="sec5-3">5.3 整站 / 周前 / 日前 / 日内四大调度大屏</h3>
      <p>四个大屏各有侧重，告别千篇一律的 4 块黑框折线图，并全部与后台多模式评价结果实时联动：</p>
      <ul>
        <li><strong>整站大屏</strong>：左上支持 <code>三层汇总 / 多模式评价</code> 紧凑切换，既看周前/日前/日内单条计划，也能一眼对比三层最优节油方案、有效模式数与节油率并直达对比页；右侧同步呈现多能流拓扑、一次电源占比环图、减柴减碳绩效、氢储安全余量与机组实时出力。</li>
        <li><strong>周前调度大屏</strong>：顶上 6 个大号焦点指标槽醒目突出 7 天核心账本，右侧顶栏自带紧凑「评价对比」实数直达按钮；左上双分页切看功率平衡和跨日储氢/SOC 大循环；右上看发电结构环图、双弧表和氢罐/电池液位舱；左下是 <strong>D1–D7 7 天能源日历</strong>（也能一键切回柱状图）；右下看 168 小时机组启停甘特图和累计油耗。</li>
        <li><strong>日前调度大屏</strong>：顶栏直接切 D1–D7 目标日并直达日前「评价对比」；左上双分页看 24 小时功率平衡和分级负荷响应；右上看渗透/消纳/零柴三弧表 + 引导跟踪条 + 油耗曲线；左下看 96 点旋转备用走廊；右下 <strong>24 小时热力矩阵</strong>一眼看出全天各时段谁在主力供电。</li>
        <li><strong>日内滚动大屏</strong>：顶栏可随时调 <code>4/8/16</code> 滚动步数、<code>-30%~+15%</code> 风速扰动并直达日内「评价对比」；左上双分页看滚动窗口（高亮 T0）和实时 SOC/储氢；右上 <strong>T0 精确下发定值表</strong>带条形负载条；左下看扰动吸收分解；右下看构网占比、备用覆盖弧表和实时能量舱。</li>
      </ul>
      {figs["system"]}
      {figs["weekly"]}
      {figs["daily"]}
      {figs["intraday"]}

      <h3 id="sec5-4">5.4 左侧「计算模式」管理栏（周前 / 日前 / 日内全部子页通用）</h3>
      <p>只要进入任一模块的「输入数据 / 算法与安全 / 输出结果 / 控制与日志」，工作区最左边都会常驻「计算模式」侧栏（嫌占地方点顶部 <code>☰ 模式</code> 一键收起），每条模式下方直接附带最新跑分摘要（柴油 L、渗透率与状态徽标），不用逐个点开就能比对：</p>
      <ul>
        <li><strong>新增（<code>+ 新增</code>）</strong>：起个新名字、选一套模版克隆出全新隔离方案；</li>
        <li><strong>复制（<code>⧉</code>）</strong>：对着某套现有方案直接拷一份「副本」，最适合做对照实验；</li>
        <li><strong>重命名（<code>✎</code> 或双击名称）</strong>：随时改名称和说明，马上存库；</li>
        <li><strong>重置（<code>↺</code>）</strong>：高危弹窗确认后，只把这一套模式恢复默认初值；</li>
        <li><strong>删除（<code>×</code>）</strong>：高危弹窗确认后删除（每个模块至少留 1 套模式防删空）；</li>
        <li><strong>拖拽排序（<code>⋮⋮</code> 或 <code>Alt+↑/↓</code>）</strong>：把最常用的主力方案拖到顶部。</li>
      </ul>

      <h3 id="sec5-5">5.5 子页 1：输入数据（拖拽改曲线 + 全设备建模 + CSV 导入导出）</h3>
      <p>想改风光荷预测？直接在曲线上选好 <code>风电 / 光伏 / 负荷</code>，按住鼠标左键顺手一拖就行，还能选单点还是柔和 <code>±2/±4</code> 刷宽，配合 <code>-10% / +10% / 平滑 / 撤销</code> 和 CSV 批量导入导出。下面分页表囊括预测明细、柴发与分段油耗曲线、储能参数（含日动作次数）、氢能参数（含效率与最小开机时间），日内模块还多一个「日内实时初态」标签；表格支持首列吸左与实时非法值内嵌红框校验，修改后保存按钮显示未保存圆点，支持 <code>Ctrl+S</code> 快捷保存且切模式前自动弹窗防丢。</p>
      {figs["input"]}

      <h3 id="sec5-6">5.6 子页 2：算法与安全工作台</h3>
      <p>原先分开的两个页面已经合二为一、去掉全部重复项：最上面一条放 <code>3px</code> 实时求解进度条、LIVE SSE 日志播报和防连点旋转态按钮「保存配置 (<code>Ctrl+S</code>) / 启动当前模式 MILP (<code>Ctrl+Enter</code>) / 后台异步批量求解全部」；中间左侧顶部用胶囊开关控制氢能/储能/柔性负荷/承接上级，下面两张紧凑表整齐分列「求解器与跨层衔接」和「孤岛安全边界」；中间右侧可切看本模式设备初态（支持单独重置）和本机求解器诊断；最下面升级为<strong>「计算模式结果与评价矩阵」</strong>，同表列出各模式的渗透/消纳 (%)、相对基准节油 ΔL (%)、弃电、成本、耗时与 <code>PASS / ALERT / NOT SOLVED</code> 状态，并附带直达「多模式评价对比」与单模式「结果」按钮。</p>
      {figs["run"]}

      <h3 id="sec5-7">5.7 子页 3：输出结果与多模式对比评价</h3>
      <p>单模式视图把运行评价栏竖排放在最右侧（集中展示总负荷/柔性负荷、新能源渗透率与消纳率、柴油消耗、弃电、零柴油占比、运行成本、跨层衔接 MAE/末态偏差与安全校核 <code>PASS/ALERT</code>），中间完整呈现「电功率/柔性/储能 SOC」与「氢能运行曲线」双轴图及 16 列分步明细表——主图默认精选 5 条核心曲线保持清爽，<strong>点击顶部图例可随时显隐叠加</strong>（如柔性负荷、电池净出力、弃电），周前模块支持 <code>全周 / D1–D2 / D3–D4 / D5–D7</code> 一键时段缩放，工具栏支持一键导出分步 <code>CSV</code> 与高清 <code>PNG</code> 图表；切到「多模式对比与评价」即可在<strong>「时序曲线 / 柱状总览」</strong>两种视图间切换，自由选定评价基准模式与曲线指标，右栏自动给出最优节油、最高消纳与最低成本综合评价结论。</p>
      {figs["output"]}
      {figs["compare"]}

      <h3 id="sec5-8">5.8 子页 4：控制与日志台（独立启停发布 + SSE 实时终端）</h3>
      <p>周前、日前、日内各自拥有一条独立的控制条（暂停自动 / 恢复自动 / 发布当前模式 / 版本回退），改谁都不影响另外两层。下方日志终端通过 SSE 实时刷出求解器每一步细节，支持按模式、级别和关键字筛选；点下方历史运行表的任意一行，上面终端自动只显示那一次的日志。</p>
      {figs["logs"]}

      <h3 id="sec5-9">5.9 首页第 3 分页：储氢 / SOC / 柴油轨迹与三层评价总账</h3>
      <p>原有重复的独立配置台页签已全部去重下线，其中最具价值的运行评价与减柴总账已无缝融入系统首页第 3 分页：上半区左绘 <code>储能 SOC (%) / 储氢 (kg) / 柴油 (L/步)</code> 双轴轨迹（随顶栏周前/日前/日内切换与游标联动），右置发电结构环图、绿电渗透/零柴时段双弧表及弃电/制氢/减碳/运行成本指标卡；下半区用高密度 3 行总表汇总周前、日前、日内的全量能耗、节油、减碳、安全校核、多模式评价结论，并附「输入 / 算法 / 输出 / 对比」一键直达按钮。</p>
      {figs["console"]}

      <h3 id="sec5-10">5.10 内置 DeepSeek + Agent Harness 全功能 AI 工作台（<code>Alt+A</code> · ≥50 人独立并发）</h3>
      <p>
        点击门户顶栏右侧的 <strong>「AI 助手」</strong> 按钮（或按快捷键 <code>Alt+A</code> / 在 <code>Ctrl+K</code> 命令面板选择），即可呼出面向现场值班工程师的全功能智能调度工作台，完整支持以下生产级特性（具体 7 步逐项实景操作参见第 6 章 <a href="#tut9">示例 9</a>）：
      </p>
      <ul>
        <li><strong>8 向自由调尺寸 + 风格 100% 跟随主画面</strong>：支持四边与四角自由拖拽缩放（双击边缘复位）、标题栏拖拽移动与双击最大化、一键右侧停靠抽屉与右下角悬浮胶囊；全量跟随主画面 14 套深浅 <code>data-theme</code> 皮肤与简中/EN/RU 三语（含结果页内嵌 HTML 报告实时主题同步），且层级严格低于全站模态确认框与主题浮层，零遮挡。</li>
        <li><strong>左侧历史指令栏（浏览 / 筛选 / 安全删除）</strong>：支持显隐、嵌入/悬浮切换、拖拽调宽与滑动选中指示条；支持关键词搜索与状态过滤（已完成/处理中/失败/已中止）、单条定点删除、右键菜单（填入编辑重发 / 结果页打开 / 删除当前筛选 / 清空全部历史，均带二次确认并保护运行中任务），底部输入框支持键盘 <code>↑ / ↓</code> 翻阅历史。</li>
        <li><strong>独立「结果」直览页 + 宽窗「分屏」视图</strong>：主区顶栏支持 <code>日志 | 结果 | 分屏</code> 切换（窗口宽度 <code>≥740px</code> 自动支持左右分屏及可拖拽中缝分隔条）；结果页配齐上一份/下一份、复制、打印/PDF、新窗口、导出下载（<code>.md/.html</code>）与结果全屏按钮。</li>
        <li><strong>指令自动排队 + 实时「↳ 插入当前」+ 优雅中止</strong>：上一条指令执行中继续发送新指令会自动排入输入框上方「等候序列」托盘，支持拖拽与上下移排序、撤回编辑、直接删除，以及点击 <code>↳ 插入当前</code>（或输入区「插入」）实时向运行中的 Harness 注入补充/修正指令；点击红色「中止」可干净停止当前任务并自动拉起下一条排队指令。</li>
        <li><strong>24 工具编排 + 高危审批门禁 + ≥50 人独立并发无冲突</strong>：直接复用全部 23 个 <code>schedule_*</code> MCP 工具与 1 个前端联动工具，5 类高危控机强制拦截弹出二次审批卡片；后端采用 <strong>每机独立 <code>X-AI-Client-Id</code> 全链路隔离 + 200 异步 HTTP 连接池 + 64 线程 MCP 工作池 + WAL 无锁并发读</strong>，经 60 用户同时并发压测验证零串台、零锁冲突（未配 Key 时快捷指令仍可本地直连查真源）。</li>
      </ul>
      {figs["ai_assistant"]}

      <!-- 第 6 章：手把手实战教学（9 个示例，每一步均有真实截图） -->
      <h2 id="ch6"><span class="ch-num">第 6 章</span> 手把手实战教学（9 个场景 · 38 步全图解）</h2>
      <p>下面 9 个实战案例覆盖了日常值班、策略对比、应急仿真、参数细调、外部集成与 AI 调度台全功能操作。<strong>每一项操作步骤下面都直接贴了高清真实系统截图（且全部强制防超宽适配 A4 版心）</strong>，照着点一遍就能完全上手。</p>

      <section class="tutorial-section" id="tut1">
        <div class="tut-header">
          <h3>示例 1：新手 5 分钟第一次跑通「三层联动」并回放全站动态</h3>
          <span class="tut-tag">4 步 · 4 张实景图 · 入门必练</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：刚把软件启起来，想确认数据库连没连上、快速跑出一套完整的周前/日前/日内计划，并把首页曲线和拓扑流向看明白。</p>
        {tut1_steps}
        <div class="tut-check"><strong>完成标志</strong>：顶栏绿灯在线，首页走廊曲线、多能流拓扑、右侧遥测舱和底部三层瀑布卡片都有真实数据在动。</div>
      </section>

      <section class="tutorial-section" id="tut2">
        <div class="tut-header">
          <h3>示例 2：周前「极寒暴雪压测」—— 复制模式、手改风电油价、多方案比省油</h3>
          <span class="tut-tag">5 步 · 5 张实景图 · 策略对比</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：天气预报说这周后半段可能风特别小，想在不碰原有正常方案的前提下，另复制一套做弱风 + 高油价压测，算完对比两套方案差多少升柴油。</p>
        {tut2_steps}
        <div class="tut-check"><strong>完成标志</strong>：原方案数据毫发无损，对比表清楚列出两套方案的柴油差值（ΔL）、弃电量与总运行成本。</div>
      </section>

      <section class="tutorial-section" id="tut3">
        <div class="tut-header">
          <h3>示例 3：日前调度承接周前 D3 边界，并在大屏看 24h 热力图与备用走廊</h3>
          <span class="tut-tag">4 步 · 4 张实景图 · 跨层衔接</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：周前计划排好了 7 天大盘子，现在要精细排第 3 天（D3）每 15 分钟的计划，要求顺着周前留给 D3 的氢/电目标走，且把安全备用调紧一点。</p>
        {tut3_steps}
        <div class="tut-check"><strong>完成标志</strong>：日前模式独立保存安全参数，输出页显示跨层衔接状态，日前大屏 96 点备用走廊全程绿色包络、24h 热力矩阵清晰可读。</div>
      </section>

      <section class="tutorial-section" id="tut4">
        <div class="tut-header">
          <h3>示例 4：日内突发风电骤降 -30%，做 8 步闭环仿真并核查 T0 下发定值</h3>
          <span class="tut-tag">4 步 · 4 张实景图 · 应急抗扰</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：站里突然刮起阵风扰动，预计未来风电出力比原计划低 30%，想提前推演连续 2 小时（8×15m）系统扛不扛得住、当下这一步该给每台设备发多少 kW。</p>
        {tut4_steps}
        <div class="tut-check"><strong>完成标志</strong>：顶部出现 -30% 扰动警示，T0 定值表给出每台电池/氢/柴发的明确出力指令，且旋转备用和构网安全可控。</div>
      </section>

      <section class="tutorial-section" id="tut5">
        <div class="tut-header">
          <h3>示例 5：只暂停日内不影响周前/日前，盯紧 SSE 实时日志与安全回退发布</h3>
          <span class="tut-tag">4 步 · 4 张实景图 · 安全运维</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：现场准备检修设备，需要先把日内自动滚动暂停，但周前和日前照常运作；同时演练看实时求解日志和安全回退已发布版本。</p>
        {tut5_steps}
        <div class="tut-check"><strong>完成标志</strong>：日内变为 <code>AUTO: PAUSED</code> 时周前仍为 <code>AUTO: ON</code>，回退高危操作必须经模态弹窗二次确认。</div>
      </section>

      <section class="tutorial-section" id="tut6">
        <div class="tut-header">
          <h3>示例 6：把侧边栏缩成图标轨、用浮出菜单跳转、换 14 套皮肤与 Ctrl+K 速搜</h3>
          <span class="tut-tag">4 步 · 4 张实景图 · 效率技巧</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：在笔记本小屏或夜间值班室长时间盯盘时，怎样用最少的点击拿到最大的看图面积，并调出最舒服的配色与语言。</p>
        {tut6_steps}
        <div class="tut-check"><strong>完成标志</strong>：折叠图标轨与浮出子菜单配合顺滑，14 套皮肤和三语一键生效，<code>Ctrl+K</code> 全键盘可直达任意页面与说明书下载。</div>
      </section>

      <section class="tutorial-section" id="tut7">
        <div class="tut-header">
          <h3>示例 7：细调电池日动作次数与氢能最小开机时间，并单独重置单模式初态</h3>
          <span class="tut-tag">3 步 · 3 张实景图 · 设备精调</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：想保护电池别一天充放太多次、防止电解槽和燃料电池频繁启停，调完设备物理参数后把该模式的设备初态恢复干净重新算。</p>
        {tut7_steps}
        <div class="tut-check"><strong>完成标志</strong>：储能日循环上限与氢能效率/最小开机时间落库生效，单模式初态重置经弹窗确认且不波及其他模式。</div>
      </section>

      <section class="tutorial-section" id="tut8">
        <div class="tut-header">
          <h3>示例 8：用 CSV 批量导曲线、核查柴发油耗与三层总账、用 Python 读 RTDB 宽表</h3>
          <span class="tut-tag">3 步 · 3 张实景图 · 工程集成</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：手里有 Excel/CSV 预测表要快速灌进来，或者需要用外部脚本定时拉取求解结果写给其他监控系统。</p>
        {tut8_steps}
        <p><strong>附：15 行 Python 自动化调用与宽表读取代码（直接复制可用）</strong></p>
        <pre><code>import json, urllib.request
BASE = "{html.escape(web_base_url)}"

def call(path, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={{"Content-Type": "application/json"}})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

# 1. 触发日前 green_h2_priority 求解
res = call("/api/modules/daily/modes/green_h2_priority/run", method="POST")
print("运行号:", res["run_id"], "柴油(L):", res["fuel_summary"]["total_liters"])

# 2. 直接读取 RTDB 扁平宽表前 5 行
rows = call("/api/rtdb/table/schedule_dispatch_intervals?limit=5")["rows"]
print("宽表样本数:", len(rows), "首步负荷(kW):", rows[0]["demand_kw"] if rows else None)</code></pre>
        <div class="tut-check"><strong>完成标志</strong>：CSV 批量录入、柴发油耗核查、首页三层总账与 Python 读写 RTDB 宽表全部打通。</div>
      </section>

      <section class="tutorial-section" id="tut9">
        <div class="tut-header">
          <h3>示例 9：AI 调度台全功能实战——可调尺寸、结果/分屏、指令排队插队、历史删改与换肤配置</h3>
          <span class="tut-tag">7 步 · 7 张实景图 · DeepSeek + Harness</span>
        </div>
        <p class="tut-goal"><strong>场景说明</strong>：值班工程师在多用户并发环境下（支持 ≥50 人独立不冲突），全程体验打开 AI 工作台、查真源简报与五大库源、在独立结果页/分屏看表、运行中排队与 <code>↳ 插入当前</code>、按关键词筛选安全删除历史、跟随主画面换肤以及配置 DeepSeek 与独立 Client ID。</p>
        {tut9_steps}
        <div class="tut-check"><strong>完成标志</strong>：AI 工作台 8 向调尺寸、独立结果页/分屏、等候序列排队与实时插入、历史筛选安全删除、14 皮肤实时同步及 DeepSeek/Client ID 独立配置 7 项核心操作全部有图有真相、顺畅闭环。</div>
      </section>

      <!-- 第 7 章 -->
      <h2 id="ch7"><span class="ch-num">第 7 章</span> 常用接口与页面网址速查</h2>
      <h3>7.1 浏览器页面与说明书下载地址</h3>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>方式</th><th>路径</th><th>干什么用</th></tr></thead>
          <tbody>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/</code></td><td>门户主入口（支持 <code>#home / #system / #weekly / #daily / #intraday / #mod:...</code>）</td></tr>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/{{module}}/{{subpage}}</code></td><td>周前/日前/日内 12 个独立子页（<code>input / run / output / logs</code>；旧 <code>security</code> 自动 307 跳到 <code>run</code>）</td></tr>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/console</code></td><td>旧独立配置台路由（已去重并入系统首页第 3 分页与三层子页，自动 307 跳转至 <code>/#home</code>）</td></tr>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/manual</code></td><td>在线阅读本《软件使用说明书》</td></tr>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/manual/download/html</code></td><td>下载单文件离线 HTML 说明书（含全部 51 张实景图，断网可读）</td></tr>
            <tr><td><span class="pill pill-get">GET</span></td><td><code>/manual/download/pdf</code></td><td>下载 A4 中文排版 PDF 说明书</td></tr>
          </tbody>
        </table>
      </div>

      <h3>7.2 常用 REST API 与 SSE 实时流</h3>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>分组</th><th>接口路径</th><th>用途说明</th></tr></thead>
          <tbody>
            <tr><td>状态与快照</td><td><span class="pill pill-get">GET</span> <code>/api/health</code> · <code>/api/solver</code> · <code>/api/dashboard/snapshot</code></td><td>查服务健康、求解器清单与全站大屏聚合快照（含三层 <code>evaluations</code> 评价摘要，默认开启 GZip 压缩）</td></tr>
            <tr><td>求解执行</td><td><span class="pill pill-post">POST</span> <code>/api/cascade/solve</code> · <code>/api/intraday-plan/simulate</code></td><td>一键三层联动求解、日内多步闭环滚动仿真</td></tr>
            <tr><td>计算模式</td><td><span class="pill pill-get">GET</span>/<span class="pill pill-post">POST</span>/<span class="pill pill-put">PUT</span>/<span class="pill pill-del">DEL</span> <code>/api/modules/{{module}}/modes[/{{mode_id}}][?include_latest_run=false]</code></td><td>查询（非输出页传 <code>include_latest_run=false</code> 跳过大明细，体积降 97%）、新增/复制、修改参数、删除与 <code>/reset</code> 重置</td></tr>
            <tr><td>模式求解对比</td><td><span class="pill pill-post">POST</span> <code>.../run</code> · <code>.../run-async</code> · <code>.../batch-run-async</code> · <code>.../compare</code></td><td>同步求解、异步启动（防并发重入）、后台异步批量求解全部模式与多模式横向对比</td></tr>
            <tr><td>运行历史</td><td><span class="pill pill-get">GET</span> <code>/api/modules/{{module}}/runs[?include_dispatch=true]</code></td><td>默认返回轻量运行摘要（体积极速瘦身 99%+），按需开启 <code>include_dispatch=true</code> 获取逐时全量明细</td></tr>
            <tr><td>独立控制与日志</td><td><span class="pill pill-get">GET</span>/<span class="pill pill-post">POST</span> <code>/api/modules/{{module}}/control[/{{action}}]</code> · <code>.../logs/stream</code></td><td>按模块独立暂停/恢复/发布/回退，以及 SSE 实时日志流（独立零缓冲直通，不被 GZip 阻塞且切页自动断流）</td></tr>
            <tr><td>RTDB 数据源</td><td><span class="pill pill-get">GET</span>/<span class="pill pill-post">POST</span> <code>/api/datasources/status</code> · <code>/sync-model</code> · <code>/api/case/sync-to-modules</code> · <code>/api/rtdb/table/{{table}}</code></td><td>五库诊断、同步电网模型、将站区台账/安全基线一键同步至三层计算模式、直接读写 RTDB 原生表</td></tr>
            <tr><td>AI 助手 (≥50并发)</td><td><span class="pill pill-get">GET</span>/<span class="pill pill-put">PUT</span> <code>/api/ai/config</code> · <span class="pill pill-post">POST</span> <code>/api/ai/chat/stream</code> · <span class="pill pill-get">GET</span>/<span class="pill pill-del">DEL</span> <code>/api/ai/runs[/{{id}}]</code> · <span class="pill pill-post">POST</span> <code>/api/ai/runs/{{id}}/steer</code> · <code>/cancel</code> · <code>/api/ai/sessions/{{id}}/approve</code> · <span class="pill pill-get">GET</span> <code>/api/ai/status</code></td><td>全接口通过 <code>X-AI-Client-Id</code> 实现 ≥50 人独立并发隔离；支持历史指令浏览/筛选/定点与批量删除、运行中实时插队（Steer）、优雅中止、高危审批续跑、24 工具清单与并发状态监测</td></tr>
          </tbody>
        </table>
      </div>

      <h3 id="sec7-3">7.3 标准 MCP 服务（Streamable HTTP，供 AI 与智能体调用）</h3>
      <p>
        为方便大语言模型、AI 调度助手及多模块 MCP 网关直接调用本平台，系统已内置标准 <strong>MCP (Model Context Protocol)</strong> 服务（服务名 <code>qinling-microgrid-schedule</code>），与 Web 平台同源共享数据库和求解引擎。
        推荐统一使用 <strong>Streamable HTTP</strong> 协议：启动主 Web 服务后直接暴露 <code>POST /mcp</code> 与 <code>POST /api/mcp</code> 两个等价入口（零 307 重定向、绕过 GZip 缓冲），原生支持 <code>initialize</code>、<code>tools/list</code>、<code>tools/call</code>、<code>resources/list</code>、<code>resources/read</code>、<code>prompts/list</code> 与 <code>prompts/get</code>。
      </p>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>能力分组</th><th>工具 / 资源清单（统一 <code>schedule_</code> 前缀）</th><th>安全等级与门禁说明</th></tr></thead>
          <tbody>
            <tr>
              <td><strong>只读查询（12 工具）</strong></td>
              <td><code>schedule_system_overview</code> · <code>schedule_datasources_status</code> · <code>schedule_station_model_get</code> · <code>schedule_runtime_state_get</code> · <code>schedule_plan_dispatch_steps</code> · <code>schedule_mode_list</code> · <code>schedule_mode_get</code> · <code>schedule_mode_compare</code> · <code>schedule_control_status</code> · <code>schedule_logs_list</code> · <code>schedule_rtdb_tables</code> · <code>schedule_rtdb_read</code></td>
              <td><code>readOnlyHint=true</code>，无副作用，AI 可随时巡检与分页读数</td>
            </tr>
            <tr>
              <td><strong>求解与隔离仿真（5 工具）</strong></td>
              <td><code>schedule_plan_solve</code> · <code>schedule_cascade_solve</code> · <code>schedule_intraday_simulate</code> · <code>schedule_mode_clone</code> · <code>schedule_mode_run</code></td>
              <td><code>destructiveHint=false</code>，严格 MILP 求解与隔离对照实验</td>
            </tr>
            <tr>
              <td><strong>写配置（1 工具）</strong></td>
              <td><code>schedule_mode_update</code>（改算法开关、安全边界、油价或风/光/荷预测缩放）</td>
              <td>标注 <code>[写配置]</code>，仅更新指定模式配置</td>
            </tr>
            <tr>
              <td><strong>高危写/控机（5 工具）</strong></td>
              <td><code>schedule_control_module</code>（pause/resume/publish/execute/rollback）· <code>schedule_mode_reset</code> · <code>schedule_mode_delete</code> · <code>schedule_model_sync_from_db</code> · <code>schedule_case_sync_to_modules</code></td>
              <td><strong><code>destructiveHint=true</code> + 强制 <code>confirm=true</code> 门禁</strong>：未确认一律阻断并返回影响范围确认单</td>
            </tr>
            <tr>
              <td><strong>只读资源 &amp; 模板</strong></td>
              <td>Resources：<code>schedule://overview</code> · <code>schedule://station/model</code> · <code>schedule://station/runtime</code> · <code>schedule://datasources/status</code> · <code>schedule://modules/{{module}}/modes</code><br>Prompts：<code>schedule_daily_briefing</code> · <code>schedule_extreme_weather_stress_test</code> · <code>schedule_diesel_reduction_diagnosis</code></td>
              <td>开箱即用的运行简报、极地暴雪压测与降柴诊断提示词</td>
            </tr>
          </tbody>
        </table>
      </div>
      <pre><code>// AI 客户端 Streamable HTTP 接入配置（亦可改用 {html.escape(web_base_url)}/api/mcp）
{{
  "mcpServers": {{
    "qinling-schedule": {{
      "type": "streamable-http",
      "url": "{html.escape(web_base_url)}/mcp"
    }}
  }}
}}</code></pre>

      <!-- 第 8 章 -->
      <h2 id="ch8"><span class="ch-num">第 8 章</span> 安装部署、测试与常见排错</h2>
      <pre><code># 1. 创建 Python 3.11 虚拟环境并安装依赖（要求 Python 3.11.x，实测 3.11.9，含 mcp 与 httpx）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 可选：配置 DeepSeek API 环境变量（亦可在网页 AI 助手右上角 ⚙ 设置中可视化配置）
$env:DEEPSEEK_API_KEY = "sk-your-deepseek-key"
# $env:DEEPSEEK_MODEL = "deepseek-chat"      # 默认 DeepSeek-V3，可切换 deepseek-reasoner (R1)

# 3. 跑一遍全量自动化测试，确认求解器、五库读写、网页、MCP 与 AI 助手全部正常
.\.venv\Scripts\python.exe -m pytest -v

# 4. 启动主 Web 服务（默认读取 config.py，同步开放 {html.escape(web_base_url)}/mcp、/api/mcp 与 AI 助手接口）
.\.venv\Scripts\python.exe run.py

# 5. 可选：独立进程启动 MCP 服务（默认读取 config.HOST 与 config.PORTS["mcp"]={mcp_port}，亦支持 --transport stdio）
.\.venv\Scripts\python.exe -m mcp_server --transport streamable-http --host {html.escape(listen_host)} --port {mcp_port}</code></pre>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>碰到什么情况</th><th>多半是什么原因</th><th>怎么最快解决</th></tr></thead>
          <tbody>
            <tr><td>打开 <code>http://0.0.0.0:{web_port}</code> 连不上</td><td>Windows 浏览器不允许直接访问监听通配地址 <code>0.0.0.0</code></td><td>改敲 <code>{html.escape(web_base_url)}</code> 或 <code>http://localhost:{web_port}</code>。</td></tr>
            <tr><td>界面指标全是 <code>—</code> 或提示没模型</td><td>刚部署还没拷进 <code>devices.db</code>，库里是自动建好的空表</td><td>检查 <code>SCHEDULE_MODEL_DB</code> 路径后点「同步电网模型」，或点「手工录入站区模型」。</td></tr>
            <tr><td>点求解报 422 提示求解器不可用</td><td>选了本机没装的 <code>cplex</code> 或 <code>cbc</code></td><td>顶栏或「算法与安全」里改选内置的 <code>HiGHS</code> 即可。</td></tr>
            <tr><td>更新后页面样式看着像旧版或刷新变慢</td><td>浏览器缓存了旧版 JS/CSS 或残留旧长连接</td><td>按 <code>Ctrl+F5</code> 强刷加载新版脚本（后台已内置 SSE 零缓冲透传与切页自动断流释放连接）。</td></tr>
            <tr><td>下载 PDF 报错</td><td>部署机没装 Chrome 或 Edge</td><td>装上 Chrome/Edge，或在 <code>/manual</code> 页右上角点「🖨 打印 → 另存为 PDF」。</td></tr>
          </tbody>
        </table>
      </div>

      <!-- 第 9 章：项目总结 -->
      <h2 id="ch9"><span class="ch-num">第 9 章</span> 项目总结</h2>
      <p>
        回过头来看，这套面向南极秦岭站微电网的三层协同调度软件，从最底层的 MILP 数学方程一直打通到值班员面前的大屏、子页和移动端/打印文档，主要把四件实在事做扎实了：
      </p>
      <ol>
        <li><strong>算得真、守得住</strong>：柴油机分段油耗、储能日循环次数、氢能电-氢-电互斥与最小开机时间、孤岛动态备用和构网占比全部按严格 MILP 建模并带独立后验校核，结果经得起工程推敲，不靠假数据、不靠松弛凑数。</li>
        <li><strong>分得清、接得上</strong>：周前、日前、日内三层在存储、安全边界、计算模式和启停发布控制上彻底分开，互不干扰；同时通过跨层储氢/SOC 引导与「三层联动」把长、中、短三个时间尺度串成一条顺畅的运行链。</li>
        <li><strong>看得明白、改得顺手</strong>：砍掉了零散重复的旧界面，首页通栏三分页把时空走廊、实时拓扑遥测舱与三层减柴评价总账一次展开，三大屏用分日日历、24h 热力图、液位舱和弧表替代单调折线；子页里用左侧模式栏 + 鼠标拖曲线 + 无框表格 + SSE 实时日志，让调参对比和排查故障都省心省力。</li>
        <li><strong>留得下、交得出去、接得上 AI</strong>：全量依赖标准化至 <strong>Python 3.11</strong>（<code>.python-version</code> 锁定 3.11，实测 3.11.9 全兼容）；数据严格走五大 RTDB/SQLite 真实库并输出标准宽表（含 GZip 压缩与历史滚动清理保障 7×24 长期稳定）；原生内置 Streamable HTTP 协议 MCP 服务（23 个统一前缀工具 + 高危控机 <code>confirm=true</code> 门禁）与 <strong>DeepSeek + Agent Harness 全功能 AI 工作台</strong>（8 向可调尺寸、14 皮肤跟随、左侧历史筛选与删除、独立结果页/分屏、指令排队与实时 <code>↳ 插入当前</code>、≥50 人独立 <code>Client ID</code> 并发零冲突，已通过 60 人并发压测）；配套这份内嵌 51 张防超宽实景截图、支持 HTML/PDF 双格式一键下载的 A4 离线说明书，方便团队交接、多人 AI 协同运维与长期演进。</li>
      </ol>
      <div class="callout is-ok">
        <strong>后续值得继续打磨的方向</strong>
        <ul>
          <li>结合秦岭站更多跨季节实测历史数据，持续校准极低温下电池充放效率与电采暖热惯性参数；</li>
          <li>接入极端天气多场景随机规划 / 鲁棒优化模式，进一步量化强暴雪预报误差下的备用成本权衡；</li>
          <li>与现场 PLC / 能量管理系统（EMS）开展长期闭环联调，自动周期性下发日内 T0 定值并回采实测偏差。</li>
        </ul>
      </div>

      <footer class="doc-footer">
        <span>南极秦岭站高比例新能源微电网 MILP 调度平台 · 软件使用说明书 v2.7.0（A4 打印版）</span>
        <span>标准 A4 (210×297mm) HTML / PDF 同源构建（含 51 张防超宽实景图） · {build_date}</span>
      </footer>
    </main>
  </div>

  <script>
    (() => {{
      const root = document.documentElement;
      const btn = document.getElementById('btn-toggle-theme');
      const KEY = 'qinling_manual_theme';
      const apply = (t) => {{
        root.setAttribute('data-reading-theme', t);
        if (btn) btn.textContent = t === 'dark' ? '☀ 浅色阅读' : '☾ 深色阅读';
      }};
      try {{
        const saved = localStorage.getItem(KEY);
        if (saved === 'dark' || saved === 'light') apply(saved);
      }} catch (_) {{}}
      if (btn) {{
        btn.onclick = () => {{
          const next = root.getAttribute('data-reading-theme') === 'dark' ? 'light' : 'dark';
          apply(next);
          try {{ localStorage.setItem(KEY, next); }} catch (_) {{}}
        }};
      }}
      if (window.location.protocol === 'file:') {{
        document.querySelectorAll('.online-only').forEach((el) => {{ el.style.display = 'none'; }});
      }}
      const tocNav = document.getElementById('toc-nav');
      const ind = document.getElementById('toc-indicator');
      const links = [...document.querySelectorAll('.toc-link')];
      const syncInd = (el) => {{
        if (!tocNav || !ind || !el) return;
        const nr = tocNav.getBoundingClientRect();
        const er = el.getBoundingClientRect();
        ind.style.transform = `translate3d(0, ${{Math.round(er.top - nr.top)}}px, 0)`;
        ind.style.height = `${{Math.round(er.height)}}px`;
      }};
      const setActive = (href) => {{
        let hit = null;
        links.forEach((a) => {{
          const act = a.getAttribute('href') === href;
          a.classList.toggle('active', act);
          if (act) hit = a;
        }});
        if (hit) syncInd(hit);
      }};
      const targets = links.map((a) => document.querySelector(a.getAttribute('href'))).filter(Boolean);
      const onScroll = () => {{
        let cur = targets[0];
        for (const el of targets) {{
          if (el.getBoundingClientRect().top <= 110) cur = el;
        }}
        if (cur) setActive('#' + cur.id);
      }};
      window.addEventListener('scroll', onScroll, {{ passive: true }});
      window.addEventListener('resize', () => syncInd(tocNav?.querySelector('.toc-link.active')));
      requestAnimationFrame(() => syncInd(tocNav?.querySelector('.toc-link.active')));
    }})();
  </script>
</body>
</html>
"""


def build_arg_parser() -> argparse.ArgumentParser:
    """构建说明书生成脚本参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="构建南极秦岭站微电网调度平台离线 HTML 与 PDF 说明书")
    app_config.add_config_arguments(parser, service="web", include_server=True)
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    app_config.apply_cli_config(args, service="web", sync_env=True)
    html_text = build_manual_html()
    MANUAL_HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANUAL_HTML_PATH.write_text(html_text, encoding="utf-8")
    print(f"HTML_OK: {MANUAL_HTML_PATH} ({MANUAL_HTML_PATH.stat().st_size:,} bytes)")
    pdf_path = ensure_manual_pdf(force=True)
    print(f"PDF_OK:  {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
