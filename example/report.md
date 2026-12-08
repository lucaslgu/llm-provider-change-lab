# Pilot results

Load driver: python. One virtual user, 2 unmeasured warm-ups and 10 measured requests per cell.

## Source changes

| Variant | Task | Changed files | Added | Removed |
|---|---|---:|---:|---:|
| direct | initial | 4 | 18 | 0 |
| direct | add_b | 3 | 14 | 6 |
| direct | select_b | 1 | 1 | 1 |
| direct | adapt_b | 1 | 9 | 2 |
| ports | initial | 4 | 28 | 0 |
| ports | add_b | 2 | 20 | 1 |
| ports | select_b | 1 | 1 | 1 |
| ports | adapt_b | 1 | 9 | 2 |

## Runtime outcomes

| Rep | Variant | Scenario | Valid/total | p95 of valid responses (ms) | Observed outcomes |
|---:|---|---|---:|---:|---|
| 1 | direct | nominal | 10/10 | 52.09 | {"valid": 10} |
| 1 | direct | rate_limit | 0/10 | N/A | {"upstream_rate_limit": 10} |
| 1 | direct | malformed | 0/10 | N/A | {"upstream_schema": 10} |
| 1 | direct | timeout | 0/10 | N/A | {"upstream_timeout": 10} |
| 1 | ports | nominal | 10/10 | 52.01 | {"valid": 10} |
| 1 | ports | rate_limit | 0/10 | N/A | {"upstream_rate_limit": 10} |
| 1 | ports | malformed | 0/10 | N/A | {"upstream_schema": 10} |
| 1 | ports | timeout | 0/10 | N/A | {"upstream_timeout": 10} |
| 2 | ports | nominal | 10/10 | 52.019 | {"valid": 10} |
| 2 | ports | rate_limit | 0/10 | N/A | {"upstream_rate_limit": 10} |
| 2 | ports | malformed | 0/10 | N/A | {"upstream_schema": 10} |
| 2 | ports | timeout | 0/10 | N/A | {"upstream_timeout": 10} |
| 2 | direct | nominal | 10/10 | 52.139 | {"valid": 10} |
| 2 | direct | rate_limit | 0/10 | N/A | {"upstream_rate_limit": 10} |
| 2 | direct | malformed | 0/10 | N/A | {"upstream_schema": 10} |
| 2 | direct | timeout | 0/10 | N/A | {"upstream_timeout": 10} |

See changes.csv and each .diff for code roles and exact edits, contract.json for the mismatch, requests.csv for every timed request, and environment.json for the protocol. N/A means zero valid observations.
