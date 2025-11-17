-- Dimension table for calendar dates
-- Date dimension with season, holidays, and special periods

{{ config(
    materialized='table',
    schema='core'
) }}

with schedule as (
    select * from {{ ref('stg_schedule') }}
),

-- Get all unique dates from schedule
date_spine as (
    select distinct game_date as date_day
    from schedule

    union

    select distinct sale_date as date_day
    from {{ ref('stg_tickets') }}

    union

    select distinct weather_date as date_day
    from {{ ref('stg_weather') }}
),

-- Build calendar attributes
calendar as (
    select
        date_day,

        -- Date parts
        extract(year from date_day) as year,
        extract(month from date_day) as month,
        extract(day from date_day) as day,
        extract(quarter from date_day) as quarter,
        extract(week from date_day) as week_of_year,
        extract(dow from date_day) as day_of_week,  -- 0=Sunday, 6=Saturday
        extract(doy from date_day) as day_of_year,

        -- Date labels
        to_char(date_day, 'Day') as day_name,
        to_char(date_day, 'Dy') as day_name_short,
        to_char(date_day, 'Month') as month_name,
        to_char(date_day, 'Mon') as month_name_short,
        to_char(date_day, 'YYYY-MM-DD') as date_string,

        -- Week/Month/Quarter labels
        to_char(date_day, 'YYYY-"W"IW') as year_week,
        to_char(date_day, 'YYYY-MM') as year_month,
        to_char(date_day, 'YYYY-"Q"Q') as year_quarter,

        -- First/Last day indicators
        case when extract(day from date_day) = 1 then true else false end as is_first_day_of_month,
        case
            when date_day = (date_trunc('month', date_day) + interval '1 month - 1 day')::date
            then true
            else false
        end as is_last_day_of_month,

        -- Weekend indicator
        case when extract(dow from date_day) in (0, 6) then true else false end as is_weekend,

        -- Weekday indicator
        case when extract(dow from date_day) between 1 and 5 then true else false end as is_weekday,

        -- NBA season (starts in October)
        case
            when extract(month from date_day) >= 10
            then concat(extract(year from date_day), '-', extract(year from date_day) + 1)
            else concat(extract(year from date_day) - 1, '-', extract(year from date_day))
        end as nba_season,

        -- Season part
        case
            when extract(month from date_day) in (10, 11, 12) then 'early_season'
            when extract(month from date_day) in (1, 2) then 'mid_season'
            when extract(month from date_day) in (3, 4) then 'late_season'
            when extract(month from date_day) in (5, 6) then 'playoffs'
            else 'offseason'
        end as nba_season_part,

        -- US Holidays (simplified)
        case
            when extract(month from date_day) = 1 and extract(day from date_day) = 1 then 'New Years Day'
            when extract(month from date_day) = 7 and extract(day from date_day) = 4 then 'Independence Day'
            when extract(month from date_day) = 12 and extract(day from date_day) = 25 then 'Christmas Day'
            when extract(month from date_day) = 11 and extract(dow from date_day) = 4
                 and extract(day from date_day) between 22 and 28 then 'Thanksgiving'
            when extract(month from date_day) = 2 and extract(day from date_day) = 14 then 'Valentines Day'
            when extract(month from date_day) = 10 and extract(day from date_day) = 31 then 'Halloween'
            else null
        end as holiday_name,

        -- Holiday season
        case
            when extract(month from date_day) = 12 and extract(day from date_day) >= 15 then 'holiday_season'
            when extract(month from date_day) = 1 and extract(day from date_day) <= 7 then 'holiday_season'
            when extract(month from date_day) = 11 and extract(day from date_day) >= 20 then 'thanksgiving_week'
            else null
        end as special_period,

        -- Relative date calculations
        current_date - date_day as days_ago,
        case
            when date_day < current_date then 'past'
            when date_day = current_date then 'today'
            else 'future'
        end as date_period,

        -- Prior/Next date references
        date_day - 1 as prior_date,
        date_day + 1 as next_date,
        date_day - 7 as prior_week_date,
        date_day + 7 as next_week_date,
        (date_trunc('month', date_day) - interval '1 day')::date as prior_month_end,
        (date_trunc('month', date_day) + interval '1 month')::date as next_month_start

    from date_spine
)

select * from calendar
order by date_day
