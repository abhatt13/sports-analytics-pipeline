"""
Ticket pricing data extractor
Fetches ticket prices from SeatGeek and Ticketmaster APIs
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import base64

from etl.utils.config import get_ticketing_config, get_team_config
from etl.utils.rate_limiter import seatgeek_limiter, ticketmaster_limiter
from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import TicketPriceLoader

logger = setup_logger(__name__)


class SeatGeekExtractor:
    """
    SeatGeek API extractor
    Documentation: https://platform.seatgeek.com/
    """

    BASE_URL = "https://api.seatgeek.com/2"

    def __init__(self):
        self.config = get_ticketing_config()
        self.team_config = get_team_config()

        # Check if credentials are configured
        if not self.config.seatgeek_client_id or not self.config.seatgeek_client_secret:
            logger.warning("SeatGeek credentials not configured. Set SEATGEEK_CLIENT_ID and SEATGEEK_CLIENT_SECRET in .env")
            self.enabled = False
        else:
            self.enabled = True

    @seatgeek_limiter
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        """Make authenticated request to SeatGeek API"""
        if not self.enabled:
            raise ValueError("SeatGeek API not enabled. Check credentials.")

        url = f"{self.BASE_URL}/{endpoint}"
        params = params or {}
        params['client_id'] = self.config.seatgeek_client_id
        params['client_secret'] = self.config.seatgeek_client_secret

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"SeatGeek API error: {e}")
            raise

    def search_events(
        self,
        performers: List[str],
        event_type: str = "nba",
        date_range_start: Optional[datetime] = None,
        date_range_end: Optional[datetime] = None
    ) -> List[Dict]:
        """
        Search for NBA events

        Args:
            performers: List of team names (e.g., ['Boston Celtics', 'San Antonio Spurs'])
            event_type: Event type (default: nba)
            date_range_start: Start date for events
            date_range_end: End date for events

        Returns:
            List of events with metadata
        """
        all_events = []

        for performer in performers:
            params = {
                'q': performer,
                'type': event_type,
                'per_page': 100
            }

            if date_range_start:
                params['datetime_utc.gte'] = date_range_start.isoformat()
            if date_range_end:
                params['datetime_utc.lte'] = date_range_end.isoformat()

            try:
                data = self._make_request('events', params)
                events = data.get('events', [])
                all_events.extend(events)
                logger.info(f"Found {len(events)} events for {performer} on SeatGeek")
            except Exception as e:
                logger.error(f"Failed to fetch events for {performer}: {e}")

        return all_events

    def get_event_listings(self, event_id: str) -> Dict:
        """
        Get ticket listings for a specific event

        Args:
            event_id: SeatGeek event ID

        Returns:
            Event details with ticket listings
        """
        try:
            data = self._make_request(f'events/{event_id}')
            return data.get('event', {})
        except Exception as e:
            logger.error(f"Failed to fetch listings for event {event_id}: {e}")
            return {}

    def extract_ticket_prices(
        self,
        lookback_days: int = 90,
        future_days: int = 180
    ) -> pd.DataFrame:
        """
        Extract ticket pricing data for Celtics and Spurs

        Args:
            lookback_days: Days to look back for historical events
            future_days: Days to look ahead for upcoming events

        Returns:
            DataFrame with ticket pricing data
        """
        if not self.enabled:
            logger.warning("SeatGeek extraction skipped (credentials not configured)")
            return pd.DataFrame()

        start_date = datetime.now() - timedelta(days=lookback_days)
        end_date = datetime.now() + timedelta(days=future_days)

        teams = ['Boston Celtics', 'San Antonio Spurs']
        events = self.search_events(teams, date_range_start=start_date, date_range_end=end_date)

        pricing_data = []

        for event in events:
            event_id = event.get('id')
            event_name = event.get('title')
            event_datetime = event.get('datetime_utc')
            venue = event.get('venue', {})
            stats = event.get('stats', {})

            # Extract pricing info
            pricing_record = {
                'source': 'seatgeek',
                'event_id': str(event_id),
                'event_name': event_name,
                'event_date': pd.to_datetime(event_datetime) if event_datetime else None,
                'team_name': self._extract_team_name(event_name),
                'venue_name': venue.get('name'),
                'section': 'general',  # SeatGeek doesn't provide section-level in search
                'row_info': None,
                'price_min': stats.get('lowest_price'),
                'price_max': stats.get('highest_price'),
                'price_average': stats.get('average_price'),
                'tickets_available': stats.get('listing_count'),
                'listing_count': stats.get('listing_count'),
                'currency': 'USD',
                'raw_json': event,
                'extracted_at': datetime.now()
            }

            pricing_data.append(pricing_record)

        df = pd.DataFrame(pricing_data)
        logger.info(f"Extracted {len(df)} ticket price records from SeatGeek")
        return df

    def _extract_team_name(self, event_name: str) -> str:
        """Extract team name from event title"""
        if 'Celtics' in event_name:
            return 'Boston Celtics'
        elif 'Spurs' in event_name:
            return 'San Antonio Spurs'
        return 'Unknown'


class TicketmasterExtractor:
    """
    Ticketmaster Discovery API extractor
    Documentation: https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/
    """

    BASE_URL = "https://app.ticketmaster.com/discovery/v2"

    def __init__(self):
        self.config = get_ticketing_config()
        self.team_config = get_team_config()

        if not self.config.ticketmaster_api_key:
            logger.warning("Ticketmaster API key not configured. Set TICKETMASTER_API_KEY in .env")
            self.enabled = False
        else:
            self.enabled = True

    @ticketmaster_limiter
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        """Make authenticated request to Ticketmaster API"""
        if not self.enabled:
            raise ValueError("Ticketmaster API not enabled. Check API key.")

        url = f"{self.BASE_URL}/{endpoint}.json"
        params = params or {}
        params['apikey'] = self.config.ticketmaster_api_key

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Ticketmaster API error: {e}")
            raise

    def search_events(
        self,
        keyword: str,
        classification: str = "Basketball",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict]:
        """
        Search for basketball events

        Args:
            keyword: Search keyword (team name)
            classification: Event classification (default: Basketball)
            start_date: Start date for events
            end_date: End date for events

        Returns:
            List of events
        """
        params = {
            'keyword': keyword,
            'classificationName': classification,
            'size': 200
        }

        if start_date:
            params['startDateTime'] = start_date.strftime('%Y-%m-%dT%H:%M:%SZ')
        if end_date:
            params['endDateTime'] = end_date.strftime('%Y-%m-%dT%H:%M:%SZ')

        try:
            data = self._make_request('events', params)
            events = data.get('_embedded', {}).get('events', [])
            logger.info(f"Found {len(events)} events for '{keyword}' on Ticketmaster")
            return events
        except Exception as e:
            logger.error(f"Failed to fetch events for '{keyword}': {e}")
            return []

    def extract_ticket_prices(
        self,
        lookback_days: int = 90,
        future_days: int = 180
    ) -> pd.DataFrame:
        """Extract ticket pricing data from Ticketmaster"""
        if not self.enabled:
            logger.warning("Ticketmaster extraction skipped (API key not configured)")
            return pd.DataFrame()

        start_date = datetime.now() - timedelta(days=lookback_days)
        end_date = datetime.now() + timedelta(days=future_days)

        teams = ['Boston Celtics', 'San Antonio Spurs']
        all_events = []

        for team in teams:
            events = self.search_events(team, start_date=start_date, end_date=end_date)
            all_events.extend(events)

        pricing_data = []

        for event in all_events:
            event_id = event.get('id')
            event_name = event.get('name')
            dates = event.get('dates', {}).get('start', {})
            event_date = dates.get('dateTime')
            venues = event.get('_embedded', {}).get('venues', [])
            venue_name = venues[0].get('name') if venues else None

            # Price ranges
            price_ranges = event.get('priceRanges', [])
            if price_ranges:
                price_range = price_ranges[0]
                price_min = price_range.get('min')
                price_max = price_range.get('max')
                currency = price_range.get('currency', 'USD')
            else:
                price_min = price_max = currency = None

            pricing_record = {
                'source': 'ticketmaster',
                'event_id': event_id,
                'event_name': event_name,
                'event_date': pd.to_datetime(event_date) if event_date else None,
                'team_name': self._extract_team_name(event_name),
                'venue_name': venue_name,
                'section': 'general',
                'row_info': None,
                'price_min': price_min,
                'price_max': price_max,
                'price_average': (price_min + price_max) / 2 if price_min and price_max else None,
                'tickets_available': None,  # Not available in Discovery API
                'listing_count': None,
                'currency': currency,
                'raw_json': event,
                'extracted_at': datetime.now()
            }

            pricing_data.append(pricing_record)

        df = pd.DataFrame(pricing_data)
        logger.info(f"Extracted {len(df)} ticket price records from Ticketmaster")
        return df

    def _extract_team_name(self, event_name: str) -> str:
        """Extract team name from event title"""
        if 'Celtics' in event_name:
            return 'Boston Celtics'
        elif 'Spurs' in event_name:
            return 'San Antonio Spurs'
        return 'Unknown'


def extract_all_ticket_prices(lookback_days: int = 90, future_days: int = 180) -> pd.DataFrame:
    """
    Extract ticket prices from all sources and combine

    Args:
        lookback_days: Days to look back
        future_days: Days to look ahead

    Returns:
        Combined DataFrame from all sources
    """
    dfs = []

    # SeatGeek
    try:
        seatgeek = SeatGeekExtractor()
        df_sg = seatgeek.extract_ticket_prices(lookback_days, future_days)
        if not df_sg.empty:
            dfs.append(df_sg)
    except Exception as e:
        logger.error(f"SeatGeek extraction failed: {e}")

    # Ticketmaster
    try:
        ticketmaster = TicketmasterExtractor()
        df_tm = ticketmaster.extract_ticket_prices(lookback_days, future_days)
        if not df_tm.empty:
            dfs.append(df_tm)
    except Exception as e:
        logger.error(f"Ticketmaster extraction failed: {e}")

    if dfs:
        combined_df = pd.concat(dfs, ignore_index=True)
        logger.info(f"Combined {len(combined_df)} total ticket price records")
        return combined_df
    else:
        logger.warning("No ticket price data extracted from any source")
        return pd.DataFrame()


if __name__ == "__main__":
    # Test extraction
    df = extract_all_ticket_prices()
    print(f"Extracted {len(df)} records")
    if not df.empty:
        print(df.head())

        # Load to database
        loader = TicketPriceLoader()
        count = loader.load(df)
        print(f"Loaded {count} records to database")
