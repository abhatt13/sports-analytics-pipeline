-- Staging model for NBA game statistics
-- Aggregates box score data with team performance metrics

with source_data as (
    select * from {{ source('raw', 'game_stats') }}
),

cleaned as (
    select
        -- Identifiers
        id as game_stat_id,
        game_id,
        team_id,

        -- Game context
        game_date::date as game_date,
        season,
        is_home_game::boolean as is_home_game,
        opponent_team_id,

        -- Scoring
        points_scored::integer as points_scored,
        points_allowed::integer as points_allowed,
        (points_scored - points_allowed)::integer as point_differential,

        -- Shooting percentages
        field_goal_pct::decimal(5,3) as fg_percentage,
        three_point_pct::decimal(5,3) as three_point_percentage,
        free_throw_pct::decimal(5,3) as ft_percentage,

        -- Rebounds
        offensive_rebounds::integer as offensive_rebounds,
        defensive_rebounds::integer as defensive_rebounds,
        total_rebounds::integer as total_rebounds,

        -- Team stats
        assists::integer as assists,
        steals::integer as steals,
        blocks::integer as blocks,
        turnovers::integer as turnovers,
        personal_fouls::integer as personal_fouls,

        -- Game outcome
        case
            when points_scored > points_allowed then 'win'
            when points_scored < points_allowed then 'loss'
            else 'tie'
        end as game_outcome,

        -- Performance indicators
        case
            when abs(points_scored - points_allowed) <= 5 then 'close_game'
            when abs(points_scored - points_allowed) <= 15 then 'competitive'
            else 'blowout'
        end as game_competitiveness,

        -- Offensive efficiency (points per 100 possessions)
        case
            when (field_goal_attempts + 0.44 * free_throw_attempts - offensive_rebounds + turnovers) > 0
            then (points_scored * 100.0) /
                 (field_goal_attempts + 0.44 * free_throw_attempts - offensive_rebounds + turnovers)
            else null
        end::decimal(6,2) as offensive_efficiency,

        -- Raw counting stats for efficiency calc
        field_goal_attempts::integer as fga,
        free_throw_attempts::integer as fta,

        -- Metadata
        created_at::timestamp as created_at

    from source_data
    where game_id is not null
      and points_scored is not null
)

select * from cleaned
