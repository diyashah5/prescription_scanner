import logging
import pandas as pd

# Configure logging first
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_pandas():
    try:
        logger.info("Testing pandas installation...")
        df = pd.DataFrame({'test': [1, 2, 3]})
        logger.info("Pandas test successful!")
        logger.info(df)
        return True
    except Exception as e:
        logger.error(f"Pandas test failed: {str(e)}")
        return False

if __name__ == "__main__":
    test_pandas()
