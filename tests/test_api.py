import os
import time

import pytest
import requests

API = os.getenv("API_URL", "https://automationexercise.com/api")
MAX_SECONDS = 2.0


def call(method, path, **kwargs):
    start = time.perf_counter()
    r = requests.request(method, API + path, timeout=20, **kwargs)
    return r, time.perf_counter() - start


def test_api01_get_all_products():
    r, secs = call("GET", "/productsList")
    assert r.status_code == 200
    assert secs < MAX_SECONDS
    data = r.json()
    assert data["responseCode"] == 200
    assert len(data["products"]) == 34
    for p in data["products"]:
        for field in ("id", "name", "price", "brand", "category"):
            assert field in p
        assert p["price"].startswith("Rs. ")


def test_api02_post_to_products_list_not_supported():
    r, secs = call("POST", "/productsList")
    assert secs < MAX_SECONDS
    data = r.json()
    assert data["responseCode"] == 405
    assert data["message"] == "This request method is not supported."


def test_api03_get_all_brands():
    r, secs = call("GET", "/brandsList")
    assert r.status_code == 200
    assert secs < MAX_SECONDS
    brands = r.json()["brands"]
    assert len(brands) > 0
    assert all("id" in b and "brand" in b for b in brands)


def test_api04_put_to_brands_list_not_supported():
    r, secs = call("PUT", "/brandsList")
    assert secs < MAX_SECONDS
    assert r.json()["responseCode"] == 405


def test_api05_search_product():
    r, secs = call("POST", "/searchProduct", data={"search_product": "top"})
    assert r.status_code == 200
    assert secs < MAX_SECONDS
    data = r.json()
    assert data["responseCode"] == 200
    assert len(data["products"]) == 14


def test_api06_search_without_parameter():
    r, secs = call("POST", "/searchProduct")
    assert secs < MAX_SECONDS
    data = r.json()
    assert data["responseCode"] == 400
    assert "search_product parameter is missing" in data["message"]


def test_api07_verify_login_with_unknown_user():
    r, secs = call("POST", "/verifyLogin", data={"email": "oel.nobody@example.com", "password": "x1"})
    assert secs < MAX_SECONDS
    data = r.json()
    assert data["responseCode"] == 404
    assert data["message"] == "User not found!"


def test_api08_verify_login_without_email():
    r, secs = call("POST", "/verifyLogin", data={"password": "x1"})
    assert secs < MAX_SECONDS
    assert r.json()["responseCode"] == 400


def test_api09_delete_verify_login_not_supported():
    r, secs = call("DELETE", "/verifyLogin")
    assert secs < MAX_SECONDS
    assert r.json()["responseCode"] == 405


def test_api10_user_detail_for_unknown_email():
    r, secs = call("GET", "/getUserDetailByEmail", params={"email": "oel.nobody@example.com"})
    assert secs < MAX_SECONDS
    assert r.json()["responseCode"] == 404


@pytest.mark.parametrize("method,path,expected", [
    ("POST", "/productsList", 405),
    ("POST", "/searchProduct", 400),
    ("POST", "/verifyLogin", 400),
])
def test_api11_http_status_matches_response_code(method, path, expected):
    r, _ = call(method, path)
    assert r.json()["responseCode"] == expected
    assert r.status_code == expected


def test_api12_responses_are_labelled_as_json():
    r, _ = call("GET", "/productsList")
    assert "application/json" in r.headers["Content-Type"]


def test_api13_brand_names_are_unique():
    brands = [b["brand"] for b in call("GET", "/brandsList")[0].json()["brands"]]
    duplicates = sorted({b for b in brands if brands.count(b) > 1})
    assert duplicates == []
