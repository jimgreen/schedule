"""通过本机 Chrome DevTools Protocol 自动实拍 8 个实战示例的全部 31 步高清交互截图。

所有截图均以 1280x760 高画质 JPEG 保存至 `docs/manual_assets/steps/`，
并在执行完演示操作（如暂停日内自动）后自动恢复初始状态，绝不污染业务库。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config as app_config

OUT_DIR = ROOT / "docs" / "manual_assets" / "steps"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def resolve_base_url(
    base_url: str | None = None,
    *,
    host: str | None = None,
    port: int | None = None,
) -> str:
    """解析目标 Web 服务 URL（显式 --base-url > --host/--port > config.py）。"""
    if base_url is not None and str(base_url).strip():
        return str(base_url).strip().rstrip("/")
    resolved_host = app_config.get_host(host)
    connect_host = "127.0.0.1" if resolved_host in ("0.0.0.0", "::", "") else resolved_host
    resolved_port = 0 if (port == 0 and not isinstance(port, bool)) else app_config.get_port("web", override=port)
    return f"http://{connect_host}:{resolved_port}"


BASE = resolve_base_url()


class SimpleCDP:
    def __init__(self, ws_url: str) -> None:
        host_port, path = ws_url.replace("ws://", "").split("/", 1)
        host, port = host_port.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self.mid = 0

    def _read_exact(self, n: int) -> bytes:
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise EOFError("CDP WebSocket closed")
            data += chunk
        return data

    def call(self, method: str, params: dict | None = None) -> dict:
        self.mid += 1
        tid = self.mid
        payload = json.dumps({"id": tid, "method": method, "params": params or {}}).encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        ln = len(payload)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", ln))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", ln))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)
        while True:
            b1, b2 = self._read_exact(2)
            plen = b2 & 0x7F
            if plen == 126:
                plen = struct.unpack("!H", self._read_exact(2))[0]
            elif plen == 127:
                plen = struct.unpack("!Q", self._read_exact(8))[0]
            body = self._read_exact(plen)
            if (b1 & 0x0F) == 1:
                obj = json.loads(body.decode("utf-8"))
                if obj.get("id") == tid:
                    return obj

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def build_arg_parser() -> argparse.ArgumentParser:
    """构建教程截图脚本参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="通过 Chrome DevTools Protocol 实拍实战示例操作截图")
    app_config.add_config_arguments(parser, service="web", include_server=True)
    parser.add_argument("--base-url", default=None, help="调度平台 Web 地址（未指定时由 config.HOST 与 config.PORTS['web'] 自动推导）")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    global BASE
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    app_config.apply_cli_config(args, service="web", sync_env=True)
    BASE = resolve_base_url(args.base_url, host=args.host, port=args.port)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    port = 9243
    user_dir = (OUT_DIR / "_cdp_profile").resolve()
    shutil.rmtree(user_dir, ignore_errors=True)
    user_dir.mkdir(parents=True, exist_ok=True)

    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_dir}",
            "--window-size=1280,760",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        ws_url = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                    for pg in json.loads(r.read().decode()):
                        if pg.get("type") == "page" and pg.get("webSocketDebuggerUrl"):
                            ws_url = pg["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.25)
        assert ws_url, "未能连接 Chrome CDP"

        cdp = SimpleCDP(ws_url)
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": 1280, "height": 760, "deviceScaleFactor": 1, "mobile": False},
        )

        def nav(path: str, wait: float = 2.0) -> None:
            cdp.call("Page.navigate", {"url": BASE + path})
            time.sleep(wait)

        def run_js(expr: str, wait: float = 0.6) -> None:
            cdp.call("Runtime.evaluate", {"expression": expr})
            if wait > 0:
                time.sleep(wait)

        def shot(fname: str) -> None:
            res = cdp.call("Page.captureScreenshot", {"format": "jpeg", "quality": 86})
            raw = base64.b64decode(res["result"]["data"])
            dest = OUT_DIR / fname
            dest.write_bytes(raw)
            print(f"OK {fname}: {len(raw):,} B")

        # 辅助 JS：获取内嵌 iframe 文档
        FDOC = "document.querySelector('#module-frame')?.contentDocument"

        # ==================== 示例 1：新手 5 分钟三层联动（4 步） ====================
        nav("/#home", 2.4)
        # 确保默认固定展开侧栏
        run_js("localStorage.setItem('schedule_portal_sidebar_v1', JSON.stringify({mode:'docked',hidden:false,collapsed:false,width:204}));", 0.1)
        nav("/#home", 2.2)
        shot("t1_s1_home_online.jpg")

        # 第 2 步：聚焦「风速↔制氢」并观察下方 L1->L2->L3 瀑布卡
        run_js("document.querySelector('#home-focus-seg [data-hfocus=\"wind_h2\"]')?.click();", 0.9)
        shot("t1_s2_focus_cascade.jpg")

        # 第 3 步：切换至「气象驱动多能流闭环」分页
        run_js("document.querySelector('[data-htab=\"topology\"]')?.click();", 1.0)
        shot("t1_s3_topology_tab.jpg")

        # 第 4 步：拖动步长游标至中间时刻（如 T48）观察流向与右侧遥测舱变化
        run_js("""
          const sl = document.querySelector('#home-step-slider');
          if (sl) { sl.value = String(Math.min(48, Number(sl.max) || 0)); sl.dispatchEvent(new Event('input')); }
        """, 0.9)
        shot("t1_s4_slider_playback.jpg")

        # ==================== 示例 2：周前暴雪压测多模式对比（5 步） ====================
        nav("/#mod:weekly/input", 2.8)
        shot("t2_s1_weekly_input.jpg")

        # 第 2 步：点击左侧模式栏某项的 ⧉ 复制按钮弹出复制模式对话框
        run_js(f"{FDOC}?.querySelector('[data-mact=\"copy\"]')?.click();", 0.8)
        shot("t2_s2_copy_mode_modal.jpg")

        # 第 3 步：关闭弹窗，切换为「风电 (kW)」曲线、柔和 ±4 刷宽并微调曲线展示编辑态
        run_js(f"""
          const d = {FDOC};
          if (d) {{
            d.querySelector('#modal-cancel')?.click();
            d.querySelector('[data-ckey="wind_kw"]')?.click();
            const br = d.querySelector('#brush-radius');
            if (br) {{ br.value = '4'; br.dispatchEvent(new Event('change')); }}
            d.querySelector('#btn-scale-dn')?.click();
          }}
        """, 1.0)
        shot("t2_s3_edit_wind_curve.jpg")

        # 第 4 步：切换底部子标签至「柴发与油耗曲线」查看无框内嵌编辑表与油耗曲线预览
        run_js(f"{FDOC}?.querySelector('[data-isub=\"diesel\"]')?.click();", 1.0)
        shot("t2_s4_diesel_fuel_edit.jpg")

        # 第 5 步：前往「输出结果 → 多计算模式对比」查看多曲线叠加与差值矩阵
        nav("/#mod:weekly/output?view=compare", 2.8)
        shot("t2_s5_compare_modes.jpg")

        # ==================== 示例 3：日前承接周前 D3 边界与热力分析（4 步） ====================
        nav("/#mod:daily/run", 2.8)
        run_js(f"""
          const d = {FDOC};
          if (d) {{
            const daySel = d.querySelector('[data-ap="day_index"]');
            if (daySel) {{ daySel.value = '2'; daySel.dispatchEvent(new Event('change')); }}
          }}
        """, 0.7)
        shot("t3_s1_daily_guidance.jpg")

        # 第 2 步：高亮右侧「孤岛安全边界」并切换到右侧「求解器」诊断 Tab
        run_js(f"""
          const d = {FDOC};
          if (d) {{
            const el = d.querySelector('#sec-load-res');
            if (el) {{ el.value = '0.12'; el.focus(); }}
            d.querySelector('[data-rstab="solvers"]')?.click();
          }}
        """, 0.8)
        shot("t3_s2_daily_security_solver.jpg")

        # 第 3 步：进入日前「输出结果」查看电功率/储能 SOC 及右侧核心指标栏
        nav("/#mod:daily/output", 2.8)
        shot("t3_s3_daily_output.jpg")

        # 第 4 步：进入日前调度大屏查看 96 点旋转备用走廊与 24h 热力矩阵
        nav("/#daily", 2.2)
        shot("t3_s4_daily_screen_heatmap.jpg")

        # ==================== 示例 4：日内风电突降 -30% 闭环仿真（4 步） ====================
        nav("/#intraday", 2.2)
        shot("t4_s1_intraday_overview.jpg")

        # 第 2 步：设置 Wind -30% 与 8×15m（展示顶栏警示变化）
        run_js("""
          const wd = document.querySelector('#id-wind-delta');
          if (wd) { wd.value = '-0.30'; wd.dispatchEvent(new Event('change')); }
        """, 0.9)
        shot("t4_s2_wind_perturbation.jpg")

        # 第 3 步：切换左上主图至「实时 SOC & 储氢轨迹」分页查看双轨趋势与构网表盘
        run_js("document.querySelector('[data-idtab=\"h2soc\"]')?.click();", 0.9)
        shot("t4_s3_intraday_h2soc.jpg")

        # 第 4 步：切至日内「输入数据 → 设备实时初态」展示实时初态微调界面
        nav("/#mod:intraday/input", 2.8)
        run_js(f"{FDOC}?.querySelector('[data-isub=\"runtime\"]')?.click();", 1.0)
        shot("t4_s4_intraday_runtime_init.jpg")

        # ==================== 示例 5：三层独立控制、发布与回退 + SSE 日志（4 步） ====================
        nav("/#mod:intraday/logs", 2.8)
        shot("t5_s1_intraday_ctrl_on.jpg")

        # 第 2 步：点击日内「暂停自动」变为 AUTO: PAUSED
        run_js(f"{FDOC}?.querySelector('#btn-mod-pause')?.click();", 1.3)
        shot("t5_s2_intraday_paused.jpg")

        # 第 3 步：切到周前「控制与日志」，实证周前仍为 AUTO: ON 完全隔离
        nav("/#mod:weekly/logs", 2.8)
        shot("t5_s3_weekly_still_on.jpg")

        # 第 4 步：点击周前「版本回退」弹出高危模态确认对话框（展示防误触安全机制）
        run_js(f"{FDOC}?.querySelector('#btn-mod-rollback')?.click();", 0.9)
        shot("t5_s4_rollback_modal.jpg")

        # 立刻恢复日内自动运行状态，保持业务库原样
        req = urllib.request.Request(BASE + "/api/modules/intraday/control/resume", method="POST")
        with urllib.request.urlopen(req, timeout=5):
            pass

        # ==================== 示例 6：侧边栏 6 项交互与外观定制（4 步） ====================
        nav("/#home", 2.2)
        # 第 1 步：点击 ‹ 折叠为 56px 矢量图标轨
        run_js("document.querySelector('#sidebar-hide-btn')?.click();", 0.9)
        shot("t6_s1_sidebar_collapsed.jpg")

        # 第 2 步：触发周前图标的 mouseenter，展示右侧脱离文档流的浮出式子菜单
        run_js("""
          const wkBtn = document.querySelector('#portal-nav .nav-item[data-view="weekly"]');
          if (wkBtn) wkBtn.dispatchEvent(new MouseEvent('mouseenter', {bubbles: true}));
        """, 0.7)
        shot("t6_s2_sidebar_flyout.jpg")

        # 第 3 步：恢复展开侧栏并点击顶栏三合一主题语言按钮，展示 14 套主题 + 三语面板
        run_js("""
          document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}));
          document.querySelector('#sidebar-hide-btn')?.click();
          setTimeout(() => document.querySelector('#btn-theme-swatch')?.click(), 260);
        """, 0.9)
        shot("t6_s3_theme_lang_popover.jpg")

        # 第 4 步：关闭主题弹层并点击 ⌘K 打开全局命令面板
        run_js("""
          document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}));
          setTimeout(() => document.querySelector('#btn-cmd')?.click(), 200);
        """, 0.8)
        shot("t6_s4_command_palette.jpg")
        # 务必关闭顶层原生 <dialog> 命令面板，避免遮挡后续页面
        run_js("document.querySelector('dialog.cmd-palette-dialog')?.close();", 0.3)

        # ==================== 示例 7：储能与氢能精细化建模与初态重置（3 步） ====================
        nav("/#mod:weekly/input", 2.8)
        run_js(f"{FDOC}?.querySelector('[data-isub=\"battery\"]')?.click();", 1.0)
        shot("t7_s1_bess_params.jpg")

        run_js(f"{FDOC}?.querySelector('[data-isub=\"hydrogen\"]')?.click();", 1.0)
        shot("t7_s2_h2_params.jpg")

        nav("/#mod:weekly/run", 2.8)
        run_js(f"{FDOC}?.querySelector('#btn-sec-reset-rt')?.click();", 0.9)
        shot("t7_s3_reset_runtime_modal.jpg")

        # ==================== 示例 8：CSV 批量导入、工程配置台与 RTDB 集成（3 步） ====================
        nav("/#mod:weekly/input", 2.6)
        run_js(f"""
          const d = {FDOC};
          if (d) {{
            d.querySelector('[data-isub="forecast"]')?.click();
            const b = d.querySelector('#btn-csv-in');
            if (b) b.click();
          }}
        """, 0.9)
        shot("t8_s1_csv_import_export.jpg")

        # 第 2 步：独立工程配置台 /console 切换至「柴油机与资产」查看分段线性油耗曲线
        nav("/console", 2.4)
        run_js("document.querySelector('[data-tab=\"assets\"]')?.click();", 1.0)
        shot("t8_s2_console_fuel_curve.jpg")

        # 第 3 步：独立工程配置台切换至「安全与求解器」或「控制与审计」查看全局状态与审计表
        run_js("document.querySelector('[data-tab=\"control\"]')?.click();", 1.0)
        shot("t8_s3_console_control_audit.jpg")

        cdp.close()
        total = sum(p.stat().st_size for p in OUT_DIR.glob("*.jpg"))
        cnt = len(list(OUT_DIR.glob("*.jpg")))
        print(f"ALL_TUTORIAL_SHOTS_DONE: {cnt} images, total={total:,} bytes")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(user_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
