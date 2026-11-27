/* 南极秦岭站微电网调度平台 · 统一 14 套多风格主题引擎、动态调色板、非阻塞 Toast 与 Ctrl+K 命令面板 */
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

  const THEME_NAMES = {
    'zh-CN': {
      _dark: '暗色 / 控制室风格',
      _light: '浅色 / 日间风格',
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
      _dark: 'Dark / Control Room',
      _light: 'Light / Daylight',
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
      _dark: 'Тёмные темы',
      _light: 'Светлые темы',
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

  function applyTheme(themeId) {
    const next = ALL_THEMES.includes(themeId) ? themeId : 'sci-fi-cyan';
    const scheme = isDark(next) ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    document.documentElement.dataset.colorScheme = scheme;
    localStorage.setItem(THEME_KEY, next);
    localStorage.setItem('qinling_theme', next);
    document.querySelectorAll('select[data-theme-picker]').forEach((sel) => {
      if (sel.value !== next) sel.value = next;
    });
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
    };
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
        .map(
          (it, idx) =>
            `<button type="button" class="cmd-item ${idx === activeIdx ? 'active' : ''}" data-ci="${idx}">` +
            `<span class="cmd-item-group">${it.group}</span>` +
            `<span>${it.title}</span>` +
            `<small class="cmd-item-sub">${it.sub || ''}</small>` +
            `</button>`
        )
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

  // 初始化即应用持久化主题，避免首帧闪烁
  applyTheme(getTheme('sci-fi-cyan'));

  window.ScheduleTheme = {
    ALL_THEMES,
    LIGHT_THEMES,
    DARK_THEMES,
    getTheme,
    isDark,
    applyTheme,
    themeLabel,
    populateThemeSelect,
    readChartPalette,
    showToast,
    createCommandPalette,
  };
})();
