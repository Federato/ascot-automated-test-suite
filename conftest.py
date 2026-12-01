import os
import re

import pytest
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

# Loaded once here so every test sees the .env values (credentials, ACCOUNT_NAME, ...)
load_dotenv()

ARTIFACTS = os.path.join(os.path.dirname(__file__), "artifacts")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Remember each phase's result on the test item so fixtures can see if it failed."""
    outcome = yield
    setattr(item, "rep_" + call.when, outcome.get_result())


def save_failure_artifacts(driver, request):
    """On failure, save a screenshot, the page HTML and a short summary to artifacts/."""
    os.makedirs(ARTIFACTS, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", request.node.name)
    base = os.path.join(ARTIFACTS, f"FAILED_{name}")
    rep = getattr(request.node, "rep_call", None)
    try:
        driver.save_screenshot(base + ".png")
    except Exception as e:
        print("Could not save screenshot:", e)
    try:
        with open(base + ".html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
    except Exception as e:
        print("Could not save page HTML:", e)
    try:
        with open(base + ".txt", "w", encoding="utf-8") as f:
            f.write(f"test: {request.node.nodeid}\n")
            f.write(f"url: {driver.current_url}\n")
            f.write(f"title: {driver.title}\n\n")
            f.write(rep.longreprtext if rep is not None else "(no report)")
    except Exception as e:
        print("Could not save failure summary:", e)


@pytest.fixture
def driver(request):
    opts = webdriver.ChromeOptions()
    opts.add_argument("--window-size=1600,1000")
    # opts.add_argument("--headless=new")  # enable in CI
    d = webdriver.Chrome(options=opts)
    yield d
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed:
        save_failure_artifacts(d, request)
    d.quit()


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, 20)
