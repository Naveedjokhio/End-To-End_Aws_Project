/* @bruin
name: matches
type: athena.sql
connection: cricket_athena

columns:
  - name: match_id
    type: varchar
    checks:
      - name: not_null
      - name: unique
  - name: match_name
    type: varchar
    checks:
      - name: not_null
  - name: match_date
    type: varchar
    checks:
      - name: not_null
@bruin */

SELECT * FROM cricket_processed_db.matches