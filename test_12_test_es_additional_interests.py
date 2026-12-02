# test_12_test_es_additional_interests.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Additional Interests"
TABLE = "widget-table-all-accounts-lob-insured-details-addl-interests-tb"


def test_additional_interests(driver, wait):
    login_and_open(driver, wait, SECTION)

    # This table's menu has Add and Upload (no Bulk Add). Upload needs a file, so it is not covered.
    counts = {TABLE: exercise_table(driver, wait, TABLE, bulk=False)}
    assert_counts_saved(driver, wait, SECTION, counts)
