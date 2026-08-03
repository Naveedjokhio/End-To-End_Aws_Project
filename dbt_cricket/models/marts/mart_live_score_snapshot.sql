with ranked as (
    select
        *,
        row_number() over (
            partition by match_id
            order by processed_at desc
        ) as row_num
    from {{ ref('stg_live_scorecards') }}
)

select
    match_id,
    match_name,
    status,
    venue,
    match_date,
    teams,
    toss_winner,
    toss_choice,
    match_started,
    match_ended,
    score,
    processed_at as last_updated_at
from ranked
where row_num = 1