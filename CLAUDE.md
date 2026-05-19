# Project Rules — Playwright Test Generation

These rules apply to ALL generated test suites for this project.
They must be followed strictly when generating `conftest.py`, page objects, page actions, and test files.

---

## RULE 1 — Never use `wait_for_load_state("networkidle")`

Shopify stores (ohbyozy.com) run live analytics and ads that keep background
requests open permanently. `networkidle` never fires and causes 30 s timeouts.

```python
# ❌ BAD — always hangs on ohbyozy.com
await page.wait_for_load_state("networkidle")

# ✅ GOOD — after goto
await page.goto("https://ohbyozy.com/", wait_until="domcontentloaded")
await page.get_by_role("banner").wait_for(state="visible", timeout=10_000)

# ✅ GOOD — after filter/sort navigation
await page.wait_for_url(re.compile(r".*filter\.v\.price\.lte=\d+"), timeout=10_000)

# ✅ GOOD — after collection click
await page.wait_for_url(re.compile(r".*/collections/"), timeout=10_000)

# ✅ GOOD — after search
await page.wait_for_url(re.compile(r".*/search\?q="), timeout=10_000)
```

---

## RULE 2 — Never use tracking URLs

URLs with `?srsltid=`, `?utm_source=`, or similar tokens cause redirect timeouts.

```python
# ❌ BAD
await page.goto("https://ohbyozy.com/?srsltid=AfmBOoo...")

# ✅ GOOD
await page.goto("https://ohbyozy.com/", wait_until="domcontentloaded")
```

Canonical `navigate_to_homepage` template — use this exact pattern every time:

```python
async def navigate_to_homepage(self) -> None:
    await self.page.goto("https://ohbyozy.com/", wait_until="domcontentloaded")
    await self.page.get_by_role("banner").wait_for(state="visible", timeout=10_000)
```

The `page` fixture in `conftest.py` must NOT navigate to a tracking URL. Leave the
initial URL as blank (`about:blank`) and let each action method handle navigation.

---

## RULE 3 — `.first` and `.last` are properties, NOT methods

Calling `.first()` or `.last()` raises `TypeError` at runtime.

```python
# ❌ BAD
product_items.first()
product_items.last()
locator.locator("li").first()

# ✅ GOOD
product_items.first
product_items.last
locator.locator("li").first
```

`nth(n)` is a method and takes an index:

```python
sidebar.get_by_role("group").nth(1)   # ✅ correct
```

---

## RULE 4 — `expect(page)` not `expect(string)`

`expect()` only accepts a `Page`, `Locator`, or `APIResponse`.
`page.url` is a plain `str` — passing it raises `ValueError`.

```python
# ❌ BAD
expect(self.page.url).to_contain("/collections/")

# ✅ GOOD — regex assertion on the page object
import re
await expect(self.page).to_have_url(re.compile(r".*/collections/"))

# ✅ ALSO GOOD — plain string assert
assert "/collections/" in self.page.url
```

---

## RULE 5 — Never use comma-separated locators (strict mode violation)

Shopify renders filter UI twice (desktop + mobile). A comma-separated selector
almost always matches 4+ elements and Playwright raises a strict mode error.

```python
# ❌ BAD — matches desktop Price + mobile drawer + mobile Availability + mobile Price
page.locator('[data-index="2"] summary, details:has-text("Price") summary')

# ✅ GOOD — scope to desktop sidebar only
page.get_by_role("complementary", name="Filter:").get_by_role("button", name="Price")
```

---

## RULE 6 — Use correct wait after search, not price-filter URL

After submitting a text search (Enter in the search bar) wait for the search
results URL, not a filter URL.

```python
# ❌ BAD — price filter regex never matches a plain search navigation
await page.wait_for_url(re.compile(r".*filter\.v\.price\.lte=\d+"), timeout=10_000)

# ✅ GOOD — search results URL
await page.wait_for_url(re.compile(r".*/search\?q="), timeout=10_000)
```

---

## RULE 7 — conftest must not use pytest-playwright plugin implicitly

Define `browser`, `context`, and `page` fixtures explicitly using `async_playwright()`.
Do not rely on `pytest-playwright` auto-fixtures unless it is confirmed installed.

```python
# ✅ Required conftest pattern
@pytest.fixture(scope="session")
async def browser():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        yield browser
        await browser.close()

@pytest.fixture(scope="function")
async def context(browser):
    context = await browser.new_context(viewport={"width": 1280, "height": 720})
    yield context
    await context.close()

@pytest.fixture(scope="function")
async def page(context):
    page = await context.new_page()
    yield page
    await page.close()
```
