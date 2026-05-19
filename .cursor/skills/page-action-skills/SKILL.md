# SKILL.md - Page Actions Layer Guide

## Overview

This document provides comprehensive guidance for creating and maintaining **Page Actions** in the Playwright-based test automation framework. Page Actions implement the business logic and user interactions, serving as the bridge between Page Objects (locators) and Test Steps (test orchestration).

## Purpose of Page Actions

Page Actions serve as the **interaction and business logic layer** that:
- Implements user interactions with the application
- Orchestrates sequences of actions
- Contains page-specific business logic
- Provides reusable methods for Test Steps
- Handles waits, synchronization, and validations

**Key Principle**: Page Actions define **WHAT** to do with elements - they consume locators from Page Objects and provide meaningful operations.

## Architecture Position

```
┌─────────────────────────────────────────────────────┐
│  Tests Layer                                        │
│  (test_*.py files)                                  │
└──────────────────┬──────────────────────────────────┘
                   │ uses
┌──────────────────▼──────────────────────────────────┐
│  Steps Layer                                        │
│  (src/steps/*_steps.py)                            │
└──────────────────┬──────────────────────────────────┘
                   │ uses
┌──────────────────▼──────────────────────────────────┐
│  Page Actions Layer ← YOU ARE HERE                  │
│  (src/page_actions/*_page.py)                      │
└──────────────────┬──────────────────────────────────┘
                   │ instantiates & uses
┌──────────────────▼──────────────────────────────────┐
│  Page Objects Layer                                 │
│  (src/page_objects/*_po.py)                        │
└──────────────────┬──────────────────────────────────┘
                   │ extends
┌──────────────────▼──────────────────────────────────┐
│  BasePage & PageActions                             │
│  (src/core/)                                        │
└─────────────────────────────────────────────────────┘
```

## File Structure & Naming Conventions

### File Naming
- **Pattern**: `<page_name>_page.py`
- **Examples**: 
  - `login_page.py`
  - `navigation_page.py`
  - `work_page.py`
  - `results_page.py`

### Class Naming
- **Pattern**: `<PageName>Page`
- **Examples**:
  - `LoginPage`
  - `NavigationPage`
  - `WorkPage`
  - `ResultsPage`

### Directory Organization
```
src/page_actions/
├── login_page.py                  # Simple page actions
├── navigation_page.py
├── work_page.py
├── results_page.py
├── asset_page_actions/            # Feature-specific subdirectories
│   ├── asset_page.py
│   ├── asset_preview_modal.py
│   └── stock_asset_modal.py
└── brand_library_page.py
```

## Page Action Template

### Basic Structure

```python
from playwright.async_api import Page
from src.core.page_actions import PageActions
from src.page_objects.example_po import ExamplePO


class ExamplePage(PageActions):
    def __init__(self, page: Page):
        super().__init__(page)
        self.example_po = ExamplePO(page)
    
    async def enter_username(self, username: str):
        username_input = await self.example_po.txt_username()
        await self.fill(username_input, username)
    
    async def click_submit_button(self):
        submit_btn = await self.example_po.btn_submit()
        await self.click(submit_btn)
    
    async def verify_success_message_visible(self):
        success_msg = await self.example_po.msg_success()
        await assert_helper.assert_element_visible(success_msg)
```

### Key Components

1. **Imports**: Import `Page`, `PageActions`, corresponding Page Object, and utilities
2. **Class Definition**: Inherit from `PageActions`
3. **Constructor**: Initialize with `page` parameter, call `super().__init__(page)`, instantiate Page Object
4. **Action Methods**: Async methods that perform interactions and validations

## Method Naming Conventions

### Action Method Prefixes

Use consistent prefixes to indicate method purpose:

