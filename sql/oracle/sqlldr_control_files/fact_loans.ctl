LOAD DATA
INFILE 'data/processed/warehouse/fact_loans.csv'
INTO TABLE fact_loans
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    loan_id,
    borrower_id,
    product_id,
    risk_band_id,
    status_id,
    date_key,
    loan_amount,
    interest_rate,
    installment,
    effective_dti,
    loan_to_income_ratio,
    payment_to_income_ratio,
    risk_score,
    balance,
    paid_total,
    paid_principal,
    paid_interest,
    paid_late_fees,
    exposure_at_default,
    is_default,
    is_strict_default,
    is_at_risk,
    income_anomaly_flag,
    dti_imputed_flag,
    dti_outlier_flag,
    extreme_loan_amount_flag,
    status_anomaly_flag
)
