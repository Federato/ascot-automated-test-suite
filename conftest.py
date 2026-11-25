import pytest
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

# Loaded once here so every test sees the .env values (credentials, ACCOUNT_NAME, ...)
load_dotenv()


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    opts.add_argument("--window-size=1600,1000")
    # opts.add_argument("--headless=new")  # enable in CI
    d = webdriver.Chrome(options=opts)
    yield d
    d.quit()


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, 20)