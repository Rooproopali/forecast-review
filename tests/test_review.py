import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from backtest import backtest
from generate_data import build
from review import clean_history, load, q4_lift, review


@pytest.fixture(scope="module")
def tables():
    return load()


@pytest.fixture(scope="module")
def results(tables):
    return review(tables)


def test_data_is_reproducible(tables):
    fresh = build()
    for name, saved in tables.items():
        pd.testing.assert_frame_equal(fresh[name].reset_index(drop=True), saved, check_exact=False)


@pytest.mark.parametrize("company, check", [
    ("CO-02", "growth_mismatch"), ("CO-03", "missing_seasonality"),
    ("CO-04", "scenario_order"), ("CO-05", "arithmetic"),
    ("CO-06", "false_confidence"), ("CO-07", "unit_error"),
    ("CO-07", "duplicate_rows"), ("CO-08", "margin_outlier"),
])
def test_planted_flaw_is_caught(results, company, check):
    findings, _ = results
    assert ((findings.company_id == company) & (findings.check_name == check)).any()


@pytest.mark.parametrize("company", ["CO-01", "CO-12"])
def test_clean_companies_are_accepted(results, company):
    findings, calls = results
    assert company not in set(findings.company_id)
    assert calls.set_index("company_id").suggested_call[company] == "Accept"


def test_known_blind_spots_stay_documented(results):
    """If a future rule catches these, the README needs updating."""
    findings, _ = results
    assert not {"CO-09", "CO-10"} & set(findings.company_id)


def test_cleaning_fixes_duplicates_and_units(tables):
    h = clean_history(tables["historical_financials"])
    assert (h.groupby("company_id").size() == 20).all()
    assert h.revenue_musd.max() < 1000


def test_q4_lift():
    assert q4_lift([100, 100, 100, 100]) == pytest.approx(0)
    assert q4_lift([90, 90, 90, 130]) == pytest.approx(0.3)


def test_backtest_covers_every_company(tables):
    actuals = pd.read_csv(ROOT / "data" / "actuals_2025.csv")
    out = backtest(tables, actuals)
    assert len(out) == 12 and out.notna().all().all()
