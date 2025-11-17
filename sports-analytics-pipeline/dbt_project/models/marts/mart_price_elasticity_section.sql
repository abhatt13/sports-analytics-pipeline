-- Mart for price elasticity analysis by section
-- Ready-to-use dataset for ML price elasticity model training

{{ config(
    materialized='table',
    schema='marts'
) }}

with price_features as (
    select * from {{ ref('feat_price_metrics') }}
),

weather_features as (
    select * from {{ ref('feat_weather_impact') }}
),

team_performance as (
    select * from {{ ref('feat_team_performance') }}
),

promotion_features as (
    select * from {{ ref('feat_promotion_impact') }}
),

-- Join all features for comprehensive price analysis
price_elasticity_mart as (
    select
        -- Identifiers
        pf.section,
        pf.game_id,
        pf.game_date,
        pf.target_team,

        -- Dependent variable (what we're predicting)
        pf.avg_price as ticket_price,
        pf.total_tickets_sold as quantity_sold,
        pf.total_revenue as revenue,

        -- PRICE FEATURES
        pf.section_tier,
        pf.section_location,
        pf.price_tier,
        pf.section_avg_price,
        pf.price_premium_ratio,
        pf.price_coefficient_variation,
        pf.listing_to_sale_ratio,
        pf.last_minute_ratio,
        pf.premium_ratio,
        pf.avg_days_advance,
        pf.is_luxury,
        pf.is_premium,
        pf.is_courtside,
        pf.is_club_level,

        -- GAME CHARACTERISTICS
        pf.is_home_game,
        pf.weekend_game,
        pf.prime_time_game,
        pf.competitive_game,
        pf.team_won,
        pf.game_closeness,

        -- TEAM PERFORMANCE FEATURES
        tp.win_pct_l5,
        tp.win_pct_l10,
        tp.win_pct_season,
        tp.points_scored_l5,
        tp.points_scored_l10,
        tp.point_diff_l5,
        tp.point_diff_l10,
        tp.off_efficiency_l5,
        tp.team_form_l10,
        tp.on_win_streak,
        tp.on_loss_streak,
        tp.positive_momentum,
        tp.improving_performance,

        -- WEATHER FEATURES
        wf.temperature_f,
        wf.freezing_temp,
        wf.cold_temp,
        wf.mild_temp,
        wf.warm_temp,
        wf.has_precipitation,
        wf.heavy_precipitation,
        wf.snowy_conditions,
        wf.rainy_conditions,
        wf.high_wind,
        wf.adverse_weather,
        wf.ideal_weather,
        wf.weather_severity_score,
        wf.weather_comfort_index,
        wf.weather_impact_category,

        -- PROMOTION FEATURES
        promo.has_promotion,
        promo.promotion_category,
        promo.is_giveaway,
        promo.is_pricing_promotion,
        promo.promo_giveaway,
        promo.promo_theme_night,
        promo.promo_pricing,
        promo.promo_entertainment,
        promo.promotion_impact_category,

        -- TEMPORAL FEATURES
        extract(month from pf.game_date) as game_month,
        extract(dow from pf.game_date) as game_day_of_week,
        case
            when extract(month from pf.game_date) in (10, 11, 12) then 'early_season'
            when extract(month from pf.game_date) in (1, 2) then 'mid_season'
            when extract(month from pf.game_date) in (3, 4) then 'late_season'
            else 'playoffs'
        end as season_part,

        -- DERIVED METRICS FOR ANALYSIS
        (pf.total_revenue / nullif(pf.total_tickets_sold, 0))::decimal(10,2) as revenue_per_ticket,
        (pf.avg_price / nullif(pf.section_avg_price, 0))::decimal(6,4) as price_to_section_avg_ratio,

        -- ELASTICITY INDICATORS
        -- These help identify price-sensitive scenarios
        case
            when pf.avg_days_advance <= 7 and pf.total_tickets_sold > pf.ticket_listings * 0.8 then 'high_demand'
            when pf.avg_days_advance <= 14 and pf.total_tickets_sold > pf.ticket_listings * 0.6 then 'moderate_demand'
            else 'low_demand'
        end as demand_level,

        case
            when pf.price_premium_ratio > 0.5 then 'premium_pricing'
            when pf.price_premium_ratio > 0.2 then 'elevated_pricing'
            when pf.price_premium_ratio < -0.2 then 'discount_pricing'
            else 'standard_pricing'
        end as pricing_strategy,

        -- QUALITY FLAGS (for model training)
        case
            when pf.total_tickets_sold >= 5 and pf.ticket_listings >= 3 then true
            else false
        end as sufficient_data_quality

    from price_features pf
    left join team_performance tp on pf.game_id = tp.game_id
    left join weather_features wf on pf.game_id = wf.game_id
    left join promotion_features promo on pf.game_id = promo.game_id
),

-- Add price elasticity calculations
with_elasticity as (
    select
        *,

        -- Price elasticity estimate (percentage change in quantity / percentage change in price)
        -- Calculated using average section price as baseline
        case
            when price_to_section_avg_ratio != 1 and section_avg_price > 0
            then (
                (quantity_sold - lag(quantity_sold) over (partition by section order by game_date)) /
                nullif(lag(quantity_sold) over (partition by section order by game_date), 0)
            ) / (
                (ticket_price - section_avg_price) / nullif(section_avg_price, 0)
            )
            else null
        end::decimal(8,4) as estimated_price_elasticity,

        -- Demand shift (quantity sold compared to section average)
        (quantity_sold - avg(quantity_sold) over (partition by section))::decimal(10,2) as demand_shift

    from price_elasticity_mart
)

select * from with_elasticity
where sufficient_data_quality = true  -- Filter for quality
order by game_date desc, section
