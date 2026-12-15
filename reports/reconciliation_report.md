# Cross-Tool Reconciliation Report

Verifies exact row-count, loan-volume, default-count, default-rate, and Exposure at Default (EAD) parity across **Raw Public CSV**, **Python Pandas Pipeline**, and **SQL Star-Schema Warehouse Views**.

## 1. Portfolio-Level Reconciliation

| Metric | Raw CSV | Python Cleaned | SQL Warehouse | Status |
|---|---:|---:|---:|---|
| Total Loan Records | 10,000 | 10,000 | 10,000 | PASS |
| Total Loan Volume (USD) | \$163,619,225.00 | \$163,619,225.00 | \$163,619,225.00 | PASS |
| Defaulted Loans (`Charged Off` + `Late`) | 111 | 111 | 111 | PASS |
| Portfolio Default Rate (%) | 1.11% | 1.11% | 1.11% | PASS |
| Exposure at Default (EAD, USD) | — | \$1,822,734.25 | \$1,822,734.25 | PASS |

## 2. Segment-Level Reconciliation (Grade, Income Band, Purpose, Risk Band)

| Dimension | Segment | Python Loans | SQL Loans | Python Defaults | SQL Defaults | Python Default % | SQL Default % | Reconciled |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Grade | A | 2,459 | 2,459 | 9 | 9 | 0.37% | 0.37% | PASS |
| Grade | B | 3,037 | 3,037 | 22 | 22 | 0.72% | 0.72% | PASS |
| Grade | C | 2,653 | 2,653 | 33 | 33 | 1.24% | 1.24% | PASS |
| Grade | D | 1,446 | 1,446 | 31 | 31 | 2.14% | 2.14% | PASS |
| Grade | E | 335 | 335 | 9 | 9 | 2.69% | 2.69% | PASS |
| Grade | F | 58 | 58 | 6 | 6 | 10.34% | 10.34% | PASS |
| Grade | G | 12 | 12 | 1 | 1 | 8.33% | 8.33% | PASS |
| Income Band | Affluent ($150K+) | 811 | 811 | 12 | 12 | 1.48% | 1.48% | PASS |
| Income Band | High ($100K-$150K) | 1,523 | 1,523 | 15 | 15 | 0.98% | 0.98% | PASS |
| Income Band | Low (<$40K) | 1,723 | 1,723 | 26 | 26 | 1.51% | 1.51% | PASS |
| Income Band | Lower-Middle ($40K-$65K) | 3,010 | 3,010 | 24 | 24 | 0.80% | 0.80% | PASS |
| Income Band | Upper-Middle ($65K-$100K) | 2,933 | 2,933 | 34 | 34 | 1.16% | 1.16% | PASS |
| Loan Purpose | car | 131 | 131 | 2 | 2 | 1.53% | 1.53% | PASS |
| Loan Purpose | credit_card | 2,249 | 2,249 | 15 | 15 | 0.67% | 0.67% | PASS |
| Loan Purpose | debt_consolidation | 5,144 | 5,144 | 53 | 53 | 1.03% | 1.03% | PASS |
| Loan Purpose | home_improvement | 680 | 680 | 10 | 10 | 1.47% | 1.47% | PASS |
| Loan Purpose | house | 151 | 151 | 6 | 6 | 3.97% | 3.97% | PASS |
| Loan Purpose | major_purchase | 303 | 303 | 5 | 5 | 1.65% | 1.65% | PASS |
| Loan Purpose | medical | 162 | 162 | 4 | 4 | 2.47% | 2.47% | PASS |
| Loan Purpose | moving | 69 | 69 | 2 | 2 | 2.90% | 2.90% | PASS |
| Loan Purpose | other | 914 | 914 | 12 | 12 | 1.31% | 1.31% | PASS |
| Loan Purpose | renewable_energy | 10 | 10 | 0 | 0 | 0.00% | 0.00% | PASS |
| Loan Purpose | small_business | 125 | 125 | 1 | 1 | 0.80% | 0.80% | PASS |
| Loan Purpose | vacation | 62 | 62 | 1 | 1 | 1.61% | 1.61% | PASS |
| Risk Band | RB1 | 2,227 | 2,227 | 8 | 8 | 0.36% | 0.36% | PASS |
| Risk Band | RB2 | 3,376 | 3,376 | 27 | 27 | 0.80% | 0.80% | PASS |
| Risk Band | RB3 | 2,685 | 2,685 | 35 | 35 | 1.30% | 1.30% | PASS |
| Risk Band | RB4 | 1,712 | 1,712 | 41 | 41 | 2.39% | 2.39% | PASS |
