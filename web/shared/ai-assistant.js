/* 南极秦岭站微电网调度平台 · DeepSeek + Agent Harness 全功能 AI 工作台弹窗
 * 特性：
 * 1. 窗口 8 向自由调尺寸 / 拖拽移动 / 最大化 / 右侧停靠 / 悬浮胶囊；
 * 2. 风格 100% 跟随主画面 14 套 data-theme 皮肤与中/英/俄三语（含结果页内嵌 HTML 主题注入）；
 * 3. 左侧历史指令栏：关键词筛选 + 状态过滤 + 单条删除 + 批量删除 + 清空 + 右键菜单 + 键盘 ↑/↓ 遍历；
 * 4. 独立「结果」直览页与宽窗「分屏（日志 + 结果）」视图（上下份切换、复制、打印、新窗、下载、全屏）；
 * 5. 指令自动排队托盘：拖拽排序 / 上移 / 下移 / 撤回编辑 / 删除 / 实时「↳ 插入当前」注入运行中 Harness。
 */
(() => {
  'use strict';

  const PREFS_KEY = 'qinling_ai_workbench_prefs_v2';
  const CLIENT_ID_KEY = 'qinling_ai_client_id_v1';

  function genClientId() {
    if (window.crypto && window.crypto.getRandomValues) {
      const buf = new Uint8Array(4);
      window.crypto.getRandomValues(buf);
      return 'usr-' + Array.from(buf).map((b) => b.toString(16).padStart(2, '0')).join('');
    }
    return 'usr-' + Math.random().toString(16).slice(2, 10);
  }

  function loadClientId() {
    let cid = '';
    try { cid = (localStorage.getItem(CLIENT_ID_KEY) || '').trim(); } catch (_) {}
    cid = cid.replace(/[^A-Za-z0-9_-]/g, '').slice(0, 48);
    if (!cid) {
      cid = genClientId();
      try { localStorage.setItem(CLIENT_ID_KEY, cid); } catch (_) {}
    }
    return cid;
  }

  function aiFetch(url, opts = {}) {
    const headers = { ...(opts.headers || {}), 'X-AI-Client-Id': state.clientId };
    return fetch(url, { ...opts, headers });
  }

  const AI_I18N = {
    'zh-CN': {
      'btn.ai': 'AI 助手',
      'title': '秦岭 AI 调度台',
      'mode.deepseek': 'DeepSeek',
      'mode.local': '本地工具',
      'sb.title': '历史指令',
      'sb.toggle': '显示/隐藏历史栏',
      'sb.float': '切换悬浮/嵌入',
      'sb.search': '关键词筛选…',
      'sb.empty': '暂无历史指令',
      'sb.all': '全部状态',
      'sb.del': '删除该条历史',
      'sb.reset': '重置筛选',
      'tab.log': '日志',
      'tab.result': '结果',
      'tab.split': '分屏',
      'res.prev': '上一份结果',
      'res.next': '下一份结果',
      'res.copy': '复制结果',
      'res.copied': '已复制',
      'res.print': '打印 / PDF',
      'res.open': '新窗口',
      'res.download': '下载',
      'res.fullscreen': '结果全屏',
      'res.source': '原文',
      'res.render': '网页',
      'res.empty': '选择左侧历史指令或发送新指令后在此查看完整结果',
      'queue.title': '等候序列',
      'queue.inject': '插入当前',
      'queue.inject_tip': '立即作为补充/修正指令注入当前运行任务',
      'queue.up': '上移',
      'queue.down': '下移',
      'queue.edit': '撤回编辑',
      'queue.del': '删除排队指令',
      'new_chat': '新对话',
      'settings': 'DeepSeek 配置',
      'tools': 'Harness 工具清单',
      'max': '最大化 / 还原',
      'dock': '右侧停靠 / 浮窗',
      'min': '最小化',
      'close': '关闭',
      'placeholder': '输入指令（执行中发送自动排队；↑/↓ 翻历史，Enter 发送，Alt+A 开关）',
      'send': '发送',
      'enqueue': '排队',
      'inject_now': '插入',
      'stop': '中止',
      'empty.title': 'DeepSeek + Harness 工程调度工作台',
      'empty.tools': '23 个 MCP 工具 + 界面联动',
      'empty.queue': '指令排队 · 实时插队',
      'empty.safe': '高危控机人工审批',
      'cfg.title': 'DeepSeek & Harness 配置',
      'cfg.key': 'API Key',
      'cfg.url': 'Base URL',
      'cfg.model': '默认模型',
      'cfg.steps': '最大步数',
      'cfg.test': '测试连接',
      'cfg.save': '保存配置',
      'cfg.clear': '清除 Key',
      'cfg.key_ph': 'sk-...（留空保持已存密钥）',
      'cfg.saved': '配置已保存',
      'cfg.testing': '正在测试连通性…',
      'cfg.ok': '连接成功',
      'approval.title': '高危写/控机操作确认',
      'approval.tool': '工具',
      'approval.target': '目标',
      'approval.impact': '影响',
      'approval.cancel': '取消',
      'approval.confirm': '确认执行',
      'approval.done': '已确认执行',
      'approval.rejected': '已取消操作',
      'reasoning': '深度推理过程',
      'running': '执行中…',
      'st.done': '已完成',
      'st.working': '处理中',
      'st.error': '失败',
      'st.cancelled': '已中止',
      'st.awaiting_approval': '待审批',
      'ctx.reuse': '填入编辑重发',
      'ctx.view': '在结果页打开',
      'ctx.del_one': '删除该条历史',
      'ctx.del_filtered': '删除当前筛选 ({n} 条)',
      'ctx.clear_all': '清空全部历史指令',
      'confirm.del_one': '确定删除该条历史指令及关联结果？',
      'confirm.del_filtered': '确定删除当前筛选出的 {n} 条历史指令？',
      'confirm.clear_all': '确定清空全部历史指令？（运行中的指令将受保护保留）',
      'col.tool': '工具名称',
      'col.risk': '分级',
      'col.desc': '能力说明',
      'risk.read': '只读',
      'risk.compute': '求解',
      'risk.write': '写配置',
      'risk.high': '高危控机',
      'risk.ui': '界面联动',
      'steer.injected': '已注入执行',
      'steer.done': '已落实',
    },
    'en-US': {
      'btn.ai': 'AI Copilot',
      'title': 'Qinling AI Console',
      'mode.deepseek': 'DeepSeek',
      'mode.local': 'Local Tools',
      'sb.title': 'History',
      'sb.toggle': 'Toggle History Sidebar',
      'sb.float': 'Float / Dock Sidebar',
      'sb.search': 'Filter keyword…',
      'sb.empty': 'No command history',
      'sb.all': 'All status',
      'sb.del': 'Delete entry',
      'sb.reset': 'Reset filter',
      'tab.log': 'Logs',
      'tab.result': 'Result',
      'tab.split': 'Split',
      'res.prev': 'Previous Result',
      'res.next': 'Next Result',
      'res.copy': 'Copy',
      'res.copied': 'Copied',
      'res.print': 'Print / PDF',
      'res.open': 'New Tab',
      'res.download': 'Download',
      'res.fullscreen': 'Fullscreen',
      'res.source': 'Source',
      'res.render': 'Render',
      'res.empty': 'Select a history item or send a command to inspect full output here',
      'queue.title': 'Queue',
      'queue.inject': 'Inject',
      'queue.inject_tip': 'Inject into running task immediately',
      'queue.up': 'Move up',
      'queue.down': 'Move down',
      'queue.edit': 'Recall to editor',
      'queue.del': 'Remove from queue',
      'new_chat': 'New Chat',
      'settings': 'DeepSeek Config',
      'tools': 'Harness Tools',
      'max': 'Maximize / Restore',
      'dock': 'Dock / Float',
      'min': 'Minimize',
      'close': 'Close',
      'placeholder': 'Type command (auto-queues while busy; ↑/↓ history, Enter send, Alt+A toggle)',
      'send': 'Send',
      'enqueue': 'Queue',
      'inject_now': 'Inject',
      'stop': 'Stop',
      'empty.title': 'DeepSeek + Harness Dispatch Workbench',
      'empty.tools': '23 MCP Tools + UI Nav',
      'empty.queue': 'Queue · Live Steer',
      'empty.safe': 'High-Risk Approval Gate',
      'cfg.title': 'DeepSeek & Harness Settings',
      'cfg.key': 'API Key',
      'cfg.url': 'Base URL',
      'cfg.model': 'Model',
      'cfg.steps': 'Max Steps',
      'cfg.test': 'Test',
      'cfg.save': 'Save',
      'cfg.clear': 'Clear Key',
      'cfg.key_ph': 'sk-... (blank keeps saved key)',
      'cfg.saved': 'Saved',
      'cfg.testing': 'Testing…',
      'cfg.ok': 'Connected',
      'approval.title': 'High-Risk Control Approval',
      'approval.tool': 'Tool',
      'approval.target': 'Target',
      'approval.impact': 'Impact',
      'approval.cancel': 'Cancel',
      'approval.confirm': 'Confirm Execute',
      'approval.done': 'Executed',
      'approval.rejected': 'Cancelled',
      'reasoning': 'Reasoning Trace',
      'running': 'Running…',
      'st.done': 'Done',
      'st.working': 'Working',
      'st.error': 'Failed',
      'st.cancelled': 'Stopped',
      'st.awaiting_approval': 'Approval',
      'ctx.reuse': 'Edit & Resend',
      'ctx.view': 'Open in Result Tab',
      'ctx.del_one': 'Delete Entry',
      'ctx.del_filtered': 'Delete Filtered ({n})',
      'ctx.clear_all': 'Clear All History',
      'confirm.del_one': 'Delete this command history entry?',
      'confirm.del_filtered': 'Delete {n} filtered command history entries?',
      'confirm.clear_all': 'Clear all command history? (Running task is protected)',
      'col.tool': 'Tool',
      'col.risk': 'Risk',
      'col.desc': 'Description',
      'risk.read': 'Read',
      'risk.compute': 'Solve',
      'risk.write': 'Write',
      'risk.high': 'High-Risk',
      'risk.ui': 'UI Action',
      'steer.injected': 'Injected',
      'steer.done': 'Applied',
    },
    'ru-RU': {
      'btn.ai': 'ИИ-помощник',
      'title': 'ИИ-консоль ст. Циньлин',
      'mode.deepseek': 'DeepSeek',
      'mode.local': 'Локально',
      'sb.title': 'История',
      'sb.toggle': 'Показать/скрыть историю',
      'sb.float': 'Окно / Закрепить',
      'sb.search': 'Поиск…',
      'sb.empty': 'История пуста',
      'sb.all': 'Все статусы',
      'sb.del': 'Удалить',
      'sb.reset': 'Сбросить',
      'tab.log': 'Журнал',
      'tab.result': 'Результат',
      'tab.split': 'Раздельно',
      'res.prev': 'Предыдущий',
      'res.next': 'Следующий',
      'res.copy': 'Копия',
      'res.copied': 'Готово',
      'res.print': 'Печать',
      'res.open': 'Вкладка',
      'res.download': 'Скачать',
      'res.fullscreen': 'Полный экран',
      'res.source': 'Текст',
      'res.render': 'Страница',
      'res.empty': 'Выберите команду слева или отправьте запрос',
      'queue.title': 'Очередь',
      'queue.inject': 'Вставить',
      'queue.inject_tip': 'Вставить в текущую задачу',
      'queue.up': 'Вверх',
      'queue.down': 'Вниз',
      'queue.edit': 'В ввод',
      'queue.del': 'Удалить',
      'new_chat': 'Новый чат',
      'settings': 'Настройки DeepSeek',
      'tools': 'Инструменты Harness',
      'max': 'Развернуть',
      'dock': 'Закрепить',
      'min': 'Свернуть',
      'close': 'Закрыть',
      'placeholder': 'Введите команду (очередь при занятости; ↑/↓ история, Alt+A)',
      'send': 'Отпр.',
      'enqueue': 'В очередь',
      'inject_now': 'Вставить',
      'stop': 'Стоп',
      'empty.title': 'ИИ-консоль DeepSeek + Harness',
      'empty.tools': '23 MCP инструмента',
      'empty.queue': 'Очередь · Вставка',
      'empty.safe': 'Подтверждение команд',
      'cfg.title': 'Настройки DeepSeek и Harness',
      'cfg.key': 'API Key',
      'cfg.url': 'Base URL',
      'cfg.model': 'Модель',
      'cfg.steps': 'Шаги',
      'cfg.test': 'Проверка',
      'cfg.save': 'Сохранить',
      'cfg.clear': 'Очистить',
      'cfg.key_ph': 'sk-... (пусто = текущий)',
      'cfg.saved': 'Сохранено',
      'cfg.testing': 'Проверка…',
      'cfg.ok': 'Подключено',
      'approval.title': 'Подтверждение опасного действия',
      'approval.tool': 'Инструмент',
      'approval.target': 'Объект',
      'approval.impact': 'Эффект',
      'approval.cancel': 'Отмена',
      'approval.confirm': 'Выполнить',
      'approval.done': 'Выполнено',
      'approval.rejected': 'Отменено',
      'reasoning': 'Рассуждения',
      'running': 'Выполнение…',
      'st.done': 'Готово',
      'st.working': 'В работе',
      'st.error': 'Ошибка',
      'st.cancelled': 'Остановлено',
      'st.awaiting_approval': 'Ожидание',
      'ctx.reuse': 'Изменить и повторить',
      'ctx.view': 'Открыть результат',
      'ctx.del_one': 'Удалить запись',
      'ctx.del_filtered': 'Удалить отфильтрованные ({n})',
      'ctx.clear_all': 'Очистить всю историю',
      'confirm.del_one': 'Удалить эту запись истории?',
      'confirm.del_filtered': 'Удалить {n} отфильтрованных записей?',
      'confirm.clear_all': 'Очистить всю историю команд?',
      'col.tool': 'Инструмент',
      'col.risk': 'Уровень',
      'col.desc': 'Описание',
      'risk.read': 'Чтение',
      'risk.compute': 'Расчёт',
      'risk.write': 'Запись',
      'risk.high': 'Опасно',
      'risk.ui': 'UI',
      'steer.injected': 'Вставлено',
      'steer.done': 'Применено',
    },
  };

  function getLang() {
    return localStorage.getItem('qinling_lang') || document.documentElement.lang || 'zh-CN';
  }
  function tr(key, params = null) {
    const lang = getLang();
    const dict = AI_I18N[lang] || AI_I18N['zh-CN'];
    let out = dict[key] || AI_I18N['zh-CN'][key] || key;
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        out = out.replace(`{${k}}`, String(v));
      });
    }
    return out;
  }
  function esc(str) {
    return String(str ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function toast(msg, type = 'info') {
    window.ScheduleTheme?.showToast?.(msg, type);
  }

  function stripMdBrief(str) {
    return String(str || '')
      .replace(/```[\s\S]*?```/g, ' ')
      .replace(/[#>*_`~|\-]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function fmtTimeShort(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso).slice(5, 16);
    const p = (n) => String(n).padStart(2, '0');
    return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  }

  /** 兼容非 HTTPS 局域网 HTTP 与原生 <dialog open>（Top Layer）焦点拦截的剪贴板写入。 */
  async function safeCopyText(value) {
    const str = String(value ?? '');
    if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        await navigator.clipboard.writeText(str);
        return true;
      } catch (_) {
        // 非安全上下文（局域网 HTTP）或权限受限时自动回退至同步选区复制
      }
    }
    const openDialogs = document.querySelectorAll('dialog[open]');
    const host = openDialogs.length ? openDialogs[openDialogs.length - 1] : (document.body || document.documentElement);
    const prevFocus = document.activeElement;
    const ta = document.createElement('textarea');
    ta.value = str;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;top:0;left:-9999px;opacity:0;pointer-events:none';
    host.appendChild(ta);
    ta.focus({ preventScroll: true });
    ta.select();
    try { ta.setSelectionRange(0, str.length); } catch (_) {}
    let copied = false;
    const onCopy = (ev) => {
      if (ev.clipboardData) {
        ev.clipboardData.setData('text/plain', str);
        ev.preventDefault();
        copied = true;
      }
    };
    document.addEventListener('copy', onCopy);
    try {
      copied = document.execCommand('copy') || copied;
    } catch (_) {
      // 忽略旧环境 execCommand 异常
    } finally {
      document.removeEventListener('copy', onCopy);
      ta.remove();
      if (prevFocus && typeof prevFocus.focus === 'function') {
        try { prevFocus.focus({ preventScroll: true }); } catch (_) {}
      }
    }
    return copied;
  }

  async function copyText(text, btn = null) {
    const str = String(text || '');
    if (!str) return;
    const ok = await safeCopyText(str);
    if (!ok) {
      toast('剪贴板受限，请手动使用 Ctrl+C 复制', 'warn');
      return;
    }
    if (btn) {
      const orig = btn.textContent;
      btn.textContent = `✓ ${tr('res.copied')}`;
      setTimeout(() => { btn.textContent = orig; }, 1200);
    } else {
      toast(tr('res.copied'), 'ok');
    }
  }

  function downloadFile(content, filename, mime = 'text/markdown;charset=utf-8') {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  /* ==================== 主题跟随与内嵌 HTML 提取/主题注入 ==================== */
  function extractEmbeddedHtml(rawText) {
    const src = String(rawText || '').replace(/\r\n?/g, '\n');
    if (!src.includes('```')) return null;
    const re = /```(?:html|htm)?\s*\n([\s\S]*?)```/gi;
    let m;
    while ((m = re.exec(src)) !== null) {
      const body = (m[1] || '').trim();
      if (/(?:<!doctype\s+html|<html[\s>])/i.test(body) && /<\/html>/i.test(body)) {
        const titleM = body.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
        return { html: body, title: (titleM && titleM[1].trim()) || 'AI HTML Report' };
      }
    }
    return null;
  }

  function buildHostThemeCss() {
    const cs = getComputedStyle(document.documentElement);
    const g = (k, fb = '') => (cs.getPropertyValue(k) || '').trim() || fb;
    const scheme = document.documentElement.getAttribute('data-color-scheme') || cs.colorScheme || 'dark';
    return `
      :root, html, body {
        color-scheme: ${scheme};
        --bg-canvas: ${g('--bg-canvas', '#0B0F19')};
        --bg-surface: ${g('--bg-surface', '#111827')};
        --bg-subtle: ${g('--bg-subtle', '#1E293B')};
        --text-primary: ${g('--text-primary', '#F8FAFC')};
        --text-secondary: ${g('--text-secondary', '#94A3B8')};
        --border-color: ${g('--border-color', 'rgba(255,255,255,0.12)')};
        --accent: ${g('--accent', '#38BDF8')};
        --ok: ${g('--ok', '#34D399')};
        --warn: ${g('--warn', '#FBBF24')};
        --danger: ${g('--danger', '#FB7185')};
        background: var(--bg-canvas) !important;
        color: var(--text-primary) !important;
        font-family: ${g('--font-sans', 'system-ui, sans-serif')};
      }
    `;
  }

  function injectHostThemeHtml(rawHtml) {
    const theme = document.documentElement.getAttribute('data-theme') || 'sci-fi-cyan';
    const css = `<style id="__ai_host_theme__">${buildHostThemeCss()}</style>`;
    let out = String(rawHtml || '').replace(/<html([^>]*)>/i, `<html$1 data-theme="${esc(theme)}">`);
    if (/<\/head>/i.test(out)) return out.replace(/<\/head>/i, `${css}\n</head>`);
    return `${css}\n${out}`;
  }

  /* ==================== Markdown 渲染器（带代码块复制 + 垂直居中高密度表格） ==================== */
  function inlineMd(text) {
    let s = esc(text);
    s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
    s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    return s;
  }

  function renderMarkdown(raw) {
    const src = String(raw || '').replace(/\r\n/g, '\n');
    const lines = src.split('\n');
    const out = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      if (/^```/.test(line.trim())) {
        const buf = [];
        i += 1;
        while (i < lines.length && !/^```/.test(lines[i].trim())) {
          buf.push(lines[i]);
          i += 1;
        }
        i += 1;
        out.push(
          `<div class="ai-pre-wrap"><button type="button" class="ai-code-copy">${esc(tr('res.copy'))}</button><pre><code>${esc(
            buf.join('\n')
          )}</code></pre></div>`
        );
        continue;
      }
      if (line.includes('|') && i + 1 < lines.length && /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])) {
        const splitRow = (r) => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
        const headers = splitRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].includes('|') && lines[i].trim()) {
          rows.push(splitRow(lines[i]));
          i += 1;
        }
        const thead = `<thead><tr>${headers.map((h) => `<th>${inlineMd(h)}</th>`).join('')}</tr></thead>`;
        const tbody = `<tbody>${rows
          .map((r) => `<tr>${headers.map((_, idx) => `<td>${inlineMd(r[idx] ?? '')}</td>`).join('')}</tr>`)
          .join('')}</tbody>`;
        out.push(`<div class="ai-md-table-wrap"><table>${thead}${tbody}</table></div>`);
        continue;
      }
      const hm = /^(#{1,4})\s+(.+)$/.exec(line);
      if (hm) {
        const lvl = Math.min(4, hm[1].length);
        out.push(`<h${lvl}>${inlineMd(hm[2])}</h${lvl}>`);
        i += 1;
        continue;
      }
      if (/^\s*---+\s*$/.test(line)) {
        out.push('<hr>');
        i += 1;
        continue;
      }
      if (/^\s*>\s?/.test(line)) {
        const q = [];
        while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
          q.push(lines[i].replace(/^\s*>\s?/, ''));
          i += 1;
        }
        out.push(`<blockquote>${q.map(inlineMd).join('<br>')}</blockquote>`);
        continue;
      }
      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          items.push(`<li>${inlineMd(lines[i].replace(/^\s*[-*]\s+/, ''))}</li>`);
          i += 1;
        }
        out.push(`<ul>${items.join('')}</ul>`);
        continue;
      }
      if (/^\s*\d+\.\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
          items.push(`<li>${inlineMd(lines[i].replace(/^\s*\d+\.\s+/, ''))}</li>`);
          i += 1;
        }
        out.push(`<ol>${items.join('')}</ol>`);
        continue;
      }
      if (!line.trim()) {
        i += 1;
        continue;
      }
      const p = [];
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^(#{1,4}\s|```|\s*[-*]\s+|\s*\d+\.\s+|\s*>\s?|\s*---+\s*$)/.test(lines[i]) &&
        !(lines[i].includes('|') && i + 1 < lines.length && /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1]))
      ) {
        p.push(lines[i]);
        i += 1;
      }
      out.push(`<p>${p.map(inlineMd).join('<br>')}</p>`);
    }
    return out.join('');
  }

  /* ==================== SSE 流式消费 ==================== */
  async function streamPostSSE(url, body, onEvent, signal) {
    const resp = await aiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(body),
      signal,
    });
    if (!resp.ok) {
      let detail = `HTTP ${resp.status}`;
      try { detail = (await resp.json()).detail || detail; } catch (_) {}
      throw new Error(detail);
    }
    if (!resp.body) throw new Error('浏览器不支持流式响应');
    const reader = resp.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    const flushFrame = (frame) => {
      const lines = frame.split(/\r?\n/);
      let ev = 'message';
      const dl = [];
      for (const ln of lines) {
        if (ln.startsWith('event:')) ev = ln.slice(6).trim();
        else if (ln.startsWith('data:')) dl.push(ln.slice(5).trim());
      }
      if (!dl.length) return;
      try { onEvent(ev, JSON.parse(dl.join('\n'))); } catch (_) { onEvent(ev, { text: dl.join('\n') }); }
    };
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split(/\r?\n\r?\n/);
      buffer = parts.pop() || '';
      for (const pt of parts) if (pt.trim()) flushFrame(pt);
    }
    if (buffer.trim()) flushFrame(buffer);
  }

  /* ==================== 全局状态 ==================== */
  const state = {
    clientId: loadClientId(),
    open: false,
    minimized: false,
    docked: false,
    maximized: false,
    sbOpen: true,
    sbFloating: false,
    sbWidth: 236,
    splitPct: 46,
    activeTab: 'log', // 'log' | 'result' | 'split'
    width: 860,
    height: 620,
    left: null,
    top: null,
    streaming: false,
    abortCtrl: null,
    sessionId: null,
    activeRunId: null,
    activeTurn: null,
    config: null,
    tools: null,
    drawer: null, // null | 'settings' | 'tools'
    runs: [],
    selectedRunId: null,
    currentResult: null, // run object + showSource
    queue: [], // [{ id, text, displayTitle, playbookId, model }]
    queueCollapsed: false,
    ctxTargetRun: null,
    inputHistIdx: -1,
    inputHistDraft: '',
    inputHistSnap: [],
  };

  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY) || 'null');
    if (saved && typeof saved === 'object') {
      state.docked = Boolean(saved.docked);
      state.maximized = Boolean(saved.maximized);
      if (typeof saved.sbOpen === 'boolean') state.sbOpen = saved.sbOpen;
      if (typeof saved.sbFloating === 'boolean') state.sbFloating = saved.sbFloating;
      if (Number(saved.sbWidth) >= 170) state.sbWidth = Math.min(360, Number(saved.sbWidth));
      if (Number(saved.splitPct) >= 28 && Number(saved.splitPct) <= 72) state.splitPct = Number(saved.splitPct);
      if (Number(saved.width) >= 390) state.width = Math.min(window.innerWidth - 16, Number(saved.width));
      if (Number(saved.height) >= 400) state.height = Math.min(window.innerHeight - 52, Number(saved.height));
      if (typeof saved.left === 'number' && typeof saved.top === 'number') {
        state.left = saved.left;
        state.top = saved.top;
      }
    }
  } catch (_) {}

  function savePrefs() {
    try {
      localStorage.setItem(
        PREFS_KEY,
        JSON.stringify({
          docked: state.docked,
          maximized: state.maximized,
          sbOpen: state.sbOpen,
          sbFloating: state.sbFloating,
          sbWidth: state.sbWidth,
          splitPct: state.splitPct,
          width: state.width,
          height: state.height,
          left: state.left,
          top: state.top,
        })
      );
    } catch (_) {}
  }

  function getPageContext() {
    const b = window.SchedulePortalBridge;
    if (b && typeof b.getContext === 'function') return b.getContext();
    return { view: 'home', module: null, subpage: null, solver: document.getElementById('global-solver')?.value || 'highs', lang: getLang() };
  }

  function executeUiAction(action) {
    if (!action || !action.target) return;
    const b = window.SchedulePortalBridge;
    if (b && typeof b.navigate === 'function') {
      b.navigate(action.target);
      toast(action.label || action.target, 'info');
    } else if (action.target === 'refresh') {
      document.getElementById('btn-refresh')?.click();
    }
  }

  function confirmDialog(title, body, onOk) {
    const modal = document.getElementById('confirm-modal');
    if (modal) {
      document.getElementById('modal-title').textContent = title;
      document.getElementById('modal-body').textContent = body;
      modal.hidden = false;
      const cBtn = document.getElementById('modal-cancel');
      const oBtn = document.getElementById('modal-confirm');
      cBtn.focus();
      const close = () => { modal.hidden = true; cBtn.onclick = null; oBtn.onclick = null; };
      cBtn.onclick = close;
      oBtn.onclick = async () => { close(); await onOk(); };
    } else if (window.confirm(`${title}\n${body}`)) {
      onOk();
    }
  }

  /* ==================== SVG 矢量图标集（统一 1.8px 线宽） ==================== */
  const I = {
    spark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.6L19.5 10.5l-5.6 1.9L12 18l-1.9-5.6-5.6-1.9 5.6-1.9L12 3z"/><path d="M19 3v3"/><path d="M20.5 4.5h-3"/></svg>',
    sb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/></svg>',
    pin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/></svg>',
    plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    wrench: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17v3h3l5.3-5.3a4 4 0 0 0 5.4-5.4l-2.3 2.3-2.1-2.1 2.4-2.2z"/></svg>',
    gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.2a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.2a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3h.1a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.2a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8v.1a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.2a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    max: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>',
    dock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/></svg>',
    min: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M5 12h14"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/></svg>',
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>',
    up: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
    down: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
    left: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>',
    right: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
    inject: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 10 20 15 15 20"/><path d="M4 4v7a4 4 0 0 0 4 4h12"/></svg>',
    print: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>',
    copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>',
  };

  const els = {};

  function mountUI() {
    els.topBtn = document.getElementById('btn-ai-assist');
    if (els.topBtn) els.topBtn.onclick = () => togglePanel();

    const fab = document.createElement('button');
    fab.type = 'button';
    fab.id = 'ai-assistant-fab';
    fab.className = 'ai-fab';
    fab.hidden = true;
    fab.innerHTML = `${I.spark}<span data-ai-t="btn.ai">${tr('btn.ai')}</span>`;
    fab.onclick = () => openPanel();
    document.body.appendChild(fab);
    els.fab = fab;

    const panel = document.createElement('aside');
    panel.id = 'ai-assistant-panel';
    panel.className = 'ai-panel';
    panel.hidden = true;
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', tr('title'));
    panel.innerHTML = `
      <div class="ai-rh ai-rh-n" data-dir="n"></div>
      <div class="ai-rh ai-rh-s" data-dir="s"></div>
      <div class="ai-rh ai-rh-w" data-dir="w"></div>
      <div class="ai-rh ai-rh-e" data-dir="e"></div>
      <div class="ai-rh ai-rh-nw" data-dir="nw"></div>
      <div class="ai-rh ai-rh-ne" data-dir="ne"></div>
      <div class="ai-rh ai-rh-sw" data-dir="sw"></div>
      <div class="ai-rh ai-rh-se" data-dir="se"></div>

      <header class="ai-head" id="ai-drag-handle">
        <div class="ai-head-left">
          <button type="button" class="ai-icon-btn" id="ai-btn-sb" title="${tr('sb.toggle')}">${I.sb}</button>
          <span class="ai-brand-icon" aria-hidden="true">${I.spark}</span>
          <span class="ai-title" data-ai-t="title">${tr('title')}</span>
          <span class="ai-mode-badge is-local" id="ai-mode-badge">${tr('mode.local')}</span>
          <span class="ai-ctx-pill" id="ai-ctx-pill">home</span>
        </div>
        <div class="ai-head-actions">
          <select class="ai-select" id="ai-model-sel" title="DeepSeek Model">
            <option value="deepseek-chat">DeepSeek-V3</option>
            <option value="deepseek-reasoner">DeepSeek-R1</option>
          </select>
          <button type="button" class="ai-icon-btn" id="ai-btn-new" title="${tr('new_chat')}">${I.plus}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-tools" title="${tr('tools')}">${I.wrench}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-cfg" title="${tr('settings')}">${I.gear}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-max" title="${tr('max')}">${I.max}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-dock" title="${tr('dock')}">${I.dock}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-min" title="${tr('min')}">${I.min}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-close" title="${tr('close')}">${I.close}</button>
        </div>
      </header>

      <div class="ai-drawer" id="ai-cfg-drawer" hidden>
        <div class="ai-drawer-head">
          <span class="ai-drawer-title" data-ai-t="cfg.title">${tr('cfg.title')}</span>
          <button type="button" class="ai-icon-btn" id="ai-cfg-close">${I.close}</button>
        </div>
        <div class="ai-cfg-grid">
          <label for="ai-cfg-key" data-ai-t="cfg.key">${tr('cfg.key')}</label>
          <input id="ai-cfg-key" type="password" class="ai-cfg-input" autocomplete="off" placeholder="${tr('cfg.key_ph')}">
          <label for="ai-cfg-url" data-ai-t="cfg.url">${tr('cfg.url')}</label>
          <input id="ai-cfg-url" type="text" class="ai-cfg-input" value="https://api.deepseek.com">
          <label for="ai-cfg-model" data-ai-t="cfg.model">${tr('cfg.model')}</label>
          <div class="ai-cfg-row">
            <select id="ai-cfg-model" class="ai-cfg-input" style="flex:1">
              <option value="deepseek-chat">deepseek-chat (V3)</option>
              <option value="deepseek-reasoner">deepseek-reasoner (R1)</option>
            </select>
            <input id="ai-cfg-steps" type="number" min="1" max="16" value="8" class="ai-cfg-input" style="width:62px" title="${tr('cfg.steps')}">
          </div>
          <label for="ai-cfg-cid">Client ID</label>
          <div class="ai-cfg-row">
            <input id="ai-cfg-cid" type="text" class="ai-cfg-input" style="flex:1" value="${esc(state.clientId)}">
            <button type="button" class="btn btn-xs" id="ai-cfg-new-cid" title="生成新的独立工作空间 ID">换新 ID</button>
          </div>
        </div>
        <div class="ai-cfg-foot">
          <span class="ai-cfg-status" id="ai-cfg-status">—</span>
          <div class="ai-cfg-row">
            <button type="button" class="btn btn-xs" id="ai-cfg-clear" data-ai-t="cfg.clear">${tr('cfg.clear')}</button>
            <button type="button" class="btn btn-xs" id="ai-cfg-test" data-ai-t="cfg.test">${tr('cfg.test')}</button>
            <button type="button" class="btn btn-primary btn-xs" id="ai-cfg-save" data-ai-t="cfg.save">${tr('cfg.save')}</button>
          </div>
        </div>
      </div>

      <div class="ai-drawer" id="ai-tools-drawer" hidden>
        <div class="ai-drawer-head">
          <span class="ai-drawer-title" id="ai-tools-title">${tr('tools')}</span>
          <button type="button" class="ai-icon-btn" id="ai-tools-close">${I.close}</button>
        </div>
        <table class="ai-tools-table">
          <thead><tr>
            <th data-ai-t="col.tool">${tr('col.tool')}</th>
            <th data-ai-t="col.risk">${tr('col.risk')}</th>
            <th data-ai-t="col.desc">${tr('col.desc')}</th>
          </tr></thead>
          <tbody id="ai-tools-tbody"></tbody>
        </table>
      </div>

      <div class="ai-body" id="ai-body">
        <div class="ai-sb-backdrop" id="ai-sb-backdrop"></div>
        <aside class="ai-sidebar" id="ai-sidebar">
          <div class="ai-sb-head">
            <div class="ai-sb-title-wrap">
              <span class="ai-sb-title" data-ai-t="sb.title">${tr('sb.title')}</span>
              <span class="ai-sb-count" id="ai-sb-count">0</span>
            </div>
            <div class="ai-head-actions">
              <button type="button" class="ai-icon-btn" id="ai-sb-refresh" title="刷新">${I.refresh}</button>
              <button type="button" class="ai-icon-btn" id="ai-sb-mode" title="${tr('sb.float')}">${I.pin}</button>
              <button type="button" class="ai-icon-btn" id="ai-sb-clear" title="${tr('ctx.clear_all')}">${I.trash}</button>
            </div>
          </div>
          <div class="ai-sb-filter">
            <div class="ai-sb-filter-row">
              <input id="ai-sb-search" class="ai-sb-search" type="search" placeholder="${tr('sb.search')}">
              <button type="button" class="ai-icon-btn" id="ai-sb-reset" title="${tr('sb.reset')}" hidden>${I.close}</button>
            </div>
            <select id="ai-sb-status" class="ai-select" style="width:100%">
              <option value="all" data-ai-t="sb.all">${tr('sb.all')}</option>
              <option value="done" data-ai-t="st.done">${tr('st.done')}</option>
              <option value="working" data-ai-t="st.working">${tr('st.working')}</option>
              <option value="error" data-ai-t="st.error">${tr('st.error')}</option>
              <option value="cancelled" data-ai-t="st.cancelled">${tr('st.cancelled')}</option>
            </select>
          </div>
          <div class="ai-sb-list" id="ai-sb-list" role="listbox">
            <div class="ai-sb-indicator" id="ai-sb-indicator"></div>
          </div>
          <div class="ai-sb-resizer" id="ai-sb-resizer" title="拖拽调宽，双击复位"></div>
        </aside>

        <section class="ai-workspace">
          <div class="ai-stage-bar">
            <div class="ai-tab-group" role="tablist">
              <button type="button" class="ai-tab-btn active" id="ai-tab-log" role="tab">
                <span data-ai-t="tab.log">${tr('tab.log')}</span>
                <span class="ai-tab-pill" id="ai-badge-log" hidden></span>
              </button>
              <button type="button" class="ai-tab-btn" id="ai-tab-result" role="tab">
                <span data-ai-t="tab.result">${tr('tab.result')}</span>
                <span class="ai-tab-pill is-ok" id="ai-badge-res" hidden></span>
              </button>
              <button type="button" class="ai-tab-btn" id="ai-tab-split" role="tab">
                <span data-ai-t="tab.split">${tr('tab.split')}</span>
              </button>
            </div>
            <div class="ai-res-tools" id="ai-res-tools" hidden>
              <button type="button" class="ai-icon-btn" id="ai-res-prev" title="${tr('res.prev')}">${I.left}</button>
              <button type="button" class="ai-icon-btn" id="ai-res-next" title="${tr('res.next')}">${I.right}</button>
              <span class="ai-res-tag" id="ai-res-tag">—</span>
              <button type="button" class="ai-icon-btn" id="ai-res-copy" title="${tr('res.copy')}">${I.copy}</button>
              <button type="button" class="ai-icon-btn" id="ai-res-print" title="${tr('res.print')}">${I.print}</button>
              <button type="button" class="ai-icon-btn" id="ai-res-fs" title="${tr('res.fullscreen')}">${I.max}</button>
              <button type="button" class="btn btn-xs" id="ai-res-mode" hidden>${tr('res.source')}</button>
              <button type="button" class="btn btn-xs" id="ai-res-open">${tr('res.open')}</button>
              <button type="button" class="btn btn-primary btn-xs" id="ai-res-dl">${tr('res.download')}</button>
            </div>
          </div>

          <div class="ai-stage-body" id="ai-stage-body">
            <div class="ai-pane ai-pane-log active" id="ai-pane-log">
              <div class="ai-messages" id="ai-messages"></div>
            </div>
            <div class="ai-split-resizer" id="ai-split-resizer" title="拖拽调节分屏比例，双击复位"></div>
            <div class="ai-pane ai-pane-result" id="ai-pane-result">
              <div class="ai-result-viewport" id="ai-result-viewport">
                <div class="ai-result-empty">${esc(tr('res.empty'))}</div>
              </div>
            </div>
          </div>

          <footer class="ai-composer">
            <div class="ai-queue-panel" id="ai-queue-panel">
              <div class="ai-queue-head" id="ai-queue-head">
                <div class="ai-queue-head-left">
                  <span class="ai-queue-title" data-ai-t="queue.title">${tr('queue.title')}</span>
                  <span class="ai-queue-count" id="ai-queue-count">0</span>
                </div>
                <span class="ai-queue-caret" id="ai-queue-caret">▾</span>
              </div>
              <div class="ai-queue-list" id="ai-queue-list"></div>
            </div>

            <div class="ai-quickbar" id="ai-quickbar"></div>

            <div class="ai-input-wrap">
              <textarea id="ai-input" class="ai-textarea" rows="1" placeholder="${tr('placeholder')}"></textarea>
              <button type="button" id="ai-inject-btn" class="ai-btn-sq is-inject-now" hidden title="${tr('queue.inject_tip')}">${tr('inject_now')}</button>
              <button type="button" id="ai-stop-btn" class="ai-btn-sq is-stop" hidden>${tr('stop')}</button>
              <button type="button" id="ai-send-btn" class="ai-btn-sq">${tr('send')}</button>
            </div>

            <div class="ai-foot-meta">
              <span id="ai-foot-status">Harness Ready · MCP 23+1</span>
              <span id="ai-foot-cid" style="cursor:pointer" title="点击复制本机隔离 Client ID">${esc(state.clientId)}</span>
              <span id="ai-foot-usage">Alt+A</span>
            </div>
          </footer>
        </section>
      </div>
    `;
    document.body.appendChild(panel);
    els.panel = panel;

    // 历史侧栏右键菜单
    const ctxMenu = document.createElement('div');
    ctxMenu.id = 'ai-ctx-menu';
    ctxMenu.className = 'ai-ctx-menu';
    ctxMenu.innerHTML = `
      <button type="button" class="ai-ctx-item" id="ai-ctx-view">${tr('ctx.view')}</button>
      <button type="button" class="ai-ctx-item" id="ai-ctx-reuse">${tr('ctx.reuse')}</button>
      <button type="button" class="ai-ctx-item is-danger" id="ai-ctx-del-one">${tr('ctx.del_one')}</button>
      <button type="button" class="ai-ctx-item is-danger" id="ai-ctx-del-filt" hidden></button>
      <div class="ai-ctx-sep"></div>
      <button type="button" class="ai-ctx-item is-danger" id="ai-ctx-clear-all">${tr('ctx.clear_all')}</button>
    `;
    document.body.appendChild(ctxMenu);
    els.ctxMenu = ctxMenu;

    // 缓存引用
    els.body = panel.querySelector('#ai-body');
    els.modeBadge = panel.querySelector('#ai-mode-badge');
    els.ctxPill = panel.querySelector('#ai-ctx-pill');
    els.modelSel = panel.querySelector('#ai-model-sel');
    els.cfgDrawer = panel.querySelector('#ai-cfg-drawer');
    els.toolsDrawer = panel.querySelector('#ai-tools-drawer');
    els.sbList = panel.querySelector('#ai-sb-list');
    els.sbCount = panel.querySelector('#ai-sb-count');
    els.sbSearch = panel.querySelector('#ai-sb-search');
    els.sbReset = panel.querySelector('#ai-sb-reset');
    els.sbStatus = panel.querySelector('#ai-sb-status');
    els.stageBody = panel.querySelector('#ai-stage-body');
    els.messages = panel.querySelector('#ai-messages');
    els.resultVp = panel.querySelector('#ai-result-viewport');
    els.resTools = panel.querySelector('#ai-res-tools');
    els.resTag = panel.querySelector('#ai-res-tag');
    els.quickbar = panel.querySelector('#ai-quickbar');
    els.queuePanel = panel.querySelector('#ai-queue-panel');
    els.queueCount = panel.querySelector('#ai-queue-count');
    els.queueList = panel.querySelector('#ai-queue-list');
    els.input = panel.querySelector('#ai-input');
    els.sendBtn = panel.querySelector('#ai-send-btn');
    els.injectBtn = panel.querySelector('#ai-inject-btn');
    els.stopBtn = panel.querySelector('#ai-stop-btn');
    els.footStatus = panel.querySelector('#ai-foot-status');
    els.footCid = panel.querySelector('#ai-foot-cid');
    els.footUsage = panel.querySelector('#ai-foot-usage');

    bindEvents();
    applyPanelGeometry();
    applySidebarLayout();
    renderEmptyState();
    syncContextPill();
  }

  /* ==================== 8 向调尺寸 + 拖拽 + 侧栏调宽 + 分屏调宽 ==================== */
  function clampGeometry() {
    const maxW = Math.max(390, window.innerWidth - 12);
    const maxH = Math.max(400, window.innerHeight - 48);
    state.width = Math.max(390, Math.min(maxW, Math.round(state.width)));
    state.height = Math.max(400, Math.min(maxH, Math.round(state.height)));
    if (state.left !== null && state.top !== null) {
      state.left = Math.max(6, Math.min(window.innerWidth - Math.min(state.width, 220) - 6, Math.round(state.left)));
      state.top = Math.max(42, Math.min(window.innerHeight - 80, Math.round(state.top)));
    }
  }

  function applyPanelGeometry() {
    if (!els.panel) return;
    clampGeometry();
    els.panel.classList.toggle('is-docked', state.docked && !state.maximized);
    els.panel.classList.toggle('is-maximized', state.maximized);
    els.panel.querySelector('#ai-btn-dock')?.classList.toggle('is-active', state.docked && !state.maximized);
    els.panel.querySelector('#ai-btn-max')?.classList.toggle('is-active', state.maximized);
    els.panel.style.setProperty('--ai-sb-w', `${state.sbWidth}px`);
    els.panel.style.setProperty('--ai-split-log-w', `${state.splitPct}%`);

    if (state.maximized) {
      els.panel.style.width = '';
      els.panel.style.height = '';
      els.panel.style.left = '';
      els.panel.style.top = '';
      els.panel.style.right = '';
      els.panel.style.bottom = '';
    } else if (state.docked) {
      els.panel.style.width = `${state.width}px`;
      els.panel.style.height = '';
      els.panel.style.left = '';
      els.panel.style.top = '';
      els.panel.style.right = '0px';
      els.panel.style.bottom = '0px';
    } else {
      els.panel.style.width = `${state.width}px`;
      els.panel.style.height = `${state.height}px`;
      if (state.left !== null && state.top !== null) {
        els.panel.style.left = `${state.left}px`;
        els.panel.style.top = `${state.top}px`;
        els.panel.style.right = 'auto';
        els.panel.style.bottom = 'auto';
      } else {
        els.panel.style.left = '';
        els.panel.style.top = '';
        els.panel.style.right = '16px';
        els.panel.style.bottom = '16px';
      }
    }
    syncResponsiveTabsAndSidebar();
  }

  function effectivePanelWidth() {
    if (!els.panel) return state.width;
    const w = els.panel.getBoundingClientRect().width;
    return w > 0 ? w : (state.maximized ? window.innerWidth - 16 : state.width);
  }

  function syncResponsiveTabsAndSidebar() {
    const pw = effectivePanelWidth();
    const canSplit = pw >= 740;
    const splitBtn = els.panel.querySelector('#ai-tab-split');
    if (splitBtn) splitBtn.hidden = !canSplit;
    if (!canSplit && state.activeTab === 'split') switchTab('result');
    applySidebarLayout();
  }

  function applySidebarLayout() {
    if (!els.body) return;
    const pw = effectivePanelWidth();
    const floating = state.sbFloating || pw < 620;
    els.body.classList.toggle('sb-hidden', !state.sbOpen);
    els.body.classList.toggle('sb-floating', floating);
    els.panel.querySelector('#ai-btn-sb')?.classList.toggle('is-active', state.sbOpen);
    els.panel.querySelector('#ai-sb-mode')?.classList.toggle('is-active', !state.sbFloating);
    if (state.sbOpen) requestAnimationFrame(() => syncSidebarIndicator(true));
  }

  function initGeometryInteractions() {
    // 1. 标题栏拖拽移动 + 双击最大化
    const head = els.panel.querySelector('#ai-drag-handle');
    head.addEventListener('dblclick', (e) => {
      if (e.target.closest('button, select')) return;
      toggleMaximize();
    });
    head.addEventListener('pointerdown', (e) => {
      if (state.docked || state.maximized || e.target.closest('button, select')) return;
      const rect = els.panel.getBoundingClientRect();
      const ox = e.clientX - rect.left;
      const oy = e.clientY - rect.top;
      document.body.classList.add('ai-is-resizing');
      const onMove = (ev) => {
        state.left = Math.max(6, Math.min(window.innerWidth - rect.width - 6, ev.clientX - ox));
        state.top = Math.max(42, Math.min(window.innerHeight - 60, ev.clientY - oy));
        els.panel.style.left = `${state.left}px`;
        els.panel.style.top = `${state.top}px`;
        els.panel.style.right = 'auto';
        els.panel.style.bottom = 'auto';
      };
      const onUp = () => {
        document.body.classList.remove('ai-is-resizing');
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        savePrefs();
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });

    // 2. 8 向边缘与四角自由缩放
    els.panel.querySelectorAll('.ai-rh').forEach((handle) => {
      handle.addEventListener('dblclick', () => {
        state.width = 860;
        state.height = 620;
        state.left = null;
        state.top = null;
        applyPanelGeometry();
        savePrefs();
      });
      handle.addEventListener('pointerdown', (e) => {
        if (state.maximized) return;
        const dir = handle.dataset.dir;
        e.preventDefault();
        const rect = els.panel.getBoundingClientRect();
        const sx = e.clientX;
        const sy = e.clientY;
        document.body.classList.add('ai-is-resizing');
        const onMove = (ev) => {
          const dx = ev.clientX - sx;
          const dy = ev.clientY - sy;
          let nextW = rect.width;
          let nextH = rect.height;
          let nextL = rect.left;
          let nextT = rect.top;
          if (dir.includes('e')) nextW = rect.width + dx;
          if (dir.includes('w')) { nextW = rect.width - dx; nextL = rect.left + dx; }
          if (!state.docked) {
            if (dir.includes('s')) nextH = rect.height + dy;
            if (dir.includes('n')) { nextH = rect.height - dy; nextT = rect.top + dy; }
          }
          const minW = 390;
          const maxW = window.innerWidth - 12;
          const minH = 400;
          const maxH = window.innerHeight - 48;
          if (nextW < minW) {
            if (dir.includes('w')) nextL -= (minW - nextW);
            nextW = minW;
          } else if (nextW > maxW) {
            nextW = maxW;
          }
          if (nextH < minH) {
            if (dir.includes('n')) nextT -= (minH - nextH);
            nextH = minH;
          } else if (nextH > maxH) {
            nextH = maxH;
          }
          state.width = Math.round(nextW);
          if (!state.docked) {
            state.height = Math.round(nextH);
            state.left = Math.max(6, Math.round(nextL));
            state.top = Math.max(42, Math.round(nextT));
          }
          applyPanelGeometry();
        };
        const onUp = () => {
          document.body.classList.remove('ai-is-resizing');
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          savePrefs();
        };
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
      });
    });

    // 3. 左侧历史栏拖拽调宽
    const sbRes = els.panel.querySelector('#ai-sb-resizer');
    sbRes.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      const sx = e.clientX;
      const sw = state.sbWidth;
      sbRes.classList.add('is-dragging');
      document.body.classList.add('ai-is-resizing');
      const onMove = (ev) => {
        state.sbWidth = Math.max(170, Math.min(360, Math.round(sw + (ev.clientX - sx))));
        els.panel.style.setProperty('--ai-sb-w', `${state.sbWidth}px`);
      };
      const onUp = () => {
        sbRes.classList.remove('is-dragging');
        document.body.classList.remove('ai-is-resizing');
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        savePrefs();
        syncSidebarIndicator(true);
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });
    sbRes.addEventListener('dblclick', () => {
      state.sbWidth = 236;
      els.panel.style.setProperty('--ai-sb-w', '236px');
      savePrefs();
    });

    // 4. 宽窗分屏中间拖拽分隔条
    const spRes = els.panel.querySelector('#ai-split-resizer');
    spRes.addEventListener('pointerdown', (e) => {
      if (state.activeTab !== 'split') return;
      e.preventDefault();
      spRes.classList.add('is-dragging');
      document.body.classList.add('ai-is-resizing');
      const onMove = (ev) => {
        const rect = els.stageBody.getBoundingClientRect();
        if (rect.width <= 0) return;
        const pct = Math.max(28, Math.min(72, ((ev.clientX - rect.left) / rect.width) * 100));
        state.splitPct = Number(pct.toFixed(1));
        els.panel.style.setProperty('--ai-split-log-w', `${state.splitPct}%`);
      };
      const onUp = () => {
        spRes.classList.remove('is-dragging');
        document.body.classList.remove('ai-is-resizing');
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        savePrefs();
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });
    spRes.addEventListener('dblclick', () => {
      state.splitPct = 46;
      els.panel.style.setProperty('--ai-split-log-w', '46%');
      savePrefs();
    });
  }

  /* ==================== 窗口开关与页签切换 ==================== */
  function openPanel() {
    state.open = true;
    state.minimized = false;
    els.panel.hidden = false;
    els.fab.hidden = true;
    els.topBtn?.classList.add('is-open');
    applyPanelGeometry();
    syncContextPill();
    if (!state.config) loadConfig();
    loadRuns();
    setTimeout(() => els.input?.focus(), 40);
  }
  function closePanel() {
    state.open = false;
    state.minimized = false;
    els.panel.hidden = true;
    els.fab.hidden = true;
    els.topBtn?.classList.remove('is-open');
    closeCtxMenu();
  }
  function minimizePanel() {
    state.open = false;
    state.minimized = true;
    els.panel.hidden = true;
    els.fab.hidden = false;
    els.topBtn?.classList.remove('is-open');
    closeCtxMenu();
  }
  function togglePanel() { if (state.open) closePanel(); else openPanel(); }
  function toggleDock() {
    state.docked = !state.docked;
    if (state.docked) state.maximized = false;
    applyPanelGeometry();
    savePrefs();
  }
  function toggleMaximize() {
    state.maximized = !state.maximized;
    applyPanelGeometry();
    savePrefs();
  }
  function toggleDrawer(kind) {
    state.drawer = state.drawer === kind ? null : kind;
    els.cfgDrawer.hidden = state.drawer !== 'settings';
    els.toolsDrawer.hidden = state.drawer !== 'tools';
    els.panel.querySelector('#ai-btn-cfg').classList.toggle('is-active', state.drawer === 'settings');
    els.panel.querySelector('#ai-btn-tools').classList.toggle('is-active', state.drawer === 'tools');
    if (state.drawer === 'tools' && !state.tools) loadToolsCatalog();
  }

  function switchTab(tab) {
    const canSplit = effectivePanelWidth() >= 740;
    const next = tab === 'split' ? (canSplit ? 'split' : 'result') : (tab === 'result' ? 'result' : 'log');
    state.activeTab = next;
    const isSplit = next === 'split';
    const isLog = next === 'log';
    const isRes = next === 'result';

    els.stageBody.classList.toggle('is-split', isSplit);
    els.panel.querySelector('#ai-tab-log').classList.toggle('active', isLog);
    els.panel.querySelector('#ai-tab-result').classList.toggle('active', isRes);
    els.panel.querySelector('#ai-tab-split').classList.toggle('active', isSplit);
    els.panel.querySelector('#ai-pane-log').classList.toggle('active', isLog || isSplit);
    els.panel.querySelector('#ai-pane-result').classList.toggle('active', isRes || isSplit);

    els.resTools.hidden = !(isRes || isSplit) || !state.currentResult;
    if (isLog || isSplit) scrollMessagesBottom();
  }

  function updateTabBadges() {
    const bLog = els.panel.querySelector('#ai-badge-log');
    const bRes = els.panel.querySelector('#ai-badge-res');
    if (bLog) {
      bLog.hidden = !state.streaming;
      bLog.textContent = state.streaming ? 'LIVE' : '';
    }
    if (bRes) {
      if (state.currentResult) {
        const emb = extractEmbeddedHtml(state.currentResult.reply || '');
        bRes.textContent = emb ? 'HTML' : 'MD';
        bRes.hidden = false;
      } else {
        bRes.hidden = true;
      }
    }
    els.resTools.hidden = !(state.activeTab === 'result' || state.activeTab === 'split') || !state.currentResult;
  }

  /* ==================== 配置与工具箱 ==================== */
  async function loadConfig() {
    try {
      const cfg = await fetch('/api/ai/config').then((r) => r.json());
      applyConfigData(cfg);
    } catch (e) {
      els.footStatus.textContent = `Init Error: ${e.message}`;
    }
  }

  function applyConfigData(cfg) {
    state.config = cfg;
    const isDS = Boolean(cfg.configured);
    els.modeBadge.textContent = isDS ? tr('mode.deepseek') : tr('mode.local');
    els.modeBadge.classList.toggle('is-local', !isDS);
    els.topBtn?.classList.toggle('is-local', !isDS);

    if (cfg.model) {
      els.modelSel.value = cfg.model;
      els.panel.querySelector('#ai-cfg-model').value = cfg.model;
    }
    els.panel.querySelector('#ai-cfg-url').value = cfg.base_url || 'https://api.deepseek.com';
    els.panel.querySelector('#ai-cfg-steps').value = String(cfg.max_steps || 8);
    const stEl = els.panel.querySelector('#ai-cfg-status');
    stEl.className = `ai-cfg-status ${isDS ? 'is-ok' : ''}`;
    stEl.textContent = isDS ? `${cfg.api_key_masked} (${cfg.key_source})` : '未配置 Key（本地工具模式）';
    renderPlaybooks(cfg.playbooks || []);
  }

  function renderPlaybooks(list) {
    const lang = getLang();
    els.quickbar.innerHTML = '';
    list.forEach((pb) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ai-chip';
      const label = lang === 'en-US' ? pb.label_en : lang === 'ru-RU' ? pb.label_ru : pb.label_zh;
      btn.textContent = label;
      btn.onclick = () => submitCommand(pb.prompt, { playbookId: pb.id, displayTitle: label });
      els.quickbar.appendChild(btn);
    });
  }

  async function loadToolsCatalog() {
    try {
      const data = await fetch('/api/ai/tools').then((r) => r.json());
      state.tools = data.tools || [];
      els.panel.querySelector('#ai-tools-title').textContent = `${tr('tools')} (${data.count} · 高危 ${data.high_risk_count})`;
      els.panel.querySelector('#ai-tools-tbody').innerHTML = state.tools
        .map((t) => {
          const rCls = t.risk_level === 'high_risk_control' ? 'r-high' : t.risk_level === 'write_config' ? 'r-write' : t.risk_level === 'read_only' ? 'r-read' : 'r-compute';
          const rLbl = t.risk_level === 'high_risk_control' ? tr('risk.high') : t.risk_level === 'write_config' ? tr('risk.write') : t.risk_level === 'ui_action' ? tr('risk.ui') : t.risk_level === 'read_only' ? tr('risk.read') : tr('risk.compute');
          return `<tr><td title="${esc(t.name)}"><code>${esc(t.name)}</code></td><td><span class="ai-risk-tag ${rCls}">${esc(rLbl)}</span></td><td title="${esc(t.description || '')}">${esc((t.description || '').slice(0, 72))}</td></tr>`;
        })
        .join('');
    } catch (e) { toast(e.message, 'danger'); }
  }

  async function saveConfig() {
    const keyInput = els.panel.querySelector('#ai-cfg-key');
    const cidInput = els.panel.querySelector('#ai-cfg-cid');
    const stEl = els.panel.querySelector('#ai-cfg-status');
    const nextCid = (cidInput?.value || '').trim().replace(/[^A-Za-z0-9_-]/g, '').slice(0, 48);
    if (nextCid && nextCid !== state.clientId) {
      state.clientId = nextCid;
      try { localStorage.setItem(CLIENT_ID_KEY, nextCid); } catch (_) {}
      if (els.footCid) els.footCid.textContent = nextCid;
      state.sessionId = null;
      state.selectedRunId = null;
      state.currentResult = null;
      renderResultPane();
      renderEmptyState();
      loadRuns(false);
    }
    try {
      const resp = await aiFetch('/api/ai/config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          api_key: keyInput.value.trim() || null,
          base_url: els.panel.querySelector('#ai-cfg-url').value.trim(),
          model: els.panel.querySelector('#ai-cfg-model').value,
          max_steps: Number(els.panel.querySelector('#ai-cfg-steps').value) || 8,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
      keyInput.value = '';
      applyConfigData(data);
      toast(tr('cfg.saved'), 'ok');
    } catch (e) {
      stEl.className = 'ai-cfg-status is-err';
      stEl.textContent = e.message;
    }
  }

  async function clearApiKey() {
    try {
      const data = await fetch('/api/ai/config', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ clear_api_key: true }) }).then((r) => r.json());
      els.panel.querySelector('#ai-cfg-key').value = '';
      applyConfigData(data);
      toast('API Key 已清除', 'info');
    } catch (e) { toast(e.message, 'danger'); }
  }

  async function testConfig() {
    const stEl = els.panel.querySelector('#ai-cfg-status');
    stEl.className = 'ai-cfg-status';
    stEl.textContent = tr('cfg.testing');
    try {
      const data = await fetch('/api/ai/config/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          api_key: els.panel.querySelector('#ai-cfg-key').value.trim() || null,
          base_url: els.panel.querySelector('#ai-cfg-url').value.trim() || null,
          model: els.panel.querySelector('#ai-cfg-model').value,
        }),
      }).then((r) => r.json());
      stEl.className = `ai-cfg-status ${data.ok ? 'is-ok' : 'is-err'}`;
      stEl.textContent = data.ok ? `${tr('cfg.ok')} · ${data.model}` : (data.detail || '测试失败');
    } catch (e) {
      stEl.className = 'ai-cfg-status is-err';
      stEl.textContent = e.message;
    }
  }

  /* ==================== 左侧历史指令栏：加载 / 筛选 / 删除 / 右键菜单 ==================== */
  async function loadRuns(autoLoadLatestResult = false) {
    try {
      const data = await aiFetch('/api/ai/runs?limit=150').then((r) => r.json());
      state.runs = data.runs || [];
      renderSidebar(true);
      if (autoLoadLatestResult && !state.currentResult) {
        const firstDone = state.runs.find((r) => r.status === 'done' && r.reply);
        if (firstDone) openRunInResult(firstDone, false);
      }
    } catch (_) {}
  }

  function getFilteredRuns() {
    const kw = (els.sbSearch?.value || '').trim().toLowerCase();
    const st = els.sbStatus?.value || 'all';
    return state.runs.filter((r) => {
      if (st !== 'all' && r.status !== st) return false;
      if (!kw) return true;
      const steerTxt = (r.steers || []).map((s) => s.text || '').join(' ');
      return `${r.display_title || ''} ${r.prompt || ''} ${steerTxt} ${r.reply_preview || r.reply || ''}`.toLowerCase().includes(kw);
    });
  }

  function highlightKw(text, kw) {
    if (!kw) return esc(text);
    try {
      const re = new RegExp(`(${kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
      return String(text || '').split(re).map((p, idx) => (idx % 2 === 1 ? `<mark class="ai-hl">${esc(p)}</mark>` : esc(p))).join('');
    } catch (_) { return esc(text); }
  }

  function syncSidebarIndicator(instant = false) {
    const ind = els.panel.querySelector('#ai-sb-indicator');
    const act = els.sbList.querySelector('.ai-sb-item.is-selected');
    if (!ind || !act) {
      if (ind) { ind.style.opacity = '0'; ind.classList.remove('is-ready'); }
      return;
    }
    const lr = els.sbList.getBoundingClientRect();
    const ir = act.getBoundingClientRect();
    const y = ir.top - lr.top + els.sbList.scrollTop + 5;
    const h = Math.max(16, ir.height - 10);
    if (instant) ind.style.transition = 'none';
    ind.style.transform = `translate3d(0, ${Math.round(y)}px, 0)`;
    ind.style.height = `${Math.round(h)}px`;
    ind.style.opacity = '1';
    ind.classList.add('is-ready');
    if (instant) { ind.getBoundingClientRect(); ind.style.transition = ''; }
  }

  function renderSidebar(instant = false) {
    const kw = (els.sbSearch?.value || '').trim();
    const filtered = getFilteredRuns();
    const total = state.runs.length;
    els.sbCount.textContent = filtered.length === total ? String(total) : `${filtered.length}/${total}`;
    els.sbReset.hidden = !(kw || (els.sbStatus?.value || 'all') !== 'all');

    let ind = els.panel.querySelector('#ai-sb-indicator');
    els.sbList.innerHTML = '';
    if (!ind) {
      ind = document.createElement('div');
      ind.id = 'ai-sb-indicator';
      ind.className = 'ai-sb-indicator';
    }
    els.sbList.appendChild(ind);

    if (!filtered.length) {
      const em = document.createElement('div');
      em.className = 'ai-sb-empty';
      em.textContent = tr('sb.empty');
      els.sbList.appendChild(em);
      syncSidebarIndicator(true);
      updateResultNavButtons();
      return;
    }

    const frag = document.createDocumentFragment();
    filtered.forEach((run) => {
      const isWorking = run.status === 'working';
      const isSel = state.selectedRunId === run.run_id;
      const card = document.createElement('div');
      card.className = `ai-sb-item${isSel ? ' is-selected' : ''}`;
      card.dataset.runId = run.run_id;
      const title = run.display_title || run.prompt || '—';
      const brief = stripMdBrief(run.reply_preview || run.reply || (isWorking ? tr('running') : '—'));
      const stCls = run.status === 'done' ? 'r-read' : run.status === 'working' ? 'r-write' : run.status === 'error' || run.status === 'cancelled' ? 'r-high' : 'r-compute';
      const stLbl = tr(`st.${run.status}`) || run.status;
      const steers = Array.isArray(run.steers) ? run.steers : [];
      const steersHtml = steers.length
        ? `<div class="ai-sb-steers">${steers.map((s) => `<div class="ai-sb-steer" title="${esc(s.text)}">↳ ${highlightKw(s.text, kw)}</div>`).join('')}</div>`
        : '';

      card.innerHTML = `
        <div class="ai-sb-item-head">
          <div class="ai-sb-q" title="${esc(run.prompt)}">${highlightKw(title, kw)}</div>
          ${isWorking ? '' : `<button type="button" class="ai-sb-del" title="${esc(tr('sb.del'))}">${I.trash}</button>`}
        </div>
        ${steersHtml}
        <div class="ai-sb-ans">${highlightKw(brief, kw)}</div>
        <div class="ai-sb-meta">
          <span>${esc(fmtTimeShort(run.created_at))}</span>
          <span class="ai-risk-tag ${stCls}">${esc(stLbl)}</span>
        </div>
      `;

      const delBtn = card.querySelector('.ai-sb-del');
      if (delBtn) {
        delBtn.onclick = (e) => {
          e.stopPropagation();
          confirmDeleteRuns([run.run_id], `${tr('confirm.del_one')}\n「${title.slice(0, 36)}」`);
        };
      }
      card.onclick = () => openRunInResult(run, state.activeTab !== 'split');
      card.oncontextmenu = (e) => openCtxMenu(e, run);
      frag.appendChild(card);
    });
    els.sbList.appendChild(frag);
    updateResultNavButtons();
    requestAnimationFrame(() => syncSidebarIndicator(instant));
  }

  function openCtxMenu(e, run = null) {
    e.preventDefault();
    e.stopPropagation();
    state.ctxTargetRun = run;
    const hasRun = Boolean(run);
    const isWorking = Boolean(run && run.status === 'working');
    els.ctxMenu.querySelector('#ai-ctx-view').hidden = !hasRun;
    els.ctxMenu.querySelector('#ai-ctx-reuse').hidden = !hasRun;
    els.ctxMenu.querySelector('#ai-ctx-del-one').hidden = !hasRun || isWorking;

    const filtered = getFilteredRuns().filter((r) => r.status !== 'working');
    const delFiltBtn = els.ctxMenu.querySelector('#ai-ctx-del-filt');
    const showFilt = filtered.length > 0 && filtered.length < state.runs.length;
    delFiltBtn.hidden = !showFilt;
    if (showFilt) delFiltBtn.textContent = tr('ctx.del_filtered', { n: filtered.length });

    els.ctxMenu.classList.add('open');
    const mw = els.ctxMenu.offsetWidth || 168;
    const mh = els.ctxMenu.offsetHeight || 120;
    els.ctxMenu.style.left = `${Math.max(8, Math.min(e.clientX, window.innerWidth - mw - 8))}px`;
    els.ctxMenu.style.top = `${Math.max(8, Math.min(e.clientY, window.innerHeight - mh - 8))}px`;
  }

  function closeCtxMenu() {
    els.ctxMenu?.classList.remove('open');
    state.ctxTargetRun = null;
  }

  function confirmDeleteRuns(runIds, msg, clearAll = false) {
    confirmDialog(tr('ctx.del_one'), msg, async () => {
      try {
        const resp = await aiFetch('/api/ai/runs/batch-delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ run_ids: runIds || [], clear_all: Boolean(clearAll) }),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
        const deleted = new Set(data.deleted_ids || []);
        if (clearAll || deleted.has(state.selectedRunId)) {
          state.selectedRunId = null;
          state.currentResult = null;
          renderResultPane();
        }
        if (clearAll && !state.streaming) {
          state.sessionId = null;
          renderEmptyState();
        }
        await loadRuns(false);
        toast(`已删除 ${data.deleted_count} 条历史指令`, 'ok');
      } catch (e) { toast(e.message, 'danger'); }
    });
  }

  /* ==================== 独立「结果」直览页 ==================== */
  async function openRunInResult(runOrSummary, autoSwitch = true) {
    if (!runOrSummary) return;
    let fullRun = runOrSummary;
    try {
      const detail = await aiFetch(`/api/ai/runs/${encodeURIComponent(runOrSummary.run_id)}`).then((r) => r.json());
      if (detail && detail.run) fullRun = detail.run;
    } catch (_) {}

    state.selectedRunId = fullRun.run_id;
    state.currentResult = { ...fullRun, showSource: false };
    renderSidebar(false);
    renderResultPane();
    updateTabBadges();
    if (autoSwitch && state.activeTab !== 'split') switchTab('result');
    if (state.sbFloating || effectivePanelWidth() < 620) {
      state.sbOpen = false;
      applySidebarLayout();
    }
  }

  function updateResultNavButtons() {
    const filtered = getFilteredRuns();
    const idx = filtered.findIndex((r) => r.run_id === state.selectedRunId);
    const prevBtn = els.panel.querySelector('#ai-res-prev');
    const nextBtn = els.panel.querySelector('#ai-res-next');
    if (prevBtn) prevBtn.disabled = filtered.length <= 1 || idx <= 0;
    if (nextBtn) nextBtn.disabled = filtered.length <= 1 || idx < 0 || idx >= filtered.length - 1;
  }

  function stepResult(delta) {
    const filtered = getFilteredRuns();
    if (!filtered.length) return;
    let idx = filtered.findIndex((r) => r.run_id === state.selectedRunId);
    idx = idx < 0 ? 0 : idx + delta;
    if (idx >= 0 && idx < filtered.length) openRunInResult(filtered[idx], false);
  }

  function renderResultPane() {
    const res = state.currentResult;
    const modeBtn = els.panel.querySelector('#ai-res-mode');
    if (!res) {
      els.resTag.textContent = '—';
      els.resTools.hidden = true;
      els.resultVp.innerHTML = `<div class="ai-result-empty">${esc(tr('res.empty'))}</div>`;
      updateTabBadges();
      return;
    }

    const title = res.display_title || res.prompt || 'Result';
    els.resTag.textContent = title;
    els.resTag.title = title;
    const embedded = extractEmbeddedHtml(res.reply || '');
    modeBtn.hidden = !embedded;
    if (embedded) modeBtn.textContent = res.showSource ? tr('res.render') : tr('res.source');

    els.resultVp.innerHTML = '';
    if (embedded && !res.showSource) {
      const iframe = document.createElement('iframe');
      iframe.className = 'ai-result-iframe';
      iframe.setAttribute('sandbox', 'allow-scripts allow-modals');
      iframe.srcdoc = injectHostThemeHtml(embedded.html);
      els.resultVp.appendChild(iframe);
    } else {
      const doc = document.createElement('div');
      doc.className = 'ai-result-doc';
      const steers = Array.isArray(res.steers) ? res.steers : [];
      const steps = Array.isArray(res.steps) ? res.steps : [];
      const actions = Array.isArray(res.ui_actions) ? res.ui_actions : [];
      const elapsedTxt = res.elapsed_ms ? `${Math.round(res.elapsed_ms)}ms` : '—';

      doc.innerHTML = `
        <div class="ai-result-header-card">
          <div class="ai-result-prompt" title="${esc(res.prompt || title)}">${esc(title)}</div>
          ${steers.length ? `<div class="ai-sb-steers">${steers.map((s) => `<div class="ai-sb-steer">↳ ${esc(s.text)}</div>`).join('')}</div>` : ''}
          <div class="ai-result-meta-bar">
            <span>${esc(fmtTimeShort(res.created_at))}</span>
            <span>· ${esc(res.model || res.mode || 'Harness')}</span>
            <span>· ${esc(tr(`st.${res.status}`) || res.status)}</span>
            <span>· ${esc(elapsedTxt)}</span>
            ${steps.length ? `<span>· ${steps.length} tools</span>` : ''}
          </div>
        </div>
        ${res.reasoning ? `<details class="ai-reasoning"><summary>${esc(tr('reasoning'))}</summary><div class="ai-reasoning-body">${esc(res.reasoning)}</div></details>` : ''}
        <div class="ai-result-body-card ai-md">${renderMarkdown(res.reply || res.error || '—')}</div>
      `;
      if (actions.length) {
        const actWrap = document.createElement('div');
        actWrap.className = 'ai-ui-actions';
        actions.forEach((act) => {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ai-ui-btn';
          b.textContent = `↗ ${act.label || act.target}`;
          b.onclick = () => executeUiAction(act);
          actWrap.appendChild(b);
        });
        doc.appendChild(actWrap);
      }
      els.resultVp.appendChild(doc);
    }
    updateResultNavButtons();
    updateTabBadges();
  }

  /* ==================== 指令排队托盘 + 实时插入（Steer） + 删除 + 编辑撤回 ==================== */
  function renderQueue() {
    const items = state.queue;
    els.queueCount.textContent = String(items.length);
    els.queuePanel.classList.toggle('show', items.length > 0);
    els.queuePanel.classList.toggle('collapsed', state.queueCollapsed);
    els.panel.querySelector('#ai-queue-caret').textContent = state.queueCollapsed ? '▸' : '▾';
    els.queueList.innerHTML = '';
    if (!items.length) return;

    let dragIdx = -1;
    items.forEach((item, idx) => {
      const row = document.createElement('div');
      row.className = 'ai-queue-item';
      if (items.length > 1) {
        row.draggable = true;
        row.ondragstart = (e) => { dragIdx = idx; row.classList.add('is-dragging'); e.dataTransfer?.setData('text/plain', String(idx)); };
        row.ondragend = () => { dragIdx = -1; row.classList.remove('is-dragging'); els.queueList.querySelectorAll('.ai-queue-item').forEach((n) => n.classList.remove('drag-over-top', 'drag-over-bottom')); };
        row.ondragover = (e) => {
          if (dragIdx === -1 || dragIdx === idx) return;
          e.preventDefault();
          const r = row.getBoundingClientRect();
          const above = e.clientY - r.top < r.height / 2;
          row.classList.toggle('drag-over-top', above);
          row.classList.toggle('drag-over-bottom', !above);
        };
        row.ondragleave = () => row.classList.remove('drag-over-top', 'drag-over-bottom');
        row.ondrop = (e) => {
          if (dragIdx === -1 || dragIdx === idx) return;
          e.preventDefault();
          const r = row.getBoundingClientRect();
          const above = e.clientY - r.top < r.height / 2;
          let target = above ? idx : idx + 1;
          if (dragIdx < target) target -= 1;
          moveQueueItem(dragIdx, target);
        };
      }

      const main = document.createElement('div');
      main.className = 'ai-queue-main';
      main.innerHTML = `<span class="ai-queue-idx">${idx + 1}</span><div class="ai-queue-text" title="${esc(item.text)}">${esc(item.displayTitle || item.text)}</div>`;

      const acts = document.createElement('div');
      acts.className = 'ai-queue-acts';

      if (items.length > 1) {
        const bUp = document.createElement('button');
        bUp.type = 'button'; bUp.className = 'ai-q-btn'; bUp.disabled = idx === 0; bUp.title = tr('queue.up'); bUp.innerHTML = I.up;
        bUp.onclick = () => moveQueueItem(idx, idx - 1);
        const bDn = document.createElement('button');
        bDn.type = 'button'; bDn.className = 'ai-q-btn'; bDn.disabled = idx === items.length - 1; bDn.title = tr('queue.down'); bDn.innerHTML = I.down;
        bDn.onclick = () => moveQueueItem(idx, idx + 1);
        acts.append(bUp, bDn);
      }

      // 插入当前执行（Steer）
      const bInj = document.createElement('button');
      bInj.type = 'button'; bInj.className = 'ai-q-btn is-inject'; bInj.title = tr('queue.inject_tip');
      bInj.innerHTML = `${I.inject}<span>${esc(tr('queue.inject'))}</span>`;
      bInj.onclick = () => injectQueuedItem(item.id);

      // 撤回编辑
      const bEd = document.createElement('button');
      bEd.type = 'button'; bEd.className = 'ai-q-btn'; bEd.title = tr('queue.edit'); bEd.innerHTML = I.edit;
      bEd.onclick = () => recallQueueItem(item.id);

      // 删除排队指令
      const bDel = document.createElement('button');
      bDel.type = 'button'; bDel.className = 'ai-q-btn is-del'; bDel.title = tr('queue.del'); bDel.innerHTML = I.trash;
      bDel.onclick = () => removeQueueItem(item.id);

      acts.append(bInj, bEd, bDel);
      row.append(main, acts);
      els.queueList.appendChild(row);
    });
  }

  function enqueueItem(text, opts = {}) {
    state.queue.push({
      id: `q_${Date.now()}_${Math.random().toString(16).slice(2, 6)}`,
      text,
      displayTitle: opts.displayTitle || text,
      playbookId: opts.playbookId || null,
      model: opts.model || els.modelSel.value,
    });
    state.queueCollapsed = false;
    renderQueue();
    toast(`${tr('queue.title')} #${state.queue.length}`, 'info');
  }

  function moveQueueItem(from, to) {
    if (from < 0 || to < 0 || from >= state.queue.length || to >= state.queue.length || from === to) return;
    const [mv] = state.queue.splice(from, 1);
    state.queue.splice(to, 0, mv);
    renderQueue();
  }

  function recallQueueItem(id) {
    const idx = state.queue.findIndex((q) => q.id === id);
    if (idx < 0) return;
    const [item] = state.queue.splice(idx, 1);
    renderQueue();
    const cur = els.input.value.trim();
    els.input.value = cur ? `${item.text}\n${cur}` : item.text;
    resizeTextarea();
    els.input.focus();
  }

  function removeQueueItem(id) {
    const idx = state.queue.findIndex((q) => q.id === id);
    if (idx < 0) return;
    state.queue.splice(idx, 1);
    renderQueue();
  }

  async function injectTextIntoActiveRun(text) {
    const clean = String(text || '').trim();
    if (!clean) return false;
    if (!state.streaming || !state.activeRunId) return false;
    try {
      const resp = await aiFetch(`/api/ai/runs/${encodeURIComponent(state.activeRunId)}/steer`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: clean }),
      });
      const data = await resp.json();
      if (data.injected) {
        state.activeTurn?.addSteer(clean, 'injected');
        toast(`↳ ${tr('steer.injected')}`, 'ok');
        loadRuns(false);
        return true;
      }
    } catch (_) {}
    return false;
  }

  async function injectQueuedItem(id) {
    const idx = state.queue.findIndex((q) => q.id === id);
    if (idx < 0) return;
    const [item] = state.queue.splice(idx, 1);
    renderQueue();
    const ok = await injectTextIntoActiveRun(item.text);
    if (!ok) {
      // 若原任务恰好刚结束，无缝作为新指令立即发出
      await submitCommand(item.text, { playbookId: item.playbookId, displayTitle: item.displayTitle, fromQueue: true });
    }
  }

  function flushNextQueueItem() {
    if (!state.queue.length || state.streaming) return;
    setTimeout(() => {
      if (!state.queue.length || state.streaming) return;
      const next = state.queue.shift();
      renderQueue();
      if (next) submitCommand(next.text, { playbookId: next.playbookId, displayTitle: next.displayTitle, model: next.model, fromQueue: true });
    }, 120);
  }

  /* ==================== 日志对话流渲染与发送 / 中止 ==================== */
  function renderEmptyState() {
    els.messages.innerHTML = `
      <div class="ai-empty">
        <div class="ai-empty-title">
          <span data-ai-t="empty.title">${tr('empty.title')}</span>
          <span style="font-family:var(--font-mono);color:var(--accent)">MCP 23+1</span>
        </div>
        <div class="ai-empty-metrics">
          <span class="ai-empty-pill" data-ai-t="empty.tools">${tr('empty.tools')}</span>
          <span class="ai-empty-pill" data-ai-t="empty.queue">${tr('empty.queue')}</span>
          <span class="ai-empty-pill" data-ai-t="empty.safe">${tr('empty.safe')}</span>
        </div>
      </div>
    `;
  }

  function scrollMessagesBottom() {
    if (els.messages) els.messages.scrollTop = els.messages.scrollHeight;
  }

  function appendUserBubble(text) {
    els.messages.querySelector('.ai-empty')?.remove();
    const wrap = document.createElement('div');
    wrap.className = 'ai-msg role-user';
    wrap.innerHTML = `<div class="ai-bubble">${esc(text)}</div>`;
    els.messages.appendChild(wrap);
    scrollMessagesBottom();
  }

  function createAssistantTurn(promptText) {
    els.messages.querySelector('.ai-empty')?.remove();
    const wrap = document.createElement('div');
    wrap.className = 'ai-msg role-assistant';

    const reasoningEl = document.createElement('details');
    reasoningEl.className = 'ai-reasoning';
    reasoningEl.hidden = true;
    reasoningEl.innerHTML = `<summary>${esc(tr('reasoning'))}</summary><div class="ai-reasoning-body"></div>`;

    const traceEl = document.createElement('div');
    traceEl.className = 'ai-trace-list';

    const steerBox = document.createElement('div');
    steerBox.className = 'ai-steer-box';
    steerBox.hidden = true;

    const bubbleEl = document.createElement('div');
    bubbleEl.className = 'ai-bubble ai-md';
    bubbleEl.hidden = true;

    const approvalHost = document.createElement('div');
    const actionsEl = document.createElement('div');
    actionsEl.className = 'ai-ui-actions';
    actionsEl.hidden = true;

    const footBtns = document.createElement('div');
    footBtns.className = 'ai-msg-actions';
    footBtns.hidden = true;

    wrap.append(reasoningEl, traceEl, steerBox, bubbleEl, approvalHost, actionsEl, footBtns);
    els.messages.appendChild(wrap);

    let rawContent = '';
    let rawReasoning = '';
    let scheduled = false;
    const steerRows = [];

    const flushMd = () => {
      scheduled = false;
      if (rawContent) {
        bubbleEl.hidden = false;
        bubbleEl.innerHTML = renderMarkdown(rawContent);
        scrollMessagesBottom();
      }
    };

    return {
      appendReasoning(delta) {
        rawReasoning += delta;
        reasoningEl.hidden = false;
        reasoningEl.querySelector('.ai-reasoning-body').textContent = rawReasoning;
        scrollMessagesBottom();
      },
      appendContent(delta) {
        rawContent += delta;
        if (!scheduled) { scheduled = true; requestAnimationFrame(flushMd); }
      },
      flush() { flushMd(); },
      addToolStart(name, args, risk) {
        const det = document.createElement('details');
        det.className = 'ai-trace-item st-running';
        det.innerHTML = `<summary><span class="ai-trace-dot"></span><span class="ai-trace-name">${esc(name)}</span><span class="ai-trace-sum">${esc(tr('running'))}</span><span class="ai-trace-ms">…</span></summary><div class="ai-trace-args">${esc(JSON.stringify(args || {}, null, 2))}</div>`;
        traceEl.appendChild(det);
        scrollMessagesBottom();
        return det;
      },
      finishTool(det, ok, ms, summary) {
        if (!det) return;
        det.classList.remove('st-running');
        det.classList.add(ok ? 'st-ok' : 'st-err');
        det.querySelector('.ai-trace-sum').textContent = summary || (ok ? 'OK' : 'Error');
        det.querySelector('.ai-trace-ms').textContent = ms ? `${ms}ms` : '';
        scrollMessagesBottom();
      },
      addSteer(text, status = 'injected') {
        steerBox.hidden = false;
        if (steerRows.some((r) => r.text === text)) return;
        const row = document.createElement('div');
        row.className = 'ai-steer-row';
        row.innerHTML = `<span class="ai-steer-txt" title="${esc(text)}">↳ ${esc(text)}</span><span class="ai-risk-tag r-read">${esc(status === 'done' ? tr('steer.done') : tr('steer.injected'))}</span>`;
        steerBox.appendChild(row);
        steerRows.push({ text, el: row });
        scrollMessagesBottom();
      },
      markSteersDone() {
        steerRows.forEach((r) => {
          const pill = r.el.querySelector('.ai-risk-tag');
          if (pill) pill.textContent = tr('steer.done');
        });
      },
      addApprovalCard(apr) {
        const card = document.createElement('div');
        card.className = 'ai-approval-card';
        card.innerHTML = `
          <div class="ai-approval-head"><span class="ai-approval-title">${esc(tr('approval.title'))}</span><span class="ai-risk-tag r-high">${esc(tr('risk.high'))}</span></div>
          <div class="ai-approval-meta"><span>${esc(tr('approval.tool'))}</span><code>${esc(apr.tool || apr.tool_name)}</code><span>${esc(tr('approval.target'))}</span><span>${esc(apr.target || '—')}</span><span>${esc(tr('approval.impact'))}</span><span>${esc(apr.impact || '—')}</span></div>
          <div class="ai-approval-args">${esc(JSON.stringify(apr.arguments || {}, null, 2))}</div>
          <div class="ai-approval-actions"><button type="button" class="btn btn-xs ai-apr-cancel">${esc(tr('approval.cancel'))}</button><button type="button" class="btn btn-danger btn-xs ai-apr-ok">${esc(tr('approval.confirm'))}</button></div>
        `;
        const cBtn = card.querySelector('.ai-apr-cancel');
        const oBtn = card.querySelector('.ai-apr-ok');
        const decide = (ok) => { cBtn.disabled = true; oBtn.disabled = true; submitApproval(apr.approval_id, ok, card); };
        cBtn.onclick = () => decide(false);
        oBtn.onclick = () => decide(true);
        approvalHost.appendChild(card);
        cBtn.focus();
        scrollMessagesBottom();
      },
      addUiAction(action) {
        if (!action || !action.target) return;
        actionsEl.hidden = false;
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'ai-ui-btn';
        b.textContent = `↗ ${action.label || action.target}`;
        b.onclick = () => executeUiAction(action);
        actionsEl.appendChild(b);
        if (action.auto_open) executeUiAction(action);
        scrollMessagesBottom();
      },
      attachFooterActions(runId) {
        footBtns.hidden = false;
        footBtns.innerHTML = '';
        if (rawContent) {
          const bCopy = document.createElement('button');
          bCopy.type = 'button'; bCopy.className = 'ai-msg-act-btn'; bCopy.textContent = tr('res.copy');
          bCopy.onclick = () => copyText(rawContent, bCopy);
          footBtns.appendChild(bCopy);
        }
        if (runId) {
          const bView = document.createElement('button');
          bView.type = 'button'; bView.className = 'ai-msg-act-btn'; bView.textContent = tr('ctx.view');
          bView.onclick = () => openRunInResult({ run_id: runId }, true);
          footBtns.appendChild(bView);
        }
        if (promptText) {
          const bRe = document.createElement('button');
          bRe.type = 'button'; bRe.className = 'ai-msg-act-btn'; bRe.textContent = tr('ctx.reuse');
          bRe.onclick = () => { els.input.value = promptText; resizeTextarea(); els.input.focus(); };
          footBtns.appendChild(bRe);
        }
      },
      showError(detail) {
        rawContent += `\n\n> **Error**: ${detail}`;
        flushMd();
      },
    };
  }

  function setStreaming(flag) {
    state.streaming = flag;
    els.stopBtn.hidden = !flag;
    els.injectBtn.hidden = !flag;
    els.sendBtn.textContent = flag ? tr('enqueue') : tr('send');
    updateTabBadges();
  }

  async function stopStreaming() {
    const rid = state.activeRunId;
    if (rid) {
      aiFetch(`/api/ai/runs/${encodeURIComponent(rid)}/cancel`, { method: 'POST' }).catch(() => {});
    }
    state.abortCtrl?.abort();
    state.abortCtrl = null;
    state.activeRunId = null;
    state.activeTurn = null;
    setStreaming(false);
    els.footStatus.textContent = tr('st.cancelled');
    await loadRuns(false);
    flushNextQueueItem();
  }

  async function consumeHarnessStream(url, payload, turn) {
    const ctrl = new AbortController();
    state.abortCtrl = ctrl;
    state.activeTurn = turn;
    setStreaming(true);
    let lastToolNode = null;
    let finishedRunId = null;
    let finalStatus = 'completed';

    try {
      await streamPostSSE(
        url,
        payload,
        (evName, data) => {
          if (evName === 'session') {
            if (data.session_id) state.sessionId = data.session_id;
            if (data.run_id) {
              state.activeRunId = data.run_id;
              finishedRunId = data.run_id;
              loadRuns(false);
            }
          } else if (evName === 'step_start') {
            els.footStatus.textContent = `Step ${data.step}/${data.max_steps} · ${data.model || ''}`;
          } else if (evName === 'steer_applied' && data.steer) {
            turn.addSteer(data.steer.text, 'injected');
          } else if (evName === 'reasoning_delta' && data.content) {
            turn.appendReasoning(data.content);
          } else if (evName === 'delta' && data.content) {
            turn.appendContent(data.content);
          } else if (evName === 'tool_start') {
            els.footStatus.textContent = `Tool: ${data.tool}`;
            lastToolNode = turn.addToolStart(data.tool, data.arguments, data.risk_level);
          } else if (evName === 'tool_result') {
            turn.finishTool(lastToolNode, data.ok !== false, data.elapsed_ms, data.summary);
            lastToolNode = null;
          } else if (evName === 'approval_required') {
            turn.finishTool(lastToolNode, false, 0, tr('approval.title'));
            lastToolNode = null;
            turn.addApprovalCard(data);
            els.footStatus.textContent = tr('approval.title');
          } else if (evName === 'ui_action' && data.action) {
            turn.addUiAction(data.action);
          } else if (evName === 'error') {
            turn.showError(data.detail || '未知错误');
            els.footStatus.textContent = 'Error';
          } else if (evName === 'done') {
            turn.flush();
            if (data.run_id) finishedRunId = data.run_id;
            finalStatus = data.status || 'completed';
            if (finalStatus === 'completed') turn.markSteersDone();
            if (data.usage && data.usage.total_tokens) els.footUsage.textContent = `${data.usage.total_tokens} tok`;
            els.footStatus.textContent = finalStatus === 'awaiting_approval' ? tr('approval.title') : 'Harness Ready';
          }
        },
        ctrl.signal
      );
      turn.flush();
      turn.attachFooterActions(finishedRunId);
      await loadRuns(false);
      if (finishedRunId && finalStatus === 'completed') {
        // 执行完成自动同步至独立「结果」页，若当前处于日志态不打断用户；处于分屏或结果态直接刷新预览
        const autoSwitch = state.activeTab === 'result';
        await openRunInResult({ run_id: finishedRunId }, autoSwitch);
      }
    } catch (e) {
      if (e.name !== 'AbortError') {
        turn.showError(e.message || '请求失败');
        els.footStatus.textContent = 'Error';
      }
    } finally {
      state.abortCtrl = null;
      state.activeRunId = null;
      state.activeTurn = null;
      setStreaming(false);
      flushNextQueueItem();
    }
  }

  async function submitCommand(rawText, opts = {}) {
    const text = String(rawText || '').trim();
    if (!text) return;

    // 正在执行中：新指令自动进入等候序列托盘，支持排序/插入/编辑/删除
    if (!opts.fromQueue && state.streaming) {
      enqueueItem(text, opts);
      if (!opts.playbookId) { els.input.value = ''; resizeTextarea(); resetInputHist(); }
      return;
    }

    if (!opts.playbookId) { els.input.value = ''; resizeTextarea(); resetInputHist(); }
    if (state.activeTab === 'result') switchTab('log');
    appendUserBubble(opts.displayTitle || text);
    const turn = createAssistantTurn(text);

    await consumeHarnessStream(
      '/api/ai/chat/stream',
      {
        message: text,
        display_title: opts.displayTitle || null,
        session_id: state.sessionId,
        model: opts.model || els.modelSel.value,
        playbook_id: opts.playbookId || null,
        page_context: getPageContext(),
      },
      turn
    );
  }

  async function submitApproval(approvalId, approved, cardEl) {
    if (!state.sessionId || state.streaming) return;
    cardEl.classList.add(approved ? 'is-resolved' : 'is-rejected');
    const box = cardEl.querySelector('.ai-approval-actions');
    if (box) box.innerHTML = `<span class="ai-risk-tag ${approved ? 'r-read' : 'r-write'}">${esc(approved ? tr('approval.done') : tr('approval.rejected'))}</span>`;
    const turn = createAssistantTurn('');
    await consumeHarnessStream(
      `/api/ai/sessions/${encodeURIComponent(state.sessionId)}/approve`,
      { approval_id: approvalId, approved: Boolean(approved), model: els.modelSel.value, page_context: getPageContext() },
      turn
    );
  }

  /* ==================== 输入框高度与键盘 ↑/↓ 历史指令遍历 ==================== */
  function resizeTextarea() {
    els.input.style.height = '34px';
    els.input.style.height = `${Math.min(104, Math.max(34, els.input.scrollHeight))}px`;
  }
  function resetInputHist() {
    state.inputHistIdx = -1;
    state.inputHistDraft = '';
    state.inputHistSnap = [];
  }

  function bindEvents() {
    initGeometryInteractions();

    // 顶栏按钮
    els.panel.querySelector('#ai-btn-sb').onclick = () => { state.sbOpen = !state.sbOpen; applySidebarLayout(); savePrefs(); };
    els.panel.querySelector('#ai-btn-new').onclick = () => {
      if (state.streaming) stopStreaming();
      state.sessionId = null;
      renderEmptyState();
      switchTab('log');
    };
    els.panel.querySelector('#ai-btn-tools').onclick = () => toggleDrawer('tools');
    els.panel.querySelector('#ai-btn-cfg').onclick = () => toggleDrawer('settings');
    els.panel.querySelector('#ai-btn-max').onclick = () => toggleMaximize();
    els.panel.querySelector('#ai-btn-dock').onclick = () => toggleDock();
    els.panel.querySelector('#ai-btn-min').onclick = () => minimizePanel();
    els.panel.querySelector('#ai-btn-close').onclick = () => closePanel();
    els.panel.querySelector('#ai-cfg-close').onclick = () => toggleDrawer(null);
    els.panel.querySelector('#ai-tools-close').onclick = () => toggleDrawer(null);
    els.panel.querySelector('#ai-cfg-save').onclick = () => saveConfig();
    els.panel.querySelector('#ai-cfg-test').onclick = () => testConfig();
    els.panel.querySelector('#ai-cfg-clear').onclick = () => clearApiKey();
    els.panel.querySelector('#ai-cfg-new-cid').onclick = () => {
      const next = genClientId();
      const inp = els.panel.querySelector('#ai-cfg-cid');
      if (inp) inp.value = next;
    };
    if (els.footCid) {
      els.footCid.onclick = () => copyText(state.clientId);
    }

    // 侧栏控制
    els.panel.querySelector('#ai-sb-backdrop').onclick = () => { state.sbOpen = false; applySidebarLayout(); };
    els.panel.querySelector('#ai-sb-refresh').onclick = () => loadRuns(false);
    els.panel.querySelector('#ai-sb-mode').onclick = () => { state.sbFloating = !state.sbFloating; applySidebarLayout(); savePrefs(); };
    els.panel.querySelector('#ai-sb-clear').onclick = () => confirmDeleteRuns([], tr('confirm.clear_all'), true);
    els.sbSearch.addEventListener('input', () => renderSidebar(true));
    els.sbStatus.addEventListener('change', () => renderSidebar(true));
    els.sbReset.onclick = () => { els.sbSearch.value = ''; els.sbStatus.value = 'all'; renderSidebar(true); };
    els.sbList.addEventListener('scroll', () => syncSidebarIndicator(true), { passive: true });
    els.panel.querySelector('#ai-sidebar').addEventListener('contextmenu', (e) => openCtxMenu(e, null));

    // 右键菜单项
    els.ctxMenu.querySelector('#ai-ctx-view').onclick = () => { const r = state.ctxTargetRun; closeCtxMenu(); if (r) openRunInResult(r, true); };
    els.ctxMenu.querySelector('#ai-ctx-reuse').onclick = () => {
      const r = state.ctxTargetRun; closeCtxMenu();
      if (r && r.prompt) { els.input.value = r.prompt; resizeTextarea(); els.input.focus(); }
    };
    els.ctxMenu.querySelector('#ai-ctx-del-one').onclick = () => {
      const r = state.ctxTargetRun; closeCtxMenu();
      if (r) confirmDeleteRuns([r.run_id], `${tr('confirm.del_one')}\n「${(r.display_title || r.prompt).slice(0, 36)}」`);
    };
    els.ctxMenu.querySelector('#ai-ctx-del-filt').onclick = () => {
      closeCtxMenu();
      const ids = getFilteredRuns().filter((r) => r.status !== 'working').map((r) => r.run_id);
      if (ids.length) confirmDeleteRuns(ids, tr('confirm.del_filtered', { n: ids.length }));
    };
    els.ctxMenu.querySelector('#ai-ctx-clear-all').onclick = () => { closeCtxMenu(); confirmDeleteRuns([], tr('confirm.clear_all'), true); };
    document.addEventListener('click', closeCtxMenu);

    // 分页与结果工具条
    els.panel.querySelector('#ai-tab-log').onclick = () => switchTab('log');
    els.panel.querySelector('#ai-tab-result').onclick = () => switchTab('result');
    els.panel.querySelector('#ai-tab-split').onclick = () => switchTab(state.activeTab === 'split' ? 'result' : 'split');
    els.panel.querySelector('#ai-res-prev').onclick = () => stepResult(-1);
    els.panel.querySelector('#ai-res-next').onclick = () => stepResult(1);
    els.panel.querySelector('#ai-res-copy').onclick = (e) => state.currentResult && copyText(state.currentResult.reply || '', e.currentTarget);
    els.panel.querySelector('#ai-res-print').onclick = () => {
      const ifr = els.resultVp.querySelector('iframe.ai-result-iframe');
      if (ifr && ifr.contentWindow) { try { ifr.contentWindow.focus(); ifr.contentWindow.print(); return; } catch (_) {} }
      window.print();
    };
    els.panel.querySelector('#ai-res-fs').onclick = () => {
      if (document.fullscreenElement === els.resultVp) document.exitFullscreen?.().catch(() => {});
      else els.resultVp.requestFullscreen?.().catch(() => {});
    };
    els.panel.querySelector('#ai-res-mode').onclick = () => {
      if (state.currentResult) { state.currentResult.showSource = !state.currentResult.showSource; renderResultPane(); }
    };
    els.panel.querySelector('#ai-res-open').onclick = () => {
      if (!state.currentResult) return;
      const emb = extractEmbeddedHtml(state.currentResult.reply || '');
      const html = emb
        ? injectHostThemeHtml(emb.html)
        : injectHostThemeHtml(`<!doctype html><html><head><meta charset="utf-8"><title>${esc(state.currentResult.display_title || 'Result')}</title><style>body{padding:20px;max-width:960px;margin:0 auto;line-height:1.6}table{border-collapse:collapse;width:100%}th,td{border:1px solid var(--border-color);padding:6px 8px}</style></head><body><h2>${esc(state.currentResult.prompt)}</h2>${renderMarkdown(state.currentResult.reply || '')}</body></html>`);
      const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }));
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    };
    els.panel.querySelector('#ai-res-dl').onclick = () => {
      if (!state.currentResult) return;
      const emb = extractEmbeddedHtml(state.currentResult.reply || '');
      const base = (state.currentResult.run_id || 'ai_result').replace(/[^a-zA-Z0-9_-]/g, '');
      if (emb) downloadFile(emb.html, `${base}.html`, 'text/html;charset=utf-8');
      else downloadFile(`# ${state.currentResult.prompt}\n\n${state.currentResult.reply || ''}`, `${base}.md`, 'text/markdown;charset=utf-8');
    };

    // 队列折叠与输入发送/插入/中止
    els.panel.querySelector('#ai-queue-head').onclick = () => { state.queueCollapsed = !state.queueCollapsed; renderQueue(); };
    els.sendBtn.onclick = () => submitCommand(els.input.value);
    els.stopBtn.onclick = () => stopStreaming();
    els.injectBtn.onclick = async () => {
      const txt = els.input.value.trim();
      if (!txt) return;
      els.input.value = '';
      resizeTextarea();
      const ok = await injectTextIntoActiveRun(txt);
      if (!ok) enqueueItem(txt);
    };

    els.input.addEventListener('input', () => { resetInputHist(); resizeTextarea(); });
    els.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        submitCommand(els.input.value);
        return;
      }
      if ((e.key === 'ArrowUp' || e.key === 'ArrowDown') && !e.shiftKey && !e.ctrlKey && !e.altKey) {
        const val = els.input.value;
        const pos = els.input.selectionStart ?? 0;
        if (e.key === 'ArrowUp') {
          if (state.inputHistIdx === -1 && val.slice(0, pos).includes('\n')) return;
          if (state.inputHistIdx === -1) {
            const snap = state.runs.map((r) => r.prompt).filter(Boolean).reverse();
            if (!snap.length) return;
            state.inputHistSnap = snap;
            state.inputHistDraft = val;
            state.inputHistIdx = snap.length - 1;
          } else if (state.inputHistIdx > 0) {
            state.inputHistIdx -= 1;
          } else return;
          e.preventDefault();
          els.input.value = state.inputHistSnap[state.inputHistIdx] || '';
          resizeTextarea();
        } else if (e.key === 'ArrowDown' && state.inputHistIdx !== -1) {
          e.preventDefault();
          if (state.inputHistIdx < state.inputHistSnap.length - 1) {
            state.inputHistIdx += 1;
            els.input.value = state.inputHistSnap[state.inputHistIdx] || '';
          } else {
            els.input.value = state.inputHistDraft;
            resetInputHist();
          }
          resizeTextarea();
        }
      }
    });

    // 代码块一键复制事件委托
    const onCodeCopy = (e) => {
      const btn = e.target.closest?.('.ai-code-copy');
      if (!btn) return;
      const code = btn.parentElement?.querySelector('pre code')?.textContent || '';
      copyText(code, btn);
    };
    els.messages.addEventListener('click', onCodeCopy);
    els.resultVp.addEventListener('click', onCodeCopy);
  }

  function syncContextPill() {
    if (!els.ctxPill) return;
    const ctx = getPageContext();
    els.ctxPill.textContent = ctx.module ? `${ctx.module}/${ctx.subpage || 'run'}` : (ctx.view || 'home');
  }

  function refreshI18n() {
    if (!els.panel) return;
    els.panel.querySelectorAll('[data-ai-t]').forEach((el) => { el.textContent = tr(el.getAttribute('data-ai-t')); });
    if (els.topBtn) { const lbl = els.topBtn.querySelector('.ai-btn-lbl'); if (lbl) lbl.textContent = tr('btn.ai'); }
    els.input.placeholder = tr('placeholder');
    els.sbSearch.placeholder = tr('sb.search');
    els.sendBtn.textContent = state.streaming ? tr('enqueue') : tr('send');
    els.stopBtn.textContent = tr('stop');
    els.injectBtn.textContent = tr('inject_now');
    if (state.config) applyConfigData(state.config);
    renderSidebar(true);
    renderQueue();
    if (state.currentResult) renderResultPane();
  }

  function boot() {
    mountUI();
    window.addEventListener('schedule:portal-context', syncContextPill);
    window.addEventListener('schedule:langchange', refreshI18n);
    window.addEventListener('schedule:themechange', () => {
      if (state.currentResult && extractEmbeddedHtml(state.currentResult.reply || '') && !state.currentResult.showSource) {
        renderResultPane();
      }
    });
    window.addEventListener('resize', () => { if (state.open) applyPanelGeometry(); });
    document.addEventListener('keydown', (e) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 'a') {
        e.preventDefault();
        togglePanel();
      } else if (e.key === 'Escape' && state.open && !state.streaming) {
        if (els.ctxMenu?.classList.contains('open')) closeCtxMenu();
        else closePanel();
      }
    });

    fetch('/api/ai/config').then((r) => r.json()).then(applyConfigData).catch(() => {});

    window.ScheduleAIAssistant = {
      open: openPanel,
      close: closePanel,
      toggle: togglePanel,
      send: (msg, opts = {}) => { openPanel(); return submitCommand(msg, opts); },
    };
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
