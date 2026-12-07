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

  const I18N_DICT = {
    'zh-CN': {
      'app.title': '南极秦岭站微电网调度台',
      'mode.islanded': '孤岛模式',
      'mode.grid': '并网联络',
      'status.connecting': '连接中',
      'status.connected': 'SQLite 已连接',
      'status.failed': '连接失败',
      'theme.nord': '北欧极夜',
      'theme.arctic': '极地冰蓝',
      'tab.overview': '运行总览',
      'tab.weekly': '周前计划',
      'tab.daily': '日前计划',
      'tab.hourly': '日内滚动',
      'tab.assets': '柴油机与风光氢储',
      'tab.solver': '安全与求解器',
      'tab.control': '控制与审计',
      'tier.weekly': '周前',
      'tier.daily': '日前',
      'tier.hourly': '日内',
      'kpi.penetration': '绿电渗透',
      'kpi.utilization': '消纳率',
      'kpi.diesel': '柴油消耗',
      'kpi.saved': '估算节油',
      'kpi.h2': '储氢余量',
      'kpi.soc': '储能 SOC',
      'kpi.zero_dg': '零柴时段',
      'kpi.security': '安全校核',
      'sec.pass': '安全通过',
      'sec.warn': '存在告警',
      'action.cascade': '三层联动求解',
      'action.open_screen': '大屏主页面',
      'action.screen_weekly': '周前大屏',
      'action.screen_daily': '日前大屏',
      'action.screen_intraday': '日内大屏',
      'action.export_csv': '导出 CSV',
      'action.refresh': '刷新',
      'action.solve_weekly': '求解周前 MILP',
      'action.solve_daily': '求解日前 MILP',
      'action.solve_hourly': '单步滚动求解',
      'action.sim_rolling': '多步闭环仿真',
      'action.publish': '发布',
      'action.execute': '下发执行',
      'action.save_case': '保存配置',
      'action.sync_modules': '同步至三层调度',
      'action.reset_case': '恢复默认算例',
      'action.save_security': '保存安全参数',
      'action.sync_sec_modules': '同步安全至三层',
      'action.probe_solver': '刷新探测',
      'action.reset_rt': '重置实时状态',
      'action.pause': '暂停自动滚动',
      'action.resume': '恢复自动滚动',
      'action.rollback': '版本回退',
      'action.cancel': '取消',
      'action.confirm': '确认执行',
      'panel.power_balance': '源-氢-储-柴-荷功率平衡',
      'panel.h2_soc_fuel': '储氢 / SOC / 柴油消耗轨迹',
      'panel.energy_mix': '发电结构',
      'panel.metrics_summary': '多能协同与减柴统计明细',
      'panel.weekly_chart': '7日风光氢储柴功率与储氢轨迹',
      'panel.daily_chart': '24h 多能平衡与柴油消耗曲线',
      'panel.hourly_chart': '滚动窗口与已执行轨迹',
      'panel.dispatch_table': '调度明细',
      'panel.diesel_list': '柴油发电机组与设备参数',
      'panel.fuel_curve': '油耗曲线',
      'panel.fuel_curve_title': '分段线性油耗曲线 (kW / L·h⁻¹)',
      'panel.solver_catalog': '严格 MILP 求解器状态',
      'panel.runtime_state': '当前实时设备状态快照',
      'panel.audit_log': '调度操作与柴油消耗量统计审计',
      'col.tier': '层级',
      'col.plan_id': '计划编号',
      'col.demand_kwh': '负荷 (kWh)',
      'col.ren_used_kwh': '绿电消纳 (kWh)',
      'col.curtail_kwh': '弃电 (kWh)',
      'col.h2_prod_kg': '制氢 (kg)',
      'col.fc_kwh': '氢发电 (kWh)',
      'col.diesel_l': '柴油 (L)',
      'col.saved_l': '节油 (L)',
      'col.carbon_saved': '减碳 (kg)',
      'col.security': '安全',
      'col.mode_eval': '多模式评价',
      'col.dispatch_link': '调度联动',
      'col.device': '设备',
      'col.type': '类型',
      'col.min_p': '最小 (kW)',
      'col.max_p': '额定/最大 (kW)',
      'col.cap_param': '容量/油价',
      'col.eff_param': '效率/系数',
      'col.power_kw': '出力 (kW)',
      'col.lph': '油耗率 (L/h)',
      'col.sfc': '比油耗 (L/kWh)',
      'col.solver': '求解器',
      'col.status': '状态',
      'col.backend': '接口 / 路径',
      'col.detail': '详情',
      'col.value': '当前值',
      'col.time': '时间 (UTC)',
      'col.action': '动作',
      'fld.time_limit': '求解时限 (s)',
      'fld.mip_gap': 'MIP Gap',
      'fld.islanded': '运行模式',
      'fld.load_res': '负荷备用比',
      'fld.wind_res': '风电波动备用比',
      'fld.pv_res': '光伏波动备用比',
      'fld.gf_ratio': '构网容量占比',
      'fld.curt_pen': '弃电惩罚 (¥/kWh)',
      'chart.wind': '风电',
      'chart.pv': '光伏',
      'chart.fc': '氢发电',
      'chart.diesel': '柴油机',
      'chart.bat_net': '储能净出力',
      'chart.ely': '电解制氢',
      'chart.load': '总负荷',
      'chart.soc': '储能 SOC (%)',
      'chart.h2': '储氢量 (kg)',
      'chart.fuel': '柴油 (L/步)',
      'chart.empty': '点击上方求解按钮生成调度曲线',
      'solver.avail': '可用',
      'solver.unavail': '不可用',
      'ctrl.auto_on': '自动滚动：运行中',
      'ctrl.auto_off': '自动滚动：已暂停',
      'confirm.reset_case': '确认恢复南极秦岭站默认算例？当前自定义资产与预测将被覆盖。',
      'confirm.reset_rt': '确认重置设备实时运行状态至算例初始值？',
      'confirm.rollback': '确认清除当前已发布计划版本？',
      'toast.solving': '正在求解 {name} MILP…',
      'toast.solved': '{name} 求解完成（{sec}s）',
      'toast.saved': '配置已持久化至 SQLite',
      'toast.sim_done': '日内 {n} 步闭环滚动仿真完成',
      'toast.exported': '已导出 CSV：{name}',
      'cmd.screen': '大屏',
      'cmd.dispatch': '调度',
    },
    'en-US': {
      'app.title': 'Qinling Station Microgrid MILP Console',
      'mode.islanded': 'Islanded',
      'mode.grid': 'Grid-Tied',
      'status.connecting': 'Connecting',
      'status.connected': 'SQLite Online',
      'status.failed': 'Disconnected',
      'theme.nord': 'Nord Dark',
      'theme.arctic': 'Arctic Frost',
      'tab.overview': 'Overview',
      'tab.weekly': 'Weekly Plan',
      'tab.daily': 'Day-Ahead',
      'tab.hourly': 'Intraday Rolling',
      'tab.assets': 'Diesel & Assets',
      'tab.solver': 'Security & Solver',
      'tab.control': 'Control & Audit',
      'tier.weekly': 'Weekly',
      'tier.daily': 'Daily',
      'tier.hourly': 'Intraday',
      'kpi.penetration': 'Green Share',
      'kpi.utilization': 'Utilization',
      'kpi.diesel': 'Diesel',
      'kpi.saved': 'Saved',
      'kpi.h2': 'H2 Tank',
      'kpi.soc': 'BESS SOC',
      'kpi.zero_dg': 'Zero-DG',
      'kpi.security': 'Security',
      'sec.pass': 'PASS',
      'sec.warn': 'ALERT',
      'action.cascade': '3-Tier Cascade',
      'action.open_screen': 'Big Screen',
      'action.screen_weekly': 'Weekly Screen',
      'action.screen_daily': 'Daily Screen',
      'action.screen_intraday': 'Intraday Screen',
      'action.export_csv': 'Export CSV',
      'action.refresh': 'Refresh',
      'action.solve_weekly': 'Solve Weekly',
      'action.solve_daily': 'Solve Daily',
      'action.solve_hourly': 'Solve Step',
      'action.sim_rolling': 'Rolling Sim',
      'action.publish': 'Publish',
      'action.execute': 'Execute',
      'action.save_case': 'Save Case',
      'action.sync_modules': 'Sync to 3-Tier',
      'action.reset_case': 'Reset Default',
      'action.save_security': 'Save Security',
      'action.sync_sec_modules': 'Sync Sec to 3-Tier',
      'action.probe_solver': 'Probe',
      'action.reset_rt': 'Reset State',
      'action.pause': 'Pause Auto',
      'action.resume': 'Resume Auto',
      'action.rollback': 'Rollback',
      'action.cancel': 'Cancel',
      'action.confirm': 'Confirm',
      'panel.power_balance': 'Wind / PV / H2 / BESS / Diesel / Load Balance',
      'panel.h2_soc_fuel': 'H2 Level / SOC / Diesel Trajectory',
      'panel.energy_mix': 'Energy Mix',
      'panel.metrics_summary': 'Multi-Energy & Diesel Saving Metrics',
      'panel.weekly_chart': '7-Day Dispatch & Hydrogen Storage',
      'panel.daily_chart': '24h Multi-Energy & Fuel Profile',
      'panel.hourly_chart': 'Rolling Window & Executed Trajectory',
      'panel.dispatch_table': 'Dispatch Table',
      'panel.diesel_list': 'Diesel & Multi-Energy Assets',
      'panel.fuel_curve': 'Fuel Curve',
      'panel.fuel_curve_title': 'Piecewise Linear Fuel Curve (kW / L·h⁻¹)',
      'panel.solver_catalog': 'Strict MILP Solvers',
      'panel.runtime_state': 'Live Runtime State Snapshot',
      'panel.audit_log': 'Control & Fuel Audit Log',
      'col.tier': 'Tier',
      'col.plan_id': 'Plan ID',
      'col.demand_kwh': 'Load (kWh)',
      'col.ren_used_kwh': 'Green (kWh)',
      'col.curtail_kwh': 'Curtail (kWh)',
      'col.h2_prod_kg': 'H2 Prod (kg)',
      'col.fc_kwh': 'FC Gen (kWh)',
      'col.diesel_l': 'Diesel (L)',
      'col.saved_l': 'Saved (L)',
      'col.carbon_saved': 'CO2 Saved (kg)',
      'col.security': 'Sec',
      'col.mode_eval': 'Mode Eval',
      'col.dispatch_link': 'Dispatch Links',
      'col.device': 'Device',
      'col.type': 'Type',
      'col.min_p': 'Min (kW)',
      'col.max_p': 'Max (kW)',
      'col.cap_param': 'Cap / Price',
      'col.eff_param': 'Eff / Coef',
      'col.power_kw': 'Power (kW)',
      'col.lph': 'Fuel (L/h)',
      'col.sfc': 'SFC (L/kWh)',
      'col.solver': 'Solver',
      'col.status': 'Status',
      'col.backend': 'Backend',
      'col.detail': 'Detail',
      'col.value': 'Value',
      'col.time': 'Time (UTC)',
      'col.action': 'Action',
      'fld.time_limit': 'Time Limit (s)',
      'fld.mip_gap': 'MIP Gap',
      'fld.islanded': 'Grid Mode',
      'fld.load_res': 'Load Reserve',
      'fld.wind_res': 'Wind Reserve',
      'fld.pv_res': 'PV Reserve',
      'fld.gf_ratio': 'Grid-Forming Ratio',
      'fld.curt_pen': 'Curtail Penalty',
      'chart.wind': 'Wind',
      'chart.pv': 'PV',
      'chart.fc': 'Fuel Cell',
      'chart.diesel': 'Diesel',
      'chart.bat_net': 'BESS Net',
      'chart.ely': 'Electrolyzer',
      'chart.load': 'Total Load',
      'chart.soc': 'SOC (%)',
      'chart.h2': 'H2 (kg)',
      'chart.fuel': 'Fuel (L/step)',
      'chart.empty': 'Run MILP solve to plot dispatch curves',
      'solver.avail': 'Available',
      'solver.unavail': 'Unavailable',
      'ctrl.auto_on': 'Auto Rolling: ON',
      'ctrl.auto_off': 'Auto Rolling: PAUSED',
      'confirm.reset_case': 'Reset Qinling Station default case? Custom edits will be overwritten.',
      'confirm.reset_rt': 'Reset live runtime state to default initial conditions?',
      'confirm.rollback': 'Clear currently published plan version?',
      'toast.solving': 'Solving {name} MILP…',
      'toast.solved': '{name} solved ({sec}s)',
      'toast.saved': 'Saved to SQLite',
      'toast.sim_done': 'Completed {n}-step rolling simulation',
      'toast.exported': 'Exported CSV: {name}',
      'cmd.screen': 'Screen',
      'cmd.dispatch': 'MILP',
    },
    'ru-RU': {
      'app.title': 'Микросеть ст. Циньлин (MILP)',
      'mode.islanded': 'Автономный',
      'mode.grid': 'Сетевой',
      'status.connecting': 'Подключение',
      'status.connected': 'SQLite активна',
      'status.failed': 'Ошибка сети',
      'theme.nord': 'Полярная ночь',
      'theme.arctic': 'Арктический лёд',
      'tab.overview': 'Обзор',
      'tab.weekly': 'Недельный',
      'tab.daily': 'Суточный',
      'tab.hourly': 'Скользящий',
      'tab.assets': 'ДГУ и ВИЭ/H2',
      'tab.solver': 'Защита и решатель',
      'tab.control': 'Контроль и аудит',
      'tier.weekly': 'Неделя',
      'tier.daily': 'Сутки',
      'tier.hourly': 'Операт.',
      'kpi.penetration': 'Доля ВИЭ',
      'kpi.utilization': 'Освоение',
      'kpi.diesel': 'Дизель',
      'kpi.saved': 'Экономия',
      'kpi.h2': 'Запас H2',
      'kpi.soc': 'АКБ SOC',
      'kpi.zero_dg': 'Без ДГУ',
      'kpi.security': 'Безопасн.',
      'sec.pass': 'НОРМА',
      'sec.warn': 'ТРЕВОГА',
      'action.cascade': 'Каскад 3 уровней',
      'action.open_screen': 'Большой экран',
      'action.screen_weekly': 'Экран недели',
      'action.screen_daily': 'Экран суток',
      'action.screen_intraday': 'Опер. экран',
      'action.export_csv': 'Экспорт CSV',
      'action.refresh': 'Обновить',
      'action.solve_weekly': 'Решить неделю',
      'action.solve_daily': 'Решить сутки',
      'action.solve_hourly': 'Шаг окна',
      'action.sim_rolling': 'Цикл симуляции',
      'action.publish': 'Утвердить',
      'action.execute': 'Выполнить',
      'action.save_case': 'Сохранить',
      'action.sync_modules': 'Синхр. в 3 ур.',
      'action.reset_case': 'Сбросить базу',
      'action.save_security': 'Сохранить уставки',
      'action.sync_sec_modules': 'Уставки в 3 ур.',
      'action.probe_solver': 'Проверить',
      'action.reset_rt': 'Сброс сост.',
      'action.pause': 'Пауза авто',
      'action.resume': 'Пуск авто',
      'action.rollback': 'Откат версии',
      'action.cancel': 'Отмена',
      'action.confirm': 'Подтвердить',
      'panel.power_balance': 'Баланс мощности ВИЭ / H2 / АКБ / ДГУ',
      'panel.h2_soc_fuel': 'Уровень H2 / SOC / Расход дизеля',
      'panel.energy_mix': 'Структура',
      'panel.metrics_summary': 'Показатели ВИЭ и экономии топлива',
      'panel.weekly_chart': 'График 7 сут. и запас водорода',
      'panel.daily_chart': 'Суточный баланс и расход топлива',
      'panel.hourly_chart': 'Скользящее окно и факт',
      'panel.dispatch_table': 'Таблица графика',
      'panel.diesel_list': 'Оборудование и параметры',
      'panel.fuel_curve': 'Кривая топлива',
      'panel.fuel_curve_title': 'Кусочно-линейный расход (кВт / л·ч⁻¹)',
      'panel.solver_catalog': 'Решатели MILP',
      'panel.runtime_state': 'Текущее состояние узлов',
      'panel.audit_log': 'Журнал операций и расхода топлива',
      'col.tier': 'Уровень',
      'col.plan_id': 'Код плана',
      'col.demand_kwh': 'Нагр. (кВт·ч)',
      'col.ren_used_kwh': 'ВИЭ (кВт·ч)',
      'col.curtail_kwh': 'Огр. (кВт·ч)',
      'col.h2_prod_kg': 'H2 (кг)',
      'col.fc_kwh': 'ТЭ (кВт·ч)',
      'col.diesel_l': 'Дизель (л)',
      'col.saved_l': 'Экон. (л)',
      'col.carbon_saved': 'CO2 (кг)',
      'col.security': 'Безоп.',
      'col.mode_eval': 'Оценка мод.',
      'col.dispatch_link': 'Переход',
      'col.device': 'Узел',
      'col.type': 'Тип',
      'col.min_p': 'Мин (кВт)',
      'col.max_p': 'Макс (кВт)',
      'col.cap_param': 'Ёмк. / Цена',
      'col.eff_param': 'КПД / Коэф.',
      'col.power_kw': 'Мощн. (кВт)',
      'col.lph': 'Расход (л/ч)',
      'col.sfc': 'Уд. (л/кВт·ч)',
      'col.solver': 'Решатель',
      'col.status': 'Статус',
      'col.backend': 'Интерфейс',
      'col.detail': 'Детали',
      'col.value': 'Значение',
      'col.time': 'Время (UTC)',
      'col.action': 'Действие',
      'fld.time_limit': 'Лимит (с)',
      'fld.mip_gap': 'MIP Gap',
      'fld.islanded': 'Режим сети',
      'fld.load_res': 'Резерв нагр.',
      'fld.wind_res': 'Резерв ветра',
      'fld.pv_res': 'Резерв ФЭС',
      'fld.gf_ratio': 'Доля VSG',
      'fld.curt_pen': 'Штраф огр.',
      'chart.wind': 'Ветер',
      'chart.pv': 'ФЭС',
      'chart.fc': 'ТЭ (H2)',
      'chart.diesel': 'ДГУ',
      'chart.bat_net': 'АКБ нетто',
      'chart.ely': 'Электролиз',
      'chart.load': 'Нагрузка',
      'chart.soc': 'SOC (%)',
      'chart.h2': 'H2 (кг)',
      'chart.fuel': 'Топливо (л)',
      'chart.empty': 'Запустите MILP для построения графиков',
      'solver.avail': 'Доступен',
      'solver.unavail': 'Недоступен',
      'ctrl.auto_on': 'Автоцикл: ВКЛ',
      'ctrl.auto_off': 'Автоцикл: ПАУЗА',
      'confirm.reset_case': 'Сбросить настройки ст. Циньлин по умолчанию?',
      'confirm.reset_rt': 'Сбросить текущее состояние оборудования?',
      'confirm.rollback': 'Снять публикацию текущего плана?',
      'toast.solving': 'Расчёт {name} MILP…',
      'toast.solved': '{name} решён ({sec}с)',
      'toast.saved': 'Сохранено в SQLite',
      'toast.sim_done': 'Симуляция {n} шагов завершена',
      'toast.exported': 'Экспорт CSV: {name}',
      'cmd.screen': 'Экран',
      'cmd.dispatch': 'MILP',
    },
  };

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];

  const VALID_TABS = ['overview', 'weekly', 'daily', 'hourly', 'assets', 'solver', 'control'];
  const rawParams = new URLSearchParams(window.location.search);
  const initTabRaw = rawParams.get('tab') || 'overview';
  const initTab = VALID_TABS.includes(initTabRaw) ? initTabRaw : 'overview';
  const isEmbed = rawParams.get('embed') === '1' || window.self !== window.top;
  if (!isEmbed && rawParams.get('standalone') !== '1') {
    window.location.replace(`/#mod:console/${initTab}`);
    return;
  }
  if (isEmbed) document.body.classList.add('is-embed');

  function notifyParent(type, payload = {}) {
    if (isEmbed && window.parent && window.parent !== window) {
      try { window.parent.postMessage({ type, ...payload }, '*'); } catch (_) {}
    }
  }

  function navigatePortal(payload) {
    if (isEmbed && window.parent && window.parent !== window) {
      notifyParent('schedule:navigate', payload);
    } else if (payload.view) {
      window.location.href = `/screen/${payload.view}`;
    } else if (payload.module && payload.subpage) {
      window.location.href = `/${payload.module}/${payload.subpage}${payload.query ? `?${payload.query}` : ''}`;
    }
  }

  const state = {
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    activeTab: initTab,
    ovSource: 'weekly',
    caseData: null,
    runtime: null,
    control: null,
    plans: { weekly: null, daily: null, hourly: null },
    evaluations: {},
    moduleControls: {},
    datasources: {},
    rollingSim: null,
    pages: { weekly: 0, daily: 0, hourly: 0 },
    pageSize: 16,
    selectedDgIdx: 0,
  };

  function t(key, params = {}) {
    const dict = I18N_DICT[state.lang] || I18N_DICT['zh-CN'];
    let text = dict[key] ?? I18N_DICT['zh-CN'][key] ?? key;
    Object.entries(params).forEach(([k, v]) => {
      text = text.replace(`{${k}}`, String(v));
    });
    return text;
  }

  function applyI18n() {
    document.documentElement.lang = state.lang;
    $$('[data-i18n]').forEach((el) => {
      const k = el.dataset.i18n;
      el.textContent = t(k);
      if (el.classList.contains('tab')) el.title = t(k);
    });
    window.ScheduleTheme?.updatePolarBadge($('#polar-badge'), state.lang);
    renderAll();
  }

  function chartPalette() {
    return window.ScheduleTheme.readChartPalette();
  }

  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { 'Content-Type': 'application/json' },
      ...opts,
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
    return body;
  }

  function toast(msg, type = 'info') {
    $('#toast').textContent = msg;
    window.ScheduleTheme?.showToast(msg, type);
  }

  function confirmAction(title, body, onConfirm) {
    const modal = $('#confirm-modal');
    $('#modal-title').textContent = title;
    $('#modal-body').textContent = body;
    modal.hidden = false;
    const cancelBtn = $('#modal-cancel');
    const okBtn = $('#modal-confirm');
    cancelBtn.focus();
    const cleanup = () => {
      modal.hidden = true;
      cancelBtn.onclick = null;
      okBtn.onclick = null;
    };
    cancelBtn.onclick = cleanup;
    okBtn.onclick = async () => {
      cleanup();
      await onConfirm();
    };
  }

  /* 通用 Canvas 2D 多序列折线图（含主题同步、面积渐变、图例显隐切换、十字准星与发光数据节点） */
  const chartCache = new WeakMap();

  function withAlpha(color, alpha) {
    if (!color) return `rgba(56,189,248,${alpha})`;
    if (color.startsWith('#')) {
      const hex = color.slice(1);
      const full = hex.length === 3 ? hex.split('').map((c) => c + c).join('') : hex.slice(0, 6);
      const r = parseInt(full.slice(0, 2), 16) || 0;
      const g = parseInt(full.slice(2, 4), 16) || 0;
      const b = parseInt(full.slice(4, 6), 16) || 0;
      return `rgba(${r},${g},${b},${alpha})`;
    }
    return color;
  }

  function drawLineChart(canvas, config) {
    if (!canvas) return;
    chartCache.set(canvas, config);
    if (!canvas._hiddenSeries) canvas._hiddenSeries = new Set();
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width;
    const H = rect.height;
    const pal = chartPalette();

    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, W, H);

    const allSeries = (config.series || []).filter((s) => s.values && s.values.length);
    if (!allSeries.length) {
      ctx.fillStyle = pal.axis;
      ctx.font = '12px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(t('chart.empty'), W / 2, H / 2);
      return;
    }

    const visibleSeries = allSeries.filter((s, idx) => !canvas._hiddenSeries.has(s.key || idx));
    const series = visibleSeries.length ? visibleSeries : allSeries;

    const pad = { l: 48, r: 14, t: 24, b: 24 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);
    const n = allSeries[0].values.length;

    let minV = config.minVal ?? Infinity;
    let maxV = config.maxVal ?? -Infinity;
    series.forEach((s) => {
      s.values.forEach((v) => {
        if (v < minV) minV = v;
        if (v > maxV) maxV = v;
      });
    });
    if (minV > 0) minV = 0;
    if (maxV <= minV) maxV = minV + 10;
    const span = maxV - minV;

    // 水平虚线网格 + Y 刻度
    ctx.strokeStyle = pal.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.fillStyle = pal.axis;
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'right';
    const ticks = 4;
    for (let i = 0; i <= ticks; i++) {
      const frac = i / ticks;
      const y = pad.t + ph * (1 - frac);
      const val = minV + span * frac;
      ctx.beginPath();
      ctx.moveTo(pad.l, y);
      ctx.lineTo(W - pad.r, y);
      ctx.stroke();
      ctx.fillText(val.toFixed(val >= 100 ? 0 : 1), pad.l - 6, y + 3.5);
    }
    ctx.setLineDash([]);

    // Y 轴单位
    if (config.unit) {
      ctx.textAlign = 'left';
      ctx.fillStyle = pal.axis;
      ctx.fillText(config.unit, 6, 13);
    }

    // 顶部可交互紧凑图例（点击切换显隐）
    let lx = pad.l + 36;
    const legendHits = [];
    ctx.font = '11px Inter, sans-serif';
    allSeries.forEach((s, idx) => {
      const key = s.key || idx;
      const tw = ctx.measureText(s.label).width;
      const itemW = tw + 22;
      if (lx + itemW > W - 8) return;
      const hidden = canvas._hiddenSeries.has(key);
      ctx.globalAlpha = hidden ? 0.35 : 1;
      ctx.fillStyle = s.color;
      ctx.fillRect(lx, 7, 10, 3);
      ctx.fillStyle = pal.axis;
      ctx.textAlign = 'left';
      ctx.fillText(s.label, lx + 14, 12);
      if (hidden) {
        ctx.strokeStyle = pal.axis;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(lx + 14, 9);
        ctx.lineTo(lx + 14 + tw, 9);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      legendHits.push({ x1: lx - 2, x2: lx + itemW, y1: 0, y2: 20, key });
      lx += itemW + 6;
    });
    canvas._legendHits = legendHits;

    // X 轴刻度
    ctx.fillStyle = pal.axis;
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'center';
    const xCount = Math.min(6, n);
    for (let i = 0; i < xCount; i++) {
      const idx = Math.round((i * (n - 1)) / Math.max(1, xCount - 1));
      const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
      const lbl = config.labels ? config.labels[idx] : String(idx);
      ctx.fillText(lbl, x, H - 6);
    }

    // 柔和垂直面积渐变填充
    series.forEach((s) => {
      if (!s.area) return;
      const grad = ctx.createLinearGradient(0, pad.t, 0, pad.t + ph);
      grad.addColorStop(0, withAlpha(s.color, pal.dark ? 0.24 : 0.17));
      grad.addColorStop(1, withAlpha(s.color, 0.01));
      ctx.fillStyle = grad;
      ctx.beginPath();
      s.values.forEach((v, idx) => {
        const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
        const y = pad.t + ph * (1 - (v - minV) / span);
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.lineTo(pad.l + pw, pad.t + ph);
      ctx.lineTo(pad.l, pad.t + ph);
      ctx.closePath();
      ctx.fill();
    });

    // 绘制折线
    series.forEach((s) => {
      ctx.beginPath();
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 1.8;
      if (s.dashed) ctx.setLineDash([4, 3]);
      else ctx.setLineDash([]);
      s.values.forEach((v, idx) => {
        const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
        const y = pad.t + ph * (1 - (v - minV) / span);
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // 悬停十字准星、发光节点与半透明圆角胶囊浮标
    if (typeof config.hoverIdx === 'number' && config.hoverIdx >= 0 && config.hoverIdx < n) {
      const idx = config.hoverIdx;
      const hx = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.strokeStyle = pal.crosshair;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(hx, pad.t);
      ctx.lineTo(hx, pad.t + ph);
      ctx.stroke();

      series.forEach((s) => {
        const hy = pad.t + ph * (1 - (s.values[idx] - minV) / span);
        ctx.fillStyle = withAlpha(s.color, 0.28);
        ctx.beginPath();
        ctx.arc(hx, hy, 5.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = s.color;
        ctx.strokeStyle = pal.bg;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(hx, hy, 3.1, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      });

      const title = String(config.labels ? config.labels[idx] : `#${idx}`);
      const rows = series.map((s) => ({
        label: String(s.label ?? ''),
        val: `${Number(s.values[idx]).toFixed(1)}${s.unit ? ' ' + s.unit : ''}`,
        color: s.color,
      }));
      const truncateText = (text, maxW) => {
        const str = String(text ?? '');
        if (!str || maxW <= 0) return '';
        if (ctx.measureText(str).width <= maxW) return str;
        const ell = '…';
        const ellW = ctx.measureText(ell).width;
        if (ellW > maxW) return '';
        let lo = 0;
        let hi = str.length;
        while (lo < hi) {
          const mid = Math.ceil((lo + hi) / 2);
          if (ctx.measureText(str.slice(0, mid)).width + ellW <= maxW) lo = mid;
          else hi = mid - 1;
        }
        return lo > 0 ? `${str.slice(0, lo)}${ell}` : ell;
      };

      ctx.save();
      ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
      const titleW = ctx.measureText(title).width + 16;
      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
      const measured = rows.map((r) => {
        const labelW = ctx.measureText(r.label).width;
        const valW = ctx.measureText(r.val).width;
        // 左侧留白+色点共 19px，名称与数值间距 12px，右侧留白 8px
        return { ...r, labelW, valW, rowW: 19 + labelW + 12 + valW + 8 };
      });
      const naturalW = Math.ceil(Math.max(titleW, ...measured.map((r) => r.rowW)));
      const maxBoxW = Math.max(120, Math.floor(pw - 12));
      const boxW = Math.min(maxBoxW, Math.max(124, naturalW));
      const boxH = 22 + measured.length * 15;

      // 水平翻转并严格钳位在绘图区安全边界内，纵向防底部越界
      const rawBx = hx + 10 + boxW > pad.l + pw - 4 ? hx - boxW - 10 : hx + 10;
      const minBx = pad.l + 4;
      const maxBx = Math.max(minBx, pad.l + pw - boxW - 4);
      const bx = Math.max(minBx, Math.min(maxBx, rawBx));
      const minBy = pad.t + 4;
      const maxBy = Math.max(minBy, pad.t + ph - boxH - 4);
      const by = Math.max(minBy, Math.min(maxBy, pad.t + 4));

      ctx.fillStyle = pal.labelBg;
      ctx.strokeStyle = pal.labelBorder;
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(bx, by, boxW, boxH, 6); else ctx.rect(bx, by, boxW, boxH);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = pal.labelText;
      ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
      ctx.textAlign = 'left';
      ctx.fillText(truncateText(title, boxW - 16), bx + 8, by + 14);

      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
      measured.forEach((r, ri) => {
        const ry = by + 29 + ri * 15;
        ctx.fillStyle = r.color;
        ctx.fillRect(bx + 8, ry - 7, 7, 7);
        // 优先完整绘制右侧数值，绝不截断
        ctx.fillStyle = pal.labelText;
        ctx.textAlign = 'right';
        ctx.fillText(r.val, bx + boxW - 8, ry);
        // 左侧名称仅超宽时省略
        const availLabelW = boxW - 19 - 8 - r.valW - 10;
        ctx.textAlign = 'left';
        ctx.fillText(truncateText(r.label, availLabelW), bx + 19, ry);
      });
      ctx.restore();
    }

    if (!canvas._hoverBound) {
      canvas._hoverBound = true;
      canvas.addEventListener('mousemove', (ev) => {
        const cfg = chartCache.get(canvas);
        if (!cfg || !cfg.series?.length) return;
        const r = canvas.getBoundingClientRect();
        const x = ev.clientX - r.left;
        const y = ev.clientY - r.top;
        const hit = (canvas._legendHits || []).find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        canvas.style.cursor = hit ? 'pointer' : 'crosshair';
        if (y <= 22) return;
        const len = cfg.series[0].values.length;
        const frac = Math.min(1, Math.max(0, (x - 48) / Math.max(1, r.width - 62)));
        cfg.hoverIdx = Math.round(frac * (len - 1));
        drawLineChart(canvas, cfg);
      });
      canvas.addEventListener('click', (ev) => {
        const cfg = chartCache.get(canvas);
        if (!cfg || !canvas._legendHits?.length) return;
        const r = canvas.getBoundingClientRect();
        const x = ev.clientX - r.left;
        const y = ev.clientY - r.top;
        const hit = canvas._legendHits.find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        if (!hit) return;
        if (canvas._hiddenSeries.has(hit.key)) canvas._hiddenSeries.delete(hit.key);
        else canvas._hiddenSeries.add(hit.key);
        drawLineChart(canvas, cfg);
      });
      canvas.addEventListener('mouseleave', () => {
        const cfg = chartCache.get(canvas);
        if (!cfg) return;
        cfg.hoverIdx = null;
        drawLineChart(canvas, cfg);
      });
    }
  }

  function extractRowsSeries(rows) {
    const wind = [];
    const pv = [];
    const fc = [];
    const diesel = [];
    const batNet = [];
    const ely = [];
    const totalLoad = [];
    const soc = [];
    const h2 = [];
    const fuel = [];
    const labels = [];

    rows.forEach((r) => {
      labels.push(`T${r.step}`);
      const w = Number(r.renewables?.wind || 0);
      const p = Number(r.renewables?.pv || 0);
      const d = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const f = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const e = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
      const bn = Object.values(r.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
      const fl = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const firstBat = Object.values(r.batteries || {})[0];
      const firstH2 = Object.values(r.hydrogen || {})[0];
      const fLph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);

      wind.push(w);
      pv.push(p);
      fc.push(f);
      diesel.push(d);
      batNet.push(bn);
      ely.push(e);
      totalLoad.push(Number(r.demand_kw || 0) + fl);
      soc.push(firstBat ? Number(firstBat.soc_pct || 0) : 0);
      h2.push(firstH2 ? Number(firstH2.level_kg || 0) : 0);
      fuel.push(fLph);
    });
    return { labels, wind, pv, fc, diesel, batNet, ely, totalLoad, soc, h2, fuel };
  }

  function activeOverviewPlan() {
    return state.plans[state.ovSource] || state.plans.weekly || state.plans.daily || state.plans.hourly;
  }

  function renderKpis() {
    const plan = activeOverviewPlan();
    const rt = state.runtime;
    const fmt = (v, d = 1) => (v !== null && v !== undefined && Number.isFinite(Number(v)) ? Number(v).toFixed(d) : '—');
    if (plan) {
      const m = plan.energy_metrics || {};
      $('#kpi-pen').textContent = fmt(m.renewable_penetration_pct, 1);
      $('#kpi-util').textContent = fmt(m.renewable_utilization_pct, 1);
      $('#kpi-diesel').textContent = fmt(plan.fuel_summary?.total_liters, 1);
      $('#kpi-saved').textContent = fmt(m.estimated_diesel_saved_liters, 1);
      $('#kpi-zero').textContent = fmt(m.zero_diesel_ratio_pct, 1);
      const sec = plan.security_report;
      const secEl = $('#kpi-sec');
      secEl.textContent = sec ? (sec.passed ? t('sec.pass') : t('sec.warn')) : '—';
      secEl.className = `pill ${sec ? (sec.passed ? 'pill-ok' : 'pill-danger') : 'pill-info'}`;
    } else {
      ['#kpi-pen', '#kpi-util', '#kpi-diesel', '#kpi-saved', '#kpi-zero'].forEach((id) => { $(id).textContent = '—'; });
      $('#kpi-sec').textContent = '—';
      $('#kpi-sec').className = 'pill pill-info';
    }
    if (rt) {
      const h2v = Object.values(rt.hydrogen_level_kg || {})[0];
      const socv = Object.values(rt.battery_soc || {})[0];
      $('#kpi-h2').textContent = h2v !== undefined ? Number(h2v).toFixed(1) : '—';
      $('#kpi-soc').textContent = socv !== undefined ? (Number(socv) * 100).toFixed(1) : '—';
    } else {
      $('#kpi-h2').textContent = '—';
      $('#kpi-soc').textContent = '—';
    }
    const mb = $('#mode-badge');
    if (state.caseData) {
      const isl = state.caseData.grid?.islanded !== false;
      mb.textContent = isl ? t('mode.islanded') : t('mode.grid');
      mb.className = `pill ${isl ? 'pill-ok' : 'pill-warn'}`;
    } else {
      mb.textContent = '—';
      mb.className = 'pill pill-info';
    }
  }

  function renderOverview() {
    const plan = activeOverviewPlan();
    const pal = chartPalette();
    if (plan && plan.dispatch?.length) {
      const s = extractRowsSeries(plan.dispatch);
      const m = plan.energy_metrics || {};
      const dt = (plan.interval_minutes || 60) / 60;
      const windE = s.wind.reduce((a, v) => a + v * dt, 0);
      const pvE = s.pv.reduce((a, v) => a + v * dt, 0);
      window.ScheduleTheme?.renderMixDonut(
        $('#svg-ov-mix'),
        [
          { label: t('chart.wind'), value: windE, color: pal.wind },
          { label: t('chart.pv'), value: pvE, color: pal.pv },
          { label: t('chart.fc'), value: m.fuel_cell_generation_kwh || 0, color: pal.fc },
          { label: t('chart.diesel'), value: m.diesel_generation_kwh || 0, color: pal.diesel },
        ],
        { centerText: `${(m.renewable_penetration_pct ?? 0).toFixed(0)}%`, centerSub: 'REN' }
      );
      window.ScheduleTheme?.renderArcGauge($('#svg-ov-pen'), m.renewable_penetration_pct ?? 0, {
        max: 100,
        unit: '%',
        label: t('kpi.penetration'),
        color: pal.wind,
      });
      window.ScheduleTheme?.renderArcGauge($('#svg-ov-zero'), m.zero_diesel_ratio_pct ?? 0, {
        max: 100,
        unit: '%',
        label: t('kpi.zero_dg'),
        color: pal.ok,
      });
      $('#ov-plan-meta').textContent = `${plan.plan_id} | ${plan.solver_report.solver.toUpperCase()} | ${plan.solver_report.elapsed_seconds}s`;
      drawLineChart($('#cv-ov-power'), {
        unit: 'kW',
        labels: s.labels,
        series: [
          { key: 'load', label: t('chart.load'), values: s.totalLoad, color: pal.load, width: 2.0 },
          { key: 'wind', label: t('chart.wind'), values: s.wind, color: pal.wind, area: true },
          { key: 'pv', label: t('chart.pv'), values: s.pv, color: pal.pv, area: true },
          { key: 'fc', label: t('chart.fc'), values: s.fc, color: pal.fc, area: true },
          { key: 'ely', label: t('chart.ely'), values: s.ely, color: pal.ely, dashed: true },
          { key: 'diesel', label: t('chart.diesel'), values: s.diesel, color: pal.diesel, width: 2.0 },
        ],
      });
      drawLineChart($('#cv-ov-energy'), {
        unit: '% / kg',
        labels: s.labels,
        series: [
          { key: 'soc', label: t('chart.soc'), values: s.soc, color: pal.bat, area: true },
          { key: 'h2', label: t('chart.h2'), values: s.h2, color: pal.fc, area: true },
          { key: 'fuel', label: t('chart.fuel'), values: plan.fuel_summary?.interval_liters || [], color: pal.diesel, dashed: true },
        ],
      });
    } else {
      window.ScheduleTheme?.renderMixDonut($('#svg-ov-mix'), [], { centerText: '—', centerSub: 'REN' });
      window.ScheduleTheme?.renderArcGauge($('#svg-ov-pen'), 0, { label: t('kpi.penetration'), color: pal.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-ov-zero'), 0, { label: t('kpi.zero_dg'), color: pal.ok });
      drawLineChart($('#cv-ov-power'), { series: [] });
      drawLineChart($('#cv-ov-energy'), { series: [] });
    }

    const tiers = [
      ['weekly', 'weekly'],
      ['daily', 'daily'],
      ['hourly', 'intraday'],
    ];
    $('#tb-ov-summary').innerHTML = tiers
      .map(([k, modKey]) => {
        const p = state.plans[k];
        const ev = state.evaluations?.[modKey];
        const evCell = ev && ev.valid_count
          ? `<span class="meta-text" title="${ev.best_diesel_mode_name || ''}">${ev.valid_count}/${ev.total_count} · ${Number(ev.max_diesel_saving_pct || 0) > 0.05 ? `-${Number(ev.max_diesel_saving_pct).toFixed(1)}%` : `${Number(ev.best_diesel_liters || 0).toFixed(0)}L`}</span>`
          : `<span class="meta-text">0/${ev?.total_count ?? 0}</span>`;
        const linkBtns = `<div class="tier-link-btns">
          <button type="button" class="btn btn-xs" data-nav-mod="${modKey}" data-nav-sub="input">输入</button>
          <button type="button" class="btn btn-xs" data-nav-mod="${modKey}" data-nav-sub="run">算法</button>
          <button type="button" class="btn btn-xs" data-nav-mod="${modKey}" data-nav-sub="output">输出</button>
          <button type="button" class="btn btn-primary btn-xs" data-nav-mod="${modKey}" data-nav-sub="output" data-nav-q="view=compare">对比</button>
        </div>`;
        if (!p) {
          return `<tr><td>${t(`tier.${k}`)}</td><td>—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td>—</td><td>${evCell}</td><td>${linkBtns}</td></tr>`;
        }
        const m = p.energy_metrics || {};
        const isSolved = p.status === 'solved';
        const ok = isSolved && p.security_report?.passed !== false;
        const statusPill = !isSolved
          ? `<span class="pill pill-info" title="${p.status}">NOT SOLVED</span>`
          : `<span class="pill ${ok ? 'pill-ok' : 'pill-danger'}">${ok ? t('sec.pass') : t('sec.warn')}</span>`;
        return `<tr>
          <td>${t(`tier.${k}`)}</td>
          <td class="meta-text">${p.plan_id}</td>
          <td class="num">${isSolved ? (m.total_demand_kwh + m.total_flexible_load_kwh).toFixed(1) : '—'}</td>
          <td class="num">${isSolved ? m.total_renewable_used_kwh.toFixed(1) : '—'}</td>
          <td class="num">${isSolved ? m.total_renewable_curtailed_kwh.toFixed(1) : '—'}</td>
          <td class="num">${isSolved ? m.hydrogen_produced_kg.toFixed(2) : '—'}</td>
          <td class="num">${isSolved ? m.fuel_cell_generation_kwh.toFixed(1) : '—'}</td>
          <td class="num">${isSolved ? p.fuel_summary.total_liters.toFixed(2) : '—'}</td>
          <td class="num">${isSolved ? m.estimated_diesel_saved_liters.toFixed(1) : '—'}</td>
          <td class="num">${isSolved ? m.carbon_reduced_kg.toFixed(1) : '—'}</td>
          <td>${statusPill}</td>
          <td>${evCell}</td>
          <td>${linkBtns}</td>
        </tr>`;
      })
      .join('');

    $$('[data-nav-mod]').forEach((btn) => {
      btn.onclick = () => navigatePortal({
        module: btn.dataset.navMod,
        subpage: btn.dataset.navSub,
        query: btn.dataset.navQ || '',
      });
    });
  }

  function renderPlanTab(kind) {
    const plan = kind === 'hourly' && state.rollingSim ? null : state.plans[kind];
    const rows = kind === 'hourly' && state.rollingSim ? state.rollingSim.executed_trajectory : plan?.dispatch || [];
    const metaEl = $(`#meta-${kind}`);
    const pal = chartPalette();

    if (kind === 'hourly' && state.rollingSim) {
      const sim = state.rollingSim;
      metaEl.textContent = `${sim.simulation_id} | ${sim.rolling_steps} steps | ${sim.fuel_summary.total_liters.toFixed(2)} L | ${sim.energy_metrics.renewable_penetration_pct.toFixed(1)}%`;
    } else if (plan) {
      metaEl.textContent = `${plan.plan_id} | ${plan.fuel_summary.total_liters.toFixed(2)} L | ${plan.energy_metrics.renewable_penetration_pct.toFixed(1)}% | ${plan.solver_report.elapsed_seconds}s`;
    } else {
      metaEl.textContent = '—';
    }

    const canvas = $(`#cv-${kind}`);
    if (rows.length) {
      const s = extractRowsSeries(rows);
      drawLineChart(canvas, {
        unit: 'kW / kg',
        labels: s.labels,
        series: [
          { label: t('chart.load'), values: s.totalLoad, color: pal.load, width: 2.0 },
          { label: t('chart.wind'), values: s.wind, color: pal.wind },
          { label: t('chart.pv'), values: s.pv, color: pal.pv },
          { label: t('chart.fc'), values: s.fc, color: pal.fc },
          { label: t('chart.ely'), values: s.ely, color: pal.ely, dashed: true },
          { label: t('chart.diesel'), values: s.diesel, color: pal.diesel },
          { label: t('chart.h2'), values: s.h2, color: pal.bat, dashed: true },
        ],
      });
    } else {
      drawLineChart(canvas, { series: [] });
    }

    const totalPages = Math.max(1, Math.ceil(rows.length / state.pageSize));
    state.pages[kind] = Math.min(state.pages[kind], totalPages - 1);
    const page = state.pages[kind];
    $(`#pg-${kind}`).textContent = `${page + 1} / ${totalPages}`;

    $(`#th-${kind}`).innerHTML = `<tr>
      <th>#</th>
      <th class="num">${t('chart.load')} (kW)</th>
      <th class="num">${t('chart.wind')} (kW)</th>
      <th class="num">${t('chart.pv')} (kW)</th>
      <th class="num">${t('chart.ely')} (kW)</th>
      <th class="num">${t('chart.fc')} (kW)</th>
      <th class="num">${t('chart.diesel')} (kW)</th>
      <th class="num">SOC (%)</th>
      <th class="num">H2 (kg)</th>
    </tr>`;

    const slice = rows.slice(page * state.pageSize, (page + 1) * state.pageSize);
    $(`#tb-${kind}`).innerHTML =
      slice
        .map((r) => {
          const load = Number(r.demand_kw || 0) + Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
          const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
          const ely = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
          const fc = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
          const bat = Object.values(r.batteries || {})[0];
          const h2 = Object.values(r.hydrogen || {})[0];
          return `<tr>
            <td class="meta-text">T${r.step}</td>
            <td class="num">${load.toFixed(1)}</td>
            <td class="num">${Number(r.renewables?.wind || 0).toFixed(1)}</td>
            <td class="num">${Number(r.renewables?.pv || 0).toFixed(1)}</td>
            <td class="num">${ely.toFixed(1)}</td>
            <td class="num">${fc.toFixed(1)}</td>
            <td class="num">${dg.toFixed(1)}</td>
            <td class="num">${bat ? Number(bat.soc_pct).toFixed(1) : '—'}</td>
            <td class="num">${h2 ? Number(h2.level_kg).toFixed(2) : '—'}</td>
          </tr>`;
        })
        .join('') || `<tr><td colspan="9" class="meta-text">—</td></tr>`;
  }

  function renderAssets() {
    const c = state.caseData;
    if (!c) {
      $('#tb-assets').innerHTML = '<tr><td colspan="6" class="meta-text">—</td></tr>';
      $('#dg-curve-select').innerHTML = '';
      $('#tb-fuel-curve').innerHTML = '<tr><td colspan="4" class="meta-text">—</td></tr>';
      drawLineChart($('#cv-fuel-curve'), { series: [], emptyText: '—' });
      return;
    }
    const rows = [];
    c.generators.forEach((g, idx) => {
      rows.push(`<tr>
        <td>${g.name}</td><td>Diesel</td>
        <td class="cell-edit"><input type="number" step="any" value="${g.min_power_kw}" data-bind="gen.${idx}.min_power_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${g.max_power_kw}" data-bind="gen.${idx}.max_power_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${g.fuel_price_per_liter}" data-bind="gen.${idx}.fuel_price_per_liter"></td>
        <td class="num">${g.grid_forming ? 'VSG' : '—'}</td>
      </tr>`);
    });
    c.renewables.forEach((r, idx) => {
      rows.push(`<tr>
        <td>${r.name}</td><td>${r.kind.toUpperCase()}</td>
        <td class="num">0.0</td>
        <td class="cell-edit"><input type="number" step="any" value="${r.capacity_kw}" data-bind="ren.${idx}.capacity_kw"></td>
        <td class="num">—</td>
        <td class="cell-edit"><input type="number" step="any" value="${r.curtailment_cost_per_kwh}" data-bind="ren.${idx}.curtailment_cost_per_kwh"></td>
      </tr>`);
    });
    c.batteries.forEach((b, idx) => {
      rows.push(`<tr>
        <td>${b.name}</td><td>BESS</td>
        <td class="num">${(b.min_soc * 100).toFixed(0)}%</td>
        <td class="cell-edit"><input type="number" step="any" value="${b.max_discharge_kw}" data-bind="bat.${idx}.max_discharge_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${b.capacity_kwh}" data-bind="bat.${idx}.capacity_kwh"></td>
        <td class="num">${(b.charge_efficiency * 100).toFixed(0)}%</td>
      </tr>`);
    });
    (c.hydrogen_systems || []).forEach((h, idx) => {
      rows.push(`<tr>
        <td>${h.electrolyzer.name}</td><td>PEM-ELY</td>
        <td class="cell-edit"><input type="number" step="any" value="${h.electrolyzer.min_power_kw}" data-bind="h2.${idx}.ely_min"></td>
        <td class="cell-edit"><input type="number" step="any" value="${h.electrolyzer.max_power_kw}" data-bind="h2.${idx}.ely_max"></td>
        <td class="cell-edit"><input type="number" step="any" value="${h.tank.capacity_kg}" data-bind="h2.${idx}.tank_cap"></td>
        <td class="cell-edit"><input type="number" step="any" value="${h.electrolyzer.kwh_per_kg_h2}" data-bind="h2.${idx}.kwh_kg"></td>
      </tr>`);
      rows.push(`<tr>
        <td>${h.fuel_cell.name}</td><td>H2-FC</td>
        <td class="cell-edit"><input type="number" step="any" value="${h.fuel_cell.min_power_kw}" data-bind="h2.${idx}.fc_min"></td>
        <td class="cell-edit"><input type="number" step="any" value="${h.fuel_cell.max_power_kw}" data-bind="h2.${idx}.fc_max"></td>
        <td class="num">${(h.tank.initial_level_fraction * h.tank.capacity_kg).toFixed(1)} kg</td>
        <td class="cell-edit"><input type="number" step="any" value="${h.fuel_cell.kg_h2_per_kwh}" data-bind="h2.${idx}.kg_kwh"></td>
      </tr>`);
    });
    (c.flexible_loads || []).forEach((f, idx) => {
      rows.push(`<tr>
        <td>${f.name}</td><td>${f.category}</td>
        <td class="cell-edit"><input type="number" step="any" value="${f.min_kw}" data-bind="fl.${idx}.min_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${f.max_kw}" data-bind="fl.${idx}.max_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${f.shiftable_energy_kwh}" data-bind="fl.${idx}.shiftable_energy_kwh"></td>
        <td class="num">${(f.energy_tolerance_fraction * 100).toFixed(0)}%</td>
      </tr>`);
    });
    $('#tb-assets').innerHTML = rows.join('');

    const sel = $('#dg-curve-select');
    sel.innerHTML = c.generators.map((g, i) => `<option value="${i}">${g.name}</option>`).join('');
    sel.value = String(Math.min(state.selectedDgIdx, c.generators.length - 1));
    renderFuelCurve();
  }

  function renderFuelCurve() {
    const c = state.caseData;
    if (!c || !c.generators.length) return;
    const idx = Math.min(state.selectedDgIdx, c.generators.length - 1);
    const g = c.generators[idx];
    $('#tb-fuel-curve').innerHTML = g.fuel_curve
      .map((pt, pi) => `<tr>
        <td>P${pi + 1}</td>
        <td class="cell-edit"><input type="number" step="any" value="${pt.power_kw}" data-fc-idx="${pi}" data-fc-key="power_kw"></td>
        <td class="cell-edit"><input type="number" step="any" value="${pt.liters_per_hour}" data-fc-idx="${pi}" data-fc-key="liters_per_hour"></td>
        <td class="num">${(pt.liters_per_hour / Math.max(1e-3, pt.power_kw)).toFixed(3)}</td>
      </tr>`)
      .join('');

    const pal = chartPalette();
    drawLineChart($('#cv-fuel-curve'), {
      unit: 'L/h',
      labels: g.fuel_curve.map((p) => `${p.power_kw}kW`),
      series: [{ label: g.name, values: g.fuel_curve.map((p) => p.liters_per_hour), color: pal.diesel, width: 2.2 }],
    });
  }

  function collectCaseEdits() {
    const c = structuredClone(state.caseData);
    $$('[data-bind]').forEach((inp) => {
      const val = Number(inp.value);
      if (Number.isNaN(val)) return;
      const [grp, iStr, fld] = inp.dataset.bind.split('.');
      const idx = Number(iStr);
      if (grp === 'gen') c.generators[idx][fld] = val;
      else if (grp === 'ren') c.renewables[idx][fld] = val;
      else if (grp === 'bat') {
        c.batteries[idx][fld] = val;
        if (fld === 'max_discharge_kw') c.batteries[idx].max_charge_kw = val;
      } else if (grp === 'h2') {
        const hs = c.hydrogen_systems[idx];
        if (fld === 'ely_min') hs.electrolyzer.min_power_kw = val;
        if (fld === 'ely_max') hs.electrolyzer.max_power_kw = val;
        if (fld === 'tank_cap') hs.tank.capacity_kg = val;
        if (fld === 'kwh_kg') hs.electrolyzer.kwh_per_kg_h2 = val;
        if (fld === 'fc_min') hs.fuel_cell.min_power_kw = val;
        if (fld === 'fc_max') hs.fuel_cell.max_power_kw = val;
        if (fld === 'kg_kwh') hs.fuel_cell.kg_h2_per_kwh = val;
      } else if (grp === 'fl') {
        c.flexible_loads[idx][fld] = val;
      }
    });
    const dgIdx = Math.min(state.selectedDgIdx, c.generators.length - 1);
    $$('[data-fc-idx]').forEach((inp) => {
      const pi = Number(inp.dataset.fcIdx);
      const key = inp.dataset.fcKey;
      const val = Number(inp.value);
      if (!Number.isNaN(val)) c.generators[dgIdx].fuel_curve[pi][key] = val;
    });
    return c;
  }

  function renderSecurityAndRuntime() {
    const c = state.caseData;
    if (c) {
      $('#inp-islanded').value = String(c.grid.islanded);
      $('#inp-load-res').value = c.security.load_reserve_fraction;
      $('#inp-wind-res').value = c.security.wind_reserve_fraction;
      $('#inp-pv-res').value = c.security.pv_reserve_fraction;
      $('#inp-gf-ratio').value = c.security.min_grid_forming_ratio;
      $('#inp-curt-pen').value = c.security.renewable_curtailment_penalty;
    }
    const rt = state.runtime;
    if (rt) {
      const rows = [`<tr><td>Step Index</td><td>—</td><td class="num">${rt.step_index}</td></tr>`];
      Object.entries(rt.battery_soc || {}).forEach(([id, v]) => {
        rows.push(`<tr><td>${id} (SOC)</td><td><span class="pill pill-ok">ONLINE</span></td><td class="num">${(v * 100).toFixed(2)} %</td></tr>`);
      });
      Object.entries(rt.hydrogen_level_kg || {}).forEach(([id, v]) => {
        rows.push(`<tr><td>${id} (H2)</td><td><span class="pill pill-info">TANK</span></td><td class="num">${Number(v).toFixed(2)} kg</td></tr>`);
      });
      Object.entries(rt.generator_on || {}).forEach(([id, on]) => {
        const p = rt.generator_power_kw?.[id] ?? 0;
        rows.push(`<tr><td>${id}</td><td><span class="pill ${on ? 'pill-warn' : 'pill-ok'}">${on ? 'ON' : 'OFF'}</span></td><td class="num">${Number(p).toFixed(1)} kW</td></tr>`);
      });
      $('#tb-runtime').innerHTML = rows.join('');
    } else {
      $('#tb-runtime').innerHTML = '<tr><td colspan="3" class="meta-text">—</td></tr>';
    }
  }

  async function loadSolvers() {
    const data = await api('/api/solver');
    $('#tb-solvers').innerHTML = Object.entries(data)
      .map(([name, info]) => `<tr>
        <td><strong>${name.toUpperCase()}</strong></td>
        <td><span class="pill ${info.available ? 'pill-ok' : 'pill-danger'}">${info.available ? t('solver.avail') : t('solver.unavail')}</span></td>
        <td class="meta-text">${info.executable || '—'}</td>
        <td>${info.message}</td>
      </tr>`)
      .join('');
  }

  async function loadControlAndAudit() {
    const [ctrl, audit] = await Promise.all([api('/api/control'), api('/api/audit')]);
    state.control = ctrl;
    const badge = $('#ctrl-auto-badge');
    badge.textContent = ctrl.auto_hourly_enabled ? t('ctrl.auto_on') : t('ctrl.auto_off');
    badge.className = `pill ${ctrl.auto_hourly_enabled ? 'pill-ok' : 'pill-warn'}`;
    $('#ctrl-plan-refs').textContent = `W:${ctrl.active_weekly_plan_id || '—'} | D:${ctrl.active_daily_plan_id || '—'} | E:${ctrl.last_executed_plan_id || '—'}`;
    $('#tb-audit').innerHTML =
      (audit.events || [])
        .slice(0, 40)
        .map((e) => `<tr>
          <td class="meta-text">${e.created_at.replace('T', ' ').slice(0, 19)}</td>
          <td><strong>${e.action}</strong></td>
          <td class="meta-text">${e.plan_id || '—'}</td>
          <td>${e.detail}</td>
        </tr>`)
        .join('') || `<tr><td colspan="4">—</td></tr>`;
  }

  function renderModuleControlStrip() {
    const strip = $('#ctrl-modules-strip');
    if (!strip) return;
    const mc = state.moduleControls || {};
    const ds = state.datasources || {};
    const modItems = [
      ['weekly', t('tier.weekly')],
      ['daily', t('tier.daily')],
      ['intraday', t('tier.hourly')],
    ].map(([modKey, label]) => {
      const c = mc[modKey];
      const on = c ? c.auto_enabled !== false : true;
      const modeName = c?.active_mode_id || '—';
      return `<div class="ctrl-mod-chip">
        <strong>${label}</strong>
        <span class="pill ${on ? 'pill-ok' : 'pill-warn'}">${on ? 'AUTO' : 'PAUSED'}</span>
        <span class="meta-text">${modeName}</span>
        <button type="button" class="btn btn-xs" data-ctrl-go-mod="${modKey}">日志 ›</button>
      </div>`;
    }).join('');
    const dsItems = Object.entries(ds).map(([k, v]) => `<span class="pill ${v?.exists ? 'pill-ok' : 'pill-danger'}" title="${v?.path || ''}">${k}.db</span>`).join('');
    strip.innerHTML = `<div class="ctrl-mod-cards">${modItems}</div><div class="ctrl-ds-group">${dsItems}</div>`;
    strip.querySelectorAll('[data-ctrl-go-mod]').forEach((b) => {
      b.onclick = () => navigatePortal({ module: b.dataset.ctrlGoMod, subpage: 'logs' });
    });
  }

  async function loadAllData() {
    const [health, snap] = await Promise.all([api('/api/health'), api('/api/dashboard/snapshot')]);
    state.caseData = snap.case;
    state.runtime = snap.runtime_state;
    state.control = snap.control;
    state.plans = {
      weekly: snap.plans?.weekly || null,
      daily: snap.plans?.daily || null,
      hourly: snap.plans?.hourly || null,
    };
    state.evaluations = snap.evaluations || {};
    state.moduleControls = snap.module_controls || {};
    state.datasources = snap.datasources || {};
    $('#footer-db').textContent = `SQLite: ${health.database}`;
    $('#conn-badge').textContent = t('status.connected');
    $('#conn-badge').className = 'pill pill-ok';
    await Promise.all([loadSolvers(), loadControlAndAudit()]);
    renderModuleControlStrip();
    renderAll();
  }

  function renderCharts() {
    renderOverview();
    renderPlanTab('weekly');
    renderPlanTab('daily');
    renderPlanTab('hourly');
    renderFuelCurve();
  }

  function renderAll() {
    renderKpis();
    renderOverview();
    renderPlanTab('weekly');
    renderPlanTab('daily');
    renderPlanTab('hourly');
    renderAssets();
    renderSecurityAndRuntime();
  }

  function solverPayload(extra = {}) {
    return {
      solver: $('#global-solver').value,
      time_limit_seconds: Number($('#inp-timelimit').value) || 30,
      mip_gap: Number($('#inp-mipgap').value) || 0.01,
      ...extra,
    };
  }

  async function solveTier(kind) {
    try {
      toast(t('toast.solving', { name: t(`tier.${kind}`) }));
      const extra = {};
      if (kind === 'daily') extra.day_index = Number($('#daily-day-index').value) || 0;
      if (kind === 'hourly') extra.use_runtime_state = true;
      const plan = await api(`/api/${kind}-plan/solve`, { method: 'POST', body: JSON.stringify(solverPayload(extra)) });
      state.plans[kind] = plan;
      if (kind === 'hourly') state.rollingSim = null;
      state.ovSource = kind;
      state.runtime = await api('/api/runtime-state');
      renderAll();
      await loadControlAndAudit();
      notifyParent('schedule:data-changed');
      toast(t('toast.solved', { name: t(`tier.${kind}`), sec: plan.solver_report.elapsed_seconds }));
    } catch (err) {
      toast(err.message);
    }
  }

  function activateTab(tabName, notify = true) {
    const next = VALID_TABS.includes(tabName) ? tabName : 'overview';
    state.activeTab = next;
    $$('#tabs .tab').forEach((b) => b.classList.toggle('active', b.dataset.tab === next));
    $$('.view').forEach((v) => v.classList.toggle('active', v.id === next));
    if (notify) notifyParent('schedule:subpage', { module: 'console', subpage: next });
    requestAnimationFrame(() => renderCharts());
  }

  /* 事件绑定 */
  $$('#tabs .tab').forEach((btn) => {
    btn.onclick = () => activateTab(btn.dataset.tab, true);
  });

  // 拦截配置台内指向大屏或三层子页的链接，原位在门户骨架内切换
  document.addEventListener('click', (e) => {
    if (!isEmbed || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest?.('a[href]');
    if (!a) return;
    const href = a.getAttribute('href') || '';
    const ms = /^\/screen\/(system|weekly|daily|intraday)$/.exec(href);
    if (ms) {
      e.preventDefault();
      navigatePortal({ view: ms[1] });
      return;
    }
    const mm = /^\/(weekly|daily|intraday)\/(input|security|run|output|logs)(?:\?(.*))?$/.exec(href);
    if (mm) {
      e.preventDefault();
      navigatePortal({ module: mm[1], subpage: mm[2] === 'security' ? 'run' : mm[2], query: mm[3] || '' });
    }
  });

  $$('#ov-source-seg .seg').forEach((btn) => {
    btn.onclick = () => {
      $$('#ov-source-seg .seg').forEach((b) => b.classList.toggle('active', b === btn));
      state.ovSource = btn.dataset.ov;
      renderKpis();
      renderOverview();
    };
  });

  $$('.btn-solve').forEach((btn) => {
    btn.onclick = () => solveTier(btn.dataset.kind);
  });

  $$('.btn-publish-tier').forEach((btn) => {
    btn.onclick = async () => {
      const p = state.plans[btn.dataset.kind];
      if (!p) return toast('—');
      try {
        await api(`/api/control/publish?plan_id=${encodeURIComponent(p.plan_id)}`, { method: 'POST' });
        await loadControlAndAudit();
        toast(`${p.plan_id} OK`);
      } catch (e) {
        toast(e.message);
      }
    };
  });

  $('.btn-exec-hourly').onclick = async () => {
    const p = state.plans.hourly;
    if (!p) return toast('—');
    try {
      await api(`/api/control/execute?plan_id=${encodeURIComponent(p.plan_id)}`, { method: 'POST' });
      state.runtime = await api('/api/runtime-state');
      renderKpis();
      renderSecurityAndRuntime();
      await loadControlAndAudit();
      toast(`${p.plan_id} EXECUTED`);
    } catch (e) {
      toast(e.message);
    }
  };

  $('#btn-cascade').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('action.cascade') }));
      const dayIdx = Number($('#daily-day-index').value) || 0;
      const res = await api('/api/cascade/solve', { method: 'POST', body: JSON.stringify(solverPayload({ day_index: dayIdx })) });
      state.plans.weekly = res.weekly;
      state.plans.daily = res.daily;
      state.plans.hourly = res.hourly;
      state.rollingSim = null;
      state.runtime = await api('/api/runtime-state');
      renderAll();
      await loadControlAndAudit();
      notifyParent('schedule:data-changed');
      toast(t('toast.solved', { name: t('action.cascade'), sec: (res.weekly.solver_report.elapsed_seconds + res.daily.solver_report.elapsed_seconds).toFixed(1) }));
    } catch (e) {
      toast(e.message);
    }
  };

  $('#btn-sim-rolling').onclick = async () => {
    try {
      const steps = Number($('#roll-steps').value) || 8;
      const wDelta = Number($('#roll-wind-delta').value) || 0;
      toast(t('toast.solving', { name: t('action.sim_rolling') }));
      const sim = await api('/api/intraday-plan/simulate', {
        method: 'POST',
        body: JSON.stringify(solverPayload({ rolling_steps: steps, wind_perturbation_pct: wDelta })),
      });
      state.rollingSim = sim;
      state.runtime = sim.final_state;
      renderAll();
      await loadControlAndAudit();
      toast(t('toast.sim_done', { n: sim.rolling_steps }));
    } catch (e) {
      toast(e.message);
    }
  };

  $$('[data-page-kind]').forEach((btn) => {
    btn.onclick = () => {
      const k = btn.dataset.pageKind;
      const dir = Number(btn.dataset.dir);
      state.pages[k] = Math.max(0, state.pages[k] + dir);
      renderPlanTab(k);
    };
  });

  $('#dg-curve-select').onchange = (e) => {
    state.selectedDgIdx = Number(e.target.value) || 0;
    renderFuelCurve();
  };

  $('#btn-save-case').onclick = async () => {
    try {
      const updated = collectCaseEdits();
      state.caseData = await api('/api/case', { method: 'PUT', body: JSON.stringify(updated) });
      renderAll();
      await loadControlAndAudit();
      notifyParent('schedule:data-changed');
      toast(t('toast.saved'), 'ok');
    } catch (e) {
      toast(e.message, 'danger');
    }
  };

  $('#btn-sync-assets-modules').onclick = () => {
    confirmAction(
      t('action.sync_modules'),
      '将先保存当前柴油机/油耗曲线/风光氢储参数，并同步覆盖至周前、日前、日内全部计算模式的设备台账？',
      async () => {
        const updated = collectCaseEdits();
        state.caseData = await api('/api/case', { method: 'PUT', body: JSON.stringify(updated) });
        const res = await api('/api/case/sync-to-modules', {
          method: 'POST',
          body: JSON.stringify({ scope: 'assets' }),
        });
        await loadAllData();
        notifyParent('schedule:data-changed');
        toast(`已同步设备台账至 ${res.updated_modes} 套三层计算模式`, 'ok');
      }
    );
  };

  $('#btn-save-security').onclick = async () => {
    try {
      const c = structuredClone(state.caseData);
      c.grid.islanded = $('#inp-islanded').value === 'true';
      c.security.load_reserve_fraction = Number($('#inp-load-res').value);
      c.security.wind_reserve_fraction = Number($('#inp-wind-res').value);
      c.security.pv_reserve_fraction = Number($('#inp-pv-res').value);
      c.security.min_grid_forming_ratio = Number($('#inp-gf-ratio').value);
      c.security.renewable_curtailment_penalty = Number($('#inp-curt-pen').value);
      state.caseData = await api('/api/case', { method: 'PUT', body: JSON.stringify(c) });
      renderAll();
      notifyParent('schedule:data-changed');
      toast(t('toast.saved'), 'ok');
    } catch (e) {
      toast(e.message, 'danger');
    }
  };

  $('#btn-sync-sec-modules').onclick = () => {
    confirmAction(
      t('action.sync_sec_modules'),
      '将先保存当前运行模式与孤岛安全边界，并同步至周前、日前、日内全部计算模式？',
      async () => {
        const c = structuredClone(state.caseData);
        c.grid.islanded = $('#inp-islanded').value === 'true';
        c.security.load_reserve_fraction = Number($('#inp-load-res').value);
        c.security.wind_reserve_fraction = Number($('#inp-wind-res').value);
        c.security.pv_reserve_fraction = Number($('#inp-pv-res').value);
        c.security.min_grid_forming_ratio = Number($('#inp-gf-ratio').value);
        c.security.renewable_curtailment_penalty = Number($('#inp-curt-pen').value);
        state.caseData = await api('/api/case', { method: 'PUT', body: JSON.stringify(c) });
        const res = await api('/api/case/sync-to-modules', {
          method: 'POST',
          body: JSON.stringify({ scope: 'security' }),
        });
        await loadAllData();
        notifyParent('schedule:data-changed');
        toast(`已同步安全基线至 ${res.updated_modes} 套三层计算模式`, 'ok');
      }
    );
  };

  $('#btn-reset-case').onclick = () => {
    confirmAction(t('action.reset_case'), t('confirm.reset_case'), async () => {
      state.caseData = await api('/api/case/reset', { method: 'POST' });
      state.runtime = await api('/api/runtime-state');
      renderAll();
      await loadControlAndAudit();
      notifyParent('schedule:data-changed');
      toast(t('toast.saved'));
    });
  };

  $('#btn-reset-rt').onclick = () => {
    confirmAction(t('action.reset_rt'), t('confirm.reset_rt'), async () => {
      state.runtime = await api('/api/runtime-state/reset', { method: 'POST' });
      renderKpis();
      renderSecurityAndRuntime();
      await loadControlAndAudit();
      notifyParent('schedule:data-changed');
      toast(t('toast.saved'));
    });
  };

  $$('[data-control]').forEach((btn) => {
    btn.onclick = () => {
      const act = btn.dataset.control;
      const run = async () => {
        await api(`/api/control/${act}`, { method: 'POST' });
        await loadControlAndAudit();
        toast(act);
      };
      if (act === 'rollback') {
        confirmAction(t('action.rollback'), t('confirm.rollback'), run);
      } else {
        run().catch((e) => toast(e.message));
      }
    };
  });

  function exportDispatchCsv(kind) {
    const plan = kind === 'hourly' && state.rollingSim ? null : state.plans[kind];
    const rows = kind === 'hourly' && state.rollingSim ? state.rollingSim.executed_trajectory : plan?.dispatch || [];
    if (!rows.length) return toast('—', 'warn');
    const header = ['step', 'load_kw', 'wind_kw', 'pv_kw', 'electrolyzer_kw', 'fuel_cell_kw', 'diesel_kw', 'soc_pct', 'h2_kg'];
    const lines = [header.join(',')];
    rows.forEach((r) => {
      const load = Number(r.demand_kw || 0) + Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const ely = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
      const fc = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const bat = Object.values(r.batteries || {})[0];
      const h2 = Object.values(r.hydrogen || {})[0];
      lines.push([
        `T${r.step}`,
        load.toFixed(2),
        Number(r.renewables?.wind || 0).toFixed(2),
        Number(r.renewables?.pv || 0).toFixed(2),
        ely.toFixed(2),
        fc.toFixed(2),
        dg.toFixed(2),
        bat ? Number(bat.soc_pct).toFixed(2) : '',
        h2 ? Number(h2.level_kg).toFixed(3) : '',
      ].join(','));
    });
    const filename = `qinling_${kind}_${(plan?.plan_id || state.rollingSim?.simulation_id || 'dispatch')}.csv`;
    const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 200);
    toast(t('toast.exported', { name: filename }), 'ok');
  }

  $$('.btn-export-csv').forEach((btn) => {
    btn.onclick = () => exportDispatchCsv(btn.dataset.exportKind);
  });

  window.ScheduleTheme?.mountThemeSwatchButton($('#btn-theme-swatch'), (nextLang) => {
    state.lang = nextLang;
    localStorage.setItem('qinling_lang', state.lang);
    window.ScheduleTheme?.initVerticalSplitters(() => renderCharts());
    applyI18n();
  });
  window.addEventListener('schedule:themechange', () => requestAnimationFrame(() => renderCharts()));

  const cmdPalette = window.ScheduleTheme?.createCommandPalette(() => [
    { group: t('cmd.screen'), title: t('action.open_screen'), sub: '/screen/system', action: () => (window.location.href = '/screen/system') },
    { group: t('cmd.screen'), title: t('action.screen_weekly'), sub: '/screen/weekly', action: () => (window.location.href = '/screen/weekly') },
    { group: t('cmd.screen'), title: t('action.screen_daily'), sub: '/screen/daily', action: () => (window.location.href = '/screen/daily') },
    { group: t('cmd.screen'), title: t('action.screen_intraday'), sub: '/screen/intraday', action: () => (window.location.href = '/screen/intraday') },
    { group: t('cmd.dispatch'), title: t('action.cascade'), sub: 'MILP', action: () => $('#btn-cascade').click() },
    { group: t('cmd.dispatch'), title: t('action.solve_weekly'), sub: '168×1h', action: () => solveTier('weekly') },
    { group: t('cmd.dispatch'), title: t('action.solve_daily'), sub: '96×15m', action: () => solveTier('daily') },
    { group: t('cmd.dispatch'), title: t('action.solve_hourly'), sub: '16×15m', action: () => solveTier('hourly') },
    { group: t('cmd.dispatch'), title: t('action.sim_rolling'), sub: 'Closed-Loop', action: () => $('#btn-sim-rolling').click() },
  ]);
  $('#btn-cmd').onclick = () => cmdPalette?.open();

  $('#btn-refresh-ov').onclick = () => loadAllData().catch((e) => toast(e.message, 'danger'));
  $('#btn-reload-case').onclick = () => loadAllData().catch((e) => toast(e.message, 'danger'));
  $('#btn-probe-solvers').onclick = () => loadSolvers().catch((e) => toast(e.message, 'danger'));
  $('#btn-refresh-audit').onclick = () => loadControlAndAudit().catch((e) => toast(e.message, 'danger'));

  window.addEventListener('resize', () => requestAnimationFrame(renderCharts));

  if (isEmbed) {
    window.addEventListener('message', (ev) => {
      const msg = ev.data;
      if (!msg || typeof msg !== 'object') return;
      if (msg.type === 'schedule:console-tab' && msg.tab) {
        activateTab(msg.tab, false);
      } else if (msg.type === 'schedule:theme' && msg.theme) {
        window.ScheduleTheme?.applyTheme(msg.theme);
        requestAnimationFrame(() => renderCharts());
      } else if (msg.type === 'schedule:lang' && msg.lang) {
        state.lang = msg.lang;
        localStorage.setItem('qinling_lang', state.lang);
        applyI18n();
      } else if (msg.type === 'schedule:refresh') {
        loadAllData().catch(() => {});
      }
    });
  }

  window.ScheduleTheme?.initVerticalSplitters(() => renderCharts());
  activateTab(initTab, false);
  applyI18n();
  loadAllData().catch((e) => {
    $('#conn-badge').textContent = t('status.failed');
    $('#conn-badge').className = 'pill pill-danger';
    toast(e.message, 'danger');
  });
})();
