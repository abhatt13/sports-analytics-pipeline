"""
Team promotions web scraper
Scrapes promotional information from Celtics and Spurs official websites
"""

import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import time

from etl.utils.logger import setup_logger
from etl.loaders.postgres_loader import PromotionsLoader

logger = setup_logger(__name__)


class CelticsPromotionsScraper:
    """Scrape Boston Celtics promotions"""

    PROMOTIONS_URL = "https://www.nba.com/celtics/tickets/promotions"

    def scrape_promotions(self) -> pd.DataFrame:
        """
        Scrape Celtics promotions page

        Returns:
            DataFrame with promotions
        """
        try:
            # Try simple requests first
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(self.PROMOTIONS_URL, headers=headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract promotions (structure may vary - this is a template)
            promotions = []

            # Look for promotion containers
            promo_containers = soup.find_all(['div', 'article'], class_=lambda x: x and ('promo' in x.lower() or 'promotion' in x.lower()))

            if not promo_containers:
                logger.warning("No promotion containers found with simple scraping, trying Playwright...")
                return self._scrape_with_playwright()

            for container in promo_containers:
                promo_data = {
                    'source_url': self.PROMOTIONS_URL,
                    'team_name': 'Boston Celtics',
                    'promotion_name': self._extract_text(container, ['h1', 'h2', 'h3', 'h4']),
                    'promotion_type': self._infer_promotion_type(container.get_text()),
                    'description': self._extract_text(container, ['p', 'div']),
                    'start_date': None,  # Parse from text if available
                    'end_date': None,
                    'applicable_games': [],
                    'discount_amount': None,
                    'discount_type': None,
                    'terms_and_conditions': None,
                    'raw_html': str(container),
                    'extracted_at': datetime.now()
                }

                promotions.append(promo_data)

            df = pd.DataFrame(promotions)
            logger.info(f"Scraped {len(df)} Celtics promotions")
            return df

        except Exception as e:
            logger.error(f"Failed to scrape Celtics promotions: {e}")
            return pd.DataFrame()

    def _scrape_with_playwright(self) -> pd.DataFrame:
        """Scrape using Playwright for JavaScript-rendered content"""
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(self.PROMOTIONS_URL, wait_until='networkidle')

                # Wait for content to load
                time.sleep(3)

                # Get page content
                content = page.content()
                browser.close()

            # Parse with BeautifulSoup
            soup = BeautifulSoup(content, 'html.parser')

            promotions = []

            # Extract based on typical NBA website structure
            # This is a generic template - adjust based on actual site structure
            promo_sections = soup.find_all(['section', 'div'], class_=lambda x: x and 'promotion' in str(x).lower())

            for section in promo_sections:
                heading = section.find(['h1', 'h2', 'h3'])
                description = section.find(['p', 'div'], class_=lambda x: x and 'description' in str(x).lower())

                promo_data = {
                    'source_url': self.PROMOTIONS_URL,
                    'team_name': 'Boston Celtics',
                    'promotion_name': heading.get_text(strip=True) if heading else 'Unknown',
                    'promotion_type': 'special_event',
                    'description': description.get_text(strip=True) if description else '',
                    'start_date': None,
                    'end_date': None,
                    'applicable_games': [],
                    'discount_amount': None,
                    'discount_type': None,
                    'terms_and_conditions': None,
                    'raw_html': str(section),
                    'extracted_at': datetime.now()
                }

                promotions.append(promo_data)

            df = pd.DataFrame(promotions)
            logger.info(f"Scraped {len(df)} Celtics promotions with Playwright")
            return df

        except Exception as e:
            logger.error(f"Playwright scraping failed: {e}")
            return pd.DataFrame()

    def _extract_text(self, element, tags: List[str]) -> str:
        """Extract text from first matching tag"""
        for tag in tags:
            found = element.find(tag)
            if found:
                return found.get_text(strip=True)
        return ''

    def _infer_promotion_type(self, text: str) -> str:
        """Infer promotion type from text"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['discount', 'off', '%', 'deal']):
            return 'discount'
        elif any(word in text_lower for word in ['giveaway', 'free', 'prize']):
            return 'giveaway'
        elif any(word in text_lower for word in ['night', 'theme', 'celebration']):
            return 'theme_night'
        else:
            return 'special_event'


class SpursPromotionsScraper:
    """Scrape San Antonio Spurs promotions"""

    PROMOTIONS_URL = "https://www.nba.com/spurs/tickets/promotions"

    def scrape_promotions(self) -> pd.DataFrame:
        """
        Scrape Spurs promotions page

        Returns:
            DataFrame with promotions
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(self.PROMOTIONS_URL, headers=headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            promotions = []

            # Similar logic to Celtics scraper
            promo_containers = soup.find_all(['div', 'article'], class_=lambda x: x and ('promo' in x.lower() or 'promotion' in x.lower()))

            if not promo_containers:
                logger.warning("No Spurs promotion containers found, trying Playwright...")
                return self._scrape_with_playwright()

            for container in promo_containers:
                promo_data = {
                    'source_url': self.PROMOTIONS_URL,
                    'team_name': 'San Antonio Spurs',
                    'promotion_name': self._extract_text(container, ['h1', 'h2', 'h3', 'h4']),
                    'promotion_type': self._infer_promotion_type(container.get_text()),
                    'description': self._extract_text(container, ['p', 'div']),
                    'start_date': None,
                    'end_date': None,
                    'applicable_games': [],
                    'discount_amount': None,
                    'discount_type': None,
                    'terms_and_conditions': None,
                    'raw_html': str(container),
                    'extracted_at': datetime.now()
                }

                promotions.append(promo_data)

            df = pd.DataFrame(promotions)
            logger.info(f"Scraped {len(df)} Spurs promotions")
            return df

        except Exception as e:
            logger.error(f"Failed to scrape Spurs promotions: {e}")
            return pd.DataFrame()

    def _scrape_with_playwright(self) -> pd.DataFrame:
        """Scrape using Playwright"""
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(self.PROMOTIONS_URL, wait_until='networkidle')
                time.sleep(3)

                content = page.content()
                browser.close()

            soup = BeautifulSoup(content, 'html.parser')
            promotions = []

            promo_sections = soup.find_all(['section', 'div'], class_=lambda x: x and 'promotion' in str(x).lower())

            for section in promo_sections:
                heading = section.find(['h1', 'h2', 'h3'])
                description = section.find(['p', 'div'], class_=lambda x: x and 'description' in str(x).lower())

                promo_data = {
                    'source_url': self.PROMOTIONS_URL,
                    'team_name': 'San Antonio Spurs',
                    'promotion_name': heading.get_text(strip=True) if heading else 'Unknown',
                    'promotion_type': 'special_event',
                    'description': description.get_text(strip=True) if description else '',
                    'start_date': None,
                    'end_date': None,
                    'applicable_games': [],
                    'discount_amount': None,
                    'discount_type': None,
                    'terms_and_conditions': None,
                    'raw_html': str(section),
                    'extracted_at': datetime.now()
                }

                promotions.append(promo_data)

            df = pd.DataFrame(promotions)
            logger.info(f"Scraped {len(df)} Spurs promotions with Playwright")
            return df

        except Exception as e:
            logger.error(f"Playwright scraping failed: {e}")
            return pd.DataFrame()

    def _extract_text(self, element, tags: List[str]) -> str:
        """Extract text from first matching tag"""
        for tag in tags:
            found = element.find(tag)
            if found:
                return found.get_text(strip=True)
        return ''

    def _infer_promotion_type(self, text: str) -> str:
        """Infer promotion type from text"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['discount', 'off', '%', 'deal']):
            return 'discount'
        elif any(word in text_lower for word in ['giveaway', 'free', 'prize']):
            return 'giveaway'
        elif any(word in text_lower for word in ['night', 'theme', 'celebration']):
            return 'theme_night'
        else:
            return 'special_event'


def extract_all_promotions() -> pd.DataFrame:
    """
    Extract promotions from all team websites

    Returns:
        Combined DataFrame
    """
    dfs = []

    # Celtics
    try:
        celtics_scraper = CelticsPromotionsScraper()
        df_celtics = celtics_scraper.scrape_promotions()
        if not df_celtics.empty:
            dfs.append(df_celtics)
    except Exception as e:
        logger.error(f"Celtics promotions scraping failed: {e}")

    # Spurs
    try:
        spurs_scraper = SpursPromotionsScraper()
        df_spurs = spurs_scraper.scrape_promotions()
        if not df_spurs.empty:
            dfs.append(df_spurs)
    except Exception as e:
        logger.error(f"Spurs promotions scraping failed: {e}")

    if dfs:
        combined_df = pd.concat(dfs, ignore_index=True)
        logger.info(f"Extracted {len(combined_df)} total promotions")
        return combined_df
    else:
        logger.warning("No promotions data extracted")
        return pd.DataFrame()


if __name__ == "__main__":
    # Test extraction
    df = extract_all_promotions()
    print(f"Extracted {len(df)} promotions")
    if not df.empty:
        print(df[['team_name', 'promotion_name', 'promotion_type']].head())

        # Load to database
        loader = PromotionsLoader()
        count = loader.load(df)
        print(f"Loaded {count} promotions to database")
