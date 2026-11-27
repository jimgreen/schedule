(() => {
  'use strict';

  const I18N = {
    'zh-CN': {
      'sc.title': '南极秦岭站高比例新能源微电网大屏',
      'sc.system': '整站全景',
      'sc.weekly': '周前大屏',
      'sc.daily': '日前大屏',
      'sc.intraday': '日内滚动',
      'mode.islanded': '孤岛模式',
      'mode.grid': '并网联络',
      'theme.nord': '北欧极夜',
      'theme.arctic': '极地冰蓝',
      'tier.weekly': '周前',
      'tier.daily': '日前',
      'tier.hourly': '日内',
      'action.cascade': '三层联动',
      'action.tour_off': '轮巡:关',
      'action.tour_on': '轮巡:开',
      'action.fullscreen': '全屏',
      'action.exit_full': '退出全屏',
      'action.console': '控制台',
      'action.solve_weekly': '求解周前',
      'action.solve_daily': '求解日前',
      'action.solve_hourly': '单步滚动',
      'action.sim_rolling': '闭环仿真',
      'kpi.pen': '绿电渗透',
      'kpi.util': '消纳率',
      'kpi.diesel': '柴油消耗',
      'kpi.saved': '估算节油',
      'kpi.carbon': '减碳量',
      'kpi.h2': '储氢余量',
      'kpi.soc': '储能 SOC',
      'kpi.zero': '零柴时段',
      'kpi.sec': '电网安全',
      'sec.pass': '安全通过',
      'sec.warn': '存在告警',
      'sys.tier_cmp': '三层协同运行对比',
      'sys.mix': '一次电源发电结构',
      'sys.topology': '秦岭站风-光-氢-储-柴-荷多能流拓扑',
      'sys.storage_sec': '氢储液位与孤岛安全裕度',
      'sys.sec_bars': '安全边界余量',
      'sys.unit_status': '当前步长机组出力',
      'sys.trend': '全站源-氢-储-柴-荷联合运行曲线',
      'wk.balance': '7日（168 × 1h）全景风光氢储柴功率平衡',
      'wk.daily_bars': 'D1–D7 分日绿电 / 制氢 / 柴油对比',
      'wk.h2_soc': '跨日储氢罐 (kg) & 储能 SOC (%) 大循环轨迹',
      'wk.gantt': '168h 关键机组启停甘特图与累计油耗',
      'dy.balance': '24h（96 × 15m）精细化多能功率平衡',
      'dy.guidance': '周前引导目标跟踪与柴油消耗',
      'dy.loads': '分级负荷响应（刚性基荷 / 柔性电采暖 / 可平移科研）',
      'dy.reserve': '96点孤岛旋转备用安全走廊（可用备用 vs 动态需求）',
      'id.stitch': '已执行轨迹 + 未来 16×15m 滚动窗口（高亮首步 T0）',
      'id.exec_cmd': '当前执行步（T0）精确下发定值',
      'id.h2soc': '滚动窗口实时 SOC (%) & 储氢 (kg) 动态轨迹',
      'id.contrib': '扰动吸收与多能实时贡献分解',
      'col.tier': '层级',
      'col.pen': '渗透 (%)',
      'col.util': '消纳 (%)',
      'col.diesel': '柴油 (L)',
      'col.sec': '安全',
      'col.device': '设备 / 资源',
      'col.state': '状态',
      'col.setpoint': '下发定值',
      's.wind': '风电',
      's.pv': '光伏',
      's.fc': '氢发电',
      's.ely': '制氢',
      's.diesel': '柴油机',
      's.bess': '储能',
      's.load': '总负荷',
      's.base_load': '刚性基荷',
      's.flex_heat': '柔性采暖',
      's.flex_lab': '可平移负荷',
      's.soc': '储能 SOC (%)',
      's.h2': '储氢量 (kg)',
      's.fuel': '柴油 (L/步)',
      's.cum_fuel': '累计油耗 (L)',
      's.res_avail': '可用旋转备用',
      's.res_req': '动态备用需求',
      's.gf_margin': '构网支撑余量',
      's.res_margin': '旋转备用余量',
      's.h2_tank': '储氢罐',
      's.bess_cap': '电化学储能',
      's.bus': '秦岭站交流主母线',
      's.empty': '点击上方「三层联动」或对应求解按钮生成大屏数据',
      'toast.solving': '正在求解 {name} MILP…',
      'toast.done': '{name} 已刷新',
    },
    'en-US': {
      'sc.title': 'Qinling Station Microgrid Command Screen',
      'sc.system': 'System',
      'sc.weekly': 'Weekly',
      'sc.daily': 'Day-Ahead',
      'sc.intraday': 'Intraday',
      'mode.islanded': 'Islanded',
      'mode.grid': 'Grid-Tied',
      'theme.nord': 'Nord Dark',
      'theme.arctic': 'Arctic Frost',
      'tier.weekly': 'Weekly',
      'tier.daily': 'Daily',
      'tier.hourly': 'Intraday',
      'action.cascade': '3-Tier Solve',
      'action.tour_off': 'Tour:OFF',
      'action.tour_on': 'Tour:ON',
      'action.fullscreen': 'Fullscreen',
      'action.exit_full': 'Exit Full',
      'action.console': 'Console',
      'action.solve_weekly': 'Solve Weekly',
      'action.solve_daily': 'Solve Daily',
      'action.solve_hourly': 'Step Solve',
      'action.sim_rolling': 'Rolling Sim',
      'kpi.pen': 'Green Share',
      'kpi.util': 'Utilization',
      'kpi.diesel': 'Diesel',
      'kpi.saved': 'Saved',
      'kpi.carbon': 'CO2 Saved',
      'kpi.h2': 'H2 Tank',
      'kpi.soc': 'BESS SOC',
      'kpi.zero': 'Zero-DG',
      'kpi.sec': 'Security',
      'sec.pass': 'PASS',
      'sec.warn': 'ALERT',
      'sys.tier_cmp': '3-Tier Coordination Overview',
      'sys.mix': 'Primary Supply Mix',
      'sys.topology': 'Qinling Wind-PV-H2-BESS-Diesel-Load Live Topology',
      'sys.storage_sec': 'H2 / BESS Gauges & Islanded Security',
      'sys.sec_bars': 'Security Margins',
      'sys.unit_status': 'Active Step Power Snapshot',
      'sys.trend': 'Station Multi-Energy Dispatch Curve',
      'wk.balance': '7-Day (168×1h) Multi-Energy Power Balance',
      'wk.daily_bars': 'D1–D7 Green / H2 / Diesel Daily Breakdown',
      'wk.h2_soc': 'Multi-Day H2 Tank (kg) & BESS SOC (%) Cycle',
      'wk.gantt': '168h Unit Commitment Gantt & Cumulative Diesel',
      'dy.balance': '24h (96×15m) Fine-Grained Power Balance',
      'dy.guidance': 'Weekly Guidance Tracking & Fuel Rate',
      'dy.loads': 'Tiered Loads (Base / Thermal Flex / Deferrable)',
      'dy.reserve': '96-Step Islanded Spinning Reserve Corridor',
      'id.stitch': 'Executed + 16×15m Rolling Horizon (T0 Highlighted)',
      'id.exec_cmd': 'Current Step (T0) Dispatch Setpoints',
      'id.h2soc': 'Rolling BESS SOC (%) & H2 Tank (kg)',
      'id.contrib': 'Disturbance Absorption & Resource Contributions',
      'col.tier': 'Tier',
      'col.pen': 'Green (%)',
      'col.util': 'Util (%)',
      'col.diesel': 'Fuel (L)',
      'col.sec': 'Sec',
      'col.device': 'Asset',
      'col.state': 'State',
      'col.setpoint': 'Setpoint',
      's.wind': 'Wind',
      's.pv': 'PV',
      's.fc': 'Fuel Cell',
      's.ely': 'Electrolyzer',
      's.diesel': 'Diesel',
      's.bess': 'BESS',
      's.load': 'Total Load',
      's.base_load': 'Critical Load',
      's.flex_heat': 'Thermal Flex',
      's.flex_lab': 'Shiftable Lab',
      's.soc': 'SOC (%)',
      's.h2': 'H2 (kg)',
      's.fuel': 'Fuel (L)',
      's.cum_fuel': 'Cum. Fuel (L)',
      's.res_avail': 'Reserve Avail',
      's.res_req': 'Reserve Req',
      's.gf_margin': 'VSG Margin',
      's.res_margin': 'Reserve Margin',
      's.h2_tank': 'H2 Tank',
      's.bess_cap': 'BESS',
      's.bus': 'Qinling AC Main Bus',
      's.empty': 'Click "3-Tier Solve" or tier solver to generate visualization',
      'toast.solving': 'Solving {name} MILP…',
      'toast.done': '{name} updated',
    },
    'ru-RU': {
      'sc.title': 'Экран диспетчеризации ст. Циньлин',
      'sc.system': 'Станция',
      'sc.weekly': 'Неделя',
      'sc.daily': 'Сутки',
      'sc.intraday': 'Оператив.',
      'mode.islanded': 'Автономный',
      'mode.grid': 'Сетевой',
      'theme.nord': 'Полярная ночь',
      'theme.arctic': 'Аркт. лёд',
      'tier.weekly': 'Неделя',
      'tier.daily': 'Сутки',
      'tier.hourly': 'Операт.',
      'action.cascade': 'Каскад 3 ур.',
      'action.tour_off': 'Тур:ВЫКЛ',
      'action.tour_on': 'Тур:ВКЛ',
      'action.fullscreen': 'Полный',
      'action.exit_full': 'Выход',
      'action.console': 'Консоль',
      'action.solve_weekly': 'Решить нед.',
      'action.solve_daily': 'Решить сут.',
      'action.solve_hourly': 'Шаг окна',
      'action.sim_rolling': 'Симуляция',
      'kpi.pen': 'Доля ВИЭ',
      'kpi.util': 'Освоение',
      'kpi.diesel': 'Дизель',
      'kpi.saved': 'Экономия',
      'kpi.carbon': 'CO2',
      'kpi.h2': 'Запас H2',
      'kpi.soc': 'АКБ SOC',
      'kpi.zero': 'Без ДГУ',
      'kpi.sec': 'Защита',
      'sec.pass': 'НОРМА',
      'sec.warn': 'ТРЕВОГА',
      'sys.tier_cmp': 'Сравнение 3 уровней',
      'sys.mix': 'Структура генерации',
      'sys.topology': 'Потоки мощности ВИЭ–H2–АКБ–ДГУ–Нагрузка',
      'sys.storage_sec': 'Уровни H2/АКБ и запас защиты',
      'sys.sec_bars': 'Запасы надёжности',
      'sys.unit_status': 'Мощности на шаге',
      'sys.trend': 'Сводный график мощности станции',
      'wk.balance': 'Баланс 7 сут. (168×1ч)',
      'wk.daily_bars': 'Дни D1–D7: ВИЭ / H2 / Дизель',
      'wk.h2_soc': 'Цикл H2 (кг) и АКБ SOC (%)',
      'wk.gantt': 'Гант 168ч и накопленный расход топлива',
      'dy.balance': 'Суточный баланс (96×15м)',
      'dy.guidance': 'Слежение за недельным ориентиром и расход',
      'dy.loads': 'Регулирование нагрузки (база / тепло / сдвиг)',
      'dy.reserve': 'Коридор вращающегося резерва (96 шагов)',
      'id.stitch': 'Факт + окно 16×15м (шаг T0 выделен)',
      'id.exec_cmd': 'Уставки текущего шага T0',
      'id.h2soc': 'Динамика SOC (%) и H2 (кг) в окне',
      'id.contrib': 'Компенсация возмущений по источникам',
      'col.tier': 'Уровень',
      'col.pen': 'ВИЭ (%)',
      'col.util': 'Осв. (%)',
      'col.diesel': 'Дизель (л)',
      'col.sec': 'Защ.',
      'col.device': 'Узел',
      'col.state': 'Статус',
      'col.setpoint': 'Уставка',
      's.wind': 'Ветер',
      's.pv': 'ФЭС',
      's.fc': 'ТЭ (H2)',
      's.ely': 'Электролиз',
      's.diesel': 'ДГУ',
      's.bess': 'АКБ',
      's.load': 'Нагрузка',
      's.base_load': 'Базовая',
      's.flex_heat': 'Отопление',
      's.flex_lab': 'Сдвигаемая',
      's.soc': 'SOC (%)',
      's.h2': 'H2 (кг)',
      's.fuel': 'Топливо (л)',
      's.cum_fuel': 'Сумм. л',
      's.res_avail': 'Резерв факт',
      's.res_req': 'Резерв треб.',
      's.gf_margin': 'Запас VSG',
      's.res_margin': 'Запас резерва',
      's.h2_tank': 'Бак H2',
      's.bess_cap': 'АКБ',
      's.bus': 'Шина пер. тока ст. Циньлин',
      's.empty': 'Запустите расчёт MILP для отображения данных',
      'toast.solving': 'Расчёт {name} MILP…',
      'toast.done': '{name} обновлён',
    },
  };

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const ORDER = ['system', 'weekly', 'daily', 'intraday'];

  function detectInitialScreen() {
    const seg = window.location.pathname.replace(/\/+$/, '').split('/').pop();
    return ORDER.includes(seg) ? seg : 'system';
  }

  const st = {
    screen: detectInitialScreen(),
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    sysSrc: 'weekly',
    sysStep: 0,
    playing: false,
    playTimer: null,
    tourTimer: null,
    snapshot: null,
    rollingSim: null,
  };

  function t(key, params = {}) {
    const dict = I18N[st.lang] || I18N['zh-CN'];
    let out = dict[key] ?? I18N['zh-CN'][key] ?? key;
    Object.entries(params).forEach(([k, v]) => {
      out = out.replace(`{${k}}`, String(v));
    });
    return out;
  }

  function pal() {
    return window.ScheduleTheme.readChartPalette();
  }

  async function api(url, opts = {}) {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
    const b = await r.json();
    if (!r.ok) throw new Error(b.detail || `HTTP ${r.status}`);
    return b;
  }

  function toast(msg, type = 'info') {
    $('#sc-toast').textContent = msg;
    window.ScheduleTheme?.showToast(msg, type);
  }

  function rowsMetrics(rows) {
    const labels = [], wind = [], pv = [], fc = [], ely = [], diesel = [], batNet = [], load = [], baseLoad = [], flexHeat = [], flexLab = [], soc = [], h2 = [], resAvail = [], resReq = [], fuelLph = [];
    rows.forEach((r) => {
      labels.push(`T${r.step}`);
      const w = Number(r.renewables?.wind || 0);
      const p = Number(r.renewables?.pv || 0);
      const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const lph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
      const f = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const e = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
      const bn = Object.values(r.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
      const fh = Number(r.flexible_loads?.flex_heat || 0);
      const fl = Number(r.flexible_loads?.flex_lab || 0);
      const flAll = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const dem = Number(r.demand_kw || 0);
      const firstBat = Object.values(r.batteries || {})[0];
      const firstH2 = Object.values(r.hydrogen || {})[0];

      wind.push(w); pv.push(p); fc.push(f); ely.push(e); diesel.push(dg); batNet.push(bn);
      baseLoad.push(dem); flexHeat.push(fh); flexLab.push(fl); load.push(dem + flAll);
      soc.push(firstBat ? Number(firstBat.soc_pct || 0) : 0);
      h2.push(firstH2 ? Number(firstH2.level_kg || 0) : 0);
      resAvail.push(Number(r.reserve_kw || 0));
      resReq.push(Number(r.reserve_required_kw || 0));
      fuelLph.push(lph);
    });
    return { labels, wind, pv, fc, ely, diesel, batNet, load, baseLoad, flexHeat, flexLab, soc, h2, resAvail, resReq, fuelLph };
  }

  /* ==================== 通用 Canvas 折线图 ==================== */
  const chartMap = new WeakMap();

  function drawLine(canvas, cfg) {
    if (!canvas) return;
    chartMap.set(canvas, cfg);
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();

    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const series = (cfg.series || []).filter((s) => s.values && s.values.length);
    if (!series.length) {
      ctx.fillStyle = P.axis;
      ctx.font = '12px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(t('s.empty'), W / 2, H / 2);
      return;
    }

    const pad = { l: 46, r: 12, t: 24, b: 22 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);
    const n = series[0].values.length;

    let minV = cfg.minV ?? Infinity, maxV = cfg.maxV ?? -Infinity;
    series.forEach((s) => s.values.forEach((v) => { if (v < minV) minV = v; if (v > maxV) maxV = v; }));
    if (minV > 0 && cfg.zeroBase !== false) minV = 0;
    if (maxV <= minV) maxV = minV + 10;
    const span = maxV - minV;

    // 水平网格与 Y 轴
    ctx.strokeStyle = P.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const f = i / 4;
      const y = pad.t + ph * (1 - f);
      const val = minV + span * f;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText(val >= 100 || val <= -100 ? val.toFixed(0) : val.toFixed(1), pad.l - 5, y + 3.5);
    }
    ctx.setLineDash([]);

    // 竖向分段标尺（如周前 D1..D7 分界或日内 T0 高亮框）
    if (cfg.vMarks) {
      cfg.vMarks.forEach((m) => {
        const x = pad.l + (m.idx / Math.max(1, n - 1)) * pw;
        ctx.strokeStyle = m.color || P.grid;
        ctx.setLineDash([3, 3]);
        ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
        ctx.setLineDash([]);
        if (m.label) {
          ctx.fillStyle = m.color || P.axis;
          ctx.textAlign = 'left';
          ctx.fillText(m.label, x + 3, pad.t + 11);
        }
      });
    }

    if (typeof cfg.highlightIdx === 'number' && cfg.highlightIdx >= 0 && cfg.highlightIdx < n) {
      const hx = pad.l + (cfg.highlightIdx / Math.max(1, n - 1)) * pw;
      const bw = Math.max(10, pw / Math.max(1, n));
      ctx.fillStyle = P.warn + '28';
      ctx.fillRect(hx - bw / 2, pad.t, bw, ph);
      ctx.strokeStyle = P.warn;
      ctx.lineWidth = 1.5;
      ctx.strokeRect(hx - bw / 2, pad.t, bw, ph);
    }

    if (cfg.unit) {
      ctx.textAlign = 'left';
      ctx.fillStyle = P.axis;
      ctx.fillText(cfg.unit, 5, 13);
    }

    // 顶部图例
    let lx = pad.l + 30;
    ctx.font = '10.5px Inter, sans-serif';
    series.forEach((s) => {
      if (lx > W - 64) return;
      ctx.fillStyle = s.color;
      ctx.fillRect(lx, 7, 10, 3);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'left';
      ctx.fillText(s.label, lx + 13, 12);
      lx += ctx.measureText(s.label).width + 24;
    });

    // X 轴标签
    ctx.fillStyle = P.axis;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'center';
    const xc = Math.min(7, n);
    for (let i = 0; i < xc; i++) {
      const idx = Math.round((i * (n - 1)) / Math.max(1, xc - 1));
      const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.fillText(cfg.labels ? cfg.labels[idx] : `T${idx}`, x, H - 5);
    }

    // 绘制折线（支持分界点后切换虚线，用于日内滚动拼接）
    series.forEach((s) => {
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 1.7;
      if (typeof cfg.splitIdx === 'number' && cfg.splitIdx > 0 && cfg.splitIdx < n) {
        // 已执行段（实线）
        ctx.setLineDash([]);
        ctx.beginPath();
        for (let i = 0; i <= cfg.splitIdx; i++) {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (s.values[i] - minV) / span);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        // 预测段（虚线）
        ctx.setLineDash([5, 3]);
        ctx.beginPath();
        for (let i = cfg.splitIdx; i < n; i++) {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (s.values[i] - minV) / span);
          if (i === cfg.splitIdx) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      } else {
        ctx.setLineDash(s.dashed ? [4, 3] : []);
        ctx.beginPath();
        s.values.forEach((v, i) => {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (v - minV) / span);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.stroke();
        ctx.setLineDash([]);
      }
    });

    // 悬停十字准星与圆角胶囊
    if (typeof cfg.hoverIdx === 'number' && cfg.hoverIdx >= 0 && cfg.hoverIdx < n) {
      const idx = cfg.hoverIdx;
      const hx = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.strokeStyle = P.cross;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();

      const lines = [cfg.labels ? cfg.labels[idx] : `T${idx}`];
      series.forEach((s) => lines.push(`${s.label}: ${s.values[idx].toFixed(1)}`));
      ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
      const bw = Math.max(...lines.map((l) => ctx.measureText(l).width)) + 14;
      const bh = lines.length * 14 + 8;
      const bx = hx + 10 + bw > W - 6 ? Math.max(pad.l + 4, hx - bw - 10) : hx + 10;
      const by = pad.t + 4;
      ctx.fillStyle = P.labelBg;
      ctx.strokeStyle = P.labelBorder;
      ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 5); ctx.fill(); ctx.stroke();
      ctx.fillStyle = P.text;
      ctx.textAlign = 'left';
      lines.forEach((ln, li) => ctx.fillText(ln, bx + 7, by + 13 + li * 14));
    }

    if (!canvas._bound) {
      canvas._bound = true;
      canvas.addEventListener('mousemove', (ev) => {
        const c = chartMap.get(canvas);
        if (!c?.series?.length) return;
        const r = canvas.getBoundingClientRect();
        const frac = Math.min(1, Math.max(0, (ev.clientX - r.left - 46) / Math.max(1, r.width - 58)));
        c.hoverIdx = Math.round(frac * (c.series[0].values.length - 1));
        drawLine(canvas, c);
      });
      canvas.addEventListener('mouseleave', () => {
        const c = chartMap.get(canvas);
        if (!c) return;
        c.hoverIdx = null;
        drawLine(canvas, c);
      });
    }
  }

  /* ==================== 分组柱状图（D1–D7 分日对比） ==================== */
  function drawDailyBars(canvas, weeklyPlan) {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();
    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const rows = weeklyPlan?.dispatch || [];
    if (!rows.length) {
      ctx.fillStyle = P.axis; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(t('s.empty'), W / 2, H / 2);
      return;
    }

    const days = [];
    for (let d = 0; d < 7; d++) {
      const slice = rows.slice(d * 24, (d + 1) * 24);
      let renMwh = 0, h2Kg = 0, dgL = 0;
      slice.forEach((r) => {
        renMwh += Object.values(r.renewables || {}).reduce((a, v) => a + Number(v || 0), 0) / 100.0; // ×100 kWh 缩放同轴清晰显示
        h2Kg += Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.h2_produced_kg || 0) + Number(h.h2_consumed_kg || 0), 0);
        dgL += Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
      });
      days.push({ label: `D${d + 1}`, ren: renMwh, h2: h2Kg, dg: dgL });
    }

    const pad = { l: 42, r: 10, t: 24, b: 22 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    const maxV = Math.max(10, ...days.flatMap((d) => [d.ren, d.h2, d.dg]));

    // 图例
    const leg = [
      { l: `${t('s.wind')}+${t('s.pv')} (×100kWh)`, c: P.wind },
      { l: `H2 (kg)`, c: P.fc },
      { l: `${t('s.diesel')} (L)`, c: P.diesel },
    ];
    let lx = pad.l;
    ctx.font = '10.5px Inter, sans-serif';
    leg.forEach((it) => {
      ctx.fillStyle = it.c; ctx.fillRect(lx, 7, 9, 7);
      ctx.fillStyle = P.axis; ctx.textAlign = 'left'; ctx.fillText(it.l, lx + 12, 14);
      lx += ctx.measureText(it.l).width + 22;
    });

    // 网格
    ctx.strokeStyle = P.grid; ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis; ctx.font = '10.5px "JetBrains Mono", Consolas, monospace'; ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + ph * (1 - i / 4);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText((maxV * i / 4).toFixed(0), pad.l - 5, y + 3.5);
    }
    ctx.setLineDash([]);

    const gw = pw / 7;
    const bw = Math.max(4, (gw - 12) / 3);
    days.forEach((d, i) => {
      const gx = pad.l + i * gw + 6;
      [
        { v: d.ren, c: P.wind },
        { v: d.h2, c: P.fc },
        { v: d.dg, c: P.diesel },
      ].forEach((b, bi) => {
        const bh = (b.v / maxV) * ph;
        ctx.fillStyle = b.c;
        ctx.fillRect(gx + bi * (bw + 1), pad.t + ph - bh, bw, bh);
      });
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'center';
      ctx.fillText(d.label, gx + bw * 1.5, H - 6);
    });
  }

  /* ==================== 168h 启停甘特图 + 累计油耗曲线 ==================== */
  function drawWeeklyGantt(canvas, weeklyPlan) {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();
    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const rows = weeklyPlan?.dispatch || [];
    if (!rows.length) {
      ctx.fillStyle = P.axis; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(t('s.empty'), W / 2, H / 2);
      return;
    }

    const pad = { l: 58, r: 46, t: 18, b: 22 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;
    const lanes = [
      { label: 'DG-1', color: P.diesel, fn: (r) => Number(r.generators?.dg1?.on || 0) > 0 },
      { label: 'DG-2', color: '#F97316', fn: (r) => Number(r.generators?.dg2?.on || 0) > 0 },
      { label: 'PEM-ELY', color: P.ely, fn: (r) => Object.values(r.hydrogen || {}).some((h) => Number(h.electrolyzer_on || 0) > 0) },
      { label: 'H2-FC', color: P.fc, fn: (r) => Object.values(r.hydrogen || {}).some((h) => Number(h.fuel_cell_on || 0) > 0) },
    ];

    const lh = ph / lanes.length;
    const stepW = pw / rows.length;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';

    lanes.forEach((lane, li) => {
      const y = pad.t + li * lh;
      ctx.fillStyle = P.canvas;
      ctx.fillRect(pad.l, y + 3, pw, lh - 8);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'right';
      ctx.fillText(lane.label, pad.l - 6, y + lh / 2 + 3);

      ctx.fillStyle = lane.color;
      rows.forEach((r, ti) => {
        if (lane.fn(r)) ctx.fillRect(pad.l + ti * stepW, y + 3, Math.max(1.2, stepW + 0.3), lh - 8);
      });
    });

    // D1-D7 标尺
    ctx.strokeStyle = P.grid;
    ctx.fillStyle = P.axis;
    ctx.textAlign = 'center';
    for (let d = 0; d <= 7; d++) {
      const x = pad.l + (d * 24 / rows.length) * pw;
      ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
      if (d < 7) ctx.fillText(`D${d + 1}`, x + (12 / rows.length) * pw, H - 6);
    }

    // 叠加右侧累计柴油消耗折线
    const cum = weeklyPlan.fuel_summary?.cumulative_liters || [];
    if (cum.length) {
      const maxF = Math.max(10, ...cum);
      ctx.strokeStyle = P.warn;
      ctx.lineWidth = 2;
      ctx.beginPath();
      cum.forEach((v, i) => {
        const x = pad.l + (i / Math.max(1, cum.length - 1)) * pw;
        const y = pad.t + ph * (1 - v / maxF);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.fillStyle = P.warn;
      ctx.textAlign = 'left';
      ctx.fillText(`${maxF.toFixed(0)}L`, W - pad.r + 4, pad.t + 10);
      ctx.fillText('0L', W - pad.r + 4, pad.t + ph);
    }
  }

  /* ==================== 动态 SVG 多能流微电网拓扑 ==================== */
  function renderTopology(row) {
    const svg = $('#sys-topo-svg');
    if (!svg) return;
    const P = pal();
    const w = Number(row?.renewables?.wind || 0);
    const pv = Number(row?.renewables?.pv || 0);
    const dg = Object.values(row?.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
    const batCh = Object.values(row?.batteries || {}).reduce((a, b) => a + Number(b.charge_kw || 0), 0);
    const batDis = Object.values(row?.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0), 0);
    const batSoc = Object.values(row?.batteries || {})[0]?.soc_pct ?? 55;
    const ely = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
    const fc = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
    const h2Kg = Object.values(row?.hydrogen || {})[0]?.level_kg ?? 54;
    const baseLoad = Number(row?.demand_kw || 0);
    const flexLoad = Object.values(row?.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);

    const line = (x1, y1, x2, y2, kw, color, reverse = false) => {
      const active = Math.abs(kw) > 0.5;
      const sw = active ? Math.min(5, 1.8 + Math.abs(kw) / 70) : 1.4;
      const cls = active ? (reverse ? 'flow-rev' : 'flow-anim') : '';
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${active ? color : P.grid}" stroke-width="${sw}" class="${cls}" stroke-linecap="round"/>`;
    };

    const node = (x, y, wBox, hBox, title, valText, sub, color) => `
      <g transform="translate(${x},${y})">
        <rect width="${wBox}" height="${hBox}" rx="7" fill="${P.bg}" stroke="${color}" stroke-width="1.5"/>
        <rect width="4" height="${hBox}" rx="2" fill="${color}"/>
        <text x="12" y="18" fill="${P.axis}" font-size="11" font-family="Inter,sans-serif">${title}</text>
        <text x="12" y="38" fill="${P.text}" font-size="15" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${valText}</text>
        <text x="12" y="53" fill="${P.axis}" font-size="10.5" font-family="JetBrains Mono,Consolas,monospace">${sub}</text>
      </g>`;

    const batNet = batDis - batCh;
    const h2Net = fc - ely;

    svg.innerHTML = `
      <!-- 中心交流主母线 -->
      <rect x="245" y="148" width="330" height="32" rx="6" fill="${P.subtle}" stroke="${P.wind}" stroke-width="1.8"/>
      <text x="410" y="168" text-anchor="middle" fill="${P.text}" font-size="12" font-weight="700" font-family="Inter,sans-serif">${t('s.bus')} · 400V AC</text>

      <!-- 上排电源连线（风、光、柴发 -> 母线） -->
      ${line(130, 86, 300, 148, w, P.wind)}
      ${line(410, 86, 410, 148, pv, P.pv)}
      ${line(690, 86, 520, 148, dg, P.diesel)}

      <!-- 下排双向/负荷连线（储能、氢能、分级负荷 <-> 母线） -->
      ${line(130, 240, 300, 180, batNet, P.bess, batNet < 0)}
      ${line(410, 240, 410, 180, h2Net, h2Net >= 0 ? P.fc : P.ely, h2Net < 0)}
      ${line(520, 180, 690, 240, baseLoad + flexLoad, P.load)}

      <!-- 上排节点：风电、光伏、柴油机 -->
      ${node(45, 22, 170, 64, t('s.wind'), `${w.toFixed(1)} kW`, `Avail ${(row?.wind_available_kw ?? 0).toFixed(0)} kW`, P.wind)}
      ${node(325, 22, 170, 64, t('s.pv'), `${pv.toFixed(1)} kW`, `Avail ${(row?.pv_available_kw ?? 0).toFixed(0)} kW`, P.pv)}
      ${node(605, 22, 170, 64, t('s.diesel'), `${dg.toFixed(1)} kW`, dg > 0.5 ? 'ONLINE' : 'STANDBY (0 L/h)', P.diesel)}

      <!-- 下排节点：构网储能、氢能系统、分级负荷 -->
      ${node(45, 240, 170, 66, `${t('s.bess')} (VSG)`, `${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)} kW`, `SOC ${Number(batSoc).toFixed(1)}%`, P.bess)}
      ${node(315, 240, 190, 66, `${t('s.ely')} / ${t('s.fc')}`, ely > 0.5 ? `-${ely.toFixed(1)} kW` : `+${fc.toFixed(1)} kW`, `H2 ${Number(h2Kg).toFixed(1)} kg`, ely > 0.5 ? P.ely : P.fc)}
      ${node(605, 240, 170, 66, t('s.load'), `${(baseLoad + flexLoad).toFixed(1)} kW`, `Base ${baseLoad.toFixed(0)} + Flex ${flexLoad.toFixed(0)}`, P.load)}
    `;
  }

  /* ==================== 渲染各主屏 ==================== */
  function currentActivePlan() {
    const plans = st.snapshot?.plans || {};
    if (st.screen === 'weekly') return plans.weekly;
    if (st.screen === 'daily') return plans.daily;
    if (st.screen === 'intraday') return plans.hourly;
    return plans[st.sysSrc] || plans.weekly || plans.daily || plans.hourly;
  }

  function renderTopKpis() {
    const plan = currentActivePlan();
    const rt = st.snapshot?.runtime_state;
    const c = st.snapshot?.case;
    if (c) {
      const isl = c.grid?.islanded !== false;
      const mb = $('#sc-mode');
      mb.textContent = isl ? t('mode.islanded') : t('mode.grid');
      mb.className = `pill ${isl ? 'pill-ok' : 'pill-warn'}`;
    }
    if (plan) {
      const m = plan.energy_metrics || {};
      $('#sk-pen').textContent = (m.renewable_penetration_pct ?? 0).toFixed(1);
      $('#sk-util').textContent = (m.renewable_utilization_pct ?? 0).toFixed(1);
      $('#sk-diesel').textContent = (plan.fuel_summary?.total_liters ?? 0).toFixed(1);
      $('#sk-saved').textContent = (m.estimated_diesel_saved_liters ?? 0).toFixed(1);
      $('#sk-carbon').textContent = (m.carbon_reduced_kg ?? 0).toFixed(0);
      $('#sk-zero').textContent = (m.zero_diesel_ratio_pct ?? 0).toFixed(1);
      const ok = plan.security_report?.passed !== false;
      const se = $('#sk-sec');
      se.textContent = ok ? t('sec.pass') : t('sec.warn');
      se.className = `pill ${ok ? 'pill-ok' : 'pill-danger'}`;
    }
    if (rt) {
      const h2v = Object.values(rt.hydrogen_level_kg || {})[0];
      const socv = Object.values(rt.battery_soc || {})[0];
      $('#sk-h2').textContent = h2v !== undefined ? Number(h2v).toFixed(1) : '—';
      $('#sk-soc').textContent = socv !== undefined ? (Number(socv) * 100).toFixed(1) : '—';
    }
  }

  function renderSystemScreen() {
    const plans = st.snapshot?.plans || {};
    const c = st.snapshot?.case;
    const plan = plans[st.sysSrc] || plans.weekly || plans.daily || plans.hourly;
    const rows = plan?.dispatch || [];
    const P = pal();

    // 左上三层对比表
    $('#sys-tier-tbody').innerHTML = ['weekly', 'daily', 'hourly']
      .map((k) => {
        const p = plans[k];
        if (!p) return `<tr><td>${t(`tier.${k}`)}</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td>—</td></tr>`;
        const ok = p.security_report?.passed !== false;
        return `<tr>
          <td>${t(`tier.${k}`)}</td>
          <td class="num">${p.energy_metrics.renewable_penetration_pct.toFixed(1)}</td>
          <td class="num">${p.energy_metrics.renewable_utilization_pct.toFixed(1)}</td>
          <td class="num">${p.fuel_summary.total_liters.toFixed(1)}</td>
          <td><span class="pill ${ok ? 'pill-ok' : 'pill-danger'}">${ok ? 'OK' : '!'}</span></td>
        </tr>`;
      })
      .join('');

    // 发电结构条
    if (plan) {
      $('#sys-plan-tag').textContent = plan.plan_id;
      const m = plan.energy_metrics;
      let windE = 0, pvE = 0;
      const dt = plan.interval_minutes / 60;
      rows.forEach((r) => { windE += Number(r.renewables?.wind || 0) * dt; pvE += Number(r.renewables?.pv || 0) * dt; });
      const tot = Math.max(1, windE + pvE + m.fuel_cell_generation_kwh + m.diesel_generation_kwh);
      const bars = [
        { l: t('s.wind'), v: windE, pct: 100 * windE / tot, c: P.wind },
        { l: t('s.pv'), v: pvE, pct: 100 * pvE / tot, c: P.pv },
        { l: t('s.fc'), v: m.fuel_cell_generation_kwh, pct: 100 * m.fuel_cell_generation_kwh / tot, c: P.fc },
        { l: t('s.diesel'), v: m.diesel_generation_kwh, pct: 100 * m.diesel_generation_kwh / tot, c: P.diesel },
      ];
      $('#sys-mix-bars').innerHTML = bars
        .map((b) => `<div class="bar-row"><span>${b.l}</span><div class="bar-track"><div class="bar-fill" style="width:${b.pct.toFixed(1)}%;background:${b.c}"></div></div><strong>${b.pct.toFixed(1)}%</strong></div>`)
        .join('');
    } else {
      $('#sys-mix-bars').innerHTML = '';
    }

    // 步长滑块与拓扑
    const slider = $('#sys-step-slider');
    slider.max = Math.max(0, rows.length - 1);
    st.sysStep = Math.min(st.sysStep, Math.max(0, rows.length - 1));
    slider.value = String(st.sysStep);
    $('#sys-step-lbl').textContent = `T${st.sysStep}`;
    const curRow = rows[st.sysStep] || null;
    renderTopology(curRow);

    // 右翼液位罐 + 安全裕度 + 当前步长机组芯片
    const batCap = c?.batteries?.[0]?.capacity_kwh || 800;
    const h2Cap = c?.hydrogen_systems?.[0]?.tank?.capacity_kg || 120;
    const curSoc = Object.values(curRow?.batteries || {})[0]?.soc_pct ?? ((Object.values(st.snapshot?.runtime_state?.battery_soc || {})[0] ?? 0.55) * 100);
    const curH2 = Object.values(curRow?.hydrogen || {})[0]?.level_kg ?? (Object.values(st.snapshot?.runtime_state?.hydrogen_level_kg || {})[0] ?? 54);
    const curH2Pct = Math.min(100, Math.max(0, (100 * curH2) / h2Cap));

    $('#sys-gauges').innerHTML = `
      <div class="tank-card">
        <div class="tank-col"><div class="tank-fill" style="height:${curH2Pct.toFixed(1)}%;background:${P.fc}"></div></div>
        <div class="tank-info"><span>${t('s.h2_tank')}</span><strong>${Number(curH2).toFixed(1)} kg</strong><small>${curH2Pct.toFixed(1)}% / ${h2Cap} kg</small></div>
      </div>
      <div class="tank-card">
        <div class="tank-col"><div class="tank-fill" style="height:${Number(curSoc).toFixed(1)}%;background:${P.bess}"></div></div>
        <div class="tank-info"><span>${t('s.bess_cap')}</span><strong>${Number(curSoc).toFixed(1)} %</strong><small>${(batCap * curSoc / 100).toFixed(0)} / ${batCap} kWh</small></div>
      </div>`;

    const sec = plan?.security_report || { min_reserve_slack_kw: 0, min_grid_forming_slack_kw: 0 };
    const rSlack = Math.max(0, Number(sec.min_reserve_slack_kw || 0));
    const gSlack = Math.max(0, Number(sec.min_grid_forming_slack_kw || 0));
    $('#sys-sec-bars').innerHTML = `
      <div class="bar-row"><span>${t('s.res_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, rSlack / 2.5).toFixed(1)}%;background:${P.ok}"></div></div><strong>+${rSlack.toFixed(0)} kW</strong></div>
      <div class="bar-row"><span>${t('s.gf_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, gSlack / 2.5).toFixed(1)}%;background:${P.wind}"></div></div><strong>+${gSlack.toFixed(0)} kW</strong></div>`;

    if (curRow) {
      const chips = [
        [t('s.wind'), `${Number(curRow.renewables?.wind || 0).toFixed(1)} kW`],
        [t('s.pv'), `${Number(curRow.renewables?.pv || 0).toFixed(1)} kW`],
        ['DG-1', `${Number(curRow.generators?.dg1?.power_kw || 0).toFixed(1)} kW`],
        ['DG-2', `${Number(curRow.generators?.dg2?.power_kw || 0).toFixed(1)} kW`],
        [t('s.ely'), `${Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0).toFixed(1)} kW`],
        [t('s.fc'), `${Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0).toFixed(1)} kW`],
      ];
      $('#sys-unit-grid').innerHTML = chips.map(([k, v]) => `<div class="unit-chip"><span>${k}</span><strong>${v}</strong></div>`).join('');
    } else {
      $('#sys-unit-grid').innerHTML = '';
    }

    // 底部联合曲线
    if (rows.length) {
      const s = rowsMetrics(rows);
      $('#sys-trend-meta').textContent = `${plan.plan_id} | ${plan.horizon_steps} × ${plan.interval_minutes}m | ${plan.fuel_summary.total_liters.toFixed(1)} L`;
      drawLine($('#cv-sys-trend'), {
        unit: 'kW',
        labels: s.labels,
        highlightIdx: st.sysStep,
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { label: t('s.wind'), values: s.wind, color: P.wind },
          { label: t('s.pv'), values: s.pv, color: P.pv },
          { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.ely'), values: s.ely, color: P.ely, dashed: true },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });
    } else {
      drawLine($('#cv-sys-trend'), { series: [] });
    }
  }

  function renderWeeklyScreen() {
    const plan = st.snapshot?.plans?.weekly;
    const rows = plan?.dispatch || [];
    const P = pal();
    $('#wk-meta').textContent = plan ? `${plan.plan_id} | ${plan.fuel_summary.total_liters.toFixed(1)} L | ${plan.energy_metrics.renewable_penetration_pct.toFixed(1)}%` : '—';
    if (rows.length) {
      const s = rowsMetrics(rows);
      const dayMarks = [0, 24, 48, 72, 96, 120, 144].map((idx, i) => ({ idx, label: `D${i + 1}`, color: P.axis }));
      drawLine($('#cv-wk-balance'), {
        unit: 'kW',
        labels: s.labels,
        vMarks: dayMarks,
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { label: t('s.wind'), values: s.wind, color: P.wind },
          { label: t('s.pv'), values: s.pv, color: P.pv },
          { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.ely'), values: s.ely, color: P.ely, dashed: true },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });
      drawLine($('#cv-wk-h2soc'), {
        unit: 'kg / %',
        labels: s.labels,
        vMarks: dayMarks,
        series: [
          { label: t('s.h2'), values: s.h2, color: P.fc, width: 2.2 },
          { label: t('s.soc'), values: s.soc, color: P.bess, width: 1.8 },
        ],
      });
    } else {
      drawLine($('#cv-wk-balance'), { series: [] });
      drawLine($('#cv-wk-h2soc'), { series: [] });
    }
    drawDailyBars($('#cv-wk-bars'), plan);
    drawWeeklyGantt($('#cv-wk-gantt'), plan);
  }

  function renderDailyScreen() {
    const plan = st.snapshot?.plans?.daily;
    const rows = plan?.dispatch || [];
    const P = pal();
    $('#dy-meta').textContent = plan
      ? `${plan.plan_id}${plan.parent_plan_id ? ` ← ${plan.parent_plan_id}` : ''} | ${plan.fuel_summary.total_liters.toFixed(1)} L`
      : '—';

    if (rows.length) {
      const s = rowsMetrics(rows);
      drawLine($('#cv-dy-balance'), {
        unit: 'kW',
        labels: s.labels,
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { label: t('s.wind'), values: s.wind, color: P.wind },
          { label: t('s.pv'), values: s.pv, color: P.pv },
          { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.ely'), values: s.ely, color: P.ely, dashed: true },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });

      const last = rows[rows.length - 1];
      const h2Cap = st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 120;
      const endH2 = Object.values(last.hydrogen || {})[0]?.level_kg ?? 0;
      const endSoc = Object.values(last.batteries || {})[0]?.soc_pct ?? 0;
      $('#dy-guide-bars').innerHTML = `
        <div class="bar-row"><span>${t('s.h2')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, (100 * endH2) / h2Cap).toFixed(1)}%;background:${P.fc}"></div></div><strong>${endH2.toFixed(1)} kg</strong></div>
        <div class="bar-row"><span>${t('s.soc')}</span><div class="bar-track"><div class="bar-fill" style="width:${endSoc.toFixed(1)}%;background:${P.bess}"></div></div><strong>${endSoc.toFixed(1)} %</strong></div>`;

      drawLine($('#cv-dy-fuel'), {
        unit: 'L',
        labels: s.labels,
        series: [
          { label: t('s.fuel'), values: plan.fuel_summary?.interval_liters || [], color: P.diesel },
          { label: t('s.cum_fuel'), values: plan.fuel_summary?.cumulative_liters || [], color: P.warn, dashed: true },
        ],
      });

      drawLine($('#cv-dy-loads'), {
        unit: 'kW',
        labels: s.labels,
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { label: t('s.base_load'), values: s.baseLoad, color: P.wind },
          { label: t('s.flex_heat'), values: s.flexHeat, color: P.warn },
          { label: t('s.flex_lab'), values: s.flexLab, color: P.fc },
        ],
      });

      drawLine($('#cv-dy-reserve'), {
        unit: 'kW',
        labels: s.labels,
        series: [
          { label: t('s.res_avail'), values: s.resAvail, color: P.ok, width: 2 },
          { label: t('s.res_req'), values: s.resReq, color: P.diesel, dashed: true, width: 1.8 },
        ],
      });
    } else {
      $('#dy-guide-bars').innerHTML = '';
      drawLine($('#cv-dy-balance'), { series: [] });
      drawLine($('#cv-dy-fuel'), { series: [] });
      drawLine($('#cv-dy-loads'), { series: [] });
      drawLine($('#cv-dy-reserve'), { series: [] });
    }
  }

  function renderIntradayScreen() {
    const hourly = st.snapshot?.plans?.hourly;
    const sim = st.rollingSim;
    const P = pal();

    let rows = [];
    let splitIdx = 0;
    let hlIdx = 0;
    if (sim && sim.executed_trajectory?.length) {
      const execRows = sim.executed_trajectory;
      const futureRows = (hourly?.dispatch || []).slice(1);
      rows = [...execRows, ...futureRows];
      splitIdx = execRows.length - 1;
      hlIdx = splitIdx;
      $('#id-meta').textContent = `${sim.simulation_id} | ${sim.rolling_steps} steps | ${sim.fuel_summary.total_liters.toFixed(2)} L`;
    } else if (hourly?.dispatch?.length) {
      rows = hourly.dispatch;
      splitIdx = 0;
      hlIdx = 0;
      $('#id-meta').textContent = `${hourly.plan_id} | Exec 1/16 | ${hourly.fuel_summary.total_liters.toFixed(2)} L`;
    } else {
      $('#id-meta').textContent = '—';
    }

    if (rows.length) {
      const s = rowsMetrics(rows);
      drawLine($('#cv-id-stitch'), {
        unit: 'kW',
        labels: s.labels,
        splitIdx,
        highlightIdx: hlIdx,
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { label: t('s.wind'), values: s.wind, color: P.wind },
          { label: t('s.pv'), values: s.pv, color: P.pv },
          { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });

      drawLine($('#cv-id-h2soc'), {
        unit: '% / kg',
        labels: s.labels,
        splitIdx,
        highlightIdx: hlIdx,
        series: [
          { label: t('s.soc'), values: s.soc, color: P.bess, width: 2 },
          { label: t('s.h2'), values: s.h2, color: P.fc, width: 2 },
        ],
      });

      drawLine($('#cv-id-contrib'), {
        unit: 'kW',
        labels: s.labels,
        zeroBase: false,
        series: [
          { label: t('s.bess'), values: s.batNet, color: P.bess, width: 2 },
          { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.ely'), values: s.ely.map((v) => -v), color: P.ely, dashed: true },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel },
        ],
      });

      // 首步下发指令表
      const t0 = rows[hlIdx] || rows[0];
      const cmds = [];
      Object.entries(t0.renewables || {}).forEach(([id, v]) => cmds.push([id.toUpperCase(), 'MPPT', `${Number(v).toFixed(1)} kW`]));
      Object.entries(t0.batteries || {}).forEach(([id, b]) => {
        const net = Number(b.discharge_kw || 0) - Number(b.charge_kw || 0);
        cmds.push([id, net >= 0 ? 'DISCHARGE' : 'CHARGE', `${net >= 0 ? '+' : ''}${net.toFixed(1)} kW`]);
      });
      Object.entries(t0.hydrogen || {}).forEach(([id, h]) => {
        cmds.push([`${id} ELY`, h.electrolyzer_on ? 'ON' : 'OFF', `${Number(h.electrolyzer_kw || 0).toFixed(1)} kW`]);
        cmds.push([`${id} FC`, h.fuel_cell_on ? 'ON' : 'OFF', `${Number(h.fuel_cell_kw || 0).toFixed(1)} kW`]);
      });
      Object.entries(t0.generators || {}).forEach(([id, g]) => {
        cmds.push([id.toUpperCase(), g.on ? 'ON' : 'OFF', `${Number(g.power_kw || 0).toFixed(1)} kW`]);
      });
      Object.entries(t0.flexible_loads || {}).forEach(([id, v]) => cmds.push([id, 'FLEX', `${Number(v).toFixed(1)} kW`]));

      $('#id-cmd-tbody').innerHTML = cmds
        .map(([dev, sTxt, val]) => `<tr>
          <td>${dev}</td>
          <td><span class="pill ${sTxt === 'OFF' ? 'pill-info' : sTxt === 'ON' ? 'pill-warn' : 'pill-ok'}">${sTxt}</span></td>
          <td class="num">${val}</td>
        </tr>`)
        .join('');
    } else {
      $('#id-cmd-tbody').innerHTML = `<tr><td colspan="3">—</td></tr>`;
      drawLine($('#cv-id-stitch'), { series: [] });
      drawLine($('#cv-id-h2soc'), { series: [] });
      drawLine($('#cv-id-contrib'), { series: [] });
    }
  }

  function renderCurrentScreen() {
    renderTopKpis();
    if (st.screen === 'system') renderSystemScreen();
    else if (st.screen === 'weekly') renderWeeklyScreen();
    else if (st.screen === 'daily') renderDailyScreen();
    else if (st.screen === 'intraday') renderIntradayScreen();
  }

  function switchScreen(name) {
    if (!ORDER.includes(name)) return;
    st.screen = name;
    $$('#sc-switcher .sw-btn').forEach((b) => b.classList.toggle('active', b.dataset.screen === name));
    $$('.sc-view').forEach((v) => v.classList.toggle('active', v.id === `view-${name}`));
    if (window.location.pathname !== `/screen/${name}`) {
      window.history.replaceState({}, '', `/screen/${name}`);
    }
    requestAnimationFrame(() => renderCurrentScreen());
  }

  function applyI18n() {
    document.documentElement.lang = st.lang;
    $$('[data-i18n]').forEach((el) => {
      el.textContent = t(el.dataset.i18n);
      if (el.classList.contains('sw-btn')) el.title = t(el.dataset.i18n);
    });
    window.ScheduleTheme?.populateThemeSelect($('#sc-theme-select'), st.lang);
    $('#sc-lang').value = st.lang;
    $('#sc-btn-tour').textContent = st.tourTimer ? t('action.tour_on') : t('action.tour_off');
    renderCurrentScreen();
  }

  async function refreshSnapshot() {
    st.snapshot = await api('/api/dashboard/snapshot');
    $('#sc-status-left').textContent = `${st.snapshot.station} · ${st.snapshot.generated_at.slice(11, 19)} UTC`;
    renderCurrentScreen();
  }

  function solverBody(extra = {}) {
    return { solver: $('#sc-solver').value, time_limit_seconds: 30, mip_gap: 0.015, ...extra };
  }

  /* 交互绑定 */
  $$('#sc-switcher .sw-btn').forEach((b) => { b.onclick = () => switchScreen(b.dataset.screen); });

  $$('#sys-src-seg .seg').forEach((b) => {
    b.onclick = () => {
      $$('#sys-src-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
      st.sysSrc = b.dataset.src;
      st.sysStep = 0;
      renderCurrentScreen();
    };
  });

  $('#sys-step-slider').oninput = (e) => {
    st.sysStep = Number(e.target.value) || 0;
    renderSystemScreen();
  };

  $('#sys-play-btn').onclick = () => {
    st.playing = !st.playing;
    $('#sys-play-btn').textContent = st.playing ? '❚❚' : '▶';
    if (st.playing) {
      st.playTimer = setInterval(() => {
        const plan = (st.snapshot?.plans || {})[st.sysSrc];
        const maxS = Math.max(0, (plan?.dispatch?.length || 1) - 1);
        st.sysStep = st.sysStep >= maxS ? 0 : st.sysStep + 1;
        if (st.screen === 'system') renderSystemScreen();
      }, 650);
    } else {
      clearInterval(st.playTimer);
      st.playTimer = null;
    }
  };

  $('#sc-btn-cascade').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('action.cascade') }));
      await api('/api/cascade/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      st.rollingSim = null;
      await refreshSnapshot();
      toast(t('toast.done', { name: t('action.cascade') }));
    } catch (e) { toast(e.message); }
  };

  $('#wk-solve-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.weekly') }));
      await api('/api/weekly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody()) });
      await refreshSnapshot();
      toast(t('toast.done', { name: t('tier.weekly') }));
    } catch (e) { toast(e.message); }
  };

  $('#dy-solve-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.daily') }));
      await api('/api/daily-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      await refreshSnapshot();
      toast(t('toast.done', { name: t('tier.daily') }));
    } catch (e) { toast(e.message); }
  };

  $('#id-step-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.hourly') }));
      await api('/api/hourly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ use_runtime_state: true })) });
      st.rollingSim = null;
      await refreshSnapshot();
      toast(t('toast.done', { name: t('tier.hourly') }));
    } catch (e) { toast(e.message); }
  };

  $('#id-sim-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('action.sim_rolling') }));
      st.rollingSim = await api('/api/intraday-plan/simulate', {
        method: 'POST',
        body: JSON.stringify(solverBody({
          rolling_steps: Number($('#id-roll-steps').value) || 8,
          wind_perturbation_pct: Number($('#id-wind-delta').value) || 0,
        })),
      });
      await refreshSnapshot();
      toast(t('toast.done', { name: t('action.sim_rolling') }));
    } catch (e) { toast(e.message); }
  };

  $('#sc-btn-tour').onclick = () => {
    if (st.tourTimer) {
      clearInterval(st.tourTimer);
      st.tourTimer = null;
      $('#sc-btn-tour').textContent = t('action.tour_off');
    } else {
      $('#sc-btn-tour').textContent = t('action.tour_on');
      st.tourTimer = setInterval(() => {
        const next = ORDER[(ORDER.indexOf(st.screen) + 1) % ORDER.length];
        switchScreen(next);
      }, 10000);
    }
  };

  $('#sc-btn-full').onclick = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  };
  document.addEventListener('fullscreenchange', () => {
    $('#sc-btn-full').textContent = document.fullscreenElement ? t('action.exit_full') : t('action.fullscreen');
    requestAnimationFrame(() => renderCurrentScreen());
  });

  window.addEventListener('schedule:themechange', () => requestAnimationFrame(() => renderCurrentScreen()));

  const scCmd = window.ScheduleTheme?.createCommandPalette(() => [
    { group: '大屏', title: t('sc.system'), sub: '/screen/system', action: () => switchScreen('system') },
    { group: '大屏', title: t('sc.weekly'), sub: '/screen/weekly', action: () => switchScreen('weekly') },
    { group: '大屏', title: t('sc.daily'), sub: '/screen/daily', action: () => switchScreen('daily') },
    { group: '大屏', title: t('sc.intraday'), sub: '/screen/intraday', action: () => switchScreen('intraday') },
    { group: '导航', title: t('action.console'), sub: '/', action: () => (window.location.href = '/') },
    { group: '调度', title: t('action.cascade'), sub: '3-Tier MILP', action: () => $('#sc-btn-cascade').click() },
    { group: '调度', title: t('action.solve_weekly'), sub: '168×1h', action: () => $('#wk-solve-btn').click() },
    { group: '调度', title: t('action.solve_daily'), sub: '96×15m', action: () => $('#dy-solve-btn').click() },
    { group: '调度', title: t('action.sim_rolling'), sub: 'Rolling', action: () => $('#id-sim-btn').click() },
    { group: '窗口', title: t('action.fullscreen'), sub: 'F11', action: () => $('#sc-btn-full').click() },
  ]);
  $('#sc-btn-cmd').onclick = () => scCmd?.open();

  $('#sc-lang').onchange = (e) => {
    st.lang = e.target.value;
    localStorage.setItem('qinling_lang', st.lang);
    applyI18n();
  };

  window.addEventListener('resize', () => requestAnimationFrame(() => renderCurrentScreen()));
  setInterval(() => {
    const d = new Date();
    $('#sc-clock').textContent = d.toTimeString().slice(0, 8);
  }, 1000);

  applyI18n();
  switchScreen(st.screen);
  refreshSnapshot().catch((e) => toast(e.message, 'danger'));
})();
