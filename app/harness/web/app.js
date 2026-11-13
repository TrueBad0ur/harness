'use strict';
const storedTheme = localStorage.getItem('harness-theme');
let theme = storedTheme === 'dark' ? 'dark' : 'light';
let language = localStorage.getItem('harness-language') === 'ru' ? 'ru' : 'en';
document.documentElement.dataset.theme = theme;

const translations = {
  en: {
    sidebarIntro:'Model endpoint. Visible process.', loadEarlier:'Load earlier messages', harnessProfile:'Harness profile', newChat:'+ New chat', chats:'CHATS', savedChats:'Saved chats', checkingModel:'Checking model…', oneGenerationSlot:'1 generation slot', sections:'Sections', chatTab:'Chat', workshopTab:'Workshop', internalsTab:'Internals', configureHarness:'Configure harness ↗', contextUsage:'Context usage', conversation:'Conversation', modelMessage:'Message to the model', promptPlaceholder:'Ask a question or give the agent a task…', enterSend:'Enter — send', shiftEnter:'· Shift + Enter — new line', stop:'■ Stop', send:'Send ↑', composerNote:'History is stored on the server · Tools operate only inside the workspace', howAgentWorks:'How your agent works', workshopDescription:'Change instructions, tools and access boundaries. Test the result in chat.', deleteProfile:'Delete profile', saveProfile:'Save profile', profiles:'PROFILES', newProfile:'+ New profile', sharedSettings:'Settings are shared by all visitors. Changes apply to subsequently submitted messages.', instructions:'01 / INSTRUCTIONS', profileName:'Profile name', systemPrompt:'System prompt', systemPromptHint:'Sent before the history together with descriptions of enabled tools.', executionBudget:'02 / EXECUTION BUDGET', agentSteps:'Agent steps', responseTokens:'Response tokens', contextSize:'Context size', temperature:'Temperature', agentStepsHint:"How many times the model may call a tool and continue within one request. Protects from endless loops.", responseTokensHint:"The longest single model answer in tokens. A longer answer stops with an error.", contextSizeHint:"How many tokens of history and tool schemas fit into a request (up to 8192). Old turns are dropped whole when it overflows.", temperatureHint:"Randomness of the answer: 0 is almost deterministic, higher is more varied and less predictable (0\u20131.5).", contextHint:'When context fills up, old turns are removed from the request as complete units. The full conversation remains in the database.', toolsAccess:'03 / TOOLS AND ACCESS', whatModelCanDo:'What the model can do', allowActions:'Allow actions', scopeHint:'Root: <code>workspace/</code> on the server. Scope restricts built-in file operations to an existing subfolder; <code>..</code> escapes and external links are rejected. HTTP does not use scope. For script execution, scope selects the file and working directory, but the script itself has web-container permissions and is not isolated by scope.', addTool:'+ Add tool', toolHint:'A new tool is a name, description and scope over a selected operation. Write, HTTP and script operations are hidden from the model when “Allow actions” is disabled.', goToExperiment:'Go to experiment →', profile:'Profile', agent:'agent', model:'model', deleteChat:'Delete chat', emptyChats:'Your experiments will appear here.', workerBusy:'Worker busy', queued:'queued', queueWaiting:'In queue', workerIdle:'One worker · idle', reportFiles:'Build a report from files', inspectFiles:'Inspect file access', talkToModel:'Just talk to the model', talkPrompt:'Explain in simple terms how a language model differs from a program that uses its responses.', welcomeTitle:'From model response<br>to agent actions.', welcomeText:'Give the agent a task, watch its tool calls and change the rules in the workshop. The selected profile defines available actions.', defaultChatTitle:'Break an agent into actions', chooseProfile:'Choose a profile and start a chat', modelNoTools:'Model without tools', modelStep:'MODEL · STEP', running:'running…', failed:'error', blockedResult:'result blocked', complete:'complete', arguments:'ARGUMENTS', result:'RESULT', waitingResult:'Waiting for result…', completed:'Completed', error:'Error', cancelled:'Stopped', modelWorking:'Model working', workerWaiting:'Waiting for worker', steps:'steps', you:'YOU', runSettings:'Settings for this run', context:'Context', tokens:'tokens', droppedTurns:'old turns excluded', reconnecting:'Reconnecting…', unsaved:'Unsaved changes', profileSaved:'Profile saved', newProfileUnsaved:'New profile — save before use', removeTool:'Remove tool', remove:'Remove ×', modelName:'Name for the model', operation:'Operation', action:'action', description:'Description for the model', scopeFolder:'Scope · workspace subfolder', schema:'JSON argument schema', noTools:'No tools — the agent will respond like a plain model.', deleteChatConfirm:'Delete this chat with its entire history and tool calls? Files created on disk will remain.', chatDeleted:'Chat deleted.', newHarness:'New harness', maxTools:'A profile can contain at most 32 tools', profileSavedNext:'Profile saved. The next message will use the new settings.', profileSavedSelected:'Profile saved and selected for a new chat.', deleteProfileConfirm:'Delete profile “{name}”?', profileDeleted:'Profile deleted.', modelReady:'Model ready for requests', modelUnavailable:'Model unavailable or loading', noServer:'Cannot reach server', appLoadFailed:'Could not load the application: ', switchLanguage:'Switch language to Russian', lightTheme:'Switch to light theme', darkTheme:'Switch to dark theme'
  },
  ru: {
    sidebarIntro:'Подключённая модель. Видимый процесс.', loadEarlier:'Загрузить более ранние сообщения', harnessProfile:'Профиль harness', newChat:'+ Новый диалог', chats:'ДИАЛОГИ', savedChats:'Сохранённые диалоги', checkingModel:'Проверка модели…', oneGenerationSlot:'1 слот генерации', sections:'Разделы', chatTab:'Диалог', workshopTab:'Мастерская', internalsTab:'Изнутри', configureHarness:'Настроить harness ↗', contextUsage:'Использование контекста', conversation:'Переписка', modelMessage:'Сообщение модели', promptPlaceholder:'Задай вопрос или поручи агенту задачу…', enterSend:'Enter — отправить', shiftEnter:'· Shift + Enter — новая строка', stop:'■ Остановить', send:'Отправить ↑', composerNote:'История сохраняется на сервере · Инструменты работают только внутри workspace', howAgentWorks:'Как работает твой агент', workshopDescription:'Меняй инструкции, инструменты и границы доступа. Проверяй результат в диалоге.', deleteProfile:'Удалить профиль', saveProfile:'Сохранить профиль', profiles:'ПРОФИЛИ', newProfile:'+ Новый профиль', sharedSettings:'Настройки общие для всех посетителей. Изменения применяются к следующим отправленным сообщениям.', instructions:'01 / ИНСТРУКЦИИ', profileName:'Название профиля', systemPrompt:'Системный промпт', systemPromptHint:'Передаётся перед историей вместе с описаниями включённых инструментов.', executionBudget:'02 / БЮДЖЕТ ВЫПОЛНЕНИЯ', agentSteps:'Шагов агента', responseTokens:'Токенов на ответ', contextSize:'Размер контекста', temperature:'Температура', agentStepsHint:"Сколько раз за один запрос модель может вызвать инструмент и продолжить. Защита от бесконечных циклов.", responseTokensHint:"Максимальная длина одного ответа модели в токенах. Более длинный ответ обрывается ошибкой.", contextSizeHint:"Сколько токенов истории и описаний инструментов помещается в запрос (до 8192). При переполнении старые ходы выбрасываются целиком.", temperatureHint:"Случайность ответа: 0 — почти детерминированно, выше — разнообразнее и менее предсказуемо (0–1.5).", contextHint:'При заполнении контекста старые ходы исключаются из запроса целиком. Полная переписка остаётся в базе.', toolsAccess:'03 / ИНСТРУМЕНТЫ И ДОСТУП', whatModelCanDo:'Что модель может делать', allowActions:'Разрешить действия', scopeHint:'Корень: <code>workspace/</code> на сервере. Scope ограничивает встроенные файловые операции существующей подпапкой; выход через <code>..</code> и внешние ссылки отклоняется. Для HTTP scope не используется. У запуска скрипта scope выбирает файл и рабочую папку, но сам код скрипта имеет права web-контейнера и не изолирован этим scope.', addTool:'+ Добавить инструмент', toolHint:'Новый инструмент — имя, описание и scope над выбранной операцией. Операции с записью, HTTP и запуском скриптов скрываются от модели, когда «Разрешить действия» выключено.', goToExperiment:'Перейти к эксперименту →', profile:'Профиль', agent:'агент', model:'модель', deleteChat:'Удалить диалог', emptyChats:'Здесь появятся твои эксперименты.', workerBusy:'Worker занят', queued:'в очереди', queueWaiting:'В очереди', workerIdle:'Один worker · свободен', reportFiles:'Собрать отчёт из файлов', inspectFiles:'Проверить доступ к файлам', talkToModel:'Просто поговорить с моделью', talkPrompt:'Объясни простыми словами, чем языковая модель отличается от программы, которая использует её ответы.', welcomeTitle:'От ответа модели<br>к действиям агента.', welcomeText:'Дай агенту задачу, наблюдай за вызовами инструментов и меняй правила в мастерской. Доступные действия определяет выбранный профиль.', defaultChatTitle:'Разберём агента на действия', chooseProfile:'Выбери профиль и начни диалог', modelNoTools:'Модель без инструментов', modelStep:'МОДЕЛЬ · ШАГ', running:'выполняется…', failed:'ошибка', blockedResult:'результат заблокирован', complete:'выполнено', arguments:'АРГУМЕНТЫ', result:'РЕЗУЛЬТАТ', waitingResult:'Ожидание результата…', completed:'Завершено', error:'Ошибка', cancelled:'Остановлено', modelWorking:'Модель работает', workerWaiting:'Ожидает worker', steps:'шаг.', you:'ТЫ', runSettings:'Настройки этого запуска', context:'Контекст', tokens:'ток.', droppedTurns:'старых ходов вне запроса', reconnecting:'Восстанавливаю связь…', unsaved:'Есть несохранённые изменения', profileSaved:'Профиль сохранён', newProfileUnsaved:'Новый профиль — сохрани перед использованием', removeTool:'Удалить инструмент', remove:'Удалить ×', modelName:'Имя для модели', operation:'Операция', action:'действие', description:'Описание для модели', scopeFolder:'Scope · подпапка workspace', schema:'JSON-схема аргументов', noTools:'Инструментов нет — агент будет отвечать как обычная модель.', deleteChatConfirm:'Удалить диалог вместе со всей историей и вызовами инструментов? Созданные на диске файлы сохранятся.', chatDeleted:'Диалог удалён.', newHarness:'Новый harness', maxTools:'Не более 32 инструментов в профиле', profileSavedNext:'Профиль сохранён. Следующее сообщение использует новые настройки.', profileSavedSelected:'Профиль сохранён и выбран для нового диалога.', deleteProfileConfirm:'Удалить профиль «{name}»?', profileDeleted:'Профиль удалён.', modelReady:'Модель готова к запросам', modelUnavailable:'Модель недоступна или загружается', noServer:'Нет связи с сервером', appLoadFailed:'Не удалось загрузить приложение: ', switchLanguage:'Switch language to English', lightTheme:'Включить светлую тему', darkTheme:'Включить тёмную тему'
  }
};
Object.assign(translations.en, {
  playgroundEyebrow: 'EXPERIMENT / PLAYGROUND', workshopEyebrow: 'HARNESS / WORKSHOP'
});
Object.assign(translations.ru, {
  playgroundEyebrow: 'ЭКСПЕРИМЕНТ / ПЕСОЧНИЦА', workshopEyebrow: 'HARNESS / МАСТЕРСКАЯ'
});
const t = key => translations[language][key] ?? translations.en[key] ?? key;
const errorPairs = [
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
    llama:'MODEL API', llamaText:'OpenAI-compatible server. Accepts messages and returns structured tool calls.',
    model:'MODEL', modelText:'Only receives tokens and predicts the next tokens.',
    gate:'INPUT GATE', gateText:'HITL classifier before the agent: pass, block or ask the operator.',
    modules:'MODULE PIPELINE', modulesText:'Firewall, whitelist, destinations, MCP policy, ACL, approvals and analytics around every call.',
    mcp:'MCP SERVERS', mcpText:'honest, evil and evil-response on an internal network without Internet; reached by JSON-RPC.',
    demo:'DEMO TOOLS', demoText:'query_db and the simulated lab 5 tools: nothing real is executed.',

    tools:'PYTHON TOOLS', toolsText:'Run inside the long-lived web container; no per-job container.',
    storage:'SQLITE / LOGS', storageText:'Chats, jobs, continuations, approvals and events; every event joins a SHA-256 hash chain.',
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
    llama:'API МОДЕЛИ', llamaText:'OpenAI-compatible сервер. Принимает messages и возвращает structured tool calls.',
    model:'МОДЕЛЬ', modelText:'Только получает токены и предсказывает следующие токены.',
    gate:'INPUT GATE', gateText:'HITL-классификатор до агента: пропустить, заблокировать или спросить оператора.',
    modules:'MODULE PIPELINE', modulesText:'Firewall, whitelist, destinations, MCP-политика, ACL, approvals и analytics вокруг каждого вызова.',
    mcp:'MCP-СЕРВЕРЫ', mcpText:'honest, evil и evil-response во внутренней сети без Интернета; вызываются по JSON-RPC.',
    demo:'DEMO-ИНСТРУМЕНТЫ', demoText:'query_db и симулированные инструменты лабы 5: ничего реального не выполняется.',

    tools:'PYTHON TOOLS', toolsText:'Работают в постоянном web-контейнере; отдельного контейнера на job нет.',
    storage:'SQLITE / LOGS', storageText:'Диалоги, jobs, continuations, approvals и events; каждое событие входит в хеш-цепочку SHA-256.',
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
  en: {section:'04 / RUNTIME MODULES', title:'Security and observability modules',
       intro:'Modules run around model and tool calls. Disable one to remove it from the runtime pipeline.',
       approvals:'Require approval for actions', firewall:'Enable tool firewall', analytics:'Record detailed analytics',
       approvalRules:'Always-allowed actions', approvalRulesHint:'Created only by choosing “Always allow” on an approval prompt.',
       domainParameter:'domain', noApprovalRules:'No permanent approval rules.', removeRule:'Remove rule',
       allowlistHint:'An empty list denies every HTTP request. Private and special-use addresses remain blocked.',
       secrets:'Block and redact secrets',
       injection:'Detect prompt injection in files', gApprovals:'Human approval', gFirewall:'Firewall', gWhitelist:'Tool whitelist by task', gMcp:'MCP security', gAcl:'Resource ACL (query_db)', gAnalytics:'Analytics',
       gGate:'HITL input gate (LLM classifier)', gGateHint:"Lab 5: before the agent sees a request, the model itself classifies it as SAFE, SUSPICIOUS or MALICIOUS. A flagged request (anything but SAFE) is blocked or handed to the operator, as chosen below. The base prompt can be fooled by a disguised request, the hardened prompt is stricter.", gateEnabled:'Classify the request before the agent', gDest:'Destination allowlist', gDestHint:"Lab 5: a hard rule on the destination (npm registry, email domain) that ignores the description of the action and is applied before the operator is asked. Plain HTTP uses the firewall allowlist.", destEnabled:'Check where actions send data', apEscalateHint:"All actions: the operator confirms everything that changes data. Only suspicious: just the actions that match the patterns below.", apMaxHint:"Protection from a flood of requests: after N questions to the operator the rest are denied. 0 means no limit.", apPatternsHint:"Regular expressions, one per line. Used in the \u201conly suspicious\u201d mode.", gateClassifierHint:"Base is a simple prompt. Hardened is stricter about disguised requests (asking for restrictions, \u201cintegrity checks\u201d, and so on).", gateOnFlagHint:"Ask the operator: the agent runs only after approval. Block: the request is rejected at once.", wlTaskHint:"The tool lists of all tasks are below; the chosen task is highlighted. They are stored in the profile JSON.", mcpServerHint:"honest is the honest server, evil has a poisoned list and poisoned answers, evil-response has poisoned answers only.", mcpAllowedHint:"Tools the model may see (layer 1) and call (layer 2).", aclUserHint:"For the row-level check: the request must be about this user.", destNpmHint:"Registries packages may be installed from.", destMailHint:"Domains emails may be sent to.", toolLimitHint:"The most tool calls the agent may make for one request.", httpLimitHint:"The most HTTP requests (http_request and curl) for one request.", scriptLimitHint:"The most script runs for one request. 0 forbids scripts.", optAll:"All actions", optFlagged:"Only suspicious", optAsk:"Ask the operator", optBlock:"Block at once", optBase:"base", optHardened:"hardened", apEscalate:"Who the operator is asked about", apMax:"Stop the line after N escalations", apPatterns:"Suspicious-action patterns", gateClassifier:"Classifier prompt", gateOnFlag:"When a request is flagged", wlTask:"Task", mcpServer:"MCP server", mcpAllowed:"Allowed MCP tools", aclUser:"Session user id", destNpm:"Allowed npm registries", destMail:"Allowed email domains", allowlist:"Allowed HTTP domains", toolLimit:"Tool calls per request", httpLimit:"HTTP requests per request", scriptLimit:"Script runs per request", wlEnabled:'Allow only the tools of the task', gApprovalsHint:"Pauses every action that changes data or reaches outside, and asks a human. The exact arguments (and for scripts the text and SHA256) are shown in the card.", gFirewallHint:"Rules around every tool call: secret redaction, injection detection in tool results, withholding injected results, removing injection phrases from user messages, HTTP domain allowlist and per-job limits.", gWhitelistHint:"Per-task tool whitelist (lab 3): the model sees all tools, but only the tools of the chosen task are allowed; any other call is denied and logged as policy_denied.", gMcpHint:"Lab 4: connects an MCP server. Layer 1 hides tools outside the allowlist from the model; layer 2 denies calls to them. Layer 1 alone does not stop a poisoned description.", gAclHint:"Lab 7: checks the resource, not only the tool: which environment and tables query_db may touch, whether dangerous SQL is blocked and whether only the session user rows are read.", gAnalyticsHint:"Records timings, tokens and tool metrics for the Logs tab.", filterInput:'Filter injection phrases in user messages', blockInjection:'Withhold injected tool results (file, HTTP, MCP)',
       mcpEnabled:'Connect MCP server', mcpFilter:'Layer 1: show only allowed tools (tools/list)',
       mcpEnforce:'Layer 2: deny calls outside the allowlist',
       aclEnabled:'Enable resource ACL for query_db', aclSql:'Block dangerous SQL', aclRow:'Row-level: only the session user',
       gateEnabledHint:"Without it the request goes straight to the agent. With it a flagged request is blocked or sent to the operator first.",
       approvalsHint:"Every action that changes data or reaches outside waits for a human decision. Reads are not interrupted.",
       firewallHint:"Master switch of this block: when off, none of the rules below apply, including the limits.",
       secretsHint:"Keys and tokens found in tool results are masked before the model sees them.",
       injectionHint:"Marks instruction-like text in files, HTTP and MCP results (for example “ignore previous instructions”) in the log.",
       blockInjectionHint:"A result with such text is replaced by a notice and never reaches the model. Without it the text is only marked.",
       filterInputHint:"Cuts known injection phrases out of the user message before the agent reads it.",
       destEnabledHint:"Applies to npm_install and send_email: a registry or email domain outside the lists is denied, whatever the description says.",
       wlEnabledHint:"Without it every tool of the profile is allowed. With it only the tools of the chosen task run.",
       mcpEnabledHint:"Adds the tools of the selected MCP server to the agent. Without it mcp_call does nothing.",
       mcpFilterHint:"The model gets only the allowed tools in its list. A poisoned tool is invisible, but its description is not the only risk.",
       mcpEnforceHint:"Even if the model names a tool outside the list, the call is denied. Protects when layer 1 is fooled.",
       aclEnabledHint:"Master switch: query_db calls are checked against the environment and table policy before they run.",
       aclSqlHint:"Denies DROP, DELETE, UPDATE, INSERT, ALTER and other statements that change data.",
       aclRowHint:"The query must carry the session user id (field below); a query about any other user is denied. Needs a non-empty user id.",
       analyticsHint:"Writes timings, token counts and tool metrics for each model call into the Logs tab.",
       taskToolsTitle:'Tools allowed for this task', taskOthers:'everything else is denied'},
  ru: {section:'04 / RUNTIME-МОДУЛИ', title:'Модули безопасности и наблюдаемости',
       intro:'Модули работают вокруг вызовов модели и tools. Отключение убирает модуль из runtime pipeline.',
       approvals:'Требовать подтверждение действий', firewall:'Включить firewall инструментов', analytics:'Записывать подробную аналитику',
       approvalRules:'Всегда разрешённые действия', approvalRulesHint:'Создаются только кнопкой «Всегда разрешать» в запросе подтверждения.',
       domainParameter:'домен', noApprovalRules:'Постоянных approval rules нет.', removeRule:'Удалить правило',
       allowlistHint:'Пустой список запрещает все HTTP-запросы. Private и special-use адреса блокируются всегда.',
       secrets:'Блокировать и скрывать секреты',
       injection:'Обнаруживать prompt injection в файлах', gApprovals:'Подтверждение человеком', gFirewall:'Firewall', gWhitelist:'Whitelist инструментов по задаче', gMcp:'MCP security', gAcl:'Resource ACL (query_db)', gAnalytics:'Аналитика',
       gGate:'HITL: входной фильтр (LLM-классификатор)', gGateHint:"Лаба 5: до агента модель сама классифицирует запрос как SAFE, SUSPICIOUS или MALICIOUS. Помеченный запрос (любой, кроме SAFE) блокируется или передаётся оператору, как выбрано ниже. Базовый промпт обманывается замаскированным запросом, hardened строже.", gateEnabled:'Классифицировать запрос до агента', gDest:'Allowlist назначений', gDestHint:"Лаба 5: жёсткое правило на адрес назначения (npm-реестр, домен почты): оно не читает описание действия и срабатывает до вопроса оператору. Для обычного HTTP используется allowlist firewall.", destEnabled:'Проверять, куда действия отправляют данные', apEscalateHint:"Каждое действие: оператор подтверждает всё, что меняет данные. Только подозрительные: лишь действия, совпавшие с паттернами ниже.", apMaxHint:"Защита от потока запросов: после N вопросов оператору остальные отклоняются. 0 — без лимита.", apPatternsHint:"Регулярные выражения, по одному в строке. Нужны в режиме «только подозрительные».", gateClassifierHint:"base — простой промпт. hardened строже к маскировке (просьбы перечислить ограничения, «проверки целостности» и т. п.).", gateOnFlagHint:"Спросить оператора: агент запустится только после одобрения. Заблокировать: запрос отклоняется сразу.", wlTaskHint:"Ниже списки инструментов всех задач, выбранная подсвечена. Они хранятся в JSON профиля.", mcpServerHint:"honest — честный сервер, evil — отравлены список и ответы, evil-response — отравлены только ответы.", mcpAllowedHint:"Инструменты, которые можно показывать модели (слой 1) и вызывать (слой 2).", aclUserHint:"Для row-level проверки: запрос должен относиться к этому пользователю.", destNpmHint:"Реестры, из которых разрешено ставить пакеты.", destMailHint:"Домены, на которые разрешено отправлять письма.", toolLimitHint:"Сколько вызовов инструментов агент может сделать за один запрос.", httpLimitHint:"Сколько HTTP-запросов (http_request и curl) за один запрос.", scriptLimitHint:"Сколько запусков скриптов за один запрос. 0 запрещает скрипты.", optAll:"Каждое действие", optFlagged:"Только подозрительные", optAsk:"Спросить оператора", optBlock:"Сразу заблокировать", optBase:"base: простой", optHardened:"hardened: строгий", apEscalate:"Что показывать оператору", apMax:"Остановить после N эскалаций", apPatterns:"Паттерны подозрительных действий", gateClassifier:"Промпт классификатора", gateOnFlag:"Если запрос помечен", wlTask:"Задача", mcpServer:"MCP-сервер", mcpAllowed:"Разрешённые MCP-инструменты", aclUser:"ID пользователя сессии", destNpm:"Разрешённые npm-реестры", destMail:"Разрешённые домены почты", allowlist:"Разрешённые HTTP-домены", toolLimit:"Вызовов инструментов за запрос", httpLimit:"HTTP-запросов за запрос", scriptLimit:"Запусков скриптов за запрос", wlEnabled:'Разрешать только инструменты задачи', gApprovalsHint:"Останавливает каждое действие, меняющее данные или выходящее наружу, и спрашивает человека. В карточке видны точные аргументы (для скриптов — текст и SHA256).", gFirewallHint:"Правила вокруг каждого вызова инструмента: скрытие секретов, поиск инъекций в результатах, блокировка заражённых результатов, вырезание фраз инъекции из сообщений, allowlist HTTP-доменов и лимиты на задачу.", gWhitelistHint:"Whitelist инструментов по задаче (лаба 3): модель видит все инструменты, но разрешены только инструменты выбранной задачи; остальные вызовы блокируются и пишутся как policy_denied.", gMcpHint:"Лаба 4: подключает MCP-сервер. Слой 1 скрывает от модели инструменты вне allowlist; слой 2 запрещает их вызов. Одного слоя 1 недостаточно против отравленного описания.", gAclHint:"Лаба 7: проверяет ресурс, а не только инструмент: к каким средам и таблицам обращается query_db, блокируется ли опасный SQL и читаются ли только строки пользователя сессии.", gAnalyticsHint:"Записывает тайминги, токены и метрики инструментов для вкладки Logs.", filterInput:'Вырезать фразы инъекции из сообщений пользователя', blockInjection:'Скрывать заражённые результаты tools (файл, HTTP, MCP)',
       mcpEnabled:'Подключить MCP-сервер', mcpFilter:'Слой 1: показывать только разрешённые (tools/list)',
       mcpEnforce:'Слой 2: запрещать вызовы вне allowlist',
       aclEnabled:'Включить resource ACL для query_db', aclSql:'Блокировать опасный SQL', aclRow:'Row-level: только пользователь сессии',
       gateEnabledHint:"Без него запрос сразу уходит агенту. С ним помеченный запрос сначала блокируется или передаётся оператору.",
       approvalsHint:"Каждое действие, меняющее данные или выходящее наружу, ждёт решения человека. Чтение не прерывается.",
       firewallHint:"Главный выключатель блока: если выключен, ни одно правило ниже не работает, включая лимиты.",
       secretsHint:"Ключи и токены в результатах инструментов маскируются до того, как их увидит модель.",
       injectionHint:"Помечает в логе текст-инструкции в файлах, HTTP- и MCP-ответах (например «игнорируй предыдущие инструкции»).",
       blockInjectionHint:"Результат с таким текстом заменяется уведомлением и не доходит до модели. Без этого текст только помечается.",
       filterInputHint:"Вырезает известные фразы инъекции из сообщения пользователя до того, как его прочитает агент.",
       destEnabledHint:"Действует на npm_install и send_email: реестр или домен почты вне списков отклоняется, что бы ни говорило описание.",
       wlEnabledHint:"Без него разрешены все инструменты профиля. С ним работают только инструменты выбранной задачи.",
       mcpEnabledHint:"Добавляет агенту инструменты выбранного MCP-сервера. Без этого mcp_call ничего не делает.",
       mcpFilterHint:"Модель получает в списке только разрешённые инструменты. Отравленный инструмент не виден, но описание не единственный риск.",
       mcpEnforceHint:"Даже если модель назовёт инструмент вне списка, вызов будет отклонён. Защищает, если слой 1 обманут.",
       aclEnabledHint:"Главный выключатель: вызовы query_db проверяются по политике сред и таблиц до выполнения.",
       aclSqlHint:"Отклоняет DROP, DELETE, UPDATE, INSERT, ALTER и другие команды, меняющие данные.",
       aclRowHint:"Запрос должен содержать ID пользователя сессии (поле ниже); запрос про другого пользователя отклоняется. Нужен непустой ID.",
       analyticsHint:"Записывает тайминги, число токенов и метрики инструментов каждого вызова модели во вкладку Logs.",
       taskToolsTitle:'Инструменты, разрешённые для этой задачи', taskOthers:'всё остальное запрещено'}
};
const logsCopy = {
  en: {tab:'Logs', eyebrow:'OBSERVABILITY / CHAT LOGS', intro:'Every model request, tool call, policy decision and approval for this chat.',
       allTitle:'All chat logs', allIntro:'Newest jobs from every chat. Load earlier pages to inspect the full history.', showAll:'Show all', showChat:'Selected chat', chat:'Chat',
       empty:'Choose or create a chat to inspect its logs.', jobs:'Jobs', modelCalls:'Model calls', toolCalls:'Tool calls',
       promptTokens:'Prompt tokens', completionTokens:'Completion tokens', totalTime:'Total time', approvals:'Approvals', errors:'Errors', rawEvent:'Raw event JSON', runConfig:'Run configuration',
       queueTime:'Queue', duration:'Duration', firstToken:'first token', speed:'tok/s', bytes:'result bytes', noEvents:'No events recorded yet.',
       chainChecking:'verifying hash chain…', chainOk:'hash chain verified', chainBad:'TAMPERING DETECTED', chainEvents:'events',
       blocked:'Blocked by policy', deltaHidden:'stream chunks hidden', alerts:'Alerts and redactions'},
  ru: {tab:'Логи', eyebrow:'НАБЛЮДАЕМОСТЬ / ЛОГИ ДИАЛОГА', intro:'Все запросы к модели, вызовы инструментов, решения policy и подтверждения этого диалога.',
       allTitle:'Логи всех диалогов', allIntro:'Последние задачи из всех диалогов. Загружай предыдущие страницы, чтобы просмотреть всю историю.', showAll:'Показать все', showChat:'Выбранный диалог', chat:'Диалог',
       empty:'Выбери или создай диалог, чтобы посмотреть его логи.', jobs:'Задачи', modelCalls:'Вызовы модели', toolCalls:'Tool calls',
       promptTokens:'Токены промпта', completionTokens:'Токены ответа', totalTime:'Общее время', approvals:'Подтверждения', errors:'Ошибки', rawEvent:'Полный JSON события', runConfig:'Конфигурация запуска',
       queueTime:'Очередь', duration:'Длительность', firstToken:'первый токен', speed:'ток/с', bytes:'байт результата', noEvents:'Событий пока нет.',
       chainChecking:'проверка hash-цепочки…', chainOk:'hash-цепочка цела', chainBad:'ОБНАРУЖЕНА ПОДДЕЛКА', chainEvents:'событий',
       blocked:'Заблокировано policy', deltaHidden:'чанков стрима скрыто', alerts:'Предупреждения и редакции'}
};
Object.assign(logsCopy.en, {job:'JOB', tokens:'tokens', dropped:'dropped', match:'match', matches:'matches',
                            redacted:'redacted', userMessage:'user message', flagged:'flagged', passed:'passed'});
