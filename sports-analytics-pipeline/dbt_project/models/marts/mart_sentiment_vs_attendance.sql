-- Mart for sentiment-based attendance forecasting
-- Combines social media sentiment with attendance outcomes for ML model

{{ config(
    materialized='table',
    schema='marts'
) }}

with attendance as (
    select * from {{ ref('fact_game_attendance') }}
),

sentiment_features as (
    select * from {{ ref('feat_sentiment_aggregates') }}
),

team_performance as (
    select * from {{ ref('feat_team_performance') }}
),

weather_features as (
    select * from {{ ref('feat_weather_impact') }}
),

promotion_features as (
    select * from {{ ref('feat_promotion_impact') }}
),

games as (
    select * from {{ ref('dim_games') }}
),

-- Combine all features for attendance forecasting
sentiment_attendance_mart as (
    select
        -- Identifiers
        a.game_id,
        a.game_date,
        a.target_team,
        a.season,

        -- DEPENDENT VARIABLE (what we're predicting)
        a.attendance as actual_attendance,
        a.capacity_pct as actual_capacity_pct,
        a.sellout as is_sellout,

        -- SENTIMENT FEATURES (primary predictors)
        sf.sentiment_1d_reddit,
        sf.sentiment_1d_twitter,
        sf.sentiment_1d_combined,
        sf.sentiment_3d_avg_reddit,
        sf.sentiment_3d_avg_twitter,
        sf.sentiment_3d_avg_combined,
        sf.sentiment_7d_avg_reddit,
        sf.sentiment_7d_avg_twitter,
        sf.sentiment_momentum,
        sf.sentiment_category_3d,

        -- ENGAGEMENT FEATURES
        sf.posts_1d_reddit,
        sf.posts_1d_twitter,
        sf.posts_3d_reddit,
        sf.posts_3d_twitter,
        sf.engagement_3d_reddit,
        sf.engagement_3d_twitter,
        sf.engagement_rate_reddit,
        sf.engagement_rate_twitter,
        sf.high_volume_reddit,
        sf.high_volume_twitter,

        -- SENTIMENT DISTRIBUTION
        sf.reddit_positive_ratio_3d,
        sf.reddit_negative_ratio_3d,
        sf.twitter_positive_ratio_3d,
        sf.twitter_negative_ratio_3d,
        sf.positive_dominant,
        sf.negative_dominant,
        sf.has_viral_content,
        sf.viral_posts_3d,

        -- TEAM PERFORMANCE FEATURES
        tp.win_pct_l5,
        tp.win_pct_l10,
        tp.win_pct_season,
        tp.points_scored_l5,
        tp.points_scored_l10,
        tp.point_diff_l5,
        tp.point_diff_l10,
        tp.team_form_l10,
        tp.on_win_streak,
        tp.on_loss_streak,
        tp.positive_momentum as team_positive_momentum,
        tp.scoring_category_l5,
        tp.defensive_rating_l5,

        -- GAME CHARACTERISTICS
        g.is_home_game,
        g.opponent_team,
        g.is_weekend,
        g.is_prime_time,
        g.season_part,
        g.game_day_of_week,
        g.time_of_day,

        -- WEATHER FEATURES
        wf.temperature_f,
        wf.adverse_weather,
        wf.ideal_weather,
        wf.weather_severity_score,
        wf.weather_comfort_index,
        wf.weather_impact_category,
        wf.has_precipitation,
        wf.snowy_conditions,
        wf.rainy_conditions,

        -- PROMOTION FEATURES
        promo.has_promotion,
        promo.promotion_category,
        promo.is_giveaway,
        promo.is_pricing_promotion,
        promo.attendance_lift_pct,
        promo.promotion_impact_category,
        promo.promotion_success_score,

        -- TEMPORAL FEATURES
        extract(month from a.game_date) as game_month,
        extract(year from a.game_date) as game_year,
        a.game_day_of_week,

        -- HISTORICAL CONTEXT
        -- Attendance compared to season average
        (a.attendance - avg(a.attendance) over (partition by a.target_team, a.season))::decimal(10,2) as attendance_vs_season_avg,

        -- Prior game attendance (lag)
        lag(a.attendance) over (partition by a.target_team order by a.game_date) as prior_game_attendance,
        lag(a.capacity_pct) over (partition by a.target_team order by a.game_date) as prior_game_capacity_pct

    from attendance a
    left join sentiment_features sf on a.game_id = sf.game_id
    left join team_performance tp on a.game_id = tp.game_id
    left join weather_features wf on a.game_id = wf.game_id
    left join promotion_features promo on a.game_id = promo.game_id
    left join games g on a.game_id = g.game_id
),

-- Calculate sentiment-attendance correlation indicators
with_correlations as (
    select
        *,

        -- Sentiment-based attendance indicators
        case
            when sentiment_3d_avg_combined >= 0.2 and actual_capacity_pct >= 90 then 'high_sentiment_high_attendance'
            when sentiment_3d_avg_combined >= 0.2 and actual_capacity_pct < 90 then 'high_sentiment_low_attendance'
            when sentiment_3d_avg_combined < 0 and actual_capacity_pct >= 90 then 'low_sentiment_high_attendance'
            when sentiment_3d_avg_combined < 0 and actual_capacity_pct < 90 then 'low_sentiment_low_attendance'
            else 'neutral'
        end as sentiment_attendance_pattern,

        -- Expected vs actual attendance
        case
            when sentiment_3d_avg_combined >= 0.3 then 'expect_high'
            when sentiment_3d_avg_combined >= 0.1 then 'expect_above_avg'
            when sentiment_3d_avg_combined >= -0.1 then 'expect_average'
            else 'expect_below_avg'
        end as sentiment_based_expectation,

        -- Feature engineering: interaction terms
        (sentiment_3d_avg_combined * win_pct_l5)::decimal(6,4) as sentiment_x_performance,
        (sentiment_3d_avg_combined * case when is_weekend then 1 else 0 end)::decimal(6,4) as sentiment_x_weekend,
        (engagement_3d_reddit * case when has_promotion then 1 else 0 end)::decimal(12,2) as engagement_x_promotion,

        -- Binary encodings for ML
        case when is_home_game then 1 else 0 end as home_game,
        case when is_weekend then 1 else 0 end as weekend_game,
        case when is_prime_time then 1 else 0 end as prime_time,
        case when is_sellout then 1 else 0 end as sellout,
        case when has_promotion then 1 else 0 end as promotion,
        case when adverse_weather then 1 else 0 end as bad_weather,
        case when on_win_streak then 1 else 0 end as win_streak,

        -- Quality flags
        case
            when sentiment_3d_avg_combined is not null
                 and posts_3d_reddit + posts_3d_twitter >= 10
                 and actual_attendance is not null
            then true
            else false
        end as has_sufficient_data

    from sentiment_attendance_mart
)

select * from with_correlations
where has_sufficient_data = true  -- Filter for quality
order by game_date desc
