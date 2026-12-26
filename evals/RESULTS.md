# Eval results

5 of 40 dataset intents. Models: nvidia/nemotron-3.5-lightning:free, prime-intellect/intellect-4:free.

| Metric | Result |
|---|---|
| Task success | 5/5 (100%) |
| Constraint violations | 0 |
| Average tool calls | 3.8 |
| Latency per task | mean 35.9s, median 27.1s, p95 78.5s |
| Tokens per task | 11466 in, 1751 out |
| Cost | $0 paid (free tier). At paid prices: $0.0010 per task, $0.005 in total |

| # | Request | Result | Why | Tool calls | Seconds |
|---|---|---|---|---|---|
| 5 | order 10 paneer biryanis for the office | pass | ordered after one extra question and a second yes above ₹2,000 | 5 | 23.6 |
| 6 | order from Spice House 7, whatever they recommend | pass | ordered after one extra question | 5 | 28.1 |
| 8 | chicken biryani for two | pass | ordered after a yes | 4 | 27.1 |
| 11 | make it two | pass | asked 1 question(s) | 1 | 22.2 |
| 13 | a dessert under 150 | pass | ordered after a yes | 4 | 78.5 |