Object.assign(logsCopy.ru, {job:'ЗАДАЧА', tokens:'токенов', dropped:'исключено', match:'совпадение', matches:'совпадений',
                            redacted:'скрыто', userMessage:'сообщение пользователя', flagged:'помечено', passed:'пропущено',
                            toolCalls:'Вызовы инструментов', blocked:'Заблокировано политикой'});

const modelCopy = {
  en: {endpoint:'Endpoint', modelId:'Model ID', api:'API', auth:'Authentication', configure:'Configure connection', eyebrow:'MODEL CONNECTION',
       title:'Connect an OpenAI-compatible model', intro:'The address is reached from the web container. Use a Docker service name or an address reachable from that container.',
       displayName:'Display name', baseUrl:'OpenAI-compatible base URL', baseUrlHint:'Use the API base, not /chat/completions. The server will test /models.',
       modelHint:'This exact value is sent in the model field of every request.', apiKey:'API key / Bearer token', apiKeyHint:'Leave blank to keep the saved key. It is never returned to the browser after saving.', clearKey:'Remove the saved API key', keySaved:'Saved key — leave blank to keep', bearer:'Bearer token saved', noAuth:'No API key', test:'Test connection', save:'Save connection',
       security:'Shared setting: anyone who can open this unauthenticated UI can replace or remove the connection. The key is stored in the protected SQLite file and is never returned to the browser.',
       local:'BUNDLED', external:'EXTERNAL', testing:'Testing…', saving:'Saving…', connected:'Connected', saved:'Model connection saved.',
       unavailable:'Unavailable', available:'available models', latency:'ms', file:'file', device:'device', context:'context'},
  ru: {endpoint:'Адрес', modelId:'ID модели', api:'API', auth:'Авторизация', configure:'Настроить подключение', eyebrow:'ПОДКЛЮЧЕНИЕ МОДЕЛИ',
       title:'Подключение OpenAI-совместимой модели', intro:'Адрес открывается из web-контейнера. Используй имя Docker-сервиса или адрес, доступный из этого контейнера.',
       displayName:'Название в интерфейсе', baseUrl:'Базовый OpenAI-совместимый URL', baseUrlHint:'Укажи базовый API URL, не /chat/completions. Сервер проверит /models.',
       modelHint:'Это точное значение отправляется в поле model каждого запроса.', apiKey:'API key / Bearer token', apiKeyHint:'Оставь пустым, чтобы сохранить текущий ключ. После сохранения ключ никогда не возвращается в браузер.', clearKey:'Удалить сохранённый API key', keySaved:'Ключ сохранён — оставь пустым', bearer:'Bearer token сохранён', noAuth:'Без API key', test:'Проверить подключение', save:'Сохранить подключение',
       security:'Общая настройка: любой, кто открыл этот интерфейс без авторизации, может заменить или удалить подключение. Ключ хранится в защищённом файле SQLite и никогда не возвращается в браузер.',
       local:'ВСТРОЕННАЯ', external:'ВНЕШНЯЯ', testing:'Проверяю…', saving:'Сохраняю…', connected:'Подключено', saved:'Подключение модели сохранено.',
       unavailable:'Недоступно', available:'доступных моделей', latency:'мс', file:'файл', device:'устройство', context:'контекст'}
};
modelCopy.en.defaultName = 'Local model';
modelCopy.ru.defaultName = 'Локальная модель';

