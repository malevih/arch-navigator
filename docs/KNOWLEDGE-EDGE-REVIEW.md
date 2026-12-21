# Ревью связей v1 → v2

Проверено каждое из 140 старых рёбер. «Сохранено» означает, что связь остаётся уместной для конкретного результата обучения; не универсальная техническая необходимость. Изменения не удаляют доступность связанной темы. Новые связи находятся в графе.
Переклассифицировано/уточнено: 46; сохранено: 94.

| От | К | Решение | Обоснование |
| --- | --- | --- | --- |
| `memory` | `persistent-storage` | prerequisite → complements | RAM и устойчивое хранение имеют разные гарантии сохранности. |
| `cpu` | `process` | Сохранено: prerequisite | Процессу нужны вычислительные ресурсы. |
| `memory` | `process` | Сохранено: prerequisite | Каждый процесс имеет адресное пространство. |
| `process` | `parallelism` | Сохранено: prerequisite | Потоки выполняются внутри процесса. |
| `process` | `async-io` | prerequisite → complements | Исполнитель может использовать асинхронный ввод-вывод внутри процесса. |
| `parallelism` | `race` | Сохранено: prerequisite | Параллельные исполнители могут читать и менять общее состояние. |
| `process` | `virtualization` | Сохранено: prerequisite | Изоляция опирается на границы процессов и ресурсов ОС. |
| `memory` | `gpu` | Сохранено: prerequisite | Нужно различать RAM хоста и память устройства. |
| `cpu` | `gpu` | Сохранено: prerequisite | CPU и GPU выполняют разные части вычислительного пути. |
| `network` | `dns` | Сохранено: prerequisite | Имя используется для нахождения сетевого назначения. |
| `network` | `tcp-udp` | Сохранено: prerequisite | Транспортные протоколы работают поверх сетевой доставки. |
| `network` | `tls` | Сохранено: prerequisite | Нужно различать канал связи и данные в конечных системах. |
| `network` | `http` | Сохранено: prerequisite | Запрос передаётся между сетевыми участниками. |
| `domain-model` | `state-machine` | Сохранено: prerequisite | Переходы определяются бизнес-правилами сущности. |
| `domain-model` | `schema` | Сохранено: prerequisite | Схема реализует выбранную модель сущностей. |
| `schema` | `sql` | Сохранено: prerequisite | Для запросов нужны таблицы и отношения. |
| `persistent-storage` | `sql` | prerequisite → complements | Устойчивость важна для многих SQL-баз, но SQL-запросы возможны и в памяти. |
| `sql` | `index` | Сохранено: prerequisite | Индекс выбирают по реальному запросу и плану. |
| `sql` | `transactions` | prerequisite → complements | SQL позволяет управлять транзакциями; транзакции существуют и в других системах. |
| `transactions` | `isolation` | Сохранено: prerequisite | Нужно знать границы каждой транзакции. |
| `race` | `isolation` | Сохранено: prerequisite | Одновременное изменение данных создаёт гонки. |
| `isolation` | `locking` | Сохранено: prerequisite | Механизм выбирают с учётом гарантий изоляции. |
| `schema` | `idempotency` | prerequisite → complements | Уникальный ключ в схеме — один из способов обнаружить повтор операции. |
| `transactions` | `idempotency` | prerequisite → complements | Атомарная запись ключа и результата помогает реализовать идемпотентность. |
| `domain-model` | `ledger` | Сохранено: prerequisite | Денежный инвариант задаётся бизнес-моделью. |
| `transactions` | `ledger` | Сохранено: prerequisite | Связанные проводки требуют атомарного изменения. |
| `persistent-storage` | `replication` | Сохранено: prerequisite | Реплики хранят копии устойчивых данных. |
| `network` | `replication` | Сохранено: prerequisite | Передача изменений между узлами имеет задержку. |
| `schema` | `partitioning` | prerequisite → complements | Схема помогает выбрать ключ распределения, но разделение бывает и вне реляционных систем. |
| `replication` | `distributed-consistency` | Сохранено: prerequisite | Изменения не мгновенно достигают всех копий. |
| `http` | `timeouts` | prerequisite → complements | HTTP-запрос — один из примеров операции с неопределённым исходом при таймауте. |
| `timeouts` | `retry` | Сохранено: prerequisite | Ошибка ожидания не раскрывает исход операции. |
| `idempotency` | `retry` | prerequisite → complements | Идемпотентность снижает риск повторов операций с побочными эффектами. |
| `queue` | `delivery` | Сохранено: prerequisite | Нужно понимать жизненный цикл сообщения у воркера. |
| `idempotency` | `delivery` | prerequisite → complements | Идемпотентный потребитель помогает обработать повторную доставку без повторного эффекта. |
| `persistent-storage` | `event-log` | Сохранено: prerequisite | Replay возможен только в пределах удержанных событий. |
| `partitioning` | `event-log` | prerequisite → complements | Разделы часто ограничивают порядок в распределённом журнале, но не обязательны для журнала. |
| `transactions` | `outbox` | Сохранено: prerequisite | Две записи должны попасть в одну транзакцию. |
| `delivery` | `outbox` | Сохранено: prerequisite | Публикатор и потребитель учитывают повторную доставку. |
| `state-machine` | `saga` | Сохранено: prerequisite | Процесс должен хранить этап и возможные переходы. |
| `distributed-consistency` | `saga` | prerequisite → complements | Знание распределённой согласованности помогает оценить гарантии, но Saga описывает отдельный бизнес-процесс. |
| `idempotency` | `saga` | Сохранено: prerequisite | Шаги и компенсации могут повторяться. |
| `ledger` | `reconciliation` | prerequisite → complements | Банковский ledger — частный случай журнала, который можно сверять с внешними данными. |
| `idempotency` | `reconciliation` | prerequisite → complements | Идемпотентные корректировки снижают риск повторной сверки с изменениями. |
| `latency-throughput` | `capacity` | Сохранено: prerequisite | Мощность и задержка — разные измерения. |
| `cpu` | `capacity` | prerequisite → complements | CPU может ограничить мощность, но узкое место бывает и в других ресурсах. |
| `capacity` | `backpressure` | Сохранено: prerequisite | Нужно знать разницу между входным потоком и пропускной способностью. |
| `queue` | `backpressure` | prerequisite → complements | Ограниченный буфер — один из механизмов обратного давления. |
| `latency-throughput` | `cache` | prerequisite → complements | Эффект кеша можно оценить по задержке и пропускной способности. |
| `persistent-storage` | `cache` | prerequisite → complements | Кеш часто хранит производную копию, но источником может быть и вычисление без постоянной БД. |
| `network` | `load-balancing` | Сохранено: prerequisite | Балансировщик направляет сетевой трафик. |
| `capacity` | `load-balancing` | prerequisite → complements | Расчёт мощности помогает определить число экземпляров за балансировщиком. |
| `persistent-storage` | `object-storage` | Сохранено: prerequisite | Объект должен пережить жизнь процесса. |
| `object-storage` | `file-integrity` | prerequisite → complements | Объектное хранилище может поддерживать версии и проверку загруженных частей. |
| `cache` | `cdn` | Сохранено: prerequisite | CDN использует правила кеширования. |
| `network` | `cdn` | Сохранено: prerequisite | География и маршрут влияют на задержку. |
| `tcp-udp` | `websocket` | Сохранено: prerequisite | Канал использует надёжный упорядоченный транспорт при классическом WebSocket. |
| `http` | `websocket` | Сохранено: prerequisite | Начальный handshake связан с HTTP. |
| `cpu` | `media-codec` | prerequisite → complements | Кодирование использует вычисления CPU или специализированного ускорителя. |
| `persistent-storage` | `media-codec` | prerequisite → complements | Сжатие влияет на стоимость хранения, но кодирование применимо и к живым потокам. |
| `media-codec` | `adaptive-streaming` | prerequisite → complements | Кодек влияет на доступные варианты качества, но выбор варианта не требует его внутреннего устройства. |
| `http` | `adaptive-streaming` | Сохранено: prerequisite | Сегменты доставляются HTTP-запросами. |
| `latency-throughput` | `adaptive-streaming` | Сохранено: prerequisite | Скорость сети и буфер определяют возможное качество. |
| `tcp-udp` | `webrtc` | Сохранено: prerequisite | Потери и задержки транспорта влияют на интерактивность. |
| `media-codec` | `webrtc` | prerequisite → complements | Кодеки влияют на качество и нагрузку WebRTC, однако устройство кодека — отдельная тема. |
| `state-machine` | `state-sync` | Сохранено: prerequisite | Определяются состояния и допустимые переходы. |
| `distributed-consistency` | `state-sync` | prerequisite → complements | Согласованность распределённых копий помогает рассуждать о синхронизации клиента. |
| `state-sync` | `crdt-ot` | Сохранено: prerequisite | Пользователи редактируют разные версии общего состояния. |
| `race` | `crdt-ot` | Сохранено: prerequisite | Изменения могут выполняться одновременно. |
| `index` | `inverted-index` | prerequisite → complements | Оба индекса ускоряют доступ к данным; инвертированный индекс не требует SQL-индекса. |
| `inverted-index` | `index-freshness` | Сохранено: prerequisite | Нужно знать, какие данные хранятся в индексе. |
| `event-log` | `index-freshness` | prerequisite → complements | Журнал — один из способов обновления индекса и повторной обработки изменений. |
| `event-log` | `event-time` | prerequisite → complements | Время события хранится и сравнивается независимо от порядка чтения журнала. |
| `event-time` | `stream-processing` | Сохранено: prerequisite | Агрегаты зависят от времени события и опозданий. |
| `backpressure` | `stream-processing` | prerequisite → complements | Обратное давление помогает ограничить задержку и буферы при обработке потока. |
| `schema` | `etl-cdc` | Сохранено: prerequisite | Источники и назначения имеют схемы и версии. |
| `event-log` | `etl-cdc` | prerequisite → complements | Журнал изменений может быть источником CDC, но пакетный ETL не требует его. |
| `sql` | `olap` | prerequisite → complements | SQL используется и в операционных, и в аналитических системах, но не единственный интерфейс. |
| `etl-cdc` | `olap` | prerequisite → complements | ETL и CDC помогают наполнять аналитические хранилища, но не определяют модель OLAP. |
| `persistent-storage` | `time-series` | prerequisite → complements | Исторические измерения часто хранят устойчиво, но потоковая обработка может не сохранять их. |
| `event-time` | `time-series` | Сохранено: prerequisite | Измерение может прийти позже своего времени. |
| `schema` | `geospatial` | prerequisite → complements | Схема задаёт хранение координат, но геометрические задачи существуют и вне БД. |
| `index` | `geospatial` | prerequisite → complements | Пространственный индекс ускоряет часть геозапросов, но возможен и перебор. |
| `authn` | `authz` | Сохранено: prerequisite | Проверка политики использует идентичность или контекст субъекта. |
| `domain-model` | `authz` | Сохранено: prerequisite | Ресурсы и операции выделяются бизнес-моделью. |
| `authn` | `tokens` | Сохранено: prerequisite | Контекст возникает после установления идентичности. |
| `http` | `tokens` | prerequisite → complements | HTTP-запросы могут передавать токены, но токены не ограничены HTTP. |
| `tokens` | `oidc` | Сохранено: prerequisite | Протоколы используют токены и состояние сессии. |
| `authz` | `oidc` | Сохранено: prerequisite | Делегированный доступ ограничен политикой и разрешениями. |
| `authz` | `tenant-isolation` | Сохранено: prerequisite | Политика доступа должна учитывать арендатора ресурса. |
| `schema` | `tenant-isolation` | Сохранено: prerequisite | Данные должны иметь границу принадлежности. |
| `threat-model` | `encryption` | prerequisite → complements | Модель угроз помогает выбрать применение шифрования, а не определяет сам механизм. |
| `encryption` | `key-management` | Сохранено: prerequisite | Защита данных зависит от управления ключами. |
| `authz` | `key-management` | Сохранено: prerequisite | Доступ к ключам должен контролироваться отдельно. |
| `threat-model` | `data-minimization` | Сохранено: prerequisite | Нужно понимать последствия раскрытия и лишнего хранения. |
| `domain-model` | `data-minimization` | Сохранено: prerequisite | Цели обработки определяются бизнес-операциями. |
| `authn` | `audit` | prerequisite → complements | Идентичность помогает атрибутировать действия; аудит может фиксировать и системные или анонимные события. |
| `persistent-storage` | `audit` | Сохранено: prerequisite | События аудита должны сохраняться. |
| `virtualization` | `fault-domains` | prerequisite → complements | Контейнеры и VM могут иметь общие физические зависимости и границы отказа. |
| `replication` | `fault-domains` | prerequisite → complements | Размещение реплики с учётом границ отказа повышает независимость копий. |
| `persistent-storage` | `backup` | Сохранено: prerequisite | Резервирование требует устойчивых копий данных. |
| `fault-domains` | `backup` | Сохранено: prerequisite | Копия должна переживать рассматриваемый отказ. |
| `latency-throughput` | `slo` | Сохранено: prerequisite | Задержка и успех операций дают измеряемые сигналы. |
| `latency-throughput` | `observability` | Сохранено: prerequisite | Нужно измерять результат и распределение задержки. |
| `virtualization` | `deployment` | prerequisite → complements | Контейнеры и VM — способы развёртывания, не обязательные для каждого релиза. |
| `observability` | `deployment` | Сохранено: prerequisite | Измерения позволяют заметить регрессию после релиза. |
| `cpu` | `ml-inference` | prerequisite → complements | Инференс может выполняться на CPU, GPU или других ускорителях. |
| `gpu` | `batching` | prerequisite → complements | GPU часто выигрывает от пакетной обработки, но batching возможен и на CPU. |
| `capacity` | `batching` | prerequisite → complements | Размер батча влияет на мощность, но его можно изучать без полной модели нагрузки. |
| `ml-inference` | `batching` | Сохранено: prerequisite | Пакет объединяет отдельные операции инференса. |
| `ml-inference` | `embeddings` | Сохранено: prerequisite | Эмбеддинг зависит от модели и входных данных. |
| `ranking` | `rag` | Сохранено: prerequisite | Нужно отбирать релевантные кандидаты. |
| `authz` | `rag` | Сохранено: prerequisite | Контекст не должен обходить права на документы. |
| `testing` | `eval` | Сохранено: prerequisite | Методика проверки задаёт воспроизводимый эксперимент. |
| `ml-inference` | `eval` | Сохранено: prerequisite | Изменения модели могут менять качество и скорость. |
| `ml-inference` | `agents` | Сохранено: prerequisite | Результат модели может быть предложением действия. |
| `state-machine` | `agents` | Сохранено: prerequisite | Многошаговая работа требует явного состояния. |
| `authz` | `agents` | Сохранено: prerequisite | Вызов инструмента требует самостоятельной проверки прав. |
| `ranking` | `recommender` | Сохранено: prerequisite | Система ранжирует кандидатов. |
| `eval` | `recommender` | prerequisite → complements | Офлайн-оценка дополняет эксперимент с рекомендациями, но не заменяет его. |
| `pubsub` | `mqtt` | Сохранено: prerequisite | Темы и подписки задают маршрутизацию сообщений. |
| `delivery` | `mqtt` | Сохранено: prerequisite | QoS необходимо интерпретировать с учётом судьбы сообщения. |
| `capacity` | `observability` | Сохранено: complements | Расчёт мощности уточняют метриками реальной нагрузки и ресурсов. |
| `async-io` | `parallelism` | Сохранено: tradeoff | Async выгоден для I/O, параллелизм — для независимых вычислений; многие системы используют оба. |
| `adaptive-streaming` | `webrtc` | Сохранено: tradeoff | Сегментное видео удобно массово кешировать; интерактивность может потребовать другого протокола и топологии. |
| `cache` | `distributed-consistency` | Сохранено: tradeoff | Кеширование уменьшает задержку, но согласованность копий требует явной политики свежести. |
| `audit` | `data-minimization` | Сохранено: complements | Аудит нужен для контроля, но не должен сохранять лишние чувствительные поля. |
| `index-freshness` | `rag` | Сохранено: complements | Старая версия индекса может снабдить модель недействующим контекстом. |
| `backup` | `key-management` | Сохранено: complements | Восстановление зашифрованных архивов зависит от доступности нужных ключей. |
| `partitioning` | `transactions` | Сохранено: tradeoff | Операция внутри раздела проще; межраздельная атомарность требует отдельных гарантий и затрат. |
| `event-log` | `state-sync` | Сохранено: complements | Журнал помогает дочитать пропущенные изменения, если события ещё доступны. |
| `key-management` | `tls` | Сохранено: complements | Защита канала зависит от корректного управления сертификатами и ключами. |
| `cache` | `tenant-isolation` | Сохранено: complements | Ключ кеша и проверки доступа должны сохранять границу арендатора. |
| `async-io` | `queue` | Сохранено: complements | Async I/O и очередь могут вместе разгрузить API, но очередь не требует event loop. |
| `pubsub` | `queue` | Сохранено: complements | Очередь может распределять работу, а Pub/Sub доставляет события подписчикам; механизмы могут сочетаться. |
| `inverted-index` | `ranking` | Сохранено: complements | Инвертированный индекс даёт кандидатов для текстового ранжирования, но ранжировать можно и другие наборы. |
| `embeddings` | `rag` | Сохранено: complements | Векторный поиск — один из вариантов retrieval; RAG не требует эмбеддингов в каждом случае. |
| `embeddings` | `index` | Сохранено: complements | Векторный индекс может ускорить поиск близких векторов; для малых наборов возможен полный перебор. |
| `process` | `queue` | prerequisite → complements | Воркеры могут быть отдельными процессами, но очередь не требует конкретной модели исполнения. |
| `ml-inference` | `rag` | Сохранено: prerequisite | Модель получает выбранный контекст во время инференса. |
