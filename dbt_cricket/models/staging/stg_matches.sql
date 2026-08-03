select
    match_id,
    match_name,
    match_type,
    status,
    venue,
    cast(match_date as date) as match_date,
    date_time_gmt,
    teams,
    series_id,
    match_started,
    match_ended,
    processed_at
from {{ source('cricket_processed', 'matches') }}