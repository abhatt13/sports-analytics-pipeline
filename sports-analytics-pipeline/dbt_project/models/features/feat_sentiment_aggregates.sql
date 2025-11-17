-- Feature engineering for sentiment-based attendance forecasting
-- Aggregates social media sentiment with rolling averages and trends

{{ config(
    materialized='table',
    schema='features'
) }}

with games as (
    select * from {{ ref('dim_games') }}
),

reddit as (
    select * from {{ ref('stg_reddit_sentiment') }}
),

twitter as (
    select * from {{ ref('stg_twitter_sentiment') }}
),

-- Aggregate sentiment by team and date window
daily_sentiment as (
    select
        date_trunc('day', r.created_at)::date as sentiment_date,

        -- Reddit metrics
        count(distinct r.reddit_post_id) as reddit_post_count,
        avg(r.sentiment_compound)::decimal(5,3) as reddit_avg_sentiment,
        sum(r.engagement_score)::decimal(12,2) as reddit_total_engagement,
        avg(r.engagement_score)::decimal(10,2) as reddit_avg_engagement,

        -- Sentiment distribution
        count(case when r.sentiment_label = 'positive' then 1 end) as reddit_positive_count,
        count(case when r.sentiment_label = 'negative' then 1 end) as reddit_negative_count,
        count(case when r.sentiment_label = 'neutral' then 1 end) as reddit_neutral_count,

        -- Twitter metrics
        count(distinct tw.twitter_post_id) as twitter_post_count,
        avg(tw.sentiment_compound)::decimal(5,3) as twitter_avg_sentiment,
        sum(tw.total_engagement_score)::decimal(12,2) as twitter_total_engagement,
        avg(tw.total_engagement_score)::decimal(10,2) as twitter_avg_engagement,

        -- Twitter distribution
        count(case when tw.sentiment_label = 'positive' then 1 end) as twitter_positive_count,
        count(case when tw.sentiment_label = 'negative' then 1 end) as twitter_negative_count,
        count(case when tw.sentiment_label = 'neutral' then 1 end) as twitter_neutral_count,

        -- Virality
        count(case when tw.virality_level = 'viral' then 1 end) as viral_posts_count,

        -- Combined metrics
        (avg(r.sentiment_compound) + avg(tw.sentiment_compound)) / 2.0 as combined_avg_sentiment

    from reddit r
    full outer join twitter tw on date_trunc('day', r.created_at) = date_trunc('day', tw.tweet_created_at)
    group by sentiment_date
),

