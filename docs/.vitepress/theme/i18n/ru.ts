import type { KuroStrings } from './en'

/**
 * Russian strings of the Kuro theme. Commands in the quick start console
 * stay as they are; its notes and comment lines are translated, keyed by
 * the English text.
 */
export const ru: KuroStrings = {
  heroEyebrow: 'Рабочая станция для исследований безопасности · Альфа',

  console: {
    label    : 'Быстрый старт',
    copy     : 'Копировать',
    copied   : 'Скопировано',
    notes    : {
      Server : 'HTTPS для вашего домена, PostgreSQL, секреты создаются сами',
      Docker : 'Интерфейс на 127.0.0.1:3000, прокси на 127.0.0.1:8080',
      Local  : 'API на :8000, интерфейс на :5173, миграции применяются первыми',
      MCP    : 'Агенты с токеном работают через те же сервисы, что и интерфейс',
    },
    comments : {
      '# on a Linux server, as root'                          : '# на Linux-сервере, от root',
      '# postgres, backend and nginx frontend, loopback only' : '# postgres, бэкенд и фронтенд на nginx, только loopback',
      '# python run.py --help lists ports and options'        : '# python run.py --help покажет порты и параметры',
      '# create a token in Settings → Connections'            : '# создайте токен в Настройки → Подключения',
      '# Docker: http://127.0.0.1:3000/api/v1/mcp'            : '# Docker: http://127.0.0.1:3000/api/v1/mcp',
    },
  },

  pillars: {
    eyebrow    : 'Рабочая станция',
    title      : 'Одно хранилище на проект, все инструменты внутри',
    available  : 'Доступно',
    inProgress : 'В работе',
  },

  principles: {
    eyebrow  : 'Принципы',
    title    : 'Источник истины — бэкенд',
    readNext : 'Что читать дальше',
    next     : [
      { label: 'Статус и ограничения', link: '/roadmap/status' },
      { label: 'Журнал проверок',      link: '/roadmap/verification-log' },
      { label: 'Модели данных',        link: '/reference/models/' },
    ],
  },

  pageMd: {
    label  : 'Эта страница для инструментов и моделей',
    view   : 'Открыть как Markdown',
    copy   : 'Скопировать страницу в Markdown',
    copied : 'Скопировано',
    failed : 'Не удалось скопировать',
    llms   : '/ru/llms.txt',
  },

  roadmap: {
    eyebrow    : 'Дорожная карта',
    title      : 'Phantom строится открыто',
    lede       : (total, milestones) =>
      `Задач: ${total} в ${milestones} этапах. Данные берутся из файлов этапов при сборке сайта. Готово — отмеченная задача, в работе — открытая задача, по которой уже есть сделанная работа, запланировано — по задаче ещё ничего не сделано.`,
    references : 'Материалы дорожной карты',
    status     : 'Статус и ограничения',
    log        : 'Журнал проверок',
    parity     : 'Матрица соответствия',
    done       : 'Критерии готовности',
    milestones : 'Этапы',
    building   : 'Сейчас в работе',
    showFewer  : 'Свернуть',
    showAll    : (count) => `Показать все (${count})`,
    shipped    : 'Недавно выпущено',
    fullLog    : 'Весь журнал проверок →',
    every      : 'Все задачи',
    filterBy   : 'Фильтр задач по статусу',
    open       : (id) => `Открыть ${id} →`,
    all        : 'Все',
    states     : { done: 'Готово', progress: 'В работе', planned: 'Запланировано' },
    ringLabel  : (percent) => `Выполнено ${percent}% задач дорожной карты`,
    ringDone   : 'готово',
    barLabel   : (done, progress, planned, total) => `Из ${total}: готово ${done}, в работе ${progress}, запланировано ${planned}`,
    commit     : (hash) => `Коммит ${hash} на GitHub`,
    note       : 'Названия этапов и тексты задач приводятся на английском, как в файлах дорожной карты; страницы этапов открываются на английском.',
  },

  lang: {
    label        : 'Язык',
    untranslated : 'Эта страница пока только на английском; переключатель откроет ближайшую переведённую страницу.',
  },
}
