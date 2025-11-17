"""
Main ETL orchestrator
Command-line interface for running data extractions
"""

import click
from datetime import datetime, timedelta, date
import sys

from etl.extractors.ticket_extractor import extract_all_ticket_prices
from etl.extractors.attendance_extractor import extract_all_attendance
from etl.extractors.weather_extractor import extract_weather_for_date_range
from etl.extractors.social_extractor import extract_all_social_media
from etl.extractors.nba_extractor import extract_all_nba_schedule
from etl.extractors.promotions_scraper import extract_all_promotions

from etl.loaders.postgres_loader import (
    TicketPriceLoader,
    AttendanceLoader,
    WeatherLoader,
    RedditLoader,
    TwitterLoader,
    ScheduleLoader,
    PromotionsLoader,
    PostgresLoader
)

from etl.utils.logger import setup_logger
from etl.utils.db_connection import test_connection
from etl.utils.validate import EnvironmentValidator
from etl.utils.test_extractors import ExtractorTester

logger = setup_logger(__name__)


@click.group()
def cli():
    """Sports Analytics ETL Pipeline"""
    pass


@cli.command()
def test_db():
    """Test database connection"""
    click.echo("Testing database connection...")
    if test_connection():
        click.echo("✓ Database connection successful!")
        sys.exit(0)
    else:
        click.echo("✗ Database connection failed!")
        sys.exit(1)


@cli.command()
def validate():
    """Validate environment setup and configuration"""
    validator = EnvironmentValidator()
    success = validator.run_all_checks()
    sys.exit(0 if success else 1)


@cli.command()
def test_extractors():
    """Run smoke tests on all data extractors"""
    tester = ExtractorTester()
    results = tester.test_all()

    # Exit code based on critical failures
    failed_count = sum(1 for r in results.values() if r['status'] == 'failed')
    sys.exit(1 if failed_count > 2 else 0)


