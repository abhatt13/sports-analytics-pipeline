"""
NBA schedule and stats extractor
Fetches data from nba_api, ESPN API, and balldontlie
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import time

from nba_api.stats.endpoints import leaguegamefinder, boxscoretraditionalv2
from nba_api.stats.static import teams

from etl.utils.config import get_nba_config, get_team_config, get_etl_config
from etl.utils.rate_limiter import nba_api_limiter
from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import ScheduleLoader

logger = setup_logger(__name__)


class NBAApiExtractor:
    """
    NBA Stats API extractor using nba_api library
    Documentation: https://github.com/swar/nba_api
    """

    def __init__(self):
        self.config = get_nba_config()
        self.team_config = get_team_config()
        self.etl_config = get_etl_config()
        self.enabled = self.config.nba_api_enabled

    @nba_api_limiter
    def get_team_games(
        self,
        team_id: str,
        season: str = "2023-24"
    ) -> pd.DataFrame:
        """
        Get all games for a team in a season

        Args:
            team_id: NBA team ID (e.g., '1610612738' for Celtics)
            season: Season string (e.g., '2023-24')

        Returns:
            DataFrame with game data
        """
        if not self.enabled:
            logger.warning("nba_api extraction skipped (disabled in config)")
            return pd.DataFrame()

        try:
            gamefinder = leaguegamefinder.LeagueGameFinder(
                team_id_nullable=team_id,
                season_nullable=season
            )

            df = gamefinder.get_data_frames()[0]

            logger.info(f"Fetched {len(df)} games for team {team_id} in {season}")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch games for team {team_id}: {e}")
            return pd.DataFrame()

    @nba_api_limiter
    def get_box_score(self, game_id: str) -> Dict:
        """
        Get detailed box score for a game

        Args:
            game_id: NBA game ID

        Returns:
            Dict with team and player stats
        """
        if not self.enabled:
            return {}

        try:
            boxscore = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
            data = boxscore.get_dict()

            logger.info(f"Fetched box score for game {game_id}")
            return data

        except Exception as e:
            logger.error(f"Failed to fetch box score for game {game_id}: {e}")
            return {}

    def extract_schedule(self, seasons: List[str] = None) -> pd.DataFrame:
        """
        Extract schedule for Celtics and Spurs

        Args:
            seasons: List of seasons (e.g., ['2023-24', '2024-25'])

        Returns:
            DataFrame with schedule data
        """
        if not self.enabled:
            return pd.DataFrame()

        if seasons is None:
            seasons = self.etl_config.seasons_list

        team_ids = [
            self.team_config.celtics_team_id,
            self.team_config.spurs_team_id
        ]

        all_games = []

        for season in seasons:
            for team_id in team_ids:
                logger.info(f"Fetching schedule for team {team_id}, season {season}")

                df = self.get_team_games(team_id, season)

                if not df.empty:
                    all_games.append(df)

                # Be nice to NBA servers
                time.sleep(2)

        if all_games:
            combined_df = pd.concat(all_games, ignore_index=True)
            # Transform to our schema
            df_transformed = self._transform_schedule_data(combined_df)
            logger.info(f"Extracted {len(df_transformed)} total games from nba_api")
            return df_transformed
        else:
            return pd.DataFrame()

    def _transform_schedule_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform nba_api data to our schema"""

        df_transformed = pd.DataFrame({
            'game_id': df.get('GAME_ID'),
            'game_date': pd.to_datetime(df.get('GAME_DATE'), errors='coerce').dt.date,
            'game_time': None,  # Not provided
            'season': df.get('SEASON_ID', '').str.replace('2', ''),  # Convert 22023 to 2023-24
            'season_type': 'Regular Season',  # Assume regular season
            'home_team_id': None,  # Not directly in this dataset
            'home_team_name': df.apply(lambda x: x['TEAM_NAME'] if x.get('MATCHUP', '').find('@') == -1 else x.get('MATCHUP', '').split('@')[1].strip(), axis=1),
            'away_team_id': None,
            'away_team_name': df.apply(lambda x: x.get('MATCHUP', '').split('vs.')[1].strip() if 'vs.' in x.get('MATCHUP', '') else x['TEAM_NAME'] if '@' in x.get('MATCHUP', '') else None, axis=1),
            'venue_id': None,
            'venue_name': None,
            'home_score': df.apply(lambda x: x['PTS'] if x.get('MATCHUP', '').find('@') == -1 else None, axis=1),
            'away_score': df.apply(lambda x: x['PTS'] if x.get('MATCHUP', '').find('@') != -1 else None, axis=1),
            'game_status': df.get('WL', '').apply(lambda x: 'Final' if x in ['W', 'L'] else 'Scheduled'),
            'broadcast_networks': None,
            'raw_json': df.to_dict('records'),
            'extracted_at': datetime.now()
        })

        return df_transformed


