"""
Reddit RSS feed extractor
NO API KEY REQUIRED - Uses public RSS feeds
Works around Reddit's API restrictions (2024+)
"""

import feedparser
import pandas as pd
from datetime import datetime
from typing import List, Dict
import re
import time

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from etl.utils.logger import setup_logger

logger = setup_logger(__name__)


class RedditRSSExtractor:
    """
    Extract Reddit posts using public RSS feeds (no authentication needed!)

    Reddit provides public RSS feeds for all subreddits:
    - r/bostonceltics: https://www.reddit.com/r/bostonceltics/.rss
    - r/NBASpurs: https://www.reddit.com/r/NBASpurs/.rss

    This bypasses Reddit's API restrictions that require support approval.
    """

    RSS_FEEDS = {
        'bostonceltics': 'https://www.reddit.com/r/bostonceltics/.rss',
        'NBASpurs': 'https://www.reddit.com/r/NBASpurs/.rss',
        'nba': 'https://www.reddit.com/r/nba/.rss'
    }

    def __init__(self):
        self.sentiment_analyzer = SentimentIntensityAnalyzer()

    def fetch_subreddit_rss(self, subreddit: str, limit: int = 100) -> pd.DataFrame:
        """
        Fetch posts from a subreddit RSS feed

        Args:
            subreddit: Subreddit name (without r/)
            limit: Maximum number of posts to fetch (RSS typically returns 25-100)

        Returns:
            DataFrame with posts
        """
        if subreddit not in self.RSS_FEEDS:
            logger.warning(f"No RSS feed configured for r/{subreddit}")
            return pd.DataFrame()

        rss_url = self.RSS_FEEDS[subreddit]

        try:
            logger.info(f"Fetching RSS feed for r/{subreddit}...")

            # Parse RSS feed
            feed = feedparser.parse(rss_url)

            if not feed.entries:
                logger.warning(f"No entries found in RSS feed for r/{subreddit}")
                return pd.DataFrame()

            posts_data = []

            for entry in feed.entries[:limit]:
                # Extract post ID from link
                # Reddit RSS links: https://www.reddit.com/r/sub/comments/post_id/title/
                post_id = self._extract_post_id(entry.link)

                # Parse content
                title = entry.get('title', '')
                content_html = entry.get('content', [{}])[0].get('value', '') if entry.get('content') else ''
                content_text = self._html_to_text(content_html)

                # Determine team mentioned
                team_mentioned = self._detect_team_mention(f"{title} {content_text}")

                # Calculate sentiment
                text_for_sentiment = f"{title} {content_text}"
                sentiment_score = self.sentiment_analyzer.polarity_scores(text_for_sentiment)

                # Parse timestamp
                published = entry.get('published_parsed') or entry.get('updated_parsed')
                if published:
                    created_utc = datetime(*published[:6])
                else:
                    created_utc = datetime.now()

                # Extract author (if available in feed)
                author_match = re.search(r'/u/([^&\s]+)', content_html)
                author = author_match.group(1) if author_match else 'unknown'

                post_dict = {
                    'post_id': post_id,
                    'subreddit': subreddit,
                    'title': title,
                    'body': content_text[:5000],  # Limit body length
                    'author': author,
                    'created_utc': created_utc,
                    'score': None,  # Not available in RSS
                    'upvote_ratio': None,  # Not available in RSS
                    'num_comments': None,  # Not available in RSS
                    'url': entry.link,
                    'is_self': True,  # Assume self post
                    'link_flair_text': None,  # Not available in RSS
                    'team_mentioned': team_mentioned,
                    'sentiment_compound': sentiment_score['compound'],
                    'sentiment_positive': sentiment_score['pos'],
                    'sentiment_negative': sentiment_score['neg'],
                    'sentiment_neutral': sentiment_score['neu'],
                    'raw_json': {
                        'id': post_id,
                        'title': title,
                        'link': entry.link,
                        'published': str(created_utc),
                        'source': 'rss_feed'
                    },
                    'extracted_at': datetime.now()
                }

                posts_data.append(post_dict)

            df = pd.DataFrame(posts_data)
            logger.info(f"Extracted {len(df)} posts from r/{subreddit} RSS feed")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch RSS feed for r/{subreddit}: {e}")
            return pd.DataFrame()

    def extract_all_subreddits(self, limit_per_sub: int = 50) -> pd.DataFrame:
        """
        Extract posts from all configured subreddits

        Args:
            limit_per_sub: Posts to fetch per subreddit

        Returns:
            Combined DataFrame from all subreddits
        """
        all_posts = []

        for subreddit in self.RSS_FEEDS.keys():
            df = self.fetch_subreddit_rss(subreddit, limit=limit_per_sub)
            if not df.empty:
                all_posts.append(df)

            # Be nice to Reddit servers
            time.sleep(1)

        if all_posts:
            combined_df = pd.concat(all_posts, ignore_index=True)
            # Remove duplicates (posts can appear in multiple feeds)
            combined_df = combined_df.drop_duplicates(subset=['post_id'])
            logger.info(f"Total Reddit posts extracted via RSS: {len(combined_df)}")
            return combined_df
        else:
            logger.warning("No Reddit posts extracted from any RSS feed")
            return pd.DataFrame()

    def _extract_post_id(self, url: str) -> str:
        """Extract Reddit post ID from URL"""
        # URL format: https://www.reddit.com/r/sub/comments/POST_ID/title/
        match = re.search(r'/comments/([a-z0-9]+)/', url)
        if match:
            return match.group(1)

        # Fallback: use hash of URL
        return str(hash(url))[:12]

    def _html_to_text(self, html: str) -> str:
        """Convert HTML content to plain text"""
        if not html:
            return ''

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', html)

        # Decode HTML entities
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        text = text.replace('&nbsp;', ' ')

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def _detect_team_mention(self, text: str) -> str:
        """Detect which team is mentioned in text"""
        text_lower = text.lower()

        celtics_keywords = ['celtics', 'boston', 'bos', 'celts', 'jayson tatum', 'jaylen brown', 'celtics']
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


def extract_reddit_rss(limit_per_sub: int = 50) -> pd.DataFrame:
    """
    Convenience function to extract Reddit posts via RSS feeds

    Args:
        limit_per_sub: Posts to fetch per subreddit

    Returns:
        DataFrame with Reddit posts
    """
    extractor = RedditRSSExtractor()
    return extractor.extract_all_subreddits(limit_per_sub)


if __name__ == "__main__":
    # Test RSS extraction
    df = extract_reddit_rss(limit_per_sub=10)
    print(f"\nExtracted {len(df)} posts via RSS")

    if not df.empty:
        print("\nSample posts:")
        print(df[['subreddit', 'title', 'team_mentioned', 'sentiment_compound']].head())

        print("\nSubreddits:", df['subreddit'].unique())
        print("Teams mentioned:", df['team_mentioned'].value_counts())
