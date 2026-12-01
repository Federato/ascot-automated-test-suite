# test_03_decline_policy.py
import os
import time

import helpers
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from helpers import (
    DIALOG,
    assert_account_details,
    click,
    find_account_link,
    type_into,
    wait_for_success_toast,
)


DIALOG_XPATH = "//*[@data-testid='athena-modal']"


def test_decline_es_submission_policy(driver, wait):
    helpers.login(driver, wait)

    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    link = find_account_link(driver, wait, name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, name)

    # Open the E&S line-of-business tab
    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # Open the policy that the previous test cleared
    # (switch to 'Clearance Pending' if your app can't decline a cleared policy)
    policy_row_link = (By.XPATH,
        "//div[@role='row'][contains(normalize-space(.), 'Cleared')]"
        "//a[contains(@class,'athena-table-primary-action')]")
    policy_link = wait.until(EC.presence_of_element_located(policy_row_link))
    driver.execute_script("arguments[0].click()", policy_link)
    wait.until(EC.url_contains("policyId="))

    declined_status = (By.XPATH, "//*[normalize-space(text())='Declined']")
    declined_before = len(driver.find_elements(*declined_status))

    # Change Status -> Declined
    status_btn = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "[data-testid='change-status-button']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", status_btn)
    wait.until(EC.element_to_be_clickable(status_btn)).click()
    click(wait, (By.XPATH, "//*[@role='menuitem'][normalize-space()='Declined']"))

    # Decline Submission dialog
    wait.until(EC.visibility_of_element_located(
        (By.XPATH, f"{DIALOG_XPATH}//h2[normalize-space()='Decline Submission']")))

    # Decline Reason (required) is a React Aria select: a button that opens a listbox,
    # not a text input. The first listbox button in the dialog is Decline Reason.
    click(wait, (By.CSS_SELECTOR, f"{DIALOG} button[aria-haspopup='listbox']"))
    other_option = (By.XPATH, "//*[@role='option'][normalize-space()='Other']")
    wait.until(EC.presence_of_element_located(other_option))
    time.sleep(0.5)  # let the list settle
    wait.until(EC.element_to_be_clickable(other_option)).click()

    # Comments (max 100 characters)
    type_into(wait, (By.CSS_SELECTOR, f"{DIALOG} textarea[name='comment']"),
              "Testing declining policy")

    # Skip Email so the test doesn't send real emails (click the label; the input is styled away)
    click(wait, (By.XPATH, f"{DIALOG_XPATH}//label[.//span[normalize-space()='Skip Email']]"))

    click(wait, (By.XPATH, f"{DIALOG_XPATH}//button[@type='submit'][normalize-space()='Submit']"))

    toast = wait_for_success_toast(driver)
    print("Policy declined:", toast)

    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    wait.until(lambda d: len(d.find_elements(*declined_status)) > declined_before,
               "Policy status on the page never changed to Declined")

    print('DONE!')
