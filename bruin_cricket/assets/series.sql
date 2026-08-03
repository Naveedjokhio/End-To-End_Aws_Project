/* @bruin
name: cricket_processed_db.series
type: athena.sql
connection: cricket_athena

columns:
  - name: series_id
    type: varchar
    checks:
      - name: not_null
      - name: unique
  - name: series_name
    type: varchar
    checks:
      - name: not_null
@bruin */

SELECT * FROM cricket_processed_db.series