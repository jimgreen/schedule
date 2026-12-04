/* 南极秦岭站微电网调度平台 · DeepSeek + Agent Harness 交互式 AI 助手弹窗 */
(() => {
  'use strict';

  const PREFS_KEY = 'qinling_ai_assistant_prefs_v1';

  const AI_I18N = {
    'zh-CN': {
      'btn.ai': 'AI 助手',
      'title': '秦岭调度 AI 助手',
      'mode.deepseek': 'DeepSeek',
      'mode.local': '本地工具',
      'new_chat': '新对话',
      'del_chat': '删除会话',
      'settings': 'DeepSeek 配置',
      'tools': 'Harness 工具清单',
      'dock': '右侧停靠 / 浮窗',
      'minimize': '最小化',
      'close': '关闭',
      'placeholder': '输入调度指令或问题（Enter 发送，Shift+Enter 换行，Alt+A 开关）',
      'send': '发送',
      'stop': '停止',
      'empty.title': 'DeepSeek + Harness 工程调度助手',
      'empty.tools': '23 个 MCP 调度工具',
      'empty.safe': '高危控机二次审批',
      'empty.milp': '严格 MILP 真源求解',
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
      'step': '步骤',
      'del_confirm': '确认删除当前对话记录？',
      'col.tool': '工具名称',
      'col.risk': '分级',
      'col.desc': '能力说明',
      'risk.read': '只读',
      'risk.compute': '求解',
      'risk.write': '写配置',
      'risk.high': '高危控机',
      'risk.ui': '界面联动',
    },
    'en-US': {
      'btn.ai': 'AI Copilot',
      'title': 'Qinling AI Dispatch Copilot',
      'mode.deepseek': 'DeepSeek',
      'mode.local': 'Local Tools',
      'new_chat': 'New Chat',
      'del_chat': 'Delete Chat',
      'settings': 'DeepSeek Config',
      'tools': 'Harness Tools',
      'dock': 'Dock / Float',
      'minimize': 'Minimize',
      'close': 'Close',
      'placeholder': 'Ask or command dispatch tasks (Enter send, Shift+Enter newline, Alt+A toggle)',
      'send': 'Send',
      'stop': 'Stop',
      'empty.title': 'DeepSeek + Harness Dispatch Copilot',
      'empty.tools': '23 MCP Tools',
      'empty.safe': 'High-Risk Approval Gate',
      'empty.milp': 'Strict MILP True Source',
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
      'cfg.testing': 'Testing connection…',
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
      'step': 'Step',
      'del_confirm': 'Delete current session?',
      'col.tool': 'Tool',
      'col.risk': 'Risk',
      'col.desc': 'Description',
      'risk.read': 'Read',
      'risk.compute': 'Solve',
      'risk.write': 'Write',
      'risk.high': 'High-Risk',
      'risk.ui': 'UI Action',
    },
    'ru-RU': {
      'btn.ai': 'ИИ-помощник',
      'title': 'ИИ-диспетчер ст. Циньлин',
      'mode.deepseek': 'DeepSeek',
      'mode.local': 'Локально',
      'new_chat': 'Новый чат',
      'del_chat': 'Удалить чат',
      'settings': 'Настройки DeepSeek',
      'tools': 'Инструменты Harness',
      'dock': 'Закрепить / Окно',
      'minimize': 'Свернуть',
      'close': 'Закрыть',
      'placeholder': 'Введите запрос диспетчеризации (Enter — отправить, Alt+A — открыть)',
      'send': 'Отпр.',
      'stop': 'Стоп',
      'empty.title': 'ИИ-диспетчер DeepSeek + Harness',
      'empty.tools': '23 MCP инструмента',
      'empty.safe': 'Подтверждение опасных команд',
      'empty.milp': 'Строгий MILP',
      'cfg.title': 'Настройки DeepSeek и Harness',
      'cfg.key': 'API Key',
      'cfg.url': 'Base URL',
      'cfg.model': 'Модель',
      'cfg.steps': 'Макс. шагов',
      'cfg.test': 'Проверка',
      'cfg.save': 'Сохранить',
      'cfg.clear': 'Очистить',
      'cfg.key_ph': 'sk-... (пусто = текущий ключ)',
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
      'reasoning': 'Ход рассуждений',
      'running': 'Выполнение…',
      'step': 'Шаг',
      'del_confirm': 'Удалить текущий диалог?',
      'col.tool': 'Инструмент',
      'col.risk': 'Уровень',
      'col.desc': 'Описание',
      'risk.read': 'Чтение',
      'risk.compute': 'Расчёт',
      'risk.write': 'Запись',
      'risk.high': 'Опасно',
      'risk.ui': 'UI',
    },
  };

  function getLang() {
    return localStorage.getItem('qinling_lang') || document.documentElement.lang || 'zh-CN';
  }

  function tr(key) {
    const lang = getLang();
    const dict = AI_I18N[lang] || AI_I18N['zh-CN'];
    return dict[key] || AI_I18N['zh-CN'][key] || key;
  }

  function esc(str) {
    return String(str ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function toast(msg, type = 'info') {
    window.ScheduleTheme?.showToast?.(msg, type);
  }

  /* ==================== 轻量安全 Markdown + 高密度表格渲染器 ==================== */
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

      // 代码块
      if (/^```/.test(line.trim())) {
        const buf = [];
        i += 1;
        while (i < lines.length && !/^```/.test(lines[i].trim())) {
          buf.push(lines[i]);
          i += 1;
        }
        i += 1;
        out.push(`<pre><code>${esc(buf.join('\n'))}</code></pre>`);
        continue;
      }

      // Markdown 表格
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

      // 标题
      const hm = /^(#{1,4})\s+(.+)$/.exec(line);
      if (hm) {
        const lvl = Math.min(4, hm[1].length);
        out.push(`<h${lvl}>${inlineMd(hm[2])}</h${lvl}>`);
        i += 1;
        continue;
      }

      // 分割线
      if (/^\s*---+\s*$/.test(line)) {
        out.push('<hr>');
        i += 1;
        continue;
      }

      // 引用块
      if (/^\s*>\s?/.test(line)) {
        const qbuf = [];
        while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
          qbuf.push(lines[i].replace(/^\s*>\s?/, ''));
          i += 1;
        }
        out.push(`<blockquote>${qbuf.map(inlineMd).join('<br>')}</blockquote>`);
        continue;
      }

      // 无序列表
      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          items.push(`<li>${inlineMd(lines[i].replace(/^\s*[-*]\s+/, ''))}</li>`);
          i += 1;
        }
        out.push(`<ul>${items.join('')}</ul>`);
        continue;
      }

      // 有序列表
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

      // 段落
      const pbuf = [];
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^(#{1,4}\s|```|\s*[-*]\s+|\s*\d+\.\s+|\s*>\s?|\s*---+\s*$)/.test(lines[i]) &&
        !(lines[i].includes('|') && i + 1 < lines.length && /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1]))
      ) {
        pbuf.push(lines[i]);
        i += 1;
      }
      out.push(`<p>${pbuf.map(inlineMd).join('<br>')}</p>`);
    }

    return out.join('');
  }

  /* ==================== SSE 流式读取器（支持 POST + AbortSignal） ==================== */
  async function streamPostSSE(url, body, onEvent, signal) {
    const resp = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
      },
      body: JSON.stringify(body),
      signal,
    });
    if (!resp.ok) {
      let detail = `HTTP ${resp.status}`;
      try {
        const err = await resp.json();
        detail = err.detail || detail;
      } catch (_) {}
      throw new Error(detail);
    }
    if (!resp.body) throw new Error('浏览器不支持流式响应');

    const reader = resp.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    const flushFrame = (frame) => {
      const lines = frame.split(/\r?\n/);
      let eventName = 'message';
      const dataLines = [];
      for (const ln of lines) {
        if (ln.startsWith('event:')) eventName = ln.slice(6).trim();
        else if (ln.startsWith('data:')) dataLines.push(ln.slice(5).trim());
      }
      if (!dataLines.length) return;
      const raw = dataLines.join('\n');
      try {
        const parsed = JSON.parse(raw);
        onEvent(eventName, parsed);
      } catch (_) {
        onEvent(eventName, { text: raw });
      }
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split(/\r?\n\r?\n/);
      buffer = parts.pop() || '';
      for (const part of parts) {
        if (part.trim()) flushFrame(part);
      }
    }
    if (buffer.trim()) flushFrame(buffer);
  }

  /* ==================== AI 助手状态与组件挂载 ==================== */
  const state = {
    open: false,
    minimized: false,
    docked: false,
    streaming: false,
    abortCtrl: null,
    sessionId: null,
    sessions: [],
    config: null,
    tools: null,
    drawer: null, // null | 'settings' | 'tools'
    width: 496,
    height: 640,
    left: null,
    top: null,
  };

  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY) || 'null');
    if (saved && typeof saved === 'object') {
      state.docked = Boolean(saved.docked);
      if (Number(saved.width) >= 360) state.width = Math.min(900, Number(saved.width));
      if (Number(saved.height) >= 400) state.height = Math.min(920, Number(saved.height));
    }
  } catch (_) {}

  function savePrefs() {
    try {
      localStorage.setItem(
        PREFS_KEY,
        JSON.stringify({ docked: state.docked, width: state.width, height: state.height })
      );
    } catch (_) {}
  }

  function getPageContext() {
    const bridge = window.SchedulePortalBridge;
    if (bridge && typeof bridge.getContext === 'function') {
      return bridge.getContext();
    }
    return {
      view: 'home',
      module: null,
      subpage: null,
      solver: document.getElementById('global-solver')?.value || 'highs',
      lang: getLang(),
    };
  }

  function formatContextLabel(ctx) {
    if (!ctx) return 'home';
    if (ctx.module) return `${ctx.module}/${ctx.subpage || 'run'}`;
    return ctx.view || 'home';
  }

  function executeUiAction(action) {
    if (!action || !action.target) return;
    const bridge = window.SchedulePortalBridge;
    if (bridge && typeof bridge.navigate === 'function') {
      bridge.navigate(action.target);
      toast(action.label || action.target, 'info');
    } else if (action.target === 'refresh') {
      document.getElementById('btn-refresh')?.click();
    }
  }

  /* ==================== DOM 构建 ==================== */
  const SVG_SPARK =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.6L19.5 10.5l-5.6 1.9L12 18l-1.9-5.6-5.6-1.9 5.6-1.9L12 3z"/><path d="M19 3v3"/><path d="M20.5 4.5h-3"/></svg>';
  const SVG_PLUS =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>';
  const SVG_TRASH =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/></svg>';
  const SVG_WRENCH =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17v3h3l5.3-5.3a4 4 0 0 0 5.4-5.4l-2.3 2.3-2.1-2.1 2.4-2.2z"/></svg>';
  const SVG_GEAR =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.2a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.2a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3h.1a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.2a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8v.1a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.2a1.7 1.7 0 0 0-1.5 1z"/></svg>';
  const SVG_DOCK =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/></svg>';
  const SVG_MIN =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M5 12h14"/></svg>';
  const SVG_CLOSE =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>';

  const els = {};

  function mountUI() {
    // 1. 绑定顶栏入口按钮
    els.topBtn = document.getElementById('btn-ai-assist');
    if (els.topBtn) {
      els.topBtn.onclick = () => togglePanel();
    }

    // 2. 右下角最小化悬浮胶囊
    const fab = document.createElement('button');
    fab.type = 'button';
    fab.id = 'ai-assistant-fab';
    fab.className = 'ai-fab';
    fab.hidden = true;
    fab.innerHTML = `${SVG_SPARK}<span data-ai-t="btn.ai">${tr('btn.ai')}</span>`;
    fab.onclick = () => openPanel();
    document.body.appendChild(fab);
    els.fab = fab;

    // 3. 主弹窗 DOM
    const panel = document.createElement('aside');
    panel.id = 'ai-assistant-panel';
    panel.className = 'ai-panel';
    panel.hidden = true;
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', tr('title'));
    panel.innerHTML = `
      <div class="ai-resize-nw" id="ai-resize-nw" title="拖拽缩放"></div>
      <div class="ai-resize-w" id="ai-resize-w" title="拖拽调宽"></div>
      <header class="ai-head" id="ai-drag-handle">
        <div class="ai-head-left">
          <span class="ai-brand-icon" aria-hidden="true">${SVG_SPARK}</span>
          <span class="ai-title" data-ai-t="title">${tr('title')}</span>
          <span class="ai-mode-badge is-local" id="ai-mode-badge">${tr('mode.local')}</span>
        </div>
        <div class="ai-head-actions">
          <button type="button" class="ai-icon-btn" id="ai-btn-new" title="${tr('new_chat')}">${SVG_PLUS}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-del" title="${tr('del_chat')}">${SVG_TRASH}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-tools" title="${tr('tools')}">${SVG_WRENCH}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-cfg" title="${tr('settings')}">${SVG_GEAR}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-dock" title="${tr('dock')}">${SVG_DOCK}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-min" title="${tr('minimize')}">${SVG_MIN}</button>
          <button type="button" class="ai-icon-btn" id="ai-btn-close" title="${tr('close')}">${SVG_CLOSE}</button>
        </div>
      </header>

      <div class="ai-subbar">
        <select class="ai-select" id="ai-model-sel" title="DeepSeek Model">
          <option value="deepseek-chat">DeepSeek-V3</option>
          <option value="deepseek-reasoner">DeepSeek-R1</option>
        </select>
        <select class="ai-select ai-select-session" id="ai-session-sel" title="历史会话">
          <option value="">${tr('new_chat')}</option>
        </select>
        <span class="ai-ctx-pill" id="ai-ctx-pill">home</span>
      </div>

      <div class="ai-quickbar" id="ai-quickbar"></div>

      <div class="ai-drawer" id="ai-cfg-drawer" hidden>
        <div class="ai-drawer-head">
          <span class="ai-drawer-title" data-ai-t="cfg.title">${tr('cfg.title')}</span>
          <button type="button" class="ai-icon-btn" id="ai-cfg-close">${SVG_CLOSE}</button>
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
          <button type="button" class="ai-icon-btn" id="ai-tools-close">${SVG_CLOSE}</button>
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

      <div class="ai-messages" id="ai-messages"></div>

      <div class="ai-composer">
        <div class="ai-input-wrap">
          <textarea id="ai-input" class="ai-textarea" rows="1" placeholder="${tr('placeholder')}"></textarea>
          <button type="button" id="ai-send-btn" class="ai-send-btn">${tr('send')}</button>
        </div>
        <div class="ai-foot-meta">
          <span id="ai-foot-status">Harness Ready · MCP 23+1</span>
          <span id="ai-foot-usage">Alt+A</span>
        </div>
      </div>
    `;
    document.body.appendChild(panel);
    els.panel = panel;

    // 缓存常用子元素
    els.modeBadge = panel.querySelector('#ai-mode-badge');
    els.modelSel = panel.querySelector('#ai-model-sel');
    els.sessionSel = panel.querySelector('#ai-session-sel');
    els.ctxPill = panel.querySelector('#ai-ctx-pill');
    els.quickbar = panel.querySelector('#ai-quickbar');
    els.cfgDrawer = panel.querySelector('#ai-cfg-drawer');
    els.toolsDrawer = panel.querySelector('#ai-tools-drawer');
    els.messages = panel.querySelector('#ai-messages');
    els.input = panel.querySelector('#ai-input');
    els.sendBtn = panel.querySelector('#ai-send-btn');
    els.footStatus = panel.querySelector('#ai-foot-status');
    els.footUsage = panel.querySelector('#ai-foot-usage');

    // 绑定按钮事件
    panel.querySelector('#ai-btn-new').onclick = () => startNewChat();
    panel.querySelector('#ai-btn-del').onclick = () => deleteCurrentSession();
    panel.querySelector('#ai-btn-tools').onclick = () => toggleDrawer('tools');
    panel.querySelector('#ai-btn-cfg').onclick = () => toggleDrawer('settings');
    panel.querySelector('#ai-btn-dock').onclick = () => toggleDock();
    panel.querySelector('#ai-btn-min').onclick = () => minimizePanel();
    panel.querySelector('#ai-btn-close').onclick = () => closePanel();
    panel.querySelector('#ai-cfg-close').onclick = () => toggleDrawer(null);
    panel.querySelector('#ai-tools-close').onclick = () => toggleDrawer(null);

    panel.querySelector('#ai-cfg-save').onclick = () => saveConfig();
    panel.querySelector('#ai-cfg-test').onclick = () => testConfig();
    panel.querySelector('#ai-cfg-clear').onclick = () => clearApiKey();

    els.sessionSel.onchange = () => {
      const sid = els.sessionSel.value;
      if (!sid) startNewChat();
      else loadSessionMessages(sid);
    };

    els.sendBtn.onclick = () => {
      if (state.streaming) stopStreaming();
      else sendMessage(els.input.value);
    };

    els.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!state.streaming) sendMessage(els.input.value);
      }
    });
    els.input.addEventListener('input', () => {
      els.input.style.height = 'auto';
      els.input.style.height = `${Math.min(104, Math.max(36, els.input.scrollHeight))}px`;
    });

    initDragAndResize();
    applyPanelGeometry();
    renderEmptyState();
    syncContextPill();
  }

  /* ==================== 拖拽定位与缩放 ==================== */
  function applyPanelGeometry() {
    if (!els.panel) return;
    els.panel.classList.toggle('is-docked', state.docked);
    els.panel.querySelector('#ai-btn-dock')?.classList.toggle('is-active', state.docked);
    els.panel.style.width = `${state.width}px`;
    if (state.docked) {
      els.panel.style.height = '';
      els.panel.style.left = '';
      els.panel.style.top = '';
    } else {
      els.panel.style.height = `${Math.min(window.innerHeight - 60, state.height)}px`;
      if (state.left !== null && state.top !== null) {
        els.panel.style.left = `${Math.max(8, Math.min(window.innerWidth - 200, state.left))}px`;
        els.panel.style.top = `${Math.max(42, Math.min(window.innerHeight - 120, state.top))}px`;
        els.panel.style.right = 'auto';
        els.panel.style.bottom = 'auto';
      }
    }
  }

  function initDragAndResize() {
    const handle = els.panel.querySelector('#ai-drag-handle');
    handle.addEventListener('pointerdown', (e) => {
      if (state.docked || e.target.closest('button')) return;
      const rect = els.panel.getBoundingClientRect();
      const ox = e.clientX - rect.left;
      const oy = e.clientY - rect.top;
      const onMove = (ev) => {
        state.left = Math.max(6, Math.min(window.innerWidth - rect.width - 6, ev.clientX - ox));
        state.top = Math.max(40, Math.min(window.innerHeight - 80, ev.clientY - oy));
        els.panel.style.left = `${state.left}px`;
        els.panel.style.top = `${state.top}px`;
        els.panel.style.right = 'auto';
        els.panel.style.bottom = 'auto';
      };
      const onUp = () => {
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });

    const resizeW = els.panel.querySelector('#ai-resize-w');
    resizeW.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      const startX = e.clientX;
      const startW = els.panel.getBoundingClientRect().width;
      const onMove = (ev) => {
        const dx = startX - ev.clientX;
        state.width = Math.max(360, Math.min(window.innerWidth - 32, Math.round(startW + dx)));
        els.panel.style.width = `${state.width}px`;
      };
      const onUp = () => {
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        savePrefs();
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });

    const resizeNW = els.panel.querySelector('#ai-resize-nw');
    resizeNW.addEventListener('pointerdown', (e) => {
      if (state.docked) return;
      e.preventDefault();
      const rect = els.panel.getBoundingClientRect();
      const startX = e.clientX;
      const startY = e.clientY;
      const onMove = (ev) => {
        const nextW = Math.max(360, Math.min(window.innerWidth - 24, Math.round(rect.width + (startX - ev.clientX))));
        const nextH = Math.max(400, Math.min(window.innerHeight - 54, Math.round(rect.height + (startY - ev.clientY))));
        state.width = nextW;
        state.height = nextH;
        els.panel.style.width = `${nextW}px`;
        els.panel.style.height = `${nextH}px`;
      };
      const onUp = () => {
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        savePrefs();
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });
  }

  /* ==================== 开关、停靠与子抽屉 ==================== */
  function openPanel() {
    state.open = true;
    state.minimized = false;
    els.panel.hidden = false;
    els.fab.hidden = true;
    els.topBtn?.classList.add('is-open');
    syncContextPill();
    if (!state.config) loadConfigAndSessions();
    setTimeout(() => els.input?.focus(), 40);
  }

  function closePanel() {
    state.open = false;
    state.minimized = false;
    els.panel.hidden = true;
    els.fab.hidden = true;
    els.topBtn?.classList.remove('is-open');
  }

  function minimizePanel() {
    state.open = false;
    state.minimized = true;
    els.panel.hidden = true;
    els.fab.hidden = false;
    els.topBtn?.classList.remove('is-open');
  }

  function togglePanel() {
    if (state.open) closePanel();
    else openPanel();
  }

  function toggleDock() {
    state.docked = !state.docked;
    savePrefs();
    applyPanelGeometry();
  }

  function toggleDrawer(kind) {
    state.drawer = state.drawer === kind ? null : kind;
    els.cfgDrawer.hidden = state.drawer !== 'settings';
    els.toolsDrawer.hidden = state.drawer !== 'tools';
    els.panel.querySelector('#ai-btn-cfg').classList.toggle('is-active', state.drawer === 'settings');
    els.panel.querySelector('#ai-btn-tools').classList.toggle('is-active', state.drawer === 'tools');
    if (state.drawer === 'tools' && !state.tools) loadToolsCatalog();
  }

  /* ==================== 配置、会话与工具清单加载 ==================== */
  async function loadConfigAndSessions() {
    try {
      const [cfgRes, sessRes] = await Promise.all([
        fetch('/api/ai/config').then((r) => r.json()),
        fetch('/api/ai/sessions').then((r) => r.json()),
      ]);
      applyConfigData(cfgRes);
      renderSessionsSelect(sessRes.sessions || []);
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

    const statusEl = els.panel.querySelector('#ai-cfg-status');
    statusEl.className = `ai-cfg-status ${isDS ? 'is-ok' : ''}`;
    statusEl.textContent = isDS ? `${cfg.api_key_masked} (${cfg.key_source})` : '未配置 Key（本地工具模式）';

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
      btn.onclick = () => {
        if (!state.streaming) sendMessage(pb.prompt, pb.id, label);
      };
      els.quickbar.appendChild(btn);
    });
  }

  function renderSessionsSelect(list) {
    state.sessions = list;
    const cur = state.sessionId || '';
    els.sessionSel.innerHTML = `<option value="">+ ${esc(tr('new_chat'))}</option>`;
    list.forEach((s) => {
      const opt = document.createElement('option');
      opt.value = s.session_id;
      const rawTitle = String(s.title || s.session_id).trim();
      const shortTitle = rawTitle.length > 18 ? `${rawTitle.slice(0, 18)}…` : rawTitle;
      opt.textContent = `${shortTitle} (${s.message_count || 0})`;
      opt.title = rawTitle;
      if (s.session_id === cur) opt.selected = true;
      els.sessionSel.appendChild(opt);
    });
  }

  async function loadToolsCatalog() {
    try {
      const data = await fetch('/api/ai/tools').then((r) => r.json());
      state.tools = data.tools || [];
      els.panel.querySelector('#ai-tools-title').textContent = `${tr('tools')} (${data.count} · 高危 ${data.high_risk_count})`;
      const tbody = els.panel.querySelector('#ai-tools-tbody');
      tbody.innerHTML = state.tools
        .map((t) => {
          const rCls =
            t.risk_level === 'high_risk_control'
              ? 'r-high'
              : t.risk_level === 'write_config'
                ? 'r-write'
                : t.risk_level === 'read_only'
                  ? 'r-read'
                  : 'r-compute';
          const rLbl =
            t.risk_level === 'high_risk_control'
              ? tr('risk.high')
              : t.risk_level === 'write_config'
                ? tr('risk.write')
                : t.risk_level === 'ui_action'
                  ? tr('risk.ui')
                  : t.risk_level === 'read_only'
                    ? tr('risk.read')
                    : tr('risk.compute');
          return `<tr>
            <td title="${esc(t.name)}"><code>${esc(t.name)}</code></td>
            <td><span class="ai-risk-tag ${rCls}">${esc(rLbl)}</span></td>
            <td title="${esc(t.description || '')}">${esc((t.description || '').slice(0, 72))}</td>
          </tr>`;
        })
        .join('');
    } catch (e) {
      toast(e.message, 'danger');
    }
  }

  async function saveConfig() {
    const keyInput = els.panel.querySelector('#ai-cfg-key');
    const payload = {
      api_key: keyInput.value.trim() || null,
      base_url: els.panel.querySelector('#ai-cfg-url').value.trim(),
      model: els.panel.querySelector('#ai-cfg-model').value,
      max_steps: Number(els.panel.querySelector('#ai-cfg-steps').value) || 8,
    };
    const statusEl = els.panel.querySelector('#ai-cfg-status');
    try {
      const resp = await fetch('/api/ai/config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
      keyInput.value = '';
      applyConfigData(data);
      toast(tr('cfg.saved'), 'ok');
    } catch (e) {
      statusEl.className = 'ai-cfg-status is-err';
      statusEl.textContent = e.message;
    }
  }

  async function clearApiKey() {
    try {
      const data = await fetch('/api/ai/config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ clear_api_key: true }),
      }).then((r) => r.json());
      els.panel.querySelector('#ai-cfg-key').value = '';
      applyConfigData(data);
      toast('API Key 已清除', 'info');
    } catch (e) {
      toast(e.message, 'danger');
    }
  }

  async function testConfig() {
    const statusEl = els.panel.querySelector('#ai-cfg-status');
    statusEl.className = 'ai-cfg-status';
    statusEl.textContent = tr('cfg.testing');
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
      if (data.ok) {
        statusEl.className = 'ai-cfg-status is-ok';
        statusEl.textContent = `${tr('cfg.ok')} · ${data.model}`;
      } else {
        statusEl.className = 'ai-cfg-status is-err';
        statusEl.textContent = data.detail || '测试失败';
      }
    } catch (e) {
      statusEl.className = 'ai-cfg-status is-err';
      statusEl.textContent = e.message;
    }
  }

  /* ==================== 会话与消息渲染 ==================== */
  function renderEmptyState() {
    els.messages.innerHTML = `
      <div class="ai-empty">
        <div class="ai-empty-title">
          <span data-ai-t="empty.title">${tr('empty.title')}</span>
          <span style="font-family:var(--font-mono);color:var(--accent)">MCP 23+1</span>
        </div>
        <div class="ai-empty-metrics">
          <span class="ai-empty-pill" data-ai-t="empty.tools">${tr('empty.tools')}</span>
          <span class="ai-empty-pill" data-ai-t="empty.safe">${tr('empty.safe')}</span>
          <span class="ai-empty-pill" data-ai-t="empty.milp">${tr('empty.milp')}</span>
        </div>
      </div>
    `;
  }

  function startNewChat() {
    if (state.streaming) stopStreaming();
    state.sessionId = null;
    els.sessionSel.value = '';
    renderEmptyState();
    els.footUsage.textContent = 'Alt+A';
  }

  async function deleteCurrentSession() {
    if (!state.sessionId) {
      startNewChat();
      return;
    }
    const doDelete = async () => {
      try {
        await fetch(`/api/ai/sessions/${encodeURIComponent(state.sessionId)}`, { method: 'DELETE' });
        startNewChat();
        const sessRes = await fetch('/api/ai/sessions').then((r) => r.json());
        renderSessionsSelect(sessRes.sessions || []);
      } catch (e) {
        toast(e.message, 'danger');
      }
    };
    const modal = document.getElementById('confirm-modal');
    if (modal) {
      document.getElementById('modal-title').textContent = tr('del_chat');
      document.getElementById('modal-body').textContent = tr('del_confirm');
      modal.hidden = false;
      const cancelBtn = document.getElementById('modal-cancel');
      const okBtn = document.getElementById('modal-confirm');
      cancelBtn.focus();
      const close = () => { modal.hidden = true; cancelBtn.onclick = null; okBtn.onclick = null; };
      cancelBtn.onclick = close;
      okBtn.onclick = async () => { close(); await doDelete(); };
    } else if (window.confirm(tr('del_confirm'))) {
      await doDelete();
    }
  }

  async function loadSessionMessages(sessionId) {
    try {
      const data = await fetch(`/api/ai/sessions/${encodeURIComponent(sessionId)}`).then((r) => r.json());
      state.sessionId = sessionId;
      els.messages.innerHTML = '';
      const msgs = data.messages || [];
      let curTurn = null;
      for (const m of msgs) {
        if (m.role === 'user') {
          appendUserBubble(m.content);
          curTurn = null;
        } else if (m.role === 'assistant') {
          if (!curTurn) curTurn = createAssistantTurn();
          if (m.reasoning) curTurn.appendReasoning(m.reasoning);
          if (m.content) curTurn.appendContent(m.content);
        } else if (m.role === 'tool') {
          if (!curTurn) curTurn = createAssistantTurn();
          const meta = m.meta || {};
          const item = curTurn.addToolStart(m.tool_name || 'tool', {}, meta.risk_level || 'mcp');
          curTurn.finishTool(item, meta.ok !== false, meta.elapsed_ms || 0, meta.summary || '已完成');
        }
      }
      for (const apr of data.pending_approvals || []) {
        if (!curTurn) curTurn = createAssistantTurn();
        curTurn.addApprovalCard(apr);
      }
      if (!msgs.length) renderEmptyState();
      scrollToBottom();
    } catch (e) {
      toast(e.message, 'danger');
    }
  }

  function scrollToBottom() {
    els.messages.scrollTop = els.messages.scrollHeight;
  }

  function appendUserBubble(text) {
    els.messages.querySelector('.ai-empty')?.remove();
    const wrap = document.createElement('div');
    wrap.className = 'ai-msg role-user';
    wrap.innerHTML = `<div class="ai-bubble">${esc(text)}</div>`;
    els.messages.appendChild(wrap);
    scrollToBottom();
  }

  function createAssistantTurn() {
    els.messages.querySelector('.ai-empty')?.remove();
    const wrap = document.createElement('div');
    wrap.className = 'ai-msg role-assistant';

    const reasoningEl = document.createElement('details');
    reasoningEl.className = 'ai-reasoning';
    reasoningEl.hidden = true;
    reasoningEl.innerHTML = `<summary>${esc(tr('reasoning'))}</summary><div class="ai-reasoning-body"></div>`;

    const traceEl = document.createElement('div');
    traceEl.className = 'ai-trace-list';

    const bubbleEl = document.createElement('div');
    bubbleEl.className = 'ai-bubble ai-md';
    bubbleEl.hidden = true;

    const approvalHost = document.createElement('div');
    const actionsEl = document.createElement('div');
    actionsEl.className = 'ai-ui-actions';
    actionsEl.hidden = true;

    wrap.append(reasoningEl, traceEl, bubbleEl, approvalHost, actionsEl);
    els.messages.appendChild(wrap);

    let rawContent = '';
    let rawReasoning = '';
    let renderScheduled = false;

    const flushMarkdown = () => {
      renderScheduled = false;
      if (rawContent) {
        bubbleEl.hidden = false;
        bubbleEl.innerHTML = renderMarkdown(rawContent);
        scrollToBottom();
      }
    };

    return {
      appendReasoning(delta) {
        rawReasoning += delta;
        reasoningEl.hidden = false;
        reasoningEl.querySelector('.ai-reasoning-body').textContent = rawReasoning;
        scrollToBottom();
      },
      appendContent(delta) {
        rawContent += delta;
        if (!renderScheduled) {
          renderScheduled = true;
          requestAnimationFrame(flushMarkdown);
        }
      },
      flush() {
        flushMarkdown();
      },
      addToolStart(name, args, risk) {
        const det = document.createElement('details');
        det.className = 'ai-trace-item st-running';
        det.innerHTML = `
          <summary>
            <span class="ai-trace-dot"></span>
            <span class="ai-trace-name">${esc(name)}</span>
            <span class="ai-trace-sum">${esc(tr('running'))}</span>
            <span class="ai-trace-ms">…</span>
          </summary>
          <div class="ai-trace-args">${esc(JSON.stringify(args || {}, null, 2))}</div>
        `;
        det.dataset.risk = risk || '';
        traceEl.appendChild(det);
        scrollToBottom();
        return det;
      },
      finishTool(det, ok, elapsedMs, summary) {
        if (!det) return;
        det.classList.remove('st-running');
        det.classList.add(ok ? 'st-ok' : 'st-err');
        det.querySelector('.ai-trace-sum').textContent = summary || (ok ? 'OK' : 'Error');
        det.querySelector('.ai-trace-ms').textContent = elapsedMs ? `${elapsedMs}ms` : '';
        scrollToBottom();
      },
      addApprovalCard(apr) {
        const card = document.createElement('div');
        card.className = 'ai-approval-card';
        card.dataset.approvalId = apr.approval_id;
        card.innerHTML = `
          <div class="ai-approval-head">
            <span class="ai-approval-title">${esc(tr('approval.title'))}</span>
            <span class="ai-risk-tag r-high">${esc(tr('risk.high'))}</span>
          </div>
          <div class="ai-approval-meta">
            <span>${esc(tr('approval.tool'))}</span><code>${esc(apr.tool || apr.tool_name)}</code>
            <span>${esc(tr('approval.target'))}</span><span>${esc(apr.target || '—')}</span>
            <span>${esc(tr('approval.impact'))}</span><span>${esc(apr.impact || '—')}</span>
          </div>
          <div class="ai-approval-args">${esc(JSON.stringify(apr.arguments || {}, null, 2))}</div>
          <div class="ai-approval-actions">
            <button type="button" class="btn btn-xs ai-apr-cancel">${esc(tr('approval.cancel'))}</button>
            <button type="button" class="btn btn-danger btn-xs ai-apr-ok">${esc(tr('approval.confirm'))}</button>
          </div>
        `;
        const cancelBtn = card.querySelector('.ai-apr-cancel');
        const okBtn = card.querySelector('.ai-apr-ok');
        const handleDecision = (approved) => {
          cancelBtn.disabled = true;
          okBtn.disabled = true;
          submitApproval(apr.approval_id, approved, card);
        };
        cancelBtn.onclick = () => handleDecision(false);
        okBtn.onclick = () => handleDecision(true);
        approvalHost.appendChild(card);
        cancelBtn.focus();
        scrollToBottom();
      },
      addUiAction(action) {
        if (!action || !action.target) return;
        actionsEl.hidden = false;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'ai-ui-btn';
        btn.textContent = `↗ ${action.label || action.target}`;
        btn.onclick = () => executeUiAction(action);
        actionsEl.appendChild(btn);
        if (action.auto_open) executeUiAction(action);
        scrollToBottom();
      },
      showError(detail) {
        rawContent += `\n\n> **Error**: ${detail}`;
        flushMarkdown();
      },
    };
  }

  /* ==================== 发送对话与高危审批流式消费 ==================== */
  function setStreaming(flag) {
    state.streaming = flag;
    els.sendBtn.textContent = flag ? tr('stop') : tr('send');
    els.sendBtn.classList.toggle('is-stop', flag);
    els.quickbar.querySelectorAll('.ai-chip').forEach((b) => { b.disabled = flag; });
  }

  function stopStreaming() {
    state.abortCtrl?.abort();
    state.abortCtrl = null;
    setStreaming(false);
    els.footStatus.textContent = 'Stopped';
  }

  async function consumeHarnessStream(url, payload, turn) {
    const ctrl = new AbortController();
    state.abortCtrl = ctrl;
    setStreaming(true);
    let lastToolNode = null;

    try {
      await streamPostSSE(
        url,
        payload,
        (evName, data) => {
          if (evName === 'session' && data.session_id) {
            state.sessionId = data.session_id;
          } else if (evName === 'step_start') {
            els.footStatus.textContent = `${tr('step')} ${data.step}/${data.max_steps} · ${data.model || ''}`;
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
            const u = data.usage;
            if (u && u.total_tokens) {
              els.footUsage.textContent = `${u.total_tokens} tok`;
            }
            els.footStatus.textContent = data.status === 'awaiting_approval' ? tr('approval.title') : 'Harness Ready';
          }
        },
        ctrl.signal
      );
      turn.flush();
      // 刷新会话列表
      fetch('/api/ai/sessions')
        .then((r) => r.json())
        .then((d) => renderSessionsSelect(d.sessions || []))
        .catch(() => {});
    } catch (e) {
      if (e.name !== 'AbortError') {
        turn.showError(e.message || '请求失败');
        els.footStatus.textContent = 'Error';
      }
    } finally {
      state.abortCtrl = null;
      setStreaming(false);
    }
  }

  async function sendMessage(rawText, playbookId = null, displayLabel = null) {
    const text = String(rawText || '').trim();
    if (!text || state.streaming) return;
    if (!playbookId) {
      els.input.value = '';
      els.input.style.height = '36px';
    }
    appendUserBubble(displayLabel || text);
    const turn = createAssistantTurn();
    await consumeHarnessStream(
      '/api/ai/chat/stream',
      {
        message: text,
        session_id: state.sessionId,
        model: els.modelSel.value,
        playbook_id: playbookId,
        page_context: getPageContext(),
      },
      turn
    );
  }

  async function submitApproval(approvalId, approved, cardEl) {
    if (!state.sessionId || state.streaming) return;
    cardEl.classList.add(approved ? 'is-resolved' : 'is-rejected');
    const actBox = cardEl.querySelector('.ai-approval-actions');
    if (actBox) {
      actBox.innerHTML = `<span class="ai-risk-tag ${approved ? 'r-read' : 'r-write'}">${esc(
        approved ? tr('approval.done') : tr('approval.rejected')
      )}</span>`;
    }
    const turn = createAssistantTurn();
    await consumeHarnessStream(
      `/api/ai/sessions/${encodeURIComponent(state.sessionId)}/approve`,
      {
        approval_id: approvalId,
        approved: Boolean(approved),
        model: els.modelSel.value,
        page_context: getPageContext(),
      },
      turn
    );
  }

  /* ==================== 上下文同步、语言刷新与快捷键 ==================== */
  function syncContextPill() {
    if (!els.ctxPill) return;
    els.ctxPill.textContent = formatContextLabel(getPageContext());
  }

  function refreshI18n() {
    if (!els.panel) return;
    els.panel.querySelectorAll('[data-ai-t]').forEach((el) => {
      el.textContent = tr(el.getAttribute('data-ai-t'));
    });
    if (els.fab) {
      const sp = els.fab.querySelector('[data-ai-t="btn.ai"]');
      if (sp) sp.textContent = tr('btn.ai');
    }
    if (els.topBtn) {
      const lbl = els.topBtn.querySelector('.ai-btn-lbl');
      if (lbl) lbl.textContent = tr('btn.ai');
    }
    if (els.input) els.input.placeholder = tr('placeholder');
    if (els.sendBtn) els.sendBtn.textContent = state.streaming ? tr('stop') : tr('send');
    if (state.config) applyConfigData(state.config);
  }

  function boot() {
    mountUI();
    window.addEventListener('schedule:portal-context', syncContextPill);
    window.addEventListener('schedule:langchange', refreshI18n);
    document.addEventListener('keydown', (e) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 'a') {
        e.preventDefault();
        togglePanel();
      } else if (e.key === 'Escape' && state.open && !state.streaming) {
        closePanel();
      }
    });
    // 预取轻量配置态，同步顶栏状态点
    fetch('/api/ai/config')
      .then((r) => r.json())
      .then((cfg) => applyConfigData(cfg))
      .catch(() => {});

    window.ScheduleAIAssistant = {
      open: openPanel,
      close: closePanel,
      toggle: togglePanel,
      send: (msg, playbookId = null) => {
        openPanel();
        return sendMessage(msg, playbookId);
      },
    };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
