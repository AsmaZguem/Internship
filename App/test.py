import undetected_chromedriver as uc
import re

driver = uc.Chrome()
version = driver.capabilities['chrome']['chromedriverVersion']
print("ChromeDriver version:", re.match(r"\d+\.\d+\.\d+\.\d+", version).group())
driver.quit()