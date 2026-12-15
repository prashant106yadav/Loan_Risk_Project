LOAD DATA
INFILE 'data/processed/warehouse/dim_risk_band.csv'
INTO TABLE dim_risk_band
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    risk_band_id,
    risk_band_code,
    risk_band_name,
    min_score,
    max_score,
    typical_grades,
    policy_action
)