| Prefix | Purpose | Example |
|--------|---------|---------|
| `click_` | Click action | `click_submit_button()`, `click_save()` |
| `enter_` / `fill_` | Input text | `enter_email()`, `fill_search_field()` |
| `select_` | Select from dropdown/list | `select_workspace()`, `select_media_type()` |
| `verify_` | Assertion/validation | `verify_page_loaded()`, `verify_toast_visible()` |
| `get_` | Retrieve data | `get_username()`, `get_workspace_name()` |
| `is_` | Boolean check | `is_visible()`, `is_enabled()` |
| `open_` | Open modal/panel | `open_settings()`, `open_dropdown()` |
| `close_` | Close modal/panel | `close_modal()`, `close_dropdown()` |
| `search_` | Search operation | `search_workspace()`, `search_asset()` |
| `create_` | Create new entity | `create_label()`, `create_job_function()` |
| `remove_` / `delete_` | Delete operation | `remove_label()`, `delete_work_item()` |
| `wait_` | Explicit wait | `wait_for_page_load()`, `wait_for_toast()` |
| `hover_` | Hover action | `hover_over_element()`, `hover_and_click()` |

### Examples from Codebase

```python
# Click actions
async def click_continue_with_email_btn(self):
    continue_btn = await self.login_page.btn_continue_with_email()
    await self.click(continue_btn)

# Fill actions
async def enter_email(self, email):
    email_input = await self.login_page.txt_email()
    await self.fill(email_input, email)

# Verify actions
async def verify_page_heading_is_visible(self, heading):
    locator = await self.results_po.txt_results_page_heading(heading)
    await assert_helper.assert_element_visible(locator)

# Get actions
async def get_current_workspace_name(self):
    workspace_label = await self.navigation_page.txt_current_workspace_name()
    await workspace_label.wait_for(state="visible", timeout=TIMEOUT * 1000)
    return await workspace_label.text_content()

# Boolean checks
async def has_work_items(self):
    try:
        work_items = await self.work_page.work_items_list()
        return await work_items.is_visible(timeout=5000)
    except Exception:
        return False
```

## PageActions Base Class Methods

The `PageActions` class provides common interaction methods:

### Click Operations
```python
async def click(self, locator: Locator, timeout: int = config.TIMEOUT, force: bool = False)
async def wait_and_click(self, locator: Locator, timeout: int = config.MIN_TIMEOUT)
```

### Input Operations
```python
async def fill(self, locator: Locator, text: str)
async def add_text(self, locator: Locator, text: str)
async def press(self, locator: Locator, key: str)
```

### Visibility & State Checks
```python
async def is_visible(self, locator: Locator) -> bool
async def is_enabled(self, locator: Locator) -> bool
async def is_disabled(self, locator: Locator) -> bool
```

### Wait Operations
```python
async def wait_for_element_visible(self, locator: Locator, timeout: int = config.MIN_TIMEOUT)
async def wait_for_element_hidden(self, locator: Locator, timeout: int = config.MIN_TIMEOUT)
async def wait_for_timeout(self, seconds: int = config.MIN_WAIT)
```

### Data Extraction
```python
async def get_input_value(self, locator: Locator) -> str
async def get_text_content(self, locator: Locator)
async def get_all_texts(self, locator: Locator)
async def get_placeholder_value(self, locator: Locator) -> str
```

### Other Operations
```python
async def hover(self, locator: Locator, timeout: int = config.TIMEOUT)
async def upload_file(self, locator: Locator, *file_paths: str)
async def reload(self)
async def locator_count(self, locator: Locator)
```

## Design Patterns & Best Practices

### 1. Atomic Actions

Keep methods focused on single, atomic operations:

```python
# ✅ GOOD - Atomic actions
async def click_submit_button(self):
    submit_btn = await self.login_page.btn_submit()
    await self.click(submit_btn)

async def enter_email(self, email):
    email_input = await self.login_page.txt_email()
    await self.fill(email_input, email)

# ❌ AVOID - Too much in one method (better as separate methods)
async def login_and_verify(self, email, password):
    await self.enter_email(email)
    await self.enter_password(password)
    await self.click_submit()
    await self.verify_dashboard_loaded()
```

