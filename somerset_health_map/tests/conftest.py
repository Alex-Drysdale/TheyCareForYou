"""Shared fixtures. Run everything from somerset_health_map/:  python -m pytest
  -m "not e2e"   skip the browser tests
  RUN_LLM_TESTS=1 also runs the one test that calls the AI (costs ~1p)
  UPDATE_BASELINE=1 rewrites tests/e2e/baseline.json after an intended change to the site
"""
import csv
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
def _free_port():
    import socket
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        return so.getsockname()[1]


PORT = int(os.environ.get("TEST_PORT") or _free_port())  # each run gets its own server, so parallel runs can't share a stale one


def page_const(name):
    """A JSON constant embedded in index.html (DATA, PROVENANCE, ESTATE, LINEAGE)."""
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(rf"^const {name} = (.*);$", html, re.M)
    assert m, f"{name} not found in index.html"
    return json.loads(m.group(1))


@pytest.fixture(scope="session")
def places():
    return page_const("DATA")


@pytest.fixture(scope="session")
def hospitals(places):
    return [p for p in places if p["type"] == "hospital"]


@pytest.fixture(scope="session")
def lineage():
    return json.loads((ROOT / "lineage.json").read_text(encoding="utf-8"))


# ---- re-implementation of the page's raw lookup and checks (template.html: rawRows, runCheck) ----
_raw_cache = {}


def load_raw(file):
    if file not in _raw_cache:
        p = ROOT / file
        if file.endswith(".csv"):
            rows = list(csv.DictReader(io.StringIO(p.read_text(encoding="utf-8-sig"))))
            _raw_cache[file] = rows
        else:
            _raw_cache[file] = json.loads(p.read_text(encoding="utf-8"))
    return _raw_cache[file]


def _kept(row, raw):
    """A row matches every 'find' value and none of the 'exclude' values."""
    return (all(str(row.get(k)) == str(v) for k, v in (raw.get("find") or {}).items())
            and not any(str(row.get(k)) == str(v) for k, v in (raw.get("exclude") or {}).items()))


def raw_rows(raw):
    d = load_raw(raw["file"])
    if raw["format"] == "csv":
        return [r for r in d if _kept(r, raw)]
    x = d[raw["list"]] if raw.get("list") else d
    if "key" in raw:
        return [x[raw["key"]]] if raw["key"] in x else []
    return [o for o in x if _kept(o, raw)]


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return 0.0


def run_check(c, rows):
    s = lambda cols: sum(_num(r.get(k)) for r in rows for k in cols)
    if c["type"] == "equals":
        got = rows[0].get(c["column"]) if rows else None
    elif c["type"] == "count":
        got = len(rows)
    elif c["type"] == "sum":
        got = s(c["columns"])
    elif c["type"] == "ratio_pct":
        got = round(100 * s(c["num"]) / s(c["den"]), c["dp"])
    elif c["type"] == "one_minus_ratio_pct":
        got = round(100 * (1 - s(c["num"]) / s(c["den"])), c["dp"])
    elif c["type"] in ("mean", "count_values"):
        vals = []
        for r in rows:
            try:
                vals.append(float(str(r.get(c["column"], "")).replace(",", "")))
            except ValueError:
                pass
        got = len(vals) if c["type"] == "count_values" else (round(sum(vals) / len(vals), c["dp"]) if vals else None)
    else:
        raise ValueError(c["type"])
    expect = c.get("expect")
    if expect is None:
        return got, got is not None
    try:
        return got, float(got) == float(expect)
    except (TypeError, ValueError):
        return got, str(got) == str(expect)


# ---- a real server on a spare port, shared by the integration and browser tests ----
@pytest.fixture(scope="session")
def server():
    url = f"http://127.0.0.1:{PORT}"
    env = {**os.environ, "PORT": str(PORT)}
    import tempfile
    log = tempfile.TemporaryFile()  # not a pipe: an unread pipe fills up and blocks the server
    proc = subprocess.Popen([sys.executable, "chat_server.py"], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    deadline = time.time() + 180
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url + "/api/status", timeout=2)
            break
        except OSError:
            if proc.poll() is not None:
                log.seek(0)
                raise RuntimeError("chat_server.py exited: " + log.read().decode(errors="replace")[-2000:])
            time.sleep(1)
    else:
        proc.kill()
        raise RuntimeError("chat_server.py did not start in 180 s")
    yield url
    proc.terminate()
    proc.wait(10)


def get_json(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def post_json(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
