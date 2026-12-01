# test_es_submission.py
import os
import time

import helpers
from dotenv import set_key
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from helpers import (
    DIALOG,
    assert_account_details,
    click,
    fill,
    fill_date,
    find_account_link,
    pick_combobox,
)


def test_create_es_submission(driver, wait):
    helpers.login(driver, wait)

    # Navigate to E&S Section
    click(wait, (By.XPATH, "//button[contains(., 'E&S UW Home')]"))

    # Create submission
    click(wait, (By.XPATH, "//button[contains(., 'Create')]"))

    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    name = f"Selenium Test Co {int(time.time())}"

    # Account Information (Account defaults to "(Create New Account)")
    fill(wait, "insured_name", name)
    fill(wait, "address_1", "123 Main St")
    fill(wait, "city", "Portland")
    pick_combobox(wait, "state", "Oregon")   # adjust if options are abbreviations like "OR"
    fill(wait, "zip_code", "97201")

    # Policy Information (Renewal or New Business defaults to NEW BUSINESS)
    fill_date(wait, "Effective Date", "12012026")
    fill_date(wait, "Expiration Date", "12012027")
    pick_combobox(wait, "lob_id", "E&S")     # use the real LOB name, or a substring of it

    # Broker Information
    pick_combobox(wait, "broker_id", "Acentria Insurance - Ormond Beach, FL")
    pick_combobox(wait, "broker_contact_id", "Jo Chonko")

    click(wait, (By.CSS_SELECTOR, f"{DIALOG} button[type='submit']"))

    # Modal closes on success
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    # Go to the accounts page, find the new account, and open it
    link = find_account_link(driver, wait, name)
    assert "/uw-portal/accounts/" in link.get_attribute("href")

    # The link is an invisible overlay with no size of its own, so click it via JS
    driver.execute_script("arguments[0].click()", link)

    assert_account_details(driver, wait, name)

    # Save account name to env file so can use to run other tests
    set_key(".env", "ACCOUNT_NAME", name)
    # Also set it for the rest of this run (set_key only updates the file, and .env was
    # already loaded), so tests that run after this one use this new account
    os.environ["ACCOUNT_NAME"] = name

    print('DONE!')
