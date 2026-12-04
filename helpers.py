import os
import sys
import time

from selenium.common.exceptions import (NoSuchElementException, StaleElementReferenceException,
                                        TimeoutException)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL = "https://ascotus-dev.federato.ai/uw-portal/home"
ACCOUNTS_URL = "https://ascotus-dev.federato.ai/uw-portal/accounts"
DIALOG = "[data-testid='athena-modal']"
SELECT_ALL = Keys.COMMAND if sys.platform == "darwin" else Keys.CONTROL

SKIP_PAUSE = 2  # seconds to linger on a page before skipping a step
ERROR_WORDS = ("missing", "error", "fail", "will not proceed", "unable", "invalid")
TOAST = (By.CSS_SELECTOR, "[role='status'][aria-live='polite']")


# ---------------------------------------------------------------------------
# Basic interactions
# ---------------------------------------------------------------------------
def click(wait, locator):
    wait.until(EC.element_to_be_clickable(locator)).click()


def click_option(driver, wait, xpath, tries=4):
    """Click a dropdown option reliably. Lists animate, re-render and go stale, so find the
    option fresh each time, click it with JS, and retry if the list is still open."""
    last = None
    for _ in range(tries):
        try:
            wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            time.sleep(0.4)
            driver.execute_script("arguments[0].click()", driver.find_element(By.XPATH, xpath))
            time.sleep(0.4)
            if not driver.find_elements(By.XPATH, "//*[@role='option']"):
                return
        except (StaleElementReferenceException, NoSuchElementException) as e:
            last = e
            time.sleep(0.5)
    if driver.find_elements(By.XPATH, "//*[@role='option']"):
        raise AssertionError(f"Option list stayed open after clicking {xpath} ({last})")


def type_into(wait, locator, text):
    el = wait.until(EC.visibility_of_element_located(locator))
    el.clear()
    el.send_keys(text)


def login(driver, wait):
    driver.get(BASE_URL)

    # BASE_URL itself contains "/uw-portal", so checking the URL right away can pass before
    # the redirect to the login page happens. Wait until we are either on the login form or
    # have stayed on the portal (not the auth domain) for a few seconds.
    def settled(d):
        if d.find_elements(By.ID, "username"):
            return "login"
        on_portal = "/uw-portal" in d.current_url and "auth." not in d.current_url
        if not on_portal:
            settled.since = None
            return False
        settled.since = settled.since or time.time()
        return "portal" if time.time() - settled.since >= 3 else False
    settled.since = None

    state = WebDriverWait(driver, 30, poll_frequency=0.5).until(settled)
    if state == "portal":
        return  # already authenticated

    print("user len:", len(os.environ.get("FEDERATO_USER", "")))
    print("pass len:", len(os.environ.get("FEDERATO_PASS", "")))

    type_into(wait, (By.ID, "username"), os.environ["FEDERATO_USER"])
    type_into(wait, (By.ID, "password"), os.environ["FEDERATO_PASS"])
    click(wait, (By.CSS_SELECTOR, "form[data-form-primary='true'] button[type='submit']"))

    wait.until(lambda d: "/uw-portal" in d.current_url and "auth." not in d.current_url)


def wait_for_row(driver, locator, total=240, step=30):
    """Wait for an element that appears after background processing (e.g. policies created
    by a workflow). Reloads the page every `step` seconds, up to `total` seconds."""
    end = time.time() + total
    while True:
        try:
            return WebDriverWait(driver, step).until(EC.presence_of_element_located(locator))
        except TimeoutException:
            if time.time() >= end:
                raise
            driver.refresh()
            time.sleep(3)


# ---------------------------------------------------------------------------
# Modal form helpers
# ---------------------------------------------------------------------------
def fill(wait, name, text):
    type_into(wait, (By.CSS_SELECTOR, f"{DIALOG} input[name='{name}']"), text)


def pick_combobox(wait, name, search_text=None, option_text=None, pick_first=False):
    inp = wait.until(EC.element_to_be_clickable(
        (By.CSS_SELECTOR, f"{DIALOG} input[name='{name}']")))
    inp.click()

    if search_text:
        for ch in search_text:          # type like a person, not instantly
            inp.send_keys(ch)
            time.sleep(0.08)
    else:
        # open the list via the chevron button in the same wrapper
        inp.find_element(
            By.XPATH, "following-sibling::div//button[@aria-label='Show suggestions']"
        ).click()

    options = (By.XPATH, "//*[@role='option']")
    wait.until(EC.presence_of_element_located(options))   # wait for data to load
    time.sleep(0.5)                                       # let the list settle after filtering

    if pick_first:
        click_option(wait._driver, wait, "(//*[@role='option'])[1]")
    else:
        want = option_text or search_text
        click_option(wait._driver, wait,
                     f"//*[@role='option'][contains(normalize-space(.), '{want}')]")


