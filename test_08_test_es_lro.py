# test_08_test_es_lro.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "LRO"
RENT_ROLL = "widget-table-es-lro-rent-roll-tb"
CLASS_CODES = "widget-table-es-risk-analysis-class-codes-tb"


def test_lro(driver, wait):
    login_and_open(driver, wait, SECTION)

    fill_years_form(driver, wait)

    counts = {
        RENT_ROLL: exercise_table(driver, wait, RENT_ROLL),
        CLASS_CODES: exercise_table(driver, wait, CLASS_CODES),
    }
    assert_counts_saved(driver, wait, SECTION, counts)
