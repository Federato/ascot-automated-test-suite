# test_05_test_es_products.py
import os
import time

import helpers
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC

from helpers import (
    DIALOG,
    assert_account_details,
    click,
    find_account_link,
    table_more_action,
    table_row_count,
)

YEARS_FORM = "widget-form-es-risk-analysis-years-fm"
EXPOSURE = "widget-table-es-risk-analysis-products-exposure-tb"
CLASS_CODES = "widget-table-es-risk-analysis-class-codes-tb"

YEARS_IN_BUSINESS = "12"
DOMESTIC_SALES = "1000000"
FOREIGN_SALES = "250000"
PREMOPS_EXPOSURE = "500000"
PRODUCTS_EXPOSURE = "400000"
ZIP = "32174"
ESTABLISHED = "01152010"  # mmddyyyy


def open_products(driver, wait, name):
    """Account -> E&S tab -> scroll to the Details card -> Products."""
    link = find_account_link(driver, wait, name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, name)

    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # "Products" is a plain <button> in the Details card's left-hand list.
    products = (By.XPATH,
        "//*[@data-testid='athena-accordion-sidebar']"
        "//button[normalize-space()='Products']")
    el = wait.until(EC.presence_of_element_located(products))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    click(wait, products)

    wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, f"[data-testid='{YEARS_FORM}']")))


def settled_row_count(driver, wait, testid, quiet=1.5):
    """Row count once it has stopped changing, so rows still loading aren't miscounted."""
    last, since = None, time.time()

    def stable(d):
        nonlocal last, since
        n = table_row_count(d, testid)
        if n != last:
            last, since = n, time.time()
            return False
        return time.time() - since >= quiet

    wait.until(stable)
    return last


def set_text(driver, wait, locator, text):
    """Type into an input and press Tab so the field commits its value."""
    el = wait.until(EC.element_to_be_clickable(locator))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    el.click()
    el.send_keys(helpers.SELECT_ALL, "a")
    el.send_keys(Keys.DELETE)
    el.send_keys(text)
    el.send_keys(Keys.TAB)
    time.sleep(0.5)


def table_row(testid, index):
    """Locator for the Nth (1-based) data row of a table."""
    return (f"(//*[@data-testid='{testid}']"
            "//div[@role='row'][.//input[starts-with(@name,'action-cell')]])"
            f"[{index}]")


def pick_first_option(driver, wait, combobox):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", combobox)
    combobox.click()
    options = (By.XPATH, "//*[@role='option']")
    try:
        wait.until(EC.presence_of_element_located(options))
    except TimeoutException:
        combobox.send_keys(Keys.ARROW_DOWN)  # some comboboxes only open on arrow
        wait.until(EC.presence_of_element_located(options))
    time.sleep(0.5)  # let the list settle
    click(wait, (By.XPATH, "(//*[@role='option'])[1]"))


def test_update_products(driver, wait):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    open_products(driver, wait, name)

    # --- Years in business ---
    years = (By.CSS_SELECTOR, f"[data-testid='{YEARS_FORM}'] input[name='years_in_business']")
    set_text(driver, wait, years, YEARS_IN_BUSINESS)
    assert driver.find_element(*years).get_attribute("value") == YEARS_IN_BUSINESS
    print("Years in business set to", YEARS_IN_BUSINESS)

    # --- Company Established Date (date field: type mmddyyyy, focus auto-advances) ---
    month = (By.CSS_SELECTOR,
             f"[data-testid='{YEARS_FORM}'] [role='spinbutton'][aria-label='month, Company Established Date']")
    seg = wait.until(EC.element_to_be_clickable(month))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", seg)
    seg.click()
    seg.send_keys(ESTABLISHED)
    seg.send_keys(Keys.TAB)
    year = driver.find_element(
        By.CSS_SELECTOR,
        f"[data-testid='{YEARS_FORM}'] [role='spinbutton'][aria-label='year, Company Established Date']")
    wait.until(lambda d: year.text.strip() == ESTABLISHED[4:],
               "Company Established Date year did not take the typed value")
    print("Company Established Date set to", ESTABLISHED)

    # --- Exposure: first row (Projected) Domestic / Foreign sales ---
    row = table_row(EXPOSURE, 1)
    numbers = f"{row}//input[@aria-label='numberCell']"
    set_text(driver, wait, (By.XPATH, f"({numbers})[1]"), DOMESTIC_SALES)
    set_text(driver, wait, (By.XPATH, f"({numbers})[2]"), FOREIGN_SALES)
    print("Exposure updated:",
          driver.find_element(By.XPATH, f"({numbers})[1]").get_attribute("value"),
          driver.find_element(By.XPATH, f"({numbers})[2]").get_attribute("value"))

    # --- Class codes: Add ---
    before = settled_row_count(driver, wait, CLASS_CODES)
    table_more_action(driver, wait, CLASS_CODES, "Add")
    try:
        wait.until(lambda d: table_row_count(d, CLASS_CODES) == before + 1)
    except TimeoutException:
        dialogs = driver.find_elements(By.CSS_SELECTOR, DIALOG)
        raise AssertionError(
            f"Class code row count did not increase after Add (was {before}, now "
            f"{table_row_count(driver, CLASS_CODES)}). "
            f"Dialog text: {dialogs[0].text if dialogs else 'none open'}")

    # Fill the new (last) row
    last = table_row(CLASS_CODES, before + 1)
    comboboxes = f"{last}//input[@aria-label='comboBox']"
    pick_first_option(driver, wait,
                      wait.until(EC.presence_of_element_located((By.XPATH, f"({comboboxes})[1]"))))
    numbers = f"{last}//input[@aria-label='numberCell']"
    set_text(driver, wait, (By.XPATH, f"({numbers})[1]"), PREMOPS_EXPOSURE)
    set_text(driver, wait, (By.XPATH, f"({numbers})[2]"), PRODUCTS_EXPOSURE)
    set_text(driver, wait, (By.XPATH, f"{last}//input[@aria-label='Zip']"), ZIP)
    pick_first_option(driver, wait,
                      driver.find_element(By.XPATH, f"({comboboxes})[2]"))
    print(f"Class code rows: {before} -> {before + 1}")

    # --- Class codes: Bulk Add ---
    before = settled_row_count(driver, wait, CLASS_CODES)
    table_more_action(driver, wait, CLASS_CODES, "Bulk Add")

    # The Bulk Add form's contents haven't been captured yet, so for now just
    # confirm it opens and print what it shows. Fill/submit steps go here next.
    modal = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
    print("Bulk Add dialog text:\n", modal.text)
    print("Class code rows before bulk add:", before)
