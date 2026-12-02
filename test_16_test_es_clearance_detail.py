# test_16_test_es_clearance_detail.py
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Detail"
FORM = "widget-form-all-accounts-lob-clearance-detail-fm"
RECEIVED = "01152026"  # mmddyyyy


def pick_nth_select(driver, wait, nth, option_text):
    """Choose an option in the Nth (1-based) React Aria select of the Detail form.
    Retries, because a click made while another list is closing can be swallowed."""
    btn = (By.XPATH, f"(//*[@data-testid='{FORM}']//button[@aria-haspopup='listbox']"
                     f"[not(@aria-label='Show suggestions')])[{nth}]")
    option = (By.XPATH, f"//*[@role='option'][normalize-space()='{option_text}']")
    for attempt in range(3):
        el = wait.until(EC.presence_of_element_located(btn))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'})", el)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click()", el)
        try:
            wait.until(EC.presence_of_element_located(option))
            time.sleep(0.5)
            driver.execute_script("arguments[0].click()", driver.find_element(*option))
            WebDriverWait(driver, 5).until(
                lambda d: option_text in d.find_element(*btn).text)
            return
        except TimeoutException:
            print(f"Select {nth}: '{option_text}' not taken (attempt {attempt + 1}), retrying")
            try:
                driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            except Exception:
                pass
            time.sleep(0.5)
    raise AssertionError(f"Select {nth} never ended up as '{option_text}'")


def fill_detail(driver, wait):
    base = f"[data-testid='{FORM}'] [role='spinbutton']"
    fill_date_spinbuttons(
        driver, wait,
        (By.CSS_SELECTOR, f"{base}[aria-label='month, Received Date']"),
        (By.CSS_SELECTOR, f"{base}[aria-label='year, Received Date']"),
        RECEIVED)
    pick_nth_select(driver, wait, 1, "Yes")   # Cleared In S2000
    pick_nth_select(driver, wait, 2, "No")    # Exception
    pick_first_option(driver, wait, wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, f"[data-testid='{FORM}'] input[name='retail_agent_id']"))))


def test_clearance_detail(driver, wait):
    login_and_open(driver, wait, SECTION)

    fill_detail(driver, wait)
    agent = driver.find_element(
        By.CSS_SELECTOR, f"[data-testid='{FORM}'] input[name='retail_agent_id']").get_attribute("value")
    assert agent.strip(), "Retail Agent is empty after filling"
    print("Clearance Detail filled; Retail Agent =", agent)
    submit_form(driver, wait, FORM)

    # Reload and check the values were saved
    reopen_section(driver, wait, SECTION)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"[data-testid='{FORM}']")))
    saved = wait.until(lambda d: d.find_element(
        By.CSS_SELECTOR, f"[data-testid='{FORM}'] input[name='retail_agent_id']").get_attribute("value"))
    assert saved.strip(), "Retail Agent was not saved (empty after reload)"
    year = driver.find_element(By.CSS_SELECTOR,
        f"[data-testid='{FORM}'] [role='spinbutton'][aria-label='year, Received Date']").text.strip()
    assert year == RECEIVED[4:], f"Received Date not saved (year shows '{year}')"
    print("Clearance Detail saved")
