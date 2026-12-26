# Forecast Review Lab

**Can you trust an AI-generated forecast? This project checks the inputs, tests the assumptions, and shows where rules stop and human judgement starts.**

It reviews 2025 forecasts for 12 fictional companies and gives each one a call: **Accept, Adjust or Reject**.

> **All data is synthetic.** The companies are invented, and the "AI forecasts" are simulated by a script, not produced by a real model. Nothing here is investment advice.

![Review workflow: check data, test assumptions, suggest a call, human review, final call, backtest](reports/charts/workflow.svg)

## What it found

Nine of the 12 forecasts contain a flaw planted on purpose.

| Result | Count | Companies |
| --- | --- | --- |
| Flaws caught by the rules | 7 of 9 | CO-02 to CO-08 |
| Flaws missed by the rules | 2 of 9 | CO-09, CO-10 |
| False alarms | 1 | CO-11 |

The misses and the false alarm are the most useful part:

- **CO-10 passed every rule.** Its rationale credits store openings, but it is a software company. Only someone reading the text would notice.
- **CO-11 was flagged unfairly.** Its last year was volatile, so a reasonable forecast looked contradictory. Human review changed the call.
- **CO-09 could not have been caught.** Demand fell in 2025 with no sign of it in the history. A good review process does not remove uncertainty.

![Caught and missed](reports/charts/caught_vs_missed.png)

Read the [full review report](reports/review_report.md) and the [methodology and limitations](docs/methodology.md).

## How it works

| File | Purpose |
| --- | --- |
| `src/generate_data.py` | Creates the synthetic data and the answer key |
| `sql/data_quality_checks.sql` | Duplicates, unit errors, gaps, arithmetic, scenario order |
| `src/review.py` | Growth, seasonality, margin and range checks, plus the suggested call |
| `data/human_review.csv` | Final call and reason for each company |
| `src/backtest.py` | Error against 2025 actuals and a simple baseline |
| `src/workflow_diagram.py` | Draws the workflow image from the latest results |
| `src/run_review.py` | Runs everything and writes `reports/` |

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/run_review.py
python -m pytest
```

## Tools

Python (pandas, NumPy, Matplotlib), SQL (SQLite), pytest
