-- =============================================================================
-- File: 02_load_data.sql
-- Project: Loan Default Analysis and Risk Dashboard
-- Purpose: Load reference/dimension seeds, verify SQL*Loader staging, and
--          validate post-load referential integrity & row counts in Oracle.
-- =============================================================================
-- NOTE ON BULK LOADING CSVs INTO ORACLE:
-- Run the accompanying SQL*Loader control scripts from the project root:
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/dim_risk_band.ctl
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/dim_loan_status.ctl
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/dim_date.ctl
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/dim_loan_product.ctl
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/dim_borrower.ctl
--   sqlldr userid=user/pass@db control=sql/oracle/sqlldr_control_files/fact_loans.ctl
-- =============================================================================

-- Optional direct reference seed for DIM_RISK_BAND (idempotent MERGE)
MERGE INTO dim_risk_band tgt
USING (
    SELECT 1 AS risk_band_id, 'RB1' AS risk_band_code, 'Low Risk' AS risk_band_name,
           0.00 AS min_score, 29.99 AS max_score, 'A - B' AS typical_grades,
           'Standard Auto-Approve / Prime Pricing' AS policy_action FROM dual
    UNION ALL
    SELECT 2, 'RB2', 'Moderate Risk', 30.00, 49.99, 'B - C', 'Standard Underwriting / Income Check' FROM dual
    UNION ALL
    SELECT 3, 'RB3', 'High Risk', 50.00, 69.99, 'D - E', 'Manual Review / Tighter DTI Cap' FROM dual
    UNION ALL
    SELECT 4, 'RB4', 'Critical Risk', 70.00, 100.00, 'E - G', 'Senior Risk Sign-off / Collateral or Decline' FROM dual
) src
ON (tgt.risk_band_id = src.risk_band_id)
WHEN NOT MATCHED THEN
    INSERT (risk_band_id, risk_band_code, risk_band_name, min_score, max_score, typical_grades, policy_action)
    VALUES (src.risk_band_id, src.risk_band_code, src.risk_band_name, src.min_score, src.max_score, src.typical_grades, src.policy_action);

COMMIT;

-- Post-Load Verification & Reconciliation Counts
SELECT 'DIM_RISK_BAND'    AS table_name, COUNT(*) AS row_count FROM dim_risk_band
UNION ALL
SELECT 'DIM_LOAN_STATUS',  COUNT(*) FROM dim_loan_status
UNION ALL
SELECT 'DIM_LOAN_PRODUCT', COUNT(*) FROM dim_loan_product
UNION ALL
SELECT 'DIM_DATE',         COUNT(*) FROM dim_date
UNION ALL
SELECT 'DIM_BORROWER',     COUNT(*) FROM dim_borrower
UNION ALL
SELECT 'FACT_LOANS',       COUNT(*) FROM fact_loans;

-- Verify zero orphan foreign keys
SELECT COUNT(*) AS orphan_borrowers FROM fact_loans f LEFT JOIN dim_borrower b ON f.borrower_id = b.borrower_id WHERE b.borrower_id IS NULL;
SELECT COUNT(*) AS orphan_products  FROM fact_loans f LEFT JOIN dim_loan_product p ON f.product_id = p.product_id WHERE p.product_id IS NULL;
SELECT COUNT(*) AS orphan_bands     FROM fact_loans f LEFT JOIN dim_risk_band r ON f.risk_band_id = r.risk_band_id WHERE r.risk_band_id IS NULL;
