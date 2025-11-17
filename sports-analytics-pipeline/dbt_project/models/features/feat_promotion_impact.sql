-- Feature engineering for promotion effectiveness analysis
-- Measures promotion impact on attendance, revenue, and pricing

{{ config(
    materialized='table',
    schema='features'
) }}

with promotions as (
    select * from {{ ref('dim_promotions') }}
),

games as (
    select * from {{ ref('dim_games') }}
),

attendance as (
    select * from {{ ref('fact_game_attendance') }}
),

tickets as (
    select * from {{ ref('fact_ticket_sales') }}
),

-- Get games with and without promotions
game_promotions as (
    select
        g.game_id,
        g.game_date,
        g.target_team,
        g.is_home_game,
        g.opponent_team,
        g.is_weekend,
        g.season_part,
        g.is_prime_time,

        -- Promotion details
        p.promotion_id,
        p.promotion_name,
        p.promotion_type,
        p.promotion_category,
        p.is_giveaway,
        p.is_pricing_promotion,
        p.effectiveness_rating,

        -- Attendance
        a.attendance,
        a.capacity_pct,
        a.sellout,

        -- Has promotion flag
        case when p.promotion_id is not null then 1 else 0 end as has_promotion

    from games g
    left join promotions p on g.game_id = p.games_count  -- Note: join logic may need adjustment based on actual schema
    left join attendance a on g.game_id = a.game_id
    where g.target_team != 'other'
),

-- Aggregate ticket sales by promotion
promotion_ticket_sales as (
    select
        t.game_id,
        t.has_active_promotion,

        -- Ticket metrics
        count(*) as total_tickets_sold,
        avg(t.price_per_ticket)::decimal(10,2) as avg_ticket_price,
        sum(t.total_price)::decimal(12,2) as total_revenue,
        avg(t.quantity)::decimal(6,2) as avg_tickets_per_sale,

        -- Price tier distribution
        count(case when t.price_tier = 'luxury' then 1 end) as luxury_tickets,
        count(case when t.price_tier = 'premium' then 1 end) as premium_tickets,
        count(case when t.price_tier = 'mid_tier' then 1 end) as mid_tier_tickets,
        count(case when t.price_tier = 'budget' then 1 end) as budget_tickets,

        -- Purchase timing
        avg(t.days_until_game)::decimal(6,1) as avg_days_advance,
        count(case when t.purchase_timing = 'last_minute' then 1 end) as last_minute_purchases

    from tickets t
    group by t.game_id, t.has_active_promotion
),

-- Calculate baseline (average without promotion)
baseline_metrics as (
    select
        gp.target_team,
        gp.season_part,

        -- Baseline attendance (games without promotions)
        avg(case when gp.has_promotion = 0 then gp.attendance end)::integer as baseline_attendance,
        avg(case when gp.has_promotion = 0 then gp.capacity_pct end)::decimal(5,2) as baseline_capacity_pct,

        -- Baseline ticket sales
        avg(case when pts.has_active_promotion = false then pts.total_tickets_sold end)::decimal(8,2) as baseline_tickets_sold,
        avg(case when pts.has_active_promotion = false then pts.avg_ticket_price end)::decimal(10,2) as baseline_ticket_price,
        avg(case when pts.has_active_promotion = false then pts.total_revenue end)::decimal(12,2) as baseline_revenue

    from game_promotions gp
    left join promotion_ticket_sales pts on gp.game_id = pts.game_id
    group by gp.target_team, gp.season_part
),

