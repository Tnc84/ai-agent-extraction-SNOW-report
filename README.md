# ServiceNow Report Extraction Agent

An AI-powered agent built with CrewAI and Playwright that automates the extraction of incident reports from ServiceNow. The agent performs a complete 9-step workflow from login to Excel export.

## Features

- Automated login to ServiceNow
- Navigation through ServiceNow interface
- Report creation and configuration
- Automatic Excel export
- File renaming with timestamp
- Retry logic with error handling
- Screenshot capture on failures

## Architecture

- **CrewAI**: AI agent framework for orchestration
- **Playwright**: Browser automation and interaction
- **Python**: Implementation language
- **Environment Variables**: Secure credential management

## Prerequisites

- Python 3.8 or higher
- ServiceNow account with appropriate permissions
- Internet connection

## Installation

1. Clone or download this repository

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install
```

4. Create a `.env` file in the project root (copy from `.env.example`):
```env
SNOW_URL=https://your-instance.service-now.com
SNOW_USERNAME=your_username
SNOW_PASSWORD=your_password

# Optional Configuration
RETRY_ATTEMPTS=3
RETRY_DELAY=2.0
DOWNLOAD_FOLDER=
HEADLESS=false
TIMEOUT=30000
```

## Configuration

### Required Environment Variables

- `SNOW_URL`: Your ServiceNow instance URL (e.g., `https://yourcompany.service-now.com`)
- `SNOW_USERNAME`: Your ServiceNow username
- `SNOW_PASSWORD`: Your ServiceNow password

### Optional Environment Variables

- `RETRY_ATTEMPTS`: Number of retry attempts for failed operations (default: 3)
- `RETRY_DELAY`: Delay between retry attempts in seconds (default: 2.0)
- `DOWNLOAD_FOLDER`: Custom download folder path (default: system Downloads folder)
- `HEADLESS`: Run browser in headless mode (default: false)
- `TIMEOUT`: Default timeout for operations in milliseconds (default: 30000)

## Usage

Run the agent:

```bash
python main.py
```

The agent will:
1. Login to ServiceNow with your credentials
2. Click "Start Building" button
3. Open the "All" menu
4. Search for and select "Reports"
5. Click "New" to create a new report
6. Configure the report:
   - Name: `report-{YYYY-MM-DD-HH-MM-SS}`
   - Source Type: Table
   - Table: Incidents
7. Run the report
8. Right-click on the number column and export to Excel
9. Download and rename the file to `incident-{YYYY-MM-DD-HH-MM-SS}.xlsx`

## Workflow Steps

The agent executes the following 9-step workflow:

1. **Login**: Authenticates with ServiceNow using provided credentials
2. **Start Building**: Clicks the "Start Building" button in the upper right
3. **Open Menu**: Clicks the "All" button on the left side to open the menu
4. **Search Reports**: Types "reports" in the search bar and selects the Reports option
5. **New Report**: Clicks the "New" button to create a new report
6. **Configure Report**: 
   - Sets report name with current datetime
   - Selects "Table" as source type
   - Selects "Incidents" table
7. **Run Report**: Executes the report
8. **Export**: Right-clicks on the number column and selects "Export - Excel"
9. **Download**: Downloads the file and renames it with current datetime

## File Structure

```
.
├── main.py                      # Main entry point
├── config.py                    # Configuration management
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── agents/
│   ├── __init__.py
│   └── snow_agent.py           # CrewAI agent definition
├── tasks/
│   ├── __init__.py
│   └── report_extraction_tasks.py  # Workflow execution functions
├── tools/
│   ├── __init__.py
│   └── playwright_tools.py      # Playwright automation tools
└── README.md                    # This file
```

## Error Handling

The agent includes comprehensive error handling:

- **Retry Logic**: Automatically retries failed operations (configurable attempts)
- **Screenshots**: Captures screenshots on errors for debugging
- **Logging**: Detailed logging to both file (`snow_agent.log`) and console
- **Graceful Failure**: Cleans up browser resources even on errors

## Logging

Logs are written to:
- Console output (stdout)
- File: `snow_agent.log`

Log levels include INFO, WARNING, and ERROR with timestamps and context.

## Troubleshooting

### Browser not launching
- Ensure Playwright browsers are installed: `playwright install`
- Check that you have necessary system permissions

### Login fails
- Verify credentials in `.env` file
- Check that ServiceNow URL is correct
- Ensure your account has appropriate permissions

### Elements not found
- ServiceNow interface may have changed
- Check screenshots in the project directory for debugging
- Review logs for specific selector failures

### Download issues
- Verify download folder permissions
- Check that export completed successfully
- Review browser download settings

## Notes

- The agent uses multiple selector strategies for robustness
- Page loads are explicitly waited for to ensure stability
- The browser runs in non-headless mode by default for visibility
- Files are automatically renamed with timestamps to avoid conflicts

## License

This project is provided as-is for automation purposes.

## Support

For issues or questions, review the logs and screenshots generated during execution.

