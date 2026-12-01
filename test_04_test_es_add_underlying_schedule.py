# test_04_underlying_schedule.py
import os
import time

import helpers
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from helpers import (
    DIALOG,
    assert_account_details,
    click,
    find_account_link,
    table_more_action,
    table_row_count,
)

SCHEDULE = "widget-table-es-accounts-lob-risk-analysis-underlying-schedule-tb"


def open_underlying_schedule(driver, wait, name):
    """Account -> E&S tab -> scroll to the Details card -> Coverage -> underlying schedule table."""
    link = find_account_link(driver, wait, name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, name)

    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # The Details card (accordion sidebar) sits at the bottom of the E&S tab.
    # "Coverage" is a plain <button> in its left-hand list, not a role='tab'.
    coverage = (By.XPATH,
        "//*[@data-testid='athena-accordion-sidebar']"
        "//button[normalize-space()='Coverage']")
    el = wait.until(EC.presence_of_element_located(coverage))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
    click(wait, coverage)

    table = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, f"[data-testid='{SCHEDULE}']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", table)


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


def test_add_underlying_schedule(driver, wait):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    open_underlying_schedule(driver, wait, name)

    before = settled_row_count(driver, wait, SCHEDULE)
    table_more_action(driver, wait, SCHEDULE, "Add")

    wait.until(lambda d: table_row_count(d, SCHEDULE) == before + 1,
               f"Underlying schedule row count did not increase after Add (was {before}, "
               f"now {table_row_count(driver, SCHEDULE)}; dialog open: "
               f"{bool(driver.find_elements(By.CSS_SELECTOR, DIALOG))})")
    print(f"Underlying schedule rows: {before} -> {before + 1}")
