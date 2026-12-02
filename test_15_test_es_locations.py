# test_15_test_es_locations.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Locations"
TABLE = "widget-table-all-accounts-lob-insured-details-locations-tb"


def test_locations(driver, wait):
    login_and_open(driver, wait, SECTION)

    counts = {TABLE: exercise_table(driver, wait, TABLE)}
    assert_counts_saved(driver, wait, SECTION, counts)
