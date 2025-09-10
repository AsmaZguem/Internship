import csv
import os
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # This allows all domains for all routes

# Base directory for CSV files
BASE_DIR = r'C:\Users\UK-CST-09\Desktop\CopartProject\ProjectFlask\auction_data'

@app.route('/receive_price', methods=['POST'])
def receive_price():
    data = request.json
    print('RECEIVED:', data)
    
    # Prepare data for CSV
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    date = timestamp.split(' ')[0]  # Extract date (e.g., '2025-07-14')
    yard_name = data.get('YardName', 'UNKNOWN_YARD')
    lane = data.get('Lane', 'UNKNOWN_LANE')
    
    # Create dynamic CSV file name based on YardName, Lane, and Date
    csv_filename = f"{yard_name}_{lane}_{date}.csv"
    csv_file_path = os.path.join(BASE_DIR, csv_filename)
    
    csv_data = {
        'timestamp': timestamp,
        'lotId': data.get('lotId', 'UNKNOWN_LOT'),
        'price': data.get('price', ''),
        'bonusTime': str(data.get('bonusTime', False)),
        'auctionEnded': str(data.get('auctionEnded', False)),
        'YardName': yard_name,
        'Lane': lane
    }
    
    # Ensure directory exists
    os.makedirs(BASE_DIR, exist_ok=True)
    
    # Write to CSV
    file_exists = os.path.isfile(csv_file_path)
    try:
        with open(csv_file_path, 'a', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['timestamp', 'lotId', 'price', 'bonusTime', 'auctionEnded', 'YardName', 'Lane']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()  # Write header if file is new
            
            writer.writerow(csv_data)
        print(f"✅ Data written to CSV: {csv_data} in {csv_file_path}")
    except Exception as e:
        print(f"❌ Error writing to CSV: {e}")
    
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True)