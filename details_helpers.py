# details_helpers.py
"""Shared steps for the tests of the E&S Details card sections (Contracting, Hospitality,
LRO, Auto Exposure, Loss History, Prior Terms). Tables are filled generically: each cell is
inspected and filled according to what it is (number, text, dropdown, date, click-to-edit)."""
import os
import re
import time

import helpers
from selenium.common.exceptions import ElementClickInterceptedException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from helpers import (
    DIALOG,
    open_account_es,
    open_details_section,
    table_more_action,
    table_row_count,
)

YEARS_FORM = "widget-form-es-risk-analysis-years-fm"
BULK_ROWS = 2
SKIP_HEADERS = {"", "SELECT ALL ROWS"}


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
def login_and_open(driver, wait, section):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"
    open_account_es(driver, wait, name)
    open_details_section(driver, wait, section)


def reopen_section(driver, wait, section):
    """Reload the page and reopen a section, to check that edits were really saved."""
    driver.refresh()
    sidebar = (By.XPATH, "//*[@data-testid='athena-accordion-sidebar']")
    try:
        wait.until(lambda d: d.find_elements(*sidebar) or "auth." in d.current_url)
    except TimeoutException:
        pass
    if "auth." in driver.current_url or not driver.find_elements(*sidebar):
        # The reload dropped the session: sign in again and come back to the account
        login_and_open(driver, wait, section)
        return
    open_details_section(driver, wait, section)


# ---------------------------------------------------------------------------
# Small building blocks
# ---------------------------------------------------------------------------
def safe_click(driver, el):
    """Click an element in a wide table. The table scrolls sideways and its frozen left
    columns (checkbox / Row actions) can cover a field, so scroll the field to the centre
    first and fall back to a script click if something is still in the way."""
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center', inline:'center'})", el)
    time.sleep(0.2)
    try:
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].focus(); arguments[0].click();", el)


def digits(text):
    return re.sub(r"\D", "", text or "")


DIALOG_XPATH = "//*[@data-testid='athena-modal']"


def pick_nth_option(driver, wait, combobox, n=1):
    """Open a combobox and pick its Nth option (falls back to the last one if fewer)."""
    safe_click(driver, combobox)
    options = (By.XPATH, "//*[@role='option']")
    try:
        wait.until(EC.presence_of_element_located(options))
    except TimeoutException:
        combobox.send_keys(Keys.ARROW_DOWN)
        wait.until(EC.presence_of_element_located(options))
    time.sleep(0.5)
    count = len(driver.find_elements(*options))
    helpers.click(wait, (By.XPATH, f"(//*[@role='option'])[{min(n, count)}]"))
    time.sleep(0.3)


