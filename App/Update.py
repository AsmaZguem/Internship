import os
import pandas as pd
import json
import csv
import glob
import re
from datetime import datetime

def clean_price(price_str):
    """Clean price string by removing currency symbols and commas, return None if empty."""
    if pd.isna(price_str) or not price_str:
        return None
    return int(re.sub(r'[£,]', '', str(price_str)))

def process_csv_files(csv_directory, yard_number, date):
    """Process all CSV files for a given yard and date using pandas."""
    lot_data = {}
    
    # Find all CSV files matching the yard number and date
    csv_pattern = os.path.join(csv_directory, f"{yard_number}_*_{date}.csv")
    csv_files = glob.glob(csv_pattern)
    
    if not csv_files:
        print(f"No CSV files found for yard {yard_number} and date {date}")
        return lot_data
    
    # Combine all CSV files into a single DataFrame
    dfs = []
    for csv_file in csv_files:
        df = pd.read_csv(csv_file, dtype={'lotId': str, 'price': str, 'YardName': str, 'bonusTime': str})
        df = df[df['YardName'] == yard_number]  # Filter by yard number
        dfs.append(df)
    
    if not dfs:
        return lot_data
    
    combined_df = pd.concat(dfs, ignore_index=True)
    
    # Ensure timestamp is in datetime format for sorting
    combined_df['timestamp'] = pd.to_datetime(combined_df['timestamp'])
    
    # Group by lotId and process
    for lot_id, group in combined_df.groupby('lotId'):
        # Sort by timestamp to get chronological order
        group = group.sort_values('timestamp')
        
        # Filter bonus time entries
        bonus_times = group[group['bonusTime'].fillna('false').str.lower() == 'true'].copy()
        if not bonus_times.empty:
            # Calculate time differences between consecutive bonus times
            bonus_times['time_diff'] = bonus_times['timestamp'].diff().dt.total_seconds()
            # Keep first bonus time and those with time_diff > 2 seconds
            mask = (bonus_times['time_diff'].isna()) | (bonus_times['time_diff'] > 2)
            filtered_bonus_times = bonus_times[mask]
            bonus_time_count = len(filtered_bonus_times)
        else:
            bonus_time_count = 0
        
        # Get the last non-empty price
        last_price = None
        price_series = group['price'].dropna()
        if not price_series.empty:
            last_price = clean_price(price_series.iloc[-1])
        
        lot_data[lot_id] = {
            'last_price': last_price,
            'bonus_time_count': bonus_time_count
        }
    
    return lot_data

