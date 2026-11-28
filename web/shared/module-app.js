/* 周前 / 日前 / 日内 独立模块子页面公共引擎（支持多模式隔离、可连续拖拽曲线编辑、多模式对比与日志） */
(() => {
  'use strict';

  const MODULE_META = {
    weekly: { title: '周前调度', en: 'Weekly Plan', ru: 'Недельный', steps: 168, interval: 60 },
    daily: { title: '日前调度', en: 'Day-Ahead', ru: 'Суточный', steps: 96, interval: 15 },
    intraday: { title: '日内滚动', en: 'Intraday Rolling', ru: 'Скользящий', steps: 16, interval: 15 },
  };

  const SUBPAGES = [
    { id: 'input', zh: '输入数据', en: 'Input Data', ru: 'Входные данные' },
    { id: 'run', zh: '启动算法', en: 'Run Solver', ru: 'Запуск MILP' },
    { id: 'output', zh: '输出结果', en: 'Outputs & Compare', ru: 'Результаты и сравнение' },
    { id: 'logs', zh: '运行日志', en: 'Run Logs', ru: 'Журнал работы' },
  ];

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];

  const modName = document.body.dataset.module || 'weekly';
  const pageName = document.body.dataset.page || 'input';
  const meta = MODULE_META[modName] || MODULE_META.weekly;

  const st = {
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    modes: [],
    modeId: new URLSearchParams(window.location.search).get('mode') || localStorage.getItem(`qinling_mode_${modName}`) || '',
    currentMode: null,
    latestRun: null,
    activeSeries: 'demand_kw',
    brushRadius: 2,
    undoStack: [],
    inputSubTab: 'forecast',
    outputView: 'single',
    compareMetric: 'diesel_kw',
    compareSelected: [],
    compareData: null,
    outPage: 0,
    pageSize: 20,
    logModeFilter: '',
    logLevelFilter: '',
  };

  function labelOf(obj) {
    if (st.lang === 'en-US') return obj.en;
    if (st.lang === 'ru-RU') return obj.ru;
    return obj.zh || obj.title;
  }

  function pal() { return window.ScheduleTheme.readChartPalette(); }
  function toast(msg, type = 'info') { window.ScheduleTheme?.showToast(msg, type); }

  async function api(url, opts = {}) {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
    const b = await r.json();
    if (!r.ok) throw new Error(b.detail || `HTTP ${r.status}`);
    return b;
  }

  function buildShell() {
    const app = $('#mod-app');
    const modLinks = Object.entries(MODULE_META)
      .map(([id, info]) => `<a class="mod-sw ${id === modName ? 'active' : ''}" href="/${id}/${pageName}">${labelOf(info)}</a>`)
      .join('');
    const subLinks = SUBPAGES.map(
      (sp) => `<a class="sub-tab ${sp.id === pageName ? 'active' : ''}" data-sub="${sp.id}" href="/${modName}/${sp.id}?mode=${encodeURIComponent(st.modeId)}">${labelOf(sp)}</a>`
    ).join('');

    app.innerHTML = `
      <header class="mod-topbar">
        <div class="mod-left">
          <a href="/" class="btn btn-xs">‹ 门户</a>
          <div class="mod-switcher">${modLinks}</div>
          <span class="mono-dim">${meta.steps} × ${meta.interval}m</span>
        </div>
        <div class="mod-right">
          <button id="btn-theme-swatch" class="btn btn-xs btn-swatch" type="button" aria-expanded="false" title="14 UI Themes Palette">
            <span class="swatch-dot-pair"><i></i><i></i></span>
          </button>
          <select id="theme-select" class="ctl-select" aria-label="Theme"></select>
          <select id="lang-select" class="ctl-select" aria-label="Language">
            <option value="zh-CN">中文</option>
            <option value="en-US">English</option>
            <option value="ru-RU">Русский</option>
          </select>
          <button id="btn-cmd" class="btn btn-xs" title="Ctrl+K">⌘K</button>
        </div>
      </header>

      <div class="mod-subbar">
        <nav class="sub-nav">${subLinks}</nav>
        <div class="mode-bar">
          <span class="mode-pill-lbl">计算模式</span>
          <select id="mode-select" class="ctl-select"></select>
          <button id="btn-new-mode" class="btn btn-xs">+ 新建</button>
          <button id="btn-reset-mode" class="btn btn-xs">重置</button>
          <button id="btn-del-mode" class="btn btn-danger btn-xs">删除</button>
        </div>
      </div>

      <main class="mod-main" id="mod-main"></main>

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

    $('#lang-select').value = st.lang;
    window.ScheduleTheme?.populateThemeSelect($('#theme-select'), st.lang);
    window.ScheduleTheme?.mountThemeSwatchButton($('#btn-theme-swatch'), () => st.lang);
    window.addEventListener('schedule:themechange', () => {
      if (st.currentMode) renderPage();
    });

    $('#lang-select').onchange = (e) => {
      st.lang = e.target.value;
      localStorage.setItem('qinling_lang', st.lang);
      window.location.reload();
    };

    const cmd = window.ScheduleTheme?.createCommandPalette(() => [
      { group: '门户', title: '返回秦岭站主门户', sub: '/', action: () => (window.location.href = '/') },
      ...['weekly', 'daily', 'intraday'].map((m) => ({
        group: '模块', title: MODULE_META[m].title, sub: `/${m}/${pageName}`, action: () => (window.location.href = `/${m}/${pageName}`),
      })),
      ...SUBPAGES.map((sp) => ({
        group: '子页', title: `${meta.title} · ${sp.zh}`, sub: `/${modName}/${sp.id}`, action: () => (window.location.href = `/${modName}/${sp.id}?mode=${encodeURIComponent(st.modeId)}`),
      })),
    ]);
    $('#btn-cmd').onclick = () => cmd?.open();

    $('#mode-select').onchange = async (e) => {
      await selectMode(e.target.value);
    };
    $('#btn-new-mode').onclick = openNewModeDialog;
    $('#btn-reset-mode').onclick = confirmResetMode;
    $('#btn-del-mode').onclick = confirmDeleteMode;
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

  function openNewModeDialog() {
    const opts = st.modes.map((m) => `<option value="${m.mode_id}" ${m.mode_id === st.modeId ? 'selected' : ''}>${m.name} (${m.mode_id})</option>`).join('');
    showModal({
      title: `新建 ${meta.title} 独立计算模式`,
      bodyHtml: `
        <label>模式 ID（英文字母/数字/下划线）<input id="nm-id" type="text" placeholder="custom_mode_1" value="custom_${Date.now().toString().slice(-4)}"></label>
        <label>模式名称<input id="nm-name" type="text" placeholder="自定义极寒策略" value="自定义模式"></label>
        <label>说明<input id="nm-desc" type="text" placeholder="独享模型、输入曲线与算法参数"></label>
        <label>克隆自已有模式<select id="nm-clone">${opts}</select></label>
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
        toast(`已创建独立模式 [${created.name}]`, 'ok');
      },
    });
  }

  function confirmResetMode() {
    if (!st.currentMode) return;
    showModal({
      title: '重置当前计算模式',
      danger: true,
      bodyHtml: `<div>确认将模式 <strong>${st.currentMode.name}</strong> 的独享模型、输入曲线和算法参数恢复至默认初值？其他模式不受影响。</div>`,
      onOk: async () => {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/reset`, { method: 'POST' });
        await loadModes(st.modeId);
        toast('已恢复当前模式默认配置', 'ok');
      },
    });
  }

  function confirmDeleteMode() {
    if (!st.currentMode) return;
    showModal({
      title: '删除计算模式',
      danger: true,
      bodyHtml: `<div>确认永久删除计算模式 <strong>${st.currentMode.name} (${st.modeId})</strong>？</div>`,
      onOk: async () => {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, { method: 'DELETE' });
        st.modeId = '';
        await loadModes();
        toast('已删除计算模式', 'ok');
      },
    });
  }

  function syncModeLinks() {
    localStorage.setItem(`qinling_mode_${modName}`, st.modeId);
    const url = new URL(window.location.href);
    url.searchParams.set('mode', st.modeId);
    window.history.replaceState(null, '', url.toString());
    $$('.sub-tab').forEach((a) => {
      a.href = `/${modName}/${a.dataset.sub}?mode=${encodeURIComponent(st.modeId)}`;
    });
  }

  async function loadModes(preferredId = null) {
    const data = await api(`/api/modules/${modName}/modes`);
    st.modes = data.modes || [];
    const targetId = preferredId || st.modeId;
    const valid = st.modes.some((m) => m.mode_id === targetId);
    st.modeId = valid ? targetId : (st.modes[0]?.mode_id || '');
    $('#mode-select').innerHTML = st.modes.map((m) => `<option value="${m.mode_id}">${m.name} (${m.mode_id})</option>`).join('');
    $('#mode-select').value = st.modeId;
    st.compareSelected = st.modes.map((m) => m.mode_id);
    await selectMode(st.modeId);
  }

  async function selectMode(modeId) {
    st.modeId = modeId;
    syncModeLinks();
    const detail = await api(`/api/modules/${modName}/modes/${encodeURIComponent(modeId)}`);
    st.currentMode = detail.mode;
    st.latestRun = detail.latest_run;
    st.undoStack = [];
    renderPage();
  }

  /* ==================== 子页 1：输入数据（可连续拖拽曲线 + 双向编辑表 + 独享设备/初态） ==================== */
  function renderInputPage() {
    const main = $('#mod-main');
    const mode = st.currentMode;
    if (!mode) return;

    main.innerHTML = `
      <div class="panel" id="in-top-panel">
        <div class="panel-head">
          <div class="inline-tools">
            <h2>输入预测曲线（按住左键横向连续拖拽调整）</h2>
            <div class="seg-group" id="curve-key-seg">
              <button class="seg ${st.activeSeries === 'demand_kw' ? 'active' : ''}" data-ckey="demand_kw">负荷 (kW)</button>
              <button class="seg ${st.activeSeries === 'wind_kw' ? 'active' : ''}" data-ckey="wind_kw">风电 (kW)</button>
              <button class="seg ${st.activeSeries === 'pv_kw' ? 'active' : ''}" data-ckey="pv_kw">光伏 (kW)</button>
            </div>
            <select id="brush-radius" class="ctl-select ctl-xs" title="拖拽刷子宽度">
              <option value="0" ${st.brushRadius === 0 ? 'selected' : ''}>单点精确</option>
              <option value="2" ${st.brushRadius === 2 ? 'selected' : ''}>柔和刷 ±2</option>
              <option value="4" ${st.brushRadius === 4 ? 'selected' : ''}>宽幅刷 ±4</option>
            </select>
          </div>
          <div class="inline-tools">
            <button id="btn-sync-forecast" class="btn btn-xs" title="从 renewgen.db / load.db / weather.db 拉取最新预测">同步预测库</button>
            <button id="btn-scale-dn" class="btn btn-xs">-10%</button>
            <button id="btn-scale-up" class="btn btn-xs">+10%</button>
            <button id="btn-smooth" class="btn btn-xs">平滑</button>
            <button id="btn-undo" class="btn btn-xs">撤销</button>
            <button id="btn-save-input" class="btn btn-primary btn-xs">保存至当前模式</button>
          </div>
        </div>
        <div class="canvas-wrap"><canvas id="cv-edit-input"></canvas></div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_input" data-default-top="54"></div>
      <div class="panel" id="in-bot-panel">
        <div class="panel-head">
          <div class="inline-tools">
            <div class="seg-group" id="in-sub-seg">
              <button class="seg ${st.inputSubTab === 'forecast' ? 'active' : ''}" data-isub="forecast">预测序列明细 (${meta.steps}点)</button>
              <button class="seg ${st.inputSubTab === 'model' ? 'active' : ''}" data-isub="model">模式独享设备模型</button>
              ${modName === 'intraday' ? `<button class="seg ${st.inputSubTab === 'runtime' ? 'active' : ''}" data-isub="runtime">日内实时设备初态</button>` : ''}
            </div>
            <span class="mono-dim">${mode.name} · 独立隔离</span>
          </div>
          <span class="mono-dim" id="in-stats">—</span>
        </div>
        <div class="table-wrap" id="in-table-host"></div>
      </div>
    `;

    const fc = mode.input_forecast;
    const pushUndo = () => {
      st.undoStack.push(structuredClone(fc));
      if (st.undoStack.length > 25) st.undoStack.shift();
    };

    const drawCurve = () => {
      const P = pal();
      const c = mode.case_data;
      const maxWind = Math.max(300, ...c.renewables.filter((r) => r.kind === 'wind').map((r) => r.capacity_kw * 1.2));
      const maxPv = Math.max(300, ...c.renewables.filter((r) => r.kind === 'pv').map((r) => r.capacity_kw * 1.2));
      const labels = fc.demand_kw.map((_, i) => (modName === 'weekly' ? `D${Math.floor(i / 24) + 1}H${i % 24}` : `T${i}`));

      window.ScheduleCharts.drawEditableCurve($('#cv-edit-input'), {
        unit: 'kW',
        labels,
        activeKey: st.activeSeries,
        brushRadius: st.brushRadius,
        series: [
          { key: 'demand_kw', label: '负荷', values: fc.demand_kw, color: P.load, maxCap: 600 },
          { key: 'wind_kw', label: '风电', values: fc.wind_kw, color: P.wind, maxCap: maxWind },
          { key: 'pv_kw', label: '光伏', values: fc.pv_kw, color: P.pv, maxCap: maxPv },
        ],
        onDragStart: () => pushUndo(),
        onChange: (key, indices) => {
          updateStats();
          if (st.inputSubTab === 'forecast') {
            indices.forEach((idx) => {
              const inp = document.querySelector(`input[data-fc="${key}.${idx}"]`);
              if (inp) inp.value = fc[key][idx].toFixed(1);
            });
          }
        },
      });
      updateStats();
    };

    const updateStats = () => {
      const arr = fc[st.activeSeries] || [];
      if (!arr.length) return;
      const avg = arr.reduce((a, b) => a + b, 0) / arr.length;
      const mx = Math.max(...arr), mn = Math.min(...arr);
      $('#in-stats').textContent = `Min ${mn.toFixed(1)} · Avg ${avg.toFixed(1)} · Max ${mx.toFixed(1)} kW`;
    };

    const renderBottomTable = () => {
      const host = $('#in-table-host');
      if (st.inputSubTab === 'forecast') {
        host.innerHTML = `<table class="data-table edit-table">
          <thead><tr><th>步长</th><th class="num">刚性负荷 (kW)</th><th class="num">风电预测 (kW)</th><th class="num">光伏预测 (kW)</th><th class="num">净负荷 (kW)</th></tr></thead>
          <tbody>${fc.demand_kw.map((d, i) => {
            const w = fc.wind_kw[i], p = fc.pv_kw[i];
            const lbl = modName === 'weekly' ? `D${Math.floor(i / 24) + 1} H${String(i % 24).padStart(2, '0')}` : `T${i}`;
            return `<tr>
              <td class="mono-dim">${lbl}</td>
              <td class="cell-edit"><input type="number" step="1" min="0" value="${d.toFixed(1)}" data-fc="demand_kw.${i}"></td>
              <td class="cell-edit"><input type="number" step="1" min="0" value="${w.toFixed(1)}" data-fc="wind_kw.${i}"></td>
              <td class="cell-edit"><input type="number" step="1" min="0" value="${p.toFixed(1)}" data-fc="pv_kw.${i}"></td>
              <td class="num" id="net-${i}">${(d - w - p).toFixed(1)}</td>
            </tr>`;
          }).join('')}</tbody></table>`;

        host.querySelectorAll('input[data-fc]').forEach((inp) => {
          inp.oninput = () => {
            const [key, idxS] = inp.dataset.fc.split('.');
            const idx = Number(idxS);
            const val = Math.max(0, Number(inp.value) || 0);
            fc[key][idx] = Math.round(val * 10) / 10;
            const netEl = $(`#net-${idx}`);
            if (netEl) netEl.textContent = (fc.demand_kw[idx] - fc.wind_kw[idx] - fc.pv_kw[idx]).toFixed(1);
            drawCurve();
          };
        });
      } else if (st.inputSubTab === 'model') {
        const c = mode.case_data;
        const rows = [];
        c.generators.forEach((g, i) => rows.push(`<tr><td>${g.name}</td><td>Diesel</td><td class="cell-edit"><input type="number" step="5" value="${g.min_power_kw}" data-mb="gen.${i}.min_power_kw"></td><td class="cell-edit"><input type="number" step="5" value="${g.max_power_kw}" data-mb="gen.${i}.max_power_kw"></td><td class="cell-edit"><input type="number" step="0.5" value="${g.fuel_price_per_liter}" data-mb="gen.${i}.fuel_price_per_liter"></td></tr>`));
        c.renewables.forEach((r, i) => rows.push(`<tr><td>${r.name}</td><td>${r.kind.toUpperCase()}</td><td class="num">0</td><td class="cell-edit"><input type="number" step="10" value="${r.capacity_kw}" data-mb="ren.${i}.capacity_kw"></td><td class="cell-edit"><input type="number" step="0.05" value="${r.curtailment_cost_per_kwh}" data-mb="ren.${i}.curtailment_cost_per_kwh"></td></tr>`));
        c.batteries.forEach((b, i) => rows.push(`<tr><td>${b.name}</td><td>BESS</td><td class="cell-edit"><input type="number" step="0.02" value="${b.initial_soc}" data-mb="bat.${i}.initial_soc"></td><td class="cell-edit"><input type="number" step="10" value="${b.max_discharge_kw}" data-mb="bat.${i}.max_discharge_kw"></td><td class="cell-edit"><input type="number" step="20" value="${b.capacity_kwh}" data-mb="bat.${i}.capacity_kwh"></td></tr>`));
        (c.hydrogen_systems || []).forEach((h, i) => {
          rows.push(`<tr><td>${h.electrolyzer.name}</td><td>PEM-ELY</td><td class="cell-edit"><input type="number" step="5" value="${h.electrolyzer.min_power_kw}" data-mb="h2.${i}.ely_min"></td><td class="cell-edit"><input type="number" step="10" value="${h.electrolyzer.max_power_kw}" data-mb="h2.${i}.ely_max"></td><td class="cell-edit"><input type="number" step="5" value="${h.tank.capacity_kg}" data-mb="h2.${i}.tank_cap"></td></tr>`);
          rows.push(`<tr><td>${h.fuel_cell.name}</td><td>H2-FC</td><td class="cell-edit"><input type="number" step="5" value="${h.fuel_cell.min_power_kw}" data-mb="h2.${i}.fc_min"></td><td class="cell-edit"><input type="number" step="10" value="${h.fuel_cell.max_power_kw}" data-mb="h2.${i}.fc_max"></td><td class="cell-edit"><input type="number" step="0.05" value="${h.tank.initial_level_fraction}" data-mb="h2.${i}.init_frac"></td></tr>`);
        });
        host.innerHTML = `<table class="data-table edit-table"><thead><tr><th>设备</th><th>类型</th><th class="num">最小 / 初态</th><th class="num">额定功率 (kW)</th><th class="num">容量 / 油价 / 系数</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
        host.querySelectorAll('input[data-mb]').forEach((inp) => {
          inp.onchange = () => {
            const val = Number(inp.value);
            if (Number.isNaN(val)) return;
            const [grp, idxS, fld] = inp.dataset.mb.split('.');
            const idx = Number(idxS);
            if (grp === 'gen') c.generators[idx][fld] = val;
            else if (grp === 'ren') c.renewables[idx][fld] = val;
            else if (grp === 'bat') { c.batteries[idx][fld] = val; if (fld === 'max_discharge_kw') c.batteries[idx].max_charge_kw = val; }
            else if (grp === 'h2') {
              const hs = c.hydrogen_systems[idx];
              if (fld === 'ely_min') hs.electrolyzer.min_power_kw = val;
              if (fld === 'ely_max') hs.electrolyzer.max_power_kw = val;
              if (fld === 'tank_cap') hs.tank.capacity_kg = val;
              if (fld === 'fc_min') hs.fuel_cell.min_power_kw = val;
              if (fld === 'fc_max') hs.fuel_cell.max_power_kw = val;
              if (fld === 'init_frac') hs.tank.initial_level_fraction = Math.min(0.95, Math.max(0.12, val));
            }
          };
        });
      } else {
        const rt = mode.runtime_state || { step_index: 0, battery_soc: {}, hydrogen_level_kg: {}, generator_power_kw: {} };
        mode.runtime_state = rt;
        const rows = [`<tr><td>当前滚动步索引</td><td class="cell-edit"><input type="number" step="1" min="0" value="${rt.step_index || 0}" data-rt="step"></td></tr>`];
        Object.entries(rt.battery_soc || {}).forEach(([id, v]) => rows.push(`<tr><td>储能 ${id} 实时 SOC (0~1)</td><td class="cell-edit"><input type="number" step="0.02" min="0.15" max="0.92" value="${v}" data-rt="soc.${id}"></td></tr>`));
        Object.entries(rt.hydrogen_level_kg || {}).forEach(([id, v]) => rows.push(`<tr><td>储氢罐 ${id} 实时储氢 (kg)</td><td class="cell-edit"><input type="number" step="1" min="10" max="120" value="${v}" data-rt="h2.${id}"></td></tr>`));
        Object.entries(rt.generator_power_kw || {}).forEach(([id, v]) => rows.push(`<tr><td>柴油机 ${id} 实时出力 (kW)</td><td class="cell-edit"><input type="number" step="5" min="0" max="250" value="${v}" data-rt="dg.${id}"></td></tr>`));
        host.innerHTML = `<table class="data-table edit-table"><thead><tr><th>实时运行状态量</th><th class="num">当前初态值</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
        host.querySelectorAll('input[data-rt]').forEach((inp) => {
          inp.onchange = () => {
            const val = Number(inp.value);
            if (Number.isNaN(val)) return;
            const parts = inp.dataset.rt.split('.');
            if (parts[0] === 'step') rt.step_index = Math.max(0, Math.round(val));
            else if (parts[0] === 'soc') rt.battery_soc[parts[1]] = val;
            else if (parts[0] === 'h2') rt.hydrogen_level_kg[parts[1]] = val;
            else if (parts[0] === 'dg') { rt.generator_power_kw[parts[1]] = val; rt.generator_on[parts[1]] = val > 0.5; }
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
        toast(hit.length ? `已从预测库同步：${hit.join(' / ')}` : '预测库文件暂未就绪，保持当前输入曲线', hit.length ? 'ok' : 'warn');
      } catch (e) { toast(e.message, 'danger'); }
    };
    $('#btn-save-input').onclick = async () => {
      try {
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, {
          method: 'PUT',
          body: JSON.stringify({ case_data: mode.case_data, input_forecast: fc, runtime_state: mode.runtime_state }),
        });
        toast(`模式 [${mode.name}] 输入曲线与独享模型已保存`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };

    window.ScheduleTheme?.initVerticalSplitters(() => drawCurve());
    window.addEventListener('schedule:themechange', () => requestAnimationFrame(drawCurve));
    window.addEventListener('resize', () => requestAnimationFrame(drawCurve));
    renderBottomTable();
    requestAnimationFrame(drawCurve);
  }

  /* ==================== 子页 2：启动算法（各模块专属算法参数 + 单模式/批量启动） ==================== */
  function renderRunPage() {
    const main = $('#mod-main');
    const mode = st.currentMode;
    if (!mode) return;
    const p = mode.algo_params || {};

    let moduleFields = '';
    if (modName === 'weekly') {
      moduleFields = `
        <label>周末储氢目标 (0.05~0.95)<input type="number" step="0.02" data-ap="terminal_h2_fraction" value="${p.terminal_h2_fraction ?? 0.42}"></label>
        <label>周末 SOC 目标 (0.10~0.95)<input type="number" step="0.02" data-ap="terminal_soc_fraction" value="${p.terminal_soc_fraction ?? 0.50}"></label>
        <label>储氢偏离权重 (¥/kg)<input type="number" step="5" data-ap="terminal_h2_weight" value="${p.terminal_h2_weight ?? 72}"></label>
        <label>周柴油预算参考 (L)<input type="number" step="50" data-ap="weekly_diesel_budget_liters" value="${p.weekly_diesel_budget_liters ?? 1200}"></label>
      `;
    } else if (modName === 'daily') {
      moduleFields = `
        <label>目标调度日 (D1–D7)<select data-ap="day_index" data-type="int">${[0, 1, 2, 3, 4, 5, 6].map((d) => `<option value="${d}" ${Number(p.day_index) === d ? 'selected' : ''}>D${d + 1}</option>`).join('')}</select></label>
        <label>周前储氢引导权重<input type="number" step="5" data-ap="guidance_h2_weight" value="${p.guidance_h2_weight ?? 72}"></label>
        <label>负荷备用比<input type="number" step="0.01" data-ap="load_reserve_fraction" value="${p.load_reserve_fraction ?? 0.10}"></label>
        <label>风电波动备用比<input type="number" step="0.01" data-ap="wind_reserve_fraction" value="${p.wind_reserve_fraction ?? 0.14}"></label>
        <label>光伏波动备用比<input type="number" step="0.01" data-ap="pv_reserve_fraction" value="${p.pv_reserve_fraction ?? 0.10}"></label>
        <label>构网容量占比<input type="number" step="0.05" data-ap="min_grid_forming_ratio" value="${p.min_grid_forming_ratio ?? 0.35}"></label>
        <label class="check-field"><input type="checkbox" data-ap="use_weekly_guidance" ${p.use_weekly_guidance !== false ? 'checked' : ''}> 承接周前引导边界</label>
      `;
    } else {
      moduleFields = `
        <label>滚动运行方式<select data-ap="execution_mode"><option value="single" ${p.execution_mode === 'single' ? 'selected' : ''}>单步滚动（16→1）</option><option value="rolling_sim" ${p.execution_mode === 'rolling_sim' ? 'selected' : ''}>多步闭环仿真</option></select></label>
        <label>起始步索引 (0~95)<input type="number" step="1" data-ap="start_step" data-type="int" value="${p.start_step ?? 0}"></label>
        <label>闭环滚动步数<input type="number" step="1" data-ap="rolling_steps" data-type="int" value="${p.rolling_steps ?? 8}"></label>
        <label>日前基线偏离权重<input type="number" step="0.05" data-ap="baseline_deviation_weight" value="${p.baseline_deviation_weight ?? 0.30}"></label>
        <label>风电实测扰动 (-0.5~0.5)<input type="number" step="0.05" data-ap="wind_perturbation_pct" value="${p.wind_perturbation_pct ?? 0}"></label>
        <label>光伏实测扰动 (-0.5~0.5)<input type="number" step="0.05" data-ap="pv_perturbation_pct" value="${p.pv_perturbation_pct ?? 0}"></label>
        <label>负荷实测扰动 (-0.3~0.3)<input type="number" step="0.05" data-ap="demand_perturbation_pct" value="${p.demand_perturbation_pct ?? 0}"></label>
        <label class="check-field"><input type="checkbox" data-ap="use_daily_guidance" ${p.use_daily_guidance !== false ? 'checked' : ''}> 承接日前参考轨迹</label>
      `;
    }

    main.innerHTML = `
      <div class="panel">
        <div class="panel-head">
          <h2>${meta.title} · [${mode.name}] 专属算法参数与模型开关</h2>
          <div class="inline-tools">
            <button id="btn-save-algo" class="btn btn-xs">保存参数</button>
            <button id="btn-run-one" class="btn btn-primary btn-xs">启动当前模式 MILP</button>
            <button id="btn-run-all" class="btn btn-xs">批量运行全部模式并对比</button>
          </div>
        </div>
        <div class="form-grid">
          <label>MILP 求解器<select data-ap="solver">
            <option value="highs" ${p.solver === 'highs' ? 'selected' : ''}>HiGHS</option>
            <option value="cplex" ${p.solver === 'cplex' ? 'selected' : ''}>CPLEX</option>
            <option value="cbc" ${p.solver === 'cbc' ? 'selected' : ''}>CBC</option>
          </select></label>
          <label>求解时限 (s)<input type="number" step="5" data-ap="time_limit_seconds" value="${p.time_limit_seconds ?? 30}"></label>
          <label>MIP Gap<input type="number" step="0.005" data-ap="mip_gap" value="${p.mip_gap ?? 0.015}"></label>
          <label>弃电惩罚 (¥/kWh)<input type="number" step="0.05" data-ap="curtailment_penalty" value="${p.curtailment_penalty ?? 0.7}"></label>
          <label class="check-field"><input type="checkbox" data-ap="enable_hydrogen" ${p.enable_hydrogen !== false ? 'checked' : ''}> 启用氢能系统（制氢/储氢/燃料电池）</label>
          <label class="check-field"><input type="checkbox" data-ap="enable_battery" ${p.enable_battery !== false ? 'checked' : ''}> 启用构网型电化学储能</label>
          <label class="check-field"><input type="checkbox" data-ap="enable_flexible_loads" ${p.enable_flexible_loads !== false ? 'checked' : ''}> 启用柔性/可平移负荷</label>
          ${moduleFields}
        </div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_run" data-default-top="46"></div>
      <div class="panel">
        <div class="panel-head">
          <h2>本模块全部计算模式矩阵（模式间模型/数据/参数完全隔离）</h2>
          <a href="/${modName}/output?mode=${encodeURIComponent(st.modeId)}" class="btn btn-xs">前往结果与对比 ›</a>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>模式名称</th><th>模式 ID</th><th>模型开关 (H2/BESS/Flex)</th><th>求解器</th>
                <th class="num">柴油 (L)</th><th class="num">渗透 (%)</th><th class="num">消纳 (%)</th>
                <th class="num">耗时 (s)</th><th>安全</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${st.modes.map((m) => {
                const ap = m.algo_params || {};
                const lr = m.latest_run_summary;
                return `<tr class="${m.mode_id === st.modeId ? 'selected' : ''}">
                  <td><strong>${m.name}</strong></td>
                  <td class="mono-dim">${m.mode_id}</td>
                  <td class="mono-dim">${ap.enable_hydrogen !== false ? 'H2✓' : 'H2✕'} / ${ap.enable_battery !== false ? 'BESS✓' : 'BESS✕'} / ${ap.enable_flexible_loads !== false ? 'Flex✓' : 'Flex✕'}</td>
                  <td>${(ap.solver || 'highs').toUpperCase()}</td>
                  <td class="num">${lr ? lr.diesel_liters.toFixed(2) : '—'}</td>
                  <td class="num">${lr ? lr.renewable_penetration_pct.toFixed(1) : '—'}</td>
                  <td class="num">${lr ? lr.renewable_utilization_pct.toFixed(1) : '—'}</td>
                  <td class="num">${lr ? lr.elapsed_seconds.toFixed(2) : '—'}</td>
                  <td>${lr ? `<span class="pill ${lr.security_passed ? 'pill-ok' : 'pill-danger'}">${lr.security_passed ? 'PASS' : 'ALERT'}</span>` : '—'}</td>
                  <td><button class="btn btn-xs" data-pick-mode="${m.mode_id}">切换</button> <button class="btn btn-primary btn-xs" data-quick-run="${m.mode_id}">运行</button></td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;

    const collectAlgoParams = () => {
      const next = { ...p };
      $$('[data-ap]').forEach((el) => {
        const key = el.dataset.ap;
        if (el.type === 'checkbox') next[key] = el.checked;
        else if (el.dataset.type === 'int') next[key] = parseInt(el.value, 10) || 0;
        else if (el.type === 'number') next[key] = Number(el.value);
        else next[key] = el.value;
      });
      return next;
    };

    $('#btn-save-algo').onclick = async () => {
      try {
        const algo_params = collectAlgoParams();
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, { method: 'PUT', body: JSON.stringify({ algo_params }) });
        await loadModes(st.modeId);
        toast('算法参数已保存至当前模式', 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };

    $('#btn-run-one').onclick = async () => {
      try {
        const algo_params = collectAlgoParams();
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}`, { method: 'PUT', body: JSON.stringify({ algo_params }) });
        toast(`正在运行 [${mode.name}] MILP…`);
        const rec = await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/run`, { method: 'POST' });
        await loadModes(st.modeId);
        toast(`完成 (${rec.elapsed_seconds}s) · 柴油 ${rec.fuel_summary.total_liters.toFixed(2)} L`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };

    $('#btn-run-all').onclick = async () => {
      try {
        toast(`正在批量运行 ${st.modes.length} 套独立计算模式…`);
        await api(`/api/modules/${modName}/batch-run`, { method: 'POST', body: JSON.stringify({ mode_ids: st.modes.map((m) => m.mode_id) }) });
        window.location.href = `/${modName}/output?mode=${encodeURIComponent(st.modeId)}&view=compare`;
      } catch (e) { toast(e.message, 'danger'); }
    };

    $$('[data-pick-mode]').forEach((b) => { b.onclick = () => selectMode(b.dataset.pickMode); });
    $$('[data-quick-run]').forEach((b) => {
      b.onclick = async () => {
        try {
          const mid = b.dataset.quickRun;
          toast(`正在运行模式 ${mid}…`);
          await api(`/api/modules/${modName}/modes/${encodeURIComponent(mid)}/run`, { method: 'POST' });
          await loadModes(mid);
          toast(`模式 ${mid} 求解完成`, 'ok');
        } catch (e) { toast(e.message, 'danger'); }
      };
    });

    window.ScheduleTheme?.initVerticalSplitters();
  }

  /* ==================== 子页 3：输出结果 + 多计算模式横向对比 ==================== */
  async function renderOutputPage() {
    if (new URLSearchParams(window.location.search).get('view') === 'compare') {
      st.outputView = 'compare';
    }
    const main = $('#mod-main');
    const rec = st.latestRun;

    const kpiHtml = rec
      ? `<div class="kpi-strip">
          <div class="kpi-item"><span>当前模式</span><strong>${rec.mode_name}</strong></div>
          <div class="kpi-item"><span>柴油消耗</span><strong>${rec.fuel_summary.total_liters.toFixed(2)}</strong><small>L</small></div>
          <div class="kpi-item"><span>估算节油</span><strong>${rec.energy_metrics.estimated_diesel_saved_liters.toFixed(1)}</strong><small>L</small></div>
          <div class="kpi-item"><span>绿电渗透</span><strong>${rec.energy_metrics.renewable_penetration_pct.toFixed(1)}</strong><small>%</small></div>
          <div class="kpi-item"><span>消纳率</span><strong>${rec.energy_metrics.renewable_utilization_pct.toFixed(1)}</strong><small>%</small></div>
          <div class="kpi-item"><span>零柴时段</span><strong>${rec.energy_metrics.zero_diesel_ratio_pct.toFixed(1)}</strong><small>%</small></div>
          <div class="kpi-item"><span>安全校核</span><span class="pill ${rec.security_report.passed ? 'pill-ok' : 'pill-danger'}">${rec.security_report.passed ? 'PASS' : 'ALERT'}</span></div>
        </div>`
      : '';

    main.innerHTML = `
      ${kpiHtml}
      <div class="panel" id="out-top-panel">
        <div class="panel-head">
          <div class="inline-tools">
            <div class="seg-group" id="out-view-seg">
              <button class="seg ${st.outputView === 'single' ? 'active' : ''}" data-ov="single">单模式调度结果</button>
              <button class="seg ${st.outputView === 'compare' ? 'active' : ''}" data-ov="compare">多计算模式横向对比</button>
            </div>
            <div id="out-extra-tools" class="inline-tools"></div>
          </div>
          <div class="inline-tools">
            <button id="btn-out-run" class="btn btn-primary btn-xs">重算当前模式</button>
            <button id="btn-out-batch" class="btn btn-xs">一键批量求解全部模式</button>
          </div>
        </div>
        <div class="canvas-wrap"><canvas id="cv-output"></canvas></div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_output" data-default-top="56"></div>
      <div class="panel" id="out-bot-panel">
        <div class="panel-head">
          <h2 id="out-tbl-title">调度明细</h2>
          <div id="out-tbl-tools" class="inline-tools"></div>
        </div>
        <div class="table-wrap" id="out-tbl-host"></div>
      </div>
    `;

    const drawOutput = async () => {
      const C = window.ScheduleCharts, P = pal();
      if (st.outputView === 'single') {
        $('#out-extra-tools').innerHTML = '';
        $('#out-tbl-title').textContent = `调度明细（${rec ? `${rec.horizon_steps} × ${rec.interval_minutes}m` : '尚未运行'}）`;
        if (!rec || !rec.dispatch?.length) {
          C.drawLine($('#cv-output'), { series: [], emptyText: '当前模式尚未运行，请点击上方「重算当前模式」或前往「启动算法」' });
          $('#out-tbl-host').innerHTML = '<div style="padding:18px;color:var(--text-secondary)">暂无求解结果</div>';
          return;
        }
        const s = C.rowsMetrics(rec.dispatch);
        C.drawLine($('#cv-output'), {
          unit: 'kW / kg', labels: s.labels,
          series: [
            { label: '总负荷', values: s.load, color: P.load, width: 2 },
            { label: '风电', values: s.wind, color: P.wind },
            { label: '光伏', values: s.pv, color: P.pv },
            { label: '氢发电', values: s.fc, color: P.fc },
            { label: '电解制氢', values: s.ely, color: P.ely, dashed: true },
            { label: '柴油机', values: s.diesel, color: P.diesel, width: 2 },
            { label: '储氢(kg)', values: s.h2, color: P.bess, dashed: true },
          ],
        });

        const totalPages = Math.max(1, Math.ceil(rec.dispatch.length / st.pageSize));
        st.outPage = Math.min(st.outPage, totalPages - 1);
        $('#out-tbl-tools').innerHTML = `
          <button class="btn btn-xs" id="pg-prev">‹</button>
          <span class="mono-dim">${st.outPage + 1} / ${totalPages}</span>
          <button class="btn btn-xs" id="pg-next">›</button>`;
        $('#pg-prev').onclick = () => { st.outPage = Math.max(0, st.outPage - 1); drawOutput(); };
        $('#pg-next').onclick = () => { st.outPage = Math.min(totalPages - 1, st.outPage + 1); drawOutput(); };

        const slice = rec.dispatch.slice(st.outPage * st.pageSize, (st.outPage + 1) * st.pageSize);
        $('#out-tbl-host').innerHTML = `<table class="data-table">
          <thead><tr><th>步长</th><th class="num">总负荷 (kW)</th><th class="num">风电 (kW)</th><th class="num">光伏 (kW)</th><th class="num">制氢 (kW)</th><th class="num">氢电 (kW)</th><th class="num">柴油机 (kW)</th><th class="num">SOC (%)</th><th class="num">储氢 (kg)</th></tr></thead>
          <tbody>${slice.map((r) => {
            const load = Number(r.demand_kw || 0) + Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
            const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
            const ely = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
            const fc = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
            const bat = Object.values(r.batteries || {})[0];
            const h2 = Object.values(r.hydrogen || {})[0];
            return `<tr><td class="mono-dim">T${r.step}</td><td class="num">${load.toFixed(1)}</td><td class="num">${Number(r.renewables?.wind || 0).toFixed(1)}</td><td class="num">${Number(r.renewables?.pv || 0).toFixed(1)}</td><td class="num">${ely.toFixed(1)}</td><td class="num">${fc.toFixed(1)}</td><td class="num">${dg.toFixed(1)}</td><td class="num">${bat ? Number(bat.soc_pct).toFixed(1) : '—'}</td><td class="num">${h2 ? Number(h2.level_kg).toFixed(2) : '—'}</td></tr>`;
          }).join('')}</tbody></table>`;
      } else {
        // 多模式横向对比
        $('#out-extra-tools').innerHTML = `
          <div class="cmp-checks">${st.modes.map((m) => `<label><input type="checkbox" data-cmp-id="${m.mode_id}" ${st.compareSelected.includes(m.mode_id) ? 'checked' : ''}>${m.name}</label>`).join('')}</div>
          <select id="cmp-metric-sel" class="ctl-select ctl-xs">
            <option value="diesel_kw" ${st.compareMetric === 'diesel_kw' ? 'selected' : ''}>柴油机出力 (kW)</option>
            <option value="cumulative_liters" ${st.compareMetric === 'cumulative_liters' ? 'selected' : ''}>累计柴油消耗 (L)</option>
            <option value="h2_kg" ${st.compareMetric === 'h2_kg' ? 'selected' : ''}>储氢罐轨迹 (kg)</option>
            <option value="soc_pct" ${st.compareMetric === 'soc_pct' ? 'selected' : ''}>储能 SOC (%)</option>
          </select>`;
        $$('[data-cmp-id]').forEach((cb) => {
          cb.onchange = () => {
            st.compareSelected = $$('[data-cmp-id]:checked').map((x) => x.dataset.cmpId);
            drawOutput();
          };
        });
        $('#cmp-metric-sel').onchange = (e) => { st.compareMetric = e.target.value; drawOutput(); };

        st.compareData = await api(`/api/modules/${modName}/compare`, {
          method: 'POST',
          body: JSON.stringify({ mode_ids: st.compareSelected }),
        });
        const items = st.compareData.items || [];
        $('#out-tbl-title').textContent = `多计算模式横向对比（基准：${st.compareData.baseline_mode_id || '—'}）`;
        $('#out-tbl-tools').innerHTML = `<span class="mono-dim">已对比 ${items.length} 套模式</span>`;

        if (!items.length) {
          C.drawLine($('#cv-output'), { series: [], emptyText: '尚无已求解的模式结果，请点击「一键批量求解全部模式」' });
          $('#out-tbl-host').innerHTML = '<div style="padding:18px;color:var(--text-secondary)">请先运行至少两个模式进行对比</div>';
          return;
        }

        const colors = [P.wind, P.fc, P.diesel, P.pv, P.bess, P.ely];
        const seriesList = items.map((it, idx) => ({
          label: it.mode_name,
          values: st.compareData.series?.[it.mode_id]?.[st.compareMetric] || [],
          color: colors[idx % colors.length],
          width: 2.0,
        }));
        const unitMap = { diesel_kw: 'kW', cumulative_liters: 'L', h2_kg: 'kg', soc_pct: '%' };
        C.drawLine($('#cv-output'), { unit: unitMap[st.compareMetric], series: seriesList });

        $('#out-tbl-host').innerHTML = `<table class="data-table">
          <thead><tr>
            <th>计算模式</th><th class="num">柴油消耗 (L)</th><th class="num">相对基准 ΔL</th><th class="num">节油率 (%)</th>
            <th class="num">绿电渗透 (%)</th><th class="num">消纳率 (%)</th><th class="num">弃电 (kWh)</th>
            <th class="num">制氢 (kg)</th><th class="num">零柴时段 (%)</th><th class="num">耗时 (s)</th><th>安全</th>
          </tr></thead>
          <tbody>${items.map((it) => {
            const dCls = it.delta_diesel_liters < -0.1 ? 'delta-good' : it.delta_diesel_liters > 0.1 ? 'delta-bad' : '';
            return `<tr class="${it.mode_id === st.modeId ? 'selected' : ''}">
              <td><strong>${it.mode_name}</strong> <span class="mono-dim">${it.mode_id === st.compareData.baseline_mode_id ? '[基准]' : ''}</span></td>
              <td class="num">${it.diesel_liters.toFixed(2)}</td>
              <td class="num ${dCls}">${it.delta_diesel_liters > 0 ? '+' : ''}${it.delta_diesel_liters.toFixed(2)}</td>
              <td class="num ${dCls}">${it.diesel_saving_vs_baseline_pct.toFixed(1)}%</td>
              <td class="num">${it.renewable_penetration_pct.toFixed(1)}</td>
              <td class="num">${it.renewable_utilization_pct.toFixed(1)}</td>
              <td class="num">${it.curtailment_kwh.toFixed(1)}</td>
              <td class="num">${it.hydrogen_produced_kg.toFixed(2)}</td>
              <td class="num">${it.zero_diesel_ratio_pct.toFixed(1)}</td>
              <td class="num">${it.elapsed_seconds.toFixed(2)}</td>
              <td><span class="pill ${it.security_passed ? 'pill-ok' : 'pill-danger'}">${it.security_passed ? 'PASS' : 'ALERT'}</span></td>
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
    $('#btn-out-run').onclick = async () => {
      try {
        toast(`正在求解 [${st.currentMode.name}]…`);
        await api(`/api/modules/${modName}/modes/${encodeURIComponent(st.modeId)}/run`, { method: 'POST' });
        await loadModes(st.modeId);
        toast('求解完成', 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };
    $('#btn-out-batch').onclick = async () => {
      try {
        toast(`正在批量运行 ${st.modes.length} 套模式…`);
        await api(`/api/modules/${modName}/batch-run`, { method: 'POST', body: JSON.stringify({ mode_ids: st.modes.map((m) => m.mode_id) }) });
        st.outputView = 'compare';
        await loadModes(st.modeId);
        toast('批量求解与对比完成', 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    };

    window.ScheduleTheme?.initVerticalSplitters(() => drawOutput());
    window.addEventListener('schedule:themechange', () => requestAnimationFrame(drawOutput));
    window.addEventListener('resize', () => requestAnimationFrame(drawOutput));
    await drawOutput();
  }

  /* ==================== 子页 4：运行日志（历史运行版本 + 详细日志检索） ==================== */
  async function renderLogsPage() {
    const main = $('#mod-main');
    const modeOpts = `<option value="">全部模式</option>` + st.modes.map((m) => `<option value="${m.mode_id}" ${st.logModeFilter === m.mode_id ? 'selected' : ''}>${m.name}</option>`).join('');
    main.innerHTML = `
      <div class="panel">
        <div class="panel-head">
          <h2>${meta.title} · 历史运行记录</h2>
          <div class="inline-tools">
            <select id="log-mode-filter" class="ctl-select ctl-xs">${modeOpts}</select>
            <select id="log-lvl-filter" class="ctl-select ctl-xs">
              <option value="">全部级别</option>
              <option value="INFO">INFO</option>
              <option value="WARN">WARN</option>
              <option value="ERROR">ERROR</option>
            </select>
            <button id="btn-log-refresh" class="btn btn-xs">刷新</button>
          </div>
        </div>
        <div class="table-wrap" id="runs-host"></div>
      </div>
      <div class="h-resizer" data-split-key="mod_${modName}_logs" data-default-top="44"></div>
      <div class="panel">
        <div class="panel-head"><h2>结构化运行日志明细</h2><span id="log-count" class="mono-dim">—</span></div>
        <div class="table-wrap" id="logs-host"></div>
      </div>
    `;

    const refreshLogs = async () => {
      const q = st.logModeFilter ? `?mode_id=${encodeURIComponent(st.logModeFilter)}` : '';
      const [runsData, logsData] = await Promise.all([
        api(`/api/modules/${modName}/runs${q}`),
        api(`/api/modules/${modName}/logs${q}`),
      ]);
      const runs = runsData.runs || [];
      let logs = logsData.logs || [];
      if (st.logLevelFilter) logs = logs.filter((l) => l.level === st.logLevelFilter);

      $('#runs-host').innerHTML = `<table class="data-table">
        <thead><tr><th>运行编号</th><th>计算模式</th><th>求解器</th><th>状态</th><th class="num">柴油 (L)</th><th class="num">渗透 (%)</th><th class="num">消纳 (%)</th><th class="num">耗时 (s)</th><th>时间 (UTC)</th></tr></thead>
        <tbody>${runs.map((r) => `<tr>
          <td class="mono-dim">${r.run_id}</td><td><strong>${r.mode_name}</strong></td><td>${r.solver.toUpperCase()}</td>
          <td><span class="pill ${r.status === 'solved' ? 'pill-ok' : 'pill-danger'}">${r.status}</span></td>
          <td class="num">${r.fuel_summary.total_liters.toFixed(2)}</td>
          <td class="num">${r.energy_metrics.renewable_penetration_pct.toFixed(1)}</td>
          <td class="num">${r.energy_metrics.renewable_utilization_pct.toFixed(1)}</td>
          <td class="num">${r.elapsed_seconds.toFixed(2)}</td>
          <td class="mono-dim">${r.created_at.replace('T', ' ').slice(0, 19)}</td>
        </tr>`).join('') || '<tr><td colspan="9">—</td></tr>'}</tbody></table>`;

      $('#log-count').textContent = `${logs.length} 条`;
      $('#logs-host').innerHTML = `<table class="data-table">
        <thead><tr><th>时间 (UTC)</th><th>级别</th><th>模式</th><th>事件</th><th>详情</th></tr></thead>
        <tbody>${logs.map((l) => `<tr>
          <td class="mono-dim">${l.created_at.replace('T', ' ').slice(0, 19)}</td>
          <td><span class="pill ${l.level === 'ERROR' ? 'pill-danger' : l.level === 'WARN' ? 'pill-warn' : 'pill-info'}">${l.level}</span></td>
          <td class="mono-dim">${l.mode_id || '—'}</td>
          <td><strong>${l.event}</strong></td>
          <td>${l.message}</td>
        </tr>`).join('') || '<tr><td colspan="5">—</td></tr>'}</tbody></table>`;
    };

    $('#log-mode-filter').onchange = (e) => { st.logModeFilter = e.target.value; refreshLogs(); };
    $('#log-lvl-filter').onchange = (e) => { st.logLevelFilter = e.target.value; refreshLogs(); };
    $('#btn-log-refresh').onclick = refreshLogs;
    window.ScheduleTheme?.initVerticalSplitters();
    await refreshLogs();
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
