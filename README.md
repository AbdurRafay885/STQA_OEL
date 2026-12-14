# SQA OEL - Automation Exercise

Selenium (UI) and API tests for https://automationexercise.com, run automatically by GitHub Actions.

## Project structure

    .github/workflows/tests.yml   GitHub Actions pipeline (runs on every push)
    tests/conftest.py             headless Chrome setup, failure screenshots
    tests/test_ui.py              16 UI test cases (TC-01 to TC-16), data-driven
    tests/test_api.py             13 API test cases (API-01 to API-13)
    data/quantity.csv             BVA test data for the quantity field
    data/search.csv               ECP test data for the search box
    requirements.txt              Python packages

## Run on GitHub

1. Create a new repository on GitHub.
2. Upload all files and folders from this folder to the repository root (the `.github` folder must be at the top level).
3. Open the **Actions** tab. The workflow starts by itself on the first push; it can also be started with **Run workflow**.
4. When it finishes, open the run: the summary shows passed and failed tests, and **test-report** under Artifacts holds the HTML report and failure screenshots.

The run is marked as failed on purpose when tests find defects. The failures are the bugs logged in JIRA
(BUG-05 to BUG-12: quantity -1 and 0 accepted, no message for empty search, API status codes, Content-Type,
duplicate brands, slow product list). The live site is also sometimes overloaded, which can fail a page load.

## Run locally

    pip install -r requirements.txt
    pytest -v tests --junitxml=reports/junit.xml --html=reports/report.html --self-contained-html
