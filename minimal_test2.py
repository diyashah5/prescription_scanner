import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_basic():
    try:
        logger.info("Testing basic logging and imports...")
        print("Basic test successful!")
        return True
    except Exception as e:
        logger.error(f"Basic test failed: {str(e)}")
        return False

if __name__ == "__main__":
    test_basic()
