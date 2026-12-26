"""Compare the forecasts with what happened in 2025, and with a simple baseline."""
import pandas as pd

from review import clean_history


def baseline_forecast(history):
    """Same quarter last year, grown by last year's growth rate."""
    rows = []
    for cid, h in clean_history(history).groupby("company_id"):
        r = h.revenue_musd.to_numpy()
        growth = r[-4:].sum() / r[-8:-4].sum()
        rows += [(cid, f"2025Q{i + 1}", v * growth) for i, v in enumerate(r[-4:])]
    return pd.DataFrame(rows, columns=["company_id", "quarter", "baseline"])


def backtest(tables, actuals):
    base = tables["ai_forecasts"].query("scenario == 'base'")
    m = (base.merge(actuals[["company_id", "quarter", "revenue_musd"]],
                    on=["company_id", "quarter"], suffixes=("_ai", "_actual"))
             .merge(baseline_forecast(tables["historical_financials"]), on=["company_id", "quarter"]))
    actual = m.revenue_musd_actual
    m["ai_mape"] = (m.revenue_musd_ai - actual).abs() / actual
    m["baseline_mape"] = (m.baseline - actual).abs() / actual
    m["ai_bias"] = (m.revenue_musd_ai - actual) / actual
    m["in_range"] = actual.between(m.revenue_low80, m.revenue_high80)
    out = m.groupby("company_id")[["ai_mape", "baseline_mape", "ai_bias", "in_range"]].mean()
    return out.rename(columns={"in_range": "range_coverage"}).reset_index()
