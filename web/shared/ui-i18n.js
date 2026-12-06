/* 南极秦岭站微电网调度平台 · 统一 14 套 SCADA 多风格主题引擎、色点快选、SVG 仪表盘、极昼微标、Toast 与 Ctrl+K 命令面板 */
/** 兼容旧版内网浏览器（Chrome/Edge < 98）的 structuredClone 公共兜底（支持 Date/RegExp/Map/Set/Array/TypedArray/PlainObject 与循环引用）。 */
if (typeof globalThis.structuredClone !== 'function') {
  globalThis.structuredClone = function structuredCloneFallback(value, seen) {
    if (value === null || typeof value !== 'object') return value;
    const refs = seen || new WeakMap();
    if (refs.has(value)) return refs.get(value);
    if (value instanceof Date) return new Date(value.getTime());
    if (value instanceof RegExp) {
      const re = new RegExp(value.source, value.flags);
      re.lastIndex = value.lastIndex;
      return re;
    }
    if (ArrayBuffer.isView(value)) {
      if (value instanceof DataView) {
        return new DataView(value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength));
      }
      return new value.constructor(value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength));
    }
    if (value instanceof ArrayBuffer) return value.slice(0);
    if (Array.isArray(value)) {
      const arr = [];
      refs.set(value, arr);
      for (let i = 0; i < value.length; i += 1) {
        arr[i] = structuredCloneFallback(value[i], refs);
      }
      return arr;
    }
    if (value instanceof Map) {
      const map = new Map();
      refs.set(value, map);
      value.forEach((v, k) => {
        map.set(structuredCloneFallback(k, refs), structuredCloneFallback(v, refs));
      });
      return map;
    }
    if (value instanceof Set) {
      const set = new Set();
      refs.set(value, set);
      value.forEach((v) => {
        set.add(structuredCloneFallback(v, refs));
      });
      return set;
    }
    const out = {};
    refs.set(value, out);
    Object.keys(value).forEach((k) => {
      out[k] = structuredCloneFallback(value[k], refs);
    });
    return out;
  };
}
(() => {
  'use strict';

  const THEME_KEY = 'qinling_schedule_theme';
  const LANG_KEY = 'qinling_lang';

  const LIGHT_THEMES = [
    'minimalist-light',
    'arctic-frost',
    'warm-paper',
    'slate-daylight',
    'bento-grid',
    'editorial',
  ];

  const DARK_THEMES = [
    'sci-fi-cyan',
    'precision-dark',
    'ocean-slate',
    'nord-dark',
    'industrial-amber',
    'glassmorphism',
    'sci-fi-purple',
    'sci-fi-matrix',
  ];

  const ALL_THEMES = [...DARK_THEMES, ...LIGHT_THEMES];
  const DARK_SET = new Set(DARK_THEMES);

  /** 每套风格的 [背景主色, 强调色] 预览色点，供快选面板与 Ctrl+K 展示 */
  const THEME_SWATCHES = {
    'sci-fi-cyan': ['#040812', '#00E5FF'],
    'precision-dark': ['#0B0F19', '#38BDF8'],
    'ocean-slate': ['#071422', '#38BDF8'],
    'nord-dark': ['#242933', '#88C0D0'],
    'industrial-amber': ['#121110', '#F59E0B'],
    'glassmorphism': ['#0F172A', '#60A5FA'],
    'sci-fi-purple': ['#090614', '#C084FC'],
    'sci-fi-matrix': ['#040D08', '#00E676'],
    'minimalist-light': ['#F4F6F8', '#2563EB'],
    'arctic-frost': ['#F0F6FB', '#0284C7'],
    'warm-paper': ['#F6F2E9', '#15803D'],
    'slate-daylight': ['#EDF1F5', '#1D4ED8'],
    'bento-grid': ['#F5F5F7', '#0071E3'],
    'editorial': ['#FAF9F6', '#9F1239'],
  };

  const THEME_NAMES = {
    'zh-CN': {
      _dark: '暗色 / 控制室风格 (8)',
      _light: '浅色 / 日间工程风格 (6)',
      _polarDay: '☀ 极昼期',
      _polarNight: '☾ 极夜期',
      _polarMix: '◐ 昼夜交替',
      'minimalist-light': '极简明亮',
      'arctic-frost': '极地冰蓝',
      'warm-paper': '护眼暖纸',
      'slate-daylight': '冷灰工程',
      'bento-grid': '便当盒网格',
      'editorial': '编辑杂志',
      'sci-fi-cyan': '科幻 · 电光青',
      'precision-dark': '精密暗黑',
      'ocean-slate': '深海工业蓝',
      'nord-dark': '北欧极夜',
      'industrial-amber': '碳黑琥珀',
      'glassmorphism': '毛玻璃拟态',
      'sci-fi-purple': '科幻 · 赛博紫',
      'sci-fi-matrix': '科幻 · 矩阵绿',
    },
    'en-US': {
      _dark: 'Dark / Control Room (8)',
      _light: 'Light / Daylight (6)',
      _polarDay: '☀ Polar Day',
      _polarNight: '☾ Polar Night',
      _polarMix: '◐ Equinox',
      'minimalist-light': 'Minimalist Light',
      'arctic-frost': 'Arctic Frost',
      'warm-paper': 'Warm Paper',
      'slate-daylight': 'Slate Daylight',
      'bento-grid': 'Bento Grid',
      'editorial': 'Editorial',
      'sci-fi-cyan': 'Sci-Fi Cyan',
      'precision-dark': 'Precision Dark',
      'ocean-slate': 'Ocean Slate',
      'nord-dark': 'Nord Dark',
      'industrial-amber': 'Industrial Amber',
      'glassmorphism': 'Glassmorphism',
      'sci-fi-purple': 'Sci-Fi Purple',
      'sci-fi-matrix': 'Sci-Fi Matrix',
    },
    'ru-RU': {
      _dark: 'Тёмные темы (8)',
      _light: 'Светлые темы (6)',
      _polarDay: '☀ Поляр. день',
      _polarNight: '☾ Поляр. ночь',
      _polarMix: '◐ Смена дня',
      'minimalist-light': 'Светлый минимал',
      'arctic-frost': 'Арктический лёд',
      'warm-paper': 'Тёплая бумага',
      'slate-daylight': 'Холодный сланец',
      'bento-grid': 'Бенто-сетка',
      'editorial': 'Журнальный',
      'sci-fi-cyan': 'Кибер · Циан',
      'precision-dark': 'Тёмный точный',
      'ocean-slate': 'Глубокий океан',
      'nord-dark': 'Полярная ночь',
      'industrial-amber': 'Уголь и янтарь',
      'glassmorphism': 'Стекломорфизм',
      'sci-fi-purple': 'Кибер · Неон',
      'sci-fi-matrix': 'Кибер · Матрица',
    },
  };

  function getLang() {
    return localStorage.getItem(LANG_KEY) || document.documentElement.lang || 'zh-CN';
  }

  function themeLabel(themeId, lang = getLang()) {
    const dict = THEME_NAMES[lang] || THEME_NAMES['zh-CN'];
    return dict[themeId] || THEME_NAMES['zh-CN'][themeId] || themeId;
  }

  function getTheme(defaultTheme = 'sci-fi-cyan') {
    const saved = localStorage.getItem(THEME_KEY) || localStorage.getItem('qinling_theme');
    if (saved && ALL_THEMES.includes(saved)) return saved;
    return ALL_THEMES.includes(defaultTheme) ? defaultTheme : 'sci-fi-cyan';
  }

  function isDark(themeId = getTheme()) {
    return DARK_SET.has(themeId);
  }

  const swatchRegistry = [];

  function syncSwatchUIs() {
    const cur = getTheme();
    const pair = THEME_SWATCHES[cur] || ['#040812', '#00E5FF'];
    swatchRegistry.forEach(({ btn, renderPop }) => {
      const dots = btn.querySelectorAll('i');
      if (dots.length >= 2) {
        dots[0].style.background = pair[0];
        dots[1].style.background = pair[1];
      }
      renderPop();
    });
  }

  function applyTheme(themeId) {
    const next = ALL_THEMES.includes(themeId) ? themeId : 'sci-fi-cyan';
    const scheme = isDark(next) ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    document.documentElement.dataset.colorScheme = scheme;
    try {
      localStorage.setItem(THEME_KEY, next);
      localStorage.setItem('qinling_theme', next);
    } catch (_) {}
    document.querySelectorAll('select[data-theme-picker]').forEach((sel) => {
      if (sel.value !== next) sel.value = next;
    });
    syncSwatchUIs();
    window.dispatchEvent(new CustomEvent('schedule:themechange', { detail: { theme: next, scheme } }));
    return next;
  }

  function populateThemeSelect(selectEl, lang = getLang()) {
    if (!selectEl) return;
    const dict = THEME_NAMES[lang] || THEME_NAMES['zh-CN'];
    const cur = getTheme();
    selectEl.dataset.themePicker = '1';
    selectEl.innerHTML =
      `<optgroup label="${dict._dark}">` +
      DARK_THEMES.map((id) => `<option value="${id}">${dict[id] || id}</option>`).join('') +
      `</optgroup><optgroup label="${dict._light}">` +
      LIGHT_THEMES.map((id) => `<option value="${id}">${dict[id] || id}</option>`).join('') +
      `</optgroup>`;
    selectEl.value = cur;
    if (!selectEl._themeBound) {
      selectEl._themeBound = true;
      selectEl.addEventListener('change', (e) => applyTheme(e.target.value));
    }
    syncSwatchUIs();
  }

  /** 绑定三合一紧凑外观与语言弹层（14 套主题双色网格 + 简体中文/EN/RU 实时切换） */
  function mountThemeSwatchButton(btn, onLangChange) {
    if (!btn || btn._swatchMounted) return;
    btn._swatchMounted = true;
    const pop = document.createElement('div');
    pop.className = 'theme-swatch-pop';
    pop.hidden = true;
    document.body.appendChild(pop);

    const LANGS = [
      { code: 'zh-CN', label: '中文', tag: '中' },
      { code: 'en-US', label: 'EN', tag: 'EN' },
      { code: 'ru-RU', label: 'RU', tag: 'RU' },
    ];

    const syncBtnTag = () => {
      const lang = getLang();
      const tagEl = btn.querySelector('.swatch-lang-tag');
      if (tagEl) {
        const hit = LANGS.find((x) => x.code === lang) || LANGS[0];
        tagEl.textContent = hit.tag;
      }
    };

    const renderPop = () => {
      const lang = getLang();
      const dict = THEME_NAMES[lang] || THEME_NAMES['zh-CN'];
      const cur = getTheme();
      const langLbl = lang === 'en-US' ? 'Language' : lang === 'ru-RU' ? 'Язык' : '界面语言';
      const chip = (id) => {
        const [bg, acc] = THEME_SWATCHES[id] || ['#0B0F19', '#38BDF8'];
        return `<button type="button" class="theme-swatch-chip ${cur === id ? 'active' : ''}" data-pick-theme="${id}">
          <span class="swatch-dot-pair"><i style="background:${bg}"></i><i style="background:${acc}"></i></span>
          <span class="theme-swatch-name">${dict[id] || id}</span>
        </button>`;
      };
      const langBar = LANGS.map(
        (item) => `<button type="button" class="theme-swatch-chip ${lang === item.code ? 'active' : ''}" data-pick-lang="${item.code}" style="justify-content:center">${item.label}</button>`
      ).join('');
      pop.innerHTML =
        `<div class="theme-swatch-sec"><span>${langLbl}</span></div>` +
        `<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin-bottom:6px">${langBar}</div>` +
        `<div class="theme-swatch-sec"><span>${dict._dark}</span></div>` +
        `<div class="theme-swatch-grid">${DARK_THEMES.map(chip).join('')}</div>` +
        `<div class="theme-swatch-sec"><span>${dict._light}</span></div>` +
        `<div class="theme-swatch-grid">${LIGHT_THEMES.map(chip).join('')}</div>`;
      pop.querySelectorAll('[data-pick-lang]').forEach((item) => {
        item.onclick = () => {
          const nextLang = item.dataset.pickLang;
          try { localStorage.setItem('qinling_lang', nextLang); } catch (_) {}
          syncBtnTag();
          pop.hidden = true;
          btn.setAttribute('aria-expanded', 'false');
          if (typeof onLangChange === 'function') onLangChange(nextLang);
          window.dispatchEvent(new CustomEvent('schedule:langchange', { detail: { lang: nextLang } }));
        };
      });
      pop.querySelectorAll('[data-pick-theme]').forEach((item) => {
        item.onclick = () => {
          applyTheme(item.dataset.pickTheme);
          pop.hidden = true;
          btn.setAttribute('aria-expanded', 'false');
        };
      });
    };

    const position = () => {
      const r = btn.getBoundingClientRect();
      pop.style.top = `${Math.min(window.innerHeight - 24, r.bottom + 6)}px`;
      pop.style.right = `${Math.max(8, window.innerWidth - r.right)}px`;
    };

    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = pop.hidden;
      if (willOpen) {
        renderPop();
        position();
        pop.hidden = false;
        btn.setAttribute('aria-expanded', 'true');
      } else {
        pop.hidden = true;
        btn.setAttribute('aria-expanded', 'false');
      }
    });

    document.addEventListener('click', (e) => {
      if (!pop.hidden && !pop.contains(e.target) && !btn.contains(e.target)) {
        pop.hidden = true;
        btn.setAttribute('aria-expanded', 'false');
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !pop.hidden) {
        pop.hidden = true;
        btn.setAttribute('aria-expanded', 'false');
      }
    });
    window.addEventListener('resize', () => {
      if (!pop.hidden) position();
    });

    swatchRegistry.push({ btn, renderPop });
    syncSwatchUIs();
    syncBtnTag();
  }

  /** 南极秦岭站（74°56'S, 163°42'E）极昼 / 极夜状态动态徽标 */
  function updatePolarBadge(el, lang = getLang()) {
    if (!el) return;
    const now = new Date();
    const start = new Date(now.getFullYear(), 0, 0);
    const doy = Math.floor((now - start) / 86400000);
    const decl = -23.44 * Math.cos((2 * Math.PI * (doy + 10)) / 365);
    const dict = THEME_NAMES[lang] || THEME_NAMES['zh-CN'];
    const phase = decl <= -15.1 ? dict._polarDay : decl >= 15.1 ? dict._polarNight : dict._polarMix;
    el.textContent = `74°56'S · ${phase}`;
  }

  /** 动态读取当前 CSS 主题变量，供 Canvas 2D 与 SVG 图表 100% 融合 14 套风格 */
  function readChartPalette() {
    const cs = getComputedStyle(document.documentElement);
    const dark = isDark(document.documentElement.dataset.theme || getTheme());
    const v = (name, fb) => cs.getPropertyValue(name).trim() || fb;
    const bgSolid = v('--bg-surface-solid', dark ? '#111827' : '#FFFFFF');
    const canvas = v('--bg-canvas', dark ? '#0B0F19' : '#F4F6F8');
    const accent = v('--accent', dark ? '#38BDF8' : '#0284C7');
    const ok = v('--ok', dark ? '#34D399' : '#0D9488');
    const warn = v('--warn', dark ? '#FBBF24' : '#D97706');
    const danger = v('--danger', dark ? '#FB7185' : '#DC2626');
    return {
      dark,
      bg: bgSolid,
      canvas,
      accent,
      subtle: v('--bg-subtle', dark ? '#1E293B' : '#E6F0F8'),
      grid: v('--border-color', dark ? 'rgba(255,255,255,0.10)' : '#E2E8F0'),
      axis: v('--text-secondary', dark ? '#94A3B8' : '#4B6A82'),
      text: v('--text-primary', dark ? '#F8FAFC' : '#0F172A'),
      labelBg: dark ? 'rgba(8, 15, 28, 0.93)' : 'rgba(255, 255, 255, 0.96)',
      labelBorder: v('--border-strong', accent),
      labelText: v('--text-primary', dark ? '#F8FAFC' : '#0F172A'),
      crosshair: accent,
      cross: accent,
      wind: accent,
      pv: warn,
      fc: ok,
      ely: dark ? '#67E8F9' : '#0891B2',
      diesel: danger,
      bat: dark ? '#A78BFA' : '#7C3AED',
      bess: dark ? '#A78BFA' : '#7C3AED',
      load: v('--text-primary', dark ? '#F8FAFC' : '#0F172A'),
      ok,
      warn,
      danger,
    };
  }

  /** 共享 SVG 弧形仪表盘（高可读主题联动弧线 + 中央等宽大字） */
  function renderArcGauge(svg, value, { max = 100, unit = '%', label = '', color = null } = {}) {
    if (!svg) return;
    const P = readChartPalette();
    const num = Number(value || 0);
    const pct = Math.max(0, Math.min(1, num / Math.max(1e-6, max)));
    const stroke = color || P.accent;
    const cx = 60, cy = 54, r = 36;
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
            fill="none" stroke="${P.grid}" stroke-width="6.5" stroke-linecap="round"/>
      ${pct > 0.005 ? `<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} A ${r} ${r} 0 ${largeVal} 1 ${vx.toFixed(1)} ${vy.toFixed(1)}"
            fill="none" stroke="${stroke}" stroke-width="6.5" stroke-linecap="round"/>` : ''}
      <text x="${cx}" y="${cy - 1}" text-anchor="middle" fill="${P.text}" font-size="16" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${num.toFixed(1)}${unit}</text>
      <text x="${cx}" y="${cy + 14}" text-anchor="middle" fill="${P.axis}" font-size="11" font-family="Inter,sans-serif">${label}</text>
    `;
  }

  /** 共享 SVG 能源构成环形图（风光氢柴占比 + 右侧精细图例） */
  function renderMixDonut(svg, items, { centerText = '', centerSub = '' } = {}) {
    if (!svg) return;
    const P = readChartPalette();
    const total = items.reduce((a, x) => a + Math.max(0, Number(x.value || 0)), 0);
    svg.setAttribute('viewBox', '0 0 164 78');
    const cx = 36, cy = 41, r = 23, sw = 8.5;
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
      const y = 20 + i * 16;
      return `
        <rect x="74" y="${y - 8}" width="7" height="7" rx="2" fill="${it.color}"/>
        <text x="85" y="${y}" fill="${P.axis}" font-size="11" font-family="Inter,sans-serif">${it.label}</text>
        <text x="162" y="${y}" text-anchor="end" fill="${P.text}" font-size="11" font-weight="600" font-family="JetBrains Mono,Consolas,monospace">${pct.toFixed(0)}%</text>
      `;
    }).join('');

    svg.innerHTML = `
      ${segs}
      <text x="${cx}" y="${cy + 1}" text-anchor="middle" fill="${P.text}" font-size="12" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${centerText}</text>
      <text x="${cx}" y="${cy + 13}" text-anchor="middle" fill="${P.axis}" font-size="10.5" font-family="Inter,sans-serif">${centerSub}</text>
      ${leg}
    `;
  }

  /** SCADA 同款右上角非阻塞 Toast 通知栈 */
  function showToast(message, type = 'info', durationMs = 3000) {
    let host = document.getElementById('sc-toast-host');
    if (!host) {
      host = document.createElement('div');
      host.id = 'sc-toast-host';
      host.className = 'sc-toast-host';
      document.body.appendChild(host);
    }
    const item = document.createElement('div');
    item.className = `sc-toast-item is-${type}`;
    item.textContent = String(message);
    host.appendChild(item);
    requestAnimationFrame(() => item.classList.add('show'));
    setTimeout(() => {
      item.classList.remove('show');
      setTimeout(() => item.remove(), 220);
    }, durationMs);
  }

  /** SCADA 同款全局命令面板 (Ctrl+K) */
  function createCommandPalette(getItems) {
    let dialog = null;
    let input = null;
    let list = null;
    let activeIdx = 0;
    let filtered = [];

    function ensure() {
      if (dialog) return;
      dialog = document.createElement('dialog');
      dialog.id = 'schedule-cmd-palette';
      dialog.className = 'cmd-palette-dialog';
      dialog.innerHTML =
        '<div class="cmd-palette-box">' +
        '<div class="cmd-palette-head">' +
        '<input type="search" id="cmd-input" autocomplete="off" placeholder="Ctrl+K · 搜索风格、大屏、调度操作…" />' +
        '<kbd class="cmd-kbd">ESC</kbd>' +
        '</div>' +
        '<div class="cmd-palette-list" id="cmd-list"></div>' +
        '</div>';
      document.body.appendChild(dialog);
      input = dialog.querySelector('#cmd-input');
      list = dialog.querySelector('#cmd-list');

      dialog.addEventListener('click', (e) => {
        if (e.target === dialog) close();
      });
      input.addEventListener('input', () => {
        activeIdx = 0;
        render();
      });
      input.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          activeIdx = Math.min(Math.max(0, filtered.length - 1), activeIdx + 1);
          render();
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          activeIdx = Math.max(0, activeIdx - 1);
          render();
        } else if (e.key === 'Enter') {
          e.preventDefault();
          const chosen = filtered[activeIdx];
          if (chosen) {
            close();
            chosen.action?.();
          }
        }
      });
    }

    function render() {
      if (!list) return;
      const kw = (input.value || '').trim().toLowerCase();
      const lang = getLang();
      const baseItems = typeof getItems === 'function' ? getItems() : [];
      const themeItems = ALL_THEMES.map((id) => ({
        group: lang === 'en-US' ? 'Theme' : lang === 'ru-RU' ? 'Тема' : '风格',
        title: themeLabel(id, lang),
        sub: id,
        swatch: THEME_SWATCHES[id],
        action: () => applyTheme(id),
      }));
      const all = [...baseItems, ...themeItems];
      filtered = all
        .filter((it) => !kw || `${it.group} ${it.title} ${it.sub || ''}`.toLowerCase().includes(kw))
        .slice(0, 32);

      if (!filtered.length) {
        list.innerHTML = '<div class="cmd-empty">—</div>';
        return;
      }
      if (activeIdx >= filtered.length) activeIdx = 0;
      list.innerHTML = filtered
        .map((it, idx) => {
          const sw = it.swatch
            ? `<span class="cmd-swatch"><i style="background:${it.swatch[0]}"></i><i style="background:${it.swatch[1]}"></i></span>`
            : '';
          return (
            `<button type="button" class="cmd-item ${idx === activeIdx ? 'active' : ''}" data-ci="${idx}">` +
            `<span class="cmd-item-group">${it.group}</span>` +
            `<span>${sw}${it.title}</span>` +
            `<small class="cmd-item-sub">${it.sub || ''}</small>` +
            `</button>`
          );
        })
        .join('');
      list.querySelectorAll('[data-ci]').forEach((btn) => {
        btn.onclick = () => {
          const chosen = filtered[Number(btn.dataset.ci)];
          if (chosen) {
            close();
            chosen.action?.();
          }
        };
      });
    }

    function open() {
      ensure();
      const lang = getLang();
      input.value = '';
      input.placeholder =
        lang === 'en-US'
          ? 'Search screens, MILP actions or 14 themes…'
          : lang === 'ru-RU'
          ? 'Поиск экранов, расчётов MILP и 14 тем…'
          : '搜索大屏、调度操作或 14 套界面风格…';
      activeIdx = 0;
      render();
      if (!dialog.open && typeof dialog.showModal === 'function') dialog.showModal();
      setTimeout(() => input.focus(), 10);
    }

    function close() {
      if (dialog?.open) dialog.close();
    }

    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (dialog?.open) close();
        else open();
      }
    });

    return { open, close };
  }

  /** 通用上下可拖拽水平分隔条引擎（记忆比例 + 双击复位 + 实时触发图表重绘） */
  function initVerticalSplitters(onResize) {
    const STORAGE_PREFIX = 'qinling_vsplit_';
    document.querySelectorAll('.h-resizer').forEach((bar) => {
      if (bar._vsplitBound) return;
      bar._vsplitBound = true;
      const parent = bar.parentElement;
      const topEl = bar.previousElementSibling;
      const botEl = bar.nextElementSibling;
      if (!parent || !topEl || !botEl) return;

      const key = bar.dataset.splitKey || '';
      const defPct = Math.min(80, Math.max(20, Number(bar.dataset.defaultTop) || 56));
      bar.title = '拖拽调整上下高度 · 双击恢复默认';

      const applyRatio = (pct, persist = false) => {
        const clamped = Math.min(82, Math.max(18, pct));
        topEl.style.flex = `0 0 calc(${clamped.toFixed(2)}% - 4px)`;
        topEl.style.minHeight = '90px';
        botEl.style.flex = '1 1 0';
        botEl.style.minHeight = '90px';
        if (persist && key) {
          try { localStorage.setItem(STORAGE_PREFIX + key, clamped.toFixed(2)); } catch (_) {}
        }
        if (typeof onResize === 'function') requestAnimationFrame(onResize);
      };

      const saved = key ? Number(localStorage.getItem(STORAGE_PREFIX + key)) : NaN;
      applyRatio(Number.isFinite(saved) && saved >= 18 && saved <= 82 ? saved : defPct, false);

      let dragging = false;
      bar.addEventListener('pointerdown', (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        dragging = true;
        bar.classList.add('is-dragging');
        document.body.classList.add('is-resizing-v');
        bar.setPointerCapture?.(e.pointerId);
      });

      const onMove = (e) => {
        if (!dragging) return;
        const rect = parent.getBoundingClientRect();
        if (rect.height < 120) return;
        const topOffset = topEl.getBoundingClientRect().top - rect.top;
        const usableH = Math.max(120, rect.height - topOffset);
        const relY = e.clientY - (rect.top + topOffset);
        applyRatio((relY / usableH) * 100, true);
      };

      const onUp = () => {
        if (!dragging) return;
        dragging = false;
        bar.classList.remove('is-dragging');
        document.body.classList.remove('is-resizing-v');
        if (typeof onResize === 'function') requestAnimationFrame(onResize);
      };

      bar.addEventListener('pointermove', onMove);
      bar.addEventListener('pointerup', onUp);
      bar.addEventListener('pointercancel', onUp);
      bar.addEventListener('dblclick', () => applyRatio(defPct, true));
    });
  }

  /** 模块工作台（周前 / 日前 / 日内 12 子页）三语词典（zh-CN / en-US / ru-RU） */
  const MOD_I18N = {
    'zh-CN': {
      'rail.title': '计算模式',
      'rail.new': '+ 新增',
      'rail.empty': '暂无模式',
      'rail.idle': '尚未运行',
      'btn.save': '保存配置',
      'btn.save_input': '保存输入数据',
      'btn.run_one': '启动当前模式 MILP',
      'btn.run_all': '批量求解全部模式',
      'btn.rerun': '重算当前模式',
      'btn.csv': '导出 CSV',
      'btn.png': '保存图 PNG',
      'btn.refresh': '刷新',
      'btn.pause': '暂停自动',
      'btn.resume': '恢复自动',
      'btn.publish': '发布当前模式',
      'btn.rollback': '版本回退',
      'btn.reset_rt': '重置本模式初态',
      'btn.sync_model': '同步电网模型',
      'btn.sync_fc': '同步预测库',
      'out.single': '单模式输出结果',
      'out.compare': '多模式对比与评价',
      'out.power': '电功率与储能 SOC',
      'out.hydrogen': '氢能运行曲线',
      'out.parent_ref': '叠加上级衔接参考',
      'out.eval_single': '运行评价',
      'out.eval_compare': '综合评价',
      'out.detail': '调度明细',
      'out.cmp_table': '多计算模式横向评价',
      'out.chart_line': '时序曲线',
      'out.chart_bar': '柱状总览',
      'out.auto_base': '自动基准',
      'out.base_prefix': '基准: ',
      'out.all_week': '全周',
      'kpi.load_flex': '负荷 / 柔性',
      'kpi.ren_kwh': '新能源电量',
      'kpi.pen_util': '渗透 / 消纳',
      'kpi.diesel': '柴发 / 柴油',
      'kpi.curt_zero': '弃电 / 零柴',
      'kpi.cost': '运行成本',
      'kpi.best_diesel': '最优节油模式',
      'kpi.min_diesel': '最低柴油消耗',
      'kpi.save_vs_base': '相对基准节油',
      'kpi.best_ren': '最高消纳模式',
      'kpi.min_cost': '最低运行成本',
      'kpi.baseline': '对比基准',
      'col.step': '步长',
      'col.load': '总负荷',
      'col.flex': '柔性',
      'col.wind': '风电',
      'col.pv': '光伏',
      'col.ren': '新能源',
      'col.dg': '柴发',
      'col.bess': '储能',
      'col.ely': '制氢',
      'col.h2_prod': '产氢',
      'col.fc': '氢电',
      'col.h2_cons': '用氢',
      'col.h2_lvl': '储氢(kg)',
      'col.curt': '弃电',
      'col.fuel': '油耗(L/h)',
      'col.mode': '计算模式',
      'col.status': '状态',
      'col.coord': '衔接',
      'col.elapsed': '耗时(s)',
      'dirty.title': '存在未保存修改',
      'dirty.body': '当前模式有尚未保存的曲线或参数修改，确认放弃更改并继续？',
      'dirty.save_ok': '已保存当前修改',
      'valid.err': '存在非法参数（已红框标出），请修正后再保存',
      'toast.busy': '当前模式正在求解中，请等待完成',
      'toast.batch_started': '已启动后台异步批量求解，可实时观察进度',
      'toast.csv_done': '已导出 CSV 调度明细',
      'toast.png_done': '已保存高清 PNG 图表',
    },
    'en-US': {
      'rail.title': 'Modes',
      'rail.new': '+ New',
      'rail.empty': 'No modes',
      'rail.idle': 'Not run',
      'btn.save': 'Save Config',
      'btn.save_input': 'Save Inputs',
      'btn.run_one': 'Run MILP',
      'btn.run_all': 'Batch Run All',
      'btn.rerun': 'Re-solve',
      'btn.csv': 'Export CSV',
      'btn.png': 'Save PNG',
      'btn.refresh': 'Refresh',
      'btn.pause': 'Pause Auto',
      'btn.resume': 'Resume Auto',
      'btn.publish': 'Publish Mode',
      'btn.rollback': 'Rollback',
      'btn.reset_rt': 'Reset State',
      'btn.sync_model': 'Sync Grid DB',
      'btn.sync_fc': 'Sync Forecast',
      'out.single': 'Single Output',
      'out.compare': 'Compare & Eval',
      'out.power': 'Power & SOC',
      'out.hydrogen': 'Hydrogen',
      'out.parent_ref': 'Parent Ref',
      'out.eval_single': 'Evaluation',
      'out.eval_compare': 'Summary',
      'out.detail': 'Dispatch Table',
      'out.cmp_table': 'Multi-Mode Evaluation',
      'out.chart_line': 'Curves',
      'out.chart_bar': 'Bar Overview',
      'out.auto_base': 'Auto Base',
      'out.base_prefix': 'Base: ',
      'out.all_week': 'All 7d',
      'kpi.load_flex': 'Load / Flex',
      'kpi.ren_kwh': 'Renewable',
      'kpi.pen_util': 'Pen / Util',
      'kpi.diesel': 'DG / Diesel',
      'kpi.curt_zero': 'Curt / 0-DG',
      'kpi.cost': 'Op. Cost',
      'kpi.best_diesel': 'Lowest Diesel',
      'kpi.min_diesel': 'Min Diesel',
      'kpi.save_vs_base': 'Diesel Saved',
      'kpi.best_ren': 'Best Utilization',
      'kpi.min_cost': 'Lowest Cost',
      'kpi.baseline': 'Baseline',
      'col.step': 'Step',
      'col.load': 'Load',
      'col.flex': 'Flex',
      'col.wind': 'Wind',
      'col.pv': 'PV',
      'col.ren': 'Ren.',
      'col.dg': 'DG',
      'col.bess': 'BESS',
      'col.ely': 'ELY',
      'col.h2_prod': 'H2+',
      'col.fc': 'FC',
      'col.h2_cons': 'H2-',
      'col.h2_lvl': 'H2(kg)',
      'col.curt': 'Curt.',
      'col.fuel': 'Fuel',
      'col.mode': 'Mode',
      'col.status': 'Status',
      'col.coord': 'Link',
      'col.elapsed': 'Time(s)',
      'dirty.title': 'Unsaved Changes',
      'dirty.body': 'Current mode has unsaved edits. Discard changes and continue?',
      'dirty.save_ok': 'Saved',
      'valid.err': 'Invalid parameter values highlighted in red',
      'toast.busy': 'Solver is already running for this mode',
      'toast.batch_started': 'Async batch solve started; live progress updating',
      'toast.csv_done': 'CSV exported',
      'toast.png_done': 'PNG saved',
    },
    'ru-RU': {
      'rail.title': 'Режимы',
      'rail.new': '+ Новый',
      'rail.empty': 'Нет режимов',
      'rail.idle': 'Не запускался',
      'btn.save': 'Сохранить',
      'btn.save_input': 'Сохранить ввод',
      'btn.run_one': 'Запуск MILP',
      'btn.run_all': 'Пакетный расчёт',
      'btn.rerun': 'Пересчитать',
      'btn.csv': 'Экспорт CSV',
      'btn.png': 'График PNG',
      'btn.refresh': 'Обновить',
      'btn.pause': 'Пауза авто',
      'btn.resume': 'Возобновить',
      'btn.publish': 'Опубликовать',
      'btn.rollback': 'Откат',
      'btn.reset_rt': 'Сброс сост.',
      'btn.sync_model': 'Синхр. модель',
      'btn.sync_fc': 'Синхр. прогноз',
      'out.single': 'Результат режима',
      'out.compare': 'Сравнение и оценка',
      'out.power': 'Мощность и SOC',
      'out.hydrogen': 'Водород',
      'out.parent_ref': 'Ориентир уровня',
      'out.eval_single': 'Оценка',
      'out.eval_compare': 'Сводка',
      'out.detail': 'Таблица диспетчеризации',
      'out.cmp_table': 'Сравнение режимов',
      'out.chart_line': 'Графики',
      'out.chart_bar': 'Столбцы',
      'out.auto_base': 'Авто база',
      'out.base_prefix': 'База: ',
      'out.all_week': '7 дн.',
      'kpi.load_flex': 'Нагр. / Гибк.',
      'kpi.ren_kwh': 'ВИЭ энергия',
      'kpi.pen_util': 'Доля / Исп.',
      'kpi.diesel': 'ДГУ / Дизель',
      'kpi.curt_zero': 'Сброс / 0-ДГУ',
      'kpi.cost': 'Затраты',
      'kpi.best_diesel': 'Мин. дизель',
      'kpi.min_diesel': 'Расход дизеля',
      'kpi.save_vs_base': 'Экономия',
      'kpi.best_ren': 'Макс. ВИЭ',
      'kpi.min_cost': 'Мин. затраты',
      'kpi.baseline': 'Базовый режим',
      'col.step': 'Шаг',
      'col.load': 'Нагр.',
      'col.flex': 'Гибк.',
      'col.wind': 'Ветер',
      'col.pv': 'СЭС',
      'col.ren': 'ВИЭ',
      'col.dg': 'ДГУ',
      'col.bess': 'АКБ',
      'col.ely': 'ЭЛЗ',
      'col.h2_prod': 'H2+',
      'col.fc': 'ТЭ',
      'col.h2_cons': 'H2-',
      'col.h2_lvl': 'H2(кг)',
      'col.curt': 'Сброс',
      'col.fuel': 'Топл.',
      'col.mode': 'Режим',
      'col.status': 'Статус',
      'col.coord': 'Связь',
      'col.elapsed': 'Время(с)',
      'dirty.title': 'Несохранённые правки',
      'dirty.body': 'Есть несохранённые изменения. Отменить их и продолжить?',
      'dirty.save_ok': 'Сохранено',
      'valid.err': 'Исправьте некорректные значения (красная рамка)',
      'toast.busy': 'Расчёт уже выполняется',
      'toast.batch_started': 'Запущен асинхронный пакетный расчёт',
      'toast.csv_done': 'CSV сохранён',
      'toast.png_done': 'PNG сохранён',
    },
  };

  function mt(key, lang = getLang()) {
    const dict = MOD_I18N[lang] || MOD_I18N['zh-CN'];
    return dict[key] ?? MOD_I18N['zh-CN'][key] ?? key;
  }

  // 初始化即应用持久化主题，避免首帧闪烁
  applyTheme(getTheme('sci-fi-cyan'));

  window.ScheduleTheme = {
    ALL_THEMES,
    LIGHT_THEMES,
    DARK_THEMES,
    THEME_SWATCHES,
    getTheme,
    isDark,
    applyTheme,
    themeLabel,
    mt,
    populateThemeSelect,
    mountThemeSwatchButton,
    updatePolarBadge,
    readChartPalette,
    renderArcGauge,
    renderMixDonut,
    showToast,
    createCommandPalette,
    initVerticalSplitters,
  };
})();
