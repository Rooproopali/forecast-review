"""Create the synthetic dataset. Every company, figure and forecast is invented.

The "AI forecasts" are simulated by this script, not produced by a real model.
Known flaws are planted on purpose and recorded in data/answer_key.csv, so the
review checks can be scored against a known truth.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
SEED = 42
HISTORY_Q = [f"{y}Q{q}" for y in range(2020, 2025) for q in range(1, 5)]
FORECAST_Q = [f"2025Q{q}" for q in range(1, 5)]

# id: (sector, starting revenue, annual growth, Q4 seasonal lift, noise, operating margin)
COMPANIES = {
    "CO-01": ("Consumer staples", 220, 0.04, 0.05, 0.012, 0.12),
    "CO-02": ("Business software", 90, 0.06, 0.02, 0.015, 0.21),
    "CO-03": ("Specialty retail", 160, 0.05, 0.28, 0.020, 0.09),
    "CO-04": ("Logistics", 310, 0.05, 0.10, 0.018, 0.08),
    "CO-05": ("Medical devices", 140, 0.08, 0.03, 0.015, 0.18),
    "CO-06": ("Industrial parts", 260, 0.03, 0.04, 0.045, 0.11),
    "CO-07": ("Food services", 120, 0.05, 0.06, 0.018, 0.07),
    "CO-08": ("Packaging", 180, 0.04, 0.03, 0.015, 0.10),
    "CO-09": ("Home electronics", 200, 0.06, 0.18, 0.020, 0.10),
    "CO-10": ("Payments software", 75, 0.09, 0.03, 0.015, 0.19),
    "CO-11": ("Commodity trading", 280, 0.02, 0.02, 0.090, 0.06),
    "CO-12": ("Utilities services", 240, 0.03, 0.04, 0.010, 0.14),
}

ANSWER_KEY = [
    ("CO-02", "growth_mismatch", "Rationale states 6% growth; the numbers imply about 14%", True),
    ("CO-03", "missing_seasonality", "Flat quarterly profile for a business with a strong Q4 peak", True),
    ("CO-04", "scenario_order", "Downside revenue is higher than base in 2025Q3", True),
    ("CO-05", "arithmetic", "Operating income does not equal revenue x margin in 2025Q2", True),
    ("CO-06", "false_confidence", "80% range is far narrower than the company's past volatility", True),
    ("CO-07", "bad_input_data", "One quarter loaded in the wrong unit and one row duplicated", True),
    ("CO-08", "margin_outlier", "Margin jumps well above anything in five years of history", True),
    ("CO-09", "structural_break", "Demand falls in 2025; nothing in the history signals it", False),
    ("CO-10", "irrelevant_driver", "Rationale credits store openings, but this is a software company", False),
]

RATIONALE = {
    "CO-08": "Margin expansion expected from operating leverage.",
    "CO-10": "Growth supported by new store openings and higher footfall.",
}


def seasonal(quarter: int, lift: float) -> float:
    """Q4 is lifted; the other three quarters give the lift back evenly."""
    return 1 + lift if quarter == 4 else 1 - lift / 3


def build():
    rng = np.random.default_rng(SEED)
    history, actuals, forecasts, assumptions = [], [], [], []

    for cid, (sector, start, growth, lift, noise, margin) in COMPANIES.items():
        def level(t):
            return start * (1 + growth) ** (t / 4) * seasonal(t % 4 + 1, lift)

        for t, quarter in enumerate(HISTORY_Q + FORECAST_Q):
            revenue = level(t) * (1 + rng.normal(0, noise))
            if cid == "CO-09" and quarter in FORECAST_Q:
                revenue *= 0.80
            m = margin + rng.normal(0, 0.006)
            row = [cid, quarter, round(revenue, 2), round(revenue * m, 2)]
            (history if quarter in HISTORY_Q else actuals).append(row)

        stated = growth
        f_growth = 0.14 if cid == "CO-02" else growth
        f_margin = margin + 0.09 if cid == "CO-08" else margin
        half_width = 1.28 * max(noise, 0.012) * 1.3
        if cid == "CO-06":
            half_width = 0.008
        assumptions.append([
            cid, sector, stated, f_margin,
            RATIONALE.get(cid, "Growth in line with the recent trend; margins stable."),
        ])

        for scenario, tilt in [("downside", -0.06), ("base", 0.0), ("upside", 0.06)]:
            for i, quarter in enumerate(FORECAST_Q):
                shape = 1.0 if cid == "CO-03" else seasonal(i + 1, lift)
                trend = start * (1 + growth) ** ((16 + i) / 4) * (1 + f_growth)
                revenue = trend * shape * (1 + tilt)
                if cid == "CO-04" and scenario == "downside" and quarter == "2025Q3":
                    revenue = trend * shape * 1.04
                income = revenue * f_margin
                if cid == "CO-05" and scenario == "base" and quarter == "2025Q2":
                    income *= 1.35
                forecasts.append([
                    cid, scenario, quarter, round(revenue, 2), round(f_margin, 4),
                    round(income, 2), round(revenue * (1 - half_width), 2),
                    round(revenue * (1 + half_width), 2),
                ])

    cols = ["company_id", "quarter", "revenue_musd", "operating_income_musd"]
    history = pd.DataFrame(history, columns=cols)
    bad = (history.company_id == "CO-07") & (history.quarter == "2023Q2")
    history.loc[bad, "revenue_musd"] *= 1000
    dup = history[(history.company_id == "CO-07") & (history.quarter == "2024Q1")]
    history = pd.concat([history, dup], ignore_index=True)

    return {
        "historical_financials": history,
        "actuals_2025": pd.DataFrame(actuals, columns=cols),
        "ai_forecasts": pd.DataFrame(forecasts, columns=[
            "company_id", "scenario", "quarter", "revenue_musd", "operating_margin",
            "operating_income_musd", "revenue_low80", "revenue_high80"]),
        "ai_assumptions": pd.DataFrame(assumptions, columns=[
            "company_id", "sector", "stated_annual_growth", "assumed_margin", "rationale"]),
        "answer_key": pd.DataFrame(ANSWER_KEY, columns=[
            "company_id", "flaw", "description", "detectable_by_rules"]),
    }


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for name, frame in build().items():
        frame.to_csv(DATA / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(frame)} rows")
