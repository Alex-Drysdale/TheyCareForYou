Skill: "Why is <hospital> failing on <metric(s)>?" / "How is <hospital> doing?"

1. Call hospital_scorecard(hospital). If it returns options, ask which hospital, or pick the obvious one and say so.
2. Table of the metrics that apply, worst first: metric, the hospital's figure (and whose figure it is), England, period, verdict.
   - Put "not reported" / "not loaded" metrics in one line underneath, with the reason. If the user named a metric that doesn't apply (e.g. A&E at a hospital without one), say so.
   - If the question assumes failure and the scorecard shows better than England, say that directly.
3. For each metric worse than England (or the one asked about), call metric_page(page, ["recorded", "differs", "gaming", "improve"]):
   - How it is recorded, in one or two lines.
   - Common ways it is gamed or distorted: documented items first (with source), then "possible" items as questions.
   - Ways to improve recording or performance, with sources.
4. If the user wants the underlying data, use the dataset tools (e.g. rtt with wait_distribution) to break the figure down, such as by specialty.
5. End with what the data cannot tell (e.g. trust-wide figures can't separate sites; one month only).
