import csv
import time
from pathlib import Path

import pytest
import requests
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from conftest import SITE

DATA = Path(__file__).parent.parent / "data"


def wait(driver, seconds=30):
    return WebDriverWait(driver, seconds)


def page_ok(driver):
    return "automation exercise" in driver.title.lower() and "heavy load" not in driver.page_source[:800].lower()


def go(driver, url, tries=5):
    for attempt in range(1, tries + 1):
        try:
            driver.get(url)
            if page_ok(driver):
                return
        except WebDriverException:
            pass
        time.sleep(5 * attempt)
    raise AssertionError(f"site overloaded (queue full) after {tries} tries: {url}")


def text_of(element):
    return " ".join(element.get_attribute("textContent").split())


def heading(driver):
    return text_of(wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".features_items h2.title")))).upper()


def read_csv(name):
    with open(DATA / name, newline="") as f:
        return list(csv.DictReader(f))


def open_product(driver, product_id=1):
    go(driver, f"{SITE}/product_details/{product_id}")
    return wait(driver).until(EC.presence_of_element_located((By.ID, "quantity")))


def add_to_cart(driver, quantity):
    box = open_product(driver)
    box.clear()
    box.send_keys(quantity)
    driver.find_element(By.CSS_SELECTOR, "button.cart").click()
    wait(driver).until(lambda d: "added to cart" in text_of(d.find_element(By.ID, "cartModal")) and d.find_element(By.ID, "cartModal").is_displayed())


def cart_rows(driver):
    go(driver, f"{SITE}/view_cart")
    wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, "#cart_info_table, #empty_cart")))
    return driver.find_elements(By.CSS_SELECTOR, "#cart_info_table tbody tr")


QTY = read_csv("quantity.csv")


@pytest.mark.parametrize("row", QTY, ids=[r["test_id"] for r in QTY])
def test_tc01_04_quantity_boundaries(driver, row):
    add_to_cart(driver, row["quantity"])
    rows = cart_rows(driver)
    if row["expected"] == "accepted":
        assert len(rows) == 1
        assert text_of(rows[0].find_element(By.CSS_SELECTOR, ".cart_quantity button")) == row["quantity"]
    else:
        assert len(rows) == 0, f"quantity {row['quantity']} was added to the cart"


SEARCH = read_csv("search.csv")


@pytest.mark.parametrize("row", SEARCH, ids=[r["test_id"] for r in SEARCH])
def test_tc05_06_search(driver, row):
    go(driver, f"{SITE}/products")
    wait(driver).until(EC.presence_of_element_located((By.ID, "search_product"))).send_keys(row["term"])
    driver.find_element(By.ID, "submit_search").click()
    wait(driver).until(EC.url_contains("search="))
    assert heading(driver) == row["expected_heading"]
    names = [text_of(n) for n in driver.find_elements(By.CSS_SELECTOR, ".features_items .productinfo p")]
    assert len(names) == int(row["expected_count"])
    api = requests.post(f"{SITE}/api/searchProduct", data={"search_product": row["term"]}, timeout=20).json()
    assert names == [p["name"] for p in api["products"]]


def test_tc07_search_with_no_match_shows_message(driver):
    go(driver, f"{SITE}/products?search=xqzv")
    heading(driver)
    page = text_of(driver.find_element(By.CSS_SELECTOR, ".features_items")).lower()
    assert "no product" in page or "not found" in page


def login(driver, email, password):
    go(driver, f"{SITE}/login")
    wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[data-qa=login-email]"))).send_keys(email)
    driver.find_element(By.CSS_SELECTOR, "input[data-qa=login-password]").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[data-qa=login-button]").click()


def test_tc08_login_with_wrong_password(driver):
    login(driver, "oel.tester@example.com", "wrong123")
    msg = wait(driver).until(EC.presence_of_element_located((By.XPATH, "//form[@action='/login']/p")))
    assert text_of(msg) == "Your email or password is incorrect!"


