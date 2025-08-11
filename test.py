from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://practicetestautomation.com/practice-test-login/")
        page.fill("#username", "student")
        page.fill("#password", "Password123")
        page.locator("button:has-text('Submit')").click()
        # Wait for navigation explicitly instead of wait_for_url with pattern
        page.wait_for_load_state("networkidle", timeout=60000)
        # Confirm URL contains the expected endpoint
        assert "/logged-in-successfully" in page.url
        content = page.content().lower()
        assert "congratulations" in content or "successfully logged in" in content
        assert page.locator("button:has-text('Log out')").is_visible()
        browser.close()

if __name__ == "__main__":
    run()