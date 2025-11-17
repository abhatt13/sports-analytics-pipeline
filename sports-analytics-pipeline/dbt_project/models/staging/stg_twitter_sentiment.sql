-- Staging model for Twitter sentiment data
-- Cleans and standardizes tweets with sentiment analysis

with source_data as (
    select * from {{ source('raw', 'twitter_posts') }}
),

cleaned as (
    select
        -- Identifiers
        id as twitter_post_id,
        tweet_id,
        author_username,
        author_id,

        -- Tweet content
        tweet_text,
        tweet_url,

        -- Timestamps
        created_at::timestamp as tweet_created_at,
        extracted_at::timestamp as extracted_at,

        -- Engagement metrics
        retweet_count::integer as retweet_count,
        like_count::integer as like_count,
        reply_count::integer as reply_count,
        quote_count::integer as quote_count,

        -- Sentiment scores (VADER)
        sentiment_compound::decimal(4,3) as sentiment_compound,
        sentiment_positive::decimal(4,3) as sentiment_positive,
        sentiment_negative::decimal(4,3) as sentiment_negative,
        sentiment_neutral::decimal(4,3) as sentiment_neutral,

        -- Team mentions
        team_mentioned,

        -- Derived sentiment label
        case
            when sentiment_compound >= 0.05 then 'positive'
            when sentiment_compound <= -0.05 then 'negative'
            else 'neutral'
        end as sentiment_label,

        -- Engagement score (weighted combination of metrics)
        (
            retweet_count * 2.0 +  -- Retweets indicate high engagement
            like_count * 1.0 +      -- Likes are common
            reply_count * 1.5 +     -- Replies show interaction
            quote_count * 2.0       -- Quotes indicate strong response
        )::decimal(10,2) as total_engagement_score,

        -- Virality indicator
        case
            when retweet_count >= 100 or like_count >= 500 then 'viral'
            when retweet_count >= 10 or like_count >= 50 then 'popular'
            else 'standard'
        end as virality_level,

        -- Tweet length
        length(tweet_text) as tweet_length,

        -- Has media/links
        case when tweet_url is not null then true else false end as has_media

    from source_data
    where tweet_id is not null
      and sentiment_compound is not null
)

select * from cleaned
