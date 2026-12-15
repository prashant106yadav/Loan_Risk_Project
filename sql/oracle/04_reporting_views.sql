-- =============================================================================
-- File: 04_reporting_views.sql
-- Project: Loan Default Analysis and Risk Dashboard
-- Purpose: Reporting views consumed by Power BI / BI dashboards for KPI cards,
--          risk-band slicing, and multi-level drill-down exploration.
-- =============================================================================

CREATE OR REPLACE VIEW vw_portfolio_kpi_summary AS
SELECT
    COUNT(*)                                        AS total_loans,
    ROUND(SUM(loan_amount), 2)                      AS total_loan_volume,
    ROUND(AVG(loan_amount), 2)                      AS avg_loan_amount,
    ROUND(AVG(interest_rate), 2)                    AS avg_interest_rate_pct,
    ROUND(AVG(effective_dti), 2)                    AS avg_dti_pct,
    SUM(is_default)                                 AS defaulted_loans,
    ROUND(AVG(is_default) * 100, 2)                 AS default_rate_pct,
    SUM(is_strict_default)                          AS strict_default_loans,
    ROUND(AVG(is_strict_default) * 100, 2)          AS strict_default_rate_pct,
    SUM(is_at_risk)                                 AS at_risk_loans,
    ROUND(AVG(is_at_risk) * 100, 2)                 AS at_risk_rate_pct,
    ROUND(SUM(exposure_at_default), 2)              AS exposure_at_default
FROM fact_loans;

CREATE OR REPLACE VIEW vw_default_by_grade AS
SELECT
    p.grade,
    p.sub_grade,
    p.term,
    COUNT(*)                                        AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                    AS total_loan_volume,
    ROUND(AVG(f.interest_rate), 2)                  AS avg_interest_rate_pct,
    SUM(f.is_default)                               AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)               AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)            AS exposure_at_default
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.grade, p.sub_grade, p.term;

CREATE OR REPLACE VIEW vw_default_by_income_band AS
SELECT
    b.income_band,
    b.verified_income,
    b.homeownership,
    COUNT(*)                                        AS loan_count,
    ROUND(AVG(b.effective_income), 2)               AS avg_income,
    ROUND(AVG(f.loan_to_income_ratio) * 100, 2)     AS avg_lti_pct,
    SUM(f.is_default)                               AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)               AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)            AS exposure_at_default
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_id = b.borrower_id
GROUP BY b.income_band, b.verified_income, b.homeownership;

CREATE OR REPLACE VIEW vw_default_by_purpose AS
SELECT
    p.loan_purpose_clean                            AS loan_purpose,
    p.grade,
    COUNT(*)                                        AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                    AS total_loan_volume,
    ROUND(AVG(f.interest_rate), 2)                  AS avg_interest_rate_pct,
    SUM(f.is_default)                               AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)               AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)            AS exposure_at_default
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.loan_purpose_clean, p.grade;

CREATE OR REPLACE VIEW vw_risk_band_performance AS
SELECT
    r.risk_band_id,
    r.risk_band_code,
    r.risk_band_name,
    r.policy_action,
    COUNT(*)                                        AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                    AS total_exposure,
    ROUND(AVG(f.risk_score), 2)                     AS avg_risk_score,
    SUM(f.is_default)                               AS default_count,
    ROUND(AVG(f.is_default) * 100, 2)               AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)            AS exposure_at_default
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_id = r.risk_band_id
GROUP BY r.risk_band_id, r.risk_band_code, r.risk_band_name, r.policy_action;

CREATE OR REPLACE VIEW vw_drilldown_loan_detail AS
SELECT
    f.loan_id,
    d.issue_month,
    d.quarter,
    p.grade,
    p.sub_grade,
    p.term,
    p.loan_purpose_clean                            AS loan_purpose,
    b.state,
    b.homeownership,
    b.income_band,
    b.effective_income,
    b.verified_income,
    b.application_type,
    r.risk_band_code,
    r.risk_band_name,
    s.loan_status_clean                             AS loan_status,
    s.status_category,
    f.loan_amount,
    f.interest_rate,
    f.effective_dti,
    f.loan_to_income_ratio,
    f.risk_score,
    f.balance,
    f.paid_total,
    f.exposure_at_default,
    f.is_default,
    f.is_strict_default,
    f.is_at_risk
FROM fact_loans f
JOIN dim_borrower b     ON f.borrower_id  = b.borrower_id
JOIN dim_loan_product p ON f.product_id   = p.product_id
JOIN dim_risk_band r    ON f.risk_band_id = r.risk_band_id
JOIN dim_loan_status s  ON f.status_id    = s.status_id
JOIN dim_date d         ON f.date_key     = d.date_key;
