import csv
import os

def clean_csv(input_file, output_file):
    with open(input_file, 'r', encoding='utf-8', errors='replace') as infile, \
         open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        
        # Read the input file line by line
        lines = infile.readlines()
        
        # Initialize CSV writer
        writer = csv.writer(outfile, quoting=csv.QUOTE_MINIMAL)
        
        # Process header
        header = [h.strip('"').strip() for h in lines[0].strip().split(',')]
        writer.writerow(header)
        
        # Process data rows
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
                
            # Use csv.reader to handle quoted fields
            row = next(csv.reader([line]))
            if len(row) == len(header):
                writer.writerow([field.strip('"').strip() for field in row])
            else:
                print(f"Skipping malformed row: {row}")

if __name__ == "__main__":
    input_file = os.path.join('data', 'medicine_db_clean.csv')
    output_file = os.path.join('data', 'medicine_db_fixed.csv')
    
    print(f"Cleaning {input_file}...")
    clean_csv(input_file, output_file)
    print(f"Cleaned CSV saved to {output_file}")
    
    # Print first few lines of the cleaned file
    print("\nFirst few lines of the cleaned file:")
    with open(output_file, 'r', encoding='utf-8') as f:
        for _ in range(5):
            line = next(f, '').strip()
            if line:
                print(line)
