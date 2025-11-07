#!/usr/bin/env python3
"""
Tennis Coaching Availability Checker for Tower Hamlets
Monitors intermediate and advanced adult coaching classes at specified venues.
"""

import requests
from bs4 import BeautifulSoup
import logging
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re


class CoachingChecker:
    """
    Checks availability of tennis coaching classes at Tower Hamlets venues.
    Focuses on Intermediate and Advanced adult classes.
    """

    def __init__(self):
        """Initialize the coaching checker with session and configuration."""
        self.base_url = "https://tennistowerhamlets.com"
        self.coaching_url = f"{self.base_url}/coaching"

        # Venue IDs to monitor
        self.venues = {
            '255': 'St Johns Park',
            '253': 'Poplar Rec Ground',
            '254': 'Ropemakers Field'
        }

        # Target skill levels
        self.target_levels = ['Intermediate', 'Advanced']

        # Setup session with headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })

        # Setup logging
        self.logger = logging.getLogger(__name__)

    def initialize_session(self) -> bool:
        """
        Initialize session by visiting the main coaching page.
        This establishes cookies and session state.

        Returns:
            bool: True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing session...")
            response = self.session.get(self.coaching_url, timeout=30)
            response.raise_for_status()
            self.logger.info("Session initialized successfully")
            return True
        except requests.RequestException as e:
            self.logger.error(f"Failed to initialize session: {e}")
            return False

    def check_coaching_availability(self, venue_id: str, from_date: Optional[str] = None) -> List[Dict]:
        """
        Check coaching availability for a specific venue.

        Args:
            venue_id: Venue ID to check (e.g., '255' for St Johns Park)
            from_date: Optional start date in YYYY-MM-DD format (defaults to today)

        Returns:
            List of available coaching classes with details
        """
        if from_date is None:
            from_date = datetime.now().strftime('%Y-%m-%d')

        # Build URL with filters
        # filter_venue=255&filter_age_groups[]=5 (Adults 18+)
        params = {
            'filter_venue': venue_id,
            'filter_age_groups[]': '5',  # Adults
            'filter_from': from_date,
            'filter_to': ''  # Open-ended
        }

        try:
            self.logger.info(f"Checking availability for venue {venue_id} ({self.venues.get(venue_id, 'Unknown')})")
            response = self.session.get(self.coaching_url, params=params, timeout=30)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, 'lxml')

            # Find all coaching programme cards
            classes = []
            # Find the programmes container first
            programmes_div = soup.find('div', class_='programmes')
            if not programmes_div:
                self.logger.warning(f"No programmes div found for venue {venue_id}")
                return []

            # Find all cards within the programmes div
            all_cards = programmes_div.find_all('div', class_='card')

            # Filter for adult programme cards
            programme_cards = [
                card for card in all_cards
                if 'programme' in card.get('class', []) and 'adults' in card.get('class', [])
            ]

            self.logger.info(f"Found {len(programme_cards)} total adult classes for venue {venue_id}")

            for card in programme_cards:
                class_info = self._parse_class_card(card, venue_id)
                if class_info:
                    classes.append(class_info)

            return classes

        except requests.RequestException as e:
            self.logger.error(f"Failed to check availability for venue {venue_id}: {e}")
            return []

    def _parse_class_card(self, card, venue_id: str) -> Optional[Dict]:
        """
        Parse a coaching class card to extract relevant information.

        Args:
            card: BeautifulSoup element representing a class card
            venue_id: Venue ID for this class

        Returns:
            Dictionary with class details or None if parsing fails
        """
        try:
            # Extract class name/heading
            heading_elem = card.find('div', class_='heading')
            if not heading_elem:
                return None
            class_name = heading_elem.text.strip()

            # Check if this is an Intermediate or Advanced class
            level = None
            for target_level in self.target_levels:
                if target_level.lower() in class_name.lower():
                    level = target_level
                    break

            # Skip if not target level
            if level is None:
                return None

            # Extract location
            location_elem = card.find('div', class_='location')
            location = location_elem.text.strip() if location_elem else 'Unknown'

            # Extract time/schedule
            time_elem = card.find('div', class_='time')
            schedule = time_elem.text.strip() if time_elem else 'Unknown'

            # Parse remaining sessions if available
            remaining_sessions = None
            if time_elem:
                remaining_match = re.search(r'Remaining sessions:\s*(\d+)\s*out of\s*(\d+)', schedule)
                if remaining_match:
                    remaining_sessions = f"{remaining_match.group(1)}/{remaining_match.group(2)}"

            # Extract cost
            cost_elem = card.find('div', class_='cost')
            cost = None
            if cost_elem:
                cost_text = cost_elem.text.strip()
                # Extract price (e.g., "£8.50")
                price_match = re.search(r'£[\d.]+', cost_text)
                if price_match:
                    cost = price_match.group(0)

            # Extract coaches
            coached_elem = card.find('div', class_='coached')
            coaches = []
            if coached_elem:
                coach_links = coached_elem.find_all('a')
                coaches = [link.text.strip() for link in coach_links]

            # Extract description
            description_elem = card.find('div', class_='description')
            description = None
            if description_elem:
                desc_text = description_elem.text.strip()
                # Clean up extra whitespace
                description = ' '.join(desc_text.split())

            # Check availability status
            controls_elem = card.find('div', class_='controls')
            is_available = False
            booking_url = None

            if controls_elem:
                # Check for "Book now" button
                book_form = controls_elem.find('form')
                if book_form:
                    is_available = True
                    action = book_form.get('action', '')
                    if action:
                        booking_url = f"{self.base_url}{action}"
                else:
                    # Check for "Sold out" text
                    sold_out = controls_elem.find('p', string=re.compile('Sold out', re.IGNORECASE))
                    is_available = sold_out is None

            # Extract class ID from card id attribute
            class_id = card.get('id', '')

            # Build result dictionary
            class_info = {
                'id': class_id,
                'name': class_name,
                'level': level,
                'venue_id': venue_id,
                'venue_name': self.venues.get(venue_id, 'Unknown'),
                'location': location,
                'schedule': schedule,
                'remaining_sessions': remaining_sessions,
                'cost': cost,
                'coaches': coaches,
                'description': description,
                'is_available': is_available,
                'booking_url': booking_url,
                'checked_at': datetime.now().isoformat()
            }

            return class_info

        except Exception as e:
            self.logger.error(f"Error parsing class card: {e}")
            return None

    def get_all_available_classes(self) -> Dict[str, List[Dict]]:
        """
        Check all monitored venues and return available classes.

        Returns:
            Dictionary mapping venue names to lists of available classes
        """
        all_classes = {}

        if not self.initialize_session():
            self.logger.error("Failed to initialize session")
            return all_classes

        for venue_id, venue_name in self.venues.items():
            self.logger.info(f"\nChecking {venue_name}...")
            classes = self.check_coaching_availability(venue_id)

            # Filter for available classes only
            available_classes = [c for c in classes if c['is_available']]

            if available_classes:
                all_classes[venue_name] = available_classes
                self.logger.info(f"Found {len(available_classes)} available classes at {venue_name}")
            else:
                self.logger.info(f"No available classes at {venue_name}")

            # Be respectful - wait between requests
            time.sleep(1)

        return all_classes

    def get_summary(self) -> str:
        """
        Get a text summary of all available classes.

        Returns:
            Formatted string summary
        """
        all_classes = self.get_all_available_classes()

        if not all_classes:
            return "No available Intermediate or Advanced classes found at monitored venues."

        summary_lines = ["=== Available Tennis Coaching Classes ===\n"]

        total_available = 0
        for venue_name, classes in all_classes.items():
            summary_lines.append(f"\n{venue_name}:")
            for cls in classes:
                total_available += 1
                summary_lines.append(f"  • {cls['name']}")
                summary_lines.append(f"    Schedule: {cls['schedule']}")
                if cls['remaining_sessions']:
                    summary_lines.append(f"    Remaining: {cls['remaining_sessions']}")
                if cls['cost']:
                    summary_lines.append(f"    Cost: {cls['cost']}")
                if cls['booking_url']:
                    summary_lines.append(f"    Book: {cls['booking_url']}")
                summary_lines.append("")

        summary_lines.append(f"\nTotal available classes: {total_available}")

        return "\n".join(summary_lines)


def main():
    """Main function for testing the checker."""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('coaching_check.log'),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info("Starting coaching availability check...")

    try:
        checker = CoachingChecker()
        summary = checker.get_summary()
        print("\n" + summary)

        logger.info("Check completed successfully")

    except Exception as e:
        logger.error(f"Error during check: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
