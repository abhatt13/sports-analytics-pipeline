-- Feature engineering for weather impact analysis
-- Weather conditions and their relationship to attendance and ticket sales

{{ config(
    materialized='table',
    schema='features'
) }}

with games as (
    select * from {{ ref('dim_games') }}
),

weather as (
    select * from {{ ref('stg_weather') }}
),

attendance as (
    select * from {{ ref('fact_game_attendance') }}
),

-- Join weather with games
game_weather as (
    select
        g.game_id,
        g.game_date,
        g.target_team,
        g.is_home_game,
        g.home_team_id,
        g.venue_city,
        g.is_weekend,

        -- Weather metrics
        w.temperature_f,
        w.temperature_c,
        w.conditions,
        w.precipitation_mm,
        w.precipitation_inches,
        w.wind_speed_mph,
        w.humidity_pct,
        w.temperature_category,

        -- Attendance for correlation
        a.attendance,
        a.capacity_pct,
        a.sellout

    from games g
    left join weather w on g.game_date = w.weather_date
        and case
            when g.home_team_id = '1610612738' then w.location_name = 'Boston'
            when g.home_team_id = '1610612759' then w.location_name = 'San Antonio'
            else false
        end
    left join attendance a on g.game_id = a.game_id
),

-- Calculate weather features
weather_features as (
    select
        game_id,
        game_date,
        target_team,
        is_home_game,
        venue_city,
        is_weekend,

        -- Raw weather
        temperature_f,
        temperature_c,
        conditions,
        precipitation_mm,
        precipitation_inches,
        wind_speed_mph,
        humidity_pct,
        temperature_category,

        -- Attendance
        attendance,
        capacity_pct,
        sellout,

        -- Temperature features
        case
            when temperature_f < 32 then 1 else 0
        end as freezing_temp,

        case
            when temperature_f >= 32 and temperature_f < 50 then 1 else 0
        end as cold_temp,

        case
            when temperature_f >= 50 and temperature_f < 70 then 1 else 0
        end as mild_temp,

        case
            when temperature_f >= 70 and temperature_f < 85 then 1 else 0
        end as warm_temp,

        case
            when temperature_f >= 85 then 1 else 0
        end as hot_temp,

        -- Precipitation features
        case
            when precipitation_inches > 0.1 then 1 else 0
        end as has_precipitation,

        case
            when precipitation_inches > 0.5 then 1 else 0
        end as heavy_precipitation,

        case
            when conditions like '%Snow%' or conditions like '%Blizzard%' then 1 else 0
        end as snowy_conditions,

        case
            when conditions like '%Rain%' or conditions like '%Drizzle%' then 1 else 0
        end as rainy_conditions,

        case
            when conditions like '%Thunder%' or conditions like '%Storm%' then 1 else 0
        end as stormy_conditions,

        -- Wind features
        case
            when wind_speed_mph > 20 then 1 else 0
        end as high_wind,

        -- Humidity features
        case
            when humidity_pct > 80 then 1 else 0
        end as high_humidity,

        case
            when humidity_pct < 30 then 1 else 0
        end as low_humidity,

        -- Composite weather quality
        case
            when temperature_f between 60 and 75
                 and precipitation_inches < 0.1
                 and wind_speed_mph < 15
            then 1 else 0
        end as ideal_weather,

        case
            when temperature_f < 32
                 or precipitation_inches > 0.5
                 or wind_speed_mph > 25
            then 1 else 0
        end as adverse_weather,

        -- Weather severity score (0-100, higher = worse)
        (
            case when temperature_f < 20 then 30
                 when temperature_f < 32 then 20
                 when temperature_f > 90 then 20
                 else 0 end +
            case when precipitation_inches > 0.5 then 30
                 when precipitation_inches > 0.1 then 15
                 else 0 end +
            case when wind_speed_mph > 25 then 20
                 when wind_speed_mph > 15 then 10
                 else 0 end +
            case when humidity_pct > 85 or humidity_pct < 25 then 10
                 else 0 end
        )::integer as weather_severity_score,

        -- Comfort index (subjective comfort 0-100, higher = better)
        (
            100 -
            abs(temperature_f - 68) * 0.8 -  -- Optimal temp is ~68F
            precipitation_inches * 20 -
            (wind_speed_mph / 2.0) -
            abs(humidity_pct - 50) * 0.3     -- Optimal humidity ~50%
        )::decimal(5,1) as weather_comfort_index,

        -- Indoor vs outdoor impact (NBA is indoor, but weather affects travel)
        case
            when venue_city in ('Boston', 'San Antonio') then 'indoor_venue'
            else 'indoor_venue'
        end as venue_type,

        -- Weather impact category
        case
            when temperature_f < 20 or precipitation_inches > 1.0 then 'severe_impact'
            when temperature_f < 32 or precipitation_inches > 0.5 then 'moderate_impact'
            when precipitation_inches > 0.1 then 'minor_impact'
            else 'minimal_impact'
        end as weather_impact_category

    from game_weather
)

select * from weather_features
order by game_date desc
