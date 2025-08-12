import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
from webdriver_manager.core.driver_cache import DriverCacheManager
from webdriver_manager.core.http import WDMHttpClient
import json
import time
import requests
import pandas as pd
import io
import datetime
from functions import *
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
os.environ['GLOG_logtostderr'] = '0'

files_to_clear= [PackingDataPath,PicklistDataPath ]
updateTime(files_to_clear)    

# clearFiles() # we have to create the logic that if the program is being run 
# now starting a while loop that will keep running to make the program and run the program through the 


while True:
    currentTime = datetime.datetime.now()

    if currentTime.minute%5==0:
        driver = FLO()
        try:
            time.sleep(5)
            PicklistDataUpdate(driver)
            PackingDataUpdate(driver)
            driver.close()
            print("Done! going to rest for a bit!....🥱🥱")
            # time.sleep(60)
            time.sleep(10)

                        
        except Exception as e:
            print(f"----failure: {e}------")
            print("----retrying-----")
            driver.close()
            time.sleep(10)             

# driver = FLO()
# time.sleep(5)
# # PackingDataUpdate(driver)
# PicklistDataUpdate(driver)