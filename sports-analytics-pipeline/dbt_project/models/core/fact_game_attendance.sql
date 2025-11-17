-- Fact table for game attendance and fan engagement
-- Links attendance with weather, sentiment, and team performance

{{ config(
    materialized='table',
    schema='core'
) }}

with attendance as (
    select * from {{ ref('stg_attendance') }}
),

schedule as (
    select * from {{ ref('stg_schedule') }}
),

game_stats as (
    select * from {{ ref('stg_game_stats') }}
),

weather as (
    select * from {{ ref('stg_weather') }}
),

reddit as (
    select * from {{ ref('stg_reddit_sentiment') }}
),

twitter as (
    select * from {{ ref('stg_twitter_sentiment') }}
),

promotions as (
    select * from {{ ref('stg_promotions') }}
),

-- Aggregate sentiment around game date (3 days before game)
game_sentiment as (
    select
        s.game_id,

        -- Reddit sentiment
        avg(r.sentiment_compound) as avg_reddit_sentiment,
        count(distinct r.reddit_post_id) as reddit_posts_count,
        sum(r.engagement_score) as total_reddit_engagement,

        -- Twitter sentiment
        avg(tw.sentiment_compound) as avg_twitter_sentiment,
        count(distinct tw.twitter_post_id) as twitter_posts_count,
        sum(tw.total_engagement_score) as total_twitter_engagement,

        -- Combined sentiment
        avg(coalesce(r.sentiment_compound, 0) + coalesce(tw.sentiment_compound, 0)) / 2.0 as avg_combined_sentiment

    from schedule s
    left join reddit r on r.extracted_at::date between (s.game_date - interval '3 days')::date and s.game_date
    left join twitter tw on tw.tweet_created_at::date between (s.game_date - interval '3 days')::date and s.game_date
    group by s.game_id
),

-- Main attendance fact
enriched_attendance as (
    select
        a.attendance_id,
        a.game_id,

        -- Game details
        s.game_date,
        extract(year from s.game_date) as game_year,
        extract(month from s.game_date) as game_month,
        extract(day from s.game_date) as game_day,
        extract(dow from s.game_date) as game_day_of_week,
        to_char(s.game_date, 'Day') as game_day_name,
        s.season,

        -- Teams
        s.home_team_id,
        s.away_team_id,
        s.target_team,
        s.is_home_game,
        s.opponent_team,

        -- Attendance metrics
        a.attendance,
        a.capacity,
        a.capacity_pct,
        a.attendance_category,
        a.sellout,

        -- Team performance
        gs.points_scored,
        gs.points_allowed,
        gs.point_differential,
        gs.game_outcome,
        gs.game_competitiveness,
        gs.fg_percentage,
        gs.three_point_percentage,
        gs.offensive_efficiency,

        -- Weather
        w.temperature_f,
        w.conditions,
        w.precipitation_mm,
        w.wind_speed_mph,
        w.temperature_category,

        -- Sentiment
        sent.avg_reddit_sentiment,
        sent.reddit_posts_count,
        sent.total_reddit_engagement,
        sent.avg_twitter_sentiment,
        sent.twitter_posts_count,
        sent.total_twitter_engagement,
        sent.avg_combined_sentiment,

        -- Promotions
        p.promotion_id,
        p.promotion_name,
        p.promotion_category,

        -- Game characteristics
        s.game_closeness,

        -- Metadata
        a.source,
        a.created_at

    from attendance a
    left join schedule s on a.game_id = s.game_id
    left join game_stats gs on a.game_id = gs.game_id
    left join weather w on s.game_date = w.weather_date
        and case
            when s.home_team_id = '1610612738' then w.location_name = 'Boston'
            when s.home_team_id = '1610612759' then w.location_name = 'San Antonio'
            else false
        end
    left join game_sentiment sent on a.game_id = sent.game_id
    left join promotions p on a.game_id = p.game_id
        and s.game_date between p.promotion_start_date and p.promotion_end_date
),

-- Add derived fields
final as (
    select
        *,

        -- Weekend indicator
        case
            when game_day_of_week in (0, 6) then true
            else false
        end as is_weekend,

        -- Season part
        case
            when game_month in (10, 11, 12) then 'early_season'
            when game_month in (1, 2) then 'mid_season'
            when game_month in (3, 4) then 'late_season'
            else 'playoffs'
        end as season_part,

        -- Weather impact
        case
            when temperature_category in ('freezing', 'cold') then 'cold_weather'
            when temperature_category in ('warm', 'hot') then 'warm_weather'
            when conditions like '%Rain%' or conditions like '%Snow%' then 'precipitation'
            else 'normal'
        end as weather_impact,

        -- Sentiment impact
        case
            when avg_combined_sentiment >= 0.3 then 'highly_positive'
            when avg_combined_sentiment >= 0.1 then 'positive'
            when avg_combined_sentiment >= -0.1 then 'neutral'
            when avg_combined_sentiment >= -0.3 then 'negative'
            else 'highly_negative'
        end as sentiment_category,

        -- Has promotion
        case
            when promotion_id is not null then true
            else false
        end as has_promotion,

        -- Team won
        case
            when game_outcome = 'win' then true
            else false
        end as team_won

    from enriched_attendance
)

select * from final