def update_json_file(json_file_path, lot_data):
    """Update the JSON file with last price and bonus time count for each car."""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Check if there’s any data to update
    if not lot_data:
        print(f"No data to update for {json_file_path}")
        return json_file_path
    
    # Update each car's data, converting numpy.int64 to int
    updated = False
    for car in data['cars']:
        lot_id = str(car['lotNumber'])
        if lot_id in lot_data:
            car['lastPrice'] = int(lot_data[lot_id]['last_price']) if lot_data[lot_id]['last_price'] is not None else None
            car['bonusTimeCount'] = int(lot_data[lot_id]['bonus_time_count']) if lot_data[lot_id]['bonus_time_count'] is not None else 0
            updated = True
    
    # Only save if updates were made
    if updated:
        output_file = json_file_path.replace('.json', '_updated.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        print(f"Updated JSON file saved as: {output_file}")
    else:
        print(f"No updates applied to {json_file_path}")
        output_file = json_file_path
    
    return output_file

def delete_in_progress_files(json_directory):
    """Delete all files with 'in_progress.json' in the filename."""
    in_progress_pattern = os.path.join(json_directory, "*_in_progress.json")
    in_progress_files = glob.glob(in_progress_pattern)
    
    for file_path in in_progress_files:
        try:
            os.remove(file_path)
            print(f"Deleted: {file_path}")
        except OSError as e:
            print(f"Error deleting {file_path}: {e}")

def delete_total_vehicles_files(json_directory):
    """Delete _total_vehicles.json files only if a corresponding _updated.json file exists."""
    total_vehicles_pattern = os.path.join(json_directory, "*_total_vehicles_*.json")
    total_vehicles_files = glob.glob(total_vehicles_pattern)
    
    for file_path in total_vehicles_files:
        # Skip files that already have _updated in the name
        if '_updated.json' in file_path:
            continue
            
        # Extract yard number and date from filename
        filename = os.path.basename(file_path)
        match = re.match(r"(\d+)_[^_]+_(\d{4}-\d{2}-\d{2})_total_vehicles_\d+\.json", filename)
        if not match:
            print(f"Skipping file with unexpected name format: {filename}")
            continue
        
        yard_number, date = match.groups()
        
        # Check if corresponding updated file exists
        updated_file_pattern = os.path.join(json_directory, f"{yard_number}_*_{date}_total_vehicles_*_updated.json")
        updated_files = glob.glob(updated_file_pattern)
        
        if updated_files:
            try:
                os.remove(file_path)
                print(f"Deleted: {file_path} (corresponding updated file exists)")
            except OSError as e:
                print(f"Error deleting {file_path}: {e}")
        else:
            print(f"Keeping: {file_path} (no corresponding updated file found)")

def append_to_csv(json_files, output_csv):
    """Append data from updated JSON files to CSV."""
    # Define CSV headers
    headers = [
        "auction_date", "lotNumber", "category", "make", "model", "year", "VIN",
        "engineSize", "transmission", "estimatedRetailValue", "runCondition",
        "colour", "drive", "fuel", "hasKeys", "odometerReading",
        "damageDescription", "secondaryDamage", "bidStatus", "currentBid",
        "saleStatus", "listingUrl", "imageUrl", "lastPrice", "bonusTimeCount","bodyStyle","modelGroup","manufacturerGroup"
    ]
    
    # Initialize data list for CSV
    csv_data = []
    
    for json_file in json_files:
        # Extract auction date from filename
        filename = os.path.basename(json_file)
        try:
            # Assuming format: 402_Sandtoft_2025-08-05_total_vehicles_407_updated.json
            date_str = filename.split('_')[2]
            datetime.strptime(date_str, "%Y-%m-%d")
        except (IndexError, ValueError):
            print(f"Skipping file {filename}: Invalid date format")
            continue
        
        # Read JSON file
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Process each car in the JSON
            for car in data.get('cars', []):
                car_data = {
                    "auction_date": date_str,
                    **car
                }

                
        except json.JSONDecodeError:
            print(f"Error: Could not parse JSON file {filename}")
            continue
        except Exception as e:
            print(f"Error processing file {filename}: {str(e)}")
            continue
    
    # Append to CSV
    try:
        # Check if CSV exists to determine write mode
        write_header = not os.path.exists(output_csv)
        with open(output_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(headers)  # Write headers only if file doesn't exist
            writer.writerows(csv_data)  # Append data rows
        print(f"Successfully appended to CSV file: {output_csv}")
    except Exception as e:
        print(f"Error appending to CSV file: {str(e)}")

def main():
    # Directory containing CSV and JSON files
    csv_directory = r"C:\Users\UK-CST-09\Desktop\CopartProject\ProjectFlask\auction_data"
    json_directory = r"C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher\data"
    alldata_directory = r"C:\Users\UK-CST-09\Desktop\CopartProject"
    output_csv = os.path.join(alldata_directory, "copart_auction_data.csv")
    
    # Get current date
    current_date = datetime.now().strftime('%Y-%m-%d')
    
    # Delete in_progress files
    delete_in_progress_files(json_directory)
    
    # Delete total_vehicles files with corresponding updated files
    delete_total_vehicles_files(json_directory)
    
    # Find all JSON files in the directory
    json_files = glob.glob(os.path.join(json_directory, "*.json"))
    updated_json_files = []
    
    for json_file in json_files:
        # Extract yard number and date from JSON filename
        filename = os.path.basename(json_file)
        match = re.match(r"(\d+)_[^_]+_(\d{4}-\d{2}-\d{2})_total_vehicles_\d+\.json", filename)
        if not match:
            print(f"Skipping file with unexpected name format: {filename}")
            continue
        
        yard_number, date = match.groups()
        
        # Process CSV files for this yard and date
        lot_data = process_csv_files(csv_directory, yard_number, current_date)
        
        # Update the JSON file and collect updated files
        updated_file = update_json_file(json_file, lot_data)
        if updated_file.endswith('_updated.json') and date == current_date:
            updated_json_files.append(updated_file)
    
    # Append today's updated JSON files to CSV
    if updated_json_files:
        append_to_csv(updated_json_files, output_csv)
    else:
        print(f"No updated JSON files found for date {current_date}")

if __name__ == "__main__":
    main()