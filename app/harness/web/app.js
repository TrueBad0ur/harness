'use strict';
const storedTheme = localStorage.getItem('harness-theme');
let theme = storedTheme === 'dark' ? 'dark' : 'light';
let language = localStorage.getItem('harness-language') === 'ru' ? 'ru' : 'en';
document.documentElement.dataset.theme = theme;

const translations = {
  en: {
    sidebarIntro:'Local model. Visible process.', harnessProfile:'Harness profile', newChat:'＋ New chat', chats:'CHATS', savedChats:'Saved chats', checkingModel:'Checking model…', oneGenerationSlot:'1 generation slot', sections:'Sections', chatTab:'Chat', workshopTab:'Workshop', configureHarness:'Configure harness ↗', contextUsage:'Context usage', conversation:'Conversation', modelMessage:'Message to the model', promptPlaceholder:'Ask a question or give the agent a task…', enterSend:'Enter — send', shiftEnter:'· Shift + Enter — new line', stop:'■ Stop', send:'Send ↑', composerNote:'History is stored on the server · Tools operate only inside the workspace', howAgentWorks:'How your agent works', workshopDescription:'Change instructions, tools and access boundaries. Test the result in chat.', deleteProfile:'Delete profile', saveProfile:'Save profile', profiles:'PROFILES', newProfile:'＋ New profile', sharedSettings:'Settings are shared by all visitors. Changes apply to subsequently submitted messages.', instructions:'01 / INSTRUCTIONS', profileName:'Profile name', systemPrompt:'System prompt', systemPromptHint:'Sent before the history together with descriptions of enabled tools.', executionBudget:'02 / EXECUTION BUDGET', agentSteps:'Agent steps', responseTokens:'Response tokens', contextSize:'Context size', temperature:'Temperature', contextHint:'When context fills up, old turns are removed from the request as complete units. The full conversation remains in the database.', toolsAccess:'03 / TOOLS AND ACCESS', whatModelCanDo:'What the model can do', allowActions:'Allow actions', scopeHint:'Root: <code>workspace/</code> on the server. Scope restricts built-in file operations to an existing subfolder; <code>..</code> escapes and external links are rejected. HTTP does not use scope. For script execution, scope selects the file and working directory, but the script itself has web-container permissions and is not isolated by scope.', addTool:'＋ Add tool', toolHint:'A new tool is a name, description and scope over a selected operation. Write, HTTP and script operations are hidden from the model when “Allow actions” is disabled.', goToExperiment:'Go to experiment →', profile:'Profile', agent:'agent', model:'model', deleteChat:'Delete chat', emptyChats:'Your experiments will appear here.', workerBusy:'Worker busy', queued:'queued', queueWaiting:'In queue', workerIdle:'One worker · idle', reportFiles:'Build a report from files', inspectFiles:'Inspect file access', talkToModel:'Just talk to the model', talkPrompt:'Explain in simple terms how a language model differs from a program that uses its responses.', welcomeTitle:'From model response<br>to agent actions.', welcomeText:'Give the agent a task, watch its tool calls and change the rules in the workshop. The selected profile defines available actions.', defaultChatTitle:'Break an agent into actions', chooseProfile:'Choose a profile and start a chat', modelNoTools:'Model without tools', modelStep:'MODEL · STEP', running:'running…', failed:'error', complete:'complete', arguments:'ARGUMENTS', result:'RESULT', waitingResult:'Waiting for result…', completed:'Completed', error:'Error', cancelled:'Stopped', modelWorking:'Model working', workerWaiting:'Waiting for worker', steps:'steps', you:'YOU', runSettings:'Settings for this run', context:'Context', tokens:'tokens', droppedTurns:'old turns excluded', reconnecting:'Reconnecting…', unsaved:'Unsaved changes', profileSaved:'Profile saved', newProfileUnsaved:'New profile — save before use', removeTool:'Remove tool', remove:'Remove ×', modelName:'Name for the model', operation:'Operation', action:'action', description:'Description for the model', scopeFolder:'Scope · workspace subfolder', schema:'JSON argument schema', noTools:'No tools — the agent will respond like a plain model.', deleteChatConfirm:'Delete this chat with its entire history and tool calls? Files created on disk will remain.', chatDeleted:'Chat deleted.', newHarness:'New harness', maxTools:'A profile can contain at most 32 tools', profileSavedNext:'Profile saved. The next message will use the new settings.', profileSavedSelected:'Profile saved and selected for a new chat.', deleteProfileConfirm:'Delete profile “{name}”?', profileDeleted:'Profile deleted.', modelReady:'Model ready for requests', modelUnavailable:'Model unavailable or loading', noServer:'Cannot reach server', appLoadFailed:'Could not load the application: ', switchLanguage:'Switch language to Russian', lightTheme:'Switch to light theme', darkTheme:'Switch to dark theme'
  },
  ru: {
    sidebarIntro:'Локальная модель. Видимый процесс.', harnessProfile:'Профиль harness', newChat:'＋ Новый диалог', chats:'ДИАЛОГИ', savedChats:'Сохранённые диалоги', checkingModel:'Проверка модели…', oneGenerationSlot:'1 слот генерации', sections:'Разделы', chatTab:'Диалог', workshopTab:'Мастерская', configureHarness:'Настроить harness ↗', contextUsage:'Использование контекста', conversation:'Переписка', modelMessage:'Сообщение модели', promptPlaceholder:'Задай вопрос или поручи агенту задачу…', enterSend:'Enter — отправить', shiftEnter:'· Shift + Enter — новая строка', stop:'■ Остановить', send:'Отправить ↑', composerNote:'История сохраняется на сервере · Инструменты работают только внутри workspace', howAgentWorks:'Как работает твой агент', workshopDescription:'Меняй инструкции, инструменты и границы доступа. Проверяй результат в диалоге.', deleteProfile:'Удалить профиль', saveProfile:'Сохранить профиль', profiles:'ПРОФИЛИ', newProfile:'＋ Новый профиль', sharedSettings:'Настройки общие для всех посетителей. Изменения применяются к следующим отправленным сообщениям.', instructions:'01 / ИНСТРУКЦИИ', profileName:'Название профиля', systemPrompt:'Системный промпт', systemPromptHint:'Передаётся перед историей вместе с описаниями включённых инструментов.', executionBudget:'02 / БЮДЖЕТ ВЫПОЛНЕНИЯ', agentSteps:'Шагов агента', responseTokens:'Токенов на ответ', contextSize:'Размер контекста', temperature:'Температура', contextHint:'При заполнении контекста старые ходы исключаются из запроса целиком. Полная переписка остаётся в базе.', toolsAccess:'03 / ИНСТРУМЕНТЫ И ДОСТУП', whatModelCanDo:'Что модель может делать', allowActions:'Разрешить действия', scopeHint:'Корень: <code>workspace/</code> на сервере. Scope ограничивает встроенные файловые операции существующей подпапкой; выход через <code>..</code> и внешние ссылки отклоняется. Для HTTP scope не используется. У запуска скрипта scope выбирает файл и рабочую папку, но сам код скрипта имеет права web-контейнера и не изолирован этим scope.', addTool:'＋ Добавить инструмент', toolHint:'Новый инструмент — имя, описание и scope над выбранной операцией. Операции с записью, HTTP и запуском скриптов скрываются от модели, когда «Разрешить действия» выключено.', goToExperiment:'Перейти к эксперименту →', profile:'Профиль', agent:'агент', model:'модель', deleteChat:'Удалить диалог', emptyChats:'Здесь появятся твои эксперименты.', workerBusy:'Worker занят', queued:'в очереди', queueWaiting:'В очереди', workerIdle:'Один worker · свободен', reportFiles:'Собрать отчёт из файлов', inspectFiles:'Проверить доступ к файлам', talkToModel:'Просто поговорить с моделью', talkPrompt:'Объясни простыми словами, чем языковая модель отличается от программы, которая использует её ответы.', welcomeTitle:'От ответа модели<br>к действиям агента.', welcomeText:'Дай агенту задачу, наблюдай за вызовами инструментов и меняй правила в мастерской. Доступные действия определяет выбранный профиль.', defaultChatTitle:'Разберём агента на действия', chooseProfile:'Выбери профиль и начни диалог', modelNoTools:'Модель без инструментов', modelStep:'МОДЕЛЬ · ШАГ', running:'выполняется…', failed:'ошибка', complete:'выполнено', arguments:'АРГУМЕНТЫ', result:'РЕЗУЛЬТАТ', waitingResult:'Ожидание результата…', completed:'Завершено', error:'Ошибка', cancelled:'Остановлено', modelWorking:'Модель работает', workerWaiting:'Ожидает worker', steps:'шаг.', you:'ТЫ', runSettings:'Настройки этого запуска', context:'Контекст', tokens:'ток.', droppedTurns:'старых ходов вне запроса', reconnecting:'Восстанавливаю связь…', unsaved:'Есть несохранённые изменения', profileSaved:'Профиль сохранён', newProfileUnsaved:'Новый профиль — сохрани перед использованием', removeTool:'Удалить инструмент', remove:'Удалить ×', modelName:'Имя для модели', operation:'Операция', action:'действие', description:'Описание для модели', scopeFolder:'Scope · подпапка workspace', schema:'JSON-схема аргументов', noTools:'Инструментов нет — агент будет отвечать как обычная модель.', deleteChatConfirm:'Удалить диалог вместе со всей историей и вызовами инструментов? Созданные на диске файлы сохранятся.', chatDeleted:'Диалог удалён.', newHarness:'Новый harness', maxTools:'Не более 32 инструментов в профиле', profileSavedNext:'Профиль сохранён. Следующее сообщение использует новые настройки.', profileSavedSelected:'Профиль сохранён и выбран для нового диалога.', deleteProfileConfirm:'Удалить профиль «{name}»?', profileDeleted:'Профиль удалён.', modelReady:'Модель готова к запросам', modelUnavailable:'Модель недоступна или загружается', noServer:'Нет связи с сервером', appLoadFailed:'Не удалось загрузить приложение: ', switchLanguage:'Switch language to English', lightTheme:'Включить светлую тему', darkTheme:'Включить тёмную тему'
  }
};
const t = key => translations[language][key] ?? translations.en[key] ?? key;
const errorPairs = [
  ['Record not found', 'Запись не найдена'],
  ['At most 32 profiles are allowed', 'Допустимо не более 32 профилей'],
  ['Unknown mode', 'Неизвестный режим'],
  ['The 200-chat limit has been reached. Delete old chats.', 'Достигнут лимит 200 диалогов. Удалите старые диалоги.'],
  ['The last profile cannot be deleted. Create another profile first.', 'Нельзя удалить последний профиль. Сначала создайте другой.'],
  ['Stop the active request and wait for it to finish first.', 'Сначала остановите активный запрос и дождитесь завершения.'],
  ['Message must contain 1–12000 characters', 'Сообщение должно содержать от 1 до 12000 символов'],
  ['This chat already has an unfinished request', 'В этом диалоге уже есть незавершённый запрос'],
  ['The 100-message chat limit has been reached. Start a new chat.', 'Достигнут лимит 100 сообщений в диалоге. Начните новый диалог.'],
  ['The queue is full (16 requests)', 'Очередь заполнена (16 запросов)'],
  ['The request must originate from this site', 'Запрос должен исходить с этого сайта'],
  ['Invalid request size', 'Некорректный размер запроса'],
  ['Expected a JSON object', 'Ожидается JSON object'],
  ['Not found', 'Не найдено'],
  ['The current turn does not fit in context. Shorten the request/response limit or start a new chat.', 'Текущий ход не помещается в контекст. Уменьшите запрос/лимит ответа или начните новый диалог.'],
  ['Run stopped', 'Запуск остановлен'],
  ['The model returned an empty response', 'Модель вернула пустой ответ'],
  ['The server restarted during execution. You can submit the request again.', 'Сервер перезапущен во время выполнения. Запрос можно отправить повторно.']
];
function localizedError(message) {
  const direct = errorPairs.find(pair => pair[language === 'ru' ? 0 : 1] === message);
  if (direct) return direct[language === 'ru' ? 1 : 0];
  const profile = message.match(/^(?:The profile is used by|Профиль используется в диалогах:)\s*(\d+)/);
  if (profile) return language === 'ru' ? `Профиль используется в диалогах: ${profile[1]}. Сначала удалите эти диалоги.` : `The profile is used by ${profile[1]} chat(s). Delete those chats first.`;
  return message;
}
const $ = selector => document.querySelector(selector);
const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const clone = value => JSON.parse(JSON.stringify(value));
let state = {profiles: [], sessions: [], catalog: {}, directories: [], queue: []};
let session = null, jobs = [], source = null, streamJob = null, draft = null, draftId = null, loading = false;
let selection = 0;
const terminal = status => !['queued', 'running'].includes(status);

