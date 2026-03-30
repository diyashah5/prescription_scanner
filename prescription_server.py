import uvicorn
import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('prescription_app.log')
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
    
    # Start the prescription server
    logger.info("Starting Prescription OCR server...")
    logger.info("Visit http://127.0.0.1:8000 in your browser")
    
    uvicorn.run(
        "app_updated:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info",
        workers=1
    )