### 2. Composite Actions

Create higher-level methods that orchestrate atomic actions:

```python
# Composite action using atomic methods
async def login_via_email(self, email, password):
    if await (await self.login_page.txt_email()).is_hidden():
        await self.click_continue_with_email_btn()
    await self.enter_email(email)
    await self.enter_password(password)
    await self.click_continue_with_email_btn()
    logging.info("Logged into the application!")

# Complex workflow
async def create_and_apply_label(self, label_name):
    await self.open_manage_labels_popup()
    await self.click_create_new_label()
    await self.create_label(label_name)
    await self.wait_for_label_applied_toast()
```

### 3. Proper Error Handling

```python
# Handle optional elements
async def click_sync_button(self):
    locator = await self.results_po.btn_sync_now()
    try:
        await locator.wait_for(state="visible", timeout=5000)
        await self.click(locator, timeout=config.MAX_TIMEOUT)
    except Exception:
        logging.info("Sync button not visible - skipping sync as data already exists")
        pass

# Graceful degradation
async def handle_login_alert_if_present(self):
    try:
        continue_btn = await self.welcome_page.btn_continue_on_login_alert()
        await continue_btn.wait_for(state="visible", timeout=5000)
        await continue_btn.click(timeout=5000)
        self.logger.info("Successfully clicked Continue button on login alert")
    except Exception as e:
        self.logger.debug(f"Login alert not present or already handled: {str(e)}")
```

### 4. Use Assertions from assert_helper

```python
from src.core import assert_helper

# Element visibility
async def verify_page_heading_is_visible(self, heading):
    locator = await self.results_po.txt_results_page_heading(heading)
    await assert_helper.assert_element_visible(locator)

# Element state
async def verify_submit_btn_is_enabled(self):
    await assert_helper.assert_element_enabled(await self.welcome_page.btn_submit())

# Value comparison
async def verify_selected_campaign(self, campaign_name):
    locator = await self.results_po.txt_selected_campaign()
    selected_campaign_text = await self.get_text_content(locator)
    assert_helper.assert_equals(
        selected_campaign_text.strip(),
        campaign_name,
        f"Selected campaign '{selected_campaign_text}' does not match expected '{campaign_name}'"
    )
```

### 5. Parameterized Methods

Make methods flexible with parameters:

```python
# Dynamic selection
async def select_media_type(self, media_type):
    await self.click(await self.work_page.opt_media_type(media_type))

# Index-based operations
async def click_select_nth_work_item(self, n):
    await self.click(await self.work_page.chk_select_n_th_work_item(n))

# Optional parameters
async def open_manage_labels_popup(self, index=0):
    add_label_btn = await self.work_page.btn_add_labels(index)
    await add_label_btn.click()
```

### 6. Wait Strategies

Implement proper wait strategies:

```python
# Wait for element visibility
async def verify_label_visible_and_checked(self, label_name):
    label_locator = await self.work_page.txt_label_in_scrollable_popup(label_name)
    await label_locator.wait_for(state="visible", timeout=8000)

# Wait for either element
async def click_on_work_page(self):
    await self.click(await self.navigation_page.btn_work_page())
    empty_work_placeholder = await self.work_page.txt_empty_work_placeholder()
    select_work_chkbox = await self.work_page.chk_select_work()
    
    # Wait for either element to be visible
    either_element = empty_work_placeholder.or_(select_work_chkbox)
    await self.wait_for_element_visible(either_element)

# Wait with timeout
async def wait_for_label_applied_toast(self):
    toast = await self.work_page.msg_label_applied_success_toast()
    await assert_helper.assert_element_visible(toast, timeout=config.MAX_TIMEOUT)
```

### 7. Data Extraction & Processing

