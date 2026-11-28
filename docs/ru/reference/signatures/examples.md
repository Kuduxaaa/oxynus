# Примеры

Готовые сигнатуры, которые используют только то, что движок поддерживает
сейчас. Каждая проходит валидацию в том виде, как написана: вставьте её в
библиотеку **Сигнатуры**, подстройте пути и слова под свою цель и
сканируйте цель, тестировать которую вам разрешено. Встроенные сигнатуры
в `backend/templates` — ещё один источник примеров.

## SQL-инъекция на основе ошибок

Список полезных нагрузок из кавычек против типовых параметров и
негативный матчер для страницы, где SQL упоминается всегда.

```yaml
id: example-sqli-error
name: SQL injection (database error)
severity: high
description: A quote character in a parameter produces a database error.
tags:
  - sqli
  - injection
info:
  cwe-id: CWE-89
  remediation: Use parameterised queries for every database access.

requests:
  - method: GET
    path:
      - "/?id={{payload}}"
      - "/search?q={{payload}}"
    attack: batteringram
    payloads:
      payload:
        - "'"
        - "\""

    matchers-condition: and
    matchers:
      - type: regex
        regex:
          - "SQL syntax.*?MySQL"
          - "PostgreSQL.*?ERROR"
          - "\\bORA-\\d{5}"
          - "SQLite3?::|SQLITE_ERROR"
      - type: word
        negative: true
        words:
          - "SQL tutorial"

    extractors:
      - type: regex
        name: error
        group: 0
        regex:
          - "(SQL syntax|PostgreSQL|ORA-|SQLite)[^<\\n]{0,120}"
```

Поскольку в блоке есть полезные нагрузки и пути вида `?name=`, фаззингу
подвергаются и параметры, найденные краулером
([пути для инъекций](./requests.md#injection-paths)).

## Открытые метаданные Git

Два пути, проверка статуса и слово, которое есть только в конфигурации
Git.

```yaml
id: example-git-config
name: Exposed Git configuration
severity: medium
tags:
  - exposure
info:
  cwe-id: CWE-538
  remediation: Block access to version control folders on the web server.

stop-at-first-match: true

requests:
  - method: GET
    path:
      - "/.git/config"
      - "{{RootURL}}/.git/config"
    stop-at-first-match: true

    matchers-condition: and
    matchers:
      - type: status
        status:
          - 200
      - type: word
        words:
          - "[core]"
          - "repositoryformatversion"
        condition: and
```

## Раскрытие версии в заголовках

Экстрактор заголовков записывает заявленное ПО как доказательство.

```yaml
id: example-server-banner
name: Server version disclosed in headers
severity: info
tags:
  - exposure
  - headers

requests:
  - method: GET
    path:
      - "/"

    matchers:
      - type: regex
        part: header
        regex:
          - "^(server|x-powered-by): [^\\n]*\\d+\\.\\d+"

    extractors:
      - type: kval
        name: banner
        kval:
          - server
          - x-powered-by
```

В части `header` имена заголовков приводятся к нижнему регистру, поэтому
и в шаблоне они написаны в нижнем регистре.

## Открытый редирект

Полезная нагрузка — полный URL в параметре редиректа. Когда следование
редиректам выключено (по умолчанию в сканировании), заголовок `location`
показывает, куда цель отправляет браузер.

```yaml
id: example-open-redirect
name: Open redirect
severity: medium
tags:
  - redirect
info:
  cwe-id: CWE-601
  remediation: Allow only relative or allow-listed redirect targets.

requests:
  - method: GET
    path:
      - "/?next={{payload}}"
      - "/login?redirect={{payload}}"
    payloads:
      payload:
        - "https://redirect-check.example/"
        - "//redirect-check.example/"

    matchers-condition: and
    matchers:
      - type: status
        status:
          - 301
          - 302
          - 303
          - 307
          - 308
      - type: regex
        part: header
        regex:
          - "^location: (https?:)?//redirect-check\\.example"
```

Регулярные выражения работают в режиме multiline, поэтому `^` привязан к
началу каждой строки заголовка.

## Учётные данные по умолчанию

Pitchfork сопоставляет каждому имени пользователя его пароль, а
JSON-экстрактор сохраняет выданный токен как доказательство.

```yaml
id: example-default-login
name: Default credentials accepted
severity: high
tags:
  - auth
info:
  cwe-id: CWE-1392
  remediation: Remove default accounts or force a password change on first use.

requests:
  - method: POST
    path:
      - "/api/login"
    headers:
      Content-Type: application/json
    body: '{"username": "{{user}}", "password": "{{pass}}"}'
    attack: pitchfork
    payloads:
      user:
        - admin
        - root
      pass:
        - admin
        - toor

    matchers-condition: and
    matchers:
      - type: status
        status:
          - 200
      - type: word
        words:
          - "access_token"

    extractors:
      - type: json
        name: token
        json:
          - "access_token"
```

Вход в систему меняет состояние цели. Запускайте такие сигнатуры только
там, где программа разрешает тестирование аутентификации.
