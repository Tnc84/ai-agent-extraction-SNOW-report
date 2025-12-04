"""Workflow functions for ServiceNow report extraction."""
import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from tools.playwright_tools import PlaywrightTools

logger = logging.getLogger(__name__)


async def execute_login(playwright_tools: PlaywrightTools, url: str, username: str, password: str) -> str:
    """Execute login to ServiceNow."""
    await playwright_tools.navigate(url)
    await playwright_tools.login(username, password)
    await playwright_tools.wait_for_page_load()
    return "Login successful"


# async def execute_start_building(playwright_tools: PlaywrightTools) -> str:
#     """Execute clicking Start Building button."""
#     selectors = [
#         "button:has-text('Start Building')",
#         "a:has-text('Start Building')",
#         "[aria-label*='Start Building']",
#         "button[id*='start']",
#         "button[title*='Start Building']"
#     ]
#     await playwright_tools.click_with_retry(selectors, "Start Building button")
#     await playwright_tools.wait_for_page_load()
#     return "Start Building button clicked"


async def execute_all_menu(playwright_tools: PlaywrightTools) -> str:
    """Execute clicking the 'all' button (menu opener)."""
    selectors = [
        "div[role='menuitem'][aria-label='All']",
        "div.sn-polaris-tab[aria-label='All']",
        "div[aria-label='All'][aria-expanded='false']",
        "div[role='menuitem']:has-text('All')",
        "div.sn-polaris-tab:has-text('All')",
        "[role='menuitem'][aria-label='All']",
        "[aria-label='All'][aria-expanded='false']",
        "button:has-text('All')",
        "a:has-text('All')",
        "[aria-label*='All']"
    ]
    await playwright_tools.click_with_retry(selectors, "All menu button")
    await asyncio.sleep(1)  # Wait for menu to open
    return "All menu opened"


async def execute_search_reports(playwright_tools: PlaywrightTools) -> str:
    """Execute searching and selecting Reports."""
    # Wait a bit for the search bar to appear after clicking All
    await asyncio.sleep(1.5)
    
    # Find and fill the search bar
    search_selectors = [
        "input#filter",
        "input[id='filter']",
        "input.navigation-filter",
        "input[placeholder='Filter']",
        "input[placeholder*='Filter']",
        "input[data-id*='filter-input']",
        "input[type='text'][placeholder='Filter']",
        "input[type='text'][placeholder*='Filter']",
        "input[type='text']",
        "input[aria-label*='Search']",
        "input[id*='search']",
        "input[class*='search']"
    ]
    
    # First, ensure the search bar is visible and ready
    search_element = None
    for selector in search_selectors:
        try:
            search_element = await playwright_tools.page.wait_for_selector(
                selector,
                timeout=10000,
                state="visible"
            )
            if search_element:
                logger.info(f"Found search bar using selector: {selector}")
                break
        except:
            continue
    
    if not search_element:
        raise Exception("Could not find search bar element")
    
    # Now fill it with "reports"
    await playwright_tools.fill_with_retry(search_selectors, "reports", "search bar")
    await asyncio.sleep(1.5)  # Wait for search results to appear
    
    # Select the Reports option
    reports_selectors = [
        "text=Reports",
        "[role='option']:has-text('Reports')",
        "li:has-text('Reports')",
        "div:has-text('Reports')",
        "a:has-text('Reports')"
    ]
    await playwright_tools.click_with_retry(reports_selectors, "Reports option")
    await playwright_tools.wait_for_page_load()
    return "Reports page loaded"


