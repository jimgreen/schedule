/* 南极秦岭站微电网统一门户引擎（对齐 SCADA 双模式侧栏、实景全息能量流首页、四大屏与全功能配置） */
(() => {
  'use strict';

  const I18N = {
    'zh-CN': {
      'portal.title': '南极秦岭站高比例新能源微电网调度中心',
      'mode.islanded': '孤岛模式', 'mode.grid': '并网联络',
      'status.connecting': '连接中', 'status.online': 'SQLite 在线', 'status.offline': '连接异常',
      'sb.floating': '悬浮', 'sb.docked': '固定',
      'nav.home': '系统首页', 'nav.system': '整站大屏', 'nav.weekly': '周前计划', 'nav.daily': '日前计划',
      'nav.intraday': '日内滚动', 'nav.assets': '柴油与风光氢储', 'nav.solver': '安全与求解器', 'nav.control': '控制与审计',
      'tier.weekly': '周前', 'tier.daily': '日前', 'tier.hourly': '日内',
      'act.refresh': '刷新', 'act.cascade': '三层联动', 'act.fullscreen': '全屏', 'act.exit_full': '退出全屏',
      'act.console': '配置台', 'act.solve_weekly': '求解周前', 'act.solve_daily': '求解日前',
      'act.solve_hourly': '单步滚动', 'act.sim_rolling': '闭环仿真', 'act.save_case': '保存配置',
      'act.reset_case': '恢复默认算例', 'act.save_sec': '保存安全参数', 'act.reset_rt': '重置实时状态',
      'act.pause': '暂停自动滚动', 'act.resume': '恢复自动滚动', 'act.rollback': '版本回退',
      'act.cancel': '取消', 'act.confirm': '确认执行',
      'kpi.pen': '绿电渗透', 'kpi.util': '消纳率', 'kpi.diesel': '柴油消耗', 'kpi.saved': '估算节油',
      'kpi.carbon': '减碳量', 'kpi.h2': '储氢余量', 'kpi.soc': '储能 SOC', 'kpi.zero': '零柴时段', 'kpi.sec': '安全校核',
      'sec.pass': '安全通过', 'sec.warn': '存在告警',
      'sys.tier_cmp': '三层协同运行对比', 'sys.mix': '一次电源发电结构', 'sys.kpi_grid': '绿电消纳与减柴绩效', 'sys.topology': '秦岭站风-光-氢-储-柴-荷多能流拓扑',
      'sys.storage_sec': '氢储液位与孤岛安全裕度', 'sys.sec_bars': '安全边界余量', 'sys.unit_status': '当前步长机组出力与负载率', 'sys.trend': '全站源-氢-储-柴-荷联合运行曲线',
      'm.ren_used': '绿电消纳', 'm.curtail': '弃风弃光', 'm.h2_prod': '绿电制氢',
      'wk.balance': '7日（168 × 1h）全景风光氢储柴功率平衡', 'wk.daily_bars': 'D1–D7 分日绿电 / 制氢 / 柴油对比',
      'wk.h2_soc': '跨日储氢罐 (kg) & 储能 SOC (%) 大循环轨迹', 'wk.gantt': '168h 关键机组启停甘特图与累计油耗',
      'dy.balance': '24h（96 × 15m）精细化多能功率平衡', 'dy.guidance': '周前引导目标跟踪与柴油消耗',
      'dy.loads': '分级负荷响应（刚性基荷 / 柔性电采暖 / 可平移科研）', 'dy.reserve': '96点孤岛旋转备用安全走廊（可用备用 vs 动态需求）',
      'id.stitch': '已执行轨迹 + 未来 16×15m 滚动窗口（高亮首步 T0）', 'id.exec_cmd': '当前执行步（T0）精确下发定值',
      'id.h2soc': '滚动窗口实时 SOC (%) & 储氢 (kg) 动态轨迹', 'id.contrib': '扰动吸收与多能实时贡献分解',
      'panel.fuel_curve': '油耗曲线', 'panel.diesel_list': '柴油发电机组与多能设备参数', 'panel.fuel_curve_title': '分段线性油耗曲线 (kW / L·h⁻¹)',
      'panel.solvers': '严格 MILP 求解器状态', 'panel.runtime': '实时设备状态快照', 'panel.audit': '调度操作与柴油消耗量统计审计',
      'col.tier': '层级', 'col.pen': '渗透(%)', 'col.util': '消纳(%)', 'col.diesel': '柴油(L)', 'col.sec': '安全',
      'col.device': '设备', 'col.state': '状态', 'col.setpoint': '下发定值', 'col.type': '类型', 'col.min_p': '最小(kW)',
      'col.max_p': '最大(kW)', 'col.cap_param': '容量/油价', 'col.eff_param': '效率/系数', 'col.power_kw': '出力(kW)',
      'col.lph': '油耗(L/h)', 'col.sfc': '比油耗', 'col.solver': '求解器', 'col.backend': '接口', 'col.detail': '详情',
      'col.val': '当前值', 'col.time': '时间 (UTC)', 'col.action': '动作', 'col.plan_id': '关联计划',
      'fld.time_limit': '求解时限(s)', 'fld.mip_gap': 'MIP Gap', 'fld.islanded': '运行模式', 'fld.load_res': '负荷备用比',
      'fld.wind_res': '风电备用比', 'fld.pv_res': '光伏备用比', 'fld.gf_ratio': '构网占比', 'fld.curt_pen': '弃电惩罚',
      's.wind': '风电', 's.pv': '光伏', 's.fc': '氢电', 's.ely': '制氢', 's.diesel': '柴油机', 's.bess': '电储', 's.load': '总负荷',
      's.base_load': '刚性基荷', 's.flex_heat': '柔性采暖', 's.flex_lab': '可平移负荷', 's.soc': 'SOC (%)', 's.h2': '储氢 (kg)',
      's.fuel': '柴油(L)', 's.cum_fuel': '累计油耗(L)', 's.res_avail': '可用旋转备用', 's.res_req': '动态备用需求',
      's.gf_margin': '构网余量', 's.res_margin': '备用余量', 's.bus': '秦岭站交流主母线', 's.empty': '点击顶栏「三层联动」或求解按钮生成调度曲线',
      'confirm.reset_case': '确认恢复南极秦岭站默认算例？当前自定义参数将被覆盖。',
      'confirm.reset_rt': '确认重置设备实时运行状态？', 'confirm.rollback': '确认回退当前已发布计划版本？',
      'toast.solving': '正在求解 {name} MILP…', 'toast.done': '{name} 已完成', 'toast.saved': '已保存至 SQLite',
    },
    'en-US': {
      'portal.title': 'Qinling Station Microgrid Dispatch Center',
      'mode.islanded': 'Islanded', 'mode.grid': 'Grid-Tied',
      'status.connecting': 'Connecting', 'status.online': 'SQLite Online', 'status.offline': 'Offline',
      'sb.floating': 'Float', 'sb.docked': 'Dock',
      'nav.home': 'Home', 'nav.system': 'System Screen', 'nav.weekly': 'Weekly Plan', 'nav.daily': 'Day-Ahead',
      'nav.intraday': 'Intraday Rolling', 'nav.assets': 'Diesel & Assets', 'nav.solver': 'Security & Solver', 'nav.control': 'Control & Audit',
      'tier.weekly': 'Weekly', 'tier.daily': 'Daily', 'tier.hourly': 'Intraday',
      'act.refresh': 'Refresh', 'act.cascade': '3-Tier Solve', 'act.fullscreen': 'Fullscreen', 'act.exit_full': 'Exit Full',
      'act.console': 'Console', 'act.solve_weekly': 'Solve Weekly', 'act.solve_daily': 'Solve Daily',
      'act.solve_hourly': 'Solve Step', 'act.sim_rolling': 'Rolling Sim', 'act.save_case': 'Save Case',
      'act.reset_case': 'Reset Default', 'act.save_sec': 'Save Security', 'act.reset_rt': 'Reset State',
      'act.pause': 'Pause Auto', 'act.resume': 'Resume Auto', 'act.rollback': 'Rollback',
      'act.cancel': 'Cancel', 'act.confirm': 'Confirm',
      'kpi.pen': 'Green Share', 'kpi.util': 'Utilization', 'kpi.diesel': 'Diesel', 'kpi.saved': 'Saved',
      'kpi.carbon': 'CO2 Saved', 'kpi.h2': 'H2 Tank', 'kpi.soc': 'BESS SOC', 'kpi.zero': 'Zero-DG', 'kpi.sec': 'Security',
      'sec.pass': 'PASS', 'sec.warn': 'ALERT',
      'sys.tier_cmp': '3-Tier Coordination', 'sys.mix': 'Primary Supply Mix', 'sys.kpi_grid': 'Green Utilization & Savings', 'sys.topology': 'Wind-PV-H2-BESS-Diesel-Load Live Topology',
      'sys.storage_sec': 'H2 / BESS & Islanded Security', 'sys.sec_bars': 'Security Margins', 'sys.unit_status': 'Step Output & Load Factor', 'sys.trend': 'Station Multi-Energy Curve',
      'm.ren_used': 'Green Used', 'm.curtail': 'Curtailment', 'm.h2_prod': 'H2 Produced',
      'wk.balance': '7-Day (168×1h) Power Balance', 'wk.daily_bars': 'D1–D7 Green / H2 / Diesel Breakdown',
      'wk.h2_soc': 'Multi-Day H2 Tank (kg) & SOC (%)', 'wk.gantt': '168h Unit Commitment Gantt & Fuel',
      'dy.balance': '24h (96×15m) Power Balance', 'dy.guidance': 'Weekly Guidance & Diesel Rate',
      'dy.loads': 'Tiered Loads (Base / Thermal / Shiftable)', 'dy.reserve': '96-Step Spinning Reserve Corridor',
      'id.stitch': 'Executed + 16×15m Rolling Window (T0)', 'id.exec_cmd': 'Current Step (T0) Setpoints',
      'id.h2soc': 'Rolling SOC (%) & H2 (kg)', 'id.contrib': 'Disturbance Absorption Breakdown',
      'panel.fuel_curve': 'Fuel Curve', 'panel.diesel_list': 'Diesel & Multi-Energy Assets', 'panel.fuel_curve_title': 'Piecewise Linear Fuel Curve (kW / L·h⁻¹)',
      'panel.solvers': 'Strict MILP Solvers', 'panel.runtime': 'Live Runtime State', 'panel.audit': 'Control & Fuel Audit Log',
      'col.tier': 'Tier', 'col.pen': 'Green(%)', 'col.util': 'Util(%)', 'col.diesel': 'Fuel(L)', 'col.sec': 'Sec',
      'col.device': 'Asset', 'col.state': 'State', 'col.setpoint': 'Setpoint', 'col.type': 'Type', 'col.min_p': 'Min(kW)',
      'col.max_p': 'Max(kW)', 'col.cap_param': 'Cap/Price', 'col.eff_param': 'Eff/Coef', 'col.power_kw': 'Power',
      'col.lph': 'Fuel(L/h)', 'col.sfc': 'SFC', 'col.solver': 'Solver', 'col.backend': 'Backend', 'col.detail': 'Detail',
      'col.val': 'Value', 'col.time': 'Time (UTC)', 'col.action': 'Action', 'col.plan_id': 'Plan ID',
      'fld.time_limit': 'Time Limit(s)', 'fld.mip_gap': 'MIP Gap', 'fld.islanded': 'Grid Mode', 'fld.load_res': 'Load Reserve',
      'fld.wind_res': 'Wind Reserve', 'fld.pv_res': 'PV Reserve', 'fld.gf_ratio': 'VSG Ratio', 'fld.curt_pen': 'Curtail Pen.',
      's.wind': 'Wind', 's.pv': 'PV', 's.fc': 'Fuel Cell', 's.ely': 'Electrolyzer', 's.diesel': 'Diesel', 's.bess': 'BESS', 's.load': 'Total Load',
      's.base_load': 'Critical', 's.flex_heat': 'Thermal', 's.flex_lab': 'Shiftable', 's.soc': 'SOC (%)', 's.h2': 'H2 (kg)',
      's.fuel': 'Fuel(L)', 's.cum_fuel': 'Cum. Fuel', 's.res_avail': 'Reserve Avail', 's.res_req': 'Reserve Req',
      's.gf_margin': 'VSG Margin', 's.res_margin': 'Reserve Margin', 's.bus': 'Qinling AC Main Bus', 's.empty': 'Click "3-Tier Solve" to generate dispatch data',
      'confirm.reset_case': 'Reset Qinling Station default case?', 'confirm.reset_rt': 'Reset live runtime state?', 'confirm.rollback': 'Rollback published plan?',
      'toast.solving': 'Solving {name} MILP…', 'toast.done': '{name} completed', 'toast.saved': 'Saved to SQLite',
    },
    'ru-RU': {
      'portal.title': 'Центр диспетчеризации ст. Циньлин',
      'mode.islanded': 'Автономный', 'mode.grid': 'Сетевой',
      'status.connecting': 'Связь...', 'status.online': 'SQLite активна', 'status.offline': 'Ошибка',
      'sb.floating': 'Плав.', 'sb.docked': 'Фикс.',
      'nav.home': 'Главная', 'nav.system': 'Станция', 'nav.weekly': 'Неделя', 'nav.daily': 'Сутки',
      'nav.intraday': 'Оператив.', 'nav.assets': 'ДГУ и ВИЭ/H2', 'nav.solver': 'Защита и MILP', 'nav.control': 'Контроль',
      'tier.weekly': 'Неделя', 'tier.daily': 'Сутки', 'tier.hourly': 'Операт.',
      'act.refresh': 'Обновить', 'act.cascade': 'Каскад 3 ур.', 'act.fullscreen': 'Экран', 'act.exit_full': 'Выход',
      'act.console': 'Консоль', 'act.solve_weekly': 'Решить нед.', 'act.solve_daily': 'Решить сут.',
      'act.solve_hourly': 'Шаг окна', 'act.sim_rolling': 'Симуляция', 'act.save_case': 'Сохранить',
      'act.reset_case': 'Сбросить базу', 'act.save_sec': 'Уставки', 'act.reset_rt': 'Сброс сост.',
      'act.pause': 'Пауза авто', 'act.resume': 'Пуск авто', 'act.rollback': 'Откат',
      'act.cancel': 'Отмена', 'act.confirm': 'Подтвердить',
      'kpi.pen': 'Доля ВИЭ', 'kpi.util': 'Освоение', 'kpi.diesel': 'Дизель', 'kpi.saved': 'Экономия',
      'kpi.carbon': 'CO2', 'kpi.h2': 'Запас H2', 'kpi.soc': 'АКБ SOC', 'kpi.zero': 'Без ДГУ', 'kpi.sec': 'Защита',
      'sec.pass': 'НОРМА', 'sec.warn': 'ТРЕВОГА',
      'sys.tier_cmp': 'Сравнение 3 уровней', 'sys.mix': 'Структура генерации', 'sys.kpi_grid': 'ВИЭ и экономия топлива', 'sys.topology': 'Потоки мощности ВИЭ–H2–АКБ–ДГУ',
      'sys.storage_sec': 'Уровни H2/АКБ и защита', 'sys.sec_bars': 'Запасы надёжности', 'sys.unit_status': 'Мощность и загрузка узлов', 'sys.trend': 'Сводный график станции',
      'm.ren_used': 'Освоено ВИЭ', 'm.curtail': 'Ограничение', 'm.h2_prod': 'Выраб. H2',
      'wk.balance': 'Баланс 7 сут. (168×1ч)', 'wk.daily_bars': 'Дни D1–D7: ВИЭ / H2 / Дизель',
      'wk.h2_soc': 'Цикл H2 (кг) и SOC (%)', 'wk.gantt': 'Гант 168ч и расход топлива',
      'dy.balance': 'Суточный баланс (96×15м)', 'dy.guidance': 'Недельный ориентир и расход',
      'dy.loads': 'Регулирование нагрузки', 'dy.reserve': 'Коридор вращающегося резерва',
      'id.stitch': 'Факт + окно 16×15м (шаг T0)', 'id.exec_cmd': 'Уставки текущего шага T0',
      'id.h2soc': 'Динамика SOC (%) и H2 (кг)', 'id.contrib': 'Компенсация возмущений',
      'panel.fuel_curve': 'Кривая топлива', 'panel.diesel_list': 'Оборудование и параметры', 'panel.fuel_curve_title': 'Кусочно-линейный расход (кВт / л·ч⁻¹)',
      'panel.solvers': 'Решатели MILP', 'panel.runtime': 'Текущее состояние', 'panel.audit': 'Журнал операций и расхода топлива',
      'col.tier': 'Уровень', 'col.pen': 'ВИЭ(%)', 'col.util': 'Осв.(%)', 'col.diesel': 'Диз.(л)', 'col.sec': 'Защ.',
      'col.device': 'Узел', 'col.state': 'Статус', 'col.setpoint': 'Уставка', 'col.type': 'Тип', 'col.min_p': 'Мин',
      'col.max_p': 'Макс', 'col.cap_param': 'Ёмк./Цена', 'col.eff_param': 'КПД', 'col.power_kw': 'Мощн.',
      'col.lph': 'Расход', 'col.sfc': 'Уд.', 'col.solver': 'Решатель', 'col.backend': 'Интерфейс', 'col.detail': 'Детали',
      'col.val': 'Значение', 'col.time': 'Время (UTC)', 'col.action': 'Действие', 'col.plan_id': 'Код плана',
      'fld.time_limit': 'Лимит(с)', 'fld.mip_gap': 'MIP Gap', 'fld.islanded': 'Режим сети', 'fld.load_res': 'Рез. нагр.',
      'fld.wind_res': 'Рез. ветра', 'fld.pv_res': 'Рез. ФЭС', 'fld.gf_ratio': 'Доля VSG', 'fld.curt_pen': 'Штраф огр.',
      's.wind': 'Ветер', 's.pv': 'ФЭС', 's.fc': 'ТЭ (H2)', 's.ely': 'Электролиз', 's.diesel': 'ДГУ', 's.bess': 'АКБ', 's.load': 'Нагрузка',
      's.base_load': 'Базовая', 's.flex_heat': 'Тепло', 's.flex_lab': 'Сдвиг', 's.soc': 'SOC (%)', 's.h2': 'H2 (кг)',
      's.fuel': 'Топливо', 's.cum_fuel': 'Сумм. л', 's.res_avail': 'Резерв факт', 's.res_req': 'Резерв треб.',
      's.gf_margin': 'Запас VSG', 's.res_margin': 'Запас рез.', 's.bus': 'Шина пер. тока ст. Циньлин', 's.empty': 'Запустите расчёт MILP',
      'confirm.reset_case': 'Сбросить настройки ст. Циньлин?', 'confirm.reset_rt': 'Сбросить состояние узлов?', 'confirm.rollback': 'Снять публикацию плана?',
      'toast.solving': 'Расчёт {name} MILP…', 'toast.done': '{name} обновлён', 'toast.saved': 'Сохранено в SQLite',
    },
  };

  const VALID_VIEWS = ['home', 'system', 'weekly', 'daily', 'intraday', 'assets', 'solver', 'control'];
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const SB_KEY = 'schedule_portal_sidebar_v1';

  function detectInitialView() {
    const seg = window.location.pathname.replace(/\/+$/, '').split('/').pop();
    if (['system', 'weekly', 'daily', 'intraday'].includes(seg)) return seg;
    const h = window.location.hash.replace(/^#/, '');
    if (VALID_VIEWS.includes(h)) return h;
    return 'home';
  }

  const st = {
    view: detectInitialView(),
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    src: 'weekly',
    step: 0,
    playing: false,
    playTimer: null,
    snapshot: null,
    rollingSim: null,
    selectedDgIdx: 0,
  };

  function t(key, params = {}) {
    const d = I18N[st.lang] || I18N['zh-CN'];
    let out = d[key] ?? I18N['zh-CN'][key] ?? key;
    Object.entries(params).forEach(([k, v]) => { out = out.replace(`{${k}}`, String(v)); });
    return out;
  }

  function pal() { return window.ScheduleTheme.readChartPalette(); }
  function toast(msg, type = 'info') { window.ScheduleTheme?.showToast(msg, type); }

  async function api(url, opts = {}) {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
    const b = await r.json();
    if (!r.ok) throw new Error(b.detail || `HTTP ${r.status}`);
    return b;
  }

  function confirmModal(title, body, onOk) {
    const m = $('#confirm-modal');
    $('#modal-title').textContent = title;
    $('#modal-body').textContent = body;
    m.hidden = false;
    $('#modal-cancel').focus();
    const close = () => { m.hidden = true; $('#modal-cancel').onclick = null; $('#modal-confirm').onclick = null; };
    $('#modal-cancel').onclick = close;
    $('#modal-confirm').onclick = async () => { close(); await onOk(); };
  }

  /* ==================== SCADA 同款双模式侧栏（悬浮边缘呼出 / 内嵌固定） ==================== */
  function initSidebar() {
    const shell = $('#portal-shell');
    const sb = $('#portal-sidebar');
    const trigger = $('#sidebar-edge-trigger');
    const hideBtn = $('#sidebar-hide-btn');
    let prefs = { mode: 'floating', hidden: true };
    try {
      const saved = JSON.parse(localStorage.getItem(SB_KEY) || 'null');
      if (saved && (saved.mode === 'floating' || saved.mode === 'docked')) prefs = saved;
    } catch (_) {}

    const sync = () => {
      localStorage.setItem(SB_KEY, JSON.stringify(prefs));
      shell.classList.toggle('sidebar-docked', prefs.mode === 'docked');
      shell.classList.toggle('sidebar-hidden', prefs.mode === 'docked' && prefs.hidden);
      $$('[data-sb-mode]').forEach((b) => b.classList.toggle('active', b.dataset.sbMode === prefs.mode));
      if (prefs.mode === 'docked') sb.classList.remove('is-open');
      requestAnimationFrame(() => renderActiveView());
    };

    let closeTimer = null;
    trigger.addEventListener('mouseenter', () => {
      if (prefs.mode === 'floating') {
        clearTimeout(closeTimer);
        sb.classList.add('is-open');
      } else if (prefs.hidden) {
        prefs.hidden = false;
        sync();
      }
    });
    sb.addEventListener('mouseenter', () => clearTimeout(closeTimer));
    sb.addEventListener('mouseleave', () => {
      if (prefs.mode === 'floating') closeTimer = setTimeout(() => sb.classList.remove('is-open'), 240);
    });
    $$('[data-sb-mode]').forEach((b) => {
      b.onclick = () => {
        prefs.mode = b.dataset.sbMode;
        prefs.hidden = false;
        sync();
      };
    });
    hideBtn.onclick = () => {
      if (prefs.mode === 'floating') sb.classList.remove('is-open');
      else { prefs.hidden = true; sync(); }
    };
    sync();
  }

  /* ==================== 视图切换与路由同步 ==================== */
  function switchView(view, updateUrl = true) {
    if (!VALID_VIEWS.includes(view)) view = 'home';
    st.view = view;
    document.body.classList.toggle('view-home', view === 'home');
    $$('#portal-nav .nav-item').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    $$('.portal-view').forEach((v) => v.classList.toggle('active', v.id === `view-${view}`));
    if (updateUrl) {
      const target = view === 'home' ? '/#home' : `/#${view}`;
      if (window.location.pathname.startsWith('/screen')) window.history.replaceState(null, '', `/screen/${['system', 'weekly', 'daily', 'intraday'].includes(view) ? view : 'system'}`);
      else window.history.replaceState(null, '', target);
    }
    requestAnimationFrame(() => renderActiveView());
  }

  function activePlan() {
    const plans = st.snapshot?.plans || {};
    if (st.view === 'weekly') return plans.weekly;
    if (st.view === 'daily') return plans.daily;
    if (st.view === 'intraday') return plans.hourly;
    return plans[st.src] || plans.weekly || plans.daily || plans.hourly;
  }

  /* ==================== 首页全息能量流连线（基于真实 DOM 坐标） ==================== */
  function drawHeroFlowLines(row) {
    const stage = $('#hero-stage');
    const svg = $('#hero-flow-svg');
    const center = $('#hero-center-hud');
    if (!stage || !svg || !center) return;
    const sr = stage.getBoundingClientRect();
    if (sr.width < 40 || sr.height < 40) return;
    const cr = center.getBoundingClientRect();
    const cx = cr.left + cr.width / 2 - sr.left;
    const cy = cr.top + cr.height / 2 - sr.top;
    const P = pal();

    const w = Number(row?.renewables?.wind || 0);
    const pv = Number(row?.renewables?.pv || 0);
    const ely = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
    const fc = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
    const dg = Object.values(row?.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
    const batNet = Object.values(row?.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
    const load = Number(row?.demand_kw || 0) + Object.values(row?.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);

    const links = [
      { id: 'node-pv', kw: pv, color: P.pv, side: 'left', rev: false },
      { id: 'node-wind', kw: w, color: P.wind, side: 'left', rev: false },
      { id: 'node-ely', kw: ely, color: P.ely, side: 'left', rev: true },
      { id: 'node-fc', kw: fc, color: P.fc, side: 'left', rev: false },
      { id: 'node-diesel', kw: dg, color: P.diesel, side: 'right', rev: false },
      { id: 'node-bess', kw: batNet, color: P.bess, side: 'right', rev: batNet < 0 },
      { id: 'node-load', kw: load, color: P.load, side: 'right', rev: true },
    ];

    const paths = [];
    links.forEach((lk) => {
      const el = document.getElementById(lk.id);
      if (!el) return;
      const r = el.getBoundingClientRect();
      const x1 = lk.side === 'left' ? r.right - sr.left : r.left - sr.left;
      const y1 = r.top + r.height / 2 - sr.top;
      const x2 = lk.side === 'left' ? cx - cr.width * 0.44 : cx + cr.width * 0.44;
      const y2 = cy;
      const mx = (x1 + x2) / 2;
      const d = `M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}`;
      const active = Math.abs(lk.kw) > 0.5;
      const sw = active ? Math.min(4.2, 1.8 + Math.abs(lk.kw) / 80) : 1.2;
      paths.push(`<path d="${d}" fill="none" stroke="${active ? lk.color : P.grid}" stroke-opacity="${active ? 0.28 : 0.35}" stroke-width="${sw + 2}"/>`);
      if (active) {
        paths.push(`<path d="${d}" fill="none" stroke="${lk.color}" stroke-width="${sw}" class="${lk.rev ? 'flow-rev' : 'flow-anim'}" stroke-linecap="round"/>`);
      }
    });
    svg.setAttribute('viewBox', `0 0 ${sr.width} ${sr.height}`);
    svg.innerHTML = paths.join('');
  }

  function renderSidebarHealth() {
    const plan = activePlan();
    const rt = st.snapshot?.runtime_state;
    const c = st.snapshot?.case;
    if (c) {
      const isl = c.grid?.islanded !== false;
      const mp = $('#mode-pill');
      mp.textContent = isl ? t('mode.islanded') : t('mode.grid');
      mp.className = `pill ${isl ? 'pill-ok' : 'pill-warn'}`;
    }
    if (plan) {
      const m = plan.energy_metrics;
      $('#sb-pen').textContent = `${m.renewable_penetration_pct.toFixed(1)}%`;
      $('#sb-util').textContent = `${m.renewable_utilization_pct.toFixed(1)}%`;
      $('#sb-diesel').textContent = `${plan.fuel_summary.total_liters.toFixed(1)} L`;
      $('#sb-saved').textContent = `${m.estimated_diesel_saved_liters.toFixed(0)} L`;
      const ok = plan.security_report?.passed !== false;
      $('#sb-sec').textContent = ok ? t('sec.pass') : t('sec.warn');
      $('#sb-sec').className = `pill ${ok ? 'pill-ok' : 'pill-danger'}`;
    }
    if (rt) {
      const h2v = Object.values(rt.hydrogen_level_kg || {})[0];
      const socv = Object.values(rt.battery_soc || {})[0];
      $('#sb-h2').textContent = h2v !== undefined ? `${Number(h2v).toFixed(1)} kg` : '—';
      $('#sb-soc').textContent = socv !== undefined ? `${(Number(socv) * 100).toFixed(1)}%` : '—';
    }
  }

  function renderHomeView() {
    const plans = st.snapshot?.plans || {};
    const plan = plans[st.src] || plans.weekly || plans.daily || plans.hourly;
    const rows = plan?.dispatch || [];
    const slider = $('#home-step-slider');
    slider.max = Math.max(0, rows.length - 1);
    st.step = Math.min(st.step, Math.max(0, rows.length - 1));
    slider.value = String(st.step);
    $('#home-step-lbl').textContent = `T${st.step}`;

    if (plan) {
      const m = plan.energy_metrics;
      $('#hk-pen').textContent = m.renewable_penetration_pct.toFixed(1);
      $('#hk-util').textContent = m.renewable_utilization_pct.toFixed(1);
      $('#hk-diesel').textContent = plan.fuel_summary.total_liters.toFixed(1);
      $('#hk-saved').textContent = m.estimated_diesel_saved_liters.toFixed(0);
      $('#hk-carbon').textContent = m.carbon_reduced_kg.toFixed(0);
      $('#hk-zero').textContent = m.zero_diesel_ratio_pct.toFixed(1);
      $('#hs-sys').textContent = `${m.renewable_penetration_pct.toFixed(1)}% · ${plan.fuel_summary.total_liters.toFixed(0)}L`;
    }
    if (plans.weekly) $('#hs-wk').textContent = `${plans.weekly.fuel_summary.total_liters.toFixed(0)}L · ${plans.weekly.energy_metrics.renewable_penetration_pct.toFixed(1)}%`;
    if (plans.daily) $('#hs-dy').textContent = `${plans.daily.fuel_summary.total_liters.toFixed(0)}L · ${plans.daily.energy_metrics.renewable_penetration_pct.toFixed(1)}%`;
    if (plans.hourly) $('#hs-id').textContent = `${plans.hourly.fuel_summary.total_liters.toFixed(1)}L · 1/16`;

    const row = rows[st.step] || null;
    const w = Number(row?.renewables?.wind || 0);
    const pv = Number(row?.renewables?.pv || 0);
    const ely = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
    const fc = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
    const h2Kg = Object.values(row?.hydrogen || {})[0]?.level_kg ?? 54;
    const dg = Object.values(row?.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
    const lph = Object.values(row?.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
    const batNet = Object.values(row?.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
    const soc = Object.values(row?.batteries || {})[0]?.soc_pct ?? 55;
    const load = Number(row?.demand_kw || 0) + Object.values(row?.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);

    $('#rt-pv').textContent = pv.toFixed(1);
    $('#rt-wind').textContent = w.toFixed(1);
    $('#rt-ely').textContent = ely.toFixed(1);
    $('#rt-fc').textContent = fc.toFixed(1);
    $('#rt-h2-kg').textContent = `${Number(h2Kg).toFixed(1)} kg`;
    $('#rt-diesel').textContent = dg.toFixed(1);
    $('#rt-lph').textContent = `${lph.toFixed(1)} L/h`;
    $('#rt-bess').textContent = `${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)}`;
    $('#rt-soc').textContent = `${Number(soc).toFixed(1)}%`;
    $('#rt-load').textContent = load.toFixed(1);

    const greenKw = w + pv + fc;
    const supKw = Math.max(1e-3, greenKw + dg);
    const pct = row ? Math.min(100, (100 * greenKw) / supKw) : (plan?.energy_metrics?.renewable_penetration_pct ?? 0);
    $('#hud-pen').textContent = pct.toFixed(1);
    $('#hud-kw').textContent = `${greenKw.toFixed(0)} / ${supKw.toFixed(0)} kW`;
    const circum = 2 * Math.PI * 46;
    const arc = $('#hud-arc');
    arc.style.strokeDasharray = `${circum}`;
    arc.style.strokeDashoffset = `${circum * (1 - pct / 100)}`;

    drawHeroFlowLines(row);
  }

  function renderTopology(row) {
    const svg = $('#sys-topo-svg');
    if (!svg) return;
    const P = pal();
    const w = Number(row?.renewables?.wind || 0), pv = Number(row?.renewables?.pv || 0);
    const dg = Object.values(row?.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
    const batNet = Object.values(row?.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
    const batSoc = Object.values(row?.batteries || {})[0]?.soc_pct ?? 55;
    const ely = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
    const fc = Object.values(row?.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
    const h2Kg = Object.values(row?.hydrogen || {})[0]?.level_kg ?? 54;
    const baseLoad = Number(row?.demand_kw || 0);
    const flexLoad = Object.values(row?.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
    const h2Net = fc - ely;
    const totLoad = baseLoad + flexLoad;

    const ortho = (pts, kw, color, rev = false) => {
      const act = Math.abs(kw) > 0.5;
      const sw = act ? Math.min(4.6, 2.0 + Math.abs(kw) / 75) : 1.4;
      const glow = act && P.dark ? 'filter="url(#topo-glow)"' : '';
      const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0]} ${p[1]}`).join(' ');
      return `
        <path d="${d}" fill="none" stroke="${act ? color : P.grid}" stroke-opacity="${act ? 0.28 : 0.45}" stroke-width="${sw + 2}" stroke-linejoin="round"/>
        ${act ? `<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" class="${rev ? 'flow-rev' : 'flow-anim'}" ${glow} stroke-linecap="round" stroke-linejoin="round"/>` : ''}`;
    };

    const node = (x, y, wb, hb, title, val, sub, color, pct = 0) => {
      const barW = ((wb - 24) * Math.max(0, Math.min(100, Number(pct || 0)))) / 100;
      return `
      <g transform="translate(${x},${y})">
        <rect width="${wb}" height="${hb}" rx="8" fill="${P.bg}" stroke="${color}" stroke-width="1.5"/>
        <rect width="4" height="${hb}" rx="2" fill="${color}"/>
        <text x="14" y="20" fill="${P.axis}" font-size="11.5" font-weight="600" font-family="Inter,sans-serif">${title}</text>
        <text x="14" y="45" fill="${P.text}" font-size="17.5" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${val}</text>
        <text x="14" y="63" fill="${P.axis}" font-size="11" font-family="JetBrains Mono,Consolas,monospace">${sub}</text>
        <rect x="14" y="${hb - 8}" width="${wb - 24}" height="3" rx="1.5" fill="${P.subtle}"/>
        <rect x="14" y="${hb - 8}" width="${barW.toFixed(1)}" height="3" rx="1.5" fill="${color}"/>
      </g>`;
    };

    const h2Cap = st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 120;
    const windAvail = Math.max(1, Number(row?.wind_available_kw || 250));
    const pvAvail = Math.max(1, Number(row?.pv_available_kw || 260));

    svg.innerHTML = `
      <defs>
        <filter id="topo-glow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="2.2" result="blur"/>
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
      </defs>
      ${ortho([[130, 96], [130, 154], [210, 154]], w, P.wind)}
      ${ortho([[410, 96], [410, 154]], pv, P.pv)}
      ${ortho([[690, 96], [690, 154], [610, 154]], dg, P.diesel)}
      ${ortho([[130, 250], [130, 196], [210, 196]], batNet, P.bess, batNet < 0)}
      ${ortho([[410, 250], [410, 196]], h2Net, h2Net >= 0 ? P.fc : P.ely, h2Net < 0)}
      ${ortho([[610, 196], [690, 196], [690, 250]], totLoad, P.load)}

      <rect x="190" y="154" width="440" height="42" rx="7" fill="${P.subtle}" stroke="${P.wind}" stroke-width="2" ${P.dark ? 'filter="url(#topo-glow)"' : ''}/>
      <text x="410" y="173" text-anchor="middle" fill="${P.text}" font-size="13" font-weight="700">${t('s.bus')} · 400V AC</text>
      <text x="410" y="189" text-anchor="middle" fill="${P.axis}" font-size="11" font-family="JetBrains Mono,Consolas,monospace">50.00 Hz · LOAD ${totLoad.toFixed(1)} kW · GREEN ${(w + pv + fc).toFixed(1)} kW</text>

      ${node(32, 18, 196, 78, t('s.wind'), `${w.toFixed(1)} kW`, `Avail ${(row?.wind_available_kw ?? 0).toFixed(0)} kW`, P.wind, (w / windAvail) * 100)}
      ${node(312, 18, 196, 78, t('s.pv'), `${pv.toFixed(1)} kW`, `Avail ${(row?.pv_available_kw ?? 0).toFixed(0)} kW`, P.pv, (pv / pvAvail) * 100)}
      ${node(592, 18, 196, 78, t('s.diesel'), `${dg.toFixed(1)} kW`, dg > 0.5 ? 'ONLINE' : 'STANDBY (0 L/h)', P.diesel, (dg / 400) * 100)}
      ${node(32, 250, 196, 80, `${t('s.bess')} (VSG)`, `${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)} kW`, `SOC ${Number(batSoc).toFixed(1)}%`, P.bess, Number(batSoc))}
      ${node(312, 250, 196, 80, `${t('s.ely')} / ${t('s.fc')}`, ely > 0.5 ? `-${ely.toFixed(1)} kW` : `+${fc.toFixed(1)} kW`, `H2 ${Number(h2Kg).toFixed(1)} kg`, ely > 0.5 ? P.ely : P.fc, (Number(h2Kg) / h2Cap) * 100)}
      ${node(592, 250, 196, 80, t('s.load'), `${totLoad.toFixed(1)} kW`, `Base ${baseLoad.toFixed(0)} + Flex ${flexLoad.toFixed(0)}`, P.load, (totLoad / 360) * 100)}
    `;
  }

  function renderSystemView() {
    const plans = st.snapshot?.plans || {};
    const c = st.snapshot?.case;
    const plan = plans[st.src] || plans.weekly || plans.daily || plans.hourly;
    const rows = plan?.dispatch || [];
    const P = pal();

    $('#sys-tier-tbody').innerHTML = ['weekly', 'daily', 'hourly']
      .map((k) => {
        const p = plans[k];
        if (!p) return `<tr><td>${t(`tier.${k}`)}</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td>—</td></tr>`;
        const ok = p.security_report?.passed !== false;
        return `<tr><td>${t(`tier.${k}`)}</td><td class="num">${p.energy_metrics.renewable_penetration_pct.toFixed(1)}</td><td class="num">${p.energy_metrics.renewable_utilization_pct.toFixed(1)}</td><td class="num">${p.fuel_summary.total_liters.toFixed(1)}</td><td><span class="pill ${ok ? 'pill-ok' : 'pill-danger'}">${ok ? 'OK' : '!'}</span></td></tr>`;
      })
      .join('');

    if (plan) {
      $('#sys-plan-tag').textContent = plan.plan_id;
      const m = plan.energy_metrics, dt = plan.interval_minutes / 60;
      let wE = 0, pE = 0;
      rows.forEach((r) => { wE += Number(r.renewables?.wind || 0) * dt; pE += Number(r.renewables?.pv || 0) * dt; });
      const tot = Math.max(1, wE + pE + m.fuel_cell_generation_kwh + m.diesel_generation_kwh);
      const mixItems = [
        { label: t('s.wind'), value: wE, pct: (100 * wE) / tot, color: P.wind },
        { label: t('s.pv'), value: pE, pct: (100 * pE) / tot, color: P.pv },
        { label: t('s.fc'), value: m.fuel_cell_generation_kwh, pct: (100 * m.fuel_cell_generation_kwh) / tot, color: P.fc },
        { label: t('s.diesel'), value: m.diesel_generation_kwh, pct: (100 * m.diesel_generation_kwh) / tot, color: P.diesel },
      ];
      $('#sys-mix-bars').innerHTML = mixItems
        .map((it) => `<div class="bar-row"><span>${it.label}</span><div class="bar-track"><div class="bar-fill" style="width:${it.pct.toFixed(1)}%;background:${it.color}"></div></div><strong>${it.pct.toFixed(1)}%</strong></div>`)
        .join('');
      window.ScheduleTheme?.renderMixDonut($('#svg-sys-mix'), mixItems, { centerText: `${(m.renewable_penetration_pct ?? 0).toFixed(0)}%`, centerSub: 'REN' });
      window.ScheduleTheme?.renderArcGauge($('#svg-sys-pen'), m.renewable_penetration_pct ?? 0, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });

      const kpiTiles = [
        [t('m.ren_used'), m.total_renewable_used_kwh.toFixed(0), 'kWh', P.wind],
        [t('m.curtail'), m.total_renewable_curtailed_kwh.toFixed(1), 'kWh', m.total_renewable_curtailed_kwh > 1 ? P.warn : P.ok],
        [t('kpi.saved'), m.estimated_diesel_saved_liters.toFixed(0), 'L', P.ok],
        [t('kpi.carbon'), m.carbon_reduced_kg.toFixed(0), 'kg', P.fc],
        [t('m.h2_prod'), m.hydrogen_produced_kg.toFixed(1), 'kg', P.ely],
        [t('kpi.zero'), m.zero_diesel_ratio_pct.toFixed(1), '%', P.bess],
      ];
      $('#sys-kpi-grid').innerHTML = kpiTiles
        .map(([lbl, val, unit, col]) => `<div class="metric-tile" style="border-left-color:${col}"><span class="metric-tile-lbl">${lbl}</span><div class="metric-tile-val">${val}<small>${unit}</small></div></div>`)
        .join('');
    } else {
      window.ScheduleTheme?.renderMixDonut($('#svg-sys-mix'), [], { centerText: '—', centerSub: 'REN' });
      window.ScheduleTheme?.renderArcGauge($('#svg-sys-pen'), 0, { label: t('kpi.pen'), color: P.wind });
      $('#sys-kpi-grid').innerHTML = '';
    }

    const slider = $('#sys-step-slider');
    slider.max = Math.max(0, rows.length - 1);
    st.step = Math.min(st.step, Math.max(0, rows.length - 1));
    slider.value = String(st.step);
    $('#sys-step-lbl').textContent = `T${st.step}`;
    const curRow = rows[st.step] || null;
    renderTopology(curRow);

    const batCap = c?.batteries?.[0]?.capacity_kwh || 800;
    const h2Cap = c?.hydrogen_systems?.[0]?.tank?.capacity_kg || 120;
    const curSoc = Object.values(curRow?.batteries || {})[0]?.soc_pct ?? 55;
    const curH2 = Object.values(curRow?.hydrogen || {})[0]?.level_kg ?? 54;
    const h2Pct = Math.min(100, Math.max(0, (100 * curH2) / h2Cap));
    $('#sys-gauges').innerHTML = `
      <div class="tank-card"><div class="tank-col"><div class="tank-fill" style="height:${h2Pct.toFixed(1)}%;background:${P.fc}"></div></div><div class="tank-info"><span>H2</span><strong>${Number(curH2).toFixed(1)} kg</strong><small>${h2Pct.toFixed(1)}% / ${h2Cap} kg</small></div></div>
      <div class="tank-card"><div class="tank-col"><div class="tank-fill" style="height:${Number(curSoc).toFixed(1)}%;background:${P.bess}"></div></div><div class="tank-info"><span>SOC</span><strong>${Number(curSoc).toFixed(1)} %</strong><small>${(batCap * curSoc / 100).toFixed(0)} / ${batCap} kWh</small></div></div>`;

    const sec = plan?.security_report || { passed: true };
    const sp = $('#sys-sec-pill');
    if (sp) {
      sp.textContent = sec.passed ? t('sec.pass') : t('sec.warn');
      sp.className = `pill ${sec.passed ? 'pill-ok' : 'pill-danger'}`;
    }
    const rS = Math.max(0, Number(sec.min_reserve_slack_kw || 0)), gS = Math.max(0, Number(sec.min_grid_forming_slack_kw || 0));
    $('#sys-sec-bars').innerHTML = `
      <div class="bar-row"><span>${t('s.res_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, rS / 2.5).toFixed(1)}%;background:${P.ok}"></div></div><strong>+${rS.toFixed(0)} kW</strong></div>
      <div class="bar-row"><span>${t('s.gf_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, gS / 2.5).toFixed(1)}%;background:${P.wind}"></div></div><strong>+${gS.toFixed(0)} kW</strong></div>`;

    if (curRow) {
      const capWind = c?.renewables?.find((r) => r.kind === 'wind')?.capacity_kw || 250;
      const capPv = c?.renewables?.find((r) => r.kind === 'pv')?.capacity_kw || 260;
      const capDg1 = c?.generators?.[0]?.max_power_kw || 250;
      const capDg2 = c?.generators?.[1]?.max_power_kw || 150;
      const capEly = c?.hydrogen_systems?.[0]?.electrolyzer?.max_power_kw || 180;
      const capFc = c?.hydrogen_systems?.[0]?.fuel_cell?.max_power_kw || 120;

      const units = [
        [t('s.wind'), Number(curRow.renewables?.wind || 0), capWind, P.wind],
        [t('s.pv'), Number(curRow.renewables?.pv || 0), capPv, P.pv],
        ['DG-1', Number(curRow.generators?.dg1?.power_kw || 0), capDg1, P.diesel],
        ['DG-2', Number(curRow.generators?.dg2?.power_kw || 0), capDg2, P.diesel],
        [t('s.ely'), Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0), capEly, P.ely],
        [t('s.fc'), Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0), capFc, P.fc],
      ];
      $('#sys-unit-grid').innerHTML = units
        .map(([name, kw, cap, col]) => {
          const pct = Math.min(100, Math.max(0, (100 * kw) / Math.max(1, cap)));
          return `<div class="unit-chip" style="border-left-color:${col}">
            <div class="unit-chip-top"><span class="unit-chip-name">${name}</span><strong class="unit-chip-val">${kw.toFixed(1)} kW</strong></div>
            <div class="unit-chip-bar"><div class="unit-chip-track"><div class="unit-chip-fill" style="width:${pct.toFixed(1)}%;background:${col}"></div></div><span class="unit-chip-pct">${pct.toFixed(0)}%</span></div>
          </div>`;
        })
        .join('');
    } else {
      $('#sys-unit-grid').innerHTML = '';
    }

    const C = window.ScheduleCharts;
    if (rows.length) {
      const s = C.rowsMetrics(rows);
      $('#sys-trend-meta').textContent = `${plan.plan_id} | ${plan.horizon_steps} × ${plan.interval_minutes}m | ${plan.fuel_summary.total_liters.toFixed(1)} L`;
      C.drawLine($('#cv-sys-trend'), {
        unit: 'kW', labels: s.labels, highlightIdx: st.step, emptyText: t('s.empty'),
        series: [
          { key: 'load', label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { key: 'wind', label: t('s.wind'), values: s.wind, color: P.wind, area: true },
          { key: 'pv', label: t('s.pv'), values: s.pv, color: P.pv, area: true },
          { key: 'fc', label: t('s.fc'), values: s.fc, color: P.fc, area: true },
          { key: 'ely', label: t('s.ely'), values: s.ely, color: P.ely, dashed: true },
          { key: 'diesel', label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });
    } else C.drawLine($('#cv-sys-trend'), { series: [], emptyText: t('s.empty') });
  }

  function renderWeeklyView() {
    const plan = st.snapshot?.plans?.weekly, rows = plan?.dispatch || [], P = pal(), C = window.ScheduleCharts;
    $('#wk-meta').textContent = plan ? `${plan.plan_id} | ${plan.fuel_summary.total_liters.toFixed(1)} L | ${plan.energy_metrics.renewable_penetration_pct.toFixed(1)}%` : '—';
    if (rows.length) {
      const s = C.rowsMetrics(rows);
      const dm = [0, 24, 48, 72, 96, 120, 144].map((idx, i) => ({ idx, label: `D${i + 1}`, color: P.axis }));
      C.drawLine($('#cv-wk-balance'), {
        unit: 'kW', labels: s.labels, vMarks: dm, emptyText: t('s.empty'),
        series: [
          { key: 'load', label: t('s.load'), values: s.load, color: P.load, width: 2 },
          { key: 'wind', label: t('s.wind'), values: s.wind, color: P.wind, area: true },
          { key: 'pv', label: t('s.pv'), values: s.pv, color: P.pv, area: true },
          { key: 'fc', label: t('s.fc'), values: s.fc, color: P.fc, area: true },
          { key: 'ely', label: t('s.ely'), values: s.ely, color: P.ely, dashed: true },
          { key: 'diesel', label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });
      C.drawLine($('#cv-wk-h2soc'), {
        unit: 'kg / %', labels: s.labels, vMarks: dm, emptyText: t('s.empty'),
        series: [
          { key: 'h2', label: t('s.h2'), values: s.h2, color: P.fc, width: 2.2, area: true },
          { key: 'soc', label: t('s.soc'), values: s.soc, color: P.bess, width: 1.8, area: true },
        ],
      });
    } else {
      C.drawLine($('#cv-wk-balance'), { series: [], emptyText: t('s.empty') });
      C.drawLine($('#cv-wk-h2soc'), { series: [], emptyText: t('s.empty') });
    }
    C.drawDailyBars($('#cv-wk-bars'), plan, { ren: `${t('s.wind')}+${t('s.pv')}`, h2: 'H2 (kg)', dg: t('s.fuel'), empty: t('s.empty') });
    C.drawWeeklyGantt($('#cv-wk-gantt'), plan, t('s.empty'));
  }

  function renderDailyView() {
    const plan = st.snapshot?.plans?.daily, rows = plan?.dispatch || [], P = pal(), C = window.ScheduleCharts;
    $('#dy-meta').textContent = plan ? `${plan.plan_id}${plan.parent_plan_id ? ` ← ${plan.parent_plan_id}` : ''} | ${plan.fuel_summary.total_liters.toFixed(1)} L` : '—';
    if (rows.length) {
      const s = C.rowsMetrics(rows);
      C.drawLine($('#cv-dy-balance'), {
        unit: 'kW', labels: s.labels, emptyText: t('s.empty'),
        series: [
          { label: t('s.load'), values: s.load, color: P.load, width: 2 }, { label: t('s.wind'), values: s.wind, color: P.wind },
          { label: t('s.pv'), values: s.pv, color: P.pv }, { label: t('s.fc'), values: s.fc, color: P.fc },
          { label: t('s.ely'), values: s.ely, color: P.ely, dashed: true }, { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 },
        ],
      });
      const last = rows[rows.length - 1], h2Cap = st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 120;
      const endH2 = Object.values(last.hydrogen || {})[0]?.level_kg ?? 0, endSoc = Object.values(last.batteries || {})[0]?.soc_pct ?? 0;
      $('#dy-guide-bars').innerHTML = `
        <div class="bar-row"><span>${t('s.h2')}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, (100 * endH2) / h2Cap).toFixed(1)}%;background:${P.fc}"></div></div><strong>${endH2.toFixed(1)} kg</strong></div>
        <div class="bar-row"><span>${t('s.soc')}</span><div class="bar-track"><div class="bar-fill" style="width:${endSoc.toFixed(1)}%;background:${P.bess}"></div></div><strong>${endSoc.toFixed(1)} %</strong></div>`;
      C.drawLine($('#cv-dy-fuel'), { unit: 'L', labels: s.labels, series: [{ label: t('s.fuel'), values: plan.fuel_summary?.interval_liters || [], color: P.diesel }, { label: t('s.cum_fuel'), values: plan.fuel_summary?.cumulative_liters || [], color: P.warn, dashed: true }] });
      C.drawLine($('#cv-dy-loads'), { unit: 'kW', labels: s.labels, series: [{ label: t('s.load'), values: s.load, color: P.load, width: 2 }, { label: t('s.base_load'), values: s.baseLoad, color: P.wind }, { label: t('s.flex_heat'), values: s.flexHeat, color: P.warn }, { label: t('s.flex_lab'), values: s.flexLab, color: P.fc }] });
      C.drawLine($('#cv-dy-reserve'), { unit: 'kW', labels: s.labels, series: [{ label: t('s.res_avail'), values: s.resAvail, color: P.ok, width: 2 }, { label: t('s.res_req'), values: s.resReq, color: P.diesel, dashed: true, width: 1.8 }] });
    } else {
      $('#dy-guide-bars').innerHTML = '';
      ['#cv-dy-balance', '#cv-dy-fuel', '#cv-dy-loads', '#cv-dy-reserve'].forEach((id) => C.drawLine($(id), { series: [], emptyText: t('s.empty') }));
    }
  }

  function renderIntradayView() {
    const hourly = st.snapshot?.plans?.hourly, sim = st.rollingSim, P = pal(), C = window.ScheduleCharts;
    let rows = [], splitIdx = 0, hlIdx = 0;
    if (sim?.executed_trajectory?.length) {
      rows = [...sim.executed_trajectory, ...(hourly?.dispatch || []).slice(1)];
      splitIdx = sim.executed_trajectory.length - 1;
      hlIdx = splitIdx;
      $('#id-meta').textContent = `${sim.simulation_id} | ${sim.rolling_steps} steps | ${sim.fuel_summary.total_liters.toFixed(2)} L`;
    } else if (hourly?.dispatch?.length) {
      rows = hourly.dispatch;
      $('#id-meta').textContent = `${hourly.plan_id} | Exec 1/16 | ${hourly.fuel_summary.total_liters.toFixed(2)} L`;
    } else $('#id-meta').textContent = '—';

    if (rows.length) {
      const s = C.rowsMetrics(rows);
      C.drawLine($('#cv-id-stitch'), { unit: 'kW', labels: s.labels, splitIdx, highlightIdx: hlIdx, series: [{ label: t('s.load'), values: s.load, color: P.load, width: 2 }, { label: t('s.wind'), values: s.wind, color: P.wind }, { label: t('s.pv'), values: s.pv, color: P.pv }, { label: t('s.fc'), values: s.fc, color: P.fc }, { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 2 }] });
      C.drawLine($('#cv-id-h2soc'), { unit: '% / kg', labels: s.labels, splitIdx, highlightIdx: hlIdx, series: [{ label: t('s.soc'), values: s.soc, color: P.bess, width: 2 }, { label: t('s.h2'), values: s.h2, color: P.fc, width: 2 }] });
      C.drawLine($('#cv-id-contrib'), { unit: 'kW', labels: s.labels, zeroBase: false, series: [{ label: t('s.bess'), values: s.batNet, color: P.bess, width: 2 }, { label: t('s.fc'), values: s.fc, color: P.fc }, { label: t('s.ely'), values: s.ely.map((v) => -v), color: P.ely, dashed: true }, { label: t('s.diesel'), values: s.diesel, color: P.diesel }] });

      const t0 = rows[hlIdx] || rows[0], cmds = [];
      Object.entries(t0.renewables || {}).forEach(([id, v]) => cmds.push([id.toUpperCase(), 'MPPT', `${Number(v).toFixed(1)} kW`]));
      Object.entries(t0.batteries || {}).forEach(([id, b]) => { const n = Number(b.discharge_kw || 0) - Number(b.charge_kw || 0); cmds.push([id, n >= 0 ? 'DISCHARGE' : 'CHARGE', `${n >= 0 ? '+' : ''}${n.toFixed(1)} kW`]); });
      Object.entries(t0.hydrogen || {}).forEach(([id, h]) => { cmds.push([`${id} ELY`, h.electrolyzer_on ? 'ON' : 'OFF', `${Number(h.electrolyzer_kw || 0).toFixed(1)} kW`]); cmds.push([`${id} FC`, h.fuel_cell_on ? 'ON' : 'OFF', `${Number(h.fuel_cell_kw || 0).toFixed(1)} kW`]); });
      Object.entries(t0.generators || {}).forEach(([id, g]) => cmds.push([id.toUpperCase(), g.on ? 'ON' : 'OFF', `${Number(g.power_kw || 0).toFixed(1)} kW`]));
      Object.entries(t0.flexible_loads || {}).forEach(([id, v]) => cmds.push([id, 'FLEX', `${Number(v).toFixed(1)} kW`]));
      $('#id-cmd-tbody').innerHTML = cmds.map(([d, sT, v]) => `<tr><td>${d}</td><td><span class="pill ${sT === 'OFF' ? 'pill-info' : sT === 'ON' ? 'pill-warn' : 'pill-ok'}">${sT}</span></td><td class="num">${v}</td></tr>`).join('');
    } else {
      $('#id-cmd-tbody').innerHTML = '<tr><td colspan="3">—</td></tr>';
      ['#cv-id-stitch', '#cv-id-h2soc', '#cv-id-contrib'].forEach((id) => C.drawLine($(id), { series: [], emptyText: t('s.empty') }));
    }
  }

  function renderAssetsView() {
    const c = st.snapshot?.case;
    if (!c) return;
    const rows = [];
    c.generators.forEach((g, i) => rows.push(`<tr><td>${g.name}</td><td>Diesel</td><td class="cell-edit"><input type="number" step="5" value="${g.min_power_kw}" data-bind="gen.${i}.min_power_kw"></td><td class="cell-edit"><input type="number" step="5" value="${g.max_power_kw}" data-bind="gen.${i}.max_power_kw"></td><td class="cell-edit"><input type="number" step="0.5" value="${g.fuel_price_per_liter}" data-bind="gen.${i}.fuel_price_per_liter"></td><td class="num">${g.grid_forming ? 'VSG' : '—'}</td></tr>`));
    c.renewables.forEach((r, i) => rows.push(`<tr><td>${r.name}</td><td>${r.kind.toUpperCase()}</td><td class="num">0.0</td><td class="cell-edit"><input type="number" step="10" value="${r.capacity_kw}" data-bind="ren.${i}.capacity_kw"></td><td class="num">—</td><td class="cell-edit"><input type="number" step="0.05" value="${r.curtailment_cost_per_kwh}" data-bind="ren.${i}.curtailment_cost_per_kwh"></td></tr>`));
    c.batteries.forEach((b, i) => rows.push(`<tr><td>${b.name}</td><td>BESS</td><td class="num">${(b.min_soc * 100).toFixed(0)}%</td><td class="cell-edit"><input type="number" step="10" value="${b.max_discharge_kw}" data-bind="bat.${i}.max_discharge_kw"></td><td class="cell-edit"><input type="number" step="20" value="${b.capacity_kwh}" data-bind="bat.${i}.capacity_kwh"></td><td class="num">${(b.charge_efficiency * 100).toFixed(0)}%</td></tr>`));
    (c.hydrogen_systems || []).forEach((h, i) => {
      rows.push(`<tr><td>${h.electrolyzer.name}</td><td>PEM-ELY</td><td class="cell-edit"><input type="number" step="5" value="${h.electrolyzer.min_power_kw}" data-bind="h2.${i}.ely_min"></td><td class="cell-edit"><input type="number" step="10" value="${h.electrolyzer.max_power_kw}" data-bind="h2.${i}.ely_max"></td><td class="cell-edit"><input type="number" step="5" value="${h.tank.capacity_kg}" data-bind="h2.${i}.tank_cap"></td><td class="cell-edit"><input type="number" step="1" value="${h.electrolyzer.kwh_per_kg_h2}" data-bind="h2.${i}.kwh_kg"></td></tr>`);
      rows.push(`<tr><td>${h.fuel_cell.name}</td><td>H2-FC</td><td class="cell-edit"><input type="number" step="5" value="${h.fuel_cell.min_power_kw}" data-bind="h2.${i}.fc_min"></td><td class="cell-edit"><input type="number" step="10" value="${h.fuel_cell.max_power_kw}" data-bind="h2.${i}.fc_max"></td><td class="num">${(h.tank.initial_level_fraction * h.tank.capacity_kg).toFixed(1)} kg</td><td class="cell-edit"><input type="number" step="0.005" value="${h.fuel_cell.kg_h2_per_kwh}" data-bind="h2.${i}.kg_kwh"></td></tr>`);
    });
    (c.flexible_loads || []).forEach((f, i) => rows.push(`<tr><td>${f.name}</td><td>${f.category}</td><td class="cell-edit"><input type="number" step="5" value="${f.min_kw}" data-bind="fl.${i}.min_kw"></td><td class="cell-edit"><input type="number" step="5" value="${f.max_kw}" data-bind="fl.${i}.max_kw"></td><td class="cell-edit"><input type="number" step="20" value="${f.shiftable_energy_kwh}" data-bind="fl.${i}.shiftable_energy_kwh"></td><td class="num">${(f.energy_tolerance_fraction * 100).toFixed(0)}%</td></tr>`));
    $('#tb-assets').innerHTML = rows.join('');

    const sel = $('#dg-curve-select');
    sel.innerHTML = c.generators.map((g, i) => `<option value="${i}">${g.name}</option>`).join('');
    sel.value = String(Math.min(st.selectedDgIdx, c.generators.length - 1));
    renderFuelCurve();
  }

  function renderFuelCurve() {
    const c = st.snapshot?.case;
    if (!c?.generators?.length) return;
    const g = c.generators[Math.min(st.selectedDgIdx, c.generators.length - 1)];
    $('#tb-fuel-curve').innerHTML = g.fuel_curve.map((pt, pi) => `<tr><td>P${pi + 1}</td><td class="cell-edit"><input type="number" step="5" value="${pt.power_kw}" data-fc-idx="${pi}" data-fc-key="power_kw"></td><td class="cell-edit"><input type="number" step="0.5" value="${pt.liters_per_hour}" data-fc-idx="${pi}" data-fc-key="liters_per_hour"></td><td class="num">${(pt.liters_per_hour / Math.max(1e-3, pt.power_kw)).toFixed(3)}</td></tr>`).join('');
    window.ScheduleCharts.drawLine($('#cv-fuel-curve'), { unit: 'L/h', labels: g.fuel_curve.map((p) => `${p.power_kw}kW`), series: [{ label: g.name, values: g.fuel_curve.map((p) => p.liters_per_hour), color: pal().diesel, width: 2.2 }] });
  }

  function renderSolverView() {
    const c = st.snapshot?.case, rt = st.snapshot?.runtime_state, solvers = st.snapshot?.solvers || {};
    if (c) {
      $('#inp-islanded').value = String(c.grid.islanded);
      $('#inp-load-res').value = c.security.load_reserve_fraction;
      $('#inp-wind-res').value = c.security.wind_reserve_fraction;
      $('#inp-pv-res').value = c.security.pv_reserve_fraction;
      $('#inp-gf-ratio').value = c.security.min_grid_forming_ratio;
      $('#inp-curt-pen').value = c.security.renewable_curtailment_penalty;
    }
    $('#tb-solvers').innerHTML = Object.entries(solvers).map(([n, info]) => `<tr><td><strong>${n.toUpperCase()}</strong></td><td><span class="pill ${info.available ? 'pill-ok' : 'pill-danger'}">${info.available ? 'OK' : 'N/A'}</span></td><td class="mono-dim">${info.executable || '—'}</td><td>${info.message}</td></tr>`).join('');
    if (rt) {
      const rows = [`<tr><td>Step Index</td><td>—</td><td class="num">${rt.step_index}</td></tr>`];
      Object.entries(rt.battery_soc || {}).forEach(([id, v]) => rows.push(`<tr><td>${id} SOC</td><td><span class="pill pill-ok">ONLINE</span></td><td class="num">${(v * 100).toFixed(2)}%</td></tr>`));
      Object.entries(rt.hydrogen_level_kg || {}).forEach(([id, v]) => rows.push(`<tr><td>${id} H2</td><td><span class="pill pill-info">TANK</span></td><td class="num">${Number(v).toFixed(2)} kg</td></tr>`));
      Object.entries(rt.generator_on || {}).forEach(([id, on]) => rows.push(`<tr><td>${id}</td><td><span class="pill ${on ? 'pill-warn' : 'pill-ok'}">${on ? 'ON' : 'OFF'}</span></td><td class="num">${Number(rt.generator_power_kw?.[id] || 0).toFixed(1)} kW</td></tr>`));
      $('#tb-runtime').innerHTML = rows.join('');
    }
  }

  async function renderControlView() {
    const ctrl = st.snapshot?.control || await api('/api/control');
    const audit = await api('/api/audit');
    $('#ctrl-auto-badge').textContent = ctrl.auto_hourly_enabled ? 'AUTO: ON' : 'AUTO: PAUSED';
    $('#ctrl-auto-badge').className = `pill ${ctrl.auto_hourly_enabled ? 'pill-ok' : 'pill-warn'}`;
    $('#ctrl-refs').textContent = `W:${ctrl.active_weekly_plan_id || '—'} | D:${ctrl.active_daily_plan_id || '—'} | E:${ctrl.last_executed_plan_id || '—'}`;
    $('#tb-audit').innerHTML = (audit.events || []).slice(0, 40).map((e) => `<tr><td class="mono-dim">${e.created_at.replace('T', ' ').slice(0, 19)}</td><td><strong>${e.action}</strong></td><td class="mono-dim">${e.plan_id || '—'}</td><td>${e.detail}</td></tr>`).join('') || '<tr><td colspan="4">—</td></tr>';
  }

  function renderActiveView() {
    renderSidebarHealth();
    if (st.view === 'home') renderHomeView();
    else if (st.view === 'system') renderSystemView();
    else if (st.view === 'weekly') renderWeeklyView();
    else if (st.view === 'daily') renderDailyView();
    else if (st.view === 'intraday') renderIntradayView();
    else if (st.view === 'assets') renderAssetsView();
    else if (st.view === 'solver') renderSolverView();
    else if (st.view === 'control') renderControlView().catch(() => {});
  }

  function applyI18n() {
    document.documentElement.lang = st.lang;
    $$('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    window.ScheduleTheme?.populateThemeSelect($('#theme-select'), st.lang);
    window.ScheduleTheme?.updatePolarBadge($('#polar-badge'), st.lang);
    $('#lang-select').value = st.lang;
    renderActiveView();
  }

  async function loadSnapshot() {
    st.snapshot = await api('/api/dashboard/snapshot');
    $('#conn-pill').textContent = t('status.online');
    $('#conn-pill').className = 'pill pill-ok';
    renderActiveView();
  }

  function solverBody(extra = {}) {
    return {
      solver: $('#global-solver').value,
      time_limit_seconds: Number($('#inp-timelimit')?.value) || 30,
      mip_gap: Number($('#inp-mipgap')?.value) || 0.015,
      ...extra,
    };
  }

  /* 事件绑定 */
  $$('#portal-nav .nav-item').forEach((b) => { b.onclick = () => switchView(b.dataset.view); });
  $$('[data-go]').forEach((b) => { b.onclick = () => switchView(b.dataset.go); });

  $$('#home-src-seg .seg, #sys-src-seg .seg').forEach((b) => {
    b.onclick = () => {
      st.src = b.dataset.hsrc || b.dataset.src || 'weekly';
      st.step = 0;
      $$('#home-src-seg .seg').forEach((x) => x.classList.toggle('active', x.dataset.hsrc === st.src));
      $$('#sys-src-seg .seg').forEach((x) => x.classList.toggle('active', x.dataset.src === st.src));
      renderActiveView();
    };
  });

  $('#home-step-slider').oninput = (e) => { st.step = Number(e.target.value) || 0; renderHomeView(); };
  $('#sys-step-slider').oninput = (e) => { st.step = Number(e.target.value) || 0; renderSystemView(); };
  $('#home-play-btn').onclick = () => {
    st.playing = !st.playing;
    $('#home-play-btn').textContent = st.playing ? '❚❚' : '▶';
    if (st.playing) {
      st.playTimer = setInterval(() => {
        const rows = (st.snapshot?.plans?.[st.src]?.dispatch) || [];
        st.step = st.step >= Math.max(0, rows.length - 1) ? 0 : st.step + 1;
        if (st.view === 'home') renderHomeView();
        else if (st.view === 'system') renderSystemView();
      }, 650);
    } else { clearInterval(st.playTimer); st.playTimer = null; }
  };

  $('#btn-refresh').onclick = () => loadSnapshot().then(() => toast(t('toast.done', { name: t('act.refresh') }), 'ok')).catch((e) => toast(e.message, 'danger'));

  $('#btn-cascade').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('act.cascade') }));
      await api('/api/cascade/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      st.rollingSim = null;
      await loadSnapshot();
      toast(t('toast.done', { name: t('act.cascade') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#wk-solve-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.weekly') }));
      await api('/api/weekly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody()) });
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.weekly') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#dy-solve-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.daily') }));
      await api('/api/daily-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.daily') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#id-step-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('tier.hourly') }));
      await api('/api/hourly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ use_runtime_state: true })) });
      st.rollingSim = null;
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.hourly') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#id-sim-btn').onclick = async () => {
    try {
      toast(t('toast.solving', { name: t('act.sim_rolling') }));
      st.rollingSim = await api('/api/intraday-plan/simulate', {
        method: 'POST',
        body: JSON.stringify(solverBody({ rolling_steps: Number($('#id-roll-steps').value) || 8, wind_perturbation_pct: Number($('#id-wind-delta').value) || 0 })),
      });
      await loadSnapshot();
      toast(t('toast.done', { name: t('act.sim_rolling') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#dg-curve-select').onchange = (e) => { st.selectedDgIdx = Number(e.target.value) || 0; renderFuelCurve(); };

  $('#btn-save-case').onclick = async () => {
    try {
      const c = structuredClone(st.snapshot.case);
      $$('[data-bind]').forEach((inp) => {
        const val = Number(inp.value);
        if (Number.isNaN(val)) return;
        const [grp, idxS, fld] = inp.dataset.bind.split('.');
        const idx = Number(idxS);
        if (grp === 'gen') c.generators[idx][fld] = val;
        else if (grp === 'ren') c.renewables[idx][fld] = val;
        else if (grp === 'bat') { c.batteries[idx][fld] = val; if (fld === 'max_discharge_kw') c.batteries[idx].max_charge_kw = val; }
        else if (grp === 'h2') {
          const hs = c.hydrogen_systems[idx];
          if (fld === 'ely_min') hs.electrolyzer.min_power_kw = val;
          if (fld === 'ely_max') hs.electrolyzer.max_power_kw = val;
          if (fld === 'tank_cap') hs.tank.capacity_kg = val;
          if (fld === 'kwh_kg') hs.electrolyzer.kwh_per_kg_h2 = val;
          if (fld === 'fc_min') hs.fuel_cell.min_power_kw = val;
          if (fld === 'fc_max') hs.fuel_cell.max_power_kw = val;
          if (fld === 'kg_kwh') hs.fuel_cell.kg_h2_per_kwh = val;
        } else if (grp === 'fl') c.flexible_loads[idx][fld] = val;
      });
      const dgIdx = Math.min(st.selectedDgIdx, c.generators.length - 1);
      $$('[data-fc-idx]').forEach((inp) => {
        const v = Number(inp.value);
        if (!Number.isNaN(v)) c.generators[dgIdx].fuel_curve[Number(inp.dataset.fcIdx)][inp.dataset.fcKey] = v;
      });
      await api('/api/case', { method: 'PUT', body: JSON.stringify(c) });
      await loadSnapshot();
      toast(t('toast.saved'), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#btn-save-security').onclick = async () => {
    try {
      const c = structuredClone(st.snapshot.case);
      c.grid.islanded = $('#inp-islanded').value === 'true';
      c.security.load_reserve_fraction = Number($('#inp-load-res').value);
      c.security.wind_reserve_fraction = Number($('#inp-wind-res').value);
      c.security.pv_reserve_fraction = Number($('#inp-pv-res').value);
      c.security.min_grid_forming_ratio = Number($('#inp-gf-ratio').value);
      c.security.renewable_curtailment_penalty = Number($('#inp-curt-pen').value);
      await api('/api/case', { method: 'PUT', body: JSON.stringify(c) });
      await loadSnapshot();
      toast(t('toast.saved'), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  };

  $('#btn-reset-case').onclick = () => confirmModal(t('act.reset_case'), t('confirm.reset_case'), async () => {
    await api('/api/case/reset', { method: 'POST' });
    await loadSnapshot();
    toast(t('toast.saved'), 'ok');
  });

  $('#btn-reset-rt').onclick = () => confirmModal(t('act.reset_rt'), t('confirm.reset_rt'), async () => {
    await api('/api/runtime-state/reset', { method: 'POST' });
    await loadSnapshot();
    toast(t('toast.saved'), 'ok');
  });

  $$('[data-control]').forEach((b) => {
    b.onclick = () => {
      const act = b.dataset.control;
      const run = async () => { await api(`/api/control/${act}`, { method: 'POST' }); await loadSnapshot(); toast(act, 'ok'); };
      if (act === 'rollback') confirmModal(t('act.rollback'), t('confirm.rollback'), run);
      else run().catch((e) => toast(e.message, 'danger'));
    };
  });

  $('#btn-full').onclick = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.().catch(() => {});
  };
  document.addEventListener('fullscreenchange', () => {
    $('#btn-full').textContent = document.fullscreenElement ? t('act.exit_full') : t('act.fullscreen');
    requestAnimationFrame(() => renderActiveView());
  });

  $('#lang-select').onchange = (e) => {
    st.lang = e.target.value;
    localStorage.setItem('qinling_lang', st.lang);
    applyI18n();
  };

  // 数字快捷键 1..8 切换视图，Space 播放/暂停能量流（对齐 SCADA 快捷键体验）
  document.addEventListener('keydown', (e) => {
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.getElementById('schedule-cmd-palette')?.open) return;
    const idx = Number(e.key) - 1;
    if (idx >= 0 && idx < VALID_VIEWS.length) switchView(VALID_VIEWS[idx]);
    else if (e.key === ' ' && (st.view === 'home' || st.view === 'system')) {
      e.preventDefault();
      $('#home-play-btn')?.click();
    }
  });

  window.ScheduleTheme?.mountThemeSwatchButton($('#btn-theme-swatch'));

  const palette = window.ScheduleTheme?.createCommandPalette(() => [
    ...VALID_VIEWS.map((v, i) => ({ group: st.lang === 'en-US' ? 'View' : st.lang === 'ru-RU' ? 'Экран' : '视图', title: t(`nav.${v}`), sub: String(i + 1), action: () => switchView(v) })),
    { group: st.lang === 'en-US' ? 'Nav' : st.lang === 'ru-RU' ? 'Навиг.' : '导航', title: t('act.console'), sub: '/console', action: () => (window.location.href = '/console') },
    { group: st.lang === 'en-US' ? 'MILP' : st.lang === 'ru-RU' ? 'MILP' : '调度', title: t('act.cascade'), sub: 'MILP', action: () => $('#btn-cascade').click() },
    { group: st.lang === 'en-US' ? 'MILP' : st.lang === 'ru-RU' ? 'MILP' : '调度', title: t('act.sim_rolling'), sub: 'Closed-Loop', action: () => $('#id-sim-btn').click() },
  ]);
  $('#btn-cmd').onclick = () => palette?.open();

  window.addEventListener('schedule:themechange', () => requestAnimationFrame(() => renderActiveView()));
  window.addEventListener('resize', () => requestAnimationFrame(() => renderActiveView()));
  window.addEventListener('hashchange', () => {
    const h = window.location.hash.replace(/^#/, '');
    if (VALID_VIEWS.includes(h) && h !== st.view) switchView(h, false);
  });
  setInterval(() => { $('#live-clock').textContent = new Date().toTimeString().slice(0, 8); }, 1000);

  initSidebar();
  window.ScheduleTheme?.initVerticalSplitters(() => renderActiveView());
  applyI18n();
  switchView(st.view, false);
  loadSnapshot().catch((e) => {
    $('#conn-pill').textContent = t('status.offline');
    $('#conn-pill').className = 'pill pill-danger';
    toast(e.message, 'danger');
  });
})();
