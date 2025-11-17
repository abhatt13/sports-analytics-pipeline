"""
Configuration management for ETL pipeline
Loads environment variables and provides typed configuration
"""

import os
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field


class DatabaseConfig(BaseSettings):
    """Database configuration"""
    user: str = Field(default="sports_analytics", alias="POSTGRES_USER")
    password: str = Field(default="change_me_in_production", alias="POSTGRES_PASSWORD")
    host: str = Field(default="postgres", alias="POSTGRES_HOST")
    port: int = Field(default=5432, alias="POSTGRES_PORT")
    database: str = Field(default="sports_analytics_db", alias="POSTGRES_DB")

    @property
    def connection_string(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class TicketingAPIConfig(BaseSettings):
    """Ticketing API configuration"""
    seatgeek_client_id: Optional[str] = Field(default=None, alias="SEATGEEK_CLIENT_ID")
    seatgeek_client_secret: Optional[str] = Field(default=None, alias="SEATGEEK_CLIENT_SECRET")
    ticketmaster_api_key: Optional[str] = Field(default=None, alias="TICKETMASTER_API_KEY")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class WeatherAPIConfig(BaseSettings):
    """Weather API configuration"""
    open_meteo_enabled: bool = Field(default=True, alias="OPEN_METEO_ENABLED")
    meteostat_enabled: bool = Field(default=True, alias="METEOSTAT_ENABLED")
    noaa_api_token: Optional[str] = Field(default=None, alias="NOAA_API_TOKEN")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class SocialMediaConfig(BaseSettings):
    """Social media API configuration"""
    reddit_client_id: Optional[str] = Field(default=None, alias="REDDIT_CLIENT_ID")
    reddit_client_secret: Optional[str] = Field(default=None, alias="REDDIT_CLIENT_SECRET")
    reddit_user_agent: str = Field(default="SportsAnalyticsPipeline/1.0", alias="REDDIT_USER_AGENT")
    twitter_enabled: bool = Field(default=False, alias="TWITTER_ENABLED")
    twitter_accounts_file: Optional[str] = Field(default=None, alias="TWITTER_ACCOUNTS_FILE")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class NBAAPIConfig(BaseSettings):
    """NBA API configuration"""
    nba_api_enabled: bool = Field(default=True, alias="NBA_API_ENABLED")
    espn_api_enabled: bool = Field(default=True, alias="ESPN_API_ENABLED")
    balldontlie_api_key: Optional[str] = Field(default=None, alias="BALLDONTLIE_API_KEY")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class TeamConfig(BaseSettings):
    """Team-specific configuration"""
    celtics_team_id: str = Field(default="1610612738", alias="CELTICS_TEAM_ID")
    spurs_team_id: str = Field(default="1610612759", alias="SPURS_TEAM_ID")
    celtics_name: str = Field(default="celtics", alias="CELTICS_NAME")
    spurs_name: str = Field(default="spurs", alias="SPURS_NAME")

    # Venue coordinates
    boston_lat: float = Field(default=42.3662, alias="BOSTON_LAT")
    boston_lon: float = Field(default=-71.0621, alias="BOSTON_LON")
    san_antonio_lat: float = Field(default=29.4270, alias="SAN_ANTONIO_LAT")
    san_antonio_lon: float = Field(default=-98.4375, alias="SAN_ANTONIO_LON")

    @property
    def team_ids(self) -> List[str]:
        return [self.celtics_team_id, self.spurs_team_id]

    @property
    def team_names(self) -> List[str]:
        return [self.celtics_name, self.spurs_name]

    @property
    def boston_coordinates(self) -> tuple[float, float]:
        return (self.boston_lat, self.boston_lon)

    @property
    def san_antonio_coordinates(self) -> tuple[float, float]:
        return (self.san_antonio_lat, self.san_antonio_lon)

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class DatadogConfig(BaseSettings):
    """Datadog monitoring configuration"""
    api_key: Optional[str] = Field(default=None, alias="DATADOG_API_KEY")
    app_key: Optional[str] = Field(default=None, alias="DATADOG_APP_KEY")
    enabled: bool = Field(default=False, alias="DATADOG_ENABLED")
    site: str = Field(default="datadoghq.com", alias="DATADOG_SITE")
    statsd_host: str = Field(default="localhost", alias="STATSD_HOST")
    statsd_port: int = Field(default=8125, alias="STATSD_PORT")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class ETLConfig(BaseSettings):
    """ETL pipeline configuration"""
    seatgeek_rate_limit: int = Field(default=60, alias="SEATGEEK_RATE_LIMIT")
    ticketmaster_rate_limit: int = Field(default=5, alias="TICKETMASTER_RATE_LIMIT")
    basketball_ref_rate_limit: int = Field(default=20, alias="BASKETBALL_REF_RATE_LIMIT")
    reddit_rate_limit: int = Field(default=60, alias="REDDIT_RATE_LIMIT")

    lookback_days: int = Field(default=365, alias="LOOKBACK_DAYS")
    historical_seasons: str = Field(default="2023-24,2024-25", alias="HISTORICAL_SEASONS")

    @property
    def seasons_list(self) -> List[str]:
        return [s.strip() for s in self.historical_seasons.split(',')]

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class AppConfig(BaseSettings):
    """Main application configuration"""
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


# Singleton instances
_db_config = None
_ticketing_config = None
_weather_config = None
_social_config = None
_nba_config = None
_team_config = None
_datadog_config = None
_etl_config = None
_app_config = None


def get_database_config() -> DatabaseConfig:
    """Get database configuration singleton"""
    global _db_config
    if _db_config is None:
        _db_config = DatabaseConfig()
    return _db_config


def get_ticketing_config() -> TicketingAPIConfig:
    """Get ticketing API configuration singleton"""
    global _ticketing_config
    if _ticketing_config is None:
        _ticketing_config = TicketingAPIConfig()
    return _ticketing_config


def get_weather_config() -> WeatherAPIConfig:
    """Get weather API configuration singleton"""
    global _weather_config
    if _weather_config is None:
        _weather_config = WeatherAPIConfig()
    return _weather_config


def get_social_config() -> SocialMediaConfig:
    """Get social media configuration singleton"""
    global _social_config
    if _social_config is None:
        _social_config = SocialMediaConfig()
    return _social_config


def get_nba_config() -> NBAAPIConfig:
    """Get NBA API configuration singleton"""
    global _nba_config
    if _nba_config is None:
        _nba_config = NBAAPIConfig()
    return _nba_config


def get_team_config() -> TeamConfig:
    """Get team configuration singleton"""
    global _team_config
    if _team_config is None:
        _team_config = TeamConfig()
    return _team_config


def get_datadog_config() -> DatadogConfig:
    """Get Datadog configuration singleton"""
    global _datadog_config
    if _datadog_config is None:
        _datadog_config = DatadogConfig()
    return _datadog_config


def get_etl_config() -> ETLConfig:
    """Get ETL configuration singleton"""
    global _etl_config
    if _etl_config is None:
        _etl_config = ETLConfig()
    return _etl_config


def get_app_config() -> AppConfig:
    """Get application configuration singleton"""
    global _app_config
    if _app_config is None:
        _app_config = AppConfig()
    return _app_config
