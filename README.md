# ServiceNow Report Extraction Agent

An AI-powered agent built with CrewAI and Playwright that automates the extraction of incident reports from ServiceNow. The agent performs a complete 9-step workflow from login to Excel export, handling ServiceNow's iframe-based interface and dynamic content.

## Features

- Automated login to ServiceNow
- Navigation through ServiceNow interface (handles iframes)
- Report creation and configuration
- Automatic Excel export via right-click context menu
- File renaming with timestamp (format: `incident-YYYY-MM-DD-HH-MM-SS.xlsx`)
- Retry logic with error handling
- Screenshot capture on failures
- Full iframe support for ServiceNow's gsft_main frame
- Select2 dropdown handling for table selection
- Angular.js integration for dynamic form elements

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

The agent will automatically:
1. Login to ServiceNow with your credentials
2. Open the "All" menu (left side navigation)
3. Search for and select "Reports" from the filter menu
4. Click "New" button to create a new report (in iframe)
5. Configure the report:
   - Name: `report-{YYYY-MM-DD-HH-MM-SS}`
   - Source Type: Table (from dropdown)
   - Table: Incident (from Select2 dropdown)
6. Run the report
7. Right-click on the Number column header and select "Export → Excel" from context menu
8. Click "Download" button in the export dialog
9. Automatically rename the downloaded file to `incident-{YYYY-MM-DD-HH-MM-SS}.xlsx`

The entire process is automated and handles ServiceNow's iframe structure, dynamic content, and Angular.js interactions.

## Workflow Steps

The agent executes the following 9-step workflow:

1. **Login**: Authenticates with ServiceNow using provided credentials
2. **Open Menu**: Clicks the "All" button (div with `role="menuitem"` and `aria-label="All"`) on the left side to open the menu
3. **Search Reports**: Types "reports" in the filter search bar (`input#filter`) and selects the Reports option
4. **New Report**: Clicks the "New" button (`button#sysverb_create_new`) in the iframe to create a new report
5. **Configure Report**: 
   - Sets report name (`input#report-name`) with current datetime format: `report-YYYY-MM-DD-HH-MM-SS`
   - Selects "Table" from source type dropdown (`select#select-source-type`)
   - Selects "Incident" table from Select2 dropdown (`#s2id_select-table-ajax`)
6. **Run Report**: Clicks the "Run" button (`button#run-report`) to execute the report
7. **Export**: Right-clicks on the Number column header (`th[name='number']`) and selects "Export → Excel" from context menu
8. **Download**: Clicks the "Download" button (`button#download_button`) in the export dialog
9. **Rename File**: Automatically renames downloaded file to `incident-YYYY-MM-DD-HH-MM-SS.xlsx`

**Note**: Steps 4-9 all operate within ServiceNow's `gsft_main` iframe, which the agent handles automatically.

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
- Check screenshots in the project directory for debugging (saved automatically on errors)
- Review logs in `snow_agent.log` for specific selector failures
- The agent automatically handles iframes - ensure you're not trying to interact with elements outside the iframe

### Iframe-related issues
- The agent automatically detects and uses the `gsft_main` iframe
- If elements aren't found, check the logs to see which frame is being used
- Screenshots are saved with full page capture for debugging

### Select2 dropdown issues
- The agent handles Select2 dropdowns (used for table selection)
- If table selection fails, check that "Table" source type was selected first
- Wait times are built-in for dynamic content loading

### Download issues
- Verify download folder permissions
- Check that export completed successfully
- Files are automatically renamed to `incident-YYYY-MM-DD-HH-MM-SS.xlsx`
- Default download location is system Downloads folder unless configured otherwise

## Technical Details

### Iframe Handling
- ServiceNow uses iframes for main content (`gsft_main`)
- The agent automatically detects and switches to the correct iframe context
- All interactions after login operate within the iframe

### Selector Strategy
- Uses exact IDs when available (most reliable)
- Falls back to attribute selectors (name, aria-label, etc.)
- Multiple selector attempts with retry logic
- Handles dynamic content with appropriate wait times

### Angular.js Integration
- ServiceNow uses Angular.js for dynamic forms
- The agent triggers Angular change events when programmatically updating selects
- Waits for Angular digest cycles to complete

### Select2 Dropdowns
- ServiceNow uses Select2 jQuery plugin for enhanced dropdowns
- The agent handles Select2's special structure (aria-hidden elements, search inputs)
- Types text character-by-character for better reliability

### Error Handling
- Automatic retry with exponential backoff (3 attempts by default)
- Screenshots saved on failures for debugging
- Detailed logging to both console and `snow_agent.log`
- Full page screenshots for context

## Notes

- The agent uses multiple selector strategies for robustness
- Page loads are explicitly waited for to ensure stability
- The browser runs in non-headless mode by default for visibility (set `HEADLESS=true` in `.env` to run headless)
- Files are automatically renamed with timestamps to avoid conflicts
- All timestamps use format: `YYYY-MM-DD-HH-MM-SS`

## License

This project is provided as-is for automation purposes.

## Support

For issues or questions, review the logs and screenshots generated during execution.

