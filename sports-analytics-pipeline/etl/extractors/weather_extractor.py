"""
Weather data extractor
Fetches historical and forecast weather data for game venues
"""

import requests
import pandas as pd
from datetime import datetime, timedelta, date
from typing import List, Dict, Tuple, Optional
from meteostat import Point, Daily, Hourly

from etl.utils.config import get_weather_config, get_team_config
from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import WeatherLoader

logger = setup_logger(__name__)


class OpenMeteoExtractor:
    """
    Open-Meteo API extractor (100% FREE, no API key needed)
    Documentation: https://open-meteo.com/en/docs
    """

    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    def __init__(self):
        self.config = get_weather_config()
        self.team_config = get_team_config()

    def get_historical_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
        location_name: str
    ) -> pd.DataFrame:
        """
        Get historical weather data

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start date
            end_date: End date
            location_name: Location identifier (e.g., 'Boston', 'San Antonio')

        Returns:
            DataFrame with weather data
        """
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'daily': 'temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum,windspeed_10m_max',
            'hourly': 'temperature_2m,precipitation,windspeed_10m,weathercode',
            'temperature_unit': 'fahrenheit',
            'windspeed_unit': 'mph',
            'precipitation_unit': 'inch',
            'timezone': 'America/New_York' if 'Boston' in location_name else 'America/Chicago'
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Parse hourly data
            hourly = data.get('hourly', {})
            if not hourly:
                logger.warning(f"No hourly data for {location_name}")
                return pd.DataFrame()

            df = pd.DataFrame({
                'datetime': pd.to_datetime(hourly.get('time', [])),
                'temperature_f': hourly.get('temperature_2m', []),
                'precipitation_inches': hourly.get('precipitation', []),
                'wind_speed_mph': hourly.get('windspeed_10m', []),
                'weather_code': hourly.get('weathercode', [])
            })

            # Add metadata
            df['source'] = 'open_meteo'
            df['location_name'] = location_name
            df['latitude'] = latitude
            df['longitude'] = longitude

            # Split datetime into date and time
            df['weather_date'] = df['datetime'].dt.date
            df['weather_time'] = df['datetime'].dt.time
            df = df.drop('datetime', axis=1)  # Remove datetime column after splitting

            # Convert Celsius to Fahrenheit (if needed)
            df['temperature_c'] = (df['temperature_f'] - 32) * 5/9

            # Map weather codes to conditions
            df['conditions'] = df['weather_code'].apply(self._map_weather_code)
            df = df.drop('weather_code', axis=1)  # Remove weather_code after mapping

            # Calculate feels like (simple approximation)
            df['feels_like_f'] = df['temperature_f'] - (df['wind_speed_mph'] * 0.5)

            df['humidity'] = None  # Not in free tier
            df['wind_direction'] = None
            df['visibility_miles'] = None
            df['precipitation_mm'] = df['precipitation_inches'] * 25.4
            df['raw_json'] = None
            df['extracted_at'] = datetime.now()

            logger.info(f"Extracted {len(df)} weather records for {location_name} from Open-Meteo")
            return df

        except Exception as e:
            logger.error(f"Failed to fetch weather for {location_name}: {e}")
            return pd.DataFrame()

    def _map_weather_code(self, code: int) -> str:
        """Map WMO weather code to description"""
        if pd.isna(code):
            return 'Unknown'

        code_map = {
            0: 'Clear sky',
            1: 'Mainly clear',
            2: 'Partly cloudy',
            3: 'Overcast',
            45: 'Foggy',
            48: 'Depositing rime fog',
            51: 'Light drizzle',
            53: 'Moderate drizzle',
            55: 'Dense drizzle',
            61: 'Slight rain',
            63: 'Moderate rain',
            65: 'Heavy rain',
            71: 'Slight snow',
            73: 'Moderate snow',
            75: 'Heavy snow',
            80: 'Slight rain showers',
            81: 'Moderate rain showers',
            82: 'Violent rain showers',
            95: 'Thunderstorm',
            96: 'Thunderstorm with slight hail',
            99: 'Thunderstorm with heavy hail'
        }

        return code_map.get(int(code), f'Unknown ({code})')