-- Join sentiment with games (sentiment 3 days before game)
game_sentiment as (
    select
        g.game_id,
        g.game_date,
        g.target_team,
        g.is_home_game,
        g.opponent_team,
        g.season,

        -- Sentiment 1 day before
        s1.reddit_avg_sentiment as sentiment_1d_reddit,
        s1.twitter_avg_sentiment as sentiment_1d_twitter,
        s1.combined_avg_sentiment as sentiment_1d_combined,
        s1.reddit_post_count as posts_1d_reddit,
        s1.twitter_post_count as posts_1d_twitter,

        -- Sentiment 3 day rolling average (1-3 days before game)
        avg(s3.reddit_avg_sentiment) over (
            partition by g.game_id
            order by s3.sentiment_date
            rows between 2 preceding and current row
        )::decimal(5,3) as sentiment_3d_avg_reddit,

        avg(s3.twitter_avg_sentiment) over (
            partition by g.game_id
            order by s3.sentiment_date
            rows between 2 preceding and current row
        )::decimal(5,3) as sentiment_3d_avg_twitter,

        avg(s3.combined_avg_sentiment) over (
            partition by g.game_id
            order by s3.sentiment_date
            rows between 2 preceding and current row
        )::decimal(5,3) as sentiment_3d_avg_combined,

        -- Sentiment 7 day rolling average
        avg(s7.reddit_avg_sentiment) over (
            partition by g.game_id
            order by s7.sentiment_date
            rows between 6 preceding and current row
        )::decimal(5,3) as sentiment_7d_avg_reddit,

        avg(s7.twitter_avg_sentiment) over (
            partition by g.game_id
            order by s7.sentiment_date
            rows between 6 preceding and current row
        )::decimal(5,3) as sentiment_7d_avg_twitter,

        -- Engagement metrics (3 day window)
        sum(s3.reddit_total_engagement) as engagement_3d_reddit,
        sum(s3.twitter_total_engagement) as engagement_3d_twitter,
        sum(s3.reddit_post_count) as posts_3d_reddit,
        sum(s3.twitter_post_count) as posts_3d_twitter,

        -- Sentiment ratios (3 day window)
        sum(s3.reddit_positive_count)::decimal / nullif(sum(s3.reddit_post_count), 0) as reddit_positive_ratio_3d,
        sum(s3.reddit_negative_count)::decimal / nullif(sum(s3.reddit_post_count), 0) as reddit_negative_ratio_3d,
        sum(s3.twitter_positive_count)::decimal / nullif(sum(s3.twitter_post_count), 0) as twitter_positive_ratio_3d,
        sum(s3.twitter_negative_count)::decimal / nullif(sum(s3.twitter_post_count), 0) as twitter_negative_ratio_3d,

        -- Viral content
        sum(s3.viral_posts_count) as viral_posts_3d

    from games g
    left join daily_sentiment s1 on s1.sentiment_date = (g.game_date - interval '1 day')::date
    left join daily_sentiment s3 on s3.sentiment_date between (g.game_date - interval '3 days')::date and (g.game_date - interval '1 day')::date
    left join daily_sentiment s7 on s7.sentiment_date between (g.game_date - interval '7 days')::date and (g.game_date - interval '1 day')::date
    group by
        g.game_id, g.game_date, g.target_team, g.is_home_game, g.opponent_team, g.season,
        s1.reddit_avg_sentiment, s1.twitter_avg_sentiment, s1.combined_avg_sentiment,
        s1.reddit_post_count, s1.twitter_post_count
),

-- Calculate sentiment trends and features
sentiment_features as (
    select
        *,

        -- Sentiment momentum (difference between 1d and 7d)
        (sentiment_1d_combined - sentiment_7d_avg_twitter)::decimal(5,3) as sentiment_momentum,

        -- Engagement rate (engagement per post)
        (engagement_3d_reddit / nullif(posts_3d_reddit, 0))::decimal(10,2) as engagement_rate_reddit,
        (engagement_3d_twitter / nullif(posts_3d_twitter, 0))::decimal(10,2) as engagement_rate_twitter,

        -- Volume indicators
        case when posts_3d_reddit >= 50 then 1 else 0 end as high_volume_reddit,
        case when posts_3d_twitter >= 100 then 1 else 0 end as high_volume_twitter,

        -- Sentiment categories (for classification)
        case
            when sentiment_3d_avg_combined >= 0.2 then 'highly_positive'
            when sentiment_3d_avg_combined >= 0.05 then 'positive'
            when sentiment_3d_avg_combined >= -0.05 then 'neutral'
            when sentiment_3d_avg_combined >= -0.2 then 'negative'
            else 'highly_negative'
        end as sentiment_category_3d,

        -- Positive sentiment dominant
        case
            when reddit_positive_ratio_3d > 0.6 or twitter_positive_ratio_3d > 0.6 then 1
            else 0
        end as positive_dominant,

        -- Negative sentiment dominant
        case
            when reddit_negative_ratio_3d > 0.4 or twitter_negative_ratio_3d > 0.4 then 1
            else 0
        end as negative_dominant,

        -- Viral content indicator
        case when viral_posts_3d >= 5 then 1 else 0 end as has_viral_content

    from game_sentiment
)

select * from sentiment_features
order by game_date desc
