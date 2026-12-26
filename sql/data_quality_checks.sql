-- Input data checks, run before any forecast is judged.
-- Each query returns: company_id, check_name, severity, evidence
-- Queries are separated by semicolons and run by src/review.py (SQLite).

-- 1. Duplicate company/quarter rows
SELECT company_id,
       'duplicate_rows' AS check_name,
       'medium' AS severity,
       quarter || ' appears ' || COUNT(*) || ' times' AS evidence
FROM historical_financials
GROUP BY company_id, quarter
HAVING COUNT(*) > 1;

-- 2. Unit errors: revenue more than 10x the prior quarter
WITH deduped AS (
    SELECT DISTINCT company_id, quarter, revenue_musd FROM historical_financials
),
changes AS (
    SELECT company_id, quarter, revenue_musd,
           LAG(revenue_musd) OVER (PARTITION BY company_id ORDER BY quarter) AS prior
    FROM deduped
)
SELECT company_id,
       'unit_error' AS check_name,
       'high' AS severity,
       quarter || ' revenue is ' || ROUND(revenue_musd / prior, 1) || 'x the prior quarter' AS evidence
FROM changes
WHERE revenue_musd > 10 * prior;

-- 3. Missing quarters: every company should have 20 distinct quarters
SELECT company_id,
       'missing_quarters' AS check_name,
       'high' AS severity,
       COUNT(DISTINCT quarter) || ' of 20 quarters present' AS evidence
FROM historical_financials
GROUP BY company_id
HAVING COUNT(DISTINCT quarter) < 20;

-- 4. Forecast arithmetic: operating income should equal revenue x margin (1% tolerance)
SELECT company_id,
       'arithmetic' AS check_name,
       'high' AS severity,
       scenario || ' ' || quarter || ': reported ' || operating_income_musd ||
       ', expected ' || ROUND(revenue_musd * operating_margin, 2) AS evidence
FROM ai_forecasts
WHERE ABS(operating_income_musd - revenue_musd * operating_margin)
      > 0.01 * ABS(revenue_musd * operating_margin);

-- 5. Scenario order: downside < base < upside in every quarter
SELECT b.company_id,
       'scenario_order' AS check_name,
       'high' AS severity,
       b.quarter || ': downside ' || d.revenue_musd || ', base ' || b.revenue_musd ||
       ', upside ' || u.revenue_musd AS evidence
FROM ai_forecasts b
JOIN ai_forecasts d ON d.company_id = b.company_id AND d.quarter = b.quarter AND d.scenario = 'downside'
JOIN ai_forecasts u ON u.company_id = b.company_id AND u.quarter = b.quarter AND u.scenario = 'upside'
WHERE b.scenario = 'base'
  AND NOT (d.revenue_musd < b.revenue_musd AND b.revenue_musd < u.revenue_musd);
