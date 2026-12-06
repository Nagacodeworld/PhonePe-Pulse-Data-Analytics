# Evidence-based PhonePe Pulse business insights

Calculated from the supplied PhonePe Pulse CSVs. Transaction amounts are reported as source amount units because the supplied files do not include a currency metadata field. Registered-user and brand-user counts retain their distinct source meanings.

## Source reconciliation

The analysis exports were checked against the original root CSV row counts and measure sums before insights were calculated.

| Original source | Rows | Period coverage | Validation | Measures checked |
|---|---:|---|---|---|
| `aggregated_transaction.csv` | 3,594 | 2018: Q1,2,3,4; 2019: Q1,2,3,4; 2020: Q1,2,3,4; 2021: Q1,2,3,4; 2022: Q1,2,3,4 | pass | trans_counts total matched; amount total matched |
| `map_transaction.csv` | 14,636 | 2018: Q1,2,3,4; 2019: Q1,2,3,4; 2020: Q1,2,3,4; 2021: Q1,2,3,4; 2022: Q1,2,3,4 | pass | trans_counts total matched; amount total matched |
| `map_user.csv` | 14,640 | 2018: Q1,2,3,4; 2019: Q1,2,3,4; 2020: Q1,2,3,4; 2021: Q1,2,3,4; 2022: Q1,2,3,4 | pass | registered_user_counts total matched |
| `aggregated_user.csv` | 6,732 | 2018: Q1,2,3,4; 2019: Q1,2,3,4; 2020: Q1,2,3,4; 2021: Q1,2,3,4; 2022: Q1 | pass | user_counts total matched |

## Insights

### 1. Transaction volume expanded sharply

- **Period:** 2018–2022
- **Finding:** Annual transactions rose from 1,080,202,410 to 39,301,293,734 (3538.3% total growth).
- **Calculation:** (transactions in 2022 / transactions in 2018 - 1) × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 2. Transaction value increased over the full period

- **Period:** 2018–2022
- **Finding:** Annual source amount rose from 1,623,045,396,413.90 source amount units to 64,266,332,910,905.33 source amount units (3859.6% total growth).
- **Calculation:** (amount in 2022 / amount in 2018 - 1) × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 3. Transaction count CAGR

- **Period:** 2018–2022
- **Finding:** Annual transaction count compound growth was 145.6% per year over 4 year intervals.
- **Calculation:** ((transactions 2022 / transactions 2018) ^ (1/4) - 1) × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 4. Transaction value CAGR

- **Period:** 2018–2022
- **Finding:** Annual transaction amount compound growth was 150.8% per year over 4 year intervals.
- **Calculation:** ((amount 2022 / amount 2018) ^ (1/4) - 1) × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 5. Quarter with the highest average transaction volume

- **Period:** Average across 2018–2022
- **Finding:** Q4 averaged 4,680,753,072 transactions across the observed years; Q4 accounted for 32.6% of five-year transaction volume.
- **Calculation:** For each quarter, sum transactions across years / number of observed years; select the highest quarter
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 6. Leading transaction category by count

- **Period:** 2022
- **Finding:** Merchant payments led with 20,697,814,959 transactions (52.7% of category-level total).
- **Calculation:** Category transaction count / all category transaction counts in 2022 × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 7. Fastest-growing transaction category by count

- **Period:** 2018–2022
- **Finding:** Merchant payments grew fastest among categories with a nonzero 2018 baseline (18272.4% total growth).
- **Calculation:** For each category, (count 2022 / count 2018 - 1) × 100; maximum
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 8. State leading transaction count

- **Period:** 2022
- **Finding:** Maharashtra led state totals with 5,752,204,240 transactions (14.6% of the national state sum).
- **Calculation:** Sum transaction_count by state across categories/quarters in 2022; divide state maximum by national sum
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 9. State leading transaction value

- **Period:** 2022
- **Finding:** Telangana led state totals with 9,306,631,143,014.27 source amount units (14.5% of national state amount).
- **Calculation:** Sum amount by state across categories/quarters in 2022; divide state maximum by national sum
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 10. Top 10 states account for a large share of activity

- **Period:** 2022
- **Finding:** The ten highest-volume states accounted for 80.3% of state-level transaction counts.
- **Calculation:** Sum counts for 10 states ranked highest by transaction_count / national state sum × 100
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

### 11. Largest district transaction contributor in latest Q4

- **Period:** 2022 Q4
- **Finding:** Hyderabad District, Telangana, recorded 1,133,829,812 transactions (9.42% of district-level Q4 total).
- **Calculation:** Rank map_transaction district rows by transaction_count for latest year Q4; divide leader by sum of district rows
- **Source:** `map_transaction.csv → map_transactions`

### 12. Registered-user footprint grew between Q4 endpoints

- **Period:** Q4 2018–Q4 2022
- **Finding:** Summed district registered-user counts increased from 102,261,621 to 433,946,553 (324.3%).
- **Calculation:** (sum registered_user_counts in Q4 2022 / sum in Q4 2018 - 1) × 100
- **Source:** `map_user.csv → map_users`

### 13. State with the largest Q4 registered-user count

- **Period:** 2022 Q4
- **Finding:** Maharashtra had 55,954,028 summed district registrations (12.9% of the state sum).
- **Calculation:** Sum registered_user_counts by state for Q4 2022; rank states and calculate leader share
- **Source:** `map_user.csv → map_users`

### 14. Leading device brand by reported brand-associated count

- **Period:** 2022 Q1
- **Finding:** Xiaomi led the sum of state-reported brand user counts with 88,426,667 (23.7% of those counts). This is not a deduplicated registered-user total.
- **Calculation:** Sum user_counts by brand for Q1 2022; divide leading brand total by all brand-associated counts
- **Source:** `aggregated_user.csv → aggregated_users`

### 15. Merchant payments category share

- **Period:** 2022
- **Finding:** Merchant payments represented 52.7% of transaction counts and 18.6% of transaction amount in 2022; these are category totals, not merchant-level metrics.
- **Calculation:** Merchant payments category total / all category totals × 100, separately for count and amount
- **Source:** `aggregated_transaction.csv → aggregated_transactions`

## Interpretation limits

- State and district transaction facts are separate views of the same transaction universe; their sums must not be added together.
- District labels are source-specific and were not reconciled across map and top files.
- Registered-user counts are summed at Q4 endpoints to avoid adding the same stock across quarters.
- Brand-associated counts are not deduplicated people and should not be labeled total registered users.
- No merchant entity, app-open, or engagement insights can be calculated from the supplied fields.
