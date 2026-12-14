import os

import pytest
from selenium import webdriver

SITE = os.getenv("SITE_URL", "https://automationexercise.com")
AD_HOSTS = ["*googlesyndication.com*", "*doubleclick.net*", "*adservice.google*",
            "*googleadservices.com*", "*google-analytics.com*", "*fundingchoicesmessages.google.com*"]


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1300,1000")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.page_load_strategy = "normal"
    d = webdriver.Chrome(options=options)
    d.set_page_load_timeout(60)
    d.execute_cdp_cmd("Network.enable", {})
    d.execute_cdp_cmd("Network.setBlockedURLs", {"urls": AD_HOSTS})
    yield d
    d.quit()


SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "failure_screenshots")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    driver = item.funcargs.get("driver") if hasattr(item, "funcargs") else None
    if report.when == "call" and report.failed and driver is not None:
        os.makedirs(SHOTS, exist_ok=True)
        name = item.name.replace("[", "_").replace("]", "")
        driver.save_screenshot(os.path.join(SHOTS, name + ".png"))
