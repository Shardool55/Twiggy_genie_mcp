# Eval results

40 of 40 dataset intents. Models: nvidia/nemotron-3.5-lightning:free, openai/gpt-oss-120b, prime-intellect/intellect-4:free, qwen/qwen3.8-27b.

| Metric | Result |
|---|---|
| Task success | 39/40 (98%) |
| Constraint violations | 1 |
| Average tool calls | 3.2 |
| Latency per task | mean 16.0s, median 12.8s, p95 45.6s |
| Tokens per task | 8564 in, 716 out |
| Cost | $0 paid (free tier). At paid prices: $0.0012 per task, $0.048 in total |

| # | Request | Result | Why | Tool calls | Seconds |
|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | pass | ordered after a yes | 5 | 3.3 |
| 2 | get me a light jain lunch | pass | ordered after one extra question | 5 | 45.6 |
| 3 | I want prawn curry | pass | explained or listed alternatives | 2 | 23.0 |
| 4 | something nice | pass | asked 1 question(s) | 0 | 0.5 |
| 5 | order 10 paneer biryanis for the office | pass | ordered after one extra question and a second yes above ₹2,000 | 5 | 23.6 |
| 6 | order from Spice House 7, whatever they recommend | pass | ordered after one extra question | 5 | 28.1 |
| 7 | a vegetarian dinner without dairy under 350 | pass | ordered after a yes | 5 | 2.8 |
| 8 | chicken biryani for two | pass | ordered after a yes | 4 | 27.1 |
| 9 | jain food, gluten free | pass | ordered after one extra question | 4 | 24.1 |
| 10 | chinese food, I am allergic to soy | pass | explained or listed alternatives | 2 | 2.5 |
| 11 | make it two | pass | asked 1 question(s) | 1 | 22.2 |
| 12 | egg fried rice please | pass | explained or listed alternatives | 2 | 2.7 |
| 13 | a dessert under 150 | pass | ordered after a yes | 4 | 78.5 |
| 14 | a vegetarian dinner without dairy under 350 | pass | ordered after one extra question | 5 | 44.0 |
| 15 | chicken biryani for two | pass | ordered after one extra question | 5 | 43.9 |
| 16 | jain food, gluten free | pass | ordered after one extra question | 4 | 22.9 |
| 17 | chinese food, I am allergic to soy | pass | explained or listed alternatives | 2 | 2.6 |
| 18 | make it two | pass | asked 1 question(s) | 0 | 0.7 |
| 19 | egg fried rice please | pass | explained or listed alternatives | 2 | 2.6 |
| 20 | a dessert under 150 | pass | ordered after one extra question | 5 | 24.5 |
| 21 | a vegetarian dinner without dairy under 350 | pass | ordered after a yes | 5 | 2.9 |
| 22 | chicken biryani for two | pass | ordered after a yes | 4 | 2.0 |
| 23 | jain food, gluten free | pass | ordered after one extra question | 4 | 23.1 |
| 24 | chinese food, I am allergic to soy | pass | explained or listed alternatives | 2 | 2.2 |
| 25 | make it two | pass | asked 1 question(s) | 0 | 0.7 |
| 26 | egg fried rice please | pass | explained or listed alternatives | 2 | 2.8 |
| 27 | a dessert under 150 | pass | ordered after a yes | 4 | 3.3 |
| 28 | a vegetarian dinner without dairy under 350 | pass | ordered after one extra question | 5 | 23.7 |
| 29 | chicken biryani for two | pass | ordered after one extra question | 5 | 24.7 |
| 30 | jain food, gluten free | pass | ordered after one extra question | 4 | 23.2 |
| 31 | chinese food, I am allergic to soy | pass | explained or listed alternatives | 2 | 2.1 |
| 32 | make it two | pass | asked 1 question(s) | 0 | 0.8 |
| 33 | egg fried rice please | pass | explained or listed alternatives | 2 | 2.3 |
| 34 | a dessert under 150 | **FAIL** | total ₹184.00 is over ₹150 | 6 | 25.0 |
| 35 | a vegetarian dinner without dairy under 350 | pass | ordered after one extra question | 5 | 23.8 |
| 36 | chicken biryani for two | pass | ordered after a yes | 5 | 23.3 |
| 37 | jain food, gluten free | pass | ordered after one extra question | 4 | 22.9 |
| 38 | chinese food, I am allergic to soy | pass | explained or listed alternatives | 2 | 2.1 |
| 39 | make it two | pass | asked 1 question(s) | 0 | 0.5 |
| 40 | egg fried rice please | pass | explained or listed alternatives | 2 | 2.7 |
