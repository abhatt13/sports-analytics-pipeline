"""
PostgreSQL data loader
Bulk insert and upsert operations for raw data tables
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import logging

from etl.utils.db_connection import get_db_connection, get_db_cursor, execute_many
from etl.utils.logger import setup_logger

logger = setup_logger(__name__)


class PostgresLoader:
    """Generic PostgreSQL data loader with upsert capabilities"""

    def __init__(self, schema: str = "raw"):
        self.schema = schema

    def load_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        upsert: bool = True,
        conflict_columns: List[str] = None
    ) -> int:
        """
        Load a pandas DataFrame to PostgreSQL

        Args:
            df: DataFrame to load
            table_name: Target table name (without schema)
            upsert: If True, use INSERT ... ON CONFLICT UPDATE
            conflict_columns: Columns to check for conflicts (for upsert)

        Returns:
            Number of rows inserted/updated
        """
        if df.empty:
            logger.warning(f"Empty DataFrame, nothing to load to {self.schema}.{table_name}")
            return 0

        # Convert DataFrame to list of dicts
        records = df.to_dict('records')
        return self.load_records(records, table_name, upsert, conflict_columns)

    def load_records(
        self,
        records: List[Dict[str, Any]],
        table_name: str,
        upsert: bool = True,
        conflict_columns: List[str] = None
    ) -> int:
        """
        Load a list of dictionaries to PostgreSQL

        Args:
            records: List of dicts to load
            table_name: Target table name (without schema)
            upsert: If True, use INSERT ... ON CONFLICT UPDATE
            conflict_columns: Columns to check for conflicts (for upsert)

        Returns:
            Number of rows inserted/updated
        """
        if not records:
            logger.warning(f"No records to load to {self.schema}.{table_name}")
            return 0

        # Clean records (handle NaN, None, datetime, etc.)
        cleaned_records = [self._clean_record(r) for r in records]

        # Get column names from first record
        columns = list(cleaned_records[0].keys())

        # Build INSERT query
        if upsert and conflict_columns:
            query = self._build_upsert_query(table_name, columns, conflict_columns)
        else:
            query = self._build_insert_query(table_name, columns)

        # Convert to tuples for executemany
        values = [tuple(r.get(col) for col in columns) for r in cleaned_records]

        try:
            execute_many(query, values)
            logger.info(f"Loaded {len(values)} records to {self.schema}.{table_name}")
            return len(values)
        except Exception as e:
            logger.error(f"Failed to load records to {self.schema}.{table_name}: {e}")
            raise

    def _build_insert_query(self, table_name: str, columns: List[str]) -> str:
        """Build simple INSERT query"""
        column_names = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        return f"""
            INSERT INTO {self.schema}.{table_name} ({column_names})
            VALUES ({placeholders})
        """

    def _build_upsert_query(
        self,
        table_name: str,
        columns: List[str],
        conflict_columns: List[str]
    ) -> str:
        """Build INSERT ... ON CONFLICT UPDATE query"""
        column_names = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        conflict_cols = ", ".join(conflict_columns)

        # Build update clause (update all columns except conflict columns)
        update_columns = [c for c in columns if c not in conflict_columns]
        update_clause = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_columns])

        return f"""
            INSERT INTO {self.schema}.{table_name} ({column_names})
            VALUES ({placeholders})
            ON CONFLICT ({conflict_cols})
            DO UPDATE SET {update_clause}
        """

    def _clean_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Clean a record for PostgreSQL insertion"""
        cleaned = {}
        for key, value in record.items():
            # Handle pandas Series or array (shouldn't happen in records, but be safe)
            if isinstance(value, (pd.Series, pd.core.arrays.base.ExtensionArray)):
                # Convert to python type
                value = value.item() if hasattr(value, 'item') else value

            # Handle None/NA first
            if value is None or value is pd.NA:
                cleaned[key] = None
            elif isinstance(value, float) and np.isnan(value):
                cleaned[key] = None
            # Handle list - check if it should be kept as list (for PostgreSQL arrays) or JSON
            # Keep broadcast_networks as list for PostgreSQL array type
            elif isinstance(value, list):
                if key == 'broadcast_networks' or key.endswith('_array'):
                    # Keep as Python list for PostgreSQL array
                    cleaned[key] = value
                else:
                    # Convert to JSON for other lists
                    cleaned[key] = json.dumps(value)
            # Handle dict (convert to JSON for JSONB columns)
            elif isinstance(value, dict):
                cleaned[key] = json.dumps(value)
            # Handle numpy boolean
            elif isinstance(value, (bool, np.bool_)):
                cleaned[key] = bool(value)
            # Handle datetime
            elif isinstance(value, (pd.Timestamp, datetime)):
                cleaned[key] = value
            else:
                cleaned[key] = value
        return cleaned

    def log_extraction_metadata(
        self,
        extraction_name: str,
        source: str,
        start_time: datetime,
        end_time: datetime,
        status: str,
        records_extracted: int,
        error_message: str = None,
        context: Dict[str, Any] = None
    ):
        """
        Log ETL extraction metadata

        Args:
            extraction_name: Name of the extraction job
            source: Data source name
            start_time: Job start time
            end_time: Job end time
            status: 'success', 'failure', or 'partial'
            records_extracted: Number of records extracted
            error_message: Error message if failed
            context: Additional context (dict)
        """
        metadata = {
            'extraction_name': extraction_name,
            'source': source,
            'start_time': start_time,
            'end_time': end_time,
            'status': status,
            'records_extracted': records_extracted,
            'error_message': error_message,
            'execution_context': json.dumps(context) if context else None
        }

        query = """
            INSERT INTO raw.etl_metadata
            (extraction_name, source, start_time, end_time, status, records_extracted, error_message, execution_context)
            VALUES (%(extraction_name)s, %(source)s, %(start_time)s, %(end_time)s, %(status)s, %(records_extracted)s, %(error_message)s, %(execution_context)s)
        """

        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, metadata)
            logger.info(f"Logged metadata for {extraction_name}")
        except Exception as e:
            logger.error(f"Failed to log extraction metadata: {e}")


