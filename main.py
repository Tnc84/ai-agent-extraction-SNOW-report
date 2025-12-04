"""Main entry point for ServiceNow Report Extraction Agent."""
import asyncio
import logging
import sys
from config import Config
from tools.playwright_tools import PlaywrightTools
from tasks.report_extraction_tasks import (
    execute_login,
    # execute_start_building,
    execute_all_menu,
    execute_search_reports,
    execute_new_report,
    execute_configure_report,
    execute_run_report,
    execute_export,
    execute_download
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('snow_agent.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main execution function."""
    try:
        # Load configuration
        logger.info("Loading configuration...")
        config = Config.from_env()
        config.validate()
        
        # Initialize Playwright tools
        logger.info("Initializing browser...")
        playwright_tools = PlaywrightTools(config)
        await playwright_tools.initialize_browser()
        
        try:
            # Execute the 9-step workflow
            logger.info("Starting ServiceNow report extraction workflow...")
            
            # Step 1: Login
            logger.info("Step 1: Logging in...")
            result = await execute_login(
                playwright_tools,
                config.snow_url,
                config.snow_username,
                config.snow_password
            )
            logger.info(f"✓ {result}")
            
            # Step 2: Click Start Building
            # logger.info("Step 2: Clicking Start Building button...")
            # result = await execute_start_building(playwright_tools)
            # logger.info(f"✓ {result}")
            
            # Step 3: Click All menu
            logger.info("Step 3: Clicking All menu button...")
            result = await execute_all_menu(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 4: Search and select Reports
            logger.info("Step 4: Searching for Reports...")
            result = await execute_search_reports(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 5: Click New button
            logger.info("Step 5: Clicking New button...")
            result = await execute_new_report(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 6: Configure report
            logger.info("Step 6: Configuring report...")
            result = await execute_configure_report(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 7: Run report
            logger.info("Step 7: Running report...")
            result = await execute_run_report(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 8: Export to Excel
            logger.info("Step 8: Exporting to Excel...")
            result = await execute_export(playwright_tools)
            logger.info(f"✓ {result}")
            
            # Step 9: Download and rename
            logger.info("Step 9: Downloading and renaming file...")
            result = await execute_download(playwright_tools)
            logger.info(f"✓ {result}")
            
            logger.info("=" * 60)
            logger.info("SUCCESS: Report extraction completed!")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"Error during workflow execution: {e}", exc_info=True)
            # Take screenshot for debugging
            try:
                screenshot = await playwright_tools.take_screenshot("error_final.png")
                logger.info(f"Error screenshot saved: {screenshot}")
            except:
                pass
            raise
        
        finally:
            # Close browser
            logger.info("Closing browser...")
            await playwright_tools.close()
            
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

