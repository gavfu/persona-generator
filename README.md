# Persona Generator

Automated account registration tool for Outlook, Gmail, and Twitter using [browser-use](https://github.com/browser-use/browser-use) with BitBrowser fingerprint browser.

## Features

- 📧 Automated Outlook email registration
- 🔔 Notification system (Email, DingTalk)
- 🗄️ SQLite database for account management
- 🤖 AI-powered browser automation with browser-use

## Quick Start

### 1. Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager
- [BitBrowser](https://www.bitbrowser.net/) fingerprint browser
- Browser-Use API key (get free credits at https://cloud.browser-use.com/new-api-key)

### 2. Install uv

```bash
pip install uv
```

Or refer to the [uv official documentation](https://docs.astral.sh/uv/#getting-started)

### 3. Create Virtual Environment

```bash
uv venv --python 3.11
source .venv/bin/activate
# Windows: .venv\Scripts\activate
```

### 4. Install Dependencies

```bash
uv sync
```

### 5. Install Chromium

```bash
uvx browser-use install
```

### 6. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```bash
# Required
BROWSER_USE_API_KEY=your_api_key_here

# BitBrowser CDP URL (get this from BitBrowser after opening a browser window)
BITBROWSER_CDP_URL=ws://127.0.0.1:9222/devtools/browser/your-browser-id

# Optional: DingTalk notifications
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN

# Optional: Email notifications
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
NOTIFICATION_FROM_EMAIL=your_email@gmail.com
NOTIFICATION_TO_EMAILS=recipient1@email.com,recipient2@email.com
```

### 7. Initialize Database

Run database migrations to create the schema:

```bash
uv run ./database/init_db.py migrate
```

Optionally, seed with test data:

```bash
uv run ./database/init_db.py seed
```

To view all accounts:

```bash
uv run ./database/init_db.py show
```

To reset database (delete and recreate):

```bash
uv run ./database/init_db.py reset
```

## Database Schema

### Account Table

Stores persona information for account registration:

| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER | Primary key |
| account_name | TEXT | Display name (can include emoji) |
| username | TEXT | Unique @handle |
| email_address | TEXT | Base email for registration |
| birthday | DATE | Birthday for verification |
| bio | TEXT | User bio (nullable) |
| avatar_prompt | TEXT | Prompt for avatar generation |
| avatar_url | TEXT | URL if avatar exists |
| header_picture_prompt | TEXT | Prompt for header image |
| header_picture_url | TEXT | URL if header exists |
| location | TEXT | User location |

### Outlook Table

Stores registered Outlook email information:

| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER | Primary key |
| account_id | INTEGER | Foreign key to account |
| email | TEXT | Registered Outlook email |
| password | TEXT | Account password |
| first_name | TEXT | Registration first name |
| last_name | TEXT | Registration last name |
| birthday | DATE | Registration birthday |
| country | TEXT | Registration country |
| registration_status | TEXT | pending/success/failed/blocked |
| registration_error | TEXT | Error message if failed |

## Usage

### Start BitBrowser

1. Open BitBrowser and create a browser profile
2. Start the browser profile
3. Copy the CDP URL from BitBrowser (usually shown in the debug info)
4. Update `BITBROWSER_CDP_URL` in your `.env` file

### Register Outlook Accounts

List all accounts and their registration status:

```bash
uv run ./register_outlook.py --list
```

View detailed registration info for a specific account:

```bash
uv run ./register_outlook.py --show 1
```

Register a specific account:

```bash
uv run ./register_outlook.py --account-id 1
```

Register all pending accounts:

```bash
uv run ./register_outlook.py --all
```

Specify a custom CDP URL:

```bash
uv run ./register_outlook.py --all --cdp-url "ws://127.0.0.1:10000/devtools/browser/xxx"
```

### Continue Interrupted Registration

If registration is blocked by CAPTCHA or verification that requires human intervention:

1. The system will mark the registration as "blocked" and show a message
2. Complete the CAPTCHA or verification manually in the browser
3. Run the continue command to resume registration:

```bash
uv run ./register_outlook.py --continue 1
```

The `--continue` option will:
- Check the current page state in the active browser tab
- Complete any remaining registration steps
- Report success or failure

**Note**: Do not close the browser tab between the blocked state and running `--continue`.

### Reset Registration Status

To reset an account's Outlook registration (delete the outlook record and start fresh):

```bash
# With confirmation prompt
uv run ./register_outlook.py --reset 1

# Skip confirmation
uv run ./register_outlook.py --reset 1 --force
```

This is useful when:
- A registration failed and you want to retry with fresh credentials
- You want to re-register an account with different settings

## Notifications

The system sends notifications when:
- Registration fails
- Registration is blocked (CAPTCHA, verification required)
- Human intervention is needed

### Supported Backends

1. **DingTalk**: Sends markdown messages to a DingTalk robot webhook
2. **Email**: Sends HTML/text emails via SMTP

### Adding Custom Notification Backends

Create a new backend by extending `NotificationBackend`:

```python
from src.notifications.base import NotificationBackend, Notification

class MyCustomBackend(NotificationBackend):
    @property
    def name(self) -> str:
        return "my_backend"
    
    def is_configured(self) -> bool:
        # Check if backend is properly configured
        return True
    
    async def send(self, notification: Notification) -> bool:
        # Implement sending logic
        return True
```

## Project Structure

```
persona-generator/
├── database/
│   ├── migrations/           # SQL migration files
│   │   ├── 001_create_account_table.sql
│   │   └── 002_create_outlook_table.sql
│   ├── seeds/                # Test data
│   │   └── 001_test_accounts.sql
│   ├── init_db.py            # Database initialization script
│   └── account.db            # SQLite database (created after init)
├── src/
│   ├── models/               # Database models
│   │   ├── account.py
│   │   ├── outlook.py
│   │   └── database.py
│   ├── notifications/        # Notification backends
│   │   ├── base.py
│   │   ├── email_backend.py
│   │   └── dingtalk_backend.py
│   └── registration/         # Registration automation
│       └── outlook.py
├── register_outlook.py       # CLI entry point
├── pyproject.toml
├── .env.example
└── README.md
```

## Common Commands

### Development Environment

```bash
# Create virtual environment
uv venv --python 3.11
source .venv/bin/activate

# Install all dependencies
uv sync

# Install dev dependencies
uv sync --dev

# Add new dependency
uv pip install package_name

# Update all dependencies
uv sync --upgrade
```

### Run Scripts

```bash
# Run Python script
uv run register_outlook.py --list

# Or run directly after activating virtual environment
python register_outlook.py --all
```

### Browser Use Related

```bash
# Install Chromium
uvx browser-use install

# Check installed version
python -c "import browser_use; print(browser_use.__version__)"
```

## Troubleshooting

### CAPTCHA or Verification Required

If the registration process encounters CAPTCHA or phone verification:
1. The system will mark the registration as "blocked"
2. A notification will be sent
3. Complete the verification manually in the browser
4. Re-run the registration

### Browser Connection Failed

Ensure:
1. BitBrowser is running
2. The browser profile is started
3. The CDP URL is correct (check BitBrowser debug info)

### Rate Limiting

Microsoft may rate-limit registration attempts. The system automatically adds delays between registrations, but you may need to:
1. Wait a few hours before retrying
2. Use different browser profiles
3. Use proxies

## Resources

- [Browser Use Documentation](https://docs.browser-use.com)
- [Browser Use GitHub](https://github.com/browser-use/browser-use)
- [uv Documentation](https://docs.astral.sh/uv)
- [ChatBrowserUse API](https://cloud.browser-use.com)

## License

MIT
