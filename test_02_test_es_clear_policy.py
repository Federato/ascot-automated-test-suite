# test_es_clear_policy.py
import os
import time

import helpers
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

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


def test_clear_es_submission_policy(driver, wait):
    helpers.login(driver, wait)

    name = os.environ.get("ACCOUNT_NAME", "")

    link = find_account_link(driver, wait, name)
    assert "/uw-portal/accounts/" in link.get_attribute("href")

    # The link is an invisible overlay with no size of its own, so click it via JS
    driver.execute_script("arguments[0].click()", link)

    assert_account_details(driver, wait, name)

    # Set the account Type (required) on the Details form and save, only if it is empty
    type_input_locator = (By.CSS_SELECTOR, "input[name='entity_type']")
    type_input = wait.until(EC.presence_of_element_located(type_input_locator))
    # Scroll to the middle of the view so the sticky tab bar doesn't cover the field
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", type_input)
    if type_input.get_attribute("value").strip():
        print("Type already set, skipping:", type_input.get_attribute("value"))
        time.sleep(SKIP_PAUSE)  # pause so the skip is visible when watching
    else:
        wait.until(EC.element_to_be_clickable(type_input_locator)).click()
        time.sleep(0.5)
        if type_input.get_attribute("aria-expanded") != "true":
            # Open the list via the chevron next to the input
            type_input.find_element(
                By.XPATH, "following-sibling::div//button | following::button[1]").click()
        corp_option = (By.XPATH, "//*[@role='option'][normalize-space()='Corporation']")
        wait.until(EC.presence_of_element_located(corp_option))
        time.sleep(0.5)
        driver.execute_script("arguments[0].click()", driver.find_element(*corp_option))
        # Submit button of the same form as the Type field
        submit_btn = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//input[@name='entity_type']/ancestor::form//button[@type='submit']")))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'})", submit_btn)
        wait.until(EC.element_to_be_clickable(submit_btn)).click()
        time.sleep(3)  # let the save finish
        type_errors = [t.text for t in driver.find_elements(
            By.CSS_SELECTOR, "[role='status'][aria-live='polite']")
            if any(w in t.text.lower() for w in ("error", "fail", "unable", "invalid"))]
        assert not type_errors, f"Saving account type failed: {type_errors}"

    # Account Type is set (either already was, or we just saved it)
    assert driver.find_element(By.CSS_SELECTOR, "input[name='entity_type']") \
        .get_attribute("value").strip(), "Account Type is empty after saving"

    # Open the E&S line-of-business tab
    click(wait, (By.XPATH, "//div[@role='tab'][.//p[normalize-space()='E&S']]"))
    wait.until(EC.url_contains("/lines/"))

    # Open the first policy whose status is "Clearance Pending"
    pending_row_link = (By.XPATH,
        "//div[@role='row'][contains(normalize-space(.), 'Clearance Pending')]"
        "//a[contains(@class,'athena-table-primary-action')]")
    # Wait for the policies table to finish loading (rows, or the "No data" message)
    wait.until(lambda d: d.find_elements(
        By.XPATH, "//div[@role='row']//a[contains(@class,'athena-table-primary-action')]")
        or d.find_elements(By.XPATH, "//*[contains(normalize-space(.), 'No data was found')]"))
    # Nothing left to clear -> skip the rest of the test
    if not driver.find_elements(*pending_row_link):
        time.sleep(SKIP_PAUSE)  # pause so the table is visible before skipping
        pytest.skip("No policies with status 'Clearance Pending'; all already cleared")
    policy_link = wait.until(EC.presence_of_element_located(pending_row_link))
    driver.execute_script("arguments[0].click()", policy_link)
    wait.until(EC.url_contains("policyId="))

    # Assign an underwriter (required before clearing): Broker & Contact section
    uw_input = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "input[name='underwriter_users']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", uw_input)
    # Skip if an underwriter is already assigned (an empty field shows "(Unassigned)")
    current_uw = (uw_input.get_attribute("value") or "").strip()
    if current_uw and "unassigned" not in current_uw.lower():
        print("Underwriter already assigned, skipping:", current_uw)
        time.sleep(SKIP_PAUSE)  # pause so the skip is visible when watching
    else:
        # Open the list with the chevron button next to the input
        wait.until(EC.element_to_be_clickable((By.XPATH,
            "//input[@name='underwriter_users']"
            "/following-sibling::div//button[@aria-label='Show suggestions']"))).click()
        first_option = (By.XPATH, "(//*[@role='option'])[1]")
        wait.until(EC.presence_of_element_located(first_option))   # wait for users to load
        time.sleep(0.5)                                            # let the list settle
        # Use a real click (a JS .click() doesn't always register with the React combobox,
        # so the selection never reaches the form state and nothing gets saved)
        wait.until(EC.element_to_be_clickable(first_option)).click()

        # The field must now show a user rather than "(Unassigned)"
        wait.until(lambda d: "unassigned" not in
                   (d.find_element(By.CSS_SELECTOR, "input[name='underwriter_users']")
                    .get_attribute("value") or "").lower())

        # Submit the same form the underwriter field belongs to
        uw_submit = driver.find_element(
            By.XPATH, "//input[@name='underwriter_users']/ancestor::form//button[@type='submit']")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'})", uw_submit)
        wait_toasts_gone(driver)   # make sure any older toast is gone first
        wait.until(EC.element_to_be_clickable(uw_submit)).click()

        # Wait for the underwriter save to succeed before moving on
        print("Underwriter saved:", wait_for_success_toast(driver))
        wait_toasts_gone(driver)

    # An underwriter is now assigned
    final_uw = driver.find_element(By.CSS_SELECTOR, "input[name='underwriter_users']") \
        .get_attribute("value").strip()
    assert final_uw and "unassigned" not in final_uw.lower(), \
        f"Underwriter not assigned (field shows '{final_uw}')"

    # Remember how many "Cleared" statuses are on the page so we can confirm one more after
    cleared_status = (By.XPATH, "//*[normalize-space(text())='Cleared']")
    cleared_before = len(driver.find_elements(*cleared_status))

    # Change Status -> Cleared
    # The page was scrolled down to reach the underwriter field, which leaves the
    # button under the header, so scroll it back into view before clicking
    status_btn = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "[data-testid='change-status-button']")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", status_btn)
    wait.until(EC.element_to_be_clickable(status_btn)).click()
    click(wait, (By.XPATH, "//*[@role='menuitem']"
                           "[normalize-space()='Cleared']"))

    # Fill in the Clear Submission dialog and submit
    wait.until(EC.visibility_of_element_located(
        (By.XPATH, "//*[normalize-space()='Clear Submission']")))
    type_into(wait, (By.CSS_SELECTOR, f"{DIALOG} textarea"), "Testing clearing policy")
    click(wait, (By.XPATH, f"//*[@data-testid='athena-modal']//button[normalize-space()='Submit']"))

    # Wait for the clearing to succeed (an error toast fails the test immediately)
    clear_toast = wait_for_success_toast(driver)
    print("Policy cleared:", clear_toast)
    assert "success" in clear_toast.lower()

    # Dialog closes on success
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    # The page now shows one more "Cleared" status than before
    wait.until(lambda d: len(d.find_elements(*cleared_status)) > cleared_before,
               "Policy status on the page never changed to Cleared")

    print('DONE!')
