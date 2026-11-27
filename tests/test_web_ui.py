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
        "view-assets",
        "view-solver",
        "view-control",
        "sys-topo-svg",
        "cv-wk-gantt",
        "cv-dy-reserve",
        "cv-id-stitch",
        "confirm-modal",
        "btn-theme-swatch",
        "polar-badge",
        "svg-sys-mix",
        "svg-sys-pen",
    ):
        assert marker in html, f"门户缺少关键元素: {marker}"

    assert "overflow:hidden" in css.replace(" ", "")
    assert "vertical-align:middle" in css.replace(" ", "")
    assert "sidebar-docked" in css
    for lang in ("'zh-CN'", "'en-US'", "'ru-RU'"):
        assert lang in js


def test_console_exposes_fuel_curve_and_links_to_shared_layer():
    html = Path("web/console/index.html").read_text(encoding="utf-8")
    portal_html = Path("web/portal/index.html").read_text(encoding="utf-8")
    shared_js = Path("web/shared/ui-i18n.js").read_text(encoding="utf-8")
    assert "/static/shared/ui-theme.css" in html
    assert "/static/shared/ui-i18n.js" in html
    assert "油耗曲线" in html
    assert "柴油消耗量统计" in html
    assert "h-resizer" in html
    assert "h-resizer" in portal_html
    assert "sys-kpi-grid" in portal_html
    assert "initVerticalSplitters" in shared_js
