import os
import sys
import pandas as pd

# Set console encoding to UTF-8
import io
import sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("Testing CSV file loading...")

# Path to the medicine database
csv_path = os.path.join('data', 'medicine_db_clean.csv')
print(f"Attempting to load: {os.path.abspath(csv_path)}")

# Check if file exists
if not os.path.exists(csv_path):
    print(f"❌ Error: File not found at {csv_path}")
    print("Current working directory:", os.getcwd())
    print("Files in data directory:", os.listdir('data'))
    sys.exit(1)

# Try reading the file with different encodings
encodings = ['utf-8', 'latin1', 'cp1252']

df = None
for encoding in encodings:
    try:
        print(f"\nTrying with encoding: {encoding}")
        df = pd.read_csv(csv_path, encoding=encoding, on_bad_lines='warn', nrows=5)
        print("SUCCESS: Successfully read first 5 rows:")
        print(df.head())
        print("\nColumn names:", df.columns.tolist())
        print("Number of columns:", len(df.columns))
        break
    except Exception as e:
        print(f"ERROR: Failed with {encoding}: {str(e)}")

if df is None:
    print("\n❌ Failed to read CSV with any encoding")
    sys.exit(1)

# Try reading with Python's built-in CSV module
print("\nTrying with Python's CSV module...")
import csv

try:
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        print("\nCSV Header:", header)
        print("Number of columns in header:", len(header))
        
        # Print first few rows
        print("\nFirst 3 data rows:")
        for i, row in enumerate(reader):
            if i >= 3:
                break
            print(f"Row {i+1}: {row}")
            
except Exception as e:
    print(f"❌ Error reading with CSV module: {str(e)}")
