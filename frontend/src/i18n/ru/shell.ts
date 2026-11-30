/**
 * Russian: the app shell.
 */

import type { ShellMessages } from '../en/shell'

const shell: ShellMessages = {
  nav: {
    label:      'Основная навигация',
    home:       'Phantom, главная',
    vaults:     'Хранилища',
    proxy:      'Прокси',
    targets:    'Цели',
    scans:      'Сканирования',
    findings:   'Находки',
    signatures: 'Сигнатуры',
    skills:     'Навыки',
    files:      'Файлы',
    payloads:   'Полезные нагрузки',
    notes:      'Заметки',
    reports:    'Отчёты',
    agent:      'Агент',
    workflows:  'Сценарии',
    settings:   'Настройки',
    planned:    '{label} · в планах',
  },

  rail: {
    settingsAttention: 'Настройки · {state}',
    showSidebar: 'Показать боковую панель',
    hideSidebar: 'Скрыть боковую панель',
    showAgent:   'Показать панель агента',
    hideAgent:   'Скрыть панель агента',
    palette:     'Поиск и команды',
    proxyOff:    'Прокси остановлен · нажмите, чтобы начать перехват',
    proxyHere:   'Перехват на {address} · нажмите, чтобы остановить',
    proxyOther:  'Перехват идёт в другое хранилище · нажмите, чтобы перехватывать сюда',
  },

  sidebar: {
    label:      'Боковая панель',
    find:       'Найти запрос, хост, находку…',
    dragToShow: 'Потяните, чтобы показать панель',
    resize:     'Изменить ширину панели',
  },

  vaults: {
    none:   'Нет хранилища',
    title:  'Хранилища',
    create: 'Новое хранилище',
    all:    'Все хранилища',
  },

  offline: {
    title: 'Phantom не может связаться с бэкендом',
    hint:  '{error}. Запустите всё командой python run.py из папки проекта или через docker compose up.',
  },

  toast: {
    dismiss: 'Скрыть',
  },

  confirm: {
    keep: 'Оставить',
  },

  prose: {
    hint: 'Ctrl+Enter — сохранить · Esc — отмена',
  },

  composer: {
    close:  'Закрыть',
    escape: '{key} — закрыть',
    resize: 'Изменить ширину панели',
  },

  newVault: {
    title:       'Новое хранилище',
    description: 'Хранилище содержит одну программу: её скоуп, цели, перехваченный трафик, находки, заметки и отчёты.',
    program:     'Программа',
    name:        'Название программы',
    platform:    'Платформа',
    custom:      'Своя',
    domain:      'Целевой домен',
    domainHint:  'Основной домен программы.',
    url:         'URL программы',
    urlHint:     'Её страница на платформе, если есть.',
    scope:       'Скоуп',
    scopeHint:   'По одному хосту, {pattern}, IP или CIDR-диапазону в строке. Исключения важнее. Если оставить пустым, в скоупе целевой домен и его поддомены.',
    inScope:     'В скоупе',
    outOfScope:  'Вне скоупа',
    creating:    'Создание…',
    create:      'Создать хранилище',
    created:     'Хранилище {name} создано',
    failed:      'Не удалось создать хранилище',
  },

  choice: {
    recommended: 'Рекомендуется',
  },

  filter: {
    all: 'Все',
  },

  selection: {
    copy:         'Копировать выделенное',
    copied:       'Выделенное скопировано',
    decoder:      'Отправить в Decoder',
    agent:        'Спросить агента об этом',
    addScope:     'Добавить {host} в скоуп',
    removeScope:  'Убрать {host} из скоупа',
    exclude:      'Исключить из скоупа',
    maskedSecret: 'В выделении есть скрытый секрет. Сначала покажите секреты, затем выделите снова.',
  },
}

export default shell
