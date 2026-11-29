/**
 * Russian: the File Explorer («Файлы»).
 */

import type { FilesMessages } from '../en/files'

const files: FilesMessages = {
  title: 'Файлы',

  place: {
    all:      'Все файлы',
    pinned:   'Закреплённые',
    recent:   'Недавние',
    unfiled:  'Без папки',
    archived: 'Архив',
    trash:    'Корзина',
  },

  side: {
    search:     'Поиск по имени файла',
    places:     'Разделы',
    folders:    'Папки',
    newFolder:  'Новая папка',
    folderName: 'Имя папки',
    noFolders:  'Папок пока нет. Папки общие с заметками.',
    showFiles:  'Показать её файлы',
    starter:    'Добавить обычные папки',
    upload:     'Загрузить',
    newFile:    'Новый файл',
    count:      '{count} файл | {count} файла | {count} файлов',
    footer:     '{files} · {size}',
  },

  columns: {
    name:    'Имя',
    kind:    'Тип',
    size:    'Размер',
    updated: 'Изменён',
  },

  view: {
    label: 'Вид',
    list:  'Список',
    grid:  'Сетка',
  },

  kind: {
    markdown:   'Markdown',
    text:       'Текст',
    image:      'Изображение',
    pdf:        'PDF',
    archive:    'Архив',
    executable: 'Исполняемый',
    binary:     'Двоичный',
  },

  state: {
    active:   'Активен',
    archived: 'В архиве',
    trashed:  'В корзине',
  },

  source: {
    upload:    'Загружен',
    created:   'Создан здесь',
    duplicate: 'Копия',
    note:      'Написан в заметках',
  },

  browser: {
    count:        '{count} файл | {count} файла | {count} файлов',
    empty:        'Очистить корзину',
    emptyAsk:     'Удалить всё из корзины навсегда?',
    emptyConfirm: 'Очистить',
    keep:         'Оставить',
    uploading:    'Загружается {count} файл… | Загружаются {count} файла… | Загружаются {count} файлов…',
    dropHere:     'Отпустите, чтобы загрузить в «{where}»',
  },

  bulk: {
    label:    'Выбранные файлы',
    selected: 'Выбран {count} | Выбрано {count} | Выбрано {count}',
    moveHint: 'Перетащите на папку, чтобы переместить',
    clear:    'Снять выбор',
  },

  row: {
    rename:          'Имя файла',
    purgeConfirm:    'Удалить навсегда? Его ревизии тоже будут удалены.',
    quarantined:     'Карантин',
    quarantinedHint: 'Похож на исполняемый: не открывается как текст, скачивание с предупреждением',
    agent:           'Агент',
    agentHint:       'Последним изменил агент',
    note:            'Заметка',
    noteHint:        'Этот Markdown-файл — исследовательская заметка',
  },

  open: {
    more: 'Другие действия',
  },

  text: {
    lines:      '{count} строка | {count} строки | {count} строк',
    truncated:  'слишком длинный для правки здесь; скачайте, чтобы увидеть целиком',
    readOnly:   'только чтение',
    wrap:       'Перенос',
    save:       'Сохранить',
    saving:     'Сохранение…',
    revert:     'Отменить',
    saved:      'Сохранено как ревизия {revision}',
    conflict:   'Кто-то другой сохранил этот файл после того, как вы его открыли.',
    loadTheirs: 'Загрузить их версию',
  },

  hex: {
    label:       'Байты',
    whole:       'Все {size} в виде байтов.',
    truncated:   'Первые {shown} из {size} в виде байтов. Остальное — в скачанном файле.',
    quarantined: 'Файл похож на исполняемый, поэтому показан только в виде байтов.',
  },

  inspector: {
    label:      'Сведения о файле',
    details:    'Сведения',
    type:       'Тип',
    size:       'Размер',
    folder:     'Папка',
    source:     'Источник',
    creator:    'Создал',
    lastWriter: 'Изменил',
    created:    'Создан',
    updated:    'Изменён',
    id:         'Ссылка',
    you:        'Вы',
    agent:      'Агент #{id}',
    checksum:   'SHA-256',
    verify:     'Проверить',
    verifying:  'Проверка…',
    intact:     'Совпадает с сохранённым содержимым',
    mismatch:   'Не совпадает с сохранённым содержимым',
    revisions:  'Ревизии',
    current:    'Текущая',
    restore:    'Восстановить',
    restoreAsk: 'Сделать эту версию текущей?',
    restored:   'Ревизия {number} восстановлена как новая ревизия',
  },

  create: {
    label: 'Новый файл',
    hint:  'Enter — создать, Esc — отмена. Файл .md становится исследовательской заметкой.',
  },

  empty: {
    title:       'Здесь пока нет файлов',
    hint:        'Загрузите файлы или перетащите их сюда. Доказательства, выгрузки, скрипты и документы — всё хранится в хранилище.',
    noMatch:     'Нет файлов с таким именем',
    trash:       'Корзина пуста',
    archived:    'В архиве ничего нет',
    noVault:     'Выберите хранилище',
    noVaultHint: 'Файлы принадлежат хранилищу. Откройте его, чтобы увидеть файлы.',
  },

  attached: {
    title:      'Файлы-доказательства',
    attach:     'Прикрепить файл',
    search:     'Найти файл для прикрепления',
    none:       'Файлов нет. Прикрепите выгрузку ответа, снимок экрана или скрипт как доказательство.',
    noMatch:    'Нет подходящих файлов',
    revision:   'ревизия {number}',
    changed:    'изменён после',
    changedHint: 'У файла есть версия новее той, что закреплена как доказательство',
    deleted:    'файл удалён',
    deletedHint: 'Файл удалён навсегда; здесь показано, каким он был',
    renamed:    'сейчас {name}',
    notePlaceholder: 'Что показывает этот файл',
    attachedTo: 'Прикреплён к',
    attachTo:   'Прикрепить к…',
    searchObjects: 'Найти находку или отчёт',
    noObjects:  'Нет подходящих находок или отчётов',
    nowhere:    'Пока нигде не прикреплён.',
    report:     'отчёт',
    final:      'финальный',
    finalHint:  'Финальный отчёт меняется только после того, как он снова открыт',
  },

  errors: {
    noVault: 'Сначала выберите хранилище',
  },

  done: {
    uploaded:   'Загружен {count} файл | Загружено {count} файла | Загружено {count} файлов',
    created:    '{name} создан',
    moved:      'Перемещён {count} файл | Перемещено {count} файла | Перемещено {count} файлов',
    duplicated: 'Копия создана',
    archived:   'В архив: {count} файл | В архив: {count} файла | В архив: {count} файлов',
    unarchived: 'Из архива: {count} файл | Из архива: {count} файла | Из архива: {count} файлов',
    trashed:    'В корзину: {count} файл | В корзину: {count} файла | В корзину: {count} файлов',
    restored:   'Восстановлен {count} файл | Восстановлено {count} файла | Восстановлено {count} файлов',
    purged:     'Удалён навсегда {count} файл | Удалено навсегда {count} файла | Удалено навсегда {count} файлов',
    emptied:    'Корзина очищена',
    pinned:     'Закреплено',
    unpinned:   'Откреплено',
    copiedId:   'Ссылка скопирована',
    copiedHash: 'SHA-256 скопирован',
    attached:   'Прикреплён к «{name}»',
    repinned:   'Закреплена текущая версия',
    detached:   'Откреплён',
  },
}

export default files