def fill_dialog_generic(driver, wait):
    """Fill every empty field of the open dialog by what it is (text, combobox, select,
    date). Used when a table's Add opens a form instead of adding a row directly."""
    fields = (f"{DIALOG_XPATH}//input[not(@type='checkbox') and not(@type='hidden')]"
              "[not(ancestor::*[@data-testid='hidden-select-container'])] | "
              f"{DIALOG_XPATH}//textarea")
    # The dialog frame appears before its form has rendered: wait for the fields
    wait.until(lambda d: d.find_elements(By.XPATH, fields) or
               d.find_elements(By.XPATH, f"{DIALOG_XPATH}//button[@aria-haspopup='listbox']"))
    time.sleep(0.5)

    # Tick checkboxes first: they can reveal more fields (e.g. Include Address)
    for box in driver.find_elements(By.XPATH, f"{DIALOG_XPATH}//input[@type='checkbox']"):
        if not box.is_selected():
            driver.execute_script("arguments[0].click()", box)
            time.sleep(0.5)
    print("Add dialog:", driver.find_element(By.CSS_SELECTOR, DIALOG).text.replace("\n", " | "))
    for i in range(1, len(driver.find_elements(By.XPATH, fields)) + 1):
        els = driver.find_elements(By.XPATH, f"({fields})[{i}]")
        if not els or not els[0].is_displayed():
            continue
        el = els[0]
        if not el.is_enabled() or el.get_attribute("readonly") or (el.get_attribute("value") or "").strip():
            continue
        label = el.get_attribute("aria-label") or el.get_attribute("name") or "Field"
        if el.get_attribute("role") == "combobox":
            pick_first_option(driver, wait, el)
        else:
            is_number = (el.get_attribute("inputmode") == "numeric"
                         or "number" in (el.get_attribute("aria-roledescription") or "").lower())
            if is_number:  # number fields drop letters, so type digits (a plausible year for Year)
                value = "2024" if "year" in label.lower() else str(100 + i * 10)
            else:
                value = default_value(label, el.get_attribute("aria-label"), i)
            set_text(driver, wait, (By.XPATH, f"({fields})[{i}]"), value)
    # React Aria selects (buttons that open a list)
    SEL = f"{DIALOG_XPATH}//button[@aria-haspopup='listbox'][not(@aria-label='Show suggestions')]"
    n_sel = len(driver.find_elements(By.XPATH, SEL))
    for i in range(1, n_sel + 1):
        btn = driver.find_element(By.XPATH, f"({SEL})[{i}]")
        if "select an item" in btn.text.lower() or not btn.text.strip():
            safe_click(driver, btn)
            helpers.click(wait, (By.XPATH, "(//*[@role='option'])[1]"))
            time.sleep(0.3)
    # Date fields
    for seg in driver.find_elements(
            By.XPATH, f"{DIALOG_XPATH}//*[@role='spinbutton'][starts-with(@aria-label,'month')]"):
        if (seg.get_attribute("aria-valuetext") or "").lower() == "empty" or "mm" in seg.text.lower():
            safe_click(driver, seg)
            seg.send_keys("01152024")
            seg.send_keys(Keys.TAB)


def tick_checkboxes(driver, testid):
    """Tick every checkbox that is a data field (not the row-select checkboxes)."""
    boxes = driver.find_elements(
        By.XPATH,
        f"//*[@data-testid='{testid}']//input[@type='checkbox']"
        "[not(starts-with(@name,'action-cell')) and not(starts-with(@name,'select-all'))]")
    ticked = 0
    for box in boxes:
        if not box.is_selected():
            driver.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'})", box)
            driver.execute_script("arguments[0].click()", box)
            time.sleep(0.3)
            ticked += 1
    if boxes:
        print(f"{testid}: ticked {ticked} of {len(boxes)} checkboxes")


def fill_form_fields(driver, wait, form_testid):
    """Fill every editable, empty field of a form widget. Locked / calculated fields are skipped."""
    base = f"//*[@data-testid='{form_testid}']"
    fields = (f"{base}//input[not(@type='checkbox') and not(@type='hidden')]"
              "[not(ancestor::*[@data-testid='hidden-select-container'])] | "
              f"{base}//textarea")
    filled = []
    for i in range(1, len(driver.find_elements(By.XPATH, fields)) + 1):
        els = driver.find_elements(By.XPATH, f"({fields})[{i}]")
        if not els:
            continue
        el = els[0]
        name = el.get_attribute("name") or el.get_attribute("aria-label") or f"field{i}"
        if not el.is_displayed() or not el.is_enabled() or el.get_attribute("readonly"):
            print(f"{form_testid}: {name} is locked, skipping")
            continue
        if (el.get_attribute("value") or "").strip():
            continue
        if el.get_attribute("role") == "combobox":
            pick_first_option(driver, wait, el)
        else:
            set_text(driver, wait, (By.XPATH, f"({fields})[{i}]"),
                     default_value(name, el.get_attribute("aria-label"), i))
        filled.append(name)
    print(f"{form_testid}: filled {filled}")
    return filled


