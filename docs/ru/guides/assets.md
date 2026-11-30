# Asset Intelligence

Asset Intelligence — это исследовательская память о том, что открывает
цель: домены, хосты, сервисы, эндпоинты, API и технологии. Каждый актив —
исследовательский объект своего хранилища со своими доказательствами,
связями и историей. Инвентарь строится из того, что в хранилище уже есть
(перехваченные записи трафика, цели, сканирования, находки), и из
инвентарей, которые исследователь импортирует или вводит вручную; сам он
никогда не отправляет трафик. Обнаружение отделено от разрешения:
найденный актив ждёт в очереди на разбор, а его состояние скоупа
вычисляется из скоупа хранилища и никогда не предполагается.

Интерфейс — страница **Assets** (панель навигации или `G`, затем `D`);
см. [Интерфейс](#интерфейс).
Данные графа: [Граф](#graph). Контракт для агентов: [MCP](#mcp).

## Модель

Миграция `b7e5c3a9d2f8_asset_intelligence` (после `a4d7e2c9f1b6`),
только добавляющая. Типы и состояния — обычные строки (без типов enum в
базе данных).

**ResearchAsset** (`research_assets`, удаляется каскадно вместе с
хранилищем), уникален по (хранилище, тип, ключ).

| Поле | Примечания |
|---|---|
| `asset_type` | `domain`, `subdomain`, `ip`, `service`, `endpoint`, `parameter`, `api`, `technology`, `certificate`, `websocket`, `email`, `repository`, `cloud_resource` |
| `key` | Канонический ключ (ниже), идентичность для дедупликации; до 512 символов, более длинные ключи заканчиваются SHA-256 |
| `value` | То, что показывается, например `GET https://api.shop.test/users/{id}` |
| `host` | Канонический хост, на котором живёт актив (скоуп, фильтры, группировка) |
| `review` | `discovered` (очередь), `accepted`, `ignored`; меняет только пользователь |
| `scope` | `in`, `out`, `unknown`; вычисляется из скоупа хранилища |
| `active` | False, если при перестроении не осталось доказательств (`removed`) |
| `first_seen_at`, `last_seen_at`, `reviewed_at` | Время доказательств; время разбора |
| `observation_count`, `confidence`, `sources` | Все наблюдения, включая отброшенные лимитом; агрегированная уверенность; `{kind: {count, confidence, last_seen}}` |
| `attributes` | Факты по типу: сервис `host/port/protocol`; эндпоинт `method/scheme/host/port/path/parameters`; технология `name/versions`; api `kind/base/title/version` |
| `custom_fields` | До 32 текстовых полей (имена до 64 символов, значения до 1 000 символов) |
| `origin`, `actor` | Вид первого источника; `system` (синхронизация), `user` или `agent` |

**AssetObservation** (`asset_observations`): одна строка на (актив, вид
источника, ссылка на источник) с `source_id`, `observed_at`, `confidence`,
`details`. Виды источников: `proxy_flow`, `scan`, `crawler`, `signature`,
`finding`, `target`, `import`, `manual`, `agent`. На исходные записи
ссылаются только по id (как в ссылках из заметок); удалённая запись
трафика читается как `exists: false`. Для наблюдений из прокси хранится
50 строк на актив; последующие всё равно учитываются в счётчике.

**AssetRelation** (`asset_relations`): типизированное направленное ребро
от актива к активу, находке или цели, уникальное по (источник, связь, вид
второй стороны, id второй стороны), с `origin`, `sources` `{kind: count}`,
`confidence`, `observation_count`, временем первого и последнего
наблюдения и `details` (`version` технологии на хосте).

| Связь | Откуда → куда |
|---|---|
| `contains` | domain → subdomain |
| `resolves_to` | host → ip (IP-адрес цели, импорты) |
| `serves` | host → service |
| `exposes` | host → endpoint, websocket, api |
| `has_parameter` | endpoint → parameter (вручную / импорт) |
| `uses` | host → technology (версия на ребре) |
| `describes` | api → endpoint |
| `affected_by` | host / service / endpoint → finding |
| `belongs_to` | host → target |

Доказательства из записей трафика — не ребро: это наблюдения актива вида
`proxy_flow` (`seen_in`).

**AssetEvent** (`asset_events`): история `created`, `observed` (новый вид
источника), `changed` (версия технологии: `{field, host, previous,
current}`), `reviewed`, `scoped`, `edited`, `removed`, `restored`, с
указанием актора; на актив хранятся 100 последних.

**AssetSyncState** (`asset_sync_states`): для каждого хранилища
`flow_watermark`, `synced_at`, `rebuilt_at`, последние `stats`.

У аннотаций появляется вид `asset` (закладка, заметка, теги), так что
`/annotations/asset/{id}` и `annotation_set` работают с активами.

**Прежняя таблица `assets`** (привязана к цели, глобальный уникальный хеш,
приложение в неё никогда не писало; в базе разработки было 0 строк)
выведена из употребления, но не удалена: она остаётся в существующих базах
и игнорируется `alembic check`. Миграция копирует её строки известных
типов в `research_assets` в хранилище цели (`discovered`, origin
`import`). Вывод из употребления выбран вместо доработки, потому что её
идентичность (цель + глобальный хеш) не выражает дедупликацию в пределах
хранилища, а новая структура меняет каждый столбец.


## Синхронизация по расписанию

Каждый час (`PHANTOM_ASSET_SYNC_MINUTES`, 0 выключает) Phantom
синхронизирует инвентарь каждого хранилища с записанными исследованиями
так же, как **Sync**. Это пассивно: читаются только история, сканирования,
находки и цели самого хранилища, к целям ничего не отправляется.
Хранилище, синхронизация которого не удалась, записывается в журнал и
повторяется в следующий интервал. **Sync** и **Rebuild** по-прежнему
запускаются вручную.

## Канонические ключи

| Тип | Ключ | Пример |
|---|---|---|
| domain / subdomain / ip | имя в нижнем регистре в punycode, сжатый адрес (IPv6 с отображением IPv4 — как IPv4) | `xn--bcher-kva.example`, `2001:db8::1` |
| service | `host:port/protocol` | `api.shop.test:443/https` |
| endpoint | `METHOD scheme://host:port/template` | `GET https://api.shop.test:443/users/{id}` |
| websocket | `ws(s)://host:port/template` | `wss://api.shop.test:443/live` |
| parameter | `<endpoint key>#location:name` | `GET https://a.test:443/search#query:q` |
| api | `kind:scheme://host:port/base` | `openapi:https://api.shop.test:443/v2` |
| technology | имя в нижнем регистре | `ruby-on-rails` |
| certificate | отпечаток SHA-256 | 64 шестнадцатеричные цифры |
| email / repository | адрес в нижнем регистре; `host/owner/name` | `github.com/owner/repo` |

Типы хостов определяются самим хостом: `example.com` — домен, а
`api.example.com` — поддомен, что бы ни запросили. Регистрируемый домен
определяется по встроенному списку суффиксов (двухбуквенные коды стран с
`co`, `com`, `org`... и хостинговые суффиксы вроде `github.io`), а не по
полному Public Suffix List. Шаблоны путей: query и фрагмент отбрасываются,
сегменты с точками разрешаются, затем числа, UUID, шестнадцатеричные
последовательности от 16 символов и токены от 20 символов с 3+ цифрами
превращаются в `{id}`; OpenAPI-параметры `{name}` тоже становятся `{id}`.

## Сбор данных

**Когда он запускается.** Явно: `POST /assets/sync` (или `asset_sync`).
На горячем пути прокси ничего не выполняется; интерфейс показывает
`pending_flows` из `/assets/counts` и синхронизирует при открытии
инвентаря. Синхронизация читает цели, сканирования и находки целиком,
затем записи трафика после водяной метки — по 500 за один фиксируемый
шаг (не больше 20 000 за вызов; вызывайте снова, пока
`pending_flows > 0`). Записи читаются как сводные столбцы и заголовки
ответа, тела — никогда. Синхронизации одного хранилища идут по одной.

**Из записи трафика**: хост (и домен + `contains`), сервис, эндпоинт
(статические медиа и таблицы стилей пропускаются, скрипты остаются) с
именами параметров query (значения — никогда), WebSocket-рукопожатия,
точки входа GraphQL и OpenAPI по пути, а также технологии из заголовков
(`Server`, `X-Powered-By`, заголовки-маркеры вроде `CF-Ray`, имена cookie
вроде `PHPSESSID`, `JSESSIONID`, `laravel_session`); таблица — в
`app/core/assets/fingerprints.py`. Записи трафика не хранят IP-адресов,
поэтому `resolves_to` берётся только из целей и импортов.

**Из записей**: цель называет свой хост (`accepted`, `belongs_to`), свой
IP (`resolves_to`) и технологический стек; сканирование — свой URL
(`crawler`, если запускался краулер; движки хранят только счётчики,
поэтому обойдённых эндпоинтов нет); находка — затронутый URL (хост,
сервис, эндпоинт `affected_by` ею, источник `signature`, если она
получена из шаблона). Рёбра к удалённым находкам и целям убираются при
следующей синхронизации.

**Идемпотентность**: исходная запись, которая уже показала актив, ничего
не добавляет. **Перестроение** (`POST /assets/rebuild`, только
пользователь) удаляет производные наблюдения и счётчики, перечитывает
всё, помечает активы без доказательств как `removed` (неактивные) и
сохраняет разбор, пользовательские поля, заметки, импорты и ручные
записи; вернувшиеся доказательства делают их `restored`. Состояния скоупа
пересчитываются при каждой синхронизации и при изменении скоупа
хранилища (история `scoped`, событие `asset.updated` с action `scoped`).

**Ограничения**: 50 000 активов на хранилище, 2 000 эндпоинтов на хост
(сверх них: `skipped_limit`).

## Импорт

`POST /assets/import` `{format: csv|json|openapi, content, dry_run =
true, review?: discovered|accepted, base_url?}`; содержимое до 2 MiB и
5 000 строк или операций. CSV требует заголовков `type,value` (`method`,
`name`, `location`, `kind`, `title` уточняют, остальные столбцы
становятся пользовательскими полями); JSON — это список или
`{"assets": [...]}`. Ошибочные строки попадают в отчёт
(`errors: [{row, message}]`) и пропускаются. OpenAPI 3 / Swagger 2 в
JSON или YAML (алиасы отклоняются) превращается в актив `api` и по
одному эндпоинту на операцию (`describes`), с именами параметров и
`operationId`. Импорт добавляет подразумеваемых родителей (хост, домен,
сервис). Источник наблюдения — SHA-256 файла, поэтому повторный импорт
ничего не меняет. Импортированные активы получают `accepted`, если
`review` не говорит иного.

Результат: `{dry_run, format, rows, valid, assets, created, existing,
relations, errors, error_count, preview: [{row, type, value, key,
exists}] (50), api: {value, version, endpoints}, batch}`.

## REST

Всё под `/api/v1/vaults/{vault_id}/assets`. Фильтры (список, граф,
экспорт): `type`, `review`, `scope`, `source`, `tag` (повторяемый),
`search`, `seen_since`, `has_findings`, `active`, `bookmarked`, `host`.

| Метод и путь | Что делает |
|---|---|
| `GET /assets` | `{items: [AssetSummary], total, next_cursor}`; `sort` = `last_seen` (по умолчанию) / `first_seen` / `value` / `confidence` / `observations`, `limit` ≤ 500, `cursor` |
| `GET /assets/counts` | `{total, by_type, by_review, by_scope, inactive, pending_flows, flow_watermark, synced_at, rebuilt_at}` |
| `POST /assets` | Ручной актив `{type, value, method?, name?, location?, kind?, title?, review?, custom_fields?, note?}` → AssetDetail, 201 |
| `POST /assets/review` | `{ids (≤ 1,000), review}` → `{updated, ids}` |
| `GET /assets/{id}` | AssetDetail |
| `GET /assets/{id}/observations` | `{items, next_cursor}`; `source`, `cursor`, `limit` |
| `PATCH /assets/{id}` | `{review?, custom_fields? (replaces), note?}` → AssetDetail |
| `DELETE /assets/{id}` | 204; доказательства, рёбра, история и аннотация удаляются вместе с ним |
| `POST /assets/sync`, `/rebuild` | SyncResult |
| `POST /assets/import` | ImportResult |
| `GET /assets/export` | `format=json|csv`, `reveal`; политика маскирования при экспорте (409 для `ask` без выбора), `X-Phantom-Redacted`, `X-Phantom-Entries`; CSV защищён от формул |
| `GET /assets/graph` | GraphRead (ниже) |

**AssetSummary**: `id, vault_id, type, key, value, host, review, scope,
active, confidence, observation_count, first_seen_at, last_seen_at,
reviewed_at, origin, actor, sources {kind: {count, confidence,
last_seen}}, attributes, custom_fields, finding_count, bookmarked,
tag_ids, has_note`.

**AssetDetail** добавляет `note`, `observations` (20 последних: `id,
source_kind, source_ref, source_id, observed_at, confidence, details,
exists`), `observations_next`, `relations` (≤ 200 в каждую сторону: `id,
relation, direction (out|in), peer {kind, id, label, type, missing},
origin, sources, confidence, observation_count, first_seen_at,
last_seen_at, details`), `history` (50 последних: `id, kind, actor,
details, created_at`), `links {findings, flows, scans, targets, notes}`.

**SyncResult**: `rebuild, flows_read, flow_watermark, pending_flows,
records_read {targets, scans, findings}, created, created_by_type,
observed, relations_created, removed, restored, skipped_limit,
pruned_relations, rescoped, duration_ms, synced_at`.

События (только счётчики и id): `asset.updated {action: created |
observed | updated | reviewed | imported | scoped, vault_id, count, ids
(≤ 100)}`, `asset.deleted {id, vault_id}`, `assets.synced {vault_id,
rebuild, flows_read, pending_flows, created, observed,
relations_created, removed, restored, rescoped}`.

## Граф

`GET /assets/graph?focus=&depth=1..3&limit=1..500 (200)&include_findings=true&include_targets=false` плюс фильтры.

- С `focus`: обход в ширину по сохранённым рёбрам в обе стороны на
  глубину до `depth`, не больше `limit` узлов; обход проходит через все
  активы, а `type` / `review` / `scope` / `active` решают, какие из них
  вернуть.
- Без `focus`: `limit` активов, которые выбирает фильтр и которые
  наблюдались последними, и рёбра между ними.
- Находки и цели, соединённые ребром, становятся отдельными узлами.

`GraphRead {focus: "asset:<id>" | null, depth, nodes, edges, groups,
truncated, omitted_edges, node_limit}`. Узел `{id: "asset:12" |
"finding:4" | "target:1", kind, object_id, label, level, group, degree,
missing}`, а также для активов `type, review, scope, active, confidence,
finding_count` и для находок `severity, status`. `level` — слой сверху
вниз (цель −1, domain 0, subdomain / ip 1, service / api / certificate 2,
endpoint / websocket / technology 3, parameter 4, находка 5); `group` —
регистрируемый домен (или тип для активов без хоста);
`groups [{id, label, node_count}]` — от крупных к мелким. Ребро
`{id: "rel:<id>", source, target, relation, origin, sources, confidence,
observation_count, first_seen_at, last_seen_at, details}`. Не больше
2 000 рёбер. Раскрытие узла — это ещё одно чтение; ни один запрос при
этом не отправляется.

## Сохранённые виды и снимки

**Views** в панели графа сохраняет под именем то, что показывает граф:
фильтры страницы, выбранный актив и глубину, показываются ли находки и
цели, раскладку и подсветку. Выберите вид, чтобы показать его снова,
**Update**, чтобы сохранить в нём текущее состояние, или удалите его
кнопкой корзины. Виды принадлежат хранилищу (не больше 50, имена
уникальны) и не хранят данные графа, поэтому вид всегда читает граф
заново (`GET|POST /vaults/{id}/assets/graph/views`, `PATCH|DELETE
/assets/graph/views/{view_id}`).

**Snapshot** скачивает граф как он есть, с параметрами и временем, одним
JSON-документом для записи расследования. Подписи и детали связей
маскируются так же, как учётные данные в экспорте активов
(`GET /vaults/{id}/assets/graph/snapshot`, параметры графа плюс `view` и
`reveal`).

## MCP

| Инструмент | Что делает |
|---|---|
| `asset_list`, `asset_search`, `asset_get` | Читает инвентарь (с маскированием) |
| `asset_graph` | Вид графа (метки и детали маскируются) |
| `asset_create` | Предлагает актив: `discovered`, актор и источник `agent`; существующий актив сохраняет свой разбор |
| `asset_sync` | Инкрементальная синхронизация из сохранённых данных |
| `asset_import_preview` | Только пробный прогон |
| `annotation_set` вида `asset` | Заметка, закладка, теги |

Решения разбора, пользовательские поля, применение импорта,
перестроение, экспорт и удаление доступны только пользователю: ни один
инструмент их не открывает, а сервисы отказывают в них при вызовах от
агента. Значения, ключи, атрибуты, пользовательские поля, детали
наблюдений и метки второй стороны проходят через политику маскирования
MCP.

## Заметки

`[[asset:id]]` разрешается в значение актива в хранилище заметки, читается
как отсутствующий из другого хранилища или после удаления и учитывается в
`links.notes` актива.

## Интерфейс

- **Фильтры** на боковой панели: разбор (очередь открывается на
  *discovered*), область и тип, у каждого число из `/assets/counts`.
- **Заголовок**: поиск по значениям, сортировка (последнее или первое
  наблюдение, значение, уверенность, чаще всего наблюдаемые) и **Sync**,
  который читает исследования, записанные после прошлой синхронизации, и
  сообщает, сколько активов добавлено.
- **Строки**: тип, значение с хостом, разбор, область, источники, которые
  его видели, находки и время последнего наблюдения; неактивные активы
  приглушены. Щелчок открывает инспектор; Ctrl/Cmd+щелчок и Shift+щелчок
  выбирают строки, а Accept или Ignore применяются ко всей выборке.
- **Меню строки** (правый щелчок или Shift+F10): открыть, принять,
  игнорировать, вернуть в обнаруженные (для выборки — для всей),
  показать трафик хоста в History, скопировать значение, удалить (с
  подтверждением в строке).
- **Import…** открывает панель: вставьте или откройте CSV, JSON или
  OpenAPI / Swagger, **Preview** показывает, что он называет (прочитанные
  и допустимые строки, активы, сколько уже известно, пропущенные строки с
  причинами, первые активы), затем **Import**; до этого ничего не
  сохраняется, а импортированные активы принимаются. **Export** скачивает
  отфильтрованный инвентарь в JSON или CSV с замаскированными секретами
  или как записано, если политика экспорта это разрешает.
- **Инспектор**: кнопки разбора, закладка, теги и заметка,
  пользовательские поля (свои пары ключ/значение, сохраняются вместе, до
  32), область, уверенность, первое и последнее
  наблюдение, числа наблюдений и находок, источники с числами и
  уверенностью, атрибуты, связи с их узлами, последние наблюдения
  (удалённые источники помечены) и история. Область здесь только
  показывается и не меняется: она следует области хранилища.
- **Граф** (переключатель List / Graph): отфильтрованные активы с их
  связями и, при желании, находками и целями — силовая раскладка.
  Перетаскивание сдвигает, колесо или кнопки масштабируют, Fit вписывает
  всё; наведение подсвечивает соседей узла и показывает, что это, и его
  самые сильные связи (направление, узел, уверенность, источники,
  последнее наблюдение).
  Щелчок по активу открывает его в инспекторе; Shift+щелчок
  фокусирует граф на нём с глубиной от 1 до 3, а кнопка закрытия
  возвращает отфильтрованные активы. **Layout** переключает Force,
  **By domain** (узлы стягиваются по регистрируемому домену) и, при
  фокусе, **Rings** (кольцо на каждый шаг от актива в фокусе). Highlight
  помечает совпадающие подписи. Обрезанный граф сообщает, сколько узлов показано и сколько
  связей опущено. Граф читает только сохранённые связи; фокус на узле
  ничего не отправляет.

## Пока нет

- В графе: деталей связей на холсте, сохранённых видов и снимков.
- Пассивных провайдеров, DNS-разрешения, сбора сертификатов, мониторинга
  (M3 MONITOR), импорта схем GraphQL, сохранённых видов графа.
- Сканер не сохраняет эндпоинты краулера, поэтому сканирования добавляют
  только свой базовый URL.
- Регистрируемые домены используют встроенный список суффиксов, а не
  полный PSL.
