/* @bruin
name: cricket_processed_db.live_scorecards
type: athena.sql
connection: cricket_athena

columns:
  - name: match_id
    type: varchar
    checks:
      - name: not_null
  - name: match_name
    type: varchar
    checks:
      - name: not_null
  - name: status
    type: varchar
    checks:
      - name: not_null
@bruin */

SELECT * FROM cricket_processed_db.live_scorecards