class ESPNAPIExtractor:
    """
    ESPN Hidden API extractor
    Documentation: https://gist.github.com/akeaswaran/b48b02f1c94f873c6655e7129910fc3b
    """

    BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"

    def __init__(self):
        self.config = get_nba_config()
        self.enabled = self.config.espn_api_enabled

    def get_scoreboard(self, date: Optional[datetime] = None) -> Dict:
        """
        Get scoreboard for a specific date

        Args:
            date: Date to fetch (defaults to today)

        Returns:
            Dict with scoreboard data
        """
        if not self.enabled:
            logger.warning("ESPN API extraction skipped (disabled in config)")
            return {}

        url = f"{self.BASE_URL}/scoreboard"
        params = {}

        if date:
            params['dates'] = date.strftime('%Y%m%d')

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            logger.info(f"Fetched ESPN scoreboard for {date or 'today'}")
            return data

        except Exception as e:
            logger.error(f"Failed to fetch ESPN scoreboard: {e}")
            return {}

    def extract_schedule(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """
        Extract schedule from ESPN API for date range

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with schedule
        """
        if not self.enabled:
            return pd.DataFrame()

        all_games = []
        current_date = start_date

        while current_date <= end_date:
            data = self.get_scoreboard(current_date)

            if data and 'events' in data:
                games = data['events']

                for game in games:
                    # Filter for Celtics or Spurs
                    competitors = game.get('competitions', [{}])[0].get('competitors', [])
                    team_names = [c.get('team', {}).get('displayName', '') for c in competitors]

                    if 'Boston Celtics' in team_names or 'San Antonio Spurs' in team_names:
                        game_data = self._parse_espn_game(game)
                        all_games.append(game_data)

            current_date += timedelta(days=1)
            time.sleep(0.5)  # Be nice

        if all_games:
            df = pd.DataFrame(all_games)
            logger.info(f"Extracted {len(df)} games from ESPN API")
            return df
        else:
            return pd.DataFrame()

    def _parse_espn_game(self, game: Dict) -> Dict:
        """Parse ESPN game data to our schema"""

        competition = game.get('competitions', [{}])[0]
        competitors = competition.get('competitors', [])

        # Determine home/away
        home_team = next((c for c in competitors if c.get('homeAway') == 'home'), {})
        away_team = next((c for c in competitors if c.get('homeAway') == 'away'), {})

        return {
            'game_id': game.get('id'),
            'game_date': pd.to_datetime(game.get('date')).date() if game.get('date') else None,
            'game_time': pd.to_datetime(game.get('date')).time() if game.get('date') else None,
            'season': game.get('season', {}).get('year'),
            'season_type': game.get('season', {}).get('type'),
            'home_team_id': home_team.get('id'),
            'home_team_name': home_team.get('team', {}).get('displayName'),
            'away_team_id': away_team.get('id'),
            'away_team_name': away_team.get('team', {}).get('displayName'),
            'venue_id': competition.get('venue', {}).get('id'),
            'venue_name': competition.get('venue', {}).get('fullName'),
            'home_score': int(home_team.get('score', 0)) if home_team.get('score') else None,
            'away_score': int(away_team.get('score', 0)) if away_team.get('score') else None,
            'game_status': competition.get('status', {}).get('type', {}).get('description', 'Scheduled'),
            'broadcast_networks': [b.get('market') for b in competition.get('broadcasts', [])],
            'raw_json': game,
            'extracted_at': datetime.now()
        }


def extract_all_nba_schedule(seasons: List[str] = None) -> pd.DataFrame:
    """
    Extract schedule from all NBA sources

    Args:
        seasons: List of seasons

    Returns:
        Combined DataFrame
    """
    dfs = []

    # nba_api
    try:
        nba = NBAApiExtractor()
        df_nba = nba.extract_schedule(seasons)
        if not df_nba.empty:
            dfs.append(df_nba)
    except Exception as e:
        logger.error(f"nba_api extraction failed: {e}")

    # ESPN API (for current/upcoming games)
    try:
        espn = ESPNAPIExtractor()
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now() + timedelta(days=60)
        df_espn = espn.extract_schedule(start_date, end_date)
        if not df_espn.empty:
            dfs.append(df_espn)
    except Exception as e:
        logger.error(f"ESPN API extraction failed: {e}")

    if dfs:
        combined_df = pd.concat(dfs, ignore_index=True)
        # Remove duplicates based on game_id
        combined_df = combined_df.drop_duplicates(subset=['game_id'])
        logger.info(f"Combined {len(combined_df)} total NBA games")
        return combined_df
    else:
        logger.warning("No NBA schedule data extracted")
        return pd.DataFrame()


if __name__ == "__main__":
    # Test extraction
    df = extract_all_nba_schedule(seasons=['2023-24'])
    print(f"Extracted {len(df)} games")
    if not df.empty:
        print(df.head())
        print(f"\nTeams: {df['home_team_name'].unique()}")

        # Load to database
        loader = ScheduleLoader()
        count = loader.load_schedule(df)
        print(f"Loaded {count} games to database")
