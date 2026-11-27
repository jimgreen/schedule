/* SCADA 同源 14 套多风格与三语（zh-CN / en-US / ru-RU）偏好引擎 + 图表调色板同步 */
(() => {
  'use strict';

  const THEME_KEY = 'qinling_theme';
  const LANG_KEY = 'qinling_lang';

  const THEME_CATALOG = [
    // 8 暗色系
    { id: 'ocean-slate', group: 'dark', bg: '#091529', accent: '#7DD3FC', names: { 'zh-CN': '深海工业蓝', 'en-US': 'Ocean Slate', 'ru-RU': 'Глубокий океан' } },
    { id: 'nord-dark', group: 'dark', bg: '#242933', accent: '#88C0D0', names: { 'zh-CN': '北欧极夜', 'en-US': 'Nord Dark', 'ru-RU': 'Полярная ночь' } },
    { id: 'sci-fi-cyan', group: 'dark', bg: '#071022', accent: '#67E8F9', names: { 'zh-CN': '科幻·电光青', 'en-US': 'Sci-Fi Cyan', 'ru-RU': 'Sci-Fi Циан' } },
    { id: 'precision-dark', group: 'dark', bg: '#0B0F19', accent: '#38BDF8', names: { 'zh-CN': '精密暗黑', 'en-US': 'Precision Dark', 'ru-RU': 'Тёмный приборный' } },
    { id: 'glassmorphism', group: 'dark', bg: '#0F172A', accent: '#60A5FA', names: { 'zh-CN': '毛玻璃拟态', 'en-US': 'Glassmorphism', 'ru-RU': 'Стекломорфизм' } },
    { id: 'industrial-amber', group: 'dark', bg: '#121110', accent: '#F59E0B', names: { 'zh-CN': '碳黑琥珀', 'en-US': 'Industrial Amber', 'ru-RU': 'Янтарь и карбон' } },
    { id: 'sci-fi-purple', group: 'dark', bg: '#090614', accent: '#C084FC', names: { 'zh-CN': '科幻·赛博紫', 'en-US': 'Cyber Purple', 'ru-RU': 'Кибер-пурпур' } },
    { id: 'sci-fi-matrix', group: 'dark', bg: '#040D08', accent: '#00E676', names: { 'zh-CN': '科幻·矩阵绿', 'en-US': 'Matrix Green', 'ru-RU': 'Матрица' } },
    // 6 浅色系
    { id: 'arctic-frost', group: 'light', bg: '#F0F6FB', accent: '#0284C7', names: { 'zh-CN': '极地冰蓝', 'en-US': 'Arctic Frost', 'ru-RU': 'Арктический лёд' } },
    { id: 'minimalist-light', group: 'light', bg: '#F4F6F8', accent: '#2563EB', names: { 'zh-CN': '极简明亮', 'en-US': 'Minimalist Light', 'ru-RU': 'Минимализм' } },
    { id: 'slate-daylight', group: 'light', bg: '#EDF1F5', accent: '#1D4ED8', names: { 'zh-CN': '冷灰工程', 'en-US': 'Slate Daylight', 'ru-RU': 'Инженерный серый' } },
    { id: 'warm-paper', group: 'light', bg: '#F6F2E9', accent: '#15803D', names: { 'zh-CN': '护眼暖纸', 'en-US': 'Warm Paper', 'ru-RU': 'Тёплая бумага' } },
    { id: 'bento-grid', group: 'light', bg: '#F5F5F7', accent: '#0071E3', names: { 'zh-CN': '便当盒网格', 'en-US': 'Bento Grid', 'ru-RU': 'Сетка Бенто' } },
    { id: 'editorial', group: 'light', bg: '#FAF9F6', accent: '#9F1239', names: { 'zh-CN': '编辑杂志', 'en-US': 'Editorial', 'ru-RU': 'Журнальный' } },
  ];

  const THEME_MAP = new Map(THEME_CATALOG.map((item) => [item.id, item]));
  const DARK_THEMES = new Set(THEME_CATALOG.filter((x) => x.group === 'dark').map((x) => x.id));
  const LANGS = ['zh-CN', 'en-US', 'ru-RU'];

  const LABELS = {
    'zh-CN': { lang: '界面语言', dark: '暗色 / 科幻风格 (8)', light: '浅色 / 工程风格 (6)', short: '中', polarDay: '☀ 极昼期', polarNight: '☾ 极夜期', polarMix: '◐ 昼夜交替' },
    'en-US': { lang: 'Language', dark: 'Dark & Sci-Fi (8)', light: 'Light & Engineering (6)', short: 'EN', polarDay: '☀ Polar Day', polarNight: '☾ Polar Night', polarMix: '◐ Equinox' },
    'ru-RU': { lang: 'Язык', dark: 'Тёмные и Sci-Fi (8)', light: 'Светлые стили (6)', short: 'RU', polarDay: '☀ Поляр. день', polarNight: '☾ Поляр. ночь', polarMix: '◐ Смена дня' },
  };

  let curTheme = localStorage.getItem(THEME_KEY) || 'ocean-slate';
  if (!THEME_MAP.has(curTheme)) curTheme = 'ocean-slate';
  let curLang = localStorage.getItem(LANG_KEY) || 'zh-CN';
  if (!LANGS.includes(curLang)) curLang = 'zh-CN';

  function themeLabel(id, lang = curLang) {
    const item = THEME_MAP.get(id);
    if (!item) return id;
    return item.names[lang] || item.names['zh-CN'];
  }

  function applyDomTheme(id) {
    const valid = THEME_MAP.has(id) ? id : 'ocean-slate';
    curTheme = valid;
    const isDark = DARK_THEMES.has(valid);
    document.documentElement.dataset.theme = valid;
    document.documentElement.dataset.colorScheme = isDark ? 'dark' : 'light';
    try { localStorage.setItem(THEME_KEY, valid); } catch (_) {}
  }

  function setTheme(id) {
    applyDomTheme(id);
    syncAllPopovers();
    window.dispatchEvent(new CustomEvent('schedule:themechange', { detail: { theme: curTheme, isDark: DARK_THEMES.has(curTheme) } }));
  }

  function setLang(lang) {
    if (!LANGS.includes(lang)) return;
    curLang = lang;
    document.documentElement.lang = curLang;
    try { localStorage.setItem(LANG_KEY, curLang); } catch (_) {}
    syncAllPopovers();
    window.dispatchEvent(new CustomEvent('schedule:langchange', { detail: { lang: curLang } }));
  }

  /** 动态读取当前激活主题的计算后图表色板，杜绝深/浅硬编码割裂 */
  function readChartPalette() {
    const cs = getComputedStyle(document.documentElement);
    const v = (name, fb) => (cs.getPropertyValue(name) || '').trim() || fb;
    const isDark = DARK_THEMES.has(curTheme);
    return {
      isDark,
      theme: curTheme,
      bg: v('--chart-bg', isDark ? '#10233E' : '#FFFFFF'),
      canvas: v('--chart-canvas', isDark ? '#091529' : '#F0F6FB'),
      subtle: v('--bg-subtle', isDark ? '#1A3356' : '#E6F0F8'),
      grid: v('--chart-grid', isDark ? 'rgba(147,215,255,0.12)' : '#E2E8F0'),
      axis: v('--chart-axis', isDark ? '#9EC0DC' : '#4B6A82'),
      text: v('--text-primary', isDark ? '#F0F8FF' : '#0C2233'),
      accent: v('--accent', isDark ? '#7DD3FC' : '#0284C7'),
      labelBg: v('--chart-label-bg', isDark ? 'rgba(9,21,41,0.94)' : 'rgba(255,255,255,0.96)'),
      labelBorder: v('--chart-label-border', isDark ? 'rgba(125,211,252,0.45)' : '#CBD5E1'),
      labelText: v('--text-primary', isDark ? '#F0F8FF' : '#0C2233'),
      crosshair: v('--chart-cross', isDark ? 'rgba(125,211,252,0.58)' : 'rgba(2,132,199,0.52)'),
      cross: v('--chart-cross', isDark ? 'rgba(125,211,252,0.58)' : 'rgba(2,132,199,0.52)'),
      wind: v('--chart-wind', isDark ? '#7DD3FC' : '#0284C7'),
      pv: v('--chart-pv', isDark ? '#FCD34D' : '#D97706'),
      fc: v('--chart-fc', isDark ? '#5EEAD4' : '#0D9488'),
      ely: v('--chart-ely', isDark ? '#38BDF8' : '#0891B2'),
      diesel: v('--chart-diesel', isDark ? '#FDA4AF' : '#DC2626'),
      bat: v('--chart-bess', isDark ? '#C4B5FD' : '#7C3AED'),
      bess: v('--chart-bess', isDark ? '#C4B5FD' : '#7C3AED'),
      load: v('--chart-load', isDark ? '#F0F8FF' : '#0F172A'),
      ok: v('--ok', isDark ? '#5EEAD4' : '#0D9488'),
      warn: v('--warn', isDark ? '#FCD34D' : '#D97706'),
      danger: v('--danger', isDark ? '#FDA4AF' : '#DC2626'),
    };
  }

  function updatePolarBadge(el) {
    if (!el) return;
    const now = new Date();
    const start = new Date(now.getFullYear(), 0, 0);
    const doy = Math.floor((now - start) / 86400000);
    const decl = -23.44 * Math.cos((2 * Math.PI * (doy + 10)) / 365);
    const L = LABELS[curLang] || LABELS['zh-CN'];
    const phase = decl <= -15.1 ? L.polarDay : decl >= 15.1 ? L.polarNight : L.polarMix;
    el.textContent = `74°56'S · ${phase}`;
  }

  const mountedRefs = [];

  function renderPopoverContent(pop) {
    const L = LABELS[curLang] || LABELS['zh-CN'];
    const darkItems = THEME_CATALOG.filter((x) => x.group === 'dark');
    const lightItems = THEME_CATALOG.filter((x) => x.group === 'light');
    const chipHtml = (it) => `
      <button type="button" class="ui-theme-chip ${curTheme === it.id ? 'active' : ''}" data-pick-theme="${it.id}" title="${themeLabel(it.id)}">
        <span class="ui-theme-swatch"><i style="background:${it.bg}"></i><i style="background:${it.accent}"></i></span>
        <span class="ui-theme-name">${themeLabel(it.id)}</span>
      </button>`;

    pop.innerHTML = `
      <div class="ui-prefs-sec-title"><span>${L.lang}</span></div>
      <div class="ui-prefs-lang-seg">
        <button type="button" class="ui-prefs-lang-btn ${curLang === 'zh-CN' ? 'active' : ''}" data-pick-lang="zh-CN">中文</button>
        <button type="button" class="ui-prefs-lang-btn ${curLang === 'en-US' ? 'active' : ''}" data-pick-lang="en-US">English</button>
        <button type="button" class="ui-prefs-lang-btn ${curLang === 'ru-RU' ? 'active' : ''}" data-pick-lang="ru-RU">Русский</button>
      </div>
      <div class="ui-prefs-sec-title"><span>${L.dark}</span></div>
      <div class="ui-theme-grid">${darkItems.map(chipHtml).join('')}</div>
      <div class="ui-prefs-sec-title"><span>${L.light}</span></div>
      <div class="ui-theme-grid">${lightItems.map(chipHtml).join('')}</div>
    `;

    pop.querySelectorAll('[data-pick-lang]').forEach((btn) => {
      btn.addEventListener('click', () => setLang(btn.dataset.pickLang));
    });
    pop.querySelectorAll('[data-pick-theme]').forEach((btn) => {
      btn.addEventListener('click', () => setTheme(btn.dataset.pickTheme));
    });
  }

  function syncAllPopovers() {
    mountedRefs.forEach(({ btn, pop, labelEl, polarEl }) => {
      if (labelEl) labelEl.textContent = themeLabel(curTheme);
      if (polarEl) updatePolarBadge(polarEl);
      renderPopoverContent(pop);
    });
  }

  function mountPrefsControl({ btn, pop, labelEl, polarEl }) {
    if (!btn || !pop) return;
    mountedRefs.push({ btn, pop, labelEl, polarEl });
    renderPopoverContent(pop);
    if (labelEl) labelEl.textContent = themeLabel(curTheme);
    if (polarEl) updatePolarBadge(polarEl);

    const positionPopover = () => {
      const r = btn.getBoundingClientRect();
      const top = Math.min(window.innerHeight - 24, r.bottom + 6);
      const right = Math.max(8, window.innerWidth - r.right);
      pop.style.top = `${top}px`;
      pop.style.right = `${right}px`;
    };

    const closePop = () => {
      pop.hidden = true;
      btn.setAttribute('aria-expanded', 'false');
    };

    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = pop.hidden;
      if (willOpen) {
        positionPopover();
        pop.hidden = false;
        btn.setAttribute('aria-expanded', 'true');
      } else {
        closePop();
      }
    });

    document.addEventListener('click', (e) => {
      if (!pop.hidden && !pop.contains(e.target) && !btn.contains(e.target)) closePop();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !pop.hidden) closePop();
    });
    window.addEventListener('resize', () => {
      if (!pop.hidden) positionPopover();
    });
  }

  /** 共享 SVG 弧形仪表盘（高可读渐变弧线 + 中央大字） */
  function renderArcGauge(svg, value, { max = 100, unit = '%', label = '', color = null } = {}) {
    if (!svg) return;
    const P = readChartPalette();
    const pct = Math.max(0, Math.min(1, Number(value || 0) / Math.max(1e-6, max)));
    const stroke = color || P.accent;
    const cx = 60, cy = 54, r = 38;
    const startA = Math.PI * 0.82;
    const endA = Math.PI * 2.18;
    const curA = startA + (endA - startA) * pct;
    const pt = (a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    const [sx, sy] = pt(startA);
    const [ex, ey] = pt(endA);
    const [vx, vy] = pt(curA);
    const largeBg = endA - startA > Math.PI ? 1 : 0;
    const largeVal = curA - startA > Math.PI ? 1 : 0;

    svg.setAttribute('viewBox', '0 0 120 76');
    svg.innerHTML = `
      <path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} A ${r} ${r} 0 ${largeBg} 1 ${ex.toFixed(1)} ${ey.toFixed(1)}"
            fill="none" stroke="${P.grid}" stroke-width="7" stroke-linecap="round"/>
      ${pct > 0.005 ? `<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} A ${r} ${r} 0 ${largeVal} 1 ${vx.toFixed(1)} ${vy.toFixed(1)}"
            fill="none" stroke="${stroke}" stroke-width="7" stroke-linecap="round"/>` : ''}
      <text x="${cx}" y="${cy - 1}" text-anchor="middle" fill="${P.text}" font-size="16" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${Number(value || 0).toFixed(1)}${unit}</text>
      <text x="${cx}" y="${cy + 14}" text-anchor="middle" fill="${P.axis}" font-size="10" font-family="Inter,sans-serif">${label}</text>
    `;
  }

  /** 共享 SVG 能源构成环形图（风光氢柴占比） */
  function renderMixDonut(svg, items, { centerText = '', centerSub = '' } = {}) {
    if (!svg) return;
    const P = readChartPalette();
    const total = items.reduce((a, x) => a + Math.max(0, Number(x.value || 0)), 0);
    svg.setAttribute('viewBox', '0 0 156 76');
    const cx = 36, cy = 38, r = 24, sw = 9;
    const circ = 2 * Math.PI * r;
    let offset = 0;
    const segs = total > 0.01
      ? items.map((it) => {
          const val = Math.max(0, Number(it.value || 0));
          const len = (val / total) * circ;
          const s = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${it.color}" stroke-width="${sw}" stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${cx} ${cy})"/>`;
          offset += len;
          return s;
        }).join('')
      : `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${P.grid}" stroke-width="${sw}"/>`;

    const leg = items.slice(0, 4).map((it, i) => {
      const pct = total > 0.01 ? (Math.max(0, Number(it.value || 0)) / total) * 100 : 0;
      const y = 16 + i * 16;
      return `
        <rect x="72" y="${y - 7}" width="7" height="7" rx="2" fill="${it.color}"/>
        <text x="83" y="${y}" fill="${P.axis}" font-size="9.5" font-family="Inter,sans-serif">${it.label}</text>
        <text x="152" y="${y}" text-anchor="end" fill="${P.text}" font-size="9.5" font-weight="600" font-family="JetBrains Mono,Consolas,monospace">${pct.toFixed(0)}%</text>
      `;
    }).join('');

    svg.innerHTML = `
      ${segs}
      <text x="${cx}" y="${cy + 1}" text-anchor="middle" fill="${P.text}" font-size="11.5" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${centerText}</text>
      <text x="${cx}" y="${cy + 12}" text-anchor="middle" fill="${P.axis}" font-size="8.5" font-family="Inter,sans-serif">${centerSub}</text>
      ${leg}
    `;
  }

  // 初始立即同步 html data-theme & data-color-scheme，消除首帧闪烁
  applyDomTheme(curTheme);
  document.documentElement.lang = curLang;

  window.ScheduleTheme = {
    THEME_CATALOG,
    DARK_THEMES,
    LANGS,
    getTheme: () => curTheme,
    setTheme,
    getLang: () => curLang,
    setLang,
    themeLabel,
    readChartPalette,
    updatePolarBadge,
    mountPrefsControl,
    renderArcGauge,
    renderMixDonut,
  };
})();
