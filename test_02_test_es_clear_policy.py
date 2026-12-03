# test_es_clear_policy.py
import os
import time

import helpers
import pytest
from selenium.common.exceptions import TimeoutException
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
    open_details_section,
    wait_toasts_gone,
)


DOCUMENTS = "widget-built-in-documents-and-compliance-table-v2"


def table_rows_text(driver, testid):
    """Text of every data row in a table widget, one string per row, cells joined by ' | '."""
    return driver.execute_script("""
        const t = document.querySelector("[data-testid='" + arguments[0] + "']");
        if (!t) return [];
        return Array.from(t.querySelectorAll("[role=row]"))
          .filter(r => r.querySelector("[role=cell]"))
          .map(r => Array.from(r.querySelectorAll("[role=cell]"))
                         .map(c => c.innerText.trim().replace(/\\n/g, " ")).join(" | "));
    """, testid)


def find_ack_documents(rows):
    """(pdf letter rows, email rows) among the Documents rows."""
    letters = [r for r in rows if "acknowledg" in r.lower() and "pdf" in r.lower()]
    emails = [r for r in rows if "acknowledg" in r.lower()
              and any(w in r.lower() for w in ("email", ".eml", ".msg"))]
    return letters, emails


def wait_for_ack_documents(driver, wait, total=180):
    """The acknowledgement documents are generated after clearing, so open the Documents
    section and reload until both show up. Returns (letters, emails, all rows)."""
    end = time.time() + total
    while True:
        open_details_section(driver, wait, "Documents")
        time.sleep(3)
        rows = table_rows_text(driver, DOCUMENTS)
        letters, emails = find_ack_documents(rows)
        if (letters and emails) or time.time() >= end:
            return letters, emails, rows
        driver.refresh()
        time.sleep(5)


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
    # The Clearance Pending policies are created in the background after the submission,
    # so poll (reloading) for a few minutes before deciding there is nothing to clear
    try:
        helpers.wait_for_row(driver, pending_row_link, total=240)
    except TimeoutException:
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

    # --- The cleared policy should have produced a PDF acknowledgement letter and a
    #     clearance acknowledgement email, both listed in Documentation -> Documents ---
    letters, emails, rows = wait_for_ack_documents(driver, wait)
    print("Documents on the policy:", rows)
    assert letters, f"No PDF acknowledgement letter in Documents after clearing. Rows found: {rows}"
    assert emails, f"No clearance acknowledgement email in Documents after clearing. Rows found: {rows}"
    print("Acknowledgement letter:", letters[0])
    print("Acknowledgement email:", emails[0])

    print('DONE!')
