# Tennis Coaching Availability Monitor

Automated monitoring system for tennis coaching classes at Tower Hamlets venues. Checks for available Intermediate and Advanced adult classes 3 times daily and sends email notifications when new classes become available for booking.

## Features

- **Automated Checking**: Runs 3 times daily (8 AM, 2 PM, 8 PM UK time) via GitHub Actions
- **Smart Notifications**: Only emails when NEW classes become available (prevents spam)
- **Multi-Venue Support**: Monitors St Johns Park, Poplar Rec Ground, and Ropemakers Field
- **Level Filtering**: Focuses on Intermediate and Advanced adult classes
- **Beautiful Email Reports**: HTML-formatted emails with class details and direct booking links
- **State Management**: Tracks notified classes to avoid duplicate notifications
- **Free to Run**: Uses GitHub Actions (no server costs)
- **Comprehensive Logging**: Detailed logs for troubleshooting

## Monitored Venues

- **St Johns Park** (Isle of Dogs, E14 3PE)
- **Poplar Rec Ground**
- **Ropemakers Field**

## Target Classes

- **Intermediate**: For players with solid understanding and basic skills
- **Advanced**: For experienced players with technical proficiency

## Setup Instructions

### 1. Fork or Clone Repository

```bash
git clone <your-repo-url>
cd tennis-coaching-monitor
```

### 2. Configure Email (Gmail)

#### Create Gmail App Password

1. Go to your Google Account settings
2. Navigate to Security → 2-Step Verification (enable if not already)
3. Scroll to "App passwords"
4. Generate a new app password for "Mail"
5. Save the 16-character password

### 3. Configure GitHub Secrets

Go to your GitHub repository → Settings → Secrets and variables → Actions → New repository secret

Add the following secrets:

| Secret Name | Value | Description |
|-------------|-------|-------------|
| `EMAIL_USER` | your-email@gmail.com | Your Gmail address |
| `EMAIL_PASSWORD` | xxxx xxxx xxxx xxxx | Gmail app-specific password |
| `NOTIFICATION_EMAIL` | recipient@email.com | Email to receive notifications |
| `SMTP_SERVER` | smtp.gmail.com | (Optional) SMTP server |
| `SMTP_PORT` | 587 | (Optional) SMTP port |

**Note**: `SMTP_SERVER` and `SMTP_PORT` have defaults and are optional. Only set them if using a different email provider.

### 4. Enable GitHub Actions

1. Go to your repository → Actions tab
2. If prompted, enable GitHub Actions
3. The workflow will run automatically on schedule
4. You can also trigger manually using "Run workflow"

### 5. Test the Setup

#### Local Testing

```bash
# Install dependencies
pip install -r requirements.txt

# Test the checker (no email)
python coaching_checker.py

# Test full workflow with email (requires env vars)
export EMAIL_USER="your-email@gmail.com"
export EMAIL_PASSWORD="your-app-password"
export NOTIFICATION_EMAIL="recipient@email.com"
python github_runner.py
```

#### GitHub Actions Testing

1. Go to Actions tab
2. Select "Tennis Coaching Monitor" workflow
3. Click "Run workflow"
4. Check email for notification
5. View logs for detailed output

## Project Structure

```
tennis-coaching-monitor/
├── coaching_checker.py         # Core web scraping class
├── github_runner.py            # GitHub Actions orchestrator
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── .github/
│   └── workflows/
│       └── coaching_monitor.yml  # GitHub Actions workflow
└── notified_classes.json       # State file (auto-generated)
```

## How It Works

### 1. Web Scraping (`coaching_checker.py`)

- Connects to `https://tennistowerhamlets.com/coaching`
- Applies filters:
  - Age group: Adults (18+ years)
  - Venues: St Johns Park, Poplar Rec Ground, Ropemakers Field
- Parses HTML to extract class information:
  - Class name and level
  - Venue and location
  - Schedule and remaining sessions
  - Cost per session
  - Coaches
  - Availability status
- Returns only Intermediate and Advanced classes that are available for booking

### 2. State Management (`github_runner.py`)

- Loads `notified_classes.json` (tracks previously notified classes)
- Compares current availability with previous state
- Identifies NEW classes (not previously notified)
- Sends email only if new classes found
- Updates state file with current availability

### 3. Email Notification

**Sent when:**
- New classes become available for booking
- First run (to confirm setup)