```python
# Extract and return data
async def get_nth_work_item_name(self, n):
    work_item_name_element = await self.work_page.txt_nth_work_item_name(n)
    work_item_name = await work_item_name_element.text_content()
    return work_item_name

# Process multiple elements
async def verify_metric_values_meet_filter_condition(
    self, metric, filter_option, value, compare_func
):
    locator = await self.results_po.txt_metric_column_data(metric)
    await locator.first.wait_for(timeout=config.MAX_TIMEOUT * 1000)
    count = await self.locator_count(locator)
    
    for i in range(count):
        raw_text = await self.get_text_content(locator.nth(i))
        observed_metric_value = float(extract_number_from_text_string(raw_text))
        result = compare_func(observed_metric_value, round(value, 2))
        assert_helper.assert_true(
            result,
            f"Row {i + 1} has value '{observed_metric_value}', expected '{value}' with filter '{filter_option}'"
        )
```

### 8. Complex Workflows

```python
# Multi-step workflow
async def select_custom_date_range(self, start_date, end_date):
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    month_year_format_start_date = start_dt.strftime("%B %Y")
    month_year_format_end_date = end_dt.strftime("%B %Y")
    
    dropdown = await self.results_po.btn_time_filter_dropdown()
    await self.click(dropdown, timeout=config.MAX_TIMEOUT)
    
    await self.navigate_to_month(month_year_format_start_date)
    start_day_cell = await self.results_po.day_cell(start_dt.day)
    await self.click(start_day_cell, timeout=config.MAX_TIMEOUT)
    
    await self.navigate_to_month(month_year_format_end_date)
    end_day_cell = await self.results_po.day_cell(end_dt.day)
    await self.click(end_day_cell, timeout=config.MAX_TIMEOUT)
    
    apply_btn = await self.results_po.btn_apply_date_range()
    await self.click(apply_btn, timeout=config.MAX_TIMEOUT)

# Iterative navigation
async def navigate_to_month(self, target_date: str):
    max_attempts = config.MAX_ATTEMPTS
    attempts = 0
    
    while attempts < max_attempts:
        current_month_locator = await self.results_po.txt_current_month()
        await assert_helper.assert_element_visible(current_month_locator)
        current_text = (await current_month_locator.inner_text()).strip()
        
        if not current_text:
            raise ValueError("Failed to read the current month from the calendar.")
        
        current_date = datetime.strptime(current_text, "%B %Y")
        target_date_obj = datetime.strptime(target_date, "%B %Y")
        
        if current_date.year == target_date_obj.year and current_date.month == target_date_obj.month:
            return
        
        if target_date_obj < current_date:
            prev_btn = await self.results_po.btn_previous_month()
            await self.click(prev_btn, timeout=config.MAX_TIMEOUT)
        else:
            next_btn = await self.results_po.btn_next_month()
            await self.click(next_btn, timeout=config.MAX_TIMEOUT)
        
        attempts += 1
    
    raise TimeoutError(f"Unable to navigate to the month {target_date}")
```

## Common Patterns by Operation Type

### Click Operations

```python
# Simple click
async def click_brand_library(self):
    await self.click(await self.navigation_page.btn_brand_library())

# Click with force
async def select_channel_filter_option(self, option):
    locator = await self.results_po.ddl_channel_options(option)
    await self.click(locator, timeout=config.MAX_TIMEOUT, force=True)

# Hover then click
async def hover_and_click_three_dots_on_work_item(self, n):
    work_item = await self.work_page.chk_select_n_th_work_item(n)
    await work_item.hover()
    await self.click(await self.work_page.btn_three_dots_on_work_item())
```

### Fill Operations

```python
# Simple fill
async def enter_email(self, email):
    email_input = await self.login_page.txt_email()
    await self.fill(email_input, email)

# Clear then fill
async def search(self, keyword):
    await self.fill(await self.work_page.txt_search_placeholder(), "")
    await self.fill(await self.work_page.txt_search_placeholder(), keyword)

# Fill with press
async def enter_search_term(self, search_term):
    input_locator = await self.results_po.input_search_ads_name()
    await self.fill(input_locator, search_term)
    await self.press(input_locator, "Enter")
```

### Verification Operations

