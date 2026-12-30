"""Журнал проверок полон, а проверка ссылок отличает найденное место от пропавшего."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_sources  # noqa: E402
import checks  # noqa: E402

LOG = json.loads((ROOT / "docs/quality/checks.json").read_text(encoding="utf-8"))
TOPICS = checks.questions((ROOT / checks.LESSONS).read_text(encoding="utf-8"))


def test_log_names_real_topics_and_reports():
    for e in LOG:
        assert set(e["topics"]) <= set(TOPICS) and set(e["checked"]) <= set(checks.KINDS), e["report"]
        assert (ROOT / "docs/quality" / e["report"]).is_file(), e["report"]
    assert {t for e in LOG if "facts" in e["checked"] for t in e["topics"]} == set(TOPICS)


def test_changed_finds_new_and_edited_questions():
    assert checks.changed({"a": 1, "b": 1, "gone": 1}, {"a": 1, "b": 2, "c": 1}) == ["b", "c"]


def test_place_on_a_page():
    page = "<h2 id='setup'>Set&nbsp;up</h2><script>hidden</script><p>One <b>two</b>\n three, four</p>"
    has = lambda f: check_sources.has_place(page, f)
    assert has("setup") and has(":~:text=one%20two") and has("setup:~:text=Two,four")
    assert check_sources.has_place("<a name = 'x'>", "x")
    assert check_sources.similar("<h2 id=set-up>", "Setup") == ["set-up"]
    assert not has("gone") and not has(":~:text=hidden") and not has("setup:~:text=five")
