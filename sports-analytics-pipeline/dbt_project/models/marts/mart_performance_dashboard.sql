-- Mart for executive performance dashboard
-- High-level KPIs and metrics for Tableau dashboards

{{ config(
    materialized='table',
    schema='marts'
) }}

with attendance as (
    select * from {{ ref('fact_game_attendance') }}
),

tickets as (
    select * from {{ ref('fact_ticket_sales') }}
),

games as (
    select * from {{ ref('dim_games') }}
),

teams as (
    select * from {{ ref('dim_teams') }}
),

promotions as (
    select * from {{ ref('dim_promotions') }}
),

-- Game-level summary metrics
game_summary as (
    select
        g.game_id,
        g.game_date,
        g.season,
        g.target_team,
        g.home_team_name,
        g.away_team_name,
        g.is_home_game,
        g.opponent_team,
        g.venue_name,
        g.venue_city,

        -- Game characteristics
        g.is_weekend,
        g.is_prime_time,
        g.season_part,
        g.special_period,
        g.game_day_name,
        g.time_of_day,

        -- Game outcome
        g.game_outcome,
        g.is_win,
        g.game_competitiveness,
        g.is_close_game,
        g.points_scored,
        g.points_allowed,
        g.point_differential,

        -- Attendance metrics
        a.attendance,
        a.capacity,
        a.capacity_pct,
        a.sellout,
        a.attendance_category,

        -- Sentiment
        a.avg_combined_sentiment as social_sentiment,
        a.reddit_posts_count,
        a.twitter_posts_count,
        a.sentiment_category,

        -- Weather
        a.temperature_f,
        a.conditions as weather_conditions,
        a.weather_impact,

        -- Promotions
        case when a.has_promotion then p.promotion_name else null end as promotion_name,
        case when a.has_promotion then p.promotion_category else null end as promotion_type,
        a.has_promotion

    from games g
    left join attendance a on g.game_id = a.game_id
    left join promotions p on a.promotion_id = p.promotion_id
    where g.target_team != 'other'  -- Only Celtics and Spurs
),

-- Ticket sales summary by game
ticket_summary as (
    select
        game_id,

        -- Sales volume
        count(*) as total_ticket_listings,
        sum(quantity) as total_tickets_sold,
        sum(total_price)::decimal(12,2) as total_revenue,

        -- Price metrics
        avg(price_per_ticket)::decimal(10,2) as avg_ticket_price,
        min(price_per_ticket)::decimal(10,2) as min_ticket_price,
        max(price_per_ticket)::decimal(10,2) as max_ticket_price,
        percentile_cont(0.5) within group (order by price_per_ticket)::decimal(10,2) as median_ticket_price,

        -- Price tier distribution
        count(case when price_tier = 'luxury' then 1 end) as luxury_ticket_count,
        count(case when price_tier = 'premium' then 1 end) as premium_ticket_count,
        count(case when price_tier = 'mid_tier' then 1 end) as mid_tier_ticket_count,
        count(case when price_tier = 'budget' then 1 end) as budget_ticket_count,

        -- Purchase timing
        avg(days_until_game)::decimal(6,1) as avg_days_in_advance,
        count(case when purchase_timing = 'last_minute' then 1 end) as last_minute_purchases,

        -- Revenue by tier
        sum(case when price_tier = 'luxury' then total_price else 0 end)::decimal(12,2) as luxury_revenue,
        sum(case when price_tier = 'premium' then total_price else 0 end)::decimal(12,2) as premium_revenue,
        sum(case when price_tier = 'mid_tier' then total_price else 0 end)::decimal(12,2) as mid_tier_revenue,
        sum(case when price_tier = 'budget' then total_price else 0 end)::decimal(12,2) as budget_revenue

    from tickets
    group by game_id
),

-- Team season summary
team_summary as (
    select
        team_id,
        target_team_key,
        team_name,
        season,

        -- Record
        wins,
        losses,
        win_pct,
        home_wins,
        home_losses,
        home_win_pct,
        away_wins,
        away_losses,
        away_win_pct,

        -- Performance
        avg_points_scored,
        avg_points_allowed,
        avg_point_differential,
        avg_offensive_efficiency,
        team_strength,
        offensive_style

    from teams
),

