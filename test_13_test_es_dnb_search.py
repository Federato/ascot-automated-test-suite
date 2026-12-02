# test_13_test_es_dnb_search.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "D&B Search"
CANDIDATES = "widget-table-es-policies-dnb-search-match-candidates-tb"
NO_MATCH_FORM = "widget-form-es-policies-dnb-search-no-match-fm"
SELECTED_DUNS_FORM = "widget-form-es-policies-dnb-search-selected-duns-fm"
SIC_NAICS_FORM = "widget-form-all-accounts-lob-risk-analysis-insured-details-sic-naics-fm"


def field(form, name):
    return (By.CSS_SELECTOR, f"[data-testid='{form}'] input[name='{name}']")


def test_dnb_search(driver, wait):
    login_and_open(driver, wait, SECTION)

    # The match candidates come from D&B, so the table is read-only here
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"[data-testid='{CANDIDATES}']")))
    print("D&B match candidates:", count_rows(driver, CANDIDATES))

    # No Match reason
    pick_first_option(driver, wait,
                      wait.until(EC.presence_of_element_located(field(NO_MATCH_FORM, "no_match"))))
    assert driver.find_element(*field(NO_MATCH_FORM, "no_match")).get_attribute("value").strip()
    submit_form(driver, wait, NO_MATCH_FORM)

    # SIC and NAICS: pick a real choice (SIC starts on "(No Choice)", so take the 2nd option)
    for name in ("sic", "naics"):
        pick_nth_option(driver, wait,
                        wait.until(EC.presence_of_element_located(field(SIC_NAICS_FORM, name))), n=2)
        assert driver.find_element(*field(SIC_NAICS_FORM, name)).get_attribute("value").strip(), name
    submit_form(driver, wait, SIC_NAICS_FORM)

    # Selected DUNS details: fill whatever is editable (D&B-filled fields may be locked)
    fill_form_fields(driver, wait, SELECTED_DUNS_FORM)
