# Methodology

## Order of work

1. **Check the inputs.** A sound method on broken data is still wrong.
2. **Check the assumptions** against five years of history (2020 to 2024).
3. **Suggest a call.** Any high-severity finding means Reject. Any medium means Adjust. None means Accept.
4. **Human review.** A person confirms or overrides each call and writes down why.
5. **Backtest** against 2025 actuals. This comes last, and the checks in steps 1 and 2 never see those actuals.

## Checks and thresholds

| Check | Where | Threshold | Reasoning |
| --- | --- | --- | --- |
| Duplicate rows | SQL | Any | Duplicates double-count revenue |
| Unit error | SQL | More than 10x the prior quarter | Real quarterly growth is nowhere near this |
| Missing quarters | SQL | Fewer than 20 | Seasonality needs full years |
| Arithmetic | SQL | 1% | Allows for rounding |
| Scenario order | SQL | Any | A downside above base is not a downside |
| Growth mismatch | Python | 3 points | Stated growth against growth implied by the numbers |
| Missing seasonality | Python | 10 points | Past Q4 lift against forecast Q4 lift |
| Margin outlier | Python | 3 points above the five-year maximum | A record margin needs evidence |
| False confidence | Python | Under half the expected range | Expected range is 1.28 x past volatility, the 80% interval of a normal distribution |

Volatility is estimated from year-on-year growth, which removes the seasonal pattern.
The result is divided by √2 because each growth figure contains the noise of two quarters.

## Baseline

The baseline takes the same quarter last year and grows it by last year's growth rate.
A forecast that cannot beat this is not adding much.

## Limitations

- The data is synthetic, and the flaws were planted by the same project that looks for them.
  The catch rate shows that the checks work as designed. It does not predict performance on real forecasts.
- Thresholds were set by judgement, not tuned on real data.
- Four quarters per company is a short backtest.
- Only revenue is backtested.