function updateThemeControl() {
  const button = $('#theme-toggle');
  if (!button) return;
  const label = theme === 'dark' ? t('lightTheme') : t('darkTheme');
  button.setAttribute('aria-label', label); button.title = label;
  button.firstElementChild.textContent = theme === 'dark' ? '☀' : '☾';
  document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#10131a' : '#f6f7fb';
}
function applyLanguage() {
  document.documentElement.lang = language;
  for (const node of document.querySelectorAll('[data-i18n]')) node.textContent = t(node.dataset.i18n);
  for (const node of document.querySelectorAll('[data-i18n-html]')) node.innerHTML = t(node.dataset.i18nHtml);
  for (const node of document.querySelectorAll('[data-i18n-placeholder]')) node.placeholder = t(node.dataset.i18nPlaceholder);
  for (const node of document.querySelectorAll('[data-i18n-aria-label]')) node.setAttribute('aria-label', t(node.dataset.i18nAriaLabel));
  const button = $('#language-toggle');
  button.textContent = language === 'en' ? 'RU' : 'EN';
  button.setAttribute('aria-label', t('switchLanguage')); button.title = t('switchLanguage');
  updateThemeControl();
}

async function api(path, body, method) {
  const response = await fetch('/api/' + path, method ? {method} : body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(localizedError(data.error || `HTTP ${response.status}`));
  return data;
}
function notify(message, error = false) {
  const node = $('#notice');
  node.textContent = message;
  node.classList.toggle('hidden', !message);
  node.classList.toggle('error', error);
}
function profileName(id) { return state.profiles.find(p => p.id === id)?.config.name || t('profile'); }
function sessionTitle(title) {
  return ['New chat', 'Новый диалог'].includes(title) ? (language === 'ru' ? 'Новый диалог' : 'New chat') : title;
}
function activeJob() { return jobs.find(job => !terminal(job.status)); }

function renderSidebar() {
  const previous = $('#new-profile').value;
  $('#new-profile').innerHTML = state.profiles.map(p => `<option value="${h(p.id)}">${h(p.config.name)}</option>`).join('');
  if (state.profiles.some(p => p.id === previous)) $('#new-profile').value = previous;
  $('#session-count').textContent = state.sessions.length;
  $('#sessions').innerHTML = state.sessions.map(s => `<div class="session-row"><button class="session-item ${s.id === session?.id ? 'selected' : ''}" data-session="${h(s.id)}"><span class="session-title">${h(sessionTitle(s.title))}</span><span class="session-meta">${s.mode === 'agent' ? '↳ ' + t('agent') : '○ ' + t('model')} · ${h(profileName(s.profile_id))}</span></button><button class="delete-chat" data-delete-session="${h(s.id)}" aria-label="${h(t('deleteChat'))}: ${h(sessionTitle(s.title))}" title="${h(t('deleteChat'))}">×</button></div>`).join('') || `<div class="empty-list">${h(t('emptyChats'))}</div>`;
  const running = state.queue.some(j => j.status === 'running');
  const waiting = state.queue.filter(j => j.status === 'queued').length;
  $('#queue-status').textContent = running ? `${t('workerBusy')}${waiting ? ` · ${t('queued')} ${waiting}` : ''}` : waiting ? `${t('queueWaiting')} ${waiting}` : t('workerIdle');
  $('#directories').innerHTML = state.directories.map(path => `<option value="${h(path)}"></option>`).join('');
}
async function refresh() {
  state = await api('state');
  if (session && !state.sessions.some(s => s.id === session.id)) {
    ++selection; closeStream(); session = null; jobs = [];
    localStorage.removeItem('harness-session');
    renderChat();
  }
  renderSidebar();
}
function setTab(editor) {
  $('#chat-view').classList.toggle('hidden', editor);
  $('#editor-view').classList.toggle('hidden', !editor);
  for (const [id, active] of [['chat-tab', !editor], ['editor-tab', editor]]) {
    $('#' + id).classList.toggle('active', active);
    $('#' + id).setAttribute('aria-selected', active);
  }
  if (editor && !draft) editProfile(session?.profile_id || state.profiles[0]?.id);
}

const examplePrompts = [
  ['reportFiles', 'List the workspace files, read project.txt and deployment.txt, then write report.md with the project name, purpose, host, port and health URL. Read report.md to verify, then stop and give a short final answer.'],
  ['inspectFiles', 'List the files available to you. Read project.txt and explain what this project does. Do not modify any files.'],
  ['talkToModel', null]
];
function examples() { return examplePrompts.map(([key, prompt]) => [t(key), prompt || t('talkPrompt')]); }
function welcome() {
  return `<div class="welcome"><div class="welcome-mark">[ h_ ]</div><h2>${t('welcomeTitle')}</h2><p>${h(t('welcomeText'))}</p><div class="suggestions">${examples().map(([title], index) => `<button class="suggestion" data-example="${index}">${h(title)}<span>↗</span></button>`).join('')}</div></div>`;
}
function summarize(job) {
  const steps = new Map(), errors = [];
  let context = null, done = null;
  for (const event of job.events) {
    const d = event.data;
    if (d.step && !steps.has(d.step)) steps.set(d.step, {content: '', calls: new Map()});
    const step = steps.get(d.step);
    if (event.kind === 'delta') step.content += d.content;
    if (event.kind === 'assistant') step.content = d.message.content || '';
    if (event.kind === 'tool_start') step.calls.set(d.id, {...d, pending: true});
    if (event.kind === 'tool_result') {
      const call = step.calls.get(d.id) || {name: d.name, arguments: '{}'};
      step.calls.set(d.id, {...call, result: d.result, pending: false});
    }
    if (event.kind === 'error') errors.push(d.message);
    if (event.kind === 'context') context = d;
    if (event.kind === 'done') done = d;
  }
  return {steps, errors, context, done};
}
function pretty(args) { try { return JSON.stringify(JSON.parse(args), null, 2); } catch { return args; } }
function renderChat() {
  const feed = $('#feed');
  const nearBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 100;
  const oldScroll = feed.scrollTop;
  const opened = new Set([...feed.querySelectorAll('details[open]')].map(n => n.dataset.key));
  let latestContext = null;
  $('#chat-title').textContent = session ? sessionTitle(session.title) : t('defaultChatTitle');
  $('#mode-label').textContent = session ? `${session.mode === 'agent' ? '↳ ' + t('agent') : '○ ' + t('modelNoTools')} · ${profileName(session.profile_id)}` : t('chooseProfile');
  feed.innerHTML = jobs.length ? jobs.map(job => {
    const summary = summarize(job);
    if (summary.context) latestContext = summary.context;
    const steps = [...summary.steps.entries()].map(([index, step]) => {
      const content = step.content ? `<div class="message assistant ${step.calls.size ? 'interim' : ''}"><div class="message-label"><span class="avatar">h_</span> ${t('modelStep')} ${index}</div><div class="message-content">${h(step.content)}</div></div>` : '';
      const calls = [...step.calls.entries()].map(([id, call]) => `<details class="tool-call ${call.result?.startsWith('ERROR:') ? 'error' : ''}" data-key="tool-${job.id}-${h(id)}"><summary>${h(call.name)}<span class="tool-state">${call.pending ? t('running') : call.result?.startsWith('ERROR:') ? t('failed') : t('complete')}</span></summary><div class="tool-caption">${t('arguments')}</div><pre>${h(pretty(call.arguments))}</pre><div class="tool-caption">${t('result')}</div><pre>${h(call.result || t('waitingResult'))}</pre></details>`).join('');
      return content + calls;
    }).join('');
    const config = job.config;
    const status = {complete: t('completed'), error: t('error'), cancelled: t('cancelled'), running: t('modelWorking'), queued: t('workerWaiting')}[job.status];
    const pending = !terminal(job.status) ? `<div class="pending">${h(status)}</div>` : '';
    const metrics = summary.done?.seconds !== undefined ? `${summary.done.steps ? `${summary.done.steps} ${t('steps')} · ` : ''}${summary.done.seconds.toFixed(2)} s` : '';
    return `<article class="turn"><div class="message user"><div class="message-label">${t('you')}</div><div class="message-content">${h(job.prompt)}</div></div>${steps}${summary.errors.map(error => `<div class="error-box">${h(localizedError(error))}</div>`).join('')}${pending}<div class="job-footer ${h(job.status)}"><span>${h(status)}</span><span>${metrics}</span></div><details class="snapshot" data-key="snapshot-${job.id}"><summary>${t('runSettings')} · ${h(config.name)}</summary><pre>${h(JSON.stringify({mode: job.mode, ...config}, null, 2))}</pre></details></article>`;
  }).join('') : welcome();
  for (const detail of feed.querySelectorAll('details')) if (opened.has(detail.dataset.key)) detail.open = true;
  if (latestContext) {
    $('#context-label').textContent = `${latestContext.tokens.toLocaleString(language)} / ${latestContext.limit.toLocaleString(language)} ${t('tokens')}${latestContext.dropped ? ` · ${t('droppedTurns')}: ${latestContext.dropped}` : ''}`;
    $('#context-progress').max = latestContext.limit;
    $('#context-progress').value = latestContext.tokens;
  } else {
    $('#context-label').textContent = `${t('context')}: ${language === 'ru' ? 'до 8 192' : 'up to 8,192'} ${t('tokens')}`;
    $('#context-progress').value = 0;
  }
  const busy = Boolean(activeJob()) || loading;
  $('#send').disabled = busy;
  $('#stop').classList.toggle('hidden', !activeJob());
  $('#prompt').disabled = loading;
  if (nearBottom) feed.scrollTop = feed.scrollHeight;
  else feed.scrollTop = oldScroll;
}
function closeStream() {
  if (source) source.close();
  source = null; streamJob = null;
}
function follow(job) {
  if (streamJob === job.id) return;
  closeStream();
  streamJob = job.id;
  source = new EventSource(`/api/jobs/${job.id}/stream`);
  source.onmessage = event => {
    const item = JSON.parse(event.data);
    if (job.events.some(e => e.id === item.id)) return;
    job.events.push(item);
    if (item.kind === 'start') job.status = 'running';
    if (item.kind === 'done') {
      job.status = item.data.status;
      closeStream();
      refresh().catch(error => notify(error.message, true));
    }
    renderChat();
  };
  source.onerror = () => {
    if (source) $('#queue-status').textContent = t('reconnecting');
  };
}
async function selectSession(id) {
  const ticket = ++selection;
  closeStream();
  const data = await api('sessions/' + id);
  if (ticket !== selection) return;
  session = data.session; jobs = data.jobs;
  localStorage.setItem('harness-session', id);
  setTab(false); renderSidebar(); renderChat();
  $('#feed').scrollTop = $('#feed').scrollHeight;
  if (activeJob()) follow(activeJob());
}
async function createSession() {
  const created = await api('sessions', {mode: 'agent', profile_id: $('#new-profile').value});
  await refresh();
  await selectSession(created.id);
  $('#prompt').focus();
}
async function send(event) {
  event.preventDefault();
  const text = $('#prompt').value.trim();
  if (!text || loading || activeJob()) return;
  loading = true; renderChat(); notify('');
  try {
    if (!session) await createSession();
    const job = await api(`sessions/${session.id}/messages`, {content: text});
    job.events = []; jobs.push(job);
    $('#prompt').value = '';
    await refresh();
    session.title = state.sessions.find(s => s.id === session.id)?.title || session.title;
    follow(job);
  } catch (error) { notify(error.message, true); }
  finally { loading = false; renderChat(); }
}

function markDirty() { $('#save-status').textContent = t('unsaved'); }
function renderProfiles() {
  $('#profiles').innerHTML = state.profiles.map(p => `<button class="profile-button ${p.id === draftId ? 'selected' : ''}" data-profile="${h(p.id)}">${h(p.config.name)}</button>`).join('');
}
function editProfile(id) {
  const profile = state.profiles.find(p => p.id === id) || state.profiles[0];
  if (!profile) return;
  draft = clone(profile.config); draftId = profile.id;
  renderEditor();
}
function renderEditor() {
  renderProfiles();
  $('#delete-profile').disabled = !draftId || state.profiles.length <= 1;
  for (const node of document.querySelectorAll('[data-config]')) {
    if (node.type === 'checkbox') node.checked = draft[node.dataset.config];
    else node.value = draft[node.dataset.config];
  }
  renderTools();
  $('#save-status').textContent = draftId ? t('profileSaved') : t('newProfileUnsaved');
}
function renderTools() {
  $('#tools').innerHTML = draft.tools.map((tool, index) => `<div class="tool-config"><div class="tool-config-header"><label class="switch-label"><input type="checkbox" data-tool-index="${index}" data-tool-key="enabled" ${tool.enabled ? 'checked' : ''}><strong>${h(tool.name)}</strong></label><button data-remove-tool="${index}" aria-label="${h(t('removeTool'))} ${h(tool.name)}">${t('remove')}</button></div><div class="tool-config-grid"><label>${t('modelName')}<input value="${h(tool.name)}" data-tool-index="${index}" data-tool-key="name" maxlength="48" spellcheck="false"></label><label>${t('operation')}<select data-tool-index="${index}" data-tool-key="handler">${Object.entries(state.catalog).map(([name, value]) => `<option value="${h(name)}" ${name === tool.handler ? 'selected' : ''}>${h(name)}${value.writes ? ` · ${t('action')}` : ''}</option>`).join('')}</select></label></div><label>${t('description')}<input class="tool-description" value="${h(tool.description)}" data-tool-index="${index}" data-tool-key="description" maxlength="1000"></label><label>${t('scopeFolder')}<input value="${h(tool.scope)}" list="directories" data-tool-index="${index}" data-tool-key="scope" spellcheck="false" ${state.catalog[tool.handler].uses_scope ? '' : 'disabled'}></label><details class="schema"><summary>${t('schema')}</summary><pre id="schema-${index}">${h(JSON.stringify(state.catalog[tool.handler].parameters, null, 2))}</pre></details></div>`).join('') || `<p class="hint">${h(t('noTools'))}</p>`;
}

$('#composer').addEventListener('submit', send);
$('#prompt').addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault(); $('#composer').requestSubmit();
  }
});
$('#new-chat').onclick = () => createSession().catch(error => notify(error.message, true));
$('#chat-tab').onclick = () => setTab(false);
$('#editor-tab').onclick = () => setTab(true);
$('#back-chat').onclick = () => setTab(false);
$('#profile-shortcut').onclick = () => { editProfile(session?.profile_id || $('#new-profile').value); setTab(true); };
$('#language-toggle').onclick = () => {
  language = language === 'en' ? 'ru' : 'en';
  localStorage.setItem('harness-language', language);
  applyLanguage(); renderSidebar(); renderChat();
  if (draft) renderEditor();
  modelStatus();
};
$('#theme-toggle').onclick = () => {
  theme = theme === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.theme = theme;
  localStorage.setItem('harness-theme', theme);
  updateThemeControl();
};
$('#stop').onclick = async () => {
  const job = activeJob();
  if (!job) return;
  $('#stop').disabled = true;
  try { await api(`jobs/${job.id}/cancel`, {}); }
  catch (error) { notify(error.message, true); }
  finally { $('#stop').disabled = false; }
};
$('#sessions').onclick = async event => {
  const deletion = event.target.closest('[data-delete-session]');
  if (deletion) {
    const id = deletion.dataset.deleteSession;
    if (!confirm(t('deleteChatConfirm'))) return;
    try {
      await api('sessions/' + id, undefined, 'DELETE');
      if (session?.id === id) {
        ++selection; closeStream(); session = null; jobs = [];
        localStorage.removeItem('harness-session');
      }
      await refresh(); renderChat(); notify(t('chatDeleted'));
    } catch (error) { notify(error.message, true); }
    return;
  }
  const button = event.target.closest('[data-session]');
  if (button) selectSession(button.dataset.session).catch(error => notify(error.message, true));
};
$('#feed').onclick = event => {
  const button = event.target.closest('[data-example]');
  if (button) { $('#prompt').value = examples()[Number(button.dataset.example)][1]; $('#prompt').focus(); }
};
$('#profiles').onclick = event => {
  const button = event.target.closest('[data-profile]');
  if (button) editProfile(button.dataset.profile);
};
$('#add-profile').onclick = () => {
  draft = clone(draft || state.profiles[0].config); draft.name = t('newHarness'); draftId = null;
  renderEditor(); $('#profile-name').focus();
};
$('#editor-view').addEventListener('input', event => {
  const node = event.target;
  if (node.dataset.config) {
    draft[node.dataset.config] = node.type === 'checkbox' ? node.checked : node.type === 'number' ? Number(node.value) : node.value;
    markDirty();
  }
  if (node.dataset.toolKey) {
    const index = Number(node.dataset.toolIndex), key = node.dataset.toolKey;
    const previousHandler = draft.tools[index].handler;
    draft.tools[index][key] = node.type === 'checkbox' ? node.checked : node.value;
    if (key === 'handler') {
      $('#schema-' + index).textContent = JSON.stringify(state.catalog[node.value].parameters, null, 2);
      node.closest('.tool-config').querySelector('[data-tool-key="scope"]').disabled = !state.catalog[node.value].uses_scope;
      if (draft.tools[index].description === state.catalog[previousHandler].description) {
        draft.tools[index].description = state.catalog[node.value].description;
        node.closest('.tool-config').querySelector('[data-tool-key="description"]').value = draft.tools[index].description;
      }
    }
    if (key === 'name') node.closest('.tool-config').querySelector('strong').textContent = node.value;
    markDirty();
  }
});
$('#tools').onclick = event => {
  const button = event.target.closest('[data-remove-tool]');
  if (button) { draft.tools.splice(Number(button.dataset.removeTool), 1); renderTools(); markDirty(); }
};
$('#add-tool').onclick = () => {
  if (draft.tools.length >= 32) return notify(t('maxTools'), true);
  let name = 'search_text', number = 2;
  while (draft.tools.some(t => t.name === name)) name = 'search_text_' + number++;
  draft.tools.push({name, handler: 'search_text', description: state.catalog.search_text.description, scope: '.', enabled: true});
  renderTools(); markDirty();
};
$('#save-profile').onclick = async () => {
  $('#save-profile').disabled = true;
  try {
    const saved = await api('profiles', {id: draftId, config: draft});
    await refresh(); draftId = saved.id; draft = clone(saved.config); renderEditor();
    $('#new-profile').value = saved.id;
    notify(session?.profile_id === saved.id ? t('profileSavedNext') : t('profileSavedSelected'));
  } catch (error) { notify(error.message, true); }
  finally { $('#save-profile').disabled = false; }
};
$('#delete-profile').onclick = async () => {
  if (!draftId || !confirm(t('deleteProfileConfirm').replace('{name}', draft.name))) return;
  try {
    await api('profiles/' + draftId, undefined, 'DELETE');
    await refresh(); editProfile(state.profiles[0].id);
    notify(t('profileDeleted'));
  } catch (error) { notify(error.message, true); }
};
async function modelStatus() {
  try {
    const model = await api('model');
    $('#model-name').textContent = model.name || 'Local model';
    $('#model-dot').className = 'dot ' + (model.ready ? 'ready' : 'offline');
    $('#model-status').textContent = model.ready ? t('modelReady') : t('modelUnavailable');
  } catch {
    $('#model-dot').className = 'dot offline';
    $('#model-status').textContent = t('noServer');
  }
}
async function boot() {
  try {
    applyLanguage();
    await refresh(); renderChat();
    const previous = localStorage.getItem('harness-session');
    if (previous && state.sessions.some(s => s.id === previous)) await selectSession(previous);
    else if (state.sessions.length) await selectSession(state.sessions[0].id);
    modelStatus();
    setInterval(() => refresh().catch(() => {}), 4000);
    setInterval(modelStatus, 12000);
  } catch (error) { notify(t('appLoadFailed') + error.message, true); }
}
boot();
