-- Staging model for team promotions
-- Cleans and standardizes promotional campaign data

with source_data as (
    select * from {{ source('raw', 'promotions') }}
),

cleaned as (
    select
        -- Identifiers
        id as promotion_id,
        game_id,
        team_id,

        -- Promotion details
        promotion_name,
        promotion_type,
        description,

        -- Date range
        start_date::date as promotion_start_date,
        end_date::date as promotion_end_date,

        -- Categorization
        case
            when lower(promotion_type) in ('giveaway', 'bobblehead', 'jersey', 'merchandise') then 'giveaway'
            when lower(promotion_type) in ('theme night', 'special event', 'fan appreciation') then 'theme_night'
            when lower(promotion_type) in ('discount', 'price reduction', 'value pack') then 'pricing'
            when lower(promotion_type) in ('celebrity', 'halftime show', 'entertainment') then 'entertainment'
            else 'other'
        end as promotion_category,

        -- Calculate promotion duration
        (end_date::date - start_date::date + 1)::integer as promotion_duration_days,

        -- Is active flag
        case
            when start_date::date <= current_date and end_date::date >= current_date then true
            else false
        end as is_active_promotion,

        -- Metadata
        created_at::timestamp as created_at,
        updated_at::timestamp as updated_at

    from source_data
    where promotion_name is not null
      and start_date is not null
)

select * from cleaned
