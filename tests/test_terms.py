"""Одно понятие в темах называется одним словом; у замены есть карточка с синонимом."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import terms_check  # noqa: E402

CFG = json.loads((ROOT / "tools/terms.json").read_text(encoding="utf-8"))
SYN = json.loads((ROOT / "src/data/dict-synonyms.json").read_text(encoding="utf-8"))
TERMS = {t[6]: t for g in json.loads((ROOT / "src/data/dict-terms.json").read_text(encoding="utf-8"))
         for t in g["terms"]}


def test_texts_use_the_main_term():
    hits = [f"{h['lang']}: «{h['word']}» → {h['main']}: {h['text'][:120]}" for h in terms_check.check()]
    assert not hits, "\n".join(hits)


def test_every_exception_is_still_needed():
    ru = terms_check.site_strings()["ru"]
    for a in CFG["allow"]:
        assert a["why"] and any(a["text"] in s for s in ru), a


@pytest.mark.parametrize("rule", CFG["rules"], ids=lambda r: r["card"])
def test_rule_points_to_a_card_that_lists_the_synonym(rule):
    card = SYN[rule["card"]]
    assert rule["card"] == "d-db-28" or re.search(rule["ru"], card["also"], re.I), card  # там только опечатка «бекап»
    say = card.get("say") or TERMS[rule["card"]][0]
    assert not re.search(rf"(?<!\w)(?:{rule['ru']})(?!\w)", terms_check.visible(say), re.I), say


def test_synonyms_belong_to_cards_and_differ_from_the_main_word():
    for cid, s in SYN.items():
        say = (s.get("say") or TERMS[cid][0]).lower()
        assert s["also"] and say not in [a.strip().lower() for a in s["also"].split(",")], cid


def test_checker_finds_a_synonym_but_not_an_aside():
    rule = [{"card": "x", "main": "выпуск", "ru": "депло\\w*"}]
    text = lambda s: list(terms_check.find(rule, {s: s}, [], "ru"))
    assert text("После деплоя") and text("Деплой")
    assert not text("Выпуск (деплой)") and not text("Говорят «деплой»") and not text("deploy.sh")
    assert not list(terms_check.find(rule, {"деплой X": "деплой X"}, [{"card": "x", "text": "деплой X"}], "ru"))
