# Metric page files (metrics/<id>.json)

{
  "id": "corridor_ed",
  "title": "Corridor care in A&E",
  "one_line": "Patients cared for in an A&E corridor or other unsuitable space for more than 45 minutes, per day.",
  "published": "Monthly, NHS England, from the UEC Daily SitRep",
  "sources": [{"id": "def", "label": "NHS England: corridor care definition", "url": "https://...", "publisher": "NHS England", "date": "2026-03"}],
  "what":     [{"text": "...", "src": ["def"]}],
  "counts":   [{"case": "Patient on a trolley in an A&E corridor for 2 hours", "verdict": "counts" | "does not count" | "depends", "why": "...", "src": ["def"]}],
  "recorded": [{"text": "...", "src": ["def"]}],
  "differs":  [{"text": "...", "src": ["..."], "evidence": {optional: raw locator + check, same shape as hospital fields}}],
  "improve":  [{"text": "...", "src": ["..."]}],
  "gaming":   [{"text": "...", "kind": "documented" | "possible", "src": ["..."]}]
}

Rules: every item has at least one src that resolves to a sources entry with a real URL that was read.
"documented" gaming needs a published source describing it actually happening (audit, inquiry, peer-reviewed study, regulator, reputable journalism).
"possible" items are phrased as a question or "the definition would allow ...", never as an accusation.
Short sentences. No item longer than ~45 words.
