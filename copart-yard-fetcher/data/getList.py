import json
import glob
import os
from collections import defaultdict

# Folder containing your JSON files
DATA_FOLDER = "./"

# Fields we want to collect
FIELDS = [
    "category",
    "runCondition",
    "damageDescription",
    "secondaryDamage",
    "fuel",
    "transmission",
    "saleStatus"
]

# Dictionary to store unique values for each field
unique_values = defaultdict(set)

# Loop over all matching JSON files
for filepath in glob.glob(os.path.join(DATA_FOLDER, "*.json")):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        cars = data.get("cars", [])
        for car in cars:
            for field in FIELDS:
                value = car.get(field)
                if value is not None:
                    unique_values[field].add(value)

    except Exception as e:
        print(f"Error reading {filepath}: {e}")

# Print results
for field in FIELDS:
    print(f"\n{field.upper()} ({len(unique_values[field])} choices):")
    for val in sorted(unique_values[field]):
        print(f"  - {val}")
