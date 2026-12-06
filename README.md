# 南极秦岭站高比例新能源微电网 MILP 调度平台

面向**南极秦岭站高比例新能源孤岛微电网**的三层协同优化调度系统，统筹协调**风电、光伏、氢能（PEM 电解槽制氢 + 高压储氢罐 + 氢燃料电池）、构网型电化学储能、极寒柴油发电机组与分级柔性/可平移负荷**，在保障孤岛电网安全与设备物理能力的前提下，最大化新能源消纳并显著减少柴油消耗。

## 三层协同调度架构

- **周前调度（`weekly_plan`）**：`168 × 60 min`（7 天），统筹跨日极地气象波动（强风蓄氢、暴风雪静风顶峰），生成周级储氢轨迹、日末储能 SOC 引导目标与柴油机周基线。
- **日前调度（`daily_plan`）**：`96 × 15 min`（24 小时），承接周前调度的跨日储氢与 SOC 软引导边界，精细化编排次日源-氢-储-柴-荷计划。
- **日内滚动调度（`hourly_plan`）**：`16 × 15 min`（未来 4 小时滚动窗，仅下发执行首步 15 min），动态融合日前参考轨迹、超短期风光荷预测更新与实时设备运行状态，支持多步闭环滚动仿真与状态前推。

## 核心数学模型（严格 MILP）

- **精准柴油机分段线性油耗**：采用区间凸组合 MILP 表达任意非凸/凸油耗曲线，计及按步长自动换算的启停爬坡松弛与最小开/停机时间（含初始持续状态衔接）。
- **电-氢-电长时储能耦合**：电解槽制氢、储氢罐质量守恒与安全上下限、氢燃料电池发电及制氢/发电互斥防环流约束。
- **高比例新能源孤岛电网安全**：默认孤岛运行，内置负荷+风电+光伏波动动态旋转备用、储能 SOC 能量受限备用、燃料电池储氢受限备用、构网型电源（VSG 储能 / 同步柴发）在线支撑容量约束及独立后验安全校核。
- **严格 MILP 求解器**：支持 `highs`、`cplex`、`cbc`，不可用时明确报错，绝不静默降级为 LP。

## 数据源与 RTDB 读写集成

- **统一配置模块（`config.py`）**：默认在项目根目录 `config.py` 中集中配置 `WORKSPACE`（默认 `D:\codex\workspace\realtime`）与 `SCENE`（默认 `qinling`），所有入口与数据层均从 `config.py` 动态解析，不在业务代码中写死路径。所有入口程序均支持 `--workspace` 与 `--scene` 命令行参数；传入时优先生效，未传入时回退使用环境变量或 `config.py` 默认值。
- **默认数据库路径**（按 `{workspace}/{scene}/sqldb/...` 自动拼装，仍支持单库环境变量覆盖，人机界面数据 100% 源自数据库，零伪造）：
  - 电网物理模型输入：`{workspace}/{scene}/sqldb/model/devices.db`（`SCHEDULE_MODEL_DB`）
  - 新能源预测输入：`{workspace}/{scene}/sqldb/forecast/renewgen.db`（`SCHEDULE_RENEWGEN_DB`）
  - 负荷预测输入：`{workspace}/{scene}/sqldb/forecast/load.db`（`SCHEDULE_LOAD_DB`）
  - 气象预测输入：`{workspace}/{scene}/sqldb/forecast/weather.db`（`SCHEDULE_WEATHER_DB`）
  - 调度计划结果保存：`{workspace}/{scene}/sqldb/schedule/schedule.db`（`SCHEDULE_DB_PATH`）
- **RTDB 原生读写协议**：`schedule.db` 自动维护 `rtdb_schema_database (storage_format='native')`、`rtdb_schema_tables`、`rtdb_schema_columns` 元数据目录，并同步落盘扁平标量宽表 `schedule_dispatch_intervals`，可被 `D:\codex\rtdb` 引擎直接读写；读端同时兼容 RTDB 原生表与 `rtdb_data_*` 托管分表，并提供 `/api/datasources/status`、`/api/datasources/sync-forecast`、`/api/rtdb/tables`、`/api/rtdb/table/{table}` 与 `/api/rtdb/table/{table}/upsert` 接口。

## 启动与验证

```powershell
python -m pip install -r requirements.txt
pytest
# 使用 config.py 中的默认 WORKSPACE 与 SCENE 启动 Web 服务
python run.py --host 0.0.0.0 --port 8000
# 或在命令行显式指定 workspace 与 scene（优先级高于 config.py）
python run.py --workspace D:\codex\workspace\simulation --scene qinling --host 0.0.0.0 --port 8000
# 也支持通过模块入口或 MCP 入口带参启动
python -m api.main --workspace D:\codex\workspace\realtime --scene qinling --port 8000
python -m mcp_server --workspace D:\codex\workspace\realtime --scene qinling --port 8001
```

浏览器访问：
- **统一门户（SCADA 风格全息首页 + 悬浮/固定双模式侧栏）**：`http://localhost:8000/`
- **整站 / 周前 / 日前 / 日内大屏直达**：`/screen/system`、`/screen/weekly`、`/screen/daily`、`/screen/intraday`
- **周前 / 日前 / 日内 独立子目录与子页面（3 模块 × 4 页面 = 12 独立页）**：
  - 周前调度：`/{weekly}/input`（可连续拖拽修改输入曲线与独享模型）、`/weekly/run`（周前专属参数与批量求解）、`/weekly/output`（单模式结果与多计算模式横向对比）、`/weekly/logs`（运行版本与结构化日志）
  - 日前调度：`/daily/input`、`/daily/run`、`/daily/output`、`/daily/logs`
  - 日内滚动：`/intraday/input`、`/intraday/run`、`/intraday/output`、`/intraday/logs`
- **独立工程配置台**：`http://localhost:8000/console`

Web 目录按 SCADA 同源分层组织：`web/shared/`（14 套多风格、可拖拽曲线编辑器、上下分割与公共模块引擎）+ `web/assets/`（秦岭站实景底图）+ `web/portal/`（统一门户）+ `web/console/`（工程配置台）+ `web/{weekly,daily,intraday}/{input,run,output,logs}/`（12 个独立模块子页面）。每个模块均支持**多套独立计算模式**（独享模型、输入数据与算法参数，互不干扰）与**多模式结果横向叠加对比**，并支持 **14 套多风格切换**、**`Ctrl+K` 命令面板**与**简体中文 / English / Русский**三语实时切换。
