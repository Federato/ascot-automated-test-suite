# test_18_test_es_unlink_link_policy.py
import os
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import helpers
from helpers import DIALOG, open_account_es, wait_for_success_toast, wait_toasts_gone

UNLINK_BTN = (By.XPATH, "//button[normalize-space()='Unlink']")
LINK_BTN = (By.XPATH, "//button[normalize-space()='Link']")


def click_and_wait_for_success(driver, wait, locator, what):
    """Click the Unlink/Link policy button, confirm a dialog if one opens, and
    wait for the success toast."""
    btn = wait.until(EC.presence_of_element_located(locator))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", btn)
    wait_toasts_gone(driver)  # an older toast must not be mistaken for this result
    wait.until(EC.element_to_be_clickable(locator)).click()

    # Some actions ask for confirmation first; if a dialog shows up, submit it
    try:
        WebDriverWait(driver, 5).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))
        confirm = (By.XPATH, f"//*[@data-testid='athena-modal']//button"
                             "[@type='submit' or normalize-space()='Confirm' "
                             "or normalize-space()='Submit' or normalize-space()='Yes']")
        wait.until(EC.element_to_be_clickable(confirm)).click()
    except TimeoutException:
        pass  # no dialog

    toast = wait_for_success_toast(driver)
    print(f"{what}: {toast}")
    return toast


def test_unlink_and_link_policy(driver, wait):
    helpers.login(driver, wait)
    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_es_submission first"
    open_account_es(driver, wait, name)

    # Associated Coverages starts out with the selected policy linked: "Unlink" is offered
    wait.until(EC.presence_of_element_located(UNLINK_BTN))

    # 1. Unlink the selected policy
    click_and_wait_for_success(driver, wait, UNLINK_BTN, "Unlinked")
    # The same button now offers to link the policy again
    wait.until(EC.presence_of_element_located(LINK_BTN))

    # 2./3. Link it back and wait for the success message
    time.sleep(1)  # let the table settle after the unlink
    click_and_wait_for_success(driver, wait, LINK_BTN, "Linked")

    # Back to the starting state
    wait.until(EC.presence_of_element_located(UNLINK_BTN))
