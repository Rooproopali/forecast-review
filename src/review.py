"""Review the forecasts using only what was known before 2025.

Input and arithmetic checks live in sql/data_quality_checks.sql.
Assumption checks live here. Each finding has a severity, and the
severities decide the suggested call: Accept, Adjust or Reject.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Thresholds are judgement calls. docs/methodology.md explains each one.
GROWTH_GAP = 0.03          # stated vs implied annual growth
SEASONAL_GAP = 0.10        # past Q4 share lift vs forecast Q4 share lift
MARGIN_BUFFER = 0.03       # allowed margin above the five-year maximum
RANGE_RATIO = 0.50         # forecast range vs range implied by past volatility

COLUMNS = ["company_id", "check_name", "severity", "evidence"]


def load(data_dir=ROOT / "data"):
    names = ["historical_financials", "ai_forecasts", "ai_assumptions"]
    return {n: pd.read_csv(Path(data_dir) / f"{n}.csv") for n in names}


def run_sql_checks(tables):
    sql = (ROOT / "sql" / "data_quality_checks.sql").read_text(encoding="utf-8")
    with sqlite3.connect(":memory:") as con:
        for name, frame in tables.items():
            frame.to_sql(name, con, index=False)
        found = [con.execute(q).fetchall() for q in sql.split(";") if "SELECT" in q]
    return pd.DataFrame([r for rows in found for r in rows], columns=COLUMNS)


def clean_history(history):
    """Drop duplicate rows and rescale quarters loaded in the wrong unit."""
    h = history.drop_duplicates(["company_id", "quarter"]).copy()
    median = h.groupby("company_id").revenue_musd.transform("median")
    wrong_unit = h.revenue_musd > 100 * median
    h.loc[wrong_unit, "revenue_musd"] /= 1000
    return h.sort_values(["company_id", "quarter"]).reset_index(drop=True)


def q4_lift(revenue):
    """Q4 relative to the average quarter, for whole years of quarterly data."""
    years = np.asarray(revenue, dtype=float).reshape(-1, 4)
    return float(np.mean(years[:, 3] / years.mean(axis=1)) - 1)


def yoy_volatility(revenue):
    """Quarterly noise estimated from year-on-year growth, which removes seasonality."""
    r = np.asarray(revenue, dtype=float)
    return float(np.std(np.log(r[4:] / r[:-4]), ddof=1) / np.sqrt(2))


def run_assumption_checks(tables):
    history = clean_history(tables["historical_financials"])
    base = tables["ai_forecasts"].query("scenario == 'base'").sort_values("quarter")
    findings = []

    for a in tables["ai_assumptions"].itertuples():
        h = history[history.company_id == a.company_id]
        f = base[base.company_id == a.company_id]

        implied = f.revenue_musd.sum() / h.revenue_musd.tail(4).sum() - 1
        if abs(implied - a.stated_annual_growth) > GROWTH_GAP:
            findings.append((a.company_id, "growth_mismatch", "high",
                             f"states {a.stated_annual_growth:.0%} growth, numbers imply {implied:.1%}"))

        past, ahead = q4_lift(h.revenue_musd), q4_lift(f.revenue_musd)
        if abs(past - ahead) > SEASONAL_GAP:
            findings.append((a.company_id, "missing_seasonality", "high",
                             f"Q4 runs {past:+.0%} vs average in history, {ahead:+.0%} in forecast"))

        top = (h.operating_income_musd / h.revenue_musd).max()
        if a.assumed_margin > top + MARGIN_BUFFER:
            findings.append((a.company_id, "margin_outlier", "medium",
                             f"assumes {a.assumed_margin:.1%} margin; five-year maximum is {top:.1%}"))

        width = ((f.revenue_high80 - f.revenue_low80) / (2 * f.revenue_musd)).mean()
        expected = 1.28 * yoy_volatility(h.revenue_musd)
        if width < RANGE_RATIO * expected:
            findings.append((a.company_id, "false_confidence", "medium",
                             f"80% range is ±{width:.1%}; past volatility suggests about ±{expected:.1%}"))

    return pd.DataFrame(findings, columns=COLUMNS)


def suggest_calls(findings, companies):
    """Any high finding means Reject, any medium means Adjust, otherwise Accept."""
    calls = []
    for cid in companies:
        severities = set(findings.loc[findings.company_id == cid, "severity"])
        call = "Reject" if "high" in severities else "Adjust" if "medium" in severities else "Accept"
        calls.append((cid, call))
    return pd.DataFrame(calls, columns=["company_id", "suggested_call"])


def review(tables):
    findings = pd.concat([run_sql_checks(tables), run_assumption_checks(tables)], ignore_index=True)
    findings = findings.sort_values(["company_id", "check_name"]).reset_index(drop=True)
    return findings, suggest_calls(findings, tables["ai_assumptions"].company_id)
