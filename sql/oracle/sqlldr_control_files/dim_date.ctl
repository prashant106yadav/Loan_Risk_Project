LOAD DATA
INFILE 'data/processed/warehouse/dim_date.csv'
INTO TABLE dim_date
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    date_key,
    issue_month,
    issue_year,
    month_num,
    quarter
)
