"""
Environment validation utilities
Check that all prerequisites are met before running ETL
"""

import os
import sys
from typing import Dict, List, Tuple
from colorama import Fore, Style, init

from etl.utils.config import (
    get_database_config,
    get_ticketing_config,
    get_weather_config,
    get_social_config,
    get_nba_config,
    get_datadog_config
)
from etl.utils.db_connection import test_connection
from etl.utils.logger import setup_logger

# Initialize colorama for colored output
init(autoreset=True)

logger = setup_logger(__name__)


class EnvironmentValidator:
    """Validate environment setup and configuration"""

    def __init__(self):
        self.issues = []
        self.warnings = []
        self.successes = []

    def run_all_checks(self) -> bool:
        """
        Run all validation checks

        Returns:
            True if all critical checks pass, False otherwise
        """
        print(f"\n{Fore.CYAN}{'=' * 70}")
        print(f"{Fore.CYAN}SPORTS ANALYTICS PIPELINE - ENVIRONMENT VALIDATION")
        print(f"{Fore.CYAN}{'=' * 70}\n")

        checks = [
            ("Environment File", self.check_env_file),
            ("Python Dependencies", self.check_dependencies),
            ("Database Connection", self.check_database),
            ("Database Schemas", self.check_schemas),
            ("API Credentials - Weather", self.check_weather_apis),
            ("API Credentials - NBA", self.check_nba_apis),
            ("API Credentials - Social Media", self.check_social_apis),
            ("API Credentials - Ticketing", self.check_ticketing_apis),
            ("API Credentials - Monitoring", self.check_monitoring),
        ]

        for check_name, check_func in checks:
            self._run_check(check_name, check_func)

        self._print_summary()

        return len(self.issues) == 0

    def _run_check(self, name: str, check_func):
        """Run a single check and collect results"""
        try:
            check_func()
        except Exception as e:
            self.issues.append(f"{name}: {str(e)}")
            print(f"{Fore.RED}✗ {name}: FAILED - {str(e)}")

    def check_env_file(self):
        """Check if .env file exists"""
        if not os.path.exists('.env'):
            self.issues.append(".env file not found")
            print(f"{Fore.RED}✗ .env file: NOT FOUND")
            print(f"{Fore.YELLOW}  → Run: cp .env.template .env")
            raise Exception(".env file missing")
        else:
            self.successes.append(".env file exists")
            print(f"{Fore.GREEN}✓ .env file: FOUND")

    def check_dependencies(self):
        """Check critical Python dependencies"""
        required_packages = [
            'pandas', 'requests', 'sqlalchemy', 'psycopg2',
            'praw', 'vaderSentiment', 'meteostat',
            'nba_api', 'basketball_reference_scraper',
            'beautifulsoup4', 'playwright', 'click'
        ]

        missing = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing.append(package)

        if missing:
            self.issues.append(f"Missing packages: {', '.join(missing)}")
            print(f"{Fore.RED}✗ Python Dependencies: MISSING")
            print(f"{Fore.YELLOW}  → Missing: {', '.join(missing)}")
            print(f"{Fore.YELLOW}  → Run: pip install -r requirements.txt")
            raise Exception(f"Missing dependencies: {missing}")
        else:
            self.successes.append("All Python dependencies installed")
            print(f"{Fore.GREEN}✓ Python Dependencies: OK")

    def check_database(self):
        """Check database connection"""
        if test_connection():
            self.successes.append("Database connection successful")
            print(f"{Fore.GREEN}✓ Database Connection: OK")
        else:
            self.issues.append("Cannot connect to database")
            print(f"{Fore.RED}✗ Database Connection: FAILED")
            print(f"{Fore.YELLOW}  → Check PostgreSQL is running: make up")
            print(f"{Fore.YELLOW}  → Verify DATABASE_URL in .env")
            raise Exception("Database connection failed")

    def check_schemas(self):
        """Check if all required schemas exist"""
        from etl.utils.db_connection import get_db_cursor

        required_schemas = ['raw', 'staging', 'core', 'features', 'marts', 'ml']

        try:
            with get_db_cursor() as cursor:
                cursor.execute("""
                    SELECT schema_name
                    FROM information_schema.schemata
                    WHERE schema_name IN %s
                """, (tuple(required_schemas),))

                existing_schemas = [row[0] for row in cursor.fetchall()]

            missing_schemas = set(required_schemas) - set(existing_schemas)

            if missing_schemas:
                self.issues.append(f"Missing schemas: {', '.join(missing_schemas)}")
                print(f"{Fore.RED}✗ Database Schemas: MISSING")
                print(f"{Fore.YELLOW}  → Missing: {', '.join(missing_schemas)}")
                print(f"{Fore.YELLOW}  → Run: make db-init")
                raise Exception(f"Missing schemas: {missing_schemas}")
            else:
                self.successes.append("All database schemas exist")
                print(f"{Fore.GREEN}✓ Database Schemas: OK ({len(existing_schemas)}/6)")

        except Exception as e:
            if "Missing schemas" not in str(e):
                self.issues.append(f"Schema check failed: {str(e)}")
                print(f"{Fore.RED}✗ Database Schemas: ERROR - {str(e)}")
                raise

    def check_weather_apis(self):
        """Check weather API configuration"""
        config = get_weather_config()

        # Open-Meteo and Meteostat don't need API keys!
        if config.open_meteo_enabled or config.meteostat_enabled:
            self.successes.append("Weather APIs configured (FREE - no keys needed)")
            print(f"{Fore.GREEN}✓ Weather APIs: OK (Open-Meteo & Meteostat - FREE)")
        else:
            self.warnings.append("All weather APIs disabled")
            print(f"{Fore.YELLOW}⚠ Weather APIs: DISABLED")

        # NOAA is optional
        if config.noaa_api_token:
            print(f"{Fore.GREEN}  + NOAA API: CONFIGURED (optional)")
        else:
            print(f"{Fore.YELLOW}  - NOAA API: NOT CONFIGURED (optional)")

    def check_nba_apis(self):
        """Check NBA API configuration"""
        config = get_nba_config()

        # nba_api and ESPN don't need API keys!
        if config.nba_api_enabled or config.espn_api_enabled:
            self.successes.append("NBA APIs configured (FREE - no keys needed)")
            print(f"{Fore.GREEN}✓ NBA APIs: OK (nba_api & ESPN - FREE)")
        else:
            self.warnings.append("All NBA APIs disabled")
            print(f"{Fore.YELLOW}⚠ NBA APIs: DISABLED")

        # balldontlie is optional
        if config.balldontlie_api_key:
            print(f"{Fore.GREEN}  + balldontlie API: CONFIGURED (optional)")
        else:
            print(f"{Fore.YELLOW}  - balldontlie API: NOT CONFIGURED (optional)")

    def check_social_apis(self):
        """Check social media API configuration"""
        config = get_social_config()

        # Reddit - RSS feeds work by default (no API needed)
        if config.reddit_client_id and config.reddit_client_secret:
            self.successes.append("Reddit API configured")
            print(f"{Fore.GREEN}✓ Reddit: API CONFIGURED (optional)")
        else:
            self.successes.append("Reddit RSS feeds available")
            print(f"{Fore.GREEN}✓ Reddit: RSS FEEDS AVAILABLE (no API key required)")
            print(f"{Fore.CYAN}  ℹ Reddit API is optional - RSS feeds work automatically")
            print(f"{Fore.CYAN}  ℹ For full API: Request approval at https://support.reddithelp.com/hc/en-us/requests/new?ticket_form_id=14868593862164")

        # Twitter
        if config.twitter_enabled:
            print(f"{Fore.GREEN}✓ Twitter: ENABLED")
        else:
            print(f"{Fore.YELLOW}⚠ Twitter: DISABLED (requires manual account setup)")
            print(f"{Fore.YELLOW}  → Optional: See https://github.com/vladkens/twscrape")

    def check_ticketing_apis(self):
        """Check ticketing API configuration"""
        config = get_ticketing_config()

        # SeatGeek
        if config.seatgeek_client_id and config.seatgeek_client_secret:
            self.successes.append("SeatGeek API configured")
            print(f"{Fore.GREEN}✓ SeatGeek API: CONFIGURED")
        else:
            self.warnings.append("SeatGeek API not configured")
            print(f"{Fore.YELLOW}⚠ SeatGeek API: NOT CONFIGURED")
            print(f"{Fore.YELLOW}  → Sign up: https://seatgeek.com/account/develop")
            print(f"{Fore.YELLOW}  → Set SEATGEEK_CLIENT_ID and SEATGEEK_CLIENT_SECRET in .env")

        # Ticketmaster
        if config.ticketmaster_api_key:
            self.successes.append("Ticketmaster API configured")
            print(f"{Fore.GREEN}✓ Ticketmaster API: CONFIGURED")
        else:
            self.warnings.append("Ticketmaster API not configured")
            print(f"{Fore.YELLOW}⚠ Ticketmaster API: NOT CONFIGURED")
            print(f"{Fore.YELLOW}  → Sign up: https://developer.ticketmaster.com")
            print(f"{Fore.YELLOW}  → Set TICKETMASTER_API_KEY in .env")

    def check_monitoring(self):
        """Check monitoring configuration"""
        config = get_datadog_config()

        if config.enabled and config.api_key:
            self.successes.append("Datadog monitoring configured")
            print(f"{Fore.GREEN}✓ Datadog: CONFIGURED")
        else:
            print(f"{Fore.YELLOW}⚠ Datadog: NOT CONFIGURED (optional)")
            print(f"{Fore.YELLOW}  → Optional: https://www.datadoghq.com")

    def _print_summary(self):
        """Print validation summary"""
        print(f"\n{Fore.CYAN}{'=' * 70}")
        print(f"{Fore.CYAN}VALIDATION SUMMARY")
        print(f"{Fore.CYAN}{'=' * 70}\n")

        print(f"{Fore.GREEN}✓ Successes: {len(self.successes)}")
        print(f"{Fore.YELLOW}⚠ Warnings: {len(self.warnings)}")
        print(f"{Fore.RED}✗ Critical Issues: {len(self.issues)}\n")

        if self.issues:
            print(f"{Fore.RED}CRITICAL ISSUES:")
            for issue in self.issues:
                print(f"{Fore.RED}  • {issue}")
            print()

        if self.warnings:
            print(f"{Fore.YELLOW}WARNINGS (Non-blocking):")
            for warning in self.warnings:
                print(f"{Fore.YELLOW}  • {warning}")
            print()

        print(f"{Fore.CYAN}{'=' * 70}\n")

        if len(self.issues) == 0:
            print(f"{Fore.GREEN}✅ ENVIRONMENT READY!")
            print(f"{Fore.GREEN}   You can run: python -m etl.main extract-all\n")
            return True
        else:
            print(f"{Fore.RED}❌ ENVIRONMENT NOT READY")
            print(f"{Fore.RED}   Fix critical issues above before running ETL\n")
            return False


def main():
    """Run validation from command line"""
    validator = EnvironmentValidator()
    success = validator.run_all_checks()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