async def execute_new_report(playwright_tools: PlaywrightTools) -> str:
    """Execute clicking New button to create a new report."""
    # Wait for page to fully load
    await asyncio.sleep(3)
    await playwright_tools.wait_for_page_load()
    
    # Check current URL to understand what page we're on
    current_url = playwright_tools.page.url
    logger.info(f"Current URL: {current_url}")
    
    # ServiceNow uses iframes - find the main content iframe
    logger.info("Looking for gsft_main iframe...")
    main_frame = None
    
    # Try to find the gsft_main iframe
    for frame in playwright_tools.page.frames:
        frame_name = frame.name
        frame_url = frame.url
        logger.info(f"Found frame: name='{frame_name}', url='{frame_url}'")
        
        if frame_name == "gsft_main" or "gsft_main" in frame_url:
            main_frame = frame
            logger.info(f"Found gsft_main iframe!")
            break
    
    # If we didn't find gsft_main, try to find any iframe with the reports list
    if not main_frame:
        for frame in playwright_tools.page.frames:
            try:
                # Check if this frame has the button we're looking for
                button_check = await frame.query_selector("button#sysverb_create_new")
                if button_check:
                    main_frame = frame
                    logger.info(f"Found frame with sysverb_create_new button: {frame.name}")
                    break
            except:
                continue
    
    # If still no frame found, use the main page
    if not main_frame:
        logger.warning("Could not find gsft_main iframe, using main page")
        main_frame = playwright_tools.page.main_frame
    
    # Wait for GlideList2 to be available in the iframe (ServiceNow framework)
    try:
        await main_frame.wait_for_function(
            "typeof GlideList2 !== 'undefined'",
            timeout=10000
        )
        logger.info("GlideList2 is ready in frame")
    except Exception as e:
        logger.warning(f"GlideList2 not found or not ready in frame: {e}")
    
    # Try multiple approaches to find and click the button
    # The "New" button in the upper right corner might have different selectors
    # It might also be in the Actions dropdown or toolbar
    selectors = [
        "button:has-text('New')",  # Try generic first
        "a:has-text('New')",  # Might be a link
        "#New",  # Sometimes ServiceNow uses ID without button prefix
        "button#New",
        "[title='New']",  # Try title attribute
        "[aria-label='New']",  # Try aria-label
        "button.btn-primary:has-text('New')",
        "button[type='button']:has-text('New')",
        "[role='button']:has-text('New')",
        "button#sysverb_create_new",
        "button[id='sysverb_create_new']",
        "button[data-action-label='New']",
        "button.selected_action.action_context:has-text('New')",
        "button[type='submit'].btn-primary:has-text('New')",
        "button[type='submit']:has-text('New')",
        ".btn:has-text('New')",  # Generic button class
        "[class*='action']:has-text('New')"  # Action buttons
    ]
    
    max_attempts = playwright_tools.config.retry_attempts
    for attempt in range(max_attempts):
        logger.info(f"Attempt {attempt + 1} to click New button")
        
        # Method 1: Try to execute GlideList2 action directly in the iframe (most reliable for ServiceNow)
        try:
            logger.info("Trying GlideList2 action directly in iframe...")
            result = await main_frame.evaluate("""
                () => {
                    try {
                        if (typeof GlideList2 !== 'undefined') {
                            var list = GlideList2.get('sys_report');
                            if (list) {
                                list.action('72a4f3654f76311054a65e8330ce0b41', 'sysverb_create_new');
                                return {success: true, method: 'GlideList2'};
                            }
                        }
                        return {success: false, error: 'GlideList2 not available'};
                    } catch(e) {
                        return {success: false, error: e.message};
                    }
                }
            """)
            
            if result.get('success'):
                logger.info(f"Successfully executed GlideList2 action: {result.get('method')}")
                await asyncio.sleep(2)
                await playwright_tools.wait_for_page_load()
                return "New report form opened"
            else:
                logger.warning(f"GlideList2 action returned: {result}")
        except Exception as e:
            logger.warning(f"GlideList2 action failed: {e}")
        
        # Method 2: Try to find and click the button using various selectors in the iframe
        button_found = False
        for selector in selectors:
            try:
                logger.info(f"Trying selector in iframe: {selector}")
                # Try query_selector_all to find all matching elements in the iframe
                buttons = await main_frame.query_selector_all(selector)
                
                if buttons:
                    logger.info(f"Found {len(buttons)} button(s) with selector {selector}")
                    
                    # Try each button that matches
                    for idx, button in enumerate(buttons):
                        try:
                            # Check if it's actually visible
                            is_visible = await button.is_visible()
                            is_enabled = await button.is_enabled()
                            
                            if is_visible and is_enabled:
                                button_text = await button.inner_text()
                                logger.info(f"Button {idx} found with selector {selector}, text: '{button_text}', visible: {is_visible}, enabled: {is_enabled}")
                                
                                button_found = True
                                # Scroll into view
                                await button.scroll_into_view_if_needed()
                                await asyncio.sleep(0.5)
                                
                                # Try clicking
                                try:
                                    await button.click()
                                    logger.info(f"Successfully clicked button using selector: {selector}")
                                    await asyncio.sleep(2)
                                    await playwright_tools.wait_for_page_load()
                                    return "New report form opened"
                                except Exception as click_error:
                                    logger.warning(f"Click failed, trying JavaScript click: {click_error}")
                                    # Try JavaScript click
                                    await button.evaluate("el => el.click()")
                                    logger.info(f"Successfully clicked using JavaScript with selector: {selector}")
                                    await asyncio.sleep(2)
                                    await playwright_tools.wait_for_page_load()
                                    return "New report form opened"
                        except Exception as btn_error:
                            logger.debug(f"Button {idx} check failed: {btn_error}")
                            continue
                else:
                    logger.debug(f"No buttons found with selector: {selector}")
                    
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        # Method 3: Try waiting for button with wait_for_selector in iframe (more reliable for dynamic content)
        if not button_found:
            for selector in selectors[:5]:  # Try first 5 most specific selectors
                try:
                    logger.info(f"Waiting for button in iframe with selector: {selector}")
                    button = await main_frame.wait_for_selector(
                        selector,
                        timeout=10000,
                        state="visible"
                    )
                    
                    if button:
                        await button.scroll_into_view_if_needed()
                        await asyncio.sleep(0.5)
                        
                        try:
                            await button.click()
                            logger.info(f"Successfully clicked after waiting for selector: {selector}")
                            await asyncio.sleep(2)
                            await playwright_tools.wait_for_page_load()
                            return "New report form opened"
                        except:
                            await button.evaluate("el => el.click()")
                            logger.info(f"Successfully clicked using JavaScript after waiting")
                            await asyncio.sleep(2)
                            await playwright_tools.wait_for_page_load()
                            return "New report form opened"
                            
                except Exception as e:
                    logger.debug(f"Wait for selector {selector} failed: {e}")
                    continue
        
        if attempt < max_attempts - 1:
            logger.warning(f"Attempt {attempt + 1} failed, retrying in {playwright_tools.config.retry_delay}s...")
            await asyncio.sleep(playwright_tools.config.retry_delay)
        else:
            # Final attempt: Take screenshot and try one more time with all methods
            screenshot_path = f"screenshot_error_new_button_{int(time.time())}.png"
            await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
            logger.error(f"Screenshot saved: {screenshot_path}")
            
            # Debug: List all buttons and other clickable elements on page
            try:
                # Check for buttons
                all_buttons = await playwright_tools.page.query_selector_all("button")
                logger.info(f"Found {len(all_buttons)} total buttons on page")
                for i, btn in enumerate(all_buttons[:20]):
                    try:
                        text = await btn.inner_text()
                        btn_id = await btn.get_attribute("id")
                        btn_class = await btn.get_attribute("class")
                        is_vis = await btn.is_visible()
                        logger.info(f"Button {i}: id='{btn_id}', class='{btn_class}', text='{text}', visible={is_vis}")
                    except:
                        pass
                
                # Check for links that might be styled as buttons
                all_links = await playwright_tools.page.query_selector_all("a")
                logger.info(f"Found {len(all_links)} total links on page")
                for i, link in enumerate(all_links[:20]):
                    try:
                        text = await link.inner_text()
                        link_id = await link.get_attribute("id")
                        link_class = await link.get_attribute("class")
                        is_vis = await link.is_visible()
                        if "new" in text.lower() or "new" in str(link_id).lower() or "new" in str(link_class).lower():
                            logger.info(f"Link {i} (potential New): id='{link_id}', class='{link_class}', text='{text}', visible={is_vis}")
                    except:
                        pass
                
                # Check for iframes
                frames = playwright_tools.page.frames
                logger.info(f"Found {len(frames)} frames on page")
                for i, frame in enumerate(frames):
                    try:
                        frame_url = frame.url
                        logger.info(f"Frame {i}: url='{frame_url}'")
                    except:
                        pass
                        
            except Exception as e:
                logger.warning(f"Could not list elements: {e}")
            
            raise Exception(f"Failed to click New button after {max_attempts} attempts. Check screenshot: {screenshot_path}")
    
    return "New report form opened"