```python
# Element visibility
async def verify_page_heading_is_visible(self, heading):
    locator = await self.results_po.txt_results_page_heading(heading)
    await assert_helper.assert_element_visible(locator)

# Element state
async def verify_submit_btn_is_disabled(self):
    await assert_helper.assert_element_disabled(await self.welcome_page.btn_submit())

# Text comparison
async def verify_new_name_is_equal_to_expected_name(self, expected_name, actual_name):
    assert (
        expected_name == actual_name
    ), f"Expected name '{expected_name}' does not match actual name '{actual_name}'"

# Element not visible
async def verify_work_item_name_not_visible(self, name):
    from playwright.async_api import expect
    work_item = self.page.locator(f"text={name}")
    await expect(work_item).not_to_be_visible()
```

### Search & Select Operations

```python
# Search and select
async def search_and_select_job_function(self, name: str):
    await self.open_job_function_dropdown()
    await self.fill(await self.my_profile_po.txt_search_job_function(), name)
    job_function_option = self.my_profile_po.job_function_dropdown_item(name)
    await self.wait_for_element_visible(job_function_option)
    await self.click(job_function_option)
    await self.wait_for_element_visible(
        self.my_profile_po.btn_selected_job_function(name)
    )

# Search with fill
async def search_workspace(self, workspace=None):
    await self.fill(await self.navigation_page.txt_search_workspace(), workspace)
```

### CRUD Operations

```python
# Create
async def create_label(self, label_name):
    input_box = await self.work_page.txa_label_name_input()
    await input_box.fill(label_name)
    create_cta = await self.work_page.btn_create_label_cta()
    await create_cta.click()

# Read/Get
async def get_full_name(self):
    return await self.get_input_value(await self.my_profile_po.txt_full_name())

# Update
async def fill_label_name_input(self, updated_label: str):
    input_box = await self.work_page.txa_label_name_input()
    await input_box.wait_for(state="visible", timeout=8000)
    await input_box.fill(updated_label)

# Delete
async def confirm_delete_label(self):
    confirm_btn = await self.work_page.btn_confirm_delete_label()
    await confirm_btn.click()
```

## Handling Different UI Patterns

### Modals & Popups

```python
# Open modal
async def open_manage_labels_popup(self, index=0):
    add_label_btn = await self.work_page.btn_add_labels(index)
    await add_label_btn.click()

# Close modal by clicking outside
async def close_modal(self, x, y):
    await self.page.mouse.click(x, y)
    await self.page.wait_for_timeout(300)

# Verify modal closed
async def verify_modal_is_closed(self):
    locator = await self.results_po.btn_close_aggregate_modal()
    is_visible = await locator.is_visible()
    assert_helper.assert_false(
        is_visible, "Aggregate modal should be closed but is still visible"
    )
```

### Dropdowns

```python
# Open dropdown
async def click_workspace_dropdown(self):
    await self.click(await self.navigation_page.ddl_workspace_dropdown())

# Select from dropdown
async def click_workspace(self, workspace=None):
    workspace = await self.navigation_page.txt_workspace(workspace)
    await workspace.wait_for(state="visible", timeout=TIMEOUT * 1000)
    await workspace.click()

# Search in dropdown
async def search_ad_account(self, ad_account_name):
    input_locator = await self.results_po.txt_search_ad_account()
    await self.fill(input_locator, ad_account_name)
```

### Toast Messages

```python
# Wait for toast
async def wait_for_label_applied_toast(self):
    toast = await self.work_page.msg_label_applied_success_toast()
    await assert_helper.assert_element_visible(toast, timeout=config.MAX_TIMEOUT)

# Verify toast
async def verify_rename_work_item_toast(self):
    await assert_helper.assert_element_visible(
        await self.work_page.msg_rename_work_item_toast()
    )

# Close toast
async def click_close_toast(self):
    locator = await self.results_po.btn_close_toast()
    await self.click(locator, timeout=config.MAX_TIMEOUT)
```

### Conditional Logic