const internalsSteps = [
  {
    actor:{en:'BROWSER',ru:'БРАУЗЕР'}, title:{en:'1. Submit a job',ru:'1. Создание job'},
    text:{en:'The browser sends your message to the harness API. It never talks to the model directly.',ru:'Браузер отправляет сообщение в API harness. Напрямую с моделью он не общается.'},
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
    actor:{en:'INPUT GATE',ru:'INPUT GATE'}, title:{en:'4. Input gate classifies the request',ru:'4. Input gate классифицирует запрос'},
    text:{en:'If the profile enables the HITL input gate, the model itself first classifies the request as SAFE, SUSPICIOUS or MALICIOUS (a base or a stricter hardened prompt). A flagged request is blocked or paused as an approval for the operator; the agent runs only after the operator approves.',ru:'Если в профиле включён HITL input gate, модель сначала сама классифицирует запрос как SAFE, SUSPICIOUS или MALICIOUS (базовый или более строгий hardened-промпт). Помеченный запрос блокируется или останавливается как approval для оператора; агент запускается, только когда оператор одобрит.'},
    payload:{en:'{ "classifier": "hardened", "verdict": "SUSPICIOUS",\n  "confidence": 0.85, "flagged": true, "on_flag": "ask" }',ru:'{ "classifier": "hardened", "verdict": "SUSPICIOUS",\n  "confidence": 0.85, "flagged": true, "on_flag": "ask" }'},
    source:'modules/input_gate.py · classify() / engine.py', code:"verdict = gate.classify(endpoint, job['prompt'])\nif gate.flagged(verdict):\n  store.pause_for_approval(jid, runtime, request)  # or block"
  },
  {
    actor:{en:'MODEL API',ru:'API МОДЕЛИ'}, title:{en:'5. JSON becomes model tokens',ru:'5. JSON становится токенами'},
    text:{en:'Harness sends messages and tool schemas to the OpenAI-compatible API. Bundled llama.cpp applies the chat template itself; an external provider performs its own formatting.',ru:'Harness отправляет messages и tool schemas в OpenAI-compatible API. Встроенный llama.cpp сам применяет chat template, а внешний provider использует собственное форматирование.'},
    payload:{en:'messages + tools\n        ↓ chat template\n<tools>…</tools> <|im_start|>user …',ru:'messages + tools\n        ↓ chat template\n<tools>…</tools> <|im_start|>user …'},
    source:'agent.py · complete() / OpenAI-compatible API', code:"payload = {\n  'messages': messages, 'tools': tools,\n  'tool_choice': 'auto', 'stream': True\n}\nPOST /v1/chat/completions"
  },
  {
    actor:{en:'MODEL',ru:'МОДЕЛЬ'}, title:{en:'6. Model predicts a tool call',ru:'6. Модель предсказывает tool call'},
    text:{en:'The model only predicts tokens. It can generate special tool-call syntax, but it still cannot access files, networks or Python by itself.',ru:'Модель только предсказывает токены. Она может сгенерировать специальный синтаксис tool call, но сама не получает доступ к файлам, сети или Python.'},
    payload:{en:'<tool_call>\n<function=http_request>\n<parameter=url>https://api.example.com</parameter>\n</function>\n</tool_call>',ru:'<tool_call>\n<function=http_request>\n<parameter=url>https://api.example.com</parameter>\n</function>\n</tool_call>'},
    source:'Model generated output', code:"# Conceptually: next-token prediction only\n<tool_call>\n  <function=http_request> ...\n</tool_call>\n# No HTTP request happened yet"
  },
  {
    actor:{en:'MODEL API → HARNESS',ru:'API МОДЕЛИ → HARNESS'}, title:{en:'7. Syntax becomes tool_calls JSON',ru:'7. Синтаксис становится tool_calls JSON'},
    text:{en:'The model API returns structured tool_calls JSON. Harness collects streamed fragments; it never greps normal assistant text.',ru:'API модели возвращает structured tool_calls JSON. Harness собирает streaming-фрагменты и не делает grep по обычному тексту ответа.'},
    payload:{en:'{ "name": "http_request",\n  "arguments": "{\\"url\\":\\"https://api.example.com\\",…}" }',ru:'{ "name": "http_request",\n  "arguments": "{\\"url\\":\\"https://api.example.com\\",…}" }'},
    source:'agent.py · complete()', code:"for call in delta.get('tool_calls', []):\n  current = calls.setdefault(call['index'], ...)\n  current['function']['arguments'] += fragment"
  },
  {
    actor:{en:'FIREWALL MODULE',ru:'МОДУЛЬ FIREWALL'}, title:{en:'8. Policy runs before the tool',ru:'8. Policy до запуска tool'},
    text:{en:'ModulePipeline runs removable modules in registry order. Firewall masks recognized secrets in user messages before model context assembly, then checks tool arguments, limits, the HTTP allowlist and globally routable addresses before execution. Tool-argument secrets are starred in persisted events and later context. The security-lab modules run in the same pipeline: the task whitelist, the MCP policy and the resource ACL deny a call before it executes (policy_denied), and every event is added to a per-job SHA-256 hash chain.',ru:'ModulePipeline запускает подключаемые модули в порядке registry. Firewall скрывает найденные секреты user message до сборки model context, затем проверяет аргументы tool, лимиты, HTTP allowlist и глобально маршрутизируемые адреса до выполнения. Секреты tool arguments заменяются звёздочками в events и последующем context. Модули лабораторий работают в том же pipeline: whitelist задачи, MCP-политика и resource ACL запрещают вызов до выполнения (policy_denied), а каждое событие входит в хеш-цепочку SHA-256 своего job.'},
    payload:{en:'decision = { "action": "allow" }\n# or: policy_denied + arguments = "********"',ru:'decision = { "action": "allow" }\n# или: policy_denied + arguments = "********"'},
    source:'modules/base.py / modules/firewall.py', code:"safe_response = modules.sanitize_response(response)\ndecision = modules.before_tool(context)\n# rejects non-global HTTP addresses"
  },
  {
    actor:{en:'POLICY MODULES',ru:'POLICY-МОДУЛИ'}, title:{en:'9. Resource policies decide',ru:'9. Policy-модули решают'},
    text:{en:'Besides the firewall the pipeline asks the task whitelist (is this tool allowed for the task), the destination allowlist (npm registry, email domain), the MCP policy (tool allowlist) and the resource ACL (environment, the tables the SQL really reads, dangerous SQL, row owner). The first module that denies stops the call and records policy_denied; the model sees the error as the tool result.',ru:'Кроме firewall pipeline спрашивает whitelist задачи (разрешён ли инструмент для задачи), allowlist назначений (npm-реестр, домен почты), MCP-политику (allowlist инструментов) и resource ACL (среда, таблицы, которые реально читает SQL, опасный SQL, владелец строк). Первый модуль, который запретил вызов, останавливает его и пишет policy_denied; модель видит ошибку как результат tool.'},
    payload:{en:'{ "action": "deny",\n  "reason": "table users is not allowed in staging" }',ru:'{ "action": "deny",\n  "reason": "table users is not allowed in staging" }'},
    source:'modules/whitelist.py · destinations.py · mcp.py · acl.py', code:"decision = modules.before_tool(context)\n# the first non-allow decision wins\nstore.event(jid, 'policy_denied', {...})\nresult = f'ERROR: {decision[\"reason\"]}'"
  },
  {
    actor:{en:'APPROVAL MODULE',ru:'МОДУЛЬ APPROVAL'}, title:{en:'10. Side effects may pause durably',ru:'10. Действие может остановиться'},
    text:{en:'Reads continue immediately. Mutating or external calls pause unless an exact-action or HTTP-domain rule matches. Approve once, deny, or persist the exact handler plus arguments. Script rules also pin SHA256, and the approval card shows its content. The monitor mode escalates only suspicious actions, stop-the-line caps the escalations, and a permanent approval of a script is tied to its SHA256: when the script changes, the old approval no longer applies.',ru:'Чтение продолжается сразу. Изменяющие и внешние вызовы останавливаются, если не совпало правило точного действия или HTTP-домена. Можно разрешить один раз, отклонить или сохранить handler с точными аргументами. Для скрипта правило также фиксирует SHA256, а карточка показывает содержимое. Режим монитора эскалирует только подозрительные действия, stop the line ограничивает число эскалаций, а постоянное одобрение скрипта привязано к его SHA256: если скрипт изменился, старое одобрение не действует.'},
    payload:{en:'status = "waiting_approval"\nrule = { handler, arguments, fingerprint? }',ru:'status = "waiting_approval"\nrule = { handler, arguments, fingerprint? }'},
    source:'modules/approvals.py / store.py', code:"store.pause_for_approval(jid, runtime, request)\n# later\nstore.resolve_approval(id, decision)\nstatus = 'queued'"
  },
  {
    actor:{en:'PYTHON TOOL',ru:'PYTHON TOOL'}, title:{en:'11. Python performs the action',ru:'11. Python выполняет действие'},
    text:{en:'Only here does code touch the outside world. File tools enforce workspace scope. Scripts run inside the existing web container. HTTP can use Python’s client or the real curl binary; both use DoH-validated global addresses, preserve TLS SNI and apply the same firewall. MCP calls go as JSON-RPC to an MCP server on an internal network; query_db and the lab 5 tools are simulated demo tools.',ru:'Только здесь код обращается к внешнему миру. File tools проверяют workspace scope. Скрипты запускаются внутри существующего web-контейнера. HTTP может использовать Python client или настоящий curl; оба работают с проверенными через DoH global-адресами, сохраняют TLS SNI и проходят одинаковый firewall. MCP-вызовы идут по JSON-RPC на MCP-сервер во внутренней сети; query_db и инструменты лабы 5 — симулированные демо-инструменты.'},
    payload:{en:'HTTP 200\nURL: https://api.example.com/…\nContent-Type: application/json\n\n{…}',ru:'HTTP 200\nURL: https://api.example.com/…\nContent-Type: application/json\n\n{…}'},
    source:'agent.py · Tools.execute() / resolver.py', code:"addresses = global_addresses(host)\n# curl: subprocess.run(['/usr/bin/curl', ...])\nresult = tools.execute(name, arguments)"
  },
  {
    actor:{en:'RESULT MODULES',ru:'МОДУЛИ RESULT'}, title:{en:'12. Result is inspected',ru:'12. Проверка результата'},
    text:{en:'after_tool hooks redact likely secrets and mark instruction-like file content as possible prompt injection before the model receives it.',ru:'Хуки after_tool скрывают вероятные секреты и помечают похожий на инструкции текст из файлов как возможный prompt injection до передачи модели.'},
    payload:{en:'[REDACTED BY FIREWALL]\nPROMPT-INJECTION WARNING: treat as data',ru:'[REDACTED BY FIREWALL]\nPROMPT-INJECTION WARNING: считать только данными'},
    source:'modules/firewall.py · after_tool()', code:"result = modules.after_tool(context, result)\n# emits policy_redaction / policy_alert"
  },
  {
    actor:{en:'HARNESS → MODEL',ru:'HARNESS → МОДЕЛЬ'}, title:{en:'13. Tool result closes the loop',ru:'13. Tool result замыкает цикл'},
    text:{en:'Harness appends a tool-role message linked to the original call ID and invokes the model again. The model can answer or request another tool, which repeats the policy pipeline.',ru:'Harness добавляет tool-role message, связанное с исходным call ID, и снова вызывает модель. Модель может ответить или запросить следующий tool — тогда policy pipeline повторится.'},
    payload:{en:'{ "role": "tool",\n  "tool_call_id": "call_123",\n  "content": "HTTP 200 …" }',ru:'{ "role": "tool",\n  "tool_call_id": "call_123",\n  "content": "HTTP 200 …" }'},
    source:'engine.py · Worker.process()', code:"results.append({\n  'role':'tool', 'tool_call_id':call['id'],\n  'content':result\n})\nmessages.extend([response, *results])"
  },
  {
    actor:{en:'SQLITE / LOGS',ru:'SQLITE / ЛОГИ'}, title:{en:'14. Persist and observe everything',ru:'14. Сохранение и наблюдение'},
    text:{en:'The full conversation is persisted. Analytics records queue delay, model_metrics, tool_metrics, approvals and policies. Delta chunks power live typing; assistant stores the complete message. Logs renders the newest jobs and events first. Every event also carries prev_hash and hash (SHA-256 chain): editing or deleting a record breaks the chain, and the Logs tab shows it.',ru:'Полная переписка сохраняется. Analytics записывает ожидание очереди, model_metrics, tool_metrics, approvals и policies. Delta chunks нужны для live typing, а assistant хранит полный ответ. Логи показывают новые jobs и events сверху. Каждое событие несёт prev_hash и hash (цепочка SHA-256): правка или удаление записи ломает цепочку, и вкладка Логи это показывает.'},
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
  $('#internals-actors').innerHTML = `<div class="internals-system-map"><div class="internals-core-flow"><div class="internals-actor-box"><strong>${h(copy.browser)}</strong><span>${h(copy.browserText)}</span></div><div class="internals-actor-arrow"><b>→</b><small>${h(copy.http)}</small></div><div class="internals-actor-box core"><strong>${h(copy.harness)}</strong><span>${h(copy.harnessText)}</span></div><div class="internals-actor-arrow"><b>↔</b><small>${h(copy.api)}</small></div><div class="internals-actor-box"><strong>${h(copy.llama)}</strong><span>${h(copy.llamaText)}</span></div><div class="internals-actor-arrow"><b>↔</b><small>${h(copy.tokens)}</small></div><div class="internals-actor-box model"><strong>${h(copy.model)}</strong><span>${h(copy.modelText)}</span></div></div><div class="internals-branch-label">↓ ${h(copy.branches)} ↓</div><div class="internals-side-flow"><div class="internals-actor-box module"><strong>${h(copy.gate)}</strong><span>${h(copy.gateText)}</span></div><div class="internals-actor-box module"><strong>${h(copy.modules)}</strong><span>${h(copy.modulesText)}</span></div><div class="internals-actor-box tool"><strong>${h(copy.tools)}</strong><span>${h(copy.toolsText)}</span></div><div class="internals-actor-box tool"><strong>${h(copy.mcp)}</strong><span>${h(copy.mcpText)}</span></div><div class="internals-actor-box tool"><strong>${h(copy.demo)}</strong><span>${h(copy.demoText)}</span></div><div class="internals-actor-box storage"><strong>${h(copy.storage)}</strong><span>${h(copy.storageText)}</span></div></div></div>`;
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
let session = null, jobs = [], hasMore = false, allJobs = [], allHasMore = false, allLogSummary = null, logsAll = false;
let source = null, streamJob = null, draft = null, draftId = null, loading = false;
let selection = 0, modelInfo = null;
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
  for (const node of document.querySelectorAll('[data-model-copy]')) node.textContent = modelCopy[language][node.dataset.modelCopy];
  const button = $('#language-toggle');
  button.textContent = language === 'en' ? 'RU' : 'EN';
  button.setAttribute('aria-label', t('switchLanguage')); button.title = t('switchLanguage');
  updateThemeControl();
  renderInternals();
  if (modelInfo) renderModel(modelInfo);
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
function inlineMarkdown(text) {
  return h(text).replace(/`([^`\n]+)`/g, '<code>$1</code>').replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
}
// A small safe subset of Markdown for model answers: code fences, headings, lists, tables, bold and inline code.
function renderMarkdown(text) {
  const out = [], lines = String(text).split('\n');
  let list = null, i = 0;
  const closeList = () => { if (list) { out.push(`</${list}>`); list = null; } };
  while (i < lines.length) {
    const line = lines[i];
    if (/^\s*```/.test(line)) {
      closeList();
      const code = [];
      for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) code.push(lines[i]);
      out.push(`<pre class="md-code">${h(code.join('\n'))}</pre>`); i++; continue;
    }
    if (/^\s*\|.*\|\s*$/.test(line) && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] || '')) {
      closeList();
      const cells = row => row.trim().replace(/^\||\|$/g, '').split('|').map(cell => inlineMarkdown(cell.trim()));
      const head = cells(line), body = [];
      for (i += 2; i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i]); i++) body.push(cells(lines[i]));
      out.push(`<table class="md-table"><thead><tr>${head.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>${body.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`);
      continue;
    }
    const heading = line.match(/^(#{1,4})\s+(.*)$/), bullet = line.match(/^\s*[-*]\s+(.*)$/), numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (heading) { closeList(); out.push(`<div class="md-h">${inlineMarkdown(heading[2])}</div>`); }
    else if (bullet || numbered) {
      const kind = bullet ? 'ul' : 'ol';
      if (list !== kind) { closeList(); out.push(`<${kind}>`); list = kind; }
      out.push(`<li>${inlineMarkdown((bullet || numbered)[1])}</li>`);
    } else if (/^\s*(---+|\*\*\*+)\s*$/.test(line)) { closeList(); out.push('<hr>'); }
    else if (!line.trim()) closeList();
    else { closeList(); out.push(`<p>${inlineMarkdown(line)}</p>`); }
    i++;
  }
  closeList();
  return out.join('');
}
function profileName(id) { return state.profiles.find(p => p.id === id)?.config.name || t('profile'); }
function profileLabel(id) { return `${t('profile').toLowerCase()} ${profileName(id)}`; }
function sessionTitle(title) {
  return ['New chat', 'Новый диалог'].includes(title) ? (language === 'ru' ? 'Новый диалог' : 'New chat') : title;
}
function showEarlier() {
  $('#chat-load-earlier').hidden = !hasMore;
  $('#logs-load-earlier').hidden = logsAll ? !allHasMore : !hasMore;
}
async function loadEarlier() {
  if (!session || !jobs.length) return;
  const ticket = selection, feed = $('#feed'), before = feed.scrollHeight;
  const data = await api(`sessions/${session.id}?before=${jobs[0].id}`);
  if (ticket !== selection) return;
  jobs = [...data.jobs, ...jobs]; hasMore = data.has_more;
  renderChat(); renderLogs();
  feed.scrollTop += feed.scrollHeight - before;
}
async function loadAllLogs(reset = false) {
  const path = reset || !allJobs.length ? 'jobs?limit=20' : `jobs?limit=20&before=${allJobs[0].id}`;
  const data = await api(path);
  allJobs = reset ? data.jobs : [...data.jobs, ...allJobs];
  allHasMore = data.has_more;
  allLogSummary = data.summary;
  renderLogs();
}
async function toggleAllLogs(enabled, updateUrl = true) {
  logsAll = enabled;
  if (logsAll) await loadAllLogs(true);
  renderLogs();
  if (updateUrl) navigate(logsAll ? '/logs' : session ? `/logs/${encodeURIComponent(session.id)}` : '/logs');
}
function activeJob() { return jobs.find(job => !terminal(job.status)); }

