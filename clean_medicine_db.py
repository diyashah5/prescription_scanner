import pandas as pd
import os

# Path to the original and cleaned CSV files
input_file = os.path.join('data', 'medicine_db_clean.csv')
output_file = os.path.join('data', 'medicine_db_cleaned.csv')

try:
    # Read the CSV file with a different encoding and handle errors
    df = pd.read_csv(input_file, encoding='latin1')
    
    # Save the cleaned CSV file
    df.to_csv(output_file, index=False, encoding='utf-8')
    print(f"Successfully cleaned and saved the medicine database to {output_file}")
    
    # Print the first few rows to verify
    print("\nFirst few rows of the cleaned database:")
    print(df.head())
    
except Exception as e:
    print(f"Error cleaning the medicine database: {str(e)}")
    
    # If reading with pandas fails, try a more manual approach
    try:
        with open(input_file, 'r', encoding='latin1') as f:
            lines = f.readlines()
        
        # Clean each line
        cleaned_lines = []
        for line in lines:
            # Remove extra commas and clean up the line
            cleaned_line = line.strip().replace('","', '|').replace('"', '').replace('|', '","')
            cleaned_lines.append(cleaned_line)
        
        # Write the cleaned lines to a new file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.writelines(cleaned_lines)
        
        print(f"Successfully cleaned and saved the medicine database to {output_file} (manual cleaning)")
        
    except Exception as e2:
        print(f"Manual cleaning also failed: {str(e2)}")
