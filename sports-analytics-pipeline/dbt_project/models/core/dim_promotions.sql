-- Dimension table for promotions
-- Promotion details with effectiveness metrics

{{ config(
    materialized='table',
    schema='core'
) }}

with promotions as (
    select * from {{ ref('stg_promotions') }}
),

schedule as (
    select * from {{ ref('stg_schedule') }}
),

attendance as (
    select * from {{ ref('stg_attendance') }}
),

-- Join promotions with game details
promotion_games as (
    select
        p.promotion_id,
        p.game_id,
        p.team_id,

        -- Promotion details
        p.promotion_name,
        p.promotion_type,
        p.description,
        p.promotion_category,

        -- Date range
        p.promotion_start_date,
        p.promotion_end_date,
        p.promotion_duration_days,
        p.is_active_promotion,

        -- Game context
        s.game_date,
        s.season,
        s.home_team_id,
        s.is_home_game,
        s.opponent_team,
        s.game_closeness,

        -- Attendance impact
        a.attendance,
        a.capacity,
        a.capacity_pct,
        a.sellout,

        -- Metadata
        p.created_at,
        p.updated_at

    from promotions p
    left join schedule s on p.game_id = s.game_id
    left join attendance a on p.game_id = a.game_id
),

-- Calculate promotion effectiveness
promotion_stats as (
    select
        promotion_id,

        -- Count games with this promotion
        count(distinct game_id) as games_count,

        -- Average attendance for games with this promotion
        avg(attendance)::integer as avg_attendance,
        avg(capacity_pct)::decimal(5,2) as avg_capacity_pct,
        count(case when sellout then 1 end) as sellout_count,
        (count(case when sellout then 1 end)::decimal / nullif(count(*), 0))::decimal(4,3) as sellout_rate

    from promotion_games
    group by promotion_id
),

-- Final dimension
final as (
    select
        pg.promotion_id,
        pg.promotion_name,
        pg.promotion_type,
        pg.description,
        pg.promotion_category,

        -- Date range
        pg.promotion_start_date,
        pg.promotion_end_date,
        pg.promotion_duration_days,
        pg.is_active_promotion,

        -- Team
        pg.team_id,

        -- Effectiveness metrics
        ps.games_count,
        ps.avg_attendance,
        ps.avg_capacity_pct,
        ps.sellout_count,
        ps.sellout_rate,

        -- Categorizations
        case
            when pg.promotion_duration_days = 1 then 'single_game'
            when pg.promotion_duration_days <= 7 then 'week_long'
            when pg.promotion_duration_days <= 30 then 'month_long'
            else 'season_long'
        end as promotion_duration_category,

        case
            when ps.avg_capacity_pct >= 95 then 'highly_effective'
            when ps.avg_capacity_pct >= 85 then 'effective'
            when ps.avg_capacity_pct >= 75 then 'moderately_effective'
            else 'low_impact'
        end as effectiveness_rating,

        case
            when ps.sellout_rate >= 0.5 then 'high_sellout_driver'
            when ps.sellout_rate >= 0.25 then 'moderate_sellout_driver'
            else 'low_sellout_driver'
        end as sellout_impact,

        -- Is giveaway
        case
            when pg.promotion_category = 'giveaway' then true
            else false
        end as is_giveaway,

        -- Is pricing promotion
        case
            when pg.promotion_category = 'pricing' then true
            else false
        end as is_pricing_promotion,

        -- Metadata
        pg.created_at,
        pg.updated_at

    from promotion_games pg
    left join promotion_stats ps on pg.promotion_id = ps.promotion_id
)

select
    promotion_id,
    promotion_name,
    promotion_type,
    description,
    promotion_category,
    promotion_start_date,
    promotion_end_date,
    promotion_duration_days,
    is_active_promotion,
    team_id,
    games_count,
    avg_attendance,
    avg_capacity_pct,
    sellout_count,
    sellout_rate,
    promotion_duration_category,
    effectiveness_rating,
    sellout_impact,
    is_giveaway,
    is_pricing_promotion,
    created_at,
    updated_at
from final
-- Deduplicate by promotion_id (take first row)
qualify row_number() over (partition by promotion_id order by created_at) = 1
order by promotion_start_date desc