```python
# Check before action
async def click_on_insights_page(self):
    current_url = self.page.url
    if "/insights" in current_url:
        return  # Already on insights page
    await self.click(await self.navigation_page.link_insights())

# Conditional flow
async def login_via_email(self, email, password):
    if await (await self.login_page.txt_email()).is_hidden():
        await self.click_continue_with_email_btn()
    await self.enter_email(email)
    await self.enter_password(password)
    await self.click_continue_with_email_btn()
```

## Logging Best Practices

```python
import logging

# Info logging
async def login_via_email(self, email, password):
    # ... login logic ...
    logging.info("Logged into the application!")

# Debug logging
async def remove_location(self, name: str):
    # ... removal logic ...
    if await self.is_visible(location_row):
        # ... delete ...
    else:
        logging.info(f"Location {name} not found to remove")

# Use class logger
async def handle_login_alert_if_present(self):
    try:
        # ... handle alert ...
        self.logger.info("Successfully clicked Continue button on login alert")
    except Exception as e:
        self.logger.debug(f"Login alert not present or already handled: {str(e)}")
```

## Using Utilities

```python
from src.utils.utilities import (
    extract_number_from_text_string,
    calculate_median,
    calculate_average,
)

# Extract numbers from text
async def get_initial_value_from_metric_column(self, metric):
    locator = await self.results_po.txt_metric_column_data(metric)
    # ... get tooltip text ...
    return float(tooltip_text)

# Calculate aggregates
async def verify_aggregate_result(self, function, metric):
    # ... collect values ...
    if function == AggregateFunctions.AVERAGE.value:
        calc_aggregate_value = calculate_average(cpc_values)
    elif function == AggregateFunctions.MEDIAN.value:
        calc_aggregate_value = calculate_median(cpc_values)
```

## Using Constants

```python
from src.constants.results import AggregateFunctions, Metrics
from src.constants.page_url import FORGOT_PASSWORD
import config

# Use constants for values
if function == AggregateFunctions.SUM.value:
    calc_aggregate_value = sum(cpc_values)

# Use config for timeouts
await locator.wait_for(state="visible", timeout=config.TIMEOUT * 1000)

# Use page URLs
async def go_to_reset_password_screen(self, base_url):
    await self.goto(f"{FORGOT_PASSWORD}")
```

## Anti-Patterns to Avoid

### ❌ DON'T: Hardcode Locators in Page Actions

```python
# BAD - Locator in Page Action
async def click_submit(self):
    await self.page.click("button[type='submit']")

# GOOD - Use Page Object
async def click_submit(self):
    submit_btn = await self.login_page.btn_submit()
    await self.click(submit_btn)
```

### ❌ DON'T: Use Hardcoded Waits

```python
# BAD - Hardcoded sleep
async def wait_for_page_load(self):
    await self.page.wait_for_timeout(5000)

# GOOD - Wait for specific condition
async def wait_for_page_load(self):
    await self.work_page.wait_for_page_load()
    # or
    await self.wait_for_element_visible(some_element)
```

### ❌ DON'T: Use `networkidle` or Tracking URLs in Navigation Actions

```python
# BAD — tracking URL with analytics params can redirect or time out
async def navigate_to_homepage(self, base_url):
    await self.page.goto(base_url)              # base_url has ?srsltid=… token
    await self.page.wait_for_load_state("networkidle")  # never fires on Shopify/analytics sites

# GOOD — clean URL, domcontentloaded, then wait on a real element
async def navigate_to_homepage(self):
    await self.page.goto("https://ohbyozy.com/", wait_until="domcontentloaded")
    await self.page.get_by_role("banner").wait_for(state="visible", timeout=10_000)
```
### ❌ DON'T: Mix Concerns

```python
# BAD - Test logic in Page Action
async def test_login(self, email, password):
    await self.enter_email(email)
    await self.enter_password(password)
    await self.click_submit()
    assert self.page.url == "/dashboard"  # Test assertion doesn't belong here

# GOOD - Separate verification method
async def verify_dashboard_loaded(self):
    await assert_helper.assert_url_starts_with(self.page.url, "/dashboard")
```

