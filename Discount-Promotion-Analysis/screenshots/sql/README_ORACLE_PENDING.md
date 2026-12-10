# SQL Execution & Screenshot Status

## Status: Oracle Database Execution PENDING (SQLite Pre-Validation Executed)

Oracle Database / SQL*Plus / SQL Developer was **not detected** as an active running instance on this machine during automated execution. Therefore:
- **Live Oracle SQL execution (`01_ddl_star_schema.sql`, `02_etl_clean_and_load.sql`, `03_conditional_aggregation_queries.sql`, `04_powerbi_views.sql`, `05_evaluator_validation_queries.sql`)** is marked **PENDING** until you run the scripts on your local Oracle 19c/21c/23ai Free instance (`localhost:1521/FREEPDB1`) in Oracle SQL Developer.
- **No Oracle screenshots were fabricated.**
- As a local pre-validation check, `python/03_verify_reconciliation.py` and `python/05_project_testing.py` execute the SQL conditional aggregation, calendar-spine zero-sales detection, and IQR outlier queries against an in-memory **SQLite** database loaded with the exact Star Schema CSVs, and verify `0.00` variance against Python (`screenshots/sql/01_sqlite_sql_precheck_output.png`).

## How to Capture Genuine Oracle SQL Screenshots
1. Connect to `localhost:1521/FREEPDB1` in **Oracle SQL Developer**.
2. Run `sql/01_ddl_star_schema.sql` -> capture `02_oracle_tables_created.png`.
3. Run `sql/02_etl_clean_and_load.sql` (or SQL*Loader `sql/02_load_retail_sales.ctl`) -> capture `03_oracle_etl_load_counts.png`.
4. Run `sql/03_conditional_aggregation_queries.sql` and `sql/05_evaluator_validation_queries.sql` -> capture query results (`04_oracle_query_results.png`, `05_oracle_views_verified.png`).
