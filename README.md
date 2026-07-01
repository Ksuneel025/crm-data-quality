# Data Quality Framework for Public Sector CRM Data

**Role relevance:** Data Quality Officer (Band 5) | Data Analyst (Band 5/6)  
**Tools:** Python · SQL · Pandas · Great Expectations · SQLite  
**Dataset:** Synthetic CRM / service user data (GDPR-safe, no real personal data)

---

## Project Overview

This project builds a reusable **Data Quality Framework** designed for public sector CRM and case management systems. It implements automated data quality rules, generates exception reports, maintains a live Data Quality Issues Log, and produces a dashboard showing data quality KPIs over time.

This directly mirrors the work of a Data Quality Officer in organisations like NHS trusts, local councils, or arm's-length bodies such as Social Care Wales.

---

## Business Problem

Public sector organisations hold large volumes of service user data in CRM systems (e.g. Microsoft Dynamics, Salesforce, bespoke case management systems). Common problems include:

- Duplicate service user records
- Missing mandatory fields (e.g. NI number, date of birth, postcode)
- Invalid formats (postcodes, NHS numbers, email addresses)
- Stale data — records not updated within retention policy windows
- Referential integrity failures — linked records pointing to deleted entries

Without a systematic framework, these issues compound over time, affect reporting accuracy, and create compliance risks under GDPR and data retention policies.

---

## What This Project Does

1. **Generates** a realistic synthetic CRM dataset (no real personal data)
2. **Defines** a library of data quality rules (completeness, validity, consistency, uniqueness, timeliness)
3. **Runs** automated rule checks across the dataset
4. **Produces** exception reports — records that fail each rule
5. **Scores** each record with an overall Data Quality Score (0–100)
6. **Maintains** a Data Quality Issues Log with risk ratings and remediation suggestions
7. **Tracks** quality scores over time to show improvement trends
8. **Generates** a summary dashboard of DQ KPIs

---

## Project Structure

```
project2_data_quality_framework/
│
├── data/
│   ├── synthetic/              # Generated synthetic CRM data
│   ├── processed/              # Scored and flagged output data
│   └── reference/              # Reference lists (valid postcodes, org codes etc)
│
├── src/
│   ├── generate_data.py        # Creates realistic synthetic dataset
│   ├── dq_rules.py             # Library of data quality rule functions
│   ├── dq_runner.py            # Runs all rules, scores records, produces reports
│   ├── exception_report.py     # Generates exception reports per rule
│   └── dq_dashboard.py         # Produces summary KPI charts
│
├── sql/
│   ├── dq_schema.sql           # Tables for storing DQ results over time
│   ├── dq_summary_queries.sql  # Aggregate DQ KPI queries
│   └── retention_check.sql     # GDPR data retention rule checks
│
├── reports/
│   ├── data_quality_log.md     # Live issues log
│   ├── exception_reports/      # Per-rule exception CSVs
│   └── dq_scores_history.csv   # DQ score trend over time
│
├── requirements.txt
└── README.md
```

---

## Data Quality Rules Implemented

### Completeness Rules
| Rule ID | Field | Rule | Severity |
|---------|-------|------|----------|
| C001 | first_name | Must not be null or blank | High |
| C002 | last_name | Must not be null or blank | High |
| C003 | date_of_birth | Must not be null | High |
| C004 | postcode | Must not be null | Medium |
| C005 | email | Must not be null if contact_preference = email | High |
| C006 | phone | Must not be null if contact_preference = phone | High |

### Validity Rules
| Rule ID | Field | Rule | Severity |
|---------|-------|------|----------|
| V001 | postcode | Must match UK postcode regex | Medium |
| V002 | email | Must match valid email format | Medium |
| V003 | date_of_birth | Must be a valid date, not in future, not > 120 years ago | High |
| V004 | nhs_number | Must be 10 digits and pass Modulus 11 check | High |
| V005 | gender | Must be in allowed values list | Low |
| V006 | status | Must be in allowed values list | Medium |

### Uniqueness Rules
| Rule ID | Field | Rule | Severity |
|---------|-------|------|----------|
| U001 | record_id | Must be unique across all records | High |
| U002 | nhs_number | Must be unique (one record per NHS number) | High |
| U003 | email | Should be unique (flag duplicates for review) | Medium |

### Timeliness Rules
| Rule ID | Field | Rule | Severity |
|---------|-------|------|----------|
| T001 | last_updated | Must have been updated within 24 months | Medium |
| T002 | review_date | Must not be overdue by more than 6 months | High |
| T003 | created_date | Must not be in the future | High |

### Consistency Rules
| Rule ID | Description | Severity |
|---------|-------------|----------|
| K001 | If status = 'Active', last_updated must be within 12 months | Medium |
| K002 | date_of_birth must be before created_date | High |
| K003 | If age < 18, record must have a guardian_id | High |

---

## Setup & How to Run

```bash
git clone https://github.com/YOUR_USERNAME/dq-framework-public-sector.git
cd dq-framework-public-sector
pip install -r requirements.txt

# Step 1: Generate synthetic data
python src/generate_data.py

# Step 2: Run data quality checks
python src/dq_runner.py

# Step 3: Generate exception reports
python src/exception_report.py

# Step 4: Produce dashboard
python src/dq_dashboard.py
```

---

## Sample Output

After running, you will find:

- `data/processed/crm_scored.csv` — full dataset with DQ scores and flags per rule
- `reports/exception_reports/` — one CSV per rule showing failing records
- `reports/data_quality_log.md` — updated issues log with counts and risk ratings
- `reports/dq_summary_dashboard.png` — bar charts of pass/fail rates per rule category

---

## Skills Demonstrated

| Skill | Where demonstrated |
|---|---|
| Data quality rule design | `src/dq_rules.py` |
| Automated validation | `src/dq_runner.py` |
| Exception reporting | `src/exception_report.py` |
| GDPR retention rules | `sql/retention_check.sql` |
| Data quality scoring | `src/dq_runner.py` |
| KPI dashboarding | `src/dq_dashboard.py` |
| Issues log maintenance | `reports/data_quality_log.md` |
| SQL for DQ queries | `sql/` folder |

---

## Author

**Suneel Konakanchi** — Data Quality Officer / Data Engineer  
[LinkedIn](https://www.linkedin.com/in/suneel-konakanchi-6135671a1/) | suneelkonakanchi123@gmail.com