def submit_form(driver, wait, form_testid):
    """Click a form widget's Submit button and fail if an error toast appears."""
    btn = (By.XPATH, f"//*[@data-testid='{form_testid}']//button[@type='submit']")
    el = wait.until(EC.presence_of_element_located(btn))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    helpers.wait_toasts_gone(driver)
    wait.until(EC.element_to_be_clickable(btn)).click()
    end = time.time() + 20
    seen = []
    while time.time() < end:
        for text in helpers.toast_texts(driver):
            if text not in seen:
                seen.append(text)
            if any(w in text.lower() for w in helpers.ERROR_WORDS):
                raise AssertionError(f"{form_testid}: error toast after Submit: {text}")
            if "success" in text.lower():
                print(f"{form_testid}: saved ({text})")
                return text
        time.sleep(0.25)
    print(f"{form_testid}: submitted, no success toast seen (toasts: {seen})")


def rows_xpath(testid):
    """Data rows of a table. Normally a row is one with an action-cell checkbox; tables with
    no checkbox column (e.g. Contacts) use their body rows instead."""
    t = f"//*[@data-testid='{testid}']"
    return (f"{t}//div[@role='row'][.//input[starts-with(@name,'action-cell')] or "
            f"(not(.//*[@role='columnheader']) and .//*[@role='cell'] and "
            f"not(ancestor::*[@data-testid='{testid}']//input[starts-with(@name,'select-all')]))]")


def count_rows(driver, testid):
    return len(driver.find_elements(By.XPATH, rows_xpath(testid)))


def settled_row_count(driver, wait, testid, quiet=1.5):
    """Row count once it has stopped changing, so rows still loading aren't miscounted."""
    last, since = None, time.time()

    def stable(d):
        nonlocal last, since
        n = count_rows(d, testid)
        if n != last:
            last, since = n, time.time()
            return False
        return time.time() - since >= quiet

    wait.until(stable)
    return last


def set_text(driver, wait, locator, text):
    """Type into an input and press Tab so the field commits its value."""
    el = wait.until(EC.presence_of_element_located(locator))
    safe_click(driver, el)
    el.send_keys(helpers.SELECT_ALL, "a")
    el.send_keys(Keys.DELETE)
    el.send_keys(text)
    el.send_keys(Keys.TAB)
    time.sleep(0.5)


def pick_first_option(driver, wait, combobox):
    safe_click(driver, combobox)
    options = (By.XPATH, "//*[@role='option']")
    try:
        wait.until(EC.presence_of_element_located(options))
    except TimeoutException:
        combobox.send_keys(Keys.ARROW_DOWN)  # some comboboxes only open on arrow
        wait.until(EC.presence_of_element_located(options))
    helpers.click_option(driver, wait, "(//*[@role='option'])[1]")
    time.sleep(0.3)


def pick_select(driver, wait, form_testid, option_text):
    """Choose an option in a React Aria select (a button that opens a listbox)."""
    btn = (By.XPATH, f"//*[@data-testid='{form_testid}']//button[@aria-haspopup='listbox']")
    el = wait.until(EC.element_to_be_clickable(btn))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    el.click()
    option = (By.XPATH, f"//*[@role='option'][normalize-space()='{option_text}']")
    wait.until(EC.presence_of_element_located(option))
    time.sleep(0.5)
    wait.until(EC.element_to_be_clickable(option)).click()
    wait.until(lambda d: option_text in d.find_element(*btn).text,
               f"Select did not end up as '{option_text}'")


def fill_date_spinbuttons(driver, wait, month_locator, year_locator, mmddyyyy):
    """Date fields are spinbuttons: type mmddyyyy into the first; focus auto-advances."""
    seg = wait.until(EC.element_to_be_clickable(month_locator))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", seg)
    seg.click()
    seg.send_keys(mmddyyyy)
    seg.send_keys(Keys.TAB)
    wait.until(lambda d: d.find_element(*year_locator).text.strip() == mmddyyyy[4:],
               "Date year did not take the typed value")


def fill_years_form(driver, wait, years="12", established="01152010"):
    """Years In Business + Company Established Date (shared by several sections)."""
    field = (By.CSS_SELECTOR, f"[data-testid='{YEARS_FORM}'] input[name='years_in_business']")
    set_text(driver, wait, field, years)
    assert digits(driver.find_element(*field).get_attribute("value")) == years
    base = f"[data-testid='{YEARS_FORM}'] [role='spinbutton']"
    fill_date_spinbuttons(
        driver, wait,
        (By.CSS_SELECTOR, f"{base}[aria-label='month, Company Established Date']"),
        (By.CSS_SELECTOR, f"{base}[aria-label='year, Company Established Date']"),
        established)
    print(f"Years in business {years}, established {established}")


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
def table_row(testid, index):
    """XPath of the Nth (1-based) data row of a table."""
    return f"({rows_xpath(testid)})[{index}]"


