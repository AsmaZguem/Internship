import os
import subprocess
import time
import datetime
import schedule
import logging
from flask import Flask, jsonify
import psutil
from pathlib import Path
from threading import Thread

app = Flask(__name__)

# Configuration
FETCHER_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher"
FLASK_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\ProjectFlask"
APP_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\App"
PYTHON_EXE = r"C:\Python313\python.exe"
NODE_EXE = "node"  # Assumes node is in PATH
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"  # Adjust if needed

# Setup logging
def setup_logging():
    current_time = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_dir_fetcher = os.path.join(FETCHER_DIR, "logs")
    log_dir_flask = os.path.join(FLASK_DIR, "logs")
    log_dir_app = os.path.join(APP_DIR, "logs")
    os.makedirs(log_dir_fetcher, exist_ok=True)
    os.makedirs(log_dir_flask, exist_ok=True)
    os.makedirs(log_dir_app, exist_ok=True)
    
    log_file = os.path.join(log_dir_fetcher, f"refresh_auctions_{current_time}.log")
    flask_log = os.path.join(log_dir_flask, f"flask_output_{current_time}.log")
    main_log = os.path.join(log_dir_app, f"main_output_{current_time}.log")
    
    # Create empty log files to ensure they exist
    Path(log_file).touch()
    Path(flask_log).touch()
    Path(main_log).touch()
    
    # Configure logging to both file and console
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers = []  # Clear existing handlers
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    stream_handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    
    logging.info("Logging initialized")
    return log_file, flask_log, main_log

# Validate directories, files, and Chrome
def validate_directories():
    for directory in [FETCHER_DIR, FLASK_DIR, APP_DIR]:
        if not os.path.exists(directory):
            logging.error(f"Directory {directory} does not exist")
            return False
    for file_path in [
        os.path.join(FETCHER_DIR, "fetchYards.js"),
        os.path.join(FLASK_DIR, "flask_app.py"),
        os.path.join(APP_DIR, "main.py"),
        os.path.join(APP_DIR, "create_cookie.py")
    ]:
        if not os.path.isfile(file_path):
            logging.error(f"File {file_path} does not exist")
            return False
    if not os.path.isfile(CHROME_PATH):
        logging.error(f"Chrome not found at {CHROME_PATH}")
        return False
    return True

# Check if port is in use and terminate if necessary
def check_and_terminate_port(port=5000):
    logging.info(f"Checking for existing Flask server on port {port}...")
    try:
        for conn in psutil.net_connections(kind='inet'):
            if conn.laddr.port == port and conn.pid:
                proc = psutil.Process(conn.pid)
                logging.info(f"Terminating Flask server with PID {conn.pid}")
                proc.terminate()
                proc.wait(timeout=5)
                logging.info(f"Terminated Flask server with PID {conn.pid}")
                return True
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error) as e:
        logging.error(f"Error checking port {port}: {str(e)}")
    logging.info(f"No process found on port {port}")
    return False

# Run fetchYards.js with retries
def run_fetch_yards(log_file, max_retries=3):
    logging.info("Running fetchYards.js...")
    os.chdir(FETCHER_DIR)
    for attempt in range(1, max_retries + 1):
        try:
            result = subprocess.run(
                [NODE_EXE, "fetchYards.js"],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=300
            )
            # Write output to log file safely
            with open(log_file, "a", encoding='utf-8') as f:
                stdout = result.stdout or ""
                stderr = result.stderr or ""
                f.write(stdout)
                f.write(stderr)
            if result.returncode != 0:
                logging.error(f"fetchYards.js attempt {attempt} failed with error code {result.returncode}: {stderr}")
                if attempt < max_retries:
                    logging.info(f"Retrying fetchYards.js ({attempt + 1}/{max_retries})...")
                    time.sleep(10)
                    continue
                return False
            
            # Check for successful execution
            retry_count = 0
            while retry_count < 12:
                with open(log_file, "r", encoding='utf-8') as f:
                    log_content = f.read()
                    if "Saved" in log_content or "Copart UK auctions" in log_content:
                        logging.info("fetchYards.js completed successfully")
                        return True
                time.sleep(5)
                retry_count += 1
            logging.error("Timeout waiting for fetchYards.js completion")
            if attempt < max_retries:
                logging.info(f"Retrying fetchYards.js ({attempt + 1}/{max_retries})...")
                time.sleep(10)
            else:
                return False
        except subprocess.SubprocessError as e:
            logging.error(f"Error running fetchYards.js on attempt {attempt}: {str(e)}")
            if attempt < max_retries:
                logging.info(f"Retrying fetchYards.js ({attempt + 1}/{max_retries})...")
                time.sleep(10)
            else:
                return False
    return False

