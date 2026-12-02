# test_14_test_es_contacts.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Contacts"
TABLE = "widget-table-lpl-accounts-lob-insured-details-contacts-tb"


def test_contacts(driver, wait):
    login_and_open(driver, wait, SECTION)

    # Add is a button on the table's toolbar here; there is no menu, no Bulk Add and no checkbox column
    counts = {TABLE: exercise_table(driver, wait, TABLE, add_button=True, bulk=False)}
    assert_counts_saved(driver, wait, SECTION, counts)
