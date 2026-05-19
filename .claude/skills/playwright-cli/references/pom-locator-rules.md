# POM Locator Rules — Avoiding Common Mistakes

This reference documents rules that **must** be followed when writing Python Playwright
Page Object Model (POM) code.

---

## Rule 1 — Never use `locator()` with an ARIA role name as if it were an HTML tag

### The problem

Playwright's `locator(selector)` accepts a **CSS selector**. CSS selectors match
**HTML element tag names** (`div`, `button`, `h2`, …), not ARIA role names.

The following AX-tree roles are **NOT** HTML tags. Using them as CSS selectors always
matches zero elements:

| AX role (from snapshot) | Wrong CSS selector | Correct Playwright locator |
|---|---|---|
| `status` | `page.locator("status")` | `page.get_by_role("status")` |
| `list` | `page.locator("list")` | `page.get_by_role("list")` |
| `listitem` | `page.locator("listitem")` | `page.get_by_role("listitem")` |
| `banner` | `page.locator("banner")` | `page.get_by_role("banner")` |
| `main` | `page.locator("main")` | `page.get_by_role("main")` or `page.locator("main")` ✓ |
| `navigation` | `page.locator("navigation")` | `page.get_by_role("navigation")` |
| `complementary` | `page.locator("complementary")` | `page.get_by_role("complementary")` |
| `group` | `page.locator("group")` | `page.get_by_role("group")` |
| `region` | `page.locator("region")` | `page.get_by_role("region")` |

> **Exception:** `main`, `header`, `footer`, `nav`, `aside`, `section` are both
> valid HTML5 semantic tags **and** have implicit roles, so `locator("main")` works.
> All other role names above have **no corresponding HTML tag**.

### Detection in snapshots

When the playwright-cli snapshot shows an entry like:

```yaml
- status [ref=e145]:
    - heading "154 of 334 products" [level=2] [ref=e917]
- list [ref=e919]:
    - listitem [ref=e920]:
```

The indented word before `[ref=...]` is the **ARIA role**, not an HTML tag. Always
translate these to `get_by_role(...)`.

### Rule in one line

> If the value came from a snapshot (`- <word> [ref=eN]:`), use
> `get_by_role("<word>")`, not `locator("<word>")`.

---

## Rule 3 — ARIA role vs `get_by_role` name matching

`get_by_role(role, name=...)` matches the **accessible name**, which is the
concatenation of visible text + aria-label + aria-labelledby of the element.

Example from snapshot:

```yaml
- button "Rs. 0.00 - Rs. 3,000.00 Remove filter" [ref=e908]:
    - text: Rs. 0.00 - Rs. 3,000.00
    - generic [ref=e910]: Remove filter
```

The accessible name is **`"Rs. 0.00 - Rs. 3,000.00 Remove filter"`** (concatenated).
You can match it with partial text:

```python
page.get_by_role("button", name="Remove filter")     # partial match — works
page.get_by_role("button", name="Rs. 0.00")          # partial match — works
page.get_by_role("button", name="Remove filter", exact=True)  # exact — would fail
```

---

## Rule 5 — Count heading text pattern with regex, not `page.locator("h2").first`

`page.locator("h2").first` returns the **first `<h2>` in the DOM** — usually the
page title ("Designer Sarees for Women"), not the product count. Always anchor by
text content:

```python
import re

# Matches "154 of 334 products", "28 of 152 products", etc.
self.products_count_heading = (
    page.get_by_role("main")
    .get_by_role("heading", level=2)
    .filter(has_text=re.compile(r"\d+\s+of\s+\d+\s+products", re.I))
)
```
---

## Workflow: Reading a snapshot to write locators

Given this snapshot fragment:

```yaml
- complementary "Filter:" [ref=e125]:
    - group [ref=e131]:
        - generic "Availability (0 selected)" [ref=e897]
    - group [ref=e135]:
        - generic "Price" [ref=e900]
        - textbox "From" [ref=e893]
        - textbox "To" [ref=e896]
    - button "Rs. 0.00 - Rs. 3,000.00 Remove filter" [ref=e908]
- status [ref=e145]:
    - heading "154 of 334 products" [level=2] [ref=e917]
- list [ref=e919]:
    - listitem [ref=e920]:
```

Translate each node correctly:

```python
sidebar        = page.get_by_role("complementary", name="Filter:")
price_group    = sidebar.get_by_role("group").nth(1)           # second group
price_to       = sidebar.get_by_role("textbox", name="To")
price_from     = sidebar.get_by_role("textbox", name="From")
filter_chip    = sidebar.get_by_role("button", name="Remove filter")
count_heading  = page.get_by_role("status").get_by_role("heading", level=2)
product_list   = page.get_by_role("main").get_by_role("list").first
product_items  = product_list.get_by_role("listitem")
```
