{{
    config(
        materialized='view',
        tags=['staging', 'social', 'sentiment']
    )
}}

-- Staging model for Reddit sentiment data
-- Cleans Reddit posts with VADER sentiment scores

with source_data as (
    select *
    from {{ source('raw', 'reddit_posts') }}
),

cleaned as (
    select
        -- IDs
        id as reddit_post_id,
        post_id,

        -- Post details
        subreddit,
        title,
        body,
        author,
        created_utc::timestamp as created_at,

        -- Engagement metrics
        score::integer as post_score,
        upvote_ratio::decimal(3,2) as upvote_ratio,
        num_comments::integer as num_comments,
        url as post_url,
        is_self as is_text_post,
        link_flair_text as post_flair,

        -- Team mention
        team_mentioned,

        -- Sentiment scores
        sentiment_compound::decimal(4,3) as sentiment_compound,
        sentiment_positive::decimal(4,3) as sentiment_positive,
        sentiment_negative::decimal(4,3) as sentiment_negative,
        sentiment_neutral::decimal(4,3) as sentiment_neutral,

        -- Metadata
        extracted_at::timestamp as extracted_at,

        -- Derived fields
        case
            when sentiment_compound >= 0.05 then 'positive'
            when sentiment_compound <= -0.05 then 'negative'
            else 'neutral'
        end as sentiment_label,

        case
            when sentiment_compound >= 0.5 then 'very_positive'
            when sentiment_compound >= 0.05 then 'positive'
            when sentiment_compound <= -0.5 then 'very_negative'
            when sentiment_compound <= -0.05 then 'negative'
            else 'neutral'
        end as sentiment_category,

        -- Engagement score (weighted by sentiment)
        (
            score * 0.6 +
            num_comments * 0.3 +
            (upvote_ratio * 100) * 0.1
        )::decimal(10,2) as engagement_score

    from source_data
    where created_utc is not null
      and sentiment_compound is not null
),

deduplicated as (
    select *,
        row_number() over (
            partition by post_id
            order by extracted_at desc
        ) as rn
    from cleaned
)

select *
from deduplicated
where rn = 1
