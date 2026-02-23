# Jira Sprint Reporter

Automated bi-weekly sprint reporting system that fetches completed stories and tasks from Jira and generates comprehensive Google Sheets reports with tabs for each sprint.

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 🎯 Features

- **Automated Sprint Reporting**: Runs bi-weekly to generate sprint completion reports
- **Google Sheets Integration**: Creates professional, formatted spreadsheets
- **Multi-Sprint Support**: Generates separate tabs for each sprint
- **Concise Summaries**: 2-line descriptions combining issue title and description
- **Jira API Integration**: Direct access to Jira projects and sprints
- **Flexible Execution**: Manual runs or automated via cron

## 📊 Output Format

Each Google Sheet includes:
- **Separate tab per sprint** with sprint metadata (name, dates, state)
- **Completed tasks table** with:
  - Key (Jira issue key)
  - Summary (2-line description: title + truncated description)
  - Type (Story/Task)
  - Status (Done/Closed/Resolved)
  - Assignee
  - Created & Resolved dates
  - Direct link to Jira issue

### Example Output

![Sprint Report Example](https://docs.google.com/spreadsheets/d/13peaGLR45QFKY07WIunr9J31akCFJPI_xNXsDfXBQpg)

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- Google Cloud SDK (`gcloud`)
- Jira API token
- Access to a Jira project with sprints

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/aditya-raghunath22/jira-sprint-reporter.git
   cd jira-sprint-reporter
   ```

2. **Install dependencies**
   ```bash
   pip3 install --upgrade gspread google-auth google-api-python-client requests
   ```

3. **Set up Google Cloud authentication**
   ```bash
   gcloud auth login --enable-gdrive-access
   ```

4. **Configure Jira credentials**

   Edit the configuration in `jira_sprint_reporter.py`:
   ```python
   JIRA_BASE_URL = "https://your-company.atlassian.net"
   JIRA_EMAIL = "your-email@company.com"
   JIRA_TOKEN = "your-jira-api-token"
   JIRA_PROJECT_KEY = "YOUR-PROJECT"
   JIRA_BOARD_ID = "your-board-id"
   ```

   **Get your Jira API token**: https://id.atlassian.com/manage-profile/security/api-tokens

### Usage

#### Manual Run

```bash
# Generate report for all sprints
python3 jira_sprint_reporter.py

# Populate specific sprint (edit populate_sprint_sheet.py first)
python3 populate_sprint_sheet.py
```

#### Set Up Bi-Weekly Automation

```bash
# Set up cron job (runs every Monday at 9:00 AM with bi-weekly logic)
bash setup_cron.sh

# Or use macOS LaunchAgent
bash setup_sprint_automation.sh
```

## 📁 File Structure

```
jira-sprint-reporter/
├── jira_sprint_reporter.py      # Main automation script
├── populate_sprint_sheet.py     # Single sprint population script
├── run_sprint_report.sh         # Wrapper with bi-weekly logic
├── setup_cron.sh                # Cron automation setup
├── setup_sprint_automation.sh   # LaunchAgent setup (macOS)
├── README.md                    # This file
└── .gitignore                   # Git ignore patterns
```

## 🔧 Configuration

### Jira Configuration

In `jira_sprint_reporter.py`, configure:

```python
JIRA_BASE_URL = "https://your-company.atlassian.net"
JIRA_EMAIL = "your-email@company.com"
JIRA_TOKEN = "your-api-token"
JIRA_PROJECT_KEY = "PROJECTKEY"  # e.g., "VMS"
JIRA_BOARD_ID = "12345"          # Found in board URL
```

### Single Sprint Configuration

In `populate_sprint_sheet.py`:

```python
SPRINT_NAME = "Sprint Name"
SPRINT_ID = "12345"              # Found in sprint URL
SHEET_ID = "your-sheet-id"       # Found in Google Sheets URL
```

## 🔄 Bi-Weekly Automation

The automation uses a wrapper script that tracks the last run date and only executes if 12+ days have passed:

- **Cron schedule**: Every Monday at 9:00 AM
- **Bi-weekly logic**: Automatically skips if run < 12 days ago
- **Force run**: Use `--force` flag to bypass the check

```bash
# Force a manual run
bash run_sprint_report.sh --force

# View logs
tail -f ~/jira_sprint_reporter.log
tail -f ~/jira_sprint_reporter_cron.log
```

## 📝 Management Commands

```bash
# List cron jobs
crontab -l

# Remove automation
crontab -l | grep -v 'run_sprint_report.sh' | crontab -

# Test Google authentication
gcloud auth print-access-token

# Test Jira authentication
curl -u "email@company.com:API_TOKEN" \
  "https://your-company.atlassian.net/rest/api/3/myself"
```

## 🛠️ Troubleshooting

### Authentication Issues

**Google Drive access denied**
```bash
gcloud auth login --enable-gdrive-access
```

**Jira 401 Unauthorized**
- Verify API token is current: https://id.atlassian.com/manage-profile/security/api-tokens
- Check email address matches Jira account
- Update token in script configuration

### No Sprints Found

- Verify `JIRA_BOARD_ID` is correct (check board URL)
- Ensure you have access to the project
- Check if sprints exist on the board

### Cron Not Running

```bash
# Check cron logs
tail -f ~/jira_sprint_reporter_cron.log

# Verify cron entry
crontab -l | grep sprint

# Test manual run
bash ~/run_sprint_report.sh --force
```

## 🔐 Security Notes

- **Never commit credentials** to version control
- API tokens are stored in plain text in scripts
- Consider using environment variables for sensitive data
- `.gitignore` excludes credential files

### Using Environment Variables (Recommended)

```bash
# Set environment variables
export JIRA_EMAIL="your-email@company.com"
export JIRA_TOKEN="your-api-token"

# Modify scripts to read from environment
JIRA_EMAIL = os.environ.get('JIRA_EMAIL')
JIRA_TOKEN = os.environ.get('JIRA_TOKEN')
```

## 📊 Example Reports

- **Multi-Sprint Report**: https://docs.google.com/spreadsheets/d/13peaGLR45QFKY07WIunr9J31akCFJPI_xNXsDfXBQpg
- **Single Sprint Report**: https://docs.google.com/spreadsheets/d/1oTmFJ_eAFZLz1_yUgHjRVk_U6gP4AYfliRC96UY0SLQ

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [gspread](https://github.com/burnash/gspread) for Google Sheets API
- Uses [requests](https://requests.readthedocs.io/) for Jira API calls
- Powered by [Google Cloud SDK](https://cloud.google.com/sdk)

## 📧 Contact

Aditya Raghunath - [@aditya-raghunath22](https://github.com/aditya-raghunath22)

Project Link: [https://github.com/aditya-raghunath22/jira-sprint-reporter](https://github.com/aditya-raghunath22/jira-sprint-reporter)

---

**Made with ❤️ using [Claude Code](https://claude.com/claude-code)**
