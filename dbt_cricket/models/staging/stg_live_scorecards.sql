select
    match_id,
    match_name,
    status,
    venue,
    cast(match_date as date) as match_date,
    teams,
    toss_winner,
    toss_choice,
    match_started,
    match_ended,
    score,
    processed_at
from {{ source('cricket_processed', 'live_scorecards') }}