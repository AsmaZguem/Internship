import undetected_chromedriver as uc
import requests
import time
import random
import json
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import pickle
import subprocess
import psutil
import os

# API configuration for CAPTCHA-solving service
API_KEY = "3addfa2ece5f881f33d5adba6cf174d8"  # Replace with your SolveCaptcha API key
PAGEURL = "https://www.copart.co.uk"  # Base URL for CAPTCHA solving
JSON_FILE = r'C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher\data\copart_auctions.json'
FLASK_ENDPOINT = "http://127.0.0.1:5000/receive_price"

# Function to get Chrome PIDs
def get_chrome_pids():
    """Return a set of all chrome.exe PIDs."""
    return {p.pid for p in psutil.process_iter(['name']) if p.info['name'] == 'chrome.exe'}

# Function to kill new Chrome processes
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

# Function to solve hCaptcha using SolveCaptcha API
def solve_hcaptcha(driver, sitekey):
    in_url = "https://api.solvecaptcha.com/in.php"
    payload = {
        'key': API_KEY,
        'method': 'hcaptcha',
        'sitekey': sitekey,
        'pageurl': PAGEURL,
        'json': 1
    }
    try:
        response = requests.post(in_url, data=payload)
        result = response.json()
        if result.get("status") != 1:
            print("Error sending CAPTCHA request:", result.get("request"))
            return None
        captcha_id = result.get("request")
        print("Received captcha_id:", captcha_id)

        res_url = "https://api.solvecaptcha.com/res.php"
        for _ in range(12):  # Try for up to 60 seconds
            params = {'key': API_KEY, 'action': 'get', 'id': captcha_id, 'json': 1}
            res = requests.get(res_url, params=params)
            data = res.json()
            if data.get("status") == 1:
                print("CAPTCHA solved successfully!")
                return data.get("request")
            elif data.get("request") == "CAPCHA_NOT_READY":
                print("CAPTCHA not ready yet, waiting 5 seconds...")
                time.sleep(5)
            else:
                print("Error retrieving CAPTCHA solution:", data.get("request"))
                return None
        print("CAPTCHA solving timed out.")
        return None
    except Exception as e:
        print(f"Error in solve_hcaptcha: {e}")
        return None

# Function to set CAPTCHA token in form fields
def set_captcha_token(driver, token):
    try:
        driver.find_element(By.NAME, "h-captcha-response")
    except Exception:
        driver.execute_script("""
            var input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'h-captcha-response';
            document.body.appendChild(input);
        """)
    try:
        driver.find_element(By.NAME, "g-recaptcha-response")
    except Exception:
        driver.execute_script("""
            var input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'g-recaptcha-response';
            document.body.appendChild(input);
        """)
    driver.execute_script(f"""
        document.getElementsByName('h-captcha-response')[0].value = '{token}';
        document.getElementsByName('g-recaptcha-response')[0].value = '{token}';
    """)
    print("CAPTCHA token inserted into form fields.")
    time.sleep(random.uniform(5, 10))

# Function to show visual feedback
def show_visual_feedback(driver):
    driver.execute_script("""
        var banner = document.createElement('div');
        banner.innerText = 'CAPTCHA Solved!';
        banner.style.position = 'fixed';
        banner.style.top = '0';
        banner.style.left = '0';
        banner.style.width = '100%';
        banner.style.backgroundColor = 'green';
        banner.style.color = 'white';
        banner.style.fontSize = '24px';
        banner.style.fontWeight = 'bold';
        banner.style.textAlign = 'center';
        banner.style.zIndex = '9999';
        banner.style.padding = '10px';
        document.body.appendChild(banner);
    """)
    time.sleep(random.uniform(5, 10))

# Function to check for Incapsula iframe
def check_for_incapsula(driver, wait):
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

