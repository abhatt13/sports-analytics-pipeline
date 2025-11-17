-- Fact table for ticket sales transactions
-- Central fact table for price analysis and revenue metrics

{{ config(
    materialized='table',
    schema='core'
) }}

with tickets as (
    select * from {{ ref('stg_tickets') }}
),

schedule as (
    select * from {{ ref('stg_schedule') }}
),

weather as (
    select * from {{ ref('stg_weather') }}
),

promotions as (
    select * from {{ ref('stg_promotions') }}
),

-- Join tickets with game context
enriched_tickets as (
    select
        t.ticket_price_id,
        t.event_id,
        t.game_id,

        -- Date dimension
        t.sale_date,
        extract(year from t.sale_date) as sale_year,
        extract(month from t.sale_date) as sale_month,
        extract(day from t.sale_date) as sale_day,
        extract(dow from t.sale_date) as sale_day_of_week,
        to_char(t.sale_date, 'Day') as sale_day_name,

        -- Game context from schedule
        s.game_date,
        s.home_team_id,
        s.away_team_id,
        s.target_team,
        s.is_home_game,
        s.opponent_team,
        s.game_closeness,

        -- Pricing
        t.price_per_ticket,
        t.total_price,
        t.fees,
        t.section,
        t.row_number,
        t.seat_number,
        t.quantity,
        t.price_tier,

        -- Source
        t.source_platform,
        t.listing_type,

        -- Weather on game day
        w.temperature_f,
        w.conditions,
        w.temperature_category,

        -- Active promotions
        p.promotion_id,
        p.promotion_name,
        p.promotion_category,

        -- Metadata
        t.created_at,
        t.updated_at

    from tickets t
    left join schedule s on t.game_id = s.game_id
    left join weather w on s.game_date = w.weather_date
        and case
            when s.home_team_id = '1610612738' then w.location_name = 'Boston'
            when s.home_team_id = '1610612759' then w.location_name = 'San Antonio'
            else false
        end
    left join promotions p on t.game_id = p.game_id
        and t.sale_date between p.promotion_start_date and p.promotion_end_date
),

-- Calculate additional metrics
final as (
    select
        *,

        -- Days between sale and game
        (game_date - sale_date)::integer as days_until_game,

        -- Price per seat
        (total_price / nullif(quantity, 0))::decimal(10,2) as effective_price_per_seat,

        -- Revenue per ticket
        (price_per_ticket - fees)::decimal(10,2) as net_revenue_per_ticket,

        -- Demand indicators
        case
            when days_until_game <= 7 then 'last_minute'
            when days_until_game <= 30 then 'short_term'
            when days_until_game <= 90 then 'medium_term'
            else 'long_term'
        end as purchase_timing,

        -- Premium indicator
        case
            when price_tier in ('premium', 'luxury') then true
            else false
        end as is_premium_seat,

        -- Weekend game
        case
            when extract(dow from game_date) in (0, 6) then true
            else false
        end as is_weekend_game,

        -- Has promotion
        case
            when promotion_id is not null then true
            else false
        end as has_active_promotion

    from enriched_tickets
)

select * from final
