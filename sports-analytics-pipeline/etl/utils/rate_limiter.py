"""
Rate limiter for API calls
Ensures compliance with API rate limits
"""

import time
from collections import deque
from datetime import datetime, timedelta
from typing import Callable
import functools
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Token bucket rate limiter

    Args:
        max_calls: Maximum number of calls allowed
        period: Time period in seconds
    """

    def __init__(self, max_calls: int, period: int = 60):
        self.max_calls = max_calls
        self.period = period
        self.calls = deque()

    def __call__(self, func: Callable) -> Callable:
        """Decorator to rate limit a function"""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            self.wait_if_needed()
            return func(*args, **kwargs)

        return wrapper

    def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        now = datetime.now()
        cutoff = now - timedelta(seconds=self.period)

        # Remove old calls
        while self.calls and self.calls[0] < cutoff:
            self.calls.popleft()

        # Wait if at limit
        if len(self.calls) >= self.max_calls:
            sleep_time = (self.calls[0] - cutoff).total_seconds()
            if sleep_time > 0:
                logger.info(f"Rate limit reached. Sleeping for {sleep_time:.2f} seconds")
                time.sleep(sleep_time)
                self.wait_if_needed()  # Recursive check

        # Record this call
        self.calls.append(now)


# Pre-configured rate limiters for different APIs
seatgeek_limiter = RateLimiter(max_calls=60, period=60)  # 60 req/min
ticketmaster_limiter = RateLimiter(max_calls=5, period=60)  # 5 req/min
basketball_ref_limiter = RateLimiter(max_calls=20, period=60)  # 20 req/min
reddit_limiter = RateLimiter(max_calls=60, period=60)  # 60 req/min
nba_api_limiter = RateLimiter(max_calls=30, period=60)  # 30 req/min (conservative)
