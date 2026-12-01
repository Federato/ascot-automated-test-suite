# test_06_test_es_contracting.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Contracting"
EXPOSURE = "widget-table-es-risk-analysis-contracting-exposure-tb"
CLASS_CODES = "widget-table-es-risk-analysis-class-codes-tb"


def test_contracting(driver, wait):
    login_and_open(driver, wait, SECTION)

    fill_years_form(driver, wait)

    states = (By.CSS_SELECTOR, "textarea[name='states_worked_in']")
    set_text(driver, wait, states, "OR, WA, CA")
    assert "OR" in driver.find_element(*states).get_attribute("value")

    counts = {
        EXPOSURE: exercise_table(driver, wait, EXPOSURE),
        CLASS_CODES: exercise_table(driver, wait, CLASS_CODES),
    }
    assert_counts_saved(driver, wait, SECTION, counts)