def test_tc09_login_with_empty_email(driver):
    login(driver, "", "wrong123")
    email = driver.find_element(By.CSS_SELECTOR, "input[data-qa=login-email]")
    assert driver.execute_script("return arguments[0].validity.valueMissing", email)
    assert "/login" in driver.current_url


def test_tc10_login_with_invalid_email_format(driver):
    login(driver, "oel.tester", "wrong123")
    email = driver.find_element(By.CSS_SELECTOR, "input[data-qa=login-email]")
    assert driver.execute_script("return arguments[0].validity.typeMismatch", email)
    assert "/login" in driver.current_url


def test_tc11_contact_us_form(driver):
    go(driver, f"{SITE}/contact_us")
    wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[data-qa=name]"))).send_keys("OEL Tester")
    driver.find_element(By.CSS_SELECTOR, "input[data-qa=email]").send_keys("oel.tester@example.com")
    driver.find_element(By.CSS_SELECTOR, "input[data-qa=subject]").send_keys("Test message")
    driver.find_element(By.CSS_SELECTOR, "textarea[data-qa=message]").send_keys("Automated test from the SQA OEL.")
    driver.find_element(By.CSS_SELECTOR, "input[data-qa=submit-button]").click()
    wait(driver).until(EC.alert_is_present()).accept()
    status = wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".status.alert-success")))
    assert text_of(status) == "Success! Your details have been submitted successfully."


def test_tc12_subscription(driver):
    go(driver, SITE)
    box = wait(driver).until(EC.presence_of_element_located((By.ID, "susbscribe_email")))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", box)
    box.send_keys("oel.tester@example.com")
    driver.find_element(By.ID, "subscribe").click()
    wait(driver).until(lambda d: text_of(d.find_element(By.ID, "success-subscribe")) != "")
    msg = driver.find_element(By.ID, "success-subscribe")
    assert text_of(msg) == "You have been successfully subscribed!"


def test_tc13_product_detail(driver):
    open_product(driver, 1)
    info = text_of(driver.find_element(By.CSS_SELECTOR, ".product-information"))
    assert "Blue Top" in info
    assert "Rs. 500" in info
    assert "Availability: In Stock" in info
    assert "Brand: Polo" in info


def test_tc14_ui_and_api_show_same_products(driver):
    api_names = [p["name"] for p in requests.get(f"{SITE}/api/productsList", timeout=20).json()["products"]]
    go(driver, f"{SITE}/products")
    cards = wait(driver).until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".features_items .productinfo p")))
    ui_names = [text_of(c) for c in cards]
    assert len(ui_names) == len(api_names) == 34
    assert ui_names == api_names


def test_tc15_category_women_dress(driver):
    go(driver, f"{SITE}/category_products/1")
    assert heading(driver) == "WOMEN - DRESS PRODUCTS"
    names = [text_of(n) for n in driver.find_elements(By.CSS_SELECTOR, ".features_items .productinfo p")]
    assert len(names) > 0
    for n in names:
        assert "dress" in n.lower() or "saree" in n.lower()


def test_tc16_cart_total_and_remove(driver):
    add_to_cart(driver, "3")
    row = cart_rows(driver)[0]
    price = int(text_of(row.find_element(By.CSS_SELECTOR, ".cart_price p")).replace("Rs. ", ""))
    qty = int(text_of(row.find_element(By.CSS_SELECTOR, ".cart_quantity button")))
    total = int(text_of(row.find_element(By.CSS_SELECTOR, ".cart_total_price")).replace("Rs. ", ""))
    assert qty == 3
    assert total == price * qty
    row.find_element(By.CSS_SELECTOR, ".cart_quantity_delete").click()
    wait(driver).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#cart_info_table tbody tr")) == 0)
    assert "Cart is empty" in text_of(driver.find_element(By.ID, "empty_cart"))
