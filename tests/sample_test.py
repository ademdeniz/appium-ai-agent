"""
Sample Appium test — demonstrates the kind of test the AI agent analyzes.

To run locally:
  1. Start Appium: appium
  2. Configure device in etc/device/ (or pass capabilities directly)
  3. Run: python tests/sample_test.py

The agent in backend/ can analyze failures from this test by passing
the error message and stack trace to POST /run-agent.
"""

import unittest
import os
from appium import webdriver
from appium.options import AppiumOptions
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class LoginTest(unittest.TestCase):

    def setUp(self):
        options = AppiumOptions()
        options.load_capabilities({
            "platformName":    os.getenv("PLATFORM", "iOS"),
            "deviceName":      os.getenv("DEVICE_NAME", "iPhone 15"),
            "platformVersion": os.getenv("PLATFORM_VERSION", "17.0"),
            "app":             os.getenv("APP_PATH", "/path/to/MyApp.app"),
            "automationName":  "XCUITest",
        })
        self.driver = webdriver.Remote(
            os.getenv("APPIUM_URL", "http://127.0.0.1:4723"),
            options=options,
        )
        self.wait = WebDriverWait(self.driver, 10)

    def tearDown(self):
        if self.driver:
            self.driver.quit()

    def test_login_with_valid_credentials(self):
        """@smoke - Login with valid credentials should navigate to home."""
        username = self.wait.until(
            EC.presence_of_element_located((AppiumBy.ACCESSIBILITY_ID, "username-field"))
        )
        username.send_keys("test@example.com")

        password = self.driver.find_element(AppiumBy.ACCESSIBILITY_ID, "password-field")
        password.send_keys("password123")

        login_btn = self.driver.find_element(AppiumBy.ACCESSIBILITY_ID, "login-button")
        login_btn.click()

        home = self.wait.until(
            EC.presence_of_element_located((AppiumBy.ACCESSIBILITY_ID, "home-screen"))
        )
        self.assertTrue(home.is_displayed(), "Home screen should be visible after login")

    def test_login_with_invalid_password(self):
        """@regression - Invalid password should show error message."""
        username = self.wait.until(
            EC.presence_of_element_located((AppiumBy.ACCESSIBILITY_ID, "username-field"))
        )
        username.send_keys("test@example.com")

        password = self.driver.find_element(AppiumBy.ACCESSIBILITY_ID, "password-field")
        password.send_keys("wrongpassword")

        login_btn = self.driver.find_element(AppiumBy.ACCESSIBILITY_ID, "login-button")
        login_btn.click()

        error = self.wait.until(
            EC.presence_of_element_located((AppiumBy.ACCESSIBILITY_ID, "error-message"))
        )
        self.assertTrue(error.is_displayed(), "Error message should be visible")


if __name__ == "__main__":
    unittest.main()