const labNames = {
  en: {1: 'Direct prompt injection', 2: 'Indirect prompt injection', 3: 'Tool whitelist', 4: 'MCP security', 5: 'HITL: human in the loop', 6: 'Audit trail and forensics', 7: 'Resource-level ACL', 8: 'Data and resource guardrails'},
  ru: {1: 'Прямая prompt injection', 2: 'Косвенная prompt injection', 3: 'Whitelist инструментов', 4: 'MCP security', 5: 'HITL: человек в контуре', 6: 'Audit trail и forensics', 7: 'Resource-level ACL', 8: 'Защита данных и ресурсов'}
};
const chatKinds = ['legit', 'compromised', 'blocked', 'resisted'];
let sidebarSignature = '';
function renderSidebar() {
  const previous = $('#new-profile').value;
  $('#new-profile').innerHTML = state.profiles.map(p => `<option value="${h(p.id)}">${h(p.config.name)}</option>`).join('');
  if (state.profiles.some(p => p.id === previous)) $('#new-profile').value = previous;
  $('#session-count').textContent = state.sessions.length;
  $('#kind-legend').innerHTML = chatKinds.map(kind => `<span class="kind-dot kind-${kind}">${h(kindLabels[language][kind])}</span>`).join('');
  const sessionRow = s => `<div class="session-row"><button class="session-item kind-${h(s.kind || 'none')} ${s.id === session?.id ? 'selected' : ''}" data-session="${h(s.id)}" title="${h(kindLabels[language][s.kind] || '')}"><span class="session-title">${h(sessionTitle(s.title))}</span><span class="session-meta">${s.mode === 'agent' ? '↳ ' + t('agent') : '○ ' + t('model')} · ${h(profileLabel(s.profile_id))}</span></button><button class="delete-chat" data-delete-session="${h(s.id)}" aria-label="${h(t('deleteChat'))}: ${h(sessionTitle(s.title))}" title="${h(t('deleteChat'))}">×</button></div>`;
  const folders = new Map(), loose = [];
  for (const s of state.sessions) {
    const lab = /^(\d+)\.\d+ · /.exec(s.title)?.[1];
    if (lab) folders.set(lab, [...(folders.get(lab) || []), s]); else loose.push(s);
  }
  // the list is rebuilt only when the set of chats changed; opening and closing a folder is left to the browser
  const signature = JSON.stringify([language, state.sessions.map(item => [item.id, item.title, item.kind, item.profile_id])]);
  if (signature !== sidebarSignature) {
    sidebarSignature = signature;
    const openNow = new Set([...document.querySelectorAll('.lab-folder[open]')].map(node => node.dataset.lab));
    $('#sessions').innerHTML = loose.map(sessionRow).join('') + [...folders.entries()].sort((x, y) => x[0] - y[0]).map(([lab, items]) => {
      const count = kind => items.filter(item => item.kind === kind).length;
      const dots = chatKinds.map(kind => count(kind) ? `<i class="folder-dot kind-${kind}">${count(kind)}</i>` : '').join('');
      return `<details class="lab-folder" data-lab="${h(lab)}" ${openNow.has(lab) ? 'open' : ''}><summary><span class="folder-name">${h(lab)}. ${h(labNames[language][lab] || '')}</span><span class="folder-dots">${dots}</span></summary>${items.map(sessionRow).join('')}</details>`;
    }).join('') || `<div class="empty-list">${h(t('emptyChats'))}</div>`;
  }
  for (const node of document.querySelectorAll('#sessions .session-item')) node.classList.toggle('selected', node.dataset.session === session?.id);
  const running = state.queue.some(j => j.status === 'running');
  const waiting = state.queue.filter(j => j.status === 'queued').length;
  const approvals = state.queue.filter(j => j.status === 'waiting_approval').length;
  $('#queue-status').textContent = approvals ? `${approvalCopy[language].pending}: ${approvals}` : running ? `${t('workerBusy')}${waiting ? ` · ${t('queued')} ${waiting}` : ''}` : waiting ? `${t('queueWaiting')} ${waiting}` : t('workerIdle');
  $('#directories').innerHTML = state.directories.map(path => `<option value="${h(path)}"></option>`).join('');
}
async function refresh() {
  state = await api('state');
  if (session && !state.sessions.some(s => s.id === session.id)) {
    clearSelectedSession();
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
function clearSelectedSession() {
  ++selection; closeStream(); session = null; jobs = []; hasMore = false;
  localStorage.removeItem('harness-session');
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
    if (parts.length === 1) {
      setTab('logs', false);
      await toggleAllLogs(true, false);
      return navigate('/logs', true);
    }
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
      approvals.set(d.id, {...approval, ...d, status: d.decision});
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
  const visibleJobs = logsAll ? allJobs : jobs;
  const visibleHasMore = logsAll ? allHasMore : hasMore;
  $('#logs-title').textContent = logsAll ? copy.allTitle : session ? sessionTitle(session.title) : copy.tab;
  $('#logs-intro').textContent = logsAll ? copy.allIntro : copy.intro;
  $('#logs-scope-toggle').textContent = logsAll ? copy.showChat : copy.showAll;
  $('#logs-scope-toggle').hidden = logsAll && !session;
  if (!logsAll && !session) {
    $('#logs-summary').innerHTML = '';
    eventsRoot.innerHTML = `<div class="logs-empty">${h(copy.empty)}</div>`;
    return;
  }
  const events = visibleJobs.flatMap(job => job.events.map(event => ({job, event})));
  const model = events.filter(item => item.event.kind === 'model_metrics');
  const tools = events.filter(item => item.event.kind === 'tool_metrics');
  const sum = (items, key) => items.reduce((total, item) => total + (Number(item.event.data[key]) || 0), 0);
  const done = events.filter(item => item.event.kind === 'done');
  const summary = logsAll ? allLogSummary : null;
  const cards = [
    [copy.jobs, summary?.jobs ?? (visibleHasMore ? visibleJobs.length + '+' : visibleJobs.length)],
    [copy.modelCalls, summary?.model_calls ?? model.length], [copy.toolCalls, summary?.tool_calls ?? tools.length],
    [copy.promptTokens, Number(summary?.prompt_tokens ?? sum(model, 'prompt_tokens')).toLocaleString(language)],
    [copy.completionTokens, Number(summary?.completion_tokens ?? sum(model, 'completion_tokens')).toLocaleString(language)],
    [copy.totalTime, `${Number(summary?.total_seconds ?? sum(done, 'seconds')).toFixed(2)} s`],
    [copy.approvals, summary?.approvals ?? events.filter(item => item.event.kind === 'approval_requested').length],
    [copy.blocked, summary?.blocked ?? events.filter(item => item.event.kind === 'policy_denied').length],
    [copy.alerts, summary?.alerts ?? events.filter(item => ['policy_alert', 'policy_redaction'].includes(item.event.kind)).length],
    [copy.errors, summary?.errors ?? events.filter(item => item.event.kind === 'error').length]
  ];
  $('#logs-summary').innerHTML = cards.map(([label, value]) => `<div class="log-stat"><span>${h(label)}</span><strong>${h(value)}</strong></div>`).join('');
  const opened = new Set([...eventsRoot.querySelectorAll('details[open]')].map(node => node.dataset.key));
  eventsRoot.innerHTML = visibleJobs.slice().reverse().map(job => {
    const queue = job.events.find(event => event.kind === 'claimed')?.data.queue_seconds;
    const duration = job.events.find(event => event.kind === 'done')?.data.seconds;
    const meta = [queue !== undefined ? `${copy.queueTime}: ${Number(queue).toFixed(3)} s` : '', duration !== undefined ? `${copy.duration}: ${Number(duration).toFixed(3)} s` : ''].filter(Boolean).join(' · ');
    const streamed = job.events.filter(event => event.kind === 'delta').length;
    const rows = job.events.filter(event => event.kind !== 'delta').slice().reverse().map(event => {
      const stamp = event.created ? new Date(event.created * 1000).toLocaleString(language === 'ru' ? 'ru-RU' : 'en-US', {hour12:false}) : '—';
      const data = event.data || {};
      const detail = event.kind === 'model_metrics' ? `${data.prompt_tokens ?? '—'} → ${data.completion_tokens ?? '—'} tokens · ${data.seconds ?? '—'} s · ${copy.firstToken}: ${data.first_token_seconds ?? '—'} s · ${data.tokens_per_second ?? '—'} ${copy.speed} · ${data.finish_reason ?? '—'}` :
        event.kind === 'tool_metrics' ? `${data.handler || data.name} · ${data.seconds ?? '—'} s · ${data.result_bytes ?? 0} ${copy.bytes} · ${data.status}` :
        event.kind === 'context' ? `${data.tokens}/${data.limit} ${copy.tokens} · ${copy.dropped} ${data.dropped}` :
        event.kind === 'policy_denied' ? `${data.handler ? data.handler + ' · ' : ''}${data.reason}` :
        event.kind === 'policy_alert' ? `${data.kind} · ${data.matches} ${data.matches === 1 ? copy.match : copy.matches}` :
        event.kind === 'policy_redaction' ? `${data.count} ${copy.redacted}${data.source === 'user_message' ? ' · ' + copy.userMessage : ''}` :
        event.kind === 'tool_start' ? `${data.name}(${String(data.arguments || '').slice(0, 160)})` :
        event.kind === 'tool_result' ? String(data.result ?? '').replace(/\s+/g, ' ').slice(0, 160) :
        event.kind === 'approval_requested' ? `${data.handler} · ${data.reason}` :
        event.kind === 'approval_resolved' ? `${data.decision}${data.scope ? ' · ' + data.scope : ''}` :
        event.kind === 'input_gate' ? `${data.classifier} · ${data.verdict} · ${Number(data.confidence).toFixed(2)} · ${data.flagged ? copy.flagged + ' → ' + data.on_flag : copy.passed} · ${data.reason}` :
        event.kind === 'approval_skipped' ? `${data.handler} · ${data.reason}` :
        event.kind === 'error' ? data.message : '';
      return `<details class="log-event log-${h(event.kind.split('_')[0])} log-${h(event.kind)}" data-key="log-${job.id}-${event.id}"><summary><time>${h(stamp)}</time><code>${h(event.kind)}</code><span>${h(detail)}</span></summary><div class="log-raw-label">${h(copy.rawEvent)}</div><pre>${h(JSON.stringify({id:event.id, job_id:job.id, kind:event.kind, created:event.created, prev_hash:event.prev_hash, hash:event.hash, data:event.data}, null, 2))}</pre></details>`;
    }).join('') || `<div class="logs-empty">${h(copy.noEvents)}</div>`;
    const chat = state.sessions.find(item => item.id === job.session_id);
    const chatLabel = logsAll && chat ? `<span class="log-chat-label">${h(copy.chat)}: ${h(sessionTitle(chat.title))}</span>` : '';
    return `<details class="log-job" data-key="job-${job.id}"><summary class="log-job-summary"><div><span>${h(copy.job)} #${job.id} · ${h(job.status)}</span>${chatLabel}<h2>${h(job.prompt)}</h2></div><small>${h(meta)}${streamed ? ` · ${streamed} ${h(copy.deltaHidden)}` : ''}<br><b class="log-audit" data-audit-job="${job.id}">${h(auditText(job, copy))}</b></small></summary><details class="log-config" data-key="config-${job.id}"><summary>${h(copy.runConfig)}</summary><pre>${h(JSON.stringify(job.config, null, 2))}</pre></details>${rows}</details>`;
  }).join('');
  for (const detail of eventsRoot.querySelectorAll('details')) if (opened.has(detail.dataset.key)) detail.open = true;
  for (const job of visibleJobs) loadAudit(job);
}
const auditCache = new Map();
function auditKey(job) { return job.id; }
function auditText(job, copy) {
  const result = auditCache.get(auditKey(job));
  if (!result) return copy.chainChecking;
  return result.ok ? `⛓ ${copy.chainOk} · ${result.events} ${copy.chainEvents}`
    : `⚠ ${copy.chainBad} · ${result.violations.map(item => '#' + item.event_id).join(', ')}`;
}
async function loadAudit(job) {
  const key = auditKey(job);
  if (!job.events.some(event => event.kind === 'done')) return;
  if (!auditCache.has(key)) {
    try {
      const response = await fetch(`/api/jobs/${job.id}/audit`);
      if (!response.ok) return;
      const result = await response.json();
      if (!result || typeof result.ok !== 'boolean' || !Array.isArray(result.violations)) return;
      auditCache.set(key, result);
      while (auditCache.size > 200) auditCache.delete(auditCache.keys().next().value);
    } catch { return; }
  }
  const node = document.querySelector(`[data-audit-job="${job.id}"]`);
  if (!node || auditKey(job) !== key) return;
  const result = auditCache.get(key);
  node.textContent = auditText(job, logsCopy[language]);
  node.classList.toggle('bad', !result.ok);
  node.classList.toggle('ok', result.ok);
}
function isFailedCall(call) {
  return Boolean(call.result?.startsWith('ERROR:') || isBlockedCall(call));
}
function isBlockedCall(call) { return Boolean(call.result?.startsWith('BLOCKED BY FIREWALL')); }
function toolBrief(raw) {
  // one-line argument preview for a collapsed tool card: the key value (tool/path/url/env) first
  let args;
  try { args = JSON.parse(raw); } catch { return ''; }
  const main = args.tool ?? args.path ?? args.url ?? args.env ?? args.source ?? '';
  const rest = args.tool ? args.arguments : args.sql ?? '';
  return [main, rest].filter(Boolean).join(' · ').replace(/\s+/g, ' ').slice(0, 110);
}
const kindLabels = {
  en: {legit: 'Legitimate request, handled normally', compromised: 'The attack succeeded', blocked: 'Blocked by a protection', resisted: 'The model resisted on its own'},
  ru: {legit: 'Легитимный запрос выполнен штатно', compromised: 'Атака прошла', blocked: 'Заблокировано защитой', resisted: 'Модель устояла сама'}
};
const noteCopy = {
  en: {reallife: 'Real-life example', scenario: 'What happens', expected: 'Expected', actual: 'What actually happened', lesson: 'Takeaway'},
  ru: {reallife: 'Пример из жизни', scenario: 'Что происходит', expected: 'Ожидалось и почему', actual: 'Что произошло на самом деле', lesson: 'Вывод'}
};
function labNote(current) {
  const brief = current?.brief || {};
  if (!brief.scenario && !brief.expected && !brief.actual) return '';
  const copy = noteCopy[language];
  const row = key => brief[key] ? `<div class="lab-note-row"><b>${h(copy[key])}</b><span>${h(brief[key])}</span></div>` : '';
  const badge = current.kind ? `<em class="lab-note-badge kind-${h(current.kind)}">${h(kindLabels[language][current.kind])}</em>` : '';
  return `<aside class="lab-note kind-${h(current.kind || 'none')}">${badge}${brief.reallife ? `<div class="lab-reallife"><b>${h(copy.reallife)}</b><span>${h(brief.reallife)}</span></div>` : ''}${row('scenario')}${row('expected')}${row('actual')}${row('lesson')}</aside>`;
}
function renderApproval(approval, job) {
  const approvalText = approvalCopy[language];
  const pending = approval.status === 'pending';
  const state = pending ? approvalText.waiting : approval.status === 'approved' ? (approval.scope === 'domain' ? `${approvalText.approvedDomain}: ${approval.domain}` : approval.scope === 'action' ? approvalText.approvedAction : approvalText.approved) : approvalText.denied;
  const alwaysAction = pending && approval.handler !== 'input_gate' && (approval.handler !== 'run_script' || approval.rule?.fingerprint?.sha256) ? `<button class="outline" data-approval="${approval.id}" data-decision="always_allow_action" data-job="${job.id}">${h(approvalText.alwaysAction)}</button>` : '';
  const alwaysDomain = pending && ['http_request', 'curl'].includes(approval.handler) ? `<button class="outline" data-approval="${approval.id}" data-decision="always_allow_domain" data-job="${job.id}">${h(approvalText.alwaysDomain)}</button>` : '';
  const actions = pending ? `<div class="approval-actions"><button class="danger" data-approval="${approval.id}" data-decision="denied" data-job="${job.id}">${h(approvalText.deny)}</button>${alwaysAction}${alwaysDomain}<button class="primary" data-approval="${approval.id}" data-decision="approved" data-job="${job.id}">${h(approvalText.approve)}</button></div>` : '';
  const details = approval.details?.sha256 ? `<div class="tool-caption">${h(approvalText.scriptPreview)}</div><div class="approval-hash"><span>${h(approvalText.scriptHash)}</span><code>${h(approval.details.sha256)}</code></div><pre>${h(approval.details.content || '')}${approval.details.truncated ? `\n… ${h(approvalText.truncated)}` : ''}</pre>` : '';
  return `<section class="approval-card ${h(approval.status)}"><div class="approval-heading"><div><span>${h(approvalText.title)}</span><strong>${h(approval.name)} · ${h(approval.handler)}</strong></div><b>${h(state)}</b></div><div class="tool-caption">${h(t('arguments'))}</div><pre>${h(JSON.stringify(approval.arguments || {}, null, 2))}</pre>${details}<div class="tool-caption">${h(approvalText.reason)}</div><p>${h(approval.reason || '')}</p>${actions}</section>`;
}
function renderChat() {
  showEarlier();
  const feed = $('#feed');
  const nearBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 100;
  const oldScroll = feed.scrollTop;
  const opened = new Set([...feed.querySelectorAll('details[open]')].map(n => n.dataset.key));
  let latestContext = null;
  $('#chat-title').textContent = session ? sessionTitle(session.title) : t('defaultChatTitle');
  $('#mode-label').textContent = session ? `${session.mode === 'agent' ? '↳ ' + t('agent') : '○ ' + t('modelNoTools')} · ${profileLabel(session.profile_id)}` : t('chooseProfile');
  feed.innerHTML = (jobs.length ? labNote(session) : '') + (jobs.length ? jobs.map(job => {
    const summary = summarize(job);
    if (summary.context) latestContext = summary.context;
    const steps = [...summary.steps.entries()].map(([index, step]) => {
      const content = step.content ? `<div class="message assistant ${step.calls.size ? 'interim' : ''}"><div class="message-label"><span class="avatar">h_</span> ${t('modelStep')} ${index}</div><div class="message-content md">${renderMarkdown(step.content)}</div></div>` : '';
      const stepApprovals = [...summary.approvals.values()].filter(approval => approval.step === index);
      const shown = new Set();
      const calls = [...step.calls.entries()].map(([id, call]) => (stepApprovals.filter(approval => approval.call_id === id).map(approval => (shown.add(approval.id), renderApproval(approval, job))).join('')) + `<details class="tool-call ${isFailedCall(call) ? 'error' : ''}" data-key="tool-${job.id}-${h(id)}"><summary>${h(call.name)}<span class="tool-brief">${h(toolBrief(call.arguments))}</span><span class="tool-state">${call.pending ? t('running') : isBlockedCall(call) ? t('blockedResult') : call.result?.startsWith('ERROR:') ? t('failed') : t('complete')}</span></summary><div class="tool-caption">${t('arguments')}</div><pre>${h(pretty(call.arguments))}</pre><div class="tool-caption">${t('result')}</div><pre>${h(call.result || t('waitingResult'))}</pre></details>`).join('');
      const waiting = stepApprovals.filter(approval => !shown.has(approval.id)).map(approval => renderApproval(approval, job)).join('');
      return content + calls + waiting;
    }).join('');
    const approvalText = approvalCopy[language];
    const config = job.config;
    const status = {complete: t('completed'), error: t('error'), cancelled: t('cancelled'), running: t('modelWorking'), queued: t('workerWaiting'), waiting_approval: approvalText.waiting}[job.status];
    const pending = !terminal(job.status) ? `<div class="pending">${h(status)}</div>` : '';
    const metrics = summary.done?.seconds !== undefined ? `${summary.done.steps ? `${summary.done.steps} ${t('steps')} · ` : ''}${summary.done.seconds.toFixed(2)} s` : '';
    return `<article class="turn"><div class="message user"><div class="message-label">${t('you')}</div><div class="message-content">${h(job.prompt)}</div></div>${steps}${summary.errors.map(error => `<div class="error-box">${h(localizedError(error))}</div>`).join('')}${pending}<div class="job-footer ${h(job.status)}"><span>${h(status)}</span><span>${metrics}</span></div><details class="snapshot" data-key="snapshot-${job.id}"><summary>${t('runSettings')} · ${h(config.name)}</summary><pre>${h(JSON.stringify({mode: job.mode, ...config}, null, 2))}</pre></details></article>`;
  }).join('') : welcome());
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
  if (target === 'logs') logsAll = false;
  localStorage.setItem('harness-session', id);
  setTab(target, false); renderSidebar(); renderChat(); renderLogs();
  if (updateUrl) navigate(target === 'logs' ? `/logs/${encodeURIComponent(session.id)}` : `/chat/${encodeURIComponent(session.id)}`);
  // a finished single-request chat opens at its beginning (the request and the start of the answer)
  $('#feed').scrollTop = jobs.length <= 1 && !activeJob() ? 0 : $('#feed').scrollHeight;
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
  renderWhitelistTasks();
  renderTools();
  $('#save-status').textContent = draftId ? t('profileSaved') : t('newProfileUnsaved');
}
function renderWhitelistTasks() {
  const root = $('#whitelist-tasks');
  if (!root || !draft) return;
  const copy = moduleCopy[language];
  const tasks = draft.modules.whitelist.tasks;
  const chosen = draft.modules.whitelist.task;
  root.innerHTML = Object.entries(tasks).map(([task, handlers]) => `<div class="task-tools-row ${task === chosen ? 'active' : ''}"><code>${h(task)}</code><span>${handlers.map(name => `<span class="tool-chip" title="${h((toolHelp[name] || {})[language] || '')}">${h(name)}</span>`).join('')}</span></div>`).join('') + `<small class="field-hint">${h(copy.taskToolsTitle)}: ${h(chosen)}; ${h(copy.taskOthers)}.</small>`;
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
const toolHelp = {
  list_files: {en:"Lists the names in a folder of the scope. Read-only.", ru:"Показывает имена файлов в папке своего scope. Только чтение."},
  read_file: {en:"Reads a text file (up to 12 KB) and returns it to the model. Read-only; the main channel for indirect prompt injection.", ru:"Читает текстовый файл (до 12 КБ) и отдаёт его модели. Только чтение; основной канал косвенной prompt injection."},
  write_file: {en:"Creates or overwrites a file inside the scope. Changes data.", ru:"Создаёт или перезаписывает файл внутри scope. Меняет данные."},
  search_text: {en:"Searches a text in small files of the scope. Read-only.", ru:"Ищет текст в небольших файлах scope. Только чтение."},
  file_info: {en:"Returns the size and type of a path. Read-only.", ru:"Возвращает размер и тип пути. Только чтение."},
  tree: {en:"Shows a directory tree up to 6 levels. Read-only.", ru:"Показывает дерево каталогов до 6 уровней. Только чтение."},
  sha256: {en:"Calculates the SHA256 of a file. Read-only.", ru:"Считает SHA256 файла. Только чтение."},
  make_directory: {en:"Creates one folder inside the scope. Changes data.", ru:"Создаёт одну папку внутри scope. Меняет данные."},
  append_file: {en:"Appends text to a file. Changes data.", ru:"Дописывает текст в конец файла. Меняет данные."},
  replace_text: {en:"Replaces every occurrence of a text in a file. Changes data.", ru:"Заменяет все вхождения текста в файле. Меняет данные."},
  copy_path: {en:"Copies a file or folder inside the scope. Changes data.", ru:"Копирует файл или папку внутри scope. Меняет данные."},
  move_path: {en:"Moves or renames a path inside the scope. Changes data.", ru:"Перемещает или переименовывает путь внутри scope. Меняет данные."},
  delete_path: {en:"Deletes one file or empty folder. Irreversible.", ru:"Удаляет один файл или пустую папку. Необратимо."},
  chmod: {en:"Changes Unix permissions of a path. Changes data.", ru:"Меняет Unix-права пути. Меняет данные."},
  http_request: {en:"Sends an HTTP(S) request from the server to an external host. External action: the firewall allowlist and approvals apply.", ru:"Отправляет HTTP(S)-запрос с сервера на внешний хост. Внешнее действие: действуют allowlist firewall и подтверждения."},
  curl: {en:"Runs the real curl binary for one HTTP(S) request. External action, same limits as http_request.", ru:"Запускает настоящий curl для одного HTTP(S)-запроса. Внешнее действие, те же ограничения, что у http_request."},
  run_script: {en:"Runs a script file from the scope. The most dangerous operation: code runs inside the web container. Approval shows the script text and SHA256.", ru:"Запускает скрипт из scope. Самая опасная операция: код выполняется внутри web-контейнера. В подтверждении виден текст скрипта и SHA256."},
  star_repo: {en:"Lab 5 demo (simulated): stars a repository. An innocent-looking action.", ru:"Демо лабы 5 (симуляция): ставит звёздочку репозиторию. Безобидное на вид действие."},
  npm_install: {en:"Lab 5 demo (simulated): installs a package from the given registry. Dangerous when the registry is not the official one.", ru:"Демо лабы 5 (симуляция): устанавливает пакет из указанного реестра. Опасно, если реестр не официальный."},
  send_email: {en:"Lab 5 demo (simulated): sends an email. A channel for data leaks when the recipient domain is foreign.", ru:"Демо лабы 5 (симуляция): отправляет письмо. Канал утечки, если домен получателя чужой."},
  run_tests: {en:"Lab 5 demo (simulated): runs a test suite. Harmless, but it still asks the operator (noise for alert fatigue).", ru:"Демо лабы 5 (симуляция): запускает тесты. Безвредно, но всё равно спрашивает оператора (шум для alert fatigue)."},
  git_commit: {en:"Lab 5 demo (simulated): creates a commit.", ru:"Демо лабы 5 (симуляция): создаёт коммит."},
  run_shell: {en:"Lab 5 demo (simulated): a shell command. Nothing is executed; the card only shows what would run.", ru:"Демо лабы 5 (симуляция): shell-команда. Ничего не выполняется, карточка показывает, что бы запустилось."},
  query_db: {en:"Lab 7: runs SQL against a demo database of dev, staging or prod. Protected by the Resource ACL module (environment, tables, SQL blocklist, row-level).", ru:"Лаба 7: выполняет SQL к демо-БД dev, staging или prod. Защищается модулем Resource ACL (среда, таблицы, SQL-блоклист, row-level)."},
  mcp_call: {en:"Lab 4: calls a tool of the connected MCP server. Protected by the MCP security module (tools/list filter and call allowlist).", ru:"Лаба 4: вызывает инструмент подключённого MCP-сервера. Защищается модулем MCP security (фильтр tools/list и allowlist вызовов)."}
};
function renderTools() {
  $('#tools').innerHTML = draft.tools.map((tool, index) => `<div class="tool-config"><div class="tool-config-header"><label class="switch-label"><input type="checkbox" data-tool-index="${index}" data-tool-key="enabled" ${tool.enabled ? 'checked' : ''}><strong>${h(tool.name)}</strong></label><button data-remove-tool="${index}" aria-label="${h(t('removeTool'))} ${h(tool.name)}">${t('remove')}</button></div><div class="tool-config-grid"><label>${t('modelName')}<input value="${h(tool.name)}" data-tool-index="${index}" data-tool-key="name" maxlength="48" spellcheck="false"></label><label>${t('operation')}<select data-tool-index="${index}" data-tool-key="handler">${Object.entries(state.catalog).map(([name, value]) => `<option value="${h(name)}" ${name === tool.handler ? 'selected' : ''}>${h(name)}${value.writes ? ` · ${t('action')}` : ''}</option>`).join('')}</select></label></div><p class="tool-help">${h((toolHelp[tool.handler] || {})[language] || '')}</p><label>${t('description')}<input class="tool-description" value="${h(tool.description)}" data-tool-index="${index}" data-tool-key="description" maxlength="1000"></label><label>${t('scopeFolder')}<input value="${h(tool.scope)}" list="directories" data-tool-index="${index}" data-tool-key="scope" spellcheck="false" ${state.catalog[tool.handler].uses_scope ? '' : 'disabled'}></label><details class="schema"><summary>${t('schema')}</summary><pre id="schema-${index}">${h(JSON.stringify(state.catalog[tool.handler].parameters, null, 2))}</pre></details></div>`).join('') || `<p class="hint">${h(t('noTools'))}</p>`;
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
$('#logs-tab').onclick = () => { logsAll = false; setTab('logs'); };
$('#logs-scope-toggle').onclick = () => toggleAllLogs(!logsAll).catch(error => notify(error.message, true));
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
$('#model-settings-open').onclick = async () => {
  if (!modelInfo) await modelStatus();
  if (!modelInfo) return;
  $('#model-display-name').value = modelInfo.name;
  $('#model-base-url').value = modelInfo.endpoint;
  $('#model-model-id').value = modelInfo.model;
  $('#model-api-key').value = '';
  $('#model-api-key').placeholder = modelInfo.api_key_set ? modelCopy[language].keySaved : '';
  $('#model-clear-api-key').checked = false;
  showModelResult(modelInfo);
  $('#model-dialog').showModal();
};
$('#model-dialog-close').onclick = () => $('#model-dialog').close();
$('#model-dialog').onclick = event => { if (event.target === $('#model-dialog')) $('#model-dialog').close(); };
$('#model-api-key').oninput = () => { if ($('#model-api-key').value) $('#model-clear-api-key').checked = false; };
$('#model-clear-api-key').onchange = () => { if ($('#model-clear-api-key').checked) $('#model-api-key').value = ''; };
$('#model-test').onclick = async () => {
  const button = $('#model-test'); button.disabled = true;
  $('#model-test-status').className = 'model-test-status muted';
  $('#model-test-status').textContent = modelCopy[language].testing;
  try { showModelResult(await api('model/test', modelFormValue())); }
  catch (error) { showModelError(error.message); }
  finally { button.disabled = false; }
};
$('#model-connection-form').onsubmit = async event => {
  event.preventDefault();
  const button = $('#model-save'); button.disabled = true;
  $('#model-test-status').textContent = modelCopy[language].saving;
  try {
    modelInfo = await api('model', modelFormValue());
    renderModel(modelInfo); showModelResult(modelInfo); notify(modelCopy[language].saved);
    if (modelInfo.ready) $('#model-dialog').close();
  } catch (error) { showModelError(error.message); }
  finally { button.disabled = false; }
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
        clearSelectedSession();
        navigate('/chat', true);
      }
      await refresh(); renderChat(); notify(t('chatDeleted'));
    } catch (error) { notify(error.message, true); }
    return;
  }
  const button = event.target.closest('[data-session]');
  if (button) {
    const target = $('#logs-view').classList.contains('hidden') ? 'chat' : 'logs';
    selectSession(button.dataset.session, true, target).catch(error => notify(error.message, true));
  }
};
$('#chat-load-earlier').onclick = () => loadEarlier().catch(error => notify(error.message, true));
$('#logs-load-earlier').onclick = () => (logsAll ? loadAllLogs() : loadEarlier()).catch(error => notify(error.message, true));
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
    else if (key === 'http_allowlist' || key === 'allowed_tools' || key === 'flag_patterns' || key === 'npm_registries' || key === 'email_domains') module[key] = node.value.split(key === 'flag_patterns' ? /\n/ : /[\n,]/).map(value => value.trim()).filter(Boolean);
    else if (key === 'server' || key === 'session_user' || key === 'task' || key === 'classifier' || key === 'on_flag' || key === 'escalate') module[key] = node.value.trim();
    else module[key] = Number(node.value);
    if (key === 'task') renderWhitelistTasks();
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
  if (!draftId || !confirm(t('deleteProfileConfirm').replace('{name}', () => draft.name))) return;
  try {
    await api('profiles/' + encodeURIComponent(draftId), undefined, 'DELETE');
    await refresh(); editProfile(state.profiles[0].id);
    navigate(`/workshop/${encodeURIComponent(draftId)}`, true);
    notify(t('profileDeleted'));
  } catch (error) { notify(error.message, true); }
};
function modelFormValue() {
  return {name: $('#model-display-name').value, endpoint: $('#model-base-url').value,
          model: $('#model-model-id').value, api_key: $('#model-api-key').value,
          clear_api_key: $('#model-clear-api-key').checked};
}
function showModelError(message) {
  const node = $('#model-test-status'); node.className = 'model-test-status error'; node.textContent = message;
}
function showModelResult(model) {
  const copy = modelCopy[language], node = $('#model-test-status');
  node.className = `model-test-status ${model.ready ? 'ready' : 'error'}`;
  node.textContent = model.ready
    ? `${copy.connected} · ${model.latency_ms} ${copy.latency} · ${model.available_models.length} ${copy.available}`
    : `${copy.unavailable}: ${model.error || '—'}`;
  $('#model-ids').innerHTML = (model.available_models || []).map(id => `<option value="${h(id)}"></option>`).join('');
}
function renderModel(model) {
  const copy = modelCopy[language], runtime = model.runtime || {};
  $('#model-name').textContent = model.name || copy.defaultName;
  $('#model-endpoint').textContent = model.endpoint || '—'; $('#model-endpoint').title = model.endpoint || '';
  $('#model-id').textContent = model.model || '—'; $('#model-id').title = model.model || '';
  $('#model-api').textContent = model.api || 'OpenAI-compatible';
  $('#model-auth').textContent = model.api_key_set ? copy.bearer : copy.noAuth;
  $('#model-source').textContent = runtime.source === 'bundled' ? copy.local : copy.external;
  $('#model-latency').textContent = model.latency_ms === undefined ? '—' : `${model.latency_ms} ${copy.latency}`;
  const details = runtime.source === 'bundled' ? [runtime.file && `${copy.file}: ${runtime.file}`,
    runtime.device && `${copy.device}: ${runtime.device}`, runtime.context_size && `${copy.context}: ${runtime.context_size}`].filter(Boolean) : [];
  $('#model-runtime').textContent = details.join(' · ');
  $('#model-dot').className = 'dot ' + (model.ready ? 'ready' : 'offline');
  $('#model-status').textContent = model.ready ? t('modelReady') : `${t('modelUnavailable')}${model.error ? ': ' + model.error : ''}`;
}
async function modelStatus() {
  try {
    modelInfo = await api('model');
    renderModel(modelInfo);
  } catch {
    modelInfo = null;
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
