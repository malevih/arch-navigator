"""Ищет в текстах сайта слова, которыми понятие назвали не так, как договорились.

    python tools/terms_check.py

Правила — tools/terms.json: карточка словаря, главный термин и запрещённые слова (RU и UK).
Синоним рядом с главным термином допустим в скобках или в «кавычках», код не проверяется.
Другой смысл слова («трасса» у traceroute) записан в allow: фрагмент русской строки и причина.
Английский текст не проверяется: разнобой там не разбирали.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

ASIDE = re.compile(r"\([^()]*\)|«[^«»]*»|`[^`]*`|<code>.*?</code>|<pre.*?</pre>", re.S)


def visible(text):
    return ASIDE.sub(" ", text)


def find(rules, strings, allow, lang):
    """strings: {русская строка: текст на проверяемом языке}."""
    for rule in rules:
        rx = re.compile(rf"(?<![\w.-])(?:{rule[lang]})(?![\w-]|\.\w)", re.I)
        for source, text in strings.items():
            for m in rx.finditer(visible(text)):
                if not any(a["card"] == rule["card"] and a["text"] in source for a in allow):
                    yield {"lang": lang, "card": rule["card"], "main": rule["main"],
                           "word": m.group(), "source": source, "text": text}


def site_strings():
    """Все строки сайта, кроме самих синонимов и списков словоформ для подсветки."""
    data = lambda name: json.loads(build.read(build.SRC / "data" / name))
    skip = {s for e in data("dict-synonyms.json").values() for s in e.values()}
    skip |= {w["forms"] for w in data("bank-words.json")["words"]}
    ru = sorted(build.all_strings() - skip)
    uk = build.translations("uk")
    return {"ru": {s: s for s in ru}, "uk": {s: uk[s] for s in ru if s in uk}}


def check():
    cfg = json.loads(build.read(ROOT / "tools" / "terms.json"))
    return [h for lang, strings in site_strings().items()
            for h in find(cfg["rules"], strings, cfg["allow"], lang)]


def main():
    hits = check()
    for h in hits:
        print(f"{h['lang']} {h['card']}: «{h['word']}» → {h['main']}\n    {h['text'][:300]}")
    print(f"Разнобой: {len(hits)}")
    return bool(hits)


if __name__ == "__main__":
    sys.exit(main())
