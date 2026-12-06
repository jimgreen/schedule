"""通过本机 Chrome DevTools Protocol 自动实拍新版 AI 工作台全部 8 张高清说明书实景图。

输出：
- `docs/manual_assets/11_ai_assistant.png`（第 5.10 节总览图）
- `docs/manual_assets/steps/t9_s1_*.jpg` ~ `t9_s7_*.jpg`（第 6 章示例 9 全 7 步分步操作图）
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

ASSETS_DIR = ROOT / "docs" / "manual_assets"
STEPS_DIR = ASSETS_DIR / "steps"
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
        self.sock = socket.create_connection((host, int(port)), timeout=25)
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

    def eval_js(self, expr: str):
        res = self.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        return res.get("result", {}).get("result", {}).get("value")

    def shot(self, out_path: Path, fmt: str = "jpeg", quality: int = 90) -> None:
        params: dict = {"format": fmt}
        if fmt == "jpeg":
            params["quality"] = quality
        res = self.call("Page.captureScreenshot", params)
        raw = base64.b64decode(res["result"]["data"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(raw)
        print(f"SHOT_OK: {out_path.name} ({len(raw):,} bytes)")

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def _wait_ready(cdp: SimpleCDP, expr: str, timeout: float = 12.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if cdp.eval_js(expr):
            return
        time.sleep(0.25)


def build_arg_parser() -> argparse.ArgumentParser:
    """构建 AI 说明书截图脚本参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="通过 Chrome DevTools Protocol 实拍 AI 助手说明书截图")
    app_config.add_config_arguments(parser, service="web", include_server=True)
    parser.add_argument("--base-url", default=None, help="调度平台 Web 地址（未指定时由 config.HOST 与 config.PORTS['web'] 自动推导）")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    global BASE
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    app_config.apply_cli_config(args, service="web", sync_env=True)
    BASE = resolve_base_url(args.base_url, host=args.host, port=args.port)

    STEPS_DIR.mkdir(parents=True, exist_ok=True)
    port = 9249
    user_dir = (STEPS_DIR / "_cdp_ai_manual").resolve()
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
    cdp: SimpleCDP | None = None
    demo_cid = "usr-manual99"
    try:
        ws_url = ""
        for _ in range(40):
            try:
                pages = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2).read())
                if pages:
                    ws_url = pages[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.25)
        if not ws_url:
            raise RuntimeError("无法连接 headless Chrome CDP")

        cdp = SimpleCDP(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 760, "deviceScaleFactor": 1, "mobile": False})
        cdp.call("Page.navigate", {"url": f"{BASE}/"})
        _wait_ready(cdp, "Boolean(document.getElementById('btn-ai-assist') && window.ScheduleAIAssistant)")
        time.sleep(1.0)

        # 设置独立隔离的演示 Client ID，确保不污染日常记录
        cdp.eval_js(f"""(() => {{
            localStorage.setItem('qinling_ai_client_id_v1', '{demo_cid}');
            localStorage.setItem('qinling_schedule_theme', 'sci-fi-cyan');
            localStorage.setItem('qinling_lang', 'zh-CN');
            localStorage.removeItem('qinling_ai_workbench_prefs_v2');
        }})()""")
        cdp.call("Page.reload", {"ignoreCache": True})
        _wait_ready(cdp, "Boolean(document.getElementById('btn-ai-assist') && window.ScheduleAIAssistant)")
        time.sleep(1.0)

        # 清空演示 Client ID 历史
        req = urllib.request.Request(f"{BASE}/api/ai/runs", method="DELETE", headers={"X-AI-Client-Id": demo_cid})
        urllib.request.urlopen(req, timeout=5).read()

        # ---------- 步骤 1：打开 AI 工作台 + 依次运行「值班简报」与「库源巡检」 ----------
        cdp.eval_js("document.getElementById('btn-ai-assist').click()")
        _wait_ready(cdp, "document.querySelectorAll('#ai-quickbar .ai-chip').length >= 5")
        time.sleep(0.4)
        cdp.eval_js("document.querySelectorAll('#ai-quickbar .ai-chip')[0].click()")
        _wait_ready(cdp, "document.querySelectorAll('#ai-sb-list .ai-risk-tag.r-read').length >= 1 && document.getElementById('ai-stop-btn').hidden", timeout=20.0)
        time.sleep(0.5)
        cdp.eval_js("document.querySelectorAll('#ai-quickbar .ai-chip')[4].click()")
        _wait_ready(cdp, "document.querySelectorAll('#ai-sb-list .ai-risk-tag.r-read').length >= 2 && document.getElementById('ai-stop-btn').hidden", timeout=20.0)
        time.sleep(0.6)
        cdp.shot(STEPS_DIR / "t9_s1_open_briefing.jpg")

        # ---------- 步骤 2：切换到独立「结果」直览页 ----------
        cdp.eval_js("document.getElementById('ai-tab-result').click()")
        time.sleep(0.45)
        cdp.shot(STEPS_DIR / "t9_s2_result_page.jpg")

        # ---------- 步骤 3：宽窗「分屏（日志 + 结果）」+ 拓宽尺寸 ----------
        cdp.eval_js("""(() => {
            const p = document.getElementById('ai-assistant-panel');
            p.style.width = '1040px';
            p.style.height = '650px';
            p.style.right = '12px';
            p.style.bottom = '12px';
            document.getElementById('ai-tab-split').click();
            const items = document.querySelectorAll('#ai-sb-list .ai-sb-item');
            if (items[1]) items[1].click();
        })()""")
        time.sleep(0.6)
        cdp.shot(STEPS_DIR / "t9_s3_split_resize.jpg")
        # 同步保存高清 PNG 作为第 5.10 节总览图
        cdp.shot(ASSETS_DIR / "11_ai_assistant.png", fmt="png")

        # ---------- 步骤 5：左侧历史指令筛选 + 单条删除二次确认框（稳居最前无遮挡） ----------
        cdp.eval_js("""(() => {
            const s = document.getElementById('ai-sb-search');
            s.value = '库源';
            s.dispatchEvent(new Event('input', { bubbles: true }));
        })()""")
        time.sleep(0.35)
        cdp.eval_js("document.querySelector('#ai-sb-list .ai-sb-del')?.click()")
        time.sleep(0.4)
        cdp.shot(STEPS_DIR / "t9_s5_history_delete_modal.jpg")
        cdp.eval_js("""(() => {
            document.getElementById('modal-cancel')?.click();
            document.getElementById('ai-sb-reset')?.click();
        })()""")
        time.sleep(0.4)

        # ---------- 步骤 6：切换主画面浅色主题（极简明亮），AI 窗口 100% 同步跟随 ----------
        cdp.eval_js("""(() => {
            window.ScheduleTheme?.applyTheme?.('minimalist-light');
            const items = document.querySelectorAll('#ai-sb-list .ai-sb-item');
            if (items[0]) items[0].click();
        })()""")
        time.sleep(0.6)
        cdp.shot(STEPS_DIR / "t9_s6_theme_follow.jpg")

        # ---------- 步骤 7：切回电光青并展开 DeepSeek 配置（含独立 Client ID 与换新 ID） ----------
        cdp.eval_js("""(() => {
            window.ScheduleTheme?.applyTheme?.('sci-fi-cyan');
            document.getElementById('ai-btn-cfg').click();
        })()""")
        time.sleep(0.5)
        cdp.shot(STEPS_DIR / "t9_s7_config_clientid.jpg")
        cdp.eval_js("document.getElementById('ai-cfg-close')?.click()")
        time.sleep(0.3)

        # ---------- 步骤 4：指令排队托盘 + 实时「↳ 插入当前」 ----------
        cdp.eval_js("""(() => {
            document.getElementById('ai-tab-log').click();
            window.__origFetchForShot = window.fetch;
            window.fetch = function(url, opts) {
                if (typeof url === 'string' && url.includes('/api/ai/chat/stream')) {
                    return new Promise((resolve, reject) => {
                        if (opts && opts.signal) {
                            opts.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
                        }
                    });
                }
                return window.__origFetchForShot(url, opts);
            };
            const inp = document.getElementById('ai-input');
            inp.value = '请对比周前与日前各模式的柴油消耗与弃电情况';
            document.getElementById('ai-send-btn').click();
            setTimeout(() => {
                inp.value = '顺便核查孤岛旋转备用余量是否满足安全边界';
                document.getElementById('ai-send-btn').click();
                inp.value = '完成后打开周前多模式评价对比页';
                document.getElementById('ai-send-btn').click();
                inp.value = '请重点标注零柴时段占比';
            }, 90);
        })()""")
        time.sleep(0.6)
        cdp.shot(STEPS_DIR / "t9_s4_queue_steer.jpg")
        cdp.eval_js("""(() => {
            if (window.__origFetchForShot) window.fetch = window.__origFetchForShot;
            document.getElementById('ai-stop-btn')?.click();
        })()""")
        time.sleep(0.3)

        # 清理演示 Client ID 产生的数据
        req_clean = urllib.request.Request(f"{BASE}/api/ai/runs", method="DELETE", headers={"X-AI-Client-Id": demo_cid})
        urllib.request.urlopen(req_clean, timeout=5).read()
        print("ALL_AI_SHOTS_DONE")
    finally:
        if cdp:
            cdp.close()
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(user_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
