from flask import Flask
from apscheduler.schedulers.background import BackgroundScheduler
import subprocess
import os
import datetime
import time
import psutil
import logging
from logging.handlers import RotatingFileHandler
import pytz
import socket  # For port check

app = Flask(__name__)

# Set project directories
FETCHER_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher"
FLASK_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\ProjectFlask"
APP_DIR = r"C:\Users\UK-CST-09\Desktop\CopartProject\App"
PYTHON_EXE = r"C:\Python313\python.exe"
NODE_EXE = r"node"  # Assumes node.exe is in PATH

# Configure logging
def setup_logging():
    log_dir_fetcher = os.path.join(FETCHER_DIR, "logs")
    log_dir_flask = os.path.join(FLASK_DIR, "logs")
    os.makedirs(log_dir_fetcher, exist_ok=True)
    os.makedirs(log_dir_flask, exist_ok=True)
    
    log_file = os.path.join(log_dir_fetcher, "refresh_auctions.log")
    flask_log = os.path.join(log_dir_flask, "flask_output.log")
    
    logger = logging.getLogger('SchedulerApp.' + str(time.time()))  # Unique logger name
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:  # Avoid adding multiple handlers
        # File handler with explicit UTF-8
        file_handler = RotatingFileHandler(log_file, maxBytes=10000000, backupCount=5, encoding='utf-8', errors='replace')
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # Console handler with UTF-8 and error replacement
        console_handler = logging.StreamHandler()
        console_handler.setStream(open(os.devnull, 'w', encoding='utf-8', errors='replace'))  # Or use sys.stdout with encoding
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    logger.info("Logging setup completed successfully")
    logger.info("Test file log entry - check refresh_auctions.log")  # Test log
    logger.handlers[0].flush()  # Flush file handler
    return logger, flask_log

logger, FLASK_LOG = setup_logging()

def validate_directories():
    """Validate that all required directories exist."""
    logger.info("Validating directories...")
    for directory in [FETCHER_DIR, FLASK_DIR, APP_DIR]:
        if not os.path.exists(directory):
            logger.error(f"Directory {directory} does not exist")
            return False
    logger.info("All directories validated successfully")
    return True

def terminate_flask_server():
    """Check and terminate any process running on port 5000."""
    logger.info(f"Checking for existing Flask server at {datetime.datetime.now().strftime('%H:%M:%S')}...")
    try:
        for conn in psutil.net_connections(kind='inet'):
            if conn.laddr.port == 5000 and conn.pid:
                try:
                    proc = psutil.Process(conn.pid)
                    logger.info(f"Terminating Flask server with PID {conn.pid}")
                    proc.terminate()
                    proc.wait(timeout=5)
                    logger.info(f"Terminated Flask server with PID {conn.pid}")
                    return True
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired) as e:
                    logger.error(f"Failed to terminate process with PID {conn.pid}: {str(e)}")
                    continue
    except (psutil.Error, OSError) as e:
        logger.error(f"Error checking network connections: {str(e)}")
    logger.info("No Flask server found on port 5000 or unable to terminate.")
    return False

