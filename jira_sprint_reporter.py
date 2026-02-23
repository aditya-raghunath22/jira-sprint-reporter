#!/usr/bin/env python3
"""
Jira Sprint Reporter - Automated sprint reporting to Google Sheets
Creates a Google Sheet with tabs for each sprint showing completed stories and tasks
"""
import os
import sys
import json
import subprocess
from datetime import datetime, timedelta
from typing import List, Dict
import gspread
from google.oauth2.credentials import Credentials
import requests
from requests.auth import HTTPBasicAuth

# Configuration
JIRA_BASE_URL = "https://your-company.atlassian.net"
JIRA_EMAIL = "your-email@company.com"
JIRA_TOKEN = "YOUR_JIRA_API_TOKEN_HERE"
JIRA_PROJECT_KEY = "VMS"
JIRA_BOARD_ID = "10170"


class JiraSprintReporter:
    def __init__(self):
        self.jira_auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_TOKEN)
        self.headers = {"Content-Type": "application/json"}

    def get_sprints(self, max_sprints=10) -> List[Dict]:
        """Get recent sprints for the board"""
        print("Fetching sprints from Jira...")

        # Try agile API first
        url = f"{JIRA_BASE_URL}/rest/agile/1.0/board/{JIRA_BOARD_ID}/sprint"
        params = {"maxResults": max_sprints, "state": "closed,active"}

        try:
            response = requests.get(url, auth=self.jira_auth, headers=self.headers, params=params)
            if response.status_code == 200:
                data = response.json()
                sprints = data.get('values', [])
                print(f"  Found {len(sprints)} sprints")
                return sprints
        except Exception as e:
            print(f"  Agile API failed: {e}")

        # Fallback: Query issues and extract unique sprints
        print("  Falling back to JQL query...")
        jql = f"project={JIRA_PROJECT_KEY} AND sprint is not EMPTY ORDER BY created DESC"
        search_url = f"{JIRA_BASE_URL}/rest/api/3/search/jql"
        payload = {
            "jql": jql,
            "maxResults": 100,
            "fields": ["customfield_10020"]  # Sprint custom field
        }

        response = requests.post(search_url, auth=self.jira_auth, headers=self.headers, json=payload)
        if response.status_code != 200:
            print(f"  Error: {response.status_code} - {response.text}")
            return []

        # Extract unique sprints from issues
        sprints_map = {}
        data = response.json()
        for issue in data.get('issues', []):
            sprint_data = issue.get('fields', {}).get('customfield_10020', [])
            if sprint_data:
                for sprint in sprint_data if isinstance(sprint_data, list) else [sprint_data]:
                    if isinstance(sprint, dict):
                        sprint_id = sprint.get('id')
                        if sprint_id and sprint_id not in sprints_map:
                            sprints_map[sprint_id] = sprint

        sprints = list(sprints_map.values())
        print(f"  Found {len(sprints)} unique sprints")
        return sprints

    def create_summary(self, title: str, description) -> str:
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

    def get_completed_issues(self, sprint_id: str = None, sprint_name: str = None) -> List[Dict]:
        """Get completed stories and tasks for a sprint"""
        if sprint_id:
            print(f"  Fetching completed issues for sprint {sprint_name or sprint_id}...")
            jql = f"project={JIRA_PROJECT_KEY} AND sprint={sprint_id} AND status IN (Done, Closed, Resolved) AND type IN (Story, Task)"
        else:
            # Get recent completed issues if no sprint specified
            jql = f"project={JIRA_PROJECT_KEY} AND status IN (Done, Closed, Resolved) AND type IN (Story, Task) ORDER BY resolutiondate DESC"

        url = f"{JIRA_BASE_URL}/rest/api/3/search/jql"
        payload = {
            "jql": jql,
            "maxResults": 100,
            "fields": ["summary", "description", "status", "issuetype", "assignee", "created", "resolutiondate", "customfield_10020"]
        }

        response = requests.post(url, auth=self.jira_auth, headers=self.headers, json=payload)
        if response.status_code != 200:
            print(f"    Error: {response.status_code} - {response.text}")
            return []

        data = response.json()
        issues = []

        for issue in data.get('issues', []):
            key = issue.get('key')
            fields = issue.get('fields', {})

            # Create concise summary from title and description
            title = fields.get('summary', '')
            description = fields.get('description', '')
            concise_summary = self.create_summary(title, description)

            issue_data = {
                'Key': key,
                'Summary': concise_summary,
                'Type': fields.get('issuetype', {}).get('name', ''),
                'Status': fields.get('status', {}).get('name', ''),
                'Assignee': fields.get('assignee', {}).get('displayName', 'Unassigned') if fields.get('assignee') else 'Unassigned',
                'Created': fields.get('created', '')[:10] if fields.get('created') else '',
                'Resolved': fields.get('resolutiondate', '')[:10] if fields.get('resolutiondate') else '',
                'Link': f"{JIRA_BASE_URL}/browse/{key}"
            }
            issues.append(issue_data)

        print(f"    Found {len(issues)} completed issues")
        return issues

    def get_google_credentials(self):
        """Get Google credentials from gcloud"""
        result = subprocess.run(
            ['gcloud', 'auth', 'print-access-token'],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            raise Exception("Failed to get gcloud access token. Please run 'gcloud auth login --enable-gdrive-access'")

        access_token = result.stdout.strip()
        creds = Credentials(access_token)
        return creds

    def create_sprint_report(self, output_name: str = None) -> str:
        """Create Google Sheet with sprint data"""
        print("\nCreating Google Sheet report...")

        # Get Google Sheets client
        creds = self.get_google_credentials()
        gc = gspread.authorize(creds)

        # Get sprints
        sprints = self.get_sprints()

        if not sprints:
            print("No sprints found. Creating a template sheet...")
            # Create a template sheet anyway
            sheet_name = output_name or f"Jira Sprint Report - {datetime.now().strftime('%Y-%m-%d')}"
            spreadsheet = gc.create(sheet_name)
            worksheet = spreadsheet.sheet1
            worksheet.update_title("Template")
            worksheet.update([
                ['Sprint Report Template'],
                [''],
                ['No sprints found in project', JIRA_PROJECT_KEY],
                ['Board URL:', f'{JIRA_BASE_URL}/jira/software/c/projects/{JIRA_PROJECT_KEY}/boards/{JIRA_BOARD_ID}'],
                [''],
                ['This sheet will be populated when sprints are available.']
            ])
            return spreadsheet.url

        # Create spreadsheet
        sheet_name = output_name or f"Jira Sprint Report - {JIRA_PROJECT_KEY} - {datetime.now().strftime('%Y-%m-%d')}"
        spreadsheet = gc.create(sheet_name)

        print(f"  Created spreadsheet: {sheet_name}")

        # Process each sprint
        for idx, sprint in enumerate(sprints):
            sprint_id = sprint.get('id')
            sprint_name = sprint.get('name', f'Sprint {sprint_id}')
            sprint_state = sprint.get('state', 'unknown')

            print(f"\nProcessing sprint: {sprint_name} ({sprint_state})")

            # Get completed issues for this sprint
            issues = self.get_completed_issues(sprint_id, sprint_name)

            # Create or get worksheet
            if idx == 0:
                worksheet = spreadsheet.sheet1
                worksheet.update_title(sprint_name[:100])  # Sheet names have max 100 chars
            else:
                worksheet = spreadsheet.add_worksheet(title=sprint_name[:100], rows=100, cols=10)

            # Prepare data
            headers = ['Key', 'Summary', 'Type', 'Status', 'Assignee', 'Created', 'Resolved', 'Link']
            rows = [headers]

            # Add sprint info
            sprint_start = sprint.get('startDate', '')[:10] if sprint.get('startDate') else 'N/A'
            sprint_end = sprint.get('endDate', '')[:10] if sprint.get('endDate') else 'N/A'

            # Add summary row
            rows.insert(0, [f'Sprint: {sprint_name}', f'State: {sprint_state}', f'Start: {sprint_start}', f'End: {sprint_end}', f'Completed: {len(issues)}'])
            rows.insert(1, [''])  # Empty row for spacing

            # Add issue data
            for issue in issues:
                row = [issue.get(h, '') for h in headers]
                rows.append(row)

            # Update worksheet
            worksheet.update(rows, value_input_option='USER_ENTERED')

            # Format headers
            worksheet.format('A3:H3', {
                'backgroundColor': {'red': 0.26, 'green': 0.52, 'blue': 0.96},
                'textFormat': {'bold': True, 'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}}
            })

            # Format title row
            worksheet.format('A1:E1', {
                'textFormat': {'bold': True, 'fontSize': 11}
            })

            # Format Summary column (B) to wrap text
            if len(issues) > 0:
                summary_range = f'B4:B{3 + len(issues)}'
                worksheet.format(summary_range, {
                    'wrapStrategy': 'WRAP',
                    'verticalAlignment': 'TOP'
                })

            print(f"  Added {len(issues)} issues to sheet")

        print(f"\n✓ Report created successfully!")
        print(f"  Spreadsheet URL: {spreadsheet.url}")

        # Open in browser
        subprocess.run(['open', spreadsheet.url], check=False)

        return spreadsheet.url


def main():
    """Main execution"""
    print("=" * 60)
    print("Jira Sprint Reporter")
    print("=" * 60)

    reporter = JiraSprintReporter()

    try:
        sheet_url = reporter.create_sprint_report()
        print(f"\n✓ Success! Report available at:")
        print(f"  {sheet_url}")
        return 0
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
