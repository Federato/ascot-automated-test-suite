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

    # 1. Add a loss history with the Add button on the table's toolbar (no menu, no Bulk Add);
    #    every field in the Add dialog is filled
    counts = {LOSS_RUNS: exercise_table(driver, wait, LOSS_RUNS, add_button=True, bulk=False)}
    assert_counts_saved(driver, wait, SECTION, counts)

    # 2. Then use the search form above the table to look it up (it only searches)
    wait.until(EC.presence_of_element_located(field("dni_loss_runs_policy_number")))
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
    submit_form(driver, wait, FORM)
    print("Loss history search submitted")