async def execute_configure_report(playwright_tools: PlaywrightTools) -> str:
    """Execute configuring the report (name, source type, table)."""
    current_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    report_name = f"report-{current_time}"
    
    # Find the gsft_main iframe (same as in execute_new_report)
    logger.info("Looking for gsft_main iframe for report configuration...")
    main_frame = None
    
    for frame in playwright_tools.page.frames:
        frame_name = frame.name
        if frame_name == "gsft_main" or "gsft_main" in frame.url:
            main_frame = frame
            logger.info(f"Found gsft_main iframe!")
            break
    
    if not main_frame:
        # Try to find frame with the report-name input
        for frame in playwright_tools.page.frames:
            try:
                input_check = await frame.query_selector("input#report-name")
                if input_check:
                    main_frame = frame
                    logger.info(f"Found frame with report-name input: {frame.name}")
                    break
            except:
                continue
    
    if not main_frame:
        logger.warning("Could not find iframe, using main page")
        main_frame = playwright_tools.page.main_frame
    
    # Wait for the form to be ready
    await asyncio.sleep(2)
    
    # Fill report name - using the exact ID from the HTML
    logger.info(f"Filling report name: {report_name}")
    try:
        name_input = await main_frame.wait_for_selector(
            "input#report-name",
            timeout=15000,
            state="visible"
        )
        await name_input.click()
        await asyncio.sleep(0.3)
        
        # Clear any existing text by selecting all and deleting
        await name_input.evaluate("el => el.value = ''")
        await asyncio.sleep(0.2)
        
        # Fill with the report name
        await name_input.fill(report_name)
        logger.info(f"Successfully filled report name: {report_name}")
        
        # Verify the name was filled correctly
        filled_value = await name_input.evaluate("el => el.value")
        logger.info(f"Report name field value: {filled_value}")
    except Exception as e:
        logger.error(f"Failed to fill report name: {e}")
        raise Exception(f"Failed to fill report name: {e}")
    
    await asyncio.sleep(0.5)
    
    # Select Source Type: Table - using the exact ID from the HTML
    logger.info("Selecting source type: Table")
    try:
        source_select = await main_frame.wait_for_selector(
            "select#select-source-type",
            timeout=15000,
            state="visible"
        )
        
        # Get current value to see what's selected
        current_value = await source_select.evaluate("el => el.value")
        logger.info(f"Current source type value: {current_value}")
        
        # Try to select "Table" option - this is an Angular select, so we need to trigger properly
        try:
            # Method 1: Use Playwright's select_option
            await source_select.select_option(label="Table")
            logger.info("Selected 'Table' using select_option")
        except Exception as e1:
            logger.warning(f"select_option failed: {e1}, trying JavaScript...")
            # Method 2: Use JavaScript to select and trigger Angular change
            await main_frame.evaluate("""
                () => {
                    const select = document.querySelector('select#select-source-type');
                    if (select) {
                        // Find the option with label "Table"
                        for (let i = 0; i < select.options.length; i++) {
                            if (select.options[i].text === 'Table') {
                                select.selectedIndex = i;
                                // Trigger multiple events for Angular
                                select.dispatchEvent(new Event('change', { bubbles: true }));
                                select.dispatchEvent(new Event('input', { bubbles: true }));
                                // Try to trigger Angular's ng-change
                                const angularElement = angular.element(select);
                                if (angularElement && angularElement.scope) {
                                    angularElement.scope().$apply();
                                }
                                return true;
                            }
                        }
                    }
                    return false;
                }
            """)
            logger.info("Selected 'Table' using JavaScript with Angular events")
        
        # Wait for the change to take effect and the table selector to appear
        await asyncio.sleep(2)
        
        # Verify that "Table" was selected
        new_value = await source_select.evaluate("el => el.value")
        selected_text = await source_select.evaluate("el => el.options[el.selectedIndex].text")
        logger.info(f"After selection - value: {new_value}, text: {selected_text}")
        
        if selected_text != "Table":
            raise Exception(f"Failed to select Table, current selection: {selected_text}")
        
        logger.info("Successfully selected source type: Table")
        
    except Exception as e:
        logger.error(f"Failed to select source type: {e}")
        # Take screenshot for debugging
        screenshot_path = f"screenshot_error_source_type_{int(time.time())}.png"
        await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
        logger.error(f"Screenshot saved: {screenshot_path}")
        raise Exception(f"Failed to select source type: {e}")
    
    # Wait longer for the table dropdown to appear after selecting "Table"
    await asyncio.sleep(2)
    
    # Fill Table searchbox with "Incidents" - this is a Select2 dropdown
    logger.info("Selecting table: Incidents")
    try:
        # Wait for the table panel to be visible (it appears after selecting "Table" as source type)
        await asyncio.sleep(1)
        
        # The table selector has a specific container ID: s2id_select-table-ajax
        # Find the Select2 container for the table selector
        table_container_selector = "#s2id_select-table-ajax"
        table_container = await main_frame.wait_for_selector(
            table_container_selector,
            timeout=15000,
            state="visible"
        )
        logger.info("Found table Select2 container")
        
        # Find the Select2 choice element within this container
        table_select2 = await table_container.query_selector("a.select2-choice")
        if not table_select2:
            raise Exception("Could not find Select2 choice element in table container")
        
        # Get the current text to verify it's the right element
        current_text = await table_select2.inner_text()
        logger.info(f"Table Select2 current text: {current_text}")
        
        # Click the Select2 dropdown
        await table_select2.click()
        logger.info("Clicked table Select2 dropdown")
        await asyncio.sleep(1)
        
        # Wait for the search input to appear - it should be within the Select2 drop
        # The search input has a specific ID pattern: s2id_autogen1_search
        search_input_selectors = [
            "#s2id_autogen1_search",
            "input.select2-input[id*='s2id_autogen']",
            ".select2-drop.select2-display-none input.select2-input",
            "input.select2-input"
        ]
        
        search_input = None
        for selector in search_input_selectors:
            try:
                search_input = await main_frame.wait_for_selector(
                    selector,
                    timeout=3000,
                    state="attached"
                )
                if search_input:
                    logger.info(f"Found search input with selector: {selector}")
                    break
            except:
                continue
        
        if not search_input:
            raise Exception("Could not find Select2 search input")
        
        # Focus and type in the search input
        await search_input.evaluate("el => el.focus()")
        await asyncio.sleep(0.5)
        await search_input.type("Incident", delay=100)  # Type with delay
        logger.info("Typed 'Incident' in table search box")
        await asyncio.sleep(2)  # Wait longer for results to load
        
        # Wait for results to appear and click on the "Incident [incident]" option
        incident_option_selectors = [
            "div.select2-result-label:has-text('Incident')",
            ".select2-result-label:has-text('Incident')",
            "[id*='select2-result-label']:has-text('Incident')",
            ".select2-results .select2-result:has-text('Incident')",
            "text=Incident [incident]"
        ]
        
        incident_clicked = False
        for selector in incident_option_selectors:
            try:
                # Wait for the option to appear
                incident_option = await main_frame.wait_for_selector(
                    selector,
                    timeout=5000,
                    state="attached"
                )
                if incident_option:
                    # Check if it's the right one (should contain "Incident [incident]")
                    option_text = await incident_option.inner_text()
                    logger.info(f"Found option with text: {option_text}")
                    
                    if "Incident" in option_text:
                        await incident_option.click()
                        logger.info(f"Successfully selected Incident using selector: {selector}")
                        incident_clicked = True
                        break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        if not incident_clicked:
            # Try pressing Enter as fallback
            logger.warning("Could not click option, trying Enter key")
            await search_input.press("Enter")
            logger.info("Pressed Enter to select first result")
        
    except Exception as e:
        logger.error(f"Failed to select Incidents table: {e}")
        # Take screenshot for debugging
        screenshot_path = f"screenshot_error_table_select_{int(time.time())}.png"
        await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
        logger.error(f"Screenshot saved: {screenshot_path}")
        raise Exception(f"Failed to select Incidents table: {e}")
    
    await asyncio.sleep(1)
    
    return f"Report configured: {report_name}, Source: Table, Table: Incidents"


