"""Открывает каждую ссылку на источник и ищет на странице обещанное место.

    python tools/check_sources.py [отчёт.md]

Мёртвая страница — ошибка, код выхода 1. Сайт не пустил робота или не ответил — «не проверено», а не «верно».
Место (#раздел или #:~:text=фраза) ищется в HTML без запуска JavaScript, поэтому «не найдено» надо посмотреть глазами.
"""
import collections
import difflib
import html
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, unquote

DATA = Path(__file__).resolve().parents[1] / "src/data"
FILES = ["topic-lessons.json", "knowledge-graph.json", "bank-pilot.json", "product-answers.json", "tools.json"]
DEAD, MISSING, UNKNOWN = "мёртвая", "место не найдено", "не проверено"


def urls(node, where=""):
    if isinstance(node, dict):
        where = node.get("topicId") or where
        for key, value in node.items():
            if key == "url" and str(value).startswith("http"):
                yield value, where
            else:
                yield from urls(value, where)
    elif isinstance(node, list):
        for value in node:
            yield from urls(value, where)


def plain(text):
    text = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\s+", "", text).lower()


def anchors(page):
    return {html.unescape(v) for v in re.findall(r"""\b(?:id|name)\s*=\s*["']?([^"'\s>]+)""", page)}


def similar(page, fragment):
    """Похожие якоря: раздел чаще переименовали, чем убрали."""
    by_lower = {a.lower(): a for a in anchors(page)}
    want = unquote(fragment.partition(":~:")[0]).lower()
    return [by_lower[m] for m in difflib.get_close_matches(want, by_lower, 3)]


def has_place(page, fragment):
    """Есть ли на странице якорь и все фразы из #якорь:~:text=начало,конец."""
    anchor, _, directive = fragment.partition(":~:")
    if anchor:
        if not {anchor, unquote(anchor), "user-content-" + anchor} & anchors(page):
            return False
    body = plain(page) if directive else ""
    for part in directive.split("&"):
        if part.startswith("text="):
            for phrase in part[5:].split(","):
                if re.sub(r"\s+", "", unquote(phrase.strip("-"))).lower() not in body:
                    return False
    return True


def fetch(url):
    """(состояние или None, текст страницы или None, если это не HTML)."""
    request = urllib.request.Request(quote(url, safe=":/?&=%~+,;@!$'()*[]"),
                                     headers={"User-Agent": "Mozilla/5.0 (compatible; link-check)"})
    why = ""
    for _ in range(2):
        try:
            with urllib.request.urlopen(request, timeout=20) as reply:
                kind = reply.headers.get_content_type()
                page = reply.read().decode(reply.headers.get_content_charset() or "utf-8", "replace")
                if "html" in kind and len(plain(page)) < 200:
                    return f"{UNKNOWN}: вместо страницы заглушка", None
                return None, page if "html" in kind else None
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return f"{DEAD}: {e.code}", None
            why = str(e.code)
        except Exception as e:  # сеть чужих сайтов: причина уходит в отчёт
            why = str(e)[:80]
    return f"{UNKNOWN}: {why}", None


def check(found):
    pages = collections.defaultdict(list)
    for url in found:
        pages[url.partition("#")[0]].append(url)

    def one(page_url):
        state, page = fetch(page_url)
        for url in pages[page_url]:
            fragment = url.partition("#")[2]
            if state:
                yield url, state
            elif fragment and page is None:
                yield url, f"{UNKNOWN}: место в файле, а не в HTML"
            elif fragment and not has_place(page, fragment):
                yield url, f"{MISSING}: похожие {similar(page, fragment)}, размер страницы {len(page)}"
            else:
                yield url, "есть"

    with ThreadPoolExecutor(16) as pool:
        return dict(row for rows in pool.map(lambda p: list(one(p)), pages) for row in rows)


def main():
    found = collections.defaultdict(set)
    for name in FILES:
        for url, where in urls(json.loads((DATA / name).read_text(encoding="utf-8"))):
            found[url].add(where or name)
    result = check(found)
    groups = collections.defaultdict(list)
    for url, state in result.items():
        groups[state.partition(":")[0]].append((url, state))
    lines = [f"Ссылок: {len(result)}. " + ", ".join(f"{k}: {len(v)}" for k, v in groups.items()), ""]
    for name in (DEAD, MISSING, UNKNOWN):
        for url, state in sorted(groups[name]):
            lines.append(f"- {state} · {', '.join(sorted(found[url]))} · {url}")
    report = "\n".join(lines)
    print(report)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(report + "\n", encoding="utf-8")
    sys.exit(bool(groups[DEAD]))


if __name__ == "__main__":
    main()
