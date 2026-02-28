#!/usr/bin/env python3
"""
BookMyShow Ticket Notifier
Monitors BookMyShow URLs for ticket status changes and sends Telegram notifications.
"""

import os
import sys
import time
import logging
import json
from typing import Dict, Optional, Tuple
from datetime import datetime

import requests
from bs4 import BeautifulSoup
import yaml
from dotenv import load_dotenv


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class Config:
    """Configuration management"""

    def __init__(self, config_path='config.yaml'):
        self.config_path = config_path
        self.urls = []
        self.polling_interval = 5
        self.debug_mode = False
        self.telegram_bot_token = None
        self.telegram_chat_id = None

    def load(self):
        """Load configuration from YAML and environment variables"""
        # Load environment variables
        load_dotenv()

        # Get Telegram credentials from environment
        self.telegram_bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

        if not self.telegram_bot_token or not self.telegram_chat_id:
            logger.error("Missing Telegram credentials in .env file")
            logger.error("Please set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
            sys.exit(1)

        # Load YAML configuration
        try:
            with open(self.config_path, 'r') as f:
                config_data = yaml.safe_load(f)
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            logger.error(f"Error parsing configuration file: {e}")
            sys.exit(1)

        # Validate and load configuration
        if 'urls' not in config_data or not config_data['urls']:
            logger.error("No URLs configured in config.yaml")
            sys.exit(1)

        self.urls = config_data['urls']
        self.polling_interval = config_data.get('polling_interval', 5)
        self.debug_mode = config_data.get('debug_mode', False)

        logger.info(f"Loaded configuration: {len(self.urls)} URLs, polling interval: {self.polling_interval}s")
        logger.info(f"Debug mode: {'ENABLED (will notify on every poll)' if self.debug_mode else 'DISABLED (will notify only on status changes)'}")


class BookMyShowScraper:
    """Scraper for BookMyShow event pages"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def fetch_booking_status(self, url: str, event_name: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Fetch the booking status from a BookMyShow URL

        Returns:
            Tuple of (status, error_message)
            status can be: 'coming_soon', 'book_now', 'unavailable', or None if error
        """
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Look for button or link text indicating status
            # BookMyShow typically uses buttons with text like "Coming Soon" or "Book Now"
            text_content = soup.get_text().lower()

            if 'book now' in text_content or 'book ticket' in text_content:
                return 'book_now', None
            elif 'coming soon' in text_content:
                return 'coming_soon', None
            else:
                # Check for sold out or other statuses
                if 'sold out' in text_content:
                    return 'sold_out', None
                return 'unavailable', None

        except requests.exceptions.Timeout:
            error_msg = f"Timeout while fetching {event_name}"
            logger.warning(error_msg)
            return None, error_msg
        except requests.exceptions.RequestException as e:
            error_msg = f"Error fetching {event_name}: {str(e)}"
            logger.warning(error_msg)
            return None, error_msg
        except Exception as e:
            error_msg = f"Unexpected error parsing {event_name}: {str(e)}"
            logger.error(error_msg)
            return None, error_msg


class TelegramNotifier:
    """Telegram notification sender"""

    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    def send_message(self, message: str) -> bool:
        """
        Send a message via Telegram Bot API

        Returns:
            True if successful, False otherwise
        """
        try:
            payload = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }

            response = requests.post(self.api_url, json=payload, timeout=10)
            response.raise_for_status()

            logger.info("Telegram notification sent successfully")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send Telegram notification: {str(e)}")
            return False

    def send_booking_alert(self, event_name: str, url: str, status: str, debug_mode: bool = False):
        """Send a formatted booking alert"""
        if debug_mode:
            message = (
                f"🔍 <b>DEBUG: Status Check</b>\n\n"
                f"Event: {event_name}\n"
                f"Status: {status.upper().replace('_', ' ')}\n"
                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            )
        else:
            message = (
                f"🎉 <b>TICKETS NOW AVAILABLE!</b>\n\n"
                f"Event: {event_name}\n"
                f"Status: BOOK NOW\n\n"
                f"🔗 <a href='{url}'>BOOK TICKETS NOW</a>\n\n"
                f"⏰ Notified at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )

        return self.send_message(message)

    def send_startup_message(self, url_count: int, polling_interval: int, debug_mode: bool):
        """Send a message when the notifier starts"""
        mode = "DEBUG (notifying on every poll)" if debug_mode else "PRODUCTION (notifying only on changes)"
        message = (
            f"🚀 <b>BMS Notifier Started</b>\n\n"
            f"Monitoring {url_count} event(s)\n"
            f"Polling interval: {polling_interval} seconds\n"
            f"Mode: {mode}\n"
            f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        self.send_message(message)


class StateTracker:
    """Track state changes for URLs"""

    def __init__(self, state_file='state.json'):
        self.state_file = state_file
        self.state = {}
        self.load_state()

    def load_state(self):
        """Load state from file"""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    self.state = json.load(f)
                logger.info(f"Loaded state for {len(self.state)} URLs")
        except Exception as e:
            logger.warning(f"Could not load state file: {e}")
            self.state = {}

    def save_state(self):
        """Save state to file"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save state file: {e}")

    def get_status(self, url: str) -> Optional[str]:
        """Get the last known status for a URL"""
        return self.state.get(url, {}).get('status')

    def update_status(self, url: str, status: str, event_name: str):
        """Update the status for a URL"""
        self.state[url] = {
            'status': status,
            'event_name': event_name,
            'last_updated': datetime.now().isoformat()
        }
        self.save_state()

    def has_changed(self, url: str, new_status: str) -> bool:
        """Check if status has changed"""
        old_status = self.get_status(url)
        return old_status != new_status


def main():
    """Main application loop"""
    logger.info("Starting BookMyShow Ticket Notifier")

    # Load configuration
    config = Config()
    config.load()

    # Initialize components
    scraper = BookMyShowScraper()
    notifier = TelegramNotifier(config.telegram_bot_token, config.telegram_chat_id)
    state_tracker = StateTracker()

    # Send startup notification
    notifier.send_startup_message(
        len(config.urls),
        config.polling_interval,
        config.debug_mode
    )

    logger.info("Starting monitoring loop...")

    try:
        while True:
            for url_config in config.urls:
                url = url_config['url']
                event_name = url_config['name']

                logger.info(f"Checking: {event_name}")

                # Fetch current status
                status, error = scraper.fetch_booking_status(url, event_name)

                if status is None:
                    logger.warning(f"Could not fetch status for {event_name}: {error}")
                    continue

                logger.info(f"{event_name}: {status.upper().replace('_', ' ')}")

                # Check if status has changed
                has_changed = state_tracker.has_changed(url, status)

                # In debug mode, notify on every poll
                # In production mode, only notify when status changes to 'book_now'
                if config.debug_mode:
                    notifier.send_booking_alert(event_name, url, status, debug_mode=True)
                elif has_changed and status == 'book_now':
                    logger.info(f"🎉 STATUS CHANGE DETECTED: {event_name} is now BOOK NOW!")
                    notifier.send_booking_alert(event_name, url, status, debug_mode=False)

                # Update state
                state_tracker.update_status(url, status, event_name)

            # Sleep until next poll
            logger.info(f"Sleeping for {config.polling_interval} seconds...\n")
            time.sleep(config.polling_interval)

    except KeyboardInterrupt:
        logger.info("\nNotifier stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error in main loop: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