class MeteostatExtractor:
    """
    Meteostat Python library (FREE, no API key)
    Documentation: https://dev.meteostat.net/python/
    """

    def __init__(self):
        self.config = get_weather_config()
        self.team_config = get_team_config()

    def get_historical_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: datetime,
        end_date: datetime,
        location_name: str,
        hourly: bool = True
    ) -> pd.DataFrame:
        """
        Get historical weather from Meteostat

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start datetime
            end_date: End datetime
            location_name: Location identifier
            hourly: If True, get hourly data; else daily

        Returns:
            DataFrame with weather data
        """
        try:
            # Create Point
            location = Point(latitude, longitude)

            if hourly:
                # Hourly data
                data = Hourly(location, start_date, end_date)
                df = data.fetch()
            else:
                # Daily data
                data = Daily(location, start_date, end_date)
                df = data.fetch()

            if df.empty:
                logger.warning(f"No Meteostat data for {location_name}")
                return pd.DataFrame()

            # Reset index to get time as column
            df = df.reset_index()

            # Transform to our schema
            df_transformed = pd.DataFrame({
                'source': 'meteostat',
                'location_name': location_name,
                'latitude': latitude,
                'longitude': longitude,
                'weather_date': df['time'].dt.date,
                'weather_time': df['time'].dt.time if hourly else None,
                'temperature_c': df.get('temp'),
                'temperature_f': df.get('temp', 0) * 9/5 + 32,
                'feels_like_f': None,
                'humidity': df.get('rhum'),
                'precipitation_mm': df.get('prcp'),
                'precipitation_inches': df.get('prcp', 0) / 25.4,
                'wind_speed_mph': df.get('wspd', 0) * 0.621371,  # km/h to mph
                'wind_direction': df.get('wdir'),
                'conditions': df.get('coco').apply(self._map_condition_code) if 'coco' in df.columns else None,
                'visibility_miles': None,
                'raw_json': None,
                'extracted_at': datetime.now()
            })

            logger.info(f"Extracted {len(df_transformed)} weather records for {location_name} from Meteostat")
            return df_transformed

        except Exception as e:
            logger.error(f"Failed to fetch Meteostat weather for {location_name}: {e}")
            return pd.DataFrame()

    def _map_condition_code(self, code: int) -> str:
        """Map Meteostat condition code"""
        if pd.isna(code):
            return 'Unknown'

        code_map = {
            1: 'Clear',
            2: 'Fair',
            3: 'Cloudy',
            4: 'Overcast',
            5: 'Fog',
            6: 'Freezing Fog',
            7: 'Light Rain',
            8: 'Rain',
            9: 'Heavy Rain',
            10: 'Freezing Rain',
            11: 'Heavy Freezing Rain',
            12: 'Sleet',
            13: 'Heavy Sleet',
            14: 'Light Snowfall',
            15: 'Snowfall',
            16: 'Heavy Snowfall',
            17: 'Rain Shower',
            18: 'Heavy Rain Shower',
            19: 'Sleet Shower',
            20: 'Heavy Sleet Shower',
            21: 'Snow Shower',
            22: 'Heavy Snow Shower',
            23: 'Lightning',
            24: 'Hail',
            25: 'Thunderstorm',
            26: 'Heavy Thunderstorm',
            27: 'Storm'
        }

        return code_map.get(int(code), f'Unknown ({code})')


def extract_weather_for_games(
    game_dates: List[datetime],
    use_meteostat: bool = True
) -> pd.DataFrame:
    """
    Extract weather data for specific game dates

    Args:
        game_dates: List of game datetimes
        use_meteostat: If True, use Meteostat; else use Open-Meteo

    Returns:
        DataFrame with weather data for game dates
    """
    team_config = get_team_config()

    venues = {
        'Boston': team_config.boston_coordinates,
        'San Antonio': team_config.san_antonio_coordinates
    }

    all_weather = []

    for location_name, (lat, lon) in venues.items():
        for game_date in game_dates:
            # Get weather for game day (±6 hours)
            start = game_date - timedelta(hours=6)
            end = game_date + timedelta(hours=6)

            if use_meteostat:
                extractor = MeteostatExtractor()
                df = extractor.get_historical_weather(lat, lon, start, end, location_name, hourly=True)
            else:
                extractor = OpenMeteoExtractor()
                df = extractor.get_historical_weather(lat, lon, start.date(), end.date(), location_name)

            if not df.empty:
                all_weather.append(df)

    if all_weather:
        combined_df = pd.concat(all_weather, ignore_index=True)
        logger.info(f"Extracted {len(combined_df)} total weather records")
        return combined_df
    else:
        logger.warning("No weather data extracted")
        return pd.DataFrame()


def extract_weather_for_date_range(
    start_date: date,
    end_date: date,
    use_open_meteo: bool = True
) -> pd.DataFrame:
    """
    Extract weather data for a date range (for both venues)

    Args:
        start_date: Start date
        end_date: End date
        use_open_meteo: If True, use Open-Meteo; else use Meteostat

    Returns:
        Combined DataFrame
    """
    team_config = get_team_config()

    venues = {
        'Boston': team_config.boston_coordinates,
        'San Antonio': team_config.san_antonio_coordinates
    }

    all_weather = []

    for location_name, (lat, lon) in venues.items():
        logger.info(f"Fetching weather for {location_name} from {start_date} to {end_date}")

        if use_open_meteo:
            extractor = OpenMeteoExtractor()
            df = extractor.get_historical_weather(lat, lon, start_date, end_date, location_name)
        else:
            extractor = MeteostatExtractor()
            start_dt = datetime.combine(start_date, datetime.min.time())
            end_dt = datetime.combine(end_date, datetime.max.time())
            df = extractor.get_historical_weather(lat, lon, start_dt, end_dt, location_name, hourly=True)

        if not df.empty:
            all_weather.append(df)

    if all_weather:
        combined_df = pd.concat(all_weather, ignore_index=True)
        logger.info(f"Extracted {len(combined_df)} total weather records")
        return combined_df
    else:
        logger.warning("No weather data extracted")
        return pd.DataFrame()


if __name__ == "__main__":
    # Test extraction
    end_date = date.today()
    start_date = end_date - timedelta(days=30)

    df = extract_weather_for_date_range(start_date, end_date)
    print(f"Extracted {len(df)} records")
    if not df.empty:
        print(df.head())
        print(f"\nLocations: {df['location_name'].unique()}")

        # Load to database
        loader = WeatherLoader()
        count = loader.load(df)
        print(f"Loaded {count} records to database")