**Email contains:**
- NEW classes section (highlighted)
- All currently available classes (grouped by venue)
- Class details: level, schedule, remaining sessions, cost
- Direct "Book Now" links
- Timestamp of check

**Not sent when:**
- No changes in availability
- No classes available
- Same classes as last check

### 4. Scheduling

GitHub Actions runs the workflow:
- **8 AM UK time** (8:00 UTC) - Morning check
- **2 PM UK time** (14:00 UTC) - Afternoon check
- **8 PM UK time** (20:00 UTC) - Evening check

Can also be triggered manually via GitHub Actions interface.

## Customization

### Change Monitored Venues

Edit `coaching_checker.py`:

```python
self.venues = {
    '255': 'St Johns Park',
    '253': 'Poplar Rec Ground',
    '254': 'Ropemakers Field',
    # Add more venues:
    '251': 'Bethnal Green Gardens',
    '252': 'King Edward Memorial Park',
    '256': 'Victoria Park',
}
```

### Change Target Skill Levels

Edit `coaching_checker.py`:

```python
self.target_levels = ['Intermediate', 'Advanced', 'Beginner']
```

### Change Check Frequency

Edit `.github/workflows/coaching_monitor.yml`:

```yaml
schedule:
  # Every 2 hours from 6 AM to 10 PM UK time
  - cron: '0 6-22/2 * * *'

  # Or once daily at 9 AM UK time
  - cron: '0 9 * * *'
```

### Change Email Style

Edit `github_runner.py` → `format_availability_email()` method to customize:
- Colors and styling
- Email structure
- Badge designs
- Button styling

## Troubleshooting

### No Emails Received

1. **Check GitHub Actions logs**
   - Go to Actions tab → Latest run
   - Look for "Run coaching availability checker" step
   - Check for error messages

2. **Verify secrets**
   - Settings → Secrets → Actions
   - Ensure all required secrets are set correctly

3. **Check Gmail**
   - Verify app password is correct
   - Check spam/junk folder
   - Ensure 2-step verification is enabled

4. **Test locally**
   ```bash
   export EMAIL_USER="your-email@gmail.com"
   export EMAIL_PASSWORD="your-app-password"
   export NOTIFICATION_EMAIL="recipient@email.com"
   python github_runner.py
   ```

### Email Sending Fails

**Error: "Username and Password not accepted"**
- Generate a new Gmail app password
- Update `EMAIL_PASSWORD` secret

**Error: "Connection refused"**
- Check `SMTP_SERVER` (should be `smtp.gmail.com`)
- Check `SMTP_PORT` (should be `587`)

### No Classes Found

- Website structure may have changed
- Check logs for parsing errors
- Verify venue IDs and filters are correct
- Test manually: https://tennistowerhamlets.com/coaching?filter_venue=255&filter_age_groups[]=5

### Workflow Not Running

- Go to Actions tab → Enable workflows if disabled
- Check cron schedule format
- Verify GitHub Actions is enabled for repository

## Logs and Debugging

### View Logs

1. Go to Actions tab
2. Click on latest workflow run
3. Click "check-coaching" job
4. Expand steps to view output

### Download Logs

1. Go to Actions tab
2. Click on workflow run
3. Scroll to "Artifacts" section
4. Download `logs-xxx` artifact

### State File

Download `state-xxx` artifact to see `notified_classes.json` and verify which classes have been notified.

## Email Example

```
Subject: 🎾 2 New Tennis Coaching Class(es) Available!

✨ Newly Available Classes (2)
┌─────────────────────────────────────┐
│ 🆕 INTERMEDIATE                     │
│ Autumn 25 Intermediate Monday       │
│ 📍 St Johns Park                    │
│ 📅 Mon 8th Sep–Mon 8th Dec          │
│ ⏱️ Remaining: 5/12 sessions         │
│ 💰 Cost: £8.50 per session          │
│ 👨‍🏫 Coached by: I Csonka, A Goxhuli │
│ [Book Now]                          │
└─────────────────────────────────────┘

All Available Classes (3)
...
```

## Contributing

Feel free to submit issues or pull requests for improvements!

## License

MIT License - feel free to use and modify as needed.

## Acknowledgments

- Built with Python, BeautifulSoup, and GitHub Actions
- Monitors Tower Hamlets tennis coaching via Courtside platform
- Inspired by the tennis court availability monitoring project

---

**Generated with Claude Code** 🤖