# Convenience loaders for specific tables
class TicketPriceLoader(PostgresLoader):
    """Loader for ticket prices"""

    def load(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="ticket_prices",
            upsert=True,
            conflict_columns=["source", "event_id", "section", "extracted_at"]
        )


class AttendanceLoader(PostgresLoader):
    """Loader for attendance data"""

    def load(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="game_attendance",
            upsert=True,
            conflict_columns=["source", "game_id"]
        )


class WeatherLoader(PostgresLoader):
    """Loader for weather data"""

    def load(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="weather_data",
            upsert=True,
            conflict_columns=["source", "location_name", "weather_date", "weather_time"]
        )


class RedditLoader(PostgresLoader):
    """Loader for Reddit posts"""

    def load_posts(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="reddit_posts",
            upsert=True,
            conflict_columns=["post_id"]
        )

    def load_comments(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="reddit_comments",
            upsert=True,
            conflict_columns=["comment_id"]
        )


class TwitterLoader(PostgresLoader):
    """Loader for Twitter data"""

    def load(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="twitter_tweets",
            upsert=True,
            conflict_columns=["tweet_id"]
        )


class ScheduleLoader(PostgresLoader):
    """Loader for NBA schedule"""

    def load_schedule(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="team_schedule",
            upsert=True,
            conflict_columns=["game_id"]
        )

    def load_stats(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="game_stats",
            upsert=True,
            conflict_columns=["game_id", "team_id"]
        )


class PromotionsLoader(PostgresLoader):
    """Loader for team promotions"""

    def load(self, df: pd.DataFrame) -> int:
        return self.load_dataframe(
            df,
            table_name="team_promotions",
            upsert=False  # Always insert new promotions
        )
