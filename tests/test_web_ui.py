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


def test_theme_system_exposes_all_14_scada_styles():
    theme_css = Path("web/theme.css").read_text(encoding="utf-8")
    theme_js = Path("web/theme.js").read_text(encoding="utf-8")
    for theme in ALL_14_THEMES:
        assert f'[data-theme="{theme}"]' in theme_css, f"theme.css 缺少主题 {theme}"
        assert f"'{theme}'" in theme_js, f"theme.js 缺少主题 {theme}"
    assert "cmd-palette-dialog" in theme_css
    assert "sc-toast-host" in theme_css
    assert "createCommandPalette" in theme_js
    assert "readChartPalette" in theme_js


def test_web_ui_has_required_tabs_themes_i18n_and_no_outer_scroll():
    html = Path("web/index.html").read_text(encoding="utf-8")
    css = Path("web/styles.css").read_text(encoding="utf-8")
    js = Path("web/app.js").read_text(encoding="utf-8")

    for label in ["运行总览", "周前计划", "日前计划", "日内滚动", "柴油机与风光氢储", "安全与求解器", "控制与审计"]:
        assert label in html
    assert "/static/theme.css" in html
    assert "/static/theme.js" in html
    assert "theme-select" in html
    assert "overflow:hidden" in css.replace(" ", "")
    assert "vertical-align:middle" in css.replace(" ", "")
    for lang in ("'zh-CN'", "'en-US'", "'ru-RU'"):
        assert lang in js
    assert "confirm-modal" in html


def test_ui_exposes_fuel_curve_and_statistics():
    html = Path("web/index.html").read_text(encoding="utf-8")
    assert "油耗曲线" in html
    assert "柴油消耗量统计" in html
    for route in ("/screen/system", "/screen/weekly", "/screen/daily", "/screen/intraday"):
        assert route in html


def test_big_screens_cover_system_weekly_daily_intraday_with_i18n_and_themes():
    html = Path("web/screen.html").read_text(encoding="utf-8")
    css = Path("web/screen.css").read_text(encoding="utf-8")
    js = Path("web/screen.js").read_text(encoding="utf-8")

    assert "/static/theme.css" in html
    assert "/static/theme.js" in html
    assert "sc-theme-select" in html
    assert "bridge-crest" in html
    assert "cockpit-corners" in html
    for section_id in ("view-system", "view-weekly", "view-daily", "view-intraday"):
        assert section_id in html
    for canvas_id in ("sys-topo-svg", "cv-wk-balance", "cv-wk-gantt", "cv-dy-reserve", "cv-id-stitch"):
        assert canvas_id in html
    assert "overflow:hidden" in css.replace(" ", "")
    for lang in ("'zh-CN'", "'en-US'", "'ru-RU'"):
        assert lang in js