-- Join promotions with baselines and calculate lift
promotion_features as (
    select
        gp.game_id,
        gp.game_date,
        gp.target_team,
        gp.is_home_game,
        gp.opponent_team,
        gp.is_weekend,
        gp.season_part,
        gp.is_prime_time,

        -- Promotion details
        gp.promotion_id,
        gp.promotion_name,
        gp.promotion_type,
        gp.promotion_category,
        gp.is_giveaway,
        gp.is_pricing_promotion,
        gp.effectiveness_rating,
        gp.has_promotion,

        -- Actual metrics
        gp.attendance,
        gp.capacity_pct,
        gp.sellout,
        pts.total_tickets_sold,
        pts.avg_ticket_price,
        pts.total_revenue,

        -- Baseline metrics
        bm.baseline_attendance,
        bm.baseline_capacity_pct,
        bm.baseline_tickets_sold,
        bm.baseline_ticket_price,
        bm.baseline_revenue,

        -- Calculate lift (impact of promotion)
        case
            when gp.has_promotion = 1 and bm.baseline_attendance > 0
            then ((gp.attendance - bm.baseline_attendance)::decimal / bm.baseline_attendance * 100)::decimal(6,2)
            else 0
        end as attendance_lift_pct,

        case
            when gp.has_promotion = 1 and bm.baseline_capacity_pct > 0
            then (gp.capacity_pct - bm.baseline_capacity_pct)::decimal(6,2)
            else 0
        end as capacity_lift_pct,

        case
            when pts.has_active_promotion = true and bm.baseline_tickets_sold > 0
            then ((pts.total_tickets_sold - bm.baseline_tickets_sold) / bm.baseline_tickets_sold * 100)::decimal(6,2)
            else 0
        end as ticket_sales_lift_pct,

        case
            when pts.has_active_promotion = true and bm.baseline_revenue > 0
            then ((pts.total_revenue - bm.baseline_revenue) / bm.baseline_revenue * 100)::decimal(6,2)
            else 0
        end as revenue_lift_pct,

        case
            when pts.has_active_promotion = true and bm.baseline_ticket_price > 0
            then ((pts.avg_ticket_price - bm.baseline_ticket_price) / bm.baseline_ticket_price * 100)::decimal(6,2)
            else 0
        end as price_change_pct,

        -- Ticket mix
        pts.luxury_tickets,
        pts.premium_tickets,
        pts.mid_tier_tickets,
        pts.budget_tickets,
        pts.avg_days_advance,
        pts.last_minute_purchases

    from game_promotions gp
    left join promotion_ticket_sales pts on gp.game_id = pts.game_id
    left join baseline_metrics bm on gp.target_team = bm.target_team and gp.season_part = bm.season_part
),

-- Final features with categorization
final as (
    select
        *,

        -- Promotion effectiveness indicators
        case
            when attendance_lift_pct >= 10 then 1 else 0
        end as high_attendance_lift,

        case
            when ticket_sales_lift_pct >= 15 then 1 else 0
        end as high_sales_lift,

        case
            when revenue_lift_pct >= 15 then 1 else 0
        end as high_revenue_lift,

        -- Promotion success score (0-100)
        (
            case when attendance_lift_pct > 0 then least(attendance_lift_pct, 25) else 0 end +
            case when ticket_sales_lift_pct > 0 then least(ticket_sales_lift_pct, 25) else 0 end +
            case when revenue_lift_pct > 0 then least(revenue_lift_pct, 25) else 0 end +
            case when sellout = true then 25 else 0 end
        )::decimal(5,1) as promotion_success_score,

        -- Promotion type indicators (one-hot)
        case when promotion_category = 'giveaway' then 1 else 0 end as promo_giveaway,
        case when promotion_category = 'theme_night' then 1 else 0 end as promo_theme_night,
        case when promotion_category = 'pricing' then 1 else 0 end as promo_pricing,
        case when promotion_category = 'entertainment' then 1 else 0 end as promo_entertainment,

        -- Impact category
        case
            when attendance_lift_pct >= 15 or revenue_lift_pct >= 20 then 'high_impact'
            when attendance_lift_pct >= 5 or revenue_lift_pct >= 10 then 'moderate_impact'
            when attendance_lift_pct > 0 or revenue_lift_pct > 0 then 'low_impact'
            when has_promotion = 0 then 'no_promotion'
            else 'negative_impact'
        end as promotion_impact_category,

        -- Sellout driver
        case
            when has_promotion = 1 and sellout = true then 1 else 0
        end as promotion_drove_sellout

    from promotion_features
)

select * from final
order by game_date desc
