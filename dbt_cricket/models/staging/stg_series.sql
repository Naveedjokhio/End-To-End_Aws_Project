select
    series_id,
    series_name,
    try_cast(start_date as date) as start_date,
    try_cast(end_date as date) as end_date,
    odi_count,
    t20_count,
    test_count,
    squads_count,
    matches_count,
    processed_at
from {{ source('cricket_processed', 'series') }}