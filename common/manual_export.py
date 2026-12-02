"""软件说明书 HTML/PDF 导出与自动同步模块。

以 `docs/software_manual.html` 为单一真源，利用本机 Chrome/Edge Headless
生成高保真中文矢量 A4 PDF（`docs/software_manual.pdf`），确保 HTML 与 PDF 永远一致。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT_DIR / "docs"
MANUAL_HTML_PATH = DOCS_DIR / "software_manual.html"
MANUAL_PDF_PATH = DOCS_DIR / "software_manual.pdf"

_BROWSER_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "msedge",
)


def find_headless_browser() -> str | None:
    """定位本机可用的 Chromium 系浏览器可执行文件路径。"""
    for cand in _BROWSER_CANDIDATES:
        p = Path(cand)
        if p.is_file():
            return str(p)
        found = shutil.which(cand)
        if found:
            return found
    return None


def render_manual_pdf(
    html_path: Path = MANUAL_HTML_PATH,
    pdf_path: Path = MANUAL_PDF_PATH,
    timeout: int = 90,
) -> Path:
    """使用无头浏览器将离线 HTML 说明书渲染为高保真 A4 PDF。"""
    if not html_path.exists():
        raise FileNotFoundError(f"软件说明书 HTML 真源缺失: {html_path}")
    browser = find_headless_browser()
    if not browser:
        raise RuntimeError("未找到可用的 Chrome 或 Edge 浏览器，无法自动渲染 PDF")

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_pdf = pdf_path.with_suffix(".tmp.pdf")
    tmp_pdf.unlink(missing_ok=True)

    file_url = html_path.resolve().as_uri()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={tmp_pdf.resolve()}",
        file_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if res.returncode != 0 or not tmp_pdf.exists() or tmp_pdf.stat().st_size < 1024:
        tmp_pdf.unlink(missing_ok=True)
        raise RuntimeError(f"PDF 渲染失败 (rc={res.returncode}): {res.stderr.strip()[:300]}")

    header = tmp_pdf.read_bytes()[:5]
    if header != b"%PDF-":
        tmp_pdf.unlink(missing_ok=True)
        raise RuntimeError("生成的 PDF 文件头校验失败")

    tmp_pdf.replace(pdf_path)
    return pdf_path


def ensure_manual_pdf(force: bool = False) -> Path:
    """确保 PDF 存在且不旧于 HTML 真源；若缺失或过期则自动重新渲染。"""
    if not MANUAL_HTML_PATH.exists():
        raise FileNotFoundError(f"软件说明书 HTML 真源缺失: {MANUAL_HTML_PATH}")
    need_build = force or (not MANUAL_PDF_PATH.exists())
    if not need_build:
        try:
            need_build = MANUAL_PDF_PATH.stat().st_mtime < MANUAL_HTML_PATH.stat().st_mtime
        except OSError:
            need_build = True
    if need_build:
        return render_manual_pdf(MANUAL_HTML_PATH, MANUAL_PDF_PATH)
    return MANUAL_PDF_PATH
