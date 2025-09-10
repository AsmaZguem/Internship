import pyautogui
from PIL import Image
import time

# Configure pyautogui settings
pyautogui.PAUSE = 0.5  # Add a small delay to mimic human behavior

def click_button_with_image(image_path, confidence=0.8):
    """Locate a button by its image and click on it."""
    try:
        location = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if location:
            center = pyautogui.center(location)
            pyautogui.moveTo(center.x, center.y, duration=0.5)
            print(f"Found button at {pyautogui.position()} with confidence {confidence}")
            pyautogui.click()
            return True
        else:
            print(f"Button image '{image_path}' not found on screen.")
            return False
    except Exception as e:
        print(f"Error clicking button with image: {e}")
        return False

def main():
    # Path to the button image
    button_image = "button.png"  # Replace with the path to your button image
    
    # Give user time to switch to the correct window
    print("Starting in 3 seconds... Switch to the window with the button.")
    time.sleep(3)
    
    # Attempt to find and click the button
    if click_button_with_image(button_image):
        print("Successfully clicked the button!")
    else:
        print("Failed to click the button.")

if __name__ == "__main__":
    main()