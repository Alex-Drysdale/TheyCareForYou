"""Board-paper claims: the format, a validator, and the mapping to ontology BoardClaim nodes.

A claim is one performance figure stated in a trust's board paper, captured exactly as written, plus the
official statistic it is compared with. Agents propose claims with status "pending". Only Alex sets
"approved" or "rejected", with approval.by = "Alex" and a date. Spec: board_claims/FORMAT.md.
"""
import re

STATUSES = ("pending", "approved", "rejected")
GAP_REASONS = ("different period", "provisional vs revised", "scope", "definition", "rounding", "not yet explained")
SCOPES = ("trust-wide", "site", "specialty", "other", "unclear")
REQUIRED = ("id", "trust", "metric", "stated", "value", "unit", "period_stated", "period", "scope", "document", "quote",
            "extracted", "status")
DOC_REQUIRED = ("title", "url", "path", "sha256", "meeting_date", "page")
MAX_QUOTE_WORDS = 60


def problems(c):
    """Every way one claim breaks the format, as plain sentences. Empty list = valid."""
    out = []
    cid = c.get("id", "?")
    for k in REQUIRED:
        if c.get(k) in (None, ""):
            out.append(f"{cid}: missing {k}")
    if c.get("trust") and not re.fullmatch(r"[A-Z0-9]{3,5}", str(c["trust"])):
        out.append(f"{cid}: trust must be an ODS code like RH5")
    if c.get("period") and not re.fullmatch(r"\d{4}-\d{2}", str(c["period"])):
        out.append(f"{cid}: period must be YYYY-MM (the month the figure is for)")
    if c.get("value") is not None and not isinstance(c["value"], (int, float)):
        out.append(f"{cid}: value must be a number, exactly as stated")
    if c.get("scope") and c["scope"] not in SCOPES:
        out.append(f"{cid}: scope {c['scope']!r} not in {SCOPES}")
    doc = c.get("document") or {}
    for k in DOC_REQUIRED:
        if doc.get(k) in (None, ""):
            out.append(f"{cid}: document missing {k}")
    if doc.get("url") and not str(doc["url"]).startswith("https://"):
        out.append(f"{cid}: document url must be https")
    if doc.get("path") and not str(doc["path"]).startswith("raw/board_papers/"):
        out.append(f"{cid}: document path must be under raw/board_papers/")
    q = c.get("quote") or ""
    if len(q.split()) > MAX_QUOTE_WORDS:
        out.append(f"{cid}: quote longer than {MAX_QUOTE_WORDS} words")
    if c.get("stated") and q and str(c["stated"]) not in q:
        out.append(f"{cid}: the stated figure must appear word for word in the quote")
    ex = c.get("extracted") or {}
    if not ex.get("by") or not ex.get("on"):
        out.append(f"{cid}: extracted needs by and on")
    st = c.get("status")
    if st not in STATUSES:
        out.append(f"{cid}: status {st!r} not in {STATUSES}")
    ap = c.get("approval")
    if st in ("approved", "rejected"):
        if not ap or ap.get("by") != "Alex" or not ap.get("on"):
            out.append(f"{cid}: only Alex approves or rejects (approval.by = Alex, with a date)")
    elif ap:
        out.append(f"{cid}: a pending claim can't carry an approval")
    gap = c.get("gap")
    if gap:
        if gap.get("reason") not in GAP_REASONS:
            out.append(f"{cid}: gap reason {gap.get('reason')!r} not in the fixed list")
        off = c.get("official") or {}
        for k in ("value", "period", "src"):
            if off.get(k) in (None, ""):
                out.append(f"{cid}: a gap needs official.{k}")
        if gap.get("reason") == "not yet explained" and not gap.get("checked"):
            out.append(f"{cid}: 'not yet explained' must list what was checked (period, scope, definition...)")
    return out


def to_node(c, metric_node, use_node):
    """The claim as an ontology BoardClaim node (it validates against ontology/schema.json)."""
    return {"id": f"claim:{c['id']}", "type": "BoardClaim", "label": f"{c['trust']} board paper: {c['stated']} ({c['period_stated']})",
            "status": c["status"], "value": c["value"], "period": c["period"], "page": c["document"]["page"],
            **({"approval": c["approval"]} if c.get("approval") else {}),
            "source": {"url": c["document"]["url"], "title": c["document"]["title"], "section": f"p.{c['document']['page']}"},
            "links": [{"rel": "claimed_in", "to": use_node}, {"rel": "about", "to": metric_node}, {"rel": "about", "to": f"org:{c['trust']}"}]}
