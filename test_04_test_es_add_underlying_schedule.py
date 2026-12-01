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
    """Account -> E&S tab -> the policy from test 02 -> Risk Analysis tab -> Underlying Schedule."""
    link = find_account_link(driver, wait, name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, name)

    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # Open the policy created/cleared/declined in the earlier tests (by its ID).
    # The table shows IDs with thousands separators, e.g. 21,446
    policy_id = os.environ.get("POLICY_ID", "")
    assert policy_id, "POLICY_ID not set; run test_02_clear_policy first"
    row_link = (By.XPATH,
        f"//div[@role='row'][.//*[normalize-space()='{int(policy_id):,}']]"
        "//a[contains(@class,'athena-table-primary-action')]")
    policy_link = wait.until(EC.presence_of_element_located(row_link))
    driver.execute_script("arguments[0].click()", policy_link)
    wait.until(EC.url_contains("policyId="))

    click(wait, (By.XPATH, "//*[@role='tab'][contains(normalize-space(.),'Risk Analysis')]"))
    table = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, f"[data-testid='{SCHEDULE}']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", table)


def test_add_underlying_schedule(driver, wait):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    open_underlying_schedule(driver, wait, name)

    before = table_row_count(driver, SCHEDULE)
    table_more_action(driver, wait, SCHEDULE, "Add")

    wait.until(lambda d: table_row_count(d, SCHEDULE) == before + 1,
               "Underlying schedule row count did not increase after Add")
    print(f"Underlying schedule rows: {before} -> {before + 1}")


def test_bulk_add_underlying_schedule(driver, wait):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    open_underlying_schedule(driver, wait, name)

    before = table_row_count(driver, SCHEDULE)
    table_more_action(driver, wait, SCHEDULE, "Bulk Add")

    # The Bulk Add form's contents haven't been captured yet, so for now just
    # confirm it opens and print what it shows. Fill/submit steps go here next.
    modal = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
    print("Bulk Add dialog text:\n", modal.text)
    print("Rows before bulk add:", before)