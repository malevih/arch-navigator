"""Какие темы проверены и сколько вопросов изменилось с тех пор.

    python tools/checks.py          # таблица: тема, дата, изменения
    python tools/checks.py agents   # изменённые вопросы одной темы

Журнал — docs/quality/checks.json. Запись: дата, коммит в main с проверенным текстом, отчёт, что проверяли
(facts — русский текст, translations — EN и UK) и темы. Новую проверку добавляют строкой, старые не правят.
Изменения берутся из истории git, поэтому нужен полный clone.
"""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSONS = "src/data/topic-lessons.json"
KINDS = {"facts": "факты", "translations": "переводы"}


def questions(text):
    return {lesson["topicId"]: {q["id"]: q for g in lesson["groups"] for q in g["questions"]}
            for lesson in json.loads(text)["lessons"]}


@lru_cache(None)
def at(commit):
    return questions(subprocess.run(["git", "show", f"{commit}:{LESSONS}"], cwd=ROOT, check=True,
                                    capture_output=True, encoding="utf-8").stdout)


def changed(old, new):
    """Новые и изменённые вопросы. Удалённые проверять незачем."""
    return [qid for qid, q in new.items() if old.get(qid) != q]


def latest(log, topic, kind):
    found = [e for e in log if topic in e["topics"] and kind in e["checked"]]
    return max(found, key=lambda e: e["date"], default=None)


def main():
    log = json.loads((ROOT / "docs/quality/checks.json").read_text(encoding="utf-8"))
    now = questions((ROOT / LESSONS).read_text(encoding="utf-8"))
    only = sys.argv[1:]
    for topic in only or now:
        if topic not in now:
            sys.exit(f"Нет темы {topic}")
        row = []
        for kind, name in KINDS.items():
            entry = latest(log, topic, kind)
            ids = changed(at(entry["commit"]).get(topic, {}), now[topic]) if entry else []
            row.append(f"{name}: {entry['date']}, изменено {len(ids)} из {len(now[topic])}" if entry
                       else f"{name}: не проверены")
            if only and ids:
                row.append(" ".join(ids))
        print(f"{topic:24}" + " · ".join(row))


if __name__ == "__main__":
    main()
