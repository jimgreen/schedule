"""MCP 工具动态桥接层：将 23 个 schedule_* MCP 工具与前端导航工具导出为 DeepSeek Function Calling Schema。"""

from __future__ import annotations

import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from mcp_server import mcp as schedule_mcp

# 专用 64 线程工作池，支撑 ≥50 人同时并发调用 MCP 只读/分析工具而零阻塞主事件循环
_MCP_EXECUTOR = ThreadPoolExecutor(max_workers=64, thread_name_prefix="ai-mcp-worker")
# 针对高 CPU 占用的 MILP 求解类工具限制同时求解数，防止突发 50 人同点求解打满 CPU
_MILP_SEMAPHORE = asyncio.Semaphore(8)
_HEAVY_COMPUTE_TOOLS = frozenset(
    {
        "schedule_plan_solve",
        "schedule_cascade_solve",
        "schedule_intraday_simulate",
        "schedule_mode_run",
    }
)


def _call_mcp_tool_in_worker(tool_name: str, args: dict[str, Any]) -> Any:
    """在独立工作线程中执行 MCP 工具，避免同步 SQLite/HiGHS MILP 计算阻塞主事件循环。"""
    return asyncio.run(schedule_mcp.call_tool(tool_name, args))

HIGH_RISK_TOOL_NAMES = frozenset(
    {
        "schedule_mode_reset",
        "schedule_mode_delete",
        "schedule_model_sync_from_db",
        "schedule_case_sync_to_modules",
        "schedule_control_module",
    }
)

UI_NAVIGATE_TOOL_NAME = "schedule_ui_navigate"

UI_NAVIGATE_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": UI_NAVIGATE_TOOL_NAME,
        "description": (
            "在门户 Web 界面中生成直达操作按钮（并可选立即跳转），帮助值班工程师一键打开指定大屏、"
            "模块子页（如评价对比页 /weekly/output?view=compare）或刷新当前界面。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": (
                        "目标视图或路径，支持：home / system / weekly / daily / intraday "
                        "或模块子页如 weekly/input、weekly/run、weekly/output、weekly/output?view=compare、"
                        "daily/output?view=compare、intraday/logs，以及 refresh（刷新当前大屏数据）。"
                    ),
                },
                "label": {
                    "type": "string",
                    "description": "展示在跳转按钮上的简短中文标签（2–10字），如「打开周前评价对比」。",
                },
                "auto_open": {
                    "type": "boolean",
                    "description": "仅当用户明确要求“帮我打开/切到某页面”时传 true；普通分析推荐传 false 仅展示快捷按钮。",
                    "default": False,
                },
            },
            "required": ["target", "label"],
        },
    },
}

MAX_TOOL_RESULT_CHARS = 12000


def _sanitize_schema(schema: Any) -> dict[str, Any]:
    """确保工具入参 JSON Schema 符合 DeepSeek / OpenAI Function Calling 规范。"""
    if not isinstance(schema, dict):
        return {"type": "object", "properties": {}}
    clean = dict(schema)
    clean.setdefault("type", "object")
    if clean.get("type") == "object" and "properties" not in clean:
        clean["properties"] = {}
    return clean


def _classify_risk(tool_obj: Any) -> str:
    name = getattr(tool_obj, "name", "")
    if name in HIGH_RISK_TOOL_NAMES:
        return "high_risk_control"
    meta = getattr(tool_obj, "meta", None)
    if isinstance(meta, dict) and meta.get("risk_level"):
        raw_lvl = str(meta["risk_level"]).strip().lower()
        if raw_lvl in ("read", "read_only"):
            return "read_only"
        if raw_lvl in ("write", "write_config"):
            return "write_config"
        if raw_lvl in ("compute", "compute_milp"):
            return "compute_milp"
        if raw_lvl in ("high_risk", "high_risk_control"):
            return "high_risk_control"
        return raw_lvl
    ann = getattr(tool_obj, "annotations", None)
    if ann is not None:
        if getattr(ann, "destructiveHint", False):
            return "high_risk_control"
        if getattr(ann, "readOnlyHint", False):
            return "read_only"
    return "compute_milp"


