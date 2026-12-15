LOAD DATA
INFILE 'data/processed/warehouse/dim_borrower.csv'
INTO TABLE dim_borrower
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    borrower_id,
    state,
    homeownership,
    emp_length_clean,
    emp_title_clean,
    annual_income,
    effective_income,
    income_band,
    income_source,
    verified_income,
    application_type,
    delinq_2y,
    inquiries_last_12m,
    public_record_bankrupt,
    total_credit_lines,
    open_credit_lines
)
