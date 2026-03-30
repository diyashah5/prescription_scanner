import pandas as pd
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_db_load():
    try:
        # Try to load the medicine database
        db_path = 'data/medicine_db_clean.csv'
        logger.info(f"Attempting to load database from: {db_path}")
        
        # Try different encodings
        encodings = ['utf-8', 'latin1', 'cp1252']
        
        for encoding in encodings:
            try:
                logger.info(f"Trying encoding: {encoding}")
                df = pd.read_csv(db_path, encoding=encoding, on_bad_lines='skip', dtype=str)
                logger.info(f"Successfully loaded database with {len(df)} rows using {encoding} encoding")
                
                # Print column names and first few rows
                logger.info("\nColumns in the database:")
                for col in df.columns:
                    logger.info(f"- {col}")
                
                logger.info("\nFirst few rows:")
                print(df.head(3).to_string())
                
                return True
                
            except Exception as e:
                logger.error(f"Failed with {encoding}: {str(e)}")
                continue
                
        return False
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    test_db_load()
