-- Dimension table for venue sections
-- Aggregates section-level pricing and characteristics

{{ config(
    materialized='table',
    schema='core'
) }}

with tickets as (
    select * from {{ ref('stg_tickets') }}
),

-- Aggregate section statistics
section_stats as (
    select
        section,

        -- Price statistics
        count(*) as total_listings,
        avg(price_per_ticket)::decimal(10,2) as avg_price,
        min(price_per_ticket)::decimal(10,2) as min_price,
        max(price_per_ticket)::decimal(10,2) as max_price,
        percentile_cont(0.5) within group (order by price_per_ticket)::decimal(10,2) as median_price,
        stddev(price_per_ticket)::decimal(10,2) as price_std_dev,

        -- Price tier distribution
        mode() within group (order by price_tier) as most_common_tier,
        count(case when price_tier = 'luxury' then 1 end) as luxury_count,
        count(case when price_tier = 'premium' then 1 end) as premium_count,
        count(case when price_tier = 'mid_tier' then 1 end) as mid_tier_count,
        count(case when price_tier = 'budget' then 1 end) as budget_count,

        -- Listing characteristics
        count(distinct game_id) as games_with_listings,
        avg(quantity)::decimal(10,2) as avg_quantity_per_listing,

        -- Date range
        min(sale_date) as first_listing_date,
        max(sale_date) as last_listing_date

    from tickets
    where section is not null
    group by section
),

-- Categorize sections
final as (
    select
        section,

        -- Statistics
        total_listings,
        avg_price,
        min_price,
        max_price,
        median_price,
        price_std_dev,

        -- Price tier
        most_common_tier,
        luxury_count,
        premium_count,
        mid_tier_count,
        budget_count,

        -- Characteristics
        games_with_listings,
        avg_quantity_per_listing,
        first_listing_date,
        last_listing_date,

        -- Derived fields
        (max_price - min_price)::decimal(10,2) as price_range,

        -- Price variability
        case
            when price_std_dev / nullif(avg_price, 0) > 0.5 then 'high_variability'
            when price_std_dev / nullif(avg_price, 0) > 0.25 then 'medium_variability'
            else 'low_variability'
        end as price_variability,

        -- Section tier (based on average price)
        case
            when avg_price >= 300 then 'luxury'
            when avg_price >= 150 then 'premium'
            when avg_price >= 75 then 'mid_tier'
            else 'budget'
        end as section_tier,

        -- Section location (inferred from section name patterns)
        case
            when section similar to '%FLOOR%|%COURT%|%VIP%' then 'courtside'
            when section similar to '%CLUB%|%SUITE%|%BOX%' then 'club_level'
            when section similar to '%LOWER%|%100%|%1[0-9][0-9]%' then 'lower_bowl'
            when section similar to '%UPPER%|%300%|%3[0-9][0-9]%' then 'upper_bowl'
            when section similar to '%BALCONY%|%MEZZANINE%' then 'balcony'
            else 'standard'
        end as section_location,

        -- Listing activity level
        case
            when total_listings >= 100 then 'high_activity'
            when total_listings >= 50 then 'medium_activity'
            else 'low_activity'
        end as listing_activity,

        -- Premium section indicator
        case
            when most_common_tier in ('luxury', 'premium') or avg_price >= 150 then true
            else false
        end as is_premium_section

    from section_stats
)

select * from final
order by avg_price desc
