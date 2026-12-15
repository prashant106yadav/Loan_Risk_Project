LOAD DATA
INFILE 'data/processed/warehouse/dim_loan_status.csv'
INTO TABLE dim_loan_status
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    status_id,
    loan_status_clean,
    status_category,
    is_default,
    is_strict_default,
    is_at_risk
)
