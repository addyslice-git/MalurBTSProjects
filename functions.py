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
import urllib3
import time
import requests
import pandas as pd
import io
import datetime
import json
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
os.environ['GLOG_logtostderr'] = '0'
os.environ['WDM_SSL_VERIFY'] = '0'
pd.options.mode.chained_assignment = None # Default is 'warn

GDrivePath = "G:\\My Drive\\AutomationDatabase\\"

PicklistDataPath = os.path.join(GDrivePath, "PicklistData.csv")
PackingDataPath = os.path.join(GDrivePath, "PackingData.csv")

def get_time_bucket(dt, length=15):
    """Calculates the 5-minute time bucket for a given datetime object."""
    # Check if the input is a valid datetime object (i.e., not NaT)
    if pd.isna(dt):
        return "Invalid Date" # You can use any placeholder text
    # The rest of the function is only executed if dt is a valid date
    start_time = dt.replace(minute=(dt.minute // length) * length, second=0, microsecond=0)
    end_time = start_time + datetime.timedelta(minutes=length)
    
    return f"{start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}"

def PicklistDataUpdate(driver):
    DATE_FORMAT = "%d-%m-%Y+%I:%M%p"
    now = datetime.datetime.now()
    half_ago = now - datetime.timedelta(minutes=15)


    now = now.strftime(DATE_FORMAT)
    half_ago = half_ago.strftime(DATE_FORMAT)

    today = datetime.datetime.today()
    yesterday = today - datetime.timedelta(days=2)
    tomorrow = today + datetime.timedelta(days=2)


    cutoff={

            "daytime":{

                'created_start':half_ago,
                'created_end':now,
                'dispatch_start':yesterday.replace(hour=4, minute=0).strftime(DATE_FORMAT),
                'dispatch_end': tomorrow.replace(hour=0, minute=0).strftime(DATE_FORMAT)
            }
    }
    url = f'http://10.24.1.53/inventory/find_picklist?filters[location_type]=store&filters[picklist_type]=&filters[wh_picklist_type]=&filters[picklist_status]=&filters[from_created_at]={cutoff["daytime"]["created_start"]}&filters[to_created_at]={cutoff["daytime"]["created_end"]}&filters[from_dispatch_by_date]={cutoff["daytime"]["dispatch_start"]}&filters[to_dispatch_by_date]={cutoff["daytime"]["dispatch_end"]}&filters[created_by]=&filters[completed_by]=&filters[wid]=&filters[assigned_to]=&filters[bill_printed]=&filters[label_printed]=&filters[is_replicated]=&filters[service_type]=&filters[seller_id]=&ts={datetime.datetime.now().timestamp()*1000}&limit=500'
    print(f"processing for: {today.strftime(DATE_FORMAT)} {half_ago} to {now}")


        # This list will hold the DataFrame from each page
    all_dataframes = []
    wait = WebDriverWait(driver, 10) 
    i=1
    # --- The Scraping Loop ---
    while True:
        try:
            # 1. Wait for the table to be present on the page before scraping
            driver.get(url+f"&page={i}")
            time.sleep(1)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
            table_rows = driver.find_elements(By.XPATH, "//tbody/tr")
            
            if not table_rows:
                # If the list of rows is empty, we are on a page with no data
                print("Found an empty table. Reached the end of the data.")
                break


            # 2. Scrape the table(s) from the current page
            # pd.read_html returns a list of DataFrames; we usually want the first one [0]
            html= driver.page_source.replace('colspan="100%"', '')
            page_df = pd.read_html(io.StringIO(html))[0]
            all_dataframes.append(page_df)
            print(f"page {i} ...", end=" | ")
            i+=1


        except TimeoutException:
            # This exception will be raised when the "Next" button is no longer clickable
            # (i.e., it's disabled or gone), meaning we've reached the last page.
            print("No more pages to scrape. Exiting loop.")
            driver.get(url)
            break


    # --- Combine all DataFrames ---
    final_dataframe = []
    if all_dataframes:
        final_dataframe = pd.concat(all_dataframes, ignore_index=True)
        # final_dataframe.columns = final_dataframe.columns.get_level_values(1)
        print("\n--- Scraping Complete! ---")
        print(f"Total rows collected: {len(final_dataframe)}")
        # print(final_dataframe.head())
    else:
        print("No data was scraped.")
    if isinstance(final_dataframe.columns, pd.MultiIndex):
        # print("DataFrame has a MultiIndex. Converting to a single-level index.")
        
        # Create new column names by joining the two levels, but handle the 'Unnamed' ones
        new_columns = []
        for level0, level1 in final_dataframe.columns:
            if 'Unnamed' in level0 or '← Previous Next →' in level0:
                # If the top level is generic, use the more descriptive bottom level
                new_columns.append(level1)
            else:
                # Otherwise, combine the two levels
                new_columns.append(f"{level0}_{level1}")
                
        final_dataframe.columns = new_columns
        print("MultiIndex converted successfully.")
    else:
        print("DataFrame already has a single-level index.")
                    
        # --- Final Step: Combine all local and new DataFrames ---


    # Initialize an empty DataFrame to be used if the file is empty or missing
    df = pd.DataFrame()

    try:
        # Attempt to read the CSV file
        df = pd.read_csv(PicklistDataPath)
        
        # If successful, drop the 'time_bucket' column if it exists
        if 'time_bucket' in df.columns:
            df = df.drop(columns=['time_bucket','Hour'])
        # ... rest of your existing logic ...
        final_dataframe = final_dataframe[df.columns]
        combined_df = pd.concat([df, final_dataframe], ignore_index=True)
        updated_df = combined_df.drop_duplicates(subset=['Picklist ID'], keep='last')
        
        print("data existing = ", len(df))
        print("After updating values: ",len(updated_df))
        
        df = updated_df
            
    except pd.errors.EmptyDataError:
        # If the file is empty, this block will execute
        # print("Warning: 'PicklistData.csv' is empty. Initializing an empty DataFrame.")
        df = final_dataframe.copy()
        # Ensure the new DataFrame has the necessary columns for later steps.


    df["Created Date"] = pd.to_datetime(df["Created Date"], format="mixed", errors='coerce')

    # Apply the function to your 'Created Date' column to create the new 'time_bucket' column
    df['time_bucket'] = df['Created Date'].apply(get_time_bucket)
    df['Hour'] = df['Created Date'].dt.hour
    df['Qty Picked'] = pd.to_numeric(df['Qty Picked'], errors='coerce').fillna(0)

    bucket_totals = df.groupby('time_bucket')['Qty Picked'].sum().reset_index()
    print(bucket_totals)
    # bucket_totals.to_csv(PicklistDataPath, index=False)
    #writing to the sheet
    df.to_csv(PicklistDataPath, index=False)
   
def PackingDataUpdate(driver):
    DATE_FORMAT = "%d-%m-%Y+%I:%M%p"
    now = datetime.datetime.now()
    half_ago = now - datetime.timedelta(minutes = 30)
    # now = now - datetime.timedelta() # Adjusting to get the last 1.5 hours of data

    now = now.strftime(DATE_FORMAT)
    half_ago = half_ago.strftime(DATE_FORMAT)

    today = datetime.datetime.today()
    yesterday = today - datetime.timedelta(days=2)
    tomorrow = today + datetime.timedelta(days=2)


    cutoff={

            "daytime":{

                'created_start':half_ago,
                'created_end':now,
                'dispatch_start':yesterday.replace(hour=4, minute=0).strftime(DATE_FORMAT),
                'dispatch_end': tomorrow.replace(hour=0, minute=0).strftime(DATE_FORMAT)
            }
    }
    url = f'http://10.24.1.53/shipments/find_shipments?filters[corporate]=false&filters[display_id]=&filters[tracking_id]=&filters[status]=dispatched&filters[include_status_date]=true&filters[from_updated_at]={cutoff["daytime"]["created_start"]}&filters[to_updated_at]={cutoff["daytime"]["created_end"]}&filters[include_dispatch_date]=true&filters[from_dispatch_by_date]={cutoff["daytime"]["dispatch_start"]}&filters[to_dispatch_by_date]={cutoff["daytime"]["dispatch_end"]}&filters[courier_id]=&filters[party_id]=malur_bts&filters[return_warehouse_id]=&filters[shipment_type]=outgoing&filters[return_id]=&filters[priority_type]=&filters[qc_done]=&ts={datetime.datetime.now().timestamp()*1000}&limit=500'
    print(f"processing at: {today.strftime(DATE_FORMAT)} for: {half_ago} to {now}")
    # http://10.24.1.53/shipments/find_shipments?filters[corporate]=false&filters[display_id]=&filters[tracking_id]=&filters[status]=dispatched&filters[include_status_date]=true&filters[from_updated_at]={cutoff["daytime"]["created_start"]}&filters[to_updated_at]={cutoff["daytime"]["created_end"]}&filters[include_dispatch_date]=true&filters[from_dispatch_by_date]={cutoff["daytime"]["dispatch_start"]}&filters[to_dispatch_by_date]={cutoff["daytime"]["dispatch_end"]}&filters[courier_id]=&filters[party_id]=malur_bts&filters[return_warehouse_id]=&filters[shipment_type]=outgoing&filters[return_id]=&filters[priority_type]=&filters[qc_done]=&ts={datetime.datetime.now().timestamp()*1000}&limit=500

    # This list will hold the DataFrame from each page
    all_dataframes = []
    wait = WebDriverWait(driver, 10) 
    i=1
    # --- The Scraping Loop ---
    while True:
        try:
            # 1. Wait for the table to be present on the page before scraping
            driver.get(url+f"&page={i}")
            time.sleep(1)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
            table_rows = driver.find_elements(By.XPATH, "//tbody/tr")
            
            if not table_rows:
                # If the list of rows is empty, we are on a page with no data
                print("Found an empty table. Reached the end of the data.")
                break


            # 2. Scrape the table(s) from the current page
            # pd.read_html returns a list of DataFrames; we usually want the first one [0]
            html= driver.page_source.replace('colspan="100%"', '')
            page_df = pd.read_html(io.StringIO(html))[0]
            all_dataframes.append(page_df)
            print(f"page {i} ...", end=" | ")
            i+=1


        except TimeoutException:
            # This exception will be raised when the "Next" button is no longer clickable
            # (i.e., it's disabled or gone), meaning we've reached the last page.
            print("No more pages to scrape. Exiting loop.")
            driver.get(url)
            break


    # --- Combine all DataFrames ---
    final_dataframe = []
    if all_dataframes:
        final_dataframe = pd.concat(all_dataframes, ignore_index=True)
        # final_dataframe.columns = final_dataframe.columns.get_level_values(1)
        print("\n--- Scraping Complete! ---")
        print(f"Total rows collected: {len(final_dataframe)}")
        # print(final_dataframe.head())
    else:
        print("No data was scraped.")
    # Check if the DataFrame has a MultiIndex
    if isinstance(final_dataframe.columns, pd.MultiIndex):
        print("DataFrame has a MultiIndex. Converting to a single-level index.")
        
        # Create new column names by joining the two levels, but handle the 'Unnamed' ones
        new_columns = []
        for level0, level1 in final_dataframe.columns:
            if 'Unnamed' in level0 or '← Previous Next →' in level0:
                # If the top level is generic, use the more descriptive bottom level
                new_columns.append(level1)
            else:
                # Otherwise, combine the two levels
                new_columns.append(f"{level0}_{level1}")
                
        final_dataframe.columns = new_columns
        print("MultiIndex converted successfully.")
    else:
        print("DataFrame already has a single-level index.")
        
    # Initialize an empty DataFrame to be used if the file is empty or missing
    df = pd.DataFrame()

    try:
        # Attempt to read the CSV file
        df = pd.read_csv(PackingDataPath)
        
        # If successful, drop the 'time_bucket' column if it exists
        if 'time_bucket' in df.columns:
            df = df.drop(columns=['time_bucket','Hour'])
        # ... rest of your existing logic ...
        final_dataframe = final_dataframe[df.columns]
        combined_df = pd.concat([df, final_dataframe], ignore_index=True)
        updated_df = combined_df.drop_duplicates(subset=['Shipment ID'], keep='last')
        
        print("data existing = ", len(df))
        print("Updated values: ",len(updated_df))
        
        df = updated_df
        print(type(df.columns))
            
    except pd.errors.EmptyDataError:
        # If the file is empty, this block will execute
        print("Warning: 'PackingData.csv' is empty. Initializing an empty DataFrame.")
        df = final_dataframe
        # Ensure the new DataFrame has the necessary columns for later steps.

    df["Dispatched Date"] = pd.to_datetime(df["Dispatched Date"], format="mixed", errors='coerce')

    # Apply the function to your 'Created Date' column to create the new 'time_bucket' column
    df['time_bucket'] = df['Dispatched Date'].apply(get_time_bucket)
    df['Hour'] = df['Dispatched Date'].dt.hour

    bucket_totals = df.groupby('time_bucket').size().reset_index(name='Qty Packed')
    print(bucket_totals)
    df.to_csv(PackingDataPath, index=False)
    # bucket_totals.to_csv(PackingDataPath, index=False)
 
def FLO():
    #this line will by-pass the sslcertification error for downloading the service for webdriver


    #starting the web driver for complete one day operations
    options = Options()
    options.add_argument('--log-level=3')
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    options.add_argument("--force-device-scale-factor=0.8")
    options.add_experimental_option("prefs", {
        "download.prompt_for_download": False,
        "directory_upgrade": True,
        "safebrowsing.enabled": True,
        
    })
    # cache_manager = DriverCacheManager(custom_driver_path)
    # service= Service(ChromeDriverManager(cache_manager=cache_manager).install())
    # http_client = WDMHttpClient(ssl_verify=False)
    service= Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options = options)


    #reaching to flo and logging in using sardars casperID
    driver.get("http://10.24.1.53")
    credentials ={"username":"ca.3294926", "password":"Sardar62636465"}
    username_field = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "username"))
    )
    username_field.send_keys(credentials["username"])  # Replace with your actual username/email

    password_field = WebDriverWait(driver,10).until(
        EC.visibility_of_element_located((By.ID,"password" ))
    )
    password_field.send_keys(credentials["password"])

    try:
        driver.find_element(By.CLASS_NAME, "toast-close-button")
        button= driver.find_element(By.CLASS_NAME, "toast-close-button")
        button.click()
        login_button = WebDriverWait(driver,10).until(
            EC.visibility_of_element_located((By.ID, 'loginSubmit'))
        )
        login_button.click()
    except:
        login_button = WebDriverWait(driver,10).until(
            EC.visibility_of_element_located((By.ID, 'loginSubmit'))
        )
        login_button.click()
    return driver

