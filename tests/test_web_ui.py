from pathlib import Path


ALL_14_THEMES = (
    "minimalist-light",
    "arctic-frost",
    "warm-paper",
    "slate-daylight",
    "bento-grid",
    "editorial",
    "precision-dark",
    "ocean-slate",
    "nord-dark",
    "industrial-amber",
    "glassmorphism",
    "sci-fi-cyan",
    "sci-fi-purple",
    "sci-fi-matrix",
)


def test_scada_aligned_web_directory_structure_and_14_themes():
    for rel in (
        "web/shared/ui-theme.css",
        "web/shared/ui-i18n.js",
        "web/shared/charts.js",
        "web/assets/qinling-hero.jpg",
        "web/portal/index.html",
        "web/portal/portal.css",
        "web/portal/portal.js",
        "web/console/index.html",
        "web/console/console.css",
        "web/console/console.js",
    ):
        assert Path(rel).exists(), f"缺少 SCADA 分层目录文件: {rel}"

    theme_css = Path("web/shared/ui-theme.css").read_text(encoding="utf-8")
    theme_js = Path("web/shared/ui-i18n.js").read_text(encoding="utf-8")
    for theme in ALL_14_THEMES:
        assert f'[data-theme="{theme}"]' in theme_css
        assert f"'{theme}'" in theme_js
    assert "theme-swatch-pop" in theme_css
    assert "mini-viz-strip" in theme_css
    assert "mountThemeSwatchButton" in theme_js
    assert "renderArcGauge" in theme_js
    assert "renderMixDonut" in theme_js


def test_portal_has_cockpit_home_dual_mode_sidebar_and_four_screens():
    html = Path("web/portal/index.html").read_text(encoding="utf-8")
    css = Path("web/portal/portal.css").read_text(encoding="utf-8")
    js = Path("web/portal/portal.js").read_text(encoding="utf-8")

    for marker in (
        "cockpit-backdrop",
        "qinling-hero.jpg",
        "bridge-crest",
        "sidebar-edge-trigger",
        "portal-sidebar",
        "view-home",
        "view-system",
        "view-weekly",
        "view-daily",
        "view-intraday",
        "view-module",
        "sys-topo-svg",
        "cv-wk-gantt",
        "cv-dy-reserve",
        "cv-id-stitch",
        "confirm-modal",
        "btn-theme-swatch",
        "swatch-lang-tag",
        "polar-badge",
        "svg-sys-mix",
        "svg-sys-pen",
        "cv-home-meteo",
        "home-couple-svg",
        "home-cascade-row",
        "cv-home-wk",
        "cv-home-dy",
        "cv-home-id",
        "nav-tree-group",
        "nav-tree-children",
        "sys-polar-banner",
        "wk-polar-banner",
        "dy-polar-banner",
        "id-polar-banner",
    ):
        assert marker in html, f"门户缺少关键元素: {marker}"

    # 顶层全局混用视图、冗余主题/语言下拉框及重复配置台入口已彻底移除
    for removed in (
        'id="view-assets"',
        'id="view-solver"',
        'id="view-control"',
        'id="theme-select"',
        'id="lang-select"',
        'data-tree="console"',
        'href="/console',
    ):
        assert removed not in html, f"门户不应再包含已下沉/合并元素: {removed}"
    for home_eval_marker in ("home-pane-eval", "cv-home-energy", "home-eval-tbody", "hk-zero", "hk-sec"):
        assert home_eval_marker in html, f"系统首页缺少有机集成的运行与评价总览元素: {home_eval_marker}"

    assert "overflow:hidden" in css.replace(" ", "")
    assert "vertical-align:middle" in css.replace(" ", "")
    assert "sidebar-docked" in css
    for lang in ("'zh-CN'", "'en-US'", "'ru-RU'"):
        assert lang in js
    # 人机界面严禁硬编码气象或储能假数字回退
    for forbidden in ("?? 10.2", "?? 320", "?? -11.5", "?? 54", "?? 55", "?? 11.2", ": 16.5;", ": -22.5;"):
        assert forbidden not in js, f"portal.js 残留硬编码假数字回退: {forbidden}"


