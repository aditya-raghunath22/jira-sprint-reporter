#!/usr/bin/env python3
"""
Populate Google Sheet with specific sprint data
"""
import sys
import subprocess
import requests
from requests.auth import HTTPBasicAuth
import gspread
from google.oauth2.credentials import Credentials

# Configuration
JIRA_BASE_URL = "https://your-company.atlassian.net"
JIRA_EMAIL = "your-email@company.com"
JIRA_TOKEN = "YOUR_JIRA_API_TOKEN_HERE"
SPRINT_NAME = "Your Sprint Name"
SPRINT_ID = "YOUR_SPRINT_ID"
SHEET_ID = "YOUR_GOOGLE_SHEET_ID"

def get_google_credentials():
    """Get Google credentials from gcloud"""
    result = subprocess.run(
        ['gcloud', 'auth', 'print-access-token'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise Exception("Failed to get gcloud access token")

    access_token = result.stdout.strip()
    return Credentials(access_token)

def search_sprint_issues(sprint_id):
    """Search for issues in a specific sprint using sprint ID"""
    auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_TOKEN)
    headers = {"Content-Type": "application/json"}

    # Use sprint ID directly in JQL
    jql = f'sprint = {sprint_id}'

    print(f"Searching with JQL: {jql}")
    url = f"{JIRA_BASE_URL}/rest/api/3/search/jql"
    payload = {
        "jql": jql,
        "maxResults": 100,
        "fields": ["key", "summary", "description", "status", "issuetype", "assignee", "created", "resolutiondate", "customfield_10020"]
    }

    try:
        response = requests.post(url, auth=auth, headers=headers, json=payload)
        if response.status_code == 200:
            data = response.json()
            issues = data.get('issues', [])
            print(f"  Found {len(issues)} issues")
            return issues
        else:
            print(f"  Error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print(f"  Exception: {e}")
        return []

def get_completed_issues(issues):
    """Filter for completed issues"""
    completed = []
    for issue in issues:
        status = issue.get('fields', {}).get('status', {}).get('name', '')
        if status in ['Done', 'Closed', 'Resolved']:
            completed.append(issue)
    return completed

def create_summary(title, description):
    """Create a concise 2-line summary from title and description"""
    # Start with the title
    summary_lines = [title]

    # Extract meaningful text from description
    if description:
        # Handle Atlassian Document Format (ADF) which is the new Jira format
        desc_text = ""
        if isinstance(description, dict):
            # ADF format - extract text from content
            def extract_text_from_adf(node):
                text = ""
                if isinstance(node, dict):
                    if node.get('type') == 'text':
                        text += node.get('text', '')
                    if 'content' in node:
                        for child in node['content']:
                            text += extract_text_from_adf(child) + " "
                return text

            desc_text = extract_text_from_adf(description).strip()
        else:
            # Plain text format
            desc_text = str(description).strip()

        # Clean and truncate description
        if desc_text:
            # Remove extra whitespace and newlines
            desc_text = ' '.join(desc_text.split())
            # Limit to ~100 characters for the second line
            if len(desc_text) > 100:
                desc_text = desc_text[:97] + "..."
            summary_lines.append(desc_text)

    # Return as 2-line string (or 1 line if no description)
    return '\n'.join(summary_lines[:2])

def format_issue_data(issues):
    """Format issues for Google Sheets"""
    rows = []
    for issue in issues:
        key = issue.get('key')
        fields = issue.get('fields', {})

        # Create concise summary from title and description
        title = fields.get('summary', '')
        description = fields.get('description', '')
        concise_summary = create_summary(title, description)

        row = {
            'Key': key,
            'Summary': concise_summary,
            'Type': fields.get('issuetype', {}).get('name', ''),
            'Status': fields.get('status', {}).get('name', ''),
            'Assignee': fields.get('assignee', {}).get('displayName', 'Unassigned') if fields.get('assignee') else 'Unassigned',
            'Created': fields.get('created', '')[:10] if fields.get('created') else '',
            'Resolved': fields.get('resolutiondate', '')[:10] if fields.get('resolutiondate') else '',
            'Link': f"{JIRA_BASE_URL}/browse/{key}"
        }
        rows.append(row)
    return rows

def update_google_sheet(sheet_id, data):
    """Update Google Sheet with sprint data"""
    print("\nUpdating Google Sheet...")

    creds = get_google_credentials()
    gc = gspread.authorize(creds)

    # Open the spreadsheet
    spreadsheet = gc.open_by_key(sheet_id)

    # Clear existing template sheet or create new worksheet
    try:
        worksheet = spreadsheet.worksheet("Your Sprint Name")
        worksheet.clear()
    except:
        # Create new worksheet if doesn't exist
        worksheet = spreadsheet.add_worksheet(title="Your Sprint Name", rows=100, cols=10)

    # Prepare data
    headers = ['Key', 'Summary', 'Type', 'Status', 'Assignee', 'Created', 'Resolved', 'Link']

    # Create rows
    rows = [
        [f'Sprint: {SPRINT_NAME}', f'Completed Tasks: {len(data)}', '', '', ''],
        [''],  # Empty row
        headers
    ]

    # Add issue data
    for item in data:
        row = [item.get(h, '') for h in headers]
        rows.append(row)

    # Update worksheet
    worksheet.update(rows, value_input_option='USER_ENTERED')

    # Format headers
    worksheet.format('A3:H3', {
        'backgroundColor': {'red': 0.26, 'green': 0.52, 'blue': 0.96},
        'textFormat': {'bold': True, 'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}}
    })

    # Format title
    worksheet.format('A1:E1', {
        'textFormat': {'bold': True, 'fontSize': 11}
    })

    # Format Summary column (B) to wrap text and adjust row height
    # Get the range for all data rows (starting from row 4, after headers)
    if len(data) > 0:
        summary_range = f'B4:B{3 + len(data)}'
        worksheet.format(summary_range, {
            'wrapStrategy': 'WRAP',
            'verticalAlignment': 'TOP'
        })

    print(f"✓ Updated sheet with {len(data)} completed tasks")
    print(f"  URL: {spreadsheet.url}")

    return spreadsheet.url

def main():
    print("=" * 60)
    print(f"Populating Sprint Sheet: {SPRINT_NAME}")
    print("=" * 60)

    # Search for sprint issues
    print("\nSearching for sprint issues...")
    print(f"Sprint ID: {SPRINT_ID}")
    issues = search_sprint_issues(SPRINT_ID)

    if not issues:
        print("\n⚠ No issues found for this sprint.")
        print("Please verify the sprint name or check if the sprint exists in Jira.")
        return 1

    print(f"\nFound {len(issues)} total issues in sprint")

    # Filter for completed
    completed = get_completed_issues(issues)
    print(f"Found {len(completed)} completed issues")

    if not completed:
        # If no completed, show all issues
        print("No completed issues, showing all issues from sprint...")
        completed = issues

    # Format data
    data = format_issue_data(completed)

    # Update Google Sheet
    url = update_google_sheet(SHEET_ID, data)

    # Open in browser
    subprocess.run(['open', url], check=False)

    print("\n✓ Success!")
    return 0

if __name__ == '__main__':
    sys.exit(main())
