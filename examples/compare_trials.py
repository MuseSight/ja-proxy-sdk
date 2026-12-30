"""Illustrative data, not prices or performance measurements for any provider."""
from ja_proxy_sdk import summarize_trial

for label, attempts, valid, cost in [('A', 120, 80, '8.00'), ('B', 105, 95, '8.55')]:
    result = summarize_trial(planned=100, attempts=attempts, valid=valid, cost=cost)
    print(f'{label}: {result.completion_rate:.0%} complete, {result.cost_per_valid:.2f} per valid result')