def test_console_exposes_fuel_curve_and_links_to_shared_layer():
    html = Path("web/console/index.html").read_text(encoding="utf-8")
    portal_html = Path("web/portal/index.html").read_text(encoding="utf-8")
    shared_js = Path("web/shared/ui-i18n.js").read_text(encoding="utf-8")
    assert "/static/shared/ui-theme.css" in html
    assert "/static/shared/ui-i18n.js" in html
    assert "油耗曲线" in html
    assert "柴油消耗量统计" in html
    assert "h-resizer" in html
    assert "btn-sync-assets-modules" in html
    assert "ctrl-modules-strip" in html
    assert "sys-kpi-grid" in portal_html
    assert "initVerticalSplitters" in shared_js


def test_12_module_subpages_editable_curve_and_css_vars():
    import re

    for module in ("weekly", "daily", "intraday"):
        for subpage in ("input", "run", "output", "logs"):
            p = Path(f"web/{module}/{subpage}/index.html")
            assert p.exists(), f"缺少独立子页面文件: {p}"
            text = p.read_text(encoding="utf-8")
            assert f'data-module="{module}"' in text
            assert f'data-page="{subpage}"' in text

    assert Path("web/shared/module-page.css").exists()
    assert Path("web/shared/module-app.js").exists()
    mod_js = Path("web/shared/module-app.js").read_text(encoding="utf-8")
    for marker in (
        "mode-rail",
        "renderModeRail",
        "openRenameModeDialog",
        'data-mact="copy"',
        'data-mact="delete"',
        "mode-slide-indicator",
        "mode-rail-resizer",
        "mode-drag-handle",
        "reorderModes",
    ):
        assert marker in mod_js, f"module-app.js 缺少左侧计算模式栏功能: {marker}"

    portal_html = Path("web/portal/index.html").read_text(encoding="utf-8")
    portal_js = Path("web/portal/portal.js").read_text(encoding="utf-8")
    for sb_marker in ("nav-slide-indicator", "sidebar-resizer", "sidebar-flyout", "nav-tree-inner"):
        assert sb_marker in portal_html, f"门户侧边栏缺少高质感交互结构: {sb_marker}"
    for js_marker in ("syncNavIndicator", "sidebar-collapsed", "showFlyoutFor"):
        assert js_marker in portal_js, f"门户侧边栏缺少高质感交互逻辑: {js_marker}"

    charts_js = Path("web/shared/charts.js").read_text(encoding="utf-8")
    assert "drawEditableCurve" in charts_js

    # 验证 4 份 CSS 文件引用的 var(--*) 全部在 ui-theme.css 中定义
    theme_css = Path("web/shared/ui-theme.css").read_text(encoding="utf-8")
    defined_vars = set(re.findall(r"(--[a-zA-Z0-9_-]+)\s*:", theme_css))
    for fs_var in ("--fs-title", "--fs-kpi", "--fs-h2", "--fs-body", "--fs-ctl", "--fs-meta"):
        assert fs_var in defined_vars, f"ui-theme.css 缺少统一字号变量: {fs_var}"
    for css_path in (
        "web/shared/ui-theme.css",
        "web/portal/portal.css",
        "web/console/console.css",
        "web/shared/module-page.css",
    ):
        css_text = Path(css_path).read_text(encoding="utf-8")
        used_vars = set(re.findall(r"var\(\s*(--[a-zA-Z0-9_-]+)", css_text))
        missing = used_vars - defined_vars
        assert not missing, f"{css_path} 引用了未定义的 CSS 变量: {sorted(missing)}"

    # 门户侧栏具备三层各自独立的 4 个整合子页面入口（input/run/output/logs）
    portal_html = Path("web/portal/index.html").read_text(encoding="utf-8")
    for mod in ("weekly", "daily", "intraday"):
        for sub in ("input", "run", "output", "logs"):
            assert f"/{mod}/{sub}" in portal_html, f"门户侧栏缺少独立子页链接: /{mod}/{sub}"
        assert f"/{mod}/security" not in portal_html, f"门户侧栏不应残留已合并项: /{mod}/security"

