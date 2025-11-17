-- Feature engineering for price elasticity model
-- Aggregates pricing trends by section, game characteristics, and time

{{ config(
    materialized='table',
    schema='features'
) }}

with ticket_sales as (
    select * from {{ ref('fact_ticket_sales') }}
),

sections as (
    select * from {{ ref('dim_sections') }}
),

games as (
    select * from {{ ref('dim_games') }}
),

-- Aggregate pricing by section and game
section_game_pricing as (
    select
        t.section,
        t.game_id,
        g.game_date,
        g.target_team,
        g.is_home_game,
        g.opponent_team,
        g.is_weekend,
        g.season_part,
        g.is_prime_time,
        g.game_outcome,
        g.game_competitiveness,
        t.has_active_promotion,

        -- Price statistics
        count(*) as ticket_listings,
        avg(t.price_per_ticket)::decimal(10,2) as avg_price,
        min(t.price_per_ticket)::decimal(10,2) as min_price,
        max(t.price_per_ticket)::decimal(10,2) as max_price,
        percentile_cont(0.5) within group (order by t.price_per_ticket)::decimal(10,2) as median_price,
        stddev(t.price_per_ticket)::decimal(10,2) as price_std_dev,

        -- Quantity and revenue
        sum(t.quantity) as total_tickets_sold,
        sum(t.total_price)::decimal(12,2) as total_revenue,
        avg(t.quantity)::decimal(6,2) as avg_tickets_per_sale,

        -- Purchase timing
        avg(t.days_until_game)::decimal(6,1) as avg_days_advance,
        count(case when t.purchase_timing = 'last_minute' then 1 end) as last_minute_purchases,
        count(case when t.purchase_timing = 'short_term' then 1 end) as short_term_purchases,
        count(case when t.purchase_timing = 'medium_term' then 1 end) as medium_term_purchases,
        count(case when t.purchase_timing = 'long_term' then 1 end) as long_term_purchases,

        -- Premium indicators
        count(case when t.is_premium_seat then 1 end) as premium_seat_count,

        -- Section tier from dimension
        s.section_tier,
        s.section_location,
        s.avg_price as section_avg_price

    from ticket_sales t
    left join sections s on t.section = s.section
    left join games g on t.game_id = g.game_id
    group by
        t.section, t.game_id, g.game_date, g.target_team, g.is_home_game,
        g.opponent_team, g.is_weekend, g.season_part, g.is_prime_time,
        g.game_outcome, g.game_competitiveness, t.has_active_promotion,
        s.section_tier, s.section_location, s.avg_price
),

-- Calculate price elasticity features
price_features as (
    select
        *,

        -- Price variance
        (price_std_dev / nullif(avg_price, 0))::decimal(6,4) as price_coefficient_variation,

        -- Price vs section average (price premium)
        ((avg_price - section_avg_price) / nullif(section_avg_price, 0))::decimal(6,4) as price_premium_ratio,

        -- Listing intensity
        (ticket_listings::decimal / nullif(total_tickets_sold, 0))::decimal(6,2) as listing_to_sale_ratio,

        -- Last minute ratio
        (last_minute_purchases::decimal / nullif(ticket_listings, 0))::decimal(6,4) as last_minute_ratio,

        -- Premium seat ratio
        (premium_seat_count::decimal / nullif(ticket_listings, 0))::decimal(6,4) as premium_ratio,

        -- Revenue per listing
        (total_revenue / nullif(ticket_listings, 0))::decimal(10,2) as revenue_per_listing,

        -- Demand indicators (derived)
        case
            when avg_days_advance <= 7 then 1 else 0
        end as high_demand_indicator,

        case
            when price_premium_ratio > 0.2 then 1 else 0
        end as premium_pricing_indicator,

        -- Game attractiveness (boolean to int)
        case when is_weekend then 1 else 0 end as weekend_game,
        case when is_prime_time then 1 else 0 end as prime_time_game,
        case when has_active_promotion then 1 else 0 end as promotion_active,
        case when game_competitiveness = 'close_game' then 1 else 0 end as competitive_game,
        case when game_outcome = 'win' then 1 else 0 end as team_won,

        -- Section characteristics (one-hot encoded)
        case when section_tier = 'luxury' then 1 else 0 end as is_luxury,
        case when section_tier = 'premium' then 1 else 0 end as is_premium,
        case when section_location = 'courtside' then 1 else 0 end as is_courtside,
        case when section_location = 'club_level' then 1 else 0 end as is_club_level

    from section_game_pricing
)

select * from price_features
order by game_date desc, section
