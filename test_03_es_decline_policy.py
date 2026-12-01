# test_03_decline_policy.py
import os
import time

import helpers
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from helpers import (
    DIALOG,
    SKIP_PAUSE,
    assert_account_details,
    click,
    find_account_link,
    type_into,
    wait_for_success_toast,
    wait_toasts_gone,
)


DIALOG_XPATH = "//*[@data-testid='athena-modal']"


def ensure_account_type(driver, wait):
    """Account Type is required before a policy can change status. Set it only if empty."""
    locator = (By.CSS_SELECTOR, "input[name='entity_type']")
    type_input = wait.until(EC.presence_of_element_located(locator))
    # Scroll to the middle so the sticky tab bar doesn't cover the field
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", type_input)
    if type_input.get_attribute("value").strip():
        print("Type already set, skipping:", type_input.get_attribute("value"))
        time.sleep(SKIP_PAUSE)
    else:
        wait.until(EC.element_to_be_clickable(locator)).click()
        time.sleep(0.5)
        if type_input.get_attribute("aria-expanded") != "true":
            type_input.find_element(
                By.XPATH, "following-sibling::div//button | following::button[1]").click()
        corp_option = (By.XPATH, "//*[@role='option'][normalize-space()='Corporation']")
        wait.until(EC.presence_of_element_located(corp_option))
        time.sleep(0.5)
        driver.execute_script("arguments[0].click()", driver.find_element(*corp_option))
        submit_btn = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//input[@name='entity_type']/ancestor::form//button[@type='submit']")))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'})", submit_btn)
        wait.until(EC.element_to_be_clickable(submit_btn)).click()
        time.sleep(3)  # let the save finish
        errors = [t.text for t in driver.find_elements(
            By.CSS_SELECTOR, "[role='status'][aria-live='polite']")
            if any(w in t.text.lower() for w in ("error", "fail", "unable", "invalid"))]
        assert not errors, f"Saving account type failed: {errors}"
    assert driver.find_element(*locator).get_attribute("value").strip(), \
        "Account Type is empty after saving"


def ensure_underwriter(driver, wait):
    """Underwriter is required before a policy can change status. Assign only if unassigned."""
    uw_input = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "input[name='underwriter_users']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", uw_input)
    current = (uw_input.get_attribute("value") or "").strip()
    if current and "unassigned" not in current.lower():
        print("Underwriter already assigned, skipping:", current)
        time.sleep(SKIP_PAUSE)
    else:
        wait.until(EC.element_to_be_clickable((By.XPATH,
            "//input[@name='underwriter_users']"
            "/following-sibling::div//button[@aria-label='Show suggestions']"))).click()
        first_option = (By.XPATH, "(//*[@role='option'])[1]")
        wait.until(EC.presence_of_element_located(first_option))  # wait for users to load
        time.sleep(0.5)
        # A real click: a JS click doesn't always reach the React combobox state
        wait.until(EC.element_to_be_clickable(first_option)).click()
        wait.until(lambda d: "unassigned" not in
                   (d.find_element(By.CSS_SELECTOR, "input[name='underwriter_users']")
                    .get_attribute("value") or "").lower())
        uw_submit = driver.find_element(
            By.XPATH, "//input[@name='underwriter_users']/ancestor::form//button[@type='submit']")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'})", uw_submit)
        wait_toasts_gone(driver)
        wait.until(EC.element_to_be_clickable(uw_submit)).click()
        print("Underwriter saved:", wait_for_success_toast(driver))
        wait_toasts_gone(driver)
    final = driver.find_element(
        By.CSS_SELECTOR, "input[name='underwriter_users']").get_attribute("value").strip()
    assert final and "unassigned" not in final.lower(), \
        f"Underwriter not assigned (field shows '{final}')"


def test_decline_es_submission_policy(driver, wait):
    helpers.login(driver, wait)

    name = os.environ.get("ACCOUNT_NAME", "")
    assert name, "ACCOUNT_NAME not set; run test_01_create_submission first"

    link = find_account_link(driver, wait, name)
    driver.execute_script("arguments[0].click()", link)
    assert_account_details(driver, wait, name)

    ensure_account_type(driver, wait)

    # Open the E&S line-of-business tab
    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # Open a policy that is still Clearance Pending (the status the account's
    # policies are actually in; there is no "Cleared" row to find).
    policy_row_link = (By.XPATH,
        "//div[@role='row'][contains(normalize-space(.), 'Clearance Pending')]"
        "//a[contains(@class,'athena-table-primary-action')]")
    policy_link = wait.until(EC.presence_of_element_located(policy_row_link))
    driver.execute_script("arguments[0].click()", policy_link)
    wait.until(EC.url_contains("policyId="))

    ensure_underwriter(driver, wait)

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

    # Decline Reason (required) is a React Aria select: a button that opens a listbox.
    # It is the first listbox button in the dialog (Second Chance is the next one).
    # It can already show "Alt Ascot Quote", so only open the list if it doesn't.
    reason = "Alt Ascot Quote"
    reason_btn = (By.XPATH,
        f"({DIALOG_XPATH}//button[@aria-haspopup='listbox'])[1]")
    btn = wait.until(EC.element_to_be_clickable(reason_btn))
    if reason not in btn.text:
        btn.click()
        option = (By.XPATH, f"//*[@role='option'][normalize-space()='{reason}']")
        wait.until(EC.presence_of_element_located(option))
        time.sleep(0.5)  # let the list settle
        wait.until(EC.element_to_be_clickable(option)).click()
    wait.until(lambda d: reason in d.find_element(*reason_btn).text,
               f"Decline Reason did not end up as '{reason}'")

    # Comments (max 100 characters)
    type_into(wait, (By.CSS_SELECTOR, f"{DIALOG} textarea[name='comment']"),
              "Testing declining policy")

    # Skip Email so the test doesn't send real emails (click the label; the input is styled away)
    click(wait, (By.XPATH, f"{DIALOG_XPATH}//label[.//span[normalize-space()='Skip Email']]"))

    click(wait, (By.XPATH, f"{DIALOG_XPATH}//button[@type='submit'][normalize-space()='Submit']"))

    # Declining triggers a backend workflow ("Triggering workflow...") that is slow on dev,
    # so allow much longer than the default before expecting the success toast.
    toast = wait_for_success_toast(driver, timeout=180)
    print("Policy declined:", toast)

    slow_wait = WebDriverWait(driver, 120)
    slow_wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    slow_wait.until(lambda d: len(d.find_elements(*declined_status)) > declined_before,
                    "Policy status on the page never changed to Declined")

    print('DONE!')
