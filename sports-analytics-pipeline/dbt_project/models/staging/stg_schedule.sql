{{
    config(
        materialized='view',
        tags=['staging', 'schedule', 'nba']
    )
}}

-- Staging model for NBA game schedule
-- Cleans and enriches NBA schedule data

with source_data as (
    select *
    from {{ source('raw', 'team_schedule') }}
),

cleaned as (
    select
        -- IDs
        id as schedule_id,
        game_id,
        source,

        -- Game details
        game_date::date as game_date,
        game_time::time as game_time,
        season,
        game_type,
        game_status,

        -- Teams
        home_team_id,
        away_team_id,
        home_team_name,
        away_team_name,

        -- Scores
        home_score::integer as home_score,
        away_score::integer as away_score,

        -- Venue
        venue_name,
        city,
        state,

        -- Broadcast
        broadcast_network,

        -- Metadata
        extracted_at::timestamp as extracted_at,

        -- Derived fields
        case
            when game_status = 'Final' then
                case
                    when home_score > away_score then home_team_name
                    when away_score > home_score then away_team_name
                    else 'TIE'
                end
            else null
        end as winning_team,

        abs(home_score - away_score) as score_differential,

        case
            when abs(home_score - away_score) <= 5 then 'close_game'
            when abs(home_score - away_score) <= 15 then 'competitive'
            else 'blowout'
        end as game_closeness,

        -- Check if Celtics or Spurs are playing
        case
            when home_team_id in ('{{ var("celtics_team_id") }}', '{{ var("spurs_team_id") }}')
              or away_team_id in ('{{ var("celtics_team_id") }}', '{{ var("spurs_team_id") }}')
            then true
            else false
        end as is_target_team,

        case
            when home_team_id = '{{ var("celtics_team_id") }}' or away_team_id = '{{ var("celtics_team_id") }}'
            then 'celtics'
            when home_team_id = '{{ var("spurs_team_id") }}' or away_team_id = '{{ var("spurs_team_id") }}'
            then 'spurs'
            else 'other'
        end as target_team

    from source_data
    where game_date is not null
),

deduplicated as (
    select *,
        row_number() over (
            partition by game_id
            order by extracted_at desc
        ) as rn
    from cleaned
)

select *
from deduplicated
where rn = 1
