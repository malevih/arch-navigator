# Разработка

Страницы собираются из исходников — руками их не правят.

```
src/
  template.html    разметка
  styles/          стили
  js/              логика
  data/            данные: термины, разборы, вопросы — по файлу на тему
  i18n/            переводы: en.json, uk.json — «русская строка → перевод»
tools/i18n.js      находит и заменяет строки в JS (через acorn)
build.py           собирает index.html, en/index.html, uk/index.html
lessons/           тексты разборов, по файлу на тему (также en/lessons, uk/lessons); собирает build.py, страница грузит их при открытии темы или поиске
tests/             проверки в браузере для всех трёх языков
```

```bash
npm install                 # acorn для сборки переводов
python build.py             # собрать после правок в src/
python build.py --todo      # какие строки ещё без перевода → src/i18n/<язык>.todo.json
pytest tests                # проверить (pip install pytest playwright && playwright install chromium)
```

Исходный язык — русский. Изменил или добавил текст в `src/` — добавь перевод этой строки в `src/i18n/en.json` и `uk.json`: без него `build.py --check` не пройдёт.

На каждый push GitHub проверяет, что все три страницы собраны из актуальных исходников, переведены целиком и все тесты проходят.
