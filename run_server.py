import uvicorn
import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log')
    ]
)

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    # Ensure the uploads directory exists
    os.makedirs("uploads", exist_ok=True)
    
    # Check for required environment variables
    required_dirs = ["templates", "static"]
    for dir_name in required_dirs:
        if not os.path.exists(dir_name):
            logger.warning(f"Directory '{dir_name}' not found. Creating it...")
            os.makedirs(dir_name, exist_ok=True)
    
    # Check if the medicine database exists
    if not os.path.exists("data/medicine_db_clean.csv"):
        logger.warning("Medicine database not found at 'data/medicine_db_clean.csv'")
        logger.info("A sample database will be used, but for best results, please provide a proper medicine database.")
    
    # Start the server
    logger.info("Starting Prescription OCR server...")
    logger.info("Visit http://127.0.0.1:8000 in your browser")
    
    uvicorn.run(
        "app_updated:app",
        host="127.0.0.1",
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info",
        workers=1  # Use 1 worker to avoid file lock issues with the database
    )