async def list_tool_catalog() -> list[dict[str, Any]]:
    """返回所有可用工具的元数据清单（供前端工具能力抽屉与 Harness 路由使用）。"""
    mcp_tools = await schedule_mcp.list_tools()
    catalog: list[dict[str, Any]] = []
    for tool in mcp_tools:
        risk = _classify_risk(tool)
        catalog.append(
            {
                "name": tool.name,
                "description": (tool.description or "").strip(),
                "risk_level": risk,
                "high_risk": risk == "high_risk_control",
                "parameters": _sanitize_schema(getattr(tool, "inputSchema", None)),
            }
        )
    catalog.append(
        {
            "name": UI_NAVIGATE_TOOL_NAME,
            "description": UI_NAVIGATE_SCHEMA["function"]["description"],
            "risk_level": "ui_action",
            "high_risk": False,
            "parameters": UI_NAVIGATE_SCHEMA["function"]["parameters"],
        }
    )
    return catalog


async def build_openai_tools() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """构建 DeepSeek Chat Completions 所需的 tools 列表与按名称索引的元数据表。"""
    catalog = await list_tool_catalog()
    openai_tools: list[dict[str, Any]] = []
    meta_by_name: dict[str, dict[str, Any]] = {}
    for item in catalog:
        meta_by_name[item["name"]] = item
        openai_tools.append(
            {
                "type": "function",
                "function": {
                    "name": item["name"],
                    "description": item["description"][:1000],
                    "parameters": item["parameters"],
                },
            }
        )
    return openai_tools, meta_by_name


def _unwrap_mcp_result(raw: Any) -> Any:
    """兼容 FastMCP 1.x 不同调用返回结构（tuple / CallToolResult / list / dict）。"""
    if isinstance(raw, tuple) and len(raw) == 2:
        blocks, structured = raw
        if isinstance(structured, dict) and structured:
            return structured
        raw = blocks

    if hasattr(raw, "structuredContent") and isinstance(getattr(raw, "structuredContent"), dict):
        return getattr(raw, "structuredContent")

    if hasattr(raw, "content"):
        raw = getattr(raw, "content")

    if isinstance(raw, list):
        texts: list[str] = []
        for item in raw:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(str(item.get("text", "")))
            elif hasattr(item, "text"):
                texts.append(str(getattr(item, "text", "")))
        joined = "".join(texts).strip()
        if joined:
            try:
                return json.loads(joined)
            except Exception:
                return {"text": joined}
        return {"ok": True}

    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return {"text": raw}

    return raw


def compact_json_for_llm(data: Any, max_chars: int = MAX_TOOL_RESULT_CHARS) -> str:
    """将工具返回序列化为适合 LLM 上下文窗口的紧凑 JSON 字符串，超大时优雅裁剪。"""
    text = json.dumps(data, ensure_ascii=False, default=str)
    if len(text) <= max_chars:
        return text

    # 若包含大型列表字段（如 rows / steps / history），保留首尾抽样提示
    if isinstance(data, dict):
        trimmed: dict[str, Any] = {}
        for k, v in data.items():
            if isinstance(v, list) and len(v) > 24:
                trimmed[k] = {
                    "_truncated": True,
                    "total_items": len(v),
                    "head": v[:10],
                    "tail": v[-4:],
                }
            else:
                trimmed[k] = v
        text2 = json.dumps(trimmed, ensure_ascii=False, default=str)
        if len(text2) <= max_chars:
            return text2
        text = text2

    return text[: max_chars - 80] + f'... "/* truncated, total_chars={len(text)} */"'


