select
    m.match_id,
    m.match_name,
    m.match_type,
    m.status,
    m.venue,
    m.match_date,
    m.teams,
    m.match_started,
    m.match_ended,
    s.series_name,
    s.start_date as series_start_date,
    s.end_date as series_end_date
from {{ ref('stg_matches') }} m
left join {{ ref('stg_series') }} s
    on m.series_id = s.series_id