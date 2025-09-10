import json
import csv
import os
import glob
from datetime import datetime

# Define the folder path
folder_path = r"C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher\data"

# Define CSV output file
output_csv = "copart_auction_data.csv"

# Define CSV headers based on the JSON structure
headers = [
    "auction_date", "lotNumber", "category", "make", "model", "year", "VIN",
    "engineSize", "transmission", "estimatedRetailValue", "runCondition",
    "colour", "drive", "fuel", "hasKeys", "odometerReading",
    "damageDescription", "secondaryDamage", "bidStatus", "currentBid",
    "saleStatus", "listingUrl", "imageUrl", "lastPrice", "bonusTimeCount"
]

# Initialize data list for CSV
csv_data = []

# Find all JSON files matching the pattern
json_files = glob.glob(os.path.join(folder_path, "*_updated.json"))

for json_file in json_files:
    # Extract auction date from filename
    filename = os.path.basename(json_file)
    try:
        # Assuming format: 402_Sandtoft_2025-08-05_total_vehicles_407_updated.json
        date_str = filename.split('_')[2]  # Get the date part
        datetime.strptime(date_str, "%Y-%m-%d")  # Validate date format
    except (IndexError, ValueError):
        print(f"Skipping file {filename}: Invalid date format")
        continue

    # Read JSON file
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        # Process each car in the JSON
        for car in data.get('cars', []):
            car_data = {
                "auction_date": date_str,
                **car  # Unpack all car attributes
            }
            csv_data.append([car_data.get(header, "") for header in headers])
            
    except json.JSONDecodeError:
        print(f"Error: Could not parse JSON file {filename}")
        continue
    except Exception as e:
        print(f"Error processing file {filename}: {str(e)}")
        continue

# Write to CSV
try:
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)  # Write headers
        writer.writerows(csv_data)  # Write data rows
    print(f"Successfully created CSV file: {output_csv}")
except Exception as e:
    print(f"Error writing CSV file: {str(e)}")