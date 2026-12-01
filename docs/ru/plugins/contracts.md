# Контракты обработчиков

Обработчик — обычная функция в файле `entry`. Она получает один словарь
и возвращает один словарь. Всё передаётся в JSON: текст остаётся текстом,
байты передаются в base64. Phantom проверяет каждый ответ перед
использованием; ответ неверной формы считается ошибкой.

Внутри процесса плагина `import phantom_plugin` даёт типизированные
описания этих словарей и несколько помощников. У модуля нет
зависимостей; он лежит в `backend/app/core/plugins/sdk/phantom_plugin.py`,
если он нужен в редакторе.

## Формат отчёта

```python
import phantom_plugin as sdk

def export_csv(request: sdk.ReportRequest) -> sdk.ReportResult:
    title = request['report']['title']
    return {'content': f'title\n{title}\n'}
```

| Получает | |
|---|---|
| `report` | отчёт: `title`, `template`, `status`, `branding`, `meta`, `sections` (с `finding`, `evidence`, `files`), `labels`, `scope`, `generated_at` |
| `view` | `full` или `executive` |
| `redacted` | были ли замаскированы учётные данные |

Верните `{"content": текст}` (сохраняется в UTF-8) или
`{"content_base64": base64}` для двоичных файлов; не больше 32 МиБ. Имя
файла — название отчёта с расширением формата.

## Импорт

```python
def import_items(request: sdk.ImportRequest) -> sdk.ImportResult:
    data = sdk.file_bytes(request)
    return {'entries': [
        sdk.har_entry('GET', 'https://shop.test/', 200, '2026-01-31T10:00:00.000Z'),
    ]}
```

| Получает | |
|---|---|
| `filename` | имя файла |
| `content_base64` | его байты |

Верните `{"entries": [...]}` с записями HAR 1.2. Phantom импортирует их
так же, как файл HAR: каждая запись проверяется, неверные пропускаются с
причиной, пользователь сначала видит предпросмотр, а `in_scope`
определяет область. `sdk.har_entry(...)` собирает запись из метода, URL,
статуса, времени, заголовков и тел.

## Представление тела

```python
def show_tokens(request: sdk.RenderRequest) -> sdk.RenderResult:
    return {'text': request['body'].upper()}
```

| Получает | |
|---|---|
| `media_type` | тип тела без параметров |
| `body` | тело как текст |
| `body_base64` | его байты |
| `headers` | заголовки сообщения парами `[имя, значение]` |
| `masked` | были ли замаскированы учётные данные |

Верните `{"text": текст}`. Он показывается как обычный текст, никогда как
HTML, и обрезается на двух миллионах символов.

## Адаптер сервиса

Адаптер сервиса отправляет проверенные задачи в сервис, для которого в
Phantom нет встроенного трекера. Плагин никогда не видит учётные данные
и не открывает соединений: он описывает запрос, а отправляет его Phantom.

```python
def build(request: sdk.AdapterRequest) -> sdk.AdapterCall:
    ticket = request['ticket']

    return {'method': 'POST', 'path': '/issues.json', 'json': {'issue': {'subject': ticket['title']}}}


def parse(answer: sdk.AdapterAnswer) -> sdk.AdapterIssue:
    number = answer['json']['issue']['id']

    return {'key': f'#{number}', 'url': f"{answer['config']['base_url']}/issues/{number}"}
```

`build` получает `ticket` (проверенные `title`, `body`, `labels`,
`severity` и `cwe`, учётные данные замаскированы) и `config` (`base_url`,
`project` и `account` трекера, но никогда не его токен). Он возвращает:

| Поле | |
|---|---|
| `method` | `POST`, `PUT` или `PATCH` |
| `path` | путь ниже адреса трекера, начинающийся с `/` |
| `headers` | до 16 дополнительных заголовков; никогда `Authorization`, `Cookie`, `Host` или заголовок учётных данных |
| `json` | тело, не больше 1 МиБ |

Phantom добавляет учётные данные так, как указывает `auth` в манифесте,
и отправляет запрос на адрес трекера с теми же проверками, что и любой
другой исходящий запрос. Запрос вне этих ограничений отклоняется до
отправки. Успешный ответ передаётся в `parse` как `status`, `json` и
`config`; он возвращает `key` задачи (до 60 символов) и её http(s) `url`.
Трекер добавляется в **Настройки › Интеграции › Трекеры задач** как
**Plugin adapter**; полный пример — `plugins/examples/redmine-issues`.

## Ошибки

Чтобы вызов завершился ошибкой, выбросьте исключение; пользователь увидит
его тип, сообщение и строку в вашем файле. Всё, что вы печатаете через
`print`, уходит в поток ошибок процесса, а не в ответ. На вызов отведено
20 секунд.

## Тестирование обработчика

Обработчики — обычные функции, их можно тестировать напрямую:

```python
import plugin

def test_csv():
    result = plugin.export_csv({'report': {'title': 'T', 'sections': []}, 'view': 'full', 'redacted': True})
    assert result['content'].startswith('id,title')
```

Запускайте с папкой SDK в пути, чтобы работал `import phantom_plugin`.
Собственные тесты совместимости Phantom прогоняют каждый пример через
настоящий хост (`backend/tests/test_plugin_examples.py`).
