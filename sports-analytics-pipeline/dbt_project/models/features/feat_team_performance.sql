-- Feature engineering for team performance metrics
-- Rolling averages, win streaks, and momentum indicators

{{ config(
    materialized='table',
    schema='features'
) }}

with games as (
    select * from {{ ref('dim_games') }}
),

game_stats as (
    select * from {{ ref('stg_game_stats') }}
),

-- Combine games with stats
team_games as (
    select
        g.game_id,
        g.game_date,
        g.target_team,
        g.is_home_game,
        g.opponent_team,
        g.season,
        gs.team_id,

        -- Game outcome
        case when gs.game_outcome = 'win' then 1 else 0 end as is_win,
        gs.game_outcome,
        gs.game_competitiveness,

        -- Performance metrics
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
        gs.offensive_efficiency,

        -- Row number for window functions
        row_number() over (partition by gs.team_id order by g.game_date) as game_number

    from games g
    left join game_stats gs on g.game_id = gs.game_id
    where g.target_team != 'other'  -- Only Celtics and Spurs
),

-- Calculate rolling statistics
rolling_stats as (
    select
        *,

        -- Last 5 games rolling averages
        avg(points_scored) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(5,1) as points_scored_l5,

        avg(points_allowed) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(5,1) as points_allowed_l5,

        avg(point_differential) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(5,1) as point_diff_l5,

        avg(fg_percentage) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(5,3) as fg_pct_l5,

        avg(offensive_efficiency) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(6,2) as off_efficiency_l5,

        -- Last 10 games rolling averages
        avg(points_scored) over (
            partition by team_id
            order by game_date
            rows between 9 preceding and current row
        )::decimal(5,1) as points_scored_l10,

        avg(point_differential) over (
            partition by team_id
            order by game_date
            rows between 9 preceding and current row
        )::decimal(5,1) as point_diff_l10,

        -- Win percentage last 5 and 10 games
        avg(is_win) over (
            partition by team_id
            order by game_date
            rows between 4 preceding and current row
        )::decimal(4,3) as win_pct_l5,

        avg(is_win) over (
            partition by team_id
            order by game_date
            rows between 9 preceding and current row
        )::decimal(4,3) as win_pct_l10,

        -- Season-to-date averages
        avg(points_scored) over (
            partition by team_id, season
            order by game_date
            rows between unbounded preceding and current row
        )::decimal(5,1) as points_scored_season,

        avg(point_differential) over (
            partition by team_id, season
            order by game_date
            rows between unbounded preceding and current row
        )::decimal(5,1) as point_diff_season,

        avg(is_win) over (
            partition by team_id, season
            order by game_date
            rows between unbounded preceding and current row
        )::decimal(4,3) as win_pct_season

    from team_games
),

-- Calculate streaks and trends
with_streaks as (
    select
        *,

        -- Current win/loss streak
        sum(case when game_outcome = 'win' then 1 else -1 end) over (
            partition by team_id,
                        sum(case when game_outcome = 'loss' then 1 else 0 end) over (
                            partition by team_id order by game_date
                        )
            order by game_date
        ) as current_win_streak,

        -- Games above/below season average
        case
            when points_scored > points_scored_season then 1 else 0
        end as above_avg_scoring,

        -- Momentum indicators
        case
            when win_pct_l5 > win_pct_l10 then 1 else 0
        end as positive_momentum,

        case
            when point_diff_l5 > point_diff_l10 then 1 else 0
        end as improving_performance

    from rolling_stats
),

-- Final feature engineering
final_features as (
    select
        game_id,
        game_date,
        target_team,
        team_id,
        is_home_game,
        opponent_team,
        season,
        game_number,

        -- Current game stats
        is_win,
        game_outcome,
        game_competitiveness,
        points_scored,
        points_allowed,
        point_differential,
        fg_percentage,
        three_point_percentage,
        offensive_efficiency,

        -- Rolling averages (last 5)
        points_scored_l5,
        points_allowed_l5,
        point_diff_l5,
        fg_pct_l5,
        off_efficiency_l5,
        win_pct_l5,

        -- Rolling averages (last 10)
        points_scored_l10,
        point_diff_l10,
        win_pct_l10,

        -- Season stats
        points_scored_season,
        point_diff_season,
        win_pct_season,

        -- Streaks and momentum
        current_win_streak,
        above_avg_scoring,
        positive_momentum,
        improving_performance,

        -- Performance tier
        case
            when win_pct_l10 >= 0.7 then 'hot'
            when win_pct_l10 >= 0.5 then 'good'
            when win_pct_l10 >= 0.3 then 'mediocre'
            else 'cold'
        end as team_form_l10,

        -- Scoring efficiency category
        case
            when points_scored_l5 >= 115 then 'high_scoring'
            when points_scored_l5 >= 105 then 'average_scoring'
            else 'low_scoring'
        end as scoring_category_l5,

        -- Defensive rating
        case
            when points_allowed_l5 < 100 then 'elite_defense'
            when points_allowed_l5 < 110 then 'good_defense'
            else 'poor_defense'
        end as defensive_rating_l5,

        -- Win streak indicator
        case
            when current_win_streak >= 3 then 1 else 0
        end as on_win_streak,

        case
            when current_win_streak <= -3 then 1 else 0
        end as on_loss_streak,

        -- Performance consistency (how close current game is to averages)
        abs(points_scored - points_scored_l10)::decimal(5,1) as scoring_deviation,
        abs(point_differential - point_diff_l10)::decimal(5,1) as point_diff_deviation

    from with_streaks
)

select * from final_features
order by game_date desc, team_id
