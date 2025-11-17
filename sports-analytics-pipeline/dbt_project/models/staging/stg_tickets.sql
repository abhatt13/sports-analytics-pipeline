{{
    config(
        materialized='view',
        tags=['staging', 'tickets']
    )
}}

-- Staging model for ticket pricing data
-- Cleans and deduplicates ticket data from SeatGeek and Ticketmaster

with source_data as (
    select *
    from {{ source('raw', 'ticket_prices') }}
),

cleaned as (
    select
        -- IDs
        id as ticket_price_id,
        source,
        event_id,

        -- Event details
        event_name,
        venue_name,
        event_date::date as event_date,
        event_time::time as event_time,

        -- Location
        city,
        state,

        -- Ticket details
        section,
        row_info,
        quantity,

        -- Pricing
        price_per_ticket::decimal(10,2) as price_per_ticket,
        total_price::decimal(10,2) as total_price,
        currency,

        -- Metadata
        listing_url,
        extracted_at::timestamp as extracted_at,

        -- Calculate days until event
        (event_date - current_date) as days_until_event,

        -- Categorize price tiers
        case
            when price_per_ticket < 50 then 'budget'
            when price_per_ticket < 100 then 'mid_tier'
            when price_per_ticket < 200 then 'premium'
            else 'luxury'
        end as price_tier

    from source_data
    where event_date is not null
      and price_per_ticket > 0
),

deduplicated as (
    select *,
        row_number() over (
            partition by source, event_id, section, extracted_at::date
            order by extracted_at desc
        ) as rn
    from cleaned
)

select *
from deduplicated
where rn = 1
