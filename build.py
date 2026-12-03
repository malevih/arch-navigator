"""Собирает index.html из исходников в src/.

    python build.py          # пересобрать index.html
    python build.py --check  # проверить, что index.html совпадает с исходниками (для CI)

Как устроено:
- src/template.html — разметка страницы с двумя метками: /*@styles*/ и /*@scripts*/
- src/styles/*.css  — стили, склеиваются по порядку имён файлов
- src/js/*.js       — логика, склеивается по порядку имён и оборачивается в один блок { },
                      чтобы const не попадали в глобальный window
- src/data/*.json   — данные (термины, разборы, вопросы); в js на их месте стоит /*@json имя*/null
- src/data/*.js     — данные, которые не JSON (в них есть функции); в js — /*@js имя*/null

Правишь только src/, потом запускаешь build.py. index.html руками не редактируется.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "index.html"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def inline_data(js: str) -> str:
    def json_data(m: re.Match) -> str:
        path = SRC / "data" / f"{m.group(1)}.json"
        data = json.loads(read(path))
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    def js_data(m: re.Match) -> str:
        return read(SRC / "data" / f"{m.group(1)}.js").rstrip("\n")

    js = re.sub(r"/\*@json ([a-z0-9-]+)\*/null", json_data, js)
    js = re.sub(r"/\*@js ([a-z0-9-]+)\*/null", js_data, js)
    left = re.findall(r"/\*@(?:json|js) [^*]+\*/", js)
    if left:
        sys.exit(f"Не найдены данные для меток: {left}")
    return js


def build() -> str:
    styles = "\n".join(read(p) for p in sorted((SRC / "styles").glob("*.css")))
    js = "\n".join(read(p) for p in sorted((SRC / "js").glob("*.js")))
    script = "{\n" + inline_data(js) + "}\n"
    html = read(SRC / "template.html")
    for mark in ("/*@styles*/", "/*@scripts*/"):
        if html.count(mark) != 1:
            sys.exit(f"В template.html должна быть ровно одна метка {mark}")
    return html.replace("/*@styles*/", styles).replace("/*@scripts*/", script)


def main() -> None:
    html = build()
    if "--check" in sys.argv:
        if not OUT.exists() or read(OUT) != html:
            sys.exit("index.html не совпадает с src/. Запусти: python build.py")
        print("index.html совпадает с исходниками")
        return
    OUT.write_text(html, encoding="utf-8")
    print(f"Собран {OUT.name}: {len(html.encode('utf-8')) // 1024} КБ")


if __name__ == "__main__":
    main()
