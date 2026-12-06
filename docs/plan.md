# Plan

Check every feature against this before starting it. How it's built: `ontology-design.md`.

## Who it is for

Alex, exploring how far open NHS data can go. Nobody else yet. (Change this line if that changes: a public user changes hosting, map tiles and testing.)

## The one job

For each NHS hospital in Somerset, BaNES and North Somerset: show what open data says about it, and prove where every number came from (website → file → row → calculation).

## In scope

- NHS hospitals and NHS-run sites (trust sites, CDCs, surgical hubs, HQs, ICB).
- Open, published data only. No patient-level data.

## Out of scope (decided 2026-12-06)

- Independent providers, NHS-contracted primary care (pharmacy, dental, optometry), non-NHS register entries.
- GP practices stay as an off-by-default layer; no new GP work.
- Photos, patient pathways (`ontology-design.md` phase 6), going public: stretch, behind everything else.

## Done looks like (end of month, ~2027-01-06)

1. Every hospital card field traces to raw rows, with a live ✓ check, and the tests prove it.
2. As many hospital-level open datasets as can be verified, each with one published figure pinned in a test.
3. Alex can ask a question about a hospital and get an answer with its source, from the card or the chat.
4. Discovery notes: what open data can and can't tell you about a hospital.
