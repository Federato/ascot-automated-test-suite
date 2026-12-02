# test_10_test_es_loss_history.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Loss History"
FORM = "widget-form-es-policies-loss-history-fm"
LOSS_RUNS = "widget-table-es-policies-loss-run-feed-tb"


def field(name):
    return (By.CSS_SELECTOR, f"[data-testid='{FORM}'] input[name='{name}']")


def test_loss_history(driver, wait):
    login_and_open(driver, wait, SECTION)

    set_text(driver, wait, field("dni_loss_runs_policy_number"), "POL-123456")
    pick_first_option(driver, wait,
                      wait.until(EC.presence_of_element_located(field("dni_loss_runs_business_unit"))))
    set_text(driver, wait, field("insured_name"), "Selenium Test Insured")
    pick_first_option(driver, wait,
                      wait.until(EC.presence_of_element_located(field("dni_loss_runs_line_of_business"))))

    for name in ("dni_loss_runs_policy_number", "insured_name",
                 "dni_loss_runs_business_unit", "dni_loss_runs_line_of_business"):
        assert driver.find_element(*field(name)).get_attribute("value").strip(), \
            f"{name} is empty after filling"
    print("Loss history form filled")
    submit_form(driver, wait, FORM)

    # Reload and check the values were saved
    reopen_section(driver, wait, SECTION)
    wait.until(EC.presence_of_element_located(field("insured_name")))
    for name in ("dni_loss_runs_policy_number", "insured_name",
                 "dni_loss_runs_business_unit", "dni_loss_runs_line_of_business"):
        assert driver.find_element(*field(name)).get_attribute("value").strip(), \
            f"{name} was not saved (empty after reload)"
    print("Loss history saved")

    # The loss run feed is read-only (no Add / Edit menu), so just check it is there
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"[data-testid='{LOSS_RUNS}']")))
    print("Loss run rows:", table_row_count(driver, LOSS_RUNS))
