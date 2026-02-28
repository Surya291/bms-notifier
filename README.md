# BookMyShow Ticket Notifier

A simple Python application that monitors BookMyShow event URLs and sends Telegram notifications when ticket status changes from "Coming Soon" to "Book Now".

## Features

- 🎫 Monitor multiple BookMyShow events simultaneously
- 📱 Instant Telegram notifications when tickets become available
- ⚙️ Configurable polling interval
- 🔍 Debug mode for testing
- 📊 Persistent state tracking
- 🛡️ Robust error handling

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow prompts to create your bot (provide a name and username)
4. Copy the bot token provided by BotFather
5. Start a chat with your new bot (search for it by username)
6. Send any message to the bot (e.g., "Hello")
7. Get your chat ID by visiting this URL in your browser (replace `<TOKEN>` with your bot token):
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
8. Look for `"chat":{"id":XXXXXXX}` in the JSON response
9. Copy the chat ID number

### 3. Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your credentials
# TELEGRAM_BOT_TOKEN=your_bot_token_here
# TELEGRAM_CHAT_ID=your_chat_id_here
```

### 4. Configure URLs to Monitor

Edit `config.yaml` and add the BookMyShow URLs you want to monitor:

```yaml
urls:
  - url: "https://in.bookmyshow.com/sports/your-event-url"
    name: "Your Event Name"

polling_interval: 5  # Check every 5 seconds
debug_mode: true     # Set to false for production
```

### 5. Run the Notifier

```bash
python notifier.py
```

## Configuration

### config.yaml

- **urls**: List of events to monitor
  - **url**: BookMyShow event URL
  - **name**: Display name for the event
- **polling_interval**: How often to check (in seconds)
- **debug_mode**:
  - `true`: Sends notification on every poll (for testing)
  - `false`: Only sends notification when status changes to "Book Now" (for production)

### .env

- **TELEGRAM_BOT_TOKEN**: Your Telegram bot token from BotFather
- **TELEGRAM_CHAT_ID**: Your Telegram chat ID

## Modes

### Debug Mode (`debug_mode: true`)

- Sends a notification on **every poll** with current status
- Useful for testing that everything works
- Shows timestamp and current status for each check

### Production Mode (`debug_mode: false`)

- Only sends notification when status changes to "Book Now"
- Recommended for actual monitoring
- Reduces notification spam

## State Tracking

The application saves the last known status of each URL in `state.json`. This file:
- Is automatically created on first run
- Persists status between restarts
- Helps detect status changes

## Logging

The application logs all activities to the console:
- Application start/stop
- Each URL check
- Status changes detected
- Notifications sent
- Errors encountered

## Example Output

```
[2026-02-28 10:30:00] [INFO] Starting BookMyShow Ticket Notifier
[2026-02-28 10:30:00] [INFO] Loaded configuration: 3 URLs, polling interval: 5s
[2026-02-28 10:30:00] [INFO] Debug mode: ENABLED (will notify on every poll)
[2026-02-28 10:30:00] [INFO] Starting monitoring loop...
[2026-02-28 10:30:01] [INFO] Checking: Super 8 Match 12
[2026-02-28 10:30:02] [INFO] Super 8 Match 12: COMING SOON
[2026-02-28 10:30:02] [INFO] Telegram notification sent successfully
[2026-02-28 10:30:02] [INFO] Sleeping for 5 seconds...
```

## Troubleshooting

### "Missing Telegram credentials in .env file"
- Make sure you created `.env` file (not `.env.example`)
- Verify the file contains both `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`

### "Configuration file not found"
- Make sure `config.yaml` exists in the same directory as `notifier.py`

### Not receiving Telegram notifications
- Verify your bot token is correct
- Make sure you've sent at least one message to your bot
- Check that your chat ID is correct (should be a number)
- Try sending a test message using the Telegram API URL

### "Timeout while fetching"
- Check your internet connection
- The BookMyShow server might be slow or down
- Consider increasing the timeout in the code

## File Structure

```
bms-notifier/
├── notifier.py          # Main application
├── config.yaml          # Configuration file
├── .env                 # Environment variables (not in git)
├── .env.example         # Example environment file
├── requirements.txt     # Python dependencies
├── state.json           # State tracking (auto-generated)
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

## Safety Notes

- The `.env` file is excluded from git (contains sensitive data)
- State files are also excluded from git
- Default polling interval is 5 seconds - adjust if needed to avoid rate limiting
- The application handles network errors gracefully and continues running

## Stopping the Application

Press `Ctrl+C` to stop the notifier gracefully.

## License

This is a personal utility project. Use at your own discretion.
