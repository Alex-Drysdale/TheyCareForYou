# TheyCareForYou

Exploring open NHS data for Somerset, Bath & North East Somerset and North Somerset.

- **`somerset_health_map/`** — map of GP practices and hospitals with referral-to-treatment (RTT) waits and written complaints on hover, a data provenance tab (sources, coverage timelines, raw data viewer) and an "Ask the RTT data" chat tab.
  Run `python chat_server.py` and open http://127.0.0.1:8765. The chat tab needs an OpenRouter key in `.secrets/openrouter_key` (git-ignored) or `OPENROUTER_API_KEY`.
- **`nof_allocating_resources/`** — replication of the "Allocating resources" metrics from the NHS England Integrated Performance Report (board, 24 Nov 2026) using open data. See `FINDINGS.md`; sources in `raw/SOURCES.md`.

Data: NHS England / NHS Digital statistics under the Open Government Licence v3.0; ODS and postcodes.io; map tiles © OpenStreetMap contributors.
