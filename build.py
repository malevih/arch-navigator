"""Собирает сайт из исходников в src/ на трёх языках.

    python build.py            # собрать index.html (ru), en/index.html, uk/index.html
    python build.py --check    # проверить, что собранные файлы совпадают с исходниками (для CI)
    python build.py --todo     # выписать строки без перевода в src/i18n/<язык>.todo.json

Как устроено:
- src/template.html — разметка с метками /*@styles*/ и /*@scripts*/
- src/styles/*.css  — стили, склеиваются по порядку имён
- src/js/*.js       — логика, склеивается и оборачивается в один блок { }
- src/data/*.json   — данные; в js на их месте /*@json имя*/null
- src/data/topic-lessons.json на страницу не попадает: туда идёт только список вопросов
  (/*@json topic-lesson-index*/null), а каждый разбор собирается в lessons/<тема>.js рядом
  со страницей и грузится, когда тему открыли
- src/data/*.js     — данные с функциями; в js на их месте /*@js имя*/null
- src/i18n/en.json, uk.json — переводы: {"русская строка": "перевод"}.
  Исходный язык — русский. Строки в JS разбирает tools/i18n.js (нужен Node и npm install).
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
LANGS = {
    "ru": {"out": ROOT / "index.html", "html": "ru"},
    "en": {"out": ROOT / "en" / "index.html", "html": "en"},
    "uk": {"out": ROOT / "uk" / "index.html", "html": "uk"},
}
CYR = re.compile(r"[А-Яа-яЁё]")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def node(payload: dict):
    r = subprocess.run(["node", str(ROOT / "tools" / "i18n.js")], input=json.dumps(payload),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit("tools/i18n.js: " + r.stderr)
    return json.loads(r.stdout)


def walk_json(obj, tr):
    if isinstance(obj, str):
        return tr(obj) if CYR.search(obj) else obj
    if isinstance(obj, list):
        return [walk_json(x, tr) for x in obj]
    if isinstance(obj, dict):
        return {k: walk_json(v, tr) for k, v in obj.items()}
    return obj


def html_strings(html: str):
    texts = [m.group(1) for m in re.finditer(r">([^<>]*[А-Яа-яЁё][^<>]*)<", html)]
    attrs = [m.group(1) for m in re.finditer(r'="([^"]*[А-Яа-яЁё][^"]*)"', html)]
    return [t.strip() for t in texts] + attrs


def localize_html(html: str, tr) -> str:
    def text(m):
        raw = m.group(1)
        core = raw.strip()
        lead, tail = raw[: len(raw) - len(raw.lstrip())], raw[len(raw.rstrip()):]
        return ">" + lead + tr(core) + tail + "<"
    html = re.sub(r">([^<>]*[А-Яа-яЁё][^<>]*)<", text, html)
    return re.sub(r'="([^"]*[А-Яа-яЁё][^"]*)"', lambda m: '="' + tr(m.group(1)) + '"', html)


def sources():
    styles = "\n".join(read(p) for p in sorted((SRC / "styles").glob("*.css")))
    js = "\n".join(read(p) for p in sorted((SRC / "js").glob("*.js")))
    data_js = {p.stem: read(p).rstrip("\n") for p in sorted((SRC / "data").glob("*.js"))}
    data_json = {p.stem: json.loads(read(p)) for p in sorted((SRC / "data").glob("*.json"))}
    return read(SRC / "template.html"), styles, js, data_js, data_json


def translations(lang: str):
    folder = SRC / "i18n"
    base = json.loads(read(folder / f"{lang}.json"))
    extra = json.loads(read(folder / f"streams-media-ml.{lang}.json"))
    for key, value in extra.items():
        if key in base and base[key] != value:
            raise ValueError(f"{lang}: conflicting translation for {key!r}")
        base[key] = value
    return base


def build(lang: str):
    template, styles, js, data_js, data_json = sources()
    missing = set()
    if lang != "ru":
        d = translations(lang)

        def tr(s):
            if s in d:
                return d[s]
            missing.add(s)
            return s
        names = list(data_js)
        res = node({"mode": "apply", "dict": d, "files": [{"code": js, "kind": "block"}] +
                    [{"code": data_js[n], "kind": "expr"} for n in names]})
        js, data_js = res["files"][0], dict(zip(names, res["files"][1:]))
        missing |= set(res["missing"])
        data_json = {k: walk_json(v, tr) for k, v in data_json.items()}
        template = localize_html(template, tr)
        # русские комментарии в стилях переведённым версиям не нужны
        styles = re.sub(r"/\*[^*]*[А-Яа-яЁё][^*]*\*/\n?", "", styles)
    lessons, index = {}, []
    for l in data_json["topic-lessons"]["lessons"]:
        text = "topicLesson(" + json.dumps(l, ensure_ascii=False, separators=(",", ":")) + ");\n"
        lessons[l["topicId"] + ".js"] = text
        # версия в адресе, чтобы браузер не взял из кеша текст от прежней страницы
        index.append([l["topicId"], hashlib.sha256(text.encode()).hexdigest()[:8],
                      [[q["id"], q["question"]] for g in l["groups"] for q in g["questions"]],
                      [[q["id"], q["question"]] for q in l["checks"]]])
    data_json["topic-lesson-index"] = index
    template = re.sub(r'<html lang="[a-z]+"', f'<html lang="{LANGS[lang]["html"]}"', template, count=1)

    def json_data(m):
        # </script> внутри данных закрыл бы весь блок скрипта на странице
        return json.dumps(data_json[m.group(1)], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    js = re.sub(r"/\*@json ([a-z0-9-]+)\*/null", json_data, js)
    js = re.sub(r"/\*@js ([a-z0-9-]+)\*/null", lambda m: data_js[m.group(1)], js)
    if re.search(r"/\*@(?:json|js) ", js):
        sys.exit("Не все метки данных заменены")
    for mark in ("/*@styles*/", "/*@scripts*/"):
        if template.count(mark) != 1:
            sys.exit(f"В template.html должна быть ровно одна метка {mark}")
    html = template.replace("/*@styles*/", styles).replace("/*@scripts*/", "{\n" + js + "}\n")
    return html, lessons, missing


def all_strings():
    template, _, js, data_js, data_json = sources()
    found = set(node({"mode": "extract", "files": [{"code": js, "kind": "block"}] +
                      [{"code": c, "kind": "expr"} for c in data_js.values()]}))
    walk_json(data_json, lambda s: found.add(s) or s)
    found |= set(html_strings(template))
    return found


def main():
    if "--todo" in sys.argv:
        strings = all_strings()
        for lang in LANGS:
            if lang == "ru":
                continue
            have = translations(lang)
            todo = sorted(s for s in strings if s not in have)
            (SRC / "i18n" / f"{lang}.todo.json").write_text(
                json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{lang}: без перевода {len(todo)} из {len(strings)}")
        return
    check = "--check" in sys.argv
    failed = False
    for lang, cfg in LANGS.items():
        html, lessons, missing = build(lang)
        out = cfg["out"]
        folder = out.parent / "lessons"
        files = {out: html, **{folder / name: text for name, text in lessons.items()}}
        extra = set(folder.glob("*")) - set(files)
        if missing:
            print(f"{lang}: нет перевода у {len(missing)} строк (python build.py --todo)")
            failed |= check
        if check:
            stale = sorted(extra) + [p for p, text in files.items() if not p.exists() or read(p) != text]
            for p in stale:
                print(f"{p.relative_to(ROOT)} не совпадает с src/. Запусти: python build.py")
            failed |= bool(stale)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        for p in extra:
            p.unlink()
        for p, text in files.items():
            p.write_text(text, encoding="utf-8")
        print(f"{lang}: {out.relative_to(ROOT)}, {len(html.encode('utf-8')) // 1024} КБ")
    if failed:
        sys.exit(1)
    if check:
        print("Все языки совпадают с исходниками")


if __name__ == "__main__":
    main()
