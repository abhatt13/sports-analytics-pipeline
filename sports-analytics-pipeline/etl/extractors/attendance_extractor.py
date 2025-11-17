"""
Game attendance data extractor
Fetches attendance data from ESPN and Basketball-Reference
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import time

# Lazy import for basketball-reference-scraper (it initializes Chrome on import)
# from basketball_reference_scraper.seasons import get_schedule
# from basketball_reference_scraper.teams import get_roster_stats

from etl.utils.config import get_team_config, get_etl_config
from etl.utils.rate_limiter import basketball_ref_limiter
from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import AttendanceLoader

logger = setup_logger(__name__)


class ESPNAttendanceExtractor:
    """
    Extract attendance data from ESPN
    URL: https://www.espn.com/nba/attendance
    """

    ATTENDANCE_URL = "https://www.espn.com/nba/attendance"

    def __init__(self):
        self.team_config = get_team_config()

    def extract_current_season_attendance(self) -> pd.DataFrame:
        """
        Scrape current season attendance from ESPN

        Returns:
            DataFrame with team attendance data
        """
        try:
            # Use pandas to read HTML tables directly
            tables = pd.read_html(self.ATTENDANCE_URL)

            if not tables:
                logger.warning("No attendance tables found on ESPN page")
                return pd.DataFrame()

            # ESPN attendance page has one main table
            df = tables[0]

            # Clean column names
            df.columns = ['rank', 'team', 'games', 'total_attendance', 'avg_attendance', 'pct_capacity']

            # Filter for our teams
            celtics_df = df[df['team'].str.contains('Celtics', case=False, na=False)].copy()
            spurs_df = df[df['team'].str.contains('Spurs', case=False, na=False)].copy()

            combined_df = pd.concat([celtics_df, spurs_df], ignore_index=True)

            # Add metadata
            combined_df['source'] = 'espn'
            combined_df['season'] = self._get_current_season()
            combined_df['extracted_at'] = datetime.now()

            # Calculate capacity (reverse engineer from pct_capacity)
            combined_df['capacity'] = (
                combined_df['avg_attendance'] / (combined_df['pct_capacity'] / 100)
            ).astype(int)

            logger.info(f"Extracted {len(combined_df)} team attendance records from ESPN")
            return combined_df

        except Exception as e:
            logger.error(f"Failed to extract ESPN attendance data: {e}")
            return pd.DataFrame()

    def _get_current_season(self) -> str:
        """Get current NBA season string (e.g., '2024-25')"""
        now = datetime.now()
        if now.month >= 10:  # Season starts in October
            return f"{now.year}-{str(now.year + 1)[-2:]}"
        else:
            return f"{now.year - 1}-{str(now.year)[-2:]}"


class BasketballReferenceExtractor:
    """
    Extract game-by-game attendance from Basketball-Reference
    Uses basketball_reference_scraper library
    """

    def __init__(self):
        self.team_config = get_team_config()
        self.etl_config = get_etl_config()

    @basketball_ref_limiter
    def get_team_schedule(self, team: str, season: int) -> pd.DataFrame:
        """
        Get team schedule with attendance data

        Args:
            team: Team abbreviation (e.g., 'BOS', 'SAS')
            season: Season year (e.g., 2024 for 2023-24 season)

        Returns:
            DataFrame with schedule and attendance
        """
        try:
            # Use basketball_reference_scraper library
            df = get_schedule(team, season)

            if df.empty:
                logger.warning(f"No schedule found for {team} {season}")
                return pd.DataFrame()

            logger.info(f"Fetched {len(df)} games for {team} {season}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch schedule for {team} {season}: {e}")
            return pd.DataFrame()

    def extract_attendance(self, seasons: List[str] = None) -> pd.DataFrame:
        """
        Extract game-by-game attendance for Celtics and Spurs

        Args:
            seasons: List of seasons (e.g., ['2023-24', '2024-25'])

        Returns:
            DataFrame with game attendance data
        """
        if seasons is None:
            seasons = self.etl_config.seasons_list

        # Map team names to Basketball-Reference abbreviations
        team_map = {
            'BOS': 'Boston Celtics',
            'SAS': 'San Antonio Spurs'
        }

        all_data = []

        for season_str in seasons:
            # Convert '2023-24' to 2024
            season_year = int(season_str.split('-')[0]) + 1

            for abbrev, full_name in team_map.items():
                logger.info(f"Fetching {full_name} attendance for {season_str}")

                df = self.get_team_schedule(abbrev, season_year)

                if df.empty:
                    continue

                # Clean and transform data
                df_clean = self._transform_schedule_data(df, full_name, season_str)
                all_data.append(df_clean)

                # Be nice to Basketball-Reference servers
                time.sleep(3)

        if all_data:
            combined_df = pd.concat(all_data, ignore_index=True)
            logger.info(f"Extracted {len(combined_df)} game attendance records from Basketball-Reference")
            return combined_df
        else:
            logger.warning("No attendance data extracted from Basketball-Reference")
            return pd.DataFrame()

    def _transform_schedule_data(self, df: pd.DataFrame, team_name: str, season: str) -> pd.DataFrame:
        """Transform raw schedule data to our schema"""

        # Select and rename columns
        df_transformed = pd.DataFrame({
            'source': 'basketball_reference',
            'game_id': df.get('GAME_ID', None),  # May not exist in all versions
            'game_date': pd.to_datetime(df['DATE'], errors='coerce'),
            'season': season,
            'team_name': team_name,
            'home_away': df.get('HOME/AWAY', df.get('@', 'HOME')).apply(
                lambda x: 'AWAY' if x == '@' else 'HOME'
            ),
            'opponent': df.get('OPPONENT', 'Unknown'),
            'attendance': pd.to_numeric(df.get('ATTENDANCE', None), errors='coerce'),
            'capacity': None,  # Not provided by Basketball-Reference
            'attendance_pct': None,  # Calculate if capacity known
            'venue_name': None,  # Not provided in schedule
            'raw_json': df.to_dict('records'),
            'extracted_at': datetime.now()
        })

        # Generate game_id if not present
        if 'game_id' not in df.columns or df_transformed['game_id'].isna().all():
            df_transformed['game_id'] = df_transformed.apply(
                lambda row: f"{row['team_name'].replace(' ', '')}_{row['game_date'].strftime('%Y%m%d')}_{row['opponent'].replace(' ', '')}",
                axis=1
            )

        # Drop rows without attendance data
        df_transformed = df_transformed.dropna(subset=['attendance'])

        return df_transformed


def extract_all_attendance(seasons: List[str] = None) -> pd.DataFrame:
    """
    Extract attendance from all sources

    Args:
        seasons: List of seasons to extract

    Returns:
        Combined DataFrame
    """
    dfs = []

    # ESPN (current season summary)
    try:
        espn = ESPNAttendanceExtractor()
        df_espn = espn.extract_current_season_attendance()
        # Note: ESPN data is aggregated, not game-by-game
        # We'll skip loading this to the game_attendance table
        if not df_espn.empty:
            logger.info(f"ESPN: {len(df_espn)} team summary records")
    except Exception as e:
        logger.error(f"ESPN extraction failed: {e}")

    # Basketball-Reference (game-by-game)
    try:
        bbref = BasketballReferenceExtractor()
        df_bbref = bbref.extract_attendance(seasons)
        if not df_bbref.empty:
            dfs.append(df_bbref)
    except Exception as e:
        logger.error(f"Basketball-Reference extraction failed: {e}")

    if dfs:
        combined_df = pd.concat(dfs, ignore_index=True)
        logger.info(f"Combined {len(combined_df)} total attendance records")
        return combined_df
    else:
        logger.warning("No attendance data extracted from any source")
        return pd.DataFrame()


if __name__ == "__main__":
    # Test extraction
    df = extract_all_attendance(seasons=['2023-24'])
    print(f"Extracted {len(df)} records")
    if not df.empty:
        print(df.head())
        print(f"\nTeams: {df['team_name'].unique()}")
        print(f"Date range: {df['game_date'].min()} to {df['game_date'].max()}")

        # Load to database
        loader = AttendanceLoader()
        count = loader.load(df)
        print(f"Loaded {count} records to database")
