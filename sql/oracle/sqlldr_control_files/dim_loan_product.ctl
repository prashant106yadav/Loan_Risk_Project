LOAD DATA
INFILE 'data/processed/warehouse/dim_loan_product.csv'
INTO TABLE dim_loan_product
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    product_id,
    grade,
    sub_grade,
    term,
    loan_purpose_clean,
    initial_listing_status,
    disbursement_method
)