def updateTime(files_to_clear):
    path = os.path.dirname(__file__)
    info_path = os.path.join(path, 'info.json')
    is_empty = True
    with open(info_path, 'r') as f:
        content = f.read()
        if content.strip() == '':
            print("info.json is empty!")
            is_empty = True
        else:
            print("info.json is not empty.")
            is_empty = False
    if is_empty:
        current_utc_time = int(time.time()) 

        # Now use it in your data_to_store
        data_to_store = {
            'timestamp': current_utc_time, 
        }

        with open(info_path, 'w') as file:
            json.dump(data_to_store, file, indent=4)
    else:
        current_time = int(time.time())

        #open the info.json folder and then check if 11 hours have passed between the last time keys were generated or not
        with open(info_path, 'r') as file:
            data = json.load(file)
        file_time = data['timestamp']
        Day = 11*60*60 # 11 hours in seconds

        # check if 11 hours have passed
        if (current_time - file_time) > Day: # if yes, then update the keys otherwise continue as it is
            clearFiles(files_to_clear)
            current_utc_time = int(time.time())
            data_to_store = {
                    'timestamp': current_utc_time
                }
            with open(info_path, 'w') as file:
                json.dump(data_to_store, file, indent=4)
                print('data saved!')
        else:
            print("No need to clear the files, last updated time is less than 24 hours")


def clearFiles(files_to_clear):
    for filePath in files_to_clear:
        with open(filePath, 'w') as file:
            file.truncate()
            print(f"🗑️Succesfully cleared the data for: {filePath} ")