def fill_date(wait, label, mmddyyyy):
    seg = wait.until(EC.element_to_be_clickable(
        (By.CSS_SELECTOR, f"{DIALOG} [role='spinbutton'][aria-label='month, {label}']")))
    seg.click()
    seg.send_keys(mmddyyyy)  # e.g. "12012026", focus auto-advances month -> day -> year


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------
def find_account_link(driver, wait, account_name, attempts=4):
    driver.get(ACCOUNTS_URL)

    search = wait.until(EC.visibility_of_element_located(
        (By.CSS_SELECTOR, "input[aria-label='Search'][placeholder='Search']")))

    # The row's navigation is an invisible overlay <a>; find the row by exact name
    row_link = (By.XPATH,
                f"//div[@role='row'][.//span[normalize-space()='{account_name}']]"
                "//a[contains(@class,'athena-table-primary-action')]")

    for _ in range(attempts):
        search.send_keys(SELECT_ALL, "a")
        search.send_keys(account_name)
        try:
            return WebDriverWait(driver, 8).until(
                EC.presence_of_element_located(row_link))
        except TimeoutException:
            time.sleep(3)  # new records can take a moment to appear in search

    raise AssertionError(f"Account '{account_name}' never appeared in the accounts table")


def assert_account_details(driver, wait, account_name):
    wait.until(EC.url_matches(r"/uw-portal/accounts/\d+"))

    # Saved account name matches what we created
    name_input = wait.until(EC.visibility_of_element_located(
        (By.CSS_SELECTOR, "input[name='account_name']")))
    assert name_input.get_attribute("value") == account_name

    # E&S line-of-business tab exists
    wait.until(EC.visibility_of_element_located(
        (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]")))

    # Policies table has an E&S group; expand it
    group_row = wait_for_row(driver, (By.XPATH,
         "//*[@data-testid='widget-table-all-accounts-general-all-policies-tb']"
         "//div[@role='row'][.//span[normalize-space()='E&S']]"))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", group_row)
    group_row.find_element(
        By.XPATH, ".//button[.//span[normalize-space()='Expand group']]").click()


# ---------------------------------------------------------------------------
# Toasts
# ---------------------------------------------------------------------------
def toast_texts(driver):
    return [t.text.strip() for t in driver.find_elements(*TOAST) if t.text.strip()]


def wait_toasts_gone(driver, timeout=15):
    """Wait for leftover toasts from earlier actions to disappear, so an old
    toast can't be mistaken for the result of the next action."""
    WebDriverWait(driver, timeout).until(lambda d: not toast_texts(d))


def wait_for_success_toast(driver, timeout=180):
    """Wait for a toast containing "success" (react-hot-toast, role='status').
    Other toasts (e.g. a loading/in-progress one) are ignored while we keep waiting.
    Fails immediately if an error toast shows up. Returns the success toast's text."""
    end = time.time() + timeout
    seen = []
    while time.time() < end:
        for text in toast_texts(driver):
            if text not in seen:
                seen.append(text)
            if any(w in text.lower() for w in ERROR_WORDS):
                raise AssertionError(f"Error toast shown: {text}")
            if "success" in text.lower():
                return text
        time.sleep(0.25)
    raise AssertionError(f"No success toast within {timeout}s. Toasts seen: {seen}")

def table_xpath(testid):
    return f"//*[@data-testid='{testid}']"


def table_row_count(driver, testid):
    """Number of data rows (header excluded): each data row has an action-cell checkbox."""
    return len(driver.find_elements(
        By.XPATH, f"{table_xpath(testid)}//input[@type='checkbox'][starts-with(@name,'action-cell')]"))


def table_more_action(driver, wait, testid, label):
    """Open the table's 'More actions' (vertical ellipsis) menu and choose an item."""
    btn = (By.XPATH, f"{table_xpath(testid)}//button[@aria-label='More actions']")
    el = wait.until(EC.presence_of_element_located(btn))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    wait.until(EC.element_to_be_clickable(btn)).click()
    item = (By.XPATH, f"//*[@role='menuitem'][.//span[normalize-space()='{label}']]")
    wait.until(EC.visibility_of_element_located(item))
    time.sleep(0.3)  # let the menu finish opening
    wait.until(EC.element_to_be_clickable(item)).click()


# ---------------------------------------------------------------------------
# Account -> E&S -> Details card navigation
# ---------------------------------------------------------------------------
def open_account_es(driver, wait, account_name):
    """Open the account and switch to its E&S line-of-business tab."""
    link = find_account_link(driver, wait, account_name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, account_name)
    wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))).click()
    wait.until(EC.url_contains("/lines/"))


def open_details_section(driver, wait, section):
    """Scroll to the Details card at the bottom of the E&S tab and click a section
    (Coverage, Products, Contracting, ...). They are plain <button>s in the card's list.
    Sections inside a collapsed group (e.g. Insured Details) are shown by expanding it."""
    sidebar = "//*[@data-testid='athena-accordion-sidebar']"
    locator = (By.XPATH, f"{sidebar}//button[normalize-space()='{section}']")
    wait.until(EC.presence_of_element_located((By.XPATH, sidebar)))

    def visible():
        els = driver.find_elements(*locator)
        return els[0] if els and els[0].is_displayed() else None

    if not visible():
        # Expand every collapsed group header, then look again
        for header in driver.find_elements(
                By.XPATH, f"{sidebar}//button[@aria-expanded='false']"):
            driver.execute_script("arguments[0].scrollIntoView({block:'center'})", header)
            driver.execute_script("arguments[0].click()", header)
            time.sleep(0.4)
    el = wait.until(lambda d: visible())
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    wait.until(EC.element_to_be_clickable(locator)).click()
    time.sleep(1)  # let the section's widgets render
