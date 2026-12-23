'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const node = (tag, text, className) => {
    const el = document.createElement(tag);
    if (text !== undefined && text !== null) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  };
  const state = { projects: [], project: null, agent: null, tab: 'messages', paused: false,
    filter: 'all', generation: 0, refreshing: false, detail: null, feedback: [], drafts: new Map() };
  let token = new URLSearchParams(location.hash.slice(1)).get('token');
  // The launch capability stays in this tab, never in URLs sent to the server or localStorage.
  try {
    if (token) sessionStorage.setItem('orchestrator-token', token);
    else token = sessionStorage.getItem('orchestrator-token');
  } catch (_) { /* In-memory access still works when browser storage is disabled. */ }
  if (location.hash.startsWith('#token=')) history.replaceState(null, '', location.pathname);

  async function api(path, answer) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
    const response = await fetch(path, { signal: controller.signal, method: answer === undefined ? 'GET' : 'POST',
      cache: 'no-store', credentials: 'omit', headers: { 'X-Orchestrator-Token': token || '',
        ...(answer === undefined ? {} : { 'Content-Type': 'application/json' }) },
      ...(answer === undefined ? {} : { body: JSON.stringify({ answer }) }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || '本地请求失败。');
    return data;
    } catch (error) {
      if (error.name === 'AbortError') throw new Error('本地服务响应超时，请刷新后重试提交回答。');
      throw error;
    } finally { clearTimeout(timeout); }
  }
  const LABELS = {
    "routing": "任务分发",
    "routing_decision": "自动分发决策",
    "coordination": "方向纠偏",
    "coordinator_guidance": "总指挥纠偏指令",
    "coordinator_guidance_delivered": "纠偏指令已投递",
    "not_started": "未开始",
    "starting": "启动中",
    "running": "运行中",
    "needs_input": "等待回答",
    "awaiting_review": "等待审核",
    "accepted": "已验收",
    "succeeded": "执行成功",
    "completed": "已完成",
    "failed": "失败",
    "lost": "已断开",
    "scope_violated": "超出授权范围",
    "timed_out": "已超时",
    "cancelling": "取消中",
    "cancelled": "已取消",
    "pending": "待处理",
    "answered": "已回答",
    "expired": "已过期",
    "closed": "已关闭",
    "rejected": "未通过",
    "unreviewed": "未审核",
    "not_required": "无需审核",
    "required": "待审核",
    "not_ready": "尚未进入审核",
    "not_accepted": "尚未验收",
    "repair_required": "需修复",
    "planning": "规划",
    "analysis": "分析",
    "discovery": "调查",
    "implementation": "实现",
    "testing": "测试",
    "validation": "验证",
    "review": "审核",
    "done": "完成",
    "queued": "排队中",
    "blocked": "等待处理",
    "complete": "完成",
    "active": "运行中",
    "agent_started": "智能体已启动",
    "worker_started": "执行智能体已启动",
    "worker_progress": "执行进度",
    "worker_finished": "执行智能体已结束",
    "input_tokens": "输入 Token",
    "output_tokens": "输出 Token",
    "total_tokens": "总 Token",
    "cached_input_tokens": "缓存输入 Token",
    "cache_read_tokens": "缓存读取 Token",
    "cache_creation_tokens": "缓存创建 Token",
    "total_cost_usd": "总费用（美元）",
    "cost_usd": "费用（美元）"
};
  const label = value => LABELS[value] || String(value || '未报告').replaceAll('_', ' ');
  const count = value => value === null || value === undefined ? '暂无数据' : Number(value).toLocaleString('zh-CN');
  const when = value => value ? new Date(value).toLocaleTimeString('zh-CN', { hour: 'numeric', minute: '2-digit' }) : '—';
  function ago(value) {
    if (!value) return '暂无活动';
    const seconds = Math.max(0, (Date.now() - new Date(value).getTime()) / 1000);
    return seconds < 60 ? '刚刚' : seconds < 3600 ? `${Math.floor(seconds / 60)} 分钟前` : seconds < 86400 ? `${Math.floor(seconds / 3600)} 小时前` : new Date(value).toLocaleDateString('zh-CN');
  }
  function elapsed(value) {
    if (value === null || value === undefined) return '—';
    const minutes = Math.floor(value / 60);
    return minutes < 1 ? '不足 1 分钟' : minutes < 60 ? `${minutes} 分钟` : `${Math.floor(minutes / 60)} 小时 ${minutes % 60} 分钟`;
  }
  function tone(item) { return item.attention_required ? 'amber' : item.active ? 'blue' : item.state === 'accepted' || item.completed ? 'green' : 'neutral'; }
  function dot(color) { const el = node('span', null, `dot ${color}`); el.setAttribute('aria-hidden', 'true'); return el; }
  function statusLabel(job) {
    const text = ({ needs_input: '待回答', awaiting_review: '待审核', accepted: '已验收', running: '运行中', lost: '已断开' })[job.state] || label(job.state);
    return job.resolved_by_job_id ? `${text}（后续已解决）` : text;
  }
  const reviewLabel = job => `${label(job.review_state)}${job.resolved_by_job_id ? '（历史记录）' : ''}`;
  function agentName(job) { return job.cli_agent || job.model || job.cli || job.job_id; }
  function metric(title, value, detail) {
    const el = node('div', null, 'metric');
    el.append(node('div', title, 'label'), node('strong', value));
    if (detail) el.append(node('small', detail));
    return el;
  }
  // Reconcile keyed controls in place so polling preserves keyboard focus and answer text.
  function reconcile(parent, items, key, create, update) {
    const existing = new Map([...parent.children].map(el => [el.dataset.key, el]));
    let cursor = parent.firstElementChild;
    for (const item of items) {
      const id = key(item);
      const el = existing.get(id) || create(item);
      el.dataset.key = id;
      update(el, item);
      if (el !== cursor) parent.insertBefore(el, cursor);
      cursor = el.nextElementSibling;
      existing.delete(id);
    }
    for (const el of existing.values()) el.remove();
  }
  const selectedProject = () => state.projects.find(project => project.id === state.project);
  function renderAgentNavigation(project) {
    const items = project ? [{ key: 'orchestrator', orchestrator: true }, ...project.jobs.map(job => ({ ...job, key: job.job_id }))] : [];
    $('agent-count').textContent = project ? project.jobs.length : 0;
    $('agent-navigation-empty').hidden = items.length > 0;
    $('agent-navigation-empty').textContent = project ? '此项目暂无智能体。' : '选择项目以查看智能体。';
    reconcile($('agent-navigation'), items, item => item.key, () => {
      const button = node('button', null, 'agent-nav-button'); button.type = 'button';
      const text = node('span', null, 'agent-nav-copy'); text.append(node('strong'), node('small'));
      button.append(dot('neutral'), text, node('span', null, 'agent-nav-status'));
      button.addEventListener('click', () => button.dataset.agentId ? selectAgent(button.dataset.agentId) : selectOrchestrator());
      return button;
    }, (button, item) => {
      const selected = item.orchestrator ? state.agent === null : state.agent === item.job_id;
      const questions = item.orchestrator ? project.pending_feedback.length : item.pending_questions.length;
      button.dataset.agentId = item.orchestrator ? '' : item.job_id;
      button.setAttribute('aria-current', String(selected));
      button.querySelector('.dot').className = `dot ${item.orchestrator ? questions ? 'amber' : 'neutral' : tone(item)}`;
      button.querySelector('strong').textContent = item.orchestrator ? '项目总览' : agentName(item);
      button.querySelector('small').textContent = item.orchestrator
        ? questions ? `${questions} 个项目问题待回答` : '全部智能体、计划与项目反馈'
        : item.current_work || item.role || '暂无进度更新';
      button.querySelector('.agent-nav-status').textContent = item.orchestrator ? questions ? '待回答' : '就绪' : statusLabel(item);
      button.setAttribute('aria-label', `${button.querySelector('strong').textContent}: ${button.querySelector('.agent-nav-status').textContent}. ${button.querySelector('small').textContent}`);
    });
  }
  function renderOverview() {
    const p = selectedProject();
    const selected = p?.jobs.find(job => job.job_id === state.agent) || null;
    $('project-count').textContent = state.projects.length;
    reconcile($('projects'), state.projects, item => item.id, item => {
      const button = node('button', null, 'project-button'); button.type = 'button';
      const title = node('div'); title.append(node('strong'), node('small'));
      button.append(dot('neutral'), title, node('span', null, 'count'));
      button.addEventListener('click', () => selectProject(item.id));
      return button;
    }, (button, item) => {
      button.setAttribute('aria-current', String(item.id === state.project));
      button.children[0].className = `dot ${tone(item)}`;
      button.querySelector('strong').textContent = item.name;
      button.querySelector('small').textContent = item.question_count ? `${item.question_count} 个问题待回答` : item.active ? `${item.active} 个运行中 · ${item.jobs.length} 个智能体` : `${item.jobs.length} 个智能体 · 历史记录`;
      button.querySelector('.count').textContent = item.jobs.length;
      button.title = `${item.name} · ${item.id}`;
    });
    renderAgentNavigation(p);
    $('project-title').textContent = selected ? agentName(selected) : p ? p.name : '你的项目';
    $('project-subtitle').textContent = selected
      ? `${selected.current_work || selected.role || '智能体任务'} · ${p.name}`
      : p ? `${p.jobs.length} 个智能体 · ${p.plans.length} 个计划 · 更新于 ${ago(p.updated_at)}` : '创建任务后，这里将显示任务和项目反馈。';
    $('filter').disabled = Boolean(selected);
    const health = $('health'); health.replaceChildren();
    if (selected) {
      const statusMetric = metric('智能体状态', statusLabel(selected), selected.role || '执行智能体');
      statusMetric.querySelector('strong').prepend(dot(tone(selected)));
      health.append(statusMetric, metric('当前阶段', label(selected.phase), selected.recent_message ? '已报告进度' : '暂无进度更新'), metric('已用时间', elapsed(selected.elapsed_seconds), selected.active ? '仍在运行' : '最近一次运行'), metric('变更文件', count(selected.changed_files), '相对于记录的基线'));
    } else if (p) {
      const healthMetric = metric('项目整体状态', p.attention_required ? '有问题待回答' : p.active ? '进行中' : p.completed ? '可查看历史记录' : '暂无运行中的任务', `${p.active} 个运行中 · ${p.question_count} 个问题`);
      healthMetric.querySelector('strong').prepend(dot(tone(p)));
      const total = p.jobs.length;
      const progressMetric = metric('验收进度', total ? `${Math.round(p.completed / total * 100)}%` : '—', `${total} 个智能体中 ${p.completed} 个已验收`);
      const progress = node('progress'); progress.max = total || 1; progress.value = p.completed; progress.setAttribute('aria-label', '审核后已验收的智能体');
      progressMetric.querySelector('strong').after(progress);
      health.append(healthMetric, progressMetric, metric('最近活动', ago(p.updated_at), '本地持久化记录'), metric('待审核队列', count(p.review_queue), `${p.failed} 次历史运行失败或超出范围`));
    }
    const rows = selected ? [selected] : p ? p.jobs.filter(j => state.filter === 'all' || state.filter === 'attention' && j.attention_required || state.filter === 'active' && j.active || state.filter === 'complete' && j.state === 'accepted') : [];
    $('agents-heading').textContent = selected ? '所选智能体任务' : `智能体（${rows.length}）`;
    $('table-empty').hidden = rows.length > 0;
    $('table-empty').textContent = !p ? '暂无项目，请创建任务或发起项目反馈。' : p.jobs.length ? '没有符合筛选条件的智能体。' : '此项目暂无执行任务，选择“项目总览”查看反馈。';
    reconcile($('agents'), rows, j => j.job_id, j => {
      const row = node('tr');
      for (let i = 0; i < 6; i++) row.append(node('td'));
      const button = node('button', null, 'agent-button'); button.type = 'button';
      button.append(dot('neutral'), node('span'));
      button.addEventListener('click', () => selectAgent(j.job_id));
      row.children[0].append(button, node('small'));
      for (let i = 1; i < 6; i++) row.children[i].append(node('span'), node('small'));
      row.children[5].className = 'state-cell';
      return row;
    }, (row, j) => {
      row.classList.toggle('selected', j.job_id === state.agent);
      const cells = row.children;
      const button = cells[0].querySelector('button');
      button.setAttribute('aria-pressed', String(j.job_id === state.agent));
      button.querySelector('.dot').className = `dot ${tone(j)}`;
      button.querySelector('span:last-child').textContent = agentName(j);
      cells[0].querySelector('small').textContent = j.role || '执行智能体';
      const values = [[j.cli || '已配置的 CLI', j.model || '已配置的模型'], [j.current_work || '暂无进度消息', `${count(j.changed_files)} 个文件 · 用量${j.usage ? '已报告' : '暂无数据'}`], [label(j.phase), j.recent_message ? '执行进度更新' : '等待更新'], [elapsed(j.elapsed_seconds), ''], [statusLabel(j), `审核：${reviewLabel(j)}`]];
      values.forEach(([primary, secondary], i) => { cells[i + 1].firstChild.textContent = primary; cells[i + 1].lastChild.textContent = secondary; });
      cells[5].firstChild.prepend(dot(tone(j)));
    });
  }
  function selectProject(id) {
    if (state.project === id) return;
    $('notice').textContent = '';
    state.project = id;
    const p = selectedProject();
    state.agent = null;
    state.feedback = []; clearInspector(); renderOverview(); loadDetail();
  }
  function selectAgent(id) {
    if (state.agent === id) return;
    $('notice').textContent = '';
    state.agent = id; clearInspector(); renderOverview(); loadDetail();
  }
  function selectOrchestrator() {
    $('notice').textContent = '';
    if (state.agent !== null) { state.agent = null; clearInspector(); renderOverview(); }
    setTab('messages'); loadDetail();
  }
  function clearInspector() {
    state.generation++; state.detail = null;
    ['timeline', 'questions', 'history', 'summary', 'files', 'tests', 'usage', 'stdout', 'stderr'].forEach(id => $(id).replaceChildren());
    $('detail-status').textContent = '正在加载本地详情…';
    $('inspector-title').textContent = state.agent ? '正在加载智能体…' : '项目总指挥';
    $('inspector-subtitle').textContent = selectedProject()?.name || '尚未选择项目';
  }
  function setTab(tab, focus = false) {
    state.tab = tab;
    for (const button of document.querySelectorAll('[data-tab]')) {
      const active = button.dataset.tab === tab;
      button.setAttribute('aria-selected', String(active)); button.tabIndex = active ? 0 : -1;
      $(`panel-${button.dataset.tab}`).hidden = !active;
      if (active && focus) button.focus();
    }
  }
  function renderTimeline(events) {
    $('timeline').replaceChildren();
    if (!events.length) { $('timeline').append(node('li', '暂无进度消息。', 'empty')); return; }
    for (const event of events.slice(-8)) {
      const item = node('li');
      const content = node('div');
      content.append(node('strong', label(event.phase || event.type)), node('p', event.message || event.question || (event.verdict ? `审核：${label(event.verdict)}` : event.state ? label(event.state) : event.source === 'worker' ? '执行进度更新' : '运行器生命周期事件')));
      item.append(node('time', when(event.at)), node('span', null, 'track'), content);
      $('timeline').append(item);
    }
  }
  function renderHistory(records) {
    const parent = $('history'); parent.replaceChildren();
    if (!records.length) return;
    parent.append(node('h3', '已回答及已关闭的问题'));
    for (const record of [...records].reverse()) {
      const article = node('article');
      article.append(node('small', `${record.source === 'orchestrator' ? '项目总指挥' : '执行智能体'} · ${label(record.state)} · ${when(record.answered_at || record.expired_at || record.created_at)}`), node('p', record.question), node('p', record.answer || '已关闭，未回答。'));
      parent.append(article);
    }
  }
  function questionRoute(q) {
    const prefix = `/api/projects/${state.project}`;
    return q.source === 'orchestrator' ? `${prefix}/feedback/${q.id}/answer` : `${prefix}/jobs/${state.agent}/questions/${q.id}/answer`;
  }
  function renderQuestions(records) {
    const parent = $('questions');
    const pendingKeys = new Set(records.map(questionRoute));
    // An answer from another tab never destroys a focused draft.
    const held = [...parent.children].filter(el => !pendingKeys.has(el.dataset.key) && el.contains(document.activeElement));
    for (const el of held) { el.querySelector('button').disabled = true; el.querySelector('.result').textContent = '此问题已结束，已保留你的草稿。'; }
    const existing = new Map([...parent.children].map(el => [el.dataset.key, el]));
    for (const q of records) {
      const route = questionRoute(q);
      let form = existing.get(route);
      if (!form) {
        form = node('form', null, 'question'); form.dataset.key = route;
        const header = node('div', null, 'question-header'); const heading = node('h3', '需要补充信息'); heading.prepend(dot('amber'));
        header.append(heading, node('time', when(q.created_at)));
        const source = `${q.source === 'orchestrator' ? '项目总指挥' : '执行智能体 · ' + ($('inspector-title').textContent)} · ${selectedProject()?.name || ''}`;
        const inputId = `answer-${q.source}-${q.id}`;
        const inputLabel = node('label', '你的回答'); inputLabel.htmlFor = inputId;
        const input = node('textarea'); input.id = inputId; input.name = 'answer'; input.required = true; input.maxLength = 60000;
        input.value = state.drafts.get(route) || '';
        input.addEventListener('input', () => state.drafts.set(route, input.value));
        const submit = node('button', '发送回答'); submit.type = 'submit';
        const result = node('p', '', 'result'); result.setAttribute('role', 'status');
        form.append(header, node('p', source, 'source-label'), node('p', q.question, 'question-text'));
        if (q.context) form.append(node('p', q.context, 'context'));
        form.append(inputLabel, input, submit, result);
        form.addEventListener('submit', async event => {
          event.preventDefault();
          if (!input.value.trim()) { result.textContent = '请先填写回答。'; input.focus(); return; }
          const answer = input.value; submit.disabled = true; result.textContent = '正在保存回答…';
          try {
            await api(route, answer); state.drafts.delete(route);
            result.textContent = '回答已保存，智能体可继续执行。'; input.readOnly = true;
            $('notice').textContent = '回答已保存到本机。';
            // Keep the successful form visible and focused until the next deliberate selection.
            form.dataset.answered = 'true'; form.querySelector('h3').textContent = '回答已保存';
            await refresh();
          } catch (error) { result.textContent = error.message; submit.disabled = false; }
        });
        parent.append(form);
      }
      existing.delete(route);
    }
    for (const form of existing.values()) if (!held.includes(form) && form.dataset.answered !== 'true') form.remove();
  }
  function renderInspector() {
    const p = selectedProject(); const j = state.detail;
    const isWorker = Boolean(state.agent);
    $('inspector-title').textContent = j ? agentName(j) : '项目总指挥';
    $('inspector-title').prepend(dot(j ? tone(j) : p?.pending_feedback.length ? 'amber' : 'neutral'));
    $('inspector-subtitle').textContent = `${j?.role || (isWorker ? '执行智能体' : '项目决策')} · ${p?.name || ''}`;
    $('local-logs').hidden = !j;
    $('detail-status').textContent = '';
    if (j) {
      renderTimeline(j.events);
      const filePanel = $('files'); filePanel.replaceChildren(node('p', j.files === null ? '无法获取此工作区的文件变更。' : `${j.files.length} 个文件相对于记录的基线发生变更。`));
      if (j.files?.length) { const list = node('ul'); j.files.forEach(file => list.append(node('li', file))); filePanel.append(list); }
      const tests = $('tests'); tests.replaceChildren(node('p', `审核：${reviewLabel(j)}`));
      const evidence = j.review?.tests || [];
      if (evidence.length) { const list = node('ul'); evidence.forEach(test => list.append(node('li', test))); tests.append(list, node('p', `记录人：${j.review.reviewer} · ${when(j.review.reviewed_at)}`, 'muted')); }
      else tests.append(node('p', '尚未记录独立测试证据，测试数量不会从日志推测。', 'muted'));
      const usage = $('usage'); usage.replaceChildren(node('p', j.usage ? '服务商最近报告的用量快照，可能不代表累计用量。' : '暂无用量，此 CLI 尚未报告 Token 或费用数据。', 'muted'));
      if (j.usage) { const list = node('dl'); Object.entries(j.usage).filter(([key]) => key !== 'provider_reported').forEach(([key, value]) => list.append(node('dt', label(key)), node('dd', count(value)))); usage.append(list); }
      $('stdout').textContent = j.logs.stdout || '暂无输出。'; $('stderr').textContent = j.logs.stderr || '暂无错误报告。';
      renderQuestions(j.questions.filter(q => q.state === 'pending').map(q => ({ ...q, source: 'worker' })));
      renderHistory(j.questions.filter(q => q.state !== 'pending'));
      const head = node('div', null, 'summary-head'); head.append(node('h3', '摘要'), node('small', `已用时间 ${elapsed(j.elapsed_seconds)}`));
      const grid = node('div', null, 'summary-grid');
      const tokens = j.usage?.total_tokens ?? (j.usage?.input_tokens !== undefined && j.usage?.output_tokens !== undefined ? j.usage.input_tokens + j.usage.output_tokens : null);
      grid.append(metric('变更文件', count(j.changed_files), '相对于基线'), metric('测试证据', evidence.length || '—', evidence.length ? '审核记录' : '未报告'), metric('Token 用量', count(tokens), j.usage?.total_cost_usd !== undefined ? `$${j.usage.total_cost_usd}` : '暂无费用数据'));
      $('summary').replaceChildren(head, grid);
    } else {
      $('timeline').replaceChildren(node('li', p?.pending_feedback.length ? '项目总指挥正在等待你的回答。' : '总指挥暂无待答问题。', 'empty'));
      for (const id of ['files', 'tests', 'usage']) $(id).replaceChildren(node('p', '选择执行智能体以查看详情。', 'muted'));
      renderQuestions(p?.pending_feedback || []); renderHistory(state.feedback);
      $('summary').replaceChildren();
    }
  }
  async function loadDetail() {
    const generation = ++state.generation;
    const project = state.project; const agent = state.agent;
    if (!project) { clearInspector(); $('detail-status').textContent = '请选择项目。'; return; }
    try {
      const data = await api(`/api/projects/${project}${agent ? '/jobs/' + agent : ''}`);
      if (generation !== state.generation) return;
      if (agent) state.detail = data;
      else { state.detail = null; state.feedback = data.feedback_history; const p = selectedProject(); if (p) p.pending_feedback = data.pending_feedback; }
      renderInspector();
    } catch (error) { if (generation === state.generation) $('detail-status').textContent = error.message; }
  }
  async function refresh() {
    if (state.refreshing) return;
    state.refreshing = true;
    try {
      const data = await api('/api/overview'); state.projects = data.projects;
      if (!selectedProject()) {
        state.project = state.projects[0]?.id || null;
        state.agent = null;
        clearInspector();
      } else if (state.agent && !selectedProject().jobs.some(j => j.job_id === state.agent)) {
        state.agent = null; clearInspector();
      }
      renderOverview(); await loadDetail();
      $('connection').replaceChildren(dot('green'), document.createTextNode(state.paused ? '刷新已暂停' : '已连接本机服务'));
      $('refresh-status').textContent = state.paused ? '已暂停自动刷新' : '每 2 秒刷新一次';
      if (data.unreadable_records) $('notice').textContent = `${data.unreadable_records} 条无法读取的本地记录已跳过。`;
    } catch (error) {
      $('notice').textContent = error.message;
      $('connection').replaceChildren(dot('amber'), document.createTextNode('无法连接本机服务'));
    } finally { state.refreshing = false; }
  }
  $('filter').addEventListener('change', event => { state.filter = event.target.value; renderOverview(); });
  $('pause').addEventListener('click', () => {
    state.paused = !state.paused; $('pause').setAttribute('aria-pressed', String(state.paused));
    $('pause').textContent = state.paused ? '恢复刷新' : '暂停刷新';
    $('refresh-status').textContent = state.paused ? '已暂停自动刷新' : '每 2 秒刷新一次';
    $('connection').replaceChildren(dot(state.paused ? 'neutral' : 'green'), document.createTextNode(state.paused ? '刷新已暂停' : '已连接本机服务'));
    if (!state.paused) refresh();
  });
  $('show-messages').addEventListener('click', () => setTab('messages', true));
  const tabs = [...document.querySelectorAll('[data-tab]')];
  tabs.forEach((button, index) => {
    button.addEventListener('click', () => setTab(button.dataset.tab));
    button.addEventListener('keydown', event => {
      const target = event.key === 'ArrowRight' ? (index + 1) % tabs.length : event.key === 'ArrowLeft' ? (index + tabs.length - 1) % tabs.length : event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : null;
      if (target !== null) { event.preventDefault(); setTab(tabs[target].dataset.tab, true); }
    });
  });
  function updateClock() { $('clock').textContent = new Date().toLocaleDateString('zh-CN', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }) + '\n' + when(new Date().toISOString()); }
  updateClock(); refresh();
  setInterval(() => { updateClock(); if (!state.paused) refresh(); }, 2000);
})();
