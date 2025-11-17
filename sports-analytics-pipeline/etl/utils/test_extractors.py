"""
Test runner for all data extractors
Smoke tests with minimal data to verify functionality
"""

import sys
from datetime import datetime, date, timedelta
from typing import Dict, List, Tuple
from colorama import Fore, Style, init
import pandas as pd

from etl.extractors.ticket_extractor import extract_all_ticket_prices
from etl.extractors.attendance_extractor import extract_all_attendance
from etl.extractors.weather_extractor import extract_weather_for_date_range
from etl.extractors.social_extractor import extract_all_social_media
from etl.extractors.nba_extractor import extract_all_nba_schedule
from etl.extractors.promotions_scraper import extract_all_promotions

from etl.utils.logger import setup_logger

# Initialize colorama
init(autoreset=True)

logger = setup_logger(__name__)


class ExtractorTester:
    """Test all extractors with minimal data"""

    def __init__(self):
        self.results = {}
        self.total_records = 0

    def test_all(self) -> Dict:
        """Run all extractor tests"""
        print(f"\n{Fore.CYAN}{'=' * 70}")
        print(f"{Fore.CYAN}EXTRACTOR SMOKE TESTS")
        print(f"{Fore.CYAN}Testing with minimal data to verify functionality")
        print(f"{Fore.CYAN}{'=' * 70}\n")

        tests = [
            ("Weather (Open-Meteo/Meteostat)", self.test_weather, True),
            ("NBA Schedule (nba_api/ESPN)", self.test_nba_schedule, True),
            ("Attendance (Basketball-Reference)", self.test_attendance, True),
            ("Promotions (Web Scraping)", self.test_promotions, True),
            ("Social Media (Reddit/Twitter)", self.test_social, False),  # Requires API
            ("Ticket Pricing (SeatGeek/Ticketmaster)", self.test_tickets, False),  # Requires API
        ]

        for test_name, test_func, no_api_required in tests:
            self._run_test(test_name, test_func, no_api_required)

        self._print_summary()

        return self.results

    def _run_test(self, name: str, test_func, no_api_required: bool):
        """Run a single test"""
        api_label = f"{Fore.GREEN}[NO API KEY NEEDED]" if no_api_required else f"{Fore.YELLOW}[API KEY REQUIRED]"
        print(f"\n{api_label} Testing: {name}")
        print(f"{Fore.CYAN}{'-' * 70}")

        start_time = datetime.now()

        try:
            record_count = test_func()
            duration = (datetime.now() - start_time).total_seconds()

            if record_count > 0:
                self.results[name] = {
                    'status': 'success',
                    'records': record_count,
                    'duration': duration,
                    'error': None
                }
                self.total_records += record_count
                print(f"{Fore.GREEN}✓ SUCCESS: Extracted {record_count} records in {duration:.2f}s")
            else:
                self.results[name] = {
                    'status': 'warning',
                    'records': 0,
                    'duration': duration,
                    'error': 'No data returned (might be expected)'
                }
                print(f"{Fore.YELLOW}⚠ WARNING: No data extracted (check if API is configured)")

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            self.results[name] = {
                'status': 'failed',
                'records': 0,
                'duration': duration,
                'error': str(e)
            }
            print(f"{Fore.RED}✗ FAILED: {str(e)}")

    def test_weather(self) -> int:
        """Test weather extraction"""
        end_date = date.today()
        start_date = end_date - timedelta(days=3)  # Only 3 days

        print(f"  Fetching weather for {start_date} to {end_date}...")

        df = extract_weather_for_date_range(start_date, end_date, use_open_meteo=True)

        if not df.empty:
            print(f"  Locations: {df['location_name'].unique().tolist()}")
            print(f"  Date range: {df['weather_date'].min()} to {df['weather_date'].max()}")

        return len(df)

    def test_nba_schedule(self) -> int:
        """Test NBA schedule extraction"""
        print(f"  Fetching schedule for 2023-24 season...")

        df = extract_all_nba_schedule(seasons=['2023-24'])

        if not df.empty:
            print(f"  Teams: {df['home_team_name'].unique()[:3].tolist()}...")
            print(f"  Total games: {len(df)}")

        return len(df)

    def test_attendance(self) -> int:
        """Test attendance extraction"""
        print(f"  Fetching attendance for 2023-24 season...")

        df = extract_all_attendance(seasons=['2023-24'])

        if not df.empty:
            print(f"  Teams: {df['team_name'].unique().tolist()}")
            print(f"  Games with attendance data: {len(df)}")

        return len(df)

    def test_promotions(self) -> int:
        """Test promotions scraping"""
        print(f"  Scraping Celtics and Spurs promotions...")

        df = extract_all_promotions()

        if not df.empty:
            print(f"  Teams: {df['team_name'].unique().tolist()}")
            print(f"  Promotions found: {len(df)}")

        return len(df)

    def test_social(self) -> int:
        """Test social media extraction"""
        print(f"  Fetching 5 posts from Reddit, 0 from Twitter...")

        data = extract_all_social_media(reddit_limit=5, twitter_limit=0, days_back=3)

        total = 0
        if 'reddit_posts' in data and data['reddit_posts'] is not None:
            reddit_count = len(data['reddit_posts'])
            total += reddit_count
            if reddit_count > 0:
                print(f"  Reddit posts: {reddit_count}")
                print(f"  Subreddits: {data['reddit_posts']['subreddit'].unique().tolist()}")

        return total

    def test_tickets(self) -> int:
        """Test ticket pricing extraction"""
        print(f"  Fetching ticket prices (30 days back, 30 days forward)...")

        df = extract_all_ticket_prices(lookback_days=30, future_days=30)

        if not df.empty:
            print(f"  Sources: {df['source'].unique().tolist()}")
            print(f"  Teams: {df['team_name'].unique().tolist()}")

        return len(df)

    def _print_summary(self):
        """Print test summary"""
        print(f"\n{Fore.CYAN}{'=' * 70}")
        print(f"{Fore.CYAN}TEST SUMMARY")
        print(f"{Fore.CYAN}{'=' * 70}\n")

        successful = sum(1 for r in self.results.values() if r['status'] == 'success')
        warnings = sum(1 for r in self.results.values() if r['status'] == 'warning')
        failed = sum(1 for r in self.results.values() if r['status'] == 'failed')

        print(f"{Fore.GREEN}✓ Successful: {successful}/6")
        print(f"{Fore.YELLOW}⚠ Warnings: {warnings}/6")
        print(f"{Fore.RED}✗ Failed: {failed}/6")
        print(f"\nTotal records extracted: {self.total_records}\n")

        # Detailed results
        for name, result in self.results.items():
            if result['status'] == 'success':
                print(f"{Fore.GREEN}✓ {name}: {result['records']} records ({result['duration']:.2f}s)")
            elif result['status'] == 'warning':
                print(f"{Fore.YELLOW}⚠ {name}: {result['error']}")
            else:
                print(f"{Fore.RED}✗ {name}: {result['error']}")

        print(f"\n{Fore.CYAN}{'=' * 70}\n")

        # Recommendations
        if failed > 0 or warnings > 0:
            print(f"{Fore.YELLOW}RECOMMENDATIONS:\n")

            if any('Reddit' in name or 'Social' in name for name, r in self.results.items() if r['status'] in ['failed', 'warning']):
                print(f"{Fore.YELLOW}  • Reddit API: Sign up at https://www.reddit.com/prefs/apps")
                print(f"{Fore.YELLOW}    Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env\n")

            if any('Ticket' in name for name, r in self.results.items() if r['status'] in ['failed', 'warning']):
                print(f"{Fore.YELLOW}  • SeatGeek API: Sign up at https://seatgeek.com/account/develop")
                print(f"{Fore.YELLOW}  • Ticketmaster API: Sign up at https://developer.ticketmaster.com")
                print(f"{Fore.YELLOW}    Set API keys in .env\n")

        if successful >= 4:
            print(f"{Fore.GREEN}✅ PIPELINE IS FUNCTIONAL!")
            print(f"{Fore.GREEN}   {successful} extractors working, {self.total_records} records extracted")
            print(f"{Fore.GREEN}   You can run: python -m etl.main extract-all\n")
        else:
            print(f"{Fore.RED}⚠️  SOME EXTRACTORS NEED ATTENTION")
            print(f"{Fore.RED}   Fix failed extractors or configure API credentials\n")


def main():
    """Run extractor tests from command line"""
    tester = ExtractorTester()
    results = tester.test_all()

    # Exit code based on critical failures (not warnings)
    failed_count = sum(1 for r in results.values() if r['status'] == 'failed')
    sys.exit(1 if failed_count > 2 else 0)  # Allow up to 2 failures (API keys not configured)


if __name__ == "__main__":
    main()