def summarize_tool_output(tool_name: str, data: Any) -> str:
    """为前端工具调用轨迹条生成极简的一行中文摘要。"""
    if not isinstance(data, dict):
        return str(data)[:120]
    if data.get("status") == "confirmation_required":
        return f"待人工确认：{data.get('target') or tool_name}"
    if data.get("error"):
        return f"异常：{str(data.get('error'))[:100]}"
    if tool_name == UI_NAVIGATE_TOOL_NAME:
        return f"界面动作：{data.get('label') or data.get('target')}"
    if tool_name == "schedule_system_overview":
        ev = data.get("evaluations") or {}
        plans = data.get("plans") or {}
        active = [k for k in ("weekly", "daily", "hourly") if plans.get(k)]
        return f"已获取全站总览（在线层级 {len(active)}/3，评价 {len(ev)} 层）"
    if tool_name == "schedule_mode_compare":
        rows = data.get("rows") or data.get("modes") or []
        best = data.get("best_mode_name") or data.get("best_mode_id") or "—"
        return f"{data.get('module', '')} 横向对比 {len(rows)} 个方案，最优：{best}"
    if tool_name == "schedule_runtime_state_get":
        rs = data.get("runtime_state") if isinstance(data.get("runtime_state"), dict) else data
        bat = rs.get("battery_soc") if isinstance(rs.get("battery_soc"), dict) else {}
        h2m = rs.get("hydrogen_level_kg") if isinstance(rs.get("hydrogen_level_kg"), dict) else {}
        soc_txt = f"{(sum(float(v) for v in bat.values()) / len(bat) * 100.0):.1f}%" if bat else "—"
        h2_txt = f"{sum(float(v) for v in h2m.values()):.1f} kg" if h2m else "—"
        return f"实时初态：SOC {soc_txt} · 储氢 {h2_txt}"
    if tool_name == "schedule_datasources_status":
        dbs = data.get("databases") or data.get("sources") or data
        if isinstance(dbs, dict):
            vals = [v for v in dbs.values() if isinstance(v, dict) and ("exists" in v or "path" in v)]
            ok_cnt = sum(1 for v in vals if v.get("exists", v.get("ok", True)))
            return f"库源巡检完成（在线 {ok_cnt}/{len(vals)}）"
        ok_cnt = sum(1 for d in dbs if isinstance(d, dict) and d.get("exists", d.get("ok", True)))
        return f"库源巡检完成（在线 {ok_cnt}/{len(dbs)}）"
    if "plan_id" in data:
        return f"计划 {data.get('plan_id')} · 状态 {data.get('status', 'ok')}"
    if "mode_id" in data:
        return f"模式 {data.get('mode_id')} · {data.get('status', 'ok')}"
    keys = [k for k in list(data.keys())[:4] if not k.startswith("_")]
    return f"返回字段：{', '.join(keys)}" if keys else "执行完成"


async def invoke_harness_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    *,
    allow_high_risk: bool = False,
) -> dict[str, Any]:
    """统一执行 MCP 工具或 UI 导航工具，强制贯彻高危工具人工确认安全边界。"""
    args = dict(arguments or {})
    t0 = time.perf_counter()

    # 1. 前端界面导航联动工具
    if tool_name == UI_NAVIGATE_TOOL_NAME:
        target = str(args.get("target") or "home").strip()
        label = str(args.get("label") or target).strip()[:32]
        auto_open = bool(args.get("auto_open", False))
        ui_action = {"type": "navigate", "target": target, "label": label, "auto_open": auto_open}
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "ok": True,
            "tool": tool_name,
            "risk_level": "ui_action",
            "elapsed_ms": elapsed_ms,
            "requires_approval": False,
            "data": {"ok": True, "target": target, "label": label, "auto_open": auto_open},
            "summary": f"已生成界面直达：{label}",
            "ui_action": ui_action,
        }

    # 2. 安全边界：未获人工确认时，强制剥离模型可能自行传入的 confirm=True
    is_high_risk = tool_name in HIGH_RISK_TOOL_NAMES
    if is_high_risk:
        args["confirm"] = bool(allow_high_risk)

    try:
        loop = asyncio.get_running_loop()
        if tool_name in _HEAVY_COMPUTE_TOOLS:
            async with _MILP_SEMAPHORE:
                raw = await loop.run_in_executor(_MCP_EXECUTOR, _call_mcp_tool_in_worker, tool_name, args)
        else:
            raw = await loop.run_in_executor(_MCP_EXECUTOR, _call_mcp_tool_in_worker, tool_name, args)
        data = _unwrap_mcp_result(raw)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        requires_approval = isinstance(data, dict) and data.get("status") == "confirmation_required"
        return {
            "ok": True,
            "tool": tool_name,
            "risk_level": "high_risk_control" if is_high_risk else "mcp",
            "elapsed_ms": elapsed_ms,
            "requires_approval": requires_approval,
            "data": data,
            "summary": summarize_tool_output(tool_name, data),
            "ui_action": None,
        }
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        err_payload = {"ok": False, "error": str(exc), "tool": tool_name}
        return {
            "ok": False,
            "tool": tool_name,
            "risk_level": "high_risk_control" if is_high_risk else "mcp",
            "elapsed_ms": elapsed_ms,
            "requires_approval": False,
            "data": err_payload,
            "summary": f"调用失败：{str(exc)[:100]}",
            "ui_action": None,
        }