-- Combine all metrics
performance_dashboard as (
    select
        -- IDENTIFIERS
        gs.game_id,
        gs.game_date,
        gs.season,
        gs.target_team,
        gs.home_team_name,
        gs.away_team_name,
        gs.venue_name,
        gs.venue_city,

        -- DATE & TIME
        extract(year from gs.game_date) as year,
        extract(month from gs.game_date) as month,
        extract(quarter from gs.game_date) as quarter,
        gs.game_day_name as day_of_week,
        gs.time_of_day,
        gs.season_part,
        gs.special_period,
        gs.is_weekend,
        gs.is_prime_time,

        -- GAME OUTCOME
        gs.game_outcome,
        gs.is_win,
        gs.points_scored,
        gs.points_allowed,
        gs.point_differential,
        gs.game_competitiveness,
        gs.is_close_game,

        -- ATTENDANCE METRICS
        gs.attendance,
        gs.capacity,
        gs.capacity_pct,
        gs.sellout,
        gs.attendance_category,

        -- REVENUE METRICS
        ts.total_revenue,
        ts.total_tickets_sold,
        ts.avg_ticket_price,
        ts.median_ticket_price,
        ts.min_ticket_price,
        ts.max_ticket_price,

        -- REVENUE PER ATTENDEE
        (ts.total_revenue / nullif(gs.attendance, 0))::decimal(10,2) as revenue_per_attendee,

        -- TICKET MIX
        ts.luxury_ticket_count,
        ts.premium_ticket_count,
        ts.mid_tier_ticket_count,
        ts.budget_ticket_count,
        (ts.luxury_ticket_count::decimal / nullif(ts.total_tickets_sold, 0) * 100)::decimal(5,2) as luxury_ticket_pct,
        (ts.premium_ticket_count::decimal / nullif(ts.total_tickets_sold, 0) * 100)::decimal(5,2) as premium_ticket_pct,

        -- REVENUE MIX
        ts.luxury_revenue,
        ts.premium_revenue,
        ts.mid_tier_revenue,
        ts.budget_revenue,
        (ts.luxury_revenue / nullif(ts.total_revenue, 0) * 100)::decimal(5,2) as luxury_revenue_pct,
        (ts.premium_revenue / nullif(ts.total_revenue, 0) * 100)::decimal(5,2) as premium_revenue_pct,

        -- SOCIAL METRICS
        gs.social_sentiment,
        gs.sentiment_category,
        gs.reddit_posts_count,
        gs.twitter_posts_count,
        (gs.reddit_posts_count + gs.twitter_posts_count) as total_social_posts,

        -- WEATHER
        gs.temperature_f,
        gs.weather_conditions,
        gs.weather_impact,

        -- PROMOTIONS
        gs.has_promotion,
        gs.promotion_name,
        gs.promotion_type,

        -- TEAM PERFORMANCE (SEASON)
        tms.win_pct as season_win_pct,
        tms.home_win_pct as season_home_win_pct,
        tms.avg_points_scored as season_avg_points,
        tms.team_strength,
        tms.offensive_style,

        -- KPI CALCULATIONS
        -- Attendance rate vs capacity
        (gs.capacity_pct / 100.0)::decimal(4,3) as attendance_rate,

        -- Revenue efficiency (revenue per capacity)
        (ts.total_revenue / nullif(gs.capacity, 0))::decimal(10,2) as revenue_per_capacity,

        -- Average spend per ticket sold
        (ts.total_revenue / nullif(ts.total_tickets_sold, 0))::decimal(10,2) as avg_spend_per_ticket,

        -- Performance categories
        case
            when gs.capacity_pct >= 95 then 'Excellent'
            when gs.capacity_pct >= 85 then 'Good'
            when gs.capacity_pct >= 75 then 'Average'
            else 'Below Average'
        end as attendance_performance,

        case
            when ts.avg_ticket_price >= 200 then 'Premium'
            when ts.avg_ticket_price >= 100 then 'Standard'
            else 'Value'
        end as price_point_category,

        -- Success flags
        case when gs.is_win and gs.sellout then 1 else 0 end as win_and_sellout,
        case when gs.has_promotion and gs.capacity_pct >= 90 then 1 else 0 end as successful_promotion,
        case when gs.social_sentiment >= 0.2 and gs.capacity_pct >= 85 then 1 else 0 end as sentiment_drove_attendance

    from game_summary gs
    left join ticket_summary ts on gs.game_id = ts.game_id
    left join team_summary tms on gs.target_team = tms.target_team_key and gs.season = tms.season
),

-- Add rolling metrics for trends
final as (
    select
        *,

        -- Rolling 5-game attendance
        avg(attendance) over (
            partition by target_team
            order by game_date
            rows between 4 preceding and current row
        )::integer as attendance_l5_avg,

        -- Rolling 5-game revenue
        avg(total_revenue) over (
            partition by target_team
            order by game_date
            rows between 4 preceding and current row
        )::decimal(12,2) as revenue_l5_avg,

        -- Rolling 5-game capacity
        avg(capacity_pct) over (
            partition by target_team
            order by game_date
            rows between 4 preceding and current row
        )::decimal(5,2) as capacity_pct_l5_avg,

        -- Trend indicators
        case
            when capacity_pct > lag(capacity_pct, 1) over (partition by target_team order by game_date)
            then 'Improving'
            when capacity_pct < lag(capacity_pct, 1) over (partition by target_team order by game_date)
            then 'Declining'
            else 'Stable'
        end as attendance_trend,

        -- Season-to-date metrics
        avg(capacity_pct) over (
            partition by target_team, season
            order by game_date
            rows between unbounded preceding and current row
        )::decimal(5,2) as season_avg_capacity_pct,

        sum(total_revenue) over (
            partition by target_team, season
            order by game_date
            rows between unbounded preceding and current row
        )::decimal(14,2) as season_total_revenue,

        count(*) over (
            partition by target_team, season
            order by game_date
            rows between unbounded preceding and current row
        ) as games_played_season

    from performance_dashboard
)

select * from final
order by game_date desc
