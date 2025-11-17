-- Dimension table for NBA teams
-- Team information and season-level aggregated statistics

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

-- All unique teams from schedule
all_teams as (
    select distinct home_team_id as team_id, home_team_name as team_name
    from schedule
    union
    select distinct away_team_id as team_id, away_team_name as team_name
    from schedule
),

-- Target teams (Celtics and Spurs)
target_teams as (
    select
        team_id,
        team_name,
        case
            when team_id = '1610612738' then 'celtics'
            when team_id = '1610612759' then 'spurs'
            else null
        end as target_team_key,
        case
            when team_id = '1610612738' then 'Boston'
            when team_id = '1610612759' then 'San Antonio'
            else null
        end as city,
        case
            when team_id = '1610612738' then 'TD Garden'
            when team_id = '1610612759' then 'AT&T Center'
            else null
        end as home_venue
    from all_teams
    where team_id in ('1610612738', '1610612759')
),

-- Season statistics for target teams
team_season_stats as (
    select
        gs.team_id,
        gs.season,

        -- Games played
        count(*) as games_played,
        count(case when gs.is_home_game then 1 end) as home_games,
        count(case when not gs.is_home_game then 1 end) as away_games,

        -- Record
        count(case when gs.game_outcome = 'win' then 1 end) as wins,
        count(case when gs.game_outcome = 'loss' then 1 end) as losses,
        (count(case when gs.game_outcome = 'win' then 1 end)::decimal / nullif(count(*), 0))::decimal(4,3) as win_pct,

        -- Home/Away records
        count(case when gs.is_home_game and gs.game_outcome = 'win' then 1 end) as home_wins,
        count(case when gs.is_home_game and gs.game_outcome = 'loss' then 1 end) as home_losses,
        count(case when not gs.is_home_game and gs.game_outcome = 'win' then 1 end) as away_wins,
        count(case when not gs.is_home_game and gs.game_outcome = 'loss' then 1 end) as away_losses,

        -- Scoring
        avg(gs.points_scored)::decimal(5,1) as avg_points_scored,
        avg(gs.points_allowed)::decimal(5,1) as avg_points_allowed,
        avg(gs.point_differential)::decimal(5,1) as avg_point_differential,

        -- Shooting
        avg(gs.fg_percentage)::decimal(5,3) as avg_fg_pct,
        avg(gs.three_point_percentage)::decimal(5,3) as avg_three_pt_pct,
        avg(gs.ft_percentage)::decimal(5,3) as avg_ft_pct,

        -- Team stats
        avg(gs.total_rebounds)::decimal(5,1) as avg_rebounds,
        avg(gs.assists)::decimal(5,1) as avg_assists,
        avg(gs.steals)::decimal(5,1) as avg_steals,
        avg(gs.blocks)::decimal(5,1) as avg_blocks,
        avg(gs.turnovers)::decimal(5,1) as avg_turnovers,

        -- Efficiency
        avg(gs.offensive_efficiency)::decimal(6,2) as avg_offensive_efficiency,

        -- Close games
        count(case when gs.game_competitiveness = 'close_game' then 1 end) as close_games,
        count(case when gs.game_competitiveness = 'close_game' and gs.game_outcome = 'win' then 1 end) as close_game_wins

    from game_stats gs
    where gs.team_id in ('1610612738', '1610612759')
    group by gs.team_id, gs.season
),

-- Combine team info with stats
final as (
    select
        t.team_id,
        t.team_name,
        t.target_team_key,
        t.city,
        t.home_venue,

        -- Season stats
        s.season,
        s.games_played,
        s.home_games,
        s.away_games,

        -- Records
        s.wins,
        s.losses,
        s.win_pct,
        s.home_wins,
        s.home_losses,
        s.away_wins,
        s.away_losses,

        -- Scoring
        s.avg_points_scored,
        s.avg_points_allowed,
        s.avg_point_differential,

        -- Shooting
        s.avg_fg_pct,
        s.avg_three_pt_pct,
        s.avg_ft_pct,

        -- Team stats
        s.avg_rebounds,
        s.avg_assists,
        s.avg_steals,
        s.avg_blocks,
        s.avg_turnovers,
        s.avg_offensive_efficiency,

        -- Close games
        s.close_games,
        s.close_game_wins,
        case
            when s.close_games > 0
            then (s.close_game_wins::decimal / s.close_games)::decimal(4,3)
            else null
        end as close_game_win_pct,

        -- Derived fields
        (s.home_wins::decimal / nullif(s.home_games, 0))::decimal(4,3) as home_win_pct,
        (s.away_wins::decimal / nullif(s.away_games, 0))::decimal(4,3) as away_win_pct,

        -- Team strength indicators
        case
            when s.win_pct >= 0.600 then 'elite'
            when s.win_pct >= 0.500 then 'playoff_contender'
            when s.win_pct >= 0.400 then 'middle_pack'
            else 'rebuilding'
        end as team_strength,

        -- Home court advantage
        case
            when (s.home_wins::decimal / nullif(s.home_games, 0)) >
                 (s.away_wins::decimal / nullif(s.away_games, 0)) + 0.1
            then 'strong_home_advantage'
            when (s.home_wins::decimal / nullif(s.home_games, 0)) >
                 (s.away_wins::decimal / nullif(s.away_games, 0))
            then 'moderate_home_advantage'
            else 'weak_home_advantage'
        end as home_court_advantage,

        -- Offensive style
        case
            when s.avg_points_scored >= 115 then 'high_scoring'
            when s.avg_points_scored >= 105 then 'balanced'
            else 'defensive_focused'
        end as offensive_style

    from target_teams t
    left join team_season_stats s on t.team_id = s.team_id
)

select * from final
order by season desc, win_pct desc