### ❌ DON'T: Return Locators

```python
# BAD - Returning locator
async def get_submit_button(self):
    return await self.login_page.btn_submit()

# GOOD - Perform action or return data
async def click_submit_button(self):
    submit_btn = await self.login_page.btn_submit()
    await self.click(submit_btn)
```

## Best Practices Summary

### ✅ DO:
1. **Instantiate Page Objects** - Create instance in `__init__`
2. **Use descriptive method names** - Follow naming conventions
3. **Keep methods focused** - Single responsibility
4. **Handle waits properly** - Use explicit waits, not sleep
5. **Use assert_helper** - For all verifications
6. **Add logging** - For important actions
7. **Handle errors gracefully** - Try-except for optional elements
8. **Parameterize methods** - Make them reusable
9. **Use constants** - Import from `src/constants/`
10. **Document complex logic** - Add docstrings
11. **Locator** - Locator.first / .last / .nth(n) are properties → use locator.first, never use locator.first().
12. **Wait to load** - Pass `wait_until="domcontentloaded"` to `goto()` on Shopify/analytics sites; never use `networkidle`.

### ✅ GOOD Examples:

```python
# Clear, focused method
async def click_save_changes(self):
    await self.click(await self.my_profile_po.btn_save_changes())
    await self.wait_for_timeout()

# Composite workflow
async def create_new_job_function(self, name: str):
    await self.open_job_function_dropdown()
    await self.click(await self.my_profile_po.btn_add_new_job_function())
    await self.fill(await self.my_profile_po.txt_job_function_name_input(), name)
    await self.click(await self.my_profile_po.btn_create_job_function())

# Proper verification
async def verify_selected_ad_account(self, ad_account_name, count):
    if count == 1:
        ad_account_name = "All"
    locator = await self.results_po.txt_selected_ad_account()
    selected_ad_account_text = await self.get_text_content(locator)
    assert_helper.assert_equals(
        selected_ad_account_text,
        ad_account_name,
        f"Selected ad account '{selected_ad_account_text}' does not match expected '{ad_account_name}'"
    )
```

## Testing Page Actions

Page Actions should be tested through:
1. **Test Steps** - Which call page action methods
2. **Tests** - Which verify end-to-end functionality

Page Actions can be unit tested if they contain complex business logic.

## Documentation Guidelines

### Method Docstrings

```python
async def hover_and_click_three_dots_on_work_item(self, n):
    """Hover over the nth work item checkbox and click on three dots button"""
    work_item = await self.work_page.chk_select_n_th_work_item(n)
    await work_item.hover()
    await self.click(await self.work_page.btn_three_dots_on_work_item())

async def has_work_items(self):
    """Check if any work items are present on the page."""
    try:
        work_items = await self.work_page.work_items_list()
        return await work_items.is_visible(timeout=5000)
    except Exception:
        return False
```

### Inline Comments

```python
async def click_sync_button(self):
    locator = await self.results_po.btn_sync_now()
    # Check if the sync button is visible before clicking
    try:
        await locator.wait_for(state="visible", timeout=5000)
        await self.click(locator, timeout=config.MAX_TIMEOUT)
    except Exception:
        # Sync button not visible - data already exists, no need to sync
        logging.info("Sync button not visible - skipping sync as data already exists")
        pass
```

## Conclusion

Page Actions are the **heart** of your test automation framework. They translate user intentions into concrete interactions with the application. By keeping them focused, well-organized, and properly abstracted, you create a maintainable layer that makes writing and maintaining tests significantly easier.

**Remember**: Page Objects define **WHERE** elements are, Page Actions define **WHAT** to do with them, and Tests define **WHY** we're doing it.

---

**Last Updated**: 2026-02-27  
**Framework Version**: 1.0  
**Maintained By**: QA Automation Team