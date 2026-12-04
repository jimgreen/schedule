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
      'nav.intraday': '日内滚动', 'nav.console': '工程配置', 'nav.assets': '柴油与风光氢储', 'nav.solver': '安全与求解器', 'nav.control': '控制与审计',
      'tier.weekly': '周前', 'tier.daily': '日前', 'tier.hourly': '日内',
      'act.refresh': '刷新', 'act.cascade': '三层联动', 'act.fullscreen': '全屏', 'act.exit_full': '退出全屏',
      'act.console': '配置台', 'act.manual': '说明书', 'act.solve_weekly': '求解周前', 'act.solve_daily': '求解日前',
      'act.solve_hourly': '单步滚动', 'act.sim_rolling': '闭环仿真', 'act.save_case': '保存配置',
      'act.reset_case': '恢复默认算例', 'act.save_sec': '保存安全参数', 'act.reset_rt': '重置实时状态',
      'act.pause': '暂停自动滚动', 'act.resume': '恢复自动滚动', 'act.rollback': '版本回退',
      'act.cancel': '取消', 'act.confirm': '确认执行',
      'kpi.pen': '绿电渗透', 'kpi.util': '消纳率', 'kpi.diesel': '柴油消耗', 'kpi.saved': '估算节油',
      'kpi.carbon': '减碳量', 'kpi.h2': '储氢余量', 'kpi.soc': '储能 SOC', 'kpi.zero': '零柴时段', 'kpi.sec': '安全校核',
      'meteo.ws': '风速', 'meteo.irr': '辐照', 'meteo.temp': '气温',
      'regime.blizzard': '寒潮暴雪预警', 'regime.katabatic': '强下降风蓄氢', 'regime.polar': '极昼平稳',
      'home.meteo_corridor': '极地气象 × 风光氢储荷深度耦合时空走廊',
      'home.f_all': '全耦合', 'home.f_wind': '风速↔制氢', 'home.f_temp': '气温↔采暖', 'home.f_irr': '辐照↔光伏',
      'home.couple_flow': '气象驱动多能流闭环（当前游标）',
      'home.eval_overview': '储氢 / SOC / 柴油轨迹与三层评价总账',
      'home.couple_metrics': '气象—多能实时耦合量化',
      'home.wk_title': '周前统筹 · 168 × 1h', 'home.dy_title': '日前编排 · 96 × 15m', 'home.id_title': '日内滚动 · 16 × 15m → 1',
      'home.open_screen': '大屏', 'sub.input': '输入', 'sub.run': '算法', 'sub.output': '输出', 'sub.compare': '对比', 'sub.logs': '日志',
      'tree.screen': '调度大屏', 'tree.input': '输入数据', 'tree.run': '算法与安全', 'tree.output': '输出结果', 'tree.logs': '控制与日志',
      'tree.console_overview': '运行与评价总览', 'tree.console_assets': '柴发与风光氢储', 'tree.console_solver': '安全与求解器', 'tree.console_control': '控制与审计',
      'sec.pass': '安全通过', 'sec.warn': '存在告警', 'act.eval_cmp': '评价对比',
      'sys.tier_cmp': '三层协同运行对比', 'sys.tab_tier': '三层汇总', 'sys.tab_eval': '多模式评价', 'sys.mix': '一次电源发电结构', 'sys.kpi_grid': '绿电消纳与减柴绩效', 'sys.topology': '秦岭站风-光-氢-储-柴-荷多能流拓扑',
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
      'col.valid': '有效', 'col.best_mode': '最优方案', 'col.saving': '节油',
      'col.load_kwh': '负荷(kWh)', 'col.ren_kwh': '绿电(kWh)', 'col.curt_kwh': '弃电(kWh)', 'col.h2_kg': '制氢(kg)',
      'col.fc_kwh': '氢电(kWh)', 'col.saved_l': '节油(L)', 'col.carbon_kg': '减碳(kg)', 'col.mode_eval': '多模式评价', 'col.dispatch_link': '调度直达',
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
      'nav.intraday': 'Intraday Rolling', 'nav.console': 'Eng. Console', 'nav.assets': 'Diesel & Assets', 'nav.solver': 'Security & Solver', 'nav.control': 'Control & Audit',
      'tier.weekly': 'Weekly', 'tier.daily': 'Daily', 'tier.hourly': 'Intraday',
      'act.refresh': 'Refresh', 'act.cascade': '3-Tier Solve', 'act.fullscreen': 'Fullscreen', 'act.exit_full': 'Exit Full',
      'act.console': 'Console', 'act.manual': 'Manual', 'act.solve_weekly': 'Solve Weekly', 'act.solve_daily': 'Solve Daily',
      'act.solve_hourly': 'Solve Step', 'act.sim_rolling': 'Rolling Sim', 'act.save_case': 'Save Case',
      'act.reset_case': 'Reset Default', 'act.save_sec': 'Save Security', 'act.reset_rt': 'Reset State',
      'act.pause': 'Pause Auto', 'act.resume': 'Resume Auto', 'act.rollback': 'Rollback',
      'act.cancel': 'Cancel', 'act.confirm': 'Confirm',
      'kpi.pen': 'Green Share', 'kpi.util': 'Utilization', 'kpi.diesel': 'Diesel', 'kpi.saved': 'Saved',
      'kpi.carbon': 'CO2 Saved', 'kpi.h2': 'H2 Tank', 'kpi.soc': 'BESS SOC', 'kpi.zero': 'Zero-DG', 'kpi.sec': 'Security',
      'meteo.ws': 'Wind', 'meteo.irr': 'Irrad.', 'meteo.temp': 'Temp',
      'regime.blizzard': 'Blizzard Low-RE', 'regime.katabatic': 'Katabatic H2-Store', 'regime.polar': 'Polar Day',
      'home.meteo_corridor': 'Polar Weather × Multi-Energy Coupled Corridor',
      'home.f_all': 'All', 'home.f_wind': 'Wind↔H2', 'home.f_temp': 'Temp↔Heat', 'home.f_irr': 'Irrad↔PV',
      'home.couple_flow': 'Weather-Driven Closed-Loop Energy Flow',
      'home.eval_overview': 'H2 / SOC / Diesel Trajectory & 3-Tier Eval',
      'home.couple_metrics': 'Live Weather–Energy Coupling',
      'home.wk_title': 'Weekly · 168 × 1h', 'home.dy_title': 'Day-Ahead · 96 × 15m', 'home.id_title': 'Intraday · 16 × 15m → 1',
      'home.open_screen': 'Screen', 'sub.input': 'Input', 'sub.run': 'Run', 'sub.output': 'Output', 'sub.compare': 'Compare', 'sub.logs': 'Logs',
      'tree.screen': 'Live Screen', 'tree.input': 'Input Data', 'tree.run': 'Solver & Security', 'tree.output': 'Outputs', 'tree.logs': 'Control & Logs',
      'tree.console_overview': 'Overview & Eval', 'tree.console_assets': 'Assets & Fuel', 'tree.console_solver': 'Security & Solver', 'tree.console_control': 'Control & Audit',
      'sec.pass': 'PASS', 'sec.warn': 'ALERT', 'act.eval_cmp': 'Compare',
      'sys.tier_cmp': '3-Tier Coordination', 'sys.tab_tier': '3-Tier', 'sys.tab_eval': 'Mode Eval', 'sys.mix': 'Primary Supply Mix', 'sys.kpi_grid': 'Green Utilization & Savings', 'sys.topology': 'Wind-PV-H2-BESS-Diesel-Load Live Topology',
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
      'col.valid': 'Valid', 'col.best_mode': 'Best Mode', 'col.saving': 'Save',
      'col.load_kwh': 'Load(kWh)', 'col.ren_kwh': 'Green(kWh)', 'col.curt_kwh': 'Curt(kWh)', 'col.h2_kg': 'H2(kg)',
      'col.fc_kwh': 'FC(kWh)', 'col.saved_l': 'Saved(L)', 'col.carbon_kg': 'CO2(kg)', 'col.mode_eval': 'Mode Eval', 'col.dispatch_link': 'Go To',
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
      'nav.intraday': 'Оператив.', 'nav.console': 'Консоль', 'nav.assets': 'ДГУ и ВИЭ/H2', 'nav.solver': 'Защита и MILP', 'nav.control': 'Контроль',
      'tier.weekly': 'Неделя', 'tier.daily': 'Сутки', 'tier.hourly': 'Операт.',
      'act.refresh': 'Обновить', 'act.cascade': 'Каскад 3 ур.', 'act.fullscreen': 'Экран', 'act.exit_full': 'Выход',
      'act.console': 'Консоль', 'act.manual': 'Справка', 'act.solve_weekly': 'Решить нед.', 'act.solve_daily': 'Решить сут.',
      'act.solve_hourly': 'Шаг окна', 'act.sim_rolling': 'Симуляция', 'act.save_case': 'Сохранить',
      'act.reset_case': 'Сбросить базу', 'act.save_sec': 'Уставки', 'act.reset_rt': 'Сброс сост.',
      'act.pause': 'Пауза авто', 'act.resume': 'Пуск авто', 'act.rollback': 'Откат',
      'act.cancel': 'Отмена', 'act.confirm': 'Подтвердить',
      'kpi.pen': 'Доля ВИЭ', 'kpi.util': 'Освоение', 'kpi.diesel': 'Дизель', 'kpi.saved': 'Экономия',
      'kpi.carbon': 'CO2', 'kpi.h2': 'Запас H2', 'kpi.soc': 'АКБ SOC', 'kpi.zero': 'Без ДГУ', 'kpi.sec': 'Защита',
      'meteo.ws': 'Ветер', 'meteo.irr': 'Радиац.', 'meteo.temp': 'Темп.',
      'regime.blizzard': 'Метель / Штиль', 'regime.katabatic': 'Сток. ветер → H2', 'regime.polar': 'Полярный день',
      'home.meteo_corridor': 'Полярная погода × Энергетический коридор',
      'home.f_all': 'Все', 'home.f_wind': 'Ветер↔H2', 'home.f_temp': 'Темп↔Тепло', 'home.f_irr': 'Рад↔ФЭС',
      'home.couple_flow': 'Замкнутые потоки погода–энергия',
      'home.eval_overview': 'H2 / SOC / Дизель и сводная оценка 3 ур.',
      'home.couple_metrics': 'Количественная связь погода–энергия',
      'home.wk_title': 'Неделя · 168 × 1ч', 'home.dy_title': 'Сутки · 96 × 15м', 'home.id_title': 'Оператив. · 16 × 15м → 1',
      'home.open_screen': 'Экран', 'sub.input': 'Ввод', 'sub.run': 'Пуск', 'sub.output': 'Итог', 'sub.compare': 'Сравн.', 'sub.logs': 'Лог',
      'tree.screen': 'Экран', 'tree.input': 'Входные данные', 'tree.run': 'Алгоритм и защита', 'tree.output': 'Результаты', 'tree.logs': 'Управл. и журнал',
      'tree.console_overview': 'Сводка и оценка', 'tree.console_assets': 'Узлы и топливо', 'tree.console_solver': 'Защита и MILP', 'tree.console_control': 'Контроль и аудит',
      'sec.pass': 'НОРМА', 'sec.warn': 'ТРЕВОГА', 'act.eval_cmp': 'Сравнение',
      'sys.tier_cmp': 'Сравнение 3 уровней', 'sys.tab_tier': '3 уровня', 'sys.tab_eval': 'Оценка', 'sys.mix': 'Структура генерации', 'sys.kpi_grid': 'ВИЭ и экономия топлива', 'sys.topology': 'Потоки мощности ВИЭ–H2–АКБ–ДГУ',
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
      'col.valid': 'Валид.', 'col.best_mode': 'Лучший', 'col.saving': 'Экон.',
      'col.load_kwh': 'Нагр.', 'col.ren_kwh': 'ВИЭ', 'col.curt_kwh': 'Огр.', 'col.h2_kg': 'H2(кг)',
      'col.fc_kwh': 'ТЭ', 'col.saved_l': 'Экон.(л)', 'col.carbon_kg': 'CO2(кг)', 'col.mode_eval': 'Оценка', 'col.dispatch_link': 'Переход',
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

  const VALID_VIEWS = ['home', 'system', 'weekly', 'daily', 'intraday', 'module'];
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const SB_KEY = 'schedule_portal_sidebar_v1';

  function parseModuleHash(raw) {
    const m = /^mod:(weekly|daily|intraday)\/(input|security|run|output|logs)(?:\?(.*))?$/.exec(String(raw || ''));
    return m ? { module: m[1], subpage: m[2] === 'security' ? 'run' : m[2], query: m[3] || '' } : null;
  }

  function detectInitialView() {
    const seg = window.location.pathname.replace(/\/+$/, '').split('/').pop();
    if (['system', 'weekly', 'daily', 'intraday'].includes(seg)) return seg;
    const h = window.location.hash.replace(/^#/, '');
    if (parseModuleHash(h)) return 'module';
    if (VALID_VIEWS.includes(h) && h !== 'module') return h;
    return 'home';
  }

  const st = {
    view: detectInitialView(),
    modRoute: parseModuleHash(window.location.hash.replace(/^#/, '')),
    lang: localStorage.getItem('qinling_lang') || 'zh-CN',
    src: 'weekly',
    homeTab: 'corridor',
    homeFocus: 'all',
    sysTierTab: 'tier',
    wkTopTab: 'balance',
    wkCalView: 'cards',
    dyTopTab: 'balance',
    idTopTab: 'stitch',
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
  function escHtml(s) {
    return String(s ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }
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

  /* ==================== ① 滑动指示器 + ② 折叠图标轨 + ④ 浮出菜单 + ⑤ 拖拽调宽 ==================== */
  function syncNavIndicator(instant = false) {
    const nav = $('#portal-nav');
    const ind = $('#nav-slide-indicator');
    const shell = $('#portal-shell');
    if (!nav || !ind) return;
    const isCollapsed = shell?.classList.contains('sidebar-collapsed');
    let target = !isCollapsed ? nav.querySelector('.nav-tree-leaf.active') : null;
    if (!target || target.offsetParent === null) {
      target = nav.querySelector('.nav-item.active');
    }
    if (!target || target.offsetParent === null) {
      ind.style.opacity = '0';
      return;
    }
    const navRect = nav.getBoundingClientRect();
    const tRect = target.getBoundingClientRect();
    const y = tRect.top - navRect.top + nav.scrollTop;
    if (instant) ind.style.transition = 'none';
    ind.style.transform = `translate3d(0, ${Math.round(y)}px, 0)`;
    ind.style.height = `${Math.max(18, Math.round(tRect.height))}px`;
    ind.classList.add('is-ready');
    if (instant) {
      ind.getBoundingClientRect();
      ind.style.transition = '';
    }
  }

  function initSidebar() {
    const shell = $('#portal-shell');
    const sb = $('#portal-sidebar');
    const trigger = $('#sidebar-edge-trigger');
    const hideBtn = $('#sidebar-hide-btn');
    const resizer = $('#sidebar-resizer');
    const flyout = $('#sidebar-flyout');
    const DEFAULT_W = 204;
    let prefs = { mode: 'docked', hidden: false, collapsed: false, width: DEFAULT_W };
    try {
      const saved = JSON.parse(localStorage.getItem(SB_KEY) || 'null');
      if (saved && (saved.mode === 'floating' || saved.mode === 'docked')) {
        prefs = {
          mode: saved.mode,
          hidden: Boolean(saved.hidden),
          collapsed: Boolean(saved.collapsed),
          width: Math.min(340, Math.max(172, Number(saved.width) || DEFAULT_W)),
        };
      }
    } catch (_) {}

    const applyWidth = (w) => {
      const clamped = Math.min(340, Math.max(172, Math.round(w)));
      prefs.width = clamped;
      if (!prefs.collapsed) shell.style.setProperty('--sidebar-w', `${clamped}px`);
    };

    const hideFlyout = () => {
      if (flyout) flyout.hidden = true;
    };

    const sync = () => {
      localStorage.setItem(SB_KEY, JSON.stringify(prefs));
      const isDocked = prefs.mode === 'docked';
      const isCollapsed = isDocked && prefs.collapsed && !prefs.hidden;
      shell.classList.toggle('sidebar-docked', isDocked);
      shell.classList.toggle('sidebar-hidden', isDocked && prefs.hidden);
      shell.classList.toggle('sidebar-collapsed', isCollapsed);
      if (isCollapsed) shell.style.removeProperty('--sidebar-w');
      else shell.style.setProperty('--sidebar-w', `${prefs.width || DEFAULT_W}px`);

      $$('[data-sb-mode]').forEach((b) => b.classList.toggle('active', b.dataset.sbMode === prefs.mode));
      if (isDocked) sb.classList.remove('is-open');
      if (hideBtn) {
        hideBtn.textContent = isCollapsed ? '›' : '‹';
        hideBtn.title = isCollapsed ? '展开导航栏' : (isDocked ? '折叠为图标轨' : '收起导航');
      }
      if (!isCollapsed) hideFlyout();
      requestAnimationFrame(() => {
        renderActiveView();
        syncNavIndicator(false);
      });
    };

    let closeTimer = null;
    trigger.addEventListener('mouseenter', () => {
      if (prefs.mode === 'floating') {
        clearTimeout(closeTimer);
        sb.classList.add('is-open');
        requestAnimationFrame(() => syncNavIndicator(true));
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
        if (prefs.mode === 'floating') prefs.collapsed = false;
        sync();
      };
    });
    hideBtn.onclick = () => {
      if (prefs.mode === 'floating') {
        sb.classList.remove('is-open');
      } else {
        prefs.collapsed = !prefs.collapsed;
        prefs.hidden = false;
        sync();
      }
    };

    // ⑤ 拖拽调整宽度（Pointer Events + 双击复位 + 持久化）
    if (resizer) {
      resizer.addEventListener('pointerdown', (e) => {
        if (shell.classList.contains('sidebar-collapsed')) return;
        e.preventDefault();
        resizer.setPointerCapture?.(e.pointerId);
        resizer.classList.add('is-dragging');
        document.body.classList.add('is-resizing-col');
        const startX = e.clientX;
        const startW = sb.getBoundingClientRect().width || prefs.width || DEFAULT_W;
        const onMove = (ev) => {
          applyWidth(startW + (ev.clientX - startX));
          syncNavIndicator(true);
        };
        const onUp = () => {
          resizer.classList.remove('is-dragging');
          document.body.classList.remove('is-resizing-col');
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          localStorage.setItem(SB_KEY, JSON.stringify(prefs));
          requestAnimationFrame(() => {
            renderActiveView();
            syncNavIndicator(true);
          });
        };
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
      });
      resizer.addEventListener('dblclick', () => {
        if (shell.classList.contains('sidebar-collapsed')) return;
        applyWidth(DEFAULT_W);
        localStorage.setItem(SB_KEY, JSON.stringify(prefs));
        requestAnimationFrame(() => {
          renderActiveView();
          syncNavIndicator(true);
        });
      });
    }

    // ④ 折叠图标轨右侧浮出式菜单（视口防溢出 + 150ms 延迟防抖关闭）
    let flyTimer = null;
    const cancelFlyClose = () => clearTimeout(flyTimer);
    const scheduleFlyClose = () => {
      clearTimeout(flyTimer);
      flyTimer = setTimeout(hideFlyout, 150);
    };

    const showFlyoutFor = (navBtn) => {
      if (!flyout || !shell.classList.contains('sidebar-collapsed')) return;
      cancelFlyClose();
      const view = navBtn.dataset.view;
      const iconHtml = navBtn.querySelector('.nav-num')?.innerHTML || '';
      const lblTxt = navBtn.querySelector('.nav-label')?.textContent || view;
      const group = navBtn.closest('.nav-tree-group');
      let itemsHtml = '';
      if (group) {
        const leaves = [...group.querySelectorAll('.nav-tree-leaf')];
        itemsHtml = leaves.map((leaf) => {
          const isAct = leaf.classList.contains('active');
          const txt = leaf.textContent.trim();
          const href = leaf.getAttribute('href');
          if (href) {
            return `<a class="flyout-item ${isAct ? 'active' : ''}" href="${href}"><span class="leaf-dot"></span><span>${txt}</span></a>`;
          }
          return `<button type="button" class="flyout-item ${isAct ? 'active' : ''}" data-fly-view="${leaf.dataset.view}"><span class="leaf-dot"></span><span>${txt}</span></button>`;
        }).join('');
      } else {
        const isAct = navBtn.classList.contains('active');
        itemsHtml = `<button type="button" class="flyout-item ${isAct ? 'active' : ''}" data-fly-view="${view}"><span class="leaf-dot"></span><span>${lblTxt}</span></button>`;
      }
      flyout.innerHTML = `<div class="flyout-title"><span class="nav-num">${iconHtml}</span><span>${lblTxt}</span></div>${itemsHtml}`;
      flyout.hidden = false;
      const r = navBtn.getBoundingClientRect();
      const fh = flyout.offsetHeight;
      const top = Math.min(window.innerHeight - fh - 8, Math.max(52, r.top));
      const left = Math.min(window.innerWidth - flyout.offsetWidth - 8, r.right + 8);
      flyout.style.top = `${top}px`;
      flyout.style.left = `${left}px`;

      flyout.querySelectorAll('[data-fly-view]').forEach((b) => {
        b.onclick = () => {
          hideFlyout();
          switchView(b.dataset.flyView);
        };
      });
      flyout.querySelectorAll('a.flyout-item').forEach((a) => {
        a.addEventListener('click', () => hideFlyout());
      });
    };

    $$('#portal-nav .nav-item').forEach((btn) => {
      btn.addEventListener('mouseenter', () => showFlyoutFor(btn));
      btn.addEventListener('mouseleave', scheduleFlyClose);
    });
    if (flyout) {
      flyout.addEventListener('mouseenter', cancelFlyClose);
      flyout.addEventListener('mouseleave', scheduleFlyClose);
    }
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hideFlyout(); });
    $('#portal-nav')?.addEventListener('scroll', () => syncNavIndicator(true));
    if (window.ResizeObserver && $('#portal-nav')) {
      new ResizeObserver(() => syncNavIndicator(true)).observe($('#portal-nav'));
    }

    sync();
    requestAnimationFrame(() => syncNavIndicator(true));
  }

  /* ==================== ③ 平滑手风琴目录树展开/折叠持久化 ==================== */
  const TREE_KEY = 'schedule_portal_tree_v1';
  function initNavTree() {
    let state = { weekly: true, daily: false, intraday: false };
    try {
      const saved = JSON.parse(localStorage.getItem(TREE_KEY) || 'null');
      if (saved && typeof saved === 'object') state = { ...state, ...saved };
    } catch (_) {}

    const syncTree = () => {
      localStorage.setItem(TREE_KEY, JSON.stringify(state));
      $$('.nav-tree-group').forEach((grp) => {
        const key = grp.dataset.tree;
        const open = Boolean(state[key]);
        grp.classList.toggle('is-open', open);
        grp.querySelector('[data-tree-toggle]')?.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      requestAnimationFrame(() => syncNavIndicator(false));
      setTimeout(() => syncNavIndicator(false), 220);
    };

    $$('[data-tree-toggle]').forEach((btn) => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const key = btn.dataset.treeToggle;
        const nextOpen = !state[key];
        // 手风琴互斥展开（按住 Ctrl 时允许同时展开多项）
        if (nextOpen && !e.ctrlKey) {
          Object.keys(state).forEach((k) => { state[k] = k === key; });
        } else {
          state[key] = nextOpen;
        }
        syncTree();
      };
    });

    // 树叶上的调度大屏按钮也触发视图切换
    $$('.nav-tree-leaf[data-view]').forEach((btn) => {
      btn.onclick = () => switchView(btn.dataset.view);
    });

    // 切到周前/日前/日内时手风琴自动展开对应枝干
    window._ensureTreeOpen = (view) => {
      if (['weekly', 'daily', 'intraday'].includes(view)) {
        const changed = !state[view] || Object.keys(state).some((k) => k !== view && state[k]);
        if (changed) {
          Object.keys(state).forEach((k) => { state[k] = k === view; });
          syncTree();
        }
      }
    };
    syncTree();
  }

  /* ==================== 视图切换与路由同步 ==================== */
  function highlightModuleTree(mod, sub) {
    $$('#portal-nav .nav-item').forEach((b) => b.classList.toggle('active', b.dataset.view === mod));
    $$('#portal-nav .nav-tree-leaf[data-view]').forEach((b) => b.classList.remove('active'));
    $$('#portal-nav a.nav-tree-leaf').forEach((a) => {
      a.classList.toggle('active', a.getAttribute('href') === `/${mod}/${sub}`);
    });
    window._ensureTreeOpen?.(mod);
    requestAnimationFrame(() => syncNavIndicator(false));
  }

  function stopPlayback() {
    if (!st.playing && !st.playTimer) return;
    st.playing = false;
    if (st.playTimer) { clearInterval(st.playTimer); st.playTimer = null; }
    const pb = $('#home-play-btn');
    if (pb) pb.textContent = '▶';
  }

  async function withBusyBtn(btn, fn) {
    if (!btn) return fn();
    if (btn.classList.contains('is-busy')) return;
    btn.classList.add('is-busy');
    btn.disabled = true;
    try {
      return await fn();
    } finally {
      btn.classList.remove('is-busy');
      btn.disabled = false;
    }
  }

  function openModuleSubpage(mod, sub, updateUrl = true, query = '') {
    stopPlayback();
    st.view = 'module';
    st.modRoute = { module: mod, subpage: sub, query: query || '' };
    document.body.classList.remove('view-home');
    highlightModuleTree(mod, sub);
    $$('.portal-view').forEach((v) => v.classList.toggle('active', v.id === 'view-module'));
    const frame = $('#module-frame');
    if (frame) {
      const qs = new URLSearchParams(query || '');
      qs.set('embed', '1');
      const nextSrc = `/${mod}/${sub}?${qs.toString()}`;
      if (frame.dataset.loadedSrc !== nextSrc) {
        frame.contentWindow?.postMessage({ type: 'schedule:hide' }, '*');
        frame.dataset.loadedSrc = nextSrc;
        frame.src = nextSrc;
      } else {
        frame.contentWindow?.postMessage({ type: 'schedule:show' }, '*');
      }
    }
    if (updateUrl) {
      const cleanQs = new URLSearchParams(query || '');
      cleanQs.delete('embed');
      const qStr = cleanQs.toString();
      window.history.replaceState(null, '', `/#mod:${mod}/${sub}${qStr ? `?${qStr}` : ''}`);
    }
    window.dispatchEvent(new CustomEvent('schedule:portal-context'));
  }

  function switchView(view, updateUrl = true) {
    if (view === 'module' && st.modRoute) {
      openModuleSubpage(st.modRoute.module, st.modRoute.subpage, updateUrl, st.modRoute.query || '');
      return;
    }
    if (!VALID_VIEWS.includes(view) || view === 'module') view = 'home';
    if (st.view === 'module') {
      $('#module-frame')?.contentWindow?.postMessage({ type: 'schedule:hide' }, '*');
    }
    if (view !== 'home' && view !== 'system') stopPlayback();
    st.view = view;
    st.modRoute = null;
    document.body.classList.toggle('view-home', view === 'home');
    $$('#portal-nav .nav-item').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    $$('#portal-nav .nav-tree-leaf[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    $$('#portal-nav a.nav-tree-leaf').forEach((a) => a.classList.remove('active'));
    window._ensureTreeOpen?.(view);
    $$('.portal-view').forEach((v) => v.classList.toggle('active', v.id === `view-${view}`));
    if (updateUrl) {
      const target = view === 'home' ? '/#home' : `/#${view}`;
      if (window.location.pathname.startsWith('/screen')) window.history.replaceState(null, '', `/screen/${['system', 'weekly', 'daily', 'intraday'].includes(view) ? view : 'system'}`);
      else window.history.replaceState(null, '', target);
    }
    window.dispatchEvent(new CustomEvent('schedule:portal-context'));
    requestAnimationFrame(() => {
      renderActiveView();
      syncNavIndicator(false);
    });
  }

  function activePlan() {
    const plans = st.snapshot?.plans || {};
    if (st.view === 'weekly') return plans.weekly;
    if (st.view === 'daily') return plans.daily;
    if (st.view === 'intraday') return plans.hourly;
    return plans[st.src] || plans.weekly || plans.daily || plans.hourly;
  }

  const hasNum = (v) => v !== null && v !== undefined && Number.isFinite(Number(v));
  const fmtNum = (v, d = 1) => (hasNum(v) ? Number(v).toFixed(d) : '—');

  /* ==================== 首页：气象-能源闭环多能流 SVG + 三层协同调度瀑布 ==================== */
  function renderHomeCoupleSvg(row, wPoint) {
    const svg = $('#home-couple-svg');
    if (!svg) return;
    const P = pal();
    const ws = hasNum(wPoint?.ws) ? Number(wPoint.ws) : null;
    const irr = hasNum(wPoint?.irr) ? Number(wPoint.irr) : null;
    const temp = hasNum(wPoint?.temp) ? Number(wPoint.temp) : null;
    const h2Cap = Number(st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);

    const hasRow = Boolean(row);
    const w = hasRow ? Number(row.renewables?.wind || 0) : null;
    const pv = hasRow ? Number(row.renewables?.pv || 0) : null;
    const ely = hasRow ? Object.values(row.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0) : null;
    const fc = hasRow ? Object.values(row.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0) : null;
    const h2Obj = hasRow ? Object.values(row.hydrogen || {})[0] : null;
    const h2Kg = h2Obj && hasNum(h2Obj.level_kg) ? Number(h2Obj.level_kg) : null;
    const dg = hasRow ? Object.values(row.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0) : null;
    const batNet = hasRow ? Object.values(row.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0) : null;
    const batObj = hasRow ? Object.values(row.batteries || {})[0] : null;
    const soc = batObj && hasNum(batObj.soc_pct) ? Number(batObj.soc_pct) : null;
    const baseLoad = hasRow ? Number(row.demand_kw || 0) : null;
    const heatLoad = hasRow && hasNum(row.flexible_loads?.flex_heat) ? Number(row.flexible_loads.flex_heat) : null;
    const totLoad = hasRow ? Number(row.demand_kw || 0) + Object.values(row.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0) : null;
    const greenKw = hasRow ? (w + pv + fc) : null;
    const greenPct = hasRow ? Math.min(100, (100 * greenKw) / Math.max(1e-3, greenKw + dg)) : null;
    const h2Net = hasRow ? (fc - ely) : 0;

    const wire = (pts, active, color, rev = false) => {
      const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0]} ${p[1]}`).join(' ');
      return `
        <path d="${d}" fill="none" stroke="${active ? color : P.grid}" stroke-opacity="${active ? 0.30 : 0.45}" stroke-width="${active ? 4.2 : 1.5}" stroke-linejoin="round"/>
        ${active ? `<path d="${d}" fill="none" stroke="${color}" stroke-width="2.1" class="${rev ? 'flow-rev' : 'flow-anim'}" stroke-linecap="round" stroke-linejoin="round"/>` : ''}`;
    };

    const box = (x, y, bw, bh, title, val, sub, color) => `
      <g transform="translate(${x},${y})">
        <rect width="${bw}" height="${bh}" rx="6" fill="${P.bg}" stroke="${color}" stroke-width="1.35"/>
        <rect width="3.5" height="${bh}" rx="1.5" fill="${color}"/>
        <text x="10" y="15" fill="${P.axis}" font-size="11" font-weight="600" font-family="Inter,sans-serif">${title}</text>
        <text x="10" y="34" fill="${P.text}" font-size="14.5" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${val}</text>
        ${sub ? `<text x="10" y="47" fill="${P.axis}" font-size="10.5" font-family="JetBrains Mono,Consolas,monospace">${sub}</text>` : ''}
      </g>`;

    const mBox = (x, y, bw, bh, lbl, val, col) => `
      <g transform="translate(${x},${y})">
        <rect width="${bw}" height="${bh}" rx="5" fill="${P.subtle}" stroke="${col}" stroke-width="1.1" stroke-dasharray="3 2"/>
        <text x="${bw / 2}" y="13" text-anchor="middle" fill="${P.axis}" font-size="10.5">${lbl}</text>
        <text x="${bw / 2}" y="28" text-anchor="middle" fill="${col}" font-size="12.5" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${val}</text>
      </g>`;

    const h2PctTxt = (h2Kg !== null && h2Cap > 0) ? ` (${((h2Kg / h2Cap) * 100).toFixed(0)}%)` : '';
    svg.innerHTML = `
      <!-- 气象场驱动注入连线 -->
      ${wire([[76, 40], [76, 62]], ws !== null && ws > 2.5, P.wind)}
      ${wire([[222, 40], [222, 62]], irr !== null && irr > 15, P.pv)}
      ${wire([[474, 40], [474, 62]], temp !== null, P.warn)}

      <!-- 源荷汇入主母线连线 -->
      ${wire([[76, 114], [76, 140], [160, 140]], w !== null && w > 0.5, P.wind)}
      ${wire([[222, 114], [222, 140]], pv !== null && pv > 0.5, P.pv)}
      ${wire([[352, 114], [352, 140]], dg !== null && dg > 0.5, P.diesel)}
      ${wire([[400, 140], [474, 140], [474, 114]], totLoad !== null && totLoad > 0.5, P.load)}

      <!-- 主母线与长/短时储能连线 -->
      ${wire([[130, 186], [130, 162], [180, 162]], Math.abs(h2Net) > 0.5, h2Net >= 0 ? P.fc : P.ely, h2Net < 0)}
      ${wire([[350, 186], [350, 162]], batNet !== null && Math.abs(batNet) > 0.5, P.bess, (batNet || 0) < 0)}
      ${wire([[474, 186], [474, 162], [410, 162]], heatLoad !== null && heatLoad > 0.5, P.warn, true)}

      <!-- 顶层：极地气象三要素（严格源自 weather.db） -->
      ${mBox(18, 6, 116, 34, `${t('meteo.ws')} · DB`, ws !== null ? `${ws.toFixed(1)} m/s` : '— m/s', P.wind)}
      ${mBox(164, 6, 116, 34, `${t('meteo.irr')} · DB`, irr !== null ? `${irr.toFixed(0)} W/m²` : '— W/m²', P.pv)}
      ${mBox(414, 6, 122, 34, `${t('meteo.temp')} · DB`, temp !== null ? `${temp.toFixed(1)} °C` : '— °C', temp !== null && temp <= -15 ? P.diesel : P.warn)}

      <!-- 中上层：源与总负荷（严格源自 schedule.db） -->
      ${box(14, 62, 124, 52, t('s.wind'), w !== null ? `${w.toFixed(1)} kW` : '—', hasRow ? `Avail ${fmtNum(row.wind_available_kw, 0)} kW` : '—', P.wind)}
      ${box(160, 62, 124, 52, t('s.pv'), pv !== null ? `${pv.toFixed(1)} kW` : '—', hasRow ? `Avail ${fmtNum(row.pv_available_kw, 0)} kW` : '—', P.pv)}
      ${box(296, 62, 108, 52, t('s.diesel'), dg !== null ? `${dg.toFixed(1)} kW` : '—', dg === null ? '—' : (dg > 0.5 ? 'RUN' : 'STANDBY'), P.diesel)}
      ${box(416, 62, 130, 52, t('s.load'), totLoad !== null ? `${totLoad.toFixed(1)} kW` : '—', hasRow ? `Base ${fmtNum(baseLoad, 0)} + Heat ${fmtNum(heatLoad, 0)}` : '—', P.load)}

      <!-- 中央交流母线 + 实时绿电渗透率徽标 -->
      <rect x="132" y="131" width="296" height="34" rx="6" fill="${P.subtle}" stroke="${P.wind}" stroke-width="1.6"/>
      <text x="280" y="146" text-anchor="middle" fill="${P.text}" font-size="12" font-weight="700">${t('s.bus')} · ${st.snapshot?.case ? (st.snapshot.case.grid?.islanded !== false ? t('mode.islanded') : t('mode.grid')) : '—'}</text>
      <text x="280" y="160" text-anchor="middle" fill="${P.ok}" font-size="11" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${t('kpi.pen')} ${fmtNum(greenPct, 1)}% · GREEN ${fmtNum(greenKw, 0)} kW</text>

      <!-- 底层：跨日氢储 + 构网储能 + 温控柔性负荷 -->
      ${box(14, 186, 224, 54, `${t('s.ely')} ↔ H2 ↔ ${t('s.fc')}`, hasRow ? (ely > 0.5 ? `-${ely.toFixed(1)} kW` : `+${fc.toFixed(1)} kW`) : '—', h2Kg !== null ? `Tank ${h2Kg.toFixed(1)} kg${h2PctTxt}` : '—', ely !== null && ely > 0.5 ? P.ely : P.fc)}
      ${box(252, 186, 152, 54, `${t('s.bess')} (VSG)`, batNet !== null ? `${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)} kW` : '—', soc !== null ? `SOC ${soc.toFixed(1)}%` : '—', P.bess)}
      ${box(418, 186, 128, 54, t('s.flex_heat'), heatLoad !== null ? `${heatLoad.toFixed(1)} kW` : '—', temp !== null ? (temp <= -15 ? '寒潮增温响应' : '柔性跟随绿电') : '—', P.warn)}
    `;
  }

  function renderHomeCascadeCards(plans, weathers) {
    const P = pal();
    const C = window.ScheduleCharts;

    const fillKpis = (elId, items) => {
      const el = document.getElementById(elId);
      if (!el) return;
      el.innerHTML = items.map(([k, v, col]) => `<div class="tk-cell"><span>${k}</span><strong style="${col ? `color:${col}` : ''}">${v}</strong></div>`).join('');
    };

    // 高亮当前选中层卡片
    $$('.tier-card').forEach((c) => {
      const m = c.dataset.tierCard;
      c.classList.toggle('is-focus', (m === 'intraday' && st.src === 'hourly') || m === st.src);
    });

    // 1. 周前 L1
    const wk = plans.weekly;
    const wkW = weathers.weekly;
    if (wk && wk.dispatch?.length) {
      const m = wk.energy_metrics, s = C.rowsMetrics(wk.dispatch);
      const endH2 = s.h2.length ? s.h2[s.h2.length - 1] : null;
      $('#tc-wk-guide').textContent = endH2 !== null ? `末态H2 ${endH2.toFixed(0)}kg → 日前引导` : '—';
      fillKpis('tc-wk-kpis', [
        [t('kpi.pen'), `${m.renewable_penetration_pct.toFixed(1)}%`, P.wind],
        [t('kpi.util'), `${m.renewable_utilization_pct.toFixed(1)}%`, P.ok],
        [t('kpi.diesel'), `${wk.fuel_summary.total_liters.toFixed(0)}L`, P.diesel],
        [t('m.h2_prod'), `${m.hydrogen_produced_kg.toFixed(0)}kg`, P.ely],
      ]);
      const bands = (wkW?.windows || []).map((b) => ({ ...b, color: b.kind === 'blizzard' ? P.diesel : P.wind }));
      C.drawCoupledCorridor($('#cv-home-wk'), {
        leftUnit: 'kW', rightUnit: 'kg', labels: s.labels, bands, emptyText: t('s.empty'),
        leftSeries: [
          { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.4, unit: 'kW' },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.5, unit: 'kW' },
        ],
        rightSeries: [
          { label: t('s.h2'), values: s.h2, color: P.fc, dashed: false, width: 1.8, unit: 'kg' },
        ],
      });
    } else {
      $('#tc-wk-guide').textContent = '待求解';
      fillKpis('tc-wk-kpis', [[t('kpi.pen'), '—'], [t('kpi.util'), '—'], [t('kpi.diesel'), '—'], [t('m.h2_prod'), '—']]);
      C.drawCoupledCorridor($('#cv-home-wk'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
    }

    // 2. 日前 L2
    const dy = plans.daily;
    if (dy && dy.dispatch?.length) {
      const m = dy.energy_metrics, s = C.rowsMetrics(dy.dispatch);
      const endSoc = s.soc.length ? s.soc[s.soc.length - 1] : null;
      const gH2 = dy.guidance?.terminal_h2_kg?.h2_sys1;
      const linkPrefix = dy.parent_plan_id ? '← L1 · ' : '';
      $('#tc-dy-guide').textContent = gH2
        ? `${linkPrefix}H2 ${Number(gH2).toFixed(0)}kg`
        : (endSoc !== null ? `${linkPrefix}SOC ${endSoc.toFixed(0)}%` : (linkPrefix || '—'));
      fillKpis('tc-dy-kpis', [
        [t('kpi.pen'), `${m.renewable_penetration_pct.toFixed(1)}%`, P.wind],
        [t('kpi.util'), `${m.renewable_utilization_pct.toFixed(1)}%`, P.ok],
        [t('kpi.diesel'), `${dy.fuel_summary.total_liters.toFixed(1)}L`, P.diesel],
        [t('kpi.zero'), `${m.zero_diesel_ratio_pct.toFixed(0)}%`, P.fc],
      ]);
      C.drawCoupledCorridor($('#cv-home-dy'), {
        leftUnit: 'kW', rightUnit: '%', labels: s.labels, emptyText: t('s.empty'),
        leftSeries: [
          { label: t('s.load'), values: s.load, color: P.load, width: 1.5, unit: 'kW' },
          { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.4, unit: 'kW' },
          { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 1.3, unit: 'kW' },
        ],
        rightSeries: [
          { label: 'SOC', values: s.soc, color: P.bess, width: 1.6, unit: '%' },
        ],
      });
    } else {
      $('#tc-dy-guide').textContent = '待求解';
      fillKpis('tc-dy-kpis', [[t('kpi.pen'), '—'], [t('kpi.util'), '—'], [t('kpi.diesel'), '—'], [t('kpi.zero'), '—']]);
      C.drawCoupledCorridor($('#cv-home-dy'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
    }

    // 3. 日内 L3
    const hr = plans.hourly;
    if (hr && hr.dispatch?.length) {
      const m = hr.energy_metrics, s = C.rowsMetrics(hr.dispatch);
      const secOk = hr.security_report?.passed !== false;
      const resSlack = Number(hr.security_report?.min_reserve_slack_kw || 0);
      $('#tc-id-guide').textContent = `${hr.parent_plan_id ? '← L2 · ' : ''}T0 · 备用+${resSlack.toFixed(0)}kW`;
      fillKpis('tc-id-kpis', [
        [t('kpi.pen'), `${m.renewable_penetration_pct.toFixed(1)}%`, P.wind],
        [t('kpi.diesel'), `${hr.fuel_summary.total_liters.toFixed(1)}L`, P.diesel],
        [t('s.soc'), s.soc.length ? `${s.soc[0].toFixed(0)}%` : '—', P.bess],
        [t('kpi.sec'), secOk ? 'OK' : '!', secOk ? P.ok : P.diesel],
      ]);
      C.drawCoupledCorridor($('#cv-home-id'), {
        leftUnit: 'kW', rightUnit: '%', labels: s.labels, highlightIdx: 0, emptyText: t('s.empty'),
        leftSeries: [
          { label: t('s.load'), values: s.load, color: P.load, width: 1.6, unit: 'kW' },
          { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.4, unit: 'kW' },
          { label: t('s.fc'), values: s.fc, color: P.fc, width: 1.5, unit: 'kW' },
        ],
        rightSeries: [
          { label: 'SOC', values: s.soc, color: P.bess, width: 1.6, unit: '%' },
        ],
      });
    } else {
      $('#tc-id-guide').textContent = '待求解';
      fillKpis('tc-id-kpis', [[t('kpi.pen'), '—'], [t('kpi.diesel'), '—'], [t('s.soc'), '—'], [t('kpi.sec'), '—']]);
      C.drawCoupledCorridor($('#cv-home-id'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
    }
  }

  function renderSidebarHealth() {
    const c = st.snapshot?.case;
    if (c) {
      const isl = c.grid?.islanded !== false;
      const mp = $('#mode-pill');
      if (mp) {
        mp.textContent = isl ? t('mode.islanded') : t('mode.grid');
        mp.className = `pill ${isl ? 'pill-ok' : 'pill-warn'}`;
      }
    }
  }

  function renderHomeView() {
    const plans = st.snapshot?.plans || {};
    const weathers = st.snapshot?.weather || {};
    const srcKey = plans[st.src] ? st.src : (plans.weekly ? 'weekly' : (plans.daily ? 'daily' : 'hourly'));
    const plan = plans[srcKey];
    const weather = weathers[srcKey] || weathers.weekly;
    const rows = plan?.dispatch || [];
    const P = pal();
    const C = window.ScheduleCharts;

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
      if ($('#hk-zero')) $('#hk-zero').textContent = m.zero_diesel_ratio_pct.toFixed(1);
      const secEl = $('#hk-sec');
      if (secEl) {
        const isSolved = plan.status === 'solved';
        const ok = isSolved && plan.security_report?.passed !== false;
        secEl.textContent = !isSolved ? 'NOT SOLVED' : (ok ? t('sec.pass') : t('sec.warn'));
        secEl.className = `pill ${!isSolved ? 'pill-muted' : (ok ? 'pill-ok' : 'pill-danger')}`;
      }
    } else {
      ['#hk-pen', '#hk-util', '#hk-diesel', '#hk-saved', '#hk-zero'].forEach((sel) => { if ($(sel)) $(sel).textContent = '—'; });
      if ($('#hk-sec')) { $('#hk-sec').textContent = '—'; $('#hk-sec').className = 'pill pill-info'; }
    }

    const ws = hasNum(weather?.wind_speed_ms?.[st.step]) ? Number(weather.wind_speed_ms[st.step]) : null;
    const irr = hasNum(weather?.irradiance_wm2?.[st.step]) ? Number(weather.irradiance_wm2[st.step]) : null;
    const temp = hasNum(weather?.temperature_c?.[st.step]) ? Number(weather.temperature_c[st.step]) : null;
    const regime = weather?.regimes?.[st.step] || null;

    $('#hk-ws').textContent = fmtNum(ws, 1);
    $('#hk-irr').textContent = fmtNum(irr, 0);
    $('#hk-temp').textContent = fmtNum(temp, 1);
    const rPill = $('#hk-regime');
    if (regime === 'blizzard') {
      rPill.textContent = t('regime.blizzard');
      rPill.className = 'pill pill-danger';
    } else if (regime === 'katabatic_wind') {
      rPill.textContent = t('regime.katabatic');
      rPill.className = 'pill pill-ok';
    } else if (regime) {
      rPill.textContent = t('regime.polar');
      rPill.className = 'pill pill-info';
    } else {
      rPill.textContent = '无气象库';
      rPill.className = 'pill pill-info';
    }

    // 1. 绘制左上：极地气象 × 风光氢储荷深度耦合时空走廊（严格来自 schedule.db + weather.db）
    if (rows.length) {
      const s = C.rowsMetrics(rows);
      const greenTotal = s.wind.map((v, i) => v + s.pv[i]);
      const bands = (weather?.windows || []).map((b) => ({
        ...b,
        color: b.kind === 'blizzard' ? P.diesel : P.wind,
        label: b.kind === 'blizzard' ? t('regime.blizzard') : t('regime.katabatic'),
      }));
      const vMarks = srcKey === 'weekly'
        ? [0, 24, 48, 72, 96, 120, 144].map((idx, i) => ({ idx, label: `D${i + 1}` }))
        : [];

      let leftUnit = 'kW', rightUnit = weather ? 'm/s · °C' : '', leftSeries = [], rightSeries = [];
      if (st.homeFocus === 'wind_h2') {
        leftUnit = 'kW / kg';
        rightUnit = weather?.wind_speed_ms ? 'm/s' : '';
        leftSeries = [
          { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 2, unit: 'kW' },
          { label: t('s.ely'), values: s.ely, color: P.ely, width: 1.8, unit: 'kW' },
          { label: t('s.h2'), values: s.h2, color: P.fc, width: 2.0, unit: 'kg' },
        ];
        if (weather?.wind_speed_ms) rightSeries.push({ label: t('meteo.ws'), values: weather.wind_speed_ms, color: P.warn, width: 2.0, unit: 'm/s' });
      } else if (st.homeFocus === 'temp_heat') {
        leftUnit = 'kW';
        rightUnit = weather?.temperature_c ? '°C' : '';
        leftSeries = [
          { label: t('s.load'), values: s.load, color: P.load, width: 1.9, unit: 'kW' },
          { label: t('s.flex_heat'), values: s.flexHeat, color: P.warn, area: true, width: 1.8, unit: 'kW' },
          { label: t('s.fc'), values: s.fc, color: P.fc, width: 1.8, unit: 'kW' },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.8, unit: 'kW' },
        ];
        if (weather?.temperature_c) rightSeries.push({ label: t('meteo.temp'), values: weather.temperature_c, color: P.wind, width: 2.0, unit: '°C' });
      } else if (st.homeFocus === 'irr_pv') {
        leftUnit = 'kW';
        rightUnit = weather?.irradiance_wm2 ? 'W/m²' : '';
        leftSeries = [
          { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 2.0, unit: 'kW' },
          { label: 'SOC (%)', values: s.soc, color: P.bess, width: 1.8, unit: '%' },
        ];
        if (weather?.irradiance_wm2) rightSeries.push({ label: t('meteo.irr'), values: weather.irradiance_wm2, color: P.wind, width: 2.0, unit: 'W/m²' });
      } else {
        leftUnit = 'kW';
        leftSeries = [
          { label: `${t('s.wind')}+${t('s.pv')}`, values: greenTotal, color: P.wind, area: true, width: 1.9, unit: 'kW' },
          { label: t('s.load'), values: s.load, color: P.load, width: 1.8, unit: 'kW' },
          { label: t('s.ely'), values: s.ely, color: P.ely, width: 1.5, unit: 'kW' },
          { label: t('s.fc'), values: s.fc, color: P.fc, width: 1.7, unit: 'kW' },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.8, unit: 'kW' },
        ];
        if (weather?.wind_speed_ms) rightSeries.push({ label: t('meteo.ws'), values: weather.wind_speed_ms, color: P.pv, width: 1.9, unit: 'm/s' });
        if (weather?.temperature_c) rightSeries.push({ label: t('meteo.temp'), values: weather.temperature_c, color: P.bess, width: 1.6, unit: '°C' });
      }

      $('#home-meteo-meta').textContent = weather
        ? `${t(`tier.${srcKey}`)} · ${rows.length}×${plan.interval_minutes}m · ${fmtNum(ws, 1)}m/s · ${fmtNum(temp, 1)}°C`
        : `${t(`tier.${srcKey}`)} · ${rows.length}×${plan.interval_minutes}m · weather.db 未就绪`;
      C.drawCoupledCorridor($('#cv-home-meteo'), {
        leftUnit, rightUnit, labels: s.labels, bands, vMarks, highlightIdx: st.step, emptyText: t('s.empty'),
        leftSeries, rightSeries,
      });
    } else {
      $('#home-meteo-meta').textContent = 'schedule.db 无计划';
      C.drawCoupledCorridor($('#cv-home-meteo'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
    }

    // 2. 绘制右上：气象驱动闭环多能流 SVG + 4 项耦合量化条（100% 数据库真源，无数据时显示 —）
    const row = rows[st.step] || null;
    const c = st.snapshot?.case;
    $('#home-flow-badge').textContent = `T${st.step} · ${fmtNum(ws, 1)}m/s · ${fmtNum(irr, 0)}W/m² · ${fmtNum(temp, 1)}°C`;
    renderHomeCoupleSvg(row, { ws, irr, temp });

    if (row) {
      const capWind = Math.max(1, Number(c?.renewables?.find((r) => r.kind === 'wind')?.capacity_kw || 0));
      const capPv = Math.max(1, Number(c?.renewables?.find((r) => r.kind === 'pv')?.capacity_kw || 0));
      const h2Sys = c?.hydrogen_systems?.[0];
      const h2Cap = h2Sys ? Number(h2Sys.tank.capacity_kg || 0) : 0;
      const h2MinKg = h2Sys ? h2Cap * Number(h2Sys.tank.min_level_fraction) : null;
      const fcRate = h2Sys ? Math.max(0.001, Number(h2Sys.fuel_cell.kg_h2_per_kwh)) : null;
      const wKw = Number(row.renewables?.wind || 0);
      const pvKw = Number(row.renewables?.pv || 0);
      const fcKw = Object.values(row.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const dgKw = Object.values(row.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const batDis = Object.values(row.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0), 0);
      const heatKw = hasNum(row.flexible_loads?.flex_heat) ? Number(row.flexible_loads.flex_heat) : null;
      const h2Obj = Object.values(row.hydrogen || {})[0];
      const h2Kg = h2Obj && hasNum(h2Obj.level_kg) ? Number(h2Obj.level_kg) : null;
      const bats = Object.values(row.batteries || {});
      const socPct = row.battery_soc_weighted_pct !== undefined
        ? Number(row.battery_soc_weighted_pct)
        : (bats.length && hasNum(bats[0].soc_pct) ? Number(bats[0].soc_pct) : null);
      const demKw = Number(row.demand_kw || 0);
      const totLoad = demKw + Object.values(row.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const stepPen = totLoad > 0 ? Math.min(100, (100 * (wKw + pvKw)) / totLoad) : 0;
      const resReq = Number(row.security?.reserve_required_kw || 0);
      const resAvail = Number(row.security?.reserve_available_kw || 0);
      const resPct = resReq > 0 ? Math.min(100, (100 * resAvail) / resReq) : 100;

      window.ScheduleTheme?.renderMixDonut($('#svg-hc-mix'), [
        { label: t('s.wind'), value: wKw, color: P.wind },
        { label: t('s.pv'), value: pvKw, color: P.pv },
        { label: t('s.bess'), value: batDis, color: P.bess },
        { label: t('s.fc'), value: fcKw, color: P.fc },
        { label: t('s.diesel'), value: dgKw, color: P.diesel },
      ], { centerText: `${totLoad.toFixed(0)}`, centerSub: 'kW' });
      window.ScheduleTheme?.renderArcGauge($('#svg-hc-pen'), stepPen, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-hc-res'), resPct, { max: 100, unit: '%', label: '备用覆盖', color: P.ok });
      renderEnergyTanks('home-couple-tanks', {
        h2Kg, h2Cap,
        h2Range: h2Obj ? `${Number(h2Obj.electrolyzer_kw || 0) > 0.5 ? `制氢 ${Number(h2Obj.electrolyzer_kw).toFixed(0)}kW` : (fcKw > 0.5 ? `氢电 ${fcKw.toFixed(0)}kW` : '静置')}` : '—',
        socPct,
        socRange: batDis > 0.5 ? `放电 ${batDis.toFixed(0)}kW` : (Object.values(row.batteries || {}).reduce((a, b) => a + Number(b.charge_kw || 0), 0) > 0.5 ? `充电` : '浮充'),
      });

      const windConvPct = capWind > 0 ? Math.min(100, (wKw / capWind) * 100) : 0;
      const pvConvPct = capPv > 0 ? Math.min(100, (pvKw / capPv) * 100) : 0;
      const heatStressPct = temp !== null ? Math.min(100, Math.max(0, ((-temp - 4) / 22) * 100)) : 0;
      const h2HoldHours = (h2Kg !== null && h2MinKg !== null && fcRate !== null && demKw > 0) ? Math.max(0, ((h2Kg - h2MinKg) / fcRate) / demKw) : null;
      const h2HoldPct = h2HoldHours !== null ? Math.min(100, (h2HoldHours / 12) * 100) : 0;

      $('#home-couple-bars').innerHTML = `
        <div class="bar-row"><span>风速→风电/制氢</span><div class="bar-track"><div class="bar-fill" style="width:${windConvPct.toFixed(1)}%;background:${P.wind}"></div></div><strong>${wKw.toFixed(0)} kW</strong></div>
        <div class="bar-row"><span>辐照→光伏实发</span><div class="bar-track"><div class="bar-fill" style="width:${pvConvPct.toFixed(1)}%;background:${P.pv}"></div></div><strong>${pvKw.toFixed(0)} kW</strong></div>
        <div class="bar-row"><span>寒潮→电采暖负荷</span><div class="bar-track"><div class="bar-fill" style="width:${heatStressPct.toFixed(1)}%;background:${P.warn}"></div></div><strong>${heatKw !== null ? `${heatKw.toFixed(1)} kW` : '—'}</strong></div>
        <div class="bar-row"><span>储氢暴雪托底续航</span><div class="bar-track"><div class="bar-fill" style="width:${h2HoldPct.toFixed(1)}%;background:${P.fc}"></div></div><strong>${h2HoldHours !== null ? `${h2HoldHours.toFixed(1)} h` : '—'}</strong></div>`;
    } else {
      window.ScheduleTheme?.renderMixDonut($('#svg-hc-mix'), [], { centerText: '—', centerSub: 'kW' });
      window.ScheduleTheme?.renderArcGauge($('#svg-hc-pen'), 0, { label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-hc-res'), 0, { label: '备用覆盖', color: P.ok });
      renderEnergyTanks('home-couple-tanks', { h2Kg: null, h2Cap: 0, h2Range: '—', socPct: null, socRange: '—' });
      $('#home-couple-bars').innerHTML = `
        <div class="bar-row"><span>风速→风电/制氢</span><div class="bar-track"><div class="bar-fill" style="width:0%"></div></div><strong>—</strong></div>
        <div class="bar-row"><span>辐照→光伏实发</span><div class="bar-track"><div class="bar-fill" style="width:0%"></div></div><strong>—</strong></div>
        <div class="bar-row"><span>寒潮→电采暖负荷</span><div class="bar-track"><div class="bar-fill" style="width:0%"></div></div><strong>—</strong></div>
        <div class="bar-row"><span>储氢暴雪托底续航</span><div class="bar-track"><div class="bar-fill" style="width:0%"></div></div><strong>—</strong></div>`;
    }

    // 3. 绘制第 3 分页：储氢 / SOC / 柴油轨迹 + 发电结构与渗透/零柴仪表 + 三层多能减柴评价明细表
    renderHomeEvalOverview(plans, plan, srcKey);

    // 4. 绘制下部：周前 → 日前 → 日内 三层协同调度瀑布卡片
    renderHomeCascadeCards(plans, weathers);
  }

  function renderHomeEvalOverview(plans, plan, srcKey) {
    const P = pal();
    const C = window.ScheduleCharts;
    const rows = plan?.dispatch || [];
    const metaEl = $('#home-eval-meta');
    if (metaEl) {
      metaEl.textContent = plan
        ? `${t(`tier.${srcKey}`)} · ${plan.plan_id} | ${plan.solver_report?.solver?.toUpperCase?.() || 'MILP'} | ${plan.solver_report?.elapsed_seconds ?? '—'}s`
        : '—';
    }

    if (st.homeTab === 'eval') {
      if (rows.length) {
        const s = C.rowsMetrics(rows);
        const m = plan.energy_metrics || {};
        const dt = (plan.interval_minutes || 60) / 60;
        const windE = s.wind.reduce((a, v) => a + v * dt, 0);
        const pvE = s.pv.reduce((a, v) => a + v * dt, 0);
        C.drawCoupledCorridor($('#cv-home-energy'), {
          leftUnit: '% / kg',
          rightUnit: 'L',
          labels: s.labels,
          highlightIdx: st.step,
          emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.soc'), values: s.soc, color: P.bess, area: true, width: 1.9, unit: '%' },
            { label: t('s.h2'), values: s.h2, color: P.fc, area: true, width: 1.8, unit: 'kg' },
          ],
          rightSeries: [
            { label: t('s.fuel'), values: plan.fuel_summary?.interval_liters || [], color: P.diesel, width: 1.6, unit: 'L' },
          ],
        });
        window.ScheduleTheme?.renderMixDonut($('#svg-he-mix'), [
          { label: t('s.wind'), value: windE, color: P.wind },
          { label: t('s.pv'), value: pvE, color: P.pv },
          { label: t('s.fc'), value: m.fuel_cell_generation_kwh || 0, color: P.fc },
          { label: t('s.diesel'), value: m.diesel_generation_kwh || 0, color: P.diesel },
        ], { centerText: `${Number(m.renewable_penetration_pct || 0).toFixed(0)}%`, centerSub: 'REN' });
        window.ScheduleTheme?.renderArcGauge($('#svg-he-pen'), m.renewable_penetration_pct ?? 0, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });
        window.ScheduleTheme?.renderArcGauge($('#svg-he-zero'), m.zero_diesel_ratio_pct ?? 0, { max: 100, unit: '%', label: t('kpi.zero'), color: P.ok });
        const tilesEl = $('#home-eval-tiles');
        if (tilesEl) {
          const tiles = [
            [t('m.curtail'), `${Number(m.total_renewable_curtailed_kwh || 0).toFixed(1)}`, 'kWh', Number(m.total_renewable_curtailed_kwh || 0) > 1 ? P.warn : P.ok],
            [t('m.h2_prod'), `${Number(m.hydrogen_produced_kg || 0).toFixed(1)}`, 'kg', P.ely],
            [t('kpi.carbon'), `${Number(m.carbon_reduced_kg || 0).toFixed(0)}`, 'kg', P.fc],
            ['运行成本', `¥${Number(m.operating_cost_cny || 0).toFixed(0)}`, '', P.wind],
          ];
          tilesEl.innerHTML = tiles.map(([lbl, val, unit, col]) =>
            `<div class="metric-tile" style="border-left-color:${col}"><span class="metric-tile-lbl">${lbl}</span><div class="metric-tile-val">${val}${unit ? `<small>${unit}</small>` : ''}</div></div>`
          ).join('');
        }
      } else {
        C.drawCoupledCorridor($('#cv-home-energy'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
        window.ScheduleTheme?.renderMixDonut($('#svg-he-mix'), [], { centerText: '—', centerSub: 'REN' });
        window.ScheduleTheme?.renderArcGauge($('#svg-he-pen'), 0, { label: t('kpi.pen'), color: P.wind });
        window.ScheduleTheme?.renderArcGauge($('#svg-he-zero'), 0, { label: t('kpi.zero'), color: P.ok });
        if ($('#home-eval-tiles')) $('#home-eval-tiles').innerHTML = '';
      }
    }

    const tbody = $('#home-eval-tbody');
    if (!tbody) return;
    const evals = st.snapshot?.evaluations || {};
    tbody.innerHTML = [
      ['weekly', 'weekly'],
      ['daily', 'daily'],
      ['hourly', 'intraday'],
    ].map(([k, modKey]) => {
      const p = plans[k];
      const ev = evals[modKey];
      const evHtml = ev && ev.valid_count
        ? `<span class="mono-dim" title="${escHtml(ev.best_diesel_mode_name || '')}">${ev.valid_count}/${ev.total_count} · ${Number(ev.max_diesel_saving_pct || 0) > 0.05 ? `<b style="color:var(--ok)">-${Number(ev.max_diesel_saving_pct).toFixed(1)}%</b>` : `${Number(ev.best_diesel_liters || 0).toFixed(0)}L`}</span>`
        : `<span class="mono-dim">0/${ev?.total_count ?? 0}</span>`;
      const links = `<div class="home-eval-links">
        <a href="/${modKey}/input" class="btn btn-xs link-btn">${t('sub.input')}</a>
        <a href="/${modKey}/run" class="btn btn-xs link-btn">${t('sub.run')}</a>
        <a href="/${modKey}/output" class="btn btn-xs link-btn">${t('sub.output')}</a>
        <a href="/${modKey}/output?view=compare" class="btn btn-primary btn-xs link-btn">${t('sub.compare')}</a>
      </div>`;
      if (!p) {
        return `<tr><td>${t(`tier.${k}`)}</td><td>—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td>—</td><td>${evHtml}</td><td>${links}</td></tr>`;
      }
      const m = p.energy_metrics || {};
      const isSolved = p.status === 'solved';
      const ok = isSolved && p.security_report?.passed !== false;
      const pill = !isSolved
        ? `<span class="pill pill-muted" title="${escHtml(p.status)}">NOT SOLVED</span>`
        : `<span class="pill ${ok ? 'pill-ok' : 'pill-danger'}">${ok ? t('sec.pass') : t('sec.warn')}</span>`;
      const totalLd = Number(m.total_load_kwh > 0 ? m.total_load_kwh : ((m.total_demand_kwh || 0) + (m.total_flexible_load_kwh || 0)));
      return `<tr>
        <td><strong>${t(`tier.${k}`)}</strong></td>
        <td class="mono-dim">${escHtml(p.plan_id)}</td>
        <td class="num">${isSolved ? totalLd.toFixed(1) : '—'}</td>
        <td class="num">${isSolved ? Number(m.total_renewable_used_kwh || 0).toFixed(1) : '—'}</td>
        <td class="num">${isSolved ? Number(m.total_renewable_curtailed_kwh || 0).toFixed(1) : '—'}</td>
        <td class="num">${isSolved ? Number(m.hydrogen_produced_kg || 0).toFixed(2) : '—'}</td>
        <td class="num">${isSolved ? Number(m.fuel_cell_generation_kwh || 0).toFixed(1) : '—'}</td>
        <td class="num">${isSolved ? Number(p.fuel_summary?.total_liters || 0).toFixed(2) : '—'}</td>
        <td class="num">${isSolved ? Number(m.estimated_diesel_saved_liters || 0).toFixed(1) : '—'}</td>
        <td class="num">${isSolved ? Number(m.carbon_reduced_kg || 0).toFixed(1) : '—'}</td>
        <td>${pill}</td>
        <td>${evHtml}</td>
        <td>${links}</td>
      </tr>`;
    }).join('');
  }

  /* ==================== 极地气象-工况单行脉冲态势条 ==================== */
  function renderPolarBanner(elId, regime, items, rightHtml = '') {
    const el = document.getElementById(elId);
    if (!el) return;
    const regCls = regime === 'blizzard' ? 'is-blizzard' : (regime === 'katabatic_wind' ? 'is-katabatic' : 'is-polar');
    const regTxt = regime === 'blizzard' ? t('regime.blizzard') : (regime === 'katabatic_wind' ? t('regime.katabatic') : (regime ? t('regime.polar') : 'weather.db 未就绪'));
    const cells = items
      .map(([lbl, val, unit = '', tone = '']) => `<div class="pb-item"><span>${lbl}</span><strong class="${tone}">${val}</strong>${unit ? `<small>${unit}</small>` : ''}</div>`)
      .join('');
    el.innerHTML = `<div class="pb-group">${cells}</div><div class="inline-tools"><span class="polar-pulse ${regCls}">${regTxt}</span>${rightHtml}</div>`;
  }

  function renderTopology(row, wPoint) {
    const svg = $('#sys-topo-svg');
    if (!svg) return;
    const P = pal();
    const c = st.snapshot?.case;
    const hasRow = Boolean(row);
    const w = hasRow ? Number(row.renewables?.wind || 0) : null;
    const pv = hasRow ? Number(row.renewables?.pv || 0) : null;
    const dg = hasRow ? Object.values(row.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0) : null;
    const batNet = hasRow ? Object.values(row.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0) : null;
    const batObj = hasRow ? Object.values(row.batteries || {})[0] : null;
    const batSoc = batObj && hasNum(batObj.soc_pct) ? Number(batObj.soc_pct) : null;
    const ely = hasRow ? Object.values(row.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0) : null;
    const fc = hasRow ? Object.values(row.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0) : null;
    const h2Obj = hasRow ? Object.values(row.hydrogen || {})[0] : null;
    const h2Kg = h2Obj && hasNum(h2Obj.level_kg) ? Number(h2Obj.level_kg) : null;
    const baseLoad = hasRow ? Number(row.demand_kw || 0) : null;
    const flexLoad = hasRow ? Object.values(row.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0) : null;
    const h2Net = hasRow ? (fc - ely) : 0;
    const totLoad = hasRow ? (baseLoad + flexLoad) : null;
    const ws = hasNum(wPoint?.ws) ? Number(wPoint.ws) : null;
    const irr = hasNum(wPoint?.irr) ? Number(wPoint.irr) : null;
    const temp = hasNum(wPoint?.temp) ? Number(wPoint.temp) : null;

    const ortho = (pts, kw, color, rev = false) => {
      const act = kw !== null && Math.abs(kw) > 0.5;
      const sw = act ? Math.min(4.6, 2.0 + Math.abs(kw) / 75) : 1.4;
      const glow = act && P.dark ? 'filter="url(#topo-glow)"' : '';
      const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0]} ${p[1]}`).join(' ');
      return `
        <path d="${d}" fill="none" stroke="${act ? color : P.grid}" stroke-opacity="${act ? 0.28 : 0.45}" stroke-width="${sw + 2}" stroke-linejoin="round"/>
        ${act ? `<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" class="${rev ? 'flow-rev' : 'flow-anim'}" ${glow} stroke-linecap="round" stroke-linejoin="round"/>` : ''}`;
    };

    const node = (x, y, wb, hb, title, val, sub, color, pct = 0, badge = '') => {
      const barW = ((wb - 24) * Math.max(0, Math.min(100, Number(pct || 0)))) / 100;
      return `
      <g transform="translate(${x},${y})">
        <rect width="${wb}" height="${hb}" rx="8" fill="${P.bg}" stroke="${color}" stroke-width="1.5"/>
        <rect width="4" height="${hb}" rx="2" fill="${color}"/>
        <text x="14" y="19" fill="${P.axis}" font-size="12" font-weight="600" font-family="Inter,sans-serif">${title}</text>
        ${badge ? `<rect x="${wb - 78}" y="6" width="68" height="17" rx="8.5" fill="${P.subtle}" stroke="${color}" stroke-width="0.9"/><text x="${wb - 44}" y="18" text-anchor="middle" fill="${color}" font-size="10.5" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${badge}</text>` : ''}
        <text x="14" y="45" fill="${P.text}" font-size="17" font-weight="700" font-family="JetBrains Mono,Consolas,monospace">${val}</text>
        <text x="14" y="63" fill="${P.axis}" font-size="11.5" font-family="JetBrains Mono,Consolas,monospace">${sub}</text>
        <rect x="14" y="${hb - 8}" width="${wb - 24}" height="3" rx="1.5" fill="${P.subtle}"/>
        <rect x="14" y="${hb - 8}" width="${barW.toFixed(1)}" height="3" rx="1.5" fill="${color}"/>
      </g>`;
    };

    const h2Cap = Number(c?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);
    const windAvail = Number(row?.wind_available_kw || c?.renewables?.find((r) => r.kind === 'wind')?.capacity_kw || 0);
    const pvAvail = Number(row?.pv_available_kw || c?.renewables?.find((r) => r.kind === 'pv')?.capacity_kw || 0);
    const dgCap = (c?.generators || []).reduce((a, g) => a + Number(g.max_power_kw || 0), 0);

    svg.innerHTML = `
      <defs>
        <filter id="topo-glow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="2.4" result="blur"/>
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
      </defs>
      ${ortho([[130, 96], [130, 154], [210, 154]], w, P.wind)}
      ${ortho([[410, 96], [410, 154]], pv, P.pv)}
      ${ortho([[690, 96], [690, 154], [610, 154]], dg, P.diesel)}
      ${ortho([[130, 250], [130, 196], [210, 196]], batNet, P.bess, (batNet || 0) < 0)}
      ${ortho([[410, 250], [410, 196]], h2Net, h2Net >= 0 ? P.fc : P.ely, h2Net < 0)}
      ${ortho([[610, 196], [690, 196], [690, 250]], totLoad, P.load)}

      <rect x="190" y="152" width="440" height="46" rx="8" fill="${P.subtle}" stroke="${P.wind}" stroke-width="2" ${P.dark ? 'filter="url(#topo-glow)"' : ''}/>
      <text x="410" y="172" text-anchor="middle" fill="${P.text}" font-size="13" font-weight="700">${t('s.bus')} · ${c ? (c.grid?.islanded !== false ? t('mode.islanded') : t('mode.grid')) : '—'}</text>
      <text x="410" y="189" text-anchor="middle" fill="${P.ok}" font-size="11" font-weight="600" font-family="JetBrains Mono,Consolas,monospace">LOAD ${fmtNum(totLoad, 1)} kW · GREEN ${hasRow ? (w + pv + fc).toFixed(1) : '—'} kW · ${temp !== null ? `${temp.toFixed(1)}°C` : '—'}</text>

      ${node(32, 18, 196, 78, t('s.wind'), w !== null ? `${w.toFixed(1)} kW` : '—', windAvail > 0 ? `Cap/Avl ${windAvail.toFixed(0)} kW` : '—', P.wind, windAvail > 0 && w !== null ? (w / windAvail) * 100 : 0, ws !== null ? `${ws.toFixed(1)}m/s` : '—')}
      ${node(312, 18, 196, 78, t('s.pv'), pv !== null ? `${pv.toFixed(1)} kW` : '—', pvAvail > 0 ? `Cap/Avl ${pvAvail.toFixed(0)} kW` : '—', P.pv, pvAvail > 0 && pv !== null ? (pv / pvAvail) * 100 : 0, irr !== null ? `${irr.toFixed(0)}W/m²` : '—')}
      ${node(592, 18, 196, 78, t('s.diesel'), dg !== null ? `${dg.toFixed(1)} kW` : '—', dg === null ? (dgCap > 0 ? `Cap ${dgCap.toFixed(0)} kW` : '—') : (dg > 0.5 ? 'ONLINE' : 'STANDBY (0 L/h)'), P.diesel, dgCap > 0 && dg !== null ? (dg / dgCap) * 100 : 0, dg === null ? '—' : (dg > 0.5 ? 'RUN' : 'IDLE'))}
      ${node(32, 250, 196, 80, t('s.bess'), batNet !== null ? `${batNet >= 0 ? '+' : ''}${batNet.toFixed(1)} kW` : '—', batSoc !== null ? `SOC ${batSoc.toFixed(1)}%` : '—', P.bess, batSoc || 0, (c?.batteries?.some((b) => b.grid_forming) ? 'VSG' : '—'))}
      ${node(312, 250, 196, 80, `${t('s.ely')} / ${t('s.fc')}`, hasRow ? (ely > 0.5 ? `-${ely.toFixed(1)} kW` : `+${fc.toFixed(1)} kW`) : '—', h2Kg !== null ? `H2 ${h2Kg.toFixed(1)} kg` : '—', ely !== null && ely > 0.5 ? P.ely : P.fc, h2Cap > 0 && h2Kg !== null ? (h2Kg / h2Cap) * 100 : 0, hasRow ? (ely > 0.5 ? 'P2H' : 'H2P') : '—')}
      ${node(592, 250, 196, 80, t('s.load'), totLoad !== null ? `${totLoad.toFixed(1)} kW` : '—', hasRow ? `Base ${baseLoad.toFixed(0)} + Flex ${flexLoad.toFixed(0)}` : '—', P.load, (totLoad !== null && dgCap > 0) ? Math.min(100, (totLoad / dgCap) * 100) : 0, temp !== null ? `${temp.toFixed(1)}°C` : '—')}
    `;
  }

  function renderSystemView() {
    const plans = st.snapshot?.plans || {};
    const weathers = st.snapshot?.weather || {};
    const c = st.snapshot?.case;
    const srcKey = plans[st.src] ? st.src : (plans.weekly ? 'weekly' : (plans.daily ? 'daily' : 'hourly'));
    const plan = plans[srcKey];
    const weather = weathers[srcKey] || weathers.weekly;
    const rows = plan?.dispatch || [];
    const P = pal();

    $('#sys-tier-tbody').innerHTML = ['weekly', 'daily', 'hourly']
      .map((k) => {
        const p = plans[k];
        if (!p) return `<tr><td>${t(`tier.${k}`)}</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td>—</td></tr>`;
        const isSolved = p.status === 'solved';
        if (!isSolved) {
          return `<tr><td>${t(`tier.${k}`)}</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td><span class="pill pill-muted" title="${escHtml(p.status)}">FAIL</span></td></tr>`;
        }
        const ok = p.security_report?.passed !== false;
        return `<tr><td>${t(`tier.${k}`)}</td><td class="num">${p.energy_metrics.renewable_penetration_pct.toFixed(1)}</td><td class="num">${p.energy_metrics.renewable_utilization_pct.toFixed(1)}</td><td class="num">${p.fuel_summary.total_liters.toFixed(1)}</td><td><span class="pill ${ok ? 'pill-ok' : 'pill-danger'}">${ok ? 'OK' : '!'}</span></td></tr>`;
      })
      .join('');

    const evals = st.snapshot?.evaluations || {};
    const evalRows = [
      ['weekly', 'weekly'],
      ['daily', 'daily'],
      ['hourly', 'intraday'],
    ].map(([tierKey, modKey]) => {
      const ev = evals[modKey];
      if (!ev || !ev.valid_count) {
        return `<tr><td>${t(`tier.${tierKey}`)}</td><td class="num">0/${ev?.total_count ?? 0}</td><td>—</td><td class="num">—</td><td><a class="sys-eval-link" href="/${modKey}/output?view=compare">${t('sub.compare')} ›</a></td></tr>`;
      }
      const savePct = Number(ev.max_diesel_saving_pct || 0);
      const saveStr = savePct > 0.05
        ? `<span style="color:var(--ok);font-weight:600">-${savePct.toFixed(1)}%</span>`
        : `${Number(ev.best_diesel_liters || 0).toFixed(1)}L`;
      const tip = `${ev.best_diesel_mode_name || '—'} · ${Number(ev.best_diesel_liters || 0).toFixed(1)}L · 消纳 ${Number(ev.best_renewable_util_pct || 0).toFixed(1)}%`;
      return `<tr>
        <td>${t(`tier.${tierKey}`)}</td>
        <td class="num">${ev.valid_count}/${ev.total_count}</td>
        <td title="${escHtml(tip)}"><span class="sys-best-name">${escHtml(ev.best_diesel_mode_name || '—')}</span></td>
        <td class="num" title="${escHtml(tip)}">${saveStr}</td>
        <td><a class="sys-eval-link" href="/${modKey}/output?view=compare">${t('sub.compare')} ›</a></td>
      </tr>`;
    }).join('');
    const evalTbody = $('#sys-eval-tbody');
    if (evalTbody) evalTbody.innerHTML = evalRows;
    if ($('#sys-tier-wrap')) $('#sys-tier-wrap').hidden = st.sysTierTab !== 'tier';
    if ($('#sys-eval-wrap')) $('#sys-eval-wrap').hidden = st.sysTierTab !== 'eval';

    const slider = $('#sys-step-slider');
    slider.max = Math.max(0, rows.length - 1);
    st.step = Math.min(st.step, Math.max(0, rows.length - 1));
    slider.value = String(st.step);
    $('#sys-step-lbl').textContent = `T${st.step}`;
    const curRow = rows[st.step] || null;

    const ws = hasNum(weather?.wind_speed_ms?.[st.step]) ? Number(weather.wind_speed_ms[st.step]) : null;
    const irr = hasNum(weather?.irradiance_wm2?.[st.step]) ? Number(weather.irradiance_wm2[st.step]) : null;
    const temp = hasNum(weather?.temperature_c?.[st.step]) ? Number(weather.temperature_c[st.step]) : null;
    const regime = weather?.regimes?.[st.step] || null;

    renderPolarBanner('sys-polar-banner', regime, [
      ['74°56′S 秦岭站', t(`tier.${srcKey}`), `T${st.step}`, 'is-accent'],
      [t('meteo.ws'), fmtNum(ws, 1), 'm/s', ws !== null && ws >= 11.4 ? 'is-ok' : ''],
      [t('meteo.irr'), fmtNum(irr, 0), 'W/m²', ''],
      [t('meteo.temp'), fmtNum(temp, 1), '°C', temp !== null && temp <= -15.5 ? 'is-danger' : 'is-warn'],
      [t('kpi.pen'), plan ? plan.energy_metrics.renewable_penetration_pct.toFixed(1) : '—', '%', 'is-ok'],
      [t('kpi.diesel'), plan ? plan.fuel_summary.total_liters.toFixed(1) : '—', 'L', ''],
    ]);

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

    renderTopology(curRow, { ws, irr, temp });

    const batCap = (c?.batteries || []).reduce((a, b) => a + Number(b.capacity_kwh || 0), 0);
    const h2Cap = Number(c?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);
    const batVals = Object.values(curRow?.batteries || {});
    const curSoc = batVals.length ? batVals.reduce((a, b) => a + Number(b.soc_pct || 0), 0) / batVals.length : null;
    const h2Obj = Object.values(curRow?.hydrogen || {})[0];
    const curH2 = h2Obj && hasNum(h2Obj.level_kg) ? Number(h2Obj.level_kg) : null;
    const h2Pct = (curH2 !== null && h2Cap > 0) ? Math.min(100, Math.max(0, (100 * curH2) / h2Cap)) : 0;
    $('#sys-gauges').innerHTML = `
      <div class="tank-card"><div class="tank-col"><div class="tank-fill" style="height:${h2Pct.toFixed(1)}%;background:${P.fc}"></div></div><div class="tank-info"><span>H2</span><strong>${curH2 !== null ? `${curH2.toFixed(1)} kg` : '—'}</strong><small>${curH2 !== null && h2Cap > 0 ? `${h2Pct.toFixed(1)}% / ${h2Cap} kg` : (h2Cap > 0 ? `Cap ${h2Cap} kg` : '—')}</small></div></div>
      <div class="tank-card"><div class="tank-col"><div class="tank-fill" style="height:${curSoc !== null ? curSoc.toFixed(1) : 0}%;background:${P.bess}"></div></div><div class="tank-info"><span>SOC</span><strong>${curSoc !== null ? `${curSoc.toFixed(1)} %` : '—'}</strong><small>${curSoc !== null && batCap > 0 ? `${(batCap * curSoc / 100).toFixed(0)} / ${batCap} kWh` : (batCap > 0 ? `Cap ${batCap} kWh` : '—')}</small></div></div>`;

    const sec = plan?.security_report || null;
    const sp = $('#sys-sec-pill');
    if (sp) {
      sp.textContent = sec ? (sec.passed ? t('sec.pass') : t('sec.warn')) : '—';
      sp.className = `pill ${sec ? (sec.passed ? 'pill-ok' : 'pill-danger') : 'pill-info'}`;
    }
    const rS = sec ? Math.max(0, Number(sec.min_reserve_slack_kw || 0)) : null;
    const gS = sec ? Math.max(0, Number(sec.min_grid_forming_slack_kw || 0)) : null;
    $('#sys-sec-bars').innerHTML = `
      <div class="bar-row"><span>${t('s.res_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${rS !== null ? Math.min(100, rS / 2.5).toFixed(1) : 0}%;background:${P.ok}"></div></div><strong>${rS !== null ? `+${rS.toFixed(0)} kW` : '—'}</strong></div>
      <div class="bar-row"><span>${t('s.gf_margin')}</span><div class="bar-track"><div class="bar-fill" style="width:${gS !== null ? Math.min(100, gS / 2.5).toFixed(1) : 0}%;background:${P.wind}"></div></div><strong>${gS !== null ? `+${gS.toFixed(0)} kW` : '—'}</strong></div>`;

    if (curRow && c) {
      const capWind = Number(c.renewables?.find((r) => r.kind === 'wind')?.capacity_kw || 0);
      const capPv = Number(c.renewables?.find((r) => r.kind === 'pv')?.capacity_kw || 0);
      const dgAllCap = (c.generators || []).reduce((a, g) => a + Number(g.max_power_kw || 0), 0);
      const dgAllKw = Object.values(curRow.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const dgOnCnt = Object.values(curRow.generators || {}).filter((g) => g.on).length;
      const capBat = (c.batteries || []).reduce((a, b) => a + Number(b.max_discharge_kw || 0), 0);
      const batAbsKw = Math.abs(Object.values(curRow.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0));
      const capEly = Number(c.hydrogen_systems?.[0]?.electrolyzer?.max_power_kw || 0);
      const capFc = Number(c.hydrogen_systems?.[0]?.fuel_cell?.max_power_kw || 0);

      const units = [
        [t('s.wind'), Number(curRow.renewables?.wind || 0), capWind, P.wind],
        [t('s.pv'), Number(curRow.renewables?.pv || 0), capPv, P.pv],
        [`${t('s.diesel')} (${dgOnCnt}/${(c.generators || []).length})`, dgAllKw, dgAllCap, P.diesel],
        [`${t('s.bess')} (${(c.batteries || []).length})`, batAbsKw, capBat, P.bess],
        [t('s.ely'), Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0), capEly, P.ely],
        [t('s.fc'), Object.values(curRow.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0), capFc, P.fc],
      ];
      $('#sys-unit-grid').innerHTML = units
        .map(([name, kw, cap, col]) => {
          const pct = cap > 0 ? Math.min(100, Math.max(0, (100 * kw) / cap)) : 0;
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
      const bands = (weather?.windows || []).map((b) => ({
        ...b,
        color: b.kind === 'blizzard' ? P.diesel : P.wind,
        label: b.kind === 'blizzard' ? t('regime.blizzard') : t('regime.katabatic'),
      }));
      $('#sys-trend-meta').textContent = `${plan.plan_id} | ${plan.horizon_steps} × ${plan.interval_minutes}m | ${fmtNum(ws, 1)}m/s · ${fmtNum(temp, 1)}°C`;
      const rightSeries = [];
      if (weather?.wind_speed_ms) rightSeries.push({ label: t('meteo.ws'), values: weather.wind_speed_ms, color: P.warn, width: 1.8, unit: 'm/s' });
      if (weather?.temperature_c) rightSeries.push({ label: t('meteo.temp'), values: weather.temperature_c, color: P.bess, width: 1.5, unit: '°C' });
      C.drawCoupledCorridor($('#cv-sys-trend'), {
        leftUnit: 'kW', rightUnit: rightSeries.length ? 'm/s · °C' : '', labels: s.labels, bands, highlightIdx: st.step, emptyText: t('s.empty'),
        leftSeries: [
          { label: t('s.load'), values: s.load, color: P.load, width: 1.9, unit: 'kW' },
          { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.7, unit: 'kW' },
          { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 1.5, unit: 'kW' },
          { label: t('s.fc'), values: s.fc, color: P.fc, area: true, width: 1.6, unit: 'kW' },
          { label: t('s.ely'), values: s.ely, color: P.ely, width: 1.4, unit: 'kW' },
          { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.8, unit: 'kW' },
        ],
        rightSeries,
      });
    } else C.drawCoupledCorridor($('#cv-sys-trend'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
  }

  function renderTierFocusBar(slotsId, pillId, regime, items) {
    const slots = document.getElementById(slotsId);
    if (slots) {
      slots.innerHTML = items.map(([lbl, val, unit, cls]) => `
        <div class="tf-card ${cls || ''}">
          <span class="tf-lbl">${lbl}</span>
          <div class="tf-val-row"><strong class="tf-val">${val}</strong>${unit ? `<small class="tf-unit">${unit}</small>` : ''}</div>
        </div>
      `).join('');
    }
    const pill = document.getElementById(pillId);
    if (pill) {
      const pCls = regime === 'blizzard' ? 'is-blizzard' : regime === 'katabatic_wind' ? 'is-katabatic' : 'is-polar';
      const pTxt = regime === 'blizzard' ? t('regime.blizzard') : regime === 'katabatic_wind' ? t('regime.katabatic') : (regime ? t('regime.polar') : '无气象库');
      pill.className = `polar-pulse ${pCls}`;
      pill.textContent = pTxt;
    }
  }

  function renderEnergyTanks(elId, { h2Kg, h2Cap, h2Range, socPct, socRange }) {
    const el = document.getElementById(elId);
    if (!el) return;
    const P = pal();
    const h2Pct = h2Kg !== null && h2Cap > 0 ? Math.min(100, Math.max(0, (100 * h2Kg) / h2Cap)) : 0;
    const sPct = socPct !== null ? Math.min(100, Math.max(0, socPct)) : 0;
    el.innerHTML = `
      <div class="e-tank">
        <div class="e-tank-top"><span>储氢罐液位 (H2)</span><strong style="color:${P.fc}">${h2Kg !== null ? `${h2Kg.toFixed(1)} kg` : '—'}</strong></div>
        <div class="e-tank-bar"><div class="e-tank-fill" style="width:${h2Pct.toFixed(1)}%;background:linear-gradient(90deg,${P.ely},${P.fc})"></div></div>
        <div class="e-tank-meta"><span>${h2Cap > 0 ? `${h2Pct.toFixed(0)}% / ${h2Cap.toFixed(0)}kg` : '—'}</span><span>${h2Range || '—'}</span></div>
      </div>
      <div class="e-tank">
        <div class="e-tank-top"><span>储能电池舱 (SOC)</span><strong style="color:${P.bess}">${socPct !== null ? `${socPct.toFixed(1)} %` : '—'}</strong></div>
        <div class="e-tank-bar"><div class="e-tank-fill" style="width:${sPct.toFixed(1)}%;background:linear-gradient(90deg,${P.wind},${P.bess})"></div></div>
        <div class="e-tank-meta"><span>${socPct !== null ? `末态 ${socPct.toFixed(0)}%` : '—'}</span><span>${socRange || '—'}</span></div>
      </div>
    `;
  }

  function renderWeeklyDayCalendar(elId, plan, weather) {
    const el = document.getElementById(elId);
    if (!el) return;
    const P = pal(), rows = plan?.dispatch || [];
    if (!rows.length) {
      el.innerHTML = `<div style="grid-column:1/-1;display:flex;align-items:center;justify-content:center;color:var(--text-secondary)">${t('s.empty')}</div>`;
      return;
    }
    const dt = (plan.interval_minutes || 60) / 60;
    const days = [];
    for (let d = 0; d < 7; d++) {
      const slice = rows.slice(d * 24, (d + 1) * 24);
      let ren = 0, h2 = 0, fuel = 0;
      slice.forEach((r) => {
        ren += (Number(r.renewables?.wind || 0) + Number(r.renewables?.pv || 0)) * dt;
        Object.values(r.hydrogen || {}).forEach((h) => { h2 += Number(h.h2_produced_kg || 0); });
        Object.values(r.generators || {}).forEach((g) => { fuel += Number(g.fuel_lph || 0) * dt; });
      });
      const wsArr = weather?.wind_speed_ms?.slice(d * 24, (d + 1) * 24) || [];
      const tpArr = weather?.temperature_c?.slice(d * 24, (d + 1) * 24) || [];
      const regArr = weather?.regimes?.slice(d * 24, (d + 1) * 24) || [];
      const avgWs = wsArr.length ? wsArr.reduce((a, b) => a + b, 0) / wsArr.length : null;
      const minT = tpArr.length ? Math.min(...tpArr) : null;
      const isBliz = regArr.includes('blizzard');
      days.push({ label: `D${d + 1}`, ren, h2, fuel, avgWs, minT, isBliz, isZero: fuel < 0.05 });
    }
    const maxRen = Math.max(1, ...days.map((d) => d.ren));
    const maxH2 = Math.max(0.5, ...days.map((d) => d.h2));
    const maxFuel = Math.max(1, ...days.map((d) => d.fuel));

    el.innerHTML = days.map((d) => `
      <div class="day-cal-card ${d.isBliz ? 'is-bliz' : (d.isZero ? 'is-zero' : '')}">
        <div class="dc-head">
          <strong>${d.label}</strong>
          <span class="dc-tag ${d.isZero ? 'is-zero' : 'is-dg'}">${d.isZero ? '零柴' : `${d.fuel.toFixed(0)}L`}</span>
        </div>
        <div class="dc-bars">
          <div class="dc-metric">
            <div class="dc-m-top"><span>绿电</span><b style="color:${P.wind}">${d.ren.toFixed(0)}</b></div>
            <div class="dc-track"><div class="dc-fill" style="width:${(100 * d.ren / maxRen).toFixed(0)}%;background:${P.wind}"></div></div>
          </div>
          <div class="dc-metric">
            <div class="dc-m-top"><span>产氢</span><b style="color:${P.fc}">${d.h2.toFixed(1)}kg</b></div>
            <div class="dc-track"><div class="dc-fill" style="width:${(100 * d.h2 / maxH2).toFixed(0)}%;background:${P.fc}"></div></div>
          </div>
          <div class="dc-metric">
            <div class="dc-m-top"><span>柴油</span><b style="color:${d.fuel > 0.05 ? P.diesel : P.ok}">${d.fuel.toFixed(1)}L</b></div>
            <div class="dc-track"><div class="dc-fill" style="width:${d.fuel > 0.05 ? (100 * d.fuel / maxFuel).toFixed(0) : 0}%;background:${P.diesel}"></div></div>
          </div>
        </div>
        <div class="dc-meteo">
          <span>${d.avgWs !== null ? `${d.avgWs.toFixed(1)}m/s` : '—'}</span>
          <span>${d.minT !== null ? `${d.minT.toFixed(0)}°C` : '—'}</span>
        </div>
      </div>
    `).join('');
  }

  function renderDailyHeatmap(elId, rows) {
    const el = document.getElementById(elId);
    if (!el) return;
    const P = pal();
    if (!rows.length) {
      el.innerHTML = `<div style="flex:1;display:flex;align-items:center;justify-content:center;color:var(--text-secondary)">${t('s.empty')}</div>`;
      return;
    }
    const perHr = Math.max(1, Math.round(rows.length / 24));
    const hrs = [];
    for (let h = 0; h < 24; h++) {
      const sl = rows.slice(h * perHr, (h + 1) * perHr);
      const n = Math.max(1, sl.length);
      let ren = 0, bat = 0, h2Net = 0, dg = 0;
      sl.forEach((r) => {
        ren += Number(r.renewables?.wind || 0) + Number(r.renewables?.pv || 0);
        Object.values(r.batteries || {}).forEach((b) => { bat += Number(b.discharge_kw || 0) - Number(b.charge_kw || 0); });
        Object.values(r.hydrogen || {}).forEach((hy) => { h2Net += Number(hy.fuel_cell_kw || 0) - Number(hy.electrolyzer_kw || 0); });
        Object.values(r.generators || {}).forEach((g) => { dg += Number(g.power_kw || 0); });
      });
      hrs.push({ h, ren: ren / n, bat: bat / n, h2Net: h2Net / n, dg: dg / n });
    }
    const maxRen = Math.max(1, ...hrs.map((x) => x.ren));
    const maxBat = Math.max(1, ...hrs.map((x) => Math.abs(x.bat)));
    const maxH2 = Math.max(1, ...hrs.map((x) => Math.abs(x.h2Net)));
    const maxDg = Math.max(1, ...hrs.map((x) => x.dg));

    const cell = (alpha, color, tip) => {
      const pct = Math.min(92, Math.max(12, Math.round(alpha * 88)));
      const bg = alpha < 0.02 ? 'var(--bg-subtle)' : `color-mix(in srgb, ${color} ${pct}%, var(--bg-canvas))`;
      return `<div class="hm-cell" style="background:${bg}" title="${tip}"></div>`;
    };
    const mkRow = (lbl, fn) => `<div class="hm-row"><span class="hm-lbl">${lbl}</span>${hrs.map(fn).join('')}</div>`;
    const axis = `<div class="hm-axis"><span>时段</span>${hrs.map((x) => `<span>${x.h % 3 === 0 ? `${String(x.h).padStart(2, '0')}` : ''}</span>`).join('')}</div>`;
    el.innerHTML = `<div class="hm-grid">
      ${mkRow('风光出力', (x) => cell(x.ren / maxRen, P.wind, `${String(x.h).padStart(2, '0')}:00 风光 ${x.ren.toFixed(1)} kW`))}
      ${mkRow('储能充放', (x) => cell(Math.abs(x.bat) / maxBat, x.bat >= 0 ? P.bess : P.ok, `${String(x.h).padStart(2, '0')}:00 储能 ${x.bat >= 0 ? '放+' : '充'}${x.bat.toFixed(1)} kW`))}
      ${mkRow('制氢/氢电', (x) => cell(Math.abs(x.h2Net) / maxH2, x.h2Net >= 0 ? P.fc : P.ely, `${String(x.h).padStart(2, '0')}:00 ${x.h2Net >= 0 ? '氢电+' : '制氢'}${Math.abs(x.h2Net).toFixed(1)} kW`))}
      ${mkRow('柴发介入', (x) => cell(x.dg / maxDg, P.diesel, `${String(x.h).padStart(2, '0')}:00 柴发 ${x.dg.toFixed(1)} kW`))}
    </div>${axis}`;
  }

  function updateTierEvalLink(elId, modKey) {
    const el = document.getElementById(elId);
    if (!el) return;
    const ev = st.snapshot?.evaluations?.[modKey];
    const baseLbl = t('act.eval_cmp');
    if (!ev || !ev.valid_count) {
      el.textContent = `${baseLbl} 0/${ev?.total_count ?? 0}`;
      el.title = baseLbl;
      return;
    }
    const savePct = Number(ev.max_diesel_saving_pct || 0);
    const tail = savePct > 0.05 ? `-${savePct.toFixed(1)}%` : `${Number(ev.best_diesel_liters || 0).toFixed(0)}L`;
    el.textContent = `${baseLbl} ${ev.valid_count}/${ev.total_count} · ${tail}`;
    el.title = `${ev.best_diesel_mode_name || ''} | ${Number(ev.best_diesel_liters || 0).toFixed(1)}L | 相对基准节油 ${Number(ev.max_diesel_saving_liters || 0).toFixed(1)}L (${savePct.toFixed(1)}%) | 最高消纳 ${Number(ev.best_renewable_util_pct || 0).toFixed(1)}%`;
  }

  function renderWeeklyView() {
    updateTierEvalLink('wk-cmp-link', 'weekly');
    const plan = st.snapshot?.plans?.weekly, weather = st.snapshot?.weather?.weekly;
    const rows = plan?.dispatch || [], P = pal(), C = window.ScheduleCharts;
    $('#wk-meta').textContent = plan ? `${plan.plan_id} · ${rows.length}×${plan.interval_minutes}m` : '—';

    const maxWs = weather?.wind_speed_ms?.length ? Math.max(...weather.wind_speed_ms) : null;
    const minTemp = weather?.temperature_c?.length ? Math.min(...weather.temperature_c) : null;
    const katHours = weather?.regimes ? weather.regimes.filter((r) => r === 'katabatic_wind').length : null;
    const blizHours = weather?.regimes ? weather.regimes.filter((r) => r === 'blizzard').length : null;
    const wkReg = blizHours ? 'blizzard' : (katHours ? 'katabatic_wind' : (weather ? 'polar_day' : null));
    const em = plan?.energy_metrics;
    const totalLoad = em ? (em.total_load_kwh > 0 ? em.total_load_kwh : (em.total_demand_kwh + em.total_flexible_load_kwh)) : null;

    renderTierFocusBar('wk-kpi-slots', 'wk-regime-pill', wkReg, [
      ['7日总负荷', totalLoad !== null ? totalLoad.toFixed(0) : '—', 'kWh', 'is-accent'],
      ['新能源电量', em ? em.total_renewable_used_kwh.toFixed(0) : '—', 'kWh', 'is-ok'],
      ['新能源弃电', em ? em.total_renewable_curtailed_kwh.toFixed(1) : '—', 'kWh', em && em.total_renewable_curtailed_kwh > 1 ? 'is-warn' : 'is-ok'],
      ['柴油消耗', plan ? plan.fuel_summary.total_liters.toFixed(1) : '—', 'L', plan && plan.fuel_summary.total_liters > 0.1 ? 'is-danger' : 'is-ok'],
      ['周运行成本', em ? `¥${Number(em.operating_cost_cny || 0).toFixed(0)}` : '—', '', 'is-accent'],
      ['峰值风 / 低温', maxWs !== null ? `${maxWs.toFixed(1)} / ${fmtNum(minTemp, 0)}°` : '—', 'm/s', minTemp !== null && minTemp <= -15.5 ? 'is-danger' : ''],
    ]);

    const secPill = $('#wk-sec-pill');
    if (secPill) {
      if (plan?.security_report) {
        const ok = plan.security_report.passed;
        secPill.textContent = ok ? t('sec.pass') : t('sec.warn');
        secPill.className = `pill ${ok ? 'pill-ok' : 'pill-danger'}`;
      } else {
        secPill.textContent = '—';
        secPill.className = 'pill pill-info';
      }
    }

    const h2Cap = Number(st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);
    if (rows.length && em) {
      const s = C.rowsMetrics(rows);
      const dm = [0, 24, 48, 72, 96, 120, 144].map((idx, i) => ({ idx, label: `D${i + 1}`, color: P.axis }));
      const bands = (weather?.windows || []).map((b) => ({
        ...b,
        color: b.kind === 'blizzard' ? P.diesel : P.wind,
        label: b.kind === 'blizzard' ? t('regime.blizzard') : t('regime.katabatic'),
      }));
      if (st.wkTopTab === 'balance') {
        C.drawCoupledCorridor($('#cv-wk-balance'), {
          leftUnit: 'kW', rightUnit: weather?.wind_speed_ms ? 'm/s' : '', labels: s.labels, bands, vMarks: dm, emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.load'), values: s.load, color: P.load, width: 1.9, unit: 'kW' },
            { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.7, unit: 'kW' },
            { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 1.5, unit: 'kW' },
            { label: t('s.fc'), values: s.fc, color: P.fc, area: true, width: 1.6, unit: 'kW' },
            { label: t('s.ely'), values: s.ely, color: P.ely, width: 1.4, unit: 'kW' },
            { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.9, unit: 'kW' },
          ],
          rightSeries: weather?.wind_speed_ms ? [{ label: t('meteo.ws'), values: weather.wind_speed_ms, color: P.warn, width: 1.8, unit: 'm/s' }] : [],
        });
      } else {
        C.drawCoupledCorridor($('#cv-wk-h2soc'), {
          leftUnit: 'kg / %', rightUnit: weather?.temperature_c ? '°C' : '', labels: s.labels, bands, vMarks: dm, emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.h2'), values: s.h2, color: P.fc, width: 2.2, area: true, unit: 'kg' },
            { label: t('s.soc'), values: s.soc, color: P.bess, width: 1.8, area: true, unit: '%' },
          ],
          rightSeries: weather?.temperature_c ? [{ label: t('meteo.temp'), values: weather.temperature_c, color: P.wind, width: 1.7, unit: '°C' }] : [],
        });
      }

      const dt = (plan.interval_minutes || 60) / 60;
      let wE = 0, pE = 0;
      rows.forEach((r) => { wE += Number(r.renewables?.wind || 0) * dt; pE += Number(r.renewables?.pv || 0) * dt; });
      const mixItems = [
        { label: t('s.wind'), value: wE, color: P.wind },
        { label: t('s.pv'), value: pE, color: P.pv },
        { label: t('s.fc'), value: em.fuel_cell_generation_kwh, color: P.fc },
        { label: t('s.diesel'), value: em.diesel_generation_kwh, color: P.diesel },
      ];
      window.ScheduleTheme?.renderMixDonut($('#svg-wk-mix'), mixItems, { centerText: `${em.renewable_penetration_pct.toFixed(0)}%`, centerSub: 'REN' });
      window.ScheduleTheme?.renderArcGauge($('#svg-wk-pen'), em.renewable_penetration_pct, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-wk-util'), em.renewable_utilization_pct, { max: 100, unit: '%', label: t('kpi.util'), color: P.ok });

      const endH2 = s.h2.length ? s.h2[s.h2.length - 1] : null;
      const endSoc = s.soc.length ? s.soc[s.soc.length - 1] : null;
      renderEnergyTanks('wk-tanks', {
        h2Kg: endH2, h2Cap,
        h2Range: s.h2.length ? `谷${Math.min(...s.h2).toFixed(0)} · 峰${Math.max(...s.h2).toFixed(0)}kg` : '—',
        socPct: endSoc,
        socRange: s.soc.length ? `谷${Math.min(...s.soc).toFixed(0)} · 峰${Math.max(...s.soc).toFixed(0)}%` : '—',
      });
    } else {
      window.ScheduleTheme?.renderMixDonut($('#svg-wk-mix'), [], { centerText: '—', centerSub: 'REN' });
      window.ScheduleTheme?.renderArcGauge($('#svg-wk-pen'), 0, { label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-wk-util'), 0, { label: t('kpi.util'), color: P.ok });
      renderEnergyTanks('wk-tanks', { h2Kg: null, h2Cap, h2Range: '—', socPct: null, socRange: '—' });
      C.drawCoupledCorridor($('#cv-wk-balance'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
      C.drawCoupledCorridor($('#cv-wk-h2soc'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
    }

    if (st.wkCalView === 'cards') {
      renderWeeklyDayCalendar('wk-day-calendar', plan, weather);
    } else {
      C.drawDailyBars($('#cv-wk-bars'), plan, { ren: `${t('s.wind')}+${t('s.pv')}`, h2: 'H2 (kg)', dg: t('s.fuel'), empty: t('s.empty') });
    }
    C.drawWeeklyGantt($('#cv-wk-gantt'), plan, t('s.empty'));
  }

  function renderDailyView() {
    updateTierEvalLink('dy-cmp-link', 'daily');
    const plan = st.snapshot?.plans?.daily, weather = st.snapshot?.weather?.daily;
    const rows = plan?.dispatch || [], P = pal(), C = window.ScheduleCharts;
    $('#dy-meta').textContent = plan ? `${plan.plan_id}${plan.parent_plan_id ? ` ← ${plan.parent_plan_id}` : ''}` : '—';

    const avgWs = weather?.wind_speed_ms?.length ? weather.wind_speed_ms.reduce((a, b) => a + b, 0) / weather.wind_speed_ms.length : null;
    const minT = weather?.temperature_c?.length ? Math.min(...weather.temperature_c) : null;
    const hasBliz = (weather?.regimes || []).includes('blizzard');
    const hasKat = (weather?.regimes || []).includes('katabatic_wind');
    const dyReg = hasBliz ? 'blizzard' : (hasKat ? 'katabatic_wind' : (weather ? 'polar_day' : null));
    const em = plan?.energy_metrics;
    const totalLoad = em ? (em.total_load_kwh > 0 ? em.total_load_kwh : (em.total_demand_kwh + em.total_flexible_load_kwh)) : null;

    renderTierFocusBar('dy-kpi-slots', 'dy-regime-pill', dyReg, [
      ['24h 总负荷', totalLoad !== null ? totalLoad.toFixed(0) : '—', 'kWh', 'is-accent'],
      ['新能源电量', em ? em.total_renewable_used_kwh.toFixed(0) : '—', 'kWh', 'is-ok'],
      ['柴发电量', em ? em.diesel_generation_kwh.toFixed(0) : '—', 'kWh', em && em.diesel_generation_kwh > 0.1 ? 'is-danger' : 'is-ok'],
      ['柴油消耗', plan ? plan.fuel_summary.total_liters.toFixed(1) : '—', 'L', plan && plan.fuel_summary.total_liters > 0.1 ? 'is-danger' : 'is-ok'],
      ['新能源弃电', em ? em.total_renewable_curtailed_kwh.toFixed(1) : '—', 'kWh', em && em.total_renewable_curtailed_kwh > 1 ? 'is-warn' : 'is-ok'],
      ['日运行成本', em ? `¥${Number(em.operating_cost_cny || 0).toFixed(0)}` : '—', '', 'is-accent'],
    ]);

    const secPill = $('#dy-sec-pill');
    if (secPill) {
      if (plan?.security_report) {
        const ok = plan.security_report.passed;
        secPill.textContent = ok ? t('sec.pass') : t('sec.warn');
        secPill.className = `pill ${ok ? 'pill-ok' : 'pill-danger'}`;
      } else {
        secPill.textContent = '—';
        secPill.className = 'pill pill-info';
      }
    }

    if (rows.length && em) {
      const s = C.rowsMetrics(rows);
      const bands = (weather?.windows || []).map((b) => ({
        ...b,
        color: b.kind === 'blizzard' ? P.diesel : P.wind,
        label: b.kind === 'blizzard' ? t('regime.blizzard') : t('regime.katabatic'),
      }));
      if (st.dyTopTab === 'balance') {
        C.drawCoupledCorridor($('#cv-dy-balance'), {
          leftUnit: 'kW', rightUnit: weather?.wind_speed_ms ? 'm/s' : '', labels: s.labels, bands, emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.load'), values: s.load, color: P.load, width: 2, unit: 'kW' },
            { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.7, unit: 'kW' },
            { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 1.6, unit: 'kW' },
            { label: t('s.fc'), values: s.fc, color: P.fc, area: true, width: 1.5, unit: 'kW' },
            { label: t('s.ely'), values: s.ely, color: P.ely, width: 1.4, unit: 'kW' },
            { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.9, unit: 'kW' },
          ],
          rightSeries: weather?.wind_speed_ms ? [{ label: t('meteo.ws'), values: weather.wind_speed_ms, color: P.warn, width: 1.8, unit: 'm/s' }] : [],
        });
      } else {
        C.drawCoupledCorridor($('#cv-dy-loads'), {
          leftUnit: 'kW', rightUnit: weather?.temperature_c ? '°C' : '', labels: s.labels, bands, emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.load'), values: s.load, color: P.load, width: 1.9, unit: 'kW' },
            { label: t('s.base_load'), values: s.baseLoad, color: P.wind, area: true, width: 1.5, unit: 'kW' },
            { label: t('s.flex_heat'), values: s.flexHeat, color: P.warn, area: true, width: 1.7, unit: 'kW' },
            { label: t('s.flex_lab'), values: s.flexLab, color: P.fc, width: 1.5, unit: 'kW' },
          ],
          rightSeries: weather?.temperature_c ? [{ label: t('meteo.temp'), values: weather.temperature_c, color: P.bess, width: 1.8, unit: '°C' }] : [],
        });
      }

      window.ScheduleTheme?.renderArcGauge($('#svg-dy-pen'), em.renewable_penetration_pct, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-dy-util'), em.renewable_utilization_pct, { max: 100, unit: '%', label: t('kpi.util'), color: P.ok });
      window.ScheduleTheme?.renderArcGauge($('#svg-dy-zero'), em.zero_diesel_ratio_pct, { max: 100, unit: '%', label: t('kpi.zero'), color: P.fc });

      const last = rows[rows.length - 1], h2Cap = Number(st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);
      const h2Last = Object.values(last.hydrogen || {})[0];
      const batLast = Object.values(last.batteries || {})[0];
      const endH2 = h2Last && hasNum(h2Last.level_kg) ? Number(h2Last.level_kg) : null;
      const endSoc = batLast && hasNum(batLast.soc_pct) ? Number(batLast.soc_pct) : null;
      $('#dy-guide-bars').innerHTML = `
        <div class="bar-row"><span>${t('s.h2')}</span><div class="bar-track"><div class="bar-fill" style="width:${endH2 !== null && h2Cap > 0 ? Math.min(100, (100 * endH2) / h2Cap).toFixed(1) : 0}%;background:${P.fc}"></div></div><strong>${endH2 !== null ? `${endH2.toFixed(1)} kg` : '—'}</strong></div>
        <div class="bar-row"><span>${t('s.soc')}</span><div class="bar-track"><div class="bar-fill" style="width:${endSoc !== null ? endSoc.toFixed(1) : 0}%;background:${P.bess}"></div></div><strong>${endSoc !== null ? `${endSoc.toFixed(1)} %` : '—'}</strong></div>`;
      C.drawLine($('#cv-dy-fuel'), { unit: 'L', labels: s.labels, series: [{ key: 'fuel', label: t('s.fuel'), values: plan.fuel_summary?.interval_liters || [], color: P.diesel, area: true }, { key: 'cum', label: t('s.cum_fuel'), values: plan.fuel_summary?.cumulative_liters || [], color: P.warn, dashed: true }] });
      C.drawLine($('#cv-dy-reserve'), { unit: 'kW', labels: s.labels, series: [{ key: 'avail', label: t('s.res_avail'), values: s.resAvail, color: P.ok, area: true, width: 2 }, { key: 'req', label: t('s.res_req'), values: s.resReq, color: P.diesel, dashed: true, width: 1.8 }] });
      renderDailyHeatmap('dy-heatmap', rows);
    } else {
      window.ScheduleTheme?.renderArcGauge($('#svg-dy-pen'), 0, { label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-dy-util'), 0, { label: t('kpi.util'), color: P.ok });
      window.ScheduleTheme?.renderArcGauge($('#svg-dy-zero'), 0, { label: t('kpi.zero'), color: P.fc });
      $('#dy-guide-bars').innerHTML = '';
      renderDailyHeatmap('dy-heatmap', []);
      C.drawCoupledCorridor($('#cv-dy-balance'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
      C.drawCoupledCorridor($('#cv-dy-loads'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
      ['#cv-dy-fuel', '#cv-dy-reserve'].forEach((id) => C.drawLine($(id), { series: [], emptyText: t('s.empty') }));
    }
  }

  function renderIntradayView() {
    updateTierEvalLink('id-cmp-link', 'intraday');
    const hourly = st.snapshot?.plans?.hourly, weather = st.snapshot?.weather?.hourly;
    const sim = st.rollingSim, P = pal(), C = window.ScheduleCharts;
    let rows = [], splitIdx = 0, hlIdx = 0;
    if (sim?.executed_trajectory?.length) {
      rows = [...sim.executed_trajectory, ...(hourly?.dispatch || []).slice(1)];
      splitIdx = sim.executed_trajectory.length - 1;
      hlIdx = splitIdx;
      $('#id-meta').textContent = `${sim.simulation_id} · ${sim.rolling_steps} steps`;
    } else if (hourly?.dispatch?.length) {
      rows = hourly.dispatch;
      $('#id-meta').textContent = `${hourly.plan_id} · Exec 1/16`;
    } else $('#id-meta').textContent = '—';

    const curWs = hasNum(weather?.wind_speed_ms?.[0]) ? Number(weather.wind_speed_ms[0]) : null;
    const curTemp = hasNum(weather?.temperature_c?.[0]) ? Number(weather.temperature_c[0]) : null;
    const windDelta = Number($('#id-wind-delta')?.value || 0) * 100;
    const resSlack = hourly?.security_report ? Number(hourly.security_report.min_reserve_slack_kw || 0) : null;
    const gfRatio = hourly?.security_report && hasNum(hourly.security_report.min_grid_forming_ratio)
      ? Number(hourly.security_report.min_grid_forming_ratio) * 100 : null;
    const idReg = weather?.regimes?.[0] || null;
    const t0 = rows[hlIdx] || rows[0];
    const t0Load = t0 ? Number(t0.demand_kw || 0) + Object.values(t0.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0) : null;
    const em = hourly?.energy_metrics;

    renderTierFocusBar('id-kpi-slots', 'id-regime-pill', windDelta <= -15 ? 'blizzard' : idReg, [
      ['T0 瞬时负荷', t0Load !== null ? t0Load.toFixed(1) : '—', 'kW', 'is-accent'],
      ['超短期风速', fmtNum(curWs, 1), 'm/s', 'is-accent'],
      ['扰动注入', `${windDelta >= 0 ? '+' : ''}${windDelta.toFixed(0)}%`, 'Wind', windDelta < 0 ? 'is-danger' : 'is-ok'],
      ['旋转备用余量', resSlack !== null ? `${resSlack >= 0 ? '+' : ''}${resSlack.toFixed(0)}` : '—', 'kW', resSlack !== null && resSlack < 0 ? 'is-danger' : 'is-ok'],
      ['窗口柴油', hourly ? hourly.fuel_summary.total_liters.toFixed(2) : '—', 'L', hourly && hourly.fuel_summary.total_liters > 0.05 ? 'is-danger' : 'is-ok'],
      ['当前气温', fmtNum(curTemp, 1), '°C', curTemp !== null && curTemp <= -15.5 ? 'is-danger' : 'is-warn'],
    ]);

    const secPill = $('#id-sec-pill');
    if (secPill) {
      if (hourly?.security_report) {
        const ok = hourly.security_report.passed;
        secPill.textContent = ok ? t('sec.pass') : t('sec.warn');
        secPill.className = `pill ${ok ? 'pill-ok' : 'pill-danger'}`;
      } else {
        secPill.textContent = '—';
        secPill.className = 'pill pill-info';
      }
    }
    const t0LoadEl = $('#id-t0-load');
    if (t0LoadEl) t0LoadEl.textContent = t0Load !== null ? `T0 负荷 ${t0Load.toFixed(1)} kW` : '—';

    const h2Cap = Number(st.snapshot?.case?.hydrogen_systems?.[0]?.tank?.capacity_kg || 0);
    if (rows.length) {
      const s = C.rowsMetrics(rows);
      const wsAligned = weather?.wind_speed_ms?.length
        ? rows.map((_, i) => weather.wind_speed_ms[Math.min(i, weather.wind_speed_ms.length - 1)])
        : null;
      if (st.idTopTab === 'stitch') {
        C.drawCoupledCorridor($('#cv-id-stitch'), {
          leftUnit: 'kW', rightUnit: wsAligned ? 'm/s' : '', labels: s.labels, highlightIdx: hlIdx, emptyText: t('s.empty'),
          leftSeries: [
            { label: t('s.load'), values: s.load, color: P.load, width: 2, unit: 'kW' },
            { label: t('s.wind'), values: s.wind, color: P.wind, area: true, width: 1.7, unit: 'kW' },
            { label: t('s.pv'), values: s.pv, color: P.pv, area: true, width: 1.5, unit: 'kW' },
            { label: t('s.fc'), values: s.fc, color: P.fc, area: true, width: 1.6, unit: 'kW' },
            { label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.9, unit: 'kW' },
          ],
          rightSeries: wsAligned ? [{ label: t('meteo.ws'), values: wsAligned, color: P.warn, width: 1.8, unit: 'm/s' }] : [],
        });
      } else {
        C.drawLine($('#cv-id-h2soc'), { unit: '% / kg', labels: s.labels, splitIdx, highlightIdx: hlIdx, series: [{ key: 'soc', label: t('s.soc'), values: s.soc, color: P.bess, area: true, width: 2 }, { key: 'h2', label: t('s.h2'), values: s.h2, color: P.fc, area: true, width: 2 }] });
      }
      C.drawLine($('#cv-id-contrib'), { unit: 'kW', labels: s.labels, zeroBase: false, highlightIdx: hlIdx, series: [{ key: 'bess', label: t('s.bess'), values: s.batNet, color: P.bess, area: true, width: 2 }, { key: 'fc', label: t('s.fc'), values: s.fc, color: P.fc, width: 1.8 }, { key: 'ely', label: t('s.ely'), values: s.ely.map((v) => -v), color: P.ely, dashed: true }, { key: 'dg', label: t('s.diesel'), values: s.diesel, color: P.diesel, width: 1.8 }] });

      const cmds = [];
      Object.entries(t0.renewables || {}).forEach(([id, v]) => cmds.push([id.toUpperCase(), 'MPPT', Number(v), `${Number(v).toFixed(1)} kW`, P.wind]));
      Object.entries(t0.batteries || {}).forEach(([id, b]) => { const n = Number(b.discharge_kw || 0) - Number(b.charge_kw || 0); cmds.push([id, n >= 0 ? 'DISCHARGE' : 'CHARGE', Math.abs(n), `${n >= 0 ? '+' : ''}${n.toFixed(1)} kW`, P.bess]); });
      Object.entries(t0.hydrogen || {}).forEach(([id, h]) => { cmds.push([`${id} ELY`, h.electrolyzer_on ? 'ON' : 'OFF', Number(h.electrolyzer_kw || 0), `${Number(h.electrolyzer_kw || 0).toFixed(1)} kW`, P.ely]); cmds.push([`${id} FC`, h.fuel_cell_on ? 'ON' : 'OFF', Number(h.fuel_cell_kw || 0), `${Number(h.fuel_cell_kw || 0).toFixed(1)} kW`, P.fc]); });
      Object.entries(t0.generators || {}).forEach(([id, g]) => cmds.push([id.toUpperCase(), g.on ? 'ON' : 'OFF', Number(g.power_kw || 0), `${Number(g.power_kw || 0).toFixed(1)} kW`, P.diesel]));
      Object.entries(t0.flexible_loads || {}).forEach(([id, v]) => cmds.push([id, 'FLEX', Number(v), `${Number(v).toFixed(1)} kW`, P.warn]));
      const maxCmd = Math.max(1, ...cmds.map((x) => x[2]));
      $('#id-cmd-tbody').innerHTML = cmds.map(([d, sT, mag, txt, col]) => {
        const pct = Math.min(100, (100 * mag) / maxCmd);
        return `<tr>
          <td>${d}</td>
          <td><span class="pill ${sT === 'OFF' ? 'pill-info' : sT === 'ON' ? 'pill-warn' : 'pill-ok'}">${sT}</span></td>
          <td class="num"><div class="cmd-val-cell"><div class="cmd-bar-wrap"><div class="cmd-bar-fill" style="width:${pct.toFixed(0)}%;background:${col}"></div></div><span>${txt}</span></div></td>
        </tr>`;
      }).join('');

      window.ScheduleTheme?.renderArcGauge($('#svg-id-pen'), em?.renewable_penetration_pct ?? 0, { max: 100, unit: '%', label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-id-gf'), gfRatio ?? 0, { max: 100, unit: '%', label: '构网', color: P.bess });
      const resPct = s.resReq[hlIdx] > 0 ? Math.min(100, (100 * (s.resAvail[hlIdx] || 0)) / s.resReq[hlIdx]) : 100;
      window.ScheduleTheme?.renderArcGauge($('#svg-id-res'), resPct, { max: 100, unit: '%', label: '备用覆盖', color: P.ok });
      renderEnergyTanks('id-tanks', {
        h2Kg: s.h2.length ? s.h2[hlIdx] : null, h2Cap,
        h2Range: s.h2.length ? `窗口末 ${s.h2[s.h2.length - 1].toFixed(1)}kg` : '—',
        socPct: s.soc.length ? s.soc[hlIdx] : null,
        socRange: s.soc.length ? `窗口末 ${s.soc[s.soc.length - 1].toFixed(1)}%` : '—',
      });
    } else {
      $('#id-cmd-tbody').innerHTML = '<tr><td colspan="3">—</td></tr>';
      window.ScheduleTheme?.renderArcGauge($('#svg-id-pen'), 0, { label: t('kpi.pen'), color: P.wind });
      window.ScheduleTheme?.renderArcGauge($('#svg-id-gf'), 0, { label: '构网', color: P.bess });
      window.ScheduleTheme?.renderArcGauge($('#svg-id-res'), 0, { label: '备用覆盖', color: P.ok });
      renderEnergyTanks('id-tanks', { h2Kg: null, h2Cap, h2Range: '—', socPct: null, socRange: '—' });
      C.drawCoupledCorridor($('#cv-id-stitch'), { leftSeries: [], rightSeries: [], emptyText: t('s.empty') });
      ['#cv-id-h2soc', '#cv-id-contrib'].forEach((id) => C.drawLine($(id), { series: [], emptyText: t('s.empty') }));
    }
  }

  function renderActiveView() {
    renderSidebarHealth();
    if (st.view === 'home') renderHomeView();
    else if (st.view === 'system') renderSystemView();
    else if (st.view === 'weekly') renderWeeklyView();
    else if (st.view === 'daily') renderDailyView();
    else if (st.view === 'intraday') renderIntradayView();
  }

  function applyI18n() {
    document.documentElement.lang = st.lang;
    $$('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    window.ScheduleTheme?.updatePolarBadge($('#polar-badge'), st.lang);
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
  function applyHomeTab(nextTab) {
    st.homeTab = ['corridor', 'topology', 'eval'].includes(nextTab) ? nextTab : 'corridor';
    $$('#home-tab-bar .home-tab').forEach((b) => {
      const act = b.dataset.htab === st.homeTab;
      b.classList.toggle('active', act);
      b.setAttribute('aria-selected', act ? 'true' : 'false');
    });
    if ($('#home-pane-corridor')) $('#home-pane-corridor').hidden = st.homeTab !== 'corridor';
    if ($('#home-pane-topology')) $('#home-pane-topology').hidden = st.homeTab !== 'topology';
    if ($('#home-pane-eval')) $('#home-pane-eval').hidden = st.homeTab !== 'eval';
    if ($('#home-corridor-tools')) $('#home-corridor-tools').hidden = st.homeTab !== 'corridor';
    if ($('#home-topology-tools')) $('#home-topology-tools').hidden = st.homeTab !== 'topology';
    if ($('#home-eval-tools')) $('#home-eval-tools').hidden = st.homeTab !== 'eval';
    requestAnimationFrame(() => renderHomeView());
  }
  $$('#home-tab-bar .home-tab').forEach((b) => {
    b.onclick = () => applyHomeTab(b.dataset.htab);
  });
  $$('#home-focus-seg .seg').forEach((b) => {
    b.onclick = () => {
      st.homeFocus = b.dataset.hfocus || 'all';
      $$('#home-focus-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
      renderHomeView();
    };
  });

  // 整站左上「三层汇总 / 多模式评价」切换
  $$('#sys-tier-seg .seg').forEach((b) => {
    b.onclick = () => {
      st.sysTierTab = b.dataset.sttab || 'tier';
      $$('#sys-tier-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
      if ($('#sys-tier-wrap')) $('#sys-tier-wrap').hidden = st.sysTierTab !== 'tier';
      if ($('#sys-eval-wrap')) $('#sys-eval-wrap').hidden = st.sysTierTab !== 'eval';
    };
  });

  // 周前 / 日前 / 日内大屏内部分页切换
  $$('#wk-top-tabs .panel-tab').forEach((b) => {
    b.onclick = () => {
      st.wkTopTab = b.dataset.wktab || 'balance';
      $$('#wk-top-tabs .panel-tab').forEach((x) => x.classList.toggle('active', x === b));
      if ($('#wk-pane-balance')) $('#wk-pane-balance').hidden = st.wkTopTab !== 'balance';
      if ($('#wk-pane-h2soc')) $('#wk-pane-h2soc').hidden = st.wkTopTab !== 'h2soc';
      requestAnimationFrame(() => renderWeeklyView());
    };
  });
  $$('#wk-cal-seg .seg').forEach((b) => {
    b.onclick = () => {
      st.wkCalView = b.dataset.wkcal || 'cards';
      $$('#wk-cal-seg .seg').forEach((x) => x.classList.toggle('active', x === b));
      if ($('#wk-day-calendar')) $('#wk-day-calendar').hidden = st.wkCalView !== 'cards';
      if ($('#wk-bars-wrap')) $('#wk-bars-wrap').hidden = st.wkCalView !== 'bars';
      requestAnimationFrame(() => renderWeeklyView());
    };
  });
  $$('#dy-top-tabs .panel-tab').forEach((b) => {
    b.onclick = () => {
      st.dyTopTab = b.dataset.dytab || 'balance';
      $$('#dy-top-tabs .panel-tab').forEach((x) => x.classList.toggle('active', x === b));
      if ($('#dy-pane-balance')) $('#dy-pane-balance').hidden = st.dyTopTab !== 'balance';
      if ($('#dy-pane-loads')) $('#dy-pane-loads').hidden = st.dyTopTab !== 'loads';
      requestAnimationFrame(() => renderDailyView());
    };
  });
  $$('#id-top-tabs .panel-tab').forEach((b) => {
    b.onclick = () => {
      st.idTopTab = b.dataset.idtab || 'stitch';
      $$('#id-top-tabs .panel-tab').forEach((x) => x.classList.toggle('active', x === b));
      if ($('#id-pane-stitch')) $('#id-pane-stitch').hidden = st.idTopTab !== 'stitch';
      if ($('#id-pane-h2soc')) $('#id-pane-h2soc').hidden = st.idTopTab !== 'h2soc';
      requestAnimationFrame(() => renderIntradayView());
    };
  });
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

  $('#btn-refresh').onclick = () => {
    if (st.view === 'module') $('#module-frame')?.contentWindow?.postMessage({ type: 'schedule:refresh' }, '*');
    loadSnapshot().then(() => toast(t('toast.done', { name: t('act.refresh') }), 'ok')).catch((e) => toast(e.message, 'danger'));
  };

  $('#btn-cascade').onclick = () => withBusyBtn($('#btn-cascade'), async () => {
    try {
      toast(t('toast.solving', { name: t('act.cascade') }));
      await api('/api/cascade/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      st.rollingSim = null;
      await loadSnapshot();
      toast(t('toast.done', { name: t('act.cascade') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  });

  $('#wk-solve-btn').onclick = () => withBusyBtn($('#wk-solve-btn'), async () => {
    try {
      toast(t('toast.solving', { name: t('tier.weekly') }));
      await api('/api/weekly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody()) });
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.weekly') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  });

  $('#dy-solve-btn').onclick = () => withBusyBtn($('#dy-solve-btn'), async () => {
    try {
      toast(t('toast.solving', { name: t('tier.daily') }));
      await api('/api/daily-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ day_index: Number($('#dy-day-sel').value) || 0 })) });
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.daily') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  });

  $('#id-step-btn').onclick = () => withBusyBtn($('#id-step-btn'), async () => {
    try {
      toast(t('toast.solving', { name: t('tier.hourly') }));
      await api('/api/hourly-plan/solve', { method: 'POST', body: JSON.stringify(solverBody({ use_runtime_state: true })) });
      st.rollingSim = null;
      await loadSnapshot();
      toast(t('toast.done', { name: t('tier.hourly') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  });

  $('#id-sim-btn').onclick = () => withBusyBtn($('#id-sim-btn'), async () => {
    try {
      toast(t('toast.solving', { name: t('act.sim_rolling') }));
      st.rollingSim = await api('/api/intraday-plan/simulate', {
        method: 'POST',
        body: JSON.stringify(solverBody({ rolling_steps: Number($('#id-roll-steps').value) || 8, wind_perturbation_pct: Number($('#id-wind-delta').value) || 0 })),
      });
      await loadSnapshot();
      toast(t('toast.done', { name: t('act.sim_rolling') }), 'ok');
    } catch (e) { toast(e.message, 'danger'); }
  });

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stopPlayback();
  });

  // 全局资产/安全/控制已拆分下沉至周前、日前、日内独立子页面

  $('#btn-full').onclick = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.().catch(() => {});
  };
  document.addEventListener('fullscreenchange', () => {
    $('#btn-full').textContent = document.fullscreenElement ? t('act.exit_full') : t('act.fullscreen');
    requestAnimationFrame(() => {
      renderActiveView();
      syncNavIndicator(false);
    });
  });

  // 拦截门户内所有指向模块子页的链接：保留原始星舰顶栏与左栏目录树，原位切换内嵌工作区
  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest?.('a[href]');
    if (!a) return;
    const href = a.getAttribute('href') || '';
    const m = /^\/(weekly|daily|intraday)\/(input|security|run|output|logs)(?:\?(.*))?$/.exec(href);
    if (!m) return;
    e.preventDefault();
    openModuleSubpage(m[1], m[2] === 'security' ? 'run' : m[2], true, m[3] || '');
  });

  // 监听内嵌子页/配置台导航变化与数据落库通知，实时同步左栏高亮与健康指标
  window.addEventListener('message', (ev) => {
    const msg = ev.data;
    if (!msg || typeof msg !== 'object') return;
    if (msg.type === 'schedule:subpage' && msg.module && msg.subpage && st.view === 'module') {
      st.modRoute = { module: msg.module, subpage: msg.subpage };
      highlightModuleTree(msg.module, msg.subpage);
      window.history.replaceState(null, '', `/#mod:${msg.module}/${msg.subpage}`);
    } else if (msg.type === 'schedule:navigate') {
      if (msg.view && VALID_VIEWS.includes(msg.view) && msg.view !== 'module') {
        switchView(msg.view, true);
      } else if (msg.module && msg.subpage) {
        openModuleSubpage(msg.module, msg.subpage, true, msg.query || '');
      }
    } else if (msg.type === 'schedule:data-changed') {
      loadSnapshot().catch(() => {});
    }
  });

  // 数字快捷键 1..5 切换视图，Space 播放/暂停能量流
  document.addEventListener('keydown', (e) => {
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.getElementById('schedule-cmd-palette')?.open) return;
    const idx = Number(e.key) - 1;
    const keyViews = ['home', 'system', 'weekly', 'daily', 'intraday'];
    if (idx >= 0 && idx < keyViews.length) switchView(keyViews[idx]);
    else if (e.key === ' ' && (st.view === 'home' || st.view === 'system')) {
      e.preventDefault();
      $('#home-play-btn')?.click();
    }
  });

  window.ScheduleTheme?.mountThemeSwatchButton($('#btn-theme-swatch'), (nextLang) => {
    st.lang = nextLang;
    applyI18n();
    $('#module-frame')?.contentWindow?.postMessage({ type: 'schedule:lang', lang: st.lang }, '*');
    window.dispatchEvent(new CustomEvent('schedule:langchange', { detail: { lang: st.lang } }));
  });

  // 暴露给 AI 助手弹窗的门户上下文与安全导航桥接
  window.SchedulePortalBridge = {
    getContext() {
      return {
        view: st.view,
        module: st.modRoute?.module || null,
        subpage: st.modRoute?.subpage || null,
        solver: $('#global-solver')?.value || 'highs',
        lang: st.lang,
      };
    },
    navigate(rawTarget) {
      const target = String(rawTarget || '').trim().replace(/^\/+/, '');
      if (!target || target === 'refresh') {
        loadSnapshot().catch(() => {});
        return;
      }
      if (VALID_VIEWS.includes(target) && target !== 'module') {
        switchView(target, true);
        return;
      }
      const m = /^(weekly|daily|intraday)\/(input|security|run|output|logs)(?:\?(.*))?$/.exec(target);
      if (m) {
        openModuleSubpage(m[1], m[2] === 'security' ? 'run' : m[2], true, m[3] || '');
      }
    },
  };

  const palette = window.ScheduleTheme?.createCommandPalette(() => [
    { group: 'AI', title: st.lang === 'en-US' ? 'AI Dispatch Copilot' : st.lang === 'ru-RU' ? 'ИИ-помощник' : 'AI 调度助手 (DeepSeek + Harness)', sub: 'Alt+A', action: () => window.ScheduleAIAssistant?.toggle() },
    ...['home', 'system', 'weekly', 'daily', 'intraday'].map((v, i) => ({ group: st.lang === 'en-US' ? 'View' : st.lang === 'ru-RU' ? 'Экран' : '视图', title: t(`nav.${v}`), sub: String(i + 1), action: () => switchView(v) })),
    { group: st.lang === 'en-US' ? 'Docs' : st.lang === 'ru-RU' ? 'Док.' : '文档', title: t('act.manual'), sub: '/manual', action: () => window.open('/manual', '_blank', 'noopener') },
    { group: st.lang === 'en-US' ? 'Docs' : st.lang === 'ru-RU' ? 'Док.' : '文档', title: '下载软件说明书 (HTML)', sub: '.html', action: () => (window.location.href = '/manual/download/html') },
    { group: st.lang === 'en-US' ? 'Docs' : st.lang === 'ru-RU' ? 'Док.' : '文档', title: '下载软件说明书 (PDF)', sub: '.pdf', action: () => (window.location.href = '/manual/download/pdf') },
    { group: st.lang === 'en-US' ? 'MILP' : st.lang === 'ru-RU' ? 'MILP' : '调度', title: t('act.cascade'), sub: 'MILP', action: () => $('#btn-cascade').click() },
    { group: st.lang === 'en-US' ? 'MILP' : st.lang === 'ru-RU' ? 'MILP' : '调度', title: t('act.sim_rolling'), sub: 'Closed-Loop', action: () => $('#id-sim-btn').click() },
  ]);
  $('#btn-cmd').onclick = () => palette?.open();

  window.addEventListener('schedule:themechange', (ev) => {
    requestAnimationFrame(() => renderActiveView());
    const themeId = ev?.detail?.id || document.documentElement.getAttribute('data-theme');
    $('#module-frame')?.contentWindow?.postMessage({ type: 'schedule:theme', theme: themeId }, '*');
  });
  window.addEventListener('resize', () => requestAnimationFrame(() => renderActiveView()));
  window.addEventListener('hashchange', () => {
    const h = window.location.hash.replace(/^#/, '');
    const modH = parseModuleHash(h);
    if (modH) { openModuleSubpage(modH.module, modH.subpage, false, modH.query); return; }
    if (VALID_VIEWS.includes(h) && h !== 'module' && h !== st.view) switchView(h, false);
  });
  setInterval(() => { $('#live-clock').textContent = new Date().toTimeString().slice(0, 8); }, 1000);

  initSidebar();
  initNavTree();
  window.ScheduleTheme?.initVerticalSplitters(() => renderActiveView());
  applyI18n();
  switchView(st.view, false);
  const bootSnapshot = () => loadSnapshot().catch((e) => {
    $('#conn-pill').textContent = t('status.offline');
    $('#conn-pill').className = 'pill pill-danger';
    toast(e.message, 'danger');
  });
  // 首屏若直接进入模块子页，让子页先独占首屏连接池，错峰加载门户大屏快照
  if (st.view === 'module') setTimeout(bootSnapshot, 600);
  else bootSnapshot();
})();
