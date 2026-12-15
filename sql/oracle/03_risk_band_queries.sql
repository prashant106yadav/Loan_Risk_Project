-- =============================================================================
-- File: 03_risk_band_queries.sql
-- Project: Loan Default Analysis and Risk Dashboard
-- Purpose: Core Oracle SQL analytical queries for default rate by grade,
--          income band, loan purpose, risk band, and high-risk segment ranking.
-- =============================================================================

-- 1. Portfolio Executive Summary (Reconciliation Baseline)
SELECT
    COUNT(*)                                                AS total_loans,
    ROUND(SUM(loan_amount), 2)                              AS total_loan_volume,
    ROUND(AVG(loan_amount), 2)                              AS avg_loan_amount,
    ROUND(AVG(interest_rate), 2)                            AS avg_interest_rate_pct,
    ROUND(AVG(effective_dti), 2)                            AS avg_dti_pct,
    SUM(is_default)                                         AS defaulted_loans,
    ROUND(AVG(is_default) * 100, 2)                         AS default_rate_pct,
    SUM(is_strict_default)                                  AS strict_default_loans,
    ROUND(AVG(is_strict_default) * 100, 2)                  AS strict_default_rate_pct,
    SUM(is_at_risk)                                         AS at_risk_loans_incl_grace,
    ROUND(AVG(is_at_risk) * 100, 2)                         AS at_risk_rate_pct,
    ROUND(SUM(exposure_at_default), 2)                      AS total_exposure_at_default
FROM fact_loans;

-- 2. Default Rate & Exposure by Credit Grade (with Sub-Grade & Portfolio Share)
SELECT
    p.grade,
    COUNT(*)                                                AS loan_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)      AS portfolio_share_pct,
    ROUND(SUM(f.loan_amount), 2)                            AS total_loan_volume,
    ROUND(AVG(f.interest_rate), 2)                          AS avg_interest_rate_pct,
    SUM(f.is_default)                                       AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)                       AS default_rate_pct,
    SUM(f.is_strict_default)                                AS strict_default_count,
    ROUND(AVG(f.is_strict_default) * 100, 2)                AS strict_default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)                    AS exposure_at_default
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.grade
ORDER BY p.grade;

-- 3. Default Rate by Borrower Income Band
SELECT
    b.income_band,
    COUNT(*)                                                AS loan_count,
    ROUND(AVG(b.effective_income), 2)                       AS avg_effective_income,
    ROUND(AVG(f.loan_amount), 2)                            AS avg_loan_amount,
    ROUND(AVG(f.loan_to_income_ratio) * 100, 2)             AS avg_lti_pct,
    SUM(f.is_default)                                       AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)                       AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)                    AS exposure_at_default
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_id = b.borrower_id
GROUP BY b.income_band
ORDER BY
    CASE b.income_band
        WHEN 'Low (<$40K)'             THEN 1
        WHEN 'Lower-Middle ($40K-$65K)' THEN 2
        WHEN 'Upper-Middle ($65K-$100K)' THEN 3
        WHEN 'High ($100K-$150K)'      THEN 4
        WHEN 'Affluent ($150K+)'       THEN 5
        ELSE 6
    END;

-- 4. Default Rate by Loan Purpose (Ranked by Default Rate)
SELECT
    p.loan_purpose_clean                                    AS loan_purpose,
    COUNT(*)                                                AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                            AS total_loan_volume,
    ROUND(AVG(f.interest_rate), 2)                          AS avg_interest_rate_pct,
    SUM(f.is_default)                                       AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)                       AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)                    AS exposure_at_default,
    DENSE_RANK() OVER (ORDER BY AVG(f.is_default) DESC)     AS default_risk_rank
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.loan_purpose_clean
ORDER BY default_rate_pct DESC, loan_count DESC;

-- 5. Risk Band Performance & Concentration Analysis
SELECT
    r.risk_band_code,
    r.risk_band_name,
    r.min_score || ' - ' || r.max_score                     AS score_range,
    COUNT(*)                                                AS loan_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)      AS loan_share_pct,
    ROUND(SUM(f.loan_amount), 2)                            AS total_exposure,
    ROUND(AVG(f.risk_score), 2)                             AS avg_risk_score,
    SUM(f.is_default)                                       AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)                       AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)                    AS exposure_at_default,
    ROUND(
        SUM(f.is_default) * 100.0 / NULLIF(SUM(SUM(f.is_default)) OVER (), 0),
        2
    )                                                       AS share_of_all_defaults_pct
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_id = r.risk_band_id
GROUP BY r.risk_band_id, r.risk_band_code, r.risk_band_name, r.min_score, r.max_score
ORDER BY r.risk_band_id;

-- 6. Grade x Income Band Cross-Tabulation (Drill-Down Matrix)
SELECT
    p.grade,
    b.income_band,
    COUNT(*)                                                AS loan_count,
    SUM(f.is_default)                                       AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)                       AS default_rate_pct
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
JOIN dim_borrower b ON f.borrower_id = b.borrower_id
GROUP BY ROLLUP (p.grade, b.income_band)
ORDER BY p.grade NULLS LAST, b.income_band NULLS LAST;

-- 7. Top 10 Riskiest States by Default Rate (Min 50 Loans for Statistical Stability)
WITH state_agg AS (
    SELECT
        b.state,
        COUNT(*)                            AS loan_count,
        SUM(f.is_default)                   AS default_count,
        ROUND(AVG(f.is_default) * 100, 2)   AS default_rate_pct,
        ROUND(SUM(f.exposure_at_default), 2) AS exposure_at_default
    FROM fact_loans f
    JOIN dim_borrower b ON f.borrower_id = b.borrower_id
    GROUP BY b.state
    HAVING COUNT(*) >= 50
)
SELECT
    state,
    loan_count,
    default_count,
    default_rate_pct,
    exposure_at_default,
    RANK() OVER (ORDER BY default_rate_pct DESC, default_count DESC) AS state_risk_rank
FROM state_agg
FETCH FIRST 10 ROWS ONLY;

-- 8. Loan Status Breakdown & Data Quality Flag Audit
SELECT
    s.loan_status_clean,
    s.status_category,
    COUNT(*)                                AS loan_count,
    ROUND(SUM(f.loan_amount), 2)            AS original_principal,
    ROUND(SUM(f.balance), 2)                AS outstanding_balance,
    ROUND(SUM(f.paid_total), 2)             AS total_collected,
    SUM(f.income_anomaly_flag)              AS income_anomalies,
    SUM(f.dti_imputed_flag)                 AS dti_imputed
FROM fact_loans f
JOIN dim_loan_status s ON f.status_id = s.status_id
GROUP BY s.loan_status_clean, s.status_category
ORDER BY loan_count DESC;