async def execute_run_report(playwright_tools: PlaywrightTools) -> str:
    """Execute clicking Run button."""
    # Find the gsft_main iframe (same as in other functions)
    logger.info("Looking for gsft_main iframe to click Run button...")
    main_frame = None
    
    for frame in playwright_tools.page.frames:
        frame_name = frame.name
        if frame_name == "gsft_main" or "gsft_main" in frame.url:
            main_frame = frame
            logger.info(f"Found gsft_main iframe!")
            break
    
    if not main_frame:
        # Try to find frame with the run button
        for frame in playwright_tools.page.frames:
            try:
                button_check = await frame.query_selector("button#run-report")
                if button_check:
                    main_frame = frame
                    logger.info(f"Found frame with run-report button: {frame.name}")
                    break
            except:
                continue
    
    if not main_frame:
        logger.warning("Could not find iframe, using main page")
        main_frame = playwright_tools.page.main_frame
    
    # Wait a bit for the form to be ready
    await asyncio.sleep(2)
    
    # Click the Run button using the exact ID from the HTML
    logger.info("Clicking Run button...")
    try:
        run_button = await main_frame.wait_for_selector(
            "button#run-report",
            timeout=15000,
            state="visible"
        )
        
        # Scroll into view and click
        await run_button.scroll_into_view_if_needed()
        await asyncio.sleep(0.5)
        await run_button.click()
        logger.info("Successfully clicked Run button")
        
        # Wait for the report to execute and results to load
        await asyncio.sleep(3)
        await playwright_tools.wait_for_page_load()
        
        return "Report executed and results displayed"
        
    except Exception as e:
        logger.error(f"Failed to click Run button: {e}")
        # Try alternative selectors
        alternative_selectors = [
            "button[name='run']",
            "button.btn-primary:has-text('Run')",
            "button:has-text('Run')",
            "[ng-click*='runReport']"
        ]
        
        for selector in alternative_selectors:
            try:
                alt_button = await main_frame.wait_for_selector(
                    selector,
                    timeout=5000,
                    state="visible"
                )
                if alt_button:
                    await alt_button.click()
                    logger.info(f"Successfully clicked Run button using selector: {selector}")
                    await asyncio.sleep(3)
                    await playwright_tools.wait_for_page_load()
                    return "Report executed and results displayed"
            except:
                continue
        
        # Take screenshot for debugging
        screenshot_path = f"screenshot_error_run_button_{int(time.time())}.png"
        await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
        logger.error(f"Screenshot saved: {screenshot_path}")
        raise Exception(f"Failed to click Run button: {e}")