# Function to process a single URL in a new browser instance
def process_auction_url(url, cookies, yard_number, lane, max_retries=3):
    for attempt in range(1, max_retries + 1):
        # Initialize fresh ChromeOptions for each attempt
        options = uc.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        options.add_argument("--remote-debugging-port=9222")
        options.add_argument("--user-data-dir=C:/Temp/ChromeProfile/Auction_" + str(random.randint(1000, 9999)))

        driver = None
        before_pids = get_chrome_pids()  # Record PIDs before starting this driver
        try:
            driver = uc.Chrome(options=options, service_args=["--verbose", "--log-path=chromedriver.log"])
            driver.set_page_load_timeout(30)

            # Load the base domain
            driver.get("https://www.copart.co.uk")
            time.sleep(random.uniform(7, 15))

            # Clear existing cookies
            driver.delete_all_cookies()
            time.sleep(random.uniform(5, 10))

            # Load cookies
            for cookie in cookies:
                driver.add_cookie(cookie)
            print("Cookies loaded into browser.")
            time.sleep(random.uniform(5, 10))

            # Simulate human behavior
            actions = ActionChains(driver)
            actions.move_by_offset(100, 100).perform()
            driver.execute_script("window.scrollTo(0, 500);")
            time.sleep(random.uniform(5, 10))

            # Navigate to the target URL
            try:
                driver.get(url)
                print(f"Navigated to {url}")
            except Exception as e:
                print(f"Page load timeout for {url} (Attempt {attempt}/{max_retries}): {e}")
                if attempt < max_retries:
                    print(f"Retrying... ({attempt + 1}/{max_retries})")
                    time.sleep(random.uniform(5, 10))
                    continue
                return None, None, None, None

            time.sleep(random.uniform(7, 12))

            # Check for CAPTCHA
            wait = WebDriverWait(driver, 15)
            if "datadome" in driver.current_url.lower():
                print("CAPTCHA detected. Attempting to solve...")
                try:
                    sitekey_element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-sitekey]')))
                    sitekey = sitekey_element.get_attribute("data-sitekey")
                    print("Extracted sitekey:", sitekey)
                    time.sleep(random.uniform(3, 6))

                    token = solve_hcaptcha(driver, sitekey)
                    if token:
                        set_captcha_token(driver, token)
                        show_visual_feedback(driver)
                        print("CAPTCHA solved and token set.")

                        # Submit CAPTCHA form
                        try:
                            submit_button = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
                            submit_button.click()
                            print("CAPTCHA form submitted.")
                            time.sleep(random.uniform(5, 10))
                        except Exception as e:
                            print("Error submitting CAPTCHA form:", e)

                        driver.get(url)
                    else:
                        print("Failed to solve CAPTCHA.")
                        if attempt < max_retries:
                            print(f"Retrying... ({attempt + 1}/{max_retries})")
                            time.sleep(random.uniform(5, 10))
                            continue
                        return None, None, None, None
                except Exception as e:
                    print("Error detecting CAPTCHA sitekey:", e)
                    if attempt < max_retries:
                        print(f"Retrying... ({attempt + 1}/{max_retries})")
                        time.sleep(random.uniform(5, 10))
                        continue
                    return None, None, None, None

            # Check for Incapsula
            if check_for_incapsula(driver, wait):
                driver.get(url)  # Retry URL after Incapsula handling
                time.sleep(random.uniform(5, 10))

            # Check for and click the "I Agree" button
            try:
                agree_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.cprt-btn-blue")))
                agree_button.click()
                print("Clicked 'I Agree' button.")
                time.sleep(random.uniform(5, 10))
            except Exception as e:
                print(f"No 'I Agree' button found for {url} (Attempt {attempt}/{max_retries}): {e}")
                if attempt < max_retries:
                    print(f"Retrying... ({attempt + 1}/{max_retries})")
                    time.sleep(random.uniform(7, 20))
                    continue
                return None, None, None, None

            # Wait for the dashboard to load
            try:
                dashboard_element = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "body")))
                print("Dashboard loaded successfully.")
                time.sleep(random.uniform(3, 7))
            except Exception as e:
                print("Error loading dashboard:", e)
                if attempt < max_retries:
                    print(f"Retrying... ({attempt + 1}/{max_retries})")
                    time.sleep(random.uniform(7, 12))
                    continue
                return None, None, None, None

            # Verify dashboard access
            if "auctionDashboard" in driver.current_url:
                print("Auction dashboard accessed.")
                redirect_url = f"https://g2auction.copart.co.uk/g2/auctions.html?siteLanguage=en&appId=g2#{yard_number}-{lane}"
                try:
                    driver.get(redirect_url)
                    print(f"Redirected to {redirect_url}")
                    time.sleep(random.uniform(7, 12))
                    if "g2auction.copart.co.uk/g2" in driver.current_url:
                        print("Redirected to new auction URL successfully.")
                        time.sleep(random.uniform(5, 10))
                        # Inject and execute JavaScript code
                        js_code = """
                            function debounce(fn, delay) {
                                let timeout;
                                return (...args) => {
                                    clearTimeout(timeout);
                                    timeout = setTimeout(() => fn(...args), delay);
                                };
                            }
                            const observerCallback = debounce(() => {
                                const lotLink = document.querySelector('a[data-uname="lot-details-value"]') || 
                                                document.querySelector('a[href*="copart.co.uk/lot"]');
                                const lotId = lotLink ? lotLink.textContent.trim() : 'UNKNOWN LOT';
                                const svgTextElements = document.querySelectorAll('svg text');
                                const priceEl = [...document.querySelectorAll('text.ng-star-inserted')]
                                    .find(el => el.textContent.trim().startsWith('£'));
                                const bonusText = [...svgTextElements].some(el => el.textContent.trim() === 'Bonus') ||
                                                  document.querySelector('.contentscrolldiv-MACRO')?.textContent.includes('Bonus Time');
                                const timeText = [...svgTextElements].some(el => el.textContent.trim() === 'Time!');
                                const data = { 
                                    lotId,
                                    YardName: arguments[0],
                                    Lane: arguments[1],
                                    timestamp: new Date().toISOString()
                                };
                                if (priceEl) {
                                    data.price = priceEl.textContent ? priceEl.textContent.trim() : priceEl;
                                    console.log(`LOT ${lotId} - PRICE NOW: ${data.price}`);
                                } else {
                                    console.warn(`LOT ${lotId} - No price found. SVG texts: ${[...svgTextElements].map(el => el.textContent.trim())}`);
                                }
                                if (bonusText && timeText) {
                                    data.bonusTime = true;
                                    console.log(`LOT ${lotId} - BONUS TIME DETECTED`);
                                }
                                if (data.lotId !== 'UNKNOWN LOT') {
                                    sendToFlask(data);
                                    console.log(`LOT ${lotId} - Data sent: ${JSON.stringify(data)}`);
                                } else {
                                    console.warn('No lot ID found. Body snippet: ', document.body.innerHTML.substring(0, 500));
                                }
                            }, 100);
                            function sendToFlask(data, retries = 3) {
                                fetch('http://127.0.0.1:5000/receive_price', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify(data)
                                })
                                .then(res => {
                                    if (!res.ok) throw new Error(`HTTP error! Status: ${res.status}`);
                                    return res.json();
                                })
                                .then(data => console.log('Flask Response:', data))
                                .catch(err => {
                                    console.error('Error sending to Flask:', err);
                                    if (retries > 0) {
                                        console.log(`Retrying... (${retries} attempts left)`);
                                        setTimeout(() => sendToFlask(data, retries - 1), 1500);
                                    }
                                });
                            }
                            function sendAuctionEndData() {
                                if (window.auctionEndedSent) return;
                                window.auctionEndedSent = true;
                                const data = { 
                                    lotId: 'LANE_ENDED', 
                                    auctionEnded: true,
                                    YardName: arguments[0],
                                    Lane: arguments[1],
                                    timestamp: new Date().toISOString()
                                };
                                console.log(`LANE ${data.YardName}-${data.Lane} - FINAL AUCTION ENDED DETECTED`);
                                sendToFlask(data);
                                window.auctionEnded = true;
                            }
                            function checkAuctionEnd() {
                                const auctionEnded = document.querySelector('div.sale-end.text-center')?.textContent.trim() === 'Auction Ended';
                                if (auctionEnded) {
                                    sendAuctionEndData();
                                    console.log('Final auction end detected.');
                                }
                            }
                            function observeElements() {
                                const container = document.querySelector('body') || document;
                                if (container) {
                                    new MutationObserver(observerCallback).observe(container, { childList: true, subtree: true, characterData: true });
                                    console.log('Observers set up successfully.');
                                } else {
                                    console.warn('Failed to set up observers: Container not found.');
                                    checkAuctionEnd();
                                }
                            }
                            window.auctionEndedSent = false;
                            setTimeout(() => {
                                const waitForElements = setInterval(() => {
                                    const lotLink = document.querySelector('a[data-uname="lot-details-value"]') || 
                                                    document.querySelector('a[href*="copart.co.uk/lot"]');
                                    if (lotLink) {
                                        clearInterval(waitForElements);
                                        observeElements();
                                    } else {
                                        console.warn('Lot ID link not found. Checking for auction end...');
                                        checkAuctionEnd();
                                    }
                                }, 50);
                            }, 5000);
                            setInterval(checkAuctionEnd, 3000);
                        """
                        driver.execute_script(js_code, yard_number, lane)
                        print("JavaScript code injected and executed.")
                        return driver, yard_number, lane, before_pids
                    else:
                        print("Failed to access redirected URL.")
                        if attempt < max_retries:
                            print(f"Retrying... ({attempt + 1}/{max_retries})")
                            time.sleep(random.uniform(3, 5))
                            continue
                        return None, None, None, None
                except Exception as e:
                    print(f"Error redirecting to new URL (Attempt {attempt}/{max_retries}): {e}")
                    if attempt < max_retries:
                        print(f"Retrying... ({attempt + 1}/{max_retries})")
                        time.sleep(random.uniform(3, 5))
                        continue
                    return None, None, None, None
            else:
                print("Dashboard access failed.")
                if attempt < max_retries:
                    print(f"Retrying... ({attempt + 1}/{max_retries})")
                    time.sleep(random.uniform(3, 5))
                    continue
                return None, None, None, None

        except Exception as e:
            print(f"Error processing URL {url} (Attempt {attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                print(f"Retrying... ({attempt + 1}/{max_retries})")
                time.sleep(random.uniform(5, 10))
                continue
            return None, None, None, None

# Main script
def main():
    # Load cookies
    try:
        with open("copart_cookies.pkl", "rb") as f:
            cookies = pickle.load(f)
    except Exception as e:
        print("Error loading cookies:", e)
        return

    # Load JSON data
    try:
        with open(JSON_FILE, 'r') as file:
            auctions_data = json.load(file)
    except Exception as e:
        print("Error loading JSON file:", e)
        return
    current_date = int(datetime.now().strftime('%Y%m%d'))
    live_auctions = [
        auction for auction in auctions_data
        if auction["auctionDate"]["dateAsInt"] == current_date and auction["isLive"]
    ]

    # Debugging output
    current_time_cet = datetime.now().strftime('%H:%M')
    current_minutes = (datetime.now().hour * 60) + datetime.now().minute
    print(f"Current time: {current_time_cet} ({current_minutes} minutes)")
    print(f"Found {len(live_auctions)} live auctions: {[auction['saleName'] for auction in live_auctions]}")

    # List to keep track of drivers and their identifiers
    drivers = []

    # Open each auction URL in a new browser window
    for auction in live_auctions:
        for yard in auction["yards"]:
            lane = yard["lane"].replace(" ", "")
            url = f"https://www.copart.co.uk/auctionDashboard?auctionDetails={yard['number']}-{lane}"
            print(f"Processing: {url}")
            driver, yard_number, lane_id, before_pids = process_auction_url(url, cookies, yard['number'], lane)
            if driver:
                drivers.append({"driver": driver, "yard_number": yard_number, "lane": lane_id, "before_pids": before_pids})
            time.sleep(random.uniform(2, 5))

    # Poll drivers for auction end or 4 PM and close windows
    print("All auction URLs opened. Polling for auction end or 4 PM to close windows. Press Ctrl+C to stop.")
    try:
        while drivers:
            current_hour = datetime.now().hour
            if current_hour >= 16:
                print("Closing all browsers (4 PM reached)...")
                for driver_info in drivers[:]:
                    try:
                        driver_info["driver"].quit()
                        print(f"Closed driver for Yard {driver_info['yard_number']}-{driver_info['lane']}")
                    except Exception as e:
                        print(f"Error closing driver for Yard {driver_info['yard_number']}-{driver_info['lane']}: {e}")
                    kill_new_chrome_processes(driver_info["before_pids"])
                    drivers.remove(driver_info)
                break

            for driver_info in drivers[:]:
                driver = driver_info["driver"]
                yard_number = driver_info["yard_number"]
                lane = driver_info["lane"]
                before_pids = driver_info["before_pids"]
                try:
                    auction_ended = driver.execute_script("return window.auctionEnded === true;")
                    if auction_ended:
                        print(f"Closing browser for Yard {yard_number}-{lane} (Auction Ended)")
                        driver.quit()
                        kill_new_chrome_processes(before_pids)
                        drivers.remove(driver_info)
                    else:
                        print(f"Still monitoring Yard {yard_number}-{lane}")
                except Exception as e:
                    print(f"Error checking auction end for Yard {yard_number}-{lane}: {e}")
                    driver.quit()
                    kill_new_chrome_processes(before_pids)
                    drivers.remove(driver_info)
            time.sleep(10)
    except KeyboardInterrupt:
        print("\nClosing all browsers...")
        for driver_info in drivers:
            try:
                driver_info["driver"].quit()
                print(f"Closed driver for Yard {driver_info['yard_number']}-{driver_info['lane']}")
            except Exception as e:
                print(f"Error closing driver for Yard {driver_info['yard_number']}-{driver_info['lane']}: {e}")
            kill_new_chrome_processes(driver_info["before_pids"])

if __name__ == "__main__":
    main()