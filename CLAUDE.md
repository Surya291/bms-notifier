# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

bms-notifier: A Python application that monitors BookMyShow event URLs and sends Telegram notifications when ticket status changes from "Coming Soon" to "Book Now".

## Project Structure

- `notifier.py` - Main application with scraper, notifier, and state tracking
- `config.yaml` - Configuration file for URLs, polling interval, and debug mode
- `.env` - Environment variables for Telegram credentials (not in git)
- `requirements.txt` - Python dependencies
- `state.json` - Auto-generated state tracking file
- `README.md` - Setup and usage instructions

## Key Components

1. **Config**: Loads configuration from YAML and environment variables
2. **BookMyShowScraper**: Fetches and parses BookMyShow URLs to extract booking status
3. **TelegramNotifier**: Sends formatted notifications via Telegram Bot API
4. **StateTracker**: Tracks status changes using JSON file persistence

## Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with Telegram credentials

# Edit config.yaml with URLs to monitor

# Run
python notifier.py
```

## Development Notes

- Debug mode (`debug_mode: true`) notifies on every poll for testing
- Production mode (`debug_mode: false`) only notifies on status changes to "Book Now"
- Default polling interval: 5 seconds (configurable)
- State persists across restarts via state.json
