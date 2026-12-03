# 南极秦岭站微电网 MILP 调度平台 · MCP 服务接入指南

本平台已将全部核心调度、多模式对比评价、实时状态、RTDB 数据源与独立控制能力封装为标准 **MCP (Model Context Protocol)** 服务（`qinling-microgrid-schedule`），供各类 AI 智能体与多模块 MCP 网关直接调用。

---

## 1. 传输协议与端点地址（推荐 Streamable HTTP）

启动主 Web 服务（`python -m uvicorn api.main:app --host 0.0.0.0 --port 8000`）后，MCP 服务自动同源在线，无需另起端口：

| 接入方式 | 端点 / 启动命令 | 适用场景 |
|---|---|---|
| **Streamable HTTP（推荐，随主服务共享）** | `POST http://127.0.0.1:8000/mcp` 或 `POST http://127.0.0.1:8000/api/mcp` | 远程/局域网 AI 客户端、多模块 MCP 网关、Dify / LangChain / Antigravity / Cursor |
| **Streamable HTTP（独立端口）** | `python -m mcp_server --transport streamable-http --host 0.0.0.0 --port 8001` | 需将 MCP 服务与 Web 前端拆进程独立部署时 |
| **stdio（本地进程拉起）** | `python -m mcp_server --transport stdio` | Claude Desktop、本地 CLI 等仅支持 stdio 的客户端 |

> 协议标准：原生支持 MCP JSON-RPC 2.0 `initialize`、`notifications/initialized`、`tools/list`、`tools/call`、`resources/list`、`resources/templates/list`、`resources/read`、`prompts/list`、`prompts/get`。

---

## 2. 客户端配置示例

### 2.1 Streamable HTTP 配置（推荐，适配 Antigravity / Cursor / 支持 HTTP MCP 的客户端）

```json
{
  "mcpServers": {
    "qinling-schedule": {
      "type": "streamable-http",
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

> 若您的网关约定统一 `/api/` 前缀，直接将 `url` 改为 `http://127.0.0.1:8000/api/mcp` 即可，两者完全等价且零重定向。

### 2.2 stdio 配置（本地拉起）

```json
{
  "mcpServers": {
    "qinling-schedule": {
      "command": "python",
      "args": ["-m", "mcp_server", "--transport", "stdio"],
      "cwd": "D:/codex/schedule"
    }
  }
}
```

---

## 3. 命名规范与安全分级

为适配多 MCP 服务联邦挂载并保障现场微电网控机安全：
- **统一模块前缀**：全部 23 个工具统一采用 `schedule_<子域>_<动作>` 命名。
- **标准安全标注（`ToolAnnotations` + `meta.risk_level`）**：
  - **只读查询（`readOnlyHint=true, destructiveHint=false`）**：安全无副作用，AI 可随时调用；
  - **计算/隔离仿真（`readOnlyHint=false, destructiveHint=false`）**：执行 MILP 求解、闭环仿真或克隆隔离模式；
  - **`[高危写/控机操作]`（`destructiveHint=true` + `confirm: bool = False` 门禁）**：涉及实际控机（暂停/恢复/发布/下发执行/回退）、删除或批量覆写配置，**未显式传入 `confirm=true` 时一律阻断并返回影响范围确认单**。

---

## 4. 工具（Tools）、资源（Resources）与模板（Prompts）速查

### 4.1 只读查询工具（12 个）

| 工具名 | 说明 |
|---|---|
| `schedule_system_overview` | 一键获取全站总览、求解器、三层计划摘要、多模式最优节油对比、独立控制态与五库状态 |
| `schedule_datasources_status` | 诊断 `devices/renewgen/load/weather/schedule` 五大数据库路径与在线状态 |
| `schedule_station_model_get` | 读取全站风光氢储柴（含分段油耗曲线）设备台账与孤岛安全边界 |
| `schedule_runtime_state_get` | 读取当前实时设备运行初态（电池 SOC、储氢 kg、柴发启停与出力） |
| `schedule_plan_dispatch_steps` | 按计划 ID 或层级（`weekly`/`daily`/`hourly`）分页读取逐时调度指令明细 |
| `schedule_mode_list` | 列出指定模块下全部计算模式与最新跑分摘要 |
| `schedule_mode_get` | 获取指定计算模式的算法参数、安全边界与预测统计摘要 |
| `schedule_mode_compare` | 多计算模式横向对比评价（相对基准节油 ΔL / Δ%、弃电、成本、柔性负荷与最优结论） |
| `schedule_control_status` | 查询周前/日前/日内三层各自独立的自动运行开关与发布/执行状态 |
| `schedule_logs_list` | 按模块、模式、级别查询最新计算与控制审计日志 |
| `schedule_rtdb_tables` | 列出指定 RTDB/SQLite 数据库的全部表名与行数 |
| `schedule_rtdb_read` | 分页读取指定原生 RTDB 表（如 `schedule_dispatch_intervals` 宽表） |

### 4.2 严格 MILP 求解与隔离仿真工具（5 个）

| 工具名 | 说明 |
|---|---|
| `schedule_plan_solve` | 求解单层（`weekly`/`daily`/`hourly`）严格 MILP 调度计划并完成安全校核 |
| `schedule_cascade_solve` | 一键执行周前 → 日前 → 日内三层联动协同求解 |
| `schedule_intraday_simulate` | 执行日内多步滚动闭环仿真（支持 `wind_perturbation_pct` 风电扰动压测） |
| `schedule_mode_clone` | 克隆新建一套完全隔离的计算模式用于对比实验 |
| `schedule_mode_run` | 运行指定计算模式严格 MILP 求解并落库，返回评价与跨层衔接误差 |

### 4.3 写配置与高危控机工具（6 个）

| 工具名 | 风险等级 | 说明 |
|---|---|---|
| `schedule_mode_update` | `[写配置]` | 修改指定模式的算法开关、安全边界、柴油价格或风/光/荷预测缩放系数 |
| `schedule_mode_reset` | **`[高危写操作]`** | 重置单个计算模式为默认初值（需 `confirm=true`） |
| `schedule_mode_delete` | **`[高危写操作]`** | 永久删除指定计算模式（需 `confirm=true`） |
| `schedule_model_sync_from_db` | **`[高危写操作]`** | 从 `devices.db` 覆盖同步全站模型并重置初态（需 `confirm=true`） |
| `schedule_case_sync_to_modules` | **`[高危写操作]`** | 将站区设备台账/安全基线批量同步覆盖至三层计算模式（需 `confirm=true`） |
| `schedule_control_module` | **`[高危控机操作]`** | 按模块执行 `pause`/`resume`/`publish`/`execute`/`rollback` 控机与发布动作（需 `confirm=true`） |

### 4.4 只读资源（Resources）与分析模板（Prompts）

- **Resources**：`schedule://overview`、`schedule://station/model`、`schedule://station/runtime`、`schedule://datasources/status`、`schedule://modules/{module}/modes`
- **Prompts**：`schedule_daily_briefing`（每日值班简报）、`schedule_extreme_weather_stress_test`（极地暴雪压测工作流）、`schedule_diesel_reduction_diagnosis`（降柴减碳与消纳诊断）
