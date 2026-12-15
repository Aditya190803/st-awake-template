# Wake Up Streamlit Apps

A GitHub Actions workflow and Python script that keep Streamlit Community Cloud apps from staying asleep.

## How it works

1. `wake_up_streamlit.py` opens each app from `streamlit_app.py` in headless Chrome using Selenium.
2. If the page shows the Streamlit sleep screen (the "Zzzz" message or the "Yes, get this app back up!" button), the script clicks the wake button and waits for the app to load.
3. Each app ends up as **awake** (it was already running), **woken** (it was asleep and is now running) or **errors** (it couldn't be confirmed).
4. The GitHub Actions workflow runs the script on a schedule, on pushes to `main`, and when started by hand.

## Repository contents

* `streamlit_app.py`: the list of app URLs to keep awake.
* `wake_up_streamlit.py`: the script that checks and wakes the apps.
* `.github/workflows/wake_up.yml.sample`: the workflow. Rename it to `wake_up.yml` to turn it on.
* `requirements.txt`: the Python dependencies.

## Usage

1. Create your own copy with **Use this template** (or fork the repository).
2. Replace the example URLs in `streamlit_app.py` with your app URLs.
3. Rename `.github/workflows/wake_up.yml.sample` to `.github/workflows/wake_up.yml` and push to `main`.
4. In a fork, open the **Actions** tab and enable workflows, because GitHub doesn't run them in forks until you do.
5. Start the first run from **Actions > Wake Up Streamlit Apps > Run workflow** to check that it works.

GitHub turns off scheduled workflows in public repositories after 60 days without any repository activity. If that happens, re-enable the workflow from the **Actions** tab.

### Running locally

```bash
pip install -r requirements.txt
python wake_up_streamlit.py
```

You need Google Chrome or Chromium installed. If the default paths (`/usr/bin/chromium` and `/usr/bin/chromedriver`, which exist on GitHub's Ubuntu runners) aren't on your machine, Selenium finds a browser and a matching driver for you.

## Configuration

All settings are optional environment variables.

| Variable | Default | What it does |
| --- | --- | --- |
| `MAX_CONCURRENT_APPS` | `5` | How many apps are checked at the same time. |
| `SITE_WAIT_SECONDS` | `25` | How long to wait for an app page or the sleep screen. |
| `BUTTON_APPEAR_WAIT_SECONDS` | `12` | How long to wait for the wake button once the sleep screen shows. |
| `WAKE_CONFIRM_WAIT_SECONDS` | `120` | How long to wait for a woken app to load. |
| `WAKE_CLICK_RETRIES` | `3` | How many times to click the wake button. |
| `BROWSER_PAGELOAD_TIMEOUT_SECONDS` | `5` | The browser's page load timeout. |
| `FAIL_ON_ERRORS` | `1` | Exit with an error when any app fails, so the workflow run shows as failed. Set to `0` to turn this off. |
| `ENFORCE_WAKE_INTERVAL` | `0` | Set to `1` to skip a run when the last successful run was less than `WAKE_INTERVAL_HOURS` ago. |
| `WAKE_INTERVAL_HOURS` | `10` | The minimum time between runs when `ENFORCE_WAKE_INTERVAL` is on. |
| `WAKE_STATE_FILE` | `wakeup_state.json` | Where the time of the last successful run is kept. |
| `WAKE_LOG_FILE` | `wakeup_log.txt` | Where the log is written. |
| `CHROME_BINARY` | `/usr/bin/chromium` | The browser to use. |
| `CHROMEDRIVER_PATH` | `/usr/bin/chromedriver` | The ChromeDriver to use. |
| `CHROME_USER_DATA_DIR` | (none) | A Chrome profile folder to use. Apps are then checked one at a time. |
| `CHROME_PROFILE_DIRECTORY` | (none) | The profile inside `CHROME_USER_DATA_DIR`. |

The state file isn't kept between GitHub Actions runs, so `ENFORCE_WAKE_INTERVAL` only helps when you run the script somewhere the file persists.

## Log file

The script writes its output to `wakeup_log.txt`, including:

* When each run started and finished
* The result for each app, with the reason for any failure
* A count of awake, woken and failed apps

The workflow uploads the log as an artifact named `wakeup-log` after every run, including failed ones.

## Schedule

The workflow runs every 6 hours, on pushes to `main`, and when you start it by hand. Streamlit Community Cloud puts apps to sleep after 12 hours without traffic, and scheduled runs can start late, so 6 hours leaves a safe margin. Change the `cron` line in the workflow to run more or less often.
