{{
    config(
        materialized='view',
        tags=['staging', 'weather']
    )
}}

-- Staging model for weather data
-- Cleans weather data from Open-Meteo and Meteostat

with source_data as (
    select *
    from {{ source('raw', 'weather_data') }}
),

cleaned as (
    select
        -- IDs
        id as weather_id,
        source,

        -- Location
        location_name,
        latitude::decimal(10,6) as latitude,
        longitude::decimal(10,6) as longitude,

        -- DateTime
        weather_date::date as weather_date,
        weather_time::time as weather_time,
        (weather_date::timestamp + weather_time::time) as weather_datetime,

        -- Temperature
        temperature_f::decimal(5,2) as temperature_f,
        temperature_c::decimal(5,2) as temperature_c,
        feels_like_f::decimal(5,2) as feels_like_f,

        -- Conditions
        humidity::integer as humidity_pct,
        precipitation_inches::decimal(5,2) as precipitation_inches,
        precipitation_mm::decimal(5,2) as precipitation_mm,
        wind_speed_mph::decimal(5,2) as wind_speed_mph,
        wind_direction,
        visibility_miles::decimal(5,2) as visibility_miles,
        conditions,

        -- Metadata
        extracted_at::timestamp as extracted_at,

        -- Categorizations
        case
            when temperature_f < 32 then 'freezing'
            when temperature_f < 50 then 'cold'
            when temperature_f < 70 then 'mild'
            when temperature_f < 85 then 'warm'
            else 'hot'
        end as temperature_category,

        case
            when precipitation_inches > 0.1 then true
            else false
        end as is_rainy,

        case
            when wind_speed_mph > 20 then true
            else false
        end as is_windy

    from source_data
    where weather_date is not null
),

deduplicated as (
    select *,
        row_number() over (
            partition by source, location_name, weather_date, weather_time
            order by extracted_at desc
        ) as rn
    from cleaned
)

select *
from deduplicated
where rn = 1
