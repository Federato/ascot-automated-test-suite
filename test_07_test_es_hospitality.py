# test_07_test_es_hospitality.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Hospitality"
EXPOSURE = "widget-table-es-risk-analysis-hospitality-exposure-tb"
CLASS_CODES = "widget-table-es-risk-analysis-class-codes-tb"


def test_hospitality(driver, wait):
    login_and_open(driver, wait, SECTION)

    fill_years_form(driver, wait)

    counts = {
        EXPOSURE: exercise_table(driver, wait, EXPOSURE),
        CLASS_CODES: exercise_table(driver, wait, CLASS_CODES),
    }
    assert_counts_saved(driver, wait, SECTION, counts)