def data_columns(driver, testid):
    """[(position, header)] for the table's data columns. Position is the 1-based index of
    the header among all column headers, which matches the cell's position in a row."""
    headers = driver.execute_script(
        "return Array.from(document.querySelectorAll("
        f"\"[data-testid='{testid}'] [role=columnheader]\")).map(h => h.innerText.trim());")
    return [(i + 1, h) for i, h in enumerate(headers) if h.upper() not in SKIP_HEADERS]


def default_value(header, aria, pos):
    if aria == "numberCell":
        return str(100 + pos * 10)
    h = header.lower()
    if "zip" in h:
        return "32174"
    if "email" in h:
        return "selenium.test@example.com"
    if "phone" in h:
        return "5035551234"
    return f"Test {header}"


def fill_cell(driver, wait, testid, row, pos, header):
    """Fill one cell if it is editable and empty. Returns True if it filled something."""
    cell_xp = f"({table_row(testid, row)}/*[@role='cell'])[{pos}]"
    cell = driver.find_element(By.XPATH, cell_xp)
    driver.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'})", cell)

    inputs = cell.find_elements(By.XPATH, ".//input[not(@type='checkbox')]")
    spins = cell.find_elements(By.XPATH, ".//*[@role='spinbutton']")

    if spins:  # date cell
        if not any("mm" in s.text for s in spins):
            return False
        safe_click(driver, spins[0])
        spins[0].send_keys("01152024")
        spins[0].send_keys(Keys.TAB)
        time.sleep(0.5)
        return True

    if inputs:
        inp = inputs[0]
        if not inp.is_enabled() or inp.get_attribute("readonly"):
            return False  # calculated / locked field
        if (inp.get_attribute("value") or "").strip():
            return False  # already has a value (e.g. the Year labels)
        if inp.get_attribute("role") == "combobox":
            pick_first_option(driver, wait, inp)
        else:
            aria = inp.get_attribute("aria-label")
            set_text(driver, wait,
                     (By.XPATH, f"({cell_xp}//input[not(@type='checkbox')])[1]"),
                     default_value(header, aria, pos))
        return True

    # Click-to-edit cell: a text span that turns into an editor when clicked
    button = cell.find_elements(By.XPATH, ".//*[@role='button']")
    if not button or cell.text.strip() or not button[0].is_displayed():
        return False  # calculated cell: nothing to click
    safe_click(driver, button[0])
    time.sleep(0.6)
    if driver.find_elements(By.XPATH, "//*[@role='option']"):
        helpers.click(wait, (By.XPATH, "(//*[@role='option'])[1]"))
        time.sleep(0.3)
        return True
    editors = driver.find_elements(By.XPATH, f"{cell_xp}//input | {cell_xp}//textarea")
    if editors:
        editors[0].send_keys(default_value(header, None, pos), Keys.TAB)
        time.sleep(0.5)
        return True
    raise AssertionError(
        f"Don't know how to edit cell '{header}' (row {row}): "
        f"{cell.get_attribute('outerHTML')[:400]}")


