import subprocess
import sys
import time

def run_create_cookie():
    print("Starting cookie creation process...")
    try:
        # Run create_cookie.py
        result = subprocess.run([sys.executable, "create_cookie.py"], 
                              capture_output=True, 
                              text=True, 
                              check=True)
        print("Cookie creation output:", result.stdout)
        if "Cookies saved" in result.stdout:
            print("Cookie creation successful")
            return True
        else:
            print("Cookie creation failed")
            return False
    except subprocess.CalledProcessError as e:
        print("Error running create_cookie.py:", e)
        print("Error output:", e.stderr)
        return False

def run_open_live_auctions():
    print("Starting live auctions process...")
    try:
        # Run openLiveAuctions.py
        result = subprocess.run([sys.executable, "openLiveAuctions.py"], 
                              capture_output=True, 
                              text=True, 
                              check=True)
        print("Live auctions output:", result.stdout)
        # Check for browser closure confirmation in the output
        if "Closing browser for Yard" in result.stdout:
            print("Detected window messages in output.")
        if result.returncode == 0:
            print("All windows successfully closed (subprocess completed).")
            return True
        return False
    except subprocess.CalledProcessError as e:
        print("Error running openLiveAuctions.py:", e)
        print("Error output:", e.stderr)
        return False

def main():
    print("Starting Copart automation process...")
    
    # Run cookie creation first
    if run_create_cookie():
        # Small delay to ensure cookies are fully saved
        time.sleep(2)
        # Proceed to run live auctions
        if run_open_live_auctions():
            print("Launching Update.py to process auction data...")
            try:
                # Run Update.py
                result = subprocess.run([sys.executable, "Update.py"], 
                                      capture_output=True, 
                                      text=True, 
                                      check=True)
                print("Update.py output:", result.stdout)
                if result.returncode == 0:
                    print("Update.py completed successfully.")
                else:
                    print("Update.py failed.")
            except subprocess.CalledProcessError as e:
                print("Error running Update.py:", e)
                print("Error output:", e.stderr)
            print("Copart automation process completed.")
        else:
            print("Aborting: Live auctions process failed.")
    else:
        print("Aborting: Cookie creation failed.")

if __name__ == "__main__":
    main()