async def execute_export(playwright_tools: PlaywrightTools) -> str:
    """Execute right-clicking number column and exporting to Excel."""
    # Find the gsft_main iframe
    logger.info("Looking for gsft_main iframe to export report...")
    main_frame = None
    
    for frame in playwright_tools.page.frames:
        frame_name = frame.name
        if frame_name == "gsft_main" or "gsft_main" in frame.url:
            main_frame = frame
            logger.info(f"Found gsft_main iframe!")
            break
    
    if not main_frame:
        logger.warning("Could not find iframe, using main page")
        main_frame = playwright_tools.page.main_frame
    
    # Wait for the report results to load
    await asyncio.sleep(3)
    
    # Find the Number column header using the exact attributes from the HTML
    logger.info("Looking for Number column header...")
    try:
        # Try multiple selectors for the Number column
        number_column_selectors = [
            "th[name='number']",
            "th[glide_field='incident.number']",
            "th[aria-label='Number']",
            "th.list_header_cell:has-text('Number')",
            "th:has-text('Number')"
        ]
        
        number_column = None
        for selector in number_column_selectors:
            try:
                column = await main_frame.wait_for_selector(
                    selector,
                    timeout=5000,
                    state="visible"
                )
                if column:
                    number_column = column
                    logger.info(f"Found Number column using selector: {selector}")
                    break
            except:
                continue
        
        if not number_column:
            raise Exception("Could not find Number column header")
        
        # Scroll into view
        await number_column.scroll_into_view_if_needed()
        await asyncio.sleep(0.5)
        
        # Right-click on the Number column
        await number_column.click(button="right")
        logger.info("Right-clicked on Number column")
        await asyncio.sleep(1.5)  # Wait for context menu to appear
        
        # Look for the Export menu option and hover over it to show submenu
        export_menu_selectors = [
            "text=Export",
            "[role='menuitem']:has-text('Export')",
            "li:has-text('Export')",
            "div:has-text('Export')",
            "a:has-text('Export')"
        ]
        
        export_menu = None
        for selector in export_menu_selectors:
            try:
                menu = await main_frame.wait_for_selector(
                    selector,
                    timeout=5000,
                    state="visible"
                )
                if menu:
                    export_menu = menu
                    logger.info(f"Found Export menu using selector: {selector}")
                    break
            except:
                continue
        
        if not export_menu:
            raise Exception("Could not find Export menu option")
        
        # Hover over Export to show the submenu
        await export_menu.hover()
        logger.info("Hovered over Export menu")
        await asyncio.sleep(1)  # Wait for submenu to appear
        
        # Click on "Excel" option from the submenu
        excel_option_selectors = [
            "text=Excel",
            "[role='menuitem']:has-text('Excel')",
            "li:has-text('Excel')",
            "div:has-text('Excel')",
            "a:has-text('Excel')"
        ]
        
        excel_clicked = False
        for selector in excel_option_selectors:
            try:
                excel_option = await main_frame.wait_for_selector(
                    selector,
                    timeout=5000,
                    state="visible"
                )
                if excel_option:
                    await excel_option.click()
                    logger.info(f"Clicked Excel option using selector: {selector}")
                    excel_clicked = True
                    break
            except:
                continue
        
        if not excel_clicked:
            raise Exception("Could not click Excel option")
        
        await asyncio.sleep(2)  # Wait for export dialog
        return "Export to Excel initiated"
        
    except Exception as e:
        logger.error(f"Failed to export to Excel: {e}")
        # Take screenshot for debugging
        screenshot_path = f"screenshot_error_export_{int(time.time())}.png"
        await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
        logger.error(f"Screenshot saved: {screenshot_path}")
        raise Exception(f"Failed to export to Excel: {e}")


