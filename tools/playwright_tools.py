"""Playwright tools for browser automation."""
import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from playwright.async_api import async_playwright, Page, Browser, BrowserContext, Download
from config import Config

logger = logging.getLogger(__name__)


class PlaywrightTools:
    """Wrapper class for Playwright browser automation."""
    
    def __init__(self, config: Config):
        """Initialize Playwright tools with configuration."""
        self.config = config
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.download_path: Optional[Path] = None
        
    async def initialize_browser(self) -> None:
        """Initialize browser with download handling."""
        self.playwright = await async_playwright().start()
        
        # Set up download path
        if self.config.download_folder:
            download_path = Path(self.config.download_folder)
        else:
            # Use default downloads folder
            download_path = Path.home() / "Downloads"
        
        download_path.mkdir(parents=True, exist_ok=True)
        self.download_path = download_path
        
        # Launch browser
        self.browser = await self.playwright.chromium.launch(
            headless=self.config.headless,
            slow_mo=500  # Slow down operations for reliability
        )
        
        # Create context with download handling
        self.context = await self.browser.new_context(
            accept_downloads=True,
            viewport={"width": 1920, "height": 1080}
        )
        
        self.page = await self.context.new_page()
        logger.info(f"Browser initialized. Download path: {self.download_path}")
        
    async def close(self) -> None:
        """Close browser and cleanup."""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")
        
    async def navigate(self, url: str) -> None:
        """Navigate to a URL."""
        await self.page.goto(url, wait_until="networkidle", timeout=self.config.timeout)
        logger.info(f"Navigated to: {url}")
        
    async def login(self, username: str, password: str) -> None:
        """Login to ServiceNow."""
        logger.info("Starting login process")
        
        # Wait for login form to be visible
        await self.page.wait_for_selector("input[name='user_name'], input[id='user_name'], input[type='text']", 
                                          timeout=self.config.timeout)
        
        # Try multiple selectors for username field
        username_selectors = [
            "input[name='user_name']",
            "input[id='user_name']",
            "input[placeholder*='user']",
            "input[type='text']"
        ]
        
        username_filled = False
        for selector in username_selectors:
            try:
                username_field = await self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if username_field:
                    await username_field.fill(username)
                    username_filled = True
                    logger.info(f"Username filled using selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        if not username_filled:
            raise Exception("Could not find username field")
        
        # Wait a bit before filling password
        await asyncio.sleep(0.5)
        
        # Try multiple selectors for password field
        password_selectors = [
            "input[name='user_password']",
            "input[id='user_password']",
            "input[type='password']"
        ]
        
        password_filled = False
        for selector in password_selectors:
            try:
                password_field = await self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if password_field:
                    await password_field.fill(password)
                    password_filled = True
                    logger.info(f"Password filled using selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        if not password_filled:
            raise Exception("Could not find password field")
        
        # Wait a bit before clicking login button
        await asyncio.sleep(0.5)
        
        # Try to find and click login button
        login_selectors = [
            "button[type='submit']",
            "button:has-text('Log in')",
            "button:has-text('Login')",
            "input[type='submit']",
            "button[id*='login']"
        ]
        
        login_clicked = False
        for selector in login_selectors:
            try:
                login_button = await self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if login_button:
                    await login_button.click()
                    login_clicked = True
                    logger.info(f"Login button clicked using selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        if not login_clicked:
            # Try pressing Enter as fallback
            await self.page.keyboard.press("Enter")
            logger.info("Pressed Enter as login fallback")
        
        # Wait for navigation after login
        await self.page.wait_for_load_state("networkidle", timeout=self.config.timeout)
        logger.info("Login completed")
        
    async def click_with_retry(self, selectors: List[str], description: str, 
                               timeout: Optional[int] = None) -> None:
        """Click an element with retry logic."""
        timeout = timeout or self.config.timeout
        max_attempts = self.config.retry_attempts
        
        for attempt in range(max_attempts):
            try:
                for selector in selectors:
                    try:
                        element = await self.page.wait_for_selector(
                            selector, 
                            timeout=timeout // max_attempts,
                            state="visible"
                        )
                        if element:
                            # Scroll into view if needed
                            await element.scroll_into_view_if_needed()
                            await element.click()
                            logger.info(f"Clicked {description} using selector: {selector}")
                            await asyncio.sleep(1)  # Wait for action to complete
                            return
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed on attempt {attempt + 1}: {e}")
                        continue
                
                raise Exception(f"All selectors failed for {description}")
                
            except Exception as e:
                if attempt < max_attempts - 1:
                    logger.warning(f"Attempt {attempt + 1} failed for {description}: {e}. Retrying...")
                    await asyncio.sleep(self.config.retry_delay)
                else:
                    # Take screenshot on final failure
                    screenshot_path = f"screenshot_error_{description.replace(' ', '_')}_{int(time.time())}.png"
                    await self.page.screenshot(path=screenshot_path)
                    logger.error(f"Screenshot saved: {screenshot_path}")
                    raise Exception(f"Failed to click {description} after {max_attempts} attempts: {e}")
        
    async def fill_with_retry(self, selectors: List[str], text: str, description: str,
                             timeout: Optional[int] = None) -> None:
        """Fill an input field with retry logic."""
        timeout = timeout or self.config.timeout
        max_attempts = self.config.retry_attempts
        
        for attempt in range(max_attempts):
            try:
                for selector in selectors:
                    try:
                        element = await self.page.wait_for_selector(
                            selector,
                            timeout=timeout // max_attempts,
                            state="visible"
                        )
                        if element:
                            # Scroll into view
                            await element.scroll_into_view_if_needed()
                            await asyncio.sleep(0.3)
                            
                            # Click to focus the input
                            await element.click()
                            await asyncio.sleep(0.3)
                            
                            # Clear the field thoroughly (select all and delete)
                            await self.page.keyboard.press("Control+A")
                            await asyncio.sleep(0.2)
                            await self.page.keyboard.press("Delete")
                            await asyncio.sleep(0.2)
                            
                            # Fill with text
                            await element.fill(text)
                            
                            # Trigger input event to ensure ServiceNow's filter recognizes the input
                            await element.evaluate("el => el.dispatchEvent(new Event('input', { bubbles: true }))")
                            await element.evaluate("el => el.dispatchEvent(new Event('change', { bubbles: true }))")
                            
                            logger.info(f"Filled {description} with '{text}' using selector: {selector}")
                            await asyncio.sleep(0.5)  # Wait for input to register
                            return
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed on attempt {attempt + 1}: {e}")
                        continue
                
                raise Exception(f"All selectors failed for {description}")
                
            except Exception as e:
                if attempt < max_attempts - 1:
                    logger.warning(f"Attempt {attempt + 1} failed for {description}: {e}. Retrying...")
                    await asyncio.sleep(self.config.retry_delay)
                else:
                    screenshot_path = f"screenshot_error_{description.replace(' ', '_')}_{int(time.time())}.png"
                    await self.page.screenshot(path=screenshot_path)
                    logger.error(f"Screenshot saved: {screenshot_path}")
                    raise Exception(f"Failed to fill {description} after {max_attempts} attempts: {e}")
    
    async def select_option_with_retry(self, selectors: List[str], option_text: str, 
                                      description: str, timeout: Optional[int] = None) -> None:
        """Select an option from dropdown/autocomplete with retry logic."""
        timeout = timeout or self.config.timeout
        max_attempts = self.config.retry_attempts
        
        for attempt in range(max_attempts):
            try:
                # First, try to find and click the dropdown/input
                for selector in selectors:
                    try:
                        element = await self.page.wait_for_selector(
                            selector,
                            timeout=timeout // max_attempts,
                            state="visible"
                        )
                        if element:
                            await element.click()
                            await asyncio.sleep(0.5)
                            
                            # Wait for dropdown options to appear
                            await asyncio.sleep(1)
                            
                            # Try to find and click the option
                            option_selectors = [
                                f"text={option_text}",
                                f"[role='option']:has-text('{option_text}')",
                                f"li:has-text('{option_text}')",
                                f"div:has-text('{option_text}')"
                            ]
                            
                            for opt_selector in option_selectors:
                                try:
                                    option = await self.page.wait_for_selector(
                                        opt_selector,
                                        timeout=5000,
                                        state="visible"
                                    )
                                    if option:
                                        await option.click()
                                        logger.info(f"Selected option '{option_text}' for {description}")
                                        await asyncio.sleep(1)
                                        return
                                except:
                                    continue
                            
                            # If direct click doesn't work, try typing and selecting
                            await element.fill(option_text)
                            await asyncio.sleep(1)
                            
                            # Try clicking the first matching option
                            option = await self.page.wait_for_selector(
                                f"text={option_text}",
                                timeout=5000,
                                state="visible"
                            )
                            if option:
                                await option.click()
                                logger.info(f"Selected option '{option_text}' for {description} (via typing)")
                                await asyncio.sleep(1)
                                return
                                
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed on attempt {attempt + 1}: {e}")
                        continue
                
                raise Exception(f"All selectors failed for {description}")
                
            except Exception as e:
                if attempt < max_attempts - 1:
                    logger.warning(f"Attempt {attempt + 1} failed for {description}: {e}. Retrying...")
                    await asyncio.sleep(self.config.retry_delay)
                else:
                    screenshot_path = f"screenshot_error_{description.replace(' ', '_')}_{int(time.time())}.png"
                    await self.page.screenshot(path=screenshot_path)
                    logger.error(f"Screenshot saved: {screenshot_path}")
                    raise Exception(f"Failed to select option for {description} after {max_attempts} attempts: {e}")
    
    async def right_click_and_select(self, column_selector: str, menu_option: str) -> None:
        """Right-click on an element and select an option from context menu."""
        max_attempts = self.config.retry_attempts
        
        for attempt in range(max_attempts):
            try:
                # Wait for the column to be visible
                column = await self.page.wait_for_selector(
                    column_selector,
                    timeout=self.config.timeout,
                    state="visible"
                )
                
                if not column:
                    raise Exception(f"Column not found: {column_selector}")
                
                # Scroll into view
                await column.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                
                # Right-click on the column
                await column.click(button="right")
                logger.info(f"Right-clicked on column: {column_selector}")
                await asyncio.sleep(1)  # Wait for context menu to appear
                
                # Find and click the menu option
                menu_selectors = [
                    f"text={menu_option}",
                    f"[role='menuitem']:has-text('{menu_option}')",
                    f"li:has-text('{menu_option}')",
                    f"div:has-text('{menu_option}')"
                ]
                
                for menu_selector in menu_selectors:
                    try:
                        menu_item = await self.page.wait_for_selector(
                            menu_selector,
                            timeout=5000,
                            state="visible"
                        )
                        if menu_item:
                            await menu_item.click()
                            logger.info(f"Selected menu option: {menu_option}")
                            await asyncio.sleep(1)
                            return
                    except:
                        continue
                
                raise Exception(f"Menu option '{menu_option}' not found")
                
            except Exception as e:
                if attempt < max_attempts - 1:
                    logger.warning(f"Attempt {attempt + 1} failed for right-click: {e}. Retrying...")
                    await asyncio.sleep(self.config.retry_delay)
                else:
                    screenshot_path = f"screenshot_error_rightclick_{int(time.time())}.png"
                    await self.page.screenshot(path=screenshot_path)
                    logger.error(f"Screenshot saved: {screenshot_path}")
                    raise Exception(f"Failed to right-click and select after {max_attempts} attempts: {e}")
    
    async def wait_for_page_load(self, timeout: Optional[int] = None) -> None:
        """Wait for page to fully load."""
        timeout = timeout or self.config.timeout
        await self.page.wait_for_load_state("networkidle", timeout=timeout)
        await asyncio.sleep(2)  # Additional wait for dynamic content
        logger.info("Page load completed")
    
    async def wait_for_download_and_rename(self) -> str:
        """Wait for download to complete and rename it with current datetime."""
        # Wait for download to start
        download = None
        try:
            async with self.page.expect_download(timeout=self.config.timeout) as download_info:
                # The download should be triggered by the calling function
                pass
            download = await download_info.value
        except Exception as e:
            logger.warning(f"Download event not caught: {e}. Will try to find downloaded file.")
        
        if download:
            logger.info(f"Download detected: {download.suggested_filename}")
            # Generate new filename with current datetime
            current_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
            new_filename = f"incident-{current_time}.xlsx"
            new_filepath = self.download_path / new_filename
            
            # Save the file with new name
            await download.save_as(new_filepath)
            logger.info(f"File saved as: {new_filepath}")
            return str(new_filepath)
        else:
            # Fallback: find the most recently downloaded file and rename it
            await asyncio.sleep(5)  # Wait for download to complete
            xlsx_files = list(self.download_path.glob("*.xlsx"))
            if xlsx_files:
                # Sort by modification time, get most recent
                most_recent = max(xlsx_files, key=lambda p: p.stat().st_mtime)
                # Check if file was modified in the last minute (likely our download)
                file_age = time.time() - most_recent.stat().st_mtime
                if file_age < 60:  # File modified in last minute
                    current_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
                    new_filename = f"incident-{current_time}.xlsx"
                    new_filepath = self.download_path / new_filename
                    most_recent.rename(new_filepath)
                    logger.info(f"File renamed to: {new_filepath}")
                    return str(new_filepath)
            
            raise Exception("No Excel file found in downloads folder")
    
    async def take_screenshot(self, filename: Optional[str] = None) -> str:
        """Take a screenshot of the current page."""
        if not filename:
            filename = f"screenshot_{int(time.time())}.png"
        await self.page.screenshot(path=filename)
        logger.info(f"Screenshot saved: {filename}")
        return filename

