"""Code examples in lessons print exactly what their trailing `  # …` comments promise."""
import contextlib
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOPICS = {"control-flow", "types-state", "functions", "data-structures", "complexity", "hash-tables",
          "crypto-hashes", "encryption", "key-management", "threat-model", "file-integrity",
          "authn", "tokens", "oidc", "tenant-isolation", "browser-security",
          "estimation", "probability", "latency-throughput", "capacity", "profiling", "slo",
          "cache", "load-balancing", "cdn", "sockets", "websocket",
          "boundaries", "serialization", "api-evolution", "testing", "version-control",
          "runtime", "virtualization", "observability", "deployment",
          "trees-graphs", "inverted-index", "index-freshness", "ranking", "geospatial",
          "time-order", "client-state", "browser-render", "accessibility", "state-sync", "crdt-ot",
          "realtime-loop",
          "event-time", "stream-processing", "etl-cdc", "olap", "time-series", "mqtt",
          "media-sampling", "media-codec", "adaptive-streaming", "webrtc", "gpu", "ml-training",
          "ml-inference", "batching", "embeddings", "rag", "eval", "agents", "recommender",
          "experiments"}
NOT_PYTHON = ("ALTER TABLE", "CREATE TABLE", "<", "fetch(", "// ", "Content-Security-Policy",
              "HTTP/", "# nginx", "ss -", "git ", "# shell", "# Dockerfile", "-- ", "POST ",
              "UPDATE ", "BEGIN;")
EXAMPLES = [
    pytest.param(q["example"], id=f"{lesson['topicId']}/{q['id']}")
    for lesson in json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]
    if lesson["topicId"] in TOPICS
    for q in [q for g in lesson["groups"] for q in g["questions"]] + lesson["checks"]
    if q.get("example") and not q["example"].startswith(NOT_PYTHON)
]


@pytest.mark.parametrize("code", EXAMPLES)
def test_example_output_matches_comments(code):
    out = io.StringIO()
    # Playwright держит цикл asyncio в основном потоке, там asyncio.run() из примера падает
    with contextlib.redirect_stdout(out), ThreadPoolExecutor(1) as pool:
        pool.submit(exec, code, {"__name__": "example"}).result()
    promised = " ".join(re.findall(r"  # (.*)$", code, re.M))
    assert out.getvalue().split() == promised.split()