@cli.command()
@click.option('--lookback-days', default=90, help='Days to look back for historical data')
@click.option('--future-days', default=180, help='Days to look ahead for upcoming events')
def extract_tickets(lookback_days, future_days):
    """Extract ticket pricing data from SeatGeek and Ticketmaster"""
    click.echo(f"Extracting ticket prices ({lookback_days} days back, {future_days} days ahead)...")

    start_time = datetime.now()

    try:
        df = extract_all_ticket_prices(lookback_days, future_days)

        if df.empty:
            click.echo("⚠ No ticket data extracted")
            return

        click.echo(f"✓ Extracted {len(df)} ticket price records")

        # Load to database
        loader = TicketPriceLoader()
        count = loader.load(df)
        click.echo(f"✓ Loaded {count} records to database")

        # Log metadata
        loader.log_extraction_metadata(
            extraction_name='extract_tickets',
            source='seatgeek,ticketmaster',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=count
        )

        click.echo("✓ Ticket extraction completed successfully")

    except Exception as e:
        logger.error(f"Ticket extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--seasons', default='2023-24,2024-25', help='Comma-separated list of seasons')
def extract_attendance(seasons):
    """Extract game attendance data from ESPN and Basketball-Reference"""
    seasons_list = [s.strip() for s in seasons.split(',')]
    click.echo(f"Extracting attendance for seasons: {', '.join(seasons_list)}...")

    start_time = datetime.now()

    try:
        df = extract_all_attendance(seasons=seasons_list)

        if df.empty:
            click.echo("⚠ No attendance data extracted")
            return

        click.echo(f"✓ Extracted {len(df)} attendance records")

        # Load to database
        loader = AttendanceLoader()
        count = loader.load(df)
        click.echo(f"✓ Loaded {count} records to database")

        # Log metadata
        loader.log_extraction_metadata(
            extraction_name='extract_attendance',
            source='espn,basketball_reference',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=count
        )

        click.echo("✓ Attendance extraction completed successfully")

    except Exception as e:
        logger.error(f"Attendance extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--lookback-days', default=365, help='Days to look back')
def extract_weather(lookback_days):
    """Extract weather data from Open-Meteo and Meteostat"""
    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    click.echo(f"Extracting weather from {start_date} to {end_date}...")

    start_time = datetime.now()

    try:
        df = extract_weather_for_date_range(start_date, end_date)

        if df.empty:
            click.echo("⚠ No weather data extracted")
            return

        click.echo(f"✓ Extracted {len(df)} weather records")

        # Load to database
        loader = WeatherLoader()
        count = loader.load(df)
        click.echo(f"✓ Loaded {count} records to database")

        # Log metadata
        loader.log_extraction_metadata(
            extraction_name='extract_weather',
            source='open_meteo,meteostat',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=count
        )

        click.echo("✓ Weather extraction completed successfully")

    except Exception as e:
        logger.error(f"Weather extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--reddit-limit', default=200, help='Posts to fetch from Reddit')
@click.option('--twitter-limit', default=100, help='Tweets to fetch')
@click.option('--days-back', default=7, help='Days to look back')
def extract_social(reddit_limit, twitter_limit, days_back):
    """Extract social media data from Reddit and Twitter"""
    click.echo(f"Extracting social media data ({reddit_limit} Reddit posts, {twitter_limit} tweets, {days_back} days back)...")

    start_time = datetime.now()

    try:
        data = extract_all_social_media(reddit_limit, twitter_limit, days_back)

        reddit_count = 0
        twitter_count = 0

        # Reddit
        df_reddit = data.get('reddit_posts', None)
        if df_reddit is not None and not df_reddit.empty:
            click.echo(f"✓ Extracted {len(df_reddit)} Reddit posts")
            loader = RedditLoader()
            reddit_count = loader.load_posts(df_reddit)
            click.echo(f"✓ Loaded {reddit_count} Reddit posts to database")

        # Twitter
        df_twitter = data.get('twitter_tweets', None)
        if df_twitter is not None and not df_twitter.empty:
            click.echo(f"✓ Extracted {len(df_twitter)} tweets")
            loader = TwitterLoader()
            twitter_count = loader.load(df_twitter)
            click.echo(f"✓ Loaded {twitter_count} tweets to database")

        # Log metadata
        loader = PostgresLoader()
        loader.log_extraction_metadata(
            extraction_name='extract_social',
            source='reddit,twitter',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=reddit_count + twitter_count
        )

        click.echo("✓ Social media extraction completed successfully")

    except Exception as e:
        logger.error(f"Social media extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--seasons', default='2023-24,2024-25', help='Comma-separated list of seasons')
def extract_schedule(seasons):
    """Extract NBA schedule from nba_api and ESPN"""
    seasons_list = [s.strip() for s in seasons.split(',')]
    click.echo(f"Extracting NBA schedule for seasons: {', '.join(seasons_list)}...")

    start_time = datetime.now()

    try:
        df = extract_all_nba_schedule(seasons=seasons_list)

        if df.empty:
            click.echo("⚠ No schedule data extracted")
            return

        click.echo(f"✓ Extracted {len(df)} games")

        # Load to database
        loader = ScheduleLoader()
        count = loader.load_schedule(df)
        click.echo(f"✓ Loaded {count} games to database")

        # Log metadata
        loader.log_extraction_metadata(
            extraction_name='extract_schedule',
            source='nba_api,espn',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=count
        )

        click.echo("✓ Schedule extraction completed successfully")

    except Exception as e:
        logger.error(f"Schedule extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
def extract_promotions():
    """Scrape team promotions from official websites"""
    click.echo("Scraping team promotions...")

    start_time = datetime.now()

    try:
        df = extract_all_promotions()

        if df.empty:
            click.echo("⚠ No promotions data extracted")
            return

        click.echo(f"✓ Scraped {len(df)} promotions")

        # Load to database
        loader = PromotionsLoader()
        count = loader.load(df)
        click.echo(f"✓ Loaded {count} promotions to database")

        # Log metadata
        loader.log_extraction_metadata(
            extraction_name='extract_promotions',
            source='celtics_website,spurs_website',
            start_time=start_time,
            end_time=datetime.now(),
            status='success',
            records_extracted=count
        )

        click.echo("✓ Promotions extraction completed successfully")

    except Exception as e:
        logger.error(f"Promotions extraction failed: {e}")
        click.echo(f"✗ Extraction failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--lookback-days', default=90, help='Days to look back')
@click.option('--future-days', default=180, help='Days to look ahead')
@click.option('--reddit-limit', default=200, help='Reddit posts limit')
@click.option('--twitter-limit', default=100, help='Twitter tweets limit')
def extract_all(lookback_days, future_days, reddit_limit, twitter_limit):
    """Run all extractions sequentially"""
    click.echo("=" * 60)
    click.echo("STARTING FULL ETL EXTRACTION")
    click.echo("=" * 60)

    start_time = datetime.now()
    extraction_summary = {}

    # 1. Tickets
    click.echo("\n[1/6] Extracting ticket prices...")
    try:
        df = extract_all_ticket_prices(lookback_days, future_days)
        if not df.empty:
            loader = TicketPriceLoader()
            count = loader.load(df)
            extraction_summary['tickets'] = {'status': 'success', 'records': count}
            click.echo(f"✓ Tickets: {count} records")
    except Exception as e:
        extraction_summary['tickets'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Tickets failed: {e}")

    # 2. Attendance
    click.echo("\n[2/6] Extracting attendance...")
    try:
        df = extract_all_attendance(seasons=['2023-24', '2024-25'])
        if not df.empty:
            loader = AttendanceLoader()
            count = loader.load(df)
            extraction_summary['attendance'] = {'status': 'success', 'records': count}
            click.echo(f"✓ Attendance: {count} records")
    except Exception as e:
        extraction_summary['attendance'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Attendance failed: {e}")

    # 3. Weather
    click.echo("\n[3/6] Extracting weather...")
    try:
        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days)
        df = extract_weather_for_date_range(start_date, end_date)
        if not df.empty:
            loader = WeatherLoader()
            count = loader.load(df)
            extraction_summary['weather'] = {'status': 'success', 'records': count}
            click.echo(f"✓ Weather: {count} records")
    except Exception as e:
        extraction_summary['weather'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Weather failed: {e}")

    # 4. Social Media
    click.echo("\n[4/6] Extracting social media...")
    try:
        data = extract_all_social_media(reddit_limit, twitter_limit, 7)
        total_count = 0

        if data.get('reddit_posts') is not None and not data['reddit_posts'].empty:
            loader = RedditLoader()
            count = loader.load_posts(data['reddit_posts'])
            total_count += count

        if data.get('twitter_tweets') is not None and not data['twitter_tweets'].empty:
            loader = TwitterLoader()
            count = loader.load(data['twitter_tweets'])
            total_count += count

        extraction_summary['social'] = {'status': 'success', 'records': total_count}
        click.echo(f"✓ Social Media: {total_count} records")
    except Exception as e:
        extraction_summary['social'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Social Media failed: {e}")

    # 5. NBA Schedule
    click.echo("\n[5/6] Extracting NBA schedule...")
    try:
        df = extract_all_nba_schedule(seasons=['2023-24', '2024-25'])
        if not df.empty:
            loader = ScheduleLoader()
            count = loader.load_schedule(df)
            extraction_summary['schedule'] = {'status': 'success', 'records': count}
            click.echo(f"✓ Schedule: {count} records")
    except Exception as e:
        extraction_summary['schedule'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Schedule failed: {e}")

    # 6. Promotions
    click.echo("\n[6/6] Extracting promotions...")
    try:
        df = extract_all_promotions()
        if not df.empty:
            loader = PromotionsLoader()
            count = loader.load(df)
            extraction_summary['promotions'] = {'status': 'success', 'records': count}
            click.echo(f"✓ Promotions: {count} records")
    except Exception as e:
        extraction_summary['promotions'] = {'status': 'failed', 'error': str(e)}
        click.echo(f"✗ Promotions failed: {e}")

    # Summary
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    click.echo("\n" + "=" * 60)
    click.echo("EXTRACTION SUMMARY")
    click.echo("=" * 60)

    total_records = sum(
        item['records'] for item in extraction_summary.values()
        if item['status'] == 'success'
    )

    successful = sum(1 for item in extraction_summary.values() if item['status'] == 'success')
    failed = sum(1 for item in extraction_summary.values() if item['status'] == 'failed')

    for source, result in extraction_summary.items():
        status_icon = "✓" if result['status'] == 'success' else "✗"
        if result['status'] == 'success':
            click.echo(f"{status_icon} {source.capitalize()}: {result['records']} records")
        else:
            click.echo(f"{status_icon} {source.capitalize()}: FAILED - {result.get('error', 'Unknown error')}")

    click.echo(f"\nTotal: {total_records} records extracted")
    click.echo(f"Duration: {duration:.2f} seconds")
    click.echo(f"Success: {successful}/6 | Failed: {failed}/6")
    click.echo("=" * 60)


if __name__ == '__main__':
    cli()
