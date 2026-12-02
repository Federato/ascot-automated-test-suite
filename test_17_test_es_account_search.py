# test_17_test_es_account_search.py
import os

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Account Search"
TABLE = "widget-table-all-accounts-lob-clearance-account-search-with-ims-tb"


def test_account_search(driver, wait):
    login_and_open(driver, wait, SECTION)
    name = os.environ["ACCOUNT_NAME"]
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"[data-testid='{TABLE}']")))

    # The table's Search button opens a "Search Accounts - IMS & Federato" form
    search = (By.XPATH, f"//*[@data-testid='{TABLE}']//button[normalize-space()='Search']")
    safe_click(driver, wait.until(EC.presence_of_element_located(search)))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    # Fill Name (the first text field in the form), then Submit
    name_input = (By.XPATH, f"({DIALOG_XPATH}//input[not(@type='checkbox') and not(@type='hidden')]"
                            "[not(ancestor::*[@data-testid='hidden-select-container'])])[1]")
    set_text(driver, wait, name_input, name)
    sub = wait.until(EC.presence_of_element_located((By.XPATH, f"{DIALOG_XPATH}//button[@type='submit']")))
    driver.execute_script("arguments[0].click()", sub)
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, DIALOG)))

    # Results come from a remote search, so give them time
    try:
        WebDriverWait(driver, 60).until(lambda d: count_rows(d, TABLE) >= 1)
    except TimeoutException:
        raise AssertionError(f"Account search for '{name}' returned no rows")
    rows = count_rows(driver, TABLE)
    first = driver.find_element(By.XPATH, f"({rows_xpath(TABLE)})[1]").text.replace("\n", " | ")
    print(f"Account search for '{name}': {rows} rows; first row: {first}")
