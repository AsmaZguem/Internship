import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pickle
import random
import subprocess
import psutil
import os

EMAIL = "first.choice.fcap.team@gmail.com"
PASSWORD = "336699Fcap"

def check_for_incapsula(driver, wait):
    """Check for Incapsula iframe and run ocr_click.py if detected."""
    try:
        iframe = wait.until(EC.presence_of_element_located((By.ID, "main-iframe")))
        if "_Incapsula_Resource" in iframe.get_attribute("src"):
            print("Incapsula iframe detected. Launching ocr_click.py.")
            try:
                subprocess.run(["python", "ocr_click.py"], check=True)
                print("Successfully executed ocr_click.py")
            except subprocess.CalledProcessError as e:
                print(f"Error executing ocr_click.py: {e}")
            return True
        return False
    except Exception:
        print("No Incapsula iframe detected.")
        return False

def get_chrome_pids():
    """Return a set of all chrome.exe PIDs."""
    return {p.pid for p in psutil.process_iter(['name']) if p.info['name'] == 'chrome.exe'}

def kill_new_chrome_processes(before_pids):
    """Kill only Chrome processes created after starting driver."""
    after_pids = get_chrome_pids()
    new_pids = after_pids - before_pids
    for pid in new_pids:
        try:
            psutil.Process(pid).kill()
            print(f"Killed Chrome process with PID: {pid}")
        except psutil.NoSuchProcess:
            pass

# --- main ---
before_pids = get_chrome_pids()   # record processes before driver start

options = uc.ChromeOptions()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--start-maximized")
options.add_argument("--disable-gpu")
options.add_argument("--remote-debugging-port=9222")
options.add_argument("--user-data-dir=C:/Temp/ChromeProfile")

driver = None
try:
    driver = uc.Chrome(options=options, service_args=["--verbose", "--log-path=chromedriver.log"])
    driver.get("https://www.copart.co.uk/login")
    print("Navigated to Copart login page.")

    wait = WebDriverWait(driver, 5)

    # Handle cookie consent
    try:
        cookie_button = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "onetrust-close-btn-handler")))
        cookie_button.click()
        print("Clicked cookie consent button.")
    except Exception as e:
        print(f"Error clicking cookie consent button: {e}")

    time.sleep(random.uniform(2, 5))

    # Login
    try:
        email_input = wait.until(EC.visibility_of_element_located((By.ID, "username")))
        password_input = driver.find_element(By.ID, "password")
        login_button = driver.find_element(By.CSS_SELECTOR, 'button[data-uname="loginSigninmemberbutton"]')
        
        email_input.send_keys(EMAIL)
        password_input.send_keys(PASSWORD)
        login_button.click()
        print("Submitted login.")
    except Exception as e:
        print(f"Error during login form submission: {e}")

    time.sleep(random.uniform(3, 7))

    check_for_incapsula(driver, wait)
    time.sleep(random.uniform(2, 5))

    try:
        close_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.close[ng-click='closeModal()']")))
        close_button.click()
        print("Clicked modal close button.")
    except Exception as e:
        print(f"Error clicking modal close button: {e}")

    if "login" in driver.current_url.lower():
        print("Login failed. Still on login page.")
    else:
        try:
            with open("copart_cookies.pkl", "wb") as f:
                pickle.dump(driver.get_cookies(), f)
            print("Cookies saved to copart_cookies.pkl.")
        except Exception as e:
            print(f"Error saving cookies: {e}")

except Exception as e:
    print(f"Error during execution: {e}")

finally:
    if driver:
        try:
            time.sleep(2)
            driver.quit()
            print("Driver closed successfully.")
        except Exception as e:
            print(f"Error quitting driver: {e}")
    # Kill only new processes
    kill_new_chrome_processes(before_pids)
    print("Ensured only cookie-creation Chrome processes are terminated.")
