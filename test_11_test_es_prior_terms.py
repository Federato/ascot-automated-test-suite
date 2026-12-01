# test_11_test_es_prior_terms.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Prior Terms"
PRIOR_TERMS = "widget-table-es-accounts-lob-risk-analysis-prior-terms-linked-tb"


def test_prior_terms(driver, wait):
    login_and_open(driver, wait, SECTION)

    # This table's menu has "Quick Add" instead of "Add"
    counts = {PRIOR_TERMS: exercise_table(driver, wait, PRIOR_TERMS, add_label="Quick Add")}
    assert_counts_saved(driver, wait, SECTION, counts)