async def execute_download(playwright_tools: PlaywrightTools) -> str:
    """Execute handling download and renaming file."""
    # Find the gsft_main iframe
    logger.info("Looking for gsft_main iframe to download file...")
    main_frame = None
    
    for frame in playwright_tools.page.frames:
        frame_name = frame.name
        if frame_name == "gsft_main" or "gsft_main" in frame.url:
            main_frame = frame
            logger.info(f"Found gsft_main iframe!")
            break
    
    if not main_frame:
        logger.warning("Could not find iframe, using main page")
        main_frame = playwright_tools.page.main_frame
    
    # Wait for the export dialog to appear
    await asyncio.sleep(3)
    
    # Set up download listener before clicking the download button
    logger.info("Setting up download listener...")
    
    # Find and click the Download button using the exact ID from the HTML
    logger.info("Looking for Download button...")
    try:
        # Try multiple selectors for the Download button
        download_selectors = [
            "button#download_button",
            "button[id='download_button']",
            "button.btn-primary:has-text('Download')",
            "button:has-text('Download')",
            "button[onclick*='g_poll_dialog.getResult']"
        ]
        
        download_button = None
        for selector in download_selectors:
            try:
                button = await main_frame.wait_for_selector(
                    selector,
                    timeout=10000,
                    state="visible"
                )
                if button:
                    download_button = button
                    logger.info(f"Found Download button using selector: {selector}")
                    break
            except:
                continue
        
        if not download_button:
            raise Exception("Could not find Download button")
        
        # Set up the download promise before clicking
        async with playwright_tools.page.expect_download(timeout=60000) as download_info:
            # Click the download button
            await download_button.click()
            logger.info("Clicked Download button")
        
        # Get the download
        download = await download_info.value
        logger.info(f"Download started: {download.suggested_filename}")
        
        # Generate new filename with current datetime
        current_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        new_filename = f"incident-{current_time}.xlsx"
        
        # Get download path
        if playwright_tools.config.download_folder:
            download_path = Path(playwright_tools.config.download_folder)
        else:
            download_path = Path.home() / "Downloads"
        
        download_path.mkdir(parents=True, exist_ok=True)
        new_filepath = download_path / new_filename
        
        # Save the file with new name
        await download.save_as(new_filepath)
        logger.info(f"File saved as: {new_filepath}")
        
        return f"File downloaded and renamed to: {new_filepath}"
        
    except Exception as e:
        logger.error(f"Failed to download file: {e}")
        # Take screenshot for debugging
        screenshot_path = f"screenshot_error_download_{int(time.time())}.png"
        await playwright_tools.page.screenshot(path=screenshot_path, full_page=True)
        logger.error(f"Screenshot saved: {screenshot_path}")
        raise Exception(f"Failed to download file: {e}")

