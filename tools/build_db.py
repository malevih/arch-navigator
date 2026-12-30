"""Собирает из src/ базу SQLite, чтобы искать и считать по всем знаниям сразу.

    python tools/build_db.py [knowledge.db]

Главными остаются файлы src/: правки в базе никуда не попадут, базу собирают заново.
Таблицы: topics, questions, tasks, sources, cards, links и texts (все строки данных с местом в файле, RU, EN, UK).
Поиск по словам: SELECT * FROM search WHERE search MATCH 'идемпотентность'.
Дата проверки у вопроса пустая, если его не проверяли или изменили после проверки. Для дат нужен полный clone.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import checks  # noqa: E402

SCHEMA = """
CREATE TABLE topics(id TEXT PRIMARY KEY, domain TEXT, level TEXT, title TEXT, title_en TEXT, title_uk TEXT, summary TEXT, outcome TEXT);
CREATE TABLE questions(topic_id TEXT REFERENCES topics, id TEXT, section TEXT, main INTEGER,
  question TEXT, answer TEXT, example TEXT, question_en TEXT, answer_en TEXT, question_uk TEXT, answer_uk TEXT,
  facts_checked TEXT, translations_checked TEXT, PRIMARY KEY(topic_id, id));
CREATE TABLE tasks(topic_id TEXT REFERENCES topics, id TEXT, question TEXT, answer TEXT, PRIMARY KEY(topic_id, id));
CREATE TABLE sources(topic_id TEXT REFERENCES topics, id TEXT, title TEXT, url TEXT, guide TEXT, PRIMARY KEY(topic_id, id));
CREATE TABLE cards(id TEXT PRIMARY KEY, section TEXT, term TEXT, original TEXT, definition TEXT, why TEXT, example TEXT, also TEXT);
CREATE TABLE links(kind TEXT, from_id TEXT, from_question TEXT, to_id TEXT, to_question TEXT, reason TEXT);
CREATE TABLE texts(file TEXT, path TEXT, ru TEXT, en TEXT, uk TEXT);
CREATE VIRTUAL TABLE search USING fts5(file, path, ru, en, uk, content='texts');
"""


def walk(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, (dict, list)):
        for key, value in node.items() if isinstance(node, dict) else enumerate(node):
            yield from walk(value, f"{path}/{key}")


def fresh(log, commit_questions, topic, question, kind):
    entry = checks.latest(log, topic, kind)
    if entry and commit_questions(entry["commit"]).get(topic, {}).get(question["id"]) == question:
        return entry["date"]


def fill(db, commit_questions=checks.at):
    _, _, _, data_js, data = build.sources()
    en, uk = build.translations("en"), build.translations("uk")
    log = json.loads(build.read(ROOT / "docs/quality/checks.json"))
    add = lambda table, rows: [db.execute(f"INSERT INTO {table} VALUES({','.join('?' * len(r))})", r) for r in rows]
    tr = lambda s: (en.get(s, s), uk.get(s, s))

    graph = data["knowledge-graph"]
    add("topics", [(t["id"], t["domain"], t["level"], t["title"], *tr(t["title"]), t["summary"], t["outcome"])
                   for t in graph["topics"]])
    add("links", [(e["type"], e["source"], None, e["target"], None, e["reason"]) for e in graph["edges"]])
    add("links", [("project", p["project"], None, p["topic"], None, p["reason"]) for p in graph["projectLinks"]])
    for lesson in data["topic-lessons"]["lessons"]:
        topic = lesson["topicId"]
        for group in lesson["groups"]:
            for q in group["questions"]:
                add("questions", [(topic, q["id"], group["title"], q["id"] in lesson.get("main", []),
                                   q["question"], q["answer"], q.get("example"),
                                   en.get(q["question"], q["question"]), en.get(q["answer"], q["answer"]),
                                   uk.get(q["question"], q["question"]), uk.get(q["answer"], q["answer"]),
                                   *(fresh(log, commit_questions, topic, q, kind) for kind in checks.KINDS))])
                add("links", [("related", topic, q["id"], r["topic"], r.get("question"), None)
                              for r in q.get("related", [])])
        add("tasks", [(topic, c["id"], c["question"], c["answer"]) for c in lesson["checks"]])
        add("sources", [(topic, r["id"], r["title"], r["url"], r["guide"]) for r in lesson["readings"]])
    also = data["dict-synonyms"]
    for section in data["dict-terms"]:
        add("cards", [(t[6], section["n"], also.get(t[6], {}).get("say") or t[0], *t[1:5], also.get(t[6], {}).get("also"))
                      for t in section["terms"]])
    add("links", [("card", x["termId"], None, x["topicId"], x.get("questionId"), None)
                  for x in data["dict-topic-links"]["links"]])
    add("links", [(r[2], r[0], None, r[1], None, r[3]) for r in data["dict-relations"]])

    for name, value in data.items():
        add("texts", [(name + ".json", path, s, *tr(s)) for path, s in walk(value) if build.CYR.search(s)])
    for name, code in data_js.items():
        found = build.node({"mode": "extract", "files": [{"code": code, "kind": "expr"}]})
        add("texts", [(name + ".js", "", s, *tr(s)) for s in found])
    db.execute("INSERT INTO search(search) VALUES('rebuild')")
    db.commit()


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "knowledge.db")
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    fill(db)
    for table in ("topics", "questions", "tasks", "sources", "cards", "links", "texts"):
        print(table, *db.execute(f"SELECT count(*) FROM {table}").fetchone())
    print("вопросов ждут проверки фактов:",
          *db.execute("SELECT count(*) FROM questions WHERE facts_checked IS NULL").fetchone())


if __name__ == "__main__":
    main()
