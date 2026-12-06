/* 周前 / 日前 / 日内 独立模块子页面公共引擎
 * 支持：多计算模式隔离、风光荷拖拽曲线编辑、柴发油耗曲线/储能/氢能全参数编辑、
 * 周前→日前→日内三层严格衔接、电氢全曲线双轴输出、SSE 实时计算过程日志流
 */
/** 兼容旧版内网浏览器（Chrome/Edge < 98）的 structuredClone 兜底（支持 Date/RegExp/Map/Set/Array/TypedArray/PlainObject 与循环引用）。 */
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

  const H2_LHV = 33.33; // 氢气低位热值 (kWh/kg)

  const MODULE_META = {
    weekly: { title: '周前调度', en: 'Weekly Plan', ru: 'Недельный', steps: 168, interval: 60, parent: null },
    daily: { title: '日前调度', en: 'Day-Ahead', ru: 'Суточный', steps: 96, interval: 15, parent: 'weekly' },
    intraday: { title: '日内滚动', en: 'Intraday Rolling', ru: 'Скользящий', steps: 16, interval: 15, parent: 'daily' },
  };

  const SUBPAGES = [
    { id: 'input', zh: '输入数据', en: 'Input Data', ru: 'Входные данные' },
    { id: 'run', zh: '算法与安全', en: 'Solver & Security', ru: 'Алгоритм и защита' },
    { id: 'output', zh: '输出结果', en: 'Outputs & Compare', ru: 'Результаты' },
    { id: 'logs', zh: '控制与日志', en: 'Control & Logs', ru: 'Управл. и журнал' },
  ];

  const COMPARE_METRICS = [
    { key: 'load_kw', label: '负荷功率 (kW)', unit: 'kW' },
    { key: 'flexible_load_kw', label: '柔性负荷功率 (kW)', unit: 'kW' },
    { key: 'wind_kw', label: '风电功率 (kW)', unit: 'kW' },
    { key: 'pv_kw', label: '光伏功率 (kW)', unit: 'kW' },
    { key: 'renewable_kw', label: '新能源功率 (kW)', unit: 'kW' },
    { key: 'curtailment_kw', label: '新能源弃电 (kW)', unit: 'kW' },
    { key: 'diesel_kw', label: '柴发功率 (kW)', unit: 'kW' },
    { key: 'battery_net_kw', label: '储能功率 (kW)', unit: 'kW' },
    { key: 'soc_pct', label: '储能 SOC (%)', unit: '%' },
    { key: 'electrolyzer_kw', label: '电解制氢用电 (kW)', unit: 'kW' },
    { key: 'h2_prod_kg_h', label: '产氢曲线 (kg/h)', unit: 'kg/h' },
    { key: 'fuel_cell_kw', label: '燃料电池发电 (kW)', unit: 'kW' },
    { key: 'h2_cons_kg_h', label: '用氢曲线 (kg/h)', unit: 'kg/h' },
    { key: 'h2_kg', label: '储氢罐氢储量 (kg)', unit: 'kg' },
    { key: 'cumulative_liters', label: '累计柴油消耗 (L)', unit: 'L' },
  ];

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];

  const modName = document.body.dataset.module || 'weekly';
  const rawPage = document.body.dataset.page || 'input';
  const pageName = rawPage === 'security' ? 'run' : rawPage;
  const meta = MODULE_META[modName] || MODULE_META.weekly;
  const rawParams = new URLSearchParams(window.location.search);
  const isEmbed = rawParams.get('embed') === '1' || window.self !== window.top;
  if (!isEmbed && rawParams.get('standalone') !== '1') {
    rawParams.delete('embed');
    const qs = rawParams.toString();
    window.location.replace(`/#mod:${modName}/${pageName}${qs ? `?${qs}` : ''}`);
    return;
  }
  if (isEmbed) document.body.classList.add('is-embed');

  function subUrl(mod, sub, extra = '') {
    const qs = new URLSearchParams(extra);
    if (st.modeId && mod === modName && !qs.has('mode')) qs.set('mode', st.modeId);
    if (isEmbed) qs.set('embed', '1');
    const qStr = qs.toString();
    return `/${mod}/${sub}${qStr ? `?${qStr}` : ''}`;
  }

  function notifyParent(type, payload = {}) {
    if (isEmbed && window.parent && window.parent !== window) {
      try { window.parent.postMessage({ type, ...payload }, '*'); } catch (_) { /* ignore */ }
    }
  }

  const st = {
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    modes: [],
    parentModes: [],
    modeId: new URLSearchParams(window.location.search).get('mode') || localStorage.getItem(`qinling_mode_${modName}`) || '',
    currentMode: null,
    latestRun: null,
    activeSeries: 'demand_kw',
    brushRadius: 2,
    undoStack: [],
    inputSubTab: 'forecast',
    runSideTab: 'runtime',
    selectedDgIdx: 0,
    outputView: 'single',
    outputChartTab: 'power',
    showParentRef: true,
    compareMetric: 'diesel_kw',
    compareChartMode: 'line', // 'line' | 'bar'
    compareSelected: [],
    compareBaseline: '',
    compareData: null,
    weeklyZoom: 'all', // 'all' | 'd12' | 'd34' | 'd57'
    dirty: false,
    outPage: 0,
    pageSize: 20,
    logModeFilter: '',
    logLevelFilter: '',
    logRunFilter: '',
    logKeyword: '',
    autoScrollLog: true,
    liveLogs: [],
    lastLogId: 0,
    sseSource: null,
    activeJobId: null,
  };

  let activeRedraw = null;
  let solveTimerHandle = null;
  let solveStartMs = 0;

  function tr(key) {
    return window.ScheduleTheme?.mt?.(key, st.lang) || key;
  }

  function labelOf(obj) {
    if (st.lang === 'en-US') return obj.en;
    if (st.lang === 'ru-RU') return obj.ru;
    return obj.zh || obj.title;
  }

  function markDirty(flag = true) {
    st.dirty = Boolean(flag);
    const saveBtn = $('#btn-save-input') || $('#btn-save-algo');
    if (saveBtn) {
      let dot = saveBtn.querySelector('.dirty-dot');
      if (st.dirty && !dot) {
        dot = document.createElement('span');
        dot.className = 'dirty-dot';
        saveBtn.appendChild(dot);
      } else if (!st.dirty && dot) {
        dot.remove();
      }
    }
  }

  function confirmDiscardIfDirty(onProceed) {
    if (!st.dirty) {
      onProceed();
      return;
    }
    showModal({
      title: tr('dirty.title'),
      danger: true,
      bodyHtml: `<div>${escHtml(tr('dirty.body'))}</div>`,
      onOk: () => {
        markDirty(false);
        onProceed();
      },
    });
  }

  async function withBusy(btn, fn) {
    if (!btn) return fn();
    if (btn.classList.contains('is-busy')) {
      toast(tr('toast.busy'), 'warn');
      return;
    }
    btn.classList.add('is-busy');
    btn.disabled = true;
    try {
      return await fn();
    } finally {
      btn.classList.remove('is-busy');
      btn.disabled = false;
    }
  }

  function setSolveProgress(pct, active = true) {
    const track = $('#solve-progress-track');
    const bar = $('#solve-progress-bar');
    if (!track || !bar) return;
    track.classList.toggle('is-active', active);
    bar.style.width = `${Math.max(0, Math.min(100, pct))}%`;
    if (active && !solveTimerHandle) {
      solveStartMs = Date.now();
      solveTimerHandle = setInterval(() => {
        const el = $('#solve-elapsed-pill');
        if (!el) return;
        const sec = Math.floor((Date.now() - solveStartMs) / 1000);
        const mm = String(Math.floor(sec / 60)).padStart(2, '0');
        const ss = String(sec % 60).padStart(2, '0');
        el.textContent = `${mm}:${ss}`;
        el.hidden = false;
      }, 500);
    } else if (!active && solveTimerHandle) {
      clearInterval(solveTimerHandle);
      solveTimerHandle = null;
      const el = $('#solve-elapsed-pill');
      if (el) el.hidden = true;
    }
  }

  function progressFromLogMessage(msg) {
    const m = /\[(\d+)\/(\d+)\]/.exec(String(msg || ''));
    if (m) return Math.round((Number(m[1]) / Math.max(1, Number(m[2]))) * 100);
    const bm = /\[批量\s*(\d+)\/(\d+)\]/.exec(String(msg || ''));
    if (bm) return Math.max(8, Math.round(((Number(bm[1]) - 0.5) / Math.max(1, Number(bm[2]))) * 100));
    return null;
  }

  // 全局唯一防抖 resize 监听器（彻底消除切模式/重渲染导致的监听器重复叠加与内存泄露）
  let resizeRaf = 0;
  window.addEventListener('resize', () => {
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = 0;
      if (typeof activeRedraw === 'function') activeRedraw();
    });
  });

  // 表单页快捷键：Ctrl+S 保存当前配置，Ctrl+Enter 触发当前页求解
  document.addEventListener('keydown', (e) => {
    if (!(e.ctrlKey || e.metaKey)) return;
    const key = e.key.toLowerCase();
    if (key === 's') {
      const saveBtn = $('#btn-save-input') || $('#btn-save-algo');
      if (saveBtn) {
        e.preventDefault();
        saveBtn.click();
      }
    } else if (e.key === 'Enter') {
      const runBtn = $('#btn-run-one') || $('#btn-out-run') || $('#btn-log-run');
      if (runBtn) {
        e.preventDefault();
        runBtn.click();
      }
    }
  });

  function pal() { return window.ScheduleTheme.readChartPalette(); }
  function toast(msg, type = 'info') { window.ScheduleTheme?.showToast(msg, type); }
  function escHtml(v) {
    return String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  function fmtTime(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso).slice(11, 19);
    return d.toTimeString().slice(0, 8);
  }

  async function api(url, opts = {}) {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
    const b = await r.json();
    if (!r.ok) throw new Error(b.detail || `HTTP ${r.status}`);
    return b;
  }

  function closeLogStream() {
    if (st.sseSource) {
      try { st.sseSource.close(); } catch (_) { /* ignore */ }
      st.sseSource = null;
    }
  }
  window.addEventListener('beforeunload', closeLogStream);
  window.addEventListener('pagehide', closeLogStream);

  function openLogStream(onEntry, modeFilter = '') {
    closeLogStream();
    const qs = new URLSearchParams();
    if (modeFilter) qs.set('mode_id', modeFilter);
    if (st.lastLogId > 0) qs.set('after_id', String(st.lastLogId));
    const url = `/api/modules/${modName}/logs/stream${qs.toString() ? `?${qs}` : ''}`;
    const es = new EventSource(url);
    st.sseSource = es;
    es.onmessage = (ev) => {
      try {
        const entry = JSON.parse(ev.data);
        if (entry && entry.id) st.lastLogId = Math.max(st.lastLogId, Number(entry.id));
        onEntry(entry);
      } catch (_) { /* ignore */ }
    };
    es.onerror = () => {
      const pill = $('#live-conn-pill');
      if (pill) {
        pill.classList.add('is-paused');
        pill.innerHTML = '<i class="live-dot"></i>重连中…';
      }
    };
    es.addEventListener('connected', () => {
      const pill = $('#live-conn-pill');
      if (pill) {
        pill.classList.remove('is-paused');
        pill.innerHTML = '<i class="live-dot"></i>LIVE SSE';
      }
    });
    return es;
  }

  function buildShell() {
    const app = $('#mod-app');
    const modLinks = Object.entries(MODULE_META)
      .map(([id, info]) => `<a class="mod-sw ${id === modName ? 'active' : ''}" href="${subUrl(id, pageName)}">${labelOf(info)}</a>`)
      .join('');
    const subLinks = SUBPAGES.map(
      (sp) => `<a class="sub-tab ${sp.id === pageName ? 'active' : ''}" data-sub="${sp.id}" href="${subUrl(modName, sp.id)}">${labelOf(sp)}</a>`
    ).join('');

    const topbarHtml = isEmbed
      ? ''
      : `<header class="mod-topbar">
          <div class="mod-left">
            <a href="/" class="btn btn-xs">‹ 门户</a>
            <div class="mod-switcher">${modLinks}</div>
            <span class="mono-dim">${meta.steps} × ${meta.interval}m</span>
          </div>
          <div class="mod-right">
            <button id="btn-theme-swatch" class="btn btn-xs btn-swatch" type="button" aria-expanded="false" title="主题风格与语言">
              <span class="swatch-dot-pair"><i></i><i></i></span>
              <span class="swatch-lang-tag">中</span>
            </button>
            <button id="btn-cmd" class="btn btn-xs" title="Ctrl+K">⌘K</button>
          </div>
        </header>`;

    const embedHead = isEmbed
      ? `<div class="embed-mod-tag"><strong>${labelOf(meta)}</strong><span class="mono-dim">${meta.steps}×${meta.interval}m</span></div>`
      : '';

    app.innerHTML = `
      ${topbarHtml}

      <div class="mod-subbar">
        <div class="inline-tools" style="height:100%">
          <button id="btn-toggle-mode-rail" class="btn btn-xs" type="button" title="展开/收起计算模式栏">☰ 模式</button>
          ${embedHead}
          <nav class="sub-nav">${subLinks}</nav>
        </div>
        <div class="inline-tools">
          <span id="active-mode-badge" class="pill pill-info" title="当前计算模式">—</span>
        </div>
      </div>

      <div class="mod-workspace" id="mod-workspace">
        <aside class="mode-rail" id="mode-rail" aria-label="计算模式列表">
          <div class="mode-rail-head">
            <div class="inline-tools">
              <h2>计算模式</h2>
              <span id="mode-rail-count" class="mono-dim">0</span>
            </div>
            <button id="btn-new-mode" class="btn btn-primary btn-xs" type="button" title="新增计算模式">+ 新增</button>
          </div>
          <div class="mode-list" id="mode-list"></div>
          <div class="mode-rail-resizer" id="mode-rail-resizer" title="拖拽调整宽度（双击恢复默认）" aria-hidden="true"></div>
        </aside>
        <main class="mod-main" id="mod-main"></main>
      </div>

      <div id="modal-root" class="modal-backdrop" hidden>
        <div class="modal-box" id="modal-box" role="dialog" aria-modal="true">
          <div class="modal-head"><h3 id="modal-title">—</h3></div>
          <div class="modal-body" id="modal-body"></div>
          <div class="modal-foot">
            <button id="modal-cancel" class="btn btn-xs">取消</button>
            <button id="modal-ok" class="btn btn-primary btn-xs">确认</button>
          </div>
        </div>
      </div>
    `;

    if (!isEmbed) {
      window.ScheduleTheme?.mountThemeSwatchButton($('#btn-theme-swatch'), (nextLang) => {
        st.lang = nextLang;
        localStorage.setItem('qinling_lang', st.lang);
        window.location.reload();
      });
      const cmd = window.ScheduleTheme?.createCommandPalette(() => [
        { group: '门户', title: '返回秦岭站主门户', sub: '/', action: () => (window.location.href = '/') },
        ...['weekly', 'daily', 'intraday'].map((m) => ({
          group: '模块', title: MODULE_META[m].title, sub: `/${m}/${pageName}`, action: () => (window.location.href = subUrl(m, pageName)),
        })),
        ...SUBPAGES.map((sp) => ({
          group: '子页', title: `${meta.title} · ${sp.zh}`, sub: `/${modName}/${sp.id}`, action: () => (window.location.href = subUrl(modName, sp.id)),
        })),
      ]);
      $('#btn-cmd').onclick = () => cmd?.open();
    } else {
      notifyParent('schedule:subpage', { module: modName, subpage: pageName });
      window.addEventListener('message', (ev) => {
        const msg = ev.data;
        if (!msg || typeof msg !== 'object') return;
        if (msg.type === 'schedule:theme' && msg.theme) {
          window.ScheduleTheme?.applyTheme(msg.theme);
          if (st.currentMode) renderPage();
        } else if (msg.type === 'schedule:lang' && msg.lang) {
          st.lang = msg.lang;
          localStorage.setItem('qinling_lang', st.lang);
          window.location.reload();
        } else if (msg.type === 'schedule:refresh') {
          loadModes(st.modeId).catch(() => {});
        } else if (msg.type === 'schedule:hide') {
          closeLogStream();
        } else if (msg.type === 'schedule:show') {
          if ((pageName === 'run' || pageName === 'logs') && !st.sseSource && st.currentMode) {
            renderPage();
          }
        }
      });
    }

    window.addEventListener('schedule:themechange', () => {
      if (st.currentMode) renderPage();
    });

    const railCollapsed = localStorage.getItem('qinling_mode_rail_collapsed') === '1';
    const ws = $('#mod-workspace');
    const DEFAULT_RAIL_W = 208;
    const savedW = Number(localStorage.getItem('qinling_mode_rail_w')) || DEFAULT_RAIL_W;
    if (ws) {
      ws.style.setProperty('--mode-rail-w', `${Math.min(340, Math.max(168, savedW))}px`);
      ws.classList.toggle('rail-collapsed', railCollapsed);
    }
    $('#btn-toggle-mode-rail').onclick = () => {
      if (!ws) return;
      const next = !ws.classList.contains('rail-collapsed');
      ws.classList.toggle('rail-collapsed', next);
      localStorage.setItem('qinling_mode_rail_collapsed', next ? '1' : '0');
      requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
    };

    // ⑤ 计算模式左栏拖拽调整宽度（Pointer Events + 双击复位 + 持久化）
    const railResizer = $('#mode-rail-resizer');
    const railEl = $('#mode-rail');
    if (railResizer && railEl && ws) {
      railResizer.addEventListener('pointerdown', (e) => {
        if (ws.classList.contains('rail-collapsed')) return;
        e.preventDefault();
        railResizer.setPointerCapture?.(e.pointerId);
        railResizer.classList.add('is-dragging');
        document.body.classList.add('is-resizing-col');
        const startX = e.clientX;
        const startW = railEl.getBoundingClientRect().width || DEFAULT_RAIL_W;
        let lastW = startW;
        const onMove = (ev) => {
          lastW = Math.min(340, Math.max(168, Math.round(startW + (ev.clientX - startX))));
          ws.style.setProperty('--mode-rail-w', `${lastW}px`);
        };
        const onUp = () => {
          railResizer.classList.remove('is-dragging');
          document.body.classList.remove('is-resizing-col');
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          localStorage.setItem('qinling_mode_rail_w', String(lastW));
          requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
        };
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
      });
      railResizer.addEventListener('dblclick', () => {
        ws.style.setProperty('--mode-rail-w', `${DEFAULT_RAIL_W}px`);
        localStorage.setItem('qinling_mode_rail_w', String(DEFAULT_RAIL_W));
        requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
      });
    }
    $('#btn-new-mode').onclick = () => openNewModeDialog();
  }

  function showModal({ title, bodyHtml, danger = false, onOk }) {
    const root = $('#modal-root'), box = $('#modal-box'), okBtn = $('#modal-ok');
    box.classList.toggle('is-danger', danger);
    okBtn.className = danger ? 'btn btn-danger btn-xs' : 'btn btn-primary btn-xs';
    $('#modal-title').textContent = title;
    $('#modal-body').innerHTML = bodyHtml;
    root.hidden = false;
    $('#modal-cancel').focus();
    const close = () => { root.hidden = true; $('#modal-cancel').onclick = null; okBtn.onclick = null; };
    $('#modal-cancel').onclick = close;
    okBtn.onclick = async () => {
      try {
        await onOk();
        close();
      } catch (e) {
        toast(e.message, 'danger');
      }
    };
  }

  function openNewModeDialog(cloneSourceId = null) {
    const baseId = cloneSourceId || st.modeId;
    const baseMode = st.modes.find((m) => m.mode_id === baseId);
    const isCopy = Boolean(cloneSourceId);
    const opts = st.modes.map((m) => `<option value="${m.mode_id}" ${m.mode_id === baseId ? 'selected' : ''}>${escHtml(m.name)} (${m.mode_id})</option>`).join('');
    const defId = isCopy ? `${baseId.slice(0, 18)}_copy_${Date.now().toString().slice(-3)}` : `custom_${Date.now().toString().slice(-4)}`;
    const defName = isCopy && baseMode ? `${baseMode.name} - 副本` : '自定义模式';
    showModal({
      title: isCopy ? `复制计算模式 · ${baseMode ? baseMode.name : baseId}` : `新增 ${meta.title} 独立计算模式`,
      bodyHtml: `
        <label>模式名称<input id="nm-name" type="text" placeholder="自定义策略" value="${escHtml(defName)}"></label>
        <label>模式 ID<input id="nm-id" type="text" placeholder="custom_mode_1" value="${escHtml(defId)}"></label>
        <label>说明<input id="nm-desc" type="text" placeholder="独享模型、输入曲线与算法参数" value="${escHtml(isCopy && baseMode ? (baseMode.description || '') : '')}"></label>
        <label>复制来源模式<select id="nm-clone">${opts}</select></label>
      `,
      onOk: async () => {
        const mode_id = $('#nm-id').value.trim();
        const name = $('#nm-name').value.trim();
        const description = $('#nm-desc').value.trim();
        const clone_from_mode_id = $('#nm-clone').value;
        if (!mode_id || !name) throw new Error('模式 ID 和名称不能为空');
        const created = await api(`/api/modules/${modName}/modes`, {
          method: 'POST',
          body: JSON.stringify({ mode_id, name, description, clone_from_mode_id }),
        });
        await loadModes(created.mode_id);
        toast(isCopy ? `已复制生成 [${created.name}]` : `已新增独立模式 [${created.name}]`, 'ok');
      },
    });
    setTimeout(() => $('#nm-name')?.select(), 20);
  }

  function openRenameModeDialog(targetMode) {
    if (!targetMode) return;
    showModal({
      title: `重命名计算模式`,
      bodyHtml: `
        <label>新名称<input id="rn-name" type="text" value="${escHtml(targetMode.name)}" placeholder="请输入新名称"></label>
        <label>说明<input id="rn-desc" type="text" value="${escHtml(targetMode.description || '')}" placeholder="可选说明"></label>
      `,
      onOk: async () => {
        const name = $('#rn-name').value.trim();
        const description = $('#rn-desc').value.trim();
        if (!name) throw new Error('模式名称不能为空');
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(targetMode.mode_id)}`, {
          method: 'PUT',
          body: JSON.stringify({ name, description }),
        });
        await loadModes(st.modeId);
        toast(`已重命名为 [${name}]`, 'ok');
      },
    });
    setTimeout(() => $('#rn-name')?.select(), 20);
  }

  function confirmResetMode(targetMode = st.currentMode) {
    if (!targetMode) return;
    showModal({
      title: '重置计算模式',
      danger: true,
      bodyHtml: `<div>确认将模式 <strong>${escHtml(targetMode.name)}</strong> 的独享模型、输入曲线和算法参数恢复至默认初值？其他模式不受影响。</div>`,
      onOk: async () => {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(targetMode.mode_id)}/reset`, { method: 'POST' });
        await loadModes(targetMode.mode_id);
        toast(`已重置 [${targetMode.name}] 默认配置`, 'ok');
      },
    });
  }

  function confirmDeleteMode(targetMode = st.currentMode) {
    if (!targetMode) return;
    if (st.modes.length <= 1) {
      toast('每个模块至少保留 1 个计算模式', 'warn');
      return;
    }
    showModal({
      title: '删除计算模式',
      danger: true,
      bodyHtml: `<div>确认永久删除计算模式 <strong>${escHtml(targetMode.name)} (${escHtml(targetMode.mode_id)})</strong>？该操作不可撤销。</div>`,
      onOk: async () => {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(targetMode.mode_id)}`, { method: 'DELETE' });
        const nextId = targetMode.mode_id === st.modeId ? '' : st.modeId;
        st.modeId = nextId;
        await loadModes(nextId || null);
        toast(`已删除模式 [${targetMode.name}]`, 'ok');
      },
    });
  }

  const MODE_ORDER_KEY = `qinling_mode_order_${modName}`;

  function applySavedModeOrder(list) {
    try {
      const order = JSON.parse(localStorage.getItem(MODE_ORDER_KEY) || '[]');
      if (!Array.isArray(order) || !order.length) return list;
      const rank = new Map(order.map((id, i) => [id, i]));
      return [...list].sort((a, b) => (rank.has(a.mode_id) ? rank.get(a.mode_id) : 9999) - (rank.has(b.mode_id) ? rank.get(b.mode_id) : 9999));
    } catch (_) {
      return list;
    }
  }

  function saveModeOrder() {
    try {
      localStorage.setItem(MODE_ORDER_KEY, JSON.stringify(st.modes.map((m) => m.mode_id)));
    } catch (_) {}
  }

  function syncModeIndicator(instant = false) {
    const listEl = $('#mode-list');
    const ind = $('#mode-slide-indicator');
    if (!listEl || !ind) return;
    const act = listEl.querySelector('.mode-item.active');
    if (!act) {
      ind.style.opacity = '0';
      return;
    }
    const lr = listEl.getBoundingClientRect();
    const ar = act.getBoundingClientRect();
    const y = ar.top - lr.top + listEl.scrollTop;
    if (instant) ind.style.transition = 'none';
    ind.style.transform = `translate3d(0, ${Math.round(y)}px, 0)`;
    ind.style.height = `${Math.round(ar.height)}px`;
    ind.classList.add('is-ready');
    if (instant) {
      ind.getBoundingClientRect();
      ind.style.transition = '';
    }
  }

  function reorderModes(dragId, targetId, placeAfter) {
    if (!dragId || !targetId || dragId === targetId) return;
    const fromIdx = st.modes.findIndex((m) => m.mode_id === dragId);
    const toIdx = st.modes.findIndex((m) => m.mode_id === targetId);
    if (fromIdx < 0 || toIdx < 0) return;
    const [moved] = st.modes.splice(fromIdx, 1);
    let insertIdx = st.modes.findIndex((m) => m.mode_id === targetId);
    if (placeAfter) insertIdx += 1;
    st.modes.splice(insertIdx, 0, moved);
    saveModeOrder();
    renderModeRail();
  }

  function renderModeRail() {
    const listEl = $('#mode-list');
    const countEl = $('#mode-rail-count');
    const badgeEl = $('#active-mode-badge');
    if (!listEl) return;
    if (countEl) countEl.textContent = String(st.modes.length);
    const active = st.modes.find((m) => m.mode_id === st.modeId);
    if (badgeEl) badgeEl.textContent = active ? active.name : '—';

    if (!st.modes.length) {
      listEl.innerHTML = '<div class="mode-empty">暂无模式</div>';
      return;
    }
    const canDel = st.modes.length > 1;
    listEl.innerHTML = `<div class="mode-slide-indicator" id="mode-slide-indicator" aria-hidden="true"></div>` + st.modes.map((m) => {
      const isAct = m.mode_id === st.modeId;
      const lr = m.latest_run_summary;
      const lrSolved = lr && lr.status === 'solved';
      const dotCls = lr ? (lrSolved && lr.security_passed ? 'is-ok' : 'is-alert') : 'is-idle';
      const dotTip = lr ? (!lrSolved ? 'NOT SOLVED' : (lr.security_passed ? 'PASS' : 'ALERT')) : tr('rail.idle');
      const metaSummary = lr
        ? (!lrSolved
          ? `NOT SOLVED · ${Number(lr.elapsed_seconds || 0).toFixed(1)}s`
          : `${Number(lr.diesel_liters || 0).toFixed(1)}L · ${Number(lr.renewable_utilization_pct || 0).toFixed(0)}%${lr.coordination_linked ? ' · ⇄' : ''}`)
        : tr('rail.idle');
      return `<div class="mode-item ${isAct ? 'active' : ''}" data-mode-item="${escHtml(m.mode_id)}" draggable="true" role="button" tabindex="0">
        <div class="mode-item-main">
          <div class="mode-item-top">
            <span class="mode-drag-handle" title="拖拽排序（支持 Alt+↑/↓）" aria-hidden="true">⋮⋮</span>
            <i class="mode-dot ${dotCls}" title="${dotTip}"></i>
            <span class="mode-item-name" title="${escHtml(m.name)} [${escHtml(m.mode_id)}]">${escHtml(m.name)}</span>
          </div>
          <div class="mode-item-meta" title="${escHtml(m.mode_id)}">${escHtml(metaSummary)}</div>
        </div>
        <div class="mode-item-acts">
          <button type="button" class="mode-act-btn" data-mact="rename" data-mid="${escHtml(m.mode_id)}" title="重命名">✎</button>
          <button type="button" class="mode-act-btn" data-mact="copy" data-mid="${escHtml(m.mode_id)}" title="复制模式">⧉</button>
          <button type="button" class="mode-act-btn" data-mact="reset" data-mid="${escHtml(m.mode_id)}" title="重置初值">↺</button>
          <button type="button" class="mode-act-btn is-danger" data-mact="delete" data-mid="${escHtml(m.mode_id)}" title="删除模式" ${canDel ? '' : 'disabled'}>×</button>
        </div>
      </div>`;
    }).join('');

    let draggingId = null;
    const clearDropMarks = () => {
      listEl.querySelectorAll('.mode-item').forEach((n) => n.classList.remove('drop-before', 'drop-after'));
    };

    listEl.querySelectorAll('.mode-item').forEach((el) => {
      const mid = el.dataset.modeItem;
      el.onclick = (e) => {
        if (e.target.closest('.mode-item-acts') || e.target.closest('.mode-drag-handle')) return;
        if (mid && mid !== st.modeId) confirmDiscardIfDirty(() => selectMode(mid));
      };
      el.ondblclick = (e) => {
        if (e.target.closest('.mode-item-acts') || e.target.closest('.mode-drag-handle')) return;
        const m = st.modes.find((x) => x.mode_id === mid);
        if (m) openRenameModeDialog(m);
      };
      el.onkeydown = (e) => {
        if (e.altKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) {
          e.preventDefault();
          const idx = st.modes.findIndex((m) => m.mode_id === mid);
          const nextIdx = e.key === 'ArrowUp' ? idx - 1 : idx + 1;
          if (idx >= 0 && nextIdx >= 0 && nextIdx < st.modes.length) {
            const [item] = st.modes.splice(idx, 1);
            st.modes.splice(nextIdx, 0, item);
            saveModeOrder();
            renderModeRail();
            listEl.querySelector(`[data-mode-item="${mid}"]`)?.focus();
          }
          return;
        }
        if ((e.key === 'Enter' || e.key === ' ') && mid && mid !== st.modeId) {
          e.preventDefault();
          selectMode(mid);
        }
      };

      // ⑥ 拖拽排序（幽灵态 + 2px 主题色插入指示线 + 防按钮误触）
      el.addEventListener('dragstart', (e) => {
        if (e.target.closest('.mode-item-acts')) {
          e.preventDefault();
          return;
        }
        draggingId = mid;
        el.classList.add('is-dragging');
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', mid);
      });
      el.addEventListener('dragend', () => {
        draggingId = null;
        el.classList.remove('is-dragging');
        clearDropMarks();
      });
      el.addEventListener('dragover', (e) => {
        if (!draggingId || draggingId === mid) return;
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
        const r = el.getBoundingClientRect();
        const after = e.clientY > r.top + r.height / 2;
        clearDropMarks();
        el.classList.add(after ? 'drop-after' : 'drop-before');
      });
      el.addEventListener('drop', (e) => {
        if (!draggingId || draggingId === mid) return;
        e.preventDefault();
        const after = el.classList.contains('drop-after');
        clearDropMarks();
        reorderModes(draggingId, mid, after);
      });
    });

    listEl.querySelectorAll('[data-mact]').forEach((btn) => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const mid = btn.dataset.mid;
        const act = btn.dataset.mact;
        const m = st.modes.find((x) => x.mode_id === mid);
        if (!m) return;
        if (act === 'rename') openRenameModeDialog(m);
        else if (act === 'copy') openNewModeDialog(m.mode_id);
        else if (act === 'reset') confirmResetMode(m);
        else if (act === 'delete') confirmDeleteMode(m);
      };
    });

    listEl.onscroll = () => syncModeIndicator(true);
    requestAnimationFrame(() => syncModeIndicator(false));
  }

  function syncModeLinks() {
    localStorage.setItem(`qinling_mode_${modName}`, st.modeId);
    const url = new URL(window.location.href);
    url.searchParams.set('mode', st.modeId);
    if (isEmbed) url.searchParams.set('embed', '1');
    window.history.replaceState(null, '', url.toString());
    $$('.sub-tab').forEach((a) => {
      a.href = subUrl(modName, a.dataset.sub);
    });
  }

  async function loadModes(preferredId = null) {
    const reqs = [api(`/api/modules/${modName}/modes`)];
    if (meta.parent) reqs.push(api(`/api/modules/${meta.parent}/modes`).catch(() => ({ modes: [] })));
    const [data, pData] = await Promise.all(reqs);
    st.modes = applySavedModeOrder(data.modes || []);
    st.parentModes = pData?.modes || [];
    if (!st.modes.length) {
      st.modeId = '';
      st.currentMode = null;
      st.latestRun = null;
      renderModeRail();
      renderEmptyDbState();
      return;
    }
    const targetId = preferredId || st.modeId;
    const valid = st.modes.some((m) => m.mode_id === targetId);
    st.modeId = valid ? targetId : (st.modes[0]?.mode_id || '');
    st.compareSelected = st.modes.map((m) => m.mode_id);
    renderModeRail();
    await selectMode(st.modeId);
  }

  function openManualCaseModal(onSaved) {
    showModal({
      title: '手工录入站区基础模型（写入 schedule.db）',
      bodyHtml: `
        <label>站点名称<input id="mc-name" type="text" placeholder="例如：秦岭站微电网"></label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
          <label>风电装机 (kW)<input id="mc-wind" type="number" min="0" step="10" placeholder="如 150"></label>
          <label>光伏装机 (kW)<input id="mc-pv" type="number" min="0" step="10" placeholder="如 170"></label>
          <label>柴发最小功率 (kW)<input id="mc-dgmin" type="number" min="0" step="5" placeholder="如 70"></label>
          <label>柴发最大功率 (kW)<input id="mc-dgmax" type="number" min="1" step="5" placeholder="如 300"></label>
          <label>柴油价格 (¥/L)<input id="mc-price" type="number" min="0" step="0.5" placeholder="如 14.5"></label>
          <label>储能电量 (kWh)<input id="mc-bcap" type="number" min="0" step="10" placeholder="0 表示不配"></label>
          <label>储能功率上限 (kW)<input id="mc-bpwr" type="number" min="0" step="10" placeholder="如 100"></label>
          <label>储能日动作次数<input id="mc-bcyc" type="number" min="0.5" step="0.5" placeholder="如 2"></label>
          <label>基荷参考 (kW)<input id="mc-load" type="number" min="0" step="5" placeholder="如 60"></label>
          <label>储氢容量 (kg)<input id="mc-h2" type="number" min="0" step="10" placeholder="0 表示不配"></label>
        </div>
      `,
      onOk: async () => {
        const station_name = ($('#mc-name').value || '').trim();
        const dgMin = Number($('#mc-dgmin').value);
        const dgMax = Number($('#mc-dgmax').value);
        const price = Number($('#mc-price').value);
        const windCap = Number($('#mc-wind').value) || 0;
        const pvCap = Number($('#mc-pv').value) || 0;
        const bCap = Number($('#mc-bcap').value) || 0;
        const bPwr = Number($('#mc-bpwr').value) || 0;
        const bCyc = Number($('#mc-bcyc').value) || 2;
        const loadBase = Number($('#mc-load').value);
        const h2Cap = Number($('#mc-h2').value) || 0;
        if (!station_name) throw new Error('请输入站点名称');
        if (!(dgMax > 0) || Number.isNaN(dgMin) || dgMin < 0 || dgMin > dgMax) throw new Error('请填写合法的柴发功率上下限');
        if (Number.isNaN(price) || price < 0) throw new Error('请填写合法的柴油价格');
        if (Number.isNaN(loadBase) || loadBase < 0) throw new Error('请填写基荷参考值（≥0）');
        const p1 = Math.max(0.1, dgMin);
        const pMid = +((p1 + dgMax) / 2).toFixed(2);
        const payload = {
          station_name,
          fuel_price_per_liter: price,
          generators: [{
            id: 'dg1',
            name: '柴油发电机-1',
            min_power_kw: dgMin,
            max_power_kw: dgMax,
            fuel_price_per_liter: price,
            fuel_curve: [
              { power_kw: p1, liters_per_hour: +(p1 * 0.28).toFixed(2) },
              { power_kw: pMid, liters_per_hour: +(pMid * 0.25).toFixed(2) },
              { power_kw: dgMax, liters_per_hour: +(dgMax * 0.24).toFixed(2) },
            ],
          }],
          renewables: [
            ...(windCap > 0 ? [{ id: 'wind', name: '风电阵列', kind: 'wind', capacity_kw: windCap }] : []),
            ...(pvCap > 0 ? [{ id: 'pv', name: '光伏阵列', kind: 'pv', capacity_kw: pvCap }] : []),
          ],
          batteries: bCap > 0 && bPwr > 0 ? [{
            id: 'bat1',
            name: '电化学储能-1',
            capacity_kwh: bCap,
            max_charge_kw: bPwr,
            max_discharge_kw: bPwr,
            charge_efficiency: 0.92,
            discharge_efficiency: 0.92,
            min_soc: 0.15,
            max_soc: 0.90,
            initial_soc: 0.50,
            max_daily_cycles: bCyc,
          }] : [],
          hydrogen_systems: h2Cap > 0 ? [{
            id: 'h2_sys1',
            name: '电-氢-电系统-1',
            electrolyzer: { id: 'ely1', name: '电解制氢-1', min_power_kw: 15, max_power_kw: 100, kwh_per_kg_h2: 52, efficiency: 0.641, min_up_hours: 1.0, startup_cost: 3 },
            tank: { id: 'tank1', name: '储氢罐-1', capacity_kg: h2Cap, min_level_fraction: 0.12, max_level_fraction: 0.95, initial_level_fraction: 0.45 },
            fuel_cell: { id: 'fc1', name: '燃料电池-1', min_power_kw: 10, max_power_kw: 80, kg_h2_per_kwh: 0.06, efficiency: 0.50, min_up_hours: 1.0, startup_cost: 4 },
          }] : [],
          forecast: {
            demand_kw: Array(168).fill(loadBase),
            wind_kw: Array(168).fill(0),
            pv_kw: Array(168).fill(0),
          },
        };
        await api('/api/case', { method: 'PUT', body: JSON.stringify(payload) });
        toast('站区模型已写入 schedule.db', 'ok');
        await onSaved();
      },
    });
  }

  async function renderEmptyDbState() {
    closeLogStream();
    let dsRows = '<tr><td colspan="4">—</td></tr>';
    try {
      const ds = await api('/api/datasources/status');
      const labels = { model: '电网模型 (devices.db)', renewgen: '新能源预测 (renewgen.db)', load: '负荷预测 (load.db)', weather: '气象预测 (weather.db)', schedule: '调度库 (schedule.db)' };
      dsRows = Object.entries(labels).map(([k, lbl]) => {
        const info = ds[k] || {};
        return `<tr>
          <td><strong>${lbl}</strong></td>
          <td><span class="pill ${info.exists ? 'pill-ok' : 'pill-warn'}">${info.exists ? '已建库' : '缺失'}</span></td>
          <td class="mono-dim">${escHtml(info.storage_format || '—')}</td>
          <td class="num">${info.tables ? info.tables.length : 0}</td>
        </tr>`;
      }).join('');
    } catch (_) { /* ignore */ }

    $('#mod-main').innerHTML = `
      <div class="panel" style="flex:1;justify-content:center;align-items:center;gap:12px">
        <div style="width:min(620px,96%);display:flex;flex-direction:column;gap:10px">
          <div class="panel-head">
            <h2>数据库暂无电网模型记录（空态不造数）</h2>
            <div class="inline-tools">
              <button id="btn-empty-sync" class="btn btn-primary btn-xs">从 devices.db 同步</button>
              <button id="btn-empty-manual" class="btn btn-xs">+ 手工录入模型</button>
            </div>
          </div>
          <div class="table-wrap" style="max-height:180px">
            <table class="data-table">
              <thead><tr><th>数据库文件</th><th>状态</th><th>格式</th><th class="num">表数</th></tr></thead>
              <tbody>${dsRows}</tbody>
            </table>
          </div>
        </div>
      </div>`;
    $('#btn-empty-sync').onclick = async () => {
      try {
        await api('/api/datasources/sync-model', { method: 'POST' });
        await loadModes();
        toast('已同步真实电网模型', 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };
    $('#btn-empty-manual').onclick = () => openManualCaseModal(() => loadModes());
  }

  async function selectMode(modeId) {
    markDirty(false);
    st.modeId = modeId;
    syncModeLinks();
    renderModeRail();
    const needFullRun = pageName === 'output';
    const detail = await api(
      `/api/modules/${modName}/modes/${encodeURIComponent(modeId)}${needFullRun ? '' : '?include_latest_run=false'}`
    );
    st.currentMode = detail.mode;
    st.latestRun = detail.latest_run || null;
    st.undoStack = [];
    renderPage();
  }

  /* ==================== 子页 1：输入数据（风光荷预测曲线 + 柴发/油耗曲线 + 储能全参 + 氢能全参 + 日内初态） ==================== */
  function renderInputPage() {
    closeLogStream();
    const main = $('#mod-main');
    const mode = st.currentMode;
    if (!mode) return;

    main.innerHTML = `
      <div class="panel" id="in-top-panel">
        <div class="panel-head">
          <div class="inline-tools">
            <h2>输入预测曲线</h2>
            <div class="seg-group" id="curve-key-seg">
              <button class="seg ${st.activeSeries === 'wind_kw' ? 'active' : ''}" data-ckey="wind_kw">风电 (kW)</button>
              <button class="seg ${st.activeSeries === 'pv_kw' ? 'active' : ''}" data-ckey="pv_kw">光伏 (kW)</button>
              <button class="seg ${st.activeSeries === 'demand_kw' ? 'active' : ''}" data-ckey="demand_kw">负荷 (kW)</button>
            </div>
            <select id="brush-radius" class="ctl-select ctl-xs" title="拖拽刷子宽度">
              <option value="0" ${st.brushRadius === 0 ? 'selected' : ''}>单点</option>
              <option value="2" ${st.brushRadius === 2 ? 'selected' : ''}>柔和 ±2</option>
              <option value="4" ${st.brushRadius === 4 ? 'selected' : ''}>宽幅 ±4</option>
            </select>
          </div>
          <div class="inline-tools">
            <button id="btn-sync-forecast" class="btn btn-xs" title="从 renewgen.db / load.db / weather.db 拉取最新预测">同步预测库</button>
            <button id="btn-csv-in" class="btn btn-xs" title="粘贴或上传 CSV 批量录入风/光/荷预测">导入 CSV</button>
            <button id="btn-csv-out" class="btn btn-xs" title="导出当前预测曲线 CSV">导出 CSV</button>
            <button id="btn-scale-dn" class="btn btn-xs">-10%</button>
            <button id="btn-scale-up" class="btn btn-xs">+10%</button>
            <button id="btn-smooth" class="btn btn-xs">平滑</button>
            <button id="btn-undo" class="btn btn-xs">撤销</button>
            <button id="btn-save-input" class="btn btn-primary btn-xs">保存至当前模式</button>
          </div>
        </div>
        <div class="canvas-wrap"><canvas id="cv-edit-input"></canvas></div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_input" data-default-top="46"></div>
      <div class="panel" id="in-bot-panel">
        <div class="panel-head">
          <div class="inline-tools">
            <div class="seg-group" id="in-sub-seg">
              <button class="seg ${st.inputSubTab === 'forecast' ? 'active' : ''}" data-isub="forecast">预测曲线 (${meta.steps})</button>
              <button class="seg ${st.inputSubTab === 'diesel' ? 'active' : ''}" data-isub="diesel">柴发与油耗曲线</button>
              <button class="seg ${st.inputSubTab === 'battery' ? 'active' : ''}" data-isub="battery">储能参数</button>
              <button class="seg ${st.inputSubTab === 'hydrogen' ? 'active' : ''}" data-isub="hydrogen">氢能参数</button>
              ${modName === 'intraday' ? `<button class="seg ${st.inputSubTab === 'runtime' ? 'active' : ''}" data-isub="runtime">日内实时初态</button>` : ''}
            </div>
            <span class="mono-dim">${escHtml(mode.name)}</span>
          </div>
          <span class="mono-dim" id="in-stats">—</span>
        </div>
        <div class="table-wrap" id="in-table-host"></div>
      </div>
    `;

    const fc = mode.input_forecast;
    const c = mode.case_data;
    const pushUndo = () => {
      st.undoStack.push(structuredClone(fc));
      if (st.undoStack.length > 25) st.undoStack.shift();
    };

    const updateStats = () => {
      const arr = fc[st.activeSeries] || [];
      if (!arr.length) return;
      const avg = arr.reduce((a, b) => a + b, 0) / arr.length;
      const mx = Math.max(...arr), mn = Math.min(...arr);
      $('#in-stats').textContent = `Min ${mn.toFixed(1)} · Avg ${avg.toFixed(1)} · Max ${mx.toFixed(1)} kW`;
    };

    const drawCurve = () => {
      const P = pal();
      const maxDem = Math.max(10, ...fc.demand_kw.map((v) => Number(v || 0) * 1.25));
      const maxWind = Math.max(10, ...c.renewables.filter((r) => r.kind === 'wind').map((r) => r.capacity_kw * 1.2), ...fc.wind_kw.map((v) => Number(v || 0) * 1.2));
      const maxPv = Math.max(10, ...c.renewables.filter((r) => r.kind === 'pv').map((r) => r.capacity_kw * 1.2), ...fc.pv_kw.map((v) => Number(v || 0) * 1.2));
      const labels = fc.demand_kw.map((_, i) => (modName === 'weekly' ? `D${Math.floor(i / 24) + 1}H${i % 24}` : `T${i}`));

      window.ScheduleCharts.drawEditableCurve($('#cv-edit-input'), {
        unit: 'kW',
        labels,
        activeKey: st.activeSeries,
        brushRadius: st.brushRadius,
        series: [
          { key: 'wind_kw', label: '风电预测', values: fc.wind_kw, color: P.wind, maxCap: maxWind },
          { key: 'pv_kw', label: '光伏预测', values: fc.pv_kw, color: P.pv, maxCap: maxPv },
          { key: 'demand_kw', label: '负荷预测', values: fc.demand_kw, color: P.load, maxCap: maxDem },
        ],
        onDragStart: () => pushUndo(),
        onChange: (key, indices) => {
          updateStats();
          if (st.inputSubTab === 'forecast') {
            indices.forEach((idx) => {
              const inp = document.querySelector(`input[data-fc="${key}.${idx}"]`);
              if (inp) inp.value = fc[key][idx].toFixed(1);
              const netEl = $(`#net-${idx}`);
              if (netEl) netEl.textContent = (fc.demand_kw[idx] - fc.wind_kw[idx] - fc.pv_kw[idx]).toFixed(1);
            });
          }
        },
      });
      updateStats();
    };

    const alignGeneratorFuelCurve = (g) => {
      const pts = (g.fuel_curve || []).slice().sort((a, b) => a.power_kw - b.power_kw);
      if (pts.length < 2) {
        const sfc = 0.25;
        g.fuel_curve = [
          { power_kw: g.min_power_kw, liters_per_hour: +(g.min_power_kw * sfc * 1.15).toFixed(2) },
          { power_kw: g.max_power_kw, liters_per_hour: +(g.max_power_kw * sfc).toFixed(2) },
        ];
        return;
      }
      const pMin = Math.max(0.1, Number(g.min_power_kw) || 1);
      const pMax = Math.max(pMin + 1, Number(g.max_power_kw) || pMin + 10);
      if (pts[0].power_kw > pMin) pts[0].power_kw = pMin;
      if (pts[pts.length - 1].power_kw < pMax) pts[pts.length - 1].power_kw = pMax;
      for (let i = 1; i < pts.length; i++) {
        if (pts[i].power_kw <= pts[i - 1].power_kw) pts[i].power_kw = +(pts[i - 1].power_kw + 1).toFixed(2);
      }
      g.fuel_curve = pts;
    };

    const drawFuelCurvePreview = () => {
      const cv = $('#cv-in-fuel');
      if (!cv || !c.generators?.length) return;
      const g = c.generators[Math.min(st.selectedDgIdx, c.generators.length - 1)];
      const pts = g.fuel_curve || [];
      window.ScheduleCharts.drawLine(cv, {
        unit: 'L/h',
        labels: pts.map((p) => `${Number(p.power_kw).toFixed(0)}kW`),
        series: [{ label: `${g.name} 油耗 (L/h)`, values: pts.map((p) => Number(p.liters_per_hour)), color: pal().diesel, width: 2.2, area: true }],
      });
    };

    const renderBottomTable = () => {
      const host = $('#in-table-host');

      if (st.inputSubTab === 'forecast') {
        host.innerHTML = `<table class="data-table edit-table">
          <thead><tr><th>步长</th><th class="num">风电预测 (kW)</th><th class="num">光伏预测 (kW)</th><th class="num">负荷预测 (kW)</th><th class="num">净负荷 (kW)</th></tr></thead>
          <tbody>${fc.demand_kw.map((d, i) => {
            const w = fc.wind_kw[i], p = fc.pv_kw[i];
            const lbl = modName === 'weekly' ? `D${Math.floor(i / 24) + 1} H${String(i % 24).padStart(2, '0')}` : `T${i}`;
            return `<tr>
              <td class="mono-dim">${lbl}</td>
              <td class="cell-edit"><input type="number" step="any" min="0" value="${w.toFixed(1)}" data-fc="wind_kw.${i}"></td>
              <td class="cell-edit"><input type="number" step="any" min="0" value="${p.toFixed(1)}" data-fc="pv_kw.${i}"></td>
              <td class="cell-edit"><input type="number" step="any" min="0" value="${d.toFixed(1)}" data-fc="demand_kw.${i}"></td>
              <td class="num" id="net-${i}">${(d - w - p).toFixed(1)}</td>
            </tr>`;
          }).join('')}</tbody></table>`;

        host.querySelectorAll('input[data-fc]').forEach((inp) => {
          inp.oninput = () => {
            const [key, idxS] = inp.dataset.fc.split('.');
            const idx = Number(idxS);
            fc[key][idx] = Math.round(Math.max(0, Number(inp.value) || 0) * 10) / 10;
            const netEl = $(`#net-${idx}`);
            if (netEl) netEl.textContent = (fc.demand_kw[idx] - fc.wind_kw[idx] - fc.pv_kw[idx]).toFixed(1);
            drawCurve();
          };
        });
      } else if (st.inputSubTab === 'diesel') {
        const gens = c.generators || [];
        st.selectedDgIdx = Math.min(st.selectedDgIdx, Math.max(0, gens.length - 1));
        const curG = gens[st.selectedDgIdx];

        host.innerHTML = `<div class="dg-split">
          <div class="dg-pane">
            <div class="sub-sec-head">
              <span>柴油发电机组 (${gens.length})</span>
              <button id="btn-dg-add" class="btn btn-xs" type="button">+ 新增柴发</button>
            </div>
            <div class="table-wrap" style="border-top:0">
              <table class="data-table edit-table">
                <thead><tr><th>机组名称</th><th class="num">下限(kW)</th><th class="num">上限(kW)</th><th class="num">油价(¥/L)</th><th class="num">启机(¥)</th><th>操作</th></tr></thead>
                <tbody>${gens.map((g, i) => `
                  <tr class="${i === st.selectedDgIdx ? 'selected' : ''}" data-dg-row="${i}">
                    <td style="cursor:pointer"><strong>${escHtml(g.name)}</strong></td>
                    <td class="cell-edit"><input type="number" step="any" min="0" value="${g.min_power_kw}" data-dg="${i}.min_power_kw"></td>
                    <td class="cell-edit"><input type="number" step="any" min="1" value="${g.max_power_kw}" data-dg="${i}.max_power_kw"></td>
                    <td class="cell-edit"><input type="number" step="any" min="0" value="${g.fuel_price_per_liter}" data-dg="${i}.fuel_price_per_liter"></td>
                    <td class="cell-edit"><input type="number" step="any" min="0" value="${g.startup_cost}" data-dg="${i}.startup_cost"></td>
                    <td><button class="btn btn-xs" type="button" data-dg-del="${i}" ${gens.length <= 1 ? 'disabled' : ''}>删</button></td>
                  </tr>`).join('')}</tbody>
              </table>
            </div>
          </div>
          <div class="dg-pane">
            <div class="sub-sec-head">
              <span>油耗曲线 · ${curG ? escHtml(curG.name) : '—'}</span>
              <div class="inline-tools">
                <button id="btn-dg-align" class="btn btn-xs" type="button">对齐上下限</button>
                <button id="btn-dg-addpt" class="btn btn-xs" type="button">+ 折点</button>
              </div>
            </div>
            <div class="dg-curve-box"><canvas id="cv-in-fuel"></canvas></div>
            <div class="table-wrap" style="border-top:0">
              <table class="data-table edit-table">
                <thead><tr><th>折点</th><th class="num">出力 (kW)</th><th class="num">油耗率 (L/h)</th><th class="num">比油耗 (L/kWh)</th><th>操作</th></tr></thead>
                <tbody>${(curG?.fuel_curve || []).map((pt, pi) => `<tr>
                  <td class="mono-dim">P${pi + 1}</td>
                  <td class="cell-edit"><input type="number" step="any" min="0.1" value="${pt.power_kw}" data-dg-pt="${pi}.power_kw"></td>
                  <td class="cell-edit"><input type="number" step="any" min="0.1" value="${pt.liters_per_hour}" data-dg-pt="${pi}.liters_per_hour"></td>
                  <td class="num" id="dg-sfc-${pi}">${(pt.liters_per_hour / Math.max(0.1, pt.power_kw)).toFixed(3)}</td>
                  <td><button class="btn btn-xs" type="button" data-dg-delpt="${pi}" ${(curG.fuel_curve.length <= 2) ? 'disabled' : ''}>删</button></td>
                </tr>`).join('')}</tbody>
              </table>
            </div>
          </div>
        </div>`;

        host.querySelectorAll('tr[data-dg-row]').forEach((tr) => {
          tr.onclick = (ev) => {
            if (ev.target.tagName === 'INPUT' || ev.target.tagName === 'BUTTON') return;
            st.selectedDgIdx = Number(tr.dataset.dgRow);
            renderBottomTable();
          };
        });
        const dgAddBtn = $('#btn-dg-add');
        if (dgAddBtn) dgAddBtn.onclick = () => {
          const n = gens.length + 1;
          gens.push({
            id: `dg_u${Date.now().toString().slice(-4)}`,
            name: `柴油发电机-${n}`,
            fuel_type: 'diesel',
            min_power_kw: 50,
            max_power_kw: 200,
            fuel_price_per_liter: c.fuel_price_per_liter || 14.5,
            startup_cost: 40,
            shutdown_cost: 10,
            grid_forming: true,
            fuel_curve: [
              { power_kw: 50, liters_per_hour: 15 },
              { power_kw: 125, liters_per_hour: 32 },
              { power_kw: 200, liters_per_hour: 49 },
            ],
          });
          st.selectedDgIdx = gens.length - 1;
          renderBottomTable();
          toast('已添加柴发机组，请核对参数后保存', 'ok');
        };
        host.querySelectorAll('button[data-dg-del]').forEach((btn) => {
          btn.onclick = () => {
            const idx = Number(btn.dataset.dgDel);
            if (gens.length <= 1) return;
            showModal({
              title: '删除柴发机组',
              danger: true,
              bodyHtml: `<div>确认从当前计算模式移除 <strong>${escHtml(gens[idx].name)}</strong>？</div>`,
              onOk: async () => {
                gens.splice(idx, 1);
                st.selectedDgIdx = Math.min(st.selectedDgIdx, gens.length - 1);
                renderBottomTable();
              },
            });
          };
        });
        host.querySelectorAll('input[data-dg]').forEach((inp) => {
          inp.onchange = () => {
            const [idxS, fld] = inp.dataset.dg.split('.');
            const idx = Number(idxS);
            const val = Number(inp.value);
            if (Number.isNaN(val) || val < 0) return;
            gens[idx][fld] = val;
            if (fld === 'min_power_kw' || fld === 'max_power_kw') {
              alignGeneratorFuelCurve(gens[idx]);
              if (idx === st.selectedDgIdx) renderBottomTable();
            }
          };
        });
        host.querySelectorAll('input[data-dg-pt]').forEach((inp) => {
          inp.oninput = () => {
            const [piS, fld] = inp.dataset.dgPt.split('.');
            const pi = Number(piS);
            const val = Number(inp.value);
            if (Number.isNaN(val) || val <= 0 || !curG) return;
            curG.fuel_curve[pi][fld] = val;
            const pt = curG.fuel_curve[pi];
            const sfcEl = $(`#dg-sfc-${pi}`);
            if (sfcEl) sfcEl.textContent = (pt.liters_per_hour / Math.max(0.1, pt.power_kw)).toFixed(3);
            drawFuelCurvePreview();
          };
        });
        host.querySelectorAll('button[data-dg-delpt]').forEach((btn) => {
          btn.onclick = () => {
            if (!curG || curG.fuel_curve.length <= 2) return;
            curG.fuel_curve.splice(Number(btn.dataset.dgDelpt), 1);
            alignGeneratorFuelCurve(curG);
            renderBottomTable();
          };
        });
        const alignBtn = $('#btn-dg-align');
        if (alignBtn && curG) alignBtn.onclick = () => { alignGeneratorFuelCurve(curG); renderBottomTable(); toast('已按功率上下限对齐油耗曲线', 'ok'); };
        const addBtn = $('#btn-dg-addpt');
        if (addBtn && curG) addBtn.onclick = () => {
          const pts = curG.fuel_curve;
          const a = pts[pts.length - 2], b = pts[pts.length - 1];
          pts.splice(pts.length - 1, 0, {
            power_kw: +((a.power_kw + b.power_kw) / 2).toFixed(2),
            liters_per_hour: +((a.liters_per_hour + b.liters_per_hour) / 2).toFixed(2),
          });
          renderBottomTable();
        };
        requestAnimationFrame(drawFuelCurvePreview);
      } else if (st.inputSubTab === 'battery') {
        const bats = c.batteries || (c.batteries = []);
        host.innerHTML = `<div class="sub-sec-head">
            <span>电化学储能单元 (${bats.length})</span>
            <button id="btn-bat-add" class="btn btn-xs" type="button">+ 新增储能</button>
          </div>
          <table class="data-table edit-table">
          <thead><tr>
            <th>储能单元</th>
            <th class="num">电量(kWh)</th>
            <th class="num">充电上限(kW)</th>
            <th class="num">放电上限(kW)</th>
            <th class="num">SOC下限(%)</th>
            <th class="num">SOC上限(%)</th>
            <th class="num">初始SOC(%)</th>
            <th class="num">充效(%)</th>
            <th class="num">放效(%)</th>
            <th class="num">日动作(次/日)</th>
            <th>操作</th>
          </tr></thead>
          <tbody>${bats.map((b, i) => `<tr>
            <td><strong>${escHtml(b.name)}</strong></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${b.capacity_kwh}" data-bat="${i}.capacity_kwh"></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${b.max_charge_kw}" data-bat="${i}.max_charge_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${b.max_discharge_kw}" data-bat="${i}.max_discharge_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="95" value="${(b.min_soc * 100).toFixed(1)}" data-bat="${i}.min_soc" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="5" max="100" value="${(b.max_soc * 100).toFixed(1)}" data-bat="${i}.max_soc" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="100" value="${(b.initial_soc * 100).toFixed(1)}" data-bat="${i}.initial_soc" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="50" max="100" value="${(b.charge_efficiency * 100).toFixed(1)}" data-bat="${i}.charge_efficiency" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="50" max="100" value="${(b.discharge_efficiency * 100).toFixed(1)}" data-bat="${i}.discharge_efficiency" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="0.5" max="50" value="${b.max_daily_cycles ?? 2.0}" data-bat="${i}.max_daily_cycles"></td>
            <td><button class="btn btn-xs" type="button" data-bat-del="${i}">删</button></td>
          </tr>`).join('') || '<tr><td colspan="11">—</td></tr>'}</tbody></table>`;

        $('#btn-bat-add').onclick = () => {
          const n = bats.length + 1;
          bats.push({
            id: `bat_u${Date.now().toString().slice(-4)}`,
            name: `电化学储能-${n}`,
            capacity_kwh: 100,
            max_charge_kw: 50,
            max_discharge_kw: 50,
            charge_efficiency: 0.92,
            discharge_efficiency: 0.92,
            min_soc: 0.15,
            max_soc: 0.90,
            initial_soc: 0.50,
            max_daily_cycles: 2.0,
            grid_forming: true,
          });
          renderBottomTable();
          toast('已添加储能单元，请核对参数后保存', 'ok');
        };
        host.querySelectorAll('button[data-bat-del]').forEach((btn) => {
          btn.onclick = () => {
            const idx = Number(btn.dataset.batDel);
            showModal({
              title: '删除储能单元',
              danger: true,
              bodyHtml: `<div>确认从当前计算模式移除 <strong>${escHtml(bats[idx].name)}</strong>？</div>`,
              onOk: async () => { bats.splice(idx, 1); renderBottomTable(); },
            });
          };
        });

        host.querySelectorAll('input[data-bat]').forEach((inp) => {
          inp.onchange = () => {
            const [idxS, fld] = inp.dataset.bat.split('.');
            const b = bats[Number(idxS)];
            const raw = Number(inp.value);
            if (!b || Number.isNaN(raw)) return;
            const val = inp.dataset.pct ? Math.min(1, Math.max(0, raw / 100)) : raw;
            b[fld] = Number(val.toFixed(4));
            if (b.min_soc > b.max_soc) b.min_soc = Math.max(0, +(b.max_soc - 0.05).toFixed(3));
            b.initial_soc = Math.min(b.max_soc, Math.max(b.min_soc, b.initial_soc));
          };
        });
      } else if (st.inputSubTab === 'hydrogen') {
        const h2s = c.hydrogen_systems || (c.hydrogen_systems = []);
        const addHydrogenUnit = () => {
          const n = h2s.length + 1;
          const suf = Date.now().toString().slice(-4);
          h2s.push({
            id: `h2_${suf}`,
            name: `电-氢-电系统-${n}`,
            electrolyzer: { id: `ely_${suf}`, name: `电解制氢-${n}`, min_power_kw: 15, max_power_kw: 100, kwh_per_kg_h2: 52, efficiency: 0.641, min_up_hours: 1.0, startup_cost: 3 },
            tank: { id: `tank_${suf}`, name: `储氢罐-${n}`, capacity_kg: 100, min_level_fraction: 0.12, max_level_fraction: 0.95, initial_level_fraction: 0.45 },
            fuel_cell: { id: `fc_${suf}`, name: `燃料电池-${n}`, min_power_kw: 10, max_power_kw: 80, kg_h2_per_kwh: 0.06, efficiency: 0.50, min_up_hours: 1.0, startup_cost: 4 },
            allow_simultaneous_operation: false,
          });
          renderBottomTable();
          toast('已录入氢能系统，请核对参数后保存', 'ok');
        };
        if (!h2s.length) {
          host.innerHTML = `<div style="padding:18px;display:flex;align-items:center;gap:10px;color:var(--text-secondary)">
            <span>—</span>
            <button id="btn-h2-add-empty" class="btn btn-primary btn-xs" type="button">+ 录入氢能系统</button>
          </div>`;
          $('#btn-h2-add-empty').onclick = addHydrogenUnit;
          return;
        }
        const elyRows = h2s.map((h, i) => {
          const e = h.electrolyzer;
          const eff = e.efficiency ?? Math.min(1, H2_LHV / (e.kwh_per_kg_h2 || 52));
          return `<tr>
            <td><strong>${escHtml(e.name)}</strong></td>
            <td class="cell-edit"><input type="number" step="any" min="0" value="${e.startup_cost}" data-h2="ely.${i}.startup_cost"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" value="${e.min_power_kw}" data-h2="ely.${i}.min_power_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${e.max_power_kw}" data-h2="ely.${i}.max_power_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="10" max="100" value="${(eff * 100).toFixed(1)}" data-h2="ely.${i}.efficiency" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="24" value="${e.min_up_hours ?? 1.0}" data-h2="ely.${i}.min_up_hours"></td>
            <td class="num mono-dim" id="ely-kwh-${i}">${Number(e.kwh_per_kg_h2).toFixed(2)}</td>
          </tr>`;
        }).join('');

        const tankRows = h2s.map((h, i) => {
          const tk = h.tank;
          return `<tr>
            <td><strong>${escHtml(tk.name)}</strong></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${tk.capacity_kg}" data-h2="tank.${i}.capacity_kg"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="95" value="${(tk.min_level_fraction * 100).toFixed(1)}" data-h2="tank.${i}.min_level_fraction" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="5" max="100" value="${(tk.max_level_fraction * 100).toFixed(1)}" data-h2="tank.${i}.max_level_fraction" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="100" value="${(tk.initial_level_fraction * 100).toFixed(1)}" data-h2="tank.${i}.initial_level_fraction" data-pct="1"></td>
          </tr>`;
        }).join('');

        const fcRows = h2s.map((h, i) => {
          const f = h.fuel_cell;
          const eff = f.efficiency ?? Math.min(1, 1 / ((f.kg_h2_per_kwh || 0.06) * H2_LHV));
          return `<tr>
            <td><strong>${escHtml(f.name)}</strong></td>
            <td class="cell-edit"><input type="number" step="any" min="0" value="${f.startup_cost}" data-h2="fc.${i}.startup_cost"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" value="${f.min_power_kw}" data-h2="fc.${i}.min_power_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="1" value="${f.max_power_kw}" data-h2="fc.${i}.max_power_kw"></td>
            <td class="cell-edit"><input type="number" step="any" min="10" max="100" value="${(eff * 100).toFixed(1)}" data-h2="fc.${i}.efficiency" data-pct="1"></td>
            <td class="cell-edit"><input type="number" step="any" min="0" max="24" value="${f.min_up_hours ?? 1.0}" data-h2="fc.${i}.min_up_hours"></td>
            <td class="num mono-dim" id="fc-kg-${i}">${Number(f.kg_h2_per_kwh).toFixed(4)}</td>
          </tr>`;
        }).join('');

        host.innerHTML = `<div class="h2-stack">
          <div class="h2-card">
            <div class="sub-sec-head">
              <span>电解制氢参数 (LHV = 33.33 kWh/kg)</span>
              <div class="inline-tools">
                <button id="btn-h2-add" class="btn btn-xs" type="button">+ 新增氢能系统</button>
                <button id="btn-h2-del" class="btn btn-xs" type="button">删除末组</button>
              </div>
            </div>
            <table class="data-table edit-table">
              <thead><tr><th>设备名称</th><th class="num">开机成本 (¥)</th><th class="num">最小功率 (kW)</th><th class="num">最大功率 (kW)</th><th class="num">电氢效率 (%)</th><th class="num">最小开机时间 (h)</th><th class="num">折算耗电 (kWh/kg)</th></tr></thead>
              <tbody>${elyRows}</tbody>
            </table>
          </div>
          <div class="h2-card">
            <div class="sub-sec-head"><span>氢储参数</span><span class="mono-dim">储氢罐 SOC 边界</span></div>
            <table class="data-table edit-table">
              <thead><tr><th>储氢罐名称</th><th class="num">容量 (kg)</th><th class="num">SOC 下限 (%)</th><th class="num">SOC 上限 (%)</th><th class="num">初始 SOC (%)</th></tr></thead>
              <tbody>${tankRows}</tbody>
            </table>
          </div>
          <div class="h2-card">
            <div class="sub-sec-head"><span>燃料电池参数</span><span class="mono-dim">氢电转换特性</span></div>
            <table class="data-table edit-table">
              <thead><tr><th>设备名称</th><th class="num">开机成本 (¥)</th><th class="num">最小功率 (kW)</th><th class="num">最大功率 (kW)</th><th class="num">氢电效率 (%)</th><th class="num">最小开机时间 (h)</th><th class="num">折算耗氢 (kg/kWh)</th></tr></thead>
              <tbody>${fcRows}</tbody>
            </table>
          </div>
        </div>`;

        $('#btn-h2-add').onclick = addHydrogenUnit;
        $('#btn-h2-del').onclick = () => {
          const last = h2s[h2s.length - 1];
          if (!last) return;
          showModal({
            title: '删除氢能系统',
            danger: true,
            bodyHtml: `<div>确认从当前计算模式移除 <strong>${escHtml(last.name)}</strong>？</div>`,
            onOk: async () => { h2s.pop(); renderBottomTable(); },
          });
        };
        host.querySelectorAll('input[data-h2]').forEach((inp) => {
          inp.onchange = () => {
            const [part, idxS, fld] = inp.dataset.h2.split('.');
            const idx = Number(idxS);
            const hs = h2s[idx];
            const raw = Number(inp.value);
            if (!hs || Number.isNaN(raw)) return;
            const val = inp.dataset.pct ? Math.min(1, Math.max(0.05, raw / 100)) : raw;
            if (part === 'ely') {
              hs.electrolyzer[fld] = Number(val.toFixed(4));
              if (fld === 'efficiency') {
                hs.electrolyzer.kwh_per_kg_h2 = +(H2_LHV / val).toFixed(3);
                const el = $(`#ely-kwh-${idx}`);
                if (el) el.textContent = hs.electrolyzer.kwh_per_kg_h2.toFixed(2);
              }
            } else if (part === 'tank') {
              hs.tank[fld] = inp.dataset.pct ? Math.min(1, Math.max(0, raw / 100)) : raw;
              if (hs.tank.min_level_fraction > hs.tank.max_level_fraction) {
                hs.tank.min_level_fraction = Math.max(0, +(hs.tank.max_level_fraction - 0.05).toFixed(3));
              }
              hs.tank.initial_level_fraction = Math.min(
                hs.tank.max_level_fraction,
                Math.max(hs.tank.min_level_fraction, hs.tank.initial_level_fraction)
              );
            } else if (part === 'fc') {
              hs.fuel_cell[fld] = Number(val.toFixed(4));
              if (fld === 'efficiency') {
                hs.fuel_cell.kg_h2_per_kwh = +(1 / (val * H2_LHV)).toFixed(5);
                const el = $(`#fc-kg-${idx}`);
                if (el) el.textContent = hs.fuel_cell.kg_h2_per_kwh.toFixed(4);
              }
            }
          };
        });
      } else {
        const rt = mode.runtime_state || { step_index: 0, battery_soc: {}, hydrogen_level_kg: {}, generator_power_kw: {}, generator_on: {} };
        mode.runtime_state = rt;
        const rows = [`<tr><td>当前滚动步索引</td><td class="cell-edit"><input type="number" step="1" min="0" value="${rt.step_index || 0}" data-rt="step"></td></tr>`];
        Object.entries(rt.battery_soc || {}).forEach(([id, v]) => rows.push(`<tr><td>储能 ${escHtml(id)} 实时 SOC (%)</td><td class="cell-edit"><input type="number" step="any" min="5" max="98" value="${(Number(v) * 100).toFixed(1)}" data-rt="soc.${id}"></td></tr>`));
        Object.entries(rt.hydrogen_level_kg || {}).forEach(([id, v]) => rows.push(`<tr><td>储氢罐 ${escHtml(id)} 实时存量 (kg)</td><td class="cell-edit"><input type="number" step="any" min="0" value="${Number(v).toFixed(2)}" data-rt="h2.${id}"></td></tr>`));
        Object.entries(rt.generator_power_kw || {}).forEach(([id, v]) => rows.push(`<tr><td>柴油机 ${escHtml(id)} 实时出力 (kW)</td><td class="cell-edit"><input type="number" step="any" min="0" value="${Number(v).toFixed(1)}" data-rt="dg.${id}"></td></tr>`));
        host.innerHTML = `<table class="data-table edit-table"><thead><tr><th>实时运行状态量</th><th class="num">当前初态值</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
        host.querySelectorAll('input[data-rt]').forEach((inp) => {
          inp.onchange = () => {
            const val = Number(inp.value);
            if (Number.isNaN(val)) return;
            const parts = inp.dataset.rt.split('.');
            if (parts[0] === 'step') rt.step_index = Math.max(0, Math.round(val));
            else if (parts[0] === 'soc') rt.battery_soc[parts[1]] = Math.min(1, Math.max(0, val / 100));
            else if (parts[0] === 'h2') rt.hydrogen_level_kg[parts[1]] = Math.max(0, val);
            else if (parts[0] === 'dg') { rt.generator_power_kw[parts[1]] = Math.max(0, val); rt.generator_on = rt.generator_on || {}; rt.generator_on[parts[1]] = val > 0.5; }
          };
        });
      }
    };

    $$('#curve-key-seg .seg').forEach((b) => {
      b.onclick = () => {
        st.activeSeries = b.dataset.ckey;
        $$('#curve-key-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
        drawCurve();
      };
    });
    $('#brush-radius').onchange = (e) => { st.brushRadius = Number(e.target.value) || 0; drawCurve(); };
    $$('#in-sub-seg .seg').forEach((b) => {
      b.onclick = () => {
        st.inputSubTab = b.dataset.isub;
        $$('#in-sub-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
        renderBottomTable();
      };
    });

    const scaleActive = (factor) => {
      pushUndo();
      fc[st.activeSeries] = fc[st.activeSeries].map((v) => Math.round(Math.max(0, v * factor) * 10) / 10);
      drawCurve();
      renderBottomTable();
    };
    $('#btn-scale-dn').onclick = () => scaleActive(0.9);
    $('#btn-scale-up').onclick = () => scaleActive(1.1);
    $('#btn-smooth').onclick = () => {
      pushUndo();
      const arr = fc[st.activeSeries];
      fc[st.activeSeries] = arr.map((v, i) => {
        const l = arr[Math.max(0, i - 1)], r = arr[Math.min(arr.length - 1, i + 1)];
        return Math.round(((l + 2 * v + r) / 4) * 10) / 10;
      });
      drawCurve();
      renderBottomTable();
    };
    $('#btn-undo').onclick = () => {
      if (!st.undoStack.length) return toast('暂无可撤销历史', 'warn');
      const prev = st.undoStack.pop();
      fc.demand_kw = prev.demand_kw; fc.wind_kw = prev.wind_kw; fc.pv_kw = prev.pv_kw;
      drawCurve();
      renderBottomTable();
    };
    $('#btn-csv-in').onclick = () => {
      showModal({
        title: `导入 CSV 预测曲线 (${meta.steps} 行：风电,光伏,负荷)`,
        bodyHtml: `
          <label>选择 CSV 文件<input id="csv-file-inp" type="file" accept=".csv,.txt"></label>
          <label>或直接粘贴数值行（逗号/制表符分隔：wind_kw, pv_kw, demand_kw）
            <textarea id="csv-text-inp" rows="7" style="width:100%;padding:6px;border:var(--border);border-radius:var(--radius-btn);background:var(--bg-canvas);color:var(--text-primary);font-family:var(--font-mono);font-size:11.5px" placeholder="12.5, 0.0, 58.2&#10;14.0, 2.5, 60.1"></textarea>
          </label>
        `,
        onOk: async () => {
          const raw = ($('#csv-text-inp').value || '').trim();
          if (!raw) throw new Error('请上传或粘贴 CSV 内容');
          const lines = raw.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
          const parsed = [];
          lines.forEach((ln) => {
            const parts = ln.split(/[\s,;]+/).map(Number).filter((x) => !Number.isNaN(x));
            if (parts.length >= 3) parsed.push(parts.slice(-3));
          });
          if (!parsed.length) throw new Error('未识别到有效的 3 列数值（风电,光伏,负荷）');
          pushUndo();
          for (let i = 0; i < meta.steps; i++) {
            const row = parsed[Math.min(i, parsed.length - 1)];
            fc.wind_kw[i] = Math.round(Math.max(0, row[0]) * 10) / 10;
            fc.pv_kw[i] = Math.round(Math.max(0, row[1]) * 10) / 10;
            fc.demand_kw[i] = Math.round(Math.max(0, row[2]) * 10) / 10;
          }
          drawCurve();
          renderBottomTable();
          toast(`已导入 ${Math.min(parsed.length, meta.steps)} 行预测数据，请点击「保存至当前模式」写库`, 'ok');
        },
      });
      const finp = $('#csv-file-inp');
      if (finp) finp.onchange = async () => {
        const f = finp.files?.[0];
        if (f) $('#csv-text-inp').value = await f.text();
      };
    };
    $('#btn-csv-out').onclick = () => {
      const rows = ['step,wind_kw,pv_kw,demand_kw'];
      for (let i = 0; i < fc.demand_kw.length; i++) {
        rows.push(`${i},${fc.wind_kw[i]},${fc.pv_kw[i]},${fc.demand_kw[i]}`);
      }
      const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${modName}_${st.modeId}_forecast.csv`;
      a.click();
      URL.revokeObjectURL(a.href);
    };
    $('#btn-sync-forecast').onclick = async () => {
      try {
        const res = await api('/api/datasources/sync-forecast', {
          method: 'POST',
          body: JSON.stringify({ module: modName, mode_id: st.modeId, apply_to_case: modName === 'weekly' }),
        });
        if (res.input_forecast?.demand_kw?.length === fc.demand_kw.length) {
          pushUndo();
          fc.demand_kw = res.input_forecast.demand_kw;
          fc.wind_kw = res.input_forecast.wind_kw;
          fc.pv_kw = res.input_forecast.pv_kw;
          drawCurve();
          renderBottomTable();
        }
        const s = res.sources || {};
        const hit = [s.renewgen?.available ? '新能源' : '', s.load?.available ? '负荷' : '', s.weather?.available ? '气象' : ''].filter(Boolean);
        toast(hit.length ? `已从预测库同步：${hit.join(' / ')}` : '预测库未就绪，保持当前曲线', hit.length ? 'ok' : 'warn');
      } catch (e) { toast(e.message, 'danger'); }
    };
    const validateInputParameters = () => {
      let invalidCount = 0;
      $$('#in-bot-host input, #in-bot-host select').forEach((el) => el.classList.remove('ctl-invalid'));
      (c.generators || []).forEach((g, idx) => {
        if (Number(g.min_power_kw) > Number(g.max_power_kw)) {
          invalidCount++;
          $(`[data-dg-idx="${idx}"][data-dg-f="min_power_kw"]`)?.classList.add('ctl-invalid');
          $(`[data-dg-idx="${idx}"][data-dg-f="max_power_kw"]`)?.classList.add('ctl-invalid');
        }
        const pts = g.fuel_curve || [];
        for (let k = 1; k < pts.length; k++) {
          if (Number(pts[k].power_kw) <= Number(pts[k - 1].power_kw)) {
            invalidCount++;
            $(`[data-fc-idx="${k}"][data-fc-f="power_kw"]`)?.classList.add('ctl-invalid');
          }
        }
      });
      (c.batteries || []).forEach((b, idx) => {
        if (Number(b.min_soc) >= Number(b.max_soc) || Number(b.initial_soc) < Number(b.min_soc) || Number(b.initial_soc) > Number(b.max_soc)) {
          invalidCount++;
          $(`[data-bat-idx="${idx}"][data-bat-f="min_soc"]`)?.classList.add('ctl-invalid');
          $(`[data-bat-idx="${idx}"][data-bat-f="max_soc"]`)?.classList.add('ctl-invalid');
          $(`[data-bat-idx="${idx}"][data-bat-f="initial_soc"]`)?.classList.add('ctl-invalid');
        }
      });
      (c.hydrogen_systems || []).forEach((h, idx) => {
        if (Number(h.tank?.min_level_fraction) >= Number(h.tank?.max_level_fraction)) {
          invalidCount++;
          $(`[data-h2-idx="${idx}"][data-h2-f="tank.min_level_fraction"]`)?.classList.add('ctl-invalid');
          $(`[data-h2-idx="${idx}"][data-h2-f="tank.max_level_fraction"]`)?.classList.add('ctl-invalid');
        }
      });
      return invalidCount === 0;
    };

    $('#mod-main').addEventListener('input', () => {
      markDirty(true);
      validateInputParameters();
    });
    $('#cv-edit')?.addEventListener('pointerup', () => markDirty(true));

    $('#btn-save-input').onclick = () => withBusy($('#btn-save-input'), async () => {
      if (!validateInputParameters()) {
        toast(tr('valid.err'), 'danger');
        return;
      }
      try {
        (c.generators || []).forEach(alignGeneratorFuelCurve);
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, {
          method: 'PUT',
          body: JSON.stringify({ case_data: mode.case_data, input_forecast: fc, runtime_state: mode.runtime_state }),
        });
        markDirty(false);
        notifyParent('schedule:data-changed');
        toast(`模式 [${mode.name}] ${tr('dirty.save_ok')}`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    });

    activeRedraw = () => { drawCurve(); drawFuelCurvePreview(); };
    window.ScheduleTheme?.initVerticalSplitters(() => { drawCurve(); drawFuelCurvePreview(); });
    renderBottomTable();
    requestAnimationFrame(drawCurve);
  }

  /* ==================== 子页 2：算法与安全（求解参数 + 跨层衔接 + 孤岛安全边界 + 初态/求解器 + 模式结果矩阵） ==================== */
  async function renderRunPage() {
    closeLogStream();
    const main = $('#mod-main');
    const mode = st.currentMode;
    if (!mode) return;
    const p = mode.algo_params || {};
    const c = mode.case_data || {};
    const sec = c.security || {};
    const rt = mode.runtime_state;

    const parentOpts = `<option value="">自动匹配同名/最新</option>` +
      st.parentModes.map((pm) => {
        const hasRun = pm.latest_run_summary ? ` [${pm.latest_run_summary.run_id.slice(0, 12)}]` : ' [未运行]';
        return `<option value="${pm.mode_id}" ${(p.parent_mode_id || '') === pm.mode_id ? 'selected' : ''}>${escHtml(pm.name)}${hasRun}</option>`;
      }).join('');

    const loadResVal = modName === 'daily' && p.load_reserve_fraction != null ? p.load_reserve_fraction : (sec.load_reserve_fraction ?? 0.10);
    const windResVal = modName === 'daily' && p.wind_reserve_fraction != null ? p.wind_reserve_fraction : (sec.wind_reserve_fraction ?? 0.14);
    const pvResVal = modName === 'daily' && p.pv_reserve_fraction != null ? p.pv_reserve_fraction : (sec.pv_reserve_fraction ?? 0.10);
    const gfRatioVal = modName === 'daily' && p.min_grid_forming_ratio != null ? p.min_grid_forming_ratio : (sec.min_grid_forming_ratio ?? 0.35);
    const curtPenVal = p.curtailment_penalty != null ? p.curtailment_penalty : (sec.renewable_curtailment_penalty ?? 0.70);

    let moduleRows = '';
    let guidanceToggle = '';
    if (modName === 'weekly') {
      moduleRows = `
        <tr><td>周末储氢目标 (0.05~0.95)</td><td class="cell-edit"><input type="number" step="any" min="0.05" max="0.95" data-ap="terminal_h2_fraction" value="${p.terminal_h2_fraction ?? 0.42}"></td></tr>
        <tr><td>周末 SOC 目标 (0.10~0.95)</td><td class="cell-edit"><input type="number" step="any" min="0.10" max="0.95" data-ap="terminal_soc_fraction" value="${p.terminal_soc_fraction ?? 0.50}"></td></tr>
        <tr><td>储氢偏离权重 (¥/kg)</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="terminal_h2_weight" value="${p.terminal_h2_weight ?? 72}"></td></tr>
        <tr><td>周柴油预算参考 (L)</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="weekly_diesel_budget_liters" value="${p.weekly_diesel_budget_liters ?? 1200}"></td></tr>
      `;
    } else if (modName === 'daily') {
      moduleRows = `
        <tr><td>目标调度日 (D1–D7)</td><td class="cell-edit"><select data-ap="day_index" data-type="int">${[0, 1, 2, 3, 4, 5, 6].map((d) => `<option value="${d}" ${Number(p.day_index) === d ? 'selected' : ''}>D${d + 1}</option>`).join('')}</select></td></tr>
        <tr><td>衔接周前模式</td><td class="cell-edit"><select data-ap="parent_mode_id" data-nullable="1">${parentOpts}</select></td></tr>
        <tr><td>SOC 走廊跟踪权重</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="guidance_soc_traj_weight" value="${p.guidance_soc_traj_weight ?? 1.2}"></td></tr>
        <tr><td>周前储氢引导权重</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="guidance_h2_weight" value="${p.guidance_h2_weight ?? 72}"></td></tr>
      `;
      guidanceToggle = `<label class="toggle-chip ${p.use_weekly_guidance !== false ? 'is-on' : ''}"><input type="checkbox" data-ap="use_weekly_guidance" ${p.use_weekly_guidance !== false ? 'checked' : ''}>承接周前边界</label>`;
    } else {
      moduleRows = `
        <tr><td>滚动方式</td><td class="cell-edit"><select data-ap="execution_mode"><option value="single" ${p.execution_mode === 'single' ? 'selected' : ''}>单步滚动 (16→1)</option><option value="rolling_sim" ${p.execution_mode === 'rolling_sim' ? 'selected' : ''}>多步闭环仿真</option></select></td></tr>
        <tr><td>衔接日前模式</td><td class="cell-edit"><select data-ap="parent_mode_id" data-nullable="1">${parentOpts}</select></td></tr>
        <tr><td>起始步索引 (0~95)</td><td class="cell-edit"><input type="number" step="1" min="0" max="95" data-ap="start_step" data-type="int" value="${p.start_step ?? 0}"></td></tr>
        <tr><td>闭环滚动步数</td><td class="cell-edit"><input type="number" step="1" min="1" max="96" data-ap="rolling_steps" data-type="int" value="${p.rolling_steps ?? 8}"></td></tr>
        <tr><td>柴发基线偏离权重</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="baseline_deviation_weight" value="${p.baseline_deviation_weight ?? 0.30}"></td></tr>
        <tr><td>SOC 轨迹跟踪权重</td><td class="cell-edit"><input type="number" step="any" min="0" data-ap="guidance_soc_traj_weight" value="${p.guidance_soc_traj_weight ?? 1.5}"></td></tr>
        <tr><td>风/光/荷扰动系数</td><td class="cell-edit"><div class="triple-edit"><input type="number" step="any" min="-0.5" max="0.5" title="风电扰动" data-ap="wind_perturbation_pct" value="${p.wind_perturbation_pct ?? 0}"><input type="number" step="any" min="-0.5" max="0.5" title="光伏扰动" data-ap="pv_perturbation_pct" value="${p.pv_perturbation_pct ?? 0}"><input type="number" step="any" min="-0.3" max="0.3" title="负荷扰动" data-ap="demand_perturbation_pct" value="${p.demand_perturbation_pct ?? 0}"></div></td></tr>
      `;
      guidanceToggle = `<label class="toggle-chip ${p.use_daily_guidance !== false ? 'is-on' : ''}"><input type="checkbox" data-ap="use_daily_guidance" ${p.use_daily_guidance !== false ? 'checked' : ''}>承接日前轨迹</label>`;
    }

    main.innerHTML = `
      <div class="run-action-bar">
        <div class="inline-tools" style="min-width:0;flex:1">
          <span id="live-conn-pill" class="live-pill"><i class="live-dot"></i>LIVE SSE</span>
          <span id="run-live-txt" class="live-txt">就绪 · ${meta.title} [${escHtml(mode.name)}]</span>
          <span id="solve-elapsed-pill" class="pill pill-info" hidden>00:00</span>
          <a href="${subUrl(modName, 'logs')}" class="btn btn-xs">日志台 ›</a>
        </div>
        <div class="inline-tools">
          <button id="btn-save-algo" class="btn btn-xs">${escHtml(tr('btn.save'))}</button>
          <button id="btn-run-one" class="btn btn-primary btn-xs">${escHtml(tr('btn.run_one'))}</button>
          <button id="btn-run-all" class="btn btn-xs">${escHtml(tr('btn.run_all'))}</button>
        </div>
      </div>
      <div id="solve-progress-track" class="solve-progress-track" style="margin-bottom:6px"><div id="solve-progress-bar" class="solve-progress-bar"></div></div>

      <div class="run-top-split">
        <div class="panel run-cfg-panel">
          <div class="run-toggle-bar">
            <span class="mono-dim" style="margin-right:4px">启用子系统</span>
            <label class="toggle-chip ${p.enable_hydrogen !== false ? 'is-on' : ''}"><input type="checkbox" data-ap="enable_hydrogen" ${p.enable_hydrogen !== false ? 'checked' : ''}>氢能系统</label>
            <label class="toggle-chip ${p.enable_battery !== false ? 'is-on' : ''}"><input type="checkbox" data-ap="enable_battery" ${p.enable_battery !== false ? 'checked' : ''}>电化学储能</label>
            <label class="toggle-chip ${p.enable_flexible_loads !== false ? 'is-on' : ''}"><input type="checkbox" data-ap="enable_flexible_loads" ${p.enable_flexible_loads !== false ? 'checked' : ''}>柔性负荷</label>
            ${guidanceToggle}
          </div>
          <div class="run-kv-grid">
            <div class="kv-card">
              <div class="kv-head"><h2>求解器与跨层衔接</h2><span class="mono-dim">${meta.steps}×${meta.interval}m</span></div>
              <div class="table-wrap">
                <table class="data-table edit-table kv-table">
                  <tbody>
                    <tr><td>MILP 求解器</td><td class="cell-edit"><select data-ap="solver">
                      <option value="highs" ${p.solver === 'highs' ? 'selected' : ''}>HiGHS</option>
                      <option value="cplex" ${p.solver === 'cplex' ? 'selected' : ''}>CPLEX</option>
                      <option value="cbc" ${p.solver === 'cbc' ? 'selected' : ''}>CBC</option>
                    </select></td></tr>
                    <tr><td>求解时限 (s)</td><td class="cell-edit"><input type="number" step="any" min="1" max="300" data-ap="time_limit_seconds" value="${p.time_limit_seconds ?? 30}"></td></tr>
                    <tr><td>MIP Gap</td><td class="cell-edit"><input type="number" step="any" min="0" max="0.2" data-ap="mip_gap" value="${p.mip_gap ?? 0.015}"></td></tr>
                    ${moduleRows}
                  </tbody>
                </table>
              </div>
            </div>
            <div class="kv-card">
              <div class="kv-head"><h2>孤岛安全边界</h2><span class="mono-dim">本模式独立存储</span></div>
              <div class="table-wrap">
                <table class="data-table edit-table kv-table">
                  <tbody>
                    <tr><td>运行模式</td><td class="cell-edit"><select id="sec-islanded">
                      <option value="true" ${c.grid?.islanded !== false ? 'selected' : ''}>孤岛模式</option>
                      <option value="false" ${c.grid?.islanded === false ? 'selected' : ''}>并网联络</option>
                    </select></td></tr>
                    <tr><td>负荷备用比</td><td class="cell-edit"><input id="sec-load-res" type="number" step="any" min="0" max="0.5" value="${loadResVal}"></td></tr>
                    <tr><td>风电波动备用比</td><td class="cell-edit"><input id="sec-wind-res" type="number" step="any" min="0" max="0.5" value="${windResVal}"></td></tr>
                    <tr><td>光伏波动备用比</td><td class="cell-edit"><input id="sec-pv-res" type="number" step="any" min="0" max="0.5" value="${pvResVal}"></td></tr>
                    <tr><td>构网容量占比</td><td class="cell-edit"><input id="sec-gf-ratio" type="number" step="any" min="0" max="1" value="${gfRatioVal}"></td></tr>
                    <tr><td>最小构网功率 (kW)</td><td class="cell-edit"><input id="sec-gf-kw" type="number" step="any" min="0" value="${sec.min_grid_forming_kw ?? 80}"></td></tr>
                    <tr><td>弃电惩罚 (¥/kWh)</td><td class="cell-edit"><input id="sec-curt-pen" type="number" step="any" min="0" value="${curtPenVal}"></td></tr>
                    <tr><td>失负荷惩罚 (¥/kWh)</td><td class="cell-edit"><input id="sec-ll-pen" type="number" step="any" min="0" value="${sec.lost_load_penalty ?? 20000}"></td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>

        <aside class="panel run-side-panel">
          <div class="panel-head">
            <div class="seg-group" id="run-side-seg">
              <button class="seg ${st.runSideTab === 'runtime' ? 'active' : ''}" data-rstab="runtime">设备初态</button>
              <button class="seg ${st.runSideTab === 'solvers' ? 'active' : ''}" data-rstab="solvers">求解器</button>
            </div>
            <button id="btn-sec-reset-rt" class="btn btn-danger btn-xs" ${st.runSideTab === 'runtime' ? '' : 'hidden'}>重置初态</button>
          </div>
          <div class="table-wrap" id="run-side-host"></div>
        </aside>
      </div>

      <div class="h-resizer" data-split-key="mod_${modName}_run" data-default-top="56"></div>

      <div class="panel">
        <div class="panel-head">
          <h2>计算模式结果与评价矩阵</h2>
          <div class="inline-tools">
            <a href="${subUrl(modName, 'output', 'view=compare')}" class="btn btn-primary btn-xs">多模式评价对比 ›</a>
            <a href="${subUrl(modName, 'output')}" class="btn btn-xs">输出结果 ›</a>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>模式名称</th><th>衔接上级</th><th class="num">渗透 / 消纳 (%)</th><th class="num">负荷 (kWh)</th>
                <th class="num">新能源 (kWh)</th><th class="num">柴油 (L)</th><th class="num">相对基准 ΔL</th>
                <th class="num">弃电 (kWh)</th><th class="num">成本 (¥)</th><th class="num">耗时 (s)</th><th>状态</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${(() => {
                const solvedModes = st.modes.filter((m) => m.latest_run_summary?.status === 'solved');
                const baseMode = solvedModes.find((m) => String(m.mode_id || '').toLowerCase().includes('baseline')) || solvedModes[0] || null;
                const baseLiters = baseMode ? Number(baseMode.latest_run_summary?.diesel_liters || 0) : null;
                return st.modes.map((m) => {
                  const lr = m.latest_run_summary;
                  const isSolved = Boolean(lr && lr.status === 'solved');
                  const fuelL = isSolved ? Number(lr.diesel_liters || 0) : null;
                  let deltaHtml = '—';
                  if (isSolved && baseMode && baseLiters !== null) {
                    if (m.mode_id === baseMode.mode_id) {
                      deltaHtml = '<span class="pill pill-info">基准</span>';
                    } else {
                      const dL = fuelL - baseLiters;
                      const dPct = baseLiters > 1e-6 ? (100 * dL / baseLiters) : 0;
                      const cls = dL < -0.05 ? 'var(--ok)' : (dL > 0.05 ? 'var(--danger)' : 'var(--text-secondary)');
                      const sign = dL > 0 ? '+' : '';
                      deltaHtml = `<span style="color:${cls};font-weight:600">${sign}${dL.toFixed(1)} (${sign}${dPct.toFixed(1)}%)</span>`;
                    }
                  }
                  const statusPill = !lr
                    ? '—'
                    : (!isSolved
                      ? `<span class="pill pill-muted" title="${escHtml(lr.status || 'not_solved')}">NOT SOLVED</span>`
                      : `<span class="pill ${lr.security_passed ? 'pill-ok' : 'pill-danger'}">${lr.security_passed ? 'PASS' : 'ALERT'}</span>`);
                  const penUtil = isSolved
                    ? `${Number(lr.renewable_penetration_pct || 0).toFixed(1)} / ${Number(lr.renewable_utilization_pct || 0).toFixed(1)}`
                    : '—';
                  return `<tr class="${m.mode_id === st.modeId ? 'selected' : ''}${lr && !isSolved ? ' is-unsolved-row' : ''}">
                    <td><strong>${escHtml(m.name)}</strong></td>
                    <td class="mono-dim">${isSolved && lr.parent_run_id ? escHtml(lr.parent_run_id.slice(0, 14)) : '—'}</td>
                    <td class="num">${penUtil}</td>
                    <td class="num">${isSolved ? Number(lr.total_load_kwh || 0).toFixed(1) : '—'}</td>
                    <td class="num">${isSolved ? Number(lr.renewable_used_kwh || 0).toFixed(1) : '—'}</td>
                    <td class="num">${isSolved ? fuelL.toFixed(2) : '—'}</td>
                    <td class="num">${deltaHtml}</td>
                    <td class="num">${isSolved ? Number(lr.curtailment_kwh || 0).toFixed(1) : '—'}</td>
                    <td class="num">${isSolved ? Number(lr.operating_cost_cny || 0).toFixed(1) : '—'}</td>
                    <td class="num">${lr ? Number(lr.elapsed_seconds || 0).toFixed(2) : '—'}</td>
                    <td>${statusPill}</td>
                    <td>
                      <button class="btn btn-xs" data-pick-mode="${m.mode_id}">切换</button>
                      <button class="btn btn-primary btn-xs" data-quick-run="${m.mode_id}">运行</button>
                      <a href="${subUrl(modName, 'output', `mode=${encodeURIComponent(m.mode_id)}`)}" class="btn btn-xs">结果</a>
                    </td>
                  </tr>`;
                }).join('');
              })()}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $$('.toggle-chip input[type="checkbox"]').forEach((chk) => {
      chk.onchange = () => chk.closest('.toggle-chip')?.classList.toggle('is-on', chk.checked);
    });

    let solversCache = null;
    const renderSideTab = async () => {
      const host = $('#run-side-host');
      const rstBtn = $('#btn-sec-reset-rt');
      if (rstBtn) rstBtn.hidden = st.runSideTab !== 'runtime';
      if (st.runSideTab === 'runtime') {
        if (rt) {
          const rows = [`<tr><td>步索引</td><td>—</td><td class="num">${rt.step_index ?? 0}</td></tr>`];
          Object.entries(rt.battery_soc || {}).forEach(([id, v]) => rows.push(`<tr><td>${escHtml(id)}</td><td><span class="pill pill-ok">SOC</span></td><td class="num">${(Number(v) * 100).toFixed(1)}%</td></tr>`));
          Object.entries(rt.hydrogen_level_kg || {}).forEach(([id, v]) => rows.push(`<tr><td>${escHtml(id)}</td><td><span class="pill pill-info">H2</span></td><td class="num">${Number(v).toFixed(2)} kg</td></tr>`));
          Object.entries(rt.generator_on || {}).forEach(([id, on]) => rows.push(`<tr><td>${escHtml(id)}</td><td><span class="pill ${on ? 'pill-warn' : 'pill-ok'}">${on ? 'ON' : 'OFF'}</span></td><td class="num">${Number(rt.generator_power_kw?.[id] || 0).toFixed(1)} kW</td></tr>`));
          host.innerHTML = `<table class="data-table"><thead><tr><th>设备</th><th>项</th><th class="num">初值</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
        } else {
          host.innerHTML = '<table class="data-table"><thead><tr><th>设备</th><th>项</th><th class="num">初值</th></tr></thead><tbody><tr><td colspan="3">—</td></tr></tbody></table>';
        }
      } else {
        try {
          if (!solversCache) solversCache = await api('/api/solver');
          host.innerHTML = `<table class="data-table">
            <thead><tr><th>求解器</th><th>状态</th><th>说明</th></tr></thead>
            <tbody>${Object.entries(solversCache).map(([n, info]) => `<tr>
              <td><strong>${n.toUpperCase()}</strong></td>
              <td><span class="pill ${info.available ? 'pill-ok' : 'pill-danger'}">${info.available ? 'OK' : 'N/A'}</span></td>
              <td class="mono-dim" title="${escHtml(info.executable || info.message)}">${escHtml(info.message)}</td>
            </tr>`).join('')}</tbody></table>`;
        } catch (_) {
          host.innerHTML = '<div style="padding:12px;color:var(--text-secondary)">—</div>';
        }
      }
    };

    $$('#run-side-seg .seg').forEach((b) => {
      b.onclick = () => {
        st.runSideTab = b.dataset.rstab;
        $$('#run-side-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
        renderSideTab();
      };
    });

    $('#btn-sec-reset-rt').onclick = () => {
      showModal({
        title: `重置 ${meta.title} 初态`,
        danger: true,
        bodyHtml: `<div>确认仅重置 <strong>${meta.title} · ${escHtml(mode.name)}</strong> 的设备初始状态？其他模块与模式不受影响。</div>`,
        onOk: async () => {
          await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/runtime-state/reset`, { method: 'POST' });
          await selectMode(st.modeId);
          toast('已重置本模式设备初态', 'ok');
        },
      });
    };

    openLogStream((entry) => {
      const txt = $('#run-live-txt');
      if (txt) txt.textContent = `[${fmtTime(entry.created_at)}] ${entry.message}`;
      const pct = progressFromLogMessage(entry.message);
      if (pct !== null) setSolveProgress(pct, true);
      if (entry.event === 'batch_completed') {
        setSolveProgress(100, false);
        toast('批量求解完成，正在打开对比评价视图', 'ok');
        notifyParent('schedule:data-changed');
        window.location.href = subUrl(modName, 'output', 'view=compare');
      } else if (entry.event === 'run_completed' && entry.mode_id === st.modeId) {
        setSolveProgress(100, false);
        const isErr = entry.level === 'ERROR';
        const isWarn = entry.level === 'WARN';
        toast(isErr ? '求解未收敛，已拦截空解写入' : (isWarn ? '计算完成（存在安全告警）' : 'MILP 计算完成，已更新结果'), isErr ? 'danger' : (isWarn ? 'warn' : 'ok'));
        notifyParent('schedule:data-changed');
        loadModes(st.modeId);
      } else if (entry.event === 'run_failed' && (entry.mode_id === st.modeId || entry.mode_id === '__batch__')) {
        setSolveProgress(0, false);
        toast(entry.message, 'danger');
      }
    });

    $('#mod-main').addEventListener('change', () => markDirty(true));
    $('#mod-main').addEventListener('input', () => markDirty(true));

    const collectPayload = () => {
      const nextAlgo = { ...p };
      $$('[data-ap]').forEach((el) => {
        const key = el.dataset.ap;
        if (el.type === 'checkbox') nextAlgo[key] = el.checked;
        else if (el.dataset.nullable) nextAlgo[key] = el.value ? el.value : null;
        else if (el.dataset.type === 'int') nextAlgo[key] = parseInt(el.value, 10) || 0;
        else if (el.type === 'number') nextAlgo[key] = Number(el.value);
        else nextAlgo[key] = el.value;
      });
      const nextCase = JSON.parse(JSON.stringify(c));
      if (!nextCase.grid) nextCase.grid = {};
      if (!nextCase.security) nextCase.security = {};
      nextCase.grid.islanded = $('#sec-islanded').value === 'true';
      nextCase.security.load_reserve_fraction = Number($('#sec-load-res').value);
      nextCase.security.wind_reserve_fraction = Number($('#sec-wind-res').value);
      nextCase.security.pv_reserve_fraction = Number($('#sec-pv-res').value);
      nextCase.security.min_grid_forming_ratio = Number($('#sec-gf-ratio').value);
      nextCase.security.min_grid_forming_kw = Number($('#sec-gf-kw').value);
      nextCase.security.renewable_curtailment_penalty = Number($('#sec-curt-pen').value);
      nextCase.security.lost_load_penalty = Number($('#sec-ll-pen').value);

      // 消除重复字段：统一将弃电惩罚与日前备用比同步到 algo_params
      nextAlgo.curtailment_penalty = nextCase.security.renewable_curtailment_penalty;
      if (modName === 'daily') {
        nextAlgo.load_reserve_fraction = nextCase.security.load_reserve_fraction;
        nextAlgo.wind_reserve_fraction = nextCase.security.wind_reserve_fraction;
        nextAlgo.pv_reserve_fraction = nextCase.security.pv_reserve_fraction;
        nextAlgo.min_grid_forming_ratio = nextCase.security.min_grid_forming_ratio;
      }
      return { algo_params: nextAlgo, case_data: nextCase };
    };

    $('#btn-save-algo').onclick = () => withBusy($('#btn-save-algo'), async () => {
      try {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, {
          method: 'PUT',
          body: JSON.stringify(collectPayload()),
        });
        markDirty(false);
        notifyParent('schedule:data-changed');
        await loadModes(st.modeId);
        toast(`已保存 [${meta.title} / ${mode.name}]`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    });

    $('#btn-run-one').onclick = () => withBusy($('#btn-run-one'), async () => {
      try {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, {
          method: 'PUT',
          body: JSON.stringify(collectPayload()),
        });
        markDirty(false);
        setSolveProgress(12, true);
        const job = await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/run-async`, { method: 'POST' });
        st.activeJobId = job.job_id;
        toast(job.deduplicated ? tr('toast.busy') : `已启动 [${mode.name}] 实时计算 (${job.job_id})`, job.deduplicated ? 'warn' : 'info');
      } catch (e) {
        setSolveProgress(0, false);
        toast(e.message, 'danger');
      }
    });

    $('#btn-run-all').onclick = () => withBusy($('#btn-run-all'), async () => {
      try {
        setSolveProgress(10, true);
        const job = await api(`/api/modules/${modName}/batch-run-async`, {
          method: 'POST',
          body: JSON.stringify({ mode_ids: st.modes.map((m) => m.mode_id) }),
        });
        toast(job.deduplicated ? tr('toast.busy') : tr('toast.batch_started'), job.deduplicated ? 'warn' : 'info');
      } catch (e) {
        setSolveProgress(0, false);
        toast(e.message, 'danger');
      }
    });

    $$('[data-pick-mode]').forEach((b) => { b.onclick = () => confirmDiscardIfDirty(() => selectMode(b.dataset.pickMode)); });
    $$('[data-quick-run]').forEach((b) => {
      b.onclick = () => withBusy(b, async () => {
        try {
          const mid = b.dataset.quickRun;
          setSolveProgress(12, true);
          const job = await api(`/api/modules/${modName}/modes/${encodeURIComponent(mid)}/run-async`, { method: 'POST' });
          toast(job.deduplicated ? tr('toast.busy') : `已启动模式 ${mid} 异步求解`, job.deduplicated ? 'warn' : 'info');
        } catch (e) {
          setSolveProgress(0, false);
          toast(e.message, 'danger');
        }
      });
    });

    activeRedraw = null;
    window.ScheduleTheme?.initVerticalSplitters();
    await renderSideTab();
  }

  /* ==================== 子页 3：输出结果（电功率/柔性/储能SOC + 氢能曲线 + 运行评价指标 + 多模式对比评价） ==================== */
  async function renderOutputPage() {
    closeLogStream();
    if (new URLSearchParams(window.location.search).get('view') === 'compare') {
      st.outputView = 'compare';
    }
    const main = $('#mod-main');
    const rec = st.latestRun;
    const em = rec?.energy_metrics;
    const cm = rec?.coordination_metrics || {};
    const isSolved = Boolean(rec && rec.status === 'solved' && rec.dispatch?.length);
    const totalLoadKwh = em ? (em.total_load_kwh > 0 ? em.total_load_kwh : (em.total_demand_kwh + em.total_flexible_load_kwh)) : 0;

    const buildSingleRailHtml = () => {
      if (!rec) {
        return `<div class="kpi-rail-head"><h2>${escHtml(tr('out.eval_single'))}</h2><span class="pill">${escHtml(tr('rail.idle'))}</span></div>
          <div class="kpi-rail-list"><div class="kpi-rail-item"><span>${escHtml(tr('col.status'))}</span><div class="kpi-rail-val"><strong>—</strong></div></div></div>`;
      }
      if (!isSolved) {
        const viols = rec.security_report?.violations || [];
        return `<div class="kpi-rail-head"><h2>${escHtml(tr('out.eval_single'))}</h2><span class="pill pill-danger">NOT SOLVED</span></div>
          <div class="kpi-rail-list">
            <div class="kpi-rail-item is-danger"><span>${escHtml(tr('col.status'))}</span><div class="kpi-rail-val"><strong>${escHtml(rec.status)}</strong><small>${Number(rec.elapsed_seconds || 0).toFixed(1)}s</small></div></div>
            <div class="kpi-rail-item"><span>Solver</span><div class="kpi-rail-val"><strong>${escHtml((rec.solver || 'highs').toUpperCase())}</strong></div></div>
            ${viols.length ? `<div class="kpi-rail-item is-danger"><span>ALERT</span><div class="kpi-rail-viol">${escHtml(viols[0])}</div></div>` : ''}
          </div>`;
      }
      const secPass = Boolean(rec.security_report?.passed);
      const secViols = rec.security_report?.violations || [];
      const flexKwh = Number(em?.total_flexible_load_kwh || 0);
      const renPen = Number(em?.renewable_penetration_pct || 0);
      const renUtil = Number(em?.renewable_utilization_pct || 0);
      const zeroRatio = Number(em?.zero_diesel_ratio_pct || 0);
      const coordLabel = cm.parent_module === 'weekly' ? 'L1' : 'L2';
      const socErr = Number(cm.terminal_soc_err_pct || 0);
      const h2Err = Number(cm.terminal_h2_err_kg || 0);
      const dgMae = Number(cm.diesel_mae_kw || 0);
      return `<div class="kpi-rail-head"><h2>${escHtml(tr('out.eval_single'))}</h2><span class="pill ${secPass ? 'pill-ok' : 'pill-danger'}" title="${escHtml(secViols.join('；'))}">${secPass ? 'PASS' : `ALERT(${secViols.length})`}</span></div>
        <div class="kpi-rail-list">
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.load_flex'))}</span><div class="kpi-rail-val"><strong>${totalLoadKwh.toFixed(1)}</strong><small>/ ${flexKwh.toFixed(0)} kWh</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.ren_kwh'))}</span><div class="kpi-rail-val"><strong>${em.total_renewable_used_kwh.toFixed(1)}</strong><small>kWh</small></div></div>
          <div class="kpi-rail-item is-accent"><span>${escHtml(tr('kpi.pen_util'))}</span><div class="kpi-rail-val"><strong>${renPen.toFixed(1)}%</strong><small>/ ${renUtil.toFixed(1)}%</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.diesel'))}</span><div class="kpi-rail-val"><strong>${rec.fuel_summary.total_liters.toFixed(2)}</strong><small>L (${em.diesel_generation_kwh.toFixed(0)}kWh)</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.curt_zero'))}</span><div class="kpi-rail-val"><strong>${em.total_renewable_curtailed_kwh.toFixed(1)}</strong><small>kWh · ${zeroRatio.toFixed(0)}%</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.cost'))}</span><div class="kpi-rail-val"><strong>¥${Number(em.operating_cost_cny || 0).toFixed(1)}</strong><small>${Number(rec.elapsed_seconds || 0).toFixed(1)}s</small></div></div>
          ${cm.linked ? `<div class="kpi-rail-item"><span>← ${coordLabel} <span class="pill pill-info">MAE ${dgMae.toFixed(1)}kW</span></span><div class="kpi-rail-val"><strong>SOC ${socErr >= 0 ? '+' : ''}${socErr.toFixed(1)}%</strong><small>H₂ ${h2Err >= 0 ? '+' : ''}${h2Err.toFixed(1)}kg</small></div></div>` : ''}
          ${!secPass && secViols.length ? `<div class="kpi-rail-item is-danger"><span>ALERT</span><div class="kpi-rail-viol">${escHtml(secViols[0])}</div></div>` : ''}
        </div>`;
    };

    const buildCompareRailHtml = (cmpData) => {
      const sum = cmpData?.evaluation_summary || {};
      const validCnt = Number(sum.valid_count || 0);
      const totalCnt = Number(sum.total_count || 0);
      if (!validCnt) {
        return `<div class="kpi-rail-head"><h2>${escHtml(tr('out.eval_compare'))}</h2><span class="pill pill-danger">0 / ${totalCnt}</span></div>
          <div class="kpi-rail-list"><div class="kpi-rail-item"><span>${escHtml(tr('col.status'))}</span><div class="kpi-rail-val"><strong>—</strong></div></div></div>`;
      }
      const saveL = Number(sum.max_diesel_saving_liters || 0);
      const savePct = Number(sum.max_diesel_saving_pct || 0);
      return `<div class="kpi-rail-head"><h2>${escHtml(tr('out.eval_compare'))}</h2><span class="pill pill-ok">${validCnt} / ${totalCnt}</span></div>
        <div class="kpi-rail-list">
          <div class="kpi-rail-item is-accent"><span>${escHtml(tr('kpi.best_diesel'))}</span><div class="kpi-rail-val"><strong class="kpi-rail-mode" title="${escHtml(sum.best_diesel_mode_name)}">${escHtml(sum.best_diesel_mode_name)}</strong></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.min_diesel'))}</span><div class="kpi-rail-val"><strong>${Number(sum.best_diesel_liters || 0).toFixed(2)}</strong><small>L</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.save_vs_base'))}</span><div class="kpi-rail-val"><strong class="${saveL > 0.05 ? 'delta-good' : ''}">-${saveL.toFixed(2)}</strong><small>L (${savePct.toFixed(1)}%)</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.best_ren'))}</span><div class="kpi-rail-val"><strong class="kpi-rail-mode" title="${escHtml(sum.best_renewable_mode_name)}">${escHtml(sum.best_renewable_mode_name)}</strong></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.pen_util'))}</span><div class="kpi-rail-val"><strong>${Number(sum.best_renewable_util_pct || 0).toFixed(1)}%</strong><small>/ ${Number(sum.best_renewable_pen_pct || 0).toFixed(1)}%</small></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.min_cost'))}</span><div class="kpi-rail-val"><strong>¥${Number(sum.lowest_cost_cny || 0).toFixed(1)}</strong></div></div>
          <div class="kpi-rail-item"><span>${escHtml(tr('kpi.baseline'))}</span><div class="kpi-rail-val"><strong class="kpi-rail-mode" title="${escHtml(sum.baseline_mode_name)}">${escHtml(sum.baseline_mode_name || '—')}</strong></div></div>
        </div>`;
    };

    main.innerHTML = `
      <div class="output-layout">
        <div class="output-main-col">
          <div class="panel" id="out-top-panel">
            <div class="panel-head">
              <div class="inline-tools">
                <div class="seg-group" id="out-view-seg">
                  <button class="seg ${st.outputView === 'single' ? 'active' : ''}" data-ov="single">${escHtml(tr('out.single'))}</button>
                  <button class="seg ${st.outputView === 'compare' ? 'active' : ''}" data-ov="compare">${escHtml(tr('out.compare'))}</button>
                </div>
                <div id="out-extra-tools" class="inline-tools"></div>
              </div>
              <div class="inline-tools">
                <span id="solve-elapsed-pill" class="pill pill-info" hidden>00:00</span>
                <button id="btn-out-png" class="btn btn-xs" title="${escHtml(tr('btn.png'))}">PNG</button>
                <button id="btn-out-run" class="btn btn-primary btn-xs">${escHtml(tr('btn.rerun'))}</button>
                <button id="btn-out-batch" class="btn btn-xs">${escHtml(tr('btn.run_all'))}</button>
              </div>
            </div>
            <div id="solve-progress-track" class="solve-progress-track"><div id="solve-progress-bar" class="solve-progress-bar"></div></div>
            <div class="canvas-wrap"><canvas id="cv-output"></canvas></div>
          </div>
          <div class="h-resizer" data-split-key="mod_${modName}_output" data-default-top="56"></div>
          <div class="panel" id="out-bot-panel">
            <div class="panel-head">
              <h2 id="out-tbl-title">${escHtml(tr('out.detail'))}</h2>
              <div id="out-tbl-tools" class="inline-tools"></div>
            </div>
            <div class="table-wrap" id="out-tbl-host"></div>
          </div>
        </div>
        <aside class="output-kpi-rail" id="out-kpi-rail" aria-label="${escHtml(tr('out.eval_single'))}">${buildSingleRailHtml()}</aside>
      </div>
    `;

    const exportDispatchCsv = () => {
      if (!isSolved || !rec?.dispatch?.length) return;
      const dtH = rec.interval_minutes > 0 ? rec.interval_minutes / 60 : 1;
      const header = 'step,total_load_kw,flex_kw,wind_kw,pv_kw,renewable_kw,diesel_kw,battery_net_kw,soc_pct,electrolyzer_kw,h2_prod_kg_h,fuel_cell_kw,h2_cons_kg_h,h2_level_kg,curtailment_kw,fuel_lph';
      const lines = [header];
      rec.dispatch.forEach((r) => {
        const flKw = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
        const load = Number(r.demand_kw || 0) + flKw;
        const w = Number(r.renewables?.wind || 0), pv = Number(r.renewables?.pv || 0);
        const ren = r.renewable_total_kw !== undefined ? Number(r.renewable_total_kw) : (w + pv);
        const curt = Object.values(r.renewable_curtailment || {}).reduce((a, v) => a + Number(v || 0), 0);
        const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
        const lph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
        const bats = Object.values(r.batteries || {});
        const batNet = bats.reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
        const socPct = r.battery_soc_weighted_pct !== undefined ? Number(r.battery_soc_weighted_pct) : (bats.length ? bats.reduce((a, b) => a + Number(b.soc_pct || 0), 0) / bats.length : 0);
        const h2s = Object.values(r.hydrogen || {});
        const ely = h2s.reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
        const fc = h2s.reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
        const prodR = h2s.reduce((a, h) => a + Number(h.h2_prod_rate_kg_h ?? (Number(h.h2_produced_kg || 0) / dtH)), 0);
        const consR = h2s.reduce((a, h) => a + Number(h.h2_cons_rate_kg_h ?? (Number(h.h2_consumed_kg || 0) / dtH)), 0);
        const h2Kg = h2s[0] ? Number(h2s[0].level_kg) : 0;
        lines.push([r.step, load.toFixed(2), flKw.toFixed(2), w.toFixed(2), pv.toFixed(2), ren.toFixed(2), dg.toFixed(2), batNet.toFixed(2), socPct.toFixed(2), ely.toFixed(2), prodR.toFixed(4), fc.toFixed(2), consR.toFixed(4), h2Kg.toFixed(3), curt.toFixed(2), lph.toFixed(3)].join(','));
      });
      const blob = new Blob(['\uFEFF' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${modName}_${st.modeId}_${rec.run_id || 'dispatch'}.csv`;
      a.click();
      URL.revokeObjectURL(a.href);
      toast(tr('toast.csv_done'), 'ok');
    };

    const drawOutput = async () => {
      const C = window.ScheduleCharts, P = pal();
      const railEl = $('#out-kpi-rail');
      if (st.outputView === 'single') {
        if (railEl) railEl.innerHTML = buildSingleRailHtml();
        const zoomHtml = (modName === 'weekly' && isSolved && rec.dispatch.length >= 144)
          ? `<div class="seg-group" id="out-zoom-seg">
              <button class="seg ${st.weeklyZoom === 'all' ? 'active' : ''}" data-wz="all">${escHtml(tr('out.all_week'))}</button>
              <button class="seg ${st.weeklyZoom === 'd12' ? 'active' : ''}" data-wz="d12">D1-D2</button>
              <button class="seg ${st.weeklyZoom === 'd34' ? 'active' : ''}" data-wz="d34">D3-D4</button>
              <button class="seg ${st.weeklyZoom === 'd57' ? 'active' : ''}" data-wz="d57">D5-D7</button>
            </div>`
          : '';
        $('#out-extra-tools').innerHTML = `
          <div class="seg-group" id="out-chart-seg">
            <button class="seg ${st.outputChartTab === 'power' ? 'active' : ''}" data-oc="power">${escHtml(tr('out.power'))}</button>
            <button class="seg ${st.outputChartTab === 'hydrogen' ? 'active' : ''}" data-oc="hydrogen">${escHtml(tr('out.hydrogen'))}</button>
          </div>
          ${zoomHtml}
          ${cm.linked ? `<label class="mono-dim" style="display:inline-flex;align-items:center;gap:4px;cursor:pointer"><input type="checkbox" id="chk-parent-ref" ${st.showParentRef ? 'checked' : ''}>${escHtml(tr('out.parent_ref'))}</label>` : ''}`;

        $$('#out-chart-seg .seg').forEach((b) => {
          b.onclick = () => {
            st.outputChartTab = b.dataset.oc;
            $$('#out-chart-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
            drawOutput();
          };
        });
        $$('#out-zoom-seg .seg').forEach((b) => {
          b.onclick = () => {
            st.weeklyZoom = b.dataset.wz;
            $$('#out-zoom-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
            drawOutput();
          };
        });
        const refChk = $('#chk-parent-ref');
        if (refChk) refChk.onchange = (e) => { st.showParentRef = e.target.checked; drawOutput(); };

        const statusSuffix = !rec
          ? tr('rail.idle')
          : (!isSolved
            ? `NOT SOLVED (${rec.status})`
            : `${rec.horizon_steps} × ${rec.interval_minutes}m${cm.linked ? ` · ← ${cm.parent_run_id}` : ''}`);
        $('#out-tbl-title').textContent = `${tr('out.detail')}（${statusSuffix}）`;
        if (!isSolved) {
          const emptyMsg = rec
            ? `NOT SOLVED (${rec.status} · ${Number(rec.elapsed_seconds || 0).toFixed(1)}s)`
            : tr('rail.idle');
          C.drawLine($('#cv-output'), { series: [], emptyText: emptyMsg });
          $('#out-tbl-tools').innerHTML = '';
          const viols = rec?.security_report?.violations || [];
          $('#out-tbl-host').innerHTML = viols.length
            ? `<div style="padding:14px;color:var(--danger);font-size:12px">${viols.map((v) => `<div>• ${escHtml(v)}</div>`).join('')}</div>`
            : '<div style="padding:18px;color:var(--text-secondary)">—</div>';
          return;
        }

        const fullS = C.rowsMetrics(rec.dispatch, rec.interval_minutes);
        let zStart = 0, zEnd = fullS.labels.length;
        if (modName === 'weekly' && fullS.labels.length >= 144) {
          if (st.weeklyZoom === 'd12') { zStart = 0; zEnd = 48; }
          else if (st.weeklyZoom === 'd34') { zStart = 48; zEnd = 96; }
          else if (st.weeklyZoom === 'd57') { zStart = 96; zEnd = fullS.labels.length; }
        }
        const sl = (arr) => (arr ? arr.slice(zStart, zEnd) : []);

        if (st.outputChartTab === 'power') {
          const leftSeries = [
            { label: tr('col.load'), values: sl(fullS.load), color: P.load, width: 2.0, unit: 'kW' },
            { label: tr('col.ren'), values: sl(fullS.renewable), color: P.ok, width: 1.9, area: true, unit: 'kW' },
            { label: tr('col.dg'), values: sl(fullS.diesel), color: P.diesel, width: 2.0, unit: 'kW' },
            { label: tr('col.bess'), values: sl(fullS.batNet), color: P.bess, width: 1.7, dashed: true, unit: 'kW' },
            { label: tr('col.wind'), values: sl(fullS.wind), color: P.wind, width: 1.4, unit: 'kW', hiddenByDefault: true },
            { label: tr('col.pv'), values: sl(fullS.pv), color: P.pv, width: 1.4, unit: 'kW', hiddenByDefault: true },
          ];
          if (fullS.flexAll.some((v) => v > 0.01)) {
            leftSeries.push({ label: tr('col.flex'), values: sl(fullS.flexAll), color: P.ely, width: 1.5, dashed: true, unit: 'kW', hiddenByDefault: true });
          }
          if (st.showParentRef && cm.ref_diesel_kw?.length === fullS.diesel.length) {
            leftSeries.push({ label: `${tr('col.dg')} Ref`, values: sl(cm.ref_diesel_kw), color: P.warn, width: 1.4, dashed: true, unit: 'kW' });
          }
          const rightSeries = [
            { label: 'SOC', values: sl(fullS.soc), color: P.bess, width: 2.0, unit: '%' },
          ];
          if (st.showParentRef && cm.ref_soc_pct?.length === fullS.soc.length) {
            rightSeries.push({ label: 'SOC Ref', values: sl(cm.ref_soc_pct), color: P.warn, width: 1.5, dashed: true, unit: '%' });
          }
          C.drawCoupledCorridor($('#cv-output'), {
            chartKey: `${modName}_${st.modeId}_power`,
            leftUnit: 'kW',
            rightUnit: '%',
            labels: sl(fullS.labels),
            leftSeries,
            rightSeries,
          });
        } else {
          const leftSeries = [
            { label: tr('col.ely'), values: sl(fullS.ely), color: P.ely, width: 2.0, area: true, unit: 'kW' },
            { label: tr('col.fc'), values: sl(fullS.fc), color: P.fc, width: 2.0, area: true, unit: 'kW' },
          ];
          const rightSeries = [
            { label: tr('col.h2_lvl'), values: sl(fullS.h2), color: P.bess, width: 2.1, unit: 'kg' },
            { label: tr('col.h2_prod'), values: sl(fullS.h2ProdRate), color: P.wind, width: 1.6, dashed: true, unit: 'kg/h' },
            { label: tr('col.h2_cons'), values: sl(fullS.h2ConsRate), color: P.diesel, width: 1.6, dashed: true, unit: 'kg/h' },
          ];
          if (st.showParentRef && cm.ref_h2_kg?.length === fullS.h2.length) {
            rightSeries.push({ label: 'H₂ Ref', values: sl(cm.ref_h2_kg), color: P.warn, width: 1.5, dashed: true, unit: 'kg' });
          }
          C.drawCoupledCorridor($('#cv-output'), {
            chartKey: `${modName}_${st.modeId}_h2`,
            leftUnit: 'kW',
            rightUnit: 'kg',
            labels: sl(fullS.labels),
            leftSeries,
            rightSeries,
          });
        }

        const totalPages = Math.max(1, Math.ceil(rec.dispatch.length / st.pageSize));
        st.outPage = Math.min(st.outPage, totalPages - 1);
        $('#out-tbl-tools').innerHTML = `
          <button class="btn btn-xs" id="btn-out-csv">${escHtml(tr('btn.csv'))}</button>
          <button class="btn btn-xs" id="pg-prev">‹</button>
          <span class="mono-dim">${st.outPage + 1} / ${totalPages}</span>
          <button class="btn btn-xs" id="pg-next">›</button>`;
        $('#btn-out-csv').onclick = exportDispatchCsv;
        $('#pg-prev').onclick = () => { st.outPage = Math.max(0, st.outPage - 1); drawOutput(); };
        $('#pg-next').onclick = () => { st.outPage = Math.min(totalPages - 1, st.outPage + 1); drawOutput(); };

        const dtH = rec.interval_minutes > 0 ? rec.interval_minutes / 60 : 1;
        const slice = rec.dispatch.slice(st.outPage * st.pageSize, (st.outPage + 1) * st.pageSize);
        $('#out-tbl-host').innerHTML = `<table class="data-table">
          <thead><tr>
            <th>${escHtml(tr('col.step'))}</th><th class="num">${escHtml(tr('col.load'))}</th><th class="num">${escHtml(tr('col.flex'))}</th>
            <th class="num">${escHtml(tr('col.wind'))}</th><th class="num">${escHtml(tr('col.pv'))}</th>
            <th class="num">${escHtml(tr('col.ren'))}</th><th class="num">${escHtml(tr('col.dg'))}</th><th class="num">${escHtml(tr('col.bess'))}</th>
            <th class="num">SOC(%)</th><th class="num">${escHtml(tr('col.ely'))}</th><th class="num">${escHtml(tr('col.h2_prod'))}</th>
            <th class="num">${escHtml(tr('col.fc'))}</th><th class="num">${escHtml(tr('col.h2_cons'))}</th>
            <th class="num">${escHtml(tr('col.h2_lvl'))}</th><th class="num">${escHtml(tr('col.curt'))}</th><th class="num">${escHtml(tr('col.fuel'))}</th>
          </tr></thead>
          <tbody>${slice.map((r) => {
            const flKw = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
            const load = Number(r.demand_kw || 0) + flKw;
            const w = Number(r.renewables?.wind || 0), pv = Number(r.renewables?.pv || 0);
            const ren = r.renewable_total_kw !== undefined ? Number(r.renewable_total_kw) : (w + pv);
            const curt = Object.values(r.renewable_curtailment || {}).reduce((a, v) => a + Number(v || 0), 0);
            const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
            const lph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
            const bats = Object.values(r.batteries || {});
            const batNet = bats.reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
            const socPct = r.battery_soc_weighted_pct !== undefined
              ? Number(r.battery_soc_weighted_pct)
              : (bats.length ? bats.reduce((a, b) => a + Number(b.soc_pct || 0), 0) / bats.length : null);
            const h2s = Object.values(r.hydrogen || {});
            const ely = h2s.reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
            const fc = h2s.reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
            const prodR = h2s.reduce((a, h) => a + Number(h.h2_prod_rate_kg_h ?? (Number(h.h2_produced_kg || 0) / dtH)), 0);
            const consR = h2s.reduce((a, h) => a + Number(h.h2_cons_rate_kg_h ?? (Number(h.h2_consumed_kg || 0) / dtH)), 0);
            const h2Kg = h2s[0] ? Number(h2s[0].level_kg) : null;
            return `<tr>
              <td class="mono-dim">T${r.step}</td><td class="num">${load.toFixed(1)}</td><td class="num">${flKw.toFixed(1)}</td>
              <td class="num">${w.toFixed(1)}</td><td class="num">${pv.toFixed(1)}</td><td class="num">${ren.toFixed(1)}</td>
              <td class="num">${dg.toFixed(1)}</td><td class="num">${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)}</td>
              <td class="num">${socPct !== null ? socPct.toFixed(1) : '—'}</td>
              <td class="num">${ely.toFixed(1)}</td><td class="num">${prodR.toFixed(3)}</td>
              <td class="num">${fc.toFixed(1)}</td><td class="num">${consR.toFixed(3)}</td>
              <td class="num">${h2Kg !== null ? h2Kg.toFixed(2) : '—'}</td><td class="num">${curt.toFixed(1)}</td>
              <td class="num">${lph.toFixed(2)}</td>
            </tr>`;
          }).join('')}</tbody></table>`;
      } else {
        const baseOpts = `<option value="">${escHtml(tr('out.auto_base'))}</option>` + st.modes.map((m) => `<option value="${escHtml(m.mode_id)}" ${st.compareBaseline === m.mode_id ? 'selected' : ''}>${escHtml(tr('out.base_prefix'))}${escHtml(m.name)}</option>`).join('');
        $('#out-extra-tools').innerHTML = `
          <div class="seg-group" id="cmp-mode-seg">
            <button class="seg ${st.compareChartMode === 'line' ? 'active' : ''}" data-cm="line">${escHtml(tr('out.chart_line'))}</button>
            <button class="seg ${st.compareChartMode === 'bar' ? 'active' : ''}" data-cm="bar">${escHtml(tr('out.chart_bar'))}</button>
          </div>
          <div class="cmp-checks">${st.modes.map((m) => `<label><input type="checkbox" data-cmp-id="${m.mode_id}" ${st.compareSelected.includes(m.mode_id) ? 'checked' : ''}>${escHtml(m.name)}</label>`).join('')}</div>
          <select id="cmp-base-sel" class="ctl-select ctl-xs">${baseOpts}</select>
          ${st.compareChartMode === 'line' ? `<select id="cmp-metric-sel" class="ctl-select ctl-xs">${COMPARE_METRICS.map((cmItem) => `<option value="${cmItem.key}" ${st.compareMetric === cmItem.key ? 'selected' : ''}>${cmItem.label}</option>`).join('')}</select>` : ''}`;
        $$('#cmp-mode-seg .seg').forEach((b) => {
          b.onclick = () => {
            st.compareChartMode = b.dataset.cm;
            drawOutput();
          };
        });
        $$('[data-cmp-id]').forEach((cb) => {
          cb.onchange = () => {
            st.compareSelected = $$('[data-cmp-id]:checked').map((x) => x.dataset.cmpId);
            drawOutput();
          };
        });
        $('#cmp-base-sel').onchange = (e) => { st.compareBaseline = e.target.value; drawOutput(); };
        if ($('#cmp-metric-sel')) $('#cmp-metric-sel').onchange = (e) => { st.compareMetric = e.target.value; drawOutput(); };

        st.compareData = await api(`/api/modules/${modName}/compare`, {
          method: 'POST',
          body: JSON.stringify({
            mode_ids: st.compareSelected,
            baseline_mode_id: st.compareBaseline || null,
          }),
        });
        if (railEl) railEl.innerHTML = buildCompareRailHtml(st.compareData);

        const items = st.compareData.items || [];
        const baseItem = items.find((x) => x.mode_id === st.compareData.baseline_mode_id);
        $('#out-tbl-title').textContent = `${tr('out.cmp_table')}（${tr('out.base_prefix')}${baseItem ? baseItem.mode_name : (st.compareData.baseline_mode_id || '—')}）`;
        const validCnt = items.filter((x) => x.valid_for_compare).length;
        $('#out-tbl-tools').innerHTML = `<span class="mono-dim">${validCnt} / ${items.length}</span>`;

        if (!items.length) {
          C.drawLine($('#cv-output'), { series: [], emptyText: tr('rail.idle') });
          $('#out-tbl-host').innerHTML = '<div style="padding:18px;color:var(--text-secondary)">—</div>';
          return;
        }

        const chartItems = items.filter((it) => it.status === 'solved');
        if (st.compareChartMode === 'bar') {
          C.drawGroupedBars($('#cv-output'), {
            unit: 'L / ×10¥ / ×10kWh',
            groups: chartItems.map((it) => it.mode_name),
            series: [
              { label: '柴油 (L)', color: P.diesel, values: chartItems.map((it) => it.diesel_liters) },
              { label: '成本 (×10¥)', color: P.pv, values: chartItems.map((it) => Number(it.operating_cost_cny || 0) / 10) },
              { label: '绿电 (×10kWh)', color: P.ok, values: chartItems.map((it) => Number(it.renewable_used_kwh || 0) / 10) },
              { label: '弃电 (kWh)', color: P.bess, values: chartItems.map((it) => Number(it.curtailment_kwh || 0)) },
            ],
            emptyText: tr('rail.idle'),
          });
        } else {
          const colors = [P.wind, P.fc, P.diesel, P.pv, P.bess, P.ely];
          const seriesList = chartItems.map((it, idx) => ({
            label: it.mode_name,
            values: st.compareData.series?.[it.mode_id]?.[st.compareMetric] || [],
            color: colors[idx % colors.length],
            width: 2.0,
          }));
          const metaMetric = COMPARE_METRICS.find((x) => x.key === st.compareMetric) || { unit: '' };
          C.drawLine($('#cv-output'), {
            unit: metaMetric.unit,
            zeroBase: st.compareMetric !== 'battery_net_kw',
            series: seriesList,
            emptyText: tr('rail.idle'),
          });
        }

        $('#out-tbl-host').innerHTML = `<table class="data-table">
          <thead><tr>
            <th>${escHtml(tr('col.mode'))}</th><th class="num">${escHtml(tr('col.load'))}(kWh)</th><th class="num">${escHtml(tr('col.flex'))}(kWh)</th>
            <th class="num">${escHtml(tr('col.ren'))}(kWh)</th><th class="num">${escHtml(tr('kpi.pen_util'))}</th>
            <th class="num">${escHtml(tr('col.dg'))}(L)</th><th class="num">ΔL (%)</th>
            <th class="num">${escHtml(tr('col.curt'))}(kWh)</th><th class="num">${escHtml(tr('kpi.cost'))}(¥)</th>
            <th class="num">${escHtml(tr('col.h2_prod'))}(kg)</th><th class="num">${escHtml(tr('col.coord'))}</th>
            <th class="num">${escHtml(tr('col.elapsed'))}</th><th>${escHtml(tr('col.status'))}</th>
          </tr></thead>
          <tbody>${items.map((it) => {
            const okRun = it.status === 'solved';
            const dCls = okRun && it.delta_diesel_liters < -0.1 ? 'delta-good' : (okRun && it.delta_diesel_liters > 0.1 ? 'delta-bad' : '');
            const saveTxt = okRun
              ? `${it.delta_diesel_liters > 0 ? '+' : ''}${it.delta_diesel_liters.toFixed(2)} (${it.diesel_saving_vs_baseline_pct > 0 ? '-' : ''}${Math.abs(it.diesel_saving_vs_baseline_pct).toFixed(1)}%)`
              : '—';
            const coordTxt = it.coordination_linked
              ? `SOC ${Number(it.coordination_soc_err_pct || 0) >= 0 ? '+' : ''}${Number(it.coordination_soc_err_pct || 0).toFixed(1)}%`
              : '—';
            const badgeHtml = !okRun
              ? `<span class="pill pill-danger" title="${escHtml((it.security_violations || []).join('；'))}">NOT SOLVED</span>`
              : `<span class="pill ${it.security_passed ? 'pill-ok' : 'pill-danger'}" title="${escHtml((it.security_violations || []).join('；'))}">${it.security_passed ? 'PASS' : 'ALERT'}</span>`;
            return `<tr class="${it.mode_id === st.modeId ? 'selected' : ''} ${okRun ? '' : 'row-invalid'}">
              <td><strong>${escHtml(it.mode_name)}</strong> ${it.mode_id === st.compareData.baseline_mode_id ? '<span class="pill pill-info">BASE</span>' : ''}</td>
              <td class="num">${okRun ? Number(it.total_load_kwh || 0).toFixed(1) : '—'}</td>
              <td class="num" title="${okRun ? `${Number(it.flexible_load_min_kw || 0).toFixed(1)}~${Number(it.flexible_load_max_kw || 0).toFixed(1)} kW` : ''}">${okRun ? Number(it.flexible_load_kwh || 0).toFixed(1) : '—'}</td>
              <td class="num">${okRun ? Number(it.renewable_used_kwh || 0).toFixed(1) : '—'}</td>
              <td class="num">${okRun ? `${Number(it.renewable_penetration_pct || 0).toFixed(1)}% / ${Number(it.renewable_utilization_pct || 0).toFixed(1)}%` : '—'}</td>
              <td class="num">${okRun ? it.diesel_liters.toFixed(2) : '—'}</td>
              <td class="num ${dCls}">${saveTxt}</td>
              <td class="num">${okRun ? it.curtailment_kwh.toFixed(1) : '—'}</td>
              <td class="num">${okRun ? `¥${Number(it.operating_cost_cny || 0).toFixed(1)}` : '—'}</td>
              <td class="num">${okRun ? it.hydrogen_produced_kg.toFixed(2) : '—'}</td>
              <td class="num mono-dim">${coordTxt}</td>
              <td class="num">${it.elapsed_seconds.toFixed(2)}</td>
              <td>${badgeHtml}</td>
            </tr>`;
          }).join('')}</tbody></table>`;
      }
    };

    $$('#out-view-seg .seg').forEach((b) => {
      b.onclick = () => {
        st.outputView = b.dataset.ov;
        $$('#out-view-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
        drawOutput();
      };
    });
    $('#btn-out-png').onclick = () => {
      const cv = $('#cv-output');
      if (!cv) return;
      const a = document.createElement('a');
      a.href = cv.toDataURL('image/png');
      a.download = `${modName}_${st.modeId}_${st.outputView}_${st.outputChartTab}.png`;
      a.click();
      toast(tr('toast.png_done'), 'ok');
    };
    $('#btn-out-run').onclick = () => withBusy($('#btn-out-run'), async () => {
      try {
        setSolveProgress(15, true);
        toast(`正在求解 [${st.currentMode.name}]…`);
        const runRes = await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/run`, { method: 'POST' });
        setSolveProgress(100, false);
        await loadModes(st.modeId);
        notifyParent('schedule:data-changed');
        if (runRes?.status !== 'solved') {
          toast('求解未在时限内收敛，已拦截空解', 'danger');
        } else if (!runRes?.security_report?.passed) {
          toast('求解完成，但存在安全校核告警', 'warn');
        } else {
          toast('求解完成 · PASS', 'ok');
        }
      } catch (e) {
        setSolveProgress(0, false);
        toast(e.message, 'danger');
      }
    });
    const ensureOutputBatchStream = () => {
      openLogStream((entry) => {
        const pct = progressFromLogMessage(entry.message);
        if (pct !== null) setSolveProgress(pct, true);
        if (entry.event === 'batch_completed') {
          setSolveProgress(100, false);
          closeLogStream();
          st.outputView = 'compare';
          loadModes(st.modeId);
          notifyParent('schedule:data-changed');
          toast('批量求解与评价对比完成', 'ok');
        } else if (entry.event === 'run_failed' && entry.mode_id === '__batch__') {
          setSolveProgress(0, false);
          closeLogStream();
          toast(entry.message, 'danger');
        }
      });
    };

    $('#btn-out-batch').onclick = () => withBusy($('#btn-out-batch'), async () => {
      try {
        setSolveProgress(10, true);
        ensureOutputBatchStream();
        const job = await api(`/api/modules/${modName}/batch-run-async`, {
          method: 'POST',
          body: JSON.stringify({ mode_ids: st.modes.map((m) => m.mode_id) }),
        });
        toast(job.deduplicated ? tr('toast.busy') : tr('toast.batch_started'), job.deduplicated ? 'warn' : 'info');
      } catch (e) {
        setSolveProgress(0, false);
        closeLogStream();
        toast(e.message, 'danger');
      }
    });

    activeRedraw = () => drawOutput();
    window.ScheduleTheme?.initVerticalSplitters(() => drawOutput());
    await drawOutput();
  }

  /* ==================== 子页 4：控制与日志（本模块独立发布/暂停/回退 + SSE 实时计算日志 + 历史运行记录） ==================== */
  async function renderLogsPage() {
    closeLogStream();
    const main = $('#mod-main');
    const modeOpts = `<option value="">全部模式</option>` + st.modes.map((m) => `<option value="${m.mode_id}" ${st.logModeFilter === m.mode_id ? 'selected' : ''}>${escHtml(m.name)}</option>`).join('');

    main.innerHTML = `
      <div class="inline-live-bar" style="margin-bottom:6px">
        <div class="inline-tools">
          <strong>${meta.title} · 独立控制</strong>
          <span id="mod-ctrl-badge" class="pill pill-info">—</span>
          <span id="mod-ctrl-pub" class="mono-dim">发布: —</span>
        </div>
        <div class="inline-tools">
          <button id="btn-mod-pause" class="btn btn-xs">暂停自动</button>
          <button id="btn-mod-resume" class="btn btn-xs">恢复自动</button>
          <button id="btn-mod-publish" class="btn btn-primary btn-xs">发布当前模式</button>
          <button id="btn-mod-rollback" class="btn btn-danger btn-xs">版本回退</button>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <div class="inline-tools">
            <h2>${meta.title} · 实时计算日志与审计流</h2>
            <span id="live-conn-pill" class="live-pill"><i class="live-dot"></i>LIVE SSE</span>
            <span id="log-count" class="mono-dim">—</span>
          </div>
          <div class="inline-tools">
            <select id="log-mode-filter" class="ctl-select ctl-xs">${modeOpts}</select>
            <select id="log-lvl-filter" class="ctl-select ctl-xs">
              <option value="">全部级别</option>
              <option value="INFO" ${st.logLevelFilter === 'INFO' ? 'selected' : ''}>INFO</option>
              <option value="WARN" ${st.logLevelFilter === 'WARN' ? 'selected' : ''}>WARN</option>
              <option value="ERROR" ${st.logLevelFilter === 'ERROR' ? 'selected' : ''}>ERROR</option>
            </select>
            <input id="log-search" class="ctl-input ctl-xs" type="text" placeholder="过滤关键字/运行ID" value="${escHtml(st.logKeyword)}" style="width:130px">
            <label class="mono-dim" style="display:inline-flex;align-items:center;gap:4px;cursor:pointer"><input type="checkbox" id="chk-autoscroll" ${st.autoScrollLog ? 'checked' : ''}>自动滚底</label>
            <button id="btn-log-run" class="btn btn-primary btn-xs">启动实时计算</button>
            <button id="btn-log-refresh" class="btn btn-xs">刷新</button>
          </div>
        </div>
        <div class="log-console" id="logs-console"></div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_logs" data-default-top="56"></div>
      <div class="panel">
        <div class="panel-head">
          <div class="inline-tools">
            <h2>${meta.title} · 历史运行记录</h2>
            ${st.logRunFilter ? `<button id="btn-clr-run" class="btn btn-xs">清除筛选: ${escHtml(st.logRunFilter)}</button>` : ''}
          </div>
          <a href="${subUrl(modName, 'output')}" class="btn btn-xs">查看输出结果 ›</a>
        </div>
        <div class="table-wrap" id="runs-host"></div>
      </div>
    `;

    const refreshControlBar = async () => {
      try {
        const ctrl = await api(`/api/modules/${modName}/control`);
        const b = $('#mod-ctrl-badge');
        if (b) {
          b.textContent = ctrl.auto_enabled ? 'AUTO: ON' : 'AUTO: PAUSED';
          b.className = `pill ${ctrl.auto_enabled ? 'pill-ok' : 'pill-warn'}`;
        }
        const pub = $('#mod-ctrl-pub');
        if (pub) pub.textContent = `发布: ${ctrl.published_run_id || '—'} · 最新: ${ctrl.last_executed_run_id || '—'}`;
      } catch (_) { /* ignore */ }
    };

    const runCtrlAction = async (act) => {
      try {
        const q = act === 'publish' && st.modeId ? `?mode_id=${encodeURIComponent(st.modeId)}` : '';
        await api(`/api/modules/${modName}/control/${act}${q}`, { method: 'POST' });
        await refreshControlBar();
        notifyParent('schedule:data-changed');
        toast(`${meta.title} 控制操作 [${act}] 已生效`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };

    $('#btn-mod-pause').onclick = () => runCtrlAction('pause');
    $('#btn-mod-resume').onclick = () => runCtrlAction('resume');
    $('#btn-mod-publish').onclick = () => runCtrlAction('publish');
    $('#btn-mod-rollback').onclick = () => showModal({
      title: `回退 ${meta.title} 发布版本`,
      danger: true,
      bodyHtml: `<div>确认撤销 <strong>${meta.title}</strong> 当前已发布的计划版本？不影响其他调度层级。</div>`,
      onOk: () => runCtrlAction('rollback'),
    });
    await refreshControlBar();

    const matchesFilter = (l) => {
      if (st.logModeFilter && l.mode_id !== st.logModeFilter) return false;
      if (st.logLevelFilter && l.level !== st.logLevelFilter) return false;
      if (st.logRunFilter && l.run_id !== st.logRunFilter) return false;
      if (st.logKeyword) {
        const kw = st.logKeyword.toLowerCase();
        const hay = `${l.event || ''} ${l.message || ''} ${l.run_id || ''} ${l.mode_id || ''}`.toLowerCase();
        if (!hay.includes(kw)) return false;
      }
      return true;
    };

    const logLineHtml = (l) => `<div class="log-line lvl-${escHtml(l.level)}">
      <span class="log-ts">${fmtTime(l.created_at)}</span>
      <span><span class="pill ${l.level === 'ERROR' ? 'pill-danger' : l.level === 'WARN' ? 'pill-warn' : 'pill-info'}">${escHtml(l.level)}</span></span>
      <span class="log-mod" title="${escHtml(l.mode_id || '')} · ${escHtml(l.event || '')}">${escHtml(l.mode_id || '—')}</span>
      <span class="log-msg">${escHtml(l.message)}</span>
    </div>`;

    const paintLogs = () => {
      const box = $('#logs-console');
      if (!box) return;
      const visible = st.liveLogs.filter(matchesFilter);
      $('#log-count').textContent = `${visible.length} / ${st.liveLogs.length} 条`;
      box.innerHTML = visible.length
        ? visible.map(logLineHtml).join('')
        : '<div style="padding:16px;color:var(--text-secondary)">暂无匹配日志</div>';
      if (st.autoScrollLog) box.scrollTop = box.scrollHeight;
    };

    const loadRunsAndLogs = async () => {
      const q = st.logModeFilter ? `?mode_id=${encodeURIComponent(st.logModeFilter)}` : '';
      const [runsData, logsData] = await Promise.all([
        api(`/api/modules/${modName}/runs${q}`),
        api(`/api/modules/${modName}/logs${q ? `${q}&limit=200` : '?limit=200'}`),
      ]);
      const runs = runsData.runs || [];
      // 后端默认按 id DESC 返回，控制台按时间正序从旧到新展示更直观
      const logs = (logsData.logs || []).slice().reverse();
      st.liveLogs = logs;
      st.lastLogId = logs.reduce((mx, item) => Math.max(mx, Number(item.id || 0)), st.lastLogId);
      paintLogs();

      $('#runs-host').innerHTML = `<table class="data-table">
        <thead><tr>
          <th>运行编号</th><th>模式</th><th>衔接上级</th>
          <th class="num">负荷(kWh)</th><th class="num">新能源(kWh)</th><th class="num">柴发(kWh)</th>
          <th class="num">柴油(L)</th><th class="num">弃电(kWh)</th><th class="num">成本(¥)</th>
          <th class="num">耗时(s)</th><th>安全</th><th>时间</th>
        </tr></thead>
        <tbody>${runs.map((r) => {
          const okRun = r.status === 'solved';
          const em = r.energy_metrics || {};
          const ld = em.total_load_kwh > 0 ? em.total_load_kwh : ((em.total_demand_kwh || 0) + (em.total_flexible_load_kwh || 0));
          const badge = !okRun
            ? `<span class="pill pill-danger" title="${escHtml((r.security_report?.violations || []).join('；'))}">NOT SOLVED</span>`
            : `<span class="pill ${r.security_report?.passed ? 'pill-ok' : 'pill-danger'}" title="${escHtml((r.security_report?.violations || []).join('；'))}">${r.security_report?.passed ? 'PASS' : 'ALERT'}</span>`;
          return `<tr class="${r.run_id === st.logRunFilter ? 'selected' : ''} ${okRun ? '' : 'row-invalid'}" data-run-pick="${escHtml(r.run_id)}" style="cursor:pointer">
            <td class="mono-dim">${escHtml(r.run_id)}</td>
            <td><strong>${escHtml(r.mode_name)}</strong></td>
            <td class="mono-dim">${r.parent_run_id ? escHtml(r.parent_run_id.slice(0, 14)) : '—'}</td>
            <td class="num">${okRun ? ld.toFixed(1) : '—'}</td>
            <td class="num">${okRun ? Number(em.total_renewable_used_kwh || 0).toFixed(1) : '—'}</td>
            <td class="num">${okRun ? Number(em.diesel_generation_kwh || 0).toFixed(1) : '—'}</td>
            <td class="num">${okRun ? Number(r.fuel_summary?.total_liters || 0).toFixed(2) : '—'}</td>
            <td class="num">${okRun ? Number(em.total_renewable_curtailed_kwh || 0).toFixed(1) : '—'}</td>
            <td class="num">${okRun ? `¥${Number(em.operating_cost_cny || 0).toFixed(1)}` : '—'}</td>
            <td class="num">${Number(r.elapsed_seconds || 0).toFixed(2)}</td>
            <td>${badge}</td>
            <td class="mono-dim">${fmtTime(r.created_at)}</td>
          </tr>`;
        }).join('') || '<tr><td colspan="12">—</td></tr>'}</tbody></table>`;

      $$('tr[data-run-pick]').forEach((tr) => {
        tr.onclick = () => {
          const rid = tr.dataset.runPick;
          st.logRunFilter = st.logRunFilter === rid ? '' : rid;
          renderLogsPage();
        };
      });
    };

    const clrBtn = $('#btn-clr-run');
    if (clrBtn) clrBtn.onclick = () => { st.logRunFilter = ''; renderLogsPage(); };
    $('#log-mode-filter').onchange = (e) => { st.logModeFilter = e.target.value; loadRunsAndLogs(); };
    $('#log-lvl-filter').onchange = (e) => { st.logLevelFilter = e.target.value; paintLogs(); };
    $('#log-search').oninput = (e) => { st.logKeyword = e.target.value.trim(); paintLogs(); };
    $('#chk-autoscroll').onchange = (e) => { st.autoScrollLog = e.target.checked; };
    $('#btn-log-refresh').onclick = loadRunsAndLogs;
    $('#btn-log-run').onclick = async () => {
      try {
        st.logRunFilter = '';
        const job = await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/run-async`, { method: 'POST' });
        st.activeJobId = job.job_id;
        toast(`已启动 [${st.currentMode?.name || st.modeId}] 实时计算，日志流实时更新中`);
      } catch (e) { toast(e.message, 'danger'); }
    };

    window.ScheduleTheme?.initVerticalSplitters();
    await loadRunsAndLogs();

    // 订阅 SSE 实时日志流，毫秒级追加新日志并在计算完成时自动刷新历史运行表
    openLogStream((entry) => {
      if (!st.liveLogs.some((x) => x.id === entry.id)) {
        st.liveLogs.push(entry);
        if (st.liveLogs.length > 500) st.liveLogs.shift();
        const box = $('#logs-console');
        if (box && matchesFilter(entry)) {
          if (st.liveLogs.filter(matchesFilter).length === 1) box.innerHTML = '';
          box.insertAdjacentHTML('beforeend', logLineHtml(entry));
          $('#log-count').textContent = `${st.liveLogs.filter(matchesFilter).length} / ${st.liveLogs.length} 条`;
          if (st.autoScrollLog) box.scrollTop = box.scrollHeight;
        }
      }
      if (entry.event === 'run_completed' || entry.event === 'run_failed') {
        loadRunsAndLogs();
      }
    });
  }

  function renderPage() {
    if (pageName === 'input') renderInputPage();
    else if (pageName === 'run') renderRunPage();
    else if (pageName === 'output') renderOutputPage();
    else renderLogsPage();
  }

  buildShell();
  loadModes().catch((e) => toast(e.message, 'danger'));
})();
