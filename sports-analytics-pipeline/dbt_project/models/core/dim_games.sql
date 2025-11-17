-- Dimension table for games
-- Comprehensive game information including teams, dates, and outcomes

{{ config(
    materialized='table',
    schema='core'
) }}

with schedule as (
    select * from {{ ref('stg_schedule') }}
),

game_stats as (
    select * from {{ ref('stg_game_stats') }}
),

-- Combine schedule and stats
games as (
    select
        s.schedule_id,
        s.game_id,
        s.event_id,

        -- Date information
        s.game_date,
        extract(year from s.game_date) as game_year,
        extract(month from s.game_date) as game_month,
        extract(day from s.game_date) as game_day,
        extract(dow from s.game_date) as game_day_of_week,
        to_char(s.game_date, 'Day') as game_day_name,
        to_char(s.game_date, 'Month') as game_month_name,

        -- Time information
        s.game_time,
        extract(hour from s.game_time) as game_hour,
        case
            when extract(hour from s.game_time) < 12 then 'morning'
            when extract(hour from s.game_time) < 17 then 'afternoon'
            when extract(hour from s.game_time) < 20 then 'evening'
            else 'night'
        end as time_of_day,

        -- Season information
        s.season,
        s.season_type,

        -- Team information
        s.home_team_id,
        s.home_team_name,
        s.away_team_id,
        s.away_team_name,
        s.target_team,
        s.is_home_game,
        s.opponent_team,

        -- Game characteristics
        s.game_closeness,
        s.is_division_game,
        s.is_conference_game,

        -- Venue
        s.venue_name,
        s.venue_city,

        -- Game stats (if available)
        gs.points_scored,
        gs.points_allowed,
        gs.point_differential,
        gs.fg_percentage,
        gs.three_point_percentage,
        gs.ft_percentage,
        gs.total_rebounds,
        gs.assists,
        gs.steals,
        gs.blocks,
        gs.turnovers,
        gs.game_outcome,
        gs.game_competitiveness,
        gs.offensive_efficiency,

        -- Metadata
        s.created_at,
        s.updated_at

    from schedule s
    left join game_stats gs on s.game_id = gs.game_id
),

-- Add derived fields
final as (
    select
        *,

        -- Weekend game
        case
            when game_day_of_week in (0, 6) then true
            else false
        end as is_weekend,

        -- Holiday proximity (simplified - you can enhance this)
        case
            when game_month = 12 and game_day between 20 and 31 then 'holiday_season'
            when game_month = 11 and game_day between 20 and 30 then 'thanksgiving'
            when game_month = 2 and game_day between 12 and 16 then 'all_star_break'
            else 'regular'
        end as special_period,

        -- Season part
        case
            when game_month in (10, 11, 12) then 'early_season'
            when game_month in (1, 2) then 'mid_season'
            when game_month in (3, 4) then 'late_season'
            else 'playoffs'
        end as season_part,

        -- Prime time game
        case
            when game_day_of_week in (1, 2, 4) and game_hour >= 19 then true  -- Mon, Tue, Thu night
            when game_day_of_week in (0, 6) then true  -- Weekend games
            else false
        end as is_prime_time,

        -- Target team played
        case
            when target_team != 'other' then true
            else false
        end as is_target_team_game,

        -- Competitive game indicator
        case
            when game_competitiveness = 'close_game' then true
            else false
        end as is_close_game,

        -- Win indicator
        case
            when game_outcome = 'win' then true
            when game_outcome = 'loss' then false
            else null
        end as is_win

    from games
)

select * from final