def run_fetch_yards():
    """Run fetchYards.js and wait for completion."""
    logger.info(f"Running fetchYards.js at {datetime.datetime.now().strftime('%H:%M:%S')}...")
    try:
        os.chdir(FETCHER_DIR)
        if not os.path.exists("fetchYards.js"):
            logger.error("fetchYards.js not found in FETCHER_DIR")
            return False
        result = subprocess.run(
            [NODE_EXE, "fetchYards.js"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        logger.info(f"fetchYards.js stdout: {result.stdout}")
        logger.info(f"fetchYards.js stderr: {result.stderr}")
        if hasattr(logger, 'handlers') and logger.handlers:
            logger.handlers[0].flush()  # Force flush file handler
        
        if result.returncode != 0:
            logger.error(f"fetchYards.js failed with error code {result.returncode}")
            return False
        
        retry_count = 0
        while retry_count < 12:
            with open(logger.handlers[0].baseFilename, 'r', encoding='utf-8') as f:
                log_content = f.read()
                if "Saved" in log_content or "Copart UK auctions" in log_content:
                    logger.info(f"fetchYards.js completed successfully at {datetime.datetime.now().strftime('%H:%M:%S')}")
                    return True
            time.sleep(5)
            retry_count += 1
        logger.error("Timeout waiting for fetchYards.js completion")
        return False
    except Exception as e:
        logger.error(f"Error running fetchYards.js: {str(e)}")
        return False

def run_flask_app():
    """Start flask_app.py in the background."""
    logger.info(f"Starting flask_app.py at {datetime.datetime.now().strftime('%H:%M:%S')}...")
    try:
        os.chdir(FLASK_DIR)
        if not os.path.exists("flask_app.py"):
            logger.error("flask_app.py not found in FLASK_DIR")
            return None
        with open(FLASK_LOG, 'a', encoding='utf-8', errors='replace') as f:
            process = subprocess.Popen(
                [PYTHON_EXE, "flask_app.py"],
                stdout=f,
                stderr=f,
                text=True,
                encoding='utf-8',
                errors='replace'
            )
            logger.info(f"flask_app.py process started with PID {process.pid}")
            f.flush()  # Force flush Flask log
        time.sleep(5)
        logger.info(f"flask_app.py started in background at {datetime.datetime.now().strftime('%H:%M:%S')}")
        if hasattr(logger, 'handlers') and logger.handlers:
            logger.handlers[0].flush()
        return process.pid
    except Exception as e:
        logger.error(f"Error starting flask_app.py: {str(e)}")
        if hasattr(logger, 'handlers') and logger.handlers:
            logger.handlers[0].flush()
        return None

def run_main():
    """Run main.py."""
    logger.info(f"Running main.py at {datetime.datetime.now().strftime('%H:%M:%S')}...")
    try:
        os.chdir(APP_DIR)
        if not os.path.exists("main.py"):
            logger.error("main.py not found in APP_DIR")
            return False
        logger.info(f"Current directory: {os.getcwd()}")
        result = subprocess.run(
            [PYTHON_EXE, "main.py"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        logger.info(f"main.py stdout: {result.stdout}")
        logger.info(f"main.py stderr: {result.stderr}")
        if hasattr(logger, 'handlers') and logger.handlers:
            logger.handlers[0].flush()  # Force flush logs
        
        if result.returncode != 0:
            logger.error(f"main.py failed with error code {result.returncode}")
            return False
        logger.info(f"main.py completed successfully at {datetime.datetime.now().strftime('%H:%M:%S')}")
        return True
    except Exception as e:
        logger.error(f"Error running main.py: {str(e)}")
        return False

def run_all_tasks():
    """Execute all tasks in sequence."""
    logger.info("Starting run_all_tasks")
    if not validate_directories():
        logger.error("Directory validation failed, exiting run_all_tasks")
        return
    
    terminate_flask_server()
    if run_fetch_yards():
        run_flask_app()
        run_main()
    logger.info(f"All tasks completed at {datetime.datetime.now().strftime('%H:%M:%S')}")
    if hasattr(logger, 'handlers') and logger.handlers:
        logger.handlers[0].flush()  # Force flush logs

# Schedule tasks - Use interval for testing
scheduler = BackgroundScheduler(timezone=pytz.timezone('CET'))
scheduler.add_job(run_all_tasks, 'cron', day_of_week='mon-fri', hour=9, minute=15)
scheduler.add_job(run_all_tasks, 'cron', day_of_week='mon-fri', hour=15, minute=19)  # Revert after testing

@app.route('/')
def home():
    logger.info("Home endpoint accessed")
    return "Scheduler is running. Tasks are scheduled for weekdays at 9:15 AM and 3:10 PM CET."

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

if __name__ == '__main__':
    if is_port_in_use(5001):
        print("Port 5001 is already in use. Exiting.")  # Use print for startup check
        exit(1)
    logger.info(f"Starting application at {datetime.datetime.now(pytz.timezone('CET')).strftime('%Y-%m-%d %H:%M:%S')}")
    if hasattr(logger, 'handlers') and logger.handlers:
        logger.handlers[0].flush()
    scheduler.start()
    try:
        app.run(debug=False, host='0.0.0.0', port=5001)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutting down scheduler and application")
        scheduler.shutdown()