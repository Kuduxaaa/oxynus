/**
 * Russian: the composer and what it attaches.
 */

import type { AgentComposerMessages } from '../../en/agent/composer'

const composer: AgentComposerMessages = {
  composer: {
    placeholder:    'Сообщение для {name}',
    placeholderAny: 'Сообщение агенту',
    attached:       'Вложения',
    mention:        'Упомянуть запрос, находку, заметку или цель ([[)',
    mentionLabel:   'Упомянуть объект',
    stopTitle:      'Остановить текущую задачу (Escape)',
    stop:           'Стоп',
    sendTitle:      'Отправить (Enter) · новая строка (Shift+Enter)',
    send:           'Отправить',
    hint:           'Агенты читают объекты в пределах своих прав; относитесь к ответам как к рабочим заметкам.',
    editorLabel:    'Сообщение агенту',
    theAgent:       'агент',
  },

  picker: {
    agent:        'Агент: {name}',
    choose:       'Выберите агента',
    none:         'Нет агента',
    talkTo:       'Собеседник',
    noneForVault: 'Нет агентов с доступом к этому хранилищу',
    line:         '{status} · {limits}',
  },

  skills: {
    button:    'Навыки',
    aria:      'Выбрать навыки для сообщения',
    suggested: 'Подходят к этому экрану',
    all:       'Включённые навыки',
    none:      'В этом хранилище нет включённых навыков.',
    loading:   'Загрузка навыков…',
    manage:    'Управление навыками…',
  },

  skillsUsed: {
    count:   '{count} навык | {count} навыка | {count} навыков',
    aria:    'Навыки, которые агент загрузил в этом разговоре: {count}',
    title:   'Загружено в этом разговоре',
    core:    'метод',
    section: 'раздел {name}',
    meta:    'описание',
    tokens:  '{count} токен | {count} токена | {count} токенов',
  },

  model: {
    aria:         'Модель: {name}',
    notChosen:    'не выбрана',
    choose:       'Выберите модель',
    label:        '{name} · {mode}',
    listing:      'Загружаем список моделей…',
    none:         'Модели не найдены',
    couldNotList: 'Не удалось получить список моделей',
    search:       'Поиск модели',
    noMatch:      'Нет подходящих моделей',
    context:      'контекст {size}',
    refresh:      'Обновить список',
  },

  refs: {
    number:   '{kind} #{id}',
    open:     'Открыть: {what}',
    openWith: 'Открыть: {what} — {description}',
    remove:   'Убрать: {what}',
  },

  kinds: {
    flow:              'Запрос',
    finding:           'Находка',
    target:            'Цель',
    note:              'Заметка',
    scan:              'Сканирование',
    payloadCollection: 'Полезные нагрузки',
    attack:            'Атака',
    repeater:          'Repeater',
    repeaterTab:       'Вкладка Repeater',
    comparison:        'Сравнение',
    asset:             'Актив',
    report:            'Отчёт',
    reportSection:     'Раздел',
    file:              'Файл',
    wsSession:         'WebSocket',
    wsFrame:           'Фрейм',
    task:              'Задача',
    vault:             'Хранилище',
    skill:             'Навык',
  },

  pages: {
    history:       'История',
    intercept:     'Intercept',
    repeater:      'Repeater',
    intruder:      'Intruder',
    comparer:      'Comparer',
    decoder:       'Decoder',
    websockets:    'WebSockets',
    timeline:      'Таймлайн',
    proxySettings: 'Настройки прокси',
    rules:         'Правила замены',
    vaults:        'Хранилища',
    targets:       'Цели',
    findings:      'Находки',
    scans:         'Сканирования',
    signatures:    'Сигнатуры',
    payloads:      'Полезные нагрузки',
    notes:         'Заметки',
    reports:       'Отчёты',
    settings:      'Настройки',
    agent:         'Агент',
    tags:          'Тег',
  },

  context: {
    open:        '{kind} #{id}',
    selected:    'выбрано: {count}',
    characters:  'выделен {count} символ | выделено {count} символа | выделено {count} символов',
    filter:      'фильтр {key}={value}',
    moreFilters: 'ещё {count} фильтр | ещё {count} фильтра | ещё {count} фильтров',
    rows:        '{count} строка | {count} строки | {count} строк',
  },
}

export default composer
