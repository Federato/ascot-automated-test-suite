# test_09_test_es_auto_exposure.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from details_helpers import *  # noqa: F401,F403

SECTION = "Auto Exposure"
HIRED_FORM = "widget-form-es-auto-exp-hired-dropdown-fm"
FLEET_FORM = "widget-form-es-auto-exp-fleet-info-fm"
HISTORICAL = "widget-table-exp-es-auto-historical-exposure-tb"

FLEET_FIELDS = [
    "ppt_val", "light_val", "med_val", "heavy_val", "xheavy_val", "ttlocal_val",
    "ttlonghaul_val", "empbus_small_val", "empbus_large_val", "hotel_val", "other_val",
    "nonowned_val", "total_value",
]


def test_auto_exposure(driver, wait):
    login_and_open(driver, wait, SECTION)

    # Hired / Non-Hired Only: try both answers, finish on "No"
    pick_select(driver, wait, HIRED_FORM, "Yes")
    pick_select(driver, wait, HIRED_FORM, "No")

    # Fleet Info: every unit count (the total may be calculated, so skip it if locked)
    for i, name in enumerate(FLEET_FIELDS, start=1):
        field = (By.CSS_SELECTOR, f"[data-testid='{FLEET_FORM}'] input[name='{name}']")
        el = wait.until(EC.presence_of_element_located(field))
        if not el.is_enabled() or el.get_attribute("readonly"):
            print(f"{name}: locked/calculated, skipping")
            continue
        set_text(driver, wait, field, str(i))
        assert digits(driver.find_element(*field).get_attribute("value")) == str(i), name
    print("Fleet info filled")
    submit_form(driver, wait, FLEET_FORM)

    # Reload and check the fleet values were saved
    reopen_section(driver, wait, SECTION)
    wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, f"[data-testid='{FLEET_FORM}']")))
    for i, name in enumerate(FLEET_FIELDS, start=1):
        field = (By.CSS_SELECTOR, f"[data-testid='{FLEET_FORM}'] input[name='{name}']")
        el = driver.find_element(*field)
        if not el.is_enabled() or el.get_attribute("readonly"):
            continue
        assert digits(el.get_attribute("value")) == str(i), f"{name} was not saved"
    print("Fleet info saved")

    counts = {HISTORICAL: exercise_table(driver, wait, HISTORICAL)}
    assert_counts_saved(driver, wait, SECTION, counts)