FIND_EMPTY_JS = """
const [testid, positions] = arguments;
const root = document.querySelector(`[data-testid='${testid}']`);
const hasSelect = !!root.querySelector("input[name^='select-all']");
const rows = Array.from(root.querySelectorAll('[role=row]')).filter(r =>
  r.querySelector("input[name^='action-cell']") ||
  (!hasSelect && !r.querySelector('[role=columnheader]') && r.querySelector('[role=cell]')));
for (let i = 0; i < rows.length; i++) {
  const cells = Array.from(rows[i].querySelectorAll(':scope > [role=cell]'));
  for (const pos of positions) {
    const cell = cells[pos - 1];
    if (!cell) continue;
    const spins = cell.querySelectorAll('[role=spinbutton]');
    const inputs = cell.querySelectorAll('input:not([type=checkbox])');
    if (spins.length) {
      if (Array.from(spins).some(s => s.innerText.includes('mm'))) return [i + 1, pos];
    } else if (inputs.length) {
      const inp = inputs[0];
      if (!inp.disabled && !inp.readOnly && !inp.value.trim()) return [i + 1, pos];
    } else {
      const btn = cell.querySelector('[role=button]');
      // An empty, zero-size span is a calculated cell (nothing to click), not an editor
      if (btn && !cell.innerText.trim() && btn.getBoundingClientRect().height > 0) {
        return [i + 1, pos];
      }
    }
  }
}
return null;
"""


def fill_all_rows(driver, wait, testid):
    """Fill every editable, empty cell. The table can re-sort its rows after a cell is
    filled (e.g. when Year (Num) is set), so look for the next empty cell after every fill
    instead of walking rows by position. Returns how many cells were filled."""
    columns = data_columns(driver, testid)
    headers = dict(columns)
    positions = [pos for pos, _ in columns]
    filled, attempts = 0, {}
    limit = (count_rows(driver, testid) + 1) * len(positions) * 3
    while filled < limit:
        found = driver.execute_script(FIND_EMPTY_JS, testid, positions)
        if not found:
            break
        row, pos = found
        attempts[(row, pos)] = attempts.get((row, pos), 0) + 1
        if attempts[(row, pos)] > 3:
            raise AssertionError(
                f"{testid}: could not fill '{headers[pos]}' in row {row} (it stays empty)")
        if fill_cell(driver, wait, testid, row, pos, headers[pos]):
            filled += 1
    print(f"{testid}: filled {filled} cells across {count_rows(driver, testid)} rows")
    return filled


def edit_first_number(driver, wait, testid, value="777"):
    """Edit an existing number cell in the first row and check the new value shows."""
    locator = (By.XPATH, f"({table_row(testid, 1)}//input[@aria-label='numberCell'])[1]")
    els = driver.find_elements(*locator)
    if not els or not els[0].is_enabled() or els[0].get_attribute("readonly"):
        print(f"{testid}: no editable number cell to edit, skipping")
        return
    set_text(driver, wait, locator, value)
    wait.until(lambda d: digits(d.find_element(*locator).get_attribute("value")) == value,
               f"Edited cell did not keep '{value}'")
    print(f"{testid}: edited first number cell to {value}")


def add_row(driver, wait, testid, label="Add", button=False):
    """Add a row. `button=True` for tables whose Add is a toolbar button, not in the menu.
    If Add opens a form dialog instead of adding a row directly, fill it and submit."""
    before = settled_row_count(driver, wait, testid)
    if button:
        add = (By.XPATH, f"//*[@data-testid='{testid}']//button[normalize-space()='{label}']")
        safe_click(driver, wait.until(EC.presence_of_element_located(add)))
    else:
        table_more_action(driver, wait, testid, label)

    def outcome(d):
        if count_rows(d, testid) == before + 1:
            return "row"
        if d.find_elements(By.CSS_SELECTOR, DIALOG):
            return "dialog"
        return False

    try:
        kind = wait.until(outcome)
    except TimeoutException:
        raise AssertionError(
            f"{testid}: nothing happened after '{label}' (still {count_rows(driver, testid)} rows)")
    if kind == "dialog":
        fill_dialog_generic(driver, wait)
        # An open combobox list (e.g. a prefilled Type) can cover Submit: click the title to close it
        try:
            driver.execute_script(
                "const h=document.querySelector(arguments[0]+' h1, '+arguments[0]+' h2, '+arguments[0]+' h3');"
                "if(h) h.click();", DIALOG)
        except Exception:
            pass
        time.sleep(0.5)
        sub = wait.until(EC.presence_of_element_located(
            (By.XPATH, f"{DIALOG_XPATH}//button[@type='submit']")))
        driver.execute_script("arguments[0].click()", sub)
        try:
            wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
            wait.until(lambda d: count_rows(d, testid) == before + 1)
        except TimeoutException:
            raise AssertionError(
                f"{testid}: row count did not increase after submitting the '{label}' form "
                f"(was {before}, now {count_rows(driver, testid)})")
    print(f"{testid}: {label} -> {before} to {before + 1} rows")


