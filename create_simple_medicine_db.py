import pandas as pd
import os

def create_simple_medicine_db():
    # Define the path to the input and output files
    input_file = os.path.join('data', 'medicine_db_clean.csv')
    output_file = os.path.join('data', 'simple_medicine_db.csv')
    
    # Read the original CSV file as a text file
    with open(input_file, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    
    # Extract the header and data rows
    header = lines[0].strip().split(',')
    data = [line.strip().split(',') for line in lines[1:]]
    
    # Create a list of dictionaries for each medicine
    medicines = []
    for row in data:
        if len(row) >= 11:  # Ensure we have enough columns
            medicine = {
                'Generic Name': row[0].strip('"'),
                'Brand Name': row[1].strip('"'),
                'Manufacturer': row[2].strip('"'),
                'Dosage': row[3].strip('"'),
                'MRP': row[4].strip('"'),
                'Source': row[5].strip('"'),
                'Generic Composition': row[6].strip('"'),
                'Branded Composition': row[7].strip('"'),
                'Composition Match': row[8].strip('"'),
                'Use of Medicine': row[9].strip('"'),
                'MRP_NUM': row[10].strip('"')
            }
            medicines.append(medicine)
    
    # Create a DataFrame and save it as a CSV file
    df = pd.DataFrame(medicines)
    df.to_csv(output_file, index=False, encoding='utf-8')
    
    print(f"Successfully created simplified medicine database with {len(df)} entries at {output_file}")
    print("\nFirst few rows of the simplified database:")
    print(df.head())

if __name__ == "__main__":
    create_simple_medicine_db()
