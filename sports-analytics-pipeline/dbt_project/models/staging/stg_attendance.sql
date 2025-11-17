{{
    config(
        materialized='view',
        tags=['staging', 'attendance']
    )
}}

-- Staging model for game attendance data
-- Cleans attendance data from ESPN and Basketball-Reference

with source_data as (
    select *
    from {{ source('raw', 'game_attendance') }}
),

cleaned as (
    select
        -- IDs
        id as attendance_id,
        source,
        game_id,

        -- Team details
        team_name,
        opponent_name,

        -- Game details
        game_date::date as game_date,
        season,
        is_home_game::boolean as is_home_game,

        -- Attendance metrics
        attendance::integer as attendance,
        capacity::integer as capacity,

        -- Venue
        venue_name,

        -- Metadata
        extracted_at::timestamp as extracted_at,

        -- Derived metrics
        case
            when capacity > 0 then
                (attendance::decimal / capacity::decimal * 100)::decimal(5,2)
            else null
        end as capacity_pct,

        case
            when capacity > 0 and attendance::decimal / capacity::decimal >= 0.95 then 'sold_out'
            when capacity > 0 and attendance::decimal / capacity::decimal >= 0.80 then 'high'
            when capacity > 0 and attendance::decimal / capacity::decimal >= 0.60 then 'moderate'
            else 'low'
        end as attendance_category,

        -- Extract day of week
        to_char(game_date, 'Day') as day_of_week,
        extract(dow from game_date) as day_of_week_num,

        -- Is weekend?
        case
            when extract(dow from game_date) in (0, 6) then true
            else false
        end as is_weekend

    from source_data
    where game_date is not null
      and attendance is not null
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
