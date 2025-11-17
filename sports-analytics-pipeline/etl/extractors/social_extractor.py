"""
Social media data extractor
Fetches posts and sentiment from Reddit and Twitter

NOTE: Reddit API access is restricted as of 2024. This module will:
1. Try Reddit API (PRAW) if credentials are configured
2. Fall back to Reddit RSS feeds (no authentication needed) if PRAW unavailable
"""

import praw
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from etl.utils.config import get_social_config, get_team_config
from etl.utils.rate_limiter import reddit_limiter
from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import RedditLoader, TwitterLoader

# Import RSS extractor as fallback
try:
    from etl.extractors.reddit_rss_extractor import extract_reddit_rss
    RSS_AVAILABLE = True
except ImportError:
    RSS_AVAILABLE = False
    logger.warning("Reddit RSS extractor not available")

logger = setup_logger(__name__)


class RedditExtractor:
    """
    Reddit data extractor using PRAW
    Documentation: https://praw.readthedocs.io/
    """

    def __init__(self):
        self.config = get_social_config()
        self.team_config = get_team_config()
        self.sentiment_analyzer = SentimentIntensityAnalyzer()

        # Initialize PRAW
        if not self.config.reddit_client_id or not self.config.reddit_client_secret:
            logger.warning("Reddit credentials not configured. Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env")
            self.enabled = False
            self.reddit = None
        else:
            try:
                self.reddit = praw.Reddit(
                    client_id=self.config.reddit_client_id,
                    client_secret=self.config.reddit_client_secret,
                    user_agent=self.config.reddit_user_agent
                )
                self.enabled = True
                logger.info("Reddit API client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Reddit client: {e}")
                self.enabled = False
                self.reddit = None

    @reddit_limiter
    def get_subreddit_posts(
        self,
        subreddit_name: str,
        limit: int = 100,
        time_filter: str = "week",
        sort_by: str = "hot"
    ) -> pd.DataFrame:
        """
        Fetch posts from a subreddit

        Args:
            subreddit_name: Name of subreddit
            limit: Number of posts to fetch
            time_filter: 'hour', 'day', 'week', 'month', 'year', 'all'
            sort_by: 'hot', 'new', 'top', 'rising'

        Returns:
            DataFrame with posts
        """
        if not self.enabled:
            logger.warning("Reddit extraction skipped (credentials not configured)")
            return pd.DataFrame()

        try:
            subreddit = self.reddit.subreddit(subreddit_name)

            # Get posts based on sort
            if sort_by == "hot":
                submissions = subreddit.hot(limit=limit)
            elif sort_by == "new":
                submissions = subreddit.new(limit=limit)
            elif sort_by == "top":
                submissions = subreddit.top(time_filter=time_filter, limit=limit)
            elif sort_by == "rising":
                submissions = subreddit.rising(limit=limit)
            else:
                submissions = subreddit.hot(limit=limit)

            posts_data = []

            for submission in submissions:
                # Determine which team is mentioned
                team_mentioned = self._detect_team_mention(submission.title + " " + (submission.selftext or ""))

                # Calculate sentiment
                text_for_sentiment = f"{submission.title} {submission.selftext or ''}"
                sentiment_score = self.sentiment_analyzer.polarity_scores(text_for_sentiment)

                post_dict = {
                    'post_id': submission.id,
                    'subreddit': submission.subreddit.display_name,
                    'title': submission.title,
                    'body': submission.selftext,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'created_utc': datetime.fromtimestamp(submission.created_utc),
                    'score': submission.score,
                    'upvote_ratio': submission.upvote_ratio,
                    'num_comments': submission.num_comments,
                    'url': submission.url,
                    'is_self': submission.is_self,
                    'link_flair_text': submission.link_flair_text,
                    'team_mentioned': team_mentioned,
                    'sentiment_compound': sentiment_score['compound'],
                    'sentiment_positive': sentiment_score['pos'],
                    'sentiment_negative': sentiment_score['neg'],
                    'sentiment_neutral': sentiment_score['neu'],
                    'raw_json': {
                        'id': submission.id,
                        'title': submission.title,
                        'selftext': submission.selftext,
                        'score': submission.score,
                        'created_utc': submission.created_utc
                    },
                    'extracted_at': datetime.now()
                }

                posts_data.append(post_dict)

            df = pd.DataFrame(posts_data)
            logger.info(f"Extracted {len(df)} posts from r/{subreddit_name}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch posts from r/{subreddit_name}: {e}")
            return pd.DataFrame()

    def extract_team_subreddits(
        self,
        limit_per_sub: int = 100,
        time_filter: str = "week"
    ) -> pd.DataFrame:
        """
        Extract posts from Celtics and Spurs subreddits

        Tries Reddit API (PRAW) first, falls back to RSS feeds if unavailable.

        Args:
            limit_per_sub: Posts to fetch per subreddit
            time_filter: Time filter for top posts

        Returns:
            Combined DataFrame
        """
        if not self.enabled:
            logger.warning("Reddit API not configured, trying RSS feeds...")
            return self._extract_via_rss(limit_per_sub)

        try:
            subreddits = ['bostonceltics', 'NBASpurs', 'nba']
            all_posts = []

            for sub in subreddits:
                # Get hot posts
                df_hot = self.get_subreddit_posts(sub, limit=limit_per_sub//2, sort_by='hot')
                if not df_hot.empty:
                    all_posts.append(df_hot)

                # Get top posts
                df_top = self.get_subreddit_posts(sub, limit=limit_per_sub//2, time_filter=time_filter, sort_by='top')
                if not df_top.empty:
                    all_posts.append(df_top)

            if all_posts:
                combined_df = pd.concat(all_posts, ignore_index=True)
                # Remove duplicates
                combined_df = combined_df.drop_duplicates(subset=['post_id'])
                logger.info(f"Total Reddit posts extracted via API: {len(combined_df)}")
                return combined_df
            else:
                logger.warning("No data from Reddit API, trying RSS feeds...")
                return self._extract_via_rss(limit_per_sub)

        except Exception as e:
            logger.error(f"Reddit API extraction failed: {e}")
            logger.info("Falling back to RSS feeds...")
            return self._extract_via_rss(limit_per_sub)

    def _extract_via_rss(self, limit_per_sub: int) -> pd.DataFrame:
        """
        Extract Reddit posts via RSS feeds (fallback method)
        No API credentials needed!
        """
        if not RSS_AVAILABLE:
            logger.error("Reddit RSS extractor not available and API failed")
            return pd.DataFrame()

        try:
            logger.info("Using Reddit RSS feeds (no API key required)")
            df = extract_reddit_rss(limit_per_sub=limit_per_sub)
            if not df.empty:
                logger.info(f"Extracted {len(df)} posts via RSS feeds")
            return df
        except Exception as e:
            logger.error(f"RSS feed extraction failed: {e}")
            return pd.DataFrame()

    def _detect_team_mention(self, text: str) -> str:
        """Detect which team is mentioned in text"""
        text_lower = text.lower()

        celtics_keywords = ['celtics', 'boston', 'bos', 'celts', 'jayson tatum', 'jaylen brown']
        spurs_keywords = ['spurs', 'san antonio', 'sas', 'victor wembanyama', 'wemby', 'pop', 'popovich']

        celtics_mentioned = any(keyword in text_lower for keyword in celtics_keywords)
        spurs_mentioned = any(keyword in text_lower for keyword in spurs_keywords)

        if celtics_mentioned and spurs_mentioned:
            return 'both'
        elif celtics_mentioned:
            return 'celtics'
        elif spurs_mentioned:
            return 'spurs'
        else:
            return 'none'


class TwitterExtractor:
    """
    Twitter/X data extractor using twscrape
    Documentation: https://github.com/vladkens/twscrape
    """

    def __init__(self):
        self.config = get_social_config()
        self.team_config = get_team_config()
        self.sentiment_analyzer = SentimentIntensityAnalyzer()

        if not self.config.twitter_enabled:
            logger.warning("Twitter extraction disabled in config")
            self.enabled = False
        else:
            try:
                # twscrape requires account setup - this is a placeholder
                # Users need to set up accounts manually
                logger.info("Twitter extraction enabled (requires manual account setup)")
                self.enabled = True
            except Exception as e:
                logger.error(f"Failed to initialize Twitter client: {e}")
                self.enabled = False

    def search_tweets(
        self,
        query: str,
        limit: int = 100,
        since_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Search for tweets (placeholder - requires twscrape setup)

        Args:
            query: Search query
            limit: Number of tweets
            since_date: Only tweets after this date

        Returns:
            DataFrame with tweets
        """
        if not self.enabled:
            logger.warning("Twitter extraction skipped (not enabled or not configured)")
            return pd.DataFrame()

        # This is a placeholder implementation
        # In production, you would use twscrape here:
        #
        # from twscrape import API, gather
        # api = API()
        # tweets = await gather(api.search(query, limit=limit))
        #
        # For now, we'll return empty DataFrame with correct schema

        logger.warning("Twitter extraction is a placeholder - configure twscrape to enable")

        return pd.DataFrame(columns=[
            'tweet_id', 'author_id', 'author_username', 'text', 'created_at',
            'like_count', 'retweet_count', 'reply_count', 'quote_count',
            'hashtags', 'mentions', 'team_mentioned', 'sentiment_compound',
            'raw_json', 'extracted_at'
        ])

    def extract_team_tweets(
        self,
        limit_per_team: int = 100,
        days_back: int = 7
    ) -> pd.DataFrame:
        """
        Extract tweets about Celtics and Spurs

        Args:
            limit_per_team: Tweets per team
            days_back: Days to look back

        Returns:
            Combined DataFrame
        """
        if not self.enabled:
            return pd.DataFrame()

        since_date = datetime.now() - timedelta(days=days_back)

        queries = [
            '#Celtics OR #BostonCeltics OR "Boston Celtics"',
            '#Spurs OR #GoSpursGo OR "San Antonio Spurs"'
        ]

        all_tweets = []

        for query in queries:
            df = self.search_tweets(query, limit=limit_per_team, since_date=since_date)
            if not df.empty:
                all_tweets.append(df)

        if all_tweets:
            combined_df = pd.concat(all_tweets, ignore_index=True)
            combined_df = combined_df.drop_duplicates(subset=['tweet_id'])
            logger.info(f"Total tweets extracted: {len(combined_df)}")
            return combined_df
        else:
            return pd.DataFrame()


def extract_all_social_media(
    reddit_limit: int = 200,
    twitter_limit: int = 100,
    days_back: int = 7
) -> Dict[str, pd.DataFrame]:
    """
    Extract data from all social media sources

    Args:
        reddit_limit: Posts to fetch from Reddit
        twitter_limit: Tweets to fetch
        days_back: Days to look back

    Returns:
        Dict with 'reddit_posts' and 'twitter_tweets' DataFrames
    """
    results = {}

    # Reddit
    try:
        reddit = RedditExtractor()
        df_reddit = reddit.extract_team_subreddits(limit_per_sub=reddit_limit, time_filter='week')
        results['reddit_posts'] = df_reddit
        logger.info(f"Reddit: {len(df_reddit)} posts")
    except Exception as e:
        logger.error(f"Reddit extraction failed: {e}")
        results['reddit_posts'] = pd.DataFrame()

    # Twitter
    try:
        twitter = TwitterExtractor()
        df_twitter = twitter.extract_team_tweets(limit_per_team=twitter_limit, days_back=days_back)
        results['twitter_tweets'] = df_twitter
        logger.info(f"Twitter: {len(df_twitter)} tweets")
    except Exception as e:
        logger.error(f"Twitter extraction failed: {e}")
        results['twitter_tweets'] = pd.DataFrame()

    return results


if __name__ == "__main__":
    # Test extraction
    data = extract_all_social_media(reddit_limit=50, twitter_limit=50, days_back=7)

    # Reddit
    df_reddit = data['reddit_posts']
    print(f"\nReddit: {len(df_reddit)} posts")
    if not df_reddit.empty:
        print(df_reddit[['subreddit', 'title', 'team_mentioned', 'sentiment_compound']].head())

        # Load to database
        loader = RedditLoader()
        count = loader.load_posts(df_reddit)
        print(f"Loaded {count} Reddit posts to database")

    # Twitter
    df_twitter = data['twitter_tweets']
    print(f"\nTwitter: {len(df_twitter)} tweets")
    if not df_twitter.empty:
        loader = TwitterLoader()
        count = loader.load(df_twitter)
        print(f"Loaded {count} tweets to database")
