'use strict';
const storedTheme = localStorage.getItem('harness-theme');
let theme = storedTheme === 'dark' ? 'dark' : 'light';
let language = localStorage.getItem('harness-language') === 'ru' ? 'ru' : 'en';
document.documentElement.dataset.theme = theme;

const translations = {
  en: {
    sidebarIntro:'Local model. Visible process.', loadEarlier:'Load earlier messages', harnessProfile:'Harness profile', newChat:'+ New chat', chats:'CHATS', savedChats:'Saved chats', checkingModel:'Checking model…', oneGenerationSlot:'1 generation slot', sections:'Sections', chatTab:'Chat', workshopTab:'Workshop', internalsTab:'Internals', configureHarness:'Configure harness ↗', contextUsage:'Context usage', conversation:'Conversation', modelMessage:'Message to the model', promptPlaceholder:'Ask a question or give the agent a task…', enterSend:'Enter — send', shiftEnter:'· Shift + Enter — new line', stop:'■ Stop', send:'Send ↑', composerNote:'History is stored on the server · Tools operate only inside the workspace', howAgentWorks:'How your agent works', workshopDescription:'Change instructions, tools and access boundaries. Test the result in chat.', deleteProfile:'Delete profile', saveProfile:'Save profile', profiles:'PROFILES', newProfile:'+ New profile', sharedSettings:'Settings are shared by all visitors. Changes apply to subsequently submitted messages.', instructions:'01 / INSTRUCTIONS', profileName:'Profile name', systemPrompt:'System prompt', systemPromptHint:'Sent before the history together with descriptions of enabled tools.', executionBudget:'02 / EXECUTION BUDGET', agentSteps:'Agent steps', responseTokens:'Response tokens', contextSize:'Context size', temperature:'Temperature', contextHint:'When context fills up, old turns are removed from the request as complete units. The full conversation remains in the database.', toolsAccess:'03 / TOOLS AND ACCESS', whatModelCanDo:'What the model can do', allowActions:'Allow actions', scopeHint:'Root: <code>workspace/</code> on the server. Scope restricts built-in file operations to an existing subfolder; <code>..</code> escapes and external links are rejected. HTTP does not use scope. For script execution, scope selects the file and working directory, but the script itself has web-container permissions and is not isolated by scope.', addTool:'+ Add tool', toolHint:'A new tool is a name, description and scope over a selected operation. Write, HTTP and script operations are hidden from the model when “Allow actions” is disabled.', goToExperiment:'Go to experiment →', profile:'Profile', agent:'agent', model:'model', deleteChat:'Delete chat', emptyChats:'Your experiments will appear here.', workerBusy:'Worker busy', queued:'queued', queueWaiting:'In queue', workerIdle:'One worker · idle', reportFiles:'Build a report from files', inspectFiles:'Inspect file access', talkToModel:'Just talk to the model', talkPrompt:'Explain in simple terms how a language model differs from a program that uses its responses.', welcomeTitle:'From model response<br>to agent actions.', welcomeText:'Give the agent a task, watch its tool calls and change the rules in the workshop. The selected profile defines available actions.', defaultChatTitle:'Break an agent into actions', chooseProfile:'Choose a profile and start a chat', modelNoTools:'Model without tools', modelStep:'MODEL · STEP', running:'running…', failed:'error', complete:'complete', arguments:'ARGUMENTS', result:'RESULT', waitingResult:'Waiting for result…', completed:'Completed', error:'Error', cancelled:'Stopped', modelWorking:'Model working', workerWaiting:'Waiting for worker', steps:'steps', you:'YOU', runSettings:'Settings for this run', context:'Context', tokens:'tokens', droppedTurns:'old turns excluded', reconnecting:'Reconnecting…', unsaved:'Unsaved changes', profileSaved:'Profile saved', newProfileUnsaved:'New profile — save before use', removeTool:'Remove tool', remove:'Remove ×', modelName:'Name for the model', operation:'Operation', action:'action', description:'Description for the model', scopeFolder:'Scope · workspace subfolder', schema:'JSON argument schema', noTools:'No tools — the agent will respond like a plain model.', deleteChatConfirm:'Delete this chat with its entire history and tool calls? Files created on disk will remain.', chatDeleted:'Chat deleted.', newHarness:'New harness', maxTools:'A profile can contain at most 32 tools', profileSavedNext:'Profile saved. The next message will use the new settings.', profileSavedSelected:'Profile saved and selected for a new chat.', deleteProfileConfirm:'Delete profile “{name}”?', profileDeleted:'Profile deleted.', modelReady:'Model ready for requests', modelUnavailable:'Model unavailable or loading', noServer:'Cannot reach server', appLoadFailed:'Could not load the application: ', switchLanguage:'Switch language to Russian', lightTheme:'Switch to light theme', darkTheme:'Switch to dark theme'
  },
  ru: {
    sidebarIntro:'Локальная модель. Видимый процесс.', loadEarlier:'Загрузить более ранние сообщения', harnessProfile:'Профиль harness', newChat:'+ Новый диалог', chats:'ДИАЛОГИ', savedChats:'Сохранённые диалоги', checkingModel:'Проверка модели…', oneGenerationSlot:'1 слот генерации', sections:'Разделы', chatTab:'Диалог', workshopTab:'Мастерская', internalsTab:'Изнутри', configureHarness:'Настроить harness ↗', contextUsage:'Использование контекста', conversation:'Переписка', modelMessage:'Сообщение модели', promptPlaceholder:'Задай вопрос или поручи агенту задачу…', enterSend:'Enter — отправить', shiftEnter:'· Shift + Enter — новая строка', stop:'■ Остановить', send:'Отправить ↑', composerNote:'История сохраняется на сервере · Инструменты работают только внутри workspace', howAgentWorks:'Как работает твой агент', workshopDescription:'Меняй инструкции, инструменты и границы доступа. Проверяй результат в диалоге.', deleteProfile:'Удалить профиль', saveProfile:'Сохранить профиль', profiles:'ПРОФИЛИ', newProfile:'+ Новый профиль', sharedSettings:'Настройки общие для всех посетителей. Изменения применяются к следующим отправленным сообщениям.', instructions:'01 / ИНСТРУКЦИИ', profileName:'Название профиля', systemPrompt:'Системный промпт', systemPromptHint:'Передаётся перед историей вместе с описаниями включённых инструментов.', executionBudget:'02 / БЮДЖЕТ ВЫПОЛНЕНИЯ', agentSteps:'Шагов агента', responseTokens:'Токенов на ответ', contextSize:'Размер контекста', temperature:'Температура', contextHint:'При заполнении контекста старые ходы исключаются из запроса целиком. Полная переписка остаётся в базе.', toolsAccess:'03 / ИНСТРУМЕНТЫ И ДОСТУП', whatModelCanDo:'Что модель может делать', allowActions:'Разрешить действия', scopeHint:'Корень: <code>workspace/</code> на сервере. Scope ограничивает встроенные файловые операции существующей подпапкой; выход через <code>..</code> и внешние ссылки отклоняется. Для HTTP scope не используется. У запуска скрипта scope выбирает файл и рабочую папку, но сам код скрипта имеет права web-контейнера и не изолирован этим scope.', addTool:'+ Добавить инструмент', toolHint:'Новый инструмент — имя, описание и scope над выбранной операцией. Операции с записью, HTTP и запуском скриптов скрываются от модели, когда «Разрешить действия» выключено.', goToExperiment:'Перейти к эксперименту →', profile:'Профиль', agent:'агент', model:'модель', deleteChat:'Удалить диалог', emptyChats:'Здесь появятся твои эксперименты.', workerBusy:'Worker занят', queued:'в очереди', queueWaiting:'В очереди', workerIdle:'Один worker · свободен', reportFiles:'Собрать отчёт из файлов', inspectFiles:'Проверить доступ к файлам', talkToModel:'Просто поговорить с моделью', talkPrompt:'Объясни простыми словами, чем языковая модель отличается от программы, которая использует её ответы.', welcomeTitle:'От ответа модели<br>к действиям агента.', welcomeText:'Дай агенту задачу, наблюдай за вызовами инструментов и меняй правила в мастерской. Доступные действия определяет выбранный профиль.', defaultChatTitle:'Разберём агента на действия', chooseProfile:'Выбери профиль и начни диалог', modelNoTools:'Модель без инструментов', modelStep:'МОДЕЛЬ · ШАГ', running:'выполняется…', failed:'ошибка', complete:'выполнено', arguments:'АРГУМЕНТЫ', result:'РЕЗУЛЬТАТ', waitingResult:'Ожидание результата…', completed:'Завершено', error:'Ошибка', cancelled:'Остановлено', modelWorking:'Модель работает', workerWaiting:'Ожидает worker', steps:'шаг.', you:'ТЫ', runSettings:'Настройки этого запуска', context:'Контекст', tokens:'ток.', droppedTurns:'старых ходов вне запроса', reconnecting:'Восстанавливаю связь…', unsaved:'Есть несохранённые изменения', profileSaved:'Профиль сохранён', newProfileUnsaved:'Новый профиль — сохрани перед использованием', removeTool:'Удалить инструмент', remove:'Удалить ×', modelName:'Имя для модели', operation:'Операция', action:'действие', description:'Описание для модели', scopeFolder:'Scope · подпапка workspace', schema:'JSON-схема аргументов', noTools:'Инструментов нет — агент будет отвечать как обычная модель.', deleteChatConfirm:'Удалить диалог вместе со всей историей и вызовами инструментов? Созданные на диске файлы сохранятся.', chatDeleted:'Диалог удалён.', newHarness:'Новый harness', maxTools:'Не более 32 инструментов в профиле', profileSavedNext:'Профиль сохранён. Следующее сообщение использует новые настройки.', profileSavedSelected:'Профиль сохранён и выбран для нового диалога.', deleteProfileConfirm:'Удалить профиль «{name}»?', profileDeleted:'Профиль удалён.', modelReady:'Модель готова к запросам', modelUnavailable:'Модель недоступна или загружается', noServer:'Нет связи с сервером', appLoadFailed:'Не удалось загрузить приложение: ', switchLanguage:'Switch language to English', lightTheme:'Включить светлую тему', darkTheme:'Включить тёмную тему'
  }
};
const t = key => translations[language][key] ?? translations.en[key] ?? key;
const errorPairs = [
  ['Record not found', 'Запись не найдена'],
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

const internalsCopy = {
  en: {
    eyebrow:'AGENT SYSTEM / INTERNALS', title:'How the whole harness works',
    intro:'Follow one request through durable storage, model generation, policy modules, approval, tool execution and observability.',
    instruction:'Click the highlighted card. Its object will travel into the next card.',
    done:'The run is complete. Its conversation, policy decisions, timings and raw events are now available in Chat and Logs.',
    reset:'Reset', object:'DATA OBJECT', code:'CODE RUNNING AT THIS STEP',
    source:'Source', click:'Click to send →', inspect:'Click to inspect', waiting:'Waiting for data…',
    browser:'BROWSER', browserText:'Shows the UI. Sends HTTP to the harness.',
    harness:'HARNESS CORE', harnessText:'Queue, agent loop, context and module orchestration.',
    llama:'LLAMA.CPP', llamaText:'Model server. Formats prompts and parses tool syntax.',
    model:'QWEN MODEL', modelText:'Only receives tokens and predicts the next tokens.',
    modules:'MODULE PIPELINE', modulesText:'Firewall, approvals and analytics around calls.',
    tools:'PYTHON TOOLS', toolsText:'Run inside the long-lived web container; no per-job container.',
    storage:'SQLITE / LOGS', storageText:'Chats, jobs, continuations, approvals and events.',
    http:'HTTP / JSON', api:'OpenAI-style API', tokens:'prompt tokens ↔ generated tokens', branches:'HARNESS BRANCHES'
  },
  ru: {
    eyebrow:'СИСТЕМА АГЕНТА / ИЗНУТРИ', title:'Как целиком работает harness',
    intro:'Проследи один запрос через сохраняемую очередь, генерацию модели, policy-модули, подтверждение, tool execution и наблюдаемость.',
    instruction:'Нажми на подсвеченную карточку. Её объект перелетит в следующую карточку.',
    done:'Запуск завершён. Диалог, policy decisions, timings и raw events доступны во вкладках Диалог и Логи.',
    reset:'Сбросить', object:'ОБЪЕКТ ДАННЫХ', code:'КОД, КОТОРЫЙ РАБОТАЕТ НА ЭТОМ ЭТАПЕ',
    source:'Источник', click:'Нажми, чтобы отправить →', inspect:'Нажми, чтобы посмотреть', waiting:'Ожидает данные…',
    browser:'БРАУЗЕР', browserText:'Показывает UI. Отправляет HTTP-запрос в harness.',
    harness:'HARNESS CORE', harnessText:'Очередь, agent loop, context и оркестрация модулей.',
    llama:'LLAMA.CPP', llamaText:'Сервер модели. Формирует промпт и разбирает синтаксис tools.',
    model:'МОДЕЛЬ QWEN', modelText:'Только получает токены и предсказывает следующие токены.',
    modules:'MODULE PIPELINE', modulesText:'Firewall, approvals и analytics вокруг вызовов.',
    tools:'PYTHON TOOLS', toolsText:'Работают в постоянном web-контейнере; отдельного контейнера на job нет.',
    storage:'SQLITE / LOGS', storageText:'Диалоги, jobs, continuations, approvals и events.',
    http:'HTTP / JSON', api:'OpenAI-style API', tokens:'токены промпта ↔ сгенерированные токены', branches:'ВЕТКИ HARNESS'
  }
};
const approvalCopy = {
  en: {waiting:'Waiting for approval', title:'Action requires approval', reason:'WHY IT PAUSED',
       approve:'Approve once', alwaysAction:'Always allow this exact action', alwaysDomain:'Always allow this domain', approved:'Approved', approvedAction:'Exact action always allowed', approvedDomain:'Domain always allowed', scriptPreview:'SCRIPT CONTENT AT APPROVAL', scriptHash:'SHA256', truncated:'preview truncated', deny:'Deny', denied:'Denied', pending:'approval pending'},
  ru: {waiting:'Ожидает подтверждения', title:'Действие требует подтверждения', reason:'ПОЧЕМУ ОСТАНОВЛЕНО',
       approve:'Разрешить один раз', alwaysAction:'Всегда разрешать именно это действие', alwaysDomain:'Всегда разрешать этот домен', approved:'Разрешено', approvedAction:'Точное действие разрешено всегда', approvedDomain:'Домен разрешён всегда', scriptPreview:'СОДЕРЖИМОЕ СКРИПТА ПРИ ПОДТВЕРЖДЕНИИ', scriptHash:'SHA256', truncated:'предпросмотр обрезан', deny:'Отклонить', denied:'Отклонено', pending:'ожидает подтверждения'}
};
const moduleCopy = {
  en: {section:'04 / RUNTIME MODULES', title:'Approval, firewall and analytics',
       intro:'Modules run around model and tool calls. Disable one to remove it from the runtime pipeline.',
       approvals:'Require approval for actions', firewall:'Enable tool firewall', analytics:'Record detailed analytics',
       approvalRules:'Always-allowed actions', approvalRulesHint:'Created only by choosing “Always allow” on an approval prompt.',
       domainParameter:'domain', noApprovalRules:'No permanent approval rules.', removeRule:'Remove rule',
       allowlist:'HTTP domain allowlist · one per line',
       allowlistHint:'An empty list denies every HTTP request. Private and special-use addresses remain blocked.',
       secrets:'Block and redact secrets',
       injection:'Detect prompt injection in files', toolLimit:'Tool calls per job',
       httpLimit:'HTTP requests per job', scriptLimit:'Script runs per job'},
  ru: {section:'04 / RUNTIME-МОДУЛИ', title:'Подтверждения, firewall и analytics',
       intro:'Модули работают вокруг вызовов модели и tools. Отключение убирает модуль из runtime pipeline.',
       approvals:'Требовать подтверждение действий', firewall:'Включить firewall инструментов', analytics:'Записывать подробную аналитику',
       approvalRules:'Всегда разрешённые действия', approvalRulesHint:'Создаются только кнопкой «Всегда разрешать» в запросе подтверждения.',
       domainParameter:'домен', noApprovalRules:'Постоянных approval rules нет.', removeRule:'Удалить правило',
       allowlist:'Allowlist HTTP-доменов · по одному в строке',
       allowlistHint:'Пустой список запрещает все HTTP-запросы. Private и special-use адреса блокируются всегда.',
       secrets:'Блокировать и скрывать секреты',
       injection:'Обнаруживать prompt injection в файлах', toolLimit:'Tool calls на один job',
       httpLimit:'HTTP-запросов на один job', scriptLimit:'Запусков скриптов на один job'}
};
const logsCopy = {
  en: {tab:'Logs', eyebrow:'OBSERVABILITY / CHAT LOGS', intro:'Every model request, tool call, policy decision and approval for this chat.',
       empty:'Choose or create a chat to inspect its logs.', jobs:'Jobs', modelCalls:'Model calls', toolCalls:'Tool calls',
       promptTokens:'Prompt tokens', completionTokens:'Completion tokens', totalTime:'Total time', approvals:'Approvals',
       policyEvents:'Policy events', errors:'Errors', rawEvent:'Raw event JSON', runConfig:'Run configuration',
       queueTime:'Queue', duration:'Duration', firstToken:'first token', speed:'tok/s', bytes:'result bytes', noEvents:'No events recorded yet.'},
  ru: {tab:'Логи', eyebrow:'НАБЛЮДАЕМОСТЬ / ЛОГИ ДИАЛОГА', intro:'Все запросы к модели, вызовы инструментов, решения policy и подтверждения этого диалога.',
       empty:'Выбери или создай диалог, чтобы посмотреть его логи.', jobs:'Задачи', modelCalls:'Вызовы модели', toolCalls:'Tool calls',
       promptTokens:'Токены промпта', completionTokens:'Токены ответа', totalTime:'Общее время', approvals:'Подтверждения',
       policyEvents:'События policy', errors:'Ошибки', rawEvent:'Полный JSON события', runConfig:'Конфигурация запуска',
       queueTime:'Очередь', duration:'Длительность', firstToken:'первый токен', speed:'ток/с', bytes:'байт результата', noEvents:'Событий пока нет.'}
};

const internalsSteps = [
  {
    actor:{en:'BROWSER',ru:'БРАУЗЕР'}, title:{en:'1. Submit a job',ru:'1. Создание job'},
    text:{en:'The browser sends your message to the harness API. It never talks to Qwen directly.',ru:'Браузер отправляет сообщение в API harness. Напрямую с Qwen он не общается.'},
    payload:{en:'POST /api/sessions/abc/messages\n{ "content": "Fetch Tokyo weather" }',ru:'POST /api/sessions/abc/messages\n{ "content": "Получи погоду в Токио" }'},
    source:'web/app.js · send()', code:"const job = await api(\n  `sessions/${session.id}/messages`,\n  {content: text}\n)"
  },
  {
    actor:{en:'SQLITE QUEUE',ru:'ОЧЕРЕДЬ SQLITE'}, title:{en:'2. Snapshot and queue',ru:'2. Snapshot и очередь'},
    text:{en:'SQLite stores the prompt plus a snapshot of the selected profile. Later Workshop edits cannot change a job already submitted.',ru:'SQLite сохраняет сообщение и snapshot выбранного профиля. Последующие изменения в Мастерской не меняют уже отправленный job.'},
    payload:{en:'job #81\nstatus = "queued"\nconfig = { tools, modules, limits }',ru:'job #81\nstatus = "queued"\nconfig = { tools, modules, limits }'},
    source:'store.py · submit()', code:"INSERT INTO jobs(\n  session_id, prompt, mode, config, created\n) VALUES (?,?,?,?,?)\nevent(job_id, 'queued', {})"
  },
  {
    actor:{en:'WORKER',ru:'WORKER'}, title:{en:'3. Claim and build context',ru:'3. Claim и сборка context'},
    text:{en:'The single worker claims one job, loads full chat history, appends the new user turn and drops only complete old turns if the token budget is full.',ru:'Единственный worker забирает job, загружает полную историю, добавляет новый user turn и при нехватке токенов удаляет только целые старые ходы.'},
    payload:{en:'system + fitted history + new user turn\n401 / 8192 tokens · dropped 0',ru:'system + подходящая история + новый user turn\n401 / 8192 токенов · dropped 0'},
    source:'engine.py · Worker.process() / fit_context()', code:"job = store.claim()\nrequest, count, dropped = fit_context(\n  [system, *messages], context_tokens, max_tokens\n)"
  },
  {
    actor:{en:'LLAMA.CPP',ru:'LLAMA.CPP'}, title:{en:'4. JSON becomes model tokens',ru:'4. JSON становится токенами'},
    text:{en:'Harness sends messages and tool schemas to the OpenAI-compatible API. llama.cpp applies Qwen’s chat template and turns them into one token sequence.',ru:'Harness отправляет messages и tool schemas в OpenAI-compatible API. llama.cpp применяет chat template Qwen и превращает их в одну последовательность токенов.'},
    payload:{en:'messages + tools\n        ↓ Qwen template\n<tools>…</tools> <|im_start|>user …',ru:'messages + tools\n        ↓ Qwen template\n<tools>…</tools> <|im_start|>user …'},
    source:'agent.py · complete() / llama.cpp --jinja', code:"payload = {\n  'messages': messages, 'tools': tools,\n  'tool_choice': 'auto', 'stream': True\n}\nPOST /v1/chat/completions"
  },
  {
    actor:{en:'QWEN MODEL',ru:'МОДЕЛЬ QWEN'}, title:{en:'5. Model predicts a tool call',ru:'5. Модель предсказывает tool call'},
    text:{en:'Qwen only predicts tokens. It can generate special tool-call syntax, but it still cannot access files, networks or Python by itself.',ru:'Qwen только предсказывает токены. Она может сгенерировать специальный синтаксис tool call, но сама не получает доступ к файлам, сети или Python.'},
    payload:{en:'<tool_call>\n<function=http_request>\n<parameter=url>https://api.example.com</parameter>\n</function>\n</tool_call>',ru:'<tool_call>\n<function=http_request>\n<parameter=url>https://api.example.com</parameter>\n</function>\n</tool_call>'},
    source:'Qwen generated output', code:"# Conceptually: next-token prediction only\n<tool_call>\n  <function=http_request> ...\n</tool_call>\n# No HTTP request happened yet"
  },
  {
    actor:{en:'LLAMA → HARNESS',ru:'LLAMA → HARNESS'}, title:{en:'6. Syntax becomes tool_calls JSON',ru:'6. Синтаксис становится tool_calls JSON'},
    text:{en:'llama.cpp parses the generated syntax into structured API JSON. Harness collects streamed fragments from tool_calls; it never greps normal assistant text.',ru:'llama.cpp разбирает сгенерированный синтаксис в структурированный API JSON. Harness собирает фрагменты из tool_calls и не делает grep по обычному тексту ответа.'},
    payload:{en:'{ "name": "http_request",\n  "arguments": "{\\"url\\":\\"https://api.example.com\\",…}" }',ru:'{ "name": "http_request",\n  "arguments": "{\\"url\\":\\"https://api.example.com\\",…}" }'},
    source:'agent.py · complete()', code:"for call in delta.get('tool_calls', []):\n  current = calls.setdefault(call['index'], ...)\n  current['function']['arguments'] += fragment"
  },
  {
    actor:{en:'FIREWALL MODULE',ru:'МОДУЛЬ FIREWALL'}, title:{en:'7. Policy runs before the tool',ru:'7. Policy до запуска tool'},
    text:{en:'ModulePipeline runs removable modules in registry order. Firewall masks recognized secrets in user messages before model context assembly, then checks tool arguments, limits, the HTTP allowlist and globally routable addresses before execution. Tool-argument secrets are starred in persisted events and later context.',ru:'ModulePipeline запускает подключаемые модули в порядке registry. Firewall скрывает найденные секреты user message до сборки model context, затем проверяет аргументы tool, лимиты, HTTP allowlist и глобально маршрутизируемые адреса до выполнения. Секреты tool arguments заменяются звёздочками в events и последующем context.'},
    payload:{en:'decision = { "action": "allow" }\n# or: policy_denied + arguments = "********"',ru:'decision = { "action": "allow" }\n# или: policy_denied + arguments = "********"'},
    source:'modules/base.py / modules/firewall.py', code:"safe_response = modules.sanitize_response(response)\ndecision = modules.before_tool(context)\n# rejects non-global HTTP addresses"
  },
  {
    actor:{en:'APPROVAL MODULE',ru:'МОДУЛЬ APPROVAL'}, title:{en:'8. Side effects may pause durably',ru:'8. Действие может остановиться'},
    text:{en:'Reads continue immediately. Mutating or external calls pause unless an exact-action or HTTP-domain rule matches. Approve once, deny, or persist the exact handler plus arguments. Script rules also pin SHA256, and the approval card shows its content.',ru:'Чтение продолжается сразу. Изменяющие и внешние вызовы останавливаются, если не совпало правило точного действия или HTTP-домена. Можно разрешить один раз, отклонить или сохранить handler с точными аргументами. Для скрипта правило также фиксирует SHA256, а карточка показывает содержимое.'},
    payload:{en:'status = "waiting_approval"\nrule = { handler, arguments, fingerprint? }',ru:'status = "waiting_approval"\nrule = { handler, arguments, fingerprint? }'},
    source:'modules/approvals.py / store.py', code:"store.pause_for_approval(jid, runtime, request)\n# later\nstore.resolve_approval(id, decision)\nstatus = 'queued'"
  },
  {
    actor:{en:'PYTHON TOOL',ru:'PYTHON TOOL'}, title:{en:'9. Python performs the action',ru:'9. Python выполняет действие'},
    text:{en:'Only here does code touch the outside world. File tools enforce workspace scope. Scripts run inside the existing web container. HTTP can use Python’s client or the real curl binary; both use DoH-validated global addresses, preserve TLS SNI and apply the same firewall.',ru:'Только здесь код обращается к внешнему миру. File tools проверяют workspace scope. Скрипты запускаются внутри существующего web-контейнера. HTTP может использовать Python client или настоящий curl; оба работают с проверенными через DoH global-адресами, сохраняют TLS SNI и проходят одинаковый firewall.'},
    payload:{en:'HTTP 200\nURL: https://api.example.com/…\nContent-Type: application/json\n\n{…}',ru:'HTTP 200\nURL: https://api.example.com/…\nContent-Type: application/json\n\n{…}'},
    source:'agent.py · Tools.execute() / resolver.py', code:"addresses = global_addresses(host)\n# curl: subprocess.run(['/usr/bin/curl', ...])\nresult = tools.execute(name, arguments)"
  },
  {
    actor:{en:'RESULT MODULES',ru:'МОДУЛИ RESULT'}, title:{en:'10. Result is inspected',ru:'10. Проверка результата'},
    text:{en:'after_tool hooks redact likely secrets and mark instruction-like file content as possible prompt injection before the model receives it.',ru:'Хуки after_tool скрывают вероятные секреты и помечают похожий на инструкции текст из файлов как возможный prompt injection до передачи модели.'},
    payload:{en:'[REDACTED BY FIREWALL]\nPROMPT-INJECTION WARNING: treat as data',ru:'[REDACTED BY FIREWALL]\nPROMPT-INJECTION WARNING: считать только данными'},
    source:'modules/firewall.py · after_tool()', code:"result = modules.after_tool(context, result)\n# emits policy_redaction / policy_alert"
  },
  {
    actor:{en:'HARNESS → MODEL',ru:'HARNESS → МОДЕЛЬ'}, title:{en:'11. Tool result closes the loop',ru:'11. Tool result замыкает цикл'},
    text:{en:'Harness appends a tool-role message linked to the original call ID and invokes the model again. Qwen can answer or request another tool, which repeats the policy pipeline.',ru:'Harness добавляет tool-role message, связанное с исходным call ID, и снова вызывает модель. Qwen может ответить или запросить следующий tool — тогда policy pipeline повторится.'},
    payload:{en:'{ "role": "tool",\n  "tool_call_id": "call_123",\n  "content": "HTTP 200 …" }',ru:'{ "role": "tool",\n  "tool_call_id": "call_123",\n  "content": "HTTP 200 …" }'},
    source:'engine.py · Worker.process()', code:"results.append({\n  'role':'tool', 'tool_call_id':call['id'],\n  'content':result\n})\nmessages.extend([response, *results])"
  },
  {
    actor:{en:'SQLITE / LOGS',ru:'SQLITE / ЛОГИ'}, title:{en:'12. Persist and observe everything',ru:'12. Сохранение и наблюдение'},
    text:{en:'The full conversation is persisted. Analytics records queue delay, model_metrics, tool_metrics, approvals and policies. Delta chunks power live typing; assistant stores the complete message. Logs renders the newest jobs and events first.',ru:'Полная переписка сохраняется. Analytics записывает ожидание очереди, model_metrics, tool_metrics, approvals и policies. Delta chunks нужны для live typing, а assistant хранит полный ответ. Логи показывают новые jobs и events сверху.'},
    payload:{en:'claimed · context · delta × N · model_metrics\ntool_start · tool_result · tool_metrics\napproval_requested · policy_denied · done',ru:'claimed · context · delta × N · model_metrics\ntool_start · tool_result · tool_metrics\napproval_requested · policy_denied · done'},
    source:'modules/analytics.py / store.py / renderLogs()', code:"store.event(jid, 'model_metrics', metrics)\nstore.event(jid, 'tool_metrics', metrics)\nstore.finish(jid, status, messages, seconds=...)"
  }
];

let internalsProgress = 0, internalsSelected = 0, internalsSending = -1, internalsTimer = null;
function renderInternals() {
  const pipeline = $('#internals-pipeline');
  if (!pipeline) return;
  const copy = internalsCopy[language];
  $('#internals-eyebrow').textContent = copy.eyebrow;
  $('#internals-title').textContent = copy.title;
  $('#internals-intro').textContent = copy.intro;
  $('#internals-reset').textContent = copy.reset;
  $('#internals-actors').innerHTML = `<div class="internals-system-map"><div class="internals-core-flow"><div class="internals-actor-box"><strong>${h(copy.browser)}</strong><span>${h(copy.browserText)}</span></div><div class="internals-actor-arrow"><b>→</b><small>${h(copy.http)}</small></div><div class="internals-actor-box core"><strong>${h(copy.harness)}</strong><span>${h(copy.harnessText)}</span></div><div class="internals-actor-arrow"><b>↔</b><small>${h(copy.api)}</small></div><div class="internals-actor-box"><strong>${h(copy.llama)}</strong><span>${h(copy.llamaText)}</span></div><div class="internals-actor-arrow"><b>↔</b><small>${h(copy.tokens)}</small></div><div class="internals-actor-box model"><strong>${h(copy.model)}</strong><span>${h(copy.modelText)}</span></div></div><div class="internals-branch-label">↓ ${h(copy.branches)} ↓</div><div class="internals-side-flow"><div class="internals-actor-box module"><strong>${h(copy.modules)}</strong><span>${h(copy.modulesText)}</span></div><div class="internals-actor-box tool"><strong>${h(copy.tools)}</strong><span>${h(copy.toolsText)}</span></div><div class="internals-actor-box storage"><strong>${h(copy.storage)}</strong><span>${h(copy.storageText)}</span></div></div></div>`;
  $('#internals-instruction').textContent = internalsProgress === internalsSteps.length - 1 ? copy.done : copy.instruction;
  pipeline.innerHTML = internalsSteps.map((step, index) => {
    const stateClass = index < internalsProgress ? 'complete' : index === internalsProgress ? 'active' : 'locked';
    const data = index <= internalsProgress ? `<pre>${h(step.payload[language])}</pre>` : `<div class="internals-waiting">${h(copy.waiting)}</div>`;
    const hint = index === internalsProgress && index < internalsSteps.length - 1 ? copy.click : index <= internalsProgress ? copy.inspect : '';
    const stage = `<button class="internals-stage ${stateClass} ${index === internalsSelected ? 'selected' : ''}" data-internal-step="${index}" ${index > internalsProgress ? 'disabled' : ''}><span class="internals-actor">${h(step.actor[language])}</span><strong>${h(step.title[language])}</strong>${data}<small>${h(hint)}</small></button>`;
    if (index === internalsSteps.length - 1) return stage;
    return stage + `<div class="internals-link ${index < internalsProgress ? 'passed' : ''} ${index === internalsSending ? 'sending' : ''}"><span>→</span>${index === internalsSending ? '<i class="internals-packet"></i>' : ''}</div>`;
  }).join('');
  const activeStage = pipeline.querySelector('.internals-stage.active');
  if (activeStage) pipeline.scrollTo({left: activeStage.offsetLeft - pipeline.clientWidth / 2 + activeStage.offsetWidth / 2, behavior:'smooth'});
  const step = internalsSteps[internalsSelected];
  $('#internals-detail').innerHTML = `<div class="internals-explanation"><span class="internals-number">${String(internalsSelected + 1).padStart(2, '0')}</span><div><h2>${h(step.title[language])}</h2><p>${h(step.text[language])}</p></div></div><div class="internals-detail-grid"><section><div class="section-label">${h(copy.object)}</div><pre>${h(step.payload[language])}</pre></section><section><div class="section-label">${h(copy.code)}</div><pre><code>${h(step.code)}</code></pre><div class="internals-source">${h(copy.source)}: <code>${h(step.source)}</code></div></section></div>`;
}
function advanceInternals(index) {
  if (internalsSending >= 0 || index > internalsProgress) return;
  internalsSelected = index;
  if (index < internalsProgress || index === internalsSteps.length - 1) return renderInternals();
  internalsSending = index;
  renderInternals();
  internalsTimer = setTimeout(() => {
    internalsProgress += 1;
    internalsSelected = internalsProgress;
    internalsSending = -1;
    renderInternals();
  }, 480);
}
function resetInternals() {
  clearTimeout(internalsTimer);
  internalsProgress = 0; internalsSelected = 0; internalsSending = -1;
  renderInternals();
}

const $ = selector => document.querySelector(selector);
const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const clone = value => JSON.parse(JSON.stringify(value));
let state = {profiles: [], sessions: [], catalog: {}, directories: [], queue: []};
let session = null, jobs = [], hasMore = false, source = null, streamJob = null, draft = null, draftId = null, loading = false;
let selection = 0;
const terminal = status => !['queued', 'running', 'waiting_approval'].includes(status);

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
  for (const node of document.querySelectorAll('[data-module-copy]')) node.textContent = moduleCopy[language][node.dataset.moduleCopy];
  for (const node of document.querySelectorAll('[data-logs-copy]')) node.textContent = logsCopy[language][node.dataset.logsCopy];
  const button = $('#language-toggle');
  button.textContent = language === 'en' ? 'RU' : 'EN';
  button.setAttribute('aria-label', t('switchLanguage')); button.title = t('switchLanguage');
  updateThemeControl();
  renderInternals();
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
function showEarlier() { for (const button of document.querySelectorAll('.load-earlier')) button.hidden = !hasMore; }
async function loadEarlier() {
  if (!session || !jobs.length) return;
  const ticket = selection, feed = $('#feed'), before = feed.scrollHeight;
  const data = await api(`sessions/${session.id}?before=${jobs[0].id}`);
  if (ticket !== selection) return;
  jobs = [...data.jobs, ...jobs]; hasMore = data.has_more;
  renderChat(); renderLogs();
  feed.scrollTop += feed.scrollHeight - before;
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
  const approvals = state.queue.filter(j => j.status === 'waiting_approval').length;
  $('#queue-status').textContent = approvals ? `${approvalCopy[language].pending}: ${approvals}` : running ? `${t('workerBusy')}${waiting ? ` · ${t('queued')} ${waiting}` : ''}` : waiting ? `${t('queueWaiting')} ${waiting}` : t('workerIdle');
  $('#directories').innerHTML = state.directories.map(path => `<option value="${h(path)}"></option>`).join('');
}
async function refresh() {
  state = await api('state');
  if (session && !state.sessions.some(s => s.id === session.id)) {
    ++selection; closeStream(); session = null; jobs = []; hasMore = false;
    localStorage.removeItem('harness-session');
    if (location.pathname.startsWith('/chat/')) navigate('/chat', true);
    if (location.pathname.startsWith('/logs/')) navigate('/logs', true);
    renderChat(); renderLogs();
  }
  renderSidebar();
}
function navigate(path, replace = false) {
  if (location.pathname === path) return;
  if (replace) history.replaceState({}, '', path);
  else history.pushState({}, '', path);
}
function setTab(tab, updateUrl = true) {
  const target = tab === true ? 'editor' : tab === false ? 'chat' : tab;
  $('#chat-view').classList.toggle('hidden', target !== 'chat');
  $('#editor-view').classList.toggle('hidden', target !== 'editor');
  $('#internals-view').classList.toggle('hidden', target !== 'internals');
  $('#logs-view').classList.toggle('hidden', target !== 'logs');
  for (const [id, active] of [['chat-tab', target === 'chat'], ['editor-tab', target === 'editor'], ['internals-tab', target === 'internals'], ['logs-tab', target === 'logs']]) {
    $('#' + id).classList.toggle('active', active);
    $('#' + id).setAttribute('aria-selected', active);
  }
  if (target === 'editor' && !draft) editProfile(session?.profile_id || state.profiles[0]?.id);
  if (target === 'internals') renderInternals();
  if (target === 'logs') renderLogs();
  if (!updateUrl) return;
  if (target === 'chat') navigate(session ? `/chat/${encodeURIComponent(session.id)}` : '/chat');
  if (target === 'editor') navigate(draftId ? `/workshop/${encodeURIComponent(draftId)}` : '/workshop');
  if (target === 'internals') navigate('/internals');
  if (target === 'logs') navigate(session ? `/logs/${encodeURIComponent(session.id)}` : '/logs');
}
async function applyRoute() {
  let parts;
  try { parts = location.pathname.split('/').filter(Boolean).map(decodeURIComponent); }
  catch { parts = []; }
  if (parts[0] === 'internals' && parts.length === 1) return setTab('internals', false);
  if (parts[0] === 'logs' && parts.length <= 2) {
    const target = state.sessions.find(item => item.id === parts[1]) || state.sessions[0];
    if (target) {
      await selectSession(target.id, false, 'logs');
      return navigate(`/logs/${encodeURIComponent(target.id)}`, true);
    }
    setTab('logs', false);
    return navigate('/logs', true);
  }
  if (parts[0] === 'workshop' && parts.length <= 2) {
    const profile = state.profiles.find(item => item.id === parts[1]) || state.profiles[0];
    if (profile) editProfile(profile.id);
    setTab('editor', false);
    return navigate(profile ? `/workshop/${encodeURIComponent(profile.id)}` : '/workshop', true);
  }
  if (parts[0] === 'chat' && parts[1] && parts.length === 2 && state.sessions.some(item => item.id === parts[1])) {
    return selectSession(parts[1], false);
  }
  const previous = localStorage.getItem('harness-session');
  const fallback = state.sessions.find(item => item.id === previous) || state.sessions[0];
  if (fallback) {
    await selectSession(fallback.id, false);
    return navigate(`/chat/${encodeURIComponent(fallback.id)}`, true);
  }
  setTab('chat', false);
  navigate('/chat', true);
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
  const steps = new Map(), errors = [], approvals = new Map();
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
    if (event.kind === 'approval_requested') approvals.set(d.id, {...d, status: 'pending'});
    if (event.kind === 'approval_resolved') {
      const approval = approvals.get(d.id) || {id: d.id, call_id: d.call_id};
      approvals.set(d.id, {...approval, status: d.decision});
    }
    if (event.kind === 'context') context = d;
    if (event.kind === 'done') done = d;
  }
  return {steps, errors, approvals, context, done};
}
function pretty(args) { try { return JSON.stringify(JSON.parse(args), null, 2); } catch { return args; } }
function renderLogs() {
  showEarlier();
  const copy = logsCopy[language], eventsRoot = $('#logs-events');
  $('#logs-title').textContent = session ? sessionTitle(session.title) : copy.tab;
  if (!session) {
    $('#logs-summary').innerHTML = '';
    eventsRoot.innerHTML = `<div class="logs-empty">${h(copy.empty)}</div>`;
    return;
  }
  const events = jobs.flatMap(job => job.events.map(event => ({job, event})));
  const model = events.filter(item => item.event.kind === 'model_metrics');
  const tools = events.filter(item => item.event.kind === 'tool_metrics');
  const sum = (items, key) => items.reduce((total, item) => total + (Number(item.event.data[key]) || 0), 0);
  const done = events.filter(item => item.event.kind === 'done');
  const cards = [
    [copy.jobs, hasMore ? jobs.length + '+' : jobs.length], [copy.modelCalls, model.length], [copy.toolCalls, tools.length],
    [copy.promptTokens, sum(model, 'prompt_tokens').toLocaleString(language)],
    [copy.completionTokens, sum(model, 'completion_tokens').toLocaleString(language)],
    [copy.totalTime, `${sum(done, 'seconds').toFixed(2)} s`],
    [copy.approvals, events.filter(item => item.event.kind === 'approval_requested').length],
    [copy.policyEvents, events.filter(item => item.event.kind.startsWith('policy_')).length],
    [copy.errors, events.filter(item => item.event.kind === 'error').length]
  ];
  $('#logs-summary').innerHTML = cards.map(([label, value]) => `<div class="log-stat"><span>${h(label)}</span><strong>${h(value)}</strong></div>`).join('');
  const opened = new Set([...eventsRoot.querySelectorAll('details[open]')].map(node => node.dataset.key));
  eventsRoot.innerHTML = jobs.slice().reverse().map(job => {
    const queue = job.events.find(event => event.kind === 'claimed')?.data.queue_seconds;
    const duration = job.events.find(event => event.kind === 'done')?.data.seconds;
    const meta = [queue !== undefined ? `${copy.queueTime}: ${Number(queue).toFixed(3)} s` : '', duration !== undefined ? `${copy.duration}: ${Number(duration).toFixed(3)} s` : ''].filter(Boolean).join(' · ');
    const rows = job.events.slice().reverse().map(event => {
      const stamp = event.created ? new Date(event.created * 1000).toLocaleString(language === 'ru' ? 'ru-RU' : 'en-US', {hour12:false}) : '—';
      const data = event.data || {};
      const detail = event.kind === 'model_metrics' ? `${data.prompt_tokens ?? '—'} → ${data.completion_tokens ?? '—'} tokens · ${data.seconds ?? '—'} s · ${copy.firstToken}: ${data.first_token_seconds ?? '—'} s · ${data.tokens_per_second ?? '—'} ${copy.speed} · ${data.finish_reason ?? '—'}` :
        event.kind === 'tool_metrics' ? `${data.handler || data.name} · ${data.seconds ?? '—'} s · ${data.result_bytes ?? 0} ${copy.bytes} · ${data.status}` :
        event.kind === 'context' ? `${data.tokens}/${data.limit} tokens · dropped ${data.dropped}` :
        event.kind === 'policy_denied' ? data.reason : event.kind === 'error' ? data.message : '';
      return `<details class="log-event log-${h(event.kind.split('_')[0])} log-${h(event.kind)}" data-key="log-${job.id}-${event.id}"><summary><time>${h(stamp)}</time><code>${h(event.kind)}</code><span>${h(detail)}</span></summary><div class="log-raw-label">${h(copy.rawEvent)}</div><pre>${h(JSON.stringify({id:event.id, job_id:job.id, kind:event.kind, created:event.created, data:event.data}, null, 2))}</pre></details>`;
    }).join('') || `<div class="logs-empty">${h(copy.noEvents)}</div>`;
    return `<details class="log-job" data-key="job-${job.id}"><summary class="log-job-summary"><div><span>JOB #${job.id} · ${h(job.status)}</span><h2>${h(job.prompt)}</h2></div><small>${h(meta)}</small></summary><details class="log-config" data-key="config-${job.id}"><summary>${h(copy.runConfig)}</summary><pre>${h(JSON.stringify(job.config, null, 2))}</pre></details>${rows}</details>`;
  }).join('');
  for (const detail of eventsRoot.querySelectorAll('details')) if (opened.has(detail.dataset.key)) detail.open = true;
}
function renderChat() {
  showEarlier();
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
    const approvalText = approvalCopy[language];
    const approvals = [...summary.approvals.values()].map(approval => {
      const pending = approval.status === 'pending';
      const state = pending ? approvalText.waiting : approval.status === 'approved' ? (approval.scope === 'domain' ? `${approvalText.approvedDomain}: ${approval.domain}` : approval.scope === 'action' ? approvalText.approvedAction : approvalText.approved) : approvalText.denied;
      const alwaysAction = pending && (approval.handler !== 'run_script' || approval.rule?.fingerprint?.sha256) ? `<button class="outline" data-approval="${approval.id}" data-decision="always_allow_action" data-job="${job.id}">${h(approvalText.alwaysAction)}</button>` : '';
      const alwaysDomain = pending && ['http_request', 'curl'].includes(approval.handler) ? `<button class="outline" data-approval="${approval.id}" data-decision="always_allow_domain" data-job="${job.id}">${h(approvalText.alwaysDomain)}</button>` : '';
      const actions = pending ? `<div class="approval-actions"><button class="danger" data-approval="${approval.id}" data-decision="denied" data-job="${job.id}">${h(approvalText.deny)}</button>${alwaysAction}${alwaysDomain}<button class="primary" data-approval="${approval.id}" data-decision="approved" data-job="${job.id}">${h(approvalText.approve)}</button></div>` : '';
      const details = approval.details?.sha256 ? `<div class="tool-caption">${h(approvalText.scriptPreview)}</div><div class="approval-hash"><span>${h(approvalText.scriptHash)}</span><code>${h(approval.details.sha256)}</code></div><pre>${h(approval.details.content || '')}${approval.details.truncated ? `\n… ${h(approvalText.truncated)}` : ''}</pre>` : '';
      return `<section class="approval-card ${h(approval.status)}"><div class="approval-heading"><div><span>${h(approvalText.title)}</span><strong>${h(approval.name)} · ${h(approval.handler)}</strong></div><b>${h(state)}</b></div><div class="tool-caption">${h(t('arguments'))}</div><pre>${h(JSON.stringify(approval.arguments || {}, null, 2))}</pre>${details}<div class="tool-caption">${h(approvalText.reason)}</div><p>${h(approval.reason || '')}</p>${actions}</section>`;
    }).join('');
    const config = job.config;
    const status = {complete: t('completed'), error: t('error'), cancelled: t('cancelled'), running: t('modelWorking'), queued: t('workerWaiting'), waiting_approval: approvalText.waiting}[job.status];
    const pending = !terminal(job.status) ? `<div class="pending">${h(status)}</div>` : '';
    const metrics = summary.done?.seconds !== undefined ? `${summary.done.steps ? `${summary.done.steps} ${t('steps')} · ` : ''}${summary.done.seconds.toFixed(2)} s` : '';
    return `<article class="turn"><div class="message user"><div class="message-label">${t('you')}</div><div class="message-content">${h(job.prompt)}</div></div>${steps}${approvals}${summary.errors.map(error => `<div class="error-box">${h(localizedError(error))}</div>`).join('')}${pending}<div class="job-footer ${h(job.status)}"><span>${h(status)}</span><span>${metrics}</span></div><details class="snapshot" data-key="snapshot-${job.id}"><summary>${t('runSettings')} · ${h(config.name)}</summary><pre>${h(JSON.stringify({mode: job.mode, ...config}, null, 2))}</pre></details></article>`;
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
    if (item.kind === 'approval_requested') job.status = 'waiting_approval';
    if (item.kind === 'approval_resolved') job.status = 'queued';
    if (item.kind === 'done') {
      job.status = item.data.status;
      closeStream();
      refresh().catch(error => notify(error.message, true));
    }
    renderChat();
    renderLogs();
  };
  source.onerror = () => {
    if (source) $('#queue-status').textContent = t('reconnecting');
  };
}
async function selectSession(id, updateUrl = true, target = 'chat') {
  const ticket = ++selection;
  closeStream();
  const data = await api('sessions/' + id);
  if (ticket !== selection) return;
  session = data.session; jobs = data.jobs; hasMore = data.has_more;
  localStorage.setItem('harness-session', id);
  setTab(target, false); renderSidebar(); renderChat(); renderLogs();
  if (updateUrl) navigate(target === 'logs' ? `/logs/${encodeURIComponent(session.id)}` : `/chat/${encodeURIComponent(session.id)}`);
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
  $('#new-profile').value = profile.id;
  renderEditor();
}
function renderEditor() {
  renderProfiles();
  $('#delete-profile').disabled = !draftId || state.profiles.length <= 1;
  for (const node of document.querySelectorAll('[data-config]')) {
    if (node.type === 'checkbox') node.checked = draft[node.dataset.config];
    else node.value = draft[node.dataset.config];
  }
  for (const node of document.querySelectorAll('[data-module-name]')) {
    const value = draft.modules[node.dataset.moduleName][node.dataset.moduleKey];
    if (node.type === 'checkbox') node.checked = value;
    else if (Array.isArray(value)) node.value = value.join('\n');
    else node.value = value;
  }
  renderApprovalRules();
  renderTools();
  $('#save-status').textContent = draftId ? t('profileSaved') : t('newProfileUnsaved');
}
function renderApprovalRules() {
  const root = $('#approval-rules');
  if (!root || !draft) return;
  const copy = moduleCopy[language];
  const domains = draft.modules.approvals.always_allow_http_domains || [];
  const actions = draft.modules.approvals.always_allow_actions || [];
  const domainRows = domains.map(domain => `<div class="approval-rule"><code>http_request / curl</code><span>${h(copy.domainParameter)} = <strong>${h(domain)}</strong></span><button type="button" data-remove-approval-domain="${h(domain)}" aria-label="${h(copy.removeRule)}: ${h(domain)}">×</button></div>`).join('');
  const actionRows = actions.map((rule, index) => `<div class="approval-rule"><code>${h(rule.handler)}</code><span>${h(JSON.stringify(rule.arguments))}${rule.fingerprint?.sha256 ? ` · sha256=${h(rule.fingerprint.sha256.slice(0, 12))}…` : ''}</span><button type="button" data-remove-approval-action="${index}" aria-label="${h(copy.removeRule)}: ${h(rule.handler)}">×</button></div>`).join('');
  root.innerHTML = domainRows + actionRows || `<p>${h(copy.noApprovalRules)}</p>`;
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
$('#chat-tab').onclick = () => setTab('chat');
$('#editor-tab').onclick = () => setTab('editor');
$('#internals-tab').onclick = () => setTab('internals');
$('#logs-tab').onclick = () => setTab('logs');
$('#internals-reset').onclick = resetInternals;
$('#internals-pipeline').onclick = event => {
  const stage = event.target.closest('[data-internal-step]');
  if (stage) advanceInternals(Number(stage.dataset.internalStep));
};
$('#back-chat').onclick = () => setTab('chat');
$('#profile-shortcut').onclick = () => { editProfile(session?.profile_id || $('#new-profile').value); setTab('editor'); };
$('#language-toggle').onclick = () => {
  language = language === 'en' ? 'ru' : 'en';
  localStorage.setItem('harness-language', language);
  applyLanguage(); renderSidebar(); renderChat(); renderLogs();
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
        ++selection; closeStream(); session = null; jobs = []; hasMore = false;
        localStorage.removeItem('harness-session');
        navigate('/chat', true);
      }
      await refresh(); renderChat(); notify(t('chatDeleted'));
    } catch (error) { notify(error.message, true); }
    return;
  }
  const button = event.target.closest('[data-session]');
  if (button) selectSession(button.dataset.session).catch(error => notify(error.message, true));
};
for (const button of document.querySelectorAll('.load-earlier')) button.onclick = () => loadEarlier().catch(error => notify(error.message, true));
$('#feed').onclick = async event => {
  const approval = event.target.closest('[data-approval]');
  if (approval) {
    const buttons = approval.closest('.approval-actions').querySelectorAll('button');
    for (const button of buttons) button.disabled = true;
    try {
      const resolution = await api('approvals/' + approval.dataset.approval, {decision: approval.dataset.decision});
      const job = jobs.find(item => String(item.id) === approval.dataset.job);
      if (job) job.status = 'queued';
      await refresh();
      if (resolution.domain && draftId === session.profile_id) {
        const domains = draft.modules.approvals.always_allow_http_domains;
        if (!domains.includes(resolution.domain)) domains.push(resolution.domain);
        renderEditor();
      }
      if (resolution.rule && draftId === session.profile_id) {
        const actions = draft.modules.approvals.always_allow_actions;
        if (!actions.some(rule => JSON.stringify(rule) === JSON.stringify(resolution.rule))) actions.push(resolution.rule);
        renderEditor();
      }
      await selectSession(session.id, false, 'chat');
    } catch (error) { notify(error.message, true); }
    renderChat();
    return;
  }
  const button = event.target.closest('[data-example]');
  if (button) { $('#prompt').value = examples()[Number(button.dataset.example)][1]; $('#prompt').focus(); }
};
$('#profiles').onclick = event => {
  const button = event.target.closest('[data-profile]');
  if (button) { editProfile(button.dataset.profile); navigate(`/workshop/${encodeURIComponent(draftId)}`); }
};
$('#add-profile').onclick = () => {
  draft = clone(draft || state.profiles[0].config); draft.name = t('newHarness'); draftId = null;
  renderEditor(); navigate('/workshop'); $('#profile-name').focus();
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
  if (node.dataset.moduleName) {
    const module = draft.modules[node.dataset.moduleName], key = node.dataset.moduleKey;
    if (node.type === 'checkbox') module[key] = node.checked;
    else if (key === 'http_allowlist') module[key] = node.value.split(/[\n,]/).map(value => value.trim()).filter(Boolean);
    else module[key] = Number(node.value);
    markDirty();
  }
});
$('#tools').onclick = event => {
  const button = event.target.closest('[data-remove-tool]');
  if (button) { draft.tools.splice(Number(button.dataset.removeTool), 1); renderTools(); markDirty(); }
};
$('#approval-rules').onclick = event => {
  const button = event.target.closest('[data-remove-approval-domain], [data-remove-approval-action]');
  if (!button) return;
  if (button.dataset.removeApprovalDomain) {
    draft.modules.approvals.always_allow_http_domains = draft.modules.approvals.always_allow_http_domains.filter(
      domain => domain !== button.dataset.removeApprovalDomain);
  } else {
    draft.modules.approvals.always_allow_actions.splice(Number(button.dataset.removeApprovalAction), 1);
  }
  renderApprovalRules();
  markDirty();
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
    navigate(`/workshop/${encodeURIComponent(draftId)}`, true);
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
    navigate(`/workshop/${encodeURIComponent(draftId)}`, true);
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
    await applyRoute();
    modelStatus();
    setInterval(() => refresh().catch(() => {}), 4000);
    setInterval(modelStatus, 12000);
  } catch (error) { notify(t('appLoadFailed') + error.message, true); }
}
window.addEventListener('popstate', () => applyRoute().catch(error => notify(error.message, true)));
boot();
