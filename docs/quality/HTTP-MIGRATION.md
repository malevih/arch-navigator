# Два случая после [эксперимента #12](GLOSSARY-TRANSFER.md)

Проверяем доступность объяснения в одной карточке и переходы к смежным понятиям. Это редакторская проверка и локальный опыт с БД. Новых ответов независимых наблюдателей нет.

## HTTP · case-012

Связь d-net-8 ↔ d-net-5 уже объясняла QUIC поверх UDP, но при чтении одной карточки цепочка обрывалась на QUIC. Добавили транспорт и условия перехода к другой версии в саму карточку.

**Новый пример.** В гостевой сети разрешён TCP/443 и заблокирован весь UDP. Браузер поддерживает HTTP/2 и HTTP/3. Первый сервер предлагает обе версии, второй только HTTP/3. Прокси нет.

**Разбор.** Оба прямых соединения HTTP/3 недоступны. На первом сервере клиент может попробовать HTTP/2 при доступном TCP и успешном согласовании протокола. У второго сервера нет общей версии поверх TCP. Открытый TCP/443 сам по себе успеха не гарантирует. Основание — [RFC 9114, §3.1.1](https://www.rfc-editor.org/rfc/rfc9114.html#section-3.1.1).

## Миграция · case-021

Ссылка d-db-8 ↔ d-migr-2 уже существовала. В карточке не объяснялось, как сохранить изменения старых экземпляров. Добавили связь с d-migr-3 и один вариант миграции с единственным источником записи до переключения.

**Опыт в SQLite.** В двух пустых БД выполнили общий сценарий. Только во втором прогоне установили оба триггера в отмеченной точке.

```sql
CREATE TABLE t(id INTEGER PRIMARY KEY, city TEXT);
INSERT INTO t VALUES(1,'A');
ALTER TABLE t ADD COLUMN town TEXT;
-- Только во втором прогоне
CREATE TRIGGER u AFTER UPDATE OF city ON t BEGIN
  UPDATE t SET town=NEW.city WHERE id=NEW.id;
END;
CREATE TRIGGER i AFTER INSERT ON t BEGIN
  UPDATE t SET town=NEW.city WHERE id=NEW.id;
END;
-- Дальше одинаково в обоих прогонах
UPDATE t SET town=city WHERE town IS NULL;
UPDATE t SET city='B' WHERE id=1;
INSERT INTO t(id,city) VALUES(2,'C');
SELECT city,town FROM t ORDER BY id;
```

| Результат (city, town) | После обновления | После вставки |
|---|---|---|
| Без триггеров | B, A | C, NULL |
| С триггерами | B, B | C, C |

Здесь NULL означает незаполненное поле. Пример показывает последовательные операции. Он не проверяет конкуренцию, блокировки или переключение под нагрузкой. До смены направления записи все версии пишут в city. Переход на town требует согласованного отключения старых писателей и синхронизации.

См. [миграции GitLab](https://docs.gitlab.com/development/database/avoiding_downtime_in_migrations/) и [триггеры PostgreSQL](https://www.postgresql.org/docs/current/plpgsql-trigger.html). SQL примера относится к SQLite.