def bulk_add_rows(driver, wait, testid, count=BULK_ROWS):
    before = settled_row_count(driver, wait, testid)
    table_more_action(driver, wait, testid, "Bulk Add")
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
    set_text(driver, wait, (By.CSS_SELECTOR, f"{DIALOG} input[aria-label='Number of Rows']"), str(count))
    helpers.click(wait, (By.XPATH, f"//*[@data-testid='athena-modal']//button[@type='submit']"))
    try:
        wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
        WebDriverWait(driver, 90).until(lambda d: count_rows(d, testid) == before + count)
    except TimeoutException:
        raise AssertionError(
            f"{testid}: Bulk Add of {count} did not give {before + count} rows "
            f"(now {count_rows(driver, testid)})")
    print(f"{testid}: Bulk Add {count} -> {before} to {before + count} rows")


def delete_last_row(driver, wait, testid):
    before = settled_row_count(driver, wait, testid)
    row = table_row(testid, before)
    buttons = driver.find_elements(By.XPATH, f"{row}//button[@aria-label='Row actions']")
    if not buttons:
        print(f"{testid}: rows have no Row actions menu, skipping Delete")
        return
    btn = buttons[0]
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", btn)
    time.sleep(0.3)
    driver.execute_script("arguments[0].click()", btn)
    helpers.click(wait, (By.XPATH, "//*[@role='menuitem'][.//span[normalize-space()='Delete']]"))
    # "Are you sure you want to delete these rows?" -> "Yes, I'm sure"
    confirm = (By.XPATH,
               "//*[@data-testid='athena-confirmation-modal']//button[contains(normalize-space(), 'sure')]")
    # Some tables (e.g. Contacts) delete immediately with no confirmation
    try:
        WebDriverWait(driver, 6).until(EC.element_to_be_clickable(confirm)).click()
        wait.until(EC.invisibility_of_element_located(
            (By.CSS_SELECTOR, "[data-testid='athena-confirmation-modal']")))
    except TimeoutException:
        print(f"{testid}: no delete confirmation appeared")
    try:
        wait.until(lambda d: count_rows(d, testid) == before - 1)
    except TimeoutException:
        raise AssertionError(
            f"{testid}: row count did not drop after Delete (was {before}, now "
            f"{count_rows(driver, testid)})")
    print(f"{testid}: Delete -> {before} to {before - 1} rows")


def exercise_table(driver, wait, testid, add_label="Add", delete=True, bulk=True,
                   add_button=False):
    """Fill every row, edit a cell, Add a row, Bulk Add rows, fill them all, then delete one.
    `bulk=False` for tables with no Bulk Add; `add_button=True` when Add is a toolbar button.
    Returns the final row count."""
    fill_all_rows(driver, wait, testid)
    edit_first_number(driver, wait, testid)
    add_row(driver, wait, testid, add_label, button=add_button)
    fill_all_rows(driver, wait, testid)
    if bulk:
        bulk_add_rows(driver, wait, testid)
        fill_all_rows(driver, wait, testid)
    tick_checkboxes(driver, testid)
    # Never delete the only row: leave the section with data in it
    if delete and settled_row_count(driver, wait, testid) > 1:
        delete_last_row(driver, wait, testid)
    return settled_row_count(driver, wait, testid)


def assert_counts_saved(driver, wait, section, expected):
    """Reload the page and check each table still has the rows we left it with."""
    reopen_section(driver, wait, section)
    for testid, count in expected.items():
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"[data-testid='{testid}']")))
        now = settled_row_count(driver, wait, testid)
        assert now == count, f"{testid}: {count} rows before reload, {now} after (not saved?)"
    print("Row counts survived a reload:", expected)
