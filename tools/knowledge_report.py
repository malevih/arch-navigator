"""Generate a coverage snapshot from actual project links and prerequisite closure.

Run from the repository: python tools/knowledge_report.py --baseline 9fbc90d
The optional baseline is a Git ref; no network or third-party packages needed.
"""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = "src/data/knowledge-graph.json"

def report(graph, catalogue, baseline=None):
    topics = {t["id"]: t for t in graph["topics"]}
    direct = {l["topic"] for l in graph["projectLinks"]}
    def scope(g, project):
        d = {l["topic"] for l in g["projectLinks"] if l["project"] == project}
        c = set(d)
        while True:
            new = c | {e["source"] for e in g["edges"] if e["type"] == "prerequisite" and e["target"] in c}
            if new == c:
                return f"{len(d)} / {len(c)}"
            c = new
    rows = ["# Матрица покрытия", "", "Модель показывает прямое применение и необходимый учебный контекст. Не является оценкой освоения, трудоёмкости или полной картой IT.", "", "## Области", ""]
    rows.extend([
        "| Область | Темы v1 | Темы v2 | Основы v2 | Прямые темы v2 | Продукты с прямыми связями |" if baseline else
        "| Область | Темы | Основы | Прямые темы | Продукты с прямыми связями |",
        "| --- | ---: | ---: | ---: | ---: | ---: |" if baseline else "| --- | ---: | ---: | ---: | ---: |"
    ])
    for d in catalogue["domains"]:
        ts = {t["id"] for t in topics.values() if t["domain"] == d["id"]}
        old = f'{sum(t["domain"] == d["id"] for t in baseline["topics"])} | ' if baseline else ""
        projects = {l["project"] for l in graph["projectLinks"] if l["topic"] in ts}
        rows.append(f'| {d["name"]} | {old}{len(ts)} | {sum(topics[i]["level"] == "foundation" for i in ts)} | {len(ts & direct)} | {len(projects)} |')
    rows.extend(["", "## Продукты", "", "Прямые / всего с предпосылками; дополнения не считаются автоматически.", "",
                 "| Продукт | v1 | v2 |" if baseline else "| Продукт | Покрытие |",
                 "| --- | ---: | ---: |" if baseline else "| --- | ---: |"])
    for p in catalogue["projects"]:
        old = f'{scope(baseline,p["id"])} | ' if baseline else ""
        rows.append(f'| {p["title"]} | {old}{scope(graph,p["id"])} |')
    return "\n".join(rows) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", help="Git ref of old knowledge graph")
    args = parser.parse_args()
    baseline = json.loads(subprocess.check_output(["git", "show", f"{args.baseline}:{DATA}"], cwd=ROOT)) if args.baseline else None
    graph = json.loads((ROOT / DATA).read_text())
    catalogue = json.loads((ROOT / "src/data/business-catalog.json").read_text())
    print(report(graph, catalogue, baseline), end="")

if __name__ == "__main__":
    main()