# Start flask_app.py
def start_flask_app(flask_log):
    logging.info("Starting flask_app.py...")
    os.chdir(FLASK_DIR)
    try:
        flask_process = subprocess.Popen(
            [PYTHON_EXE, "flask_app.py"],
            stdout=open(flask_log, "a", encoding='utf-8'),
            stderr=subprocess.STDOUT,
            text=True
        )
        logging.info("Waiting for Flask server to initialize...")
        time.sleep(5)
        if flask_process.poll() is None:
            logging.info("flask_app.py started in background")
            return True
        else:
            logging.error("flask_app.py failed to start")
            return False
    except subprocess.SubprocessError as e:
        logging.error(f"Error starting flask_app.py: {str(e)}")
        return False

# Run main.py and wait for completion
def run_main(main_log):
    logging.info("Starting main.py...")
    os.chdir(APP_DIR)
    try:
        result = subprocess.run(
            [PYTHON_EXE, "main.py"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        # Write output to log file
        with open(main_log, "a", encoding='utf-8') as f:
            stdout = result.stdout or ""
            stderr = result.stderr or ""
            f.write(stdout)
            f.write(stderr)
        if result.returncode != 0:
            logging.error(f"main.py failed with return code {result.returncode}")
            return False
        logging.info("main.py completed successfully")
        return True
    except Exception as e:
        logging.error(f"Error running main.py: {str(e)}")
        return False

# Main task to run at scheduled times
def run_scheduled_task():
    logging.info("Starting scheduled task")
    log_file, flask_log, main_log = setup_logging()
    if not validate_directories():
        logging.error("Validation failed, stopping task")
        return
    
    check_and_terminate_port()
    if run_fetch_yards(log_file):
        if start_flask_app(flask_log):
            run_main(main_log)
    else:
        logging.warning("fetchYards.js failed, continuing with remaining tasks")
        if start_flask_app(flask_log):
            run_main(main_log)
    logging.info("All tasks completed")

# Flask endpoint to check status
@app.route('/status')
def status():
    jobs = schedule.get_jobs()
    next_runs = {job.at_time.strftime("%H:%M"): job.next_run for job in jobs if job.at_time}
    return jsonify({
        "status": "Scheduler running",
        "next_run_0926": str(next_runs.get("09:26", "Not scheduled")),
        "next_run_1237": str(next_runs.get("12:37", "Not scheduled"))
    })

# Schedule tasks for weekdays only
for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']:
    getattr(schedule.every(), day).at("09:26").do(run_scheduled_task)
    getattr(schedule.every(), day).at("12:37").do(run_scheduled_task)

# Main loop to keep scheduler running
def run_scheduler():
    logging.info("Scheduler started")
    # Run task immediately for testing
    # run_scheduled_task()  # Comment this out if not needed for production
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    # Initialize logging for startup
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    logging.info("Starting application")
    
    # Start Flask app in a separate thread
    flask_thread = Thread(target=lambda: app.run(debug=False, host="0.0.0.0", port=5001))
    flask_thread.daemon = True
    flask_thread.start()
    
    # Run scheduler
    run_scheduler()