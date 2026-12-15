import asyncio
import importlib
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import wake_up_streamlit as wake  # noqa: E402


class FakeElement:
    def __init__(self, text=""):
        self.text = text
        self.clicked = 0

    def is_displayed(self):
        return True

    def is_enabled(self):
        return True

    def click(self):
        self.clicked += 1


class FakeSleepingDriver:
    """Shows the Streamlit sleep page until the wake button is clicked."""

    def __init__(self):
        self.button = FakeElement()
        self.awake = False
        self.quit_called = False

    def set_page_load_timeout(self, _):
        pass

    def get(self, _):
        pass

    def execute_script(self, script, *args):
        if "readyState" in script:
            return "complete"
        if "click" in script:
            self.button.click()
        return None

    def find_elements(self, by, value):
        if not self.awake and "wakeup-button" in value:
            return [self.button]
        if self.awake and "stAppViewContainer" in value:
            return [FakeElement()]
        return []

    def find_element(self, by, value):
        if self.button.clicked:
            self.awake = True
        if self.awake:
            return FakeElement("My dashboard " * 5)
        return FakeElement("Zzzz This app has gone to sleep due to inactivity.")

    def quit(self):
        self.quit_called = True


class CheckSiteTests(unittest.TestCase):
    def test_sleeping_app_is_woken(self):
        driver = FakeSleepingDriver()
        with mock.patch.object(wake, "create_driver", return_value=driver), \
                mock.patch.object(wake.time, "sleep"):
            state, _ = wake.check_site("https://example.streamlit.app/")
        self.assertEqual(state, "woken")
        self.assertEqual(driver.button.clicked, 1)
        self.assertTrue(driver.quit_called)


class CreateDriverTests(unittest.TestCase):
    def test_missing_paths_fall_back_to_selenium_manager(self):
        with mock.patch.object(wake, "CHROME_BINARY", "/no/such/chrome"), \
                mock.patch.object(wake, "CHROMEDRIVER_PATH", "/no/such/chromedriver"), \
                mock.patch.object(wake.webdriver, "Chrome") as chrome:
            wake.create_driver()
        options = chrome.call_args.kwargs["options"]
        service = chrome.call_args.kwargs["service"]
        self.assertEqual(options.binary_location, "")
        self.assertEqual(service.path, "")  # empty path means Selenium Manager

    def test_existing_paths_are_used(self):
        with tempfile.NamedTemporaryFile() as browser, \
                tempfile.NamedTemporaryFile() as driver, \
                mock.patch.object(wake, "CHROME_BINARY", browser.name), \
                mock.patch.object(wake, "CHROMEDRIVER_PATH", driver.name), \
                mock.patch.object(wake.webdriver, "Chrome") as chrome:
            wake.create_driver()
            options = chrome.call_args.kwargs["options"]
            service = chrome.call_args.kwargs["service"]
            self.assertEqual(options.binary_location, browser.name)
            self.assertEqual(service.path, driver.name)


class MainTests(unittest.TestCase):
    def run_main(self, results):
        with tempfile.TemporaryDirectory() as tmp:
            state_file = os.path.join(tmp, "state.json")
            log_file = os.path.join(tmp, "log.txt")
            urls = list(results)
            with mock.patch.object(wake, "STATE_FILE", state_file), \
                    mock.patch.object(wake, "LOG_FILE", log_file), \
                    mock.patch.object(wake, "UNIQUE_STREAMLIT_APPS", urls), \
                    mock.patch.object(wake, "check_site", side_effect=lambda url: results[url]):
                summary = asyncio.run(wake.main())
            return summary, os.path.exists(state_file)

    def test_successful_run_records_state(self):
        summary, state_written = self.run_main({"https://a/": ("awake", "ok")})
        self.assertEqual(summary["errors"], 0)
        self.assertTrue(state_written)

    def test_failed_run_does_not_record_state(self):
        summary, state_written = self.run_main({
            "https://a/": ("awake", "ok"),
            "https://b/": ("errors", "timed out"),
        })
        self.assertEqual(summary["errors"], 1)
        self.assertFalse(state_written)


class ConfigTests(unittest.TestCase):
    def tearDown(self):
        importlib.reload(wake)

    def test_shared_profile_forces_one_app_at_a_time(self):
        with mock.patch.dict(os.environ, {
            "CHROME_USER_DATA_DIR": "/tmp/profile",
            "MAX_CONCURRENT_APPS": "5",
        }):
            importlib.reload(wake)
            self.assertEqual(wake.MAX_CONCURRENT_APPS, 1)


if __name__ == "__main__":
    unittest.